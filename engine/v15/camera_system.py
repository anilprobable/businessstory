"""Reusable Cinematic Camera System & Shot Variety Validator (Section 10).

Supports 8 framing angles and 7 cinematic camera movements. Explicitly prevents
repetitive identical zoom effects across consecutive shots.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from engine.v15.schemas import SUPPORTED_CAMERA_ANGLES, SUPPORTED_CAMERA_MOVEMENTS


@dataclass(frozen=True)
class CameraKeyframePreset:
    movement: str
    start_scale: float
    end_scale: float
    start_x_pct: float
    end_x_pct: float
    start_y_pct: float
    end_y_pct: float
    parallax_strength: float
    focus_rack: bool = False
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


CAMERA_MOVEMENT_PRESETS: dict[str, CameraKeyframePreset] = {
    "slow_pan": CameraKeyframePreset("slow_pan", 1.12, 1.14, -3.5, 3.5, 0.0, -0.4, 1.35, False, "Cinematic horizontal reveal across town or workshop"),
    "tracking_shot": CameraKeyframePreset("tracking_shot", 1.10, 1.16, -2.8, 2.6, 0.5, -0.8, 1.50, False, "Lateral camera track following character or mechanical work"),
    "push_in": CameraKeyframePreset("push_in", 1.02, 1.14, 0.0, 0.0, 0.8, -0.6, 1.25, True, "Emotional slow push toward character face or pivotal object"),
    "pull_out": CameraKeyframePreset("pull_out", 1.18, 1.02, 0.6, 0.0, -0.6, 0.0, 1.40, False, "Expansive pull-out revealing full workshop scale and progress"),
    "tilt": CameraKeyframePreset("tilt", 1.12, 1.13, 0.0, 0.0, 3.0, -2.5, 1.20, False, "Vertical reveal from hands/tools upward to character expression"),
    "layered_parallax": CameraKeyframePreset("layered_parallax", 1.06, 1.13, -1.8, 2.0, 0.4, -0.5, 1.65, False, "Multi-plane 2.5D depth separation across foreground, midground, and sky"),
    "focus_transition": CameraKeyframePreset("focus_transition", 1.05, 1.11, -0.8, 1.0, 0.0, 0.0, 1.30, True, "Rack focus shifting viewer attention between object/prop and facial reaction"),
}


def get_camera_preset(movement: str) -> CameraKeyframePreset:
    if movement not in CAMERA_MOVEMENT_PRESETS:
        raise ValueError(f"Unsupported camera movement: {movement}. Allowed: {', '.join(SUPPORTED_CAMERA_MOVEMENTS)}")
    return CAMERA_MOVEMENT_PRESETS[movement]


def validate_camera_plan(shots: list[dict[str, Any]]) -> list[str]:
    """Validate camera framing variety and prevent repetitive identical zooms."""
    errors: list[str] = []
    if not shots:
        return ["Storyboard has no shots to validate camera plan."]

    angles_seen: set[str] = set()
    movements_seen: set[str] = set()
    prev_pair: tuple[str, str] | None = None

    for shot in shots:
        sid = shot.get("shot_id", "unknown")
        angle = shot.get("camera_angle", "")
        move = shot.get("camera_movement", "")
        if angle not in SUPPORTED_CAMERA_ANGLES:
            errors.append(f"Shot '{sid}' has unsupported camera_angle '{angle}'.")
        else:
            angles_seen.add(angle)
        if move not in SUPPORTED_CAMERA_MOVEMENTS:
            errors.append(f"Shot '{sid}' has unsupported camera_movement '{move}'.")
        else:
            movements_seen.add(move)
        pair = (angle, move)
        if prev_pair is not None and pair == prev_pair:
            errors.append(f"Shot '{sid}' repeats identical camera angle + movement ({pair}) from the previous shot.")
        prev_pair = pair

    if len(shots) >= 6:
        if len(angles_seen) < 4:
            errors.append(f"Need at least 4 distinct camera angles across {len(shots)} shots; found {len(angles_seen)}.")
        if len(movements_seen) < 4:
            errors.append(f"Need at least 4 distinct camera movements (avoid identical zoom on every scene); found {len(movements_seen)}.")

    return errors
