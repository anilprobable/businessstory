"""Authentication, authorization, and secret-protection service for V1.4."""
from __future__ import annotations

import hashlib
import hmac

from dashboard.config.settings import AppConfig
from dashboard.models.schemas import UserSession


def hash_passphrase(passphrase: str) -> str:
    """Compute SHA-256 hex digest for server-side operator passphrase verification."""
    return hashlib.sha256(passphrase.encode("utf-8")).hexdigest()


class AuthService:
    """Role-based session manager enforcing DEMO vs PRODUCTION safeguards."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def default_session(self) -> UserSession:
        if self.config.is_demo_mode:
            return UserSession(
                username="Creator (Demo)",
                role="creator",
                authenticated=True,
                mode=self.config.app_mode.value,
                can_trigger_production=False,
                can_download_private_artifacts=True,
            )
        return UserSession(
            username="Guest",
            role="viewer",
            authenticated=False,
            mode=self.config.app_mode.value,
            can_trigger_production=False,
            can_download_private_artifacts=False,
        )

    def authenticate_operator(self, username: str, passphrase: str) -> tuple[bool, UserSession, str]:
        """Authenticate an operator for Production Mode actions using server-side SHA-256 hash."""
        clean_user = (username or "").strip() or "Studio Operator"
        if self.config.is_demo_mode:
            session = self.default_session()
            return (
                False,
                session,
                "Dashboard is in DEMO MODE. Real production actions stay disabled even after sign-in.",
            )

        expected_hash = self.config.operator_passphrase_sha256
        if not expected_hash:
            return (
                False,
                self.default_session(),
                "Operator authentication is not configured server-side (set operator_passphrase_sha256 in secrets).",
            )

        provided_hash = hash_passphrase(passphrase or "")
        if not hmac.compare_digest(provided_hash, expected_hash):
            return False, self.default_session(), "Invalid operator passphrase."

        session = UserSession(
            username=clean_user,
            role="operator",
            authenticated=True,
            mode=self.config.app_mode.value,
            can_trigger_production=self.config.can_dispatch_production,
            can_download_private_artifacts=True,
        )
        return True, session, f"Signed in as authorized operator ({clean_user})."

    def require_production_authorization(self, session: UserSession) -> tuple[bool, str]:
        """Verify whether the current session may trigger a real production workflow."""
        if self.config.is_demo_mode:
            return (
                False,
                "Blocked in DEMO MODE: real GitHub Actions production and Gemini TTS calls are disabled.",
            )
        if not self.config.allow_production_dispatch:
            return (
                False,
                "Production workflow dispatch is disabled in configuration (allow_production_dispatch=false).",
            )
        if not self.config.github_token_configured:
            return (
                False,
                "GitHub credentials are not configured server-side.",
            )
        if not session.authenticated or session.role != "operator" or not session.can_trigger_production:
            return (
                False,
                "Operator sign-in is required before starting or resuming live production.",
            )
        return True, "Authorized for live production workflow dispatch."

    def require_artifact_download_authorization(
        self,
        session: UserSession,
        is_private: bool,
    ) -> tuple[bool, str]:
        """Verify whether the current session may download a deliverable artifact."""
        if not is_private:
            return True, "Public/demo deliverable download allowed."
        if not session.authenticated or not session.can_download_private_artifacts:
            return False, "Sign in as an authorized user to download private production artifacts."
        return True, "Authorized to download private artifact."
