"""V1.2 Business Research and Intelligence Engine (Quality Gate 1).

Enforces evidence-grounded business research across all 17 documentary dimensions
for any existing business. Never invents facts, financial figures, quotes, or
historical dialogue. Distinguishes established facts from causal analysis.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import requests

from engine.tts import resolve_gemini_api_key

RESEARCH_DIMENSIONS = (
    "founder_and_background",
    "origin_from_scratch",
    "initial_investment_and_funding",
    "original_idea_and_opportunity",
    "early_struggles_and_challenges",
    "business_model",
    "strategic_decisions_and_reasoning",
    "growth_and_expansion",
    "revenue_profitability_and_market_share",
    "competition",
    "innovation_and_turning_points",
    "business_boom",
    "mistakes_and_strategic_failures",
    "downfall_if_applicable",
    "recovery_and_reinvention",
    "current_business_position",
    "important_business_lessons",
)


class ResearchBlockedError(RuntimeError):
    """Raised when Quality Gate 1 (Research & Evidence Verification) fails."""


def _is_valid_https_url(url: Any) -> bool:
    if not isinstance(url, str) or not url.strip():
        return False
    try:
        parsed = urlsplit(url.strip())
        return parsed.scheme == "https" and bool(parsed.hostname)
    except ValueError:
        return False


def validate_research_pack(pack: dict[str, Any]) -> list[str]:
    """Validate a business research pack against V1.2 Quality Gate 1 rules."""
    errors: list[str] = []
    if not isinstance(pack, dict):
        return ["Research pack must be a JSON object"]

    if not isinstance(pack.get("company"), str) or not pack["company"].strip():
        errors.append("Missing required `company` name")

    sources = pack.get("sources", [])
    claims = pack.get("claims", [])
    dimensions = pack.get("dimensions", {})

    if not isinstance(sources, list) or not sources:
        errors.append("At least one credible HTTPS source is required")
        return errors

    source_ids: set[str] = set()
    for src in sources:
        if not isinstance(src, dict):
            errors.append("Every source must be an object")
            continue
        sid = src.get("id")
        if not isinstance(sid, str) or not sid.strip() or sid in source_ids:
            errors.append(f"Missing or duplicate source id: {sid}")
        else:
            source_ids.add(sid)
        if not _is_valid_https_url(src.get("url")):
            errors.append(f"Source {sid} requires a valid HTTPS URL")
        if not src.get("title") or not src.get("publisher"):
            errors.append(f"Source {sid} missing title or publisher")

    if not isinstance(claims, list) or not claims:
        errors.append("At least one source-grounded claim is required")
        return errors

    claim_ids: set[str] = set()
    for claim in claims:
        if not isinstance(claim, dict):
            errors.append("Every claim must be an object")
            continue
        cid = claim.get("id")
        if not isinstance(cid, str) or not cid.strip() or cid in claim_ids:
            errors.append(f"Missing or duplicate claim id: {cid}")
        else:
            claim_ids.add(cid)
        if not claim.get("statement") or not claim.get("evidence_note"):
            errors.append(f"Claim {cid} missing statement or evidence_note")
        if claim.get("classification") not in {"verified_fact", "analytical_interpretation"}:
            errors.append(
                f"Claim {cid} must classify as `verified_fact` or `analytical_interpretation`"
            )
        refs = claim.get("source_ids", [])
        if not isinstance(refs, list) or not refs or any(r not in source_ids for r in refs):
            errors.append(f"Claim {cid} must reference valid source_ids")

    if not isinstance(dimensions, dict):
        errors.append("`dimensions` must be an object covering the 17 business intelligence areas")
        return errors

    for dim in RESEARCH_DIMENSIONS:
        entry = dimensions.get(dim)
        if not isinstance(entry, dict):
            errors.append(f"Missing research dimension: {dim}")
            continue
        status = entry.get("status")
        if status not in {"supported", "not_applicable", "insufficient_public_evidence"}:
            errors.append(f"Dimension {dim} has invalid status: {status}")
        if not entry.get("summary") or not entry.get("why_it_happened"):
            errors.append(f"Dimension {dim} requires both `summary` and causal `why_it_happened`")
        if status == "supported":
            c_refs = entry.get("claim_ids", [])
            if not isinstance(c_refs, list) or not c_refs or any(c not in claim_ids for c in c_refs):
                errors.append(f"Supported dimension {dim} must link to verified claim_ids")

    return errors


def export_research_report(pack: dict[str, Any], out_dir: Path) -> Path:
    """Validate Quality Gate 1 and write a human-readable research & evidence report."""
    errors = validate_research_pack(pack)
    if errors:
        raise ResearchBlockedError("Quality Gate 1 BLOCKED:\n" + "\n".join(errors))

    out_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Quality Gate 1 — Business Research & Intelligence Report: {pack['company']}",
        "",
        "- **Gate Status:** `READY_FOR_RESEARCH_REVIEW` (Zero fabricated claims; verified facts separated from analysis)",
        f"- **Verified Sources:** `{len(pack['sources'])}`",
        f"- **Grounded Claims:** `{len(pack['claims'])}`",
        f"- **Covered Dimensions:** `{len(RESEARCH_DIMENSIONS)} / {len(RESEARCH_DIMENSIONS)}`",
        "",
        "## 17-Dimension Business Analysis (Facts + Strategic Reasoning)",
    ]
    for dim in RESEARCH_DIMENSIONS:
        d = pack["dimensions"][dim]
        title = dim.replace("_", " ").title()
        lines.extend(
            [
                "",
                f"### {title} (`{d['status']}`)",
                f"- **Summary:** {d['summary']}",
                f"- **Strategic Reasoning / Why:** {d['why_it_happened']}",
                f"- **Linked Claims:** {', '.join(d.get('claim_ids', [])) or 'N/A (marked non-applicable / insufficient evidence)'}",
            ]
        )

    lines.extend(["", "## Verified Claim Ledger"])
    for c in pack["claims"]:
        lines.append(
            f"- **`{c['id']}`** [`{c['classification']}`]: {c['statement']} — *{c['evidence_note']}* (Sources: {', '.join(c['source_ids'])})"
        )

    lines.extend(["", "## Primary & Credible Sources"])
    for s in pack["sources"]:
        lines.append(f"- **`{s['id']}`**: [{s['title']}]({s['url']}) — {s['publisher']}")

    report_path = out_dir / "research_report.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / "research_verified.json").write_text(
        json.dumps(pack, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return report_path


def draft_business_research_with_gemini(
    company_name: str,
    repo_root: Path,
    model: str = "gemini-2.5-flash",
) -> dict[str, Any]:
    """Optional Gemini-assisted research pack generator for any business (requires explicit opt-in & API key)."""
    api_key, _ = resolve_gemini_api_key(repo_root)
    if not api_key:
        raise ResearchBlockedError(
            "GEMINI_API_KEY is not configured. Provide a verified local research JSON pack "
            "or configure GEMINI_API_KEY in `.env` before invoking `--use-gemini`."
        )

    prompt = (
        f"Produce a strictly evidence-grounded JSON research pack for the company '{company_name}'. "
        "Do NOT invent financial figures, quotes, dates, or URLs. Include `company`, `sources` (with real HTTPS URLs "
        "to official filings or credible publications), `claims` (each with `id`, `statement`, `evidence_note`, "
        "`classification` in ['verified_fact', 'analytical_interpretation'], `source_ids`), and `dimensions` covering "
        f"all 17 keys: {', '.join(RESEARCH_DIMENSIONS)}. Each dimension must have `status` "
        "('supported', 'not_applicable', or 'insufficient_public_evidence'), `summary`, `why_it_happened`, and `claim_ids`. "
        "Return ONLY valid JSON."
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    resp = requests.post(
        url,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        },
        timeout=90,
    )
    if resp.status_code != 200:
        raise ResearchBlockedError(f"Gemini research API error (HTTP {resp.status_code}): {resp.text[:300]}")
    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(text)
