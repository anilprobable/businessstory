"""4-Step Create Video Wizard — Non-technical guided documentary configuration."""
from __future__ import annotations

import streamlit as st

from dashboard.components.layout import render_demo_data_banner, render_page_header
from dashboard.config.settings import (
    APPROVED_TTS_MODEL,
    APPROVED_VOICE,
    SUPPORTED_ANIMATION_STYLES,
    SUPPORTED_DURATIONS,
    SUPPORTED_LANGUAGES,
    SUPPORTED_NARRATION_STYLES,
    SUPPORTED_RESEARCH_DEPTHS,
    SUPPORTED_RESOLUTIONS,
)
from dashboard.mock_data.nokia_seed import EXAMPLE_BUSINESS_TOPICS
from dashboard.models.schemas import CHAPTER_LIBRARY, UserSession
from dashboard.services.project_service import DashboardProjectService, DuplicateSubmissionError
from dashboard.services.quota_service import estimate_production_requirements
from dashboard.services.validation_service import ValidationError, validate_project_creation


def _init_wizard_state() -> None:
    defaults = {
        "wiz_step": 1,
        "wiz_company": "",
        "wiz_industry": "",
        "wiz_country": "India",
        "wiz_title": "",
        "wiz_background": "",
        "wiz_instructions": "",
        "wiz_duration": "10–15 minutes",
        "wiz_language": "Hinglish",
        "wiz_research_depth": SUPPORTED_RESEARCH_DEPTHS[0],
        "wiz_narration_style": SUPPORTED_NARRATION_STYLES[0],
        "wiz_animation_style": SUPPORTED_ANIMATION_STYLES[0],
        "wiz_resolution": SUPPORTED_RESOLUTIONS[0],
        "wiz_chapters": [c["slug"] for c in CHAPTER_LIBRARY if c["default_selected"]],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def render(service: DashboardProjectService, session: UserSession) -> None:
    _init_wizard_state()

    render_page_header(
        title="Create New Documentary",
        subtitle="Follow four guided steps to configure your documentary. Zero code or API setup required.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "Creating a project saves directly to your local workspace with 0 Gemini API calls.",
    )

    step = int(st.session_state["wiz_step"])
    step_labels = [
        "1. Business Topic",
        "2. Video Preferences",
        "3. Story Structure",
        "4. Review & Approval",
    ]
    cols = st.columns(4)
    for i, lbl in enumerate(step_labels, start=1):
        with cols[i - 1]:
            if st.button(
                lbl,
                type="primary" if step == i else "secondary",
                width="stretch",
                key=f"wiz_nav_{i}",
            ):
                st.session_state["wiz_step"] = i
                st.rerun()

    st.divider()

    # STEP 1 — BUSINESS TOPIC
    if step == 1:
        st.subheader("Step 1 — Choose a Business Topic")
        st.caption("Pick an example business below to auto-fill, or enter any real company of your choice.")

        ex_cols = st.columns(len(EXAMPLE_BUSINESS_TOPICS))
        for i, ex in enumerate(EXAMPLE_BUSINESS_TOPICS):
            with ex_cols[i]:
                if st.button(ex["company"], key=f"wiz_ex_{ex['company']}", width="stretch"):
                    st.session_state["wiz_company"] = ex["company"]
                    st.session_state["wiz_industry"] = ex["industry"]
                    st.session_state["wiz_country"] = ex["country"]
                    st.session_state["wiz_title"] = ex["title"]
                    st.session_state["wiz_background"] = ex["background_notes"]
                    st.session_state["wiz_instructions"] = ex["research_instructions"]
                    base = [c["slug"] for c in CHAPTER_LIBRARY if c["default_selected"]]
                    if ex["has_decline"] and "downfall" not in base:
                        base.insert(base.index("reinvention"), "downfall")
                    st.session_state["wiz_chapters"] = base
                    st.rerun()

        c1, c2, c3 = st.columns(3)
        with c1:
            st.session_state["wiz_company"] = st.text_input(
                "Business or Company Name *",
                value=st.session_state["wiz_company"],
                placeholder="e.g., Amul, Nokia, Reliance, Infosys",
            )
        with c2:
            st.session_state["wiz_industry"] = st.text_input(
                "Industry *",
                value=st.session_state["wiz_industry"],
                placeholder="e.g., Dairy Cooperative, Telecommunications",
            )
        with c3:
            st.session_state["wiz_country"] = st.text_input(
                "Country *",
                value=st.session_state["wiz_country"],
                placeholder="e.g., India, Finland, United States",
            )

        st.session_state["wiz_title"] = st.text_input(
            "Optional Documentary Title",
            value=st.session_state["wiz_title"],
            placeholder="Leave blank to auto-generate a documentary title",
        )
        st.session_state["wiz_background"] = st.text_area(
            "Optional Background Information",
            value=st.session_state["wiz_background"],
            height=90,
            placeholder="Share founding milestones, notable pivots, or specific context you want highlighted...",
        )
        st.session_state["wiz_instructions"] = st.text_area(
            "Additional Research Instructions",
            value=st.session_state["wiz_instructions"],
            height=80,
            placeholder="e.g., Focus on official annual reports, unit economics, and entrepreneur lessons.",
        )

        if st.button("Next: Video Preferences →", type="primary", key="wiz_next_1"):
            st.session_state["wiz_step"] = 2
            st.rerun()

    # STEP 2 — VIDEO PREFERENCES
    elif step == 2:
        st.subheader("Step 2 — Video Preferences")
        st.caption(
            "Defaults match the approved V1.3.1 studio configuration. Only options supported by the production backend are enabled."
        )

        p1, p2 = st.columns(2)
        with p1:
            st.session_state["wiz_duration"] = st.selectbox(
                "Target Documentary Duration",
                options=list(SUPPORTED_DURATIONS),
                index=list(SUPPORTED_DURATIONS).index(st.session_state["wiz_duration"]),
                help="10–15 minutes is the default full documentary target (600–900 seconds).",
            )
            st.session_state["wiz_language"] = st.selectbox(
                "Narration Language",
                options=list(SUPPORTED_LANGUAGES),
                index=list(SUPPORTED_LANGUAGES).index(st.session_state["wiz_language"]),
                help="Conversational Hinglish (Devanagari Hindi + English business terms) is the default.",
            )
            st.session_state["wiz_research_depth"] = st.selectbox(
                "Research Depth",
                options=list(SUPPORTED_RESEARCH_DEPTHS),
                index=list(SUPPORTED_RESEARCH_DEPTHS).index(st.session_state["wiz_research_depth"]),
            )
        with p2:
            st.session_state["wiz_narration_style"] = st.selectbox(
                "Narration Style (Approved Voice Lock)",
                options=list(SUPPORTED_NARRATION_STYLES),
                index=0,
                help="Robotic and unapproved voices are permanently disabled across BusinessStory Studio.",
            )
            st.session_state["wiz_animation_style"] = st.selectbox(
                "Animation Style",
                options=list(SUPPORTED_ANIMATION_STYLES),
                index=0,
                help="Dynamic story-specific characters only — no permanent presenter.",
            )
            st.session_state["wiz_resolution"] = st.selectbox(
                "Video Resolution",
                options=list(SUPPORTED_RESOLUTIONS),
                index=0,
            )

        st.checkbox(
            "Zero-Paid-API Execution Mode (Mandatory Safeguard — $0.00 Paid Spend)",
            value=True,
            disabled=True,
            help="Prevents automatic paid API upgrades and keeps production strictly inside free-tier limits.",
        )

        st.info(
            "Backend Capability Notice: 4K rendering, 3D CGI, paid API escalation, and robotic fallback voices "
            "are intentionally disabled so you never trigger an unsupported or costly workflow."
        )

        b1, b2 = st.columns(2)
        with b1:
            if st.button("← Back: Business Topic", key="wiz_back_2"):
                st.session_state["wiz_step"] = 1
                st.rerun()
        with b2:
            if st.button("Next: Story Structure →", type="primary", key="wiz_next_2"):
                st.session_state["wiz_step"] = 3
                st.rerun()

    # STEP 3 — STORY STRUCTURE
    elif step == 3:
        st.subheader("Step 3 — Customize Story Structure")
        st.caption(
            "Choose the chapters that fit this company's verified history. "
            "A downfall chapter is optional and never forced onto successful companies."
        )

        selected: list[str] = list(st.session_state["wiz_chapters"])
        updated_selection: list[str] = []

        left_c, right_c = st.columns(2)
        for idx, ch in enumerate(CHAPTER_LIBRARY):
            col = left_c if idx % 2 == 0 else right_c
            with col:
                checked = st.checkbox(
                    f"**{ch['title']}**",
                    value=(ch["slug"] in selected),
                    key=f"wiz_ch_{ch['slug']}",
                    help=ch["description"],
                )
                st.caption(ch["description"])
                if checked:
                    updated_selection.append(ch["slug"])

        st.session_state["wiz_chapters"] = updated_selection
        st.markdown(f"**Selected Chapters:** {len(updated_selection)}")

        if "downfall" not in updated_selection:
            st.success("Balanced narrative: No downfall chapter forced — focus stays on verified growth & reinvention.")

        b1, b2 = st.columns(2)
        with b1:
            if st.button("← Back: Video Preferences", key="wiz_back_3"):
                st.session_state["wiz_step"] = 2
                st.rerun()
        with b2:
            if st.button("Next: Review & Approval →", type="primary", key="wiz_next_3"):
                st.session_state["wiz_step"] = 4
                st.rerun()

    # STEP 4 — REVIEW & APPROVAL
    else:
        st.subheader("Step 4 — Review & Confirm Configuration")

        payload = {
            "company": st.session_state["wiz_company"],
            "industry": st.session_state["wiz_industry"],
            "country": st.session_state["wiz_country"],
            "title": st.session_state["wiz_title"],
            "background_notes": st.session_state["wiz_background"],
            "research_instructions": st.session_state["wiz_instructions"],
            "duration_bucket": st.session_state["wiz_duration"],
            "language": st.session_state["wiz_language"],
            "research_depth": st.session_state["wiz_research_depth"],
            "narration_style": st.session_state["wiz_narration_style"],
            "animation_style": st.session_state["wiz_animation_style"],
            "resolution": st.session_state["wiz_resolution"],
            "zero_paid_api": True,
            "approved_voice": APPROVED_VOICE,
            "approved_tts_model": APPROVED_TTS_MODEL,
            "selected_chapters": st.session_state["wiz_chapters"],
        }

        validation_errors = validate_project_creation(payload)
        estimate = estimate_production_requirements(
            duration_bucket=payload["duration_bucket"],
            chapter_count=len(payload["selected_chapters"]),
            max_new_tts_per_run=service.config.default_max_new_tts_requests,
        )

        r1, r2 = st.columns([1.4, 1.2])
        with r1:
            with st.container(border=True):
                st.markdown("#### Documentary Specification")
                st.markdown(f"- **Company:** {payload['company'] or '*(Missing)*'}")
                st.markdown(f"- **Industry & Country:** {payload['industry'] or '*(Missing)*'} · {payload['country']}")
                st.markdown(f"- **Title:** {payload['title'] or 'Auto-generated from company name'}")
                st.markdown(f"- **Language & Voice:** {payload['language']} · Approved `{APPROVED_VOICE}`")
                st.markdown(f"- **Visual Style:** {payload['animation_style']}")
                st.markdown(f"- **Resolution:** {payload['resolution']}")
                st.markdown(f"- **Chapters Selected:** {len(payload['selected_chapters'])} (Downfall included: {'Yes' if 'downfall' in payload['selected_chapters'] else 'No'})")

        with r2:
            with st.container(border=True):
                st.markdown("#### Estimated Duration & API Requirements")
                st.markdown(
                    f"- **Estimated Narration Duration:** {estimate['estimated_min_minutes']}–{estimate['estimated_max_minutes']} minutes"
                )
                st.markdown(
                    f"- **Estimated Gemini TTS Requests:** {estimate['estimated_tts_requests']} calls (1 per chapter, cached after generation)"
                )
                st.markdown(
                    f"- **Safe Free-Tier Runs Needed:** ~{estimate['estimated_workflow_runs']} run(s) at {estimate['per_run_safe_budget']} req/run"
                )
                st.markdown(f"- **Estimated Paid API Cost:** **$0.00** ({estimate['cost_basis']})")

        if validation_errors:
            for err in validation_errors:
                st.error(err)

        explicit_confirm = st.checkbox(
            "I confirm this documentary configuration, approved Achird narrator, and zero-paid-API policy.",
            value=False,
            key="wiz_explicit_confirm",
        )

        a1, a2, a3 = st.columns([1, 1.5, 1.8])
        with a1:
            if st.button("← Back: Story Structure", key="wiz_back_4", width="stretch"):
                st.session_state["wiz_step"] = 3
                st.rerun()
        with a2:
            if st.button(
                "💾 Save Project & Open Story Editor",
                type="primary",
                disabled=bool(validation_errors),
                width="stretch",
                key="wiz_save_draft",
            ):
                try:
                    proj = service.create_project_from_wizard(payload, session)
                    st.session_state["selected_project_id"] = proj.project_id
                    st.session_state["wiz_step"] = 1
                    st.success(f"Created project **{proj.title}**! Opening Story Editor...")
                    st.session_state["pending_navigation"] = "Story Editor"
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))
        with a3:
            action_lbl = (
                "🧪 Create & Run Safe Demo Simulation"
                if service.config.is_demo_mode
                else "🚀 Confirm & Queue Production"
            )
            if st.button(
                action_lbl,
                disabled=(bool(validation_errors) or not explicit_confirm),
                width="stretch",
                key="wiz_create_and_start",
            ):
                try:
                    proj = service.create_project_from_wizard(payload, session)
                    service.approve_screenplay(proj.project_id, session)
                    service.approve_narration_config(proj.project_id, session)
                    service.trigger_or_resume_production(
                        project_id=proj.project_id,
                        production_mode="RESUME",
                        max_new_tts_requests=service.config.default_max_new_tts_requests,
                        previous_run_id="",
                        force_regenerate_audio=False,
                        force_regenerate_video=False,
                        confirmed_by_user=explicit_confirm,
                        confirmed_force_regeneration=False,
                        session=session,
                    )
                    st.session_state["selected_project_id"] = proj.project_id
                    st.session_state["wiz_step"] = 1
                    st.session_state["pending_navigation"] = "Production Tracker"
                    st.rerun()
                except (ValidationError, DuplicateSubmissionError, PermissionError) as exc:
                    st.error(str(exc))
