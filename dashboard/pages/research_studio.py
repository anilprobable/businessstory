"""Research Studio — 17-Dimension Business Intelligence, Timeline & Evidence Verification."""
from __future__ import annotations

import streamlit as st

from dashboard.components.layout import (
    render_demo_data_banner,
    render_page_header,
    render_project_selector,
)
from dashboard.components.theme import render_badge
from dashboard.models.schemas import UserSession
from dashboard.services.project_service import DashboardProjectService
from dashboard.services.validation_service import ValidationError


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Research Studio",
        subtitle="Inspect 17 business intelligence dimensions, verify sources, separate facts from estimates, and approve Gate 1.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "Zero fabricated figures or quotes: unverified financial figures stay clearly flagged for primary source review.",
    )

    project = render_project_selector(service, key_prefix="research")
    if not project:
        return

    # Content Nature Banner (Factual vs Business Idea Hypothetical vs Fictional Story)
    if project.content_nature == "fictional":
        st.warning(
            "**FICTIONAL ENTREPRENEURIAL STORY:** Prominently labeled as an illustrative fictional narrative — "
            "not a factual biography or audited financial record."
        )
    elif project.content_nature == "business_idea_hypothetical":
        st.info(
            "**HYPOTHETICAL BUSINESS BLUEPRINT:** Unit economics and operating estimates are educational frameworks "
            "distinct from audited company disclosures."
        )

    # Top Approval Strip
    t1, t2, t3, t4 = st.columns([1.4, 1.2, 1.2, 1.4])
    with t1:
        st.markdown(f"**Category:** {project.video_category}")
        st.caption(f"Content Nature: `{project.content_nature}`")
    with t2:
        st.markdown(f"**Sources:** {len(project.sources)} · **Claims:** {len(project.claims)}")
        st.caption(f"Dimensions Tracked: {len(project.research_dimensions)}/17")
    with t3:
        st.markdown(
            render_badge("COMPLETED", "Gate 1 Research Approved")
            if project.research_approved
            else render_badge("DRAFT", "Research Pending Approval"),
            unsafe_allow_html=True,
        )
    with t4:
        if not project.research_approved:
            if st.button("✅ Approve Research (Gate 1)", type="primary", width="stretch", key="res_approve_btn"):
                service.approve_research(project.project_id, session)
                st.success("Research approved! Proceed to Script Studio.")
                st.rerun()
        else:
            st.success("Gate 1 Verified")

    # Business Timeline
    if project.timeline_milestones:
        st.subheader("Business Timeline")
        t_cols = st.columns(min(5, len(project.timeline_milestones)))
        for idx, ms in enumerate(project.timeline_milestones[:5]):
            with t_cols[idx]:
                st.markdown(
                    f"""
                    <div class="bs-stage-pill">
                        <div style="font-weight:700; color:#f59e0b;">{ms.get('year', '')}</div>
                        <div style="font-weight:600; margin-top:0.15rem;">{ms.get('label', '')}</div>
                        <div style="font-size:0.8rem; opacity:0.8;">{ms.get('sublabel', '')}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.divider()

    left_c, right_c = st.columns([1.55, 1.25])

    with left_c:
        st.subheader("17-Dimension Research Findings")
        dims = project.research_dimensions or {}
        if not dims:
            st.info("No structured 17-dimension research records attached yet.")
        else:
            dim_keys = list(dims.keys())
            chosen_dim = st.selectbox(
                "Select Research Dimension to Inspect / Edit",
                options=dim_keys,
                format_func=lambda k: f"{k.replace('_', ' ').title()} ({dims[k].get('status', 'supported')})",
                key=f"res_dim_sel_{project.project_id}",
            )
            entry = dims[chosen_dim]
            with st.form(key=f"res_dim_form_{project.project_id}_{chosen_dim}"):
                st_opts = ["supported", "insufficient_public_evidence", "not_applicable"]
                cur_st = entry.get("status", "supported")
                new_status = st.selectbox(
                    "Evidence Status",
                    options=st_opts,
                    index=st_opts.index(cur_st) if cur_st in st_opts else 0,
                )
                new_summary = st.text_area("Verified Summary", value=entry.get("summary", ""), height=95)
                new_why = st.text_area("Causal Reasoning (Why It Happened)", value=entry.get("why_it_happened", ""), height=75)
                if st.form_submit_button("💾 Save Research Finding (0 AI Calls)", type="primary"):
                    try:
                        service.update_research_dimension(
                            project_id=project.project_id,
                            dimension_key=chosen_dim,
                            status=new_status,
                            summary=new_summary,
                            why_it_happened=new_why,
                            session=session,
                        )
                        st.success("Research dimension updated locally.")
                        st.rerun()
                    except ValidationError as exc:
                        st.error(str(exc))

            # Overview Grid of All Dimensions
            with st.expander("View All 17 Dimensions Summary", expanded=False):
                for dk, dv in dims.items():
                    badge_type = (
                        "COMPLETED"
                        if dv.get("status") == "supported"
                        else ("PAUSED_QUOTA" if dv.get("status") == "insufficient_public_evidence" else "DRAFT")
                    )
                    st.markdown(
                        f"**{dk.replace('_', ' ').title()}** "
                        + render_badge(badge_type, dv.get("status", "").replace("_", " ").title()),
                        unsafe_allow_html=True,
                    )
                    st.caption(dv.get("summary", ""))

    with right_c:
        st.subheader("Sources & Evidence Classification")
        with st.container(border=True):
            st.markdown("##### Attached Reference Sources")
            if not project.sources:
                st.caption("No sources attached yet.")
            for src in project.sources:
                st.markdown(f"- **[{src['id']}]** [{src['title']}]({src['url']}) — *{src['publisher']}*")

            st.divider()
            with st.form(key=f"add_src_form_{project.project_id}"):
                st.markdown("##### Add Verified HTTPS Source")
                s_title = st.text_input("Source Title", placeholder="e.g., Avenue Supermarts Annual Report FY25")
                s_pub = st.text_input("Publisher", placeholder="e.g., Avenue Supermarts Ltd.")
                s_url = st.text_input("HTTPS URL", placeholder="https://www.dmartindia.com/investor-relationship")
                if st.form_submit_button("➕ Add Source"):
                    try:
                        service.add_research_source(project.project_id, s_title, s_pub, s_url, session)
                        st.success("Verified HTTPS source attached.")
                        st.rerun()
                    except ValidationError as exc:
                        st.error(str(exc))

        with st.container(border=True):
            st.markdown("##### Evidence Claims Ledger")
            for cl in project.claims:
                cls_name = cl.get("classification", "verified_fact")
                badge_map = {
                    "verified_fact": ("COMPLETED", "Verified Fact"),
                    "analytical_interpretation": ("QUEUED", "Analytical"),
                    "estimate": ("PAUSED_QUOTA", "Estimate"),
                    "hypothetical_calculation": ("PAUSED_BUDGET", "Hypothetical"),
                    "fictional_story": ("SCRIPT_READY", "Fictional Story"),
                }
                bk, bl = badge_map.get(cls_name, ("DRAFT", cls_name))
                st.markdown(f"**[{cl['id']}]** {render_badge(bk, bl)}", unsafe_allow_html=True)
                st.markdown(cl.get("statement", ""))
                st.caption(f"{cl.get('evidence_note', '')} · Sources: {', '.join(cl.get('source_ids', []))}")
