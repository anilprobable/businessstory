"""Storyboard Studio — Dynamic Characters, Environments, Visual Direction & V1.5 Scene Contracts."""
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
from dashboard.services.animation_providers import build_v15_scene_contract
from dashboard.services.project_service import DashboardProjectService


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Storyboard Studio",
        subtitle="Inspect story-specific characters, illustrated environments, camera direction, and refine individual scenes.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "Scene updates save directly to the project's storyboard specification with 0 external rendering or model downloads.",
    )

    project = render_project_selector(service, key_prefix="scene")
    if not project:
        return

    st.caption(
        f"Active Animation Style: **{project.animation_style}** · Format: **{project.video_format}** · "
        f"Resolution: **{project.resolution}** · Policy: **Story-Specific Cast (No Permanent Presenter)**"
    )

    # Dynamic Characters & Story Environments side-by-side tabs
    char_tab, env_tab = st.tabs(["🎭 Story-Specific Characters", "🏙️ Story Environments"])

    chars_by_id = {c["id"]: c for c in project.characters}
    with char_tab:
        if not project.characters:
            st.info("Story-specific characters are generated automatically when you create a project.")
        else:
            c_cols = st.columns(min(4, len(project.characters)))
            for idx, char in enumerate(project.characters):
                with c_cols[idx % len(c_cols)]:
                    with st.container(border=True):
                        st.markdown(f"**{char['role']}**")
                        st.caption(f"{char.get('profession', '')} · {char.get('era', '')} · Age {char.get('age_range', 'N/A')}")
                        views = ", ".join(char.get("views", ["front", "three_quarter", "side"]))
                        exprs = ", ".join(char.get("expressions", ["focused", "curious", "reflective"]))
                        st.markdown(f"**Camera Views:** `{views}`")
                        st.markdown(f"**Expressions:** {exprs}")
                        st.markdown(f"**Hairstyle & Posture:** {char.get('hairstyle', '')} · {char.get('body_language', '')}")
                        st.caption(char.get("design_brief", ""))

    with env_tab:
        envs = project.environments or []
        if not envs:
            st.info("Story environments will be listed here (shops, stalls, factories, offices, markets, boardrooms).")
        else:
            e_cols = st.columns(min(3, len(envs)))
            for idx, env in enumerate(envs):
                with e_cols[idx % len(e_cols)]:
                    with st.container(border=True):
                        st.markdown(f"**{env.get('name', 'Environment')}**")
                        st.caption(f"Type: {env.get('type', 'Illustrated 2D Set')}")
                        st.markdown(env.get("mood", ""))

    st.divider()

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
            f"Palette: `{ch.get('palette_mode', 'growth_boom')}` · Chapter Target: ~{ch.get('target_seconds', 72)}s"
        )
        shots = ch.get("shots", [])
        if not shots:
            st.info("No visual shots generated for this chapter yet.")
            continue

        total_weight = sum(float(s.get("weight", 1.0)) for s in shots) or 1.0
        ch_dur = float(ch.get("measured_duration_sec") or ch.get("target_seconds") or 72)

        for shot in shots:
            scene_counter += 1
            shot_sec = round(ch_dur * (float(shot.get("weight", 1.0)) / total_weight), 1)
            with st.container(border=True):
                img_col, info_col = st.columns([1.2, 2.05])

                with img_col:
                    preview_path = shot.get("preview_image", "")
                    if preview_path and Path(preview_path).exists():
                        st.image(
                            preview_path,
                            width="stretch",
                            caption=f"Scene {scene_counter} · {shot.get('template', '').replace('_', ' ').title()}",
                        )
                    else:
                        st.info("2D storyboard frame queued.")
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
                            st.caption(shot["year_tag"])

                    d1, d2 = st.columns(2)
                    with d1:
                        st.markdown(f"**Environment:** {shot.get('environment', 'Illustrated 2D setting')}")
                        st.markdown(f"**Camera Direction:** {shot.get('camera_angle', 'Cinematic 2D framing')}")
                        st.markdown(f"**Character Actions:** {shot.get('character_action', 'Expressive documentary motion')}")
                    with d2:
                        st.markdown(f"**Lighting:** {shot.get('lighting', 'Dramatic documentary lighting')}")
                        st.markdown(f"**Animation Instructions:** {shot.get('animation_instruction', 'Layered 2D parallax & smooth push-in')}")
                        st.markdown(f"**Emotional Tone:** {shot.get('emotional_tone', 'Engaging documentary pacing')}")

                    shot_chars = [chars_by_id[cid] for cid in shot.get("character_ids", []) if cid in chars_by_id]
                    if shot_chars:
                        st.caption("Characters: " + " · ".join(f"{sc['role']} ({sc['era']})" for sc in shot_chars))

                    with st.expander("✏️ Refine / Regenerate This Individual Scene Spec (Offline)", expanded=False):
                        with st.form(key=f"regen_scene_{project.project_id}_{ch['id']}_{shot['id']}"):
                            new_cam = st.text_input("Camera Direction", value=shot.get("camera_angle", ""))
                            new_light = st.text_input("Lighting", value=shot.get("lighting", ""))
                            new_anim = st.text_input(
                                "Animation Instructions",
                                value=shot.get("animation_instruction", "Layered 2D parallax, expressive gestures, smooth push-in"),
                            )
                            if st.form_submit_button("🔄 Update Scene Specification (0 API Calls)"):
                                service.regenerate_scene_spec(
                                    project_id=project.project_id,
                                    chapter_id=ch["id"],
                                    shot_id=shot["id"],
                                    camera_angle=new_cam,
                                    lighting=new_light,
                                    animation_instruction=new_anim,
                                    session=session,
                                )
                                st.success(f"Updated Scene {scene_counter} specification.")
                                st.rerun()

                        st.caption("Future V1.5 Animation Provider Contract (Read-Only Interface Preview):")
                        st.json(build_v15_scene_contract(shot, project.characters))
