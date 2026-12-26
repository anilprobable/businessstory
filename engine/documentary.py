"""BusinessStory V1.3.1 Quota-Aware, 5-Stage Resumable Documentary Production Engine.

Stages:
  Stage 1 — Research and evidence verification
  Stage 2 — Full screenplay and chapter planning
  Stage 3 — Narration generation and persistent audio storage (budget & 429 aware)
  Stage 4 — Cinematic 2D animation rendering (renders all chapters with verified audio)
  Stage 5 — Final video assembly, Section 17 QC & downloadable deliverables ZIP

Preserves completed chapter WAVs and MP4s in BOTH `cache/v1_3/<slug>/` and
`<out_dir>/recovery_state/` so GitHub Actions cache + recovery artifacts never lose
work when daily free-tier Gemini TTS quota (10 RPD) pauses production (`PAUSED_QUOTA`).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from engine.audio import VoiceBlockedError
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
from engine.quota import (
    DEFAULT_ACCEPTABLE_MAX_DURATION,
    DEFAULT_ACCEPTABLE_MIN_DURATION,
    DEFAULT_PREFERRED_MAX_DURATION,
    DEFAULT_PREFERRED_MIN_DURATION,
    ProductionConfig,
    QuotaBudget,
    classify_tts_error,
)
from engine.recovery import RecoveryStore, verify_chapter_mp4_integrity
from engine.tts import (
    GEMINI_TTS_DEFAULT_MODEL,
    NORTH_INDIAN_STORYTELLER_PROMPT,
    sha256_file,
    synthesize_gemini_tts,
)

DOC_MIN_SECONDS = DEFAULT_PREFERRED_MIN_DURATION
DOC_MAX_SECONDS = DEFAULT_PREFERRED_MAX_DURATION
DOC_ACCEPTABLE_MIN_SECONDS = DEFAULT_ACCEPTABLE_MIN_DURATION
DOC_ACCEPTABLE_MAX_SECONDS = DEFAULT_ACCEPTABLE_MAX_DURATION
MAX_AV_SYNC_DRIFT_SECONDS = 1.5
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
    """Split conversational Hinglish narration into natural readable subtitle chunks (<= 84 chars)."""
    raw_sentences = [s.strip() for s in re.split(r"(?<=[।.?!])\s+", text.strip()) if s.strip()]
    chunks: list[str] = []
    for sent in raw_sentences:
        if len(sent) <= 84:
            chunks.append(sent)
            continue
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
    """Validate a reusable V1.3/V1.3.1 full documentary episode specification."""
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

    yt = pack.get("youtube", {})
    if len(yt.get("alternative_titles", [])) < 3:
        errors.append("YouTube metadata must provide at least 3 alternative titles")

    return errors


def chapter_audio_filename(chapter: dict[str, Any], voice: str, model: str) -> tuple[str, str]:
    """Return `(filename, style_prompt)` deterministic content-hash identifier for a chapter WAV."""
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
    return f"{chapter['id']}_{voice.lower()}_{cache_key}.wav", style_prompt


def _synthesize_chapter_audio_quota_aware(
    chapter: dict[str, Any],
    store: RecoveryStore,
    budget: QuotaBudget,
    repo_root: Path,
    voice: str,
    model: str,
    config: ProductionConfig,
    log: Any,
) -> dict[str, Any] | None:
    """Stage 3 helper: reuse verified audio or synthesize within budget, stopping cleanly on daily 429."""
    cid = chapter["id"]
    filename, style_prompt = chapter_audio_filename(chapter, voice, model)

    # Duplicate request prevention: always reuse verified existing audio unless explicitly forced
    if config.resume_enabled and not config.force_regenerate_audio:
        existing = store.lookup_verified_audio(filename)
        if existing is not None:
            wav_path, stats = existing
            budget.record_cache_hit(cid)
            store.record_chapter_audio(cid, wav_path, stats["duration_seconds"], stats["sha256"], cache_hit=True)
            log(f"Stage 3 [{cid}] — verified audio CACHE HIT ({wav_path.name}, {stats['duration_seconds']}s)")
            return {
                "provider": "gemini_tts",
                "model": model,
                "voice_id": voice,
                "cache_hit": True,
                "wav_path": str(wav_path),
                "wav_sha256": stats["sha256"],
                "duration_seconds": stats["duration_seconds"],
            }

    if not budget.can_make_new_request():
        log(f"Stage 3 [{cid}] — paused by per-run TTS budget ({budget.new_requests_made}/{budget.max_new_requests})")
        return None

    target_wav = store.cache_voice_dir / filename
    max_temp_retries = 2
    for attempt in range(max_temp_retries + 1):
        try:
            res = synthesize_gemini_tts(
                script=chapter["speech_text"],
                voice_id=voice,
                out_wav=target_wav,
                repo_root=repo_root,
                model=model,
                style_prompt=style_prompt,
                bypass_cache=True,
                export_mp3=False,
                timeout_seconds=120,
            )
            budget.record_new_request_success(cid)
            store.record_chapter_audio(
                cid, target_wav, res["duration_seconds"], res["wav_sha256"], cache_hit=False
            )
            log(
                f"Stage 3 [{cid}] — synthesized fresh {voice} WAV "
                f"({res['duration_seconds']}s, SHA-256 {res['wav_sha256'][:12]}…)"
            )
            res["cache_hit"] = False
            return res
        except VoiceBlockedError as exc:
            err_text = str(exc)
            kind = classify_tts_error(err_text)
            if kind == "daily_quota_exhausted":
                # Immediately halt all further TTS calls — NEVER retry exhausted daily quotas!
                budget.record_daily_quota_exhausted(cid, err_text)
                log(
                    f"Stage 3 [{cid}] — PAUSED_QUOTA (daily quota exhausted). "
                    f"Earliest retry: {budget.earliest_retry_utc} / {budget.earliest_retry_ist}"
                )
                return None
            if kind in {"temporary_rate_limit", "transient_server_error"} and attempt < max_temp_retries:
                wait_s = 15 * (attempt + 1)
                log(f"Stage 3 [{cid}] — temporary {kind}; waiting {wait_s}s before retry {attempt + 1}/{max_temp_retries}")
                time.sleep(wait_s)
                continue
            if kind == "temporary_rate_limit":
                # Still 429 after retries: treat conservatively as daily quota exhaustion and pause cleanly
                budget.record_daily_quota_exhausted(cid, err_text)
                log(
                    f"Stage 3 [{cid}] — PAUSED_QUOTA after rate-limit retries. "
                    f"Earliest retry: {budget.earliest_retry_utc} / {budget.earliest_retry_ist}"
                )
                return None
            # Missing key, HTTP 400/403, or fatal non-quota error must surface as BLOCKED
            raise PipelineBlockedError(f"Fatal Gemini TTS error on chapter '{cid}': {err_text}") from exc
    return None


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
    """Stage 5 helper: assemble all chapter videos + normalized Achird audio + ducked soundscape."""
    n = len(chapter_records)
    vf_parts: list[str] = []
    v_labels: list[str] = []
    for i in range(n):
        vf_parts.append(
            f"[{i}:v]fps={FPS},scale=in_range=full:out_range=limited,format=yuv420p,setsar=1,setpts=PTS-STARTPTS[v{i}]"
        )
        v_labels.append(f"[v{i}]")
    vf_parts.append(f"{''.join(v_labels)}concat=n={n}:v=1:a=0,format=yuv420p[vout]")

    total_duration = round(sum(r["chapter_duration_seconds"] for r in chapter_records), 3)
    cursor = 0.0
    narr_inputs: list[str] = []
    standalone_af: list[str] = []
    for i, rec in enumerate(chapter_records):
        rec["timeline_start_seconds"] = round(cursor, 3)
        narr_start = cursor + rec["lead_in_sec"]
        rec["narration_start_seconds"] = round(narr_start, 3)
        delay_ms = int(round(narr_start * 1000))
        narr_inputs.extend(["-i", rec["audio_path"]])
        standalone_af.append(
            f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"highpass=f=65,loudnorm=I=-16:TP=-1.5:LRA=9,"
            f"adelay={delay_ms}|{delay_ms},"
            f"apad=whole_dur={total_duration:.3f}[sn{i}]"
        )
        cursor += rec["chapter_duration_seconds"]

    standalone_fc = (
        ";".join(standalone_af)
        + f";{''.join(f'[sn{i}]' for i in range(n))}amix=inputs={n}:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[na]"
    )
    p_wav = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            *narr_inputs, "-filter_complex", standalone_fc,
            "-map", "[na]", "-c:a", "pcm_s16le", "-ar", "48000",
            "-t", f"{total_duration:.3f}", str(final_narration_wav),
        ],
        capture_output=True, text=True, check=False,
    )
    if p_wav.returncode != 0:
        raise PipelineBlockedError(f"FFmpeg final narration WAV failed: {p_wav.stderr.strip()}")

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(final_narration_wav),
            "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000",
            str(final_narration_mp3),
        ],
        capture_output=True, text=True, check=False,
    )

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

    p_fin = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            *video_inputs, "-filter_complex", final_fc,
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv",
            "-crf", "19", "-preset", "fast",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-t", f"{total_duration:.3f}",
            str(final_mp4),
        ],
        capture_output=True, text=True, check=False,
    )
    if p_fin.returncode != 0 or not final_mp4.exists():
        raise PipelineBlockedError(f"FFmpeg final documentary assembly failed: {p_fin.stderr.strip()}")
    return total_duration


def evaluate_duration_bounds(
    duration_seconds: float,
    preferred_min: float = DOC_MIN_SECONDS,
    preferred_max: float = DOC_MAX_SECONDS,
    acceptable_min: float = DOC_ACCEPTABLE_MIN_SECONDS,
    acceptable_max: float = DOC_ACCEPTABLE_MAX_SECONDS,
) -> dict[str, Any]:
    """Evaluate documentary duration against preferred (600-900s) and acceptable tolerance (540-960s) windows."""
    if not (0.0 < acceptable_min <= preferred_min < preferred_max <= acceptable_max):
        raise ValueError(
            "Invalid duration thresholds: require 0 < acceptable_min <= preferred_min < preferred_max <= acceptable_max "
            f"(got acceptable={acceptable_min}-{acceptable_max}s, preferred={preferred_min}-{preferred_max}s)"
        )
    warnings: list[str] = []
    failures: list[str] = []
    if preferred_min <= duration_seconds <= preferred_max:
        status = "WITHIN_PREFERRED_RANGE"
    elif acceptable_min <= duration_seconds <= acceptable_max:
        status = "WARNING_WITHIN_TOLERANCE"
        delta_desc = (
            f"{preferred_min - duration_seconds:.2f}s below preferred minimum"
            if duration_seconds < preferred_min
            else f"{duration_seconds - preferred_max:.2f}s above preferred maximum"
        )
        warnings.append(
            f"Duration {duration_seconds:.2f}s is outside preferred {preferred_min:.0f}–{preferred_max:.0f}s "
            f"range ({delta_desc}) but within acceptable {acceptable_min:.0f}–{acceptable_max:.0f}s tolerance window"
        )
    else:
        status = "OUTSIDE_ACCEPTABLE_RANGE"
        failures.append(
            f"Duration {duration_seconds:.2f}s outside 10–15 min ({preferred_min:.0f}–{preferred_max:.0f}s) preferred "
            f"target and acceptable {acceptable_min:.0f}–{acceptable_max:.0f}s tolerance window"
        )
    return {
        "duration_seconds": round(duration_seconds, 3),
        "status": status,
        "passed": len(failures) == 0,
        "warnings": warnings,
        "failures": failures,
        "thresholds": {
            "preferred_min_seconds": preferred_min,
            "preferred_max_seconds": preferred_max,
            "acceptable_min_seconds": acceptable_min,
            "acceptable_max_seconds": acceptable_max,
        },
    }


def validate_pre_render_narration_duration(
    audio_by_chapter: dict[str, dict[str, Any]],
    chapters: list[dict[str, Any]],
    config: ProductionConfig,
) -> dict[str, Any]:
    """Pre-render Stage 3.5 check: verify summed measured narration + chapter pacing before Remotion rendering."""
    per_chapter: list[dict[str, Any]] = []
    total_narration_seconds = 0.0
    total_planned_seconds = 0.0
    for ch in chapters:
        cid = ch["id"]
        info = audio_by_chapter.get(cid)
        if not info:
            continue
        lead_in = float(ch.get("lead_in_sec", 0.55))
        tail_pad = float(ch.get("tail_pad_sec", 0.85))
        audio_dur = float(info["duration_seconds"])
        ch_dur = round(lead_in + audio_dur + tail_pad, 2)
        total_narration_seconds += audio_dur
        total_planned_seconds += ch_dur
        per_chapter.append(
            {
                "chapter_id": cid,
                "audio_duration_seconds": round(audio_dur, 3),
                "chapter_duration_seconds": ch_dur,
            }
        )
    evaluation = evaluate_duration_bounds(
        total_planned_seconds,
        preferred_min=config.preferred_min_duration_seconds,
        preferred_max=config.preferred_max_duration_seconds,
        acceptable_min=config.acceptable_min_duration_seconds,
        acceptable_max=config.acceptable_max_duration_seconds,
    )
    return {
        "stage": "pre_render_narration_duration",
        "chapters_measured": len(per_chapter),
        "total_narration_audio_seconds": round(total_narration_seconds, 3),
        "estimated_final_duration_seconds": round(total_planned_seconds, 3),
        "status": evaluation["status"],
        "passed": evaluation["passed"],
        "warnings": evaluation["warnings"],
        "failures": evaluation["failures"],
        "thresholds": evaluation["thresholds"],
        "chapters": per_chapter,
    }


def verify_full_documentary_mp4(
    mp4_path: Path,
    enforce_full_duration: bool = True,
    preferred_min: float = DOC_MIN_SECONDS,
    preferred_max: float = DOC_MAX_SECONDS,
    acceptable_min: float = DOC_ACCEPTABLE_MIN_SECONDS,
    acceptable_max: float = DOC_ACCEPTABLE_MAX_SECONDS,
    max_av_sync_drift: float = MAX_AV_SYNC_DRIFT_SECONDS,
) -> dict[str, Any]:
    """Run Section 17 QC: FFprobe resolution/codec/duration/A-V sync + volumedetect + blackdetect."""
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
    warnings: list[str] = []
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

    # Strict A/V stream synchronization check
    av_sync_drift_seconds: float | None = None
    if video and audio:
        try:
            v_dur = float(video.get("duration")) if video.get("duration") is not None else duration
            a_dur = float(audio.get("duration")) if audio.get("duration") is not None else duration
            av_sync_drift_seconds = round(abs(v_dur - a_dur), 3)
            if av_sync_drift_seconds > max_av_sync_drift:
                failures.append(
                    f"Audio/video synchronization drift {av_sync_drift_seconds:.3f}s exceeds limit "
                    f"({max_av_sync_drift:.2f}s; video={v_dur:.3f}s, audio={a_dur:.3f}s)"
                )
        except (TypeError, ValueError):
            pass

    duration_eval = evaluate_duration_bounds(
        duration,
        preferred_min=preferred_min,
        preferred_max=preferred_max,
        acceptable_min=acceptable_min,
        acceptable_max=acceptable_max,
    )
    if enforce_full_duration:
        warnings.extend(duration_eval["warnings"])
        failures.extend(duration_eval["failures"])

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
        "warnings": warnings,
        "duration_status": duration_eval["status"] if enforce_full_duration else "NOT_ENFORCED",
        "duration_thresholds": duration_eval["thresholds"],
        "av_sync_drift_seconds": av_sync_drift_seconds,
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
                "duration_seconds": float(video["duration"]) if video.get("duration") else None,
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
                "duration_seconds": float(audio["duration"]) if audio.get("duration") else None,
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


def _resolve_existing_final_mp4(
    slug: str,
    out_dir: Path,
    existing_mp4: Path | None,
    recovery_dir: Path | None,
) -> Path | None:
    """Locate an already-assembled final documentary MP4 for QC_ONLY validation."""
    expected_name = f"{slug}_documentary_1080p.mp4"
    candidates: list[Path] = []
    if existing_mp4 is not None:
        candidates.append(existing_mp4)
    candidates.append(out_dir / expected_name)
    if recovery_dir is not None and recovery_dir.exists():
        candidates.append(recovery_dir / expected_name)
        for found in sorted(recovery_dir.rglob(expected_name)):
            candidates.append(found)
        for found in sorted(recovery_dir.rglob("*_documentary_1080p.mp4")):
            candidates.append(found)
    for cand in candidates:
        if cand.exists() and cand.is_file() and cand.stat().st_size > 0:
            return cand
    return None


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
    config: ProductionConfig | None = None,
    recovery_dir: Path | None = None,
    existing_mp4: Path | None = None,
) -> dict[str, Any]:
    """Execute the V1.3.1/V1.3.2 quota-aware, resumable documentary pipeline (including QC_ONLY)."""
    # Build effective production config respecting explicit overrides and env defaults
    if config is None:
        config = ProductionConfig(
            mode="AUDIO_ONLY" if not render_video else "RESUME",
            max_new_tts_requests_per_run=5,
            enable_paid_api=False,
            enable_robotic_fallback=False,
            resume_enabled=True,
            force_regenerate_audio=bypass_voice_cache,
            force_regenerate_video=force_rerender,
        )
    else:
        if not render_video and config.mode in {"FULL", "RESUME"}:
            config.mode = "AUDIO_ONLY"
        if bypass_voice_cache:
            config.force_regenerate_audio = True
        if force_rerender:
            config.force_regenerate_video = True

    errors = validate_v13_episode(pack)
    if errors:
        raise PipelineBlockedError("V1.3.1 Episode Validation BLOCKED:\n" + "\n".join(errors))

    out_dir.mkdir(parents=True, exist_ok=True)
    slug = _slugify(pack["company"])
    cache_dir = repo_root / "cache" / "v1_3" / slug
    remotion_dir = repo_root / "remotion"

    log_lines: list[str] = []

    def log(msg: str) -> None:
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        line = f"[{stamp}] {msg}"
        log_lines.append(line)
        print(line, flush=True)

    log(
        f"Starting V1.3.2 production for '{pack['company']}' | mode={config.mode} | "
        f"voice={model}/{voice} | budget={config.max_new_tts_requests_per_run} new TTS/run | "
        f"duration preferred={config.preferred_min_duration_seconds:.0f}-{config.preferred_max_duration_seconds:.0f}s "
        f"(acceptable={config.acceptable_min_duration_seconds:.0f}-{config.acceptable_max_duration_seconds:.0f}s)"
    )

    # Persistent Recovery Store (mirrors all verified WAV/MP4 into BOTH cache/v1_3 and <out>/recovery_state)
    store = RecoveryStore(cache_dir=cache_dir, out_dir=out_dir, company=pack["company"], title=pack["title"])
    imported_summary = {"voice_files": 0, "video_files": 0, "invalid_skipped": 0}
    if recovery_dir is not None and recovery_dir.exists():
        imported_summary = store.import_previous_artifacts(recovery_dir)
        log(f"Imported previous recovery artifacts from {recovery_dir}: {imported_summary}")

    # === QC_ONLY MODE: Revalidate an existing final MP4 with 0 Gemini calls and 0 re-renders ===
    if config.mode == "QC_ONLY":
        log("QC_ONLY mode — revalidating existing final MP4 (0 TTS calls, 0 Remotion renders, 0 re-encoding)")
        source_mp4 = _resolve_existing_final_mp4(slug, out_dir, existing_mp4, recovery_dir)
        if source_mp4 is None:
            raise PipelineBlockedError(
                f"QC_ONLY mode could not locate an existing final documentary MP4 "
                f"(checked --existing-mp4, {out_dir / f'{slug}_documentary_1080p.mp4'}, and recovery_dir)."
            )
        final_mp4 = out_dir / f"{slug}_documentary_1080p.mp4"
        if source_mp4.resolve() != final_mp4.resolve():
            shutil.copy2(source_mp4, final_mp4)
            log(f"Copied existing MP4 into deliverables folder without re-encoding: {source_mp4} -> {final_mp4}")

        verification = verify_full_documentary_mp4(
            final_mp4,
            enforce_full_duration=not bool(only_chapters),
            preferred_min=config.preferred_min_duration_seconds,
            preferred_max=config.preferred_max_duration_seconds,
            acceptable_min=config.acceptable_min_duration_seconds,
            acceptable_max=config.acceptable_max_duration_seconds,
        )
        verification["file_sha256"] = sha256_file(final_mp4)
        (out_dir / "verification.json").write_text(
            json.dumps(verification, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        status = "READY_FOR_MANUAL_REVIEW" if verification["passed"] else "BLOCKED_QC_FAILED"
        for warn in verification["warnings"]:
            log(f"QC WARNING: {warn}")
        for fail in verification["failures"]:
            log(f"QC FAILURE: {fail}")

        chapter_ids = [ch["id"] for ch in pack["chapters"]]
        api_report = {
            "schema_version": "v1.3.2",
            "status": status,
            "mode": "QC_ONLY",
            "provider": "gemini_tts",
            "model": model,
            "voice_id": voice,
            "gemini_tts_api_calls_made": 0,
            "max_new_tts_requests_per_run": 0,
            "voice_cache_hits": len(chapter_ids),
            "chapter_video_cache_hits": len(chapter_ids),
            "chapter_video_rendered_new": 0,
            "tts_characters_synthesized": 0,
            "paid_api_calls": 0,
            "estimated_usd_cost": 0.0,
        }
        (out_dir / "api_usage_and_cost_report.json").write_text(
            json.dumps(api_report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        qc_lines = [
            f"# V1.3.2 Quality Verification Report (QC_ONLY) — {pack['title']}",
            "",
            f"- **Overall Status:** `{status}`",
            f"- **Execution Mode:** `QC_ONLY` (revalidated existing MP4; `0` Gemini TTS calls, `0` Remotion renders)",
            f"- **Approved Voice Preserved:** `gemini_tts` / `{model}` / **`{voice}`** (Robotic fallback: `False`)",
            f"- **MP4 SHA-256:** `{verification['file_sha256']}`",
            "",
            "## Technical Verification (FFprobe + Volumedetect + Blackdetect + A/V Sync)",
            f"- **Passed:** `{verification['passed']}`",
            f"- **Duration:** `{verification['duration_seconds']}s` (`{_fmt_mmss(verification['duration_seconds'])}`) — `{verification['duration_status']}`",
            f"- **Preferred Duration Range:** `{config.preferred_min_duration_seconds:.0f}–{config.preferred_max_duration_seconds:.0f}s` | **Acceptable Tolerance:** `{config.acceptable_min_duration_seconds:.0f}–{config.acceptable_max_duration_seconds:.0f}s`",
            f"- **Video:** `{verification['video']['width']}x{verification['video']['height']}` `{verification['video']['codec']}` / `{verification['video']['pix_fmt']}` @ `{verification['video']['r_frame_rate']}`"
            if verification.get("video")
            else "- **Video:** `MISSING`",
            f"- **Audio:** `{verification['audio']['codec']}` @ `{verification['audio']['sample_rate']} Hz`, mean `{verification['audio']['mean_volume_db']} dB`, peak `{verification['audio']['max_volume_db']} dB`"
            if verification.get("audio")
            else "- **Audio:** `MISSING`",
            f"- **A/V Sync Drift:** `{verification['av_sync_drift_seconds']}s` (max allowed `{MAX_AV_SYNC_DRIFT_SECONDS}s`)",
            f"- **Unintended Blank Segments:** `{verification['unintended_blank_segments'] or 'None detected'}`",
        ]
        if verification["warnings"]:
            qc_lines.append("")
            qc_lines.append("## Warnings (Non-Blocking Within Acceptable Tolerance)")
            qc_lines.extend(f"- **WARNING:** {w}" for w in verification["warnings"])
        if verification["failures"]:
            qc_lines.append("")
            qc_lines.append("## Failures (Blocking)")
            qc_lines.extend(f"- **FAILURE:** {f}" for f in verification["failures"])
        qc_report_path = out_dir / "quality_verification_report.md"
        qc_report_path.write_text("\n".join(qc_lines) + "\n", encoding="utf-8")

        exec_lines = [
            f"# V1.3.2 Production Execution Report (QC_ONLY) — {pack['title']}",
            "",
            f"- **Production Status:** `{status}`",
            f"- **Mode:** `QC_ONLY` | **Approved Voice:** `gemini_tts` / `{model}` / **`{voice}`**",
            f"- **Validated MP4:** `{final_mp4.name}` (`{verification['duration_seconds']}s`, `{verification['size_bytes']}` bytes)",
            f"- **Duration Status:** `{verification['duration_status']}`",
            "- **Gemini API Quota Consumed:** `0` requests (`0` paid calls)",
            f"- **Recovered Prior Artifacts:** `{imported_summary}`",
        ]
        if verification["warnings"]:
            exec_lines.append("")
            exec_lines.append("## Warnings")
            exec_lines.extend(f"- **WARNING:** {w}" for w in verification["warnings"])
        exec_report_path = out_dir / "production_execution_report.md"
        exec_report_path.write_text("\n".join(exec_lines) + "\n", encoding="utf-8")

        log(f"QC_ONLY run finished with status={status}")
        (out_dir / "execution.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
        checkpoint_payload = {
            "schema_version": "v1.3.2",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "status": status,
            "mode": "QC_ONLY",
            "company": pack["company"],
            "voice_provider": "gemini_tts",
            "voice_model": model,
            "voice_id": voice,
            "completed_chapters": chapter_ids,
            "remaining_chapters": [],
            "total_chapters": len(chapter_ids),
            "duration_status": verification["duration_status"],
            "warnings": verification["warnings"],
            "output_mp4": str(final_mp4),
        }
        (out_dir / "checkpoint.json").write_text(json.dumps(checkpoint_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        store.save(
            status=status,
            extra={
                "remaining_chapters": [],
                "duration_status": verification["duration_status"],
                "warnings": verification["warnings"],
            },
        )

        zip_path = out_dir / f"{slug}_deliverables_package.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for item in sorted(out_dir.rglob("*")):
                if (
                    item.is_file()
                    and item != zip_path
                    and "chapter_props" not in item.parts
                    and "recovery_state" not in item.parts
                ):
                    zf.write(item, arcname=item.relative_to(out_dir).as_posix())

        if status == "BLOCKED_QC_FAILED":
            raise PipelineBlockedError(
                "Documentary MP4 failed Section 17 QC:\n" + "\n".join(verification["failures"])
            )

        return {
            "status": status,
            "output_mp4": str(final_mp4),
            "zip_package": str(zip_path),
            "qc_report": str(qc_report_path),
            "execution_report": str(exec_report_path),
            "recovery_dir": str(store.recovery_dir),
            "completed_chapters": chapter_ids,
            "remaining_chapters": [],
            "warnings": verification["warnings"],
            "verification": verification,
            "api_report": api_report,
        }

    # === STAGE 1: RESEARCH & EVIDENCE VERIFICATION ===
    log("Stage 1 — Research & evidence verification")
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

    # === STAGE 2: FULL SCREENPLAY, CASTING & CHAPTER PLANNING ===
    log("Stage 2 — Full screenplay, episode-specific casting & chapter planning")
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
    (out_dir / "cast_registry.json").write_text(json.dumps(cast_registry, ensure_ascii=False, indent=2), encoding="utf-8")

    selected_chapters = [
        ch for ch in pack["chapters"] if not only_chapters or ch["id"] in set(only_chapters)
    ]

    # === STAGE 3: QUOTA-AWARE NARRATION GENERATION & PERSISTENT AUDIO STORAGE ===
    budget = QuotaBudget(max_new_requests=config.max_new_tts_requests_per_run)
    tts_chars_sent = 0
    audio_by_chapter: dict[str, dict[str, Any]] = {}

    if config.mode == "RENDER_ONLY":
        log("Stage 3 — RENDER_ONLY mode: loading verified existing chapter audio only (0 TTS API calls)")
        for ch in selected_chapters:
            filename, _ = chapter_audio_filename(ch, voice, model)
            existing = store.lookup_verified_audio(filename)
            if existing is not None:
                wav_path, stats = existing
                budget.record_cache_hit(ch["id"])
                audio_by_chapter[ch["id"]] = {
                    "provider": "gemini_tts",
                    "model": model,
                    "voice_id": voice,
                    "cache_hit": True,
                    "wav_path": str(wav_path),
                    "wav_sha256": stats["sha256"],
                    "duration_seconds": stats["duration_seconds"],
                }
    else:
        log("Stage 3 — Narration generation & persistent audio storage (Achird)")
        for idx, ch in enumerate(selected_chapters):
            try:
                info = _synthesize_chapter_audio_quota_aware(
                    chapter=ch,
                    store=store,
                    budget=budget,
                    repo_root=repo_root,
                    voice=voice,
                    model=model,
                    config=config,
                    log=log,
                )
            except PipelineBlockedError as exc:
                log(f"BLOCKED on chapter {ch['id']}: {exc}")
                (out_dir / "execution.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
                (out_dir / "checkpoint.json").write_text(
                    json.dumps(
                        {
                            "schema_version": "v1.3.1",
                            "status": "BLOCKED_RESUME_AVAILABLE",
                            "failed_chapter": ch["id"],
                            "reason": str(exc),
                            "completed_chapters": list(audio_by_chapter.keys()),
                        },
                        ensure_ascii=False,
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                store.save(status="BLOCKED_RESUME_AVAILABLE", extra={"reason": str(exc)})
                raise
            if info is not None:
                audio_by_chapter[ch["id"]] = info
                if not info["cache_hit"]:
                    tts_chars_sent += len(ch["speech_text"])
                    if idx < len(selected_chapters) - 1:
                        time.sleep(5.0)  # Polite free-tier RPM spacing
            elif budget.paused_due_to_quota:
                # Daily quota exhausted: stop immediately, do NOT call TTS for remaining chapters!
                break

    missing_audio_chapters = [ch["id"] for ch in selected_chapters if ch["id"] not in audio_by_chapter]
    log(
        f"Stage 3 complete — verified audio for {len(audio_by_chapter)}/{len(selected_chapters)} chapters "
        f"(new API calls={budget.new_requests_made}, cache hits={budget.cache_hits}, missing={len(missing_audio_chapters)})"
    )

    # === STAGE 3.5: PRE-RENDER NARRATION DURATION VALIDATION ===
    pre_render_duration_check: dict[str, Any] | None = None
    if not missing_audio_chapters and not only_chapters:
        pre_render_duration_check = validate_pre_render_narration_duration(
            audio_by_chapter=audio_by_chapter,
            chapters=selected_chapters,
            config=config,
        )
        (out_dir / "pre_render_duration_check.json").write_text(
            json.dumps(pre_render_duration_check, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        log(
            f"Stage 3.5 — Pre-render narration duration check: "
            f"{pre_render_duration_check['estimated_final_duration_seconds']}s "
            f"(narration={pre_render_duration_check['total_narration_audio_seconds']}s, "
            f"status={pre_render_duration_check['status']})"
        )
        for warn in pre_render_duration_check["warnings"]:
            log(f"Pre-render WARNING: {warn}")
        if not pre_render_duration_check["passed"] and config.mode != "AUDIO_ONLY":
            reason = "; ".join(pre_render_duration_check["failures"])
            log(f"BLOCKED pre-render duration check: {reason}")
            (out_dir / "execution.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
            (out_dir / "checkpoint.json").write_text(
                json.dumps(
                    {
                        "schema_version": "v1.3.2",
                        "status": "BLOCKED_DURATION_PRE_RENDER",
                        "reason": reason,
                        "pre_render_duration_check": pre_render_duration_check,
                        "completed_chapters": list(audio_by_chapter.keys()),
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            store.save(status="BLOCKED_DURATION_PRE_RENDER", extra={"reason": reason})
            raise PipelineBlockedError(f"Pre-render narration duration check BLOCKED:\n{reason}")

    # === STAGE 4: CINEMATIC 2D ANIMATION RENDERING (renders all chapters that have verified audio) ===
    remotion_hash = _hash_remotion_sources(remotion_dir)
    props_dir = out_dir / "chapter_props"
    props_dir.mkdir(parents=True, exist_ok=True)
    should_render = config.mode in {"FULL", "RESUME", "RENDER_ONLY"}
    browser = find_browser_executable() if should_render else None
    if should_render and not browser:
        raise PipelineBlockedError(
            "No Chrome/Chromium/Edge browser found for Remotion. Install Chromium or set REMOTION_BROWSER_EXECUTABLE."
        )

    chapter_records: list[dict[str, Any]] = []
    video_cache_hits = 0
    video_rendered_new = 0

    for ch_idx, ch in enumerate(selected_chapters, start=1):
        cid = ch["id"]
        if cid not in audio_by_chapter:
            continue
        voice_info = audio_by_chapter[cid]
        lead_in = float(ch.get("lead_in_sec", 0.55))
        tail_pad = float(ch.get("tail_pad_sec", 0.85))
        ch_duration = round(lead_in + voice_info["duration_seconds"] + tail_pad, 2)
        ch_frames = int(round(ch_duration * FPS))
        shot_frame_counts = _allocate_shot_frames(ch["shots"], ch_frames)

        remotion_shots = [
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
            for sh, s_frames in zip(ch["shots"], shot_frame_counts)
        ]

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
        video_filename = f"{cid}_{video_key}.mp4"
        cached_ch_mp4 = store.cache_chapters_dir / video_filename
        vid_hit = False
        vid_sha256: str | None = None

        if should_render:
            existing_vid = (
                store.lookup_verified_video(video_filename)
                if (config.resume_enabled and not config.force_regenerate_video)
                else None
            )
            if existing_vid is not None:
                cached_ch_mp4, v_stats = existing_vid
                vid_hit = True
                vid_sha256 = v_stats["sha256"]
                video_cache_hits += 1
                store.record_chapter_video(cid, cached_ch_mp4, v_stats["duration_seconds"], vid_sha256, cache_hit=True)
                log(f"Stage 4 [{cid}] — verified chapter video CACHE HIT ({cached_ch_mp4.name})")
            else:
                log(f"Stage 4 [{cid}] — rendering {ch_frames} frames ({ch_duration}s) via Remotion")
                assert browser is not None
                _render_remotion_video(
                    remotion_dir=remotion_dir,
                    composition_id="DocumentaryChapter",
                    props_path=props_file,
                    video_out=cached_ch_mp4,
                    browser_executable=browser,
                )
                v_stats = verify_chapter_mp4_integrity(cached_ch_mp4)
                if v_stats is None:
                    raise PipelineBlockedError(f"Rendered chapter MP4 failed integrity check: {cached_ch_mp4}")
                vid_sha256 = v_stats["sha256"]
                video_rendered_new += 1
                store.record_chapter_video(cid, cached_ch_mp4, v_stats["duration_seconds"], vid_sha256, cache_hit=False)

        chapter_records.append(
            {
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
                "video_sha256": vid_sha256,
                "video_cache_hit": vid_hit,
                "shots": remotion_shots,
            }
        )

    all_chapters_have_audio = len(chapter_records) == len(selected_chapters)
    all_chapters_rendered = all_chapters_have_audio and should_render

    # === STAGE 5: FINAL VIDEO ASSEMBLY, QC & COMPLETE DELIVERABLES ===
    final_mp4 = out_dir / f"{slug}_documentary_1080p.mp4"
    final_wav = out_dir / "narration_final.wav"
    final_mp3 = out_dir / "narration_final.mp3"
    thumb_png = out_dir / "youtube_thumbnail.png"
    verification: dict[str, Any] | None = None
    verification_frames: list[str] = []

    if all_chapters_rendered:
        log("Stage 5 — Assembling complete 10–15 min 1080p documentary MP4 with ducked soundscape")
        _assemble_full_documentary(chapter_records, final_mp4, final_wav, final_mp3)

        log("Stage 5 — Running Section 17 QC (FFprobe + volumedetect + blackdetect + A/V sync)")
        verification = verify_full_documentary_mp4(
            final_mp4,
            enforce_full_duration=not bool(only_chapters),
            preferred_min=config.preferred_min_duration_seconds,
            preferred_max=config.preferred_max_duration_seconds,
            acceptable_min=config.acceptable_min_duration_seconds,
            acceptable_max=config.acceptable_max_duration_seconds,
        )
        for warn in verification["warnings"]:
            log(f"Stage 5 QC WARNING: {warn}")
        (out_dir / "verification.json").write_text(
            json.dumps(verification, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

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
        c = 0.0
        for rec in chapter_records:
            rec["timeline_start_seconds"] = round(c, 3)
            rec["narration_start_seconds"] = round(c + rec["lead_in_sec"], 3)
            c += rec["chapter_duration_seconds"]

    # Determine truthful production status
    if not all_chapters_have_audio:
        status = "PAUSED_QUOTA"
    elif config.mode == "AUDIO_ONLY":
        status = "AUDIO_STAGE_COMPLETE"
    elif verification and verification["passed"]:
        status = "READY_FOR_MANUAL_REVIEW"
    else:
        status = "BLOCKED_QC_FAILED"

    # Export screenplay, timeline, SRT, YouTube metadata, API cost & execution reports
    srt_path = out_dir / "subtitles.srt"
    srt_count = _generate_synchronized_srt(chapter_records, srt_path) if chapter_records else 0

    (out_dir / "scene_timeline.json").write_text(
        json.dumps(
            {
                "schema_version": "v1.3.1",
                "status": status,
                "company": pack["company"],
                "title": pack["title"],
                "voice": {"provider": "gemini_tts", "model": model, "voice_id": voice},
                "completed_chapters": len(chapter_records),
                "total_chapters": len(selected_chapters),
                "remaining_chapters": missing_audio_chapters,
                "measured_completed_seconds": round(sum(r["chapter_duration_seconds"] for r in chapter_records), 2),
                "chapters": chapter_records,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    sp_lines = [
        f"# {pack['title']} — V1.3.1 Full Hinglish Documentary Screenplay",
        "",
        f"- **Status:** `{status}` | **Narrator:** `gemini_tts` / `{model}` / **`{voice}`**",
        f"- **Chapters Completed:** `{len(chapter_records)} / {len(selected_chapters)}`",
        "",
    ]
    ts_lines: list[str] = []
    rec_by_id = {r["id"]: r for r in chapter_records}
    cursor_plan = 0.0
    for idx_ch, ch in enumerate(selected_chapters, start=1):
        rec = rec_by_id.get(ch["id"])
        ts_val = rec["timeline_start_seconds"] if rec else cursor_plan
        ts_mmss = _fmt_mmss(ts_val)
        ts_lines.append(f"{ts_mmss} {ch['title']}")
        sf = ch["story_framework"]
        sp_lines.extend(
            [
                f"## Chapter {idx_ch}: {ch['title']} (`{ts_mmss}`)",
                f"- **Emotional Direction:** {ch['emotional_direction']} | **Palette:** `{ch['palette_mode']}`",
                f"- **What Happened:** {sf['what_happened']}",
                f"- **Why It Happened:** {sf['why_it_happened']}",
                f"- **Decision Made:** {sf['decision_made']}",
                f"- **Business Impact:** {sf['business_impact']}",
                f"- **What Happened Next:** {sf['what_next']}",
                f"- **Viewer Lesson:** {sf['viewer_lesson']}",
                "",
                "### Narration (Hinglish)",
                ch["narration_display"],
                "",
            ]
        )
        cursor_plan += rec["chapter_duration_seconds"] if rec else float(ch.get("target_seconds", 65))
    (out_dir / "screenplay.md").write_text("\n".join(sp_lines), encoding="utf-8")
    (out_dir / "chapter_timestamps.txt").write_text("\n".join(ts_lines) + "\n", encoding="utf-8")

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
        "Original 2D animated scenes and fictional composite characters are labeled 'Illustrative recreation'. "
        "Official filings and records are labeled 'Verified historical source'. No fabricated quotes or dialogue.\n\n"
        f"Verified Research Sources:\n{source_block}\n\n"
        + " ".join(hashtags)
        + "\n"
    )
    (out_dir / "youtube_description.txt").write_text(yt_desc, encoding="utf-8")

    deps = collect_dependency_versions(repo_root)
    (out_dir / "assets_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "v1.3.1",
                "company": pack["company"],
                "publish_enabled": False,
                "third_party_unlicensed_media": 0,
                "voice": {"provider": "gemini_tts", "model": model, "voice_id": voice, "robotic_fallback": False},
                "config": config.to_dict(),
                "dependencies": deps,
                "chapters_audio_verified": len(chapter_records),
                "chapters_video_verified": sum(1 for r in chapter_records if r.get("video_sha256")),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    api_report = {
        "schema_version": "v1.3.1",
        "status": status,
        "provider": "gemini_tts",
        "model": model,
        "voice_id": voice,
        "gemini_tts_api_calls_made": budget.new_requests_made,
        "max_new_tts_requests_per_run": config.max_new_tts_requests_per_run,
        "voice_cache_hits": budget.cache_hits,
        "chapter_video_cache_hits": video_cache_hits,
        "chapter_video_rendered_new": video_rendered_new,
        "tts_characters_synthesized": tts_chars_sent,
        "paid_api_calls": 0,
        "estimated_usd_cost": 0.0,
        "quota_telemetry": budget.to_dict(),
    }
    (out_dir / "api_usage_and_cost_report.json").write_text(
        json.dumps(api_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Production Execution Report & Quality Verification Report
    exec_lines = [
        f"# V1.3.1 Production Execution Report — {pack['title']}",
        "",
        f"- **Production Status:** `{status}`",
        f"- **Mode:** `{config.mode}` | **Approved Voice:** `gemini_tts` / `{model}` / **`{voice}`**",
        f"- **Completed Chapters (Audio):** `{len(chapter_records)} / {len(selected_chapters)}`",
        f"- **Completed Chapters (Video):** `{sum(1 for r in chapter_records if r.get('video_sha256'))} / {len(selected_chapters)}`",
        f"- **Remaining Chapters:** `{', '.join(missing_audio_chapters) or 'None (All chapters complete)'}`",
        f"- **TTS Budget Usage:** `{budget.new_requests_made} / {config.max_new_tts_requests_per_run}` new requests (`{budget.cache_hits}` cache hits, `0` paid calls)",
        f"- **Recovered Prior Artifacts:** `{imported_summary}`",
    ]
    if status == "PAUSED_QUOTA":
        exec_lines.extend(
            [
                "",
                "## Quota / Budget Pause Details (Work Safely Preserved)",
                f"- **Pause Reason:** {budget.pause_reason}",
                f"- **Last API Error:** `{budget.last_api_error or 'Per-run safety budget reached'}`",
                f"- **Earliest Recommended Retry (UTC):** `{budget.earliest_retry_utc}`",
                f"- **Earliest Recommended Retry (IST):** `{budget.earliest_retry_ist}`",
                "- **Preserved Files:** All completed chapter WAVs, chapter MP4s, SHA-256 hashes, and `state.json` are saved in `recovery_state/` and `cache/v1_3/`.",
            ]
        )
    exec_lines.extend(["", "## Chapter Verification Ledger"])
    for ch in selected_chapters:
        rec = rec_by_id.get(ch["id"])
        if rec:
            exec_lines.append(
                f"- **`{ch['id']}`**: AUDIO VERIFIED (`{rec['audio_duration_seconds']}s`, `{rec['audio_sha256'][:12]}…`) | "
                f"VIDEO `{'VERIFIED (' + rec['video_sha256'][:12] + '…)' if rec.get('video_sha256') else 'PENDING'}`"
            )
        else:
            exec_lines.append(f"- **`{ch['id']}`**: `PENDING_NEXT_QUOTA_WINDOW`")

    exec_report_path = out_dir / "production_execution_report.md"
    exec_report_path.write_text("\n".join(exec_lines) + "\n", encoding="utf-8")

    qc_lines = [
        f"# V1.3.1 Quality Verification Report — {pack['title']}",
        "",
        f"- **Overall Status:** `{status}`",
        f"- **Approved Voice Enforced:** `gemini_tts` / `{model}` / **`{voice}`** (Robotic fallback: `False`)",
        f"- **Synchronized Hinglish Subtitles:** `{srt_count}` cues exported to `subtitles.srt`",
        f"- **Claim Ledger:** `{len(pack['claims'])}` grounded claims linked to `{len(pack['sources'])}` HTTPS sources",
        f"- **Dynamic Episode Cast:** `{len(cast_registry['cast'])}` characters (permanent host: `False`)",
    ]
    if pre_render_duration_check:
        qc_lines.extend(
            [
                "",
                "## Pre-Render Narration Duration Validation",
                f"- **Estimated Final Duration:** `{pre_render_duration_check['estimated_final_duration_seconds']}s` (Narration audio: `{pre_render_duration_check['total_narration_audio_seconds']}s`)",
                f"- **Status:** `{pre_render_duration_check['status']}`",
                *(
                    [f"- **WARNING:** {w}" for w in pre_render_duration_check["warnings"]]
                    if pre_render_duration_check["warnings"]
                    else []
                ),
            ]
        )
    if verification:
        qc_lines.extend(
            [
                "",
                "## Technical Verification (FFprobe + Volumedetect + Blackdetect + A/V Sync)",
                f"- **Passed:** `{verification['passed']}`",
                f"- **Duration:** `{verification['duration_seconds']}s` (`{_fmt_mmss(verification['duration_seconds'])}`) — `{verification['duration_status']}`",
                f"- **Preferred Duration Range:** `{config.preferred_min_duration_seconds:.0f}–{config.preferred_max_duration_seconds:.0f}s` | **Acceptable Tolerance:** `{config.acceptable_min_duration_seconds:.0f}–{config.acceptable_max_duration_seconds:.0f}s`",
                f"- **Video:** `{verification['video']['width']}x{verification['video']['height']}` `{verification['video']['codec']}` / `{verification['video']['pix_fmt']}` @ `{verification['video']['r_frame_rate']}`",
                f"- **Audio:** `{verification['audio']['codec']}` @ `{verification['audio']['sample_rate']} Hz`, mean `{verification['audio']['mean_volume_db']} dB`, peak `{verification['audio']['max_volume_db']} dB`",
                f"- **A/V Sync Drift:** `{verification['av_sync_drift_seconds']}s` (max allowed `{MAX_AV_SYNC_DRIFT_SECONDS}s`)",
                f"- **Unintended Blank Segments:** `{verification['unintended_blank_segments'] or 'None detected'}`",
                f"- **Chapter Verification Frames:** `{len(verification_frames)}`",
                *([f"- **WARNING:** {w}" for w in verification["warnings"]] if verification["warnings"] else []),
                *(["- **Failures:** " + "; ".join(verification["failures"])] if verification["failures"] else []),
            ]
        )
    elif status == "PAUSED_QUOTA":
        qc_lines.extend(
            [
                "",
                "## Partial Progress Preserved (`PAUSED_QUOTA`)",
                f"- Completed chapters preserved for automatic resume: `{len(chapter_records)} / {len(selected_chapters)}`",
                f"- Earliest retry: `{budget.earliest_retry_utc}` (`{budget.earliest_retry_ist}`)",
            ]
        )
    (out_dir / "quality_verification_report.md").write_text("\n".join(qc_lines) + "\n", encoding="utf-8")

    # Save persistent checkpoint + recovery store state + execution log
    log(f"Production run finished with status={status}")
    (out_dir / "execution.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    checkpoint_payload = {
        "schema_version": "v1.3.1",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "mode": config.mode,
        "company": pack["company"],
        "voice_provider": "gemini_tts",
        "voice_model": model,
        "voice_id": voice,
        "completed_chapters": [r["id"] for r in chapter_records],
        "remaining_chapters": missing_audio_chapters,
        "total_chapters": len(selected_chapters),
        "quota": budget.to_dict(),
        "output_mp4": str(final_mp4) if all_chapters_rendered and final_mp4.exists() else None,
    }
    (out_dir / "checkpoint.json").write_text(json.dumps(checkpoint_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    store.save(status=status, extra={"remaining_chapters": missing_audio_chapters, "quota": budget.to_dict()})

    # Package downloadable ZIP (only when complete or containing reports/deliverables without duplicating raw recovery_state)
    zip_path = out_dir / f"{slug}_deliverables_package.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for item in sorted(out_dir.rglob("*")):
            if (
                item.is_file()
                and item != zip_path
                and "chapter_props" not in item.parts
                and "recovery_state" not in item.parts
            ):
                zf.write(item, arcname=item.relative_to(out_dir).as_posix())

    if status == "BLOCKED_QC_FAILED" and verification:
        raise PipelineBlockedError(
            "Documentary MP4 failed Section 17 QC:\n" + "\n".join(verification["failures"])
        )

    return {
        "status": status,
        "output_mp4": str(final_mp4) if (all_chapters_rendered and final_mp4.exists()) else None,
        "zip_package": str(zip_path),
        "qc_report": str(out_dir / "quality_verification_report.md"),
        "execution_report": str(exec_report_path),
        "recovery_dir": str(store.recovery_dir),
        "completed_chapters": [r["id"] for r in chapter_records],
        "remaining_chapters": missing_audio_chapters,
        "warnings": verification["warnings"] if verification else (pre_render_duration_check["warnings"] if pre_render_duration_check else []),
        "pre_render_duration_check": pre_render_duration_check,
        "verification": verification,
        "api_report": api_report,
    }
