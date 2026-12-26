"""Video Library & Authenticated Download Centre."""
from __future__ import annotations

from pathlib import Path
import streamlit as st

from dashboard.components.layout import render_demo_data_banner, render_page_header
from dashboard.components.theme import render_badge
from dashboard.models.schemas import ALL_PRODUCTION_STATES, UserSession
from dashboard.services.project_service import DashboardProjectService


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Video Library & Download Centre",
        subtitle="Search finished documentaries, preview visuals & references, and download production deliverables.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "Large video files are never stored inside SQLite. Editorial & metadata bundles are ready to download immediately.",
    )

    all_projects = service.list_projects()
    industries = ["All"] + sorted({p.industry for p in all_projects if p.industry})
    dates = ["All Dates"] + sorted({p.created_at[:10] for p in all_projects if p.created_at}, reverse=True)

    f1, f2, f3, f4 = st.columns([2, 1.2, 1.3, 1.1])
    with f1:
        search_q = st.text_input("Search by company or title", placeholder="Filter library...", key="lib_search")
    with f2:
        status_f = st.selectbox("Production Status", options=["ALL", *ALL_PRODUCTION_STATES], key="lib_status")
    with f3:
        industry_f = st.selectbox("Industry", options=industries, key="lib_industry")
    with f4:
        date_f = st.selectbox("Creation Date", options=dates, key="lib_date")

    filtered = service.list_projects(
        company_query=search_q,
        status="" if status_f == "ALL" else status_f,
        industry="" if industry_f == "All" else industry_f,
    )
    if date_f != "All Dates":
        filtered = [p for p in filtered if p.created_at.startswith(date_f)]

    if not filtered:
        st.info("No documentaries match the selected filters.")
        return

    # Library Cards
    st.subheader(f"Documentaries ({len(filtered)})")
    selected_lib_pid = st.session_state.get("selected_project_id", filtered[0].project_id)
    if selected_lib_pid not in [p.project_id for p in filtered]:
        selected_lib_pid = filtered[0].project_id

    cols = st.columns(min(3, len(filtered)))
    for idx, proj in enumerate(filtered):
        with cols[idx % len(cols)]:
            with st.container(border=True):
                if proj.thumbnail_path and Path(proj.thumbnail_path).exists():
                    st.image(proj.thumbnail_path, width="stretch")
                st.markdown(f"#### {proj.company}")
                st.caption(proj.title)
                st.markdown(
                    render_badge(proj.status)
                    + (" " + render_badge("DRAFT", "DEMO") if proj.is_demo_data else ""),
                    unsafe_allow_html=True,
                )
                st.caption(
                    f"Language: {proj.language} · Duration: ~{round(proj.total_estimated_seconds / 60, 1)} min · "
                    f"Created: {proj.created_at[:10]}"
                )
                if st.button(
                    "📂 Inspect & Download Deliverables",
                    key=f"lib_select_{proj.project_id}",
                    type="primary" if proj.project_id == selected_lib_pid else "secondary",
                    width="stretch",
                ):
                    st.session_state["selected_project_id"] = proj.project_id
                    st.rerun()

    st.divider()

    active_proj = service.get_project(selected_lib_pid) or filtered[0]

    # Preview + References + Download Centre
    st.subheader(f"Download Centre — {active_proj.company}")
    prev_col, dl_col = st.columns([1.15, 1.85])

    with prev_col:
        with st.container(border=True):
            st.markdown("#### Documentary Preview")
            local_mp4 = service.artifacts.find_local_final_mp4(active_proj)
            if local_mp4:
                st.video(str(local_mp4))
                st.success(f"Playing verified local render: `{local_mp4.name}`")
            else:
                if active_proj.thumbnail_path and Path(active_proj.thumbnail_path).exists():
                    st.image(active_proj.thumbnail_path, width="stretch", caption="Approved 2D Visual Thumbnail")
                st.info(
                    "Final 1080p MP4 is stored outside the database and becomes playable here once the full "
                    "V1.3.1 render completes locally or is downloaded from GitHub Actions."
                )

            st.markdown("#### Verified Research References")
            if not active_proj.sources:
                st.caption("No external references attached to this draft yet.")
            else:
                for src in active_proj.sources:
                    st.markdown(f"- **[{src['id']}]** [{src['title']}]({src['url']}) — *{src['publisher']}*")

    with dl_col:
        deliverables = service.artifacts.list_deliverables(active_proj)
        st.caption(
            "Private deliverables (`Final MP4`, `Complete Deliverables ZIP`) verify user authentication before download."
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
