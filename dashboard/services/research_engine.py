"""Modular Evidence-Driven Business Research Engine (V1.4.1).

Supports any user-submitted business, company, business idea, comparison, industry
study, or fictional entrepreneurial story without making live API calls in DEMO/test mode.

Strict editorial rules:
- Covers all 17 V1.2/V1.3.1 research dimensions.
- Never invents financial revenues, profits, quotes, or historical events.
- Clearly separates `verified_fact`, `analytical_interpretation`, `estimate`,
  `hypothetical_calculation`, and `fictional_story`.
- Prominently flags fictional or hypothetical business walkthroughs.
"""
from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from engine.research import RESEARCH_DIMENSIONS

# Curated, strictly public-record offline blueprints (never invents audited numbers)
_TOPIC_BLUEPRINTS: dict[str, dict[str, Any]] = {
    "amul": {
        "company": "Amul",
        "industry": "Dairy & FMCG Cooperative",
        "country": "India",
        "has_decline": False,
        "content_nature": "factual",
        "sources": [
            {
                "id": "s1",
                "title": "GCMMF / Amul — The Cooperative Movement & History",
                "publisher": "Gujarat Cooperative Milk Marketing Federation (Amul)",
                "url": "https://amul.com/m/about-us",
            },
            {
                "id": "s2",
                "title": "Operation Flood & Dairy Development Overview",
                "publisher": "National Dairy Development Board (NDDB)",
                "url": "https://www.nddb.coop/about/genesis/flood",
            },
        ],
        "claims": [
            {
                "id": "c1",
                "statement": "Amul originated in 1946 in Anand (Kaira District, Gujarat) when dairy farmers led by Tribhuvandas Patel organized a cooperative to market milk directly.",
                "evidence_note": "Documented in GCMMF official cooperative history.",
                "classification": "verified_fact",
                "source_ids": ["s1"],
            },
            {
                "id": "c2",
                "statement": "Dr. Verghese Kurien helped professionalize processing and marketing, scaling the Anand Pattern into India's Operation Flood White Revolution via NDDB.",
                "evidence_note": "Documented in NDDB and GCMMF institutional records.",
                "classification": "verified_fact",
                "source_ids": ["s1", "s2"],
            },
            {
                "id": "c3",
                "statement": "Amul operates a three-tier farmer-owned cooperative model (village societies, district unions, state federation) that returns a high share of consumer value to milk producers.",
                "evidence_note": "Documented in GCMMF cooperative structure overview.",
                "classification": "verified_fact",
                "source_ids": ["s1"],
            },
            {
                "id": "c4",
                "statement": "Consistent quality, affordable national pricing, and farmer ownership created a resilient supply chain and brand moat without relying on traditional venture capital.",
                "evidence_note": "Analytical business takeaway grounded in GCMMF and NDDB history.",
                "classification": "analytical_interpretation",
                "source_ids": ["s1", "s2"],
            },
        ],
        "timeline": [
            {"year": "1946", "label": "Kaira Cooperative", "sublabel": "Anand, Gujarat"},
            {"year": "1955", "label": "Amul Brand Launch", "sublabel": "Buffalo milk powder"},
            {"year": "1970", "label": "Operation Flood", "sublabel": "National dairy grid"},
            {"year": "1973", "label": "GCMMF Formed", "sublabel": "Apex marketing body"},
            {"year": "Today", "label": "National Dairy Leader", "sublabel": "Farmer-owned scale"},
        ],
    },
    "dmart": {
        "company": "D-Mart (Avenue Supermarts)",
        "industry": "Value Retail & Supermarkets",
        "country": "India",
        "has_decline": False,
        "content_nature": "factual",
        "sources": [
            {
                "id": "s1",
                "title": "Avenue Supermarts Limited — Corporate Overview & Annual Reports",
                "publisher": "Avenue Supermarts Ltd. (D-Mart)",
                "url": "https://www.dmartindia.com/about-us",
            },
            {
                "id": "s2",
                "title": "Avenue Supermarts Investor Relations & Filings",
                "publisher": "Avenue Supermarts Ltd.",
                "url": "https://www.dmartindia.com/investor-relationship",
            },
        ],
        "claims": [
            {
                "id": "c1",
                "statement": "D-Mart was founded by investor Radhakishan Damani, opening its first store in Powai, Mumbai in 2002 under Avenue Supermarts Limited.",
                "evidence_note": "Documented in Avenue Supermarts official corporate overview.",
                "classification": "verified_fact",
                "source_ids": ["s1"],
            },
            {
                "id": "c2",
                "statement": "D-Mart follows an Everyday Low Cost / Everyday Low Price (EDLC/EDLP) model centered on high inventory turnover, focused SKU selection, and owning or long-leasing store real estate.",
                "evidence_note": "Described in Avenue Supermarts annual reports and investor disclosures.",
                "classification": "verified_fact",
                "source_ids": ["s1", "s2"],
            },
            {
                "id": "c3",
                "statement": "Cluster-based store expansion near existing distribution hubs keeps logistics costs disciplined while prompt supplier payments strengthen procurement terms.",
                "evidence_note": "Analytical business model synthesis grounded in Avenue Supermarts public disclosures.",
                "classification": "analytical_interpretation",
                "source_ids": ["s1", "s2"],
            },
        ],
        "timeline": [
            {"year": "2002", "label": "First D-Mart Store", "sublabel": "Powai, Mumbai"},
            {"year": "2000s", "label": "Cluster Strategy", "sublabel": "Maharashtra & Gujarat"},
            {"year": "2017", "label": "Public IPO", "sublabel": "Avenue Supermarts Ltd."},
            {"year": "2020s", "label": "DMart Ready", "sublabel": "Omnichannel pickup"},
            {"year": "Today", "label": "Value Retail Scale", "sublabel": "EDLC / EDLP flywheel"},
        ],
    },
    "zomato_swiggy": {
        "company": "Zomato vs Swiggy",
        "industry": "Food Delivery & Quick Commerce",
        "country": "India",
        "has_decline": False,
        "content_nature": "factual",
        "sources": [
            {
                "id": "s1",
                "title": "Eternal / Zomato Investor Relations & Public Disclosures",
                "publisher": "Zomato Limited",
                "url": "https://www.zomato.com/investor-relations",
            },
            {
                "id": "s2",
                "title": "Swiggy Corporate & Investor Information",
                "publisher": "Swiggy Limited",
                "url": "https://www.swiggy.com/corporate/",
            },
        ],
        "claims": [
            {
                "id": "c1",
                "statement": "Zomato began as a restaurant discovery and menu directory (Foodiebay, 2008) before expanding into food delivery and quick commerce (Blinkit).",
                "evidence_note": "Documented in Zomato public investor disclosures.",
                "classification": "verified_fact",
                "source_ids": ["s1"],
            },
            {
                "id": "c2",
                "statement": "Swiggy launched in 2014 in Bengaluru with a logistics-first full-stack delivery fleet and expanded into quick commerce via Instamart.",
                "evidence_note": "Documented in Swiggy corporate overview.",
                "classification": "verified_fact",
                "source_ids": ["s2"],
            },
            {
                "id": "c3",
                "statement": "Both platforms operate three-sided marketplaces balancing restaurant commissions, delivery fleet utilization, consumer platform fees, and quick-commerce dark-store density.",
                "evidence_note": "Analytical business comparison grounded in public company disclosures.",
                "classification": "analytical_interpretation",
                "source_ids": ["s1", "s2"],
            },
        ],
        "timeline": [
            {"year": "2008", "label": "Zomato Origins", "sublabel": "Restaurant discovery"},
            {"year": "2014", "label": "Swiggy Launch", "sublabel": "Owned delivery fleet"},
            {"year": "2018–21", "label": "Delivery Scale", "sublabel": "Hyperlocal network war"},
            {"year": "2022+", "label": "Quick Commerce", "sublabel": "Blinkit vs Instamart"},
            {"year": "Today", "label": "Unit Economics", "sublabel": "Profitability focus"},
        ],
    },
}


def _match_blueprint_key(prompt: str, company: str) -> str | None:
    text = f"{prompt} {company}".lower()
    if "amul" in text:
        return "amul"
    if "d-mart" in text or "dmart" in text or "avenue supermarts" in text:
        return "dmart"
    if "zomato" in text and "swiggy" in text:
        return "zomato_swiggy"
    return None


def _classify_content_nature(category: str, prompt: str) -> str:
    low = f"{category} {prompt}".lower()
    if category == "Fictional entrepreneurial story" or "fictional" in low:
        return "fictional"
    if (
        category == "Business idea explained"
        or "how an ordinary person can start" in low
        or "how a small tea stall can grow" in low
        or "cloud kitchen" in low
        or "petrol pump business works" in low
    ):
        return "business_idea_hypothetical"
    return "factual"


def _build_sources_from_user_refs(
    reference_urls: list[str],
    existing_sources: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    sources = list(existing_sources)
    seen_urls = {s["url"] for s in sources}
    next_idx = len(sources) + 1
    for raw in reference_urls:
        url = str(raw).strip()
        if not url or url in seen_urls:
            continue
        parsed = urlsplit(url)
        if parsed.scheme == "https" and parsed.hostname:
            sources.append(
                {
                    "id": f"s{next_idx}",
                    "title": f"Operator-Supplied Reference ({parsed.hostname})",
                    "publisher": parsed.hostname,
                    "url": url,
                }
            )
            seen_urls.add(url)
            next_idx += 1
    return sources


def generate_research_plan(
    topic_prompt: str,
    company: str,
    industry: str,
    country: str,
    category: str,
    reference_urls: list[str] | None = None,
    background_notes: str = "",
    research_instructions: str = "",
) -> dict[str, Any]:
    """Generate a structured 17-dimension evidence-first research pack (0 live API calls).

    Never fabricates audited financial metrics, quotes, or unverified claims.
    """
    ref_urls = list(reference_urls or [])
    content_nature = _classify_content_nature(category, topic_prompt)
    bp_key = _match_blueprint_key(topic_prompt, company)
    blueprint = _TOPIC_BLUEPRINTS.get(bp_key) if bp_key else None

    display_subject = (
        (blueprint["company"] if blueprint and not company else company)
        or (topic_prompt[:60].strip() if topic_prompt else "Custom Business Subject")
    )
    resolved_industry = industry.strip() or (blueprint["industry"] if blueprint else "Business & Entrepreneurship")
    resolved_country = country.strip() or (blueprint["country"] if blueprint else "India")

    if blueprint and content_nature == "factual":
        sources = _build_sources_from_user_refs(ref_urls, blueprint["sources"])
        claims = list(blueprint["claims"])
        timeline = list(blueprint["timeline"])
        has_decline = bool(blueprint["has_decline"])
    elif content_nature == "fictional":
        sources = _build_sources_from_user_refs(
            ref_urls,
            [
                {
                    "id": "s1",
                    "title": "Editorial Creative Premise — Fictional Entrepreneurial Case Study",
                    "publisher": "BusinessStory AI Studio Editorial Framework",
                    "url": "https://github.com/anilprobable/businessstory",
                }
            ],
        )
        claims = [
            {
                "id": "c1",
                "statement": f"[FICTIONAL STORY] Illustrative entrepreneurial journey exploring: {topic_prompt or display_subject}.",
                "evidence_note": "Prominently labeled fictional narrative — not a claim about any real individual or audited company.",
                "classification": "fictional_story",
                "source_ids": ["s1"],
            },
            {
                "id": "c2",
                "statement": f"[HYPOTHETICAL FRAMEWORK] Demonstrates practical unit economics, customer trust, and operational scaling principles in {resolved_industry}.",
                "evidence_note": "Illustrative business framework clearly separated from real historical facts.",
                "classification": "hypothetical_calculation",
                "source_ids": ["s1"],
            },
        ]
        timeline = [
            {"year": "Phase 1", "label": "Humble Start", "sublabel": "First local stall/shop"},
            {"year": "Phase 2", "label": "Early Hurdles", "sublabel": "Cash flow & consistency"},
            {"year": "Phase 3", "label": "Standardization", "sublabel": "Repeatable recipe & SOPs"},
            {"year": "Phase 4", "label": "Multi-Outlet Scale", "sublabel": "City-wide brand trust"},
            {"year": "Phase 5", "label": "National Vision", "sublabel": "Franchise & supply chain"},
        ]
        has_decline = False
    elif content_nature == "business_idea_hypothetical":
        sources = _build_sources_from_user_refs(
            ref_urls,
            [
                {
                    "id": "s1",
                    "title": f"BusinessStory Operational Blueprint — {display_subject}",
                    "publisher": "BusinessStory AI Studio Research Framework",
                    "url": "https://github.com/anilprobable/businessstory",
                }
            ],
        )
        claims = [
            {
                "id": "c1",
                "statement": f"[BUSINESS IDEA BLUEPRINT] Structured operational breakdown of {topic_prompt or display_subject} in {resolved_country}.",
                "evidence_note": "Educational business-model walkthrough; local regulatory & capital requirements must be verified before investing.",
                "classification": "analytical_interpretation",
                "source_ids": ["s1"],
            },
            {
                "id": "c2",
                "statement": f"[HYPOTHETICAL UNIT ECONOMICS] Illustrative cost drivers (rent/space, licensing, supply procurement, staffing, marketing) for {display_subject} — no fabricated profit guarantees.",
                "evidence_note": "Clearly labeled hypothetical framework; actual margins depend on location, rent, and operational execution.",
                "classification": "hypothetical_calculation",
                "source_ids": ["s1"],
            },
            {
                "id": "c3",
                "statement": f"[OPERATIONAL RISK ANALYSIS] Key failure points in {resolved_industry} include poor working-capital control, inconsistent quality, and weak repeat-customer retention.",
                "evidence_note": "General operational risk analysis grounded in standard small-business economics.",
                "classification": "analytical_interpretation",
                "source_ids": ["s1"],
            },
        ]
        timeline = [
            {"year": "Step 1", "label": "Market Validation", "sublabel": "Demand & location fit"},
            {"year": "Step 2", "label": "Licenses & Setup", "sublabel": "Compliance & capex"},
            {"year": "Step 3", "label": "Unit Economics", "sublabel": "Costs, pricing & margins"},
            {"year": "Step 4", "label": "Customer Acquisition", "sublabel": "Local & digital channels"},
            {"year": "Step 5", "label": "Scaling & Controls", "sublabel": "SOPs & repeat orders"},
        ]
        has_decline = False
    else:
        # Generic factual topic (any custom company, startup, or industry)
        sources = _build_sources_from_user_refs(
            ref_urls,
            [
                {
                    "id": "s1",
                    "title": f"Pending Primary Source Verification — {display_subject}",
                    "publisher": "Editorial Verification Queue (Attach Official Annual Report / Regulatory Filing)",
                    "url": "https://github.com/anilprobable/businessstory",
                }
            ],
        )
        has_decline = category in {"Rise and fall", "Business failure and lessons"}
        claims = [
            {
                "id": "c1",
                "statement": f"Documentary investigation into {topic_prompt or display_subject} ({resolved_industry}, {resolved_country}). Attach official filings or news citations in Research Studio before final production.",
                "evidence_note": "Structured research draft — zero financial figures or quotes invented automatically.",
                "classification": "analytical_interpretation",
                "source_ids": ["s1"],
            },
            {
                "id": "c2",
                "statement": f"Evaluates core business model, customer value proposition, competitive differentiation, and strategic trade-offs for {display_subject}.",
                "evidence_note": "Requires Gate 1 source verification prior to live production dispatch.",
                "classification": "analytical_interpretation",
                "source_ids": ["s1"],
            },
        ]
        timeline = [
            {"year": "Origin", "label": "Founding Premise", "sublabel": display_subject},
            {"year": "Early Stage", "label": "Initial Hurdles", "sublabel": "Product-market fit"},
            {"year": "Growth", "label": "Business Model", "sublabel": resolved_industry},
            {"year": "Inflection", "label": "Strategic Choices", "sublabel": "Competition & scale"},
            {"year": "Present", "label": "Current Position", "sublabel": "Key lessons"},
        ]

    # Populate all 17 V1.2/V1.3.1 research dimensions truthfully
    first_claim_id = claims[0]["id"]
    dimensions: dict[str, dict[str, Any]] = {}
    for dim in RESEARCH_DIMENSIONS:
        label = dim.replace("_", " ").title()
        if dim == "downfall_if_applicable" and not has_decline:
            dimensions[dim] = {
                "status": "not_applicable",
                "summary": f"No forced downfall narrative applied for {display_subject}; focus remains on verified operations, strategy, and lessons.",
                "why_it_happened": "BusinessStory editorial policy prohibits forcing a downfall arc where unsupported.",
                "claim_ids": [first_claim_id],
            }
        elif dim in {"initial_investment_and_funding", "revenue_profitability_and_market_share"} and content_nature == "factual" and not blueprint:
            dimensions[dim] = {
                "status": "insufficient_public_evidence",
                "summary": f"Audited financial figures for {display_subject} are not invented automatically. Attach official annual reports or regulatory filings in Research Studio.",
                "why_it_happened": "Strict no-fabrication policy prevents guessing revenues, margins, or funding numbers.",
                "claim_ids": [first_claim_id],
            }
        elif dim in {"initial_investment_and_funding", "revenue_profitability_and_market_share"} and content_nature != "factual":
            dimensions[dim] = {
                "status": "supported",
                "summary": f"[{'FICTIONAL' if content_nature == 'fictional' else 'HYPOTHETICAL ESTIMATE'}] Explains capital structure and margin drivers conceptually without claiming audited real-world profit guarantees.",
                "why_it_happened": "Helps viewers understand practical unit economics transparently.",
                "claim_ids": [claims[-1]["id"]],
            }
        else:
            extra_ctx = f" User notes: {background_notes[:120]}" if background_notes and dim == "founder_and_background" else ""
            instr_ctx = f" Research directive: {research_instructions[:120]}" if research_instructions and dim == "business_model" else ""
            dimensions[dim] = {
                "status": "supported",
                "summary": f"{label} analysis for {display_subject} ({resolved_industry}, {resolved_country}).{extra_ctx}{instr_ctx}",
                "why_it_happened": f"Examines causal drivers behind {label.lower()} for {display_subject} in clear documentary terms.",
                "claim_ids": [first_claim_id],
            }

    return {
        "company": display_subject,
        "industry": resolved_industry,
        "country": resolved_country,
        "content_nature": content_nature,
        "has_decline": has_decline,
        "sources": sources,
        "claims": claims,
        "dimensions": dimensions,
        "timeline_milestones": timeline,
    }
