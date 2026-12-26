"""BusinessStory AI Studio V1.4 — No-Code AI Video Creator Dashboard.

Launch locally with:
    streamlit run dashboard/app.py

Acts purely as a lightweight control plane over the V1.3.1 Remotion/FFmpeg/GitHub Actions
documentary production engine. Never runs heavy video rendering inside Streamlit and
defaults to safe DEMO MODE with zero Gemini API calls.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Ensure repository root is importable when invoked as `streamlit run dashboard/app.py`
_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import streamlit as st

from dashboard.components.layout import render_sidebar, render_troubleshooting_drawer
from dashboard.components.theme import apply_studio_theme
from dashboard.config.settings import load_app_config
from dashboard.pages import (
    create_video,
    home,
    my_projects,
    production_tracker,
    quota_cost,
    scene_studio,
    settings,
    story_editor,
    video_library,
    voice_studio,
)
from dashboard.services.project_service import DashboardProjectService


def get_service() -> DashboardProjectService:
    """Initialize and hold a single DashboardProjectService per Streamlit session."""
    if "dashboard_service" not in st.session_state:
        config = load_app_config()
        st.session_state["dashboard_service"] = DashboardProjectService(config=config)
    return st.session_state["dashboard_service"]


def main() -> None:
    st.set_page_config(
        page_title="BusinessStory AI Studio V1.4",
        page_icon="🎥",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    service = get_service()

    if "theme" not in st.session_state:
        st.session_state["theme"] = service.config.default_theme
    if "user_session" not in st.session_state:
        st.session_state["user_session"] = service.auth.default_session()
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = "Home"

    # Handle programmatic navigation requests safely before rendering sidebar radio
    if "pending_navigation" in st.session_state:
        st.session_state["active_page"] = st.session_state.pop("pending_navigation")

    apply_studio_theme(st.session_state["theme"])

    session = st.session_state["user_session"]
    active_page = render_sidebar(service=service, session=session)

    # Re-apply theme immediately if toggled from sidebar
    apply_studio_theme(st.session_state["theme"])

    page_registry = {
        "Home": home.render,
        "Create Video": create_video.render,
        "My Projects": my_projects.render,
        "Story Editor": story_editor.render,
        "Voice Studio": voice_studio.render,
        "Scene Studio": scene_studio.render,
        "Production Tracker": production_tracker.render,
        "Video Library": video_library.render,
        "Quota & Cost": quota_cost.render,
        "Settings": settings.render,
    }

    renderer = page_registry.get(active_page, home.render)
    try:
        renderer(service=service, session=session)
    except Exception as exc:
        service.logger.error("ui", f"Page '{active_page}' encountered an unexpected error: {exc}")
        st.error(
            "Something went wrong while loading this view. Your saved projects are safe. "
            "Open Troubleshooting below for redacted details."
        )

    render_troubleshooting_drawer(service=service)


if __name__ == "__main__":
    main()
