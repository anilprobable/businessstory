"""Voice Studio — Approved Achird narrator inspection, sample playback & guardrails."""
from __future__ import annotations

from pathlib import Path
import streamlit as st

from dashboard.components.layout import (
    render_demo_data_banner,
    render_page_header,
    render_project_selector,
)
from dashboard.components.theme import render_badge
from dashboard.config.settings import APPROVED_TTS_MODEL, APPROVED_VOICE, PERMANENTLY_DISABLED_VOICES
from dashboard.models.schemas import UserSession
from dashboard.services.project_service import DashboardProjectService


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Voice Studio",
        subtitle="Inspect the approved natural Hinglish narrator configuration and listen to verified Achird samples.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "Fresh Gemini TTS generation is disabled in development/DEMO mode to protect your free-tier daily quota.",
    )

    project = render_project_selector(service, key_prefix="voice")
    if not project:
        return

    top_l, top_r = st.columns([1.6, 1.2])

    with top_l:
        with st.container(border=True):
            st.markdown("### Approved Narrator Profile")
            st.markdown(
                render_badge("COMPLETED", "QUALITY GATE 3 APPROVED")
                + " "
                + render_badge("QUEUED", "ZERO ROBOTIC FALLBACK"),
                unsafe_allow_html=True,
            )
            st.markdown("")
            p1, p2 = st.columns(2)
            with p1:
                st.markdown(f"**Narrator Name:** `{APPROVED_VOICE}`")
                st.markdown("**Voice Provider:** Google Gemini TTS")
                st.markdown(f"**Voice Model:** `{APPROVED_TTS_MODEL}`")
            with p2:
                st.markdown("**Persona:** Warm, mature (30–45 yrs) North Indian male business storyteller")
                st.markdown("**Language Style:** Natural conversational Hinglish (Devanagari Hindi + English business terms)")
                st.markdown("**Tone:** Slightly deep, friendly, curiosity-driven documentary pacing")

            st.markdown(
                """
                <div class="bs-script-box">
                <strong>Approved Direction Prompt (V1.3.1):</strong><br/>
                Warm, slightly deep, confident North Indian male business documentary storyteller. Natural pauses,
                authentic Hindi &amp; Indian English pronunciation — never flat newsreader, never robotic.
                </div>
                """,
                unsafe_allow_html=True,
            )

    with top_r:
        with st.container(border=True):
            st.markdown("### Narration Approval Status")
            if project.narration_approved:
                st.success(f"Approved for {project.company}: `{project.approved_voice}` on `{project.approved_tts_model}`.")
            else:
                st.warning(f"Narration approval pending for {project.company}.")
                if st.button("✅ Approve Achird Narration Profile", type="primary", width="stretch", key="voice_approve_btn"):
                    service.approve_narration_config(project.project_id, session)
                    st.success("Narration profile approved!")
                    st.rerun()

            st.divider()
            st.markdown("#### Fresh Audio Generation")
            st.button(
                "🔒 Generate Fresh Sample (Disabled in Dev / Demo Mode)",
                disabled=True,
                width="stretch",
                help="Fresh Gemini TTS calls are disabled during development to avoid consuming daily free-tier quota.",
            )
            st.caption(
                "Zero quota consumed: audio generation only executes through the controlled V1.3.1 production workflow."
            )

    # Approved Sample Playback Section
    st.subheader("Approved Achird Audio Sample Playback")
    local_samples = service.artifacts.find_local_approved_audio_samples()

    with st.container(border=True):
        if local_samples:
            st.success(f"Found {len(local_samples)} local approved audio file(s) in `cache/v1_3` or `output/`.")
            chosen_idx = st.selectbox(
                "Choose Approved Sample File",
                options=list(range(len(local_samples))),
                format_func=lambda i: f"{local_samples[i]['label']} ({local_samples[i]['size_kb']} KB)",
                key="voice_local_sample_select",
            )
            sample = local_samples[chosen_idx]
            st.audio(Path(sample["path"]).read_bytes(), format=sample["format"])
        else:
            st.info(
                "No local `.wav` or `.mp3` Achird sample files are currently stored in this clean checkout "
                "(generated media files are intentionally excluded from Git). "
                "When local `cache/v1_3/` or downloaded GitHub Actions `v131-recovery-state` audio files exist, "
                "they appear here automatically for playback."
            )
            uploaded = st.file_uploader(
                "Optional: Load a downloaded approved Achird sample (.wav or .mp3) for local review",
                type=["wav", "mp3"],
                key="voice_local_upload",
                help="Plays locally in your browser only. Never uploaded to external services or saved to Git.",
            )
            if uploaded is not None:
                fmt = "audio/wav" if uploaded.name.lower().endswith(".wav") else "audio/mpeg"
                st.audio(uploaded.getvalue(), format=fmt)
                st.caption(f"Reviewing local file: `{uploaded.name}`")

    # Chapter-Level Cached Narration Manifest
    st.subheader(f"Chapter Narration Readiness — {project.company}")
    for ch in project.chapters:
        c1, c2, c3 = st.columns([2.6, 1.1, 1.3])
        with c1:
            st.markdown(f"**{ch['title']}**")
            st.caption(ch.get("emotional_direction") or "Conversational storytelling")
        with c2:
            status = ch.get("audio_status", "PENDING")
            badge_key = "COMPLETED" if status == "VERIFIED_CACHED" else "DRAFT"
            st.markdown(render_badge(badge_key, status.replace("_", " ").title()), unsafe_allow_html=True)
        with c3:
            dur = ch.get("measured_duration_sec") or ch.get("target_seconds", 70)
            st.caption(f"Duration: ~{dur}s")

    # Permanent Voice Policy Guardrail
    with st.container(border=True):
        st.markdown("#### Permanent Anti-Robotic Voice Policy")
        st.caption(
            "BusinessStory AI Studio permanently forbids substituting robotic or system voices. "
            f"Blocked engines: {', '.join(sorted(PERMANENTLY_DISABLED_VOICES))}."
        )
