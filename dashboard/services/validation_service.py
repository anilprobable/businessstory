"""Strict input, form, and GitHub workflow parameter validation.

Protects against:
- Arbitrary shell command injection in workflow_dispatch parameters
- Path traversal in episode_pack paths
- Unsupported backend configurations (e.g. paid API escalation, robotic voices)
- Malformed screenplay edits or empty required fields
"""
from __future__ import annotations

import re
from typing import Any

from dashboard.config.settings import (
    APPROVED_TTS_MODEL,
    APPROVED_VOICE,
    FREE_TIER_DAILY_TTS_LIMIT,
    PERMANENTLY_DISABLED_VOICES,
    SUPPORTED_ANIMATION_STYLES,
    SUPPORTED_DURATIONS,
    SUPPORTED_LANGUAGES,
    SUPPORTED_NARRATION_STYLES,
    SUPPORTED_RESEARCH_DEPTHS,
    SUPPORTED_RESOLUTIONS,
)
from engine.quota import ALLOWED_PRODUCTION_MODES

SHELL_DANGEROUS_PATTERN = re.compile(r"[;|`$<>\\\r\n]|&&|\$\(|\.\.")
SAFE_TOPIC_PATTERN = re.compile(r"^[A-Za-z0-9\s\-\.\&\'\(\)/,]{2,80}$")
SAFE_EPISODE_PACK_PATTERN = re.compile(r"^episodes/[A-Za-z0-9_\-]+\.json$")
SAFE_RUN_ID_PATTERN = re.compile(r"^[0-9]{1,20}$")


class ValidationError(ValueError):
    """Raised when user or workflow input fails security/business validation."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


def validate_project_creation(payload: dict[str, Any]) -> list[str]:
    """Validate all 4-step Create Video Wizard inputs before creating a project."""
    errors: list[str] = []

    company = str(payload.get("company", "")).strip()
    industry = str(payload.get("industry", "")).strip()
    country = str(payload.get("country", "")).strip()
    title = str(payload.get("title", "")).strip()

    if len(company) < 2 or len(company) > 80:
        errors.append("Company or business name must be between 2 and 80 characters.")
    elif SHELL_DANGEROUS_PATTERN.search(company) or not SAFE_TOPIC_PATTERN.match(company):
        errors.append("Company name contains unsupported or unsafe characters.")

    if len(industry) < 2 or len(industry) > 60:
        errors.append("Please specify an industry (2–60 characters).")
    elif SHELL_DANGEROUS_PATTERN.search(industry):
        errors.append("Industry contains unsupported characters.")

    if len(country) < 2 or len(country) > 60:
        errors.append("Please specify a country (2–60 characters).")
    elif SHELL_DANGEROUS_PATTERN.search(country):
        errors.append("Country contains unsupported characters.")

    if title and (len(title) > 140 or SHELL_DANGEROUS_PATTERN.search(title)):
        errors.append("Documentary title must be <= 140 characters without shell control characters.")

    duration = str(payload.get("duration_bucket", "")).strip()
    if duration not in SUPPORTED_DURATIONS:
        errors.append(f"Unsupported duration option: {duration}")

    language = str(payload.get("language", "")).strip()
    if language not in SUPPORTED_LANGUAGES:
        errors.append(f"Unsupported language option: {language}")

    research_depth = str(payload.get("research_depth", "")).strip()
    if research_depth not in SUPPORTED_RESEARCH_DEPTHS:
        errors.append(f"Unsupported research depth: {research_depth}")

    narration_style = str(payload.get("narration_style", "")).strip()
    if narration_style not in SUPPORTED_NARRATION_STYLES:
        errors.append("Only the approved conversational Indian male narrator (Achird) is supported.")

    animation_style = str(payload.get("animation_style", "")).strip()
    if animation_style not in SUPPORTED_ANIMATION_STYLES:
        errors.append("Only Cinematic 2D Storytelling with story-specific cast is supported.")

    resolution = str(payload.get("resolution", "")).strip()
    if resolution not in SUPPORTED_RESOLUTIONS:
        errors.append("Only 1080p Full HD resolution is enabled on the current production backend.")

    if payload.get("zero_paid_api") is not True:
        errors.append("Zero-paid-API mode is mandatory in V1.4; paid API escalation cannot be enabled.")

    voice = str(payload.get("approved_voice", APPROVED_VOICE)).strip()
    if voice.lower() in PERMANENTLY_DISABLED_VOICES or voice != APPROVED_VOICE:
        errors.append(f"Voice '{voice}' is not approved. Only '{APPROVED_VOICE}' is permitted.")

    model = str(payload.get("approved_tts_model", APPROVED_TTS_MODEL)).strip()
    if model != APPROVED_TTS_MODEL:
        errors.append(f"TTS model '{model}' is not enabled; expected '{APPROVED_TTS_MODEL}'.")

    selected_chapters = payload.get("selected_chapters", [])
    if not isinstance(selected_chapters, list) or len(selected_chapters) < 4:
        errors.append("Please select at least 4 story chapters to form a complete documentary arc.")

    return errors


def validate_workflow_dispatch_inputs(inputs: dict[str, Any]) -> dict[str, Any]:
    """Validate and sanitize GitHub Actions workflow_dispatch inputs strictly."""
    errors: list[str] = []

    business_topic = str(inputs.get("business_topic", "")).strip()
    if not business_topic or SHELL_DANGEROUS_PATTERN.search(business_topic) or not SAFE_TOPIC_PATTERN.match(business_topic):
        errors.append("Invalid business_topic for workflow dispatch.")

    episode_pack = str(inputs.get("episode_pack", "")).strip()
    if not SAFE_EPISODE_PACK_PATTERN.match(episode_pack):
        errors.append("episode_pack must match 'episodes/<name>.json' with no path traversal.")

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
        errors.append("enable_paid_api cannot be enabled in V1.4.")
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
    if target_seconds < 20 or target_seconds > 240:
        errors.append("Estimated chapter duration must be between 20 and 240 seconds.")
    return errors
