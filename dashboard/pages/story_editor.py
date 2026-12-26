"""Story Editor — Chapter-based Hinglish screenplay editor with zero AI calls."""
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
        title="Story Editor",
        subtitle="Review, edit, and reorder Hinglish documentary chapters with evidence citations. Editing makes zero AI calls.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "All text edits and chapter reordering save locally to SQLite with 0 Gemini API calls.",
    )

    project = render_project_selector(service, key_prefix="story")
    if not project:
        return

    # Approval & Runtime Summary Bar
    s1, s2, s3, s4 = st.columns([1.4, 1.2, 1.2, 1.4])
    with s1:
        st.markdown(f"**Total Chapters:** {len(project.chapters)}")
        st.caption(f"Estimated Runtime: {project.total_estimated_seconds}s ({project.total_estimated_seconds / 60:.1f} min)")
    with s2:
        st.markdown(f"**Verified Sources:** {len(project.sources)}")
        st.caption(f"Evidence Claims: {len(project.claims)}")
    with s3:
        badge = render_badge("COMPLETED", "Screenplay Approved") if project.screenplay_approved else render_badge("DRAFT", "Draft Pending Approval")
        st.markdown(badge, unsafe_allow_html=True)
    with s4:
        if not project.screenplay_approved:
            if st.button("✅ Approve Screenplay", type="primary", width="stretch", key="story_approve_btn"):
                service.approve_screenplay(project.project_id, session)
                st.success("Screenplay approved for Gate 2!")
                st.rerun()
        else:
            st.success("Gate 2 Approved")

    if not project.chapters:
        st.warning("This project has no chapters yet.")
        return

    st.divider()

    # Left: Chapter Outline & Reorder Controls | Right: Chapter Editor
    outline_col, editor_col = st.columns([1.15, 2.35])

    chapter_ids = [ch["id"] for ch in project.chapters]
    selected_ch_key = f"story_selected_ch_{project.project_id}"
    if st.session_state.get(selected_ch_key) not in chapter_ids:
        st.session_state[selected_ch_key] = chapter_ids[0]

    with outline_col:
        st.markdown("#### Chapter Outline")
        for idx, ch in enumerate(project.chapters):
            cid = ch["id"]
            is_sel = st.session_state[selected_ch_key] == cid
            with st.container(border=True):
                if st.button(
                    f"{idx + 1}. {ch['title']}",
                    key=f"ch_pick_{project.project_id}_{cid}",
                    type="primary" if is_sel else "secondary",
                    width="stretch",
                ):
                    st.session_state[selected_ch_key] = cid
                    st.rerun()
                st.caption(
                    f"~{ch.get('target_seconds', 70)}s · Audio: {ch.get('audio_status', 'PENDING')}"
                )
                u_col, d_col = st.columns(2)
                with u_col:
                    if st.button("↑ Up", key=f"ch_up_{project.project_id}_{cid}", disabled=(idx == 0), width="stretch"):
                        order = list(chapter_ids)
                        order[idx - 1], order[idx] = order[idx], order[idx - 1]
                        service.reorder_chapters(project.project_id, order, session)
                        st.rerun()
                with d_col:
                    if st.button("↓ Down", key=f"ch_dn_{project.project_id}_{cid}", disabled=(idx == len(chapter_ids) - 1), width="stretch"):
                        order = list(chapter_ids)
                        order[idx + 1], order[idx] = order[idx], order[idx + 1]
                        service.reorder_chapters(project.project_id, order, session)
                        st.rerun()

    current_ch = next(c for c in project.chapters if c["id"] == st.session_state[selected_ch_key])
    claims_by_id = {c["id"]: c for c in project.claims}
    sources_by_id = {s["id"]: s for s in project.sources}
    char_ids_all = [c["id"] for c in project.characters]
    char_labels = {c["id"]: f"{c['role']} ({c['era']})" for c in project.characters}

    with editor_col:
        st.markdown(f"#### Editing: {current_ch['title']}")
        st.caption("Supports natural Hinglish (Devanagari Hindi + English business terms). Saving makes 0 AI API calls.")

        with st.form(key=f"chapter_edit_form_{project.project_id}_{current_ch['id']}"):
            ch_title = st.text_input("Chapter Title", value=current_ch.get("title", ""))
            narration = st.text_area(
                "Hinglish Narration Script (Devanagari + English Business Terms)",
                value=current_ch.get("narration_display", ""),
                height=190,
            )
            visual_desc = st.text_area(
                "Visual Description & Shot Progression",
                value=current_ch.get("visual_description", ""),
                height=90,
            )

            e1, e2 = st.columns(2)
            with e1:
                est_sec = st.number_input(
                    "Estimated Duration (seconds)",
                    min_value=20,
                    max_value=240,
                    value=int(current_ch.get("target_seconds", 72)),
                    step=2,
                )
            with e2:
                emotional_dir = st.text_input(
                    "Narrator Emotional Direction",
                    value=current_ch.get("emotional_direction", ""),
                )

            c_assign1, c_assign2 = st.columns(2)
            with c_assign1:
                assigned_chars = st.multiselect(
                    "Assigned Story-Specific Characters",
                    options=char_ids_all,
                    default=[c for c in current_ch.get("character_ids", []) if c in char_ids_all],
                    format_func=lambda cid: char_labels.get(cid, cid),
                )
            with c_assign2:
                assigned_claims = st.multiselect(
                    "Linked Evidence Claims",
                    options=list(claims_by_id.keys()),
                    default=[c for c in current_ch.get("claim_ids", []) if c in claims_by_id],
                    format_func=lambda cid: f"{cid}: {claims_by_id[cid]['statement'][:56]}…",
                )

            st.markdown("##### Story Flow (Causal Business Framework)")
            fw = dict(current_ch.get("story_framework", {}))
            f1, f2 = st.columns(2)
            with f1:
                fw_what = st.text_input("What Happened", value=fw.get("what_happened", ""))
                fw_decision = st.text_input("Key Decision Made", value=fw.get("decision_made", ""))
                fw_next = st.text_input("What Happened Next", value=fw.get("what_next", ""))
            with f2:
                fw_why = st.text_input("Why It Happened", value=fw.get("why_it_happened", ""))
                fw_impact = st.text_input("Business Impact", value=fw.get("business_impact", ""))
                fw_lesson = st.text_input("Entrepreneur Lesson", value=fw.get("viewer_lesson", ""))

            save_btn = st.form_submit_button("💾 Save Draft Locally (0 AI Calls)", type="primary")
            if save_btn:
                try:
                    service.save_chapter_edit(
                        project_id=project.project_id,
                        chapter_id=current_ch["id"],
                        title=ch_title,
                        narration_display=narration,
                        visual_description=visual_desc,
                        target_seconds=int(est_sec),
                        emotional_direction=emotional_dir,
                        story_framework={
                            "what_happened": fw_what,
                            "why_it_happened": fw_why,
                            "decision_made": fw_decision,
                            "business_impact": fw_impact,
                            "what_next": fw_next,
                            "viewer_lesson": fw_lesson,
                        },
                        character_ids=assigned_chars,
                        claim_ids=assigned_claims,
                        session=session,
                    )
                    st.success("Chapter draft saved locally with 0 AI calls.")
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))

        # Supporting Evidence & Source References Panel
        with st.container(border=True):
            st.markdown("##### Supporting Evidence & Verified Source References")
            linked_ids = current_ch.get("claim_ids", [])
            if not linked_ids:
                st.caption("No evidence claims linked to this chapter yet.")
            else:
                for cid in linked_ids:
                    cl = claims_by_id.get(cid)
                    if not cl:
                        continue
                    kind_lbl = (
                        "Verified Fact" if cl.get("classification") == "verified_fact" else "Analytical Interpretation"
                    )
                    st.markdown(f"- **[{cid} · {kind_lbl}]** {cl['statement']}")
                    st.caption(f"Evidence note: {cl.get('evidence_note', '')}")
                    for sid in cl.get("source_ids", []):
                        src = sources_by_id.get(sid)
                        if src:
                            st.markdown(f"  - Source `{sid}`: [{src['title']}]({src['url']}) — *{src['publisher']}*")
