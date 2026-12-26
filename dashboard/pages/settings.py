"""Settings — Providers, Credentials, Free-Tier Budgets, Zero-Paid-API, V1.5 Animation & Cloud Deployment."""
from __future__ import annotations

import streamlit as st

from dashboard.components.layout import render_page_header
from dashboard.components.theme import render_badge, render_metric_card
from dashboard.config.settings import SUPPORTED_LANGUAGES
from dashboard.models.schemas import UserSession
from dashboard.services.animation_providers import FUTURE_V15_ENGINE_INTERFACES, list_animation_styles
from dashboard.services.project_service import DashboardProjectService
from dashboard.services.quota_service import plan_future_narration_batching


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Settings, Quota & Security",
        subtitle="Manage appearance, TTS providers, secure server-side credentials, free-tier budgets, V1.5 animation readiness, and cloud deployment.",
        is_demo_data=service.config.is_demo_mode,
    )

    quota = service.get_quota_snapshot()
    cfg = service.config.safe_summary()

    # Zero-Paid-API & Quota Strip
    q1, q2, q3, q4 = st.columns(4)
    with q1:
        render_metric_card("Zero-Paid-API Mode", "ENABLED", "Paid API upgrades blocked")
    with q2:
        render_metric_card("Per-Run TTS Budget", f"{quota.configured_per_run_budget} reqs", "Free-tier safety cap")
    with q3:
        render_metric_card("Recorded Local Usage", str(quota.confirmed_requests_used), "Not live provider balance")
    with q4:
        render_metric_card("Paid API Cost", "$0.00", f"Cache hits saved: {quota.cache_hits}")

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    sec_tab, quota_tab, anim_tab, cloud_tab = st.tabs(
        [
            "🔐 Appearance, Auth & Credentials",
            "⚡ Free-Tier Budgets & Narration Batching",
            "🎨 Rendering & Future V1.5 Animation",
            "☁️ Streamlit Cloud & Storage",
        ]
    )

    with sec_tab:
        col_l, col_r = st.columns(2)
        with col_l:
            with st.container(border=True):
                st.markdown("### Workspace Preferences")
                current = st.session_state.get("theme", service.config.default_theme)
                picked = st.radio(
                    "Theme",
                    options=["dark", "light"],
                    index=0 if current == "dark" else 1,
                    format_func=lambda v: "🌙 Dark Studio Theme" if v == "dark" else "☀️ Light Studio Theme",
                    horizontal=True,
                    key="settings_theme_radio",
                )
                if picked != current:
                    st.session_state["theme"] = picked
                    st.rerun()

                st.selectbox(
                    "Default Language",
                    options=list(SUPPORTED_LANGUAGES),
                    index=list(SUPPORTED_LANGUAGES).index(service.config.default_language),
                    key="settings_default_lang",
                )

            with st.container(border=True):
                st.markdown("### Mode & Operator Authentication")
                if service.config.is_demo_mode:
                    st.markdown(render_badge("PAUSED_QUOTA", "DEMO MODE (Default Safe State)"), unsafe_allow_html=True)
                    st.caption("Real production workflow dispatches and live TTS synthesis are blocked in DEMO MODE.")
                else:
                    st.markdown(render_badge("COMPLETED", "PRODUCTION MODE"), unsafe_allow_html=True)

                st.markdown(f"- **Signed-In Session:** `{session.username}` (`{session.role}`)")
                st.markdown(f"- **Can Trigger Production:** {'✅ Yes' if session.can_trigger_production else '🔒 Blocked'}")
                st.markdown(f"- **Private Downloads:** {'✅ Authorized' if session.can_download_private_artifacts else '🔒 Sign-in Required'}")

                if not service.config.is_demo_mode:
                    with st.form("operator_login_form"):
                        op_user = st.text_input("Operator Name", value="Studio Operator")
                        op_pass = st.text_input("Operator Passphrase", type="password")
                        if st.form_submit_button("Sign In"):
                            ok, new_session, msg = service.auth.authenticate_operator(op_user, op_pass)
                            if ok:
                                st.session_state["user_session"] = new_session
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)

        with col_r:
            with st.container(border=True):
                st.markdown("### Server-Side Credential Status (Redacted)")
                st.markdown(f"- **GitHub Repository:** `{cfg['github_repository']}` (`{cfg['github_target_branch']}` / `{cfg['github_workflow_file']}`)")
                st.markdown(f"- **GitHub Token:** {'✅ Configured (Hidden)' if cfg['github_token_configured'] else '⚪ Not Set'}")
                st.markdown(f"- **Gemini API Key (Engine):** {'✅ Configured (Hidden)' if cfg['gemini_key_configured'] else '⚪ Not Set locally'}")
                st.markdown(f"- **Azure Speech F0 (Optional):** {'✅ Configured (' + cfg['azure_tts_region'] + ')' if cfg['azure_tts_configured'] else '⚪ Not Set'}")
                st.markdown(f"- **Operator Passphrase Hash:** {'✅ Configured' if cfg['operator_auth_configured'] else '⚪ Not Set'}")
                st.markdown("- **Zero-Paid-API Lock:** ✅ Enforced (`enable_paid_api = false`)")
                st.markdown("- **Anti-Robotic Lock:** ✅ Enforced (`enable_robotic_fallback = false`)")
                st.caption("Secrets are read strictly server-side from environment variables or `.streamlit/secrets.toml` and are never displayed.")

    with quota_tab:
        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                st.markdown("### Local Tracking vs. Provider Quota Transparency")
                st.markdown(f"- **Selected Default Provider:** `{quota.tts_provider}` (`{quota.tts_model}` / `{quota.approved_voice}`)")
                st.markdown(f"- **Known Free-Tier Limit (Estimate):** ~`{quota.free_tier_daily_limit_estimate}` RPD (Gemini) / 500k chars/mo (Azure F0)")
                st.markdown(f"- **Recorded Local Requests:** `{quota.confirmed_requests_used}` (`live_quota_verified = {quota.live_quota_verified}`)")
                st.markdown(f"- **Last Successful Request:** `{quota.last_successful_request_at}`")
                st.markdown(f"- **Next Eligible Retry (IST):** `{quota.recommended_retry_ist}`")
                st.info(quota.quota_message)
        with c2:
            with st.container(border=True):
                st.markdown("### Future 2–3 Minute Narration Batching Readiness")
                block_min = st.slider("Target Batch Block Size (minutes)", 2.0, 3.0, 2.5, 0.25, key="set_batch_min")
                plan = plan_future_narration_batching(726, 10, block_min)
                st.markdown(f"- **Current Active V1.3.1 Engine:** `{plan['current_requests_needed']}` requests (1 per chapter)")
                st.markdown(f"- **Future Batched Blocks:** `{plan['projected_batched_requests']}` requests")
                st.markdown(f"- **Projected Savings:** **{plan['projected_requests_saved']} fewer calls ({plan['projected_savings_percent']}%)**")
                st.caption(plan["note"])

    with anim_tab:
        st.markdown("### Animation Styles & Future V1.5 Cinematic Animation Engine Interfaces")
        st.caption(
            "Existing Nokia production stays strictly on the V1.3.1 Remotion renderer. "
            "No large AI image/video models are downloaded during V1.4.1."
        )
        a_l, a_r = st.columns(2)
        with a_l:
            st.markdown("#### Selectable Animation Styles")
            for style in list_animation_styles():
                with st.container(border=True):
                    st.markdown(
                        f"**{style.display_name}** "
                        + render_badge("COMPLETED" if style.available_now else "SCRIPT_READY", style.badge_label),
                        unsafe_allow_html=True,
                    )
                    st.caption(f"{style.engine_backend} — {style.description}")
        with a_r:
            st.markdown("#### Modular V1.5 Rendering Provider Interfaces")
            for eng in FUTURE_V15_ENGINE_INTERFACES:
                with st.container(border=True):
                    st.markdown(
                        f"**{eng.name}** "
                        + render_badge("COMPLETED" if eng.status == "ACTIVE" else "QUEUED", eng.phase),
                        unsafe_allow_html=True,
                    )
                    for cap in eng.capabilities:
                        st.caption(f"• {cap}")
                    st.caption(f"Requirements: {eng.requirements}")

    with cloud_tab:
        st.markdown("### Storage & Streamlit Community Cloud Deployment Readiness")
        sb_status = service.supabase.status()
        with st.container(border=True):
            st.markdown(f"- **Active Metadata Storage:** {sb_status['provider']}")
            st.markdown(f"- **Local SQLite Path:** `{service.config.sqlite_path}`")
            st.markdown(f"- **Isolated Project Workspaces:** `{service.config.projects_root}`")
            st.caption(sb_status["message"])

        with st.container(border=True):
            st.markdown("#### Streamlit Community Cloud Hosting Checklist")
            st.markdown("- ✅ `requirements.txt` + `requirements-dashboard.txt` prepared (lightweight control plane only)")
            st.markdown("- ✅ `.streamlit/config.toml` configured with `enableCORS=true`, `enableXsrfProtection=true`")
            st.markdown("- ✅ `.streamlit/secrets.toml.example` prepared (HTTPS + operator SHA-256 auth + least-privilege GitHub PAT)")
            st.markdown("- ✅ Zero heavy rendering inside Streamlit; background production dispatches to GitHub Actions")
            st.markdown("- ⏳ **Live Cloud URL Status:** Not yet deployed — follow `docs/STREAMLIT_CLOUD_DEPLOYMENT.md` to publish and verify your HTTPS URL.")
