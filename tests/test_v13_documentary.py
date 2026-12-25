"""Automated unit tests for BusinessStory V1.3 Full 10–15 Min Documentary Production Engine."""
import base64
import copy
import json
import math
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from engine.documentary import (
    DEFAULT_APPROVED_MODEL,
    DEFAULT_APPROVED_VOICE,
    _allocate_shot_frames,
    _split_caption_sentences,
    produce_full_documentary,
    validate_v13_episode,
)
from engine.pipeline import PipelineBlockedError

REPO_ROOT = Path(__file__).resolve().parents[1]
NOKIA_V13 = json.loads((REPO_ROOT / "episodes/nokia_v13_documentary.json").read_text(encoding="utf-8"))


def _fake_pcm_audio(seconds: float = 1.5, rate: int = 24000) -> bytes:
    n_samples = int(seconds * rate)
    samples = [int(10000 * math.sin(2 * math.pi * 240 * i / rate)) for i in range(n_samples)]
    return struct.pack(f"<{n_samples}h", *samples)


class V13DocumentaryTests(unittest.TestCase):
    def test_nokia_v13_10_chapter_spec_validates_cleanly(self):
        self.assertEqual(validate_v13_episode(NOKIA_V13), [])
        self.assertEqual(len(NOKIA_V13["chapters"]), 10)
        self.assertEqual(DEFAULT_APPROVED_VOICE, "Achird")
        self.assertEqual(DEFAULT_APPROVED_MODEL, "gemini-2.5-flash-preview-tts")
        # Confirm exact required Chapter 1 hook lines
        ch1 = NOKIA_V13["chapters"][0]["narration_display"]
        self.assertIn("एक समय था, जब mobile phone का मतलब ही Nokia हुआ करता था।", ch1)
        self.assertIn("Nokia की शुरुआत mobile phone से हुई ही नहीं थी।", ch1)

    def test_reusable_for_non_decline_company(self):
        """Section 21: Engine must support any company and not force a decline chapter."""
        amul = copy.deepcopy(NOKIA_V13)
        amul["company"] = "Amul"
        amul["has_decline"] = False
        amul["title"] = "Amul — India's Cooperative Dairy Revolution"
        # Even if a company has 9 chapters without a decline chapter, validation passes if duration is 600–900s
        amul["chapters"] = amul["chapters"][:9]
        amul["chapters"][-1]["target_seconds"] = 85
        self.assertEqual(validate_v13_episode(amul), [])

    def test_rejects_missing_story_framework_answer(self):
        bad = copy.deepcopy(NOKIA_V13)
        bad["chapters"][0]["story_framework"].pop("viewer_lesson")
        errors = validate_v13_episode(bad)
        self.assertTrue(any("story_framework.viewer_lesson" in e for e in errors))

    def test_rejects_evidence_shot_without_verified_source_label(self):
        bad = copy.deepcopy(NOKIA_V13)
        ev_shot = next(
            sh for ch in bad["chapters"] for sh in ch["shots"] if sh["template"] == "verified_evidence_card"
        )
        ev_shot["label"] = "Illustrative recreation"
        errors = validate_v13_episode(bad)
        self.assertTrue(any("Verified historical source" in e for e in errors))

    def test_allocate_shot_frames_exact_sum(self):
        shots = [{"weight": 1.3}, {"weight": 1.0}, {"weight": 1.2}, {"weight": 1.1}]
        allocated = _allocate_shot_frames(shots, 1805)
        self.assertEqual(sum(allocated), 1805)
        self.assertTrue(all(f >= 45 for f in allocated))

    def test_subtitle_splitter_breaks_long_hinglish_cleanly(self):
        chunks = _split_caption_sentences(NOKIA_V13["chapters"][0]["narration_display"])
        self.assertGreaterEqual(len(chunks), 4)
        self.assertTrue(all(len(c) > 0 for c in chunks))

    def test_produce_blocks_cleanly_without_api_key_no_robotic_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            clean_env = {"PATH": __import__("os").environ.get("PATH", "")}
            with mock.patch.dict("os.environ", clean_env, clear=True):
                with self.assertRaises(PipelineBlockedError) as ctx:
                    produce_full_documentary(
                        pack=NOKIA_V13,
                        out_dir=tmp_root / "out",
                        repo_root=tmp_root,
                        render_video=False,
                        only_chapters=["ch01_empire"],
                    )
                self.assertIn("GEMINI_API_KEY", str(ctx.exception))
                # Checkpoint preserves resume state on failure
                cp = json.loads((tmp_root / "out" / "checkpoint.json").read_text(encoding="utf-8"))
                self.assertEqual(cp["status"], "BLOCKED_RESUME_AVAILABLE")

    def test_produce_exports_all_deliverables_and_zip_with_mocked_gemini(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".env").write_text("GEMINI_API_KEY=dummy-test-key\n", encoding="utf-8")
            pcm = _fake_pcm_audio(seconds=1.6)
            fake_resp = mock.MagicMock()
            fake_resp.status_code = 200
            fake_resp.json.return_value = {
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
            clean_env = {"PATH": __import__("os").environ.get("PATH", "")}
            with mock.patch.dict("os.environ", clean_env, clear=True):
                with mock.patch("engine.tts.requests.post", return_value=fake_resp):
                    with mock.patch("engine.documentary.time.sleep"):
                        res = produce_full_documentary(
                            pack=NOKIA_V13,
                            out_dir=tmp_root / "nokia_out",
                            repo_root=tmp_root,
                            render_video=False,
                            only_chapters=["ch01_empire", "ch02_origins"],
                        )
            out_dir = tmp_root / "nokia_out"
            self.assertEqual(res["status"], "READY_FOR_MANUAL_REVIEW")
            for required_name in (
                "screenplay.md",
                "scene_timeline.json",
                "cast_registry.json",
                "assets_manifest.json",
                "evidence_ledger.md",
                "subtitles.srt",
                "youtube_titles.md",
                "youtube_description.txt",
                "chapter_timestamps.txt",
                "quality_verification_report.md",
                "checkpoint.json",
                "execution.log",
                "api_usage_and_cost_report.json",
                "nokia_deliverables_package.zip",
            ):
                self.assertTrue((out_dir / required_name).exists(), f"Missing deliverable: {required_name}")

            # Verify downloadable ZIP contains all key artifacts
            with zipfile.ZipFile(out_dir / "nokia_deliverables_package.zip", "r") as zf:
                names = set(zf.namelist())
                self.assertIn("subtitles.srt", names)
                self.assertIn("screenplay.md", names)
                self.assertIn("youtube_description.txt", names)
                self.assertIn("api_usage_and_cost_report.json", names)

            api_rep = json.loads((out_dir / "api_usage_and_cost_report.json").read_text(encoding="utf-8"))
            self.assertEqual(api_rep["voice_id"], "Achird")
            self.assertEqual(api_rep["gemini_tts_api_calls_made"], 2)
            self.assertEqual(api_rep["paid_api_calls"], 0)


if __name__ == "__main__":
    unittest.main()
