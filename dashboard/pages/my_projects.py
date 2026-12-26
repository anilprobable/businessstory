"""Project Library — Saved Projects, Drafts, Completed Videos, Duplicate & Archive."""
from __future__ import annotations

import streamlit as st

from dashboard.components.layout import render_demo_data_banner, render_page_header
from dashboard.components.theme import render_badge
from dashboard.config.settings import VIDEO_CATEGORIES
from dashboard.models.schemas import ALL_PRODUCTION_STATES, UserSession
from dashboard.services.project_service import DashboardProjectService


def _open_in(page: str, project_id: str) -> None:
    st.session_state["selected_project_id"] = project_id
    st.session_state["pending_navigation"] = page
    st.rerun()


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Project Library",
        subtitle="Manage saved drafts, active documentaries, completed videos, historical runs, duplicate templates, and archives.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(service)

    f1, f2, f3, f4, f5 = st.columns([1.8, 1.1, 1.2, 0.9, 1.0])
    with f1:
        query = st.text_input("Search topic, company, or prompt", placeholder="Amul, D-Mart, Nokia...", key="proj_search")
    with f2:
        status_filter = st.selectbox("Status", options=["ALL", *ALL_PRODUCTION_STATES], key="proj_status_filter")
    with f3:
        cat_filter = st.selectbox("Category", options=["All", *VIDEO_CATEGORIES], key="proj_cat_filter")
    with f4:
        st.markdown("<div style='height:1.85rem'></div>", unsafe_allow_html=True)
        show_archived = st.checkbox("Archived", value=False, key="proj_show_archived")
    with f5:
        st.markdown("<div style='height:1.75rem'></div>", unsafe_allow_html=True)
        if st.button("✨ New Video", type="primary", width="stretch", key="proj_new_btn"):
            st.session_state["pending_navigation"] = "Create Video"
            st.rerun()

    projects = service.list_projects(
        company_query=query,
        status="" if status_filter == "ALL" else status_filter,
        category="" if cat_filter == "All" else cat_filter,
        include_archived=show_archived,
    )

    if not projects:
        st.info("No projects match your current filters.")
        return

    for proj in projects:
        audio_done = sum(1 for c in proj.chapters if c.get("audio_status") == "VERIFIED_CACHED")
        total_ch = max(1, len(proj.chapters))
        proj_jobs = service.list_jobs(project_id=proj.project_id)

        with st.container(border=True):
            top_l, top_r = st.columns([3.4, 1.6])
            with top_l:
                arch_tag = " *(Archived)*" if proj.archived else ""
                st.markdown(f"### {proj.company} — {proj.title}{arch_tag}")
                st.caption(
                    f"ID: `{proj.project_id}` · Category: **{proj.video_category}** · {proj.language} · "
                    f"{proj.duration_bucket} · Created {proj.created_at[:10]}"
                )
            with top_r:
                badges = render_badge(proj.status)
                if proj.content_nature != "factual":
                    badges += " " + render_badge("SCRIPT_READY", proj.content_nature.replace("_", " ").title())
                if proj.is_demo_data:
                    badges += " " + render_badge("DRAFT", "DEMO")
                st.markdown(f"<div style='text-align:right;'>{badges}</div>", unsafe_allow_html=True)

            m1, m2, m3, m4 = st.columns(4)
            m1.markdown(f"**Chapters:** {len(proj.chapters)} (~{round(proj.total_estimated_seconds / 60, 1)} min)")
            m2.markdown(f"**Audio Saved:** {audio_done}/{len(proj.chapters)} (`{proj.tts_provider}`)")
            m3.markdown(f"**Gates:** R {'✅' if proj.research_approved else '⏳'} · S {'✅' if proj.screenplay_approved else '⏳'} · V {'✅' if proj.narration_approved else '⏳'}")
            m4.markdown(f"**Executions:** {len(proj_jobs)} run(s)")

            st.progress(audio_done / total_ch)

            b1, b2, b3, b4, b5, b6 = st.columns(6)
            with b1:
                if st.button("🔎 Research", key=f"mp_res_{proj.project_id}", width="stretch"):
                    _open_in("Research Studio", proj.project_id)
            with b2:
                if st.button("📝 Script", key=f"mp_story_{proj.project_id}", width="stretch"):
                    _open_in("Script Studio", proj.project_id)
            with b3:
                if st.button("🎬 Storyboard", key=f"mp_scene_{proj.project_id}", width="stretch"):
                    _open_in("Storyboard Studio", proj.project_id)
            with b4:
                if st.button("📊 Produce", key=f"mp_track_{proj.project_id}", width="stretch"):
                    _open_in("Production Centre", proj.project_id)
            with b5:
                if st.button("📋 Duplicate", key=f"mp_dup_{proj.project_id}", width="stretch"):
                    cloned = service.duplicate_project(proj.project_id, session)
                    st.success(f"Duplicated into isolated project `{cloned.project_id}`.")
                    st.rerun()
            with b6:
                lbl = "♻️ Restore" if proj.archived else "🗄️ Archive"
                if st.button(lbl, key=f"mp_arch_{proj.project_id}", width="stretch"):
                    service.archive_project(proj.project_id, archived=not proj.archived, session=session)
                    st.rerun()

            if proj_jobs:
                with st.expander(f"Historical Executions ({len(proj_jobs)})", expanded=False):
                    for j in proj_jobs[:5]:
                        st.caption(
                            f"• `{j.job_id}` | {j.status} | mode=`{j.production_mode}` | "
                            f"TTS calls={j.new_tts_requests_made} | cache_hits={j.cache_hits} | {j.updated_at[:19]}"
                        )
