"""Automated unit tests for BusinessStory V1.2 Master Upgrade (Quality Gates 1–3 & Deliverables)."""
import base64
import copy
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from engine.audio import VoiceBlockedError
from engine.preview import (
    APPROVED_PREVIEW_MODEL,
    APPROVED_PREVIEW_VOICE,
    NOKIA_PREVIEW_SHOTS,
    run_v11_cinematic_preview,
)
from engine.pipeline import PipelineBlockedError
from engine.research import (
    RESEARCH_DIMENSIONS,
    ResearchBlockedError,
    export_research_report,
    validate_research_pack,
)
from engine.screenplay import (
    export_documentary_deliverables,
    validate_screenplay_pack,
)
from engine.tts import (
    DEFAULT_AUDITION_VOICES,
    DEFAULT_V12_AUDITION_SCRIPT,
    DISABLED_ROBOTIC_ENGINES,
    GEMINI_TTS_DEFAULT_MODEL,
    diagnose_previous_narration,
    ensure_not_robotic_engine,
    resolve_gemini_api_key,
    run_v12_voice_auditions,
    synthesize_gemini_tts,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
NOKIA_RESEARCH = json.loads((REPO_ROOT / "episodes/nokia_research.json").read_text(encoding="utf-8"))
NOKIA_FULL_DOC = json.loads((REPO_ROOT / "episodes/nokia_full_documentary.json").read_text(encoding="utf-8"))


def _fake_pcm_audio(seconds: float = 1.0, rate: int = 24000) -> bytes:
    """Create a valid non-silent 16-bit mono PCM sine wave for offline unit tests."""
    import math

    n_samples = int(seconds * rate)
    samples = [int(12000 * math.sin(2 * math.pi * 220 * i / rate)) for i in range(n_samples)]
    return struct.pack(f"<{n_samples}h", *samples)


class V12VoiceAndDiagnosisTests(unittest.TestCase):
    def test_robotic_engines_permanently_disabled(self):
        for engine_name in ("espeak", "pyttsx3", "sapi5", "windows_system", "silent"):
            self.assertIn(engine_name, DISABLED_ROBOTIC_ENGINES)
            with self.assertRaises(VoiceBlockedError):
                ensure_not_robotic_engine(engine_name)

    def test_missing_api_key_reports_blocked_no_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            with mock.patch.dict("os.environ", {}, clear=True):
                key, src = resolve_gemini_api_key(tmp_root)
                self.assertIsNone(key)
                self.assertEqual(src, "missing")
                with self.assertRaises(VoiceBlockedError) as ctx:
                    synthesize_gemini_tts(
                        script=DEFAULT_V12_AUDITION_SCRIPT,
                        voice_id="Achird",
                        out_wav=tmp_root / "out.wav",
                        repo_root=tmp_root,
                    )
                self.assertIn("GEMINI_API_KEY", str(ctx.exception))
                self.assertIn("No robotic", str(ctx.exception))

    def test_gemini_quota_429_reports_exact_error_without_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".env").write_text("GEMINI_API_KEY=test-dummy-key\n", encoding="utf-8")
            fake_resp = mock.MagicMock()
            fake_resp.status_code = 429
            fake_resp.json.return_value = {
                "error": {"status": "RESOURCE_EXHAUSTED", "message": "Quota exceeded for TTS"}
            }
            fake_resp.text = "Quota exceeded"
            with mock.patch.dict("os.environ", {}, clear=True):
                with mock.patch("engine.tts.requests.post", return_value=fake_resp):
                    with self.assertRaises(VoiceBlockedError) as ctx:
                        synthesize_gemini_tts(
                            script=DEFAULT_V12_AUDITION_SCRIPT,
                            voice_id="Charon",
                            out_wav=tmp_root / "charon.wav",
                            repo_root=tmp_root,
                        )
                    self.assertIn("HTTP 429", str(ctx.exception))
                    self.assertIn("RESOURCE_EXHAUSTED", str(ctx.exception))

    def test_gemini_tts_fresh_generation_and_sha256_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            (tmp_root / ".env").write_text("GEMINI_API_KEY=test-dummy-key\n", encoding="utf-8")
            pcm = _fake_pcm_audio(seconds=1.2)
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
                with mock.patch("engine.tts.requests.post", return_value=fake_resp) as post_mock:
                    result = run_v12_voice_auditions(
                        out_dir=tmp_root / "auditions",
                        repo_root=tmp_root,
                        voices=DEFAULT_AUDITION_VOICES,
                        model=GEMINI_TTS_DEFAULT_MODEL,
                        bypass_cache=True,
                    )
            self.assertEqual(result["status"], "READY_FOR_VOICE_APPROVAL")
            self.assertEqual(len(result["samples"]), 3)
            self.assertEqual([s["voice_id"] for s in result["samples"]], ["Achird", "Charon", "Orus"])
            self.assertEqual(post_mock.call_count, 3)
            for s in result["samples"]:
                self.assertEqual(s["provider"], "gemini_tts")
                self.assertEqual(s["model"], GEMINI_TTS_DEFAULT_MODEL)
                self.assertTrue(s["fresh_verified"])
                self.assertTrue(s["cache_bypassed"])
                self.assertEqual(len(s["wav_sha256"]), 64)
                self.assertTrue(Path(s["wav_path"]).exists())
                self.assertTrue(Path(s["mp3_path"]).exists())

    def test_previous_narration_diagnosis_reports_structure(self):
        diag = diagnose_previous_narration(REPO_ROOT)
        self.assertIn("root_cause", diag)
        self.assertFalse(diag["fallback_configuration"]["robotic_fallbacks_enabled"])
        self.assertFalse(diag["fallback_configuration"]["silent_fallback_enabled"])

    def test_gate4_preview_defaults_to_approved_achird_and_blocks_without_key(self):
        self.assertEqual(APPROVED_PREVIEW_VOICE, "Achird")
        self.assertEqual(APPROVED_PREVIEW_MODEL, GEMINI_TTS_DEFAULT_MODEL)
        for shot in NOKIA_PREVIEW_SHOTS:
            self.assertTrue(shot.get("director_note"))
            self.assertTrue(shot.get("speech_text"))
        pilot = json.loads((REPO_ROOT / "episodes/nokia_pilot.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            clean_env = {"PATH": __import__("os").environ.get("PATH", "")}
            with mock.patch.dict("os.environ", clean_env, clear=True):
                with self.assertRaises(PipelineBlockedError) as ctx:
                    run_v11_cinematic_preview(
                        pack=pilot,
                        out_dir=tmp_root / "out",
                        repo_root=tmp_root,
                        render_video=False,
                    )
                self.assertIn("GEMINI_API_KEY", str(ctx.exception))


class V12ResearchAndScreenplayTests(unittest.TestCase):
    def test_nokia_research_pack_passes_quality_gate_1(self):
        self.assertEqual(validate_research_pack(NOKIA_RESEARCH), [])
        self.assertEqual(set(NOKIA_RESEARCH["dimensions"].keys()), set(RESEARCH_DIMENSIONS))
        with tempfile.TemporaryDirectory() as tmp:
            report = export_research_report(NOKIA_RESEARCH, Path(tmp))
            self.assertTrue(report.exists())
            self.assertIn("READY_FOR_RESEARCH_REVIEW", report.read_text(encoding="utf-8"))

    def test_research_gate_blocks_missing_dimension(self):
        bad = copy.deepcopy(NOKIA_RESEARCH)
        bad["dimensions"].pop("business_model")
        errors = validate_research_pack(bad)
        self.assertTrue(any("business_model" in e for e in errors))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ResearchBlockedError):
                export_research_report(bad, Path(tmp))

    def test_nokia_full_documentary_passes_quality_gate_2_and_exports_deliverables(self):
        self.assertEqual(validate_screenplay_pack(NOKIA_FULL_DOC), [])
        with tempfile.TemporaryDirectory() as tmp:
            artifacts = export_documentary_deliverables(NOKIA_FULL_DOC, Path(tmp))
            self.assertTrue(Path(artifacts["screenplay_md"]).exists())
            self.assertTrue(Path(artifacts["subtitles_srt"]).exists())
            yt = json.loads(Path(artifacts["youtube_metadata_json"]).read_text(encoding="utf-8"))
            self.assertFalse(yt["publish_enabled"])
            self.assertTrue(yt["manual_approval_required"])
            self.assertGreaterEqual(len(yt["chapters"]), 7)
            self.assertGreaterEqual(yt["duration_planned_seconds"], 600)
            self.assertLessEqual(yt["duration_planned_seconds"], 900)

    def test_screenplay_blocks_unjustified_static_character_hold(self):
        bad = copy.deepcopy(NOKIA_FULL_DOC)
        # Remove justification on a 45s character shot
        bad["shots"][3].pop("hold_justification")
        errors = validate_screenplay_pack(bad)
        self.assertTrue(any("hold_justification" in e for e in errors))

    def test_screenplay_enforces_evidence_vs_recreation_labels(self):
        bad = copy.deepcopy(NOKIA_FULL_DOC)
        evidence_shot = next(s for s in bad["shots"] if s["visual_kind"] == "verified_evidence")
        evidence_shot["label"] = "Illustrative recreation"
        errors = validate_screenplay_pack(bad)
        self.assertTrue(any("Verified historical source" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
