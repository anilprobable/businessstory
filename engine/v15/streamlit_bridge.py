"""Documented Streamlit Creator Dashboard V1.4.1 -> V1.5 Integration Contract (Section 20).

Provides a clean, versioned Python & JSON interface so the Streamlit dashboard can
connect to V1.5 later without modifying the V1.4.1 feature branch today.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from engine.v15.hardware import inspect_hardware_and_environment
from engine.v15.models_catalog import MODEL_AND_TOOL_CATALOG, recommend_minimum_stack
from engine.v15.schemas import QUALITY_PROFILES


@dataclass(frozen=True)
class StreamlitV15OptionSchema:
    animation_style_id: str = "semi_realistic_cinematic_2d_v15"
    animation_style_label: str = "Semi-Realistic Cinematic 2D — V1.5"
    quality_profiles: tuple[str, ...] = QUALITY_PROFILES
    supported_dashboard_actions: tuple[str, ...] = (
        "create_v15_storyboard",
        "preview_character_bible",
        "approve_character",
        "preview_environment_backgrounds",
        "preview_storyboard_scenes",
        "regenerate_single_scene",
        "approve_voice_profile",
        "render_60s_preview",
        "render_full_production_after_approval",
        "pause_and_resume_scene_recovery",
        "export_final_mp4",
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def get_streamlit_v15_capabilities() -> dict[str, Any]:
    """Return a clean JSON-serializable capability payload for future Streamlit integration."""
    hw = inspect_hardware_and_environment()
    return {
        "schema_version": "v1.5.0-bridge",
        "ui_options": StreamlitV15OptionSchema().to_dict(),
        "hardware_profile": hw.to_dict(),
        "minimum_recommended_stack": recommend_minimum_stack(hw.execution_profile),
        "model_catalog": [m.to_dict() for m in MODEL_AND_TOOL_CATALOG],
        "zero_paid_api_default": True,
        "full_doc_generation_locked_until_prototype_approved": True,
    }
