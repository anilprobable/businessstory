"""Extensible Animation Style & Future V1.5 Cinematic Animation Provider Interfaces.

Prepares clean contracts for BusinessStory V1.5 (Remotion + FFmpeg + ComfyUI +
open-weight image generation + reference-image character consistency + optional
Blender / local image-to-video) WITHOUT downloading large models or replacing the
existing V1.3.1 Nokia production renderer.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AnimationStyleDescriptor:
    style_id: str
    display_name: str
    available_now: bool
    badge_label: str
    engine_backend: str
    description: str
    preserves_nokia_renderer: bool = True


@dataclass(frozen=True)
class AnimationEngineInterfaceSpec:
    engine_id: str
    name: str
    phase: str
    status: str
    capabilities: tuple[str, ...]
    requirements: str


ANIMATION_STYLES: tuple[AnimationStyleDescriptor, ...] = (
    AnimationStyleDescriptor(
        style_id="classic_documentary",
        display_name="Classic documentary — existing engine",
        available_now=True,
        badge_label="ACTIVE · V1.3.1",
        engine_backend="Remotion + FFmpeg (16 Reusable Painterly 2D Templates)",
        description="Proven V1.3.1 documentary engine used by Nokia production: painterly 2D backdrops, 2-bone IK rigs, timelines, diagrams, and verified evidence cards.",
    ),
    AnimationStyleDescriptor(
        style_id="cinematic_2d_illustrated",
        display_name="Cinematic 2D illustrated storytelling",
        available_now=True,
        badge_label="ACTIVE · ENHANCED 2D",
        engine_backend="Remotion Painterly 2D + Dynamic Story-Specific Cast & Lighting",
        description="Expressive story-specific characters (front/side/3-quarter views), illustrated historical environments, layered parallax, and dramatic lighting.",
    ),
    AnimationStyleDescriptor(
        style_id="motion_graphics",
        display_name="Motion graphics (Coming Soon)",
        available_now=False,
        badge_label="COMING SOON · V1.5",
        engine_backend="Remotion Advanced Typography & Data-Driven Infographics",
        description="High-tempo kinetic typography, financial flow diagrams, and editorial charts.",
    ),
    AnimationStyleDescriptor(
        style_id="business_whiteboard",
        display_name="Business whiteboard explanation (Coming Soon)",
        available_now=False,
        badge_label="COMING SOON · V1.5",
        engine_backend="Procedural SVG Hand-Drawn Business Sketch Compositor",
        description="Step-by-step illustrated unit economics and business-model whiteboard breakdowns.",
    ),
    AnimationStyleDescriptor(
        style_id="cinematic_hybrid",
        display_name="Cinematic hybrid animation (Coming Soon)",
        available_now=False,
        badge_label="COMING SOON · V1.5",
        engine_backend="ComfyUI + Reference-Image Consistency + Remotion + Optional Blender/I2V",
        description="Full V1.5 illustrated animated documentary combining consistent story characters, animated backgrounds, walking/sitting gestures, and cinematic camera motion.",
    ),
    AnimationStyleDescriptor(
        style_id="custom_style",
        display_name="Custom animation style (Coming Soon)",
        available_now=False,
        badge_label="COMING SOON · V1.5",
        engine_backend="Operator-Defined Visual Style & Pipeline Preset",
        description="Upload custom color palettes, illustration style guides, and scene motion rules.",
    ),
)

FUTURE_V15_ENGINE_INTERFACES: tuple[AnimationEngineInterfaceSpec, ...] = (
    AnimationEngineInterfaceSpec(
        engine_id="remotion_ffmpeg_v131",
        name="Remotion + FFmpeg Compositor",
        phase="V1.3.1 Active",
        status="ACTIVE",
        capabilities=(
            "16 painterly 2D templates",
            "Layered parallax & camera pans",
            "Business diagrams & timelines",
            "Audio sidechain ducking & 1080p MP4 assembly",
        ),
        requirements="Node.js 22 + Chromium + FFmpeg (already integrated).",
    ),
    AnimationEngineInterfaceSpec(
        engine_id="comfyui_illustrated_2d",
        name="ComfyUI + Open-Weight Image Generation",
        phase="V1.5 Planned",
        status="INTERFACE_READY",
        capabilities=(
            "Custom story environments (shops, tea stalls, factories, offices, markets, streets)",
            "Reference-image character identity consistency (front, side, 3/4 views)",
            "Age, clothing & facial expression variants per chapter",
        ),
        requirements="Approved local GPU worker (12+ GB VRAM) — no large models downloaded in V1.4.1.",
    ),
    AnimationEngineInterfaceSpec(
        engine_id="blender_2d_grease_rig",
        name="Optional Blender 2D / Rigged Motion Module",
        phase="V1.5 Planned",
        status="INTERFACE_READY",
        capabilities=(
            "Natural walking, sitting & expressive gesture loops",
            "Multi-plane cinematic camera push-ins & depth lighting",
        ),
        requirements="Optional local Blender worker; not required for V1.3.1 / V1.4.1.",
    ),
    AnimationEngineInterfaceSpec(
        engine_id="local_i2v_motion",
        name="Optional Local Image-to-Video (I2V) Shots",
        phase="V1.5 Planned",
        status="INTERFACE_READY",
        capabilities=(
            "Subtle environmental motion (steam, traffic, rain, crowd depth)",
            "Selective hero-shot animation for opening hooks & dramatic peaks",
        ),
        requirements="Explicit operator approval required before downloading weights.",
    ),
)


def list_animation_styles() -> list[AnimationStyleDescriptor]:
    return list(ANIMATION_STYLES)


def is_style_implemented(display_name: str) -> bool:
    for item in ANIMATION_STYLES:
        if item.display_name == display_name:
            return item.available_now
    return display_name == "Cinematic 2D Storytelling (Story-Specific Cast)"


def build_v15_scene_contract(shot: dict[str, Any], characters: list[dict[str, Any]]) -> dict[str, Any]:
    """Produce a standardized V1.5-ready animation contract for any storyboard shot."""
    assigned_chars = [c for c in characters if c["id"] in shot.get("character_ids", [])]
    return {
        "schema": "businessstory.animation.v1.5-draft",
        "shot_id": shot.get("id", ""),
        "active_v131_template": shot.get("template", "business_model_diagram"),
        "environment": shot.get("environment", ""),
        "camera_movement": shot.get("camera_angle", ""),
        "lighting": shot.get("lighting", ""),
        "motion_directives": {
            "character_action": shot.get("character_action", ""),
            "animation_instruction": shot.get("animation_instruction", "Layered 2D parallax + natural gesture timing"),
            "emotional_tone": shot.get("emotional_tone", ""),
        },
        "character_consistency_refs": [
            {
                "id": c["id"],
                "role": c["role"],
                "views": c.get("views", ["front", "three_quarter", "side"]),
                "expressions": c.get("expressions", ["focused", "curious"]),
                "design_brief": c.get("design_brief", ""),
            }
            for c in assigned_chars
        ],
    }
