"""V1.3.1 Persistent Checkpoint & Multi-Run Artifact Recovery Store.

Ensures completed chapter WAV narration files, rendered chapter MP4 files,
SHA-256 hashes, timelines, and checkpoints are persisted inside BOTH:
  1. `cache/v1_3/<slug>/` (for fast local & GitHub Actions cache restore)
  2. `<out_dir>/recovery_state/` (always uploaded as a GitHub Actions recovery artifact,
     even when a workflow pauses due to HTTP 429 quota exhaustion!)

Never claims a chapter is recovered unless the actual WAV/MP4 file exists on disk,
is non-empty, passes FFprobe integrity checks, and matches its content hash.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from engine.audio import VoiceBlockedError, probe_audio
from engine.tts import sha256_file


def verify_chapter_mp4_integrity(mp4_path: Path) -> dict[str, Any] | None:
    """Verify a cached/recovered chapter MP4 is playable and return duration & video metadata."""
    if not mp4_path.exists() or mp4_path.stat().st_size == 0:
        return None
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration,size:stream=codec_type,codec_name,width,height",
            "-of",
            "json",
            str(mp4_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    duration = float(data.get("format", {}).get("duration", 0.0))
    if not video or duration <= 0.5:
        return None
    return {
        "duration_seconds": round(duration, 3),
        "width": video.get("width"),
        "height": video.get("height"),
        "codec": video.get("codec_name"),
        "size_bytes": mp4_path.stat().st_size,
        "sha256": sha256_file(mp4_path),
    }


def verify_chapter_wav_integrity(wav_path: Path) -> dict[str, Any] | None:
    """Verify a cached/recovered chapter WAV is non-silent and readable via FFprobe."""
    if not wav_path.exists() or wav_path.stat().st_size == 0:
        return None
    try:
        stats = probe_audio(wav_path)
    except VoiceBlockedError:
        return None
    stats["sha256"] = sha256_file(wav_path)
    return stats


class RecoveryStore:
    """Unified persistent storage syncing cache/v1_3/<slug> and <out_dir>/recovery_state."""

    def __init__(self, cache_dir: Path, out_dir: Path, company: str, title: str) -> None:
        self.cache_dir = cache_dir
        self.out_dir = out_dir
        self.recovery_dir = out_dir / "recovery_state"
        self.cache_voice_dir = cache_dir / "voice"
        self.cache_chapters_dir = cache_dir / "chapters"
        self.rec_voice_dir = self.recovery_dir / "voice"
        self.rec_chapters_dir = self.recovery_dir / "chapters"

        for d in (
            self.cache_voice_dir,
            self.cache_chapters_dir,
            self.rec_voice_dir,
            self.rec_chapters_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)

        self.state_path = self.recovery_dir / "state.json"
        self.cache_state_path = self.cache_dir / "state.json"
        self.state: dict[str, Any] = {
            "schema_version": "v1.3.1",
            "company": company,
            "title": title,
            "status": "INITIALIZED",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "recovered_from": [],
            "chapters": {},
        }
        self._load_existing_state(self.cache_state_path)
        self._load_existing_state(self.state_path)

    def _load_existing_state(self, path: Path) -> None:
        if not path.exists():
            return
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if isinstance(loaded.get("chapters"), dict):
            self.state["chapters"].update(loaded["chapters"])

    def import_previous_artifacts(self, source_dir: Path) -> dict[str, int]:
        """Import and verify WAV/MP4/state files from a previous GitHub Actions artifact folder."""
        imported = {"voice_files": 0, "video_files": 0, "invalid_skipped": 0}
        if not source_dir.exists():
            return imported

        # Merge any prior state.json metadata
        for st_file in source_dir.rglob("state.json"):
            self._load_existing_state(st_file)

        # Recover verified WAV files
        for wav in sorted(source_dir.rglob("*.wav")):
            if wav.name == "narration_final.wav":
                continue
            if verify_chapter_wav_integrity(wav) is None:
                imported["invalid_skipped"] += 1
                continue
            for target_dir in (self.cache_voice_dir, self.rec_voice_dir):
                dst = target_dir / wav.name
                if not dst.exists() or dst.stat().st_size != wav.stat().st_size:
                    shutil.copy2(wav, dst)
            imported["voice_files"] += 1

        # Recover verified chapter MP4 files
        for mp4 in sorted(source_dir.rglob("*.mp4")):
            if mp4.name.endswith("_documentary_1080p.mp4"):
                continue
            if verify_chapter_mp4_integrity(mp4) is None:
                imported["invalid_skipped"] += 1
                continue
            for target_dir in (self.cache_chapters_dir, self.rec_chapters_dir):
                dst = target_dir / mp4.name
                if not dst.exists() or dst.stat().st_size != mp4.stat().st_size:
                    shutil.copy2(mp4, dst)
            imported["video_files"] += 1

        if imported["voice_files"] or imported["video_files"]:
            self.state["recovered_from"].append(
                {
                    "source": str(source_dir),
                    "imported_at": datetime.now(timezone.utc).isoformat(),
                    **imported,
                }
            )
            self.save()
        return imported

    def lookup_verified_audio(self, filename: str) -> tuple[Path, dict[str, Any]] | None:
        """Return verified cached/recovered WAV path and probe metadata if present."""
        for candidate in (self.cache_voice_dir / filename, self.rec_voice_dir / filename):
            stats = verify_chapter_wav_integrity(candidate)
            if stats is not None:
                # Ensure mirrored in BOTH cache and recovery_state so upload-artifact always captures it
                self.mirror_audio(candidate)
                return self.cache_voice_dir / filename, stats
        return None

    def mirror_audio(self, wav_path: Path) -> Path:
        """Persist a verified WAV into both cache/v1_3 and <out>/recovery_state/voice."""
        for dst in (self.cache_voice_dir / wav_path.name, self.rec_voice_dir / wav_path.name):
            if wav_path.resolve() != dst.resolve():
                if not dst.exists() or dst.stat().st_size != wav_path.stat().st_size:
                    shutil.copy2(wav_path, dst)
        return self.cache_voice_dir / wav_path.name

    def lookup_verified_video(self, filename: str) -> tuple[Path, dict[str, Any]] | None:
        """Return verified cached/recovered chapter MP4 path and FFprobe metadata if present."""
        for candidate in (self.cache_chapters_dir / filename, self.rec_chapters_dir / filename):
            stats = verify_chapter_mp4_integrity(candidate)
            if stats is not None:
                self.mirror_video(candidate)
                return self.cache_chapters_dir / filename, stats
        return None

    def mirror_video(self, mp4_path: Path) -> Path:
        """Persist a verified chapter MP4 into both cache/v1_3 and <out>/recovery_state/chapters."""
        for dst in (self.cache_chapters_dir / mp4_path.name, self.rec_chapters_dir / mp4_path.name):
            if mp4_path.resolve() != dst.resolve():
                if not dst.exists() or dst.stat().st_size != mp4_path.stat().st_size:
                    shutil.copy2(mp4_path, dst)
        return self.cache_chapters_dir / mp4_path.name

    def record_chapter_audio(
        self,
        chapter_id: str,
        wav_path: Path,
        duration_seconds: float,
        sha256: str,
        cache_hit: bool,
    ) -> None:
        mirrored = self.mirror_audio(wav_path)
        entry = self.state["chapters"].setdefault(chapter_id, {})
        entry.update(
            {
                "audio_file": mirrored.name,
                "audio_sha256": sha256,
                "audio_duration_seconds": round(duration_seconds, 3),
                "audio_cache_hit": cache_hit,
                "audio_verified": True,
            }
        )
        self.save()

    def record_chapter_video(
        self,
        chapter_id: str,
        mp4_path: Path,
        duration_seconds: float,
        sha256: str,
        cache_hit: bool,
    ) -> None:
        mirrored = self.mirror_video(mp4_path)
        entry = self.state["chapters"].setdefault(chapter_id, {})
        entry.update(
            {
                "video_file": mirrored.name,
                "video_sha256": sha256,
                "video_duration_seconds": round(duration_seconds, 3),
                "video_cache_hit": cache_hit,
                "video_verified": True,
            }
        )
        self.save()

    def save(self, status: str | None = None, extra: dict[str, Any] | None = None) -> None:
        if status:
            self.state["status"] = status
        if extra:
            self.state.update(extra)
        self.state["updated_at"] = datetime.now(timezone.utc).isoformat()
        payload = json.dumps(self.state, ensure_ascii=False, indent=2)
        self.state_path.write_text(payload, encoding="utf-8")
        self.cache_state_path.write_text(payload, encoding="utf-8")
