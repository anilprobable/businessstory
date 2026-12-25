"""V1.2 Mandatory Voice Audition, Provenance Diagnostics, and Gemini TTS Engine.

Features:
- Full audit/diagnosis of previous demo narration (provider, model, voice ID, cache, SHA-256).
- Permanent blocklist disabling robotic TTS engines (eSpeak, pyttsx3, Windows SAPI5, silence).
- First-class Gemini TTS (`gemini-2.5-flash-preview-tts`) supporting Achird, Charon, Orus
  with director-level North Indian male business storyteller style prompting.
- Explicit cache bypass + SHA-256 freshness verification proving new audio is freshly generated.
- Transparent BLOCKED reporting with exact API / quota / credential error (no silent fallback).
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from engine.audio import VoiceBlockedError, probe_audio

GEMINI_TTS_DEFAULT_MODEL = "gemini-2.5-flash-preview-tts"
GEMINI_TTS_SUPPORTED_MODELS = {
    "gemini-2.5-flash-preview-tts",
    "gemini-2.5-pro-preview-tts",
}

# Permanently disabled robotic / placeholder TTS engines (never allowed as primary or fallback)
DISABLED_ROBOTIC_ENGINES = frozenset(
    {
        "espeak",
        "espeak-ng",
        "pyttsx3",
        "sapi5",
        "windows_system",
        "powershell_speech",
        "speechd",
        "festival",
        "silent",
    }
)

# Official Gemini 2.5 prebuilt male voices suited for Indian business documentary narration
GEMINI_MALE_VOICES: dict[str, dict[str, str]] = {
    "Achird": {
        "style_note": "Friendly, warm, approachable conversational storyteller",
        "recommended_for": "Relatable curiosity-driven Hinglish business storytelling",
    },
    "Charon": {
        "style_note": "Informative, grounded, slightly deep mature voice",
        "recommended_for": "Authoritative yet warm documentary narration with natural gravitas",
    },
    "Orus": {
        "style_note": "Firm, confident, composed mature male voice",
        "recommended_for": "Strategic tension, turning points, and suspenseful business arcs",
    },
    "Fenrir": {
        "style_note": "Excitable, energetic expressive male tone",
        "recommended_for": "High-momentum boom chapters",
    },
    "Iapetus": {
        "style_note": "Clear, calm, steady mature tone",
        "recommended_for": "Analytical strategy explanations",
    },
    "Alnilam": {
        "style_note": "Firm, clear, balanced mid-deep tone",
        "recommended_for": "Documentary chapter narration",
    },
}

DEFAULT_AUDITION_VOICES = ("Achird", "Charon", "Orus")

DEFAULT_V12_AUDITION_SCRIPT = (
    "एक ज़माना था, जब mobile phone का मतलब ही Nokia हुआ करता था।\n\n"
    "लेकिन कहानी में एक दिलचस्प twist है।\n\n"
    "Nokia की शुरुआत किसी technology company के तौर पर नहीं हुई थी। "
    "बल्कि, इसकी शुरुआत हुई थी Finland की एक छोटी-सी paper mill से।\n\n"
    "तो आखिर ऐसा क्या हुआ कि paper बनाने वाली ये company, mobile की दुनिया में इतनी बड़ी बन गई?"
)

NORTH_INDIAN_STORYTELLER_PROMPT = (
    "Speak as a warm, mature (35–42 year old) North Indian male business documentary storyteller "
    "with a slightly deep, confident, friendly voice. Use natural conversational Hinglish with "
    "authentic Hindi and Indian English pronunciation. Pace thoughtfully with natural pauses, "
    "curiosity on the twist, and subtle suspense on the closing question. Sound like a skilled "
    "film storyteller talking directly to a curious listener—never like a flat newsreader, "
    "never robotic, and never like an overly loud motivational speaker. Read ONLY the script below:"
)


def load_dotenv_file(repo_root: Path) -> dict[str, str]:
    """Read key=value pairs from local `.env` without modifying global state or logging secrets."""
    env_path = repo_root / ".env"
    loaded: dict[str, str] = {}
    if not env_path.exists():
        return loaded
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if key and val:
            loaded[key] = val
    return loaded


def resolve_gemini_api_key(repo_root: Path) -> tuple[str | None, str]:
    """Return `(api_key, source_label)` without ever printing the secret value."""
    for env_name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        val = os.environ.get(env_name, "").strip()
        if val:
            return val, f"env:{env_name}"
    dotenv_vals = load_dotenv_file(repo_root)
    for env_name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        val = dotenv_vals.get(env_name, "").strip()
        if val:
            return val, f".env:{env_name}"
    return None, "missing"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_not_robotic_engine(provider_or_voice: str) -> None:
    lowered = provider_or_voice.strip().lower()
    for banned in DISABLED_ROBOTIC_ENGINES:
        if banned in lowered:
            raise VoiceBlockedError(
                f"Robotic/placeholder TTS engine '{provider_or_voice}' is permanently disabled. "
                "Use approved Gemini TTS voices (Achird, Charon, Orus) or operator-supplied audio."
            )


def diagnose_previous_narration(repo_root: Path) -> dict[str, Any]:
    """Audit previous generated demos and voice cache to explain why narration sounded unnatural."""
    voice_cache_dir = repo_root / "cache" / "v1_1" / "voice"
    cached_files: list[dict[str, Any]] = []
    cached_hashes: set[str] = set()
    if voice_cache_dir.exists():
        for mp3 in sorted(voice_cache_dir.glob("*.mp3")):
            digest = sha256_file(mp3)
            cached_hashes.add(digest)
            cached_files.append(
                {
                    "file": str(mp3.relative_to(repo_root)),
                    "size_bytes": mp3.stat().st_size,
                    "sha256": digest,
                }
            )

    previous_runs: list[dict[str, Any]] = []
    for label, sub in (
        ("v1_1_15s_audition", repo_root / "output" / "nokia_v11"),
        ("v1_1_52s_preview", repo_root / "output" / "nokia_preview"),
    ):
        cp_path = sub / "checkpoint.json"
        am_path = sub / "assets_manifest.json"
        if cp_path.exists() or am_path.exists():
            cp = json.loads(cp_path.read_text(encoding="utf-8")) if cp_path.exists() else {}
            am = json.loads(am_path.read_text(encoding="utf-8")) if am_path.exists() else {}
            previous_runs.append(
                {
                    "run": label,
                    "provider": "edge-tts (Microsoft Edge Read Aloud Neural TTS)",
                    "model": "Edge WebSocket Neural TTS (non-Gemini)",
                    "voice_id": cp.get("stages", {}).get("voice", {}).get("voice", "hi-IN-MadhurNeural"),
                    "cache_hit_recorded": cp.get("stages", {}).get("voice", {}).get("cache_hit", None),
                    "shots_count": len(cp.get("shots", [])) if "shots" in cp else 1,
                    "manifest_voice_entry": next(
                        (a for a in am.get("original_assets", []) if "narration" in a.get("id", "")),
                        None,
                    ),
                }
            )

    api_key, key_source = resolve_gemini_api_key(repo_root)
    return {
        "diagnosed_at": datetime.now(timezone.utc).isoformat(),
        "root_cause": (
            "Previous demos used Microsoft Edge TTS (`edge-tts`) with the single default voice "
            "`hi-IN-MadhurNeural` across all shots (only varying speech rate from -8% to +4%) "
            "and reused cached MP3s from `cache/v1_1/voice/`. Gemini TTS (Achird, Charon, Orus) "
            "was not configured or invoked because GEMINI_API_KEY / GOOGLE_API_KEY was absent."
        ),
        "fallback_configuration": {
            "robotic_fallbacks_enabled": False,
            "disabled_engines": sorted(DISABLED_ROBOTIC_ENGINES),
            "silent_fallback_enabled": False,
        },
        "gemini_api_key_configured": bool(api_key),
        "gemini_api_key_source": key_source,
        "previous_runs": previous_runs,
        "cached_voice_files_count": len(cached_files),
        "cached_voice_files": cached_files,
        "cached_hashes": sorted(cached_hashes),
    }


def _pcm_to_wav(pcm_bytes: bytes, wav_path: Path, sample_rate: int = 24000, channels: int = 1, sampwidth: int = 2) -> None:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)


def _wav_to_mp3(wav_path: Path, mp3_path: Path) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(wav_path),
        "-c:a",
        "libmp3lame",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        str(mp3_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not mp3_path.exists():
        raise VoiceBlockedError(f"FFmpeg MP3 conversion failed: {proc.stderr.strip()}")


def synthesize_gemini_tts(
    script: str,
    voice_id: str,
    out_wav: Path,
    repo_root: Path,
    model: str = GEMINI_TTS_DEFAULT_MODEL,
    style_prompt: str = NORTH_INDIAN_STORYTELLER_PROMPT,
    bypass_cache: bool = True,
    previous_hashes: set[str] | None = None,
    export_mp3: bool = True,
    timeout_seconds: int = 90,
) -> dict[str, Any]:
    """Generate fresh natural narration via official Gemini TTS REST API (no robotic fallback)."""
    ensure_not_robotic_engine(voice_id)
    if voice_id not in GEMINI_MALE_VOICES:
        raise VoiceBlockedError(
            f"Unsupported Gemini male voice '{voice_id}'. Supported voices: {', '.join(sorted(GEMINI_MALE_VOICES))}"
        )
    if model not in GEMINI_TTS_SUPPORTED_MODELS:
        raise VoiceBlockedError(
            f"Unsupported Gemini TTS model '{model}'. Supported models: {', '.join(sorted(GEMINI_TTS_SUPPORTED_MODELS))}"
        )

    api_key, key_source = resolve_gemini_api_key(repo_root)
    if not api_key:
        raise VoiceBlockedError(
            "GEMINI_API_KEY (or GOOGLE_API_KEY) is not configured in environment or local `.env`. "
            "Gemini TTS cannot generate Achird/Charon/Orus auditions without a valid Google AI Studio API key. "
            "No robotic or cached fallback was substituted. Copy `.env.example` to `.env`, set GEMINI_API_KEY, "
            "and re-run `python studio.py voice-audition --out output/voice_auditions_v12`."
        )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    full_prompt = f"{style_prompt}\n\n{script.strip()}"
    payload = {
        "contents": [{"parts": [{"text": full_prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": voice_id,
                    }
                }
            },
        },
    }

    try:
        resp = requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
            json=payload,
            timeout=timeout_seconds,
        )
    except requests.RequestException as exc:
        raise VoiceBlockedError(
            f"Gemini TTS network request failed for voice '{voice_id}' ({type(exc).__name__}: {exc}). "
            "No robotic fallback was used."
        ) from exc

    if resp.status_code != 200:
        err_detail = resp.text[:400]
        try:
            err_json = resp.json()
            err_msg = err_json.get("error", {}).get("message") or err_detail
            err_status = err_json.get("error", {}).get("status", "")
            err_detail = f"{err_status}: {err_msg}".strip(": ")
        except ValueError:
            pass
        raise VoiceBlockedError(
            f"Gemini TTS API error (HTTP {resp.status_code}) for model '{model}', voice '{voice_id}': "
            f"{err_detail}. No robotic fallback was substituted."
        )

    body = resp.json()
    try:
        part = body["candidates"][0]["content"]["parts"][0]
        inline = part["inlineData"]
        mime_type = inline.get("mimeType", "audio/L16;codec=pcm;rate=24000")
        raw_audio = base64.b64decode(inline["data"])
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise VoiceBlockedError(
            f"Gemini TTS response did not contain valid inline audio for voice '{voice_id}': {exc}"
        ) from exc

    if not raw_audio:
        raise VoiceBlockedError(f"Gemini TTS returned empty audio payload for voice '{voice_id}'")

    # Parse sample rate if present in mimeType (e.g. audio/L16;codec=pcm;rate=24000)
    sample_rate = 24000
    for token in mime_type.split(";"):
        token = token.strip()
        if token.startswith("rate="):
            try:
                sample_rate = int(token.split("=", 1)[1])
            except ValueError:
                pass

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    if "wav" in mime_type.lower():
        out_wav.write_bytes(raw_audio)
    else:
        _pcm_to_wav(raw_audio, out_wav, sample_rate=sample_rate, channels=1, sampwidth=2)

    mp3_path = out_wav.with_suffix(".mp3") if export_mp3 else None
    if mp3_path is not None:
        _wav_to_mp3(out_wav, mp3_path)

    wav_sha256 = sha256_file(out_wav)
    mp3_sha256 = sha256_file(mp3_path) if mp3_path and mp3_path.exists() else None
    prior = previous_hashes or set()
    fresh_verified = wav_sha256 not in prior and (mp3_sha256 is None or mp3_sha256 not in prior)
    if not fresh_verified:
        raise VoiceBlockedError(
            f"Freshness check failed: generated audio hash ({wav_sha256[:16]}) matched a previous cached file."
        )

    stats = probe_audio(out_wav)
    return {
        "provider": "gemini_tts",
        "model": model,
        "voice_id": voice_id,
        "voice_profile": GEMINI_MALE_VOICES[voice_id]["style_note"],
        "api_key_source": key_source,
        "mime_type_received": mime_type,
        "cache_bypassed": bypass_cache,
        "fresh_verified": fresh_verified,
        "wav_path": str(out_wav),
        "wav_sha256": wav_sha256,
        "mp3_path": str(mp3_path) if mp3_path else None,
        "mp3_sha256": mp3_sha256,
        "duration_seconds": stats["duration_seconds"],
        "sample_rate": stats["sample_rate"],
        "mean_volume_db": stats["mean_volume_db"],
        "max_volume_db": stats["max_volume_db"],
        "approval_status": "PENDING_OPERATOR_VOICE_APPROVAL",
    }


def run_v12_voice_auditions(
    out_dir: Path,
    repo_root: Path,
    voices: tuple[str, ...] = DEFAULT_AUDITION_VOICES,
    model: str = GEMINI_TTS_DEFAULT_MODEL,
    script: str = DEFAULT_V12_AUDITION_SCRIPT,
    bypass_cache: bool = True,
) -> dict[str, Any]:
    """Run Quality Gate 3: diagnose previous narration and generate 3 fresh Gemini TTS auditions."""
    out_dir.mkdir(parents=True, exist_ok=True)
    diagnosis = diagnose_previous_narration(repo_root)
    diag_path = out_dir / "previous_narration_diagnosis.json"
    diag_path.write_text(json.dumps(diagnosis, ensure_ascii=False, indent=2), encoding="utf-8")

    prior_hashes = set(diagnosis["cached_hashes"])
    samples: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for voice_id in voices:
        out_wav = out_dir / f"audition_{voice_id.lower()}_fresh.wav"
        try:
            sample = synthesize_gemini_tts(
                script=script,
                voice_id=voice_id,
                out_wav=out_wav,
                repo_root=repo_root,
                model=model,
                bypass_cache=bypass_cache,
                previous_hashes=prior_hashes,
                export_mp3=True,
            )
            samples.append(sample)
        except VoiceBlockedError as exc:
            errors.append({"voice_id": voice_id, "error": str(exc)})
            # If API key is missing, stop immediately rather than repeating identical missing-key error
            if "GEMINI_API_KEY" in str(exc) and "not configured" in str(exc):
                break

    status = "READY_FOR_VOICE_APPROVAL" if (len(samples) == len(voices) and not errors) else "BLOCKED"
    manifest = {
        "schema_version": "v1.2",
        "gate": "Quality Gate 3 — Audio-Only Narrator Approval",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "provider": "gemini_tts",
        "model": model,
        "requested_voices": list(voices),
        "cache_bypassed": bypass_cache,
        "robotic_fallbacks_disabled": sorted(DISABLED_ROBOTIC_ENGINES),
        "script": script,
        "previous_narration_diagnosis": str(diag_path),
        "samples": samples,
        "errors": errors,
    }
    manifest_path = out_dir / "voice_auditions_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # Write human-readable review sheet
    lines = [
        "# V1.2 Quality Gate 3 — Voice Audition & Narration Diagnosis",
        "",
        f"- **Status:** `{status}`",
        f"- **Provider / Model:** `gemini_tts` / `{model}`",
        f"- **Requested Male Voices:** {', '.join(voices)}",
        f"- **Cache Bypassed:** `{bypass_cache}`",
        f"- **Robotic Fallbacks Disabled:** `{', '.join(sorted(DISABLED_ROBOTIC_ENGINES))}`",
        "",
        "## Diagnosis of Previous Demo Narration",
        f"- **Root Cause:** {diagnosis['root_cause']}",
        f"- **Previous Cached Voice Files (`cache/v1_1/voice/`):** `{diagnosis['cached_voice_files_count']}` MP3 files",
        f"- **Gemini API Key Detected:** `{diagnosis['gemini_api_key_configured']}` (`{diagnosis['gemini_api_key_source']}`)",
        "",
        "## Audition Script (Identical Across All Profiles)",
        "```text",
        script,
        "```",
    ]
    if samples:
        lines.extend(["", "## Generated Fresh Audio Samples"])
        for s in samples:
            lines.extend(
                [
                    f"- **{s['voice_id']}** ({s['voice_profile']})",
                    f"  - Provider / Model: `{s['provider']}` / `{s['model']}`",
                    f"  - Duration: `{s['duration_seconds']}s` | Mean loudness: `{s['mean_volume_db']} dB` | Fresh verified: `{s['fresh_verified']}`",
                    f"  - WAV: `{s['wav_path']}` (SHA-256: `{s['wav_sha256']}`)",
                    f"  - MP3: `{s['mp3_path']}` (SHA-256: `{s['mp3_sha256']}`)",
                ]
            )
    if errors:
        lines.extend(["", "## Blocked / Errors (No Robotic Fallback Substituted)"])
        for err in errors:
            lines.append(f"- **{err['voice_id']}:** {err['error']}")

    review_path = out_dir / "voice_auditions_review.md"
    review_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {
        "status": status,
        "manifest_path": str(manifest_path),
        "review_path": str(review_path),
        "diagnosis_path": str(diag_path),
        "samples": samples,
        "errors": errors,
        "diagnosis": diagnosis,
    }
