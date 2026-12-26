"""Hybrid Animation Engines (A/B/C), Zero-Paid-API Asset Cache, Narration & Audio Design (Sections 6, 15-17)."""
from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from engine.v15.schemas import AudioDesignCue, StoryboardShot


@dataclass(frozen=True)
class HybridEngineStatus:
    engine_id: str
    name: str
    target_ratio_pct: int
    implementation_status: str  # IMPLEMENTED_AND_TESTED | PENDING_HARDWARE_AND_APPROVAL
    active_on_current_host: bool
    techniques: tuple[str, ...]
    notes: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def describe_hybrid_engines(execution_profile: str) -> list[HybridEngineStatus]:
    i2v_ready = execution_profile == "HIGH_VRAM_GPU"
    return [
        HybridEngineStatus(
            engine_id="engine_a_layered_25d",
            name="Engine A — Cinematic Layered 2.5D Animation",
            target_ratio_pct=60,
            implementation_status="IMPLEMENTED_AND_TESTED",
            active_on_current_host=True,
            techniques=(
                "Semi-realistic illustrated plates with multi-plane foreground/midground/background parallax",
                "15-mode cinematic camera system (pan, track, push-in, pull-out, tilt, focus transitions)",
                "Volumetric sunbeams, moving haze/mist, workshop sparks, chai steam, tungsten flicker & depth bokeh",
            ),
            notes="Active on CPU-only and GPU hosts via Remotion + FFmpeg.",
        ),
        HybridEngineStatus(
            engine_id="engine_b_rigged_2d",
            name="Engine B — Articulated 2D Character & Prop Animation",
            target_ratio_pct=30,
            implementation_status="IMPLEMENTED_AND_TESTED",
            active_on_current_host=True,
            techniques=(
                "Natural eased breathing, subtle head nod/tilt, eye-blink & expression transitions",
                "Articulated gesture & prop-interaction focus motion (calipers, ledger, lathe jig, product inspection, order sheet)",
                "Character-to-character over-the-shoulder & reaction staging",
            ),
            notes="Active on CPU-only and GPU hosts; uses natural cubic easing with zero robotic loops or geometric stick figures.",
        ),
        HybridEngineStatus(
            engine_id="engine_c_ai_i2v",
            name="Engine C — Selective Local AI Image-to-Video (Wan 2.1 I2V)",
            target_ratio_pct=10,
            implementation_status="PENDING_HARDWARE_AND_APPROVAL" if not i2v_ready else "PENDING_MODEL_DOWNLOAD",
            active_on_current_host=False,
            techniques=(
                "Selective 4–5s local I2V hero shots for dense markets, machinery motion & dramatic turns",
                "Automatic graceful routing to Engine A/B on CPU-only hosts (zero paid cloud auto-launch)",
            ),
            notes="Requires 12–24 GB VRAM NVIDIA GPU + explicit approval for ~11.5 GB Apache-2.0 Wan 2.1 weights.",
        ),
    ]


def compute_scene_cache_key(shot: StoryboardShot, quality_profile: str) -> str:
    """Content-hash cache key so unchanged scenes are never re-rendered unnecessarily."""
    payload = {
        "shot_id": shot.shot_id,
        "duration_seconds": shot.duration_seconds,
        "camera_angle": shot.camera_angle,
        "camera_movement": shot.camera_movement,
        "lighting_conditions": shot.lighting_conditions,
        "asset_image_path": shot.asset_image_path,
        "secondary_image_path": shot.secondary_image_path,
        "transition_type": shot.transition_type,
        "quality_profile": quality_profile,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def build_prototype_audio_design_plan(shots: list[StoryboardShot]) -> list[AudioDesignCue]:
    """Create original, non-copyrighted ambient & documentary sound design cues synced to each scene."""
    ambience_by_shot = {
        "s01_morning_town": ("morning_town", ["distant_birds_soft", "shutter_open_subtle"], "warm_dawn_pad"),
        "s02_workshop_craft": ("workshop_machinery", ["lathe_hum_soft", "caliper_click"], "focused_craft_pulse"),
        "s03_financial_pressure": ("quiet_office", ["paper_turn_soft", "clock_tick_subtle"], "reflective_tension_drone"),
        "s04_customer_pitch": ("market_street", ["shop_ambience_soft", "box_open_click"], "earnest_dialogue_pad"),
        "s05_process_upgrade": ("workshop_machinery", ["lathe_cutting_hiss", "spark_crackle"], "momentum_build_pad"),
        "s06_product_inspection": ("quiet_office", ["metal_part_clink", "breath_pause"], "suspense_to_warmth"),
        "s07_first_order": ("quiet_office", ["paper_rustle_clean", "stamp_thud"], "golden_relief_swell"),
        "s08_thriving_workshop": ("workshop_machinery", ["active_workshop_hum", "carton_seal"], "uplifting_closing_chord"),
    }
    cues: list[AudioDesignCue] = []
    cursor = 0.0
    for sh in shots:
        amb, sfx, mood = ambience_by_shot.get(sh.shot_id, ("quiet_office", [], "subtle_documentary_pad"))
        end = round(cursor + sh.duration_seconds, 2)
        cues.append(
            AudioDesignCue(
                shot_id=sh.shot_id,
                start_sec=round(cursor, 2),
                end_sec=end,
                ambience_type=amb,
                sfx_events=sfx,
                music_mood=mood,
                narration_dominant=True,
                license_attribution="Original procedural FFmpeg synthesis (0 copyrighted music, 0 Gemini TTS calls)",
            )
        )
        cursor = end
    return cues


def synthesize_original_ambient_soundscape(
    out_wav: Path,
    duration_seconds: float = 60.0,
) -> Path:
    """Synthesize a clean, warm, original cinematic documentary ambient track via FFmpeg.

    - Zero copyrighted music or external audio fetches.
    - Zero Gemini TTS calls and zero robotic TTS voices.
    - Designed to sit cleanly beneath future Achird narration (dominant narration ready).
    """
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    dur = max(1.0, float(duration_seconds))
    # Layered warm original harmonic drone (A2/E3/C#4/A3 soft documentary warmth) + subtle pink room air
    # with gentle emotional swells at 0-15s (dawn), 15-22s (quiet tension), 30-45s (momentum), 45-60s (warm major resolution)
    filter_graph = (
        f"sine=frequency=110:sample_rate=48000:duration={dur}[f1];"
        f"sine=frequency=164.81:sample_rate=48000:duration={dur}[f2];"
        f"sine=frequency=220:sample_rate=48000:duration={dur}[f3];"
        f"sine=frequency=277.18:sample_rate=48000:duration={dur}[f4];"
        f"anoisesrc=color=pink:amplitude=0.012:sample_rate=48000:duration={dur},lowpass=f=420[air];"
        "[f1]volume=0.055[v1];"
        "[f2]volume=0.038[v2];"
        "[f3]volume=0.025[v3];"
        "[f4]volume='if(between(t,15,24),0.004,if(gte(t,45),0.032,0.015))':eval=frame[v4];"
        "[v1][v2][v3][v4][air]amix=inputs=5:normalize=0,"
        "lowpass=f=1800,"
        f"afade=t=in:st=0:d=1.6,afade=t=out:st={max(0.5, dur - 2.2):.2f}:d=2.2,"
        "aformat=sample_rates=48000:channel_layouts=stereo[out]"
    )
    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-filter_complex",
            filter_graph,
            "-map",
            "[out]",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not out_wav.exists() or out_wav.stat().st_size == 0:
        raise RuntimeError(f"FFmpeg ambient synthesis failed: {proc.stderr[-400:]}")
    return out_wav
