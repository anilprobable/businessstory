"""Deterministic Mock Backend Service for DEMO MODE.

Simulates V1.3.1 workflow execution, checkpoint restoration, and quota-safe resume
without making ANY Gemini API calls, GitHub Actions triggers, or Remotion renders.
"""
from __future__ import annotations

import uuid
from typing import Any

from dashboard.models.schemas import (
    PIPELINE_STAGES,
    DocumentaryProject,
    ProductionJob,
    ProductionState,
    utc_now_iso,
)
from dashboard.services.logging_service import DashboardLogger
from dashboard.services.validation_service import validate_workflow_dispatch_inputs


class MockBackendService:
    """Zero-cost deterministic mock control plane used in DEMO MODE and tests."""

    def __init__(self, logger: DashboardLogger) -> None:
        self.logger = logger

    def simulate_workflow_dispatch(
        self,
        project: DocumentaryProject,
        raw_inputs: dict[str, Any],
        idempotency_key: str,
    ) -> tuple[ProductionJob, DocumentaryProject]:
        """Simulate starting or resuming a V1.3.1 documentary workflow locally."""
        sanitized = validate_workflow_dispatch_inputs(raw_inputs)
        mode = sanitized["production_mode"]
        max_tts = int(sanitized["max_new_tts_requests"])
        force_audio = bool(sanitized["force_regenerate_audio"])
        force_video = bool(sanitized["force_regenerate_video"])

        chapters = list(project.chapters)
        reused_audio = 0
        reused_video = 0
        new_tts_simulated = 0

        for ch in chapters:
            if not force_audio and ch.get("audio_status") == "VERIFIED_CACHED":
                reused_audio += 1
            elif mode != "RENDER_ONLY":
                if new_tts_simulated < max_tts:
                    ch["audio_status"] = "VERIFIED_CACHED"
                    ch["audio_sha256"] = f"mock_sha256_achird_{ch['id']}"
                    ch["measured_duration_sec"] = float(ch.get("target_seconds", 72))
                    new_tts_simulated += 1
                else:
                    ch["audio_status"] = "PENDING"
            if not force_video and ch.get("video_status") == "VERIFIED_CACHED":
                reused_video += 1
            elif mode != "AUDIO_ONLY" and ch.get("audio_status") == "VERIFIED_CACHED":
                ch["video_status"] = "VERIFIED_CACHED"
                ch["video_sha256"] = f"mock_sha256_1080p_{ch['id']}"

        remaining = [ch["id"] for ch in chapters if ch.get("audio_status") != "VERIFIED_CACHED"]
        completed_audio = [ch["id"] for ch in chapters if ch.get("audio_status") == "VERIFIED_CACHED"]
        completed_video = [ch["id"] for ch in chapters if ch.get("video_status") == "VERIFIED_CACHED"]

        if remaining:
            new_status = ProductionState.PAUSED_BUDGET.value
            current_stage = "narration"
            error_msg = (
                f"DEMO SIMULATION: Per-run budget reached ({new_tts_simulated}/{max_tts} simulated requests). "
                f"{len(completed_audio)}/{len(chapters)} chapters cached; {len(remaining)} chapters remaining for next resume."
            )
            stage_statuses = {
                "research": "COMPLETED",
                "evidence_verification": "COMPLETED",
                "screenplay": "COMPLETED",
                "narration": "PAUSED_BUDGET",
                "cast_environment": "COMPLETED",
                "animation": "IN_PROGRESS",
                "chapter_rendering": "IN_PROGRESS",
                "final_assembly": "PENDING",
                "quality_verification": "PENDING",
                "ready_for_review": "PENDING",
            }
        else:
            new_status = ProductionState.READY_FOR_MANUAL_REVIEW.value
            current_stage = "ready_for_review"
            error_msg = ""
            stage_statuses = {st["key"]: "COMPLETED" for st in PIPELINE_STAGES}

        project.chapters = chapters
        project.status = new_status
        project.recovery = {
            **project.recovery,
            "run_id": f"mock-{uuid.uuid4().hex[:8]}",
            "status": new_status,
            "completed_audio_chapters": completed_audio,
            "completed_video_chapters": completed_video,
            "remaining_chapters": remaining,
            "pause_reason": error_msg,
            "is_demo_data": True,
            "updated_at": utc_now_iso(),
        }

        job = ProductionJob(
            job_id=f"job_mock_{uuid.uuid4().hex[:8]}",
            project_id=project.project_id,
            status=new_status,
            production_mode=mode,
            workflow_run_id=project.recovery["run_id"],
            workflow_url="",
            current_stage=current_stage,
            stage_statuses=stage_statuses,
            max_new_tts_requests=max_tts,
            new_tts_requests_made=new_tts_simulated,
            cache_hits=reused_audio,
            force_regenerate_audio=force_audio,
            force_regenerate_video=force_video,
            error_message=error_msg,
            technical_log=(
                f"[DEMO MOCK RUN] mode={mode} max_tts={max_tts} "
                f"reused_audio={reused_audio} reused_video={reused_video} "
                f"simulated_new_tts={new_tts_simulated} remaining={len(remaining)} "
                "(0 real Gemini API calls, 0 GitHub Actions triggered)"
            ),
            idempotency_key=idempotency_key,
            is_demo_data=True,
        )

        self.logger.info(
            "mock_backend",
            f"Simulated {mode} workflow for '{project.company}': status={new_status}, "
            f"reused_audio={reused_audio}, simulated_new_tts={new_tts_simulated}.",
        )
        return job, project
