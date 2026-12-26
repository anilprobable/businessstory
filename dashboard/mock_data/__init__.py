"""Seed and demonstration data backed by real V1.3.1 Nokia episode specifications."""

from dashboard.mock_data.nokia_seed import (
    EXAMPLE_BUSINESS_TOPICS,
    build_seed_jobs,
    build_seed_projects,
    load_real_nokia_pack,
)

__all__ = [
    "EXAMPLE_BUSINESS_TOPICS",
    "build_seed_jobs",
    "build_seed_projects",
    "load_real_nokia_pack",
]
