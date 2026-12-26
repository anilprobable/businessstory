"""V1.5 60-Second Semi-Realistic Cinematic 2D Prototype Builder & Validator (Sections 21-22).

Builds the isolated original fictional project ("Rohan Verma — Small-Town Indian
Manufacturing Breakthrough"), renders all 8 individual scenes + the complete 60.0s
1920x1080 30fps MP4 via Remotion + FFmpeg (using cached/generated semi-realistic 2D
illustrations + original ambient soundscape — ZERO Gemini TTS calls, ZERO paid APIs),
and validates output integrity via FFprobe, blackdetect, and continuity QC.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from engine.pipeline import find_browser_executable
from engine.v15.business_visuals import plan_business_model_visuals
from engine.v15.camera_system import get_camera_preset
from engine.v15.character_engine import generate_story_characters
from engine.v15.environment_engine import build_scene_bible
from engine.v15.hardware import inspect_hardware_and_environment
from engine.v15.hybrid_engines import (
    build_prototype_audio_design_plan,
    compute_scene_cache_key,
    describe_hybrid_engines,
    synthesize_original_ambient_soundscape,
)
from engine.v15.models_catalog import MODEL_AND_TOOL_CATALOG, recommend_minimum_stack
from engine.v15.project_store import V15ProjectStore
from engine.v15.quality_control import probe_rendered_mp4, validate_storyboard_and_continuity
from engine.v15.schemas import V15ProjectConfig
from engine.v15.visual_director import build_prototype_60s_storyboard

PROTOTYPE_PROJECT_ID = "v15_proto_rohan_manufacturing"
PROTOTYPE_TITLE = "Small-Town Workshop — First Breakthrough (V1.5 Cinematic 2D Prototype)"
PROTOTYPE_TOPIC = (
    "A small-town Indian entrepreneur trying to establish a small manufacturing business "
    "despite financial challenges, eventually achieving the first significant business breakthrough."
)


def prepare_prototype_project(
    repo_root: Path,
    assets_source_dir: Path,
    output_root: Path | None = None,
    quality_profile: str = "standard_cinematic",
) -> dict[str, Any]:
    """Assemble Character Bible, Scene Bible, 8-shot Storyboard, Audio Plan & isolated project store."""
    out_root = output_root or (repo_root / "output" / "v15_projects")
    store = V15ProjectStore(out_root, PROTOTYPE_PROJECT_ID)
    hw = inspect_hardware_and_environment(repo_root)

    config = V15ProjectConfig(
        project_id=PROTOTYPE_PROJECT_ID,
        title=PROTOTYPE_TITLE,
        topic_prompt=PROTOTYPE_TOPIC,
        content_nature="fictional_illustrative",
        language="Hinglish",
        width=1920,
        height=1080,
        fps=30,
        target_duration_seconds=60.0,
        quality_profile=quality_profile,
        zero_paid_api=True,
        tts_provider="prototype_silent_ambient",
        approved_voice="Achird",
        publish_enabled=False,
    )

    characters = generate_story_characters(
        topic_prompt=PROTOTYPE_TOPIC,
        industry="Small-Scale Precision Manufacturing",
        geography="Small-town North India",
        historical_period="Contemporary India (2020s)",
    )
    scene_bible = build_scene_bible(
        project_id=PROTOTYPE_PROJECT_ID,
        topic_prompt=PROTOTYPE_TOPIC,
        industry="Small-Scale Precision Manufacturing",
    )
    shots = build_prototype_60s_storyboard(
        characters=characters,
        scene_bible=scene_bible,
        allow_i2v=(hw.execution_profile == "HIGH_VRAM_GPU"),
    )

    # Link verified generated semi-realistic 2D artwork into Character Bible, Scene Bible & Storyboard
    ref_sheet = assets_source_dir / "character_reference_rohan.jpg"
    if not ref_sheet.exists():
        ref_sheet = assets_source_dir / "character_reference_rohan.png"
    if ref_sheet.exists():
        dst_ref = store.project_dir / "character_refs" / ref_sheet.name
        shutil.copy2(ref_sheet, dst_ref)
        characters[0].reference_sheet_path = str(dst_ref)
        characters[0].approved = True

    shot_asset_map = {
        "s01_morning_town": "scene_01_morning_town.jpg",
        "s02_workshop_craft": "scene_02_workshop_craft.jpg",
        "s03_financial_pressure": "scene_03_financial_pressure.jpg",
        "s04_customer_pitch": "scene_04_customer_pitch.jpg",
        "s05_process_upgrade": "scene_05_process_upgrade.jpg",
        "s06_product_inspection": "scene_06_product_inspection.jpg",
        "s07_first_order": "scene_07_first_order.jpg",
        "s08_thriving_workshop": "scene_08_thriving_workshop.jpg",
    }

    remotion_public_assets = repo_root / "remotion" / "public" / "v15_prototype"
    remotion_public_assets.mkdir(parents=True, exist_ok=True)
    if ref_sheet.exists():
        shutil.copy2(ref_sheet, remotion_public_assets / ref_sheet.name)

    for sh in shots:
        fname = shot_asset_map.get(sh.shot_id, "")
        src = assets_source_dir / fname
        if src.exists():
            dst_bg = store.project_dir / "backgrounds" / fname
            shutil.copy2(src, dst_bg)
            shutil.copy2(src, remotion_public_assets / fname)
            sh.asset_image_path = str(dst_bg)
            sh.approved = True

    audio_cues = build_prototype_audio_design_plan(shots)
    business_visuals = plan_business_model_visuals(
        industry="Small-Scale Precision Manufacturing",
        is_fictional_or_hypothetical=True,
    )

    saved_paths = store.save_project_bundle(
        config=config,
        characters=characters,
        scene_bible=scene_bible,
        shots=shots,
        audio_cues=audio_cues,
        research_sources=[
            {
                "id": "src_fictional_01",
                "title": "Original Fictional Illustrative Business Story — BusinessStory V1.5 Prototype",
                "publisher": "BusinessStory AI Studio",
                "classification": "fictional_illustrative",
            }
        ],
    )
    store.save_json("animation_plans/business_model_visuals.json", [b.to_dict() for b in business_visuals])
    store.save_json("qc/hardware_assessment.json", hw.to_dict())
    store.save_json("qc/model_evaluation.json", [m.to_dict() for m in MODEL_AND_TOOL_CATALOG])

    continuity_qc = validate_storyboard_and_continuity(
        characters=characters,
        scene_bible=scene_bible,
        shots=shots,
        target_duration_seconds=60.0,
    )
    store.save_json("qc/storyboard_continuity_qc.json", continuity_qc)

    # Prepare Remotion props JSON with relative `v15_prototype/<file>` URLs for staticFile()
    remotion_shots = []
    for sh in shots:
        preset = get_camera_preset(sh.camera_movement)
        fname = shot_asset_map.get(sh.shot_id, "")
        remotion_shots.append(
            {
                "shotId": sh.shot_id,
                "chapterId": sh.chapter_id,
                "durationSeconds": sh.duration_seconds,
                "durationInFrames": int(round(sh.duration_seconds * config.fps)),
                "imageFile": f"v15_prototype/{fname}",
                "cameraAngle": sh.camera_angle,
                "cameraMovement": sh.camera_movement,
                "cameraPreset": preset.to_dict(),
                "lighting": sh.lighting_conditions,
                "emotionalContext": sh.emotional_context,
                "animationProvider": sh.animation_provider,
                "transitionType": sh.transition_type,
                "propInteraction": sh.prop_interaction,
                "characterInteraction": sh.character_interaction,
                "fxMode": sh.shot_id,
            }
        )

    remotion_props = {
        "projectId": config.project_id,
        "title": config.title,
        "fps": config.fps,
        "width": config.width,
        "height": config.height,
        "totalDurationInFrames": sum(s["durationInFrames"] for s in remotion_shots),
        "contentLabel": "Illustrative fictional business story",
        "shots": remotion_shots,
    }
    props_path = store.save_json("animation_plans/remotion_v15_props.json", remotion_props)

    return {
        "store": store,
        "config": config,
        "hardware": hw,
        "hybrid_engines": describe_hybrid_engines(hw.execution_profile),
        "minimum_stack": recommend_minimum_stack(hw.execution_profile),
        "characters": characters,
        "scene_bible": scene_bible,
        "shots": shots,
        "audio_cues": audio_cues,
        "continuity_qc": continuity_qc,
        "remotion_props_path": props_path,
        "remotion_props": remotion_props,
        "saved_paths": saved_paths,
    }


def _run_remotion_render(
    repo_root: Path,
    composition_id: str,
    props_path: Path,
    out_mp4: Path,
    concurrency: int = 2,
) -> Path:
    remotion_dir = repo_root / "remotion"
    browser = find_browser_executable()
    npx_cmd = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    cmd = [
        npx_cmd,
        "remotion",
        "render",
        "src/index.ts",
        composition_id,
        str(out_mp4),
        "--props",
        str(props_path),
        "--codec=h264",
        "--pixel-format=yuv420p",
        "--image-format=jpeg",
        "--jpeg-quality=88",
        "--crf=19",
        f"--concurrency={concurrency}",
        "--log=warn",
    ]
    if browser:
        cmd.extend(["--browser-executable", browser])
    proc = subprocess.run(cmd, cwd=str(remotion_dir), capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not out_mp4.exists() or out_mp4.stat().st_size == 0:
        raise RuntimeError(f"Remotion render failed for {composition_id}:\n{proc.stderr[-1200:]}\n{proc.stdout[-600:]}")
    return out_mp4


def _render_scene_ffmpeg_v15(
    shot_prop: dict[str, Any],
    image_path: Path,
    out_mp4: Path,
    content_label: str = "Illustrative fictional business story",
    extra_pad_sec: float = 0.0,
) -> Path:
    """CPU-native 1920x1080 30fps cinematic camera, lighting & atmospheric FX renderer via FFmpeg.

    Provides smooth sub-pixel camera motion (distinct per shot), organic breathing sway,
    scene-specific atmospheric lighting (golden sunrise, tungsten flicker, lathe sparks glow,
    metallic glint), and crisp H.264 output without headless Chromium RAM overhead.
    """
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    fps = 30
    dur = float(shot_prop["durationSeconds"]) + float(extra_pad_sec)
    total_frames = max(1, int(round(dur * fps)))
    preset = shot_prop["cameraPreset"]
    fx_mode = shot_prop["fxMode"]

    # Upscale source once to 2560x1440 so smooth sub-pixel animated crop/scale stays razor sharp
    s0 = float(preset["start_scale"])
    s1 = float(preset["end_scale"])
    x0 = float(preset["start_x_pct"]) / 100.0
    x1 = float(preset["end_x_pct"]) / 100.0
    y0 = float(preset["start_y_pct"]) / 100.0
    y1 = float(preset["end_y_pct"]) / 100.0
    is_engine_b = shot_prop.get("animationProvider") == "engine_b_rigged_2d"

    # Normalized cubic-like ease expression using frame progress p = on / total_frames
    p_expr = f"(on/{total_frames})"
    ease_expr = f"(3*pow({p_expr},2)-2*pow({p_expr},3))"
    breath_y = "0.0022*sin(on*0.048)"
    gesture_x = "0.0032*sin(on*0.040)" if is_engine_b else "0"

    zoom_expr = f"{s0:.4f}+({s1 - s0:.4f})*{ease_expr}"
    # Map normalized pan offsets into safe crop coordinates inside zoompan
    cx_expr = f"iw/2-(iw/zoom/2)+iw*({x0:.4f}+({x1 - x0:.4f})*{ease_expr}+{gesture_x})"
    cy_expr = f"ih/2-(ih/zoom/2)+ih*({y0:.4f}+({y1 - y0:.4f})*{ease_expr}+{breath_y})"

    # Scene-specific cinematic lighting & atmosphere modulation (no text clutter)
    if fx_mode == "s01_morning_town":
        grade = "eq=brightness=0.02+0.015*sin(t*0.5):contrast=1.05:saturation=1.10,colorbalance=rs=0.05:gs=0.02:bs=-0.04"
    elif fx_mode == "s02_workshop_craft":
        grade = "eq=brightness=0.01:contrast=1.06:saturation=1.04,colorbalance=rs=0.03:gs=0.01:bs=-0.02"
    elif fx_mode == "s03_financial_pressure":
        # Subtle warm tungsten lamp pulse contrasted with cool shadows
        grade = "eq=brightness=-0.03+0.014*sin(t*4.6):contrast=1.10:saturation=0.96,colorbalance=rs=0.03:bs=0.05:rm=0.02"
    elif fx_mode == "s04_customer_pitch":
        grade = "eq=brightness=0.02:contrast=1.04:saturation=1.05,colorbalance=rs=0.02:gs=0.01"
    elif fx_mode == "s05_process_upgrade":
        # Dynamic warm spark illumination flicker across lathe work
        grade = "eq=brightness=0.01+0.032*abs(sin(t*9.5)):contrast=1.12:saturation=1.14,colorbalance=rs=0.08:gs=0.02:bs=-0.05"
    elif fx_mode == "s06_product_inspection":
        # Warm sheen & subtle contrast focus pull
        grade = "eq=brightness=0.02+0.02*sin(t*1.1):contrast=1.07:saturation=1.06,colorbalance=rs=0.03:gs=0.02"
    elif fx_mode == "s07_first_order":
        # Golden-hour emotional relief warmth building gently
        grade = "eq=brightness=0.02+0.025*(t/8):contrast=1.05:saturation=1.12,colorbalance=rs=0.07:gs=0.03:bs=-0.04"
    else:
        grade = "eq=brightness=0.03:contrast=1.06:saturation=1.10,colorbalance=rs=0.05:gs=0.02:bs=-0.02"

    vf = (
        "scale=2560:1440:flags=lanczos,"
        f"zoompan=z='{zoom_expr}':x='max(0,min(iw-iw/zoom,{cx_expr}))':y='max(0,min(ih-ih/zoom,{cy_expr}))':d={total_frames}:s=1920x1080:fps={fps},"
        f"{grade},"
        "vignette=angle=PI/5:eval=init,"
        "format=yuv420p"
    )

    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(image_path),
            "-vf",
            vf,
            "-t",
            f"{dur:.3f}",
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not out_mp4.exists() or out_mp4.stat().st_size == 0:
        raise RuntimeError(f"FFmpeg V1.5 scene render failed for {shot_prop['shotId']}:\n{proc.stderr[-800:]}")
    return out_mp4


def _assemble_60s_xfade_master(
    scene_clip_paths: list[Path],
    shot_props: list[dict[str, Any]],
    out_video_only: Path,
    xfade_sec: float = 0.5,
) -> Path:
    """Stitch all 8 scene clips seamlessly with smooth FFmpeg xfade cinematic transitions."""
    out_video_only.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y"]
    for p in scene_clip_paths:
        cmd.extend(["-i", str(p)])

    filter_parts: list[str] = []
    # Normalize timebase & apply opening fade-in on first clip
    for i in range(len(scene_clip_paths)):
        extra = ",fade=t=in:st=0:d=0.8" if i == 0 else ""
        filter_parts.append(f"[{i}:v]settb=AVTB,fps=30,format=yuv420p{extra}[v{i}]")

    cur_label = "v0"
    offset = float(shot_props[0]["durationSeconds"])
    for i in range(1, len(scene_clip_paths)):
        trans_type = shot_props[i].get("transitionType", "cross_dissolve")
        xf = "fadewhite" if trans_type == "dip_to_warm_light" else "fade"
        next_label = f"xf{i}"
        filter_parts.append(
            f"[{cur_label}][v{i}]xfade=transition={xf}:duration={xfade_sec:.2f}:offset={offset:.2f}[{next_label}]"
        )
        cur_label = next_label
        offset += float(shot_props[i]["durationSeconds"])

    # Gentle closing fade-out to black on final 1.0s
    total_dur = sum(float(s["durationSeconds"]) for s in shot_props)
    filter_parts.append(f"[{cur_label}]fade=t=out:st={max(0.5, total_dur - 1.0):.2f}:d=1.0,format=yuv420p[vout]")

    cmd.extend(
        [
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[vout]",
            "-t",
            f"{total_dur:.3f}",
            "-r",
            "30",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_video_only),
        ]
    )
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not out_video_only.exists() or out_video_only.stat().st_size == 0:
        raise RuntimeError(f"FFmpeg xfade master assembly failed:\n{proc.stderr[-1000:]}")
    return out_video_only


def render_and_validate_v15_prototype(
    repo_root: Path,
    assets_source_dir: Path,
    output_root: Path | None = None,
    render_individual_scenes: bool = True,
    backend: str = "auto",
) -> dict[str, Any]:
    """Render all 8 individual scene clips + full 60s 1080p30 MP4 with ambient audio & run full QC."""
    bundle = prepare_prototype_project(repo_root, assets_source_dir, output_root=output_root)
    store: V15ProjectStore = bundle["store"]
    shots = bundle["shots"]
    remotion_props = bundle["remotion_props"]

    resolved_backend = backend.strip().lower()
    if resolved_backend == "auto":
        resolved_backend = "ffmpeg" if bundle["hardware"].execution_profile == "CPU_ONLY" else "remotion"

    # 1. Render all 8 individual scene clips (with per-scene cache reuse & recovery)
    scene_clips: list[dict[str, Any]] = []
    xfade_clips: list[Path] = []
    xfade_sec = 0.5

    if resolved_backend == "ffmpeg":
        for idx, sh in enumerate(shots):
            shot_prop = remotion_props["shots"][idx]
            img_path = Path(sh.asset_image_path)
            cache_key = compute_scene_cache_key(sh, bundle["config"].quality_profile)
            clip_path = store.project_dir / "rendered_scenes" / f"{sh.shot_id}.mp4"
            cached = store.can_reuse_cached_scene(sh.shot_id, cache_key)
            if cached is not None:
                clip_path = cached
                cache_hit = True
            else:
                _render_scene_ffmpeg_v15(shot_prop, img_path, clip_path, extra_pad_sec=0.0)
                store.record_scene_render(sh.shot_id, cache_key, str(clip_path), approved=True, status="RENDERED")
                cache_hit = False

            # Render overlap-padded source clip for seamless xfade stitching
            pad = xfade_sec if idx < len(shots) - 1 else 0.0
            xf_clip = store.project_dir / "rendered_scenes" / f"{sh.shot_id}_xfade_src.mp4"
            if pad > 0:
                _render_scene_ffmpeg_v15(shot_prop, img_path, xf_clip, extra_pad_sec=pad)
                xfade_clips.append(xf_clip)
            else:
                xfade_clips.append(clip_path)

            clip_qc = probe_rendered_mp4(
                clip_path,
                expected_width=1920,
                expected_height=1080,
                expected_fps=30,
                expected_duration_sec=sh.duration_seconds,
                duration_tolerance_sec=0.6,
            )
            scene_clips.append({"shot_id": sh.shot_id, "clip_path": str(clip_path), "cache_hit": cache_hit, "qc": clip_qc})

        silent_mp4 = store.project_dir / "final_video" / "v15_prototype_video_only.mp4"
        _assemble_60s_xfade_master(xfade_clips, remotion_props["shots"], silent_mp4, xfade_sec=xfade_sec)
        # Clean temporary xfade padded helpers to save disk space
        for p in xfade_clips:
            if p.name.endswith("_xfade_src.mp4") and p.exists():
                p.unlink()
    else:
        if render_individual_scenes:
            for idx, sh in enumerate(shots):
                shot_prop = remotion_props["shots"][idx]
                cache_key = compute_scene_cache_key(sh, bundle["config"].quality_profile)
                cached = store.can_reuse_cached_scene(sh.shot_id, cache_key)
                clip_path = store.project_dir / "rendered_scenes" / f"{sh.shot_id}.mp4"
                if cached is not None:
                    clip_path = cached
                    cache_hit = True
                else:
                    single_props_path = store.save_json(
                        f"animation_plans/{sh.shot_id}_props.json",
                        {
                            "fps": 30,
                            "width": 1920,
                            "height": 1080,
                            "shot": shot_prop,
                            "contentLabel": "Illustrative fictional business story",
                        },
                    )
                    _run_remotion_render(repo_root, "V15CinematicSingleScene", single_props_path, clip_path, concurrency=2)
                    store.record_scene_render(sh.shot_id, cache_key, str(clip_path), approved=True, status="RENDERED")
                    cache_hit = False
                clip_qc = probe_rendered_mp4(
                    clip_path,
                    expected_width=1920,
                    expected_height=1080,
                    expected_fps=30,
                    expected_duration_sec=sh.duration_seconds,
                    duration_tolerance_sec=0.8,
                )
                scene_clips.append({"shot_id": sh.shot_id, "clip_path": str(clip_path), "cache_hit": cache_hit, "qc": clip_qc})

        silent_mp4 = store.project_dir / "final_video" / "v15_prototype_video_only.mp4"
        _run_remotion_render(repo_root, "V15CinematicPrototype60s", bundle["remotion_props_path"], silent_mp4, concurrency=2)

    # 3. Synthesize original procedural ambient soundscape (0 copyrighted audio, 0 Gemini TTS) & mux
    ambient_wav = store.project_dir / "audio" / "v15_original_ambient_60s.wav"
    synthesize_original_ambient_soundscape(ambient_wav, duration_seconds=60.0)

    final_mp4 = store.project_dir / "final_video" / "v15_smalltown_entrepreneur_prototype_60s_1080p.mp4"
    mux = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(silent_mp4),
            "-i",
            str(ambient_wav),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(final_mp4),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if mux.returncode != 0 or not final_mp4.exists():
        raise RuntimeError(f"FFmpeg final mux failed: {mux.stderr[-600:]}")
    if silent_mp4.exists():
        silent_mp4.unlink()

    # 4. Run full FFprobe + blackdetect validation on final 60s 1080p MP4
    final_qc = probe_rendered_mp4(
        final_mp4,
        expected_width=1920,
        expected_height=1080,
        expected_fps=30,
        expected_duration_sec=60.0,
        duration_tolerance_sec=1.0,
    )

    # 5. Extract mid-scene visual verification frames for manual & automated inspection
    frames_dir = store.project_dir / "qc" / "rendered_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    cursor = 0.0
    extracted_frames: list[str] = []
    for sh in shots:
        mid_ts = round(cursor + sh.duration_seconds * 0.5, 2)
        out_jpg = frames_dir / f"{sh.shot_id}_frame.jpg"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(mid_ts), "-i", str(final_mp4), "-frames:v", "1", "-q:v", "3", str(out_jpg)],
            capture_output=True,
            text=True,
            check=False,
        )
        if out_jpg.exists():
            extracted_frames.append(str(out_jpg))
        cursor += sh.duration_seconds

    report = {
        "project_id": bundle["config"].project_id,
        "final_mp4_path": str(final_mp4),
        "ambient_wav_path": str(ambient_wav),
        "scene_clips": scene_clips,
        "extracted_frames": extracted_frames,
        "continuity_qc": bundle["continuity_qc"],
        "final_mp4_qc": final_qc,
        "all_passed": bool(bundle["continuity_qc"]["passed"] and final_qc["passed"]),
    }
    store.save_json("qc/final_validation_report.json", report)
    return report
