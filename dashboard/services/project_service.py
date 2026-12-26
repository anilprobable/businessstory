"""High-level Project & Production Control Plane Facade for BusinessStory V1.4."""
from __future__ import annotations

import hashlib
import re
import uuid
from typing import Any

from dashboard.config.settings import APPROVED_TTS_MODEL, APPROVED_VOICE, AppConfig
from dashboard.mock_data.nokia_seed import build_seed_jobs, build_seed_projects
from dashboard.models.schemas import (
    ACTIVE_PRODUCTION_STATES,
    CHAPTER_LIBRARY,
    PAUSED_STATES,
    DocumentaryProject,
    ProductionJob,
    ProductionState,
    QuotaSnapshot,
    UserSession,
)
from dashboard.repositories.sqlite_repo import SQLiteProjectRepository
from dashboard.repositories.supabase_repo import OptionalSupabaseSyncAdapter
from dashboard.services.artifact_service import ArtifactService
from dashboard.services.auth_service import AuthService
from dashboard.services.github_service import GitHubControlPlaneError, GitHubWorkflowService
from dashboard.services.logging_service import DashboardLogger
from dashboard.services.mock_backend import MockBackendService
from dashboard.services.quota_service import build_quota_snapshot
from dashboard.services.validation_service import (
    ValidationError,
    validate_chapter_edit,
    validate_project_creation,
)


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:32] or "business"


class DuplicateSubmissionError(RuntimeError):
    """Raised when a duplicate or overlapping production request is detected."""


class DashboardProjectService:
    """Coordinates SQLite storage, validation, auth, mock/GitHub backends, and artifacts."""

    def __init__(
        self,
        config: AppConfig,
        repo: SQLiteProjectRepository | None = None,
        logger: DashboardLogger | None = None,
    ) -> None:
        self.config = config
        self.logger = logger or DashboardLogger()
        self.repo = repo or SQLiteProjectRepository(config.sqlite_path)
        self.supabase = OptionalSupabaseSyncAdapter(config)
        self.auth = AuthService(config)
        self.github = GitHubWorkflowService(config, self.logger)
        self.mock_backend = MockBackendService(self.logger)
        self.artifacts = ArtifactService(config, self.auth)
        self.ensure_seeded()

    def ensure_seeded(self) -> None:
        """Seed initial Nokia V1.3.1 recovery & example demo projects if DB is empty."""
        if self.repo.count_projects() > 0:
            return
        for project in build_seed_projects(self.config.repo_root):
            self.repo.upsert_project(project)
        for job in build_seed_jobs():
            self.repo.upsert_job(job)
        self.logger.info("bootstrap", "Seeded initial V1.4 dashboard database with Nokia V1.3.1 demo data.")

    def list_projects(
        self,
        company_query: str = "",
        status: str = "",
        industry: str = "",
    ) -> list[DocumentaryProject]:
        return self.repo.list_projects(company_query=company_query, status=status, industry=industry)

    def get_project(self, project_id: str) -> DocumentaryProject | None:
        return self.repo.get_project(project_id)

    def list_jobs(self, project_id: str | None = None) -> list[ProductionJob]:
        return self.repo.list_jobs(project_id=project_id)

    def get_dashboard_metrics(self) -> dict[str, Any]:
        projects = self.list_projects()
        jobs = self.list_jobs()
        active_projects = [p for p in projects if p.status in ACTIVE_PRODUCTION_STATES or p.status in PAUSED_STATES]
        completed = [
            p for p in projects if p.status in {ProductionState.COMPLETED.value, ProductionState.READY_FOR_MANUAL_REVIEW.value}
        ]
        queued = [j for j in jobs if j.status == ProductionState.QUEUED.value]
        paused = [j for j in jobs if j.status in PAUSED_STATES]
        quota = self.get_quota_snapshot(projects=projects, jobs=jobs)
        return {
            "total_projects": len(projects),
            "active_projects": len(active_projects),
            "completed_documentaries": len(completed),
            "queued_jobs": len(queued),
            "paused_jobs": len(paused),
            "estimated_cost_usd": quota.paid_api_cost_usd,
            "quota": quota,
        }

    def get_quota_snapshot(
        self,
        projects: list[DocumentaryProject] | None = None,
        jobs: list[ProductionJob] | None = None,
    ) -> QuotaSnapshot:
        projs = projects if projects is not None else self.list_projects()
        jbs = jobs if jobs is not None else self.list_jobs()
        return build_quota_snapshot(self.config, projs, jbs)

    def create_project_from_wizard(
        self,
        payload: dict[str, Any],
        session: UserSession,
    ) -> DocumentaryProject:
        """Create a new documentary project from the 4-step wizard (ZERO AI API calls)."""
        errors = validate_project_creation(payload)
        if errors:
            raise ValidationError(errors)

        company = str(payload["company"]).strip()
        slug = _slugify(company)
        project_id = f"proj_{slug}_{uuid.uuid4().hex[:6]}"
        title = str(payload.get("title", "")).strip() or f"{company} — Business Story Documentary"
        selected_slugs: list[str] = list(payload["selected_chapters"])
        has_decline = "downfall" in selected_slugs

        duration_bucket = str(payload["duration_bucket"])
        target_total = {"3–5 minutes": 240, "5–10 minutes": 450, "10–15 minutes": 720}.get(duration_bucket, 720)
        per_chapter_sec = max(40, min(110, round(target_total / max(1, len(selected_slugs)))))

        chapter_lookup = {c["slug"]: c for c in CHAPTER_LIBRARY}
        chapters: list[dict[str, Any]] = []
        for idx, ch_slug in enumerate(selected_slugs, start=1):
            meta = chapter_lookup.get(
                ch_slug,
                {"title": ch_slug.replace("_", " ").title(), "description": "Story chapter"},
            )
            ch_title = f"Chapter {idx} — {meta['title'].split(' (Optional')[0]}"
            chapters.append(
                {
                    "id": f"ch{idx:02d}_{ch_slug}",
                    "order_index": idx,
                    "title": ch_title,
                    "narration_display": (
                        f"{company} की कहानी के इस chapter में हम '{meta['title'].split(' (Optional')[0]}' को "
                        f"verified facts और clear business reasoning के साथ समझेंगे। ({meta['description']})"
                    ),
                    "visual_description": f"Cinematic 2D storytelling sequence for {meta['title'].split(' (Optional')[0]} — story-specific characters & verified data visuals.",
                    "target_seconds": per_chapter_sec,
                    "emotional_direction": "Warm, clear conversational Hinglish documentary storytelling",
                    "palette_mode": "tension_drama" if ch_slug == "downfall" else "growth_boom",
                    "kind": "commentary" if ch_slug == "business_lessons" else "factual",
                    "claim_ids": [],
                    "character_ids": [],
                    "story_framework": {
                        "what_happened": f"Draft milestone summary for {company} ({ch_slug}).",
                        "why_it_happened": "To be grounded in verified public records during Gate 1 Research.",
                        "decision_made": "Key strategic choice examined with evidence.",
                        "business_impact": "Verified operational and market outcome.",
                        "what_next": "Transition to the next phase of the business journey.",
                        "viewer_lesson": "Practical insight for entrepreneurs.",
                    },
                    "shots": [],
                    "audio_status": "PENDING",
                    "video_status": "PENDING",
                }
            )

        project = DocumentaryProject(
            project_id=project_id,
            company=company,
            industry=str(payload["industry"]).strip(),
            country=str(payload["country"]).strip(),
            title=title,
            status=ProductionState.DRAFT.value,
            language=str(payload["language"]),
            duration_bucket=duration_bucket,
            research_depth=str(payload["research_depth"]),
            narration_style=str(payload["narration_style"]),
            animation_style=str(payload["animation_style"]),
            resolution=str(payload["resolution"]),
            zero_paid_api=True,
            has_decline=has_decline,
            background_notes=str(payload.get("background_notes", "")).strip(),
            research_instructions=str(payload.get("research_instructions", "")).strip(),
            approved_voice=APPROVED_VOICE,
            approved_tts_model=APPROVED_TTS_MODEL,
            screenplay_approved=False,
            narration_approved=False,
            episode_pack_path=f"episodes/{slug}_v14_documentary.json",
            owner_id=session.username,
            is_demo_data=self.config.is_demo_mode,
            chapters=chapters,
        )
        self.repo.upsert_project(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="CREATE_PROJECT",
            project_id=project.project_id,
            details={"company": company, "chapters": len(chapters), "has_decline": has_decline},
        )
        if self.supabase.enabled:
            self.supabase.sync_project_metadata(project)
        self.logger.info("projects", f"Created documentary project '{title}' ({project.project_id}) with {len(chapters)} chapters.")
        return project

    def save_chapter_edit(
        self,
        project_id: str,
        chapter_id: str,
        title: str,
        narration_display: str,
        visual_description: str,
        target_seconds: int,
        emotional_direction: str,
        story_framework: dict[str, str],
        character_ids: list[str],
        claim_ids: list[str],
        session: UserSession,
    ) -> DocumentaryProject:
        """Persist screenplay chapter edits locally — strictly ZERO AI API calls."""
        errors = validate_chapter_edit(title, narration_display, visual_description, target_seconds)
        if errors:
            raise ValidationError(errors)

        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")

        updated = False
        for ch in project.chapters:
            if ch["id"] == chapter_id:
                ch["title"] = title.strip()
                ch["narration_display"] = narration_display.strip()
                ch["visual_description"] = visual_description.strip()
                ch["target_seconds"] = int(target_seconds)
                ch["emotional_direction"] = emotional_direction.strip()
                ch["story_framework"] = dict(story_framework)
                ch["character_ids"] = list(character_ids)
                ch["claim_ids"] = list(claim_ids)
                updated = True
                break
        if not updated:
            raise KeyError(f"Chapter not found: {chapter_id}")

        self.repo.upsert_project(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="EDIT_CHAPTER",
            project_id=project_id,
            details={"chapter_id": chapter_id, "ai_calls": 0},
        )
        self.logger.info("story_editor", f"Saved chapter '{chapter_id}' for '{project.company}' (0 AI calls).")
        return project

    def reorder_chapters(
        self,
        project_id: str,
        ordered_chapter_ids: list[str],
        session: UserSession,
    ) -> DocumentaryProject:
        """Reorder screenplay chapters safely without AI calls."""
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        by_id = {ch["id"]: ch for ch in project.chapters}
        if set(ordered_chapter_ids) != set(by_id.keys()):
            raise ValidationError(["Reordered chapter list must contain the exact set of existing chapters."])
        reordered = []
        for idx, cid in enumerate(ordered_chapter_ids, start=1):
            item = dict(by_id[cid])
            item["order_index"] = idx
            reordered.append(item)
        project.chapters = reordered
        self.repo.upsert_project(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="REORDER_CHAPTERS",
            project_id=project_id,
            details={"order": ordered_chapter_ids},
        )
        return project

    def approve_screenplay(self, project_id: str, session: UserSession) -> DocumentaryProject:
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        project.screenplay_approved = True
        if project.status == ProductionState.DRAFT.value:
            project.status = ProductionState.SCRIPT_READY.value
        self.repo.upsert_project(project)
        self.repo.record_audit_event(actor=session.username, action="APPROVE_SCREENPLAY", project_id=project_id)
        return project

    def approve_narration_config(self, project_id: str, session: UserSession) -> DocumentaryProject:
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        project.approved_voice = APPROVED_VOICE
        project.approved_tts_model = APPROVED_TTS_MODEL
        project.narration_approved = True
        self.repo.upsert_project(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="APPROVE_NARRATION",
            project_id=project_id,
            details={"voice": APPROVED_VOICE, "model": APPROVED_TTS_MODEL},
        )
        return project

    def trigger_or_resume_production(
        self,
        project_id: str,
        production_mode: str,
        max_new_tts_requests: int,
        previous_run_id: str,
        force_regenerate_audio: bool,
        force_regenerate_video: bool,
        confirmed_by_user: bool,
        confirmed_force_regeneration: bool,
        session: UserSession,
        submission_nonce: str = "",
    ) -> tuple[ProductionJob, DocumentaryProject]:
        """Start or resume production with duplicate prevention, force-regen guards, and mode isolation."""
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")

        if not confirmed_by_user:
            raise ValidationError(["Explicit user confirmation is required before starting production."])

        if (force_regenerate_audio or force_regenerate_video) and not confirmed_force_regeneration:
            raise ValidationError(
                [
                    "Additional explicit confirmation is required before forcing audio or video regeneration, "
                    "because cached outputs are preserved by default."
                ]
            )

        # Duplicate / overlapping request prevention
        active_job = self.repo.get_active_job(project_id)
        if active_job:
            raise DuplicateSubmissionError(
                f"Project '{project.company}' already has an active job ({active_job.job_id}, status={active_job.status}). "
                "Duplicate or overlapping production requests are blocked."
            )

        idem_source = "|".join(
            [
                project_id,
                production_mode.upper(),
                str(max_new_tts_requests),
                previous_run_id,
                str(force_regenerate_audio),
                str(force_regenerate_video),
                submission_nonce or f"completed:{sum(1 for c in project.chapters if c.get('audio_status') == 'VERIFIED_CACHED')}",
            ]
        )
        idempotency_key = hashlib.sha256(idem_source.encode("utf-8")).hexdigest()[:24]
        existing = self.repo.find_job_by_idempotency_key(idempotency_key)
        if existing is not None:
            raise DuplicateSubmissionError(
                f"Duplicate production request blocked (matches previous job {existing.job_id})."
            )

        raw_inputs = {
            "business_topic": project.company,
            "episode_pack": project.episode_pack_path or "episodes/nokia_v13_documentary.json",
            "production_mode": production_mode,
            "previous_run_id": previous_run_id,
            "max_new_tts_requests": max_new_tts_requests,
            "force_regenerate_audio": force_regenerate_audio,
            "force_regenerate_video": force_regenerate_video,
            "enable_paid_api": False,
            "enable_robotic_fallback": False,
        }

        if self.config.is_demo_mode:
            job, updated_project = self.mock_backend.simulate_workflow_dispatch(
                project=project,
                raw_inputs=raw_inputs,
                idempotency_key=idempotency_key,
            )
            self.repo.upsert_project(updated_project)
            self.repo.upsert_job(job)
            self.repo.record_audit_event(
                actor=session.username,
                action="SIMULATE_PRODUCTION_DEMO",
                project_id=project_id,
                details={"job_id": job.job_id, "mode": production_mode, "demo": True},
            )
            return job, updated_project

        # PRODUCTION MODE path: strict authorization + real GitHub Actions control plane
        authorized, reason = self.auth.require_production_authorization(session)
        if not authorized:
            raise PermissionError(reason)

        dispatch_result = self.github.dispatch_documentary_workflow(
            raw_inputs=raw_inputs,
            confirmed_by_user=confirmed_by_user,
        )
        job = ProductionJob(
            job_id=f"job_gh_{uuid.uuid4().hex[:8]}",
            project_id=project.project_id,
            status=ProductionState.QUEUED.value,
            production_mode=dispatch_result["inputs"]["production_mode"],
            workflow_run_id="",
            workflow_url=(
                f"https://github.com/{self.config.github_owner}/{self.config.github_repo}"
                f"/actions/workflows/{self.config.github_workflow_file}"
            ),
            current_stage="research",
            stage_statuses={"research": "QUEUED"},
            max_new_tts_requests=int(dispatch_result["inputs"]["max_new_tts_requests"]),
            force_regenerate_audio=force_regenerate_audio,
            force_regenerate_video=force_regenerate_video,
            technical_log=f"Dispatched GitHub Actions workflow {self.config.github_workflow_file} on branch {self.config.github_branch}.",
            idempotency_key=idempotency_key,
            is_demo_data=False,
        )
        project.status = ProductionState.QUEUED.value
        project.is_demo_data = False
        self.repo.upsert_project(project)
        self.repo.upsert_job(job)
        self.repo.record_audit_event(
            actor=session.username,
            action="DISPATCH_GITHUB_PRODUCTION",
            project_id=project_id,
            details={"job_id": job.job_id, "mode": job.production_mode},
        )
        return job, project

    def restore_checkpoint_preview(self, project_id: str, session: UserSession) -> dict[str, Any]:
        """Inspect & restore verified checkpoint summary for a paused project (zero API calls)."""
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        rec = dict(project.recovery or {})
        completed_audio = set(rec.get("completed_audio_chapters", []))
        completed_video = set(rec.get("completed_video_chapters", []))
        for ch in project.chapters:
            if ch["id"] in completed_audio:
                ch["audio_status"] = "VERIFIED_CACHED"
            if ch["id"] in completed_video:
                ch["video_status"] = "VERIFIED_CACHED"
        self.repo.upsert_project(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="RESTORE_CHECKPOINT",
            project_id=project_id,
            details={"completed_audio": len(completed_audio), "completed_video": len(completed_video)},
        )
        return {
            "restored_audio_chapters": len(completed_audio),
            "restored_video_chapters": len(completed_video),
            "remaining_chapters": [ch["id"] for ch in project.chapters if ch["id"] not in completed_audio],
            "artifact_name": rec.get("artifact_name", "v131-recovery-state"),
        }
