"""Home Dashboard — Universal Studio Overview, Active Jobs, Quota & Provider Status."""
from __future__ import annotations

from pathlib import Path
import streamlit as st

from dashboard.components.layout import render_demo_data_banner, render_page_header
from dashboard.components.theme import render_badge, render_metric_card
from dashboard.models.schemas import UserSession
from dashboard.services.project_service import DashboardProjectService


def _navigate(page: str, project_id: str | None = None) -> None:
    if project_id:
        st.session_state["selected_project_id"] = project_id
    st.session_state["pending_navigation"] = page
    st.rerun()


def render(service: DashboardProjectService, session: UserSession) -> None:
    metrics = service.get_dashboard_metrics()
    quota = metrics["quota"]
    projects = service.list_projects(include_archived=False)
    nokia = service.get_project("proj_nokia_v131") or (projects[0] if projects else None)
    providers = service.tts_registry.list_descriptors(service.config)

    render_page_header(
        title="Studio Home",
        subtitle="Create 2–20 minute evidence-based documentaries on any company, business idea, or story without code.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(service)

    hero_l, hero_r = st.columns([3.2, 1.4])
    with hero_l:
        st.markdown(
            """
            <div class="bs-card">
                <h4 style="margin:0 0 0.3rem 0;">Universal No-Code Documentary Pipeline</h4>
                <p style="margin:0; opacity:0.88;">
                    Enter Any Topic or Prompt → Research Studio → Script Studio → Storyboard Studio → Voice Studio → Production Centre → Export Centre
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with hero_r:
        st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)
        if st.button("✨ Create New Video", type="primary", width="stretch", key="home_cta_create"):
            _navigate("Create Video")
        if st.button("📊 Open Production Centre", width="stretch", key="home_cta_tracker"):
            _navigate("Production Centre", nokia.project_id if nokia else None)

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_metric_card("Active Projects", str(metrics["active_projects"]), "In progress or paused")
    with k2:
        render_metric_card("Completed Videos", str(metrics["completed_documentaries"]), "Ready for review / done")
    with k3:
        render_metric_card("Queued Jobs", str(metrics["queued_jobs"]), "Waiting to run")
    with k4:
        render_metric_card("Paused Jobs", str(metrics["paused_jobs"]), "Checkpoints preserved")
    with k5:
        render_metric_card("Paid API Cost", f"${metrics['estimated_cost_usd']:.2f}", "Zero-Paid-API Mode ON")

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    left_col, right_col = st.columns([1.85, 1.15])

    with left_col:
        st.subheader("Active Production Spotlight (Nokia V1.3.1 Preserved)")
        if nokia:
            rec = nokia.recovery or {}
            completed_ch = len(rec.get("completed_audio_chapters", []))
            total_ch = max(1, len(nokia.chapters))
            pct = int(round((completed_ch / total_ch) * 100))

            with st.container(border=True):
                h_l, h_r = st.columns([3, 1.3])
                with h_l:
                    st.markdown(f"### {nokia.company} — V1.3.1 Documentary")
                    st.caption(f"{nokia.video_category} · {nokia.title}")
                with h_r:
                    st.markdown(
                        f"<div style='text-align:right;'>{render_badge(nokia.status)}</div>",
                        unsafe_allow_html=True,
                    )
                    if nokia.is_demo_data:
                        st.caption("Demonstration snapshot")

                st.progress(pct / 100.0, text=f"Chapters Completed & Cached: {completed_ch} of {total_ch} ({pct}%)")

                if rec.get("pause_reason"):
                    st.info(rec["pause_reason"])

                rc1, rc2 = st.columns(2)
                with rc1:
                    st.markdown(f"**Recommended Retry (IST):** {rec.get('earliest_retry_ist') or quota.recommended_retry_ist}")
                    st.markdown(f"**Voice Lock:** `{nokia.tts_provider}` / `{nokia.approved_voice}`")
                with rc2:
                    remaining = rec.get("remaining_chapters", [])
                    st.markdown(f"**Remaining Chapters:** {len(remaining)}")
                    st.markdown(f"**Renderer:** `{nokia.animation_style}`")

                b1, b2, b3 = st.columns(3)
                with b1:
                    if st.button("🔄 Production Centre", width="stretch", key="home_nokia_recovery"):
                        _navigate("Production Centre", nokia.project_id)
                with b2:
                    if st.button("🔎 Research Studio", width="stretch", key="home_nokia_research"):
                        _navigate("Research Studio", nokia.project_id)
                with b3:
                    if st.button("📝 Script Studio", width="stretch", key="home_nokia_story"):
                        _navigate("Script Studio", nokia.project_id)

    with right_col:
        st.subheader("Quota & Multi-Provider Status")
        with st.container(border=True):
            st.markdown(
                render_badge(
                    "PAUSED_QUOTA" if quota.quota_exhausted else "COMPLETED",
                    "Gemini Free Tier Paused (Demo)" if quota.quota_exhausted else "Zero-Paid-API Guard Active",
                ),
                unsafe_allow_html=True,
            )
            st.markdown(f"**Primary Approved Voice:** `{quota.approved_voice}` (`{quota.tts_model}`)")
            st.markdown(f"**Local Recorded Requests:** `{quota.confirmed_requests_used}` (Per-run cap: `{quota.configured_per_run_budget}`)")
            st.markdown(f"**Cached Audio Hits:** `{quota.cache_hits}` · **Last Success:** `{quota.last_successful_request_at[:16]}`")
            st.markdown(f"**Next Eligible Retry (IST):** `{quota.recommended_retry_ist}`")
            st.markdown("**Configured TTS Providers:**")
            for p in providers:
                st.caption(f"• {p.display_name} — {p.status.replace('_', ' ').title()}")
            if st.button("🎙️ Manage Providers in Voice Studio", width="stretch", key="home_open_voice"):
                _navigate("Voice Studio")

    st.subheader("Recent Projects")
    cols = st.columns(min(4, max(1, len(projects))))
    for idx, proj in enumerate(projects[:4]):
        with cols[idx % len(cols)]:
            with st.container(border=True):
                if proj.thumbnail_path and Path(proj.thumbnail_path).exists():
                    st.image(proj.thumbnail_path, width="stretch")
                st.markdown(f"**{proj.company}**")
                st.caption(f"{proj.video_category} · {proj.duration_bucket}")
                st.markdown(
                    render_badge(proj.status)
                    + (" " + render_badge("DRAFT", "DEMO") if proj.is_demo_data else ""),
                    unsafe_allow_html=True,
                )
                st.caption(f"{len(proj.chapters)} chapters · ~{round(proj.total_estimated_seconds / 60, 1)} min · {proj.language}")
                if st.button("Open Project", key=f"home_open_{proj.project_id}", width="stretch"):
                    _navigate("Research Studio", proj.project_id)
