"""Universal Prompt-Based Create Video Interface (V1.4.1).

Lets non-technical users enter ANY company, business idea, industry topic,
comparison, startup story, or fictional entrepreneurial prompt and automatically
generates a schema-validated, project-isolated documentary package (0 AI calls in DEMO).
"""
from __future__ import annotations

import streamlit as st

from dashboard.components.layout import render_demo_data_banner, render_page_header
from dashboard.components.theme import render_badge
from dashboard.config.settings import (
    APPROVED_TTS_MODEL,
    APPROVED_VOICE,
    SUPPORTED_DURATIONS,
    SUPPORTED_LANGUAGES,
    SUPPORTED_NARRATION_TONES,
    SUPPORTED_RESEARCH_DEPTHS,
    SUPPORTED_RESOLUTIONS,
    SUPPORTED_VIDEO_FORMATS,
    VIDEO_CATEGORIES,
)
from dashboard.models.schemas import UserSession
from dashboard.services.animation_providers import list_animation_styles
from dashboard.services.project_service import DashboardProjectService
from dashboard.services.quota_service import estimate_production_requirements
from dashboard.services.story_director import UNIVERSAL_PROMPT_EXAMPLES, detect_video_category
from dashboard.services.validation_service import ValidationError


def _init_create_state() -> None:
    defaults = {
        "cv_prompt": "",
        "cv_company": "",
        "cv_industry": "",
        "cv_country": "India",
        "cv_title": "",
        "cv_category": "Auto-detect",
        "cv_duration": "10–15 minutes",
        "cv_custom_min": 8,
        "cv_language": "Hinglish",
        "cv_tone": "Natural male Indian business storyteller",
        "cv_format": "YouTube landscape — 16:9",
        "cv_resolution": "1080p production",
        "cv_research_depth": SUPPORTED_RESEARCH_DEPTHS[0],
        "cv_anim_style": "Classic documentary — existing engine",
        "cv_tts_provider": "gemini_tts",
        "cv_background": "",
        "cv_instructions": "",
        "cv_ref_urls": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def render(service: DashboardProjectService, session: UserSession) -> None:
    _init_create_state()

    render_page_header(
        title="Create New Video",
        subtitle="Enter any company, business idea, industry topic, or custom prompt to generate a complete documentary blueprint.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "Creates an isolated project workspace & production-compatible episode JSON with 0 Gemini TTS API calls.",
    )

    # Example Prompts Grid (all 9 required examples)
    st.markdown("#### Quick Inspiration Examples (Click to Pre-Fill Any Topic)")
    row1 = st.columns(5)
    row2 = st.columns(4)
    for idx, ex in enumerate(UNIVERSAL_PROMPT_EXAMPLES):
        col = row1[idx] if idx < 5 else row2[idx - 5]
        with col:
            if st.button(ex["label"], key=f"cv_ex_{idx}", width="stretch"):
                st.session_state["cv_prompt"] = ex["prompt"]
                st.session_state["cv_company"] = ex["company"]
                st.session_state["cv_industry"] = ex["industry"]
                st.session_state["cv_country"] = ex["country"]
                st.session_state["cv_category"] = "Auto-detect"
                st.rerun()

    st.divider()

    # Main Prompt & Category Section
    st.markdown("#### 1. Topic or Custom Documentary Prompt")
    st.session_state["cv_prompt"] = st.text_area(
        "What documentary would you like to create? *",
        value=st.session_state["cv_prompt"],
        height=95,
        placeholder=(
            "Examples: 'How D-Mart makes money', 'How an ordinary person can start a cloud kitchen', "
            "'Zomato versus Swiggy business models', 'How a small tea stall can grow into a national brand'..."
        ),
    )

    detected_cat = detect_video_category(
        st.session_state["cv_prompt"],
        st.session_state["cv_company"],
    )

    c1, c2, c3, c4 = st.columns([1.4, 1.3, 1.0, 1.4])
    with c1:
        st.session_state["cv_company"] = st.text_input(
            "Company / Business / Subject (Optional)",
            value=st.session_state["cv_company"],
            placeholder="Auto-inferred from prompt if blank",
        )
    with c2:
        st.session_state["cv_industry"] = st.text_input(
            "Industry (Optional)",
            value=st.session_state["cv_industry"],
            placeholder="e.g., Retail, Dairy, Food Tech",
        )
    with c3:
        st.session_state["cv_country"] = st.text_input(
            "Country / Region",
            value=st.session_state["cv_country"],
            placeholder="India",
        )
    with c4:
        cat_opts = ["Auto-detect", *VIDEO_CATEGORIES]
        cat_idx = cat_opts.index(st.session_state["cv_category"]) if st.session_state["cv_category"] in cat_opts else 0
        st.session_state["cv_category"] = st.selectbox(
            "Video Category",
            options=cat_opts,
            index=cat_idx,
            help=f"Auto-detected from your prompt: {detected_cat}",
        )

    effective_category = detected_cat if st.session_state["cv_category"] == "Auto-detect" else st.session_state["cv_category"]
    st.caption(
        f"Active Category: **{effective_category}** · Downfall chapters are never forced when not applicable."
    )

    st.divider()

    # Section 2 — Video, Voice & Animation Settings
    st.markdown("#### 2. Duration, Language, Narration, Format & Animation Settings")
    s1, s2, s3 = st.columns(3)
    with s1:
        st.session_state["cv_duration"] = st.selectbox(
            "Duration",
            options=list(SUPPORTED_DURATIONS),
            index=list(SUPPORTED_DURATIONS).index(st.session_state["cv_duration"]),
        )
        if st.session_state["cv_duration"] == "Custom duration":
            st.session_state["cv_custom_min"] = st.slider(
                "Custom Duration (minutes)",
                min_value=2,
                max_value=20,
                value=int(st.session_state["cv_custom_min"]),
            )
        st.session_state["cv_language"] = st.selectbox(
            "Language",
            options=list(SUPPORTED_LANGUAGES),
            index=list(SUPPORTED_LANGUAGES).index(st.session_state["cv_language"]),
        )
        st.session_state["cv_research_depth"] = st.selectbox(
            "Research Depth",
            options=list(SUPPORTED_RESEARCH_DEPTHS),
            index=list(SUPPORTED_RESEARCH_DEPTHS).index(st.session_state["cv_research_depth"]),
        )
    with s2:
        st.session_state["cv_tone"] = st.selectbox(
            "Narration Tone",
            options=list(SUPPORTED_NARRATION_TONES),
            index=list(SUPPORTED_NARRATION_TONES).index(st.session_state["cv_tone"]),
        )
        st.session_state["cv_format"] = st.selectbox(
            "Video Format",
            options=list(SUPPORTED_VIDEO_FORMATS),
            index=list(SUPPORTED_VIDEO_FORMATS).index(st.session_state["cv_format"]),
        )
        st.session_state["cv_resolution"] = st.selectbox(
            "Resolution",
            options=list(SUPPORTED_RESOLUTIONS),
            index=list(SUPPORTED_RESOLUTIONS).index(st.session_state["cv_resolution"]),
        )
    with s3:
        anim_styles = list_animation_styles()
        anim_names = [a.display_name for a in anim_styles]
        anim_idx = anim_names.index(st.session_state["cv_anim_style"]) if st.session_state["cv_anim_style"] in anim_names else 0
        st.session_state["cv_anim_style"] = st.selectbox(
            "Animation Style",
            options=anim_names,
            index=anim_idx,
        )
        selected_anim = anim_styles[anim_names.index(st.session_state["cv_anim_style"])]
        if not selected_anim.available_now:
            st.warning("Coming Soon (V1.5): Planned style selected as metadata only; live rendering uses V1.3.1.")
        else:
            st.caption(f"Engine: {selected_anim.engine_backend}")

        providers = service.tts_registry.list_descriptors(service.config)
        prov_ids = [p.provider_id for p in providers]
        prov_labels = {p.provider_id: p.display_name for p in providers}
        st.session_state["cv_tts_provider"] = st.selectbox(
            "TTS Narration Provider",
            options=prov_ids,
            index=prov_ids.index(st.session_state["cv_tts_provider"]),
            format_func=lambda pid: prov_labels[pid],
        )

        zero_paid = st.toggle(
            "Zero-Paid-API Mode (Recommended — $0.00)",
            value=True,
            disabled=True,
            help="Automatic paid API upgrades are permanently disabled in V1.4.1.",
        )

    st.divider()

    # Section 3 — Optional Reference Material & Uploads
    with st.expander("📎 Optional Reference URLs, Custom Title, Script & Supporting Documents", expanded=False):
        st.session_state["cv_title"] = st.text_input(
            "Custom Documentary Title (Optional)",
            value=st.session_state["cv_title"],
            placeholder="Leave blank for Story Director to generate an engaging title",
        )
        st.session_state["cv_ref_urls"] = st.text_area(
            "Reference HTTPS URLs (one per line — official reports, filings, articles)",
            value=st.session_state["cv_ref_urls"],
            height=75,
            placeholder="https://www.dmartindia.com/about-us",
        )
        r1, r2 = st.columns(2)
        with r1:
            st.session_state["cv_background"] = st.text_area(
                "Background Context",
                value=st.session_state["cv_background"],
                height=75,
            )
            script_upload = st.file_uploader("Optional Script Upload (.txt / .md)", type=["txt", "md"], key="cv_script_up")
        with r2:
            st.session_state["cv_instructions"] = st.text_area(
                "Additional Research Instructions",
                value=st.session_state["cv_instructions"],
                height=75,
            )
            doc_upload = st.file_uploader("Optional Supporting Document (.txt / .md / .json)", type=["txt", "md", "json"], key="cv_doc_up")

    uploaded_script_text = script_upload.getvalue().decode("utf-8", errors="ignore") if script_upload else ""
    supporting_docs_text = doc_upload.getvalue().decode("utf-8", errors="ignore")[:2000] if doc_upload else ""

    # Live Estimate Summary Card
    est_chapters = 10 if st.session_state["cv_duration"] == "10–15 minutes" else (6 if st.session_state["cv_duration"] == "5–7 minutes" else 4)
    est = estimate_production_requirements(
        duration_bucket=st.session_state["cv_duration"],
        chapter_count=est_chapters,
        max_new_tts_per_run=service.config.default_max_new_tts_requests,
        custom_minutes=st.session_state["cv_custom_min"] if st.session_state["cv_duration"] == "Custom duration" else None,
        tts_provider=st.session_state["cv_tts_provider"],
    )
    with st.container(border=True):
        e1, e2, e3, e4 = st.columns(4)
        e1.markdown(f"**Category:** {effective_category}")
        e2.markdown(f"**Target Length:** {est['estimated_min_minutes']}–{est['estimated_max_minutes']} min")
        e3.markdown(f"**Est. TTS Calls:** `{est['estimated_tts_requests']}` ({est['tts_provider']})")
        e4.markdown(f"**Paid API Cost:** **`$0.00`**")

    if st.button("🚀 Generate Dynamic Research, Storyboard & Episode Pack (0 API Calls)", type="primary", width="stretch", key="cv_submit"):
        ref_urls = [u.strip() for u in st.session_state["cv_ref_urls"].splitlines() if u.strip()]
        prov_obj = service.tts_registry.get(st.session_state["cv_tts_provider"]).describe(service.config)
        default_voice = prov_obj.voices[0]["id"] if prov_obj.voices else APPROVED_VOICE
        default_model = prov_obj.voices[0]["model"] if prov_obj.voices else APPROVED_TTS_MODEL

        payload = {
            "topic_prompt": st.session_state["cv_prompt"].strip(),
            "company": st.session_state["cv_company"].strip(),
            "industry": st.session_state["cv_industry"].strip(),
            "country": st.session_state["cv_country"].strip() or "India",
            "title": st.session_state["cv_title"].strip(),
            "video_category": st.session_state["cv_category"],
            "duration_bucket": st.session_state["cv_duration"],
            "custom_duration_minutes": st.session_state["cv_custom_min"],
            "language": st.session_state["cv_language"],
            "research_depth": st.session_state["cv_research_depth"],
            "narration_style": st.session_state["cv_tone"],
            "animation_style": st.session_state["cv_anim_style"],
            "video_format": st.session_state["cv_format"],
            "resolution": st.session_state["cv_resolution"],
            "zero_paid_api": bool(zero_paid),
            "tts_provider": st.session_state["cv_tts_provider"],
            "approved_voice": default_voice,
            "approved_tts_model": default_model,
            "background_notes": st.session_state["cv_background"].strip(),
            "research_instructions": st.session_state["cv_instructions"].strip(),
            "reference_urls": ref_urls,
            "uploaded_script_text": uploaded_script_text,
            "supporting_docs_summary": supporting_docs_text,
        }
        try:
            proj, ws = service.create_universal_project(payload, session)
            st.session_state["selected_project_id"] = proj.project_id
            st.success(
                f"Created **{proj.title}** (`{proj.project_id}`) · Category: **{proj.video_category}** · "
                f"Episode Pack Valid: **{'Yes' if ws['valid'] else 'Needs Review'}**"
            )
            st.session_state["pending_navigation"] = "Research Studio"
            st.rerun()
        except ValidationError as exc:
            st.error(str(exc))
