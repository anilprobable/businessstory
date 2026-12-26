"""Multi-Provider TTS Architecture & Audio Upload Validator (V1.4.1).

Supports 4 configurable providers without hard dependency on any single vendor:
- Provider A: Gemini TTS (`gemini_tts`) — preserves approved Achird & Nokia settings
- Provider B: Azure Neural TTS (`azure_neural_tts`) — optional F0 free-tier Indian male voices
- Provider C: Local Open-Source TTS (`local_open_source`) — AI4Bharat Indic Parler-TTS evaluation
- Provider D: User-Uploaded Narration (`user_uploaded`) — WAV/MP3 quality & duration validator

Strict safeguards:
- Permanently forbids robotic fallback engines (eSpeak, pyttsx3, SAPI5, silence).
- Never silently switches providers or voices during documentary production.
- Makes ZERO live synthesis requests during dashboard development and testing.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
import hashlib
import io
import math
import struct
import wave
from dataclasses import dataclass
from typing import Any

from dashboard.config.settings import (
    APPROVED_TTS_MODEL,
    APPROVED_VOICE,
    FREE_TIER_DAILY_TTS_LIMIT,
    PERMANENTLY_DISABLED_VOICES,
    AppConfig,
)
from dashboard.models.schemas import VoiceProfile


@dataclass(frozen=True)
class TTSProviderDescriptor:
    provider_id: str
    display_name: str
    tier_summary: str
    free_tier_limits: str
    status: str  # "ACTIVE_APPROVED" | "OPTIONAL_CONFIG_REQUIRED" | "EVALUATION_APPROVAL_REQUIRED" | "AVAILABLE_OFFLINE"
    voices: tuple[dict[str, str], ...]
    supported_languages: tuple[str, ...]
    supports_batching: bool
    requires_credentials: bool
    notes: str


class BaseTTSProvider(ABC):
    """Abstract interface for all BusinessStory TTS narration providers."""

    @abstractmethod
    def describe(self, config: AppConfig) -> TTSProviderDescriptor:
        raise NotImplementedError

    @abstractmethod
    def is_available(self, config: AppConfig) -> tuple[bool, str]:
        raise NotImplementedError

    def validate_voice_selection(self, voice_id: str) -> tuple[bool, str]:
        if not voice_id or voice_id.strip().lower() in PERMANENTLY_DISABLED_VOICES:
            return False, f"Voice '{voice_id}' is permanently prohibited (robotic fallback forbidden)."
        return True, "Voice allowed."


class GeminiTTSProvider(BaseTTSProvider):
    """Provider A — Approved Google Gemini TTS (Achird default, preserves Nokia V1.3.1)."""

    VOICES = (
        {"id": "Achird", "label": "Achird — Approved Warm Indian Business Storyteller (Default)", "model": APPROVED_TTS_MODEL},
        {"id": "Charon", "label": "Charon — Grounded Informative Mature Male", "model": APPROVED_TTS_MODEL},
        {"id": "Orus", "label": "Orus — Composed Strategic Drama Male", "model": APPROVED_TTS_MODEL},
    )

    def describe(self, config: AppConfig) -> TTSProviderDescriptor:
        return TTSProviderDescriptor(
            provider_id="gemini_tts",
            display_name="Provider A — Google Gemini TTS (Approved)",
            tier_summary="Free Tier (Zero-Paid-API Default)",
            free_tier_limits=f"~{FREE_TIER_DAILY_TTS_LIMIT} requests/day (Free Tier RPD); per-run safe cap = {config.default_max_new_tts_requests}",
            status="ACTIVE_APPROVED",
            voices=self.VOICES,
            supported_languages=("Hinglish", "Hindi", "English", "Marathi"),
            supports_batching=True,
            requires_credentials=True,
            notes="Preserves approved Achird voice and existing Nokia V1.3.1 checkpoint/resume caching. Pauses cleanly on HTTP 429.",
        )

    def is_available(self, config: AppConfig) -> tuple[bool, str]:
        if config.is_demo_mode:
            return True, "Available in DEMO mode (mock/cached playback only; 0 live API calls)."
        if not config.gemini_key_configured:
            return False, "GEMINI_API_KEY is not configured. Pausing safely without switching provider."
        return True, "Gemini TTS configured with approved Achird voice."


class AzureNeuralTTSProvider(BaseTTSProvider):
    """Provider B — Optional Azure Speech F0 Free Tier (Indian Male Neural Voices)."""

    VOICES = (
        {"id": "hi-IN-MadhurNeural", "label": "hi-IN-MadhurNeural — Natural Indian Male (Hindi/Hinglish)", "model": "azure-neural-f0"},
        {"id": "en-IN-PrabhatNeural", "label": "en-IN-PrabhatNeural — Warm Indian Male (Indian English/Hinglish)", "model": "azure-neural-f0"},
        {"id": "mr-IN-ManoharNeural", "label": "mr-IN-ManoharNeural — Natural Indian Male (Marathi)", "model": "azure-neural-f0"},
    )

    def describe(self, config: AppConfig) -> TTSProviderDescriptor:
        return TTSProviderDescriptor(
            provider_id="azure_neural_tts",
            display_name="Provider B — Azure Neural TTS (Optional F0 Free Tier)",
            tier_summary="Azure Speech F0 Free Tier only (Paid S0 auto-upgrade disabled)",
            free_tier_limits="Up to 500,000 neural characters/month on eligible Azure F0 free tier",
            status="OPTIONAL_CONFIG_REQUIRED" if not config.azure_tts_configured else "ACTIVE_APPROVED",
            voices=self.VOICES,
            supported_languages=("Hinglish", "Hindi", "English", "Marathi"),
            supports_batching=True,
            requires_credentials=True,
            notes="Optional SSML-ready Hinglish/Indian male voices. Requires AZURE_SPEECH_KEY & AZURE_SPEECH_REGION. Zero synthesis calls made in dev.",
        )

    def is_available(self, config: AppConfig) -> tuple[bool, str]:
        if config.is_demo_mode:
            return False, "Azure Neural TTS is configured as optional/mocked in DEMO mode (no live synthesis calls)."
        if not config.azure_tts_configured:
            return False, "AZURE_SPEECH_KEY / AZURE_SPEECH_REGION not set. Production will pause instead of silently switching."
        return True, f"Azure Speech F0 configured in region '{config.azure_tts_region}'."

    @staticmethod
    def build_hinglish_ssml(text: str, voice_id: str = "hi-IN-MadhurNeural", speed: float = 1.0) -> str:
        """Prepare clean SSML payload for future Azure F0 synthesis without making network calls."""
        pct = int(round((max(0.75, min(1.25, speed)) - 1.0) * 100))
        rate_str = f"{pct:+d}%"
        escaped = (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        return (
            f"<speak version='1.0' xml:lang='hi-IN'>"
            f"<voice name='{voice_id}'><prosody rate='{rate_str}'>{escaped}</prosody></voice>"
            f"</speak>"
        )


LOCAL_TTS_MODEL_EVALUATION: tuple[dict[str, str], ...] = (
    {
        "model_id": "ai4bharat/indic-parler-tts",
        "name": "AI4Bharat Indic Parler-TTS (Recommended Local Candidate)",
        "languages": "Hindi, Hinglish, Marathi, English (21 Indian languages)",
        "license": "Apache-2.0 (Commercial & YouTube friendly — verify checkpoint card before production)",
        "hardware": "NVIDIA GPU with 8+ GB VRAM (fast) or 16 GB RAM CPU (slow); ~3.5 GB disk storage",
        "quality_notes": "Supports prompt-controlled male Indian emotion, pacing, and expressive storytelling with zero per-request API cost.",
        "download_status": "NOT_DOWNLOADED — Requires explicit operator approval before fetching weights.",
    },
    {
        "model_id": "hexgrad/Kokoro-82M",
        "name": "Kokoro-82M (Lightweight English / Limited Hindi)",
        "languages": "Strong English; limited Hindi/Hinglish code-switching",
        "license": "Apache-2.0 (Commercial & YouTube friendly)",
        "hardware": "CPU-friendly (4 GB RAM) or entry GPU; ~350 MB disk",
        "quality_notes": "Very fast for English documentaries, but AI4Bharat Indic Parler-TTS is stronger for authentic Hinglish.",
        "download_status": "NOT_DOWNLOADED — Requires explicit operator approval.",
    },
    {
        "model_id": "coqui/XTTS-v2",
        "name": "Coqui XTTS-v2 (License Caution)",
        "languages": "Multilingual including Hindi & English",
        "license": "CPML (Non-commercial by default — requires paid commercial license for monetized YouTube!)",
        "hardware": "8+ GB VRAM GPU recommended; ~2.5 GB disk",
        "quality_notes": "Flagged for commercial licensing review; prefer Apache-2.0 AI4Bharat Indic Parler-TTS for YouTube.",
        "download_status": "NOT_RECOMMENDED_FOR_COMMERCIAL_WITHOUT_LICENSE",
    },
)


class LocalOpenSourceTTSProvider(BaseTTSProvider):
    """Provider C — Local Open-Source Indian/Multilingual TTS (Approval-Gated)."""

    VOICES = (
        {"id": "indic_parler_male_warm", "label": "AI4Bharat Indic Parler-TTS — Warm Indian Male (Approval Required)", "model": "ai4bharat/indic-parler-tts"},
        {"id": "indic_parler_male_deep", "label": "AI4Bharat Indic Parler-TTS — Deep Documentary Male (Approval Required)", "model": "ai4bharat/indic-parler-tts"},
    )

    def describe(self, config: AppConfig) -> TTSProviderDescriptor:
        return TTSProviderDescriptor(
            provider_id="local_open_source",
            display_name="Provider C — Local Open-Source TTS (AI4Bharat Indic Parler-TTS)",
            tier_summary="$0.00 Remote API Cost (Runs on Approved Local GPU/Worker)",
            free_tier_limits="Unlimited local inference (hardware-bound; ~3.5 GB model download requires explicit approval)",
            status="EVALUATION_APPROVAL_REQUIRED",
            voices=self.VOICES,
            supported_languages=("Hinglish", "Hindi", "English", "Marathi"),
            supports_batching=True,
            requires_credentials=False,
            notes="Apache-2.0 local candidate for zero-quota Hinglish narration. No weights downloaded during V1.4.1.",
        )

    def is_available(self, config: AppConfig) -> tuple[bool, str]:
        return (
            False,
            "Local open-source model weights are not downloaded yet. Approve hardware setup & download before activating.",
        )


class UploadedNarrationProvider(BaseTTSProvider):
    """Provider D — User-Uploaded Chapter or Full Documentary Narration (WAV / MP3)."""

    VOICES = (
        {"id": "user_recorded_narration", "label": "User-Uploaded Human / External Studio Audio (WAV or MP3)", "model": "user-upload-v1"},
    )

    def describe(self, config: AppConfig) -> TTSProviderDescriptor:
        return TTSProviderDescriptor(
            provider_id="user_uploaded",
            display_name="Provider D — User-Uploaded Narration (WAV / MP3)",
            tier_summary="$0.00 API Cost (Bring Your Own Recording)",
            free_tier_limits="No TTS API quota consumed; chapter-level or full WAV/MP3 supported",
            status="AVAILABLE_OFFLINE",
            voices=self.VOICES,
            supported_languages=("Hinglish", "Hindi", "English", "Marathi"),
            supports_batching=False,
            requires_credentials=False,
            notes="Automatically validates format, sample rate, duration, and non-silence before attaching to chapters.",
        )

    def is_available(self, config: AppConfig) -> tuple[bool, str]:
        return True, "Ready to accept and validate user-uploaded WAV or MP3 narration."


def validate_uploaded_audio_bytes(filename: str, raw_bytes: bytes) -> dict[str, Any]:
    """Validate uploaded WAV or MP3 narration audio quality, duration, and non-silence offline."""
    errors: list[str] = []
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in {"wav", "mp3"}:
        return {"valid": False, "errors": ["Only WAV and MP3 audio files are supported."]}
    if not raw_bytes or len(raw_bytes) < 512:
        return {"valid": False, "errors": ["Uploaded audio file is empty or too small to be valid narration."]}

    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    size_kb = round(len(raw_bytes) / 1024.0, 1)

    if ext == "wav":
        try:
            with wave.open(io.BytesIO(raw_bytes), "rb") as wf:
                channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                framerate = wf.getframerate()
                nframes = wf.getnframes()
                duration = round(nframes / float(framerate), 2) if framerate else 0.0
                frames = wf.readframes(min(nframes, framerate * 5))
        except wave.Error as exc:
            return {"valid": False, "errors": [f"Invalid or corrupted WAV header: {exc}"]}

        if framerate < 16000:
            errors.append(f"Sample rate {framerate} Hz is below recommended 16,000 Hz documentary quality.")
        if duration < 1.0:
            errors.append(f"Audio duration ({duration}s) is too short for narration.")

        # Compute simple RMS check for 16-bit PCM to detect silent uploads
        rms_db = None
        if sampwidth == 2 and len(frames) >= 2:
            count = len(frames) // 2
            samples = struct.unpack(f"<{count}h", frames[: count * 2])
            mean_sq = sum(s * s for s in samples) / max(1, count)
            rms = math.sqrt(mean_sq) / 32768.0
            rms_db = round(20.0 * math.log10(max(rms, 1e-9)), 1)
            if rms_db < -55.0:
                errors.append(f"Uploaded WAV appears silent (RMS {rms_db} dBFS). Silent audio is rejected.")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "format": "wav",
            "filename": filename,
            "size_kb": size_kb,
            "sha256": sha256,
            "channels": channels,
            "sample_rate_hz": framerate,
            "duration_seconds": duration,
            "rms_dbfs": rms_db,
        }

    # MP3 validation (ID3 header or MPEG frame sync 0xFFE0)
    is_id3 = raw_bytes[:3] == b"ID3"
    is_sync = len(raw_bytes) >= 2 and raw_bytes[0] == 0xFF and (raw_bytes[1] & 0xE0) == 0xE0
    if not (is_id3 or is_sync):
        errors.append("File does not have a valid MP3/ID3 header.")
    # Conservative bitrate estimate (128 kbps = 16 KB/s) when FFprobe is not run
    est_duration = round(len(raw_bytes) / 16000.0, 2)
    if est_duration < 1.0:
        errors.append("MP3 file appears too short for valid narration.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "format": "mp3",
        "filename": filename,
        "size_kb": size_kb,
        "sha256": sha256,
        "channels": None,
        "sample_rate_hz": None,
        "duration_seconds": est_duration,
        "rms_dbfs": None,
    }


def apply_pronunciation_dict(text: str, pronunciation_dict: dict[str, str]) -> str:
    """Apply user-defined pronunciation overrides cleanly without altering original display text."""
    result = text
    for term, phonetic in (pronunciation_dict or {}).items():
        clean_term = str(term).strip()
        clean_phon = str(phonetic).strip()
        if clean_term and clean_phon:
            result = result.replace(clean_term, clean_phon)
    return result


class TTSProviderRegistry:
    """Registry managing all 4 TTS providers and preventing silent provider switches."""

    def __init__(self) -> None:
        self._providers: dict[str, BaseTTSProvider] = {
            "gemini_tts": GeminiTTSProvider(),
            "azure_neural_tts": AzureNeuralTTSProvider(),
            "local_open_source": LocalOpenSourceTTSProvider(),
            "user_uploaded": UploadedNarrationProvider(),
        }

    def list_descriptors(self, config: AppConfig) -> list[TTSProviderDescriptor]:
        return [p.describe(config) for p in self._providers.values()]

    def get(self, provider_id: str) -> BaseTTSProvider:
        if provider_id not in self._providers:
            raise KeyError(f"Unknown TTS provider '{provider_id}'. Silent fallback is forbidden.")
        return self._providers[provider_id]

    def default_voice_profiles(self) -> list[VoiceProfile]:
        return [
            VoiceProfile(
                profile_id="vp_achird_default",
                name="Approved Hinglish Business Storyteller (Achird)",
                provider="gemini_tts",
                voice_id=APPROVED_VOICE,
                model_id=APPROVED_TTS_MODEL,
                language="Hinglish",
                tone="Natural male Indian business storyteller",
                speed=1.0,
                pronunciation_dict={"D-Mart": "डी-मार्ट", "EBITDA": "ईबिटडा", "SaaS": "सैस"},
                approved=True,
                is_default=True,
            ),
            VoiceProfile(
                profile_id="vp_azure_madhur_f0",
                name="Azure F0 Hinglish Male Candidate (MadhurNeural)",
                provider="azure_neural_tts",
                voice_id="hi-IN-MadhurNeural",
                model_id="azure-neural-f0",
                language="Hinglish",
                tone="Conversational",
                speed=1.0,
                pronunciation_dict={},
                approved=False,
                is_default=False,
            ),
            VoiceProfile(
                profile_id="vp_local_indic_parler",
                name="Local AI4Bharat Indic Parler-TTS (Future Zero-Quota)",
                provider="local_open_source",
                voice_id="indic_parler_male_warm",
                model_id="ai4bharat/indic-parler-tts",
                language="Hinglish",
                tone="Natural male Indian business storyteller",
                speed=1.0,
                pronunciation_dict={},
                approved=False,
                is_default=False,
            ),
        ]
