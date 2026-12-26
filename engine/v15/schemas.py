"""Typed domain schemas for BusinessStory AI Studio V1.5 Cinematic 2D Animation Engine."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

SUPPORTED_EXPRESSIONS: tuple[str, ...] = (
    "neutral",
    "happy",
    "worried",
    "angry",
    "surprised",
    "confident",
    "disappointed",
    "determined",
    "thoughtful",
    "excited",
)

SUPPORTED_CHARACTER_VIEWS_AND_POSES: tuple[str, ...] = (
    "front_view",
    "side_view",
    "three_quarter_view",
    "full_body",
    "close_up",
    "sitting_pose",
    "standing_pose",
    "walking_pose",
)

SUPPORTED_ENVIRONMENT_TYPES: tuple[str, ...] = (
    "roadside_shop",
    "tea_stall",
    "petrol_pump",
    "small_manufacturing_workshop",
    "retail_store",
    "restaurant",
    "traditional_market",
    "corporate_office",
    "boardroom",
    "industrial_factory",
    "warehouse",
    "research_laboratory",
    "home",
    "street",
    "village",
    "indian_city",
    "international_city",
    "transportation_facility",
    "historical_business_location",
)

SUPPORTED_CAMERA_ANGLES: tuple[str, ...] = (
    "wide_establishing",
    "medium_shot",
    "close_up",
    "extreme_close_up",
    "over_the_shoulder",
    "pov",
    "low_angle",
    "high_angle",
)

SUPPORTED_CAMERA_MOVEMENTS: tuple[str, ...] = (
    "tracking_shot",
    "push_in",
    "pull_out",
    "slow_pan",
    "tilt",
    "layered_parallax",
    "focus_transition",
)

SUPPORTED_HYBRID_PROVIDERS: tuple[str, ...] = (
    "engine_a_layered_25d",
    "engine_b_rigged_2d",
    "engine_c_ai_i2v",
)

SUPPORTED_TRANSITIONS: tuple[str, ...] = (
    "cross_dissolve",
    "fade_from_black",
    "fade_to_black",
    "dip_to_warm_light",
    "match_cut",
    "soft_wipe",
)

QUALITY_PROFILES: tuple[str, ...] = (
    "fast_preview",
    "standard_cinematic",
    "high_quality_cinematic",
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class CharacterBibleEntry:
    character_id: str
    name: str
    role: str
    story_context: str
    age: str
    geography: str
    historical_period: str
    profession: str
    economic_background: str
    personality: str
    emotional_arc: str
    description: str
    face_reference: str
    hairstyle: str
    body_proportions: str
    skin_tone: str
    clothing: str
    accessories: list[str] = field(default_factory=list)
    color_palette: dict[str, str] = field(default_factory=dict)
    expressions: list[str] = field(default_factory=lambda: list(SUPPORTED_EXPRESSIONS))
    views_and_poses: list[str] = field(default_factory=lambda: list(SUPPORTED_CHARACTER_VIEWS_AND_POSES))
    age_progression: list[dict[str, str]] = field(default_factory=list)
    clothing_variants: list[dict[str, str]] = field(default_factory=list)
    reference_sheet_path: str = ""
    continuity_hash: str = ""
    approved: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SceneEnvironmentSpec:
    environment_id: str
    name: str
    environment_type: str
    historical_period: str
    geography: str
    atmosphere: str
    lighting_palette: dict[str, str] = field(default_factory=dict)
    props: list[str] = field(default_factory=list)
    machinery_or_furniture: list[str] = field(default_factory=list)
    business_activities: list[str] = field(default_factory=list)
    camera_views: list[str] = field(default_factory=lambda: ["wide_establishing", "medium_interior", "detail_closeup"])
    asset_path: str = ""
    foreground_layer_path: str = ""
    depth_map_path: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SceneBible:
    project_id: str
    visual_style: str = "Semi-Realistic Cinematic 2D — V1.5"
    color_script: dict[str, str] = field(default_factory=dict)
    environments: list[SceneEnvironmentSpec] = field(default_factory=list)
    continuity_rules: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class StoryboardShot:
    shot_id: str
    chapter_id: str
    narration_segment: str
    duration_seconds: float
    scene_description: str
    location: str
    environment_id: str
    characters_involved: list[str]
    character_actions: str
    emotional_context: str
    facial_expressions: dict[str, str]
    clothing: dict[str, str]
    historical_period: str
    background_details: str
    props: list[str]
    lighting_conditions: str
    camera_angle: str
    camera_movement: str
    environmental_movement: str
    animation_provider: str
    transition_type: str
    source_references: list[str] = field(default_factory=list)
    content_label: str = "Illustrative fictional story"
    asset_image_path: str = ""
    secondary_image_path: str = ""
    prop_interaction: str = ""
    character_interaction: str = ""
    approved: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AudioDesignCue:
    shot_id: str
    start_sec: float
    end_sec: float
    ambience_type: str  # morning_town | workshop_machinery | quiet_office | market_street | triumphant_pad
    sfx_events: list[str] = field(default_factory=list)
    music_mood: str = "subtle_documentary_pad"
    narration_dominant: bool = True
    license_attribution: str = "Original procedural FFmpeg synthesis (0 copyrighted audio)"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class V15ProjectConfig:
    project_id: str
    title: str
    topic_prompt: str
    content_nature: str = "fictional_illustrative"  # factual_verified | business_idea_hypothetical | fictional_illustrative
    language: str = "Hinglish"
    width: int = 1920
    height: int = 1080
    fps: int = 30
    target_duration_seconds: float = 60.0
    quality_profile: str = "standard_cinematic"
    animation_style: str = "Semi-Realistic Cinematic 2D — V1.5"
    zero_paid_api: bool = True
    tts_provider: str = "prototype_silent_ambient"
    approved_voice: str = "Achird"
    publish_enabled: bool = False
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
