"""GitHub REST API control-plane client for BusinessStory V1.3.1 workflows.

Strictly disabled in DEMO MODE and requires explicit operator authorization + validated
workflow inputs in PRODUCTION MODE. Never logs or returns tokens.
"""
from __future__ import annotations

from typing import Any

import requests

from dashboard.config.settings import AppConfig
from dashboard.services.logging_service import DashboardLogger, scrub_secrets
from dashboard.services.validation_service import validate_workflow_dispatch_inputs


class GitHubControlPlaneError(RuntimeError):
    """Raised when a GitHub control-plane operation is blocked or fails."""


class GitHubWorkflowService:
    """Least-privilege GitHub Actions REST client (workflow_dispatch, runs, artifacts)."""

    API_BASE = "https://api.github.com"

    def __init__(self, config: AppConfig, logger: DashboardLogger) -> None:
        self.config = config
        self.logger = logger

    def _headers(self) -> dict[str, str]:
        token = self.config.get_github_token()
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    def _known_secrets(self) -> tuple[str, ...]:
        tok = self.config.get_github_token()
        return (tok,) if tok else ()

    def _repo_path(self) -> str:
        return f"{self.config.github_owner}/{self.config.github_repo}"

    def list_workflow_runs(self, per_page: int = 10) -> list[dict[str, Any]]:
        """Inspect recent runs of full_documentary.yml (returns [] in DEMO mode)."""
        if self.config.is_demo_mode:
            return []
        url = (
            f"{self.API_BASE}/repos/{self._repo_path()}/actions/workflows/"
            f"{self.config.github_workflow_file}/runs?per_page={max(1, min(30, per_page))}"
        )
        try:
            resp = requests.get(url, headers=self._headers(), timeout=15)
            resp.raise_for_status()
            runs = resp.json().get("workflow_runs", [])
            return [
                {
                    "id": str(r.get("id", "")),
                    "status": r.get("status", ""),
                    "conclusion": r.get("conclusion", ""),
                    "created_at": r.get("created_at", ""),
                    "updated_at": r.get("updated_at", ""),
                    "html_url": r.get("html_url", ""),
                    "head_branch": r.get("head_branch", ""),
                }
                for r in runs
            ]
        except requests.RequestException as exc:
            msg = scrub_secrets(f"GitHub run lookup failed: {exc}", self._known_secrets())
            self.logger.warning("github", msg, self._known_secrets())
            return []

    def has_active_remote_run(self) -> tuple[bool, str | None]:
        """Check whether full_documentary.yml already has a queued or in-progress run."""
        if self.config.is_demo_mode:
            return False, None
        for run in self.list_workflow_runs(per_page=8):
            if run.get("status") in {"queued", "in_progress", "waiting", "requested"}:
                return True, run.get("id")
        return False, None

    def dispatch_documentary_workflow(
        self,
        raw_inputs: dict[str, Any],
        confirmed_by_user: bool,
    ) -> dict[str, Any]:
        """Trigger V1.3.1 full_documentary.yml via GitHub REST workflow_dispatch.

        Enforces:
        1. PRODUCTION mode + allow_production_dispatch + server-side token.
        2. Explicit user confirmation flag.
        3. Strict parameter sanitization via `validate_workflow_dispatch_inputs`.
        4. No overlapping active remote run.
        """
        if self.config.is_demo_mode or not self.config.can_dispatch_production:
            raise GitHubControlPlaneError(
                "Live GitHub Actions dispatch is disabled. Switch to authorized PRODUCTION mode first."
            )
        if not confirmed_by_user:
            raise GitHubControlPlaneError("Explicit user confirmation is required before triggering production.")

        sanitized = validate_workflow_dispatch_inputs(raw_inputs)

        active, active_run_id = self.has_active_remote_run()
        if active:
            raise GitHubControlPlaneError(
                f"Another documentary production run (#{active_run_id}) is already active on GitHub Actions. "
                "Duplicate or overlapping production requests are blocked."
            )

        url = (
            f"{self.API_BASE}/repos/{self._repo_path()}/actions/workflows/"
            f"{self.config.github_workflow_file}/dispatches"
        )
        body = {
            "ref": self.config.github_branch,
            "inputs": {
                "business_topic": sanitized["business_topic"],
                "episode_pack": sanitized["episode_pack"],
                "production_mode": sanitized["production_mode"],
                "previous_run_id": sanitized["previous_run_id"],
                "max_new_tts_requests": sanitized["max_new_tts_requests"],
                "force_regenerate_audio": sanitized["force_regenerate_audio"],
                "force_regenerate_video": sanitized["force_regenerate_video"],
            },
        }
        try:
            resp = requests.post(url, headers=self._headers(), json=body, timeout=15)
            if resp.status_code not in (200, 201, 204):
                safe_err = scrub_secrets(
                    f"GitHub workflow_dispatch failed with HTTP {resp.status_code}.",
                    self._known_secrets(),
                )
                self.logger.error("github", safe_err, self._known_secrets())
                raise GitHubControlPlaneError(safe_err)
        except requests.RequestException as exc:
            safe_err = scrub_secrets(f"GitHub workflow_dispatch request failed: {exc}", self._known_secrets())
            self.logger.error("github", safe_err, self._known_secrets())
            raise GitHubControlPlaneError(safe_err) from exc

        self.logger.info(
            "github",
            f"Dispatched {self.config.github_workflow_file} on {self.config.github_branch} "
            f"for topic='{sanitized['business_topic']}' mode={sanitized['production_mode']}.",
        )
        return {
            "dispatched": True,
            "workflow": self.config.github_workflow_file,
            "branch": self.config.github_branch,
            "inputs": sanitized,
        }

    def list_run_artifacts(self, run_id: str) -> list[dict[str, Any]]:
        """List downloadable GitHub Actions artifacts for a workflow run (no-op in DEMO mode)."""
        if self.config.is_demo_mode or not run_id or not run_id.isdigit():
            return []
        url = f"{self.API_BASE}/repos/{self._repo_path()}/actions/runs/{run_id}/artifacts"
        try:
            resp = requests.get(url, headers=self._headers(), timeout=15)
            resp.raise_for_status()
            return [
                {
                    "id": a.get("id"),
                    "name": a.get("name"),
                    "size_in_bytes": a.get("size_in_bytes", 0),
                    "expired": bool(a.get("expired", False)),
                    "archive_download_url": a.get("archive_download_url", ""),
                    "created_at": a.get("created_at", ""),
                }
                for a in resp.json().get("artifacts", [])
            ]
        except requests.RequestException as exc:
            self.logger.warning("github", scrub_secrets(f"Artifact list error: {exc}", self._known_secrets()))
            return []
