"""Export Centre — Deliverables Download, Preview, References & Section 18 Output Validation."""
from __future__ import annotations

from pathlib import Path
import streamlit as st

from dashboard.components.layout import render_demo_data_banner, render_page_header
from dashboard.components.theme import render_badge
from dashboard.config.settings import VIDEO_CATEGORIES
from dashboard.models.schemas import ALL_PRODUCTION_STATES, UserSession
from dashboard.services.project_service import DashboardProjectService


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Export Centre",
        subtitle="Preview finished documentaries, verify final output quality checks, and download all YouTube & editorial deliverables.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "Large MP4 files stay outside SQLite. All editorial, SRT, YouTube metadata, tags, references & summary bundles are ready.",
    )

    all_projects = service.list_projects(include_archived=False)
    f1, f2, f3 = st.columns([2, 1.3, 1.3])
    with f1:
        search_q = st.text_input("Search project", placeholder="Filter by company, topic, or title...", key="lib_search")
    with f2:
        status_f = st.selectbox("Production Status", options=["ALL", *ALL_PRODUCTION_STATES], key="lib_status")
    with f3:
        cat_f = st.selectbox("Video Category", options=["All", *VIDEO_CATEGORIES], key="lib_cat")

    filtered = service.list_projects(
        company_query=search_q,
        status="" if status_f == "ALL" else status_f,
        category="" if cat_f == "All" else cat_f,
        include_archived=False,
    )

    if not filtered:
        st.info("No projects match your current filters.")
        return

    selected_lib_pid = st.session_state.get("selected_project_id", filtered[0].project_id)
    if selected_lib_pid not in [p.project_id for p in filtered]:
        selected_lib_pid = filtered[0].project_id

    cols = st.columns(min(3, len(filtered)))
    for idx, proj in enumerate(filtered[:6]):
        with cols[idx % len(cols)]:
            with st.container(border=True):
                if proj.thumbnail_path and Path(proj.thumbnail_path).exists():
                    st.image(proj.thumbnail_path, width="stretch")
                st.markdown(f"#### {proj.company}")
                st.caption(f"{proj.video_category} · {proj.language} · ~{round(proj.total_estimated_seconds / 60, 1)} min")
                st.markdown(render_badge(proj.status), unsafe_allow_html=True)
                if st.button(
                    "📦 Open Export Centre",
                    key=f"lib_select_{proj.project_id}",
                    type="primary" if proj.project_id == selected_lib_pid else "secondary",
                    width="stretch",
                ):
                    st.session_state["selected_project_id"] = proj.project_id
                    st.rerun()

    st.divider()

    active_proj = service.get_project(selected_lib_pid) or filtered[0]
    qc = service.validate_project_output(active_proj.project_id)

    st.subheader(f"Deliverables & Output Validation — {active_proj.company}")
    prev_col, dl_col = st.columns([1.15, 1.85])

    with prev_col:
        with st.container(border=True):
            st.markdown("#### Video Preview")
            local_mp4 = service.artifacts.find_local_final_mp4(active_proj)
            if local_mp4:
                st.video(str(local_mp4))
                st.success(f"Playing verified render: `{local_mp4.name}`")
            else:
                if active_proj.thumbnail_path and Path(active_proj.thumbnail_path).exists():
                    st.image(active_proj.thumbnail_path, width="stretch", caption="Documentary Thumbnail Preview")
                st.info("Final MP4 appears here once rendered locally or downloaded from GitHub Actions artifacts.")

        with st.container(border=True):
            st.markdown("#### Output Validation Checklist (Pre-Completion Gate)")
            st.markdown(
                render_badge("COMPLETED", "READY TO COMPLETE")
                if qc["ready_to_mark_completed"]
                else render_badge("PAUSED_QUOTA", f"{qc['passed_count']}/{qc['total_checks']} Checks Passed"),
                unsafe_allow_html=True,
            )
            for chk in qc["checks"]:
                icon = "✅" if chk["passed"] else "⏳"
                st.markdown(f"- {icon} **{chk['check']}** — {chk['detail']}")

    with dl_col:
        deliverables = service.artifacts.list_deliverables(active_proj)
        st.caption(
            "Includes Final MP4, Thumbnail, Subtitle SRT, Full Script, YouTube Title, Description, Tags & Hashtags, Source References, Production Summary & Complete ZIP."
        )
        for item in deliverables:
            with st.container(border=True):
                d1, d2, d3 = st.columns([2.1, 1.3, 1.1])
                with d1:
                    lock_icon = "🔒 " if item.requires_auth else ""
                    st.markdown(f"**{lock_icon}{item.label}**")
                    st.caption(item.source_note)
                with d2:
                    st.caption(f"Category: {item.category}")
                    st.caption(f"File: `{item.filename}` ({item.size_label})")
                with d3:
                    if not item.available:
                        st.button("Pending", disabled=True, key=f"dl_na_{active_proj.project_id}_{item.key}", width="stretch")
                    else:
                        allowed, reason = service.auth.require_artifact_download_authorization(
                            session=session,
                            is_private=item.requires_auth,
                        )
                        if not allowed:
                            st.button("Sign In Required", disabled=True, key=f"dl_auth_{active_proj.project_id}_{item.key}", help=reason, width="stretch")
                        else:
                            data, fname, mime = service.artifacts.get_deliverable_bytes(
                                project=active_proj,
                                deliverable_key=item.key,
                                session=session,
                            )
                            st.download_button(
                                label="⬇️ Download",
                                data=data,
                                file_name=fname,
                                mime=mime,
                                key=f"dl_btn_{active_proj.project_id}_{item.key}",
                                width="stretch",
                            )
