"""Structured logging with automatic secret redaction for V1.4 dashboard."""
from __future__ import annotations

import logging
import re
from collections import deque
from datetime import datetime, timezone
from typing import Any

SECRET_PATTERNS = (
    re.compile(r"(ghp_[A-Za-z0-9]{20,})"),
    re.compile(r"(github_pat_[A-Za-z0-9_]{20,})"),
    re.compile(r"(AIza[0-9A-Za-z\-_]{20,})"),
    re.compile(r"(Bearer\s+[A-Za-z0-9\-._~+/]+=*)", re.IGNORECASE),
    re.compile(r"(token\s*[:=]\s*['\"]?)([^'\"\s,}]+)", re.IGNORECASE),
    re.compile(r"(api[_-]?key\s*[:=]\s*['\"]?)([^'\"\s,}]+)", re.IGNORECASE),
    re.compile(r"(password|passphrase|secret)\s*[:=]\s*['\"]?([^'\"\s,}]+)", re.IGNORECASE),
)


def scrub_secrets(text: str, known_secrets: tuple[str, ...] = ()) -> str:
    """Remove tokens, API keys, and credentials from any log or UI error message."""
    if not text:
        return ""
    cleaned = str(text)
    for secret in known_secrets:
        if secret and len(secret) >= 6:
            cleaned = cleaned.replace(secret, "[REDACTED]")
    for pat in SECRET_PATTERNS:
        if pat.groups >= 2:
            cleaned = pat.sub(r"\1[REDACTED]", cleaned)
        else:
            cleaned = pat.sub("[REDACTED]", cleaned)
    return cleaned


class DashboardLogger:
    """In-memory ring buffer + standard Python logger for troubleshooting expanders."""

    def __init__(self, max_entries: int = 200) -> None:
        self._entries: deque[dict[str, Any]] = deque(maxlen=max_entries)
        self._logger = logging.getLogger("businessstory.dashboard")
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
            self._logger.addHandler(handler)
            self._logger.setLevel(logging.INFO)

    def log(
        self,
        level: str,
        category: str,
        message: str,
        known_secrets: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        safe_msg = scrub_secrets(message, known_secrets=known_secrets)
        entry = {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "level": level.upper(),
            "category": category,
            "message": safe_msg,
        }
        self._entries.appendleft(entry)
        log_fn = getattr(self._logger, level.lower(), self._logger.info)
        log_fn("[%s] %s", category, safe_msg)
        return entry

    def info(self, category: str, message: str, known_secrets: tuple[str, ...] = ()) -> dict[str, Any]:
        return self.log("INFO", category, message, known_secrets)

    def warning(self, category: str, message: str, known_secrets: tuple[str, ...] = ()) -> dict[str, Any]:
        return self.log("WARNING", category, message, known_secrets)

    def error(self, category: str, message: str, known_secrets: tuple[str, ...] = ()) -> dict[str, Any]:
        return self.log("ERROR", category, message, known_secrets)

    def recent(self, limit: int = 50) -> list[dict[str, Any]]:
        return list(self._entries)[:limit]

    def clear(self) -> None:
        self._entries.clear()
