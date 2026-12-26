"""Automated unit tests for V1.3.1 Quota Management, 429 Handling, Recovery & Resume."""
import base64
import json
import math
import struct
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from engine.documentary import (
    DOC_MAX_SECONDS,
    DOC_MIN_SECONDS,
    produce_full_documentary,
    verify_full_documentary_mp4,
)
from engine.pipeline import PipelineBlockedError
from engine.quota import (
    ProductionConfig,
    QuotaBudget,
    classify_tts_error,
    compute_earliest_retry_times,
)
from engine.recovery import RecoveryStore

REPO_ROOT = Path(__file__).resolve().parents[1]
NOKIA_V13 = json.loads((REPO_ROOT / "episodes/nokia_v13_documentary.json").read_text(encoding="utf-8"))


def _fake_pcm_audio(seconds: float = 1.6, rate: int = 24000) -> bytes:
    n_samples = int(seconds * rate)
    samples = [int(10000 * math.sin(2 * math.pi * 240 * i / rate)) for i in range(n_samples)]
    return struct.pack(f"<{n_samples}h", *samples)


def _mock_ok_gemini_response(seconds: float = 1.6) -> mock.MagicMock:
    pcm = _fake_pcm_audio(seconds=seconds)
    resp = mock.MagicMock()
    resp.status_code = 200
    resp.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "inlineData": {
                                "mimeType": "audio/L16;codec=pcm;rate=24000",
                                "data": base64.b64encode(pcm).decode("ascii"),
                            }
                        }
                    ]
                }
            }
        ]
    }
    return resp


def _mock_429_daily_response() -> mock.MagicMock:
    resp = mock.MagicMock()
    resp.status_code = 429
    resp.json.return_value = {
        "error": {
            "status": "RESOURCE_EXHAUSTED",
            "message": "Quota exceeded for metric: GenerateRequestsPerDayPerProjectPerModel-FreeTier, limit: 10",
        }
    }
    resp.text = "RESOURCE_EXHAUSTED GenerateRequestsPerDay limit: 10"
    return resp


def _mock_429_temp_rpm_response() -> mock.MagicMock:
    resp = mock.MagicMock()
    resp.status_code = 429
    resp.json.return_value = {
        "error": {
            "status": "RESOURCE_EXHAUSTED",
            "message": "Rate limit exceeded: RequestsPerMinute. Retry in 20s.",
        }
    }
    resp.text = "RequestsPerMinute rate limit"
    return resp


class V131QuotaAndRecoveryTests(unittest.TestCase):
    def test_429_classifier_distinguishes_daily_vs_temporary(self):
        self.assertEqual(
            classify_tts_error("HTTP 429 RESOURCE_EXHAUSTED: GenerateRequestsPerDay limit: 10"),
            "daily_quota_exhausted",
        )
        self.assertEqual(
            classify_tts_error("HTTP 429: RequestsPerMinute rate limit reached, retry in 15s"),
            "temporary_rate_limit",
        )
        self.assertEqual(
            classify_tts_error("HTTP 503 Service Unavailable"),
            "transient_server_error",
        )
        self.assertEqual(
            classify_tts_error("GEMINI_API_KEY is not configured"),
            "fatal_error",
        )

    def test_earliest_retry_times_utc_and_ist(self):
        fixed_now = datetime(2026, 12, 26, 4, 0, 0, tzinfo=timezone.utc)
        res = compute_earliest_retry_times(now_utc=fixed_now, reason="daily_quota_exhausted")
        self.assertEqual(res["earliest_retry_utc"], "2026-12-26T08:15:00Z")
        self.assertEqual(res["earliest_retry_ist"], "2026-12-26 13:45:00 IST (UTC+05:30)")

        after_reset = datetime(2026, 12, 26, 9, 0, 0, tzinfo=timezone.utc)
        res2 = compute_earliest_retry_times(now_utc=after_reset, reason="daily_quota_exhausted")
        self.assertEqual(res2["earliest_retry_utc"], "2026-12-27T08:15:00Z")

    def test_production_config_blocks_paid_api_and_robotic_fallback(self):
        with self.assertRaises(ValueError):
            ProductionConfig(enable_paid_api=True)
        with self.assertRaises(ValueError):
            ProductionConfig(enable_robotic_fallback=True)
        cfg = ProductionConfig()
        self.assertEqual(cfg.max_new_tts_requests_per_run, 5)
        self.assertFalse(cfg.enable_paid_api)
        self.assertFalse(cfg.enable_robotic_fallback)

    def test_budget_enforcement_and_multi_run_recovery_no_duplicates(self):
        """Run 1 synthesizes 2 chapters and stops at budget -> Run 2 imports recovery_state and completes 4 with 0 duplicate calls."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".env").write_text("GEMINI_API_KEY=dummy-key\n", encoding="utf-8")
            clean_env = {"PATH": __import__("os").environ.get("PATH", "")}
            four_chapters = ["ch01_empire", "ch02_origins", "ch03_transformation", "ch04_telecom"]

            # RUN 1: Budget = 2 new TTS requests -> produces ch01 & ch02, pauses cleanly as PAUSED_QUOTA
            run1_out = tmp_root / "run1_out"
            with mock.patch.dict("os.environ", clean_env, clear=True):
                with mock.patch("engine.tts.requests.post", side_effect=[_mock_ok_gemini_response(), _mock_ok_gemini_response()]) as post1:
                    with mock.patch("engine.documentary.time.sleep"):
                        res1 = produce_full_documentary(
                            pack=NOKIA_V13,
                            out_dir=run1_out,
                            repo_root=tmp_root,
                            render_video=False,
                            only_chapters=four_chapters,
                            config=ProductionConfig(mode="AUDIO_ONLY", max_new_tts_requests_per_run=2),
                        )
            self.assertEqual(res1["status"], "PAUSED_QUOTA")
            self.assertEqual(post1.call_count, 2)
            self.assertEqual(res1["completed_chapters"], ["ch01_empire", "ch02_origins"])
            self.assertEqual(res1["remaining_chapters"], ["ch03_transformation", "ch04_telecom"])
            # Verify WAVs persisted in recovery_state/voice/
            rec_wavs = list((run1_out / "recovery_state" / "voice").glob("*.wav"))
            self.assertEqual(len(rec_wavs), 2)

            # RUN 2 on a brand-new empty workspace (simulating fresh GitHub runner with only recovery artifact!)
            tmp_root2 = tmp_root / "fresh_runner"
            tmp_root2.mkdir()
            (tmp_root2 / ".env").write_text("GEMINI_API_KEY=dummy-key\n", encoding="utf-8")
            run2_out = tmp_root2 / "run2_out"
            with mock.patch.dict("os.environ", clean_env, clear=True):
                with mock.patch("engine.tts.requests.post", side_effect=[_mock_ok_gemini_response(), _mock_ok_gemini_response()]) as post2:
                    with mock.patch("engine.documentary.time.sleep"):
                        res2 = produce_full_documentary(
                            pack=NOKIA_V13,
                            out_dir=run2_out,
                            repo_root=tmp_root2,
                            render_video=False,
                            only_chapters=four_chapters,
                            config=ProductionConfig(mode="AUDIO_ONLY", max_new_tts_requests_per_run=5),
                            recovery_dir=run1_out / "recovery_state",
                        )
            self.assertEqual(res2["status"], "AUDIO_STAGE_COMPLETE")
            # Zero duplicate requests for ch01 & ch02 — ONLY ch03 & ch04 called Gemini!
            self.assertEqual(post2.call_count, 2)
            self.assertEqual(res2["api_report"]["voice_cache_hits"], 2)
            self.assertEqual(res2["api_report"]["gemini_tts_api_calls_made"], 2)
            self.assertEqual(res2["completed_chapters"], four_chapters)

    def test_daily_quota_429_stops_immediately_without_retrying_and_saves_state(self):
        """Daily 429 on ch02 must stop immediately (no retry loop!), preserve ch01, and set PAUSED_QUOTA."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".env").write_text("GEMINI_API_KEY=dummy-key\n", encoding="utf-8")
            clean_env = {"PATH": __import__("os").environ.get("PATH", "")}
            out_dir = tmp_root / "out"

            with mock.patch.dict("os.environ", clean_env, clear=True):
                with mock.patch(
                    "engine.tts.requests.post",
                    side_effect=[_mock_ok_gemini_response(), _mock_429_daily_response()],
                ) as post_mock:
                    with mock.patch("engine.documentary.time.sleep"):
                        res = produce_full_documentary(
                            pack=NOKIA_V13,
                            out_dir=out_dir,
                            repo_root=tmp_root,
                            render_video=False,
                            only_chapters=["ch01_empire", "ch02_origins", "ch03_transformation"],
                            config=ProductionConfig(mode="AUDIO_ONLY", max_new_tts_requests_per_run=5),
                        )
            self.assertEqual(res["status"], "PAUSED_QUOTA")
            # Strictly 2 calls total (1 ok + 1 daily 429 -> immediately stopped, did NOT retry ch02 or call ch03!)
            self.assertEqual(post_mock.call_count, 2)
            self.assertEqual(res["completed_chapters"], ["ch01_empire"])
            self.assertEqual(res["remaining_chapters"], ["ch02_origins", "ch03_transformation"])
            cp = json.loads((out_dir / "checkpoint.json").read_text(encoding="utf-8"))
            self.assertEqual(cp["status"], "PAUSED_QUOTA")
            self.assertIsNotNone(cp["quota"]["earliest_retry_utc"])
            self.assertIn("IST", cp["quota"]["earliest_retry_ist"])
            self.assertEqual(len(list((out_dir / "recovery_state" / "voice").glob("*.wav"))), 1)

    def test_temporary_429_retries_and_succeeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".env").write_text("GEMINI_API_KEY=dummy-key\n", encoding="utf-8")
            clean_env = {"PATH": __import__("os").environ.get("PATH", "")}
            out_dir = tmp_root / "out"
            with mock.patch.dict("os.environ", clean_env, clear=True):
                with mock.patch(
                    "engine.tts.requests.post",
                    side_effect=[_mock_429_temp_rpm_response(), _mock_ok_gemini_response()],
                ) as post_mock:
                    with mock.patch("engine.documentary.time.sleep"):
                        res = produce_full_documentary(
                            pack=NOKIA_V13,
                            out_dir=out_dir,
                            repo_root=tmp_root,
                            render_video=False,
                            only_chapters=["ch01_empire"],
                            config=ProductionConfig(mode="AUDIO_ONLY", max_new_tts_requests_per_run=5),
                        )
            self.assertEqual(res["status"], "AUDIO_STAGE_COMPLETE")
            self.assertEqual(post_mock.call_count, 2)

    def test_nokia_screenplay_word_count_meets_10_to_15_min_target(self):
        total_words = sum(len(ch["speech_text"].split()) for ch in NOKIA_V13["chapters"])
        # At ~2.3 words/sec + ~14s chapter pads, >= 1,450 words ensures >= 640s (> 10 min)
        self.assertGreaterEqual(total_words, 1450)
        self.assertLessEqual(total_words, 2000)

    def test_final_video_duration_validation_enforces_10_to_15_min(self):
        with tempfile.TemporaryDirectory() as tmp:
            short_mp4 = Path(tmp) / "short.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "color=c=blue:s=1920x1080:d=2:r=30",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=2:sample_rate=48000",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(short_mp4),
                ],
                check=True,
                capture_output=True,
            )
            res = verify_full_documentary_mp4(short_mp4, enforce_full_duration=True)
            self.assertFalse(res["passed"])
            self.assertTrue(any("outside 10–15 min" in f for f in res["failures"]))
            self.assertEqual((DOC_MIN_SECONDS, DOC_MAX_SECONDS), (600.0, 900.0))

    def test_github_workflows_have_always_save_cache_and_required_inputs(self):
        wf_text = (REPO_ROOT / ".github/workflows/full_documentary.yml").read_text(encoding="utf-8")
        for needle in (
            "actions/cache/restore@v4",
            "actions/cache/save@v4",
            "if: always()",
            "v131-recovery-state",
            "business_topic:",
            "episode_pack:",
            "production_mode:",
            "previous_run_id:",
            "max_new_tts_requests:",
            "force_regenerate_audio:",
            "force_regenerate_video:",
            "concurrency:",
            "schedule:",
        ):
            self.assertIn(needle, wf_text, f"Missing '{needle}' in full_documentary.yml")

        ci_text = (REPO_ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertIn("ffmpeg", ci_text)


if __name__ == "__main__":
    unittest.main()
