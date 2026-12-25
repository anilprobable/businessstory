"""BusinessStory V1.3 Reusable Full 10–15 Minute Documentary Production Pipeline.

Topic-agnostic, chapter-resumable documentary production engine:
- Supports any company spec (decline chapter is optional when `has_decline: false`).
- Uses Quality Gate 3 approved Gemini TTS voice (`Achird`, `gemini-2.5-flash-preview-tts`)
  with 1 API call per chapter (10 calls total for a 10–15 min documentary) + persistent
  content-hash voice & chapter-render caching + automatic checkpoint/resume.
- Permanently disables robotic/silent fallbacks.
- Runs Section 17 QC (FFprobe, blackdetect blank-frame scan, volumedetect, claim/cast/label audit).
- Exports all Section 18–19 deliverables including SRT subtitles, 1280x720 YouTube thumbnail,
  3 title alternatives, measured chapter timestamps, API cost report, and downloadable ZIP.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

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

DOC_MIN_SECONDS = 600.0
DOC_MAX_SECONDS = 900.0
DEFAULT_APPROVED_VOICE = "Achird"
DEFAULT_APPROVED_MODEL = GEMINI_TTS_DEFAULT_MODEL

ALLOWED_TEMPLATES = {
    "nostalgia_hook",
    "wide_historic_mill",
    "macro_grindstone",
    "medium_mill_worker",
    "closeup_mill_worker",
    "business_model_diagram",
    "rd_lab_over_shoulder",
    "macro_product_workbench",
    "global_expansion_map",
    "comparison_chart",
    "boardroom_strategy",
    "verified_evidence_card",
    "modern_reinvention_skyline",
    "medium_engineer_suspense",
    "business_timeline",
    "lessons_takeaway",
}

ALLOWED_PALETTES = {
    "mill_1865",
    "growth_boom",
    "lab_1990s",
    "tension_drama",
    "hope_reinvention",
}


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40] or "documentary"


def _fmt_srt(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    h = ms_total // 3_600_000
    rem = ms_total % 3_600_000
    m = rem // 60_000
    rem %= 60_000
    s = rem // 1000
    ms = rem % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _fmt_mmss(seconds: float) -> str:
    sec_int = max(0, int(round(seconds)))
    return f"{sec_int // 60:02d}:{sec_int % 60:02d}"


def _split_caption_sentences(text: str) -> list[str]:
    """Split conversational Hinglish narration into natural readable subtitle chunks (<= 78 chars)."""
    raw_sentences = [s.strip() for s in re.split(r"(?<=[।.?!])\s+", text.strip()) if s.strip()]
    chunks: list[str] = []
    for sent in raw_sentences:
        if len(sent) <= 84:
            chunks.append(sent)
            continue
        # Split gracefully on commas/dashes first, then balanced midpoint
        parts = [p.strip() for p in re.split(r"(?<=[,—–-])\s+", sent) if p.strip()]
        buf = ""
        for p in parts:
            if not buf:
                buf = p
            elif len(buf) + 1 + len(p) <= 84:
                buf = f"{buf} {p}"
            else:
                chunks.append(buf)
                buf = p
        if buf:
            chunks.append(buf)
    return chunks or [text.strip()]


def validate_v13_episode(pack: dict[str, Any]) -> list[str]:
    """Validate a reusable V1.3 full documentary episode specification."""
    errors: list[str] = []
    if not isinstance(pack, dict):
        return ["Episode pack must be a JSON object"]

    if not pack.get("company") or not pack.get("title"):
        errors.append("Episode pack requires `company` and `title`")
    if pack.get("visual_style") != "cinematic_2d":
        errors.append("Episode visual_style must be `cinematic_2d`")
    if pack.get("character_policy") != "episode_specific":
        errors.append("Episode character_policy must be `episode_specific` (no fixed presenter)")

    sources = pack.get("sources", [])
    claims = pack.get("claims", [])
    chapters = pack.get("chapters", [])
    if not sources or not claims or not chapters:
        return errors + ["sources, claims, and chapters are required"]

    source_ids: set[str] = set()
    for s in sources:
        sid = s.get("id")
        parsed = urlsplit(str(s.get("url", "")))
        if not sid or sid in source_ids:
            errors.append(f"Missing or duplicate source id: {sid}")
        else:
            source_ids.add(sid)
        if parsed.scheme != "https" or not parsed.hostname:
            errors.append(f"Source {sid} requires valid HTTPS URL")

    claim_ids: set[str] = set()
    for c in claims:
        cid = c.get("id")
        if not cid or cid in claim_ids:
            errors.append(f"Missing or duplicate claim id: {cid}")
        else:
            claim_ids.add(cid)
        refs = c.get("source_ids", [])
        if not refs or any(r not in source_ids for r in refs):
            errors.append(f"Claim {cid} references invalid source_ids")

    if len(chapters) < 6:
        errors.append(f"Full 10–15 min documentary requires at least 6 chapters; found {len(chapters)}")

    total_target_sec = 0.0
    total_shots = 0
    templates_used: set[str] = set()
    all_scenes_for_cast: list[dict[str, Any]] = []

    for ch in chapters:
        cid = ch.get("id")
        if not cid or not ch.get("title"):
            errors.append(f"Chapter missing id/title: {cid}")
            continue
        if not ch.get("narration_display") or not ch.get("speech_text"):
            errors.append(f"Chapter {cid} requires narration_display and speech_text")
        if not ch.get("emotional_direction"):
            errors.append(f"Chapter {cid} missing emotional_direction for Achird voice")
        if ch.get("palette_mode") not in ALLOWED_PALETTES:
            errors.append(f"Chapter {cid} has invalid palette_mode: {ch.get('palette_mode')}")
        qa = ch.get("story_framework", {})
        for qk in ("what_happened", "why_it_happened", "decision_made", "business_impact", "what_next", "viewer_lesson"):
            if not isinstance(qa.get(qk), str) or not qa[qk].strip():
                errors.append(f"Chapter {cid} missing story_framework.{qk}")

        ch_claims = ch.get("claim_ids", [])
        if ch.get("kind", "factual") == "factual":
            if not ch_claims or any(c not in claim_ids for c in ch_claims):
                errors.append(f"Factual chapter {cid} must reference valid claim_ids")

        target_sec = float(ch.get("target_seconds", 0))
        if target_sec < 25:
            errors.append(f"Chapter {cid} target_seconds too short: {target_sec}s")
        total_target_sec += target_sec

        shots = ch.get("shots", [])
        if not isinstance(shots, list) or len(shots) < 3:
            errors.append(f"Chapter {cid} requires at least 3 dynamic visual shots (avoid static slideshow)")
            continue
        for sh in shots:
            total_shots += 1
            tmpl = sh.get("template")
            if tmpl not in ALLOWED_TEMPLATES:
                errors.append(f"Shot {sh.get('id')} has unsupported template: {tmpl}")
            else:
                templates_used.add(tmpl)
            if not sh.get("label"):
                errors.append(f"Shot {sh.get('id')} missing recreation/evidence/visualization label")
            if tmpl == "verified_evidence_card" and sh.get("label") != "Verified historical source":
                errors.append(f"Evidence shot {sh.get('id')} must use 'Verified historical source' label")
            all_scenes_for_cast.append(
                {
                    "id": sh.get("id"),
                    "visual_type": "character" if sh.get("character_ids") else "illustration",
                    "narration_mode": "offscreen",
                    "label": sh.get("label"),
                    "character_ids": sh.get("character_ids", []),
                    "claim_ids": ch_claims,
                    "direction": {"character_action": sh.get("action_note", "Dynamic scene action")},
                }
            )

    if not (DOC_MIN_SECONDS <= total_target_sec <= DOC_MAX_SECONDS):
        errors.append(f"Planned total duration {total_target_sec:.0f}s outside 10–15 min (600–900s) target")
    if len(templates_used) < 6:
        errors.append(f"Full documentary requires high visual variety (>=6 templates); found {len(templates_used)}")

    # Cast continuity check
    cast_reg = build_cast_registry(
        {
            "title": pack.get("title", ""),
            "character_policy": pack.get("character_policy"),
            "sources": sources,
            "claims": claims,
            "characters": pack.get("characters", []),
            "scenes": all_scenes_for_cast,
        }
    )
    errors.extend(validate_cast_continuity({"scenes": all_scenes_for_cast}, cast_reg))

    # YouTube metadata check
    yt = pack.get("youtube", {})
    if len(yt.get("alternative_titles", [])) < 3:
        errors.append("YouTube metadata must provide at least 3 alternative titles")

    return errors


def _synthesize_chapter_audio(
    chapter: dict[str, Any],
    cache_dir: Path,
    repo_root: Path,
    voice: str,
    model: str,
    bypass_voice_cache: bool,
) -> dict[str, Any]:
    """Synthesize or load cached Gemini TTS Achird narration for a complete chapter (1 API call/chapter)."""
    style_prompt = (
        f"{NORTH_INDIAN_STORYTELLER_PROMPT}\n"
        f"Chapter context: {chapter['title']}\n"
        f"Emotional delivery direction: {chapter['emotional_direction']}"
    )
    cache_key = _hash_payload(
        {
            "provider": "gemini_tts",
            "model": model,
            "voice": voice,
            "style_prompt": style_prompt,
            "speech_text": chapter["speech_text"],
        }
    )
    voice_dir = cache_dir / "voice"
    voice_dir.mkdir(parents=True, exist_ok=True)
    wav_path = voice_dir / f"{chapter['id']}_{voice.lower()}_{cache_key}.wav"

    if not bypass_voice_cache and wav_path.exists() and wav_path.stat().st_size > 0:
        stats = probe_audio(wav_path)
        return {
            "provider": "gemini_tts",
            "model": model,
            "voice_id": voice,
            "cache_hit": True,
            "api_calls_made": 0,
            "wav_path": str(wav_path),
            "wav_sha256": sha256_file(wav_path),
            **stats,
        }

    last_err: Exception | None = None
    for attempt in range(4):
        try:
            res = synthesize_gemini_tts(
                script=chapter["speech_text"],
                voice_id=voice,
                out_wav=wav_path,
                repo_root=repo_root,
                model=model,
                style_prompt=style_prompt,
                bypass_cache=True,
                export_mp3=False,
                timeout_seconds=120,
            )
            res["cache_hit"] = False
            res["api_calls_made"] = 1
            return res
        except VoiceBlockedError as exc:
            last_err = exc
            err_s = str(exc)
            if any(code in err_s for code in ("HTTP 429", "HTTP 503", "network request failed")) and attempt < 3:
                wait_s = 12 * (attempt + 1)
                time.sleep(wait_s)
                continue
            raise
    assert last_err is not None
    raise last_err


def _allocate_shot_frames(shots: list[dict[str, Any]], total_frames: int) -> list[int]:
    """Allocate exact chapter frames proportionally across dynamic shots (guarantees sum == total_frames)."""
    weights = [max(0.5, float(sh.get("weight", 1.0))) for sh in shots]
    total_w = sum(weights)
    allocated = [max(45, int(round((w / total_w) * total_frames))) for w in weights]
    diff = total_frames - sum(allocated)
    allocated[-1] = max(45, allocated[-1] + diff)
    return allocated


def _assemble_full_documentary(
    chapter_records: list[dict[str, Any]],
    final_mp4: Path,
    final_narration_wav: Path,
    final_narration_mp3: Path,
) -> float:
    """Assemble all chapter videos + normalized Achird audio + ducked procedural sound design via FFmpeg."""
    n = len(chapter_records)
    inputs: list[str] = []
    for rec in chapter_records:
        inputs.extend(["-i", rec["video_path"]])
    for rec in chapter_records:
        inputs.extend(["-i", rec["audio_path"]])

    # 1. Concatenate chapter videos cleanly at strict 30fps limited-range yuv420p
    vf_parts: list[str] = []
    v_labels: list[str] = []
    for i in range(n):
        vf_parts.append(
            f"[{i}:v]fps={FPS},scale=in_range=full:out_range=limited,format=yuv420p,setsar=1,setpts=PTS-STARTPTS[v{i}]"
        )
        v_labels.append(f"[v{i}]")
    vf_parts.append(f"{''.join(v_labels)}concat=n={n}:v=1:a=0,format=yuv420p[vout]")

    # 2. Build synchronized clean narration track (each chapter starts at exact chapter offset + lead_in)
    total_duration = round(sum(r["chapter_duration_seconds"] for r in chapter_records), 3)
    af_parts: list[str] = []
    narr_labels: list[str] = []
    cursor = 0.0
    for i, rec in enumerate(chapter_records):
        rec["timeline_start_seconds"] = round(cursor, 3)
        narr_start = cursor + rec["lead_in_sec"]
        rec["narration_start_seconds"] = round(narr_start, 3)
        delay_ms = int(round(narr_start * 1000))
        a_idx = n + i
        af_parts.append(
            f"[{a_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"highpass=f=65,loudnorm=I=-16:TP=-1.5:LRA=9,"
            f"adelay={delay_ms}|{delay_ms},"
            f"apad=whole_dur={total_duration:.3f}[narr{i}]"
        )
        narr_labels.append(f"[narr{i}]")
        cursor += rec["chapter_duration_seconds"]

    # Export clean narration-only WAV & MP3 deliverable first
    narr_filter = ";".join(af_parts) + f";{''.join(narr_labels)}amix=inputs={n}:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[narr_all]"
    narr_inputs: list[str] = []
    for rec in chapter_records:
        narr_inputs.extend(["-i", rec["audio_path"]])
    # Re-index audio inputs for standalone narration mix (0..n-1)
    standalone_af = []
    for i, rec in enumerate(chapter_records):
        delay_ms = int(round(rec["narration_start_seconds"] * 1000))
        standalone_af.append(
            f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"highpass=f=65,loudnorm=I=-16:TP=-1.5:LRA=9,"
            f"adelay={delay_ms}|{delay_ms},"
            f"apad=whole_dur={total_duration:.3f}[sn{i}]"
        )
    standalone_fc = ";".join(standalone_af) + f";{''.join(f'[sn{i}]' for i in range(n))}amix=inputs={n}:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[na]"

    cmd_wav = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        *narr_inputs,
        "-filter_complex", standalone_fc,
        "-map", "[na]",
        "-c:a", "pcm_s16le", "-ar", "48000",
        "-t", f"{total_duration:.3f}",
        str(final_narration_wav),
    ]
    p_wav = subprocess.run(cmd_wav, capture_output=True, text=True, check=False)
    if p_wav.returncode != 0:
        raise PipelineBlockedError(f"FFmpeg final narration WAV failed: {p_wav.stderr.strip()}")

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(final_narration_wav),
            "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000",
            str(final_narration_mp3),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    # 3. Assemble final video + ducked subtle documentary soundscape (warm low pad + soft era ambience)
    fade_out = max(1.0, total_duration - 2.5)
    video_inputs = []
    for rec in chapter_records:
        video_inputs.extend(["-i", rec["video_path"]])
    video_inputs.extend(["-i", str(final_narration_wav)])
    narr_idx = n

    final_fc = (
        ";".join(vf_parts)
        + f";[{narr_idx}:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[voice_main][voice_sc];"
        f"anoisesrc=d={total_duration:.3f}:c=brown:r=48000:a=0.016,"
        f"lowpass=f=240,highpass=f=45,"
        f"afade=t=in:st=0:d=1.2,afade=t=out:st={fade_out:.3f}:d=2.4,"
        f"aformat=channel_layouts=stereo[amb_bed];"
        f"aevalsrc='0.013*sin(2*PI*73.42*t)+0.008*sin(2*PI*110.0*t)+0.004*sin(2*PI*146.83*t)':s=48000:d={total_duration:.3f},"
        f"lowpass=f=210,afade=t=in:st=0:d=2.0,afade=t=out:st={fade_out:.3f}:d=2.4,"
        f"aformat=channel_layouts=stereo[score_pad];"
        f"[amb_bed][score_pad]amix=inputs=2:duration=first:normalize=0[bg_raw];"
        f"[bg_raw][voice_sc]sidechaincompress=threshold=0.03:ratio=4:attack=80:release=450[bg_ducked];"
        f"[voice_main][bg_ducked]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95[aout]"
    )

    cmd_final = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        *video_inputs,
        "-filter_complex", final_fc,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-color_range", "tv",
        "-crf", "19",
        "-preset", "fast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-movflags", "+faststart",
        "-t", f"{total_duration:.3f}",
        str(final_mp4),
    ]
    p_fin = subprocess.run(cmd_final, capture_output=True, text=True, check=False)
    if p_fin.returncode != 0 or not final_mp4.exists():
        raise PipelineBlockedError(f"FFmpeg final documentary assembly failed: {p_fin.stderr.strip()}")
    return total_duration


def verify_full_documentary_mp4(mp4_path: Path, enforce_full_duration: bool = True) -> dict[str, Any]:
    """Run Section 17 QC: FFprobe resolution/codec/duration + volumedetect + blackdetect blank-frame scan."""
    if not mp4_path.exists() or mp4_path.stat().st_size == 0:
        raise PipelineBlockedError(f"Documentary MP4 missing or empty: {mp4_path}")

    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4_path)],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        raise PipelineBlockedError(f"FFprobe failed: {proc.stderr.strip()}")
    probe = json.loads(proc.stdout)
    fmt = probe.get("format", {})
    streams = probe.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(fmt.get("duration", 0.0))

    failures: list[str] = []
    if not video:
        failures.append("Missing video stream")
    else:
        if int(video.get("width", 0)) != TARGET_WIDTH or int(video.get("height", 0)) != TARGET_HEIGHT:
            failures.append(f"Expected 1920x1080, got {video.get('width')}x{video.get('height')}")
        if video.get("codec_name") != "h264":
            failures.append(f"Expected h264 codec, got {video.get('codec_name')}")
        if video.get("pix_fmt") != "yuv420p":
            failures.append(f"Expected yuv420p, got {video.get('pix_fmt')}")
    if not audio:
        failures.append("Missing audio stream")
    if enforce_full_duration and not (DOC_MIN_SECONDS <= duration <= DOC_MAX_SECONDS):
        failures.append(f"Duration {duration:.2f}s outside 10–15 min (600–900s) target window")

    # Audio loudness check
    null_sink = "NUL" if sys.platform == "win32" else "/dev/null"
    v_proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(mp4_path), "-af", "volumedetect", "-f", "null", null_sink],
        capture_output=True, text=True, check=False,
    )
    mean_db = max_db = None
    for line in v_proc.stderr.splitlines():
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
    if mean_db is None or mean_db < -42.0:
        failures.append(f"Audio track too quiet or silent (mean_volume={mean_db} dB)")

    # Blank-frame check via blackdetect (flag any mid-video black stretch > 2.0s away from fade-in/out)
    b_proc = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-i", str(mp4_path),
            "-vf", "blackdetect=d=2.0:pix_th=0.08",
            "-an", "-f", "null", null_sink,
        ],
        capture_output=True, text=True, check=False,
    )
    unintended_blanks: list[str] = []
    for line in b_proc.stderr.splitlines():
        if "black_start:" in line:
            m_start = re.search(r"black_start:([0-9.]+)", line)
            m_end = re.search(r"black_end:([0-9.]+)", line)
            if m_start and m_end:
                bs, be = float(m_start.group(1)), float(m_end.group(1))
                if bs > 2.5 and be < duration - 2.5:
                    unintended_blanks.append(f"{bs:.2f}s–{be:.2f}s")
    if unintended_blanks:
        failures.append(f"Unintended blank black frames detected mid-video: {', '.join(unintended_blanks)}")

    return {
        "passed": len(failures) == 0,
        "failures": failures,
        "file": str(mp4_path),
        "size_bytes": int(fmt.get("size", 0)),
        "duration_seconds": round(duration, 3),
        "bit_rate": int(fmt.get("bit_rate", 0)) if fmt.get("bit_rate") else 0,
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
        "unintended_blank_segments": unintended_blanks,
    }


def _render_thumbnail_still(
    remotion_dir: Path,
    thumb_props: dict[str, str],
    out_png: Path,
    browser_executable: str,
) -> None:
    npx_cmd = "npx.cmd" if sys.platform == "win32" else "npx"
    props_file = out_png.parent / "thumbnail_props.json"
    props_file.write_text(json.dumps(thumb_props, ensure_ascii=False, indent=2), encoding="utf-8")
    cmd = [
        npx_cmd, "remotion", "still", "src/index.ts", "NokiaThumbnail",
        str(out_png.resolve()),
        f"--props={props_file.resolve()}",
        f"--browser-executable={browser_executable}",
        "--overwrite",
    ]
    subprocess.run(cmd, cwd=str(remotion_dir), capture_output=True, text=True, check=False)


def _generate_synchronized_srt(chapter_records: list[dict[str, Any]], srt_path: Path) -> int:
    """Generate accurate non-overlapping Hinglish SRT subtitles synchronized to measured chapter audio."""
    blocks: list[str] = []
    cue_idx = 1
    for rec in chapter_records:
        chunks = _split_caption_sentences(rec["narration_display"])
        total_chars = max(1, sum(len(c) for c in chunks))
        start_base = rec["narration_start_seconds"]
        audio_dur = rec["audio_duration_seconds"]
        cursor = start_base
        for c_i, chunk in enumerate(chunks):
            span = (len(chunk) / total_chars) * audio_dur
            end_ts = min(start_base + audio_dur, cursor + max(1.2, span))
            if c_i == len(chunks) - 1:
                end_ts = start_base + audio_dur
            if end_ts <= cursor:
                end_ts = cursor + 0.5
            # Wrap long single subtitle nicely onto 2 balanced lines
            display = chunk
            if len(chunk) > 46:
                words = chunk.split()
                mid = len(words) // 2
                display = " ".join(words[:mid]) + "\n" + " ".join(words[mid:])
            blocks.append(f"{cue_idx}\n{_fmt_srt(cursor)} --> {_fmt_srt(end_ts - 0.04)}\n{display}\n")
            cursor = end_ts
            cue_idx += 1
    srt_path.write_text("\n".join(blocks), encoding="utf-8")
    return cue_idx - 1


def produce_full_documentary(
    pack: dict[str, Any],
    out_dir: Path,
    repo_root: Path,
    voice: str = DEFAULT_APPROVED_VOICE,
    model: str = DEFAULT_APPROVED_MODEL,
    render_video: bool = True,
    force_rerender: bool = False,
    bypass_voice_cache: bool = False,
    only_chapters: list[str] | None = None,
) -> dict[str, Any]:
    """Execute the full reusable V1.3 10–15 min documentary pipeline with chapter checkpoints & ZIP packaging."""
    errors = validate_v13_episode(pack)
    if errors:
        raise PipelineBlockedError("V1.3 Episode Validation BLOCKED:\n" + "\n".join(errors))

    out_dir.mkdir(parents=True, exist_ok=True)
    slug = _slugify(pack["company"])
    cache_dir = repo_root / "cache" / "v1_3" / slug
    chapters_cache_dir = cache_dir / "chapters"
    chapters_cache_dir.mkdir(parents=True, exist_ok=True)
    remotion_dir = repo_root / "remotion"

    log_lines: list[str] = []

    def log(msg: str) -> None:
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        line = f"[{stamp}] {msg}"
        log_lines.append(line)
        print(line, flush=True)

    log(f"Starting V1.3 full documentary production for '{pack['company']}' using {model}/{voice}")

    # 1. Cast registry & continuity export
    all_scenes = [
        {
            "id": sh["id"],
            "visual_type": "character" if sh.get("character_ids") else "illustration",
            "narration_mode": "offscreen",
            "label": sh["label"],
            "character_ids": sh.get("character_ids", []),
            "claim_ids": ch.get("claim_ids", []),
            "direction": {"character_action": sh.get("action_note", "")},
        }
        for ch in pack["chapters"]
        for sh in ch["shots"]
    ]
    cast_registry = build_cast_registry(
        {
            "title": pack["title"],
            "character_policy": pack["character_policy"],
            "sources": pack["sources"],
            "claims": pack["claims"],
            "characters": pack["characters"],
            "scenes": all_scenes,
        }
    )
    cast_path = out_dir / "cast_registry.json"
    cast_path.write_text(json.dumps(cast_registry, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. Chapter-by-chapter checkpointed synthesis & Remotion rendering
    remotion_hash = _hash_remotion_sources(remotion_dir)
    props_dir = out_dir / "chapter_props"
    props_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = out_dir / "checkpoint.json"

    selected_chapters = [
        ch for ch in pack["chapters"] if not only_chapters or ch["id"] in set(only_chapters)
    ]

    api_calls_total = 0
    voice_cache_hits = 0
    video_cache_hits = 0
    tts_chars_sent = 0
    chapter_records: list[dict[str, Any]] = []

    browser = find_browser_executable() if render_video else None
    if render_video and not browser:
        raise PipelineBlockedError(
            "No Chrome/Chromium/Edge browser found for Remotion. Install Chromium or set REMOTION_BROWSER_EXECUTABLE."
        )

    for ch_idx, ch in enumerate(selected_chapters, start=1):
        cid = ch["id"]
        log(f"Chapter {ch_idx:02d}/{len(selected_chapters):02d} [{cid}] — synthesizing/loading {voice} narration")
        try:
            voice_info = _synthesize_chapter_audio(
                chapter=ch,
                cache_dir=cache_dir,
                repo_root=repo_root,
                voice=voice,
                model=model,
                bypass_voice_cache=bypass_voice_cache,
            )
        except VoiceBlockedError as exc:
            log(f"BLOCKED on chapter {cid} voice: {exc}")
            (out_dir / "execution.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
            checkpoint_path.write_text(
                json.dumps(
                    {
                        "schema_version": "v1.3",
                        "status": "BLOCKED_RESUME_AVAILABLE",
                        "failed_chapter": cid,
                        "reason": str(exc),
                        "completed_chapters": [r["id"] for r in chapter_records],
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            raise PipelineBlockedError(
                f"Voice synthesis blocked on chapter '{cid}' (completed {len(chapter_records)} prior chapters preserved in cache): {exc}"
            ) from exc

        if voice_info["cache_hit"]:
            voice_cache_hits += 1
        else:
            api_calls_total += voice_info["api_calls_made"]
            tts_chars_sent += len(ch["speech_text"])
            if ch_idx < len(selected_chapters):
                time.sleep(5.0)  # Polite free-tier RPM spacing

        lead_in = float(ch.get("lead_in_sec", 0.55))
        tail_pad = float(ch.get("tail_pad_sec", 0.85))
        ch_duration = round(lead_in + voice_info["duration_seconds"] + tail_pad, 2)
        ch_frames = int(round(ch_duration * FPS))
        shot_frame_counts = _allocate_shot_frames(ch["shots"], ch_frames)

        remotion_shots = []
        for sh, s_frames in zip(ch["shots"], shot_frame_counts):
            remotion_shots.append(
                {
                    "id": sh["id"],
                    "template": sh["template"],
                    "durationInFrames": s_frames,
                    "label": sh["label"],
                    "paletteMode": sh.get("palette_mode", ch["palette_mode"]),
                    "headline": sh.get("headline"),
                    "subheadline": sh.get("subheadline"),
                    "yearTag": sh.get("year_tag"),
                    "sourceFooter": sh.get("source_footer"),
                    "items": sh.get("items"),
                    "milestones": sh.get("milestones"),
                }
            )

        ch_props = {
            "chapterId": cid,
            "chapterTitle": ch["title"],
            "chapterNumber": ch_idx,
            "fps": FPS,
            "durationInFrames": ch_frames,
            "shots": remotion_shots,
        }
        props_file = props_dir / f"{cid}.json"
        props_file.write_text(json.dumps(ch_props, ensure_ascii=False, indent=2), encoding="utf-8")

        video_key = _hash_payload({"props": ch_props, "remotion_src_hash": remotion_hash})
        cached_ch_mp4 = chapters_cache_dir / f"{cid}_{video_key}.mp4"
        vid_hit = not force_rerender and cached_ch_mp4.exists() and cached_ch_mp4.stat().st_size > 0

        if render_video:
            if vid_hit:
                video_cache_hits += 1
                log(f"Chapter {ch_idx:02d} [{cid}] — video cache HIT ({cached_ch_mp4.name})")
            else:
                log(f"Chapter {ch_idx:02d} [{cid}] — rendering {ch_frames} frames ({ch_duration}s) via Remotion")
                assert browser is not None
                _render_remotion_video(
                    remotion_dir=remotion_dir,
                    composition_id="DocumentaryChapter",
                    props_path=props_file,
                    video_out=cached_ch_mp4,
                    browser_executable=browser,
                )

        rec = {
            "id": cid,
            "chapter_number": ch_idx,
            "title": ch["title"],
            "narration_display": ch["narration_display"],
            "speech_text": ch["speech_text"],
            "emotional_direction": ch["emotional_direction"],
            "palette_mode": ch["palette_mode"],
            "story_framework": ch["story_framework"],
            "claim_ids": ch.get("claim_ids", []),
            "lead_in_sec": lead_in,
            "tail_pad_sec": tail_pad,
            "audio_path": voice_info["wav_path"],
            "audio_sha256": voice_info["wav_sha256"],
            "audio_duration_seconds": voice_info["duration_seconds"],
            "audio_cache_hit": voice_info["cache_hit"],
            "chapter_duration_seconds": ch_duration,
            "duration_in_frames": ch_frames,
            "video_path": str(cached_ch_mp4),
            "video_cache_hit": vid_hit,
            "shots": remotion_shots,
        }
        chapter_records.append(rec)

        # Save persistent resume checkpoint after EVERY chapter!
        checkpoint_path.write_text(
            json.dumps(
                {
                    "schema_version": "v1.3",
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "status": "IN_PROGRESS",
                    "company": pack["company"],
                    "voice_provider": "gemini_tts",
                    "voice_model": model,
                    "voice_id": voice,
                    "completed_chapters": len(chapter_records),
                    "total_chapters": len(selected_chapters),
                    "chapters": [
                        {
                            "id": r["id"],
                            "audio_duration_seconds": r["audio_duration_seconds"],
                            "audio_sha256": r["audio_sha256"],
                            "chapter_duration_seconds": r["chapter_duration_seconds"],
                            "video_cache_hit": r["video_cache_hit"],
                        }
                        for r in chapter_records
                    ],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    # 3. Assemble final 10–15 min documentary MP4 + narration WAV/MP3 + thumbnail + QC
    final_mp4 = out_dir / f"{slug}_documentary_1080p.mp4"
    final_wav = out_dir / "narration_final.wav"
    final_mp3 = out_dir / "narration_final.mp3"
    thumb_png = out_dir / "youtube_thumbnail.png"
    verification: dict[str, Any] | None = None
    verification_frames: list[str] = []

    if render_video:
        log("Assembling final 1080p documentary MP4 with ducked soundscape via FFmpeg")
        _assemble_full_documentary(chapter_records, final_mp4, final_wav, final_mp3)

        log("Running Section 17 QC (FFprobe + volumedetect + blackdetect)")
        verification = verify_full_documentary_mp4(
            final_mp4,
            enforce_full_duration=not bool(only_chapters),
        )
        (out_dir / "verification.json").write_text(
            json.dumps(verification, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # Extract 1 representative frame per chapter for human visual review
        vframes_dir = out_dir / "verification_frames"
        vframes_dir.mkdir(parents=True, exist_ok=True)
        for rec in chapter_records:
            mid = round(rec["timeline_start_seconds"] + rec["chapter_duration_seconds"] * 0.5, 2)
            out_png = vframes_dir / f"ch{rec['chapter_number']:02d}_{rec['id']}_{mid:06.2f}s.png"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-ss", f"{mid:.2f}", "-i", str(final_mp4), "-frames:v", "1", str(out_png),
                ],
                capture_output=True, text=True, check=False,
            )
            if out_png.exists():
                verification_frames.append(str(out_png))

        # Render 1280x720 YouTube thumbnail
        assert browser is not None
        yt_thumb = pack.get("youtube", {}).get("thumbnail", {})
        _render_thumbnail_still(
            remotion_dir=remotion_dir,
            thumb_props={
                "headlineTop": yt_thumb.get("headlineTop", f"{pack['company']} की कहानी"),
                "headlineAccent": yt_thumb.get("headlineAccent", "Mobile Empire कैसे पिछड़ा?"),
                "subline": yt_thumb.get("subline", "1865 Paper Mill से Telecom Reinvention तक"),
            },
            out_png=thumb_png,
            browser_executable=browser,
        )
    else:
        # Compute planned timeline offsets for metadata/SRT when running --no-render
        c = 0.0
        for rec in chapter_records:
            rec["timeline_start_seconds"] = round(c, 3)
            rec["narration_start_seconds"] = round(c + rec["lead_in_sec"], 3)
            c += rec["chapter_duration_seconds"]

    # 4. Generate all Section 18–19 deliverables (SRT, screenplay, timeline, YouTube metadata, evidence ledger, API cost report)
    srt_path = out_dir / "subtitles.srt"
    srt_count = _generate_synchronized_srt(chapter_records, srt_path)

    timeline_path = out_dir / "scene_timeline.json"
    timeline_path.write_text(
        json.dumps(
            {
                "schema_version": "v1.3",
                "company": pack["company"],
                "title": pack["title"],
                "voice": {"provider": "gemini_tts", "model": model, "voice_id": voice},
                "total_duration_seconds": round(sum(r["chapter_duration_seconds"] for r in chapter_records), 2),
                "chapters": chapter_records,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # Complete screenplay answering all 6 chapter framework questions
    sp_lines = [
        f"# {pack['title']} — V1.3 Full Hinglish Documentary Screenplay",
        "",
        f"- **Company:** {pack['company']} | **Narrator:** `gemini_tts` / `{model}` / **`{voice}`**",
        f"- **Measured Duration:** `{round(sum(r['chapter_duration_seconds'] for r in chapter_records), 1)}s` across `{len(chapter_records)}` chapters",
        "",
    ]
    ts_lines: list[str] = []
    for rec in chapter_records:
        ts_mmss = _fmt_mmss(rec["timeline_start_seconds"])
        ts_lines.append(f"{ts_mmss} {rec['title']}")
        sf = rec["story_framework"]
        sp_lines.extend(
            [
                f"## Chapter {rec['chapter_number']}: {rec['title']} (`{ts_mmss}` · `{rec['chapter_duration_seconds']}s`)",
                f"- **Emotional Direction:** {rec['emotional_direction']} | **Palette:** `{rec['palette_mode']}`",
                f"- **What Happened:** {sf['what_happened']}",
                f"- **Why It Happened:** {sf['why_it_happened']}",
                f"- **Decision Made:** {sf['decision_made']}",
                f"- **Business Impact:** {sf['business_impact']}",
                f"- **What Happened Next:** {sf['what_next']}",
                f"- **Viewer Lesson:** {sf['viewer_lesson']}",
                "",
                "### Narration (Hinglish)",
                rec["narration_display"],
                "",
                "### Visual Shots",
                *[f"- `{s['id']}` ({s['template']}, `{round(s['durationInFrames']/FPS, 1)}s`, `{s['label']}`)" for s in rec["shots"]],
                "",
            ]
        )
    (out_dir / "screenplay.md").write_text("\n".join(sp_lines), encoding="utf-8")
    (out_dir / "chapter_timestamps.txt").write_text("\n".join(ts_lines) + "\n", encoding="utf-8")

    # YouTube Titles & Description (strictly non-publishing)
    yt = pack.get("youtube", {})
    primary_title = yt.get("primary_title", pack["title"])
    alt_titles = yt.get("alternative_titles", [])
    hashtags = yt.get("hashtags", ["#BusinessStory", "#Documentary", "#Hinglish"])
    (out_dir / "youtube_titles.md").write_text(
        "# YouTube Title Options (Manual Review Only — Auto-Publish Disabled)\n\n"
        f"- **Primary Title:** {primary_title}\n"
        + "".join(f"- **Alternative {i}:** {t}\n" for i, t in enumerate(alt_titles, start=1)),
        encoding="utf-8",
    )
    source_block = "\n".join(f"- {s['title']} ({s['publisher']}): {s['url']}" for s in pack["sources"])
    yt_desc = (
        f"{yt.get('description_intro', pack['title'])}\n\n"
        "Chapters:\n"
        + "\n".join(ts_lines)
        + "\n\nAI & Visual Disclosure:\n"
        "Original 2D animated scenes and fictional composite workers/executives are labeled as "
        "'Illustrative recreation'. Documented company filings and historical records are labeled "
        "'Verified historical source'. No invented quotes or fabricated dialogue are attributed to real people.\n\n"
        f"Verified Research Sources:\n{source_block}\n\n"
        + " ".join(hashtags)
        + "\n"
    )
    (out_dir / "youtube_description.txt").write_text(yt_desc, encoding="utf-8")

    # Evidence Ledger
    ev_lines = [
        f"# Source & Claim Verification Ledger — {pack['title']}",
        "",
        "## Claims",
        *[
            f"- **`{c['id']}`** [`{c.get('classification', 'verified_fact')}`]: {c['statement']} — *{c['evidence_note']}* (Sources: {', '.join(c['source_ids'])})"
            for c in pack["claims"]
        ],
        "",
        "## Sources",
        *[f"- **`{s['id']}`**: [{s['title']}]({s['url']}) — {s['publisher']}" for s in pack["sources"]],
    ]
    (out_dir / "evidence_ledger.md").write_text("\n".join(ev_lines) + "\n", encoding="utf-8")

    # Assets Manifest & API Usage / Cost Report
    deps = collect_dependency_versions(repo_root)
    (out_dir / "assets_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "v1.3",
                "company": pack["company"],
                "publish_enabled": False,
                "third_party_unlicensed_media": 0,
                "voice": {"provider": "gemini_tts", "model": model, "voice_id": voice, "robotic_fallback": False},
                "dependencies": deps,
                "chapters_rendered": len(chapter_records),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    api_report = {
        "schema_version": "v1.3",
        "provider": "gemini_tts",
        "model": model,
        "voice_id": voice,
        "gemini_tts_api_calls_made": api_calls_total,
        "voice_cache_hits": voice_cache_hits,
        "chapter_video_cache_hits": video_cache_hits,
        "tts_characters_synthesized": tts_chars_sent,
        "paid_api_calls": 0,
        "estimated_usd_cost": 0.0,
        "notes": "Zero paid APIs enabled; chapter-level caching minimizes Gemini free-tier requests (1 call per chapter).",
    }
    (out_dir / "api_usage_and_cost_report.json").write_text(
        json.dumps(api_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Section 17 Quality Verification Report
    status = (
        "READY_FOR_MANUAL_REVIEW"
        if (not render_video or (verification and verification["passed"]))
        else "BLOCKED_QC_FAILED"
    )
    qc_lines = [
        f"# V1.3 Quality Verification Report — {pack['title']}",
        "",
        f"- **Overall Status:** `{status}` (Manual creative + editorial review required; auto-publish disabled)",
        f"- **Approved Voice Enforced:** `gemini_tts` / `{model}` / **`{voice}`** across all `{len(chapter_records)}` chapters",
        f"- **Synchronized Hinglish Subtitles:** `{srt_count}` cues exported to `subtitles.srt`",
        f"- **Claim Ledger:** `{len(pack['claims'])}` grounded claims linked to `{len(pack['sources'])}` HTTPS sources",
        f"- **Dynamic Episode Cast:** `{len(cast_registry['cast'])}` episode-specific characters (permanent host: `False`)",
        f"- **API Calls Made:** `{api_calls_total}` (Cache hits: `{voice_cache_hits}` voice, `{video_cache_hits}` chapter video)",
    ]
    if verification:
        qc_lines.extend(
            [
                "",
                "## Technical Verification (FFprobe + Volumedetect + Blackdetect)",
                f"- **Passed:** `{verification['passed']}`",
                f"- **Duration:** `{verification['duration_seconds']}s` (`{_fmt_mmss(verification['duration_seconds'])}`)",
                f"- **Video:** `{verification['video']['width']}x{verification['video']['height']}` `{verification['video']['codec']}` / `{verification['video']['pix_fmt']}` @ `{verification['video']['r_frame_rate']}`",
                f"- **Audio:** `{verification['audio']['codec']}` @ `{verification['audio']['sample_rate']} Hz`, mean `{verification['audio']['mean_volume_db']} dB`, peak `{verification['audio']['max_volume_db']} dB`",
                f"- **Unintended Blank Segments:** `{verification['unintended_blank_segments'] or 'None detected'}`",
                f"- **Chapter Verification Frames Extracted:** `{len(verification_frames)}`",
                *(["- **Failures:** " + "; ".join(verification["failures"])] if verification["failures"] else []),
            ]
        )
    qc_lines.extend(
        [
            "",
            "## Human Review Checklist (Not Auto-Approved by FFprobe Alone)",
            "- [ ] Watch MP4 & inspect `verification_frames/` for natural acting, lighting, and visual pacing",
            "- [ ] Listen to `narration_final.mp3` / MP4 for consistent natural Hinglish `Achird` delivery and clear audio ducking",
            "- [ ] Review `subtitles.srt`, `youtube_thumbnail.png`, `youtube_titles.md`, and `evidence_ledger.md` before manual upload",
        ]
    )
    (out_dir / "quality_verification_report.md").write_text("\n".join(qc_lines) + "\n", encoding="utf-8")

    # Finalize checkpoint & execution log
    log(f"Production finished with status={status}")
    (out_dir / "execution.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    checkpoint_path.write_text(
        json.dumps(
            {
                "schema_version": "v1.3",
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "status": status,
                "company": pack["company"],
                "voice_provider": "gemini_tts",
                "voice_model": model,
                "voice_id": voice,
                "completed_chapters": len(chapter_records),
                "total_chapters": len(selected_chapters),
                "output_mp4": str(final_mp4) if render_video else None,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # 5. Package all final deliverables into downloadable ZIP
    zip_path = out_dir / f"{slug}_deliverables_package.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for item in sorted(out_dir.rglob("*")):
            if item.is_file() and item != zip_path and "chapter_props" not in item.parts:
                zf.write(item, arcname=item.relative_to(out_dir).as_posix())

    if render_video and verification and not verification["passed"]:
        raise PipelineBlockedError(
            "Documentary MP4 failed Section 17 QC:\n" + "\n".join(verification["failures"])
        )

    return {
        "status": status,
        "output_mp4": str(final_mp4) if render_video else None,
        "zip_package": str(zip_path),
        "qc_report": str(out_dir / "quality_verification_report.md"),
        "verification": verification,
        "api_report": api_report,
    }
