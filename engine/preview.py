"""V1.2 Multi-Shot 30–60s Cinematic Preview Pipeline (Quality Gate 4).

Uses the Quality Gate 3 operator-approved Gemini TTS voice (`Achird` on
`gemini-2.5-flash-preview-tts`) with per-shot emotional storyteller direction,
per-shot audio & Remotion video caching, upgraded era-matched procedural
cinematic sound design, FFmpeg multi-shot assembly, and FFprobe verification.

Strictly prohibits silent or robotic fallbacks.
"""
from __future__ import annotations

import json
import time
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from engine.audio import VoiceBlockedError, probe_audio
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
from engine.tts import (
    GEMINI_TTS_DEFAULT_MODEL,
    NORTH_INDIAN_STORYTELLER_PROMPT,
    sha256_file,
    synthesize_gemini_tts,
)

PREVIEW_MIN_SECONDS = 30.0
PREVIEW_MAX_SECONDS = 60.0
APPROVED_PREVIEW_VOICE = "Achird"
APPROVED_PREVIEW_MODEL = GEMINI_TTS_DEFAULT_MODEL

# 6 purposeful cinematic shots: wide establishing -> macro grindstone -> IK medium worker ->
# Rembrandt character close-up -> timeline + macro handset lab -> medium-close engineer suspense.
# Every factual claim is grounded in episodes/nokia_pilot.json & episodes/nokia_research.json.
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
        "lead_in_sec": 0.65,
        "tail_pad_sec": 0.45,
        "narration": "Ek zamana tha, jab mobile phone ka matlab hi Nokia hua karta tha. Lekin kahani mein ek dilchasp twist hai.",
        "speech_text": "एक ज़माना था, जब mobile phone का मतलब ही Nokia हुआ करता था। लेकिन कहानी में एक दिलचस्प twist है।",
        "tone": "Warm intriguing hook with a natural pause before the twist",
        "director_note": "Start warm and familiar, pause gently before 'लेकिन कहानी में एक दिलचस्प twist है', conveying friendly curiosity.",
    },
    {
        "id": "shot_02_grindstone_closeup",
        "composition_id": "Shot02ObjectCloseupGrindstone",
        "shot_type": "object_closeup",
        "era": "1865",
        "character_ids": [],
        "claim_ids": ["c1"],
        "label": "Illustrative recreation",
        "voice_rate": "+2%",
        "lead_in_sec": 0.35,
        "tail_pad_sec": 0.45,
        "narration": "Nokia ki shuruaat kisi tech company se nahi, balki 1865 mein Finland ki ek wood pulp mill se hui thi.",
        "speech_text": "Nokia की शुरुआत किसी tech company के तौर पर नहीं, बल्कि 1865 में Finland की एक wood pulp mill से हुई थी।",
        "tone": "Engaging surprise and vivid discovery",
        "director_note": "Deliver with engaging surprise and crisp contrast between 'tech company' and 'wood pulp mill'.",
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
        "tail_pad_sec": 0.5,
        "narration": "Nadi ke paani se chalti bhari masheenein, aur lakdi se kagaz ka pulp banane ki mehnat. Door-door tak phone ka nishaan nahi tha.",
        "speech_text": "नदी के पानी से चलती भारी मशीनें, और लकड़ी से paper pulp बनाने की मेहनत। यहाँ दूर-दूर तक किसी phone का निशान नहीं था।",
        "tone": "Grounded tactile storytelling rhythm",
        "director_note": "Speak with grounded, tactile documentary warmth, letting the listener picture the water-powered mill.",
    },
    {
        "id": "shot_04_worker_closeup",
        "composition_id": "Shot04CloseupMillWorker",
        "shot_type": "character_closeup",
        "era": "1865",
        "character_ids": ["mill_worker"],
        "claim_ids": ["c1", "c2"],
        "label": "Illustrative recreation",
        "voice_rate": "-6%",
        "lead_in_sec": 0.45,
        "tail_pad_sec": 0.65,
        "narration": "Sochiye, ek chhoti-si paper mill se mobile technology ki duniya tak ka ye safar, kitna bada change tha.",
        "speech_text": "सोचिए... एक छोटी-सी paper mill से mobile technology की दुनिया तक का ये सफर, कितना बड़ा change था।",
        "tone": "Intimate reflective wonder",
        "director_note": "Lower your pace slightly with thoughtful wonder and a gentle reflective pause after 'सोचिए'.",
    },
    {
        "id": "shot_05_handset_lab_closeup",
        "composition_id": "Shot05ObjectCloseupHandsetLab",
        "shot_type": "object_closeup",
        "era": "1990s–2000s",
        "character_ids": ["mobile_engineer"],
        "claim_ids": ["c2"],
        "label": "Illustrative recreation",
        "voice_rate": "+3%",
        "lead_in_sec": 0.45,
        "tail_pad_sec": 0.5,
        "narration": "Waqt ke saath Nokia ne apna business badla, aur mobile phones ke liye poori duniya mein chha gaya.",
        "speech_text": "वक्त के साथ Nokia ने अपना business बदला, और mobile phones के लिए पूरी दुनिया में छा गया।",
        "tone": "Confident building momentum",
        "director_note": "Lift the energy subtly with confident, upbeat momentum matching Nokia's global mobile rise.",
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
        "narration": "Lekin kahani yahin khatam nahi hoti. Kyunki ek industry mein kamyabi, agli technology mein jeet ki guarantee nahi hoti.",
        "speech_text": "लेकिन कहानी यहीं खत्म नहीं होती। क्योंकि एक industry में कामयाबी... अगली technology में जीत की guarantee नहीं होती।",
        "tone": "Measured documentary suspense cliffhanger",
        "director_note": "Slow down into a calm, slightly deeper suspenseful documentary closing that leaves the viewer curious for the full episode.",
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


def _synthesize_or_load_preview_voice_beat(
    shot: dict[str, Any],
    cache_dir: Path,
    repo_root: Path,
    voice: str,
    model: str,
    bypass_cache: bool,
) -> dict[str, Any]:
    """Generate or load cached Gemini TTS narration beat for a single shot (no robotic fallback)."""
    style_prompt = f"{NORTH_INDIAN_STORYTELLER_PROMPT}\nShot delivery direction: {shot['director_note']}"
    cache_key = _hash_payload(
        {
            "provider": "gemini_tts",
            "model": model,
            "voice": voice,
            "style_prompt": style_prompt,
            "speech_text": shot["speech_text"],
        }
    )
    voice_cache_dir = cache_dir / "voice_gemini"
    voice_cache_dir.mkdir(parents=True, exist_ok=True)
    wav_path = voice_cache_dir / f"{shot['id']}_{voice.lower()}_{cache_key}.wav"

    if not bypass_cache and wav_path.exists() and wav_path.stat().st_size > 0:
        stats = probe_audio(wav_path)
        return {
            "provider": "gemini_tts",
            "model": model,
            "voice_id": voice,
            "cache_hit": True,
            "wav_path": str(wav_path),
            "wav_sha256": sha256_file(wav_path),
            **stats,
        }

    # Retry politely on transient rate limits while strictly surfacing any real API error
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            result = synthesize_gemini_tts(
                script=shot["speech_text"],
                voice_id=voice,
                out_wav=wav_path,
                repo_root=repo_root,
                model=model,
                style_prompt=style_prompt,
                bypass_cache=True,
                export_mp3=False,
            )
            result["cache_hit"] = False
            return result
        except VoiceBlockedError as exc:
            last_err = exc
            err_s = str(exc)
            # Only retry transient HTTP 429/503/network hiccups; fail immediately on missing key or 400/403
            if any(code in err_s for code in ("HTTP 429", "HTTP 503", "network request failed")) and attempt < 2:
                time.sleep(6 * (attempt + 1))
                continue
            raise
    assert last_err is not None
    raise last_err


def _assemble_multishot_preview(
    shot_records: list[dict[str, Any]],
    final_mp4: Path,
) -> float:
    """Assemble 6 cached Remotion shot MP4s + approved Achird Gemini TTS narration + cinematic sound design."""
    n = len(shot_records)
    inputs: list[str] = []
    for rec in shot_records:
        inputs.extend(["-i", rec["video_path"]])
    for rec in shot_records:
        inputs.extend(["-i", rec["audio_path"]])

    # Normalize every shot video stream to strict 30fps limited-range yuv420p,
    # crisp documentary cuts inside each era, and a 0.45s cross-dissolve bridging 1865 -> 1990s.
    vf_parts: list[str] = []
    for i in range(n):
        vf_parts.append(
            f"[{i}:v]fps={FPS},scale=in_range=full:out_range=limited,format=yuv420p,setsar=1,setpts=PTS-STARTPTS[v{i}]"
        )

    vf_parts.append("[v0][v1][v2][v3]concat=n=4:v=1:a=0[era1865]")
    vf_parts.append("[v4][v5]concat=n=2:v=1:a=0[era1990]")

    era1865_dur = sum(r["shot_duration_seconds"] for r in shot_records[:4])
    xfade_dur = 0.45
    xfade_offset = max(0.5, era1865_dur - xfade_dur)
    total_duration = round(sum(r["shot_duration_seconds"] for r in shot_records) - xfade_dur, 3)

    vf_parts.append(
        f"[era1865][era1990]xfade=transition=fade:duration={xfade_dur:.2f}:offset={xfade_offset:.3f},format=yuv420p[vout]"
    )

    # Audio timeline: loudnorm each Achird narration beat to -16 LUFS at its exact shot offset
    af_parts: list[str] = []
    mix_labels: list[str] = []
    cursor = 0.0
    for i, rec in enumerate(shot_records):
        shot_start = cursor - (xfade_dur if i >= 4 else 0.0)
        narr_start = max(0.0, shot_start + rec["lead_in_sec"])
        delay_ms = int(round(narr_start * 1000))
        rec["timeline_start_seconds"] = round(shot_start, 3)
        rec["narration_start_seconds"] = round(narr_start, 3)

        a_idx = n + i
        af_parts.append(
            f"[{a_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"highpass=f=65,loudnorm=I=-16:TP=-1.5:LRA=9,"
            f"adelay={delay_ms}|{delay_ms},"
            f"apad=whole_dur={total_duration:.3f}[narr{i}]"
        )
        mix_labels.append(f"[narr{i}]")
        cursor += rec["shot_duration_seconds"]

    # Section 8 Cinematic Sound Design (100% original procedural FFmpeg audio, zero unlicensed stock music):
    # 1. Warm Nordic river/mill ambience bed for Shots 1–4 (-29 dB)
    # 2. Subtle quiet electronics lab room tone for Shots 5–6 (-32 dB)
    # 3. Warm low documentary harmonic pad (D2 + A2 soft sine fifth at -31 dB) unifying the emotional arc
    era1_end = round(era1865_dur, 3)
    era2_dur = round(max(1.0, total_duration - xfade_offset), 3)
    era2_delay_ms = int(round(xfade_offset * 1000))
    fade_out_era2 = max(0.5, era2_dur - 1.3)
    fade_out_pad = max(0.5, total_duration - 2.0)

    af_parts.append(
        f"anoisesrc=d={era1_end:.3f}:c=brown:r=48000:a=0.024,"
        f"lowpass=f=280,highpass=f=45,"
        f"afade=t=in:st=0:d=0.9,afade=t=out:st={max(0.2, era1_end - 0.85):.3f}:d=0.85,"
        f"aformat=channel_layouts=stereo,apad=whole_dur={total_duration:.3f}[amb1865]"
    )
    af_parts.append(
        f"anoisesrc=d={era2_dur:.3f}:c=pink:r=48000:a=0.011,"
        f"lowpass=f=190,highpass=f=55,"
        f"afade=t=in:st=0:d=0.7,afade=t=out:st={fade_out_era2:.3f}:d=1.2,"
        f"aformat=channel_layouts=stereo,adelay={era2_delay_ms}|{era2_delay_ms},"
        f"apad=whole_dur={total_duration:.3f}[amb1990]"
    )
    af_parts.append(
        f"aevalsrc='0.014*sin(2*PI*73.42*t)+0.009*sin(2*PI*110.0*t)+0.004*sin(2*PI*146.83*t)':s=48000:d={total_duration:.3f},"
        f"lowpass=f=220,afade=t=in:st=0:d=1.5,afade=t=out:st={fade_out_pad:.3f}:d=1.9,"
        f"aformat=channel_layouts=stereo[scorepad]"
    )
    mix_labels.extend(["[amb1865]", "[amb1990]", "[scorepad]"])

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
    voice: str = APPROVED_PREVIEW_VOICE,
    model: str = APPROVED_PREVIEW_MODEL,
    render_video: bool = True,
    force_rerender: bool = False,
    bypass_voice_cache: bool = False,
) -> dict[str, Any]:
    """Run Quality Gate 4: 30–60s multi-shot Nokia preview with approved Gemini TTS Achird voice."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = repo_root / "cache" / "v1_2"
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

    # 2. Synthesize & cache per-shot Gemini TTS Achird narration beats (with polite rate spacing)
    remotion_hash = _hash_remotion_sources(remotion_dir)
    shot_records: list[dict[str, Any]] = []
    props_dir = out_dir / "shot_props"
    props_dir.mkdir(parents=True, exist_ok=True)

    for idx, shot in enumerate(NOKIA_PREVIEW_SHOTS):
        try:
            voice_info = _synthesize_or_load_preview_voice_beat(
                shot=shot,
                cache_dir=cache_dir,
                repo_root=repo_root,
                voice=voice,
                model=model,
                bypass_cache=bypass_voice_cache,
            )
            if not voice_info.get("cache_hit") and idx < len(NOKIA_PREVIEW_SHOTS) - 1:
                time.sleep(2.5)
        except VoiceBlockedError as exc:
            raise PipelineBlockedError(f"Gemini TTS voice blocked on {shot['id']}: {exc}") from exc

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
                "audio_path": voice_info["wav_path"],
                "audio_sha256": voice_info["wav_sha256"],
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

    # 3. Render each shot independently via Remotion
    verification: dict[str, Any] | None = None
    preview_frames: list[str] = []
    final_mp4 = out_dir / "nokia_cinematic_preview_v12.mp4"

    if render_video:
        browser = find_browser_executable()
        if not browser:
            raise PipelineBlockedError(
                "No local Chrome/Chromium/Edge executable found. Install Chromium or set REMOTION_BROWSER_EXECUTABLE."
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

        # 4. Assemble all 6 shots + Achird Gemini TTS narration + cinematic sound design via FFmpeg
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
    status = "READY_FOR_PREVIEW_APPROVAL" if (render_video and verification and verification["passed"]) else "VOICE_AND_SHOTS_PREPARED"

    checkpoint = {
        "schema_version": "v1.2",
        "gate": "Quality Gate 4 — Cinematic 30–60s Preview Approval",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "voice_provider": "gemini_tts",
        "voice_model": model,
        "voice_id": voice,
        "planned_duration_seconds": planned_total,
        "shots": [
            {
                "id": r["id"],
                "shot_type": r["shot_type"],
                "composition_id": r["composition_id"],
                "audio_duration_seconds": r["audio_duration_seconds"],
                "audio_sha256": r["audio_sha256"],
                "shot_duration_seconds": r["shot_duration_seconds"],
                "video_cache_hit": r.get("video_cache_hit", False),
            }
            for r in shot_records
        ],
    }
    (out_dir / "checkpoint.json").write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")

    # 6. Rights, assets & dependencies manifest
    assets_manifest = {
        "schema_version": "v1.2",
        "episode_title": pack["title"],
        "mode": "cinematic_preview_30_60s_gate4",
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
                "id": "procedural_sound_design_and_score_pad",
                "source": "FFmpeg procedural era ambience + warm low D/A harmonic documentary pad",
                "rights": "original_procedurally_generated",
            },
            {
                "id": "approved_gemini_tts_narration",
                "source": f"gemini_tts ({model})",
                "voice_id": voice,
                "rights": "operator_approved_gate3_voice",
            },
        ],
        "historical_sources": [s for s in pack.get("sources", []) if s.get("id") in {"s1", "s2"}],
        "dependencies": deps,
    }
    manifest_path = out_dir / "assets_manifest.json"
    manifest_path.write_text(json.dumps(assets_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # 7. Human-readable review report
    lines = [
        f"# V1.2 Quality Gate 4 — Cinematic 2D Preview Review ({pack['title']})",
        "",
        f"- **Status:** `{status}` (Manual preview approval required before Quality Gate 5 full documentary render)",
        f"- **Approved Narrator Voice:** `gemini_tts` / `{model}` / **`{voice}`** (Quality Gate 3 approved)",
        f"- **Total Preview Duration:** `{verification['duration_seconds'] if verification else planned_total}s` (Target: 30–60s)",
        f"- **Shot Count:** `{len(shot_records)}` distinct camera setups (wide establishing, macro grindstone, IK medium action, Rembrandt close-up, timeline + macro lab, medium-close suspense)",
        "- **Labeling:** Persistent `Illustrative recreation` badge; zero invented dialogue, zero unlicensed stock visuals, zero robotic fallbacks.",
        "",
        "## Shot Breakdown & Audio Provenance",
    ]
    for idx, r in enumerate(shot_records, start=1):
        lines.append(
            f"{idx}. **`{r['id']}`** ({r['shot_type']}, {r['era']}, `{r['shot_duration_seconds']}s`, audio `{r['audio_duration_seconds']}s`, SHA-256 `{r['audio_sha256'][:12]}…` — *{r['tone']}*): {r['narration']}"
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
