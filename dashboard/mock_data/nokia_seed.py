"""Loads real Nokia V1.3.1 episode data and creates clearly labeled demo projects.

All seeded demonstration records carry `is_demo_data=True` so the UI clearly
distinguishes demonstration data from live GitHub Actions / local production runs.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dashboard.config.settings import APPROVED_TTS_MODEL, APPROVED_VOICE, REPO_ROOT
from dashboard.models.schemas import (
    DocumentaryProject,
    ProductionJob,
    ProductionState,
)
from engine.quota import compute_earliest_retry_times

EXAMPLE_BUSINESS_TOPICS: tuple[dict[str, Any], ...] = (
    {
        "company": "Nokia",
        "industry": "Telecommunications & Consumer Electronics",
        "country": "Finland",
        "title": "Nokia — The Rise, Fall and Reinvention of a Mobile Phone Empire",
        "has_decline": True,
        "background_notes": "1865 wood pulp mill to 1990s GSM mobile leader, 2014 Devices & Services sale to Microsoft, and 2016 Alcatel-Lucent B2B telecom reinvention.",
        "research_instructions": "Ground all claims in Nokia Form 20-F filings, Annual Reports, and official Nokia Newsroom announcements.",
    },
    {
        "company": "Amul",
        "industry": "Dairy & FMCG Cooperative",
        "country": "India",
        "title": "Amul — How a Farmers' Cooperative Built India's Most Trusted Brand",
        "has_decline": False,
        "background_notes": "Founded in Anand, Gujarat (1946) by Tribhuvandas Patel and scaled by Dr. Verghese Kurien through Operation Flood and GCMMF.",
        "research_instructions": "Focus on cooperative supply chain economics, White Revolution milestones, and zero-decline sustained brand leadership.",
    },
    {
        "company": "Reliance",
        "industry": "Energy, Retail & Digital Telecom",
        "country": "India",
        "title": "Reliance — From Yarn Trading to India's Scale Infrastructure Giant",
        "has_decline": False,
        "background_notes": "Backward integration across textiles, petrochemicals, Jamnagar refining, Reliance Retail, and Jio digital connectivity.",
        "research_instructions": "Verify financial milestones from Reliance Industries Annual Reports and regulatory filings.",
    },
    {
        "company": "Tata Motors",
        "industry": "Automotive & Mobility",
        "country": "India",
        "title": "Tata Motors — Engineering Commercial Vehicles, Global Acquisitions & India's EV Pivot",
        "has_decline": False,
        "background_notes": "From 1945 TELCO locomotives and commercial trucks to passenger cars, Jaguar Land Rover acquisition, and EV leadership in India.",
        "research_instructions": "Include verified commercial vehicle leadership, JLR turnaround phases, and domestic EV market strategy.",
    },
    {
        "company": "Infosys",
        "industry": "IT Services & Consulting",
        "country": "India",
        "title": "Infosys — How Seven Engineers Put Indian Software on the Global Map",
        "has_decline": False,
        "background_notes": "Founded in 1981 in Pune by N. R. Narayana Murthy and six co-founders; pioneered the Global Delivery Model and NASDAQ listing.",
        "research_instructions": "Verify milestones from Infosys Annual Reports, SEC Form 20-F filings, and corporate governance history.",
    },
    {
        "company": "Kodak",
        "industry": "Imaging & Photography",
        "country": "United States",
        "title": "Kodak — The Company That Invented the Digital Camera Yet Missed the Shift",
        "has_decline": True,
        "background_notes": "Dominated 20th-century film photography, invented an early digital camera prototype in 1975, filed Chapter 11 in 2012, and restructured.",
        "research_instructions": "Distinguish verified film-margin dilemma and 2012 restructuring facts from oversimplified myths.",
    },
    {
        "company": "Netflix",
        "industry": "Streaming & Entertainment",
        "country": "United States",
        "title": "Netflix — From DVD-by-Mail to Global Streaming Powerhouse",
        "has_decline": False,
        "background_notes": "Founded in 1997; transitioned from DVD rentals to streaming (2007), original programming, and global international expansion.",
        "research_instructions": "Use Netflix SEC 10-K filings and shareholder letters to verify business model transitions.",
    },
)

TEMPLATE_DIRECTION_MAP: dict[str, dict[str, str]] = {
    "nostalgia_hook": {
        "environment": "Warm golden-hour Indian & Nordic living-room desk vignette with classic keypad silhouette",
        "camera_angle": "Slow cinematic push-in wide-to-medium frame",
        "lighting": "Warm amber rim light with soft nostalgic studio haze",
        "character_action": "Subtle environmental motion and glowing handset detail",
        "emotional_tone": "Warm nostalgic curiosity with an intriguing twist",
        "preview_image": "shot01.jpg",
    },
    "wide_historic_mill": {
        "environment": "1865 Tampere & Nokianvirta river wood pulp mill surrounded by Nordic spruce forest",
        "camera_angle": "Wide establishing panoramic shot across flowing river and timber wheel",
        "lighting": "Crisp Nordic morning sunlight through mist and river spray",
        "character_action": "Waterwheel rotation, drifting pine mist, and industrial mill steam",
        "emotional_tone": "Grounded historical discovery and industrial craft",
        "preview_image": "shot01.jpg",
    },
    "macro_grindstone": {
        "environment": "Interior wood-pulp mill timber rollers and spinning stone grinders",
        "camera_angle": "Macro object close-up with shallow 2D depth-of-field parallax",
        "lighting": "Directional window shafts catching wood fibers and dust motes",
        "character_action": "Steady mechanical grindstone motion and pulp flow",
        "emotional_tone": "Tactile craftsmanship and industrial precision",
        "preview_image": "shot01.jpg",
    },
    "medium_mill_worker": {
        "environment": "1865 Finnish mill workshop bench with pulp samples and water gauges",
        "camera_angle": "Medium two-bone IK character action framing",
        "lighting": "Warm lantern and daylight fill across linen and leather textures",
        "character_action": "Craftsman inspecting freshly pressed paper sheets with deliberate focus",
        "emotional_tone": "Purposeful human effort and early entrepreneurial grit",
        "preview_image": "shot05.jpg",
    },
    "closeup_mill_worker": {
        "environment": "Softly blurred timber mill background",
        "camera_angle": "Rembrandt-lit character close-up portrait",
        "lighting": "Warm directional key light with subtle cool Nordic shadow fill",
        "character_action": "Composed expression, subtle blink and thoughtful nod",
        "emotional_tone": "Reflective wisdom and human continuity",
        "preview_image": "shot05.jpg",
    },
    "business_model_diagram": {
        "environment": "Clean editorial dark-slate Business Visual Intelligence canvas",
        "camera_angle": "Locked graphic motion-design framing with animated connectors",
        "lighting": "Crisp high-contrast studio typography with amber & teal accents",
        "character_action": "Progressive reveal of business pillars and strategic value flows",
        "emotional_tone": "Analytical clarity and executive comprehension",
        "preview_image": "v13_bizmodel.jpg",
    },
    "rd_lab_over_shoulder": {
        "environment": "1960s–1980s Helsinki telecom & cable R&D electronics bench with oscilloscope",
        "camera_angle": "Over-the-shoulder technical inspection shot",
        "lighting": "Cool tungsten bench lamp balanced with glowing CRT wave traces",
        "character_action": "Engineer tuning copper cable and radio switching circuitry",
        "emotional_tone": "Focused scientific curiosity and breakthrough momentum",
        "preview_image": "shot05.jpg",
    },
    "macro_product_workbench": {
        "environment": "1990s–2000s Nordic industrial design studio workbench",
        "camera_angle": "Macro product angle hovering over keypad prototypes and blueprints",
        "lighting": "Clean crisp Nordic studio overhead lighting",
        "character_action": "Mobile engineer testing signal, battery durability, and tactile keypad layout",
        "emotional_tone": "Confident engineering excellence",
        "preview_image": "thumbnail.jpg",
    },
    "global_expansion_map": {
        "environment": "Stylized global trade & telecom network vector map radiating from Finland",
        "camera_angle": "Aerial animated map pan with pulsing carrier arcs",
        "lighting": "Deep midnight indigo backdrop with glowing amber & cyan routes",
        "character_action": "Animated expansion lines linking Europe, India, Asia, and Africa",
        "emotional_tone": "Expansive global triumph and scale",
        "preview_image": "v13_map.jpg",
    },
    "comparison_chart": {
        "environment": "Editorial data storytelling frame with verified source footnote",
        "camera_angle": "Structured split-bar analytical motion graphic",
        "lighting": "High-legibility slate contrast with highlighted accent bars",
        "character_action": "Animated bar comparisons contrasting old vs new competitive moats",
        "emotional_tone": "Sharp causal clarity",
        "preview_image": "v13_bizmodel.jpg",
    },
    "boardroom_strategy": {
        "environment": "2008–2014 Nordic glass-walled corporate strategy room overlooking winter dusk",
        "camera_angle": "Medium-wide dramatic framing with architectural symmetry",
        "lighting": "Cool slate twilight outside contrasted with warm conference table glow",
        "character_action": "Strategy executive weighing ecosystem trade-offs and market charts",
        "emotional_tone": "Measured tension and high-stakes strategic dilemma",
        "preview_image": "shot05.jpg",
    },
    "verified_evidence_card": {
        "environment": "Archival documentary evidence plate with verified publisher seal",
        "camera_angle": "Clean editorial document card zoom with source citation bar",
        "lighting": "Archival parchment/slate contrast emphasizing factual provenance",
        "character_action": "Highlighted factual headline and official Nokia Newsroom / Form 20-F citation",
        "emotional_tone": "Objective journalistic rigor",
        "preview_image": "v13_bizmodel.jpg",
    },
    "modern_reinvention_skyline": {
        "environment": "Contemporary twilight smart-city skyline with 5G/optical fiber network arcs",
        "camera_angle": "Sweeping wide establishing skyline pan",
        "lighting": "Hopeful dusk violet and cyan connectivity luminescence",
        "character_action": "Flowing B2B telecom data streams powering modern cities behind the scenes",
        "emotional_tone": "Hopeful, resilient reinvention",
        "preview_image": "v13_skyline.jpg",
    },
    "medium_engineer_suspense": {
        "environment": "Quiet evening R&D desk contrasting keypad hardware with modern touch interface",
        "camera_angle": "Medium character dramatic side-angle",
        "lighting": "Moody cool rim lighting with deep shadows",
        "character_action": "Mobile engineer pausing thoughtfully before an industry inflection point",
        "emotional_tone": "Subtle suspense and turning-point tension",
        "preview_image": "shot05.jpg",
    },
    "business_timeline": {
        "environment": "Horizontal 150-year milestone track spanning 1865 to present",
        "camera_angle": "Smooth left-to-right documentary timeline glide",
        "lighting": "Editorial gold and cyan milestone markers on dark slate",
        "character_action": "Sequential lighting of major corporate inflection points",
        "emotional_tone": "Sweeping historical perspective",
        "preview_image": "v13_map.jpg",
    },
    "lessons_takeaway": {
        "environment": "Minimalist four-pillar entrepreneur playbook board",
        "camera_angle": "Balanced wide editorial card reveal",
        "lighting": "Warm optimistic slate-and-gold studio illumination",
        "character_action": "Step-by-step highlight of four actionable founder lessons",
        "emotional_tone": "Wise, reflective, actionable closing",
        "preview_image": "v13_lessons.jpg",
    },
}


def load_real_nokia_pack(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Load the actual V1.3.1 Nokia documentary episode JSON from `episodes/`."""
    pack_path = repo_root / "episodes" / "nokia_v13_documentary.json"
    if not pack_path.exists():
        return {}
    return json.loads(pack_path.read_text(encoding="utf-8"))


def _resolve_preview_asset(filename: str, repo_root: Path = REPO_ROOT) -> str:
    """Resolve an optimized preview asset inside dashboard/assets/nokia_previews or output/."""
    if not filename:
        return ""
    local_preview = repo_root / "dashboard" / "assets" / "nokia_previews" / filename
    if local_preview.exists():
        return str(local_preview)
    stem = Path(filename).stem
    for folder in (repo_root / "output" / "v13_visual_check", repo_root / "output" / "v12_visual_check"):
        candidate = folder / f"{stem}.png"
        if candidate.exists():
            return str(candidate)
    return ""


def _enrich_chapters_from_pack(pack: dict[str, Any], completed_ids: set[str], repo_root: Path) -> list[dict[str, Any]]:
    chapters: list[dict[str, Any]] = []
    for idx, ch in enumerate(pack.get("chapters", []), start=1):
        ch_id = ch["id"]
        shots = []
        char_ids: list[str] = []
        for s_idx, shot in enumerate(ch.get("shots", []), start=1):
            tpl = shot.get("template", "business_model_diagram")
            meta = TEMPLATE_DIRECTION_MAP.get(tpl, TEMPLATE_DIRECTION_MAP["business_model_diagram"])
            shot_chars = list(shot.get("character_ids", []))
            for cid in shot_chars:
                if cid not in char_ids:
                    char_ids.append(cid)
            shots.append(
                {
                    "id": shot.get("id", f"{ch_id}_s{s_idx}"),
                    "template": tpl,
                    "weight": float(shot.get("weight", 1.0)),
                    "label": shot.get("label", "Illustrative recreation"),
                    "year_tag": shot.get("year_tag", ""),
                    "headline": shot.get("headline", ch.get("title", "")),
                    "subheadline": shot.get("subheadline", ""),
                    "environment": meta["environment"],
                    "camera_angle": meta["camera_angle"],
                    "lighting": meta["lighting"],
                    "character_action": meta["character_action"],
                    "emotional_tone": ch.get("emotional_direction") or meta["emotional_tone"],
                    "character_ids": shot_chars,
                    "preview_image": _resolve_preview_asset(meta["preview_image"], repo_root),
                }
            )
        is_done = ch_id in completed_ids
        visual_summary = " → ".join(
            f"{s['template'].replace('_', ' ').title()} ({s['label']})" for s in shots
        )
        chapters.append(
            {
                "id": ch_id,
                "order_index": idx,
                "title": ch.get("title", f"Chapter {idx}"),
                "narration_display": ch.get("narration_display", ""),
                "visual_description": visual_summary,
                "target_seconds": int(ch.get("target_seconds", 72)),
                "emotional_direction": ch.get("emotional_direction", ""),
                "palette_mode": ch.get("palette_mode", "growth_boom"),
                "kind": ch.get("kind", "factual"),
                "claim_ids": list(ch.get("claim_ids", [])),
                "character_ids": char_ids,
                "story_framework": dict(ch.get("story_framework", {})),
                "shots": shots,
                "audio_status": "VERIFIED_CACHED" if is_done else "PENDING",
                "video_status": "VERIFIED_CACHED" if is_done else "PENDING",
                "audio_sha256": f"demo_sha256_achird_{ch_id}_v131" if is_done else "",
                "video_sha256": f"demo_sha256_1080p_{ch_id}_v131" if is_done else "",
                "measured_duration_sec": float(ch.get("target_seconds", 72)) if is_done else None,
            }
        )
    return chapters


def build_seed_projects(repo_root: Path = REPO_ROOT) -> list[DocumentaryProject]:
    """Build initial seeded projects using real Nokia V1.3.1 episode pack + demo catalog."""
    nokia_pack = load_real_nokia_pack(repo_root)
    nokia_research_path = repo_root / "episodes" / "nokia_research.json"
    nokia_research = (
        json.loads(nokia_research_path.read_text(encoding="utf-8"))
        if nokia_research_path.exists()
        else {}
    )
    retry = compute_earliest_retry_times(reason="daily_quota_exhausted")

    completed_nokia = {
        "ch01_empire",
        "ch02_origins",
        "ch03_transformation",
        "ch04_telecom",
        "ch05_golden_era",
    }
    remaining_nokia = [
        "ch06_smartphone_shift",
        "ch07_strategic_decisions",
        "ch08_decline_handsets",
        "ch09_reinvention",
        "ch10_lessons",
    ]
    nokia_chapters = _enrich_chapters_from_pack(nokia_pack, completed_nokia, repo_root)

    nokia_project = DocumentaryProject(
        project_id="proj_nokia_v131",
        company="Nokia",
        industry="Telecommunications & Consumer Electronics",
        country="Finland",
        title=nokia_pack.get("title", "Nokia — The Rise, Fall and Reinvention of a Mobile Phone Empire"),
        status=ProductionState.PAUSED_QUOTA.value,
        topic_prompt="The rise and fall of Nokia",
        video_category="Rise and fall",
        content_nature="factual",
        language="Hinglish",
        duration_bucket="10–15 minutes",
        video_format="YouTube landscape — 16:9",
        research_depth="Deep Evidence-First (17 Dimensions — Recommended)",
        narration_style="Natural male Indian business storyteller",
        animation_style="Classic documentary — existing engine",
        resolution="1080p production",
        zero_paid_api=True,
        has_decline=True,
        background_notes="V1.3.1 reference documentary loaded directly from episodes/nokia_v13_documentary.json.",
        research_instructions="Verify all historical milestones from Nokia Form 20-F and Annual Reports.",
        tts_provider="gemini_tts",
        approved_voice=APPROVED_VOICE,
        approved_tts_model=APPROVED_TTS_MODEL,
        research_approved=True,
        screenplay_approved=True,
        narration_approved=True,
        story_hook="एक समय था, जब mobile phone का मतलब ही Nokia हुआ करता था — लेकिन Nokia की शुरुआत mobile phone से नहीं, 1865 में Finland की एक wood pulp mill से हुई थी।",
        episode_pack_path="episodes/nokia_v13_documentary.json",
        thumbnail_path=_resolve_preview_asset("thumbnail.jpg", repo_root),
        is_demo_data=True,
        created_at="2026-12-24T09:15:00Z",
        updated_at="2026-12-26T04:40:00Z",
        youtube_meta=dict(nokia_pack.get("youtube", {})),
        research_dimensions=dict(nokia_research.get("dimensions", {})),
        timeline_milestones=[
            {"year": "1865", "label": "Wood Pulp Mill", "sublabel": "Tampere, Finland"},
            {"year": "1967", "label": "Nokia Corp.", "sublabel": "3-Way Industrial Merger"},
            {"year": "1990s", "label": "Mobile Boom", "sublabel": "Global GSM Leader"},
            {"year": "2014", "label": "Devices Sale", "sublabel": "Sold to Microsoft"},
            {"year": "2016+", "label": "B2B Networks", "sublabel": "Alcatel-Lucent & Bell Labs"},
        ],
        environments=[
            {"name": "1865 Nokianvirta Wood Pulp Mill", "type": "Historical Factory", "mood": "Crisp Nordic morning mist & timber wheel"},
            {"name": "1990s Helsinki Mobile R&D Lab", "type": "Engineering Lab", "mood": "Focused studio bench light & keypad prototypes"},
            {"name": "2011 Corporate Strategy Boardroom", "type": "Boardroom", "mood": "Dramatic winter twilight glass facade"},
            {"name": "Modern 5G / Optical Telecom Skyline", "type": "Smart City", "mood": "Hopeful dusk violet & cyan connectivity glow"},
        ],
        sources=list(nokia_pack.get("sources", [])),
        claims=list(nokia_pack.get("claims", [])),
        characters=list(nokia_pack.get("characters", [])),
        chapters=nokia_chapters,
        recovery={
            "run_id": "51836596319",
            "status": ProductionState.PAUSED_QUOTA.value,
            "completed_audio_chapters": sorted(completed_nokia),
            "completed_video_chapters": sorted(completed_nokia),
            "remaining_chapters": remaining_nokia,
            "pause_reason": (
                "Daily Gemini TTS Free Tier quota reached at Chapter 6 (HTTP 429 RESOURCE_EXHAUSTED, 10 RPD). "
                "V1.3.1 recovery preserves verified Chapters 1–5 audio & video for automatic zero-waste resume."
            ),
            "last_api_error": "HTTP 429 RESOURCE_EXHAUSTED: Free tier daily quota limit (10 requests/day) for gemini-2.5-flash-preview-tts",
            "earliest_retry_utc": retry["earliest_retry_utc"],
            "earliest_retry_ist": retry["earliest_retry_ist"],
            "artifact_name": "v131-recovery-state",
            "scheduled_resume_note": "Automated daily resume runs at 08:30 UTC (14:00 IST) after Pacific-midnight quota reset.",
            "is_demo_data": True,
        },
    )

    amul_project = DocumentaryProject(
        project_id="proj_amul_demo",
        company="Amul",
        industry="Dairy & FMCG Cooperative",
        country="India",
        title="Amul — How a Farmers' Cooperative Built India's Most Trusted Brand",
        status=ProductionState.SCRIPT_READY.value,
        language="Hinglish",
        duration_bucket="10–15 minutes",
        has_decline=False,
        background_notes="Demonstration project illustrating a non-decline cooperative growth documentary.",
        research_instructions="Cover Anand cooperative origins, Dr. Verghese Kurien, Operation Flood, and GCMMF distribution.",
        approved_voice=APPROVED_VOICE,
        approved_tts_model=APPROVED_TTS_MODEL,
        screenplay_approved=True,
        narration_approved=True,
        episode_pack_path="episodes/amul_v14_demo.json",
        thumbnail_path=_resolve_preview_asset("v13_map.jpg", repo_root),
        is_demo_data=True,
        created_at="2026-12-23T11:00:00Z",
        updated_at="2026-12-25T16:10:00Z",
        youtube_meta={
            "primary_title": "Amul की कहानी: एक Farmers' Cooperative ने कैसे बनाया India का सबसे भरोसेमंद Brand?",
            "alternative_titles": [
                "Operation Flood से Amul Empire तक — White Revolution की Business Case Study",
                "Amul Business Model (Hinglish): बिना बड़े Corporate Funding के कैसे जीता पूरा भारत?",
            ],
            "description_intro": "जानिए Anand, Gujarat के किसानों से शुरू हुए Amul cooperative ने कैसे India को दुनिया का सबसे बड़ा milk producer बनाया।",
        },
        sources=[
            {
                "id": "s_amul_1",
                "title": "GCMMF Annual Report & Cooperative Overview",
                "publisher": "Gujarat Cooperative Milk Marketing Federation (Amul)",
                "url": "https://amul.com/m/about-us",
            }
        ],
        claims=[
            {
                "id": "c_amul_1",
                "statement": "Amul began in 1946 in Anand, Gujarat as a farmer-owned dairy cooperative to eliminate middlemen exploitation.",
                "evidence_note": "Verified from GCMMF official corporate history (Demo Placeholder).",
                "classification": "verified_fact",
                "source_ids": ["s_amul_1"],
            }
        ],
        characters=[
            {
                "id": "dairy_farmer_1946",
                "role": "1946 Kaira District Dairy Farmer",
                "profession": "Cooperative founding member",
                "era": "1940s–1950s Gujarat",
                "age_range": "32–44",
                "hairstyle": "Traditional cotton turban and weathered warm smile",
                "body_language": "Resilient community determination",
                "portrayal": "fictional_composite",
                "design_brief": "Painterly 2D illustrated Gujarati dairy farmer carrying brass milk cans at dawn.",
            }
        ],
        chapters=[
            {
                "id": "ch01_anand_origins",
                "order_index": 1,
                "title": "Chapter 1 — Anand 1946: When Farmers Took Control",
                "narration_display": "1946 में गुजरात के आनंद जिले के किसानों ने एक ऐसा फैसला लिया जिसने भारत की dairy economy को हमेशा के लिए बदल दिया। जब उन्हें अपने दूध की सही कीमत नहीं मिली, तो उन्होंने शिकायत करने के बजाय अपना cooperative खड़ा किया — और वहीं से जन्म हुआ Amul का।",
                "visual_description": "Wide dawn village milk collection line → Business model diagram of farmer ownership",
                "target_seconds": 75,
                "emotional_direction": "Warm grassroots pride and inspiring curiosity",
                "palette_mode": "mill_1865",
                "kind": "factual",
                "claim_ids": ["c_amul_1"],
                "character_ids": ["dairy_farmer_1946"],
                "story_framework": {
                    "what_happened": "Kaira district farmers organized a cooperative to market milk directly.",
                    "why_it_happened": "Middlemen and monopoly procurement depressed farmer incomes.",
                    "decision_made": "Formed a village-to-union cooperative structure.",
                    "business_impact": "Aligned farmer incentives with quality and reliable daily collection.",
                    "what_next": "Scaled processing capacity and national cold-chain logistics.",
                    "viewer_lesson": "Aligning supplier ownership with customer trust creates an unbreakable moat.",
                },
                "shots": [
                    {
                        "id": "amul_c1_s1",
                        "template": "wide_historic_mill",
                        "weight": 1.2,
                        "label": "Illustrative recreation",
                        "year_tag": "1946 · Anand, Gujarat",
                        "headline": "Dawn of the Cooperative Movement",
                        "subheadline": "Farmers uniting for fair value",
                        "environment": "1946 rural Gujarat village dairy collection morning",
                        "camera_angle": "Wide establishing sunrise pan",
                        "lighting": "Warm saffron dawn light",
                        "character_action": "Dairy farmers lining up with brass milk vessels",
                        "emotional_tone": "Hopeful grassroots determination",
                        "character_ids": ["dairy_farmer_1946"],
                        "preview_image": _resolve_preview_asset("shot01.jpg", repo_root),
                    }
                ],
                "audio_status": "PENDING",
                "video_status": "PENDING",
            }
        ],
        recovery={},
    )

    infosys_project = DocumentaryProject(
        project_id="proj_infosys_demo",
        company="Infosys",
        industry="IT Services & Consulting",
        country="India",
        title="Infosys — How Seven Engineers Put Indian Software on the Global Map",
        status=ProductionState.READY_FOR_MANUAL_REVIEW.value,
        language="Hinglish",
        duration_bucket="10–15 minutes",
        has_decline=False,
        background_notes="Demo completed documentary showcasing the Video Library & Download Centre workflow.",
        research_instructions="Use Infosys Annual Reports and SEC 20-F filings.",
        approved_voice=APPROVED_VOICE,
        approved_tts_model=APPROVED_TTS_MODEL,
        screenplay_approved=True,
        narration_approved=True,
        episode_pack_path="episodes/infosys_v14_demo.json",
        thumbnail_path=_resolve_preview_asset("v13_skyline.jpg", repo_root),
        is_demo_data=True,
        created_at="2026-12-18T08:00:00Z",
        updated_at="2026-12-22T15:30:00Z",
        youtube_meta={
            "primary_title": "Infosys की कहानी: 7 Engineers ने कैसे बनाया India का Global IT Powerhouse?",
            "alternative_titles": [
                "1981 Pune से NASDAQ तक — Infosys की असली Business Case Study (Hinglish)",
                "Global Delivery Model जिसने Indian IT Industry की तस्वीर बदल दी",
            ],
            "description_intro": "1981 में सीमित पूंजी के साथ शुरू हुई Infosys ने कैसे Global Delivery Model और corporate governance के दम पर दुनिया में पहचान बनाई।",
        },
        sources=[
            {
                "id": "s_infy_1",
                "title": "Infosys Corporate History & Annual Report Overview",
                "publisher": "Infosys Limited",
                "url": "https://www.infosys.com/about/history.html",
            }
        ],
        claims=[
            {
                "id": "c_infy_1",
                "statement": "Infosys was founded in 1981 in Pune by seven engineers and pioneered the Global Delivery Model for software services.",
                "evidence_note": "Infosys corporate history & filings (Demo showcase record).",
                "classification": "verified_fact",
                "source_ids": ["s_infy_1"],
            }
        ],
        characters=[
            {
                "id": "software_architect_1981",
                "role": "1980s Systems Software Engineer",
                "profession": "Software architect",
                "era": "1980s–1990s Bengaluru",
                "age_range": "28–36",
                "hairstyle": "Classic parted dark hair with horn-rimmed glasses",
                "body_language": "Focused, disciplined technical rigor",
                "portrayal": "fictional_composite",
                "design_brief": "Painterly 2D illustrated Indian software engineer working on early minicomputer terminals.",
            }
        ],
        chapters=[
            {
                "id": "ch01_seven_engineers",
                "order_index": 1,
                "title": "Chapter 1 — Seven Engineers & A Global Bet (1981)",
                "narration_display": "1981 में जब भारत में software exports की कल्पना भी बहुत कम लोग करते थे, तब सात engineers ने पुणे में एक छोटी-सी शुरुआत की — और दुनिया को दिखाया कि Indian software engineering global standards पर नेतृत्व कर सकती है।",
                "visual_description": "Over-the-shoulder terminal coding → Global expansion map linking Bengaluru to US & Europe",
                "target_seconds": 72,
                "emotional_direction": "Inspiring, analytical clarity",
                "palette_mode": "hope_reinvention",
                "kind": "factual",
                "claim_ids": ["c_infy_1"],
                "character_ids": ["software_architect_1981"],
                "story_framework": {
                    "what_happened": "Seven engineers founded Infosys in 1981 and scaled offshore software engineering.",
                    "why_it_happened": "Global enterprises needed high-quality software delivery at predictable cost.",
                    "decision_made": "Standardized quality processes and built the Global Delivery Model.",
                    "business_impact": "Established India as a global IT services hub.",
                    "what_next": "Transitioned from legacy IT outsourcing to cloud and digital transformation.",
                    "viewer_lesson": "Process discipline and governance build enduring global trust.",
                },
                "shots": [
                    {
                        "id": "infy_c1_s1",
                        "template": "modern_reinvention_skyline",
                        "weight": 1.2,
                        "label": "Illustrative recreation",
                        "year_tag": "1981 → Present",
                        "headline": "From Pune Apartment to Global IT Campus",
                        "subheadline": "The Global Delivery Model",
                        "environment": "Modern Bengaluru tech skyline glowing at dusk",
                        "camera_angle": "Wide panoramic skyline",
                        "lighting": "Crisp twilight indigo with warm office glow",
                        "character_action": "Animated network arcs connecting global engineering centers",
                        "emotional_tone": "Forward-looking pride",
                        "character_ids": ["software_architect_1981"],
                        "preview_image": _resolve_preview_asset("v13_skyline.jpg", repo_root),
                    }
                ],
                "audio_status": "VERIFIED_CACHED",
                "video_status": "VERIFIED_CACHED",
                "audio_sha256": "demo_sha256_achird_infy_ch01",
                "video_sha256": "demo_sha256_1080p_infy_ch01",
                "measured_duration_sec": 71.4,
            }
        ],
        recovery={},
    )

    tata_project = DocumentaryProject(
        project_id="proj_tata_motors_demo",
        company="Tata Motors",
        industry="Automotive & Mobility",
        country="India",
        title="Tata Motors — Engineering Commercial Vehicles & India's EV Pivot",
        status=ProductionState.DRAFT.value,
        language="Hinglish",
        duration_bucket="10–15 minutes",
        has_decline=False,
        background_notes="Draft project awaiting chapter customization and editorial review.",
        research_instructions="Focus on commercial vehicle foundations, passenger car transformation, and EV ecosystem.",
        approved_voice=APPROVED_VOICE,
        approved_tts_model=APPROVED_TTS_MODEL,
        screenplay_approved=False,
        narration_approved=False,
        episode_pack_path="episodes/tata_motors_v14_draft.json",
        thumbnail_path=_resolve_preview_asset("v13_lessons.jpg", repo_root),
        is_demo_data=True,
        created_at="2026-12-25T10:30:00Z",
        updated_at="2026-12-25T18:20:00Z",
        sources=[],
        claims=[],
        characters=[],
        chapters=[
            {
                "id": "ch01_telco_origins",
                "order_index": 1,
                "title": "Chapter 1 — From Locomotives to India's Highways",
                "narration_display": "1945 में TELCO के रूप में शुरू हुई Tata Motors की कहानी सिर्फ गाड़ियों की नहीं, बल्कि भारत के industrial infrastructure को गति देने की कहानी है।",
                "visual_description": "Industrial engineering hall → Animated timeline of commercial & EV milestones",
                "target_seconds": 70,
                "emotional_direction": "Grounded industrial pride",
                "palette_mode": "mill_1865",
                "kind": "factual",
                "claim_ids": [],
                "character_ids": [],
                "story_framework": {
                    "what_happened": "Tata Engineering and Locomotive Co. pivoted into heavy commercial trucks.",
                    "why_it_happened": "Post-independence India needed rugged domestic logistics vehicles.",
                    "decision_made": "Invested in domestic engineering and manufacturing depth.",
                    "business_impact": "Built long-term leadership in Indian commercial mobility.",
                    "what_next": "Expanded into passenger vehicles and electric cars.",
                    "viewer_lesson": "Deep engineering capability unlocks multi-decade category expansion.",
                },
                "shots": [],
                "audio_status": "PENDING",
                "video_status": "PENDING",
            }
        ],
        recovery={},
    )

    return [nokia_project, amul_project, infosys_project, tata_project]


def build_seed_jobs() -> list[ProductionJob]:
    """Build realistic demo production jobs aligned with V1.3.1 Nokia recovery state."""
    return [
        ProductionJob(
            job_id="job_nokia_51836596319",
            project_id="proj_nokia_v131",
            status=ProductionState.PAUSED_QUOTA.value,
            production_mode="RESUME",
            workflow_run_id="51836596319",
            workflow_url="https://github.com/anilprobable/businessstory/actions/workflows/full_documentary.yml",
            current_stage="narration",
            stage_statuses={
                "research": "COMPLETED",
                "evidence_verification": "COMPLETED",
                "screenplay": "COMPLETED",
                "narration": "PAUSED_QUOTA",
                "cast_environment": "COMPLETED",
                "animation": "IN_PROGRESS",
                "chapter_rendering": "IN_PROGRESS",
                "final_assembly": "PENDING",
                "quality_verification": "PENDING",
                "ready_for_review": "PENDING",
            },
            max_new_tts_requests=5,
            new_tts_requests_made=5,
            cache_hits=0,
            force_regenerate_audio=False,
            force_regenerate_video=False,
            error_message=(
                "Paused cleanly after completing Chapters 1–5: free-tier daily Gemini TTS quota reached at Chapter 6. "
                "Zero paid API calls were made. Ready to resume remaining Chapters 6–10 after reset."
            ),
            technical_log=(
                "[V1.3.1 DEMO TELEMETRY] Run 51836596319 | Model: gemini-2.5-flash-preview-tts | Voice: Achird\n"
                "Stage 1 Research & Evidence: PASSED (9 claims, 5 verified Nokia sources)\n"
                "Stage 2 Screenplay: PASSED (10 chapters, ~726s target runtime)\n"
                "Stage 3 Narration: ch01..ch05 synthesized & verified (SHA-256 cached); ch06 returned HTTP 429 RESOURCE_EXHAUSTED (10 RPD)\n"
                "Stage 4 Rendering: ch01..ch05 1080p MP4 verified and mirrored to recovery_state/\n"
                "Action: Halted immediately (0 wasted retries). Status set to PAUSED_QUOTA."
            ),
            idempotency_key="demo-nokia-run-51836596319",
            started_at="2026-12-26T04:12:00Z",
            updated_at="2026-12-26T04:40:00Z",
            is_demo_data=True,
        ),
        ProductionJob(
            job_id="job_infosys_demo_001",
            project_id="proj_infosys_demo",
            status=ProductionState.READY_FOR_MANUAL_REVIEW.value,
            production_mode="FULL",
            workflow_run_id="demo-900102",
            workflow_url="https://github.com/anilprobable/businessstory/actions/workflows/full_documentary.yml",
            current_stage="ready_for_review",
            stage_statuses={
                "research": "COMPLETED",
                "evidence_verification": "COMPLETED",
                "screenplay": "COMPLETED",
                "narration": "COMPLETED",
                "cast_environment": "COMPLETED",
                "animation": "COMPLETED",
                "chapter_rendering": "COMPLETED",
                "final_assembly": "COMPLETED",
                "quality_verification": "COMPLETED",
                "ready_for_review": "COMPLETED",
            },
            max_new_tts_requests=5,
            new_tts_requests_made=0,
            cache_hits=10,
            error_message="",
            technical_log="[DEMO SHOWCASE] All 10 stages completed in simulated run; deliverables ready for manual review.",
            idempotency_key="demo-infosys-001",
            started_at="2026-12-22T14:00:00Z",
            updated_at="2026-12-22T15:30:00Z",
            is_demo_data=True,
        ),
    ]
