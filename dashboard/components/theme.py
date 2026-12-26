"""Dark & Light studio theme tokens and reusable styled components."""
from __future__ import annotations

import html
import streamlit as st

STATUS_META: dict[str, tuple[str, str, str]] = {
    "DRAFT": ("Draft", "#64748b", "rgba(100,116,139,0.16)"),
    "QUEUED": ("Queued", "#3b82f6", "rgba(59,130,246,0.16)"),
    "RESEARCHING": ("Researching", "#06b6d4", "rgba(6,182,212,0.16)"),
    "SCRIPT_READY": ("Script Ready", "#8b5cf6", "rgba(139,92,246,0.16)"),
    "GENERATING_AUDIO": ("Generating Audio", "#6366f1", "rgba(99,102,241,0.16)"),
    "RENDERING": ("Rendering Video", "#0ea5e9", "rgba(14,165,233,0.16)"),
    "PAUSED_QUOTA": ("Paused — Daily Quota", "#f59e0b", "rgba(245,158,11,0.18)"),
    "PAUSED_BUDGET": ("Paused — Run Budget", "#f97316", "rgba(249,115,22,0.18)"),
    "PAUSED_USER": ("Paused by Creator", "#eab308", "rgba(234,179,8,0.18)"),
    "CANCELLED": ("Cancelled", "#64748b", "rgba(100,116,139,0.20)"),
    "FAILED": ("Attention Needed", "#ef4444", "rgba(239,68,68,0.18)"),
    "READY_FOR_MANUAL_REVIEW": ("Ready for Review", "#10b981", "rgba(16,185,129,0.18)"),
    "COMPLETED": ("Completed", "#059669", "rgba(5,150,105,0.20)"),
}


def apply_studio_theme(theme: str = "dark") -> None:
    """Inject cohesive Dark or Light theme CSS with strict WCAG contrast for every widget."""
    is_dark = theme != "light"
    if is_dark:
        bg = "#0b1120"
        surface = "#111827"
        surface_alt = "#1e293b"
        border = "#273449"
        text = "#f1f5f9"
        muted = "#94a3b8"
        accent = "#f59e0b"
        accent_soft = "rgba(245, 158, 11, 0.14)"
        sidebar_bg = "#0f172a"
        input_bg = "#162033"
        btn_bg = "#1e293b"
        btn_hover = "#29384f"
        code_bg = "#1e293b"
        code_fg = "#fbbf24"
        alert_bg = "#17253d"
        alert_border = "#334e75"
    else:
        bg = "#f8fafc"
        surface = "#ffffff"
        surface_alt = "#f1f5f9"
        border = "#cbd5e1"
        text = "#0f172a"
        muted = "#475569"
        accent = "#d97706"
        accent_soft = "rgba(217, 119, 6, 0.10)"
        sidebar_bg = "#ffffff"
        input_bg = "#ffffff"
        btn_bg = "#ffffff"
        btn_hover = "#f1f5f9"
        code_bg = "#eef2ff"
        code_fg = "#1e3a8a"
        alert_bg = "#eff6ff"
        alert_border = "#93c5fd"

    st.markdown(
        f"""
        <style>
        :root {{
            --bs-bg: {bg};
            --bs-surface: {surface};
            --bs-surface-alt: {surface_alt};
            --bs-border: {border};
            --bs-text: {text};
            --bs-muted: {muted};
            --bs-accent: {accent};
            --bs-accent-soft: {accent_soft};
        }}
        .stApp, [data-testid="stHeader"] {{
            background-color: var(--bs-bg) !important;
            color: var(--bs-text) !important;
            font-family: 'Inter', 'Segoe UI', 'Noto Sans Devanagari', system-ui, sans-serif;
        }}
        section[data-testid="stSidebar"] {{
            background-color: {sidebar_bg} !important;
            border-right: 1px solid var(--bs-border);
        }}
        section[data-testid="stSidebar"] * {{
            color: var(--bs-text);
        }}
        .block-container {{
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1360px;
        }}
        h1, h2, h3, h4, p, li, label, span {{
            color: var(--bs-text);
        }}
        .stCaption, [data-testid="stCaptionContainer"] p {{
            color: var(--bs-muted) !important;
        }}
        code {{
            background-color: {code_bg} !important;
            color: {code_fg} !important;
            border: 1px solid var(--bs-border);
            border-radius: 5px;
            padding: 0.1rem 0.35rem !important;
        }}
        /* Buttons */
        .stButton > button[kind="secondary"],
        .stDownloadButton > button {{
            background-color: {btn_bg} !important;
            color: var(--bs-text) !important;
            border: 1px solid var(--bs-border) !important;
        }}
        .stButton > button[kind="secondary"]:hover,
        .stDownloadButton > button:hover {{
            background-color: {btn_hover} !important;
            border-color: var(--bs-accent) !important;
        }}
        .stButton > button[kind="primary"] {{
            background-color: #d97706 !important;
            color: #ffffff !important;
            border: 1px solid #f59e0b !important;
        }}
        .stButton > button[kind="primary"] * {{
            color: #ffffff !important;
        }}
        .stButton > button:disabled {{
            opacity: 0.55 !important;
        }}
        /* Inputs, Textareas, Selectboxes */
        [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        [data-testid="stMultiSelect"] [data-baseweb="select"] > div,
        [data-testid="stTextInput"] [data-baseweb="input"],
        [data-testid="stTextInput"] [data-baseweb="base-input"],
        [data-testid="stNumberInput"] [data-baseweb="input"],
        [data-testid="stNumberInput"] [data-baseweb="base-input"],
        [data-testid="stTextArea"] [data-baseweb="textarea"],
        [data-testid="stTextArea"] [data-baseweb="base-input"],
        section[data-testid="stSidebar"] [data-baseweb="select"] > div {{
            background-color: {input_bg} !important;
            border-color: var(--bs-border) !important;
            color: var(--bs-text) !important;
        }}
        [data-testid="stSelectbox"] [data-baseweb="select"] *,
        [data-testid="stMultiSelect"] [data-baseweb="select"] *,
        section[data-testid="stSidebar"] [data-baseweb="select"] *,
        input, textarea {{
            background-color: {input_bg} !important;
            color: var(--bs-text) !important;
            -webkit-text-fill-color: var(--bs-text) !important;
            caret-color: var(--bs-text) !important;
        }}
        [data-baseweb="popover"] ul,
        [data-baseweb="popover"] li {{
            background-color: {surface} !important;
            color: var(--bs-text) !important;
        }}
        /* Alerts (st.info, st.warning, st.success, st.error) */
        [data-testid="stAlert"],
        [data-testid="stAlert"] > div,
        div[role="alert"] {{
            background-color: {alert_bg} !important;
            border: 1px solid {alert_border} !important;
            border-radius: 10px !important;
        }}
        [data-testid="stAlert"] *,
        div[role="alert"] * {{
            color: var(--bs-text) !important;
        }}
        /* Containers & Expanders */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            border-color: var(--bs-border) !important;
            background-color: {surface} !important;
            border-radius: 14px !important;
        }}
        [data-testid="stExpander"] {{
            background-color: {surface} !important;
            border: 1px solid var(--bs-border) !important;
            border-radius: 10px !important;
        }}
        .bs-card {{
            background: var(--bs-surface);
            border: 1px solid var(--bs-border);
            border-radius: 14px;
            padding: 1.1rem 1.25rem;
            margin-bottom: 0.9rem;
        }}
        .bs-metric-card {{
            background: var(--bs-surface);
            border: 1px solid var(--bs-border);
            border-radius: 14px;
            padding: 1rem 1.15rem;
            min-height: 108px;
        }}
        .bs-metric-label {{
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--bs-muted);
            margin-bottom: 0.35rem;
        }}
        .bs-metric-value {{
            font-size: 1.7rem;
            font-weight: 700;
            color: var(--bs-text);
            line-height: 1.15;
        }}
        .bs-metric-sub {{
            font-size: 0.8rem;
            color: var(--bs-muted);
            margin-top: 0.3rem;
        }}
        .bs-badge {{
            display: inline-block;
            padding: 0.22rem 0.65rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            letter-spacing: 0.02em;
            white-space: nowrap;
        }}
        .bs-banner {{
            background: var(--bs-accent-soft);
            border: 1px solid var(--bs-accent);
            border-radius: 12px;
            padding: 0.75rem 1rem;
            margin-bottom: 1rem;
            font-size: 0.9rem;
        }}
        .bs-stage-pill {{
            background: var(--bs-surface-alt);
            border: 1px solid var(--bs-border);
            border-radius: 10px;
            padding: 0.65rem 0.8rem;
            margin-bottom: 0.5rem;
        }}
        .bs-script-box {{
            background: var(--bs-surface-alt);
            border-left: 3px solid var(--bs-accent);
            border-radius: 8px;
            padding: 0.85rem 1rem;
            font-size: 0.96rem;
            line-height: 1.65;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_badge(status: str, custom_label: str | None = None) -> str:
    label, fg, bg = STATUS_META.get(status, (status, "#64748b", "rgba(100,116,139,0.16)"))
    text = html.escape(custom_label or label)
    return (
        f'<span class="bs-badge" style="color:{fg}; background:{bg}; border:1px solid {fg}44;">'
        f"{text}</span>"
    )


def render_metric_card(label: str, value: str, subtext: str = "") -> None:
    st.markdown(
        f"""
        <div class="bs-metric-card">
            <div class="bs-metric-label">{html.escape(label)}</div>
            <div class="bs-metric-value">{html.escape(value)}</div>
            <div class="bs-metric-sub">{html.escape(subtext)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
