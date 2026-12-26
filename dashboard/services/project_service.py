"""High-level Project, Research, Story, Voice & Production Control Plane Facade (V1.4.1)."""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path
import re
import uuid
from typing import Any

from dashboard.config.settings import APPROVED_TTS_MODEL, APPROVED_VOICE, AppConfig
from dashboard.mock_data.nokia_seed import build_seed_jobs, build_seed_projects
from dashboard.models.schemas import (
    ACTIVE_PRODUCTION_STATES,
    PAUSED_STATES,
    DocumentaryProject,
    ProductionJob,
    ProductionState,
    QuotaSnapshot,
    UserSession,
    VoiceProfile,
    utc_now_iso,
)
from dashboard.repositories.sqlite_repo import SQLiteProjectRepository
from dashboard.repositories.supabase_repo import OptionalSupabaseSyncAdapter
from dashboard.services.artifact_service import ArtifactService
from dashboard.services.auth_service import AuthService
from dashboard.services.episode_generator import (
    build_production_episode_pack,
    validate_completed_documentary_output,
    validate_generated_episode_pack,
    write_isolated_project_workspace,
)
from dashboard.services.github_service import GitHubWorkflowService
from dashboard.services.logging_service import DashboardLogger
from dashboard.services.mock_backend import MockBackendService
from dashboard.services.quota_service import build_quota_snapshot
from dashboard.services.research_engine import generate_research_plan
from dashboard.services.story_director import (
    detect_video_category,
    direct_documentary_story,
    infer_subject_name,
)
from dashboard.services.tts_providers import (
    TTSProviderRegistry,
    validate_uploaded_audio_bytes,
)
from dashboard.services.validation_service import (
    ValidationError,
    is_valid_https_url,
    validate_chapter_edit,
    validate_project_creation,
)


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:28] or "documentary"


class DuplicateSubmissionError(RuntimeError):
    """Raised when a duplicate or overlapping production request is detected."""


class DashboardProjectService:
    """Coordinates SQLite storage, research, story direction, TTS providers, and GitHub workflows."""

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
        self.tts_registry = TTSProviderRegistry()
        self.ensure_seeded()

    def ensure_seeded(self) -> None:
        """Seed initial Nokia V1.3.1 recovery showcase + default voice profiles if DB is empty."""
        if not self.repo.list_voice_profiles():
            for vp in self.tts_registry.default_voice_profiles():
                self.repo.upsert_voice_profile(vp)
        if self.repo.count_projects() > 0:
            return
        for project in build_seed_projects(self.config.repo_root):
            self.repo.upsert_project(project)
        for job in build_seed_jobs():
            self.repo.upsert_job(job)
        self.logger.info("bootstrap", "Seeded initial V1.4.1 dashboard database with Nokia V1.3.1 demo data.")

    def list_projects(
        self,
        company_query: str = "",
        status: str = "",
        industry: str = "",
        category: str = "",
        include_archived: bool = False,
    ) -> list[DocumentaryProject]:
        return self.repo.list_projects(
            company_query=company_query,
            status=status,
            industry=industry,
            category=category,
            include_archived=include_archived,
        )

    def get_project(self, project_id: str) -> DocumentaryProject | None:
        return self.repo.get_project(project_id)

    def list_jobs(self, project_id: str | None = None) -> list[ProductionJob]:
        return self.repo.list_jobs(project_id=project_id)

    def list_voice_profiles(self) -> list[VoiceProfile]:
        return self.repo.list_voice_profiles()

    def save_voice_profile(self, profile: VoiceProfile, session: UserSession) -> VoiceProfile:
        provider = self.tts_registry.get(profile.provider)
        ok, msg = provider.validate_voice_selection(profile.voice_id)
        if not ok:
            raise ValidationError([msg])
        self.repo.upsert_voice_profile(profile)
        self.repo.record_audit_event(
            actor=session.username,
            action="SAVE_VOICE_PROFILE",
            details={"profile_id": profile.profile_id, "provider": profile.provider, "voice_id": profile.voice_id},
        )
        return profile

    def get_dashboard_metrics(self) -> dict[str, Any]:
        projects = self.list_projects(include_archived=False)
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
        projs = projects if projects is not None else self.list_projects(include_archived=False)
        jbs = jobs if jobs is not None else self.list_jobs()
        return build_quota_snapshot(self.config, projs, jbs)

    def create_universal_project(
        self,
        payload: dict[str, Any],
        session: UserSession,
    ) -> tuple[DocumentaryProject, dict[str, Any]]:
        """Create a dynamic project from any user prompt, build research + story + isolated episode pack."""
        errors = validate_project_creation(payload)
        if errors:
            raise ValidationError(errors)

        topic_prompt = str(payload.get("topic_prompt", "")).strip()
        raw_company = str(payload.get("company", "")).strip()
        subject = infer_subject_name(topic_prompt, raw_company)
        raw_category = str(payload.get("video_category", "Auto-detect")).strip()
        category = (
            detect_video_category(topic_prompt or subject, raw_company)
            if not raw_category or raw_category == "Auto-detect"
            else raw_category
        )

        duration_bucket = str(payload.get("duration_bucket", "10–15 minutes")).strip()
        custom_min = payload.get("custom_duration_minutes")
        language = str(payload.get("language", self.config.default_language)).strip()
        narration_style = str(payload.get("narration_style", "Natural male Indian business storyteller")).strip()
        animation_style = str(payload.get("animation_style", "Classic documentary — existing engine")).strip()
        video_format = str(payload.get("video_format", "YouTube landscape — 16:9")).strip()
        resolution = str(payload.get("resolution", "1080p production")).strip()
        research_depth = str(payload.get("research_depth", "Deep Evidence-First (17 Dimensions — Recommended)")).strip()
        tts_provider = str(payload.get("tts_provider", "gemini_tts")).strip()
        approved_voice = str(payload.get("approved_voice", APPROVED_VOICE)).strip()
        approved_model = str(payload.get("approved_tts_model", APPROVED_TTS_MODEL)).strip()
        ref_urls = [str(u).strip() for u in (payload.get("reference_urls") or []) if str(u).strip()]

        research_pack = generate_research_plan(
            topic_prompt=topic_prompt or subject,
            company=subject,
            industry=str(payload.get("industry", "")).strip(),
            country=str(payload.get("country", "")).strip(),
            category=category,
            reference_urls=ref_urls,
            background_notes=str(payload.get("background_notes", "")).strip(),
            research_instructions=str(payload.get("research_instructions", "")).strip(),
        )

        # If user explicitly selected chapters, honor them; otherwise Story Director chooses dynamically
        selected_slugs = payload.get("selected_chapters")
        story_bundle = direct_documentary_story(
            topic_prompt=topic_prompt or subject,
            research_pack=research_pack,
            video_category=category,
            duration_bucket=duration_bucket,
            custom_duration_minutes=int(custom_min) if custom_min else None,
            language=language,
            narration_tone=narration_style,
            selected_chapter_slugs=list(selected_slugs) if selected_slugs else None,
            uploaded_script_text=str(payload.get("uploaded_script_text", "")).strip(),
            repo_root=self.config.repo_root,
        )

        slug = _slugify(research_pack["company"])
        project_id = f"proj_{slug}_{uuid.uuid4().hex[:8]}"
        final_title = str(payload.get("title", "")).strip() or story_bundle["title"]

        # Pick a clean non-Nokia generic diagram preview image if available
        default_thumb = self.config.repo_root / "dashboard" / "assets" / "nokia_previews" / "v13_bizmodel.jpg"

        project = DocumentaryProject(
            project_id=project_id,
            company=research_pack["company"],
            industry=research_pack["industry"],
            country=research_pack["country"],
            title=final_title,
            status=ProductionState.DRAFT.value,
            topic_prompt=topic_prompt or final_title,
            video_category=category,
            content_nature=research_pack["content_nature"],
            language=language,
            duration_bucket=duration_bucket,
            custom_duration_minutes=int(custom_min) if custom_min else None,
            video_format=video_format,
            research_depth=research_depth,
            narration_style=narration_style,
            animation_style=animation_style,
            resolution=resolution,
            zero_paid_api=True,
            has_decline=bool(research_pack["has_decline"]),
            background_notes=str(payload.get("background_notes", "")).strip(),
            research_instructions=str(payload.get("research_instructions", "")).strip(),
            reference_urls=ref_urls,
            uploaded_script_text=str(payload.get("uploaded_script_text", "")).strip(),
            supporting_docs_summary=str(payload.get("supporting_docs_summary", "")).strip(),
            tts_provider=tts_provider,
            approved_voice=approved_voice,
            approved_tts_model=approved_model,
            research_approved=False,
            screenplay_approved=False,
            narration_approved=False,
            story_hook=story_bundle["story_hook"],
            narrative_structure=story_bundle["narrative_structure"],
            thumbnail_path=str(default_thumb) if default_thumb.exists() else "",
            owner_id=session.username,
            is_demo_data=self.config.is_demo_mode,
            youtube_meta=story_bundle["youtube_meta"],
            research_dimensions=research_pack["dimensions"],
            timeline_milestones=research_pack["timeline_milestones"],
            sources=research_pack["sources"],
            claims=research_pack["claims"],
            characters=story_bundle["characters"],
            environments=story_bundle["environments"],
            chapters=story_bundle["chapters"],
        )

        workspace_info = write_isolated_project_workspace(
            project=project,
            projects_root=self.config.projects_root,
            repo_root=self.config.repo_root,
        )

        self.repo.upsert_project(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="CREATE_UNIVERSAL_PROJECT",
            project_id=project.project_id,
            details={
                "company": project.company,
                "category": project.video_category,
                "content_nature": project.content_nature,
                "chapters": len(project.chapters),
                "episode_pack_valid": workspace_info["valid"],
            },
        )
        if self.supabase.enabled:
            self.supabase.sync_project_metadata(project)
        self.logger.info(
            "projects",
            f"Created universal project '{project.title}' ({project.project_id}) "
            f"[{project.video_category}] with {len(project.chapters)} chapters and isolated episode pack.",
        )
        return project, workspace_info

    def create_project_from_wizard(
        self,
        payload: dict[str, Any],
        session: UserSession,
    ) -> DocumentaryProject:
        """Backward-compatible wrapper returning DocumentaryProject directly."""
        project, _ = self.create_universal_project(payload, session)
        return project

    def duplicate_project(self, project_id: str, session: UserSession) -> DocumentaryProject:
        """Duplicate an existing project into a brand-new isolated project workspace."""
        src = self.get_project(project_id)
        if not src:
            raise KeyError(f"Project not found: {project_id}")
        cloned = copy.deepcopy(src)
        cloned.project_id = f"proj_{_slugify(src.company)}_{uuid.uuid4().hex[:8]}"
        cloned.title = f"{src.title} (Copy)"
        cloned.status = ProductionState.DRAFT.value
        cloned.archived = False
        cloned.created_at = utc_now_iso()
        cloned.updated_at = utc_now_iso()
        cloned.recovery = {}
        for ch in cloned.chapters:
            ch["audio_status"] = "PENDING"
            ch["video_status"] = "PENDING"
            ch["audio_sha256"] = ""
            ch["video_sha256"] = ""
        write_isolated_project_workspace(cloned, self.config.projects_root, self.config.repo_root)
        self.repo.upsert_project(cloned)
        self.repo.record_audit_event(
            actor=session.username,
            action="DUPLICATE_PROJECT",
            project_id=cloned.project_id,
            details={"source_project_id": project_id},
        )
        return cloned

    def archive_project(self, project_id: str, archived: bool, session: UserSession) -> DocumentaryProject:
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        project.archived = bool(archived)
        self.repo.upsert_project(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="ARCHIVE_PROJECT" if archived else "UNARCHIVE_PROJECT",
            project_id=project_id,
        )
        return project

    def update_research_dimension(
        self,
        project_id: str,
        dimension_key: str,
        status: str,
        summary: str,
        why_it_happened: str,
        session: UserSession,
    ) -> DocumentaryProject:
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        if status not in {"supported", "not_applicable", "insufficient_public_evidence"}:
            raise ValidationError([f"Invalid research status: {status}"])
        dims = dict(project.research_dimensions or {})
        existing = dict(dims.get(dimension_key, {}))
        existing.update({"status": status, "summary": summary.strip(), "why_it_happened": why_it_happened.strip()})
        dims[dimension_key] = existing
        project.research_dimensions = dims
        self.repo.upsert_project(project)
        self._sync_project_episode_pack_if_isolated(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="EDIT_RESEARCH_DIMENSION",
            project_id=project_id,
            details={"dimension": dimension_key, "status": status},
        )
        return project

    def add_research_source(
        self,
        project_id: str,
        title: str,
        publisher: str,
        url: str,
        session: UserSession,
    ) -> DocumentaryProject:
        if not title.strip() or not publisher.strip() or not is_valid_https_url(url):
            raise ValidationError(["Source requires title, publisher, and a valid HTTPS URL."])
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        next_id = f"s{len(project.sources) + 1}"
        project.sources.append(
            {
                "id": next_id,
                "title": title.strip(),
                "publisher": publisher.strip(),
                "url": url.strip(),
            }
        )
        self.repo.upsert_project(project)
        self._sync_project_episode_pack_if_isolated(project)
        self.repo.record_audit_event(actor=session.username, action="ADD_SOURCE", project_id=project_id, details={"source_id": next_id})
        return project

    def approve_research(self, project_id: str, session: UserSession) -> DocumentaryProject:
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        project.research_approved = True
        self.repo.upsert_project(project)
        self.repo.record_audit_event(actor=session.username, action="APPROVE_RESEARCH", project_id=project_id)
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
                ch["speech_text"] = narration_display.strip()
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
        self._sync_project_episode_pack_if_isolated(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="EDIT_CHAPTER",
            project_id=project_id,
            details={"chapter_id": chapter_id, "ai_calls": 0},
        )
        self.logger.info("story_editor", f"Saved chapter '{chapter_id}' for '{project.company}' (0 AI calls).")
        return project

    def regenerate_scene_spec(
        self,
        project_id: str,
        chapter_id: str,
        shot_id: str,
        camera_angle: str,
        lighting: str,
        animation_instruction: str,
        session: UserSession,
    ) -> DocumentaryProject:
        """Update or refresh an individual scene's visual/camera/animation plan offline (0 API calls)."""
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        found = False
        for ch in project.chapters:
            if ch["id"] == chapter_id:
                for sh in ch.get("shots", []):
                    if sh.get("id") == shot_id:
                        sh["camera_angle"] = camera_angle.strip() or sh.get("camera_angle", "")
                        sh["lighting"] = lighting.strip() or sh.get("lighting", "")
                        sh["animation_instruction"] = animation_instruction.strip() or sh.get("animation_instruction", "")
                        found = True
                        break
        if not found:
            raise KeyError(f"Scene '{shot_id}' not found in chapter '{chapter_id}'.")
        self.repo.upsert_project(project)
        self._sync_project_episode_pack_if_isolated(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="REGENERATE_SCENE_SPEC",
            project_id=project_id,
            details={"chapter_id": chapter_id, "shot_id": shot_id},
        )
        return project

    def reorder_chapters(
        self,
        project_id: str,
        ordered_chapter_ids: list[str],
        session: UserSession,
    ) -> DocumentaryProject:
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
        self._sync_project_episode_pack_if_isolated(project)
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

    def save_voice_settings(
        self,
        project_id: str,
        tts_provider: str,
        voice_id: str,
        model_id: str,
        language: str,
        tone: str,
        speed: float,
        pronunciation_dict: dict[str, str],
        approve: bool,
        session: UserSession,
    ) -> DocumentaryProject:
        """Persist multi-provider voice settings (prevents robotic voices & silent provider switching)."""
        provider = self.tts_registry.get(tts_provider)
        ok, msg = provider.validate_voice_selection(voice_id)
        if not ok:
            raise ValidationError([msg])
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")

        project.tts_provider = tts_provider
        project.approved_voice = voice_id
        project.approved_tts_model = model_id
        project.language = language
        project.narration_style = tone
        project.narration_speed = max(0.75, min(1.25, float(speed)))
        project.pronunciation_dict = dict(pronunciation_dict or {})
        if approve:
            project.narration_approved = True

        self.repo.upsert_project(project)
        self._sync_project_episode_pack_if_isolated(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="SAVE_VOICE_SETTINGS",
            project_id=project_id,
            details={"provider": tts_provider, "voice": voice_id, "approved": project.narration_approved},
        )
        return project

    def approve_narration_config(self, project_id: str, session: UserSession) -> DocumentaryProject:
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        return self.save_voice_settings(
            project_id=project_id,
            tts_provider=project.tts_provider or "gemini_tts",
            voice_id=project.approved_voice or APPROVED_VOICE,
            model_id=project.approved_tts_model or APPROVED_TTS_MODEL,
            language=project.language,
            tone=project.narration_style,
            speed=project.narration_speed,
            pronunciation_dict=project.pronunciation_dict,
            approve=True,
            session=session,
        )

    def register_uploaded_audio(
        self,
        project_id: str,
        target_scope: str,
        filename: str,
        raw_bytes: bytes,
        session: UserSession,
    ) -> dict[str, Any]:
        """Validate & store user-uploaded WAV/MP3 narration inside the project's isolated folder."""
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        report = validate_uploaded_audio_bytes(filename, raw_bytes)
        if not report.get("valid"):
            raise ValidationError(report.get("errors") or ["Invalid audio file."])

        workspace = Path(project.project_workspace_dir or (self.config.projects_root / project.project_id))
        upload_dir = workspace / "uploaded_audio"
        upload_dir.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9_.\-]", "_", Path(filename).name)
        dst = upload_dir / f"{target_scope}_{safe_name}"
        dst.write_bytes(raw_bytes)

        meta = {
            **report,
            "stored_path": str(dst),
            "target_scope": target_scope,
            "uploaded_at": utc_now_iso(),
        }
        project.uploaded_audio_files[target_scope] = meta
        project.tts_provider = "user_uploaded"
        project.approved_voice = "user_recorded_narration"
        project.approved_tts_model = "user-upload-v1"
        if target_scope == "full_documentary":
            for ch in project.chapters:
                ch["audio_status"] = "VERIFIED_CACHED"
                ch["audio_sha256"] = report["sha256"][:24]
        else:
            for ch in project.chapters:
                if ch["id"] == target_scope:
                    ch["audio_status"] = "VERIFIED_CACHED"
                    ch["audio_sha256"] = report["sha256"][:24]
                    ch["measured_duration_sec"] = report.get("duration_seconds")
        self.repo.upsert_project(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="UPLOAD_NARRATION_AUDIO",
            project_id=project_id,
            details={"scope": target_scope, "filename": safe_name, "duration_seconds": report.get("duration_seconds")},
        )
        return meta

    def validate_project_episode_pack(self, project_id: str) -> dict[str, Any]:
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        pack = build_production_episode_pack(project)
        errors = validate_generated_episode_pack(pack, duration_bucket=project.duration_bucket)
        return {"valid": len(errors) == 0, "errors": errors, "episode_pack_path": project.episode_pack_path}

    def validate_project_output(self, project_id: str) -> dict[str, Any]:
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        mp4 = self.artifacts.find_local_final_mp4(project)
        return validate_completed_documentary_output(project, mp4_path=mp4)

    def pause_production(self, project_id: str, session: UserSession) -> DocumentaryProject:
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        project.status = ProductionState.PAUSED_USER.value
        active = self.repo.get_active_job(project_id)
        if active:
            active.status = ProductionState.PAUSED_USER.value
            active.error_message = "Paused by creator. Completed chapters remain preserved in checkpoints."
            self.repo.upsert_job(active)
        self.repo.upsert_project(project)
        self.repo.record_audit_event(actor=session.username, action="PAUSE_PRODUCTION", project_id=project_id)
        return project

    def cancel_production(self, project_id: str, confirmed: bool, session: UserSession) -> DocumentaryProject:
        if not confirmed:
            raise ValidationError(["Explicit confirmation is required before cancelling production."])
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        if project.project_id == "proj_nokia_v131" and not self.config.is_demo_mode:
            raise PermissionError("Cancelling the active live Nokia production is prohibited by studio policy.")
        project.status = ProductionState.CANCELLED.value
        active = self.repo.get_active_job(project_id)
        if active:
            active.status = ProductionState.CANCELLED.value
            active.error_message = "Cancelled by creator. Previously verified chapter caches were NOT deleted."
            self.repo.upsert_job(active)
        self.repo.upsert_project(project)
        self.repo.record_audit_event(actor=session.username, action="CANCEL_PRODUCTION", project_id=project_id)
        return project

    def retry_failed_chapter(
        self,
        project_id: str,
        chapter_id: str,
        session: UserSession,
    ) -> DocumentaryProject:
        project = self.get_project(project_id)
        if not project:
            raise KeyError(f"Project not found: {project_id}")
        found = False
        for ch in project.chapters:
            if ch["id"] == chapter_id:
                ch["audio_status"] = "VERIFIED_CACHED" if self.config.is_demo_mode else "PENDING"
                ch["video_status"] = "VERIFIED_CACHED" if self.config.is_demo_mode else "PENDING"
                found = True
                break
        if not found:
            raise KeyError(f"Chapter '{chapter_id}' not found.")
        self.repo.upsert_project(project)
        self.repo.record_audit_event(
            actor=session.username,
            action="RETRY_CHAPTER",
            project_id=project_id,
            details={"chapter_id": chapter_id, "demo": self.config.is_demo_mode},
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
        """Start or resume production with strict project isolation, validation & duplicate prevention."""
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

        # Ensure custom projects NEVER silently fall back to Nokia's episode pack!
        episode_pack_path = (project.episode_pack_path or "").strip().replace("\\", "/")
        if not episode_pack_path:
            raise ValidationError(["Project has no generated episode_pack.json. Regenerate episode pack first."])
        if project.project_id != "proj_nokia_v131" and "nokia_v13_documentary.json" in episode_pack_path:
            raise ValidationError(
                ["Project isolation error: custom project cannot execute Nokia's episode specification."]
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
            "episode_pack": episode_pack_path,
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

        # Verify selected TTS provider availability (never silently switch provider!)
        prov = self.tts_registry.get(project.tts_provider)
        prov_ok, prov_msg = prov.is_available(self.config)
        if not prov_ok:
            raise ValidationError([f"Selected TTS provider '{project.tts_provider}' unavailable: {prov_msg}"])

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
            technical_log=(
                f"Dispatched GitHub Actions workflow {self.config.github_workflow_file} on branch {self.config.github_branch} "
                f"for project={project.project_id} pack={episode_pack_path}."
            ),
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
            details={"job_id": job.job_id, "mode": job.production_mode, "episode_pack": episode_pack_path},
        )
        return job, project

    def restore_checkpoint_preview(self, project_id: str, session: UserSession) -> dict[str, Any]:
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

    def _sync_project_episode_pack_if_isolated(self, project: DocumentaryProject) -> None:
        """Keep isolated project episode_pack.json updated after edits (never touches Nokia's committed pack)."""
        if project.project_id == "proj_nokia_v131":
            return
        if project.project_workspace_dir:
            write_isolated_project_workspace(
                project=project,
                projects_root=self.config.projects_root,
                repo_root=self.config.repo_root,
            )
