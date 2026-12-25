"""Unit tests for V1.1 Casting Agent, Audio Gate, and Verification Pipeline."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from engine.audio import (
    DEFAULT_VOICE,
    VoiceBlockedError,
    get_speech_text,
    synthesize_or_load_narration,
    voice_cache_key,
)
from engine.casting import (
    REQUIRED_RIG_LAYERS,
    build_cast_registry,
    make_continuity_id,
    validate_cast_continuity,
)
from engine.pipeline import (
    PipelineBlockedError,
    compute_audition_duration,
    verify_rendered_mp4,
)
from engine.preview import (
    NOKIA_PREVIEW_SHOTS,
    PREVIEW_MAX_SECONDS,
    PREVIEW_MIN_SECONDS,
    verify_preview_mp4,
)

PACK = json.loads(
    (Path(__file__).resolve().parents[1] / "episodes/nokia_pilot.json").read_text(encoding="utf-8")
)


class V11CastingTests(unittest.TestCase):
    def test_episode_specific_cast_registry(self):
        registry = build_cast_registry(PACK)
        self.assertFalse(registry["permanent_host"])
        self.assertEqual(registry["character_policy"], "episode_specific")
        self.assertEqual(len(registry["cast"]), 3)
        self.assertEqual(validate_cast_continuity(PACK, registry), [])

        worker = next(c for c in registry["cast"] if c["id"] == "mill_worker")
        self.assertEqual(worker["portrayal"], "fictional_composite")
        self.assertTrue(worker["requires_recreation_label"])
        self.assertEqual(worker["lip_sync_policy"], "disabled_for_offscreen_narration")
        self.assertEqual(tuple(worker["rig_layers"]), REQUIRED_RIG_LAYERS)
        self.assertGreaterEqual(len(worker["expression_sheet"]), 4)
        self.assertTrue(worker["reference_sources"])
        self.assertEqual(worker["scene_assignments"][0]["scene_id"], "origin")

    def test_continuity_ids_do_not_reuse_across_episodes(self):
        id_a = make_continuity_id("Nokia Story", "mill_worker", "1860s Finland")
        id_b = make_continuity_id("Another Factory Story", "mill_worker", "1860s Finland")
        self.assertNotEqual(id_a, id_b)

    def test_real_person_blocked_without_evidence_approval(self):
        registry = build_cast_registry(PACK)
        registry["cast"][0]["portrayal"] = "historical_person"
        registry["cast"][0]["evidence_approval_status"] = "pending"
        errors = validate_cast_continuity(PACK, registry)
        self.assertTrue(any("evidence-based operator approval" in e for e in errors))

    def test_missing_rig_layer_detected(self):
        registry = build_cast_registry(PACK)
        registry["cast"][0]["rig_layers"] = ["head_base"]
        errors = validate_cast_continuity(PACK, registry)
        self.assertTrue(any("missing independent 2D rig layers" in e for e in errors))

    def test_missing_recreation_label_on_fictional_character_detected(self):
        registry = build_cast_registry(PACK)
        registry["cast"][0]["scene_assignments"][0]["label"] = ""
        errors = validate_cast_continuity(PACK, registry)
        self.assertTrue(any("Illustrative recreation" in e for e in errors))


class V11AudioAndPipelineTests(unittest.TestCase):
    def test_hinglish_speech_mapping_for_nokia_origin(self):
        narration = PACK["scenes"][1]["narration"]
        speech = get_speech_text(narration)
        self.assertIn("Nokia", speech)
        self.assertIn("wood pulp mill", speech)
        self.assertIn("mobile technology", speech)
        # Devanagari script mapped for natural hi-IN neural pronunciation
        self.assertIn("शुरुआत", speech)

    def test_voice_cache_key_deterministic(self):
        k1 = voice_cache_key(DEFAULT_VOICE, "test", "-6%", "-2Hz")
        k2 = voice_cache_key(DEFAULT_VOICE, "test", "-6%", "-2Hz")
        k3 = voice_cache_key("hi-IN-SwaraNeural", "test", "-6%", "-2Hz")
        self.assertEqual(k1, k2)
        self.assertNotEqual(k1, k3)

    def test_unsupported_voice_blocks_without_robotic_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(VoiceBlockedError):
                synthesize_or_load_narration(
                    narration="Test narration",
                    cache_dir=Path(tmp),
                    voice="sapi5-robotic-voice",
                )

    def test_missing_operator_audio_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(VoiceBlockedError):
                synthesize_or_load_narration(
                    narration="Test narration",
                    cache_dir=Path(tmp),
                    provided_audio_file=Path(tmp) / "does_not_exist.wav",
                )

    def test_network_failure_blocks_without_silent_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch("engine.audio._synthesize_edge_tts", side_effect=OSError("offline")):
                with self.assertRaises(VoiceBlockedError) as ctx:
                    synthesize_or_load_narration(
                        narration="Test offline narration",
                        cache_dir=Path(tmp),
                        voice=DEFAULT_VOICE,
                    )
                self.assertIn("No robotic or silent fallback", str(ctx.exception))

    def test_audition_duration_window_10_to_15s(self):
        self.assertEqual(compute_audition_duration(6.0), 12.0)
        self.assertEqual(compute_audition_duration(9.5), 12.5)
        self.assertLessEqual(compute_audition_duration(13.8), 15.0)
        with self.assertRaises(PipelineBlockedError):
            compute_audition_duration(16.2)

    def test_verify_rendered_mp4_rejects_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(PipelineBlockedError):
                verify_rendered_mp4(Path(tmp) / "missing.mp4")

    def test_multishot_preview_storyboard_variety_and_grounding(self):
        self.assertGreaterEqual(len(NOKIA_PREVIEW_SHOTS), 6)
        shot_types = {s["shot_type"] for s in NOKIA_PREVIEW_SHOTS}
        self.assertTrue({"wide_establishing", "object_closeup", "medium_action", "character_closeup"}.issubset(shot_types))
        rates = {s["voice_rate"] for s in NOKIA_PREVIEW_SHOTS}
        self.assertGreaterEqual(len(rates), 4)
        valid_claims = {c["id"] for c in PACK["claims"]}
        valid_chars = {c["id"] for c in PACK["characters"]}
        for shot in NOKIA_PREVIEW_SHOTS:
            self.assertEqual(shot["label"], "Illustrative recreation")
            self.assertTrue(set(shot["claim_ids"]).issubset(valid_claims))
            self.assertTrue(set(shot["character_ids"]).issubset(valid_chars))
        self.assertEqual((PREVIEW_MIN_SECONDS, PREVIEW_MAX_SECONDS), (30.0, 60.0))

    def test_verify_preview_mp4_rejects_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(PipelineBlockedError):
                verify_preview_mp4(Path(tmp) / "missing_preview.mp4")


if __name__ == "__main__":
    unittest.main()
