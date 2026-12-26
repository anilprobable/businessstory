"""Typed domain models for BusinessStory AI Studio V1.4."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class ProductionState(str, Enum):
    DRAFT = "DRAFT"
    QUEUED = "QUEUED"
    RESEARCHING = "RESEARCHING"
    SCRIPT_READY = "SCRIPT_READY"
    GENERATING_AUDIO = "GENERATING_AUDIO"
    RENDERING = "RENDERING"
    PAUSED_QUOTA = "PAUSED_QUOTA"
    PAUSED_BUDGET = "PAUSED_BUDGET"
    FAILED = "FAILED"
    READY_FOR_MANUAL_REVIEW = "READY_FOR_MANUAL_REVIEW"
    COMPLETED = "COMPLETED"


ALL_PRODUCTION_STATES: tuple[str, ...] = tuple(s.value for s in ProductionState)

ACTIVE_PRODUCTION_STATES: frozenset[str] = frozenset(
    {
        ProductionState.QUEUED.value,
        ProductionState.RESEARCHING.value,
        ProductionState.GENERATING_AUDIO.value,
        ProductionState.RENDERING.value,
    }
)

PAUSED_STATES: frozenset[str] = frozenset(
    {
        ProductionState.PAUSED_QUOTA.value,
        ProductionState.PAUSED_BUDGET.value,
    }
)

PIPELINE_STAGES: tuple[dict[str, str], ...] = (
    {"key": "research", "number": "1", "label": "Research", "detail": "17-dimension business & historical investigation"},
    {"key": "evidence_verification", "number": "2", "label": "Evidence Verification", "detail": "Official filings, annual reports & source mapping"},
    {"key": "screenplay", "number": "3", "label": "Screenplay", "detail": "Natural Hinglish chapters, story arc & captions"},
    {"key": "narration", "number": "4", "label": "Narration", "detail": "Approved Achird Gemini TTS chapter synthesis"},
    {"key": "cast_environment", "number": "5", "label": "Character & Environment Prep", "detail": "Story-specific 2D cast & historical era palettes"},
    {"key": "animation", "number": "6", "label": "Animation", "detail": "Cinematic 2D Remotion shot choreography"},
    {"key": "chapter_rendering", "number": "7", "label": "Chapter Rendering", "detail": "Per-chapter 1080p MP4 rendering & checkpointing"},
    {"key": "final_assembly", "number": "8", "label": "Final Video Assembly", "detail": "FFmpeg concat, audio ducking & subtitle sync"},
    {"key": "quality_verification", "number": "9", "label": "Quality Verification", "detail": "FFprobe, loudness & blank-frame QC audit"},
    {"key": "ready_for_review", "number": "10", "label": "Ready for Review", "detail": "Deliverables ZIP ready for human approval"},
)

CHAPTER_LIBRARY: tuple[dict[str, Any], ...] = (
    {"slug": "founder_background", "title": "Founder Background", "required": False, "default_selected": True, "is_downfall": False, "description": "Early life, craft, and worldview of the founders."},
    {"slug": "business_origins", "title": "Business Origins", "required": True, "default_selected": True, "is_downfall": False, "description": "How the company started from scratch and spotted its opening."},
    {"slug": "initial_challenges", "title": "Initial Challenges", "required": False, "default_selected": True, "is_downfall": False, "description": "Early constraints, capital hurdles, and first survival tests."},
    {"slug": "business_model", "title": "Business Model", "required": True, "default_selected": True, "is_downfall": False, "description": "How the business created value, priced products, and scaled operations."},
    {"slug": "innovation", "title": "Innovation", "required": False, "default_selected": True, "is_downfall": False, "description": "Product, process, or ecosystem breakthroughs that differentiated the brand."},
    {"slug": "strategic_decisions", "title": "Strategic Decisions", "required": True, "default_selected": True, "is_downfall": False, "description": "High-stakes pivots, bets, and trade-offs explained with causal reasoning."},
    {"slug": "growth", "title": "Growth", "required": False, "default_selected": True, "is_downfall": False, "description": "Distribution scale, operational execution, and market expansion."},
    {"slug": "competition", "title": "Competition", "required": False, "default_selected": True, "is_downfall": False, "description": "Rivals, market shifts, and competitive dynamics."},
    {"slug": "business_boom", "title": "Business Boom", "required": False, "default_selected": True, "is_downfall": False, "description": "Peak leadership era and household brand trust."},
    {"slug": "downfall", "title": "Downfall (Optional — Only if Historically Applicable)", "required": False, "default_selected": False, "is_downfall": True, "description": "Include only when verified public history supports a major decline or exit."},
    {"slug": "reinvention", "title": "Reinvention", "required": False, "default_selected": True, "is_downfall": False, "description": "How the company pivoted or modernized around durable core strengths."},
    {"slug": "current_position", "title": "Current Business Position", "required": True, "default_selected": True, "is_downfall": False, "description": "Verified present-day operations, scale, and industry role."},
    {"slug": "business_lessons", "title": "Business Lessons", "required": True, "default_selected": True, "is_downfall": False, "description": "Practical takeaways for entrepreneurs, students, and builders."},
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class SourceItem:
    id: str
    title: str
    publisher: str
    url: str


@dataclass
class ClaimItem:
    id: str
    statement: str
    evidence_note: str
    classification: str = "verified_fact"
    source_ids: list[str] = field(default_factory=list)


@dataclass
class CharacterProfile:
    id: str
    role: str
    profession: str
    era: str
    age_range: str
    hairstyle: str
    body_language: str
    design_brief: str
    portrayal: str = "fictional_composite"


@dataclass
class ShotItem:
    id: str
    template: str
    weight: float = 1.0
    label: str = "Illustrative recreation"
    year_tag: str = ""
    headline: str = ""
    subheadline: str = ""
    environment: str = ""
    camera_angle: str = ""
    lighting: str = ""
    character_action: str = ""
    emotional_tone: str = ""
    character_ids: list[str] = field(default_factory=list)
    preview_image: str = ""


@dataclass
class ChapterItem:
    id: str
    order_index: int
    title: str
    narration_display: str
    visual_description: str
    target_seconds: int = 72
    emotional_direction: str = ""
    palette_mode: str = "growth_boom"
    kind: str = "factual"
    claim_ids: list[str] = field(default_factory=list)
    character_ids: list[str] = field(default_factory=list)
    story_framework: dict[str, str] = field(default_factory=dict)
    shots: list[dict[str, Any]] = field(default_factory=list)
    audio_status: str = "PENDING"
    video_status: str = "PENDING"
    audio_sha256: str = ""
    video_sha256: str = ""
    measured_duration_sec: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RecoveryCheckpoint:
    run_id: str
    status: str
    completed_audio_chapters: list[str] = field(default_factory=list)
    completed_video_chapters: list[str] = field(default_factory=list)
    remaining_chapters: list[str] = field(default_factory=list)
    pause_reason: str = ""
    last_api_error: str = ""
    earliest_retry_utc: str = ""
    earliest_retry_ist: str = ""
    artifact_name: str = "v131-recovery-state"
    updated_at: str = field(default_factory=utc_now_iso)
    is_demo_data: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ProductionJob:
    job_id: str
    project_id: str
    status: str
    production_mode: str = "RESUME"
    workflow_run_id: str = ""
    workflow_url: str = ""
    current_stage: str = "research"
    stage_statuses: dict[str, str] = field(default_factory=dict)
    max_new_tts_requests: int = 5
    new_tts_requests_made: int = 0
    cache_hits: int = 0
    force_regenerate_audio: bool = False
    force_regenerate_video: bool = False
    error_message: str = ""
    technical_log: str = ""
    idempotency_key: str = ""
    started_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    is_demo_data: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QuotaSnapshot:
    tts_model: str
    approved_voice: str
    configured_per_run_budget: int
    free_tier_daily_limit_estimate: int
    confirmed_requests_used: int
    estimated_remaining_today: int | None
    cache_hits: int
    quota_exhausted: bool
    quota_message: str
    recommended_retry_utc: str
    recommended_retry_ist: str
    paid_api_cost_usd: float = 0.0
    paid_api_enabled: bool = False
    github_actions_minutes_used: int | None = None
    github_actions_status_note: str = "Live GitHub Actions billing minutes require Production Mode with org/user billing scope."
    usage_source: str = "DEMO_SNAPSHOT"
    live_quota_verified: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DeliverableItem:
    key: str
    label: str
    category: str
    filename: str
    available: bool
    source_note: str
    local_path: str = ""
    size_label: str = ""
    requires_auth: bool = False
    content_preview: str = ""


@dataclass
class DocumentaryProject:
    project_id: str
    company: str
    industry: str
    country: str
    title: str
    status: str = ProductionState.DRAFT.value
    language: str = "Hinglish"
    duration_bucket: str = "10–15 minutes"
    research_depth: str = "Deep Evidence-First (17 Dimensions — Recommended)"
    narration_style: str = "Conversational Male Indian Storyteller (Achird — Approved)"
    animation_style: str = "Cinematic 2D Storytelling (Story-Specific Cast)"
    resolution: str = "1080p Full HD (1920×1080)"
    zero_paid_api: bool = True
    has_decline: bool = False
    background_notes: str = ""
    research_instructions: str = ""
    approved_voice: str = "Achird"
    approved_tts_model: str = "gemini-2.5-flash-preview-tts"
    screenplay_approved: bool = False
    narration_approved: bool = False
    episode_pack_path: str = ""
    thumbnail_path: str = ""
    channel_profile: str = "businessstory_main"
    narration_batching_strategy: str = "per_chapter_v131"
    owner_id: str = "local_creator"
    is_demo_data: bool = True
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    youtube_meta: dict[str, Any] = field(default_factory=dict)
    sources: list[dict[str, Any]] = field(default_factory=list)
    claims: list[dict[str, Any]] = field(default_factory=list)
    characters: list[dict[str, Any]] = field(default_factory=list)
    chapters: list[dict[str, Any]] = field(default_factory=list)
    recovery: dict[str, Any] = field(default_factory=dict)

    @property
    def total_estimated_seconds(self) -> int:
        return sum(int(ch.get("target_seconds", 60)) for ch in self.chapters)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class UserSession:
    username: str
    role: str  # "viewer" | "creator" | "operator"
    authenticated: bool
    mode: str
    can_trigger_production: bool = False
    can_download_private_artifacts: bool = False
