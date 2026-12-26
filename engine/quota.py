"""V1.3.1 Quota Management, HTTP 429 Classification, and Retry Window Scheduling.

Protects free-tier Gemini TTS quotas (e.g. 10 requests/day):
- Enforces configurable per-run budget (`MAX_NEW_TTS_REQUESTS_PER_RUN=5`).
- Distinguishes temporary per-minute rate limits from daily quota exhaustion.
- Immediately halts further TTS calls on daily quota exhaustion (never loops/retries).
- Calculates earliest retry timestamp in both UTC and IST (UTC+05:30).
- Permanently forbids unauthorized paid API escalation and robotic fallbacks.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

IST = timezone(timedelta(hours=5, minutes=30), name="IST")

ALLOWED_PRODUCTION_MODES = ("FULL", "RESUME", "AUDIO_ONLY", "RENDER_ONLY", "QC_ONLY")

DEFAULT_PREFERRED_MIN_DURATION = 600.0
DEFAULT_PREFERRED_MAX_DURATION = 900.0
DEFAULT_ACCEPTABLE_MIN_DURATION = 540.0
DEFAULT_ACCEPTABLE_MAX_DURATION = 960.0

DAILY_QUOTA_PATTERNS = (
    r"per\s*day",
    r"perday",
    r"requestsperday",
    r"daily",
    r"rpd",
    r"limit:\s*10\b",
    r"free_tier_requests",
    r"quota\s+exceeded\s+for\s+metric.*day",
)

TEMP_RATE_LIMIT_PATTERNS = (
    r"per\s*minute",
    r"perminute",
    r"requestsperminute",
    r"\brpm\b",
    r"retry\s+in\s+\d+\s*s",
    r"rate\s+limit",
    r"too\s+many\s+requests",
)


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw.strip())
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw.strip())
    except ValueError:
        return default


@dataclass
class ProductionConfig:
    """Explicit V1.3.1+ quota-safe and duration-configurable production configuration."""

    mode: str = "RESUME"
    max_new_tts_requests_per_run: int = 5
    enable_paid_api: bool = False
    enable_robotic_fallback: bool = False
    resume_enabled: bool = True
    force_regenerate_audio: bool = False
    force_regenerate_video: bool = False
    preferred_min_duration_seconds: float = DEFAULT_PREFERRED_MIN_DURATION
    preferred_max_duration_seconds: float = DEFAULT_PREFERRED_MAX_DURATION
    acceptable_min_duration_seconds: float = DEFAULT_ACCEPTABLE_MIN_DURATION
    acceptable_max_duration_seconds: float = DEFAULT_ACCEPTABLE_MAX_DURATION

    def __post_init__(self) -> None:
        self.mode = self.mode.strip().upper()
        if self.mode not in ALLOWED_PRODUCTION_MODES:
            raise ValueError(
                f"Invalid production mode '{self.mode}'. Expected one of {', '.join(ALLOWED_PRODUCTION_MODES)}"
            )
        if self.max_new_tts_requests_per_run < 0:
            raise ValueError("max_new_tts_requests_per_run cannot be negative")
        if self.enable_paid_api:
            raise ValueError(
                "ENABLE_PAID_API=true is not authorized in zero-paid-API mode."
            )
        if self.enable_robotic_fallback:
            raise ValueError(
                "ENABLE_ROBOTIC_FALLBACK=true is permanently prohibited; only approved Achird voice is allowed."
            )
        if not (
            0
            < self.acceptable_min_duration_seconds
            <= self.preferred_min_duration_seconds
            < self.preferred_max_duration_seconds
            <= self.acceptable_max_duration_seconds
        ):
            raise ValueError(
                "Invalid duration thresholds: require 0 < acceptable_min <= preferred_min < preferred_max <= acceptable_max"
            )

    @classmethod
    def from_env(cls, **overrides: Any) -> "ProductionConfig":
        cfg = {
            "mode": os.environ.get("PRODUCTION_MODE", "RESUME"),
            "max_new_tts_requests_per_run": _env_int("MAX_NEW_TTS_REQUESTS_PER_RUN", 5),
            "enable_paid_api": _env_bool("ENABLE_PAID_API", False),
            "enable_robotic_fallback": _env_bool("ENABLE_ROBOTIC_FALLBACK", False),
            "resume_enabled": _env_bool("RESUME_ENABLED", True),
            "force_regenerate_audio": _env_bool("FORCE_REGENERATE_AUDIO", False),
            "force_regenerate_video": _env_bool("FORCE_REGENERATE_VIDEO", False),
            "preferred_min_duration_seconds": _env_float(
                "PREFERRED_MIN_DURATION_SECONDS", DEFAULT_PREFERRED_MIN_DURATION
            ),
            "preferred_max_duration_seconds": _env_float(
                "PREFERRED_MAX_DURATION_SECONDS", DEFAULT_PREFERRED_MAX_DURATION
            ),
            "acceptable_min_duration_seconds": _env_float(
                "ACCEPTABLE_MIN_DURATION_SECONDS", DEFAULT_ACCEPTABLE_MIN_DURATION
            ),
            "acceptable_max_duration_seconds": _env_float(
                "ACCEPTABLE_MAX_DURATION_SECONDS", DEFAULT_ACCEPTABLE_MAX_DURATION
            ),
        }
        for k, v in overrides.items():
            if v is not None:
                cfg[k] = v
        return cls(**cfg)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "MAX_NEW_TTS_REQUESTS_PER_RUN": self.max_new_tts_requests_per_run,
            "ENABLE_PAID_API": self.enable_paid_api,
            "ENABLE_ROBOTIC_FALLBACK": self.enable_robotic_fallback,
            "RESUME_ENABLED": self.resume_enabled,
            "FORCE_REGENERATE_AUDIO": self.force_regenerate_audio,
            "FORCE_REGENERATE_VIDEO": self.force_regenerate_video,
            "PREFERRED_MIN_DURATION_SECONDS": self.preferred_min_duration_seconds,
            "PREFERRED_MAX_DURATION_SECONDS": self.preferred_max_duration_seconds,
            "ACCEPTABLE_MIN_DURATION_SECONDS": self.acceptable_min_duration_seconds,
            "ACCEPTABLE_MAX_DURATION_SECONDS": self.acceptable_max_duration_seconds,
        }


def classify_tts_error(error_message: str) -> str:
    """Distinguish daily quota exhaustion from temporary rate limits and other errors.

    Returns one of:
    - 'daily_quota_exhausted'
    - 'temporary_rate_limit'
    - 'transient_server_error'
    - 'fatal_error'
    """
    text = error_message.lower()
    is_429 = "http 429" in text or "resource_exhausted" in text or "quota" in text

    if is_429:
        for pat in DAILY_QUOTA_PATTERNS:
            if re.search(pat, text):
                return "daily_quota_exhausted"
        for pat in TEMP_RATE_LIMIT_PATTERNS:
            if re.search(pat, text):
                return "temporary_rate_limit"
        # Conservative default for unspecified Gemini HTTP 429 RESOURCE_EXHAUSTED on 10 RPD free tier:
        # allow at most 1 short check if caller treats unknown 429 as temporary once, then stop as daily!
        if "resource_exhausted" in text:
            return "daily_quota_exhausted"
        return "temporary_rate_limit"

    if any(tok in text for tok in ("http 503", "http 502", "http 504", "network request failed", "timed out")):
        return "transient_server_error"
    return "fatal_error"


def compute_earliest_retry_times(
    now_utc: datetime | None = None,
    reason: str = "daily_quota_exhausted",
) -> dict[str, str]:
    """Compute earliest safe retry timestamp in UTC and IST (UTC+05:30).

    Google AI Studio free-tier daily quotas reset at midnight Pacific Time
    (08:00 UTC standard / 07:00 UTC DST). Adding a 15-minute buffer yields
    08:15 UTC (13:45 IST) as a safe daily reset target.
    """
    now = now_utc or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)

    if reason == "temporary_rate_limit":
        retry_utc = now + timedelta(minutes=2)
    else:
        candidate = now.replace(hour=8, minute=15, second=0, microsecond=0)
        if candidate <= now:
            candidate += timedelta(days=1)
        retry_utc = candidate

    retry_ist = retry_utc.astimezone(IST)
    return {
        "earliest_retry_utc": retry_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "earliest_retry_ist": retry_ist.strftime("%Y-%m-%d %H:%M:%S IST (UTC+05:30)"),
    }


@dataclass
class QuotaBudget:
    """Tracks per-run Gemini TTS budget, cache reuse, and quota-pause telemetry."""

    max_new_requests: int
    new_requests_made: int = 0
    cache_hits: int = 0
    paused_due_to_quota: bool = False
    paused_due_to_budget: bool = False
    pause_reason: str | None = None
    last_api_error: str | None = None
    earliest_retry_utc: str | None = None
    earliest_retry_ist: str | None = None
    events: list[dict[str, Any]] = field(default_factory=list)

    def can_make_new_request(self) -> bool:
        if self.paused_due_to_quota:
            return False
        if self.new_requests_made >= self.max_new_requests:
            self.paused_due_to_budget = True
            if not self.pause_reason:
                self.pause_reason = (
                    f"Per-run TTS request budget reached ({self.new_requests_made}/{self.max_new_requests}). "
                    "Completed chapters saved for automatic resume."
                )
            retry = compute_earliest_retry_times(reason="daily_quota_exhausted")
            self.earliest_retry_utc = self.earliest_retry_utc or retry["earliest_retry_utc"]
            self.earliest_retry_ist = self.earliest_retry_ist or retry["earliest_retry_ist"]
            return False
        return True

    def record_cache_hit(self, chapter_id: str) -> None:
        self.cache_hits += 1
        self.events.append({"chapter_id": chapter_id, "outcome": "cache_hit", "api_call": False})

    def record_new_request_success(self, chapter_id: str) -> None:
        self.new_requests_made += 1
        self.events.append({"chapter_id": chapter_id, "outcome": "synthesized", "api_call": True})

    def record_daily_quota_exhausted(self, chapter_id: str, error_text: str) -> None:
        self.paused_due_to_quota = True
        self.last_api_error = error_text
        self.pause_reason = f"Daily Gemini TTS quota exhausted at chapter '{chapter_id}' (HTTP 429 RESOURCE_EXHAUSTED)."
        retry = compute_earliest_retry_times(reason="daily_quota_exhausted")
        self.earliest_retry_utc = retry["earliest_retry_utc"]
        self.earliest_retry_ist = retry["earliest_retry_ist"]
        self.events.append(
            {
                "chapter_id": chapter_id,
                "outcome": "daily_quota_exhausted",
                "api_call": True,
                "error": error_text,
            }
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_new_requests_per_run": self.max_new_requests,
            "new_requests_made": self.new_requests_made,
            "voice_cache_hits": self.cache_hits,
            "paused_due_to_quota": self.paused_due_to_quota,
            "paused_due_to_budget": self.paused_due_to_budget,
            "pause_reason": self.pause_reason,
            "last_api_error": self.last_api_error,
            "earliest_retry_utc": self.earliest_retry_utc,
            "earliest_retry_ist": self.earliest_retry_ist,
            "events": self.events,
        }
