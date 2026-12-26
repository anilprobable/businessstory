"""My Projects — Manage all documentary workspaces, approvals, and quick jumps."""
from __future__ import annotations

import streamlit as st

from dashboard.components.layout import render_demo_data_banner, render_page_header
from dashboard.components.theme import render_badge
from dashboard.models.schemas import ALL_PRODUCTION_STATES, UserSession
from dashboard.services.project_service import DashboardProjectService


def _open_in(page: str, project_id: str) -> None:
    st.session_state["selected_project_id"] = project_id
    st.session_state["pending_navigation"] = page
    st.rerun()


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="My Projects",
        subtitle="Browse, search, and jump straight into editing, voice approval, storyboards, or tracking.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(service)

    f1, f2, f3, f4 = st.columns([2, 1.3, 1.3, 1])
    with f1:
        query = st.text_input("Search company or title", placeholder="e.g., Nokia, Amul, Infosys", key="proj_search")
    with f2:
        status_filter = st.selectbox("Status", options=["ALL", *ALL_PRODUCTION_STATES], key="proj_status_filter")
    with f3:
        all_projects = service.list_projects()
        industries = ["All"] + sorted({p.industry for p in all_projects if p.industry})
        industry_filter = st.selectbox("Industry", options=industries, key="proj_ind_filter")
    with f4:
        st.markdown("<div style='height:1.75rem'></div>", unsafe_allow_html=True)
        if st.button("✨ New Video", type="primary", width="stretch", key="proj_new_btn"):
            st.session_state["pending_navigation"] = "Create Video"
            st.rerun()

    projects = service.list_projects(
        company_query=query,
        status="" if status_filter == "ALL" else status_filter,
        industry="" if industry_filter == "All" else industry_filter,
    )

    if not projects:
        st.info("No documentary projects match your current filters.")
        return

    for proj in projects:
        audio_done = sum(1 for c in proj.chapters if c.get("audio_status") == "VERIFIED_CACHED")
        total_ch = max(1, len(proj.chapters))
        with st.container(border=True):
            top_l, top_r = st.columns([3.5, 1.5])
            with top_l:
                st.markdown(f"### {proj.company} — {proj.title}")
                st.caption(
                    f"{proj.industry} · {proj.country} · {proj.language} · {proj.duration_bucket} "
                    f"· Created {proj.created_at[:10]}"
                )
            with top_r:
                badges = render_badge(proj.status)
                if proj.is_demo_data:
                    badges += " " + render_badge("DRAFT", "DEMO DATA")
                st.markdown(f"<div style='text-align:right;'>{badges}</div>", unsafe_allow_html=True)

            m1, m2, m3, m4 = st.columns(4)
            with m1:
                st.markdown(f"**Chapters:** {len(proj.chapters)} (~{round(proj.total_estimated_seconds / 60, 1)} min)")
            with m2:
                st.markdown(f"**Audio Cached:** {audio_done}/{len(proj.chapters)}")
            with m3:
                st.markdown(f"**Screenplay:** {'✅ Approved' if proj.screenplay_approved else '⏳ Draft'}")
            with m4:
                st.markdown(f"**Voice Lock:** {'✅ Achird' if proj.narration_approved else '⏳ Pending'}")

            st.progress(audio_done / total_ch)

            b1, b2, b3, b4, b5 = st.columns(5)
            with b1:
                if st.button("📝 Story Editor", key=f"mp_story_{proj.project_id}", width="stretch"):
                    _open_in("Story Editor", proj.project_id)
            with b2:
                if st.button("🎙️ Voice Studio", key=f"mp_voice_{proj.project_id}", width="stretch"):
                    _open_in("Voice Studio", proj.project_id)
            with b3:
                if st.button("🎬 Scene Studio", key=f"mp_scene_{proj.project_id}", width="stretch"):
                    _open_in("Scene Studio", proj.project_id)
            with b4:
                if st.button("📊 Tracker", key=f"mp_track_{proj.project_id}", width="stretch"):
                    _open_in("Production Tracker", proj.project_id)
            with b5:
                if st.button("🎞️ Deliverables", key=f"mp_lib_{proj.project_id}", width="stretch"):
                    _open_in("Video Library", proj.project_id)
