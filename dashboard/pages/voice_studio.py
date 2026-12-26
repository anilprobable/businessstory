"""Voice Studio — Multi-Provider TTS, Pronunciation Dictionary, Audio Upload & Quota Status (V1.4.1)."""
from __future__ import annotations

from pathlib import Path
import uuid
import streamlit as st

from dashboard.components.layout import (
    render_demo_data_banner,
    render_page_header,
    render_project_selector,
)
from dashboard.components.theme import render_badge
from dashboard.config.settings import (
    PERMANENTLY_DISABLED_VOICES,
    SUPPORTED_LANGUAGES,
    SUPPORTED_NARRATION_TONES,
)
from dashboard.models.schemas import UserSession, VoiceProfile
from dashboard.services.project_service import DashboardProjectService
from dashboard.services.tts_providers import (
    LOCAL_TTS_MODEL_EVALUATION,
    apply_pronunciation_dict,
)
from dashboard.services.validation_service import ValidationError


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Voice Studio",
        subtitle="Choose from 4 TTS providers, tune Indian storyteller pacing & pronunciation, upload WAV/MP3 narration, or approve your voice lock.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "Zero Gemini or Azure TTS API calls are made during development. Silent provider switching & robotic fallbacks are permanently disabled.",
    )

    project = render_project_selector(service, key_prefix="voice")
    if not project:
        return

    quota = service.get_quota_snapshot()
    descriptors = service.tts_registry.list_descriptors(service.config)
    desc_by_id = {d.provider_id: d for d in descriptors}

    # Provider Overview Cards
    st.subheader("Multi-Provider TTS Architecture")
    p_cols = st.columns(4)
    for idx, desc in enumerate(descriptors):
        with p_cols[idx]:
            with st.container(border=True):
                st.markdown(f"**{desc.display_name}**")
                badge_kind = (
                    "COMPLETED"
                    if desc.status in {"ACTIVE_APPROVED", "AVAILABLE_OFFLINE"}
                    else "PAUSED_QUOTA"
                )
                st.markdown(render_badge(badge_kind, desc.status.replace("_", " ").title()), unsafe_allow_html=True)
                st.caption(desc.free_tier_limits)
                st.caption(desc.notes)

    st.divider()

    # Voice Configuration & Controls + Quota Panel
    cfg_col, side_col = st.columns([1.6, 1.15])

    with cfg_col:
        with st.container(border=True):
            st.markdown(f"### Configure Voice for {project.company}")

            prov_ids = [d.provider_id for d in descriptors]
            cur_prov = project.tts_provider if project.tts_provider in prov_ids else "gemini_tts"
            chosen_prov = st.selectbox(
                "TTS Provider",
                options=prov_ids,
                index=prov_ids.index(cur_prov),
                format_func=lambda pid: desc_by_id[pid].display_name,
                key=f"vs_prov_{project.project_id}",
            )
            chosen_desc = desc_by_id[chosen_prov]
            voice_opts = [v["id"] for v in chosen_desc.voices]
            voice_labels = {v["id"]: v["label"] for v in chosen_desc.voices}
            voice_models = {v["id"]: v["model"] for v in chosen_desc.voices}

            cur_voice = project.approved_voice if project.approved_voice in voice_opts else voice_opts[0]
            chosen_voice = st.selectbox(
                "Voice Selection",
                options=voice_opts,
                index=voice_opts.index(cur_voice),
                format_func=lambda vid: voice_labels[vid],
                key=f"vs_voice_{project.project_id}_{chosen_prov}",
            )

            v1, v2, v3 = st.columns(3)
            with v1:
                lang_idx = list(SUPPORTED_LANGUAGES).index(project.language) if project.language in SUPPORTED_LANGUAGES else 0
                chosen_lang = st.selectbox("Language", options=list(SUPPORTED_LANGUAGES), index=lang_idx, key=f"vs_lang_{project.project_id}")
            with v2:
                tone_idx = list(SUPPORTED_NARRATION_TONES).index(project.narration_style) if project.narration_style in SUPPORTED_NARRATION_TONES else 0
                chosen_tone = st.selectbox("Emotional Tone", options=list(SUPPORTED_NARRATION_TONES), index=tone_idx, key=f"vs_tone_{project.project_id}")
            with v3:
                chosen_speed = st.slider(
                    "Narration Speed",
                    min_value=0.80,
                    max_value=1.20,
                    value=float(project.narration_speed or 1.0),
                    step=0.05,
                    key=f"vs_speed_{project.project_id}",
                )

            # Pronunciation Dictionary
            existing_dict_lines = "\n".join(f"{k}={v}" for k, v in (project.pronunciation_dict or {}).items())
            pron_raw = st.text_area(
                "Pronunciation Dictionary (one `Term=Pronunciation` per line)",
                value=existing_dict_lines or "D-Mart=डी-मार्ट\nEBITDA=ईबिटडा",
                height=75,
                key=f"vs_pron_{project.project_id}",
            )
            pron_dict: dict[str, str] = {}
            for line in pron_raw.splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    if k.strip() and v.strip():
                        pron_dict[k.strip()] = v.strip()

            b1, b2 = st.columns(2)
            with b1:
                if st.button("💾 Save & Approve Voice Lock", type="primary", width="stretch", key=f"vs_save_{project.project_id}"):
                    try:
                        service.save_voice_settings(
                            project_id=project.project_id,
                            tts_provider=chosen_prov,
                            voice_id=chosen_voice,
                            model_id=voice_models[chosen_voice],
                            language=chosen_lang,
                            tone=chosen_tone,
                            speed=chosen_speed,
                            pronunciation_dict=pron_dict,
                            approve=True,
                            session=session,
                        )
                        st.success(f"Approved voice lock: `{chosen_prov}` / `{chosen_voice}`.")
                        st.rerun()
                    except ValidationError as exc:
                        st.error(str(exc))
            with b2:
                if st.button("⭐ Save as Reusable Voice Profile", width="stretch", key=f"vs_save_prof_{project.project_id}"):
                    prof = VoiceProfile(
                        profile_id=f"vp_{uuid.uuid4().hex[:8]}",
                        name=f"{chosen_voice} ({chosen_lang} · {chosen_tone[:18]})",
                        provider=chosen_prov,
                        voice_id=chosen_voice,
                        model_id=voice_models[chosen_voice],
                        language=chosen_lang,
                        tone=chosen_tone,
                        speed=chosen_speed,
                        pronunciation_dict=pron_dict,
                        approved=True,
                    )
                    service.save_voice_profile(prof, session)
                    st.success(f"Saved voice profile **{prof.name}**.")
                    st.rerun()

    with side_col:
        with st.container(border=True):
            st.markdown("### Provider Quota & Safety Guard")
            st.markdown(
                render_badge("COMPLETED" if project.narration_approved else "DRAFT", "Gate 3 Approved" if project.narration_approved else "Approval Pending")
                + " "
                + render_badge("QUEUED", "NO SILENT SWITCH"),
                unsafe_allow_html=True,
            )
            st.markdown(f"- **Active Provider:** `{project.tts_provider}`")
            st.markdown(f"- **Locked Voice:** `{project.approved_voice}` (`{project.approved_tts_model}`)")
            st.markdown(f"- **Local Recorded Calls:** `{quota.confirmed_requests_used}` (Cap: `{quota.configured_per_run_budget}`/run)")
            st.markdown(f"- **Cached Chapters:** `{sum(1 for c in project.chapters if c.get('audio_status') == 'VERIFIED_CACHED')}/{len(project.chapters)}`")
            st.markdown(f"- **Next Retry (IST):** `{quota.recommended_retry_ist}`")
            st.markdown(f"- **Paid API Spend:** `$0.00`")
            st.caption("If the chosen provider hits quota or is unavailable, production pauses cleanly and notifies you — never substituting robotic audio.")

    # Audition (15-30s) & Provider D User Audio Upload
    aud_tab, up_tab, prof_tab, local_tab = st.tabs(
        [
            "🎧 15–30s Voice Audition & Playback",
            "⬆️ Provider D: Upload WAV/MP3 Narration",
            "⭐ Saved Voice Profiles",
            "🖥️ Provider C: Local Open-Source Evaluation",
        ]
    )

    with aud_tab:
        sample_text = (
            project.chapters[0].get("narration_display", "")[:280]
            if project.chapters
            else "एक ज़माना था जब हर business कहानी के पीछे एक गहरा strategic फैसला छिपा होता था।"
        )
        preview_applied = apply_pronunciation_dict(sample_text, project.pronunciation_dict)
        st.markdown(f'<div class="bs-script-box"><strong>15–30s Audition Excerpt (Pronunciation Preview):</strong><br/>{preview_applied}</div>', unsafe_allow_html=True)
        st.button(
            "🔒 Synthesize Fresh 15–30s Audition (Disabled in Dev / Demo Mode — Preserves Quota)",
            disabled=True,
            width="stretch",
        )
        local_samples = service.artifacts.find_local_approved_audio_samples(project)
        if local_samples:
            st.success(f"Found {len(local_samples)} local approved audio file(s) ready for playback:")
            idx = st.selectbox(
                "Select Local Audio File",
                options=list(range(len(local_samples))),
                format_func=lambda i: f"{local_samples[i]['label']} ({local_samples[i]['size_kb']} KB)",
                key="vs_local_play",
            )
            st.audio(Path(local_samples[idx]["path"]).read_bytes(), format=local_samples[idx]["format"])
        else:
            st.info(
                "No local `.wav` or `.mp3` sample files exist in this clean Git checkout. "
                "Upload an approved recording under **Provider D** or place cached Achird files in `cache/v1_3/` to play them here."
            )

    with up_tab:
        st.markdown("#### Upload Chapter-Level or Complete Documentary Narration (WAV / MP3)")
        st.caption("Automatically checks file integrity, sample rate (>=16 kHz for WAV), duration, and non-silence with $0 API cost.")
        scope_opts = ["full_documentary"] + [ch["id"] for ch in project.chapters]
        scope_labels = {"full_documentary": "Complete Documentary Narration"}
        for ch in project.chapters:
            scope_labels[ch["id"]] = f"Chapter: {ch['title']}"
        chosen_scope = st.selectbox(
            "Target Narration Scope",
            options=scope_opts,
            format_func=lambda s: scope_labels.get(s, s),
            key=f"vs_up_scope_{project.project_id}",
        )
        up_file = st.file_uploader(
            "Upload WAV or MP3 Audio File",
            type=["wav", "mp3"],
            key=f"vs_up_file_{project.project_id}",
        )
        if up_file is not None:
            fmt = "audio/wav" if up_file.name.lower().endswith(".wav") else "audio/mpeg"
            st.audio(up_file.getvalue(), format=fmt)
            if st.button("✅ Validate & Attach Uploaded Narration", type="primary", key=f"vs_up_attach_{project.project_id}"):
                try:
                    meta = service.register_uploaded_audio(
                        project_id=project.project_id,
                        target_scope=chosen_scope,
                        filename=up_file.name,
                        raw_bytes=up_file.getvalue(),
                        session=session,
                    )
                    st.success(
                        f"Validated & attached `{meta['filename']}` "
                        f"({meta.get('duration_seconds')}s · {meta.get('size_kb')} KB · SHA-256 `{meta['sha256'][:12]}…`)."
                    )
                    st.rerun()
                except ValidationError as exc:
                    st.error(str(exc))

        if project.uploaded_audio_files:
            st.markdown("##### Attached Uploaded Audio Files")
            for scope, info in project.uploaded_audio_files.items():
                st.caption(
                    f"• `{scope}` → `{info.get('filename')}` ({info.get('duration_seconds')}s, {info.get('size_kb')} KB)"
                )

    with prof_tab:
        profiles = service.list_voice_profiles()
        for vp in profiles:
            with st.container(border=True):
                c1, c2 = st.columns([3, 1.2])
                with c1:
                    st.markdown(f"**{vp.name}**")
                    st.caption(f"Provider: `{vp.provider}` · Voice: `{vp.voice_id}` · Lang: {vp.language} · Speed: {vp.speed}x")
                with c2:
                    if st.button("Apply Profile", key=f"apply_vp_{project.project_id}_{vp.profile_id}", width="stretch"):
                        service.save_voice_settings(
                            project_id=project.project_id,
                            tts_provider=vp.provider,
                            voice_id=vp.voice_id,
                            model_id=vp.model_id,
                            language=vp.language,
                            tone=vp.tone,
                            speed=vp.speed,
                            pronunciation_dict=vp.pronunciation_dict,
                            approve=vp.approved,
                            session=session,
                        )
                        st.success(f"Applied voice profile '{vp.name}'.")
                        st.rerun()

    with local_tab:
        st.markdown("#### Local Open-Source Indian / Multilingual TTS Evaluation (Zero Model Downloads in V1.4.1)")
        for item in LOCAL_TTS_MODEL_EVALUATION:
            with st.container(border=True):
                st.markdown(f"**{item['name']}** (`{item['model_id']}`)")
                st.markdown(f"- **Languages:** {item['languages']}")
                st.markdown(f"- **License Check:** {item['license']}")
                st.markdown(f"- **Hardware & Storage:** {item['hardware']}")
                st.caption(f"{item['quality_notes']} · Status: {item['download_status']}")

    with st.container(border=True):
        st.markdown("#### Permanent Anti-Robotic Policy")
        st.caption(f"Permanently disabled fallback engines: {', '.join(sorted(PERMANENTLY_DISABLED_VOICES))}.")
