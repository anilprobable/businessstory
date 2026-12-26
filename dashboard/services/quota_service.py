"""Quota, cost estimation, retry scheduling, and future batching readiness service.

Reuses V1.3.1 `engine.quota` retry-window and 429-classification logic without modifying
the production narration engine. Clearly separates confirmed usage from estimates.
"""
from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from dashboard.config.settings import (
    APPROVED_TTS_MODEL,
    APPROVED_VOICE,
    FREE_TIER_DAILY_TTS_LIMIT,
    AppConfig,
)
from dashboard.models.schemas import DocumentaryProject, ProductionJob, QuotaSnapshot
from engine.quota import compute_earliest_retry_times


def estimate_production_requirements(
    duration_bucket: str,
    chapter_count: int,
    max_new_tts_per_run: int = 5,
) -> dict[str, Any]:
    """Estimate duration, TTS API requests, and free-tier run batches for a documentary."""
    bucket_ranges = {
        "3–5 minutes": (210, 300),
        "5–10 minutes": (360, 580),
        "10–15 minutes": (660, 840),
    }
    min_sec, max_sec = bucket_ranges.get(duration_bucket, (660, 840))
    chapters = max(1, chapter_count)
    # Current V1.3.1 engine: 1 Gemini TTS API call per chapter (with content-hash caching)
    estimated_tts_calls = chapters
    safe_budget = max(1, min(FREE_TIER_DAILY_TTS_LIMIT, max_new_tts_per_run))
    runs_needed = math.ceil(estimated_tts_calls / safe_budget)
    days_needed = math.ceil(estimated_tts_calls / FREE_TIER_DAILY_TTS_LIMIT)

    return {
        "duration_bucket": duration_bucket,
        "estimated_min_minutes": round(min_sec / 60.0, 1),
        "estimated_max_minutes": round(max_sec / 60.0, 1),
        "chapter_count": chapters,
        "estimated_tts_requests": estimated_tts_calls,
        "per_run_safe_budget": safe_budget,
        "estimated_workflow_runs": runs_needed,
        "estimated_free_tier_days": days_needed,
        "estimated_paid_cost_usd": 0.0,
        "cost_basis": "Zero-Paid-API Mode (Gemini Free Tier + GitHub Actions Free Tier)",
    }


def plan_future_narration_batching(
    total_estimated_seconds: int,
    current_chapter_count: int,
    block_minutes: float = 2.5,
) -> dict[str, Any]:
    """Read-only architectural readiness estimate for future 2–3 minute audio block batching.

    Does NOT alter the V1.3.1 per-chapter narration engine.
    """
    clamped_block_min = max(2.0, min(3.0, float(block_minutes)))
    block_seconds = clamped_block_min * 60.0
    projected_blocks = max(1, math.ceil(max(60, total_estimated_seconds) / block_seconds))
    current_calls = max(1, current_chapter_count)
    saved_calls = max(0, current_calls - projected_blocks)
    savings_pct = round((saved_calls / current_calls) * 100.0, 1) if current_calls else 0.0

    return {
        "status": "ARCHITECTURE_READY_NOT_ACTIVE_IN_V1_4",
        "current_engine_strategy": "1 Gemini TTS request per chapter (V1.3.1 active)",
        "future_strategy": f"Batched {clamped_block_min:.1f}-minute audio blocks (2–3 min target)",
        "current_requests_needed": current_calls,
        "projected_batched_requests": projected_blocks,
        "projected_requests_saved": saved_calls,
        "projected_savings_percent": savings_pct,
        "note": "Read-only planning view. V1.3.1 narration engine remains unchanged during V1.4.",
    }


def build_quota_snapshot(
    config: AppConfig,
    projects: list[DocumentaryProject],
    jobs: list[ProductionJob],
    now_utc: datetime | None = None,
) -> QuotaSnapshot:
    """Compute a transparent quota & cost snapshot distinguishing confirmed vs estimated usage."""
    confirmed_requests = sum(int(j.new_tts_requests_made or 0) for j in jobs)
    cache_hits = sum(int(j.cache_hits or 0) for j in jobs)

    paused_quota_job = next((j for j in jobs if j.status == "PAUSED_QUOTA"), None)
    paused_budget_job = next((j for j in jobs if j.status == "PAUSED_BUDGET"), None)
    quota_exhausted = paused_quota_job is not None

    retry_info = compute_earliest_retry_times(now_utc=now_utc, reason="daily_quota_exhausted")
    recommended_utc = retry_info["earliest_retry_utc"]
    recommended_ist = retry_info["earliest_retry_ist"]

    # Prefer recovery checkpoint retry timestamp if recorded on Nokia or active paused project
    for proj in projects:
        rec = proj.recovery or {}
        if rec.get("earliest_retry_ist"):
            recommended_ist = str(rec["earliest_retry_ist"])
        if rec.get("earliest_retry_utc"):
            recommended_utc = str(rec["earliest_retry_utc"])
        if rec.get("status") in {"PAUSED_QUOTA", "PAUSED_BUDGET"}:
            break

    if quota_exhausted:
        quota_msg = (
            paused_quota_job.error_message
            or "Daily free-tier Gemini TTS quota reached (HTTP 429 RESOURCE_EXHAUSTED). Production paused safely without wasting calls."
        )
    elif paused_budget_job is not None:
        quota_msg = (
            f"Per-run safety budget ({config.default_max_new_tts_requests} new requests/run) reached. "
            "Completed chapters are cached and ready to resume."
        )
    else:
        quota_msg = (
            "No active quota errors recorded in local tracking. Live Google AI Studio remaining quota "
            "cannot be queried via API and is shown as an estimate only."
        )

    est_remaining = None
    if not quota_exhausted:
        est_remaining = max(0, FREE_TIER_DAILY_TTS_LIMIT - confirmed_requests)
    else:
        est_remaining = 0

    usage_source = "DEMO_SNAPSHOT" if config.is_demo_mode else "LOCAL_RECORDED_TELEMETRY"

    return QuotaSnapshot(
        tts_model=config.approved_tts_model or APPROVED_TTS_MODEL,
        approved_voice=config.approved_voice or APPROVED_VOICE,
        configured_per_run_budget=config.default_max_new_tts_requests,
        free_tier_daily_limit_estimate=FREE_TIER_DAILY_TTS_LIMIT,
        confirmed_requests_used=confirmed_requests,
        estimated_remaining_today=est_remaining,
        cache_hits=cache_hits,
        quota_exhausted=quota_exhausted,
        quota_message=quota_msg,
        recommended_retry_utc=recommended_utc,
        recommended_retry_ist=recommended_ist,
        paid_api_cost_usd=0.0,
        paid_api_enabled=False,
        github_actions_minutes_used=None,
        github_actions_status_note=(
            "DEMO MODE: GitHub Actions usage is simulated. Connect a least-privilege token in Production Mode to inspect recent run durations."
            if config.is_demo_mode
            else "Live workflow run durations are read from GitHub Actions runs; account-wide billing minutes remain private to GitHub billing settings."
        ),
        usage_source=usage_source,
        live_quota_verified=False,
    )
