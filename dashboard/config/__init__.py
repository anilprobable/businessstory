"""Dashboard configuration package."""

from dashboard.config.settings import (
    AppConfig,
    AppMode,
    load_app_config,
)

__all__ = ["AppConfig", "AppMode", "load_app_config"]
