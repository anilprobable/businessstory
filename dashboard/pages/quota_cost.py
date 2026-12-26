"""API Quota & Cost Dashboard — Transparent confirmed vs estimated telemetry & batching planner."""
from __future__ import annotations

import streamlit as st

from dashboard.components.layout import render_demo_data_banner, render_page_header
from dashboard.components.theme import render_badge, render_metric_card
from dashboard.models.schemas import UserSession
from dashboard.services.project_service import DashboardProjectService
from dashboard.services.quota_service import (
    estimate_production_requirements,
    plan_future_narration_batching,
)


def render(service: DashboardProjectService, session: UserSession) -> None:
    quota = service.get_quota_snapshot()

    render_page_header(
        title="Quota & Cost",
        subtitle="Track Gemini TTS free-tier usage, cache savings, retry windows, and zero-paid-API guarantees.",
        is_demo_data=service.config.is_demo_mode,
    )
    render_demo_data_banner(
        service,
        "Live Google AI Studio remaining quota is never assumed; confirmed local records and estimates are strictly separated.",
    )

    # Metric Strip
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        render_metric_card("TTS Model", "2.5 Flash TTS", quota.tts_model)
    with m2:
        render_metric_card("Per-Run Budget", f"{quota.configured_per_run_budget} reqs", "Free-tier safety cap")
    with m3:
        render_metric_card(
            "Confirmed Used",
            str(quota.confirmed_requests_used),
            f"Source: {quota.usage_source.replace('_', ' ').title()}",
        )
    with m4:
        render_metric_card("Cache Hits Saved", str(quota.cache_hits), "Reused verified audio")
    with m5:
        render_metric_card("Paid API Spend", f"${quota.paid_api_cost_usd:.2f}", "Paid escalation disabled")

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    c_left, c_right = st.columns([1.35, 1.25])

    with c_left:
        with st.container(border=True):
            st.markdown("### Confirmed vs. Estimated Quota Status")
            st.markdown(
                render_badge("PAUSED_QUOTA" if quota.quota_exhausted else "COMPLETED", "Quota Exhausted (Demo)" if quota.quota_exhausted else "Within Safe Budget")
                + " "
                + render_badge("DRAFT", "LIVE QUOTA NOT QUERIED" if not quota.live_quota_verified else "LIVE VERIFIED"),
                unsafe_allow_html=True,
            )
            st.markdown("")
            st.markdown(f"- **Confirmed Recorded Requests:** `{quota.confirmed_requests_used}` (verified from local/demo job logs)")
            est_rem = "0 (paused on HTTP 429)" if quota.quota_exhausted else f"~{quota.estimated_remaining_today} (estimated from 10 RPD free tier)"
            st.markdown(f"- **Estimated Remaining Today:** {est_rem}")
            st.markdown(f"- **Recommended Retry Time (IST):** `{quota.recommended_retry_ist}`")
            st.markdown(f"- **Recommended Retry Time (UTC):** `{quota.recommended_retry_utc}`")
            st.markdown(f"- **Paid API Usage:** `$0.00` (`ENABLE_PAID_API=false` permanently locked)")
            st.info(quota.quota_message)

        with st.container(border=True):
            st.markdown("### GitHub Actions Usage")
            st.caption(quota.github_actions_status_note)
            if service.config.is_demo_mode:
                st.markdown("- **Runner:** `ubuntu-latest` (Free-tier public/private minutes)")
                st.markdown("- **Concurrency Guard:** `v131-full-documentary-production` (blocks overlapping runs)")
                st.markdown("- **Scheduled Auto-Resume:** Daily `08:30 UTC (14:00 IST)` with 0-call early exit once complete")

    with c_right:
        with st.container(border=True):
            st.markdown("### Production Requirements Estimator")
            st.caption("Estimate API requests and free-tier batches before creating a documentary.")
            est_dur = st.selectbox(
                "Target Duration",
                options=["3–5 minutes", "5–10 minutes", "10–15 minutes"],
                index=2,
                key="quota_est_dur",
            )
            est_chapters = st.slider("Number of Chapters", min_value=4, max_value=14, value=10, key="quota_est_ch")
            est = estimate_production_requirements(
                duration_bucket=est_dur,
                chapter_count=est_chapters,
                max_new_tts_per_run=quota.configured_per_run_budget,
            )
            st.markdown(f"- **Estimated Runtime:** {est['estimated_min_minutes']}–{est['estimated_max_minutes']} minutes")
            st.markdown(f"- **Estimated Gemini TTS Requests (V1.3.1):** `{est['estimated_tts_requests']}` (1 call/chapter)")
            st.markdown(f"- **Free-Tier Runs Required:** `{est['estimated_workflow_runs']}` run(s) at {est['per_run_safe_budget']} req/run")
            st.markdown(f"- **Estimated Paid Cost:** **`$0.00`**")

        with st.container(border=True):
            st.markdown("### Future Optimization Readiness: 2–3 Min Narration Batching")
            st.markdown(render_badge("SCRIPT_READY", "ARCHITECTURE READY · V1.3.1 UNCHANGED"), unsafe_allow_html=True)
            block_min = st.slider(
                "Simulated Future Block Size (minutes)",
                min_value=2.0,
                max_value=3.0,
                value=2.5,
                step=0.25,
                key="quota_batch_slider",
            )
            plan = plan_future_narration_batching(
                total_estimated_seconds=726,
                current_chapter_count=10,
                block_minutes=block_min,
            )
            st.markdown(f"- **Current Active Engine:** {plan['current_engine_strategy']} → `{plan['current_requests_needed']}` calls")
            st.markdown(f"- **Future Batched Architecture:** {plan['future_strategy']} → `{plan['projected_batched_requests']}` calls")
            st.markdown(f"- **Projected Free-Tier Quota Savings:** **`{plan['projected_requests_saved']}` fewer requests ({plan['projected_savings_percent']}%)**")
            st.caption(plan["note"])
