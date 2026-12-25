"""V1.1 Story-driven Casting Agent and character continuity verifier.

Derives an episode-specific cast from the screenplay/episode pack with no
permanent host. Enforces fictional composite labeling, evidence-gated real
person depictions, layered 2D rig specs, expression sheets, and continuity IDs.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any

REQUIRED_RIG_LAYERS = (
    "torso_coat",
    "neck",
    "head_base",
    "hair_or_headwear",
    "eyebrows",
    "eyes_sclera_iris",
    "eyelids",
    "nose",
    "mouth_jaw",
    "left_arm_upper",
    "left_arm_forearm",
    "left_hand",
    "right_arm_upper",
    "right_arm_forearm",
    "right_hand",
    "secondary_wardrobe_prop",
)

STANDARD_EXPRESSIONS = {
    "neutral_attentive": {
        "brow_left_angle": -2,
        "brow_right_angle": 2,
        "brow_lift": 0.0,
        "eye_openness": 0.92,
        "mouth_curve": 0.05,
        "head_tilt_deg": 0.0,
        "intent": "Grounded documentary presence without theatrical exaggeration",
    },
    "focused_work": {
        "brow_left_angle": 5,
        "brow_right_angle": -5,
        "brow_lift": -0.18,
        "eye_openness": 0.84,
        "mouth_curve": -0.04,
        "head_tilt_deg": -2.5,
        "intent": "Concentrated attention on physical craft or analytical work",
    },
    "quiet_curiosity": {
        "brow_left_angle": -5,
        "brow_right_angle": 4,
        "brow_lift": 0.28,
        "eye_openness": 0.98,
        "mouth_curve": 0.12,
        "head_tilt_deg": 3.0,
        "intent": "Subtle discovery and forward-looking curiosity",
    },
    "measured_concern": {
        "brow_left_angle": -7,
        "brow_right_angle": 7,
        "brow_lift": 0.1,
        "eye_openness": 0.88,
        "mouth_curve": -0.16,
        "head_tilt_deg": -1.5,
        "intent": "Restrained strategic tension; illustrative only",
    },
}

# Story-specific art-direction presets keyed by character role/id within an episode.
# Technical rig architecture is shared, while visual identities are distinct per character.
EPISODE_CHARACTER_PRESETS: dict[str, dict[str, Any]] = {
    "mill_worker": {
        "age_range": "34–42",
        "wardrobe": {
            "era_notes": "1860s Finnish industrial mill workwear",
            "garments": [
                "Weathered charcoal-brown wool flat cap",
                "Rolled-sleeve off-white coarse linen work shirt",
                "Muted moss-umber wool waistcoat with brass buttons",
                "Heavy oiled-leather work apron with shoulder straps",
                "Dark wool trousers and sturdy leather work boots",
            ],
            "palette": {
                "skin_base": "#D9A986",
                "skin_shadow": "#AE7957",
                "hair_beard": "#5C4030",
                "shirt": "#DDD2BE",
                "waistcoat": "#4E4537",
                "apron": "#6D472D",
                "cap": "#3B3732",
                "accent_brass": "#C99A52",
                "ink_outline": "#231914",
            },
        },
        "silhouette_spec": {
            "build": "Broad-shouldered practical craftsman silhouette",
            "distinguishing_features": [
                "Sloped tweed work cap",
                "Trimmed 1860s mustache and short sideburns",
                "Rolled sleeves revealing forearms for expressive hand work",
                "Structured leather apron edge providing clear secondary motion",
            ],
            "head_to_body_ratio": 0.185,
        },
        "visual_identity": "Original painterly 2D illustrated Nordic mill worker with warm earth palette, tactile cloth shading, and subtle ink linework.",
        "rig_profile": "humanoid_2d_three_quarter_v1",
    },
    "mobile_engineer": {
        "age_range": "28–36",
        "wardrobe": {
            "era_notes": "Late 1990s–2000s Nordic telecommunications R&D lab",
            "garments": [
                "Slate-blue knit sweater over collared cotton shirt",
                "Practical dark charcoal trousers",
                "ID lanyard without corporate logos",
            ],
            "palette": {
                "skin_base": "#E1B899",
                "skin_shadow": "#BA8C6C",
                "hair_beard": "#3C2F28",
                "shirt": "#E7ECF2",
                "waistcoat": "#3D556E",
                "apron": "#2D3846",
                "cap": "#3C2F28",
                "accent_brass": "#7FA9C9",
                "ink_outline": "#1C232B",
            },
        },
        "silhouette_spec": {
            "build": "Lean studio-bench silhouette with clean contemporary lines",
            "distinguishing_features": [
                "Short parted hair",
                "Folded sweater cuffs at workbench",
                "Subtle silver wristwatch",
            ],
            "head_to_body_ratio": 0.19,
        },
        "visual_identity": "Original painterly 2D illustrated telecom hardware engineer in cool slate-and-amber lab lighting.",
        "rig_profile": "humanoid_2d_three_quarter_v1",
    },
    "strategy_executive": {
        "age_range": "42–50",
        "wardrobe": {
            "era_notes": "2011–2014 European corporate strategy boardroom",
            "garments": [
                "Tailored deep navy wool blazer",
                "Crisp pale-ice collared shirt",
                "Minimalist rectangular eyeglasses",
            ],
            "palette": {
                "skin_base": "#DCB295",
                "skin_shadow": "#B08265",
                "hair_beard": "#4D4F55",
                "shirt": "#E8EEF5",
                "waistcoat": "#24344A",
                "apron": "#1A2535",
                "cap": "#4D4F55",
                "accent_brass": "#92A9C2",
                "ink_outline": "#151D27",
            },
        },
        "silhouette_spec": {
            "build": "Structured tailored shoulders with composed upright posture",
            "distinguishing_features": [
                "Distinctive thin-frame rectangular glasses",
                "Salt-and-pepper swept hair",
                "Crisp blazer lapel silhouette",
            ],
            "head_to_body_ratio": 0.18,
        },
        "visual_identity": "Original painterly 2D illustrated corporate strategist in muted cool daylight with selective warm desk highlights.",
        "rig_profile": "humanoid_2d_three_quarter_v1",
    },
}


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug[:32] or "episode"


def make_continuity_id(episode_title: str, character_id: str, era: str) -> str:
    """Create a deterministic episode-scoped continuity ID (never reused across episodes)."""
    ep_slug = _slugify(episode_title)
    digest = hashlib.sha256(f"{ep_slug}:{character_id}:{era}".encode("utf-8")).hexdigest()[:8]
    return f"{ep_slug}__{character_id}__{digest}"


def build_cast_registry(pack: dict[str, Any]) -> dict[str, Any]:
    """Derive an episode-specific cast registry with rig layers, expressions, and scene assignments."""
    title = pack.get("title", "Untitled Episode")
    sources_by_id = {s["id"]: s for s in pack.get("sources", []) if isinstance(s, dict) and s.get("id")}
    claims_by_id = {c["id"]: c for c in pack.get("claims", []) if isinstance(c, dict) and c.get("id")}
    scenes = pack.get("scenes", [])

    cast_entries: list[dict[str, Any]] = []
    for char in pack.get("characters", []):
        cid = char["id"]
        era = char.get("era", "")
        preset = EPISODE_CHARACTER_PRESETS.get(cid, {})

        assigned_scenes = []
        ref_source_ids: list[str] = []
        for scene in scenes:
            if cid in scene.get("character_ids", []):
                assigned_scenes.append(
                    {
                        "scene_id": scene["id"],
                        "visual_type": scene.get("visual_type"),
                        "narration_mode": scene.get("narration_mode"),
                        "label": scene.get("label"),
                        "character_action": scene.get("direction", {}).get("character_action", ""),
                        "emotional_beat": scene.get("direction", {}).get("emotional_beat", ""),
                    }
                )
                for claim_id in scene.get("claim_ids", []):
                    claim = claims_by_id.get(claim_id, {})
                    for sid in claim.get("source_ids", []):
                        if sid not in ref_source_ids:
                            ref_source_ids.append(sid)

        reference_sources = [
            {
                "id": sid,
                "title": sources_by_id[sid]["title"],
                "publisher": sources_by_id[sid]["publisher"],
                "url": sources_by_id[sid]["url"],
            }
            for sid in ref_source_ids
            if sid in sources_by_id
        ]

        portrayal = char.get("portrayal", "fictional_composite")
        is_fictional = portrayal == "fictional_composite"
        continuity_id = make_continuity_id(title, cid, era)

        entry = {
            "id": cid,
            "continuity_id": continuity_id,
            "episode_scope": _slugify(title),
            "role": char["role"],
            "profession": char.get("profession") or char["role"],
            "period": era,
            "age_range": char.get("age_range") or preset.get("age_range", "30–45"),
            "hairstyle": char.get("hairstyle") or preset.get("hairstyle", "Period-appropriate adult hairstyle"),
            "body_language": char.get("body_language") or preset.get("body_language", "Measured, practical, natural documentary posture"),
            "relationships": char.get("relationships", []),
            "decade_variants": char.get("decade_variants", []),
            "portrayal": portrayal,
            "requires_recreation_label": is_fictional,
            "evidence_approval_status": (
                "illustrative_composite_requires_label"
                if is_fictional
                else "BLOCKED_NEEDS_EVIDENCE_AND_OPERATOR_APPROVAL"
            ),
            "design_brief": char["design_brief"],
            "visual_identity": preset.get("visual_identity", char["design_brief"]),
            "wardrobe": preset.get(
                "wardrobe",
                {
                    "era_notes": f"Period-appropriate attire for {era}",
                    "garments": ["Period outer garment", "Period inner shirt", "Work/period trousers"],
                    "palette": {
                        "skin_base": "#D9A986",
                        "skin_shadow": "#AE7957",
                        "hair_beard": "#4A3A2E",
                        "shirt": "#DDD6C7",
                        "waistcoat": "#4A4A48",
                        "apron": "#5A4636",
                        "cap": "#3B3732",
                        "accent_brass": "#C59B5F",
                        "ink_outline": "#221C18",
                    },
                },
            ),
            "silhouette_spec": preset.get(
                "silhouette_spec",
                {
                    "build": "Distinctive episode-specific illustrated 2D silhouette",
                    "distinguishing_features": [f"Role-specific silhouette for {char['role']}"],
                    "head_to_body_ratio": 0.185,
                },
            ),
            "rig_profile": preset.get("rig_profile", "humanoid_2d_three_quarter_v1"),
            "rig_layers": list(REQUIRED_RIG_LAYERS),
            "expression_sheet": STANDARD_EXPRESSIONS,
            "lip_sync_policy": "disabled_for_offscreen_narration",
            "reference_sources": reference_sources,
            "scene_assignments": assigned_scenes,
        }
        cast_entries.append(entry)

    registry = {
        "schema_version": "v1.1",
        "episode_title": title,
        "episode_scope": _slugify(title),
        "character_policy": pack.get("character_policy"),
        "permanent_host": False,
        "rig_reuse_policy": "Reuse technical 2D rig primitives only; never reuse character visual identities across unrelated episodes.",
        "cast": cast_entries,
    }
    return registry


def validate_cast_continuity(pack: dict[str, Any], registry: dict[str, Any]) -> list[str]:
    """Verify continuity, originality, rig-layer completeness, and recreation compliance."""
    errors: list[str] = []
    if registry.get("permanent_host") is not False:
        errors.append("Permanent host is prohibited; episode-specific cast is required")
    if registry.get("character_policy") != "episode_specific":
        errors.append("Cast registry character_policy must be episode_specific")

    cast = registry.get("cast", [])
    if not isinstance(cast, list) or not cast:
        errors.append("Cast registry must include at least one episode-specific character")
        return errors

    seen_ids: set[str] = set()
    seen_continuity: set[str] = set()
    seen_silhouettes: set[str] = set()

    for member in cast:
        cid = member.get("id")
        cont_id = member.get("continuity_id")
        if not cid or cid in seen_ids:
            errors.append(f"Missing or duplicate cast id: {cid}")
        else:
            seen_ids.add(cid)

        if not cont_id or cont_id in seen_continuity:
            errors.append(f"Missing or duplicate continuity_id: {cont_id}")
        else:
            seen_continuity.add(cont_id)

        if member.get("episode_scope") != registry.get("episode_scope"):
            errors.append(f"Character {cid} continuity scope does not match episode")

        if member.get("portrayal") != "fictional_composite":
            if member.get("evidence_approval_status") != "approved_with_evidence":
                errors.append(
                    f"Real-person portrayal {cid} requires evidence-based operator approval"
                )

        layers = set(member.get("rig_layers", []))
        missing_layers = [layer for layer in REQUIRED_RIG_LAYERS if layer not in layers]
        if missing_layers:
            errors.append(f"Character {cid} missing independent 2D rig layers: {', '.join(missing_layers)}")

        expressions = member.get("expression_sheet", {})
        if not isinstance(expressions, dict) or len(expressions) < 3:
            errors.append(f"Character {cid} requires an expression sheet with at least 3 expressions")

        silhouette_key = f"{member.get('period')}|{member.get('visual_identity')}"
        if silhouette_key in seen_silhouettes:
            errors.append(f"Duplicate visual identity detected in cast: {cid}")
        seen_silhouettes.add(silhouette_key)

        for assignment in member.get("scene_assignments", []):
            if member.get("requires_recreation_label") and assignment.get("label") != "Illustrative recreation":
                errors.append(
                    f"Scene {assignment.get('scene_id')} featuring fictional composite {cid} must carry 'Illustrative recreation' label"
                )
            if assignment.get("narration_mode") == "offscreen" and member.get("lip_sync_policy") != "disabled_for_offscreen_narration":
                errors.append(f"Character {cid} must not force lip-sync during offscreen narration")

    # Cross-check every scene character_id against cast registry
    for scene in pack.get("scenes", []):
        for cid in scene.get("character_ids", []):
            if cid not in seen_ids:
                errors.append(f"Scene {scene.get('id')} references character not in cast registry: {cid}")

    return errors
