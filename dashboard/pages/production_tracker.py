"""Production Centre — Stage Status, Isolated Episode Execution, Pause/Resume/Retry/Cancel & Recovery."""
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
        title="Production Centre",
        subtitle="Track research, script, narration, and chapter rendering progress with safe Pause, Resume, Retry, and Cancel controls.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "DEMO MODE simulates V1.3.1 recovery locally with isolated project folders. Ongoing Nokia production is never interrupted.",
    )

    project = render_project_selector(service, key_prefix="tracker")
    if not project:
        return

    jobs = service.list_jobs(project_id=project.project_id)
    latest_job = jobs[0] if jobs else None
    rec = project.recovery or {}
    quota = service.get_quota_snapshot()
    pack_val = service.validate_project_episode_pack(project.project_id)

    audio_done = sum(1 for c in project.chapters if c.get("audio_status") == "VERIFIED_CACHED")
    video_done = sum(1 for c in project.chapters if c.get("video_status") == "VERIFIED_CACHED")
    total_ch = max(1, len(project.chapters))
    overall_pct = int(
        round(
            (
                (1 if project.research_approved else 0)
                + (1 if project.screenplay_approved else 0)
                + (1 if project.narration_approved else 0)
                + (audio_done / total_ch) * 3.5
                + (video_done / total_ch) * 3.5
            )
            / 10.0
            * 100
        )
    )

    # Top 4 Gate / Progress Status Strip
    g1, g2, g3, g4 = st.columns(4)
    with g1:
        with st.container(border=True):
            st.caption("1. Research Status")
            st.markdown(render_badge("COMPLETED" if project.research_approved else "DRAFT", "Approved" if project.research_approved else "Pending"), unsafe_allow_html=True)
    with g2:
        with st.container(border=True):
            st.caption("2. Script Status")
            st.markdown(render_badge("COMPLETED" if project.screenplay_approved else "DRAFT", "Approved" if project.screenplay_approved else "Draft"), unsafe_allow_html=True)
    with g3:
        with st.container(border=True):
            st.caption("3. Narration Status")
            st.markdown(f"**{audio_done}/{len(project.chapters)}** chapters (`{project.tts_provider}`)")
    with g4:
        with st.container(border=True):
            st.caption("4. Chapter Rendering Status")
            st.markdown(f"**{video_done}/{len(project.chapters)}** chapters · Overall **{overall_pct}%**")

    # Header Status Card
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([2.2, 1.3, 1.3, 1.3])
        with c1:
            st.markdown(f"### {project.company} — `{project.project_id}`")
            st.caption(f"Episode Pack: `{project.episode_pack_path or 'Not generated'}` · Schema Valid: {'✅' if pack_val['valid'] else '⚠️'}")
        with c2:
            st.markdown("**Current State**")
            st.markdown(render_badge(project.status), unsafe_allow_html=True)
        with c3:
            st.markdown("**Overall Progress**")
            st.progress(overall_pct / 100.0, text=f"{overall_pct}%")
        with c4:
            st.markdown("**Next Eligible Retry (IST)**")
            st.caption(rec.get("earliest_retry_ist") or quota.recommended_retry_ist)

        if latest_job and latest_job.error_message:
            st.warning(f"**Status Note:** {latest_job.error_message}")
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

    # Left: Chapter-Level Progress + Retry | Right: Execution & Recovery Controls
    ch_col, rec_col = st.columns([1.45, 1.35])

    with ch_col:
        st.subheader("Chapter Progress & Single-Chapter Retry")
        for ch in project.chapters:
            a_ok = ch.get("audio_status") == "VERIFIED_CACHED"
            v_ok = ch.get("video_status") == "VERIFIED_CACHED"
            with st.container(border=True):
                cc1, cc2, cc3, cc4 = st.columns([2.0, 0.9, 0.9, 0.9])
                with cc1:
                    st.markdown(f"**{ch['title']}**")
                    st.caption(f"ID: `{ch['id']}` · ~{ch.get('target_seconds', 72)}s")
                with cc2:
                    st.markdown(render_badge("COMPLETED" if a_ok else "DRAFT", "Audio OK" if a_ok else "Pending"), unsafe_allow_html=True)
                with cc3:
                    st.markdown(render_badge("COMPLETED" if v_ok else "DRAFT", "Video OK" if v_ok else "Pending"), unsafe_allow_html=True)
                with cc4:
                    if not (a_ok and v_ok):
                        if st.button("🔁 Retry", key=f"retry_ch_{project.project_id}_{ch['id']}", width="stretch"):
                            service.retry_failed_chapter(project.project_id, ch["id"], session)
                            st.success(f"Retried chapter `{ch['id']}` (DEMO safe).")
                            st.rerun()

    with rec_col:
        st.subheader("Execution & V1.3.1 Recovery Controls")
        with st.container(border=True):
            # Quick Pause / Restore / Cancel controls
            qc1, qc2 = st.columns(2)
            with qc1:
                if st.button("⏸️ Pause Project", width="stretch", key=f"pc_pause_{project.project_id}"):
                    service.pause_production(project.project_id, session)
                    st.info("Production paused cleanly; verified chapter caches preserved.")
                    st.rerun()
            with qc2:
                if st.button("📦 Restore Checkpoint", width="stretch", key=f"pc_restore_{project.project_id}"):
                    restored = service.restore_checkpoint_preview(project.project_id, session)
                    st.success(
                        f"Preserved {restored['restored_audio_chapters']} audio & {restored['restored_video_chapters']} video chapters."
                    )
                    st.rerun()

            st.divider()
            mode = st.selectbox(
                "Production Mode",
                options=["RESUME", "FULL", "AUDIO_ONLY", "RENDER_ONLY"],
                index=0,
                key="rec_mode_select",
            )
            max_tts = st.slider(
                "Max New TTS Requests This Run (Free-Tier Cap)",
                min_value=1,
                max_value=10,
                value=min(5, service.config.default_max_new_tts_requests),
                key="rec_max_tts",
            )
            prev_run_id = st.text_input(
                "Previous GitHub Run ID (Optional)",
                value=str(rec.get("run_id", "")) if str(rec.get("run_id", "")).isdigit() else "",
                key="rec_prev_run_id",
            )

            reuse_audio = st.checkbox("Reuse verified chapter audio (Recommended)", value=True, key="rec_reuse_audio")
            reuse_video = st.checkbox("Reuse rendered chapter videos (Recommended)", value=True, key="rec_reuse_video")
            force_audio = not reuse_audio
            force_video = not reuse_video

            confirm_force = False
            if force_audio or force_video:
                st.warning("Disabling reuse forces regeneration and consumes additional quota/time.")
                confirm_force = st.checkbox(
                    "I explicitly confirm forced regeneration of existing outputs.",
                    value=False,
                    key="rec_confirm_force",
                )

            confirm_run = st.checkbox(
                "I confirm this project-isolated request and Zero-Paid-API Mode ($0.00).",
                value=False,
                key="rec_confirm_run",
            )

            btn_text = (
                "🧪 Simulate Resume in Demo Mode (0 API Calls)"
                if service.config.is_demo_mode
                else "🚀 Resume / Dispatch Production Workflow"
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
                    st.success(f"Job `{job.job_id}` processed → Status `{job.status}`.")
                    st.rerun()
                except (ValidationError, DuplicateSubmissionError, PermissionError, GitHubControlPlaneError) as exc:
                    st.error(str(exc))

            st.divider()
            with st.expander("🛑 Cancel Production (Requires Confirmation)", expanded=False):
                cancel_confirm = st.checkbox(
                    "Confirm cancel (existing cached chapters are preserved, not deleted).",
                    value=False,
                    key=f"pc_cancel_chk_{project.project_id}",
                )
                if st.button("Cancel Production", disabled=not cancel_confirm, key=f"pc_cancel_btn_{project.project_id}", width="stretch"):
                    try:
                        service.cancel_production(project.project_id, confirmed=cancel_confirm, session=session)
                        st.warning("Project marked CANCELLED without deleting cached artifacts.")
                        st.rerun()
                    except (ValidationError, PermissionError) as exc:
                        st.error(str(exc))

        # Execution Logs
        if jobs:
            st.markdown("#### Execution Logs & Job History")
            for j in jobs[:6]:
                with st.expander(f"Job `{j.job_id}` (Run `{j.workflow_run_id or 'local'}`) — {j.status}", expanded=False):
                    st.markdown(
                        f"- **Mode:** `{j.production_mode}` · **New TTS:** {j.new_tts_requests_made} · "
                        f"**Cache Hits:** {j.cache_hits} · **Started:** `{j.started_at[:19]}`"
                    )
                    if j.technical_log:
                        st.code(j.technical_log, language="text")
