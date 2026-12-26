"""Server-side configuration loader for BusinessStory AI Studio V1.4.1.

Security invariants:
- DEMO mode is always the default; PRODUCTION mode requires explicit opt-in.
- Secrets (GitHub token, Azure Speech key, Supabase key, operator passphrase hash)
  are read strictly server-side from environment variables or Streamlit secrets and
  are NEVER exposed in UI widgets, logs, or exported files.
- Paid API escalation and robotic voice fallbacks are permanently disabled by default.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Mapping


class AppMode(str, Enum):
    DEMO = "DEMO"
    PRODUCTION = "PRODUCTION"


REPO_ROOT = Path(__file__).resolve().parents[2]
DASHBOARD_ROOT = REPO_ROOT / "dashboard"
DEFAULT_SQLITE_PATH = DASHBOARD_ROOT / "data" / "businessstory_dashboard.db"
DEFAULT_PROJECTS_ROOT = DASHBOARD_ROOT / "data" / "projects"

APPROVED_VOICE = "Achird"
APPROVED_TTS_MODEL = "gemini-2.5-flash-preview-tts"
DEFAULT_MAX_NEW_TTS_REQUESTS = 5
FREE_TIER_DAILY_TTS_LIMIT = 10

VIDEO_CATEGORIES: tuple[str, ...] = (
    "Company history",
    "Founder success story",
    "Business model explained",
    "Rise and fall",
    "Startup journey",
    "Business idea explained",
    "Industry analysis",
    "Business comparison",
    "Business failure and lessons",
    "Fictional entrepreneurial story",
    "Custom documentary",
)

SUPPORTED_DURATIONS: tuple[str, ...] = (
    "30-second preview",
    "2–3 minutes",
    "5–7 minutes",
    "10–15 minutes",
    "15–20 minutes",
    "Custom duration",
)

SUPPORTED_LANGUAGES: tuple[str, ...] = (
    "Hinglish",
    "Hindi",
    "English",
    "Marathi",
)

SUPPORTED_NARRATION_TONES: tuple[str, ...] = (
    "Natural male Indian business storyteller",
    "Investigative documentary",
    "Inspirational",
    "Conversational",
    "Dramatic",
    "Educational",
)

SUPPORTED_VIDEO_FORMATS: tuple[str, ...] = (
    "YouTube landscape — 16:9",
    "YouTube Shorts — 9:16",
    "Square — 1:1",
)

SUPPORTED_RESOLUTIONS: tuple[str, ...] = (
    "720p preview",
    "1080p production",
)

SUPPORTED_RESEARCH_DEPTHS: tuple[str, ...] = (
    "Deep Evidence-First (17 Dimensions — Recommended)",
    "Standard Verified Overview",
    "Business Idea & Unit Economics Blueprint",
)

# Backward-compatible aliases kept for V1.4 callers/tests
SUPPORTED_NARRATION_STYLES: tuple[str, ...] = (
    "Natural male Indian business storyteller",
    "Conversational Male Indian Storyteller (Achird — Approved)",
    "Investigative documentary",
    "Inspirational",
    "Conversational",
    "Dramatic",
    "Educational",
)

SUPPORTED_ANIMATION_STYLES: tuple[str, ...] = (
    "Classic documentary — existing engine",
    "Cinematic 2D illustrated storytelling",
    "Motion graphics (Coming Soon)",
    "Business whiteboard explanation (Coming Soon)",
    "Cinematic hybrid animation (Coming Soon)",
    "Custom animation style (Coming Soon)",
    "Cinematic 2D Storytelling (Story-Specific Cast)",
)

LIVE_ANIMATION_STYLES: frozenset[str] = frozenset(
    {
        "Classic documentary — existing engine",
        "Cinematic 2D illustrated storytelling",
        "Cinematic 2D Storytelling (Story-Specific Cast)",
    }
)

PERMANENTLY_DISABLED_VOICES: frozenset[str] = frozenset(
    {
        "espeak",
        "espeak-ng",
        "pyttsx3",
        "sapi5",
        "windows_system",
        "powershell_speech",
        "speechd",
        "festival",
        "silent",
    }
)


def _to_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    raw = str(value).strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


def _to_int(value: Any, default: int) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def _read_streamlit_secrets() -> Mapping[str, Any]:
    """Safely inspect st.secrets without raising if Streamlit is absent or unconfigured."""
    try:
        import streamlit as st

        return dict(st.secrets)
    except Exception:
        return {}


@dataclass(frozen=True)
class AppConfig:
    """Immutable runtime configuration for BusinessStory AI Studio V1.4.1."""

    app_mode: AppMode = AppMode.DEMO
    allow_production_dispatch: bool = False
    enable_paid_api: bool = False
    enable_robotic_fallback: bool = False
    default_theme: str = "dark"
    default_language: str = "Hinglish"
    repo_root: Path = REPO_ROOT
    sqlite_path: Path = DEFAULT_SQLITE_PATH
    projects_root: Path = DEFAULT_PROJECTS_ROOT
    artifacts_root: Path = REPO_ROOT / "output"
    cache_root: Path = REPO_ROOT / "cache" / "v1_3"
    github_owner: str = "anilprobable"
    github_repo: str = "businessstory"
    github_branch: str = "dev"
    github_workflow_file: str = "full_documentary.yml"
    github_token_configured: bool = False
    gemini_key_configured: bool = False
    azure_tts_configured: bool = False
    azure_tts_region: str = ""
    supabase_configured: bool = False
    supabase_url: str = ""
    operator_passphrase_sha256: str = ""
    approved_voice: str = APPROVED_VOICE
    approved_tts_model: str = APPROVED_TTS_MODEL
    default_max_new_tts_requests: int = DEFAULT_MAX_NEW_TTS_REQUESTS

    # Private secret holders (never printed in repr or safe_summary)
    _github_token: str = ""
    _azure_tts_key: str = ""
    _supabase_anon_key: str = ""

    def __repr__(self) -> str:
        return (
            f"AppConfig(app_mode={self.app_mode.value!r}, "
            f"allow_production_dispatch={self.allow_production_dispatch!r}, "
            f"github_token_configured={self.github_token_configured!r}, "
            f"azure_tts_configured={self.azure_tts_configured!r}, "
            f"supabase_configured={self.supabase_configured!r})"
        )

    @property
    def is_demo_mode(self) -> bool:
        return self.app_mode == AppMode.DEMO

    @property
    def can_dispatch_production(self) -> bool:
        return (
            self.app_mode == AppMode.PRODUCTION
            and self.allow_production_dispatch
            and self.github_token_configured
            and not self.enable_paid_api
            and not self.enable_robotic_fallback
        )

    def get_github_token(self) -> str:
        """Server-side accessor only; callers must never log or display this value."""
        return self._github_token

    def get_azure_tts_key(self) -> str:
        """Server-side accessor only; callers must never log or display this value."""
        return self._azure_tts_key

    def get_supabase_key(self) -> str:
        """Server-side accessor only; callers must never log or display this value."""
        return self._supabase_anon_key

    def safe_summary(self) -> dict[str, Any]:
        """Return redacted diagnostic configuration safe for UI display."""
        return {
            "studio_version": "1.4.1",
            "app_mode": self.app_mode.value,
            "allow_production_dispatch": self.allow_production_dispatch,
            "enable_paid_api": False,
            "enable_robotic_fallback": False,
            "default_language": self.default_language,
            "github_repository": f"{self.github_owner}/{self.github_repo}",
            "github_target_branch": self.github_branch,
            "github_workflow_file": self.github_workflow_file,
            "github_token_configured": self.github_token_configured,
            "gemini_key_configured": self.gemini_key_configured,
            "azure_tts_configured": self.azure_tts_configured,
            "azure_tts_region": self.azure_tts_region if self.azure_tts_configured else "",
            "supabase_configured": self.supabase_configured,
            "operator_auth_configured": bool(self.operator_passphrase_sha256),
            "approved_voice": self.approved_voice,
            "approved_tts_model": self.approved_tts_model,
            "default_max_new_tts_requests": self.default_max_new_tts_requests,
            "sqlite_path": str(self.sqlite_path),
            "projects_root": str(self.projects_root),
        }


def load_app_config(
    env: Mapping[str, str] | None = None,
    secrets: Mapping[str, Any] | None = None,
) -> AppConfig:
    """Load AppConfig from environment variables and optional Streamlit secrets."""
    environ = env if env is not None else os.environ
    sec = secrets if secrets is not None else _read_streamlit_secrets()
    sec_dash = sec.get("dashboard", {}) if isinstance(sec.get("dashboard"), Mapping) else {}
    sec_gh = sec.get("github", {}) if isinstance(sec.get("github"), Mapping) else {}
    sec_sb = sec.get("supabase", {}) if isinstance(sec.get("supabase"), Mapping) else {}
    sec_az = sec.get("azure_tts", {}) if isinstance(sec.get("azure_tts"), Mapping) else {}

    raw_mode = (
        environ.get("BUSINESSSTORY_DASHBOARD_MODE")
        or sec_dash.get("app_mode")
        or AppMode.DEMO.value
    )
    mode = AppMode.PRODUCTION if str(raw_mode).strip().upper() == "PRODUCTION" else AppMode.DEMO

    allow_dispatch = _to_bool(
        environ.get("BUSINESSSTORY_ALLOW_PRODUCTION_DISPATCH", sec_dash.get("allow_production_dispatch", False)),
        default=False,
    )
    if mode == AppMode.DEMO:
        allow_dispatch = False

    github_token = str(
        environ.get("BUSINESSSTORY_GITHUB_TOKEN")
        or environ.get("GITHUB_TOKEN")
        or sec_gh.get("token")
        or ""
    ).strip()
    gemini_present = bool(
        str(environ.get("GEMINI_API_KEY") or environ.get("GOOGLE_API_KEY") or "").strip()
    )
    azure_key = str(
        environ.get("AZURE_SPEECH_KEY") or sec_az.get("speech_key") or ""
    ).strip()
    azure_region = str(
        environ.get("AZURE_SPEECH_REGION") or sec_az.get("region") or ""
    ).strip()
    supabase_url = str(
        environ.get("BUSINESSSTORY_SUPABASE_URL") or sec_sb.get("url") or ""
    ).strip()
    supabase_key = str(
        environ.get("BUSINESSSTORY_SUPABASE_KEY") or sec_sb.get("anon_key") or ""
    ).strip()
    operator_hash = str(
        environ.get("BUSINESSSTORY_OPERATOR_PASSPHRASE_SHA256")
        or sec_dash.get("operator_passphrase_sha256")
        or ""
    ).strip().lower()

    sqlite_raw = environ.get("BUSINESSSTORY_DASHBOARD_DB")
    sqlite_path = Path(sqlite_raw) if sqlite_raw else DEFAULT_SQLITE_PATH
    projects_raw = environ.get("BUSINESSSTORY_PROJECTS_ROOT")
    projects_root = Path(projects_raw) if projects_raw else (sqlite_path.parent / "projects")
    artifacts_raw = environ.get("BUSINESSSTORY_ARTIFACTS_ROOT")
    artifacts_root = Path(artifacts_raw) if artifacts_raw else (REPO_ROOT / "output")
    cache_raw = environ.get("BUSINESSSTORY_CACHE_ROOT")
    cache_root = Path(cache_raw) if cache_raw else (REPO_ROOT / "cache" / "v1_3")

    max_tts = max(
        1,
        min(
            FREE_TIER_DAILY_TTS_LIMIT,
            _to_int(
                environ.get(
                    "MAX_NEW_TTS_REQUESTS_PER_RUN",
                    sec_dash.get("default_max_new_tts_requests", DEFAULT_MAX_NEW_TTS_REQUESTS),
                ),
                DEFAULT_MAX_NEW_TTS_REQUESTS,
            ),
        ),
    )

    default_lang = str(
        environ.get("BUSINESSSTORY_DEFAULT_LANGUAGE") or sec_dash.get("default_language") or "Hinglish"
    ).strip()
    if default_lang not in SUPPORTED_LANGUAGES:
        default_lang = "Hinglish"

    return AppConfig(
        app_mode=mode,
        allow_production_dispatch=allow_dispatch,
        enable_paid_api=False,
        enable_robotic_fallback=False,
        default_theme=str(environ.get("BUSINESSSTORY_DEFAULT_THEME", "dark")).strip().lower()
        if str(environ.get("BUSINESSSTORY_DEFAULT_THEME", "dark")).strip().lower() in {"dark", "light"}
        else "dark",
        default_language=default_lang,
        repo_root=REPO_ROOT,
        sqlite_path=sqlite_path,
        projects_root=projects_root,
        artifacts_root=artifacts_root,
        cache_root=cache_root,
        github_owner=str(environ.get("BUSINESSSTORY_GITHUB_OWNER") or sec_gh.get("repo_owner") or "anilprobable").strip(),
        github_repo=str(environ.get("BUSINESSSTORY_GITHUB_REPO") or sec_gh.get("repo_name") or "businessstory").strip(),
        github_branch=str(environ.get("BUSINESSSTORY_GITHUB_BRANCH") or sec_gh.get("target_branch") or "dev").strip(),
        github_workflow_file=str(
            environ.get("BUSINESSSTORY_GITHUB_WORKFLOW") or sec_gh.get("workflow_file") or "full_documentary.yml"
        ).strip(),
        github_token_configured=bool(github_token),
        gemini_key_configured=gemini_present,
        azure_tts_configured=bool(azure_key and azure_region),
        azure_tts_region=azure_region,
        supabase_configured=bool(supabase_url and supabase_key),
        supabase_url=supabase_url,
        operator_passphrase_sha256=operator_hash,
        approved_voice=APPROVED_VOICE,
        approved_tts_model=APPROVED_TTS_MODEL,
        default_max_new_tts_requests=max_tts,
        _github_token=github_token,
        _azure_tts_key=azure_key,
        _supabase_anon_key=supabase_key,
    )
