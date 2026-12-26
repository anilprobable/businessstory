"""Comprehensive offline automated tests for BusinessStory AI Studio V1.4 Dashboard.

Covers all 13 required verification areas with ZERO Gemini API calls and ZERO rendering:
- Dashboard startup (real Streamlit AppTest)
- Navigation across all 10 sidebar modules (real Streamlit AppTest)
- Project creation
- Form & workflow parameter validation (including shell injection & backend guardrails)
- Screenplay editing & chapter reordering (zero AI calls)
- Mock workflow execution & cache reuse
- Production status tracking (all 11 states & 10 pipeline stages)
- Checkpoint recovery display & forced regeneration extra confirmation
- Quota management (confirmed vs estimated, IST retry, future batching readiness)
- Duplicate & overlapping submission prevention
- Authorization (DEMO vs PRODUCTION, operator authentication)
- Artifact access & ZIP deliverables bundling
- Secret protection & log redaction
"""
from __future__ import annotations

import io
import os
import tempfile
import unittest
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
from dashboard.services.auth_service import hash_passphrase
from dashboard.services.github_service import GitHubControlPlaneError
from dashboard.services.logging_service import DashboardLogger, scrub_secrets
from dashboard.services.project_service import DashboardProjectService, DuplicateSubmissionError
from dashboard.services.quota_service import (
    estimate_production_requirements,
    plan_future_narration_batching,
)
from dashboard.services.validation_service import (
    ValidationError,
    validate_project_creation,
    validate_workflow_dispatch_inputs,
)


def _make_demo_service(tmp_dir: Path) -> DashboardProjectService:
    cfg = load_app_config(
        env={
            "BUSINESSSTORY_DASHBOARD_MODE": "DEMO",
            "BUSINESSSTORY_DASHBOARD_DB": str(tmp_dir / "test_dashboard.db"),
        },
        secrets={},
    )
    return DashboardProjectService(config=cfg)


def _valid_wizard_payload(**overrides) -> dict:
    base = {
        "company": "Reliance",
        "industry": "Energy & Digital Telecom",
        "country": "India",
        "title": "Reliance — Building Scale Infrastructure in India",
        "background_notes": "Backward integration across petrochemicals, retail, and Jio.",
        "research_instructions": "Use official Reliance Industries annual reports.",
        "duration_bucket": "10–15 minutes",
        "language": "Hinglish",
        "research_depth": "Deep Evidence-First (17 Dimensions — Recommended)",
        "narration_style": "Conversational Male Indian Storyteller (Achird — Approved)",
        "animation_style": "Cinematic 2D Storytelling (Story-Specific Cast)",
        "resolution": "1080p Full HD (1920×1080)",
        "zero_paid_api": True,
        "approved_voice": APPROVED_VOICE,
        "approved_tts_model": APPROVED_TTS_MODEL,
        "selected_chapters": [
            "founder_background",
            "business_origins",
            "business_model",
            "strategic_decisions",
            "growth",
            "current_position",
            "business_lessons",
        ],
    }
    base.update(overrides)
    return base


class TestBusinessStoryDashboardV14(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.service = _make_demo_service(self.tmp_path)
        self.session = self.service.auth.default_session()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # 1. Dashboard startup + 2. Navigation (real Streamlit AppTest)
    def test_dashboard_startup_and_navigation_all_10_modules(self) -> None:
        from streamlit.testing.v1 import AppTest

        app_file = str(REPO_ROOT / "dashboard" / "app.py")
        with patch.dict(
            os.environ,
            {
                "BUSINESSSTORY_DASHBOARD_MODE": "DEMO",
                "BUSINESSSTORY_DASHBOARD_DB": str(self.tmp_path / "apptest.db"),
            },
            clear=False,
        ):
            at = AppTest.from_file(app_file, default_timeout=20)
            at.run()
            self.assertFalse(at.exception, f"Startup failed: {at.exception}")

            # Verify sidebar radio has all 10 required modules
            nav_radio = at.sidebar.radio[0]
            self.assertEqual(len(nav_radio.options), 10)
            expected_names = [name for name, _ in NAV_ITEMS]
            for name in expected_names:
                self.assertTrue(
                    any(name in opt for opt in nav_radio.options),
                    f"Missing sidebar module: {name}",
                )

            # Navigate through every single module and verify zero exceptions
            for option in nav_radio.options:
                nav_radio.set_value(option).run()
                self.assertFalse(at.exception, f"Page '{option}' raised exception: {at.exception}")

    # 3. Project creation
    def test_project_creation_without_forced_downfall(self) -> None:
        proj = self.service.create_project_from_wizard(_valid_wizard_payload(), self.session)
        self.assertEqual(proj.company, "Reliance")
        self.assertFalse(proj.has_decline)
        self.assertEqual(proj.status, ProductionState.DRAFT.value)
        self.assertEqual(len(proj.chapters), 7)
        self.assertTrue(proj.is_demo_data)

        loaded = self.service.get_project(proj.project_id)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.title, "Reliance — Building Scale Infrastructure in India")

    # 4. Form & workflow parameter validation
    def test_form_and_workflow_validation_blocks_unsafe_or_unsupported_inputs(self) -> None:
        bad_payload = _valid_wizard_payload(
            company="Nokia; rm -rf /",
            zero_paid_api=False,
            approved_voice="espeak",
            resolution="4K Ultra HD",
            selected_chapters=["business_origins"],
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

        clean = validate_workflow_dispatch_inputs(
            {
                "business_topic": "Nokia",
                "episode_pack": "episodes/nokia_v13_documentary.json",
                "production_mode": "RESUME",
                "previous_run_id": "51836596319",
                "max_new_tts_requests": 5,
                "force_regenerate_audio": False,
                "force_regenerate_video": False,
            }
        )
        self.assertEqual(clean["production_mode"], "RESUME")
        self.assertEqual(clean["max_new_tts_requests"], "5")

    # 5. Screenplay editing & reordering (ZERO AI calls)
    def test_screenplay_editing_and_reordering_zero_network_calls(self) -> None:
        nokia = self.service.get_project("proj_nokia_v131")
        self.assertIsNotNone(nokia)
        first_ch = nokia.chapters[0]

        with patch("requests.post", side_effect=AssertionError("AI/network call forbidden during screenplay edit")):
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
            self.assertEqual(updated.chapters[0]["target_seconds"], 64)

            # Reorder first two chapters
            ids = [c["id"] for c in updated.chapters]
            swapped = [ids[1], ids[0], *ids[2:]]
            reordered = self.service.reorder_chapters(nokia.project_id, swapped, self.session)
            self.assertEqual(reordered.chapters[0]["id"], ids[1])
            self.assertEqual(reordered.chapters[1]["id"], ids[0])

    # 6. Mock workflow execution & cache reuse
    def test_mock_workflow_execution_reuses_nokia_cache_and_completes_remaining(self) -> None:
        nokia = self.service.get_project("proj_nokia_v131")
        self.assertEqual(nokia.status, ProductionState.PAUSED_QUOTA.value)

        with patch("requests.post", side_effect=AssertionError("No real network calls in DEMO mode")):
            job, updated = self.service.trigger_or_resume_production(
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

        self.assertTrue(job.is_demo_data)
        self.assertEqual(job.cache_hits, 5)
        self.assertEqual(job.new_tts_requests_made, 5)
        self.assertEqual(updated.status, ProductionState.READY_FOR_MANUAL_REVIEW.value)
        self.assertEqual(len(updated.recovery["remaining_chapters"]), 0)

    # 7. Production status tracking
    def test_production_status_states_and_10_pipeline_stages(self) -> None:
        expected_states = {
            "DRAFT",
            "QUEUED",
            "RESEARCHING",
            "SCRIPT_READY",
            "GENERATING_AUDIO",
            "RENDERING",
            "PAUSED_QUOTA",
            "PAUSED_BUDGET",
            "FAILED",
            "READY_FOR_MANUAL_REVIEW",
            "COMPLETED",
        }
        self.assertEqual(set(ALL_PRODUCTION_STATES), expected_states)
        self.assertEqual(len(PIPELINE_STAGES), 10)
        self.assertEqual(PIPELINE_STAGES[0]["label"], "Research")
        self.assertEqual(PIPELINE_STAGES[-1]["label"], "Ready for Review")

    # 8. Checkpoint recovery display & forced regeneration confirmation
    def test_checkpoint_recovery_and_force_regeneration_confirmation(self) -> None:
        nokia = self.service.get_project("proj_nokia_v131")
        restored = self.service.restore_checkpoint_preview(nokia.project_id, self.session)
        self.assertEqual(restored["restored_audio_chapters"], 5)
        self.assertEqual(restored["restored_video_chapters"], 5)
        self.assertEqual(len(restored["remaining_chapters"]), 5)
        self.assertIn("IST", nokia.recovery.get("earliest_retry_ist", ""))

        # Force regen without extra confirmation MUST be rejected
        with self.assertRaises(ValidationError):
            self.service.trigger_or_resume_production(
                project_id=nokia.project_id,
                production_mode="RESUME",
                max_new_tts_requests=5,
                previous_run_id="51836596319",
                force_regenerate_audio=True,
                force_regenerate_video=False,
                confirmed_by_user=True,
                confirmed_force_regeneration=False,
                session=self.session,
            )

    # 9. Quota management & future narration batching readiness
    def test_quota_management_and_future_batching_planner(self) -> None:
        quota = self.service.get_quota_snapshot()
        self.assertEqual(quota.tts_model, APPROVED_TTS_MODEL)
        self.assertEqual(quota.approved_voice, APPROVED_VOICE)
        self.assertEqual(quota.paid_api_cost_usd, 0.0)
        self.assertFalse(quota.paid_api_enabled)
        self.assertFalse(quota.live_quota_verified)
        self.assertIn("IST", quota.recommended_retry_ist)
        self.assertEqual(quota.confirmed_requests_used, 5)
        self.assertTrue(quota.quota_exhausted)

        est = estimate_production_requirements("10–15 minutes", 10, max_new_tts_per_run=5)
        self.assertEqual(est["estimated_tts_requests"], 10)
        self.assertEqual(est["estimated_workflow_runs"], 2)
        self.assertEqual(est["estimated_paid_cost_usd"], 0.0)

        batch_plan = plan_future_narration_batching(total_estimated_seconds=726, current_chapter_count=10, block_minutes=2.5)
        self.assertEqual(batch_plan["status"], "ARCHITECTURE_READY_NOT_ACTIVE_IN_V1_4")
        self.assertLess(batch_plan["projected_batched_requests"], 10)
        self.assertGreater(batch_plan["projected_requests_saved"], 0)

    # 10. Duplicate & overlapping submission prevention
    def test_duplicate_and_overlapping_submission_prevention(self) -> None:
        proj = self.service.create_project_from_wizard(_valid_wizard_payload(company="Amul Test"), self.session)
        # First simulation succeeds (5 of 7 chapters -> PAUSED_BUDGET)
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
        # Exact duplicate nonce MUST be blocked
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

        # Overlapping active job MUST also be blocked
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

    # 11. Authorization (DEMO vs PRODUCTION & operator authentication)
    def test_authorization_enforces_demo_lock_and_operator_auth(self) -> None:
        # In DEMO mode, real GitHub dispatch is always blocked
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

        # In PRODUCTION mode, unauthenticated guest is blocked; valid operator passphrase succeeds
        secret_pass = "super-secure-studio-passphrase-2026"
        prod_cfg = load_app_config(
            env={
                "BUSINESSSTORY_DASHBOARD_MODE": "PRODUCTION",
                "BUSINESSSTORY_ALLOW_PRODUCTION_DISPATCH": "true",
                "BUSINESSSTORY_GITHUB_TOKEN": "ghp_mocktoken123456789012345678901234",
                "BUSINESSSTORY_OPERATOR_PASSPHRASE_SHA256": hash_passphrase(secret_pass),
                "BUSINESSSTORY_DASHBOARD_DB": str(self.tmp_path / "prod_auth.db"),
            },
            secrets={},
        )
        prod_service = DashboardProjectService(config=prod_cfg)
        self.assertEqual(prod_cfg.app_mode, AppMode.PRODUCTION)

        guest = prod_service.auth.default_session()
        self.assertFalse(guest.authenticated)
        allowed_guest, _ = prod_service.auth.require_production_authorization(guest)
        self.assertFalse(allowed_guest)

        bad_ok, _, _ = prod_service.auth.authenticate_operator("Anil", "wrong-pass")
        self.assertFalse(bad_ok)

        good_ok, op_session, _ = prod_service.auth.authenticate_operator("Anil", secret_pass)
        self.assertTrue(good_ok)
        self.assertTrue(op_session.can_trigger_production)
        allowed_op, _ = prod_service.auth.require_production_authorization(op_session)
        self.assertTrue(allowed_op)

    # 12. Artifact access & ZIP bundle generation
    def test_artifact_access_and_private_download_authorization(self) -> None:
        nokia = self.service.get_project("proj_nokia_v131")
        items = self.service.artifacts.list_deliverables(nokia)
        self.assertEqual(len(items), 10)

        # Authenticated demo creator can download SRT and complete ZIP
        srt_bytes, srt_name, _ = self.service.artifacts.get_deliverable_bytes(nokia, "subtitles_srt", self.session)
        self.assertTrue(srt_name.endswith(".srt"))
        self.assertIn("Nokia", srt_bytes.decode("utf-8"))

        zip_bytes, zip_name, mime = self.service.artifacts.get_deliverable_bytes(nokia, "deliverables_zip", self.session)
        self.assertEqual(mime, "application/zip")
        self.assertTrue(zip_name.endswith(".zip"))
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            names = set(zf.namelist())
            self.assertIn("screenplay.md", names)
            self.assertIn("subtitles_hinglish.srt", names)
            self.assertIn("youtube_titles.txt", names)
            self.assertIn("research_references.md", names)
            self.assertIn("quality_verification_report.md", names)

        # Unauthenticated viewer cannot download private ZIP
        prod_cfg = load_app_config(
            env={
                "BUSINESSSTORY_DASHBOARD_MODE": "PRODUCTION",
                "BUSINESSSTORY_DASHBOARD_DB": str(self.tmp_path / "prod_art.db"),
            },
            secrets={},
        )
        prod_svc = DashboardProjectService(config=prod_cfg)
        guest = prod_svc.auth.default_session()
        with self.assertRaises(PermissionError):
            prod_svc.artifacts.get_deliverable_bytes(nokia, "deliverables_zip", guest)

    # 13. Secret protection & log redaction
    def test_secret_protection_never_exposes_tokens_or_api_keys(self) -> None:
        fake_gh = "ghp_SecretTokenValue1234567890abcdef"
        fake_gem = "AIzaSyFakeSecretKey1234567890abcdefg"
        fake_sb = "sb_secret_anon_key_9999999999"

        cfg = load_app_config(
            env={
                "BUSINESSSTORY_DASHBOARD_MODE": "PRODUCTION",
                "BUSINESSSTORY_GITHUB_TOKEN": fake_gh,
                "BUSINESSSTORY_SUPABASE_URL": "https://demo.supabase.co",
                "BUSINESSSTORY_SUPABASE_KEY": fake_sb,
            },
            secrets={},
        )
        self.assertNotIn(fake_gh, repr(cfg))
        self.assertNotIn(fake_sb, repr(cfg))
        summary_text = str(cfg.safe_summary())
        self.assertNotIn(fake_gh, summary_text)
        self.assertNotIn(fake_sb, summary_text)

        logger = DashboardLogger()
        entry = logger.error(
            "security",
            f"Auth error with Bearer {fake_gh} and api_key={fake_gem} password=topsecret",
            known_secrets=(fake_gh, fake_sb),
        )
        self.assertNotIn(fake_gh, entry["message"])
        self.assertNotIn(fake_gem, entry["message"])
        self.assertNotIn("topsecret", entry["message"])
        self.assertIn("[REDACTED]", scrub_secrets(f"token={fake_gh}"))


if __name__ == "__main__":
    unittest.main()
