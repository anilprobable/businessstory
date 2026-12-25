"""V1.1 Audition rendering pipeline: scene caching, checkpointing, Remotion + FFmpeg + FFprobe."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from engine.audio import DEFAULT_VOICE, VoiceBlockedError, synthesize_or_load_narration
from engine.casting import build_cast_registry, validate_cast_continuity

FPS = 30
TARGET_WIDTH = 1920
TARGET_HEIGHT = 1080
AUDITION_MIN_SECONDS = 10.0
AUDITION_MAX_SECONDS = 15.0
INTRO_PAD_SECONDS = 1.2
OUTRO_PAD_SECONDS = 1.8

CHROME_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium-browser",
    "/usr/bin/chromium",
)


class PipelineBlockedError(RuntimeError):
    """Raised when a mandatory V1.1 gate or dependency is missing."""


def find_browser_executable() -> str | None:
    env_browser = os.environ.get("REMOTION_BROWSER_EXECUTABLE")
    if env_browser and Path(env_browser).exists():
        return env_browser
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    for name in ("chrome", "google-chrome", "chromium", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    return None


def _cmd_version(cmd: list[str]) -> str:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=10)
        text = (proc.stdout or proc.stderr).strip().splitlines()
        return text[0] if text else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "NOT FOUND"


def collect_dependency_versions(repo_root: Path) -> dict[str, str]:
    remotion_pkg = repo_root / "remotion" / "package.json"
    remotion_ver = "not configured"
    if remotion_pkg.exists():
        try:
            pkg = json.loads(remotion_pkg.read_text(encoding="utf-8"))
            remotion_ver = pkg.get("dependencies", {}).get("remotion", "unknown")
        except (OSError, json.JSONDecodeError):
            remotion_ver = "invalid package.json"

    edge_tts_ver = "NOT INSTALLED"
    try:
        import importlib.metadata

        edge_tts_ver = importlib.metadata.version("edge-tts")
    except Exception:
        pass

    npm_bin = "npm.cmd" if sys.platform == "win32" else "npm"
    return {
        "python": sys.version.split()[0],
        "node": _cmd_version(["node", "--version"]),
        "npm": _cmd_version([npm_bin, "--version"]),
        "ffmpeg": _cmd_version(["ffmpeg", "-version"]),
        "ffprobe": _cmd_version(["ffprobe", "-version"]),
        "remotion": remotion_ver,
        "edge_tts": edge_tts_ver,
        "browser_executable": find_browser_executable() or "NOT FOUND",
    }


def compute_audition_duration(audio_duration_seconds: float) -> float:
    """Compute a natural cinematic duration within the 10–15s audition acceptance gate."""
    raw = round(audio_duration_seconds + INTRO_PAD_SECONDS + OUTRO_PAD_SECONDS, 2)
    if raw < AUDITION_MIN_SECONDS:
        return 12.0
    if raw > AUDITION_MAX_SECONDS:
        # Keep breathing room tight if narration is slightly longer, while enforcing gate
        clamped = round(min(AUDITION_MAX_SECONDS, audio_duration_seconds + 0.6), 2)
        if audio_duration_seconds > AUDITION_MAX_SECONDS:
            raise PipelineBlockedError(
                f"Narration audio ({audio_duration_seconds:.2f}s) exceeds 15s V1.1 audition limit"
            )
        return clamped
    return raw


def _hash_payload(data: Any) -> str:
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


def _hash_remotion_sources(remotion_dir: Path) -> str:
    h = hashlib.sha256()
    src_dir = remotion_dir / "src"
    if src_dir.exists():
        for path in sorted(src_dir.rglob("*")):
            if path.is_file():
                rel = path.relative_to(remotion_dir).as_posix()
                h.update(rel.encode("utf-8"))
                h.update(path.read_bytes())
    return h.hexdigest()[:16]


def verify_rendered_mp4(mp4_path: Path) -> dict[str, Any]:
    """Verify rendered MP4 with FFprobe and FFmpeg volumedetect against V1.1 acceptance gates."""
    if not mp4_path.exists() or mp4_path.stat().st_size == 0:
        raise PipelineBlockedError(f"Rendered MP4 missing or empty: {mp4_path}")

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
        raise PipelineBlockedError(f"FFprobe verification failed: {proc.stderr.strip()}")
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
            failures.append(
                f"Expected {TARGET_WIDTH}x{TARGET_HEIGHT}, got {video.get('width')}x{video.get('height')}"
            )
        if video.get("codec_name") != "h264":
            failures.append(f"Expected h264 video codec, got {video.get('codec_name')}")
        if video.get("pix_fmt") != "yuv420p":
            failures.append(f"Expected yuv420p pixel format for compatibility, got {video.get('pix_fmt')}")

    if not audio:
        failures.append("Missing audio stream")

    if not (AUDITION_MIN_SECONDS <= duration <= AUDITION_MAX_SECONDS):
        failures.append(
            f"Duration {duration:.2f}s outside required {AUDITION_MIN_SECONDS:.0f}–{AUDITION_MAX_SECONDS:.0f}s window"
        )

    # Non-silent audio check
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
        failures.append(f"Audio stream appears silent or too quiet (mean_volume={mean_db} dB)")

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


def extract_preview_frames(mp4_path: Path, frames_dir: Path, duration: float) -> list[str]:
    """Extract representative PNG keyframes for visual quality inspection."""
    frames_dir.mkdir(parents=True, exist_ok=True)
    timestamps = [
        round(min(duration - 0.2, t), 2)
        for t in (0.5, 2.8, 5.2, 7.6, 10.0, max(10.8, duration - 0.6))
        if t < duration
    ]
    extracted: list[str] = []
    for idx, ts in enumerate(timestamps, start=1):
        out_png = frames_dir / f"frame_{idx:02d}_{ts:05.2f}s.png"
        cmd = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{ts:.2f}",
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


def _render_remotion_video(
    remotion_dir: Path,
    composition_id: str,
    props_path: Path,
    video_out: Path,
    browser_executable: str,
) -> None:
    npx_cmd = "npx.cmd" if sys.platform == "win32" else "npx"
    if not (remotion_dir / "node_modules").exists():
        raise PipelineBlockedError(
            f"Remotion dependencies not installed in {remotion_dir}. Run `npm install` in {remotion_dir}."
        )
    cmd = [
        npx_cmd,
        "remotion",
        "render",
        "src/index.ts",
        composition_id,
        str(video_out.resolve()),
        f"--props={props_path.resolve()}",
        "--codec",
        "h264",
        "--pixel-format",
        "yuv420p",
        "--image-format",
        "jpeg",
        "--jpeg-quality",
        "92",
        "--concurrency",
        "3",
        "--crf",
        "20",
        f"--browser-executable={browser_executable}",
        "--overwrite",
    ]
    tmp_dir = (remotion_dir.parent / "cache" / "remotion_tmp").resolve()
    tmp_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["TEMP"] = str(tmp_dir)
    env["TMP"] = str(tmp_dir)
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(remotion_dir),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    if proc.returncode != 0 or not video_out.exists():
        stderr_tail = "\n".join((proc.stderr or proc.stdout).splitlines()[-25:])
        raise PipelineBlockedError(f"Remotion render failed:\n{stderr_tail}")


def _assemble_with_ffmpeg(
    video_only_mp4: Path,
    narration_audio: Path,
    final_mp4: Path,
    total_duration: float,
    narration_offset_seconds: float,
) -> None:
    """Assemble Remotion 2D video + normalized Hinglish narration + subtle original procedural mill ambience."""
    delay_ms = int(round(narration_offset_seconds * 1000))
    fade_out_start = max(0.5, total_duration - 1.2)
    # Procedural warm wooden-mill room tone (completely original FFmpeg synthesis, zero third-party stock audio):
    # filtered soft brown noise + faint warm low timber resonance at -31 dB beneath crisp loudnorm narration.
    filter_complex = (
        f"[1:a]aresample=48000,aformat=channel_layouts=stereo,"
        f"loudnorm=I=-16:TP=-1.5:LRA=9,"
        f"adelay={delay_ms}|{delay_ms},"
        f"apad=whole_dur={total_duration:.3f}[narr];"
        f"anoisesrc=d={total_duration:.3f}:c=brown:r=48000:a=0.022,"
        f"lowpass=f=240,highpass=f=45,"
        f"afade=t=in:st=0:d=1.0,afade=t=out:st={fade_out_start:.3f}:d=1.1,"
        f"aformat=channel_layouts=stereo[amb];"
        f"[narr][amb]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95[aout]"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_only_mp4),
        "-i",
        str(narration_audio),
        "-filter_complex",
        filter_complex,
        "-map",
        "0:v:0",
        "-map",
        "[aout]",
        "-vf",
        "scale=in_range=full:out_range=limited,format=yuv420p",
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
        raise PipelineBlockedError(f"FFmpeg assembly failed: {proc.stderr.strip()}")


def run_v11_audition(
    pack: dict[str, Any],
    scene_id: str,
    out_dir: Path,
    repo_root: Path,
    voice: str = DEFAULT_VOICE,
    audio_file: Path | None = None,
    render_video: bool = True,
    force_rerender: bool = False,
) -> dict[str, Any]:
    """Run the complete V1.1 casting, voice audition, Remotion render, FFmpeg assembly & FFprobe check."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = repo_root / "cache" / "v1_1"
    cache_dir.mkdir(parents=True, exist_ok=True)
    remotion_dir = repo_root / "remotion"

    scene = next((s for s in pack.get("scenes", []) if s.get("id") == scene_id), None)
    if scene is None:
        raise PipelineBlockedError(f"Scene '{scene_id}' not found in episode pack")

    # 1. Story-driven casting & continuity validation
    cast_registry = build_cast_registry(pack)
    continuity_errors = validate_cast_continuity(pack, cast_registry)
    if continuity_errors:
        raise PipelineBlockedError("Cast continuity check failed:\n" + "\n".join(continuity_errors))

    cast_path = out_dir / "cast_registry.json"
    cast_path.write_text(json.dumps(cast_registry, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. Natural Hinglish voice audition (cached, zero paid API, no robotic fallback)
    checkpoint_path = out_dir / "checkpoint.json"
    checkpoint: dict[str, Any] = {
        "schema_version": "v1.1",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "scene_id": scene_id,
        "stages": {
            "casting": {"status": "completed", "artifact": str(cast_path)},
        },
    }

    try:
        voice_info = synthesize_or_load_narration(
            narration=scene["narration"],
            cache_dir=cache_dir,
            voice=voice,
            provided_audio_file=audio_file,
        )
    except VoiceBlockedError as exc:
        checkpoint["stages"]["voice"] = {"status": "BLOCKED", "reason": str(exc)}
        checkpoint_path.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")
        raise PipelineBlockedError(str(exc)) from exc

    checkpoint["stages"]["voice"] = {
        "status": "completed",
        "cache_hit": voice_info["cache_hit"],
        "duration_seconds": voice_info["duration_seconds"],
        "voice": voice_info["voice"],
    }

    # 3. Compute exact audio-driven cinematic timing & Remotion props
    total_duration = compute_audition_duration(voice_info["duration_seconds"])
    duration_in_frames = int(round(total_duration * FPS))
    narration_offset = min(INTRO_PAD_SECONDS, max(0.4, (total_duration - voice_info["duration_seconds"]) * 0.4))

    primary_char_id = (scene.get("character_ids") or ["mill_worker"])[0]
    primary_char = next((c for c in cast_registry["cast"] if c["id"] == primary_char_id), cast_registry["cast"][0])

    # Load word boundaries if available for natural story beat alignment (NOT lip-sync!)
    boundaries = []
    wb_path = voice_info.get("word_boundaries_path")
    if wb_path and Path(wb_path).exists():
        try:
            boundaries = json.loads(Path(wb_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            boundaries = []

    props = {
        "episodeTitle": pack["title"],
        "sceneId": scene["id"],
        "fps": FPS,
        "width": TARGET_WIDTH,
        "height": TARGET_HEIGHT,
        "durationInFrames": duration_in_frames,
        "durationSeconds": total_duration,
        "narrationOffsetSeconds": round(narration_offset, 3),
        "narrationDurationSeconds": voice_info["duration_seconds"],
        "recreationLabel": scene.get("label", "Illustrative recreation"),
        "eraTitle": "1865",
        "locationSubtitle": "Nokia Wood Pulp Mill · Finland",
        "direction": scene["direction"],
        "character": {
            "id": primary_char["id"],
            "continuityId": primary_char["continuity_id"],
            "role": primary_char["role"],
            "period": primary_char["period"],
            "palette": primary_char["wardrobe"]["palette"],
        },
        "wordBoundaries": boundaries,
    }
    props_path = out_dir / "audition_props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4. Write source, asset & rights manifest
    deps = collect_dependency_versions(repo_root)
    assets_manifest = {
        "schema_version": "v1.1",
        "episode_title": pack["title"],
        "scene_id": scene_id,
        "paid_api_calls": 0,
        "third_party_visual_media": [],
        "original_assets": [
            {
                "id": "mill_worker_rig_2d",
                "type": "original_layered_2d_character_rig",
                "source": "remotion/src/engine/CharacterRig.tsx",
                "rights": "original_created_in_repo",
                "continuity_id": primary_char["continuity_id"],
                "portrayal": primary_char["portrayal"],
                "label": scene.get("label", "Illustrative recreation"),
            },
            {
                "id": "mill_1865_environment",
                "type": "original_multiplane_2d_environment",
                "source": "remotion/src/environments/Mill1865Environment.tsx",
                "rights": "original_created_in_repo",
                "label": scene.get("label", "Illustrative recreation"),
            },
            {
                "id": "procedural_mill_ambience",
                "type": "original_procedural_audio_bed",
                "source": "FFmpeg anoisesrc brown-noise filtered ambience",
                "rights": "original_procedurally_generated",
            },
            {
                "id": "hinglish_narration_audition",
                "type": "neural_tts_audition",
                "source": voice_info["source"],
                "voice": voice_info["voice"],
                "rights": "audition_only_requires_operator_voice_approval",
            },
        ],
        "historical_sources": [
            s
            for s in pack.get("sources", [])
            if any(
                s["id"] in c.get("source_ids", [])
                for c in pack.get("claims", [])
                if c["id"] in scene.get("claim_ids", [])
            )
        ],
        "dependencies": deps,
        "assumptions": [
            "1865 Finnish wood pulp mill setting is an illustrative historical recreation, not archival footage.",
            "The mill worker is a fictional composite character with no real historical identity attributed.",
            "Off-screen Hinglish narration uses free Microsoft Edge Neural TTS for audition review; separate operator voice approval is required before V1.2.",
            "Remotion uses locally installed Chrome/Edge executable to avoid downloading a headless browser binary.",
        ],
    }
    manifest_path = out_dir / "assets_manifest.json"
    manifest_path.write_text(json.dumps(assets_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # 5. Remotion render (cached by source + props hash) + FFmpeg assembly + FFprobe verification
    verification: dict[str, Any] | None = None
    preview_frames: list[str] = []
    final_mp4 = out_dir / f"nokia_{scene_id}_audition.mp4"

    if render_video:
        browser = find_browser_executable()
        if not browser:
            checkpoint["stages"]["render"] = {
                "status": "BLOCKED",
                "reason": "No local Chrome/Edge executable found for Remotion",
            }
            checkpoint_path.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")
            raise PipelineBlockedError(
                "No local Chrome/Edge executable found. Install Chrome/Edge or set REMOTION_BROWSER_EXECUTABLE."
            )

        render_cache_key = _hash_payload(
            {
                "props": props,
                "remotion_src_hash": _hash_remotion_sources(remotion_dir),
            }
        )
        video_cache_dir = cache_dir / "video"
        video_cache_dir.mkdir(parents=True, exist_ok=True)
        cached_video_only = video_cache_dir / f"{scene_id}_{render_cache_key}.mp4"

        video_cache_hit = (
            not force_rerender and cached_video_only.exists() and cached_video_only.stat().st_size > 0
        )
        if not video_cache_hit:
            _render_remotion_video(
                remotion_dir=remotion_dir,
                composition_id="NokiaOriginAudition",
                props_path=props_path,
                video_out=cached_video_only,
                browser_executable=browser,
            )

        checkpoint["stages"]["remotion_render"] = {
            "status": "completed",
            "cache_key": render_cache_key,
            "cache_hit": video_cache_hit,
            "video_only_mp4": str(cached_video_only),
        }

        _assemble_with_ffmpeg(
            video_only_mp4=cached_video_only,
            narration_audio=Path(voice_info["path"]),
            final_mp4=final_mp4,
            total_duration=total_duration,
            narration_offset_seconds=narration_offset,
        )
        checkpoint["stages"]["ffmpeg_assembly"] = {
            "status": "completed",
            "output_mp4": str(final_mp4),
        }

        verification = verify_rendered_mp4(final_mp4)
        (out_dir / "verification.json").write_text(
            json.dumps(verification, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        if not verification["passed"]:
            checkpoint["stages"]["ffprobe_verification"] = {
                "status": "BLOCKED",
                "failures": verification["failures"],
            }
            checkpoint_path.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")
            raise PipelineBlockedError(
                "Rendered MP4 failed FFprobe verification:\n" + "\n".join(verification["failures"])
            )

        preview_frames = extract_preview_frames(
            final_mp4,
            out_dir / "preview_frames",
            verification["duration_seconds"],
        )
        checkpoint["stages"]["ffprobe_verification"] = {
            "status": "passed",
            "preview_frames": preview_frames,
        }

    status = "READY_FOR_APPROVAL" if (render_video and verification and verification["passed"]) else "CAST_AND_VOICE_PREPARED"
    checkpoint["status"] = status
    checkpoint_path.write_text(json.dumps(checkpoint, ensure_ascii=False, indent=2), encoding="utf-8")

    # 6. Write human-readable review package
    review_lines = [
        f"# V1.1 Cinematic 2D Audition Review — {pack['title']} ({scene_id})",
        "",
        f"- **Status:** `{status}` (Operator visual + separate voice approval required before V1.2)",
        f"- **Scene:** `{scene_id}` — {scene['visual_description']}",
        f"- **Label:** `{scene.get('label', 'Illustrative recreation')}`",
        f"- **Narration (Hinglish):** {scene['narration']}",
        f"- **Speech text (Neural TTS):** {voice_info['speech_text']}",
        f"- **Voice:** `{voice_info['voice']}` ({voice_info.get('voice_label', voice_info['source'])}) — `{voice_info['approval_status']}`",
        f"- **Measured audio duration:** `{voice_info['duration_seconds']}s` (mean `{voice_info.get('mean_volume_db')} dB`)",
        f"- **Total audition duration:** `{total_duration}s` ({duration_in_frames} frames @ {FPS} fps)",
        "",
        "## Cast & Continuity",
        f"- **Primary character:** `{primary_char['id']}` (`{primary_char['continuity_id']}`)",
        f"- **Role / Era:** {primary_char['role']} ({primary_char['period']}, age {primary_char['age_range']})",
        f"- **Portrayal:** `{primary_char['portrayal']}` (no permanent presenter; no lip-sync for off-screen narration)",
        f"- **Independent 2D rig layers:** {len(primary_char['rig_layers'])} layers",
        f"- **Expression sheet:** {', '.join(primary_char['expression_sheet'].keys())}",
        "",
        "## Cinematic Direction",
    ]
    for k, v in scene["direction"].items():
        review_lines.append(f"- **{k.replace('_', ' ').title()}:** {v}")

    if verification:
        review_lines.extend(
            [
                "",
                "## FFprobe Verification",
                f"- **Output MP4:** `{final_mp4}`",
                f"- **Passed:** `{verification['passed']}`",
                f"- **Resolution:** `{verification['video']['width']}x{verification['video']['height']}` (`{verification['video']['codec']}` / `{verification['video']['pix_fmt']}`)",
                f"- **Duration:** `{verification['duration_seconds']}s`",
                f"- **File size:** `{verification['size_bytes']}` bytes",
                f"- **Audio:** `{verification['audio']['codec']}` @ `{verification['audio']['sample_rate']} Hz`, mean `{verification['audio']['mean_volume_db']} dB`",
            ]
        )

    review_lines.extend(
        [
            "",
            "## Dependencies & Versions",
            *[f"- **{k}:** `{v}`" for k, v in deps.items()],
            "",
            "## Rights & Sources",
            "- Paid API calls: `0`",
            "- Unlicensed third-party visuals: `0` (all 2D character/environment art and mill room-tone ambience are original)",
            *[f"- Source `{s['id']}`: [{s['title']}]({s['url']}) ({s['publisher']})" for s in assets_manifest["historical_sources"]],
        ]
    )
    review_path = out_dir / "audition_review.md"
    review_path.write_text("\n".join(review_lines) + "\n", encoding="utf-8")

    return {
        "status": status,
        "output_mp4": str(final_mp4) if render_video else None,
        "cast_registry_path": str(cast_path),
        "assets_manifest_path": str(manifest_path),
        "review_path": str(review_path),
        "voice": voice_info,
        "verification": verification,
        "preview_frames": preview_frames,
    }
