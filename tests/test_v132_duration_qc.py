"""Regression tests for V1.3.2 duration tolerance, pre-render duration check, A/V sync & QC_ONLY mode."""
import json
import re
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from engine.documentary import (
    DOC_ACCEPTABLE_MAX_SECONDS,
    DOC_ACCEPTABLE_MIN_SECONDS,
    DOC_MAX_SECONDS,
    DOC_MIN_SECONDS,
    evaluate_duration_bounds,
    produce_full_documentary,
    validate_pre_render_narration_duration,
    verify_full_documentary_mp4,
)
from engine.pipeline import PipelineBlockedError
from engine.quota import ALLOWED_PRODUCTION_MODES, ProductionConfig

REPO_ROOT = Path(__file__).resolve().parents[1]
NOKIA_V13 = json.loads((REPO_ROOT / "episodes/nokia_v13_documentary.json").read_text(encoding="utf-8"))


def _make_test_mp4(
    path: Path,
    video_seconds: float = 4.0,
    audio_seconds: float | None = None,
    resolution: str = "1920x1080",
    silent: bool = False,
) -> Path:
    a_sec = video_seconds if audio_seconds is None else audio_seconds
    audio_src = (
        f"anullsrc=r=48000:cl=stereo:d={a_sec}"
        if silent
        else f"sine=frequency=440:duration={a_sec}:sample_rate=48000"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"color=c=0x1e3a5f:s={resolution}:d={video_seconds}:r=30",
            "-f", "lavfi", "-i", audio_src,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            str(path),
        ],
        check=True,
        capture_output=True,
    )
    return path


class V132DurationToleranceAndQCOnlyTests(unittest.TestCase):
    def test_duration_bounds_preferred_tolerance_and_blocked(self):
        self.assertEqual(
            (DOC_MIN_SECONDS, DOC_MAX_SECONDS, DOC_ACCEPTABLE_MIN_SECONDS, DOC_ACCEPTABLE_MAX_SECONDS),
            (600.0, 900.0, 540.0, 960.0),
        )

        # Within preferred range (600-900s): clean pass, 0 warnings
        for sec in (600.0, 745.5, 900.0):
            res = evaluate_duration_bounds(sec)
            self.assertTrue(res["passed"], f"Expected {sec}s to pass")
            self.assertEqual(res["status"], "WITHIN_PREFERRED_RANGE")
            self.assertEqual(res["warnings"], [])
            self.assertEqual(res["failures"], [])

        # Within acceptable tolerance (540-599.99s & 900.01-960s), including Nokia's 559.63s: pass with WARNING
        for sec in (540.0, 559.63, 599.9, 900.1, 960.0):
            res = evaluate_duration_bounds(sec)
            self.assertTrue(res["passed"], f"Expected tolerance {sec}s to pass with warning")
            self.assertEqual(res["status"], "WARNING_WITHIN_TOLERANCE")
            self.assertEqual(len(res["warnings"]), 1)
            self.assertEqual(res["failures"], [])

        # Outside acceptable tolerance (<540s or >960s): blocked
        for sec in (539.9, 960.1, 120.0):
            res = evaluate_duration_bounds(sec)
            self.assertFalse(res["passed"], f"Expected {sec}s to fail")
            self.assertEqual(res["status"], "OUTSIDE_ACCEPTABLE_RANGE")
            self.assertEqual(len(res["failures"]), 1)

    def test_configurable_duration_thresholds_and_validation(self):
        self.assertIn("QC_ONLY", ALLOWED_PRODUCTION_MODES)
        env = {
            "PRODUCTION_MODE": "QC_ONLY",
            "PREFERRED_MIN_DURATION_SECONDS": "580",
            "PREFERRED_MAX_DURATION_SECONDS": "880",
            "ACCEPTABLE_MIN_DURATION_SECONDS": "520",
            "ACCEPTABLE_MAX_DURATION_SECONDS": "940",
        }
        with mock.patch.dict("os.environ", env, clear=False):
            cfg = ProductionConfig.from_env()
        self.assertEqual(cfg.mode, "QC_ONLY")
        self.assertEqual(cfg.preferred_min_duration_seconds, 580.0)
        self.assertEqual(cfg.preferred_max_duration_seconds, 880.0)
        self.assertEqual(cfg.acceptable_min_duration_seconds, 520.0)
        self.assertEqual(cfg.acceptable_max_duration_seconds, 940.0)

        # Reject invalid threshold ordering
        with self.assertRaises(ValueError):
            ProductionConfig(acceptable_min_duration_seconds=650.0, preferred_min_duration_seconds=600.0)
        with self.assertRaises(ValueError):
            ProductionConfig(preferred_max_duration_seconds=980.0, acceptable_max_duration_seconds=960.0)

    def test_pre_render_narration_duration_validation_warns_and_blocks_before_render(self):
        cfg = ProductionConfig(mode="RENDER_ONLY")
        chapters = NOKIA_V13["chapters"]
        # 10 chapters * (0.55 + 54.56 + 0.85) = 559.60s -> WARNING_WITHIN_TOLERANCE (passes!)
        audio_warn = {ch["id"]: {"duration_seconds": 54.56} for ch in chapters}
        warn_res = validate_pre_render_narration_duration(audio_warn, chapters, cfg)
        self.assertTrue(warn_res["passed"])
        self.assertEqual(warn_res["status"], "WARNING_WITHIN_TOLERANCE")
        self.assertEqual(len(warn_res["warnings"]), 1)

        # 10 chapters * (0.55 + 30.0 + 0.85) = 314.0s -> OUTSIDE_ACCEPTABLE_RANGE (blocks BEFORE Remotion!)
        audio_short = {ch["id"]: {"duration_seconds": 30.0} for ch in chapters}
        short_res = validate_pre_render_narration_duration(audio_short, chapters, cfg)
        self.assertFalse(short_res["passed"])
        self.assertEqual(short_res["status"], "OUTSIDE_ACCEPTABLE_RANGE")

        # Verify produce_full_documentary blocks before calling Remotion when pre-render duration is outside acceptable
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            out_dir = tmp_root / "out"
            fake_lookup = (tmp_root / "fake.wav", {"duration_seconds": 25.0, "sha256": "abc123"})
            with mock.patch("engine.recovery.RecoveryStore.lookup_verified_audio", return_value=fake_lookup):
                with mock.patch("engine.documentary._render_remotion_video") as render_mock:
                    with self.assertRaises(PipelineBlockedError) as ctx:
                        produce_full_documentary(
                            pack=NOKIA_V13,
                            out_dir=out_dir,
                            repo_root=tmp_root,
                            config=ProductionConfig(mode="RENDER_ONLY"),
                        )
            self.assertIn("Pre-render narration duration check BLOCKED", str(ctx.exception))
            render_mock.assert_not_called()
            self.assertTrue((out_dir / "pre_render_duration_check.json").exists())

    def test_strict_qc_checks_still_fail_desync_silence_and_bad_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)

            # 1) A/V sync drift > 1.5s MUST FAIL even when duration is within tolerance
            desync_mp4 = _make_test_mp4(tmp_dir / "desync.mp4", video_seconds=5.0, audio_seconds=2.0)
            res_desync = verify_full_documentary_mp4(
                desync_mp4,
                enforce_full_duration=True,
                preferred_min=6.0,
                preferred_max=10.0,
                acceptable_min=4.0,
                acceptable_max=12.0,
            )
            self.assertFalse(res_desync["passed"])
            self.assertTrue(any("synchronization drift" in f for f in res_desync["failures"]))

            # 2) Silent audio MUST FAIL
            silent_mp4 = _make_test_mp4(tmp_dir / "silent.mp4", video_seconds=4.0, silent=True)
            res_silent = verify_full_documentary_mp4(
                silent_mp4,
                enforce_full_duration=True,
                preferred_min=3.0,
                preferred_max=6.0,
                acceptable_min=2.0,
                acceptable_max=8.0,
            )
            self.assertFalse(res_silent["passed"])
            self.assertTrue(any("too quiet or silent" in f for f in res_silent["failures"]))

            # 3) Wrong resolution MUST FAIL
            hd720_mp4 = _make_test_mp4(tmp_dir / "720p.mp4", video_seconds=4.0, resolution="1280x720")
            res_720 = verify_full_documentary_mp4(
                hd720_mp4,
                enforce_full_duration=True,
                preferred_min=3.0,
                preferred_max=6.0,
                acceptable_min=2.0,
                acceptable_max=8.0,
            )
            self.assertFalse(res_720["passed"])
            self.assertTrue(any("Expected 1920x1080" in f for f in res_720["failures"]))

    def test_qc_only_mode_passes_tolerance_warning_with_zero_api_and_zero_renders(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            out_dir = tmp_root / "deliverables"
            out_dir.mkdir(parents=True)
            existing_mp4 = _make_test_mp4(out_dir / "nokia_documentary_1080p.mp4", video_seconds=5.0)
            # Simulate existing deliverables already present from previous run
            (out_dir / "subtitles.srt").write_text("1\n00:00:00,000 --> 00:00:02,000\nNokia\n", encoding="utf-8")
            (out_dir / "youtube_thumbnail.png").write_bytes(b"PNGDATA")

            # Set preferred=6-10s, acceptable=4-12s so 5.0s mirrors Nokia's 559.63s (below preferred, inside tolerance)
            cfg = ProductionConfig(
                mode="QC_ONLY",
                preferred_min_duration_seconds=6.0,
                preferred_max_duration_seconds=10.0,
                acceptable_min_duration_seconds=4.0,
                acceptable_max_duration_seconds=12.0,
            )
            with mock.patch("engine.tts.requests.post") as tts_mock:
                with mock.patch("engine.documentary._render_remotion_video") as render_mock:
                    result = produce_full_documentary(
                        pack=NOKIA_V13,
                        out_dir=out_dir,
                        repo_root=tmp_root,
                        config=cfg,
                    )

            tts_mock.assert_not_called()
            render_mock.assert_not_called()
            self.assertEqual(result["status"], "READY_FOR_MANUAL_REVIEW")
            self.assertEqual(result["verification"]["duration_status"], "WARNING_WITHIN_TOLERANCE")
            self.assertEqual(len(result["warnings"]), 1)
            self.assertEqual(result["api_report"]["gemini_tts_api_calls_made"], 0)
            self.assertEqual(result["api_report"]["paid_api_calls"], 0)

            # Verify existing deliverables preserved & packaged into ZIP alongside updated QC report
            self.assertTrue((out_dir / "subtitles.srt").exists())
            self.assertTrue((out_dir / "youtube_thumbnail.png").exists())
            qc_md = (out_dir / "quality_verification_report.md").read_text(encoding="utf-8")
            self.assertIn("WARNING_WITHIN_TOLERANCE", qc_md)
            self.assertIn("READY_FOR_MANUAL_REVIEW", qc_md)
            cp = json.loads((out_dir / "checkpoint.json").read_text(encoding="utf-8"))
            self.assertEqual(cp["status"], "READY_FOR_MANUAL_REVIEW")
            self.assertEqual(cp["mode"], "QC_ONLY")
            state = json.loads((out_dir / "recovery_state" / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["status"], "READY_FOR_MANUAL_REVIEW")

            zip_path = Path(result["zip_package"])
            self.assertTrue(zip_path.exists())
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
            self.assertIn("nokia_documentary_1080p.mp4", names)
            self.assertIn("subtitles.srt", names)
            self.assertIn("quality_verification_report.md", names)
            self.assertIn("verification.json", names)

            # Verify QC_ONLY still blocks when outside acceptable range
            strict_cfg = ProductionConfig(
                mode="QC_ONLY",
                preferred_min_duration_seconds=600.0,
                preferred_max_duration_seconds=900.0,
                acceptable_min_duration_seconds=540.0,
                acceptable_max_duration_seconds=960.0,
            )
            with self.assertRaises(PipelineBlockedError):
                produce_full_documentary(
                    pack=NOKIA_V13,
                    out_dir=out_dir,
                    repo_root=tmp_root,
                    config=strict_cfg,
                )

    def test_qc_only_blocks_cleanly_when_mp4_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            with self.assertRaises(PipelineBlockedError) as ctx:
                produce_full_documentary(
                    pack=NOKIA_V13,
                    out_dir=tmp_root / "empty_out",
                    repo_root=tmp_root,
                    config=ProductionConfig(mode="QC_ONLY"),
                )
            self.assertIn("QC_ONLY mode could not locate", str(ctx.exception))

    def test_workflow_supports_qc_only_and_respects_github_10_input_limit(self):
        wf_text = (REPO_ROOT / ".github/workflows/full_documentary.yml").read_text(encoding="utf-8")
        for needle in (
            "- QC_ONLY",
            "preferred_duration_range:",
            "acceptable_duration_range:",
            "--preferred-min-duration",
            "--acceptable-min-duration",
        ):
            self.assertIn(needle, wf_text, f"Missing '{needle}' in full_documentary.yml")

        # Count top-level workflow_dispatch inputs (6-space indented keys under inputs:)
        inputs_section = wf_text.split("workflow_dispatch:\n    inputs:\n", 1)[1].split("  #", 1)[0]
        input_keys = re.findall(r"^      ([a-z0-9_]+):$", inputs_section, flags=re.MULTILINE)
        self.assertLessEqual(len(input_keys), 10, f"GitHub Actions allows max 10 workflow_dispatch inputs, got {len(input_keys)}: {input_keys}")


if __name__ == "__main__":
    unittest.main()
