"""Shared sidebar navigation, headers, demo banners, and troubleshooting drawer."""
from __future__ import annotations

import html
import streamlit as st

from dashboard.components.theme import render_badge
from dashboard.models.schemas import DocumentaryProject, UserSession
from dashboard.services.project_service import DashboardProjectService

NAV_ITEMS: tuple[tuple[str, str], ...] = (
    ("Home", "🏠"),
    ("Create Video", "✨"),
    ("Research Studio", "🔎"),
    ("Script Studio", "📝"),
    ("Storyboard Studio", "🎬"),
    ("Voice Studio", "🎙️"),
    ("Production Centre", "📊"),
    ("Project Library", "📁"),
    ("Export Centre", "📦"),
    ("Settings", "⚙️"),
)


def render_sidebar(
    service: DashboardProjectService,
    session: UserSession,
) -> str:
    """Render clean non-technical sidebar navigation across all 10 studio modules."""
    with st.sidebar:
        st.markdown("### 🎥 BusinessStory Studio")
        st.caption("V1.4.1 Universal No-Code Video Creator")

        if service.config.is_demo_mode:
            st.markdown(
                render_badge("PAUSED_QUOTA", "DEMO MODE · Safe Sandbox"),
                unsafe_allow_html=True,
            )
            st.caption("Uses demo data & local artifacts. Zero AI quota used.")
        else:
            st.markdown(
                render_badge("COMPLETED", "PRODUCTION MODE"),
                unsafe_allow_html=True,
            )
            st.caption(f"Operator: {session.username} ({session.role})")

        st.divider()

        current_page = st.session_state.get("active_page", "Home")
        labels = [f"{icon}  {name}" for name, icon in NAV_ITEMS]
        names = [name for name, _ in NAV_ITEMS]
        idx = names.index(current_page) if current_page in names else 0

        selected_label = st.radio(
            "Workspace",
            options=labels,
            index=idx,
            label_visibility="collapsed",
            key="sidebar_nav_radio",
        )
        selected_name = names[labels.index(selected_label)]
        st.session_state["active_page"] = selected_name

        st.divider()

        # Quick Theme Switcher
        current_theme = st.session_state.get("theme", service.config.default_theme)
        dark_on = st.toggle(
            "Dark Theme",
            value=(current_theme == "dark"),
            key="sidebar_theme_toggle",
        )
        st.session_state["theme"] = "dark" if dark_on else "light"

        # Quick Active Project context
        projects = service.list_projects()
        if projects:
            proj_ids = [p.project_id for p in projects]
            proj_labels = {p.project_id: f"{p.company} — {p.status.replace('_', ' ').title()}" for p in projects}
            current_pid = st.session_state.get("selected_project_id", proj_ids[0])
            if current_pid not in proj_ids:
                current_pid = proj_ids[0]
            chosen_pid = st.selectbox(
                "Active Documentary",
                options=proj_ids,
                index=proj_ids.index(current_pid),
                format_func=lambda pid: proj_labels[pid],
                key="sidebar_active_project",
            )
            st.session_state["selected_project_id"] = chosen_pid

        st.caption("Engine: V1.3.1 · Multi-TTS · $0 Paid API")
        return selected_name


def render_page_header(title: str, subtitle: str, is_demo_data: bool = False) -> None:
    """Render a consistent executive page title bar with clear Demo Data marking."""
    col1, col2 = st.columns([4, 1.4])
    with col1:
        st.markdown(f"## {title}")
        st.caption(subtitle)
    with col2:
        if is_demo_data:
            st.markdown(
                '<div style="text-align:right; padding-top:0.65rem;">'
                + render_badge("PAUSED_QUOTA", "DEMO DATA")
                + "</div>",
                unsafe_allow_html=True,
            )


def render_demo_data_banner(service: DashboardProjectService, extra_note: str = "") -> None:
    """Clearly distinguish demonstration data and confirm no live AI calls are made."""
    if not service.config.is_demo_mode:
        return
    note = html.escape(extra_note) if extra_note else (
        "Displaying Nokia V1.3.1 recovery artifacts and safe demonstration projects. "
        "Live GitHub production triggers and Gemini TTS API calls are disabled."
    )
    st.markdown(
        f'<div class="bs-banner"><strong>DEMO MODE Active:</strong> {note}</div>',
        unsafe_allow_html=True,
    )


def render_project_selector(
    service: DashboardProjectService,
    key_prefix: str,
) -> DocumentaryProject | None:
    """Select an active documentary project synchronized with session state."""
    projects = service.list_projects()
    if not projects:
        st.info("No documentary projects yet. Use **Create Video** to start your first project.")
        return None
    proj_ids = [p.project_id for p in projects]
    current_pid = st.session_state.get("selected_project_id", proj_ids[0])
    if current_pid not in proj_ids:
        current_pid = proj_ids[0]
    labels = {
        p.project_id: f"{p.company} — {p.title[:52]} ({'DEMO' if p.is_demo_data else 'LIVE'})"
        for p in projects
    }
    chosen = st.selectbox(
        "Selected Documentary Project",
        options=proj_ids,
        index=proj_ids.index(current_pid),
        format_func=lambda pid: labels[pid],
        key=f"{key_prefix}_project_select",
    )
    st.session_state["selected_project_id"] = chosen
    return service.get_project(chosen)


def render_troubleshooting_drawer(service: DashboardProjectService) -> None:
    """Keep technical logs tucked away in an expandable troubleshooting section."""
    st.divider()
    with st.expander("🛠️ Troubleshooting & Technical Logs (Optional)", expanded=False):
        st.caption(
            "Non-technical creators do not need this section during normal use. "
            "All API keys and tokens are automatically redacted."
        )
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Runtime Configuration (Redacted)**")
            st.json(service.config.safe_summary())
        with c2:
            st.markdown("**Recent Activity Logs**")
            logs = service.logger.recent(limit=15)
            if not logs:
                st.caption("No events recorded in this session yet.")
            else:
                for entry in logs:
                    st.code(
                        f"{entry['timestamp']} [{entry['level']}] ({entry['category']}) {entry['message']}",
                        language="text",
                    )
