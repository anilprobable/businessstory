"""V1.1 Multi-Shot 30–60s Cinematic Preview Pipeline (Remotion per-shot caching + FFmpeg editorial assembly).

Renders each shot independently (keeping disk temp footprint tiny and enabling true
scene-level caching/checkpointing), aligns per-shot expressive North Indian Hinglish
narration via measured FFprobe durations, assembles with FFmpeg + subtle procedural
era-matched ambience, and verifies the final 1080p MP4 with FFprobe.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from engine.audio import DEFAULT_VOICE, VoiceBlockedError, synthesize_or_load_narration
from engine.casting import build_cast_registry, validate_cast_continuity
from engine.pipeline import (
    FPS,
    TARGET_HEIGHT,
    TARGET_WIDTH,
    PipelineBlockedError,
    _hash_payload,
    _hash_remotion_sources,
    _render_remotion_video,
    collect_dependency_versions,
    find_browser_executable,
)

PREVIEW_MIN_SECONDS = 30.0
PREVIEW_MAX_SECONDS = 60.0

# 6 purposeful documentary shots spanning wide establishing, object close-ups,
# IK medium action, intimate Rembrandt character close-up, and 1990s lab evolution.
# Every factual claim stays strictly grounded in episodes/nokia_pilot.json (s1, s2, c1, c2).
NOKIA_PREVIEW_SHOTS: list[dict[str, Any]] = [
    {
        "id": "shot_01_establishing_mill",
        "composition_id": "Shot01WideEstablishingMill",
        "shot_type": "wide_establishing",
        "era": "1865",
        "character_ids": [],
        "claim_ids": ["c1", "c2"],
        "label": "Illustrative recreation",
        "voice_rate": "-4%",
        "lead_in_sec": 0.55,
        "tail_pad_sec": 0.45,
        "narration": "Nokia ka naam sunte hi, sabse pehle ek iconic mobile phone yaad aata hai.",
        "speech_text": "Nokia का नाम सुनते ही, सबसे पहले एक iconic mobile phone याद आता है।",
        "tone": "Warm intrigue and curiosity",
    },
    {
        "id": "shot_02_grindstone_closeup",
        "composition_id": "Shot02ObjectCloseupGrindstone",
        "shot_type": "object_closeup",
        "era": "1865",
        "character_ids": [],
        "claim_ids": ["c1"],
        "label": "Illustrative recreation",
        "voice_rate": "+3%",
        "lead_in_sec": 0.35,
        "tail_pad_sec": 0.45,
        "narration": "Lekin kya aap jaante hain? 1865 mein, Nokia ki shuruaat ek wood pulp mill se hui thi.",
        "speech_text": "लेकिन क्या आप जानते हैं? अट्ठारह सौ पैंसठ में, Nokia की शुरुआत एक wood pulp mill से हुई थी।",
        "tone": "Rising surprise and discovery",
    },
    {
        "id": "shot_03_worker_medium_action",
        "composition_id": "Shot03MediumMillWorkerAction",
        "shot_type": "medium_action",
        "era": "1865",
        "character_ids": ["mill_worker"],
        "claim_ids": ["c1"],
        "label": "Illustrative recreation",
        "voice_rate": "+0%",
        "lead_in_sec": 0.4,
        "tail_pad_sec": 0.55,
        "narration": "Paani se chalti masheenein, aur lakdi ka pulp. Yahan kisi phone ka namonishaan nahi tha.",
        "speech_text": "पानी से चलती मशीनें, और लकड़ी का pulp। यहाँ किसी phone का नामोनिशान नहीं था।",
        "tone": "Grounded industrial storytelling",
    },
    {
        "id": "shot_04_worker_closeup",
        "composition_id": "Shot04CloseupMillWorker",
        "shot_type": "character_closeup",
        "era": "1865",
        "character_ids": ["mill_worker"],
        "claim_ids": ["c1", "c2"],
        "label": "Illustrative recreation",
        "voice_rate": "-8%",
        "lead_in_sec": 0.4,
        "tail_pad_sec": 0.65,
        "narration": "Sochiye, ek mill se, duniya ki mobile technology tak ka ye safar, kitna bada change tha.",
        "speech_text": "सोचिए, एक mill से, दुनिया की mobile technology तक का ये सफर, कितना बड़ा change था।",
        "tone": "Intimate reflective wonder",
    },
    {
        "id": "shot_05_handset_lab_closeup",
        "composition_id": "Shot05ObjectCloseupHandsetLab",
        "shot_type": "object_closeup",
        "era": "1990s–2000s",
        "character_ids": ["mobile_engineer"],
        "claim_ids": ["c2"],
        "label": "Illustrative recreation",
        "voice_rate": "+4%",
        "lead_in_sec": 0.45,
        "tail_pad_sec": 0.55,
        "narration": "Samay ke saath, Nokia mobile phones ke liye poori duniya mein chha gaya.",
        "speech_text": "समय के साथ, Nokia mobile phones के लिए पूरी दुनिया में छा गया।",
        "tone": "Building momentum and scale",
    },
    {
        "id": "shot_06_engineer_suspense",
        "composition_id": "Shot06MediumMobileEngineerSuspense",
        "shot_type": "medium_closeup",
        "era": "1990s–2000s",
        "character_ids": ["mobile_engineer"],
        "claim_ids": ["c2"],
        "label": "Illustrative recreation",
        "voice_rate": "-7%",
        "lead_in_sec": 0.4,
        "tail_pad_sec": 0.95,
        "narration": "Par kahani yahin khatam nahi hoti. Ek industry mein jeet, agli technology ki guarantee nahi hoti.",
        "speech_text": "पर कहानी यहीं खत्म नहीं होती। एक industry में जीत, अगली technology की guarantee नहीं होती।",
        "tone": "Measured documentary suspense",
    },
]


def verify_preview_mp4(mp4_path: Path) -> dict[str, Any]:
    """Verify rendered 30–60s preview MP4 via FFprobe and FFmpeg volumedetect."""
    if not mp4_path.exists() or mp4_path.stat().st_size == 0:
        raise PipelineBlockedError(f"Preview MP4 missing or empty: {mp4_path}")

    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-of",
        "json",
        str(mp4_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise PipelineBlockedError(f"FFprobe failed on preview MP4: {proc.stderr.strip()}")
    probe = json.loads(proc.stdout)

    fmt = probe.get("format", {})
    streams = probe.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)

    duration = float(fmt.get("duration", 0.0))
    size_bytes = int(fmt.get("size", 0))
    bit_rate = int(fmt.get("bit_rate", 0)) if fmt.get("bit_rate") else 0

    failures: list[str] = []
    if not video:
        failures.append("Missing video stream")
    else:
        if int(video.get("width", 0)) != TARGET_WIDTH or int(video.get("height", 0)) != TARGET_HEIGHT:
            failures.append(f"Expected {TARGET_WIDTH}x{TARGET_HEIGHT}, got {video.get('width')}x{video.get('height')}")
        if video.get("codec_name") != "h264":
            failures.append(f"Expected h264 video codec, got {video.get('codec_name')}")
        if video.get("pix_fmt") != "yuv420p":
            failures.append(f"Expected yuv420p pixel format, got {video.get('pix_fmt')}")

    if not audio:
        failures.append("Missing audio stream")

    if not (PREVIEW_MIN_SECONDS <= duration <= PREVIEW_MAX_SECONDS):
        failures.append(
            f"Duration {duration:.2f}s outside required {PREVIEW_MIN_SECONDS:.0f}–{PREVIEW_MAX_SECONDS:.0f}s preview window"
        )

    vol_cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(mp4_path),
        "-af",
        "volumedetect",
        "-f",
        "null",
        "NUL" if sys.platform == "win32" else "/dev/null",
    ]
    vol_proc = subprocess.run(vol_cmd, capture_output=True, text=True, check=False)
    mean_db = None
    max_db = None
    for line in vol_proc.stderr.splitlines():
        if "mean_volume:" in line:
            try:
                mean_db = float(line.split("mean_volume:")[1].strip().split()[0])
            except (IndexError, ValueError):
                pass
        elif "max_volume:" in line:
            try:
                max_db = float(line.split("max_volume:")[1].strip().split()[0])
            except (IndexError, ValueError):
                pass

    if mean_db is None or mean_db < -45.0:
        failures.append(f"Audio appears silent or too quiet (mean_volume={mean_db} dB)")

    return {
        "passed": len(failures) == 0,
        "failures": failures,
        "file": str(mp4_path),
        "size_bytes": size_bytes,
        "duration_seconds": round(duration, 3),
        "bit_rate": bit_rate,
        "video": (
            {
                "codec": video.get("codec_name"),
                "width": video.get("width"),
                "height": video.get("height"),
                "pix_fmt": video.get("pix_fmt"),
                "r_frame_rate": video.get("r_frame_rate"),
                "nb_frames": video.get("nb_frames"),
            }
            if video
            else None
        ),
        "audio": (
            {
                "codec": audio.get("codec_name"),
                "sample_rate": audio.get("sample_rate"),
                "channels": audio.get("channels"),
                "mean_volume_db": mean_db,
                "max_volume_db": max_db,
            }
            if audio
            else None
        ),
    }


def _assemble_multishot_preview(
    shot_records: list[dict[str, Any]],
    final_mp4: Path,
) -> float:
    """Assemble 6 cached Remotion shot MP4s + synchronized per-shot Hinglish narration + era ambience."""
    n = len(shot_records)
    inputs: list[str] = []
    for rec in shot_records:
        inputs.extend(["-i", rec["video_path"]])
    for rec in shot_records:
        inputs.extend(["-i", rec["audio_path"]])

    # Normalize every shot video stream to strict 30fps limited-range yuv420p,
    # then stitch with crisp documentary cuts inside each era and a 0.45s cross-dissolve
    # bridging the 1865 Wood Pulp Mill (Shot 4) -> 1990s Mobile R&D Lab (Shot 5)!
    vf_parts: list[str] = []
    for i in range(n):
        vf_parts.append(
            f"[{i}:v]fps={FPS},scale=in_range=full:out_range=limited,format=yuv420p,setsar=1,setpts=PTS-STARTPTS[v{i}]"
        )

    # Concatenate Shots 0..3 (1865 Mill Era) and Shots 4..5 (1990s Lab Era)
    vf_parts.append("[v0][v1][v2][v3]concat=n=4:v=1:a=0[era1865]")
    vf_parts.append("[v4][v5]concat=n=2:v=1:a=0[era1990]")

    era1865_dur = sum(r["shot_duration_seconds"] for r in shot_records[:4])
    xfade_dur = 0.45
    xfade_offset = max(0.5, era1865_dur - xfade_dur)
    total_duration = round(sum(r["shot_duration_seconds"] for r in shot_records) - xfade_dur, 3)

    vf_parts.append(
        f"[era1865][era1990]xfade=transition=fade:duration={xfade_dur:.2f}:offset={xfade_offset:.3f},format=yuv420p[vout]"
    )

    # Audio timeline: place each shot's loudnorm Hinglish narration at its exact shot start + lead_in
    af_parts: list[str] = []
    mix_labels: list[str] = []
    cursor = 0.0
    for i, rec in enumerate(shot_records):
        # Account for the 0.45s crossfade overlap starting at Shot 5 (index 4)
        shot_start = cursor - (xfade_dur if i >= 4 else 0.0)
        narr_start = max(0.0, shot_start + rec["lead_in_sec"])
        delay_ms = int(round(narr_start * 1000))
        rec["timeline_start_seconds"] = round(shot_start, 3)
        rec["narration_start_seconds"] = round(narr_start, 3)

        a_idx = n + i
        af_parts.append(
            f"[{a_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"loudnorm=I=-16:TP=-1.5:LRA=9,"
            f"adelay={delay_ms}|{delay_ms},"
            f"apad=whole_dur={total_duration:.3f}[narr{i}]"
        )
        mix_labels.append(f"[narr{i}]")
        cursor += rec["shot_duration_seconds"]

    # Era-matched original procedural atmospheric ambience (zero third-party stock audio):
    # Warm Nordic river/mill wooden low room tone during Shots 1–4, dissolving into subtle quiet R&D lab tone
    era1_end = round(era1865_dur, 3)
    era2_dur = round(max(1.0, total_duration - xfade_offset), 3)
    era2_delay_ms = int(round(xfade_offset * 1000))
    fade_out_era2 = max(0.5, era2_dur - 1.2)

    af_parts.append(
        f"anoisesrc=d={era1_end:.3f}:c=brown:r=48000:a=0.024,"
        f"lowpass=f=260,highpass=f=45,"
        f"afade=t=in:st=0:d=0.8,afade=t=out:st={max(0.2, era1_end - 0.8):.3f}:d=0.8,"
        f"aformat=channel_layouts=stereo,apad=whole_dur={total_duration:.3f}[amb1865]"
    )
    af_parts.append(
        f"anoisesrc=d={era2_dur:.3f}:c=pink:r=48000:a=0.011,"
        f"lowpass=f=180,highpass=f=55,"
        f"afade=t=in:st=0:d=0.7,afade=t=out:st={fade_out_era2:.3f}:d=1.1,"
        f"aformat=channel_layouts=stereo,adelay={era2_delay_ms}|{era2_delay_ms},"
        f"apad=whole_dur={total_duration:.3f}[amb1990]"
    )
    mix_labels.extend(["[amb1865]", "[amb1990]"])

    af_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95[aout]"
    )

    filter_complex = ";".join(vf_parts + af_parts)

    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        "[vout]",
        "-map",
        "[aout]",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-color_range",
        "tv",
        "-crf",
        "18",
        "-preset",
        "fast",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-movflags",
        "+faststart",
        "-t",
        f"{total_duration:.3f}",
        str(final_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not final_mp4.exists():
        raise PipelineBlockedError(f"FFmpeg multi-shot preview assembly failed: {proc.stderr.strip()}")
    return total_duration


def extract_shot_keyframes(mp4_path: Path, shot_records: list[dict[str, Any]], frames_dir: Path) -> list[str]:
    """Extract a mid-action PNG verification frame from every single shot in the assembled MP4."""
    frames_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[str] = []
    for idx, rec in enumerate(shot_records, start=1):
        mid_ts = round(rec["timeline_start_seconds"] + rec["shot_duration_seconds"] * 0.56, 2)
        out_png = frames_dir / f"{idx:02d}_{rec['id']}_{mid_ts:05.2f}s.png"
        cmd = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{mid_ts:.2f}",
            "-i",
            str(mp4_path),
            "-frames:v",
            "1",
            str(out_png),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode == 0 and out_png.exists():
            extracted.append(str(out_png))
    return extracted


def run_v11_cinematic_preview(
    pack: dict[str, Any],
    out_dir: Path,
    repo_root: Path,
    voice: str = DEFAULT_VOICE,
    render_video: bool = True,
    force_rerender: bool = False,
) -> dict[str, Any]:
    """Run the 30–60s multi-shot Nokia cinematic preview pipeline with per-shot caching."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = repo_root / "cache" / "v1_1"
    shots_cache_dir = cache_dir / "shots"
    shots_cache_dir.mkdir(parents=True, exist_ok=True)
    remotion_dir = repo_root / "remotion"

    # 1. Validate episode-specific cast & continuity
    cast_registry = build_cast_registry(pack)
    continuity_errors = validate_cast_continuity(pack, cast_registry)
    if continuity_errors:
        raise PipelineBlockedError("Cast continuity check failed:\n" + "\n".join(continuity_errors))
    cast_path = out_dir / "cast_registry.json"
    cast_path.write_text(json.dumps(cast_registry, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. Synthesize & cache expressive per-shot North Indian Hinglish voice beats
    remotion_hash = _hash_remotion_sources(remotion_dir)
    shot_records: list[dict[str, Any]] = []
    props_dir = out_dir / "shot_props"
    props_dir.mkdir(parents=True, exist_ok=True)

    for shot in NOKIA_PREVIEW_SHOTS:
        try:
            voice_info = synthesize_or_load_narration(
                narration=shot["narration"],
                cache_dir=cache_dir,
                voice=voice,
                rate=shot["voice_rate"],
                pitch="+0Hz",
                speech_override=shot["speech_text"],
            )
        except VoiceBlockedError as exc:
            raise PipelineBlockedError(f"Voice synthesis blocked on {shot['id']}: {exc}") from exc

        shot_duration = round(shot["lead_in_sec"] + voice_info["duration_seconds"] + shot["tail_pad_sec"], 2)
        shot_frames = int(round(shot_duration * FPS))
        shot_props = {
            "durationInFrames": shot_frames,
            "fps": FPS,
            "recreationLabel": shot["label"],
        }
        props_file = props_dir / f"{shot['id']}.json"
        props_file.write_text(json.dumps(shot_props, indent=2), encoding="utf-8")

        cache_key = _hash_payload(
            {
                "composition": shot["composition_id"],
                "props": shot_props,
                "remotion_src_hash": remotion_hash,
            }
        )
        cached_shot_mp4 = shots_cache_dir / f"{shot['id']}_{cache_key}.mp4"
        shot_records.append(
            {
                **shot,
                "audio_path": voice_info["path"],
                "audio_duration_seconds": voice_info["duration_seconds"],
                "audio_cache_hit": voice_info["cache_hit"],
                "shot_duration_seconds": shot_duration,
                "duration_in_frames": shot_frames,
                "props_file": str(props_file),
                "video_path": str(cached_shot_mp4),
                "video_cache_key": cache_key,
            }
        )

    planned_total = round(sum(r["shot_duration_seconds"] for r in shot_records) - 0.45, 2)
    if not (PREVIEW_MIN_SECONDS <= planned_total <= PREVIEW_MAX_SECONDS):
        raise PipelineBlockedError(
            f"Planned multi-shot preview duration ({planned_total:.2f}s) outside 30–60s target window"
        )

    # 3. Render each shot independently via Remotion (with per-shot caching & tiny temp footprint)
    verification: dict[str, Any] | None = None
    preview_frames: list[str] = []
    final_mp4 = out_dir / "nokia_cinematic_preview.mp4"

    if render_video:
        browser = find_browser_executable()
        if not browser:
            raise PipelineBlockedError(
                "No local Chrome/Edge executable found. Install Chrome/Edge or set REMOTION_BROWSER_EXECUTABLE."
            )

        for rec in shot_records:
            shot_out = Path(rec["video_path"])
            hit = not force_rerender and shot_out.exists() and shot_out.stat().st_size > 0
            rec["video_cache_hit"] = hit
            if not hit:
                _render_remotion_video(
                    remotion_dir=remotion_dir,
                    composition_id=rec["composition_id"],
                    props_path=Path(rec["props_file"]),
                    video_out=shot_out,
                    browser_executable=browser,
                )

        # 4. Assemble all 6 shots + expressive Hinglish narration + procedural era ambience via FFmpeg
        _assemble_multishot_preview(shot_records, final_mp4)

        # 5. Strict FFprobe + audio volume verification
        verification = verify_preview_mp4(final_mp4)
        (out_dir / "verification.json").write_text(
            json.dumps(verification, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        if not verification["passed"]:
            raise PipelineBlockedError(
                "Preview MP4 failed FFprobe verification:\n" + "\n".join(verification["failures"])
            )

        preview_frames = extract_shot_keyframes(final_mp4, shot_records, out_dir / "preview_frames")

    deps = collect_dependency_versions(repo_root)
    status = "READY_FOR_APPROVAL" if (render_video and verification and verification["passed"]) else "VOICE_AND_SHOTS_PREPARED"

    checkpoint = {
        "schema_version": "v1.1.1",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "planned_duration_seconds": planned_total,
        "shots": [
            {
                "id": r["id"],
                "shot_type": r["shot_type"],
                "composition_id": r["composition_id"],
                "voice_rate": r["voice_rate"],
                "audio_duration_seconds": r["audio_duration_seconds"],
                "shot_duration_seconds": r["shot_duration_seconds"],
                "video_cache_hit": r.get("video_cache_hit", False),
            }
            for r in shot_records
        ],
    }
    (out_dir / "checkpoint.json").write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")

    # 6. Rights, assets & dependencies manifest
    assets_manifest = {
        "schema_version": "v1.1.1",
        "episode_title": pack["title"],
        "mode": "cinematic_preview_30_60s",
        "paid_api_calls": 0,
        "third_party_visual_media": [],
        "original_assets": [
            {
                "id": "painterly_texture_and_grade_engine",
                "source": "remotion/src/engine/PainterlyOverlay.tsx",
                "rights": "original_created_in_repo",
            },
            {
                "id": "mill_worker_anatomical_rigs",
                "source": "remotion/src/engine/AnatomicalCharacters.tsx",
                "rights": "original_created_in_repo",
                "portrayal": "fictional_composite",
                "label": "Illustrative recreation",
            },
            {
                "id": "mobile_engineer_anatomical_rig",
                "source": "remotion/src/engine/MobileEngineerArt.tsx",
                "rights": "original_created_in_repo",
                "portrayal": "fictional_composite",
                "label": "Illustrative recreation",
            },
            {
                "id": "nokia_six_shot_cinematic_scenes",
                "source": "remotion/src/scenes/NokiaCinematicShots.tsx",
                "rights": "original_created_in_repo",
                "label": "Illustrative recreation",
            },
            {
                "id": "procedural_era_ambience_beds",
                "source": "FFmpeg anoisesrc brown/pink filtered era room tones",
                "rights": "original_procedurally_generated",
            },
            {
                "id": "north_indian_hinglish_narration",
                "source": "edge-tts (Microsoft Edge Neural, zero paid API)",
                "voice": voice,
                "rights": "preview_audition_requires_operator_voice_approval",
            },
        ],
        "historical_sources": [s for s in pack.get("sources", []) if s.get("id") in {"s1", "s2"}],
        "dependencies": deps,
    }
    manifest_path = out_dir / "assets_manifest.json"
    manifest_path.write_text(json.dumps(assets_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # 7. Human-readable review report
    lines = [
        f"# V1.1 Upgraded Cinematic 2D Preview Review — {pack['title']}",
        "",
        f"- **Status:** `{status}` (Operator visual + voice approval required before full documentary)",
        f"- **Voice:** `{voice}` (Natural male North Indian Hinglish with per-shot emotional pacing variation)",
        f"- **Total Preview Duration:** `{verification['duration_seconds'] if verification else planned_total}s` (Target: 30–60s)",
        f"- **Shot Count:** `{len(shot_records)}` distinct camera setups (wide establishing, macro object close-ups, IK medium action, Rembrandt character close-up, medium-close suspense)",
        "- **Labeling:** Persistent `Illustrative recreation` badge across all recreated historical scenes; zero invented dialogue or ungrounded claims.",
        "",
        "## Shot Breakdown",
    ]
    for idx, r in enumerate(shot_records, start=1):
        lines.append(
            f"{idx}. **`{r['id']}`** ({r['shot_type']}, {r['era']}, `{r['shot_duration_seconds']}s`, voice rate `{r['voice_rate']}` — *{r['tone']}*): {r['narration']}"
        )

    if verification:
        lines.extend(
            [
                "",
                "## FFprobe Verification",
                f"- **Output MP4:** `{final_mp4}`",
                f"- **Passed:** `{verification['passed']}`",
                f"- **Resolution:** `{verification['video']['width']}x{verification['video']['height']}` (`{verification['video']['codec']}` / `{verification['video']['pix_fmt']}` @ `{verification['video']['r_frame_rate']}`)",
                f"- **Duration:** `{verification['duration_seconds']}s` (`{verification['size_bytes']}` bytes)",
                f"- **Audio:** `{verification['audio']['codec']}` @ `{verification['audio']['sample_rate']} Hz`, mean `{verification['audio']['mean_volume_db']} dB`, peak `{verification['audio']['max_volume_db']} dB`",
            ]
        )

    lines.extend(
        [
            "",
            "## Rights & Safeguards",
            "- Paid API calls: `0`",
            "- Unlicensed third-party visuals: `0`",
            *[f"- Source `{s['id']}`: [{s['title']}]({s['url']}) ({s['publisher']})" for s in assets_manifest["historical_sources"]],
        ]
    )
    review_path = out_dir / "preview_review.md"
    review_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {
        "status": status,
        "output_mp4": str(final_mp4) if render_video else None,
        "review_path": str(review_path),
        "assets_manifest_path": str(manifest_path),
        "verification": verification,
        "preview_frames": preview_frames,
        "shots": shot_records,
    }
