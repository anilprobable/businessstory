"""Comprehensive offline automated test suite for BusinessStory AI Studio V1.4.1.

Tests across multiple diverse topics (NOT only Nokia) with ZERO Gemini TTS API calls
and ZERO full documentary rendering:
- Amul company history
- D-Mart business model
- Cloud kitchen business idea
- Indian startup success story
- Fictional tea stall entrepreneur story
- Plus Nokia V1.3.1 backward compatibility, recovery, multi-provider TTS,
  audio upload validation, V1.5 animation specs, output validation, auth,
  secret protection, and real Streamlit AppTest navigation across all 10 pages.
"""
from __future__ import annotations

import io
import json
import math
import os
import struct
import tempfile
import unittest
import wave
import zipfile
from pathlib import Path
from unittest.mock import patch

from dashboard.components.layout import NAV_ITEMS
from dashboard.config.settings import (
    APPROVED_TTS_MODEL,
    APPROVED_VOICE,
    REPO_ROOT,
    AppMode,
    load_app_config,
)
from dashboard.models.schemas import (
    ALL_PRODUCTION_STATES,
    PIPELINE_STAGES,
    ProductionJob,
    ProductionState,
)
from dashboard.services.animation_providers import build_v15_scene_contract, is_style_implemented, list_animation_styles
from dashboard.services.auth_service import hash_passphrase
from dashboard.services.github_service import GitHubControlPlaneError
from dashboard.services.logging_service import DashboardLogger, scrub_secrets
from dashboard.services.project_service import DashboardProjectService, DuplicateSubmissionError
from dashboard.services.quota_service import (
    estimate_production_requirements,
    plan_future_narration_batching,
)
from dashboard.services.story_director import detect_video_category
from dashboard.services.tts_providers import (
    AzureNeuralTTSProvider,
    LOCAL_TTS_MODEL_EVALUATION,
    apply_pronunciation_dict,
    validate_uploaded_audio_bytes,
)
from dashboard.services.validation_service import (
    ValidationError,
    validate_project_creation,
    validate_workflow_dispatch_inputs,
)
from engine.documentary import validate_v13_episode


def _make_demo_service(tmp_dir: Path) -> DashboardProjectService:
    cfg = load_app_config(
        env={
            "BUSINESSSTORY_DASHBOARD_MODE": "DEMO",
            "BUSINESSSTORY_DASHBOARD_DB": str(tmp_dir / "test_dashboard.db"),
            "BUSINESSSTORY_PROJECTS_ROOT": str(tmp_dir / "projects"),
        },
        secrets={},
    )
    return DashboardProjectService(config=cfg)


def _generate_wav_bytes(duration_sec: float = 2.0, freq_hz: float = 220.0, silent: bool = False) -> bytes:
    sample_rate = 24000
    nframes = int(sample_rate * duration_sec)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        amp = 0 if silent else 10000
        samples = [
            int(amp * math.sin(2.0 * math.pi * freq_hz * i / sample_rate))
            for i in range(nframes)
        ]
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return buf.getvalue()


def _valid_wizard_payload(**overrides) -> dict:
    base = {
        "topic_prompt": "How Reliance built scale infrastructure in India",
        "company": "Reliance",
        "industry": "Energy & Digital Telecom",
        "country": "India",
        "title": "Reliance — Building Scale Infrastructure in India",
        "video_category": "Company history",
        "background_notes": "Backward integration across petrochemicals, retail, and Jio.",
        "research_instructions": "Use official Reliance Industries annual reports.",
        "duration_bucket": "10–15 minutes",
        "language": "Hinglish",
        "research_depth": "Deep Evidence-First (17 Dimensions — Recommended)",
        "narration_style": "Natural male Indian business storyteller",
        "animation_style": "Classic documentary — existing engine",
        "video_format": "YouTube landscape — 16:9",
        "resolution": "1080p production",
        "zero_paid_api": True,
        "tts_provider": "gemini_tts",
        "approved_voice": APPROVED_VOICE,
        "approved_tts_model": APPROVED_TTS_MODEL,
    }
    base.update(overrides)
    return base


class TestBusinessStoryDashboardV141(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.service = _make_demo_service(self.tmp_path)
        self.session = self.service.auth.default_session()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # 1. Dashboard startup + 2. Navigation across all 10 V1.4.1 pages (real Streamlit AppTest)
    def test_dashboard_startup_and_navigation_all_10_modules(self) -> None:
        from streamlit.testing.v1 import AppTest

        app_file = str(REPO_ROOT / "dashboard" / "app.py")
        with patch.dict(
            os.environ,
            {
                "BUSINESSSTORY_DASHBOARD_MODE": "DEMO",
                "BUSINESSSTORY_DASHBOARD_DB": str(self.tmp_path / "apptest.db"),
                "BUSINESSSTORY_PROJECTS_ROOT": str(self.tmp_path / "apptest_projects"),
            },
            clear=False,
        ):
            at = AppTest.from_file(app_file, default_timeout=25)
            at.run()
            self.assertFalse(at.exception, f"Startup failed: {at.exception}")

            nav_radio = at.sidebar.radio[0]
            self.assertEqual(len(nav_radio.options), 10)
            expected_names = [name for name, _ in NAV_ITEMS]
            for name in expected_names:
                self.assertTrue(
                    any(name in opt for opt in nav_radio.options),
                    f"Missing sidebar module: {name}",
                )

            for option in nav_radio.options:
                nav_radio.set_value(option).run()
                self.assertFalse(at.exception, f"Page '{option}' raised exception: {at.exception}")

    # 3. Universal multi-topic dynamic project creation, category detection & real V1.3.1 schema validation
    def test_universal_multi_topic_creation_and_v131_episode_schema_validation(self) -> None:
        topics = [
            ("How Amul became a major dairy brand", "Amul", "Company history", "factual", False),
            ("How D-Mart makes money", "D-Mart", "Business model explained", "factual", False),
            ("How an ordinary person can start a cloud kitchen", "Cloud Kitchen", "Business idea explained", "business_idea_hypothetical", False),
            ("Indian startup success story: how a bootstrapped fintech scaled globally", "Razorpay-Style Startup", "Startup journey", "factual", False),
            ("How a small tea stall can grow into a national brand — fictional entrepreneurial story", "Chai Entrepreneur", "Fictional entrepreneurial story", "fictional", False),
        ]

        seen_ids: set[str] = set()
        seen_workspaces: set[str] = set()

        with patch("requests.post", side_effect=AssertionError("Zero external API calls allowed")):
            for prompt, company, expected_cat, expected_nature, expected_decline in topics:
                detected = detect_video_category(prompt, company)
                self.assertEqual(detected, expected_cat, f"Category mismatch for '{prompt}'")

                proj, ws = self.service.create_universal_project(
                    {
                        "topic_prompt": prompt,
                        "company": company,
                        "country": "India",
                        "video_category": "Auto-detect",
                        "duration_bucket": "10–15 minutes",
                        "language": "Hinglish",
                        "narration_style": "Natural male Indian business storyteller",
                        "animation_style": "Classic documentary — existing engine",
                        "video_format": "YouTube landscape — 16:9",
                        "resolution": "1080p production",
                        "zero_paid_api": True,
                        "tts_provider": "gemini_tts",
                        "approved_voice": APPROVED_VOICE,
                        "approved_tts_model": APPROVED_TTS_MODEL,
                    },
                    self.session,
                )

                # Unique project ID & isolated directory (never uses Nokia's pack!)
                self.assertNotIn(proj.project_id, seen_ids)
                seen_ids.add(proj.project_id)
                self.assertNotIn(ws["workspace_dir"], seen_workspaces)
                seen_workspaces.add(ws["workspace_dir"])
                self.assertNotIn("nokia_v13_documentary.json", proj.episode_pack_path)
                self.assertEqual(proj.video_category, expected_cat)
                self.assertEqual(proj.content_nature, expected_nature)
                self.assertEqual(proj.has_decline, expected_decline)
                self.assertEqual(len(proj.research_dimensions), 17)

                # Episode pack file exists on disk and passes REAL V1.3.1 engine validator!
                ep_file = Path(ws["episode_pack_path"])
                self.assertTrue(ep_file.exists())
                ep_json = json.loads(ep_file.read_text(encoding="utf-8"))
                self.assertEqual(ep_json["project_id"], proj.project_id)
                v13_errors = validate_v13_episode(ep_json)
                self.assertEqual(v13_errors, [], f"V1.3.1 schema errors for '{company}': {v13_errors}")

    # 4. Research Studio evidence handling, source attachment & approval
    def test_research_studio_dimensions_and_source_verification(self) -> None:
        proj, _ = self.service.create_universal_project(
            _valid_wizard_payload(
                topic_prompt="How D-Mart makes money",
                company="D-Mart",
                video_category="Auto-detect",
            ),
            self.session,
        )
        self.assertEqual(len(proj.research_dimensions), 17)
        self.assertFalse(proj.research_approved)

        updated = self.service.add_research_source(
            proj.project_id,
            title="SEBI Filing Reference",
            publisher="SEBI",
            url="https://www.sebi.gov.in/",
            session=self.session,
        )
        self.assertTrue(any(s["url"] == "https://www.sebi.gov.in/" for s in updated.sources))

        # Invalid HTTP (non-HTTPS) source rejected
        with self.assertRaises(ValidationError):
            self.service.add_research_source(proj.project_id, "Bad", "Bad", "http://insecure.example.com", self.session)

        approved = self.service.approve_research(proj.project_id, self.session)
        self.assertTrue(approved.research_approved)

    # 5. Multi-Provider TTS Architecture & User Audio Upload Validation
    def test_multi_provider_tts_and_audio_upload_validation(self) -> None:
        descriptors = self.service.tts_registry.list_descriptors(self.service.config)
        provider_ids = {d.provider_id for d in descriptors}
        self.assertEqual(provider_ids, {"gemini_tts", "azure_neural_tts", "local_open_source", "user_uploaded"})

        # Azure SSML helper & pronunciation dictionary work offline
        ssml = AzureNeuralTTSProvider.build_hinglish_ssml("D-Mart ka model", voice_id="hi-IN-MadhurNeural", speed=1.05)
        self.assertIn("hi-IN-MadhurNeural", ssml)
        self.assertIn("+5%", ssml)
        self.assertEqual(apply_pronunciation_dict("D-Mart EBITDA", {"D-Mart": "डी-मार्ट", "EBITDA": "ईबिटडा"}), "डी-मार्ट ईबिटडा")

        # Local open-source evaluation covers AI4Bharat Indic Parler-TTS with Apache-2.0 license
        self.assertTrue(any("indic-parler-tts" in m["model_id"] for m in LOCAL_TTS_MODEL_EVALUATION))

        # Provider D: valid non-silent WAV passes; silent WAV is rejected!
        good_wav = _generate_wav_bytes(duration_sec=2.0, silent=False)
        good_res = validate_uploaded_audio_bytes("ch01_good.wav", good_wav)
        self.assertTrue(good_res["valid"], f"Expected valid WAV: {good_res}")
        self.assertGreaterEqual(good_res["duration_seconds"], 1.9)

        silent_wav = _generate_wav_bytes(duration_sec=2.0, silent=True)
        silent_res = validate_uploaded_audio_bytes("ch01_silent.wav", silent_wav)
        self.assertFalse(silent_res["valid"])

        proj, _ = self.service.create_universal_project(_valid_wizard_payload(company="Amul Voice Test"), self.session)
        attached = self.service.register_uploaded_audio(
            proj.project_id,
            target_scope=proj.chapters[0]["id"],
            filename="ch01_good.wav",
            raw_bytes=good_wav,
            session=self.session,
        )
        self.assertTrue(Path(attached["stored_path"]).exists())
        reloaded = self.service.get_project(proj.project_id)
        self.assertEqual(reloaded.tts_provider, "user_uploaded")
        self.assertEqual(reloaded.chapters[0]["audio_status"], "VERIFIED_CACHED")

        # Robotic voice rejected
        with self.assertRaises(ValidationError):
            self.service.save_voice_settings(
                project_id=proj.project_id,
                tts_provider="gemini_tts",
                voice_id="espeak",
                model_id=APPROVED_TTS_MODEL,
                language="Hinglish",
                tone="Natural male Indian business storyteller",
                speed=1.0,
                pronunciation_dict={},
                approve=True,
                session=self.session,
            )

    # 6. Form & workflow parameter validation (blocks shell injection, path traversal, paid API, robotic voice)
    def test_form_and_workflow_validation_blocks_unsafe_or_unsupported_inputs(self) -> None:
        bad_payload = _valid_wizard_payload(
            company="Nokia; rm -rf /",
            zero_paid_api=False,
            approved_voice="espeak",
            resolution="8K Unsupported",
            reference_urls=["http://not-https.example.com"],
        )
        errors = validate_project_creation(bad_payload)
        self.assertGreaterEqual(len(errors), 5)

        with self.assertRaises(ValidationError):
            validate_workflow_dispatch_inputs(
                {
                    "business_topic": "Nokia $(cat /etc/passwd)",
                    "episode_pack": "../../secrets.json",
                    "production_mode": "DROP_TABLE",
                    "previous_run_id": "123;echo hi",
                    "max_new_tts_requests": 99,
                    "enable_paid_api": True,
                    "enable_robotic_fallback": True,
                }
            )

        # Isolated custom project path passes validation
        clean_custom = validate_workflow_dispatch_inputs(
            {
                "business_topic": "D-Mart",
                "episode_pack": "dashboard/data/projects/proj_dmart_123456/episode_pack.json",
                "production_mode": "RESUME",
                "previous_run_id": "",
                "max_new_tts_requests": 5,
            }
        )
        self.assertEqual(clean_custom["production_mode"], "RESUME")

    # 7. Screenplay editing, scene regeneration & chapter reordering (ZERO AI calls)
    def test_screenplay_editing_scene_regen_and_reordering_zero_network_calls(self) -> None:
        nokia = self.service.get_project("proj_nokia_v131")
        self.assertIsNotNone(nokia)
        first_ch = nokia.chapters[0]

        with patch("requests.post", side_effect=AssertionError("AI/network call forbidden during editing")):
            updated = self.service.save_chapter_edit(
                project_id=nokia.project_id,
                chapter_id=first_ch["id"],
                title="Chapter 1 — Mobile Empire (Edited Hinglish)",
                narration_display="एक समय था जब mobile phone का मतलब ही Nokia हुआ करता था — यह edited Hinglish draft है।",
                visual_description="Updated painterly wide establishing sequence with Nokia timeline",
                target_seconds=64,
                emotional_direction="Warm curious tone",
                story_framework={"what_happened": "Edited milestone summary"},
                character_ids=["mobile_engineer"],
                claim_ids=["c1", "c3"],
                session=self.session,
            )
            self.assertEqual(updated.chapters[0]["title"], "Chapter 1 — Mobile Empire (Edited Hinglish)")

            # Individual scene regeneration (Storyboard Studio)
            first_shot = updated.chapters[0]["shots"][0]
            sc_updated = self.service.regenerate_scene_spec(
                project_id=nokia.project_id,
                chapter_id=first_ch["id"],
                shot_id=first_shot["id"],
                camera_angle="Slow dramatic low-angle push-in",
                lighting="Warm golden rim lighting",
                animation_instruction="Layered 2D parallax with dust motes",
                session=self.session,
            )
            self.assertEqual(sc_updated.chapters[0]["shots"][0]["camera_angle"], "Slow dramatic low-angle push-in")

            # Reorder first two chapters
            ids = [c["id"] for c in sc_updated.chapters]
            swapped = [ids[1], ids[0], *ids[2:]]
            reordered = self.service.reorder_chapters(nokia.project_id, swapped, self.session)
            self.assertEqual(reordered.chapters[0]["id"], ids[1])
            self.assertEqual(reordered.chapters[1]["id"], ids[0])

    # 8. Mock workflow execution, cache reuse, project isolation, duplicate/archive & pause/retry/cancel
    def test_mock_workflow_project_isolation_and_lifecycle_controls(self) -> None:
        # Nokia recovery simulation preserves Chapters 1-5 cache and completes 6-10
        nokia = self.service.get_project("proj_nokia_v131")
        with patch("requests.post", side_effect=AssertionError("No real network calls in DEMO mode")):
            job, updated_nokia = self.service.trigger_or_resume_production(
                project_id=nokia.project_id,
                production_mode="RESUME",
                max_new_tts_requests=5,
                previous_run_id="51836596319",
                force_regenerate_audio=False,
                force_regenerate_video=False,
                confirmed_by_user=True,
                confirmed_force_regeneration=False,
                session=self.session,
            )
        self.assertEqual(job.cache_hits, 5)
        self.assertEqual(updated_nokia.status, ProductionState.READY_FOR_MANUAL_REVIEW.value)

        # Custom project failure/cancel does NOT affect Nokia or other projects
        p_dmart, _ = self.service.create_universal_project(
            _valid_wizard_payload(topic_prompt="How D-Mart makes money", company="D-Mart"),
            self.session,
        )
        cloned = self.service.duplicate_project(p_dmart.project_id, self.session)
        self.assertNotEqual(cloned.project_id, p_dmart.project_id)
        self.assertNotEqual(cloned.episode_pack_path, p_dmart.episode_pack_path)

        # Pause, Retry single chapter, Cancel with confirmation, Archive
        self.service.pause_production(p_dmart.project_id, self.session)
        self.assertEqual(self.service.get_project(p_dmart.project_id).status, ProductionState.PAUSED_USER.value)
        self.service.retry_failed_chapter(p_dmart.project_id, p_dmart.chapters[0]["id"], self.session)
        self.assertEqual(self.service.get_project(p_dmart.project_id).chapters[0]["audio_status"], "VERIFIED_CACHED")
        with self.assertRaises(ValidationError):
            self.service.cancel_production(p_dmart.project_id, confirmed=False, session=self.session)
        self.service.cancel_production(p_dmart.project_id, confirmed=True, session=self.session)
        self.assertEqual(self.service.get_project(p_dmart.project_id).status, ProductionState.CANCELLED.value)
        # Nokia remains completely unaffected!
        self.assertEqual(self.service.get_project("proj_nokia_v131").status, ProductionState.READY_FOR_MANUAL_REVIEW.value)

        self.service.archive_project(cloned.project_id, archived=True, session=self.session)
        visible_ids = {p.project_id for p in self.service.list_projects(include_archived=False)}
        self.assertNotIn(cloned.project_id, visible_ids)
        all_ids = {p.project_id for p in self.service.list_projects(include_archived=True)}
        self.assertIn(cloned.project_id, all_ids)

    # 9. Duplicate & overlapping submission prevention
    def test_duplicate_and_overlapping_submission_prevention(self) -> None:
        proj = self.service.create_project_from_wizard(_valid_wizard_payload(company="Amul Test"), self.session)
        self.service.trigger_or_resume_production(
            project_id=proj.project_id,
            production_mode="RESUME",
            max_new_tts_requests=2,
            previous_run_id="",
            force_regenerate_audio=False,
            force_regenerate_video=False,
            confirmed_by_user=True,
            confirmed_force_regeneration=False,
            session=self.session,
            submission_nonce="same-nonce-1",
        )
        with self.assertRaises(DuplicateSubmissionError):
            self.service.trigger_or_resume_production(
                project_id=proj.project_id,
                production_mode="RESUME",
                max_new_tts_requests=2,
                previous_run_id="",
                force_regenerate_audio=False,
                force_regenerate_video=False,
                confirmed_by_user=True,
                confirmed_force_regeneration=False,
                session=self.session,
                submission_nonce="same-nonce-1",
            )

        self.service.repo.upsert_job(
            ProductionJob(
                job_id="job_active_overlap",
                project_id=proj.project_id,
                status=ProductionState.RENDERING.value,
                idempotency_key="overlap-key",
            )
        )
        with self.assertRaises(DuplicateSubmissionError):
            self.service.trigger_or_resume_production(
                project_id=proj.project_id,
                production_mode="RESUME",
                max_new_tts_requests=2,
                previous_run_id="",
                force_regenerate_audio=False,
                force_regenerate_video=False,
                confirmed_by_user=True,
                confirmed_force_regeneration=False,
                session=self.session,
                submission_nonce="different-nonce-2",
            )

    # 10. Quota management, V1.5 animation specs & Output validation (Section 18)
    def test_quota_animation_interfaces_and_output_validation(self) -> None:
        quota = self.service.get_quota_snapshot()
        self.assertEqual(quota.paid_api_cost_usd, 0.0)
        self.assertFalse(quota.live_quota_verified)
        self.assertIn("IST", quota.recommended_retry_ist)

        est_up = estimate_production_requirements("10–15 minutes", 10, tts_provider="user_uploaded")
        self.assertEqual(est_up["estimated_tts_requests"], 0)

        batch = plan_future_narration_batching(726, 10, block_minutes=2.5)
        self.assertLess(batch["projected_batched_requests"], 10)

        # Animation styles clearly distinguish active vs Coming Soon
        styles = list_animation_styles()
        self.assertEqual(len(styles), 6)
        self.assertTrue(is_style_implemented("Classic documentary — existing engine"))
        self.assertFalse(is_style_implemented("Motion graphics (Coming Soon)"))

        nokia = self.service.get_project("proj_nokia_v131")
        contract = build_v15_scene_contract(nokia.chapters[0]["shots"][0], nokia.characters)
        self.assertEqual(contract["schema"], "businessstory.animation.v1.5-draft")

        # Output validator flags missing local MP4 before marking completed
        qc = self.service.validate_project_output(nokia.project_id)
        self.assertFalse(qc["ready_to_mark_completed"])
        self.assertGreaterEqual(qc["total_checks"], 4)

    # 11. Authorization & artifact access (incl. tags/hashtags & production summary)
    def test_authorization_and_export_centre_deliverables(self) -> None:
        ok, _ = self.service.auth.require_production_authorization(self.session)
        self.assertFalse(ok)
        with self.assertRaises(GitHubControlPlaneError):
            self.service.github.dispatch_documentary_workflow(
                {
                    "business_topic": "Nokia",
                    "episode_pack": "episodes/nokia_v13_documentary.json",
                    "production_mode": "RESUME",
                    "max_new_tts_requests": 5,
                },
                confirmed_by_user=True,
            )

        secret_pass = "super-secure-studio-passphrase-2026"
        prod_cfg = load_app_config(
            env={
                "BUSINESSSTORY_DASHBOARD_MODE": "PRODUCTION",
                "BUSINESSSTORY_ALLOW_PRODUCTION_DISPATCH": "true",
                "BUSINESSSTORY_GITHUB_TOKEN": "ghp_mocktoken123456789012345678901234",
                "BUSINESSSTORY_OPERATOR_PASSPHRASE_SHA256": hash_passphrase(secret_pass),
                "BUSINESSSTORY_DASHBOARD_DB": str(self.tmp_path / "prod_auth.db"),
                "BUSINESSSTORY_PROJECTS_ROOT": str(self.tmp_path / "prod_projects"),
            },
            secrets={},
        )
        prod_service = DashboardProjectService(config=prod_cfg)
        self.assertEqual(prod_cfg.app_mode, AppMode.PRODUCTION)

        guest = prod_service.auth.default_session()
        nokia = prod_service.get_project("proj_nokia_v131")
        with self.assertRaises(PermissionError):
            prod_service.artifacts.get_deliverable_bytes(nokia, "deliverables_zip", guest)

        good_ok, op_session, _ = prod_service.auth.authenticate_operator("Anil", secret_pass)
        self.assertTrue(good_ok)
        zip_bytes, _, _ = prod_service.artifacts.get_deliverable_bytes(nokia, "deliverables_zip", op_session)
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            names = set(zf.namelist())
            self.assertIn("tags_and_hashtags.txt", names)
            self.assertIn("screenplay.md", names)
            self.assertIn("subtitles_hinglish.srt", names)
            self.assertIn("quality_verification_report.md", names)

    # 12. Secret protection & log redaction (GitHub, Gemini, Azure, Supabase)
    def test_secret_protection_never_exposes_any_provider_credentials(self) -> None:
        fake_gh = "ghp_SecretTokenValue1234567890abcdef"
        fake_gem = "AIzaSyFakeSecretKey1234567890abcdefg"
        fake_az = "az_super_secret_speech_key_999999"
        fake_sb = "sb_secret_anon_key_9999999999"

        cfg = load_app_config(
            env={
                "BUSINESSSTORY_DASHBOARD_MODE": "PRODUCTION",
                "BUSINESSSTORY_GITHUB_TOKEN": fake_gh,
                "GEMINI_API_KEY": fake_gem,
                "AZURE_SPEECH_KEY": fake_az,
                "AZURE_SPEECH_REGION": "centralindia",
                "BUSINESSSTORY_SUPABASE_URL": "https://demo.supabase.co",
                "BUSINESSSTORY_SUPABASE_KEY": fake_sb,
            },
            secrets={},
        )
        for sec in (fake_gh, fake_gem, fake_az, fake_sb):
            self.assertNotIn(sec, repr(cfg))
            self.assertNotIn(sec, str(cfg.safe_summary()))

        logger = DashboardLogger()
        entry = logger.error(
            "security",
            f"Auth error Bearer {fake_gh} api_key={fake_gem} azure={fake_az}",
            known_secrets=(fake_gh, fake_gem, fake_az, fake_sb),
        )
        for sec in (fake_gh, fake_gem, fake_az):
            self.assertNotIn(sec, entry["message"])
        self.assertIn("[REDACTED]", scrub_secrets(f"token={fake_gh}"))


if __name__ == "__main__":
    unittest.main()
