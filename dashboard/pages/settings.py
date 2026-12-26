"""Settings — Theme, Mode isolation, Operator Authentication, GitHub/Supabase status & Roadmap."""
from __future__ import annotations

import streamlit as st

from dashboard.components.layout import render_page_header
from dashboard.components.theme import render_badge
from dashboard.models.schemas import UserSession
from dashboard.services.project_service import DashboardProjectService


def render(service: DashboardProjectService, session: UserSession) -> None:
    render_page_header(
        title="Settings & Security",
        subtitle="Manage appearance, application mode, operator sign-in, and cloud integration status.",
        is_demo_data=service.config.is_demo_mode,
    )

    col_l, col_r = st.columns(2)

    with col_l:
        with st.container(border=True):
            st.markdown("### Appearance")
            current = st.session_state.get("theme", service.config.default_theme)
            picked = st.radio(
                "Workspace Theme",
                options=["dark", "light"],
                index=0 if current == "dark" else 1,
                format_func=lambda v: "🌙 Dark Studio Theme" if v == "dark" else "☀️ Light Studio Theme",
                horizontal=True,
                key="settings_theme_radio",
            )
            if picked != current:
                st.session_state["theme"] = picked
                st.rerun()

        with st.container(border=True):
            st.markdown("### Application Mode & Security")
            if service.config.is_demo_mode:
                st.markdown(render_badge("PAUSED_QUOTA", "DEMO MODE (Default Safe State)"), unsafe_allow_html=True)
                st.caption(
                    "DEMO MODE uses local SQLite and Nokia demonstration artifacts. Real GitHub Actions production "
                    "triggers and Gemini API calls are blocked at both UI and service layers."
                )
            else:
                st.markdown(render_badge("COMPLETED", "PRODUCTION MODE"), unsafe_allow_html=True)
                st.caption("PRODUCTION MODE enabled server-side. Operator sign-in is required before dispatching workflows.")

            st.markdown(f"**Current Session:** `{session.username}` · Role: `{session.role}`")
            st.markdown(f"**Can Trigger Real Production:** {'✅ Yes' if session.can_trigger_production else '🔒 No (Blocked)'}")
            st.markdown(f"**Can Download Private Deliverables:** {'✅ Yes' if session.can_download_private_artifacts else '🔒 Sign-in Required'}")

            if not service.config.is_demo_mode:
                st.divider()
                st.markdown("#### Operator Sign-In (Production Mode)")
                with st.form("operator_login_form"):
                    op_user = st.text_input("Operator Name", value="Studio Operator")
                    op_pass = st.text_input("Operator Passphrase", type="password")
                    submitted = st.form_submit_button("Sign In")
                    if submitted:
                        ok, new_session, msg = service.auth.authenticate_operator(op_user, op_pass)
                        if ok:
                            st.session_state["user_session"] = new_session
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

    with col_r:
        with st.container(border=True):
            st.markdown("### Backend Control-Plane Integration")
            cfg = service.config.safe_summary()
            st.markdown(f"- **GitHub Repository:** `{cfg['github_repository']}`")
            st.markdown(f"- **Target Branch:** `{cfg['github_target_branch']}`")
            st.markdown(f"- **Production Workflow:** `{cfg['github_workflow_file']}`")
            st.markdown(
                f"- **GitHub Server Token:** {'✅ Configured (Redacted)' if cfg['github_token_configured'] else '⚪ Not configured (DEMO safe)'}"
            )
            st.markdown(
                f"- **Production Dispatch Opt-In:** {'✅ Enabled' if cfg['allow_production_dispatch'] else '🔒 Disabled by default'}"
            )
            st.markdown("- **Zero-Paid-API Lock:** ✅ Enforced (`enable_paid_api: false`)")
            st.markdown("- **Anti-Robotic Voice Lock:** ✅ Enforced (`enable_robotic_fallback: false`)")
            st.caption("Secrets are stored strictly server-side in environment variables or `.streamlit/secrets.toml` and are never displayed.")

        with st.container(border=True):
            st.markdown("### Storage Backend")
            sb_status = service.supabase.status()
            st.markdown(f"- **Active Provider:** {sb_status['provider']}")
            st.markdown(f"- **Local SQLite Path:** `{service.config.sqlite_path}`")
            st.caption(sb_status["message"])

    # Future Compatibility Architecture Readiness
    with st.container(border=True):
        st.markdown("### Extensible Architecture Readiness (Future Releases)")
        st.caption(
            "V1.4 intentionally keeps scope focused on no-code business documentaries while structuring "
            "data models and adapters cleanly for future expansion:"
        )
        f1, f2, f3 = st.columns(3)
        with f1:
            st.markdown("- Multi-channel profiles (`channel_profile`)")
            st.markdown("- Multi-user ownership (`owner_id` + Supabase)")
            st.markdown("- Scheduled production queues")
        with f2:
            st.markdown("- Educational & cartoon storytelling presets")
            st.markdown("- Additional approved neural voice providers")
            st.markdown("- Optional n8n webhook automation")
        with f3:
            st.markdown("- Batched 2–3 min narration blocks")
            st.markdown("- Human-approved YouTube publishing (`publish_enabled: false`)")
            st.markdown("- Independent from MarketSense India")
