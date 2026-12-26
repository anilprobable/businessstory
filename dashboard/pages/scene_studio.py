"""Scene Studio — Interactive 2D cinematic visual storyboard & episode-specific cast."""
from __future__ import annotations

from pathlib import Path
import streamlit as st

from dashboard.components.layout import (
    render_demo_data_banner,
    render_page_header,
    render_project_selector,
)
from dashboard.components.theme import render_badge
from dashboard.models.schemas import UserSession
from dashboard.services.project_service import DashboardProjectService


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Scene Studio",
        subtitle="Explore the cinematic 2D storyboard, historical periods, camera direction, and story-specific characters.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "Storyboard previews use authentic V1.2/V1.3 Nokia cinematic 2D renders. No permanent presenter is used.",
    )

    project = render_project_selector(service, key_prefix="scene")
    if not project:
        return

    # Dynamic Story-Specific Cast Section
    st.subheader(f"Episode-Specific Dynamic Cast — {project.company}")
    st.caption(
        "Every documentary derives its own historical composite characters directly from the story — never a fixed host or presenter."
    )
    chars_by_id = {c["id"]: c for c in project.characters}

    if not project.characters:
        st.info("Story-specific characters will be derived automatically when Gate 1–2 screenplay planning completes.")
    else:
        c_cols = st.columns(min(4, len(project.characters)))
        for idx, char in enumerate(project.characters):
            with c_cols[idx % len(c_cols)]:
                with st.container(border=True):
                    st.markdown(f"**{char['role']}**")
                    st.caption(f"{char.get('profession', '')} · {char.get('era', '')} · Age {char.get('age_range', 'N/A')}")
                    st.markdown(f"**Hairstyle:** {char.get('hairstyle', 'Period-authentic')}")
                    st.markdown(f"**Body Language:** {char.get('body_language', 'Expressive documentary posture')}")
                    st.caption(char.get("design_brief", ""))

    st.divider()

    # Interactive Chapter & Scene Filter
    if not project.chapters:
        st.info("No storyboard chapters found for this project yet.")
        return

    ch_options = ["All Chapters"] + [f"{i + 1}. {ch['title']}" for i, ch in enumerate(project.chapters)]
    chosen_ch_label = st.selectbox("Filter Storyboard by Chapter", options=ch_options, key="scene_chapter_filter")

    filtered_chapters = (
        project.chapters
        if chosen_ch_label == "All Chapters"
        else [project.chapters[ch_options.index(chosen_ch_label) - 1]]
    )

    scene_counter = 0
    for ch in filtered_chapters:
        st.markdown(f"### {ch['title']}")
        st.caption(
            f"Palette: `{ch.get('palette_mode', 'growth_boom')}` · Chapter Target: ~{ch.get('target_seconds', 72)}s · "
            f"Tone: {ch.get('emotional_direction', 'Conversational documentary storytelling')}"
        )
        shots = ch.get("shots", [])
        if not shots:
            st.info("Scene breakdown shots will appear here once visual templating runs for this chapter.")
            continue

        total_weight = sum(float(s.get("weight", 1.0)) for s in shots) or 1.0
        ch_dur = float(ch.get("measured_duration_sec") or ch.get("target_seconds") or 72)

        for shot in shots:
            scene_counter += 1
            shot_sec = round(ch_dur * (float(shot.get("weight", 1.0)) / total_weight), 1)
            with st.container(border=True):
                img_col, info_col = st.columns([1.25, 2.0])

                with img_col:
                    preview_path = shot.get("preview_image", "")
                    if preview_path and Path(preview_path).exists():
                        st.image(preview_path, width="stretch", caption=f"Scene {scene_counter} · {shot.get('template', '').replace('_', ' ').title()}")
                    else:
                        st.info("Storyboard visual frame queued for 2D render.")
                    lbl = shot.get("label", "Illustrative recreation")
                    badge_kind = "COMPLETED" if "Verified" in lbl else ("QUEUED" if "Data" in lbl else "SCRIPT_READY")
                    st.markdown(render_badge(badge_kind, lbl), unsafe_allow_html=True)

                with info_col:
                    h1, h2 = st.columns([3, 1])
                    with h1:
                        st.markdown(f"#### Scene {scene_counter}: {shot.get('headline') or shot.get('template', '').replace('_', ' ').title()}")
                        if shot.get("subheadline"):
                            st.caption(shot["subheadline"])
                    with h2:
                        st.markdown(f"**Duration:** ~{shot_sec}s")
                        if shot.get("year_tag"):
                            st.caption(f"Period: {shot['year_tag']}")

                    d1, d2 = st.columns(2)
                    with d1:
                        st.markdown(f"**Historical Period:** {shot.get('year_tag') or ch.get('palette_mode', 'Period-authentic')}")
                        st.markdown(f"**Environment:** {shot.get('environment', 'Painterly layered 2D documentary setting')}")
                        st.markdown(f"**Character Actions:** {shot.get('character_action', 'Expressive natural animation')}")
                    with d2:
                        st.markdown(f"**Camera Angle:** {shot.get('camera_angle', 'Purposeful cinematic 2D framing')}")
                        st.markdown(f"**Lighting:** {shot.get('lighting', 'Story-driven Rembrandt & ambient lighting')}")
                        st.markdown(f"**Emotional Tone:** {shot.get('emotional_tone', 'Engaging documentary flow')}")

                    shot_chars = [chars_by_id[cid] for cid in shot.get("character_ids", []) if cid in chars_by_id]
                    if shot_chars:
                        st.markdown("**Characters in Scene:**")
                        for sc in shot_chars:
                            st.caption(f"• {sc['role']} ({sc['era']}) — {sc['design_brief']}")
                    else:
                        st.caption("Visual focus: Environment, archival evidence card, or animated business diagram (no presenter).")
