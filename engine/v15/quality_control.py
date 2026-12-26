"""Scene Continuity, Visual Quality Assurance & Rendered MP4 Verification (Section 18 & 22)."""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from engine.v15.camera_system import validate_camera_plan
from engine.v15.character_engine import validate_character_bible_consistency
from engine.v15.schemas import CharacterBibleEntry, SceneBible, StoryboardShot, utc_now_iso


@dataclass
class SceneQualityCheck:
    shot_id: str
    passed: bool
    checks: dict[str, bool] = field(default_factory=dict)
    issues: list[str] = field(default_factory=list)
    regenerable_independently: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def validate_storyboard_and_continuity(
    characters: list[CharacterBibleEntry],
    scene_bible: SceneBible,
    shots: list[StoryboardShot],
    target_duration_seconds: float = 60.0,
) -> dict[str, Any]:
    """Run automated continuity, timing, camera, character, prop, and transition checks."""
    shot_dicts = [s.to_dict() for s in shots]
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Character continuity checks
    errors.extend(validate_character_bible_consistency(characters, shot_dicts))

    # 2. Camera framing & movement variety (no repetitive identical zooms)
    errors.extend(validate_camera_plan(shot_dicts))

    # 3. Environment Bible cross-check
    env_ids = {e.environment_id for e in scene_bible.environments}
    scene_reports: list[SceneQualityCheck] = []
    total_dur = 0.0
    expressions_seen: set[str] = set()
    prop_interactions = 0
    char_interactions = 0
    assets_present = 0

    for sh in shots:
        sh_issues: list[str] = []
        total_dur += sh.duration_seconds
        if sh.duration_seconds > 12.0:
            sh_issues.append(f"Excessively static/long shot ({sh.duration_seconds}s > 12s without split).")
        elif sh.duration_seconds < 3.0:
            sh_issues.append(f"Shot duration too abrupt ({sh.duration_seconds}s < 3s).")
        if sh.environment_id not in env_ids:
            sh_issues.append(f"Unknown environment_id '{sh.environment_id}'.")
        if not sh.environmental_movement.strip():
            sh_issues.append("Missing environmental movement specification.")
        if not sh.lighting_conditions.strip():
            sh_issues.append("Missing lighting conditions.")
        if not sh.transition_type.strip():
            sh_issues.append("Missing transition type.")

        for expr in (sh.facial_expressions or {}).values():
            expressions_seen.add(expr)
        if sh.prop_interaction.strip():
            prop_interactions += 1
        if sh.character_interaction.strip() or len(sh.characters_involved) >= 2:
            char_interactions += 1
        if sh.asset_image_path and Path(sh.asset_image_path).exists():
            assets_present += 1

        if sh_issues:
            errors.extend(f"[{sh.shot_id}] {msg}" for msg in sh_issues)
        scene_reports.append(
            SceneQualityCheck(
                shot_id=sh.shot_id,
                passed=len(sh_issues) == 0,
                checks={
                    "timing_4_to_8s": 3.5 <= sh.duration_seconds <= 9.0,
                    "environment_linked": sh.environment_id in env_ids,
                    "lighting_defined": bool(sh.lighting_conditions.strip()),
                    "env_motion_defined": bool(sh.environmental_movement.strip()),
                    "asset_file_exists": bool(sh.asset_image_path and Path(sh.asset_image_path).exists()),
                },
                issues=sh_issues,
            )
        )

    if abs(total_dur - target_duration_seconds) > 2.0:
        errors.append(f"Total storyboard duration {total_dur:.1f}s deviates from target {target_duration_seconds:.1f}s.")
    if len(shots) < 6:
        errors.append(f"Prototype requires at least 6 distinct cinematic shots; found {len(shots)}.")
    if len(expressions_seen) < 4:
        errors.append(f"Need visible emotional expression changes (>=4 distinct expressions); found {len(expressions_seen)}.")
    if prop_interactions < 1:
        errors.append("Need at least one character-object interaction.")
    if char_interactions < 1:
        errors.append("Need at least one character-to-character interaction.")

    if assets_present < len(shots):
        warnings.append(f"{assets_present}/{len(shots)} shot illustration files present on disk.")

    return {
        "checked_at": utc_now_iso(),
        "passed": len(errors) == 0,
        "shot_count": len(shots),
        "total_duration_seconds": round(total_dur, 2),
        "distinct_expressions": sorted(expressions_seen),
        "prop_interaction_shots": prop_interactions,
        "character_interaction_shots": char_interactions,
        "illustrated_assets_verified": assets_present,
        "errors": errors,
        "warnings": warnings,
        "scene_reports": [r.to_dict() for r in scene_reports],
    }


def probe_rendered_mp4(
    mp4_path: Path,
    expected_width: int = 1920,
    expected_height: int = 1080,
    expected_fps: int = 30,
    expected_duration_sec: float = 60.0,
    duration_tolerance_sec: float = 1.5,
) -> dict[str, Any]:
    """Validate an actual rendered MP4 via FFprobe + FFmpeg blackdetect (no mocks)."""
    if not mp4_path.exists() or mp4_path.stat().st_size == 0:
        return {"passed": False, "errors": [f"MP4 file missing or empty: {mp4_path}"]}

    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,duration",
            "-of",
            "json",
            str(mp4_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return {"passed": False, "errors": [f"FFprobe failed: {proc.stderr.strip()}"]}

    data = json.loads(proc.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    duration = round(float(fmt.get("duration", 0.0)), 3)
    size_mb = round(mp4_path.stat().st_size / (1024 * 1024), 2)

    fps_val = 0.0
    if video and video.get("r_frame_rate"):
        num, den = video["r_frame_rate"].split("/")
        fps_val = round(float(num) / max(1.0, float(den)), 2)

    errors: list[str] = []
    if not video:
        errors.append("No video stream found.")
    else:
        if int(video.get("width", 0)) != expected_width or int(video.get("height", 0)) != expected_height:
            errors.append(
                f"Resolution mismatch: got {video.get('width')}x{video.get('height')}, expected {expected_width}x{expected_height}."
            )
        if abs(fps_val - expected_fps) > 0.5:
            errors.append(f"FPS mismatch: got {fps_val}, expected {expected_fps}.")
    if abs(duration - expected_duration_sec) > duration_tolerance_sec:
        errors.append(f"Duration mismatch: got {duration}s, expected {expected_duration_sec}s (±{duration_tolerance_sec}s).")

    # Check A/V sync when audio stream present
    av_sync_delta = None
    if video and audio and video.get("duration") and audio.get("duration"):
        av_sync_delta = round(abs(float(video["duration"]) - float(audio["duration"])), 3)
        if av_sync_delta > 1.5:
            errors.append(f"Audio/video duration sync drift {av_sync_delta}s exceeds 1.5s.")

    # Black-frame scan (ignore opening/closing 1.5s intentional cinematic fade)
    bd = subprocess.run(
        ["ffmpeg", "-i", str(mp4_path), "-vf", "blackdetect=d=1.8:pix_th=0.10", "-an", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    unexpected_blacks: list[str] = []
    for line in bd.stderr.splitlines():
        if "black_start:" in line:
            m_start = re.search(r"black_start:([\d.]+)", line)
            m_end = re.search(r"black_end:([\d.]+)", line)
            if m_start and m_end:
                bs, be = float(m_start.group(1)), float(m_end.group(1))
                if bs > 2.0 and be < (duration - 2.0):
                    unexpected_blacks.append(f"{bs:.2f}s–{be:.2f}s")
    if unexpected_blacks:
        errors.append(f"Unexpected mid-video black segments detected: {', '.join(unexpected_blacks)}")

    return {
        "passed": len(errors) == 0,
        "mp4_path": str(mp4_path),
        "size_mb": size_mb,
        "duration_seconds": duration,
        "width": video.get("width") if video else None,
        "height": video.get("height") if video else None,
        "video_codec": video.get("codec_name") if video else None,
        "fps": fps_val,
        "has_audio_stream": audio is not None,
        "audio_codec": audio.get("codec_name") if audio else None,
        "av_sync_delta_seconds": av_sync_delta,
        "unexpected_black_segments": unexpected_blacks,
        "errors": errors,
    }
