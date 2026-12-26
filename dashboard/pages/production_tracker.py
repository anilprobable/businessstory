"""Production Tracker & V1.3.1 Checkpoint Recovery Control Plane."""
from __future__ import annotations

import streamlit as st

from dashboard.components.layout import (
    render_demo_data_banner,
    render_page_header,
    render_project_selector,
)
from dashboard.components.theme import render_badge
from dashboard.models.schemas import PIPELINE_STAGES, UserSession
from dashboard.services.github_service import GitHubControlPlaneError
from dashboard.services.project_service import DashboardProjectService, DuplicateSubmissionError
from dashboard.services.validation_service import ValidationError


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Production Tracker & Recovery",
        subtitle="Monitor all 10 production stages, inspect chapter checkpoints, and resume paused runs safely.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "DEMO MODE simulates V1.3.1 recovery locally. No real GitHub Actions workflows or Gemini TTS calls are triggered.",
    )

    project = render_project_selector(service, key_prefix="tracker")
    if not project:
        return

    jobs = service.list_jobs(project_id=project.project_id)
    latest_job = jobs[0] if jobs else None
    rec = project.recovery or {}
    quota = service.get_quota_snapshot()

    # Header Status Card
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([2.2, 1.3, 1.3, 1.3])
        with c1:
            st.markdown(f"### {project.company} — Production Status")
            st.caption(project.title)
        with c2:
            st.markdown("**Current State**")
            st.markdown(render_badge(project.status), unsafe_allow_html=True)
        with c3:
            audio_done = sum(1 for c in project.chapters if c.get("audio_status") == "VERIFIED_CACHED")
            video_done = sum(1 for c in project.chapters if c.get("video_status") == "VERIFIED_CACHED")
            st.markdown("**Chapters Saved**")
            st.markdown(f"Audio: **{audio_done}/{len(project.chapters)}** · Video: **{video_done}/{len(project.chapters)}**")
        with c4:
            st.markdown("**Recommended Retry (IST)**")
            st.caption(rec.get("earliest_retry_ist") or quota.recommended_retry_ist)

        if latest_job and latest_job.error_message:
            st.warning(f"**Plain-Language Status Note:** {latest_job.error_message}")
        elif rec.get("pause_reason"):
            st.info(f"**Recovery Note:** {rec['pause_reason']}")

    # 10-Stage Pipeline Progress
    st.subheader("10-Stage Production Pipeline")
    stage_statuses = latest_job.stage_statuses if latest_job else {}
    row1 = st.columns(5)
    row2 = st.columns(5)
    for idx, stage in enumerate(PIPELINE_STAGES):
        col = row1[idx] if idx < 5 else row2[idx - 5]
        st_status = stage_statuses.get(stage["key"], "PENDING")
        badge_map = {
            "COMPLETED": ("COMPLETED", "Done"),
            "IN_PROGRESS": ("RENDERING", "In Progress"),
            "PAUSED_QUOTA": ("PAUSED_QUOTA", "Paused (Quota)"),
            "PAUSED_BUDGET": ("PAUSED_BUDGET", "Paused (Budget)"),
            "QUEUED": ("QUEUED", "Queued"),
            "FAILED": ("FAILED", "Needs Review"),
            "PENDING": ("DRAFT", "Pending"),
        }
        b_key, b_txt = badge_map.get(st_status, ("DRAFT", st_status))
        with col:
            st.markdown(
                f"""
                <div class="bs-stage-pill">
                    <div style="font-size:0.75rem; opacity:0.75;">Stage {stage['number']}</div>
                    <div style="font-weight:700; margin:0.15rem 0 0.35rem 0;">{stage['label']}</div>
                    {render_badge(b_key, b_txt)}
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()

    # Left: Chapter-Level Progress | Right: V1.3.1 Production Recovery Controls
    ch_col, rec_col = st.columns([1.45, 1.35])

    with ch_col:
        st.subheader("Chapter-Level Progress")
        completed_list = [c for c in project.chapters if c.get("audio_status") == "VERIFIED_CACHED"]
        pending_list = [c for c in project.chapters if c.get("audio_status") != "VERIFIED_CACHED"]
        st.caption(
            f"Completed & Cached: **{len(completed_list)}** · Pending Remaining: **{len(pending_list)}**"
        )
        for ch in project.chapters:
            a_ok = ch.get("audio_status") == "VERIFIED_CACHED"
            v_ok = ch.get("video_status") == "VERIFIED_CACHED"
            with st.container(border=True):
                cc1, cc2, cc3 = st.columns([2.2, 1.0, 1.0])
                with cc1:
                    st.markdown(f"**{ch['title']}**")
                    st.caption(f"ID: `{ch['id']}` · Target ~{ch.get('target_seconds', 72)}s")
                with cc2:
                    st.markdown(
                        render_badge("COMPLETED" if a_ok else "DRAFT", "Audio Saved" if a_ok else "Audio Pending"),
                        unsafe_allow_html=True,
                    )
                with cc3:
                    st.markdown(
                        render_badge("COMPLETED" if v_ok else "DRAFT", "Video Saved" if v_ok else "Video Pending"),
                        unsafe_allow_html=True,
                    )

    with rec_col:
        st.subheader("V1.3.1 Production Recovery Controls")
        with st.container(border=True):
            st.markdown(
                "All completed chapter audio and videos are **preserved and reused by default** "
                "so you never waste free-tier API calls."
            )

            if st.button("📦 Restore Previous Checkpoint Metadata", width="stretch", key="rec_restore_btn"):
                restored = service.restore_checkpoint_preview(project.project_id, session)
                st.success(
                    f"Checkpoint verified ({restored['artifact_name']}): "
                    f"{restored['restored_audio_chapters']} audio & {restored['restored_video_chapters']} video chapters preserved; "
                    f"{len(restored['remaining_chapters'])} remaining."
                )
                st.rerun()

            st.divider()
            mode = st.selectbox(
                "Production Mode",
                options=["RESUME", "FULL", "AUDIO_ONLY", "RENDER_ONLY"],
                index=0,
                help="RESUME automatically skips all verified cached chapters and continues where production paused.",
                key="rec_mode_select",
            )
            max_tts = st.slider(
                "Max New Gemini TTS Requests This Run (Free-Tier Safe Cap)",
                min_value=1,
                max_value=10,
                value=min(5, service.config.default_max_new_tts_requests),
                key="rec_max_tts",
            )
            prev_run_id = st.text_input(
                "Previous GitHub Run ID (Optional — blank = auto-latest)",
                value=str(rec.get("run_id", "")) if str(rec.get("run_id", "")).isdigit() else "",
                key="rec_prev_run_id",
            )

            reuse_audio = st.checkbox("Reuse verified chapter audio (Recommended)", value=True, key="rec_reuse_audio")
            reuse_video = st.checkbox("Reuse rendered chapter videos (Recommended)", value=True, key="rec_reuse_video")
            force_audio = not reuse_audio
            force_video = not reuse_video

            confirm_force = False
            if force_audio or force_video:
                st.warning(
                    "Warning: Disabling reuse will force regeneration of already-completed chapter outputs "
                    "and consume additional quota/time."
                )
                confirm_force = st.checkbox(
                    "I explicitly confirm forced regeneration of existing outputs.",
                    value=False,
                    key="rec_confirm_force",
                )

            confirm_run = st.checkbox(
                "I confirm this production request and acknowledge zero-paid-API mode ($0.00).",
                value=False,
                key="rec_confirm_run",
            )

            btn_text = (
                "🧪 Simulate Resume in Demo Mode (0 API Calls)"
                if service.config.is_demo_mode
                else "🚀 Resume / Trigger Production Workflow"
            )
            if st.button(btn_text, type="primary", width="stretch", key="rec_trigger_btn"):
                try:
                    job, _ = service.trigger_or_resume_production(
                        project_id=project.project_id,
                        production_mode=mode,
                        max_new_tts_requests=int(max_tts),
                        previous_run_id=prev_run_id.strip(),
                        force_regenerate_audio=force_audio,
                        force_regenerate_video=force_video,
                        confirmed_by_user=confirm_run,
                        confirmed_force_regeneration=confirm_force,
                        session=session,
                    )
                    st.success(f"Production request processed: Job `{job.job_id}` → Status `{job.status}`.")
                    st.rerun()
                except (ValidationError, DuplicateSubmissionError, PermissionError, GitHubControlPlaneError) as exc:
                    st.error(str(exc))

        # Run History & Technical Log (Expandable)
        if jobs:
            st.markdown("#### Recent Runs")
            for j in jobs[:5]:
                with st.expander(f"Run `{j.workflow_run_id or j.job_id}` — {j.status} ({j.started_at[:16]})", expanded=False):
                    st.markdown(
                        f"- **Mode:** `{j.production_mode}` · **New TTS Requests:** {j.new_tts_requests_made} · "
                        f"**Cache Hits:** {j.cache_hits} · **Record Type:** {'DEMO' if j.is_demo_data else 'LIVE'}"
                    )
                    if j.technical_log:
                        st.code(j.technical_log, language="text")
