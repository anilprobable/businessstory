"""Comprehensive automated tests for BusinessStory AI Studio V1.5 Cinematic 2D Animation Engine.

Verifies (with ZERO Gemini TTS calls and ZERO paid APIs):
- Hardware & environment inspection + execution profile selection
- Model & tool evaluation catalog completeness
- Dynamic story-specific Character Bible generation & continuity hash consistency
- Character pose (8) & expression (10) schemas
- Story-specific Scene Bible & Environment engine (19 environment types)
- AI Visual Director storyboard generation (4-8s shots, 21 attributes, hybrid routing)
- Cinematic Camera System variety & repetitive-zoom rejection
- Activity-based Business Model Visualization (zero invented numbers)
- Isolated per-project workspace store, cache reuse & single-scene recovery/invalidation
- Original FFmpeg ambient soundscape synthesis (zero copyrighted audio, zero TTS)
- Streamlit V1.4.1 -> V1.5 integration bridge contract
- Real 60-second prototype preparation & continuity validation
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine.v15.business_visuals import SUPPORTED_BUSINESS_MECHANICS, plan_business_model_visuals
from engine.v15.camera_system import CAMERA_MOVEMENT_PRESETS, get_camera_preset, validate_camera_plan
from engine.v15.character_engine import (
    compute_character_continuity_hash,
    generate_story_characters,
    validate_character_bible_consistency,
)
from engine.v15.environment_engine import build_scene_bible
from engine.v15.hardware import inspect_hardware_and_environment
from engine.v15.hybrid_engines import (
    build_prototype_audio_design_plan,
    compute_scene_cache_key,
    describe_hybrid_engines,
    synthesize_original_ambient_soundscape,
)
from engine.v15.models_catalog import MODEL_AND_TOOL_CATALOG, recommend_minimum_stack
from engine.v15.project_store import PROJECT_SUBDIRS, V15ProjectStore
from engine.v15.prototype_builder import prepare_prototype_project
from engine.v15.quality_control import probe_rendered_mp4, validate_storyboard_and_continuity
from engine.v15.schemas import (
    SUPPORTED_CHARACTER_VIEWS_AND_POSES,
    SUPPORTED_ENVIRONMENT_TYPES,
    SUPPORTED_EXPRESSIONS,
)
from engine.v15.streamlit_bridge import get_streamlit_v15_capabilities
from engine.v15.visual_director import (
    build_prototype_60s_storyboard,
    direct_any_screenplay_to_storyboard,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestV15CinematicAnimationEngine(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_hardware_assessment_and_model_evaluation_catalog(self) -> None:
        hw = inspect_hardware_and_environment(REPO_ROOT)
        self.assertIn(hw.execution_profile, {"CPU_ONLY", "LOW_VRAM_GPU", "HIGH_VRAM_GPU"})
        self.assertGreaterEqual(hw.cpu_cores, 1)
        self.assertGreaterEqual(len(MODEL_AND_TOOL_CATALOG), 7)
        for m in MODEL_AND_TOOL_CATALOG:
            self.assertTrue(m.commercial_license)
            self.assertTrue(m.os_compatibility)
            self.assertTrue(m.cpu_or_low_vram_alternative)
        stack = recommend_minimum_stack(hw.execution_profile)
        self.assertIn("active_stack_now", stack)

    def test_dynamic_character_bible_consistency_and_drift_detection(self) -> None:
        chars = generate_story_characters(
            topic_prompt="Small-town Indian metal manufacturing workshop breakthrough",
            industry="Manufacturing",
        )
        self.assertGreaterEqual(len(chars), 3)
        self.assertEqual(len(SUPPORTED_EXPRESSIONS), 10)
        self.assertEqual(len(SUPPORTED_CHARACTER_VIEWS_AND_POSES), 8)

        # Unique characters for a completely different business (no permanent fixed character!)
        other_chars = generate_story_characters(
            topic_prompt="Specialty coffee chain expansion",
            industry="Retail Coffee",
        )
        self.assertNotEqual(chars[0].character_id, other_chars[0].character_id)

        scene_bible = build_scene_bible("p_test", "Small-town manufacturing workshop", "Manufacturing")
        shots = build_prototype_60s_storyboard(chars, scene_bible, allow_i2v=False)
        self.assertEqual(validate_character_bible_consistency(chars, [s.to_dict() for s in shots]), [])

        # Tampering clothing/skin breaks continuity_hash detection
        chars[0].hairstyle = "Unexpected neon mohawk"
        drift_errors = validate_character_bible_consistency(chars, [s.to_dict() for s in shots])
        self.assertTrue(any("continuity_hash mismatch" in e for e in drift_errors))
        chars[0].continuity_hash = compute_character_continuity_hash(chars[0])

    def test_environment_scene_bible_and_camera_variety_validation(self) -> None:
        self.assertEqual(len(SUPPORTED_ENVIRONMENT_TYPES), 19)
        scene_bible = build_scene_bible("p_env", "Small-town manufacturing workshop", "Manufacturing")
        self.assertGreaterEqual(len(scene_bible.environments), 4)

        self.assertEqual(len(CAMERA_MOVEMENT_PRESETS), 7)
        self.assertEqual(get_camera_preset("push_in").movement, "push_in")

        # Identical consecutive zoom shots MUST be rejected
        repetitive = [
            {"shot_id": f"s{i}", "camera_angle": "medium_shot", "camera_movement": "push_in"}
            for i in range(6)
        ]
        cam_errors = validate_camera_plan(repetitive)
        self.assertGreaterEqual(len(cam_errors), 2)

    def test_visual_director_prototype_and_generic_screenplay_routing(self) -> None:
        chars = generate_story_characters("Small-town manufacturing", "Manufacturing")
        sb = build_scene_bible("p_vd", "Small-town manufacturing", "Manufacturing")
        shots = build_prototype_60s_storyboard(chars, sb, allow_i2v=False)

        self.assertEqual(len(shots), 8)
        self.assertAlmostEqual(sum(s.duration_seconds for s in shots), 60.0, places=1)
        for sh in shots:
            self.assertTrue(4.0 <= sh.duration_seconds <= 8.0)

        qc = validate_storyboard_and_continuity(chars, sb, shots, target_duration_seconds=60.0)
        self.assertTrue(qc["passed"], f"Continuity QC failed: {qc['errors']}")
        self.assertGreaterEqual(len(qc["distinct_expressions"]), 5)
        self.assertGreaterEqual(qc["prop_interaction_shots"], 6)
        self.assertGreaterEqual(qc["character_interaction_shots"], 3)

        # Generic screenplay conversion works for arbitrary chapters
        generic_shots = direct_any_screenplay_to_storyboard(
            chapters=[
                {"id": "ch1", "title": "Origins", "target_seconds": 30, "narration_display": "Line one। Line two।"},
                {"id": "ch2", "title": "Scale", "target_seconds": 30, "narration_display": "Line three। Line four।"},
            ],
            characters=chars,
            scene_bible=sb,
        )
        self.assertGreaterEqual(len(generic_shots), 8)

    def test_business_model_visuals_and_hybrid_engine_status(self) -> None:
        self.assertEqual(len(SUPPORTED_BUSINESS_MECHANICS), 15)
        beats = plan_business_model_visuals("Small Manufacturing", is_fictional_or_hypothetical=True)
        self.assertGreaterEqual(len(beats), 5)
        self.assertTrue(all(b.is_hypothetical_example for b in beats))

        engines = describe_hybrid_engines("CPU_ONLY")
        self.assertEqual(len(engines), 3)
        self.assertTrue(engines[0].active_on_current_host)
        self.assertTrue(engines[1].active_on_current_host)
        self.assertFalse(engines[2].active_on_current_host)

    def test_project_isolation_cache_reuse_and_single_scene_recovery(self) -> None:
        store_a = V15ProjectStore(self.tmp_path, "proj_alpha")
        store_b = V15ProjectStore(self.tmp_path, "proj_beta")
        for sub in PROJECT_SUBDIRS:
            self.assertTrue((store_a.project_dir / sub).is_dir())
        self.assertNotEqual(store_a.project_dir, store_b.project_dir)

        chars = generate_story_characters("Manufacturing", "Manufacturing")
        sb = build_scene_bible("proj_alpha", "Manufacturing", "Manufacturing")
        shots = build_prototype_60s_storyboard(chars, sb)
        s1, s2 = shots[0], shots[1]
        k1 = compute_scene_cache_key(s1, "standard_cinematic")
        k2 = compute_scene_cache_key(s2, "standard_cinematic")

        clip1 = store_a.project_dir / "rendered_scenes" / "s01.mp4"
        clip2 = store_a.project_dir / "rendered_scenes" / "s02.mp4"
        clip1.write_bytes(b"mock_mp4_clip_1")
        clip2.write_bytes(b"mock_mp4_clip_2")
        store_a.record_scene_render(s1.shot_id, k1, str(clip1), approved=True)
        store_a.record_scene_render(s2.shot_id, k2, str(clip2), approved=True)

        self.assertEqual(store_a.can_reuse_cached_scene(s1.shot_id, k1), clip1)
        # Invalidate ONLY scene 1; scene 2 cache remains completely preserved!
        store_a.invalidate_single_scene(s1.shot_id)
        self.assertIsNone(store_a.can_reuse_cached_scene(s1.shot_id, k1))
        self.assertEqual(store_a.can_reuse_cached_scene(s2.shot_id, k2), clip2)
        # Project B is completely unaffected
        self.assertEqual(store_b.load_recovery_state()["scenes"], {})

    def test_original_ambient_audio_synthesis_and_streamlit_bridge(self) -> None:
        wav_path = self.tmp_path / "ambient_test.wav"
        with patch("requests.post", side_effect=AssertionError("Zero Gemini TTS or network calls allowed")):
            synthesize_original_ambient_soundscape(wav_path, duration_seconds=3.0)
        self.assertTrue(wav_path.exists())
        self.assertGreater(wav_path.stat().st_size, 10000)

        bridge = get_streamlit_v15_capabilities()
        self.assertEqual(bridge["ui_options"]["animation_style_label"], "Semi-Realistic Cinematic 2D — V1.5")
        self.assertTrue(bridge["zero_paid_api_default"])
        self.assertTrue(bridge["full_doc_generation_locked_until_prototype_approved"])

    def test_prototype_preparation_and_rendered_mp4_validation_if_present(self) -> None:
        assets_dir = REPO_ROOT / "docs" / "v15_prototype"
        bundle = prepare_prototype_project(REPO_ROOT, assets_dir, output_root=self.tmp_path)
        self.assertTrue(bundle["continuity_qc"]["passed"], f"Errors: {bundle['continuity_qc']['errors']}")
        self.assertEqual(bundle["continuity_qc"]["illustrated_assets_verified"], 8)
        self.assertTrue(Path(bundle["remotion_props_path"]).exists())

        # If the real 60s rendered prototype exists on disk, validate it with FFprobe too!
        real_mp4 = (
            REPO_ROOT
            / "output"
            / "v15_projects"
            / "v15_proto_rohan_manufacturing"
            / "final_video"
            / "v15_smalltown_entrepreneur_prototype_60s_1080p.mp4"
        )
        if real_mp4.exists():
            qc = probe_rendered_mp4(real_mp4, 1920, 1080, 30, 60.0, duration_tolerance_sec=1.2)
            self.assertTrue(qc["passed"], f"Rendered 60s MP4 QC failed: {qc}")


if __name__ == "__main__":
    unittest.main()
