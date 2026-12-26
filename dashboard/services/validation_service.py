"""Strict input, form, universal prompt, and GitHub workflow parameter validation.

Protects against:
- Arbitrary shell command injection in workflow_dispatch parameters
- Path traversal in episode_pack paths
- Unsupported/robotic voices or unauthorized paid API escalation
- Invalid URLs or malformed screenplay edits
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit

from dashboard.config.settings import (
    APPROVED_VOICE,
    FREE_TIER_DAILY_TTS_LIMIT,
    PERMANENTLY_DISABLED_VOICES,
    SUPPORTED_ANIMATION_STYLES,
    SUPPORTED_DURATIONS,
    SUPPORTED_LANGUAGES,
    SUPPORTED_NARRATION_STYLES,
    SUPPORTED_RESEARCH_DEPTHS,
    SUPPORTED_RESOLUTIONS,
    SUPPORTED_VIDEO_FORMATS,
    VIDEO_CATEGORIES,
)
from engine.quota import ALLOWED_PRODUCTION_MODES

SHELL_DANGEROUS_PATTERN = re.compile(r"[;|`$<>\\\r\n]|&&|\$\(|\.\.")
SAFE_TOPIC_PATTERN = re.compile(r"^[A-Za-z0-9\s\-\.\&\'\(\)/,:?!]{2,120}$")
SAFE_EPISODE_PACK_PATTERN = re.compile(
    r"^(episodes/[A-Za-z0-9_\-]+\.json|dashboard/data/projects/[A-Za-z0-9_\-]+/episode_pack\.json)$"
)
SAFE_RUN_ID_PATTERN = re.compile(r"^[0-9]{1,20}$")

# Backward-compatible resolution strings from V1.4 + V1.4.1
ALL_ACCEPTED_RESOLUTIONS = set(SUPPORTED_RESOLUTIONS) | {"1080p Full HD (1920×1080)"}
ALL_ACCEPTED_DURATIONS = set(SUPPORTED_DURATIONS) | {"3–5 minutes", "5–10 minutes"}
ALLOWED_TTS_PROVIDERS = {"gemini_tts", "azure_neural_tts", "local_open_source", "user_uploaded"}


class ValidationError(ValueError):
    """Raised when user or workflow input fails security/business validation."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


def is_valid_https_url(url: str) -> bool:
    try:
        parsed = urlsplit(url.strip())
        return parsed.scheme == "https" and bool(parsed.hostname)
    except ValueError:
        return False


def validate_project_creation(payload: dict[str, Any]) -> list[str]:
    """Validate universal prompt-based or wizard documentary creation inputs."""
    errors: list[str] = []

    topic_prompt = str(payload.get("topic_prompt", "")).strip()
    company = str(payload.get("company", "")).strip()
    industry = str(payload.get("industry", "")).strip()
    country = str(payload.get("country", "")).strip()
    title = str(payload.get("title", "")).strip()

    if not topic_prompt and not company:
        errors.append("Please enter a company name, business idea, or custom documentary prompt.")

    if company:
        if len(company) < 2 or len(company) > 100:
            errors.append("Company or topic name must be between 2 and 100 characters.")
        elif SHELL_DANGEROUS_PATTERN.search(company) or not SAFE_TOPIC_PATTERN.match(company):
            errors.append("Company or topic name contains unsupported or unsafe characters.")

    if topic_prompt:
        if len(topic_prompt) < 4 or len(topic_prompt) > 2000:
            errors.append("Prompt must be between 4 and 2000 characters.")
        elif re.search(r"[;|`$<>]|\$\(|\.\.", topic_prompt):
            errors.append("Prompt contains disallowed shell control characters.")

    if industry and (len(industry) > 80 or SHELL_DANGEROUS_PATTERN.search(industry)):
        errors.append("Industry must be <= 80 characters without unsafe characters.")

    if country and (len(country) > 80 or SHELL_DANGEROUS_PATTERN.search(country)):
        errors.append("Country or region must be <= 80 characters without unsafe characters.")

    if title and (len(title) > 160 or SHELL_DANGEROUS_PATTERN.search(title)):
        errors.append("Documentary title must be <= 160 characters without unsafe characters.")

    category = str(payload.get("video_category", "Company history")).strip()
    if category and category != "Auto-detect" and category not in VIDEO_CATEGORIES:
        errors.append(f"Unsupported video category: {category}")

    duration = str(payload.get("duration_bucket", "10–15 minutes")).strip()
    if duration not in ALL_ACCEPTED_DURATIONS:
        errors.append(f"Unsupported duration option: {duration}")

    if duration == "Custom duration":
        try:
            custom_min = int(payload.get("custom_duration_minutes", 0))
        except (TypeError, ValueError):
            custom_min = 0
        if custom_min < 2 or custom_min > 20:
            errors.append("Custom duration must be between 2 and 20 minutes.")

    language = str(payload.get("language", "Hinglish")).strip()
    if language not in SUPPORTED_LANGUAGES:
        errors.append(f"Unsupported language option: {language}")

    research_depth = str(payload.get("research_depth", SUPPORTED_RESEARCH_DEPTHS[0])).strip()
    if research_depth not in SUPPORTED_RESEARCH_DEPTHS:
        errors.append(f"Unsupported research depth: {research_depth}")

    narration_style = str(payload.get("narration_style", SUPPORTED_NARRATION_STYLES[0])).strip()
    if narration_style not in SUPPORTED_NARRATION_STYLES:
        errors.append(f"Unsupported narration tone: {narration_style}")

    animation_style = str(payload.get("animation_style", SUPPORTED_ANIMATION_STYLES[0])).strip()
    if animation_style not in SUPPORTED_ANIMATION_STYLES:
        errors.append(f"Unsupported animation style: {animation_style}")

    video_format = str(payload.get("video_format", SUPPORTED_VIDEO_FORMATS[0])).strip()
    if video_format not in SUPPORTED_VIDEO_FORMATS:
        errors.append(f"Unsupported video format: {video_format}")

    resolution = str(payload.get("resolution", "1080p production")).strip()
    if resolution not in ALL_ACCEPTED_RESOLUTIONS:
        errors.append(f"Unsupported resolution: {resolution}. Supported: 720p preview, 1080p production.")

    if payload.get("zero_paid_api", True) is not True:
        errors.append("Zero-Paid-API Mode is mandatory in V1.4.1; automatic paid API upgrades cannot be enabled.")

    tts_provider = str(payload.get("tts_provider", "gemini_tts")).strip()
    if tts_provider not in ALLOWED_TTS_PROVIDERS:
        errors.append(f"Unsupported TTS provider: {tts_provider}")

    voice = str(payload.get("approved_voice", APPROVED_VOICE)).strip()
    if voice.lower() in PERMANENTLY_DISABLED_VOICES:
        errors.append(f"Voice '{voice}' is permanently disabled (robotic fallback prohibited).")
    if tts_provider == "gemini_tts" and voice not in {"Achird", "Charon", "Orus", "Fenrir", "Iapetus", "Alnilam"}:
        errors.append(f"Voice '{voice}' is not a valid Gemini TTS voice.")

    # Reference URLs check (optional)
    ref_urls = payload.get("reference_urls", [])
    if isinstance(ref_urls, list):
        for raw_u in ref_urls:
            u = str(raw_u).strip()
            if u and not is_valid_https_url(u):
                errors.append(f"Reference URL must be a valid HTTPS link: {u}")

    selected_chapters = payload.get("selected_chapters")
    if selected_chapters is not None:
        if not isinstance(selected_chapters, list) or len(selected_chapters) < 2:
            errors.append("Please select at least 2 story chapters (or let Story Director auto-structure).")

    return errors


def validate_workflow_dispatch_inputs(inputs: dict[str, Any]) -> dict[str, Any]:
    """Validate and sanitize GitHub Actions workflow_dispatch inputs strictly."""
    errors: list[str] = []

    business_topic = str(inputs.get("business_topic", "")).strip()
    if not business_topic or SHELL_DANGEROUS_PATTERN.search(business_topic) or not SAFE_TOPIC_PATTERN.match(business_topic):
        errors.append("Invalid business_topic for workflow dispatch.")

    episode_pack = str(inputs.get("episode_pack", "")).strip().replace("\\", "/")
    if not SAFE_EPISODE_PACK_PATTERN.match(episode_pack):
        errors.append(
            "episode_pack must match 'episodes/<name>.json' or 'dashboard/data/projects/<project_id>/episode_pack.json' with no path traversal."
        )

    production_mode = str(inputs.get("production_mode", "RESUME")).strip().upper()
    if production_mode not in ALLOWED_PRODUCTION_MODES:
        errors.append(f"production_mode must be one of {', '.join(ALLOWED_PRODUCTION_MODES)}.")

    previous_run_id = str(inputs.get("previous_run_id", "")).strip()
    if previous_run_id and not SAFE_RUN_ID_PATTERN.match(previous_run_id):
        errors.append("previous_run_id must be numeric or empty.")

    try:
        max_tts = int(inputs.get("max_new_tts_requests", 5))
    except (TypeError, ValueError):
        max_tts = -1
    if max_tts < 1 or max_tts > FREE_TIER_DAILY_TTS_LIMIT:
        errors.append(f"max_new_tts_requests must be between 1 and {FREE_TIER_DAILY_TTS_LIMIT}.")

    force_audio = bool(inputs.get("force_regenerate_audio", False))
    force_video = bool(inputs.get("force_regenerate_video", False))

    if inputs.get("enable_paid_api", False):
        errors.append("enable_paid_api cannot be enabled in V1.4.1.")
    if inputs.get("enable_robotic_fallback", False):
        errors.append("enable_robotic_fallback is permanently disabled.")

    if errors:
        raise ValidationError(errors)

    return {
        "business_topic": business_topic,
        "episode_pack": episode_pack,
        "production_mode": production_mode,
        "previous_run_id": previous_run_id,
        "max_new_tts_requests": str(max_tts),
        "force_regenerate_audio": force_audio,
        "force_regenerate_video": force_video,
    }


def validate_chapter_edit(
    title: str,
    narration_display: str,
    visual_description: str,
    target_seconds: int,
) -> list[str]:
    """Validate chapter screenplay edits (local only, never calls AI)."""
    errors: list[str] = []
    if not title or len(title.strip()) < 3:
        errors.append("Chapter title must be at least 3 characters.")
    if not narration_display or len(narration_display.strip()) < 20:
        errors.append("Narration text must be at least 20 characters.")
    if not visual_description or len(visual_description.strip()) < 10:
        errors.append("Visual description must be at least 10 characters.")
    if target_seconds < 15 or target_seconds > 300:
        errors.append("Estimated chapter duration must be between 15 and 300 seconds.")
    return errors
