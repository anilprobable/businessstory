"""Universal Prompt Parser, Category Auto-Detector & Intelligent Story Director (V1.4.1).

Transforms ANY free-text user prompt (company, business idea, industry, comparison,
startup failure, or fictional entrepreneurial story) into an engaging, nonlinear,
multi-chapter documentary structure with dynamic story-specific characters,
environments, and >=3 cinematic shots per chapter.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from dashboard.config.settings import REPO_ROOT
from dashboard.mock_data.nokia_seed import TEMPLATE_DIRECTION_MAP

UNIVERSAL_PROMPT_EXAMPLES: tuple[dict[str, str], ...] = (
    {
        "label": "Amul Dairy Brand",
        "prompt": "How Amul became a major dairy brand",
        "company": "Amul",
        "industry": "Dairy & FMCG Cooperative",
        "country": "India",
    },
    {
        "label": "D-Mart Business Model",
        "prompt": "How D-Mart makes money",
        "company": "D-Mart",
        "industry": "Value Retail & Supermarkets",
        "country": "India",
    },
    {
        "label": "Nokia Rise & Fall",
        "prompt": "The rise and fall of Nokia",
        "company": "Nokia",
        "industry": "Telecommunications & Consumer Electronics",
        "country": "Finland",
    },
    {
        "label": "Petrol Pump Business",
        "prompt": "How a petrol pump business works",
        "company": "Indian Petrol Pump Business",
        "industry": "Fuel Retail & Mobility",
        "country": "India",
    },
    {
        "label": "Cloud Kitchen Idea",
        "prompt": "How an ordinary person can start a cloud kitchen",
        "company": "Cloud Kitchen Startup Guide",
        "industry": "Food & Beverage / Delivery",
        "country": "India",
    },
    {
        "label": "Why Startups Fail",
        "prompt": "Why some startups fail",
        "company": "Startup Failure Patterns",
        "industry": "Technology & Venture Startups",
        "country": "India",
    },
    {
        "label": "Railway Catering",
        "prompt": "How Indian railway catering businesses operate",
        "company": "Indian Railway Catering",
        "industry": "Hospitality & Rail Logistics",
        "country": "India",
    },
    {
        "label": "Zomato vs Swiggy",
        "prompt": "Zomato versus Swiggy business models",
        "company": "Zomato vs Swiggy",
        "industry": "Food Delivery & Quick Commerce",
        "country": "India",
    },
    {
        "label": "Tea Stall to National Brand",
        "prompt": "How a small tea stall can grow into a national brand",
        "company": "Chai Stall to National Brand",
        "industry": "Food & Beverage Franchise",
        "country": "India",
    },
)


def detect_video_category(topic_prompt: str, company: str = "") -> str:
    """Automatically infer the most suitable video category from free-text prompt."""
    text = f"{topic_prompt} {company}".lower()

    if any(k in text for k in ("fictional", "story of a", "imaginary", "character", "tea stall can grow", "chai stall")):
        return "Fictional entrepreneurial story"
    if any(k in text for k in ("versus", " vs ", "vs.", "compare", "comparison")):
        return "Business comparison"
    if any(k in text for k in ("rise and fall", "downfall", "collapsed", "lost its empire")):
        return "Rise and fall"
    if any(k in text for k in ("why some startups fail", "startup fail", "business fail", "mistakes", "bankrupt")):
        return "Business failure and lessons"
    if any(k in text for k in ("how an ordinary person can start", "how to start", "business idea", "cloud kitchen", "petrol pump business works")):
        return "Business idea explained"
    if any(k in text for k in ("how ", "makes money", "business model", "revenue model", "unit economics")) and any(
        k in text for k in ("makes money", "business model", "revenue", "economics")
    ):
        return "Business model explained"
    if any(k in text for k in ("railway catering", "industry", "sector", "how indian", "market operates")):
        return "Industry analysis"
    if any(k in text for k in ("founder", "biography", "journey of founder")):
        return "Founder success story"
    if any(k in text for k in ("startup", "unicorns", "zero to one", "bootstrapped")):
        return "Startup journey"
    if any(k in text for k in ("became", "history", "built", "company", "brand", "amul", "infosys", "tata", "reliance")):
        return "Company history"
    return "Custom documentary"


def infer_subject_name(topic_prompt: str, company: str = "") -> str:
    """Derive a clean, safe subject title when the user enters only a free-text prompt."""
    if company and company.strip():
        return company.strip()
    cleaned = re.sub(r"[^A-Za-z0-9\s\-\.\&\']", " ", topic_prompt or "").strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:64].title() if cleaned else "Custom Business Story"


def resolve_target_duration_seconds(duration_bucket: str, custom_minutes: int | None = None) -> int:
    mapping = {
        "30-second preview": 36,
        "2–3 minutes": 150,
        "3–5 minutes": 240,
        "5–7 minutes": 360,
        "5–10 minutes": 450,
        "10–15 minutes": 720,
        "15–20 minutes": 1020,
    }
    if duration_bucket == "Custom duration" and custom_minutes:
        return max(120, min(1200, int(custom_minutes) * 60))
    return mapping.get(duration_bucket, 720)


def _derive_story_cast_and_environments(
    subject: str,
    industry: str,
    country: str,
    category: str,
    content_nature: str,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Generate dynamic story-specific characters and environments (zero permanent presenter)."""
    low = f"{subject} {industry} {category}".lower()

    if "cloud kitchen" in low or "food" in low or "zomato" in low or "swiggy" in low or "catering" in low:
        characters = [
            {
                "id": "kitchen_founder",
                "role": f"{subject} Operations Founder",
                "profession": "Culinary & delivery entrepreneur",
                "era": f"Modern {country}",
                "age_range": "27–36",
                "hairstyle": "Neat short dark hair, clean chef apron over casual cotton shirt",
                "body_language": "Energetic hands-on operational focus",
                "portrayal": "fictional_composite",
                "views": ["front", "three_quarter", "side"],
                "wardrobe_variants": ["Kitchen prep apron", "Smart-casual supplier meeting attire"],
                "expressions": ["focused", "determined", "thoughtful", "relieved"],
                "design_brief": f"Painterly 2D illustrated food entrepreneur inspecting order tickets, packaging seals, and kitchen workflow for {subject}.",
            },
            {
                "id": "delivery_ops_lead",
                "role": "Supply & Dispatch Coordinator",
                "profession": "Logistics & cost analyst",
                "era": f"Modern {country}",
                "age_range": "29–38",
                "hairstyle": "Trimmed hair with glasses, clipboard and tablet",
                "body_language": "Alert, structured coordination",
                "portrayal": "fictional_composite",
                "views": ["front", "three_quarter", "side"],
                "wardrobe_variants": ["Operations vest", "Office polo"],
                "expressions": ["analytical", "curious", "confident"],
                "design_brief": "Painterly 2D illustrated operations specialist balancing delivery radius, prep time, and food cost margins.",
            },
        ]
        environments = [
            {"name": "Compact Commercial Kitchen", "type": "Kitchen / Workshop", "mood": "Warm high-tempo prep lighting with rising steam"},
            {"name": "Busy Urban Delivery Street", "type": "City Street", "mood": "Twilight amber streetlamps and dispatch motion"},
            {"name": "Unit Economics Strategy Desk", "type": "Small Office", "mood": "Clean focused overhead desk light with order ledgers"},
        ]
    elif "tea" in low or "chai" in low:
        characters = [
            {
                "id": "chai_entrepreneur",
                "role": "Roadside Tea Stall Entrepreneur",
                "profession": "Small-business founder (Fictional Composite)",
                "era": f"Contemporary {country}",
                "age_range": "24–38 (ages across journey)",
                "hairstyle": "Practical short hair, evolves from simple cotton kurta to tailored blazer",
                "body_language": "Warm hospitality evolving into confident brand builder",
                "portrayal": "fictional_composite",
                "views": ["front", "three_quarter", "side"],
                "wardrobe_variants": ["Early roadside stall cotton shirt", "Flagship cafe founder jacket"],
                "expressions": ["warm", "hopeful", "stressed", "proud"],
                "design_brief": "Painterly 2D illustrated Indian small-business founder brewing kulhad chai at dawn and later reviewing franchise SOPs.",
            },
            {
                "id": "supply_partner",
                "role": "Tea Estate & Packaging Supplier",
                "profession": "Wholesale quality specialist",
                "era": f"Contemporary {country}",
                "age_range": "38–48",
                "hairstyle": "Salt-and-pepper side-parted hair",
                "body_language": "Grounded experienced negotiator",
                "portrayal": "fictional_composite",
                "views": ["front", "three_quarter", "side"],
                "wardrobe_variants": ["Warehouse inspection shirt"],
                "expressions": ["measured", "observant", "encouraging"],
                "design_brief": "Painterly 2D illustrated tea wholesaler evaluating Assam tea blends and consistent packaging.",
            },
        ]
        environments = [
            {"name": "Morning Roadside Chai Stall", "type": "Roadside Stall", "mood": "Golden sunrise steam, commuters, clay kulhads"},
            {"name": "Standardized Modern Chai Cafe", "type": "Small Shop", "mood": "Warm terracotta branding, clean counter workflow"},
            {"name": "Regional Tea Blending Warehouse", "type": "Warehouse", "mood": "Structured burlap tea sacks and quality inspection light"},
        ]
    elif "dmart" in low or "d-mart" in low or "retail" in low or "petrol" in low:
        characters = [
            {
                "id": "store_operator",
                "role": f"{subject} Store Operations Manager",
                "profession": "Retail & inventory specialist",
                "era": f"2000s–Present {country}",
                "age_range": "33–45",
                "hairstyle": "Neat parted hair, crisp collared shirt",
                "body_language": "Disciplined floor-level efficiency",
                "portrayal": "fictional_composite",
                "views": ["front", "three_quarter", "side"],
                "wardrobe_variants": ["Store floor attire", "Warehouse review shirt"],
                "expressions": ["focused", "analytical", "composed"],
                "design_brief": f"Painterly 2D illustrated retail operations leader checking high-turn inventory shelves and throughput metrics for {subject}.",
            },
            {
                "id": "procurement_analyst",
                "role": "Supply Chain & Cost Strategist",
                "profession": "Procurement analyst",
                "era": f"2000s–Present {country}",
                "age_range": "30–40",
                "hairstyle": "Swept dark hair with thin glasses",
                "body_language": "Calm precision with ledgers and logistics maps",
                "portrayal": "fictional_composite",
                "views": ["front", "three_quarter", "side"],
                "wardrobe_variants": ["Business casual blazer"],
                "expressions": ["curious", "sharp", "confident"],
                "design_brief": "Painterly 2D illustrated retail strategist optimizing supplier payment cycles and distribution clusters.",
            },
        ]
        environments = [
            {"name": "High-Volume Retail Floor / Forecourt", "type": "Market / Store", "mood": "Bright functional daylight with steady customer flow"},
            {"name": "Regional Distribution Warehouse", "type": "Warehouse", "mood": "Tall organized pallet aisles and crisp industrial lighting"},
            {"name": "Corporate Strategy Room", "type": "Boardroom", "mood": "Calm minimalist analytics display"},
        ]
    elif "amul" in low or "dairy" in low:
        characters = [
            {
                "id": "dairy_farmer",
                "role": "Anand Cooperative Dairy Farmer",
                "profession": "Village cooperative member",
                "era": "1940s–1970s Gujarat, India",
                "age_range": "32–46",
                "hairstyle": "Traditional cotton turban and warm determined gaze",
                "body_language": "Grounded dignity and collective resilience",
                "portrayal": "fictional_composite",
                "views": ["front", "three_quarter", "side"],
                "wardrobe_variants": ["1946 village cotton attire", "Cooperative assembly shawl"],
                "expressions": ["determined", "hopeful", "proud"],
                "design_brief": "Painterly 2D illustrated Gujarati dairy farmer bringing gleaming brass milk vessels to a dawn village collection center.",
            },
            {
                "id": "dairy_engineer",
                "role": "Dairy Plant Processing Engineer",
                "profession": "Food & cold-chain engineer",
                "era": "1950s–1990s India",
                "age_range": "30–42",
                "hairstyle": "Neat classic parted hair with period spectacles",
                "body_language": "Focused technical leadership",
                "portrayal": "fictional_composite",
                "views": ["front", "three_quarter", "side"],
                "wardrobe_variants": ["Plant lab coat", "Executive cotton jacket"],
                "expressions": ["focused", "innovative", "composed"],
                "design_brief": "Painterly 2D illustrated Indian dairy technologist overseeing stainless-steel pasteurization and buffalo milk powder processing.",
            },
        ]
        environments = [
            {"name": "Anand Dawn Village Collection Centre", "type": "Village Market", "mood": "Warm saffron sunrise and cooperative community energy"},
            {"name": "Modern Cooperative Dairy Processing Plant", "type": "Factory", "mood": "Clean stainless steel industrial glow"},
            {"name": "National Cold-Chain Distribution Network", "type": "Industry Map", "mood": "Editorial midnight-indigo logistics visualization"},
        ]
    else:
        characters = [
            {
                "id": "venture_founder",
                "role": f"{subject} Founding Builder",
                "profession": f"{industry} entrepreneur",
                "era": f"Modern {country}",
                "age_range": "28–42",
                "hairstyle": "Contemporary neat hair, expressive eyes",
                "body_language": "Curious, resilient entrepreneurial posture",
                "portrayal": "fictional_composite",
                "views": ["front", "three_quarter", "side"],
                "wardrobe_variants": ["Early workshop attire", "Boardroom blazer"],
                "expressions": ["curious", "determined", "tense", "reflective"],
                "design_brief": f"Painterly 2D illustrated entrepreneur building and scaling {subject} within {industry}.",
            },
            {
                "id": "industry_strategist",
                "role": "Business Strategist & Analyst",
                "profession": "Operations & finance advisor",
                "era": f"Modern {country}",
                "age_range": "35–48",
                "hairstyle": "Salt-and-pepper hair with rectangular eyeglasses",
                "body_language": "Measured executive clarity",
                "portrayal": "fictional_composite",
                "views": ["front", "three_quarter", "side"],
                "wardrobe_variants": ["Tailored navy blazer"],
                "expressions": ["analytical", "concerned", "wise"],
                "design_brief": f"Painterly 2D illustrated business analyst examining unit economics, competition, and strategic pivots for {subject}.",
            },
        ]
        environments = [
            {"name": "Early Founding Workspace", "type": "Small Office / Shop", "mood": "Warm desk lamp ambition and whiteboard sketches"},
            {"name": "Operating Floor / Customer Market", "type": "Market / Factory", "mood": "Lively daylight operational realism"},
            {"name": "Strategic Decision Boardroom", "type": "Boardroom", "mood": "Dramatic dusk architectural contrast"},
        ]

    return characters, environments


def _resolve_preview_image(template_name: str, repo_root: Path = REPO_ROOT) -> str:
    meta = TEMPLATE_DIRECTION_MAP.get(template_name, TEMPLATE_DIRECTION_MAP["business_model_diagram"])
    fname = meta.get("preview_image", "v13_bizmodel.jpg")
    candidate = repo_root / "dashboard" / "assets" / "nokia_previews" / fname
    return str(candidate) if candidate.exists() else ""


def _build_chapter_narration(
    subject: str,
    industry: str,
    country: str,
    phase_slug: str,
    language: str,
    content_nature: str,
) -> str:
    """Create natural documentary narration (not thin placeholders) tailored to topic & language."""
    fictional_tag = "यह एक illustrative fictional story है — " if content_nature == "fictional" else ""
    idea_tag = "इस practical business blueprint में " if content_nature == "business_idea_hypothetical" else ""

    if language == "English":
        prefix = "In this fictional entrepreneurial case study, " if content_nature == "fictional" else ""
        templates = {
            "opening_hook": f"{prefix}every great business inside {industry} begins with a quiet question most people overlook. Today we unpack {subject} — not as a dry textbook summary, but through the real incentives, trade-offs, and strategic choices that shape survival and scale in {country}.",
            "founder_background": f"Before any brand becomes recognizable, it starts with the mindset of the people solving a stubborn everyday friction. For {subject}, understanding the early operator perspective reveals why ordinary constraints often spark unconventional business advantages.",
            "business_origins": f"How did {subject} move from an initial spark to an operating reality? By spotting an underserved gap in {industry} and matching practical execution with immediate customer trust rather than waiting for perfection.",
            "initial_challenges": f"The earliest phase of {subject} tested discipline on every front — limited capital, skeptical customers, operational bottlenecks, and the constant pressure to keep unit costs under control while proving reliability.",
            "business_model": f"Now let us break down how the business model actually works. In {subject}, sustainable value depends on balancing pricing power, procurement discipline, repeat customer frequency, and tight operating cost control across {industry}.",
            "innovation": f"Breakthroughs rarely happen by accident. Whether through process standardization, sharper distribution, or customer-first product design, the turning point for {subject} came from solving the core bottleneck faster than legacy competitors.",
            "strategic_decisions": f"Every growing business reaches crossroads where saying no matters as much as saying yes. Examining the toughest strategic trade-offs around {subject} shows how disciplined capital allocation separates durable leaders from short-lived hype.",
            "growth": f"Scaling from a single working unit to wide regional or national reach changes every operational rule. For {subject}, repeatable processes, supply consistency, and brand trust turn local traction into a compounding growth flywheel.",
            "competition": f"No profitable opportunity stays uncontested for long. Inside {industry}, rivals quickly copy surface features — meaning {subject} must defend its position through deeper cost efficiency, customer habits, and operational speed.",
            "downfall": f"History shows that even dominant players stumble when customer behavior shifts faster than internal decision-making. Studying the crisis moments tied to {subject} highlights how ignoring early warning signals erodes years of brand equity.",
            "reinvention": f"Survival after turbulence demands honest restructuring. Reinvention around core capabilities allows a business in {industry} to shed declining assumptions and rebuild relevance for the next decade.",
            "current_position": f"Looking at the landscape today in {country}, {subject} illustrates where {industry} is heading next — tighter focus on unit economics, operational resilience, and real customer loyalty over unsustainable discounts.",
            "business_lessons": f"So what practical lessons can an entrepreneur or student take away from {subject}? Focus relentlessly on customer trust, understand your real unit economics early, build repeatable processes before scaling, and stay alert to market shifts before they become emergencies.",
        }
        return templates.get(phase_slug, templates["business_model"])

    if language == "Marathi":
        templates = {
            "opening_hook": f"{subject} ची ही business story आपल्याला {industry} मधील खऱ्या आर्थिक गणिताची आणि strategic निर्णयांची सखोल ओळख करून देते. वरवर साधी वाटणारी कल्पना योग्य execution ने कशी मोठी होते, ते आपण टप्प्याटप्प्याने समजून घेऊया.",
            "business_model": f"{subject} मध्ये नफा आणि टिकून राहण्याची खरी ताकद त्याच्या business model मध्ये दडलेली आहे — योग्य pricing, खर्च नियंत्रण, नियमित ग्राहक आणि मजबूत पुरवठा साखळी हे चार मुख्य आधारस्तंभ आहेत.",
            "business_lessons": f"{subject} च्या या अभ्यासातून प्रत्येक उद्योजकासाठी चार मोठे धडे मिळतात — ग्राहकांचा विश्वास, अचूक unit economics, दर्जातील सातत्य आणि बदलत्या बाजारपेठेची अचूक जाण.",
        }
        return templates.get(
            phase_slug,
            f"{subject} च्या या टप्प्यात आपण {phase_slug.replace('_', ' ')} मधील व्यावहारिक निर्णय, आव्हाने आणि {industry} मधील त्यांचा थेट परिणाम सोप्या भाषेत समजून घेऊया.",
        )

    # Default: Natural conversational Hinglish (Devanagari Hindi + English business terms) / Hindi
    templates = {
        "opening_hook": f"{fictional_tag}{idea_tag}अक्सर हम किसी बड़े brand या business को बाहर से देखकर उसकी सफलता का अंदाज़ा लगा लेते हैं। लेकिन {subject} की असली कहानी उससे कहीं ज्यादा दिलचस्प है। {industry} की दुनिया में आखिर वो कौन-से silent decisions, unit economics और customer insights हैं जो एक साधारण शुरुआत को भरोसेमंद business में बदल देते हैं? आइए इस documentary में पूरी कहानी को जड़ से समझते हैं।",
        "founder_background": f"{fictional_tag}हर बड़े business के पीछे सबसे पहले एक गहरी problem-solving सोच होती है। {subject} को समझने के लिए हमें उन शुरुआती परिस्थितियों को देखना होगा जहाँ सीमित संसाधनों के बीच एक साफ market gap पहचाना गया — और यही व्यावहारिक नजरिया आगे चलकर सबसे बड़ी ताकत बना।",
        "business_origins": f"{idea_tag}{subject} की शुरुआत किसी बड़े hype से नहीं, बल्कि {country} के {industry} market में एक वास्तविक customer need को पूरा करने से हुई। शुरुआती दौर में focus सिर्फ एक चीज़ पर था — भरोसेमंद quality देना और पहले सौ customers का दिल जीतना।",
        "initial_challenges": f"लेकिन जमीन पर उतरते ही असली चुनौतियाँ सामने आती हैं। {subject} के शुरुआती सफर में सबसे बड़ी परीक्षा थी — सीमित capital का सही इस्तेमाल, supply और quality में consistency बनाए रखना, और हर रोज़ के operating खर्च को काबू में रखना।",
        "business_model": f"अब सबसे अहम सवाल — {subject} में पैसा आखिर बनता कैसे है? {industry} में किसी भी टिकाऊ business model के तीन मजबूत स्तंभ होते हैं: सही pricing, तेज inventory या order rotation, और controlled fixed costs। जब ग्राहक बार-बार लौटकर आता है, तभी असली compounding शुरू होती है।",
        "innovation": f"भीड़ से अलग दिखने के लिए हर बार भारी-भरकम technology जरूरी नहीं होती। {subject} के संदर्भ में असली breakthrough आता है process standardization, बेहतर customer experience और operational speed से — जिसे competitor आसानी से copy नहीं कर पाता।",
        "strategic_decisions": f"Business की दुनिया में बड़ी जीत अक्सर इस बात से तय होती है कि आप किन चीज़ों को 'ना' कहते हैं। {subject} से जुड़े प्रमुख strategic decisions दिखाते हैं कि सही समय पर सही focus और disciplined capital allocation ही लंबी दौड़ के विजेता तय करते हैं।",
        "growth": f"एक सफल unit या शहर से निकलकर बड़े पैमाने पर expand करना बिल्कुल अलग खेल होता है। {subject} के growth चरण में repeatable SOPs, मजबूत distribution और brand consistency ही वो इंजन हैं जो local भरोसा को बड़े scale में बदलते हैं।",
        "competition": f"{industry} में जब कोई model कामयाब होने लगता है, तो competition तेजी से बढ़ता है। ऐसे में सिर्फ discount देकर कोई लंबे समय तक नहीं जीत सकता — असली moat बनता है cost efficiency, supply control और customer habit से।",
        "downfall": f"Business इतिहास का एक कड़वा सच यह है कि कल की सबसे बड़ी ताकत भी कभी-कभी बदलाव के रास्ते में रुकावट बन जाती है। {subject} के संकट के दौर हमें सिखाते हैं कि बाजार के बदलते संकेतों को देर से पढ़ना कितनी भारी कीमत वसूल सकता है।",
        "reinvention": f"संकट के बाद वापसी तभी संभव है जब leadership पुरानी जिद छोड़कर अपनी core strength के इर्द-गिर्द नया रास्ता चुने। {industry} में reinvention का मतलब है — ग्राहक की नई जरूरत के हिसाब से खुद को फिर से गढ़ना।",
        "current_position": f"आज के {country} market में {subject} हमें साफ तस्वीर दिखाता है कि {industry} अब सिर्फ तेज growth नहीं, बल्कि sustainable unit economics, customer retention और operational discipline के दौर में प्रवेश कर चुका है।",
        "business_lessons": f"तो एक entrepreneur, student या builder के तौर पर {subject} की यह पूरी कहानी हमें क्या सिखाती है? पहला सबक — पहले दिन से अपनी असली unit economics को समझिए। दूसरा सबक — quality और trust में कभी समझौता मत कीजिए। तीसरा सबक — scale करने से पहले repeatable systems बनाइए। और चौथा सबक — बाजार बदलते ही खुद को evolve करने की हिम्मत रखिए।",
    }
    return templates.get(phase_slug, templates["business_model"])


def direct_documentary_story(
    topic_prompt: str,
    research_pack: dict[str, Any],
    video_category: str,
    duration_bucket: str,
    custom_duration_minutes: int | None,
    language: str,
    narration_tone: str,
    selected_chapter_slugs: list[str] | None = None,
    uploaded_script_text: str = "",
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Build dynamic chapters, story hook, characters, environments, shots & YouTube metadata."""
    subject = research_pack["company"]
    industry = research_pack["industry"]
    country = research_pack["country"]
    content_nature = research_pack["content_nature"]
    has_decline = bool(research_pack["has_decline"])
    claims = research_pack["claims"]
    timeline = research_pack["timeline_milestones"]

    target_total_sec = resolve_target_duration_seconds(duration_bucket, custom_duration_minutes)

    # Determine chapter arc dynamically by category & duration (never forcing downfall!)
    if selected_chapter_slugs:
        arc = list(selected_chapter_slugs)
    else:
        if target_total_sec <= 60:
            arc = ["opening_hook", "business_model"]
        elif target_total_sec <= 180:
            arc = ["opening_hook", "business_origins", "business_model", "business_lessons"]
        elif target_total_sec <= 420:
            arc = [
                "opening_hook",
                "business_origins",
                "initial_challenges",
                "business_model",
                "strategic_decisions",
                "business_lessons",
            ]
        else:
            arc = [
                "opening_hook",
                "founder_background",
                "business_origins",
                "initial_challenges",
                "business_model",
                "innovation",
                "strategic_decisions",
                "growth",
                "competition",
                "current_position",
                "business_lessons",
            ]
            if has_decline:
                arc.insert(arc.index("current_position"), "downfall")
                arc.insert(arc.index("current_position"), "reinvention")
            if duration_bucket == "10–15 minutes":
                arc = arc[:10]
                if "business_lessons" not in arc:
                    arc[-1] = "business_lessons"

    characters, environments = _derive_story_cast_and_environments(
        subject, industry, country, video_category, content_nature
    )
    char_ids = [c["id"] for c in characters]
    primary_claim_ids = [c["id"] for c in claims[:2]]

    # Ensure >=6 distinct visual templates across chapters for V1.3.1 schema compliance
    phase_shot_plans: dict[str, list[tuple[str, str]]] = {
        "opening_hook": [
            ("nostalgia_hook", "Illustrative recreation"),
            ("business_timeline", "Data visualization"),
            ("wide_historic_mill", "Illustrative recreation"),
        ],
        "founder_background": [
            ("medium_mill_worker", "Illustrative recreation"),
            ("closeup_mill_worker", "Illustrative recreation"),
            ("wide_historic_mill", "Illustrative recreation"),
        ],
        "business_origins": [
            ("wide_historic_mill", "Illustrative recreation"),
            ("macro_grindstone", "Illustrative recreation"),
            ("medium_mill_worker", "Illustrative recreation"),
        ],
        "initial_challenges": [
            ("rd_lab_over_shoulder", "Illustrative recreation"),
            ("medium_engineer_suspense", "Illustrative recreation"),
            ("comparison_chart", "Data visualization"),
        ],
        "business_model": [
            ("business_model_diagram", "Data visualization"),
            ("macro_product_workbench", "Illustrative recreation"),
            ("comparison_chart", "Data visualization"),
        ],
        "innovation": [
            ("rd_lab_over_shoulder", "Illustrative recreation"),
            ("macro_product_workbench", "Illustrative recreation"),
            ("business_model_diagram", "Data visualization"),
        ],
        "strategic_decisions": [
            ("boardroom_strategy", "Illustrative recreation"),
            ("comparison_chart", "Data visualization"),
            ("medium_engineer_suspense", "Illustrative recreation"),
        ],
        "growth": [
            ("global_expansion_map", "Data visualization"),
            ("macro_product_workbench", "Illustrative recreation"),
            ("modern_reinvention_skyline", "Illustrative recreation"),
        ],
        "competition": [
            ("comparison_chart", "Data visualization"),
            ("boardroom_strategy", "Illustrative recreation"),
            ("global_expansion_map", "Data visualization"),
        ],
        "downfall": [
            ("boardroom_strategy", "Illustrative recreation"),
            ("verified_evidence_card", "Verified historical source"),
            ("medium_engineer_suspense", "Illustrative recreation"),
        ],
        "reinvention": [
            ("modern_reinvention_skyline", "Illustrative recreation"),
            ("business_model_diagram", "Data visualization"),
            ("global_expansion_map", "Data visualization"),
        ],
        "current_position": [
            ("modern_reinvention_skyline", "Illustrative recreation"),
            ("business_model_diagram", "Data visualization"),
            ("verified_evidence_card", "Verified historical source"),
        ],
        "business_lessons": [
            ("lessons_takeaway", "Data visualization"),
            ("modern_reinvention_skyline", "Illustrative recreation"),
            ("closeup_mill_worker", "Illustrative recreation"),
        ],
    }

    palette_map = {
        "opening_hook": "growth_boom",
        "founder_background": "mill_1865",
        "business_origins": "mill_1865",
        "initial_challenges": "tension_drama",
        "business_model": "lab_1990s",
        "innovation": "lab_1990s",
        "strategic_decisions": "tension_drama",
        "growth": "growth_boom",
        "competition": "tension_drama",
        "downfall": "tension_drama",
        "reinvention": "hope_reinvention",
        "current_position": "hope_reinvention",
        "business_lessons": "hope_reinvention",
    }

    per_chapter_sec = max(25, round(target_total_sec / max(1, len(arc))))
    if target_total_sec <= 60:
        per_chapter_sec = max(18, round(target_total_sec / max(1, len(arc))))

    chapters: list[dict[str, Any]] = []
    for idx, slug in enumerate(arc, start=1):
        nice_name = slug.replace("_", " ").title()
        ch_id = f"ch{idx:02d}_{slug}"
        narration = _build_chapter_narration(subject, industry, country, slug, language, content_nature)
        if idx == 1 and uploaded_script_text.strip():
            narration = uploaded_script_text.strip()[:900]

        shot_plan = phase_shot_plans.get(slug, phase_shot_plans["business_model"])
        shots: list[dict[str, Any]] = []
        ch_char_ids: list[str] = []
        env_item = environments[(idx - 1) % len(environments)]
        for s_idx, (tmpl, lbl) in enumerate(shot_plan, start=1):
            # Verified evidence card is used only for factual verified claims; otherwise switch to business_model_diagram
            if tmpl == "verified_evidence_card" and content_nature != "factual":
                tmpl = "business_model_diagram"
                lbl = "Data visualization"
            meta = TEMPLATE_DIRECTION_MAP.get(tmpl, TEMPLATE_DIRECTION_MAP["business_model_diagram"])
            uses_char = tmpl in {
                "medium_mill_worker",
                "closeup_mill_worker",
                "rd_lab_over_shoulder",
                "macro_product_workbench",
                "boardroom_strategy",
                "medium_engineer_suspense",
            }
            assigned = [char_ids[(idx + s_idx) % len(char_ids)]] if uses_char and char_ids else []
            for cid in assigned:
                if cid not in ch_char_ids:
                    ch_char_ids.append(cid)
            shot_obj: dict[str, Any] = {
                "id": f"c{idx}_s{s_idx}",
                "template": tmpl,
                "weight": 1.15 if s_idx == 1 else 1.0,
                "label": lbl,
                "year_tag": f"Chapter {idx} · {nice_name}",
                "headline": f"{subject} — {nice_name}",
                "subheadline": f"{video_category} · {industry}",
                "environment": f"{env_item['name']} ({env_item['mood']})",
                "camera_angle": meta["camera_angle"],
                "lighting": meta["lighting"],
                "character_action": meta["character_action"],
                "animation_instruction": "Layered 2D parallax, expressive character gestures, smooth camera push-in",
                "emotional_tone": f"{narration_tone} — {meta['emotional_tone']}",
                "character_ids": assigned,
                "preview_image": _resolve_preview_image(tmpl, repo_root),
            }
            if tmpl == "business_timeline":
                shot_obj["milestones"] = timeline
            if tmpl in {"business_model_diagram", "comparison_chart", "lessons_takeaway"}:
                shot_obj["items"] = [
                    {"title": "Core Value Driver", "detail": f"Customer demand in {industry}", "value": 92, "accent": True},
                    {"title": "Unit Economics", "detail": "Pricing, cost control & repeat orders", "value": 86},
                    {"title": "Scalable Moat", "detail": "Process discipline & brand trust", "value": 90, "accent": True},
                ]
            shots.append(shot_obj)

        visual_summary = " → ".join(
            f"{s['template'].replace('_', ' ').title()} ({s['label']})" for s in shots
        )
        chapters.append(
            {
                "id": ch_id,
                "order_index": idx,
                "title": f"Chapter {idx} — {nice_name}",
                "narration_display": narration,
                "speech_text": narration,
                "visual_description": visual_summary,
                "target_seconds": per_chapter_sec,
                "lead_in_sec": 0.55,
                "tail_pad_sec": 0.85,
                "emotional_direction": f"{narration_tone}: warm, engaging documentary pacing for {nice_name}.",
                "palette_mode": palette_map.get(slug, "growth_boom"),
                "kind": "commentary" if slug == "business_lessons" or content_nature == "fictional" else "factual",
                "claim_ids": primary_claim_ids if content_nature != "fictional" else [claims[0]["id"]],
                "character_ids": ch_char_ids,
                "story_framework": {
                    "what_happened": f"Explores {nice_name.lower()} in the context of {subject}.",
                    "why_it_happened": f"Driven by customer incentives and operating economics in {industry}.",
                    "decision_made": f"Highlights key strategic choices shaping {subject}.",
                    "business_impact": f"Connects execution choices to measurable resilience and market trust.",
                    "what_next": "Transitions naturally into the next turning point of the documentary.",
                    "viewer_lesson": f"Actionable takeaway for founders studying {industry}.",
                },
                "shots": shots,
                "audio_status": "PENDING",
                "video_status": "PENDING",
            }
        )

    # Ensure total target_seconds lands squarely inside 600–900s for 10–15 min bucket
    if duration_bucket == "10–15 minutes" and chapters:
        total_now = sum(c["target_seconds"] for c in chapters)
        if total_now < 620:
            delta = (700 - total_now) // len(chapters) + 1
            for c in chapters:
                c["target_seconds"] += delta
        elif total_now > 880:
            scale = 760.0 / total_now
            for c in chapters:
                c["target_seconds"] = max(35, int(round(c["target_seconds"] * scale)))

    label_prefix = (
        "[Fictional Story] "
        if content_nature == "fictional"
        else ("[Business Blueprint] " if content_nature == "business_idea_hypothetical" else "")
    )
    doc_title = f"{label_prefix}{subject} — {video_category}"
    hook = chapters[0]["narration_display"][:220] if chapters else topic_prompt

    youtube_meta = {
        "primary_title": f"{subject}: {video_category} ({language} Business Documentary)",
        "alternative_titles": [
            f"{subject} Business Case Study: Strategy, Unit Economics & Lessons",
            f"Inside {subject} — How {industry} Really Works ({language})",
            f"What Every Entrepreneur Should Learn From {subject}",
        ],
        "description_intro": (
            f"{label_prefix}An engaging {language} documentary exploring {topic_prompt or subject} "
            f"with clear business model breakdowns, strategic decisions, and practical lessons."
        ),
        "hashtags": [
            f"#{re.sub(r'[^A-Za-z0-9]', '', subject)[:24] or 'BusinessStory'}",
            "#BusinessDocumentary",
            f"#{language}",
            "#BusinessCaseStudy",
            "#Entrepreneurship",
            "#BusinessStoryStudio",
        ],
        "tags": [
            subject,
            industry,
            video_category,
            f"{subject} business model",
            f"{subject} case study",
            "business documentary hinglish",
            "entrepreneur lessons",
        ],
        "thumbnail": {
            "headlineTop": subject[:28],
            "headlineAccent": video_category[:28],
            "subline": f"{industry} · {country}",
        },
    }

    return {
        "title": doc_title,
        "story_hook": hook,
        "narrative_structure": "nonlinear_documentary",
        "characters": characters,
        "environments": environments,
        "chapters": chapters,
        "youtube_meta": youtube_meta,
    }
