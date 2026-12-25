"""V1.1 Natural Hinglish narration synthesis (zero paid APIs, no robotic fallback).

Uses Microsoft Edge Neural TTS via `edge-tts` (free, no API key, no large local
model download). Maps Romanized Hinglish lines cleanly to Devanagari + English
loanwords so `hi-IN-MadhurNeural` / `hi-IN-SwaraNeural` deliver natural Indian
code-switched documentary narration.

If neural narration cannot be generated and no operator-supplied audio file is
provided, this module raises `VoiceBlockedError` instead of substituting silent
or robotic TTS.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

DEFAULT_VOICE = "hi-IN-MadhurNeural"
ALLOWED_NEURAL_VOICES = {
    "hi-IN-MadhurNeural": {
        "label": "Madhur (Hindi/Hinglish Neural Male — Documentary)",
        "locale": "hi-IN",
        "provider": "edge-tts (Microsoft Edge Neural, zero paid API)",
    },
    "hi-IN-SwaraNeural": {
        "label": "Swara (Hindi/Hinglish Neural Female — Documentary)",
        "locale": "hi-IN",
        "provider": "edge-tts (Microsoft Edge Neural, zero paid API)",
    },
}

# Curated Devanagari + English-loanword pronunciation mappings for authentic Hinglish
# neural delivery without altering the factual meaning of the approved script.
HINGLISH_SPEECH_OVERRIDES: dict[str, str] = {
    (
        "1865 mein Nokia ki shuruaat ek wood pulp mill se hui thi. "
        "Sochiye, ek mill se mobile technology tak ka safar kitna bada change tha."
    ): (
        "अठारह सौ पैंसठ में Nokia की शुरुआत एक wood pulp mill से हुई थी। "
        "सोचिए, एक mill से mobile technology तक का सफर, कितना बड़ा change था।"
    ),
    (
        "Nokia ka naam sunte hi phone yaad aata hai. "
        "Lekin kya aapko pata hai, is company ki kahani mobile phone se shuru hi nahi hui thi?"
    ): (
        "Nokia का नाम सुनते ही phone याद आता है। "
        "लेकिन क्या आपको पता है, इस company की कहानी mobile phone से शुरू ही नहीं हुई थी?"
    ),
}


class VoiceBlockedError(RuntimeError):
    """Raised when natural neural narration cannot be synthesized (no robotic fallback)."""


def get_speech_text(narration: str, override: str | None = None) -> str:
    """Return natural Devanagari+English speech text for Hindi/Hinglish neural voices."""
    if override and override.strip():
        return override.strip()
    return HINGLISH_SPEECH_OVERRIDES.get(narration.strip(), narration.strip())


def voice_cache_key(voice: str, speech_text: str, rate: str, pitch: str) -> str:
    payload = json.dumps(
        {"voice": voice, "speech_text": speech_text, "rate": rate, "pitch": pitch},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def probe_audio(audio_path: Path) -> dict[str, Any]:
    """Measure audio duration, codec, sample rate, and mean volume using ffprobe/ffmpeg."""
    if not audio_path.exists() or audio_path.stat().st_size == 0:
        raise VoiceBlockedError(f"Audio file missing or empty: {audio_path}")

    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration,size,bit_rate:stream=codec_name,sample_rate,channels",
        "-of",
        "json",
        str(audio_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise VoiceBlockedError(f"ffprobe failed on {audio_path}: {proc.stderr.strip()}")
    data = json.loads(proc.stdout)
    duration = float(data.get("format", {}).get("duration", 0.0))
    streams = data.get("streams", [])
    stream = streams[0] if streams else {}

    # Verify non-silent audio using ffmpeg volumedetect
    vol_cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(audio_path),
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

    if duration <= 0.5:
        raise VoiceBlockedError(f"Audio duration too short ({duration:.2f}s): {audio_path}")
    if mean_db is not None and mean_db < -55.0:
        raise VoiceBlockedError(f"Audio appears silent (mean {mean_db:.1f} dB); silent fallback prohibited")

    return {
        "path": str(audio_path),
        "duration_seconds": round(duration, 3),
        "codec": stream.get("codec_name"),
        "sample_rate": int(stream["sample_rate"]) if stream.get("sample_rate") else None,
        "channels": stream.get("channels"),
        "mean_volume_db": mean_db,
        "max_volume_db": max_db,
    }


async def _synthesize_edge_tts(
    speech_text: str,
    voice: str,
    rate: str,
    pitch: str,
    out_mp3: Path,
    word_boundaries_out: Path,
) -> None:
    try:
        import edge_tts  # type: ignore
    except ImportError as exc:
        raise VoiceBlockedError(
            "edge-tts is not installed. Install with `pip install edge-tts` or pass --audio-file."
        ) from exc

    last_exc: Exception | None = None
    for attempt in range(3):
        try:
            communicator = edge_tts.Communicate(
                text=speech_text,
                voice=voice,
                rate=rate,
                pitch=pitch,
            )
            boundaries: list[dict[str, Any]] = []
            audio_chunks = bytearray()
            async for chunk in communicator.stream():
                ctype = chunk.get("type")
                if ctype == "audio":
                    audio_chunks.extend(chunk["data"])
                elif ctype in {"WordBoundary", "SentenceBoundary"}:
                    boundaries.append(
                        {
                            "type": ctype,
                            "offset_seconds": round(chunk.get("offset", 0) / 10_000_000, 3),
                            "duration_seconds": round(chunk.get("duration", 0) / 10_000_000, 3),
                            "text": chunk.get("text", ""),
                        }
                    )
            if audio_chunks:
                out_mp3.parent.mkdir(parents=True, exist_ok=True)
                out_mp3.write_bytes(bytes(audio_chunks))
                word_boundaries_out.write_text(
                    json.dumps(boundaries, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                return
        except Exception as exc:
            last_exc = exc
            if attempt < 2:
                await asyncio.sleep(1.5 * (attempt + 1))

    if last_exc is not None:
        raise last_exc
    raise VoiceBlockedError("edge-tts returned zero audio bytes; check network access or pass --audio-file")


def synthesize_or_load_narration(
    narration: str,
    cache_dir: Path,
    voice: str = DEFAULT_VOICE,
    rate: str = "+0%",
    pitch: str = "+0Hz",
    speech_override: str | None = None,
    provided_audio_file: Path | None = None,
) -> dict[str, Any]:
    """Generate cached neural Hinglish narration or load operator-supplied recording.

    Never falls back to robotic system TTS or silence.
    """
    if provided_audio_file is not None:
        if not provided_audio_file.exists():
            raise VoiceBlockedError(f"Operator-supplied audio file not found: {provided_audio_file}")
        stats = probe_audio(provided_audio_file)
        return {
            "source": "operator_supplied_audio",
            "voice": "human_or_external_approved",
            "narration_display": narration,
            "speech_text": narration,
            "cache_hit": True,
            "word_boundaries_path": None,
            "approval_status": "PENDING_OPERATOR_VOICE_APPROVAL",
            **stats,
        }

    if voice not in ALLOWED_NEURAL_VOICES:
        raise VoiceBlockedError(
            f"Unsupported voice '{voice}'. Allowed zero-cost neural Hinglish voices: {', '.join(sorted(ALLOWED_NEURAL_VOICES))}"
        )

    speech_text = get_speech_text(narration, speech_override)
    key = voice_cache_key(voice, speech_text, rate, pitch)
    audio_cache_dir = cache_dir / "voice"
    audio_cache_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = audio_cache_dir / f"{key}.mp3"
    boundaries_path = audio_cache_dir / f"{key}.boundaries.json"

    cache_hit = mp3_path.exists() and mp3_path.stat().st_size > 0
    if not cache_hit:
        try:
            asyncio.run(
                _synthesize_edge_tts(
                    speech_text=speech_text,
                    voice=voice,
                    rate=rate,
                    pitch=pitch,
                    out_mp3=mp3_path,
                    word_boundaries_out=boundaries_path,
                )
            )
        except VoiceBlockedError:
            raise
        except Exception as exc:
            raise VoiceBlockedError(
                f"Neural Hinglish TTS failed ({type(exc).__name__}: {exc}). "
                "No robotic or silent fallback is allowed. Re-run with network access for edge-tts "
                "or supply a recorded Hinglish voiceover with --audio-file."
            ) from exc

    stats = probe_audio(mp3_path)
    return {
        "source": ALLOWED_NEURAL_VOICES[voice]["provider"],
        "voice": voice,
        "voice_label": ALLOWED_NEURAL_VOICES[voice]["label"],
        "rate": rate,
        "pitch": pitch,
        "narration_display": narration,
        "speech_text": speech_text,
        "cache_key": key,
        "cache_hit": cache_hit,
        "word_boundaries_path": str(boundaries_path) if boundaries_path.exists() else None,
        "approval_status": "PENDING_SEPARATE_VOICE_APPROVAL",
        **stats,
    }
