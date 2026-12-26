"""Optional Supabase cloud sync adapter for future persistent multi-user storage.

Operates on a zero-subscription-cost optional basis: when Supabase credentials are not
configured, the dashboard operates cleanly on local SQLite with no network calls.
Never stores large video/audio binaries in database rows.
"""
from __future__ import annotations

from typing import Any

import requests

from dashboard.config.settings import AppConfig
from dashboard.models.schemas import DocumentaryProject


class OptionalSupabaseSyncAdapter:
    """Thin REST adapter for Supabase PostgREST (disabled unless explicitly configured)."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    @property
    def enabled(self) -> bool:
        return self.config.supabase_configured and not self.config.is_demo_mode

    def status(self) -> dict[str, Any]:
        if not self.config.supabase_configured:
            return {
                "enabled": False,
                "provider": "SQLite (Local)",
                "message": "Optional Supabase cloud storage is not configured. Using local SQLite database.",
            }
        if self.config.is_demo_mode:
            return {
                "enabled": False,
                "provider": "SQLite (Local — DEMO MODE)",
                "message": "Supabase credentials detected, but cloud writes are paused in DEMO mode.",
            }
        return {
            "enabled": True,
            "provider": "Supabase Cloud + Local SQLite Cache",
            "message": "Supabase REST sync configured for project metadata.",
        }

    def sync_project_metadata(self, project: DocumentaryProject) -> tuple[bool, str]:
        """Sync lightweight JSON metadata row to Supabase (never uploads MP4/WAV binaries)."""
        if not self.enabled:
            return False, "Supabase sync is disabled."
        endpoint = f"{self.config.supabase_url.rstrip('/')}/rest/v1/businessstory_projects"
        key = self.config.get_supabase_key()
        headers = {
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates",
        }
        payload = {
            "project_id": project.project_id,
            "company": project.company,
            "title": project.title,
            "status": project.status,
            "owner_id": project.owner_id,
            "updated_at": project.updated_at,
            "metadata": {
                "industry": project.industry,
                "country": project.country,
                "language": project.language,
                "duration_bucket": project.duration_bucket,
                "chapter_count": len(project.chapters),
                "screenplay_approved": project.screenplay_approved,
                "narration_approved": project.narration_approved,
            },
        }
        try:
            resp = requests.post(endpoint, json=payload, headers=headers, timeout=10)
            if resp.status_code in (200, 201, 204):
                return True, "Synced metadata to Supabase."
            return False, f"Supabase sync returned HTTP {resp.status_code}."
        except requests.RequestException:
            return False, "Unable to reach Supabase endpoint."
