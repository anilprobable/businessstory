"""BusinessStory V1.2 CLI — research, screenplay, Gemini TTS auditions, casting, and 2D cinema pipeline."""
import argparse
import json
import shutil
from pathlib import Path
from urllib.parse import urlsplit

from engine.audio import DEFAULT_VOICE
from engine.casting import build_cast_registry, validate_cast_continuity
from engine.documentary import (
    DEFAULT_APPROVED_MODEL,
    DEFAULT_APPROVED_VOICE,
    produce_full_documentary,
)
from engine.quota import ALLOWED_PRODUCTION_MODES, ProductionConfig
from engine.pipeline import (
    PipelineBlockedError,
    collect_dependency_versions,
    run_v11_audition,
)
from engine.preview import (
    APPROVED_PREVIEW_MODEL,
    APPROVED_PREVIEW_VOICE,
    run_v11_cinematic_preview,
)
from engine.research import ResearchBlockedError, export_research_report
from engine.screenplay import ScreenplayBlockedError, export_documentary_deliverables
from engine.tts import (
    DEFAULT_AUDITION_VOICES,
    GEMINI_TTS_DEFAULT_MODEL,
    resolve_gemini_api_key,
    run_v12_voice_auditions,
)

VISUALS = {"character", "illustration", "timeline", "evidence", "chart"}
DIRECTION_FIELDS = ("camera", "lighting", "environment_motion", "character_action", "emotional_beat")
RIGHTS = {"original_planned", "licensed", "public_domain", "permission_granted"}

def validate(pack):
    errors = []
    if not isinstance(pack, dict):
        return ["Expected a JSON object"]
    sources = pack.get("sources", [])
    claims = pack.get("claims", [])
    scenes = pack.get("scenes", [])
    characters = pack.get("characters", [])
    if pack.get("visual_style") != "cinematic_2d":
        errors.append("Visual style must be cinematic_2d")
    if pack.get("character_policy") != "episode_specific":
        errors.append("Character policy must be episode_specific")
    if not all(isinstance(x, list) and all(isinstance(i, dict) for i in x)
               for x in (sources, claims, scenes, characters)):
        return ["sources, claims, scenes and characters must be lists of objects"]
    def ids(items, kind):
        result = set()
        for item in items:
            key = item.get("id")
            if not isinstance(key, str) or not key.strip() or key in result:
                errors.append(f"Missing or duplicate {kind} id: {key}")
            else:
                result.add(key)
        return result
    source_ids = ids(sources, "source")
    claim_ids = ids(claims, "claim")
    ids(scenes, "scene")
    character_ids = ids(characters, "character")
    for c in characters:
        if not all(isinstance(c.get(k), str) and c[k].strip() for k in ("role", "era", "design_brief")):
            errors.append(f"Missing character design metadata: {c.get('id')}")
        if c.get("portrayal") != "fictional_composite":
            errors.append(f"V1.0 permits fictional composite cast only: {c.get('id')}")
    for s in sources:
        url = s.get("url", "")
        try:
            parsed = urlsplit(url)
            valid_url = parsed.scheme == "https" and bool(parsed.hostname)
        except (TypeError, ValueError):
            valid_url = False
        if not valid_url or not s.get("title") or not s.get("publisher"):
            errors.append(f"Missing source metadata: {s.get('id')}")
    def refs(item, key, allowed, required=True):
        values = item.get(key, [])
        if not isinstance(values, list) or (required and not values) or any(
            not isinstance(v, str) or v not in allowed for v in values
        ):
            errors.append(f"Invalid {key}: {item.get('id')}")
    for c in claims:
        refs(c, "source_ids", source_ids)
        if not c.get("statement") or not c.get("evidence_note"):
            errors.append(f"Missing claim statement/evidence note: {c.get('id')}")
    duration = 0
    for scene in scenes:
        seconds = scene.get("seconds")
        if isinstance(seconds, bool) or not isinstance(seconds, int) or seconds <= 0:
            errors.append(f"Invalid scene duration: {scene.get('id')}")
        else:
            duration += seconds
        if not scene.get("narration") or not scene.get("visual_description"):
            errors.append(f"Missing narration or visual direction: {scene.get('id')}")
        direction = scene.get("direction")
        if not isinstance(direction, dict) or not all(isinstance(direction.get(k), str) and direction[k].strip() for k in DIRECTION_FIELDS):
            errors.append(f"Missing cinematic direction: {scene.get('id')}")
        refs(scene, "claim_ids", claim_ids, required=scene.get("kind") != "commentary")
        if scene.get("kind") not in {"factual", "commentary"}:
            errors.append(f"Invalid scene kind: {scene.get('id')}")
        if scene.get("visual_type") not in VISUALS:
            errors.append(f"Unknown visual type: {scene.get('id')}")
        if scene.get("rights_status") not in RIGHTS:
            errors.append(f"Unresolved visual rights: {scene.get('id')}")
        if scene.get("rights_status") != "original_planned" and not scene.get("rights_reference"):
            errors.append(f"Missing rights reference: {scene.get('id')}")
        refs(scene, "character_ids", character_ids, required=scene.get("visual_type") == "character")
        if scene.get("narration_mode") != "offscreen":
            errors.append(f"V1.0 supports offscreen narration only: {scene.get('id')}")
        if (scene.get("visual_type") in {"character", "illustration"} or scene.get("character_ids")) and scene.get("label") != "Illustrative recreation":
            errors.append(f"Missing recreation label: {scene.get('id')}")
    mode = pack.get("mode")
    limits = {"pilot": (60, 90), "episode": (600, 900)}
    if mode not in limits or not limits[mode][0] <= duration <= limits[mode][1]:
        errors.append(f"Duration outside supported range for {mode}: {duration}s")
    if not sources or not claims or not scenes or not pack.get("title"):
        errors.append("Title, sources, claims and scenes are required")
    return errors

def prepare(pack, out):
    errors = validate(pack)
    if errors:
        raise ValueError("\n".join(errors))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cursor, timeline = 0, []
    lines = [f"# {pack['title']}", "", "Status: PREPRODUCTION_ONLY — human editorial review required.", 
             "Visual style: cinematic 2D. Timing is planned; no assets, voice or video have been rendered.", "", "## Scene plan"]
    for s in pack["scenes"]:
        end = cursor + s["seconds"]
        timeline.append(dict(s, start_seconds=cursor, end_seconds=end))
        lines.extend(["", f"### {cursor:02d}–{end:02d}s | {s['id']}",
                      s["narration"], f"Visual: {s['visual_description']}",
                      f"Claims: {', '.join(s['claim_ids']) or 'Commentary only'}",
                      f"Cast: {', '.join(s['character_ids']) or 'None'}"])
        lines.extend(f"{k.replace('_', ' ').title()}: {s['direction'][k]}" for k in DIRECTION_FIELDS)
        cursor = end
    lines.extend(["", "## Episode-specific cast"])
    for c in pack["characters"]:
        lines.append(f"- {c['id']}: {c['role']} ({c['era']}) — {c['design_brief']}")
    lines.extend(["", "## Claim ledger"])
    for c in pack["claims"]:
        lines.append(f"- {c['id']}: {c['statement']} — {c['evidence_note']} ({', '.join(c['source_ids'])})")
    lines.extend(["", "## Sources"])
    for s in pack["sources"]:
        lines.append(f"- {s['id']}: [{s['title']}]({s['url']}) — {s['publisher']}")
    (out / "review.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "timeline.json").write_text(json.dumps({"status":"PREPRODUCTION_ONLY", "duration_seconds":cursor,
        "title":pack["title"],"visual_style":pack["visual_style"],"character_policy":pack["character_policy"],"characters":pack["characters"],"scenes":timeline,"claims":pack["claims"],"sources":pack["sources"]},
        ensure_ascii=False, indent=2), encoding="utf-8")
    cast_registry = build_cast_registry(pack)
    (out / "cast_registry.json").write_text(json.dumps(cast_registry, ensure_ascii=False, indent=2), encoding="utf-8")
    return cursor

def main():
    p = argparse.ArgumentParser(description="BusinessStory AI Studio — V1.1 Cinematic 2D Storytelling Engine")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="Check local dependencies and recorded versions")

    build = sub.add_parser("prepare", help="Validate episode pack and export preproduction review + cast registry")
    build.add_argument("pack", type=Path)
    build.add_argument("--out", type=Path, required=True)

    cast_cmd = sub.add_parser("cast", help="Run story-driven Casting Agent and continuity checks")
    cast_cmd.add_argument("pack", type=Path)
    cast_cmd.add_argument("--out", type=Path, required=True)

    aud = sub.add_parser("audition", help="Run V1.1 10–15s cinematic 2D audition render, voice, FFmpeg mux & FFprobe check")
    aud.add_argument("pack", type=Path)
    aud.add_argument("--scene", default="origin", help="Scene id to audition (default: origin)")
    aud.add_argument("--out", type=Path, required=True)
    aud.add_argument("--voice", default=DEFAULT_VOICE, help=f"Neural Hinglish voice (default: {DEFAULT_VOICE})")
    aud.add_argument("--audio-file", type=Path, default=None, help="Optional operator-supplied narration audio file")
    aud.add_argument("--no-render", action="store_true", help="Prepare cast, voice, and props without running Remotion")
    aud.add_argument("--force-rerender", action="store_true", help="Bypass cached Remotion video render")

    prev = sub.add_parser("preview", help="Quality Gate 4: Render 30–60s multi-shot Nokia cinematic 2D preview with approved Gemini voice")
    prev.add_argument("pack", type=Path)
    prev.add_argument("--out", type=Path, required=True)
    prev.add_argument("--voice", default=APPROVED_PREVIEW_VOICE, help=f"Approved Gemini TTS voice (default: {APPROVED_PREVIEW_VOICE})")
    prev.add_argument("--model", default=APPROVED_PREVIEW_MODEL, help=f"Gemini TTS model (default: {APPROVED_PREVIEW_MODEL})")
    prev.add_argument("--no-render", action="store_true", help="Synthesize per-shot narration and props only")
    prev.add_argument("--force-rerender", action="store_true", help="Bypass cached per-shot Remotion renders")
    prev.add_argument("--bypass-voice-cache", action="store_true", help="Regenerate fresh Gemini TTS audio for every shot")

    va = sub.add_parser("voice-audition", help="Quality Gate 3: Diagnose prior narration and run fresh Gemini TTS voice auditions")
    va.add_argument("--out", type=Path, required=True)
    va.add_argument("--voices", nargs="+", default=list(DEFAULT_AUDITION_VOICES), help="Gemini male voices (default: Achird Charon Orus)")
    va.add_argument("--model", default=GEMINI_TTS_DEFAULT_MODEL, help=f"Gemini TTS model (default: {GEMINI_TTS_DEFAULT_MODEL})")

    res = sub.add_parser("research", help="Quality Gate 1: Validate 17-dimension business research pack and export evidence report")
    res.add_argument("pack", type=Path)
    res.add_argument("--out", type=Path, required=True)

    sp = sub.add_parser("screenplay", help="Quality Gate 2: Validate 10–15 min documentary screenplay and export SRT/YouTube deliverables")
    sp.add_argument("pack", type=Path)
    sp.add_argument("--out", type=Path, required=True)

    prod = sub.add_parser("produce", help="V1.3.2 Quota-Aware 5-Stage Full Documentary Production, Recovery & QC_ONLY")
    prod.add_argument("pack", type=Path, help="Reusable documentary episode spec JSON (any company)")
    prod.add_argument("--out", type=Path, required=True)
    prod.add_argument("--mode", default=None, choices=list(ALLOWED_PRODUCTION_MODES), help="Production mode: FULL, RESUME, AUDIO_ONLY, RENDER_ONLY, QC_ONLY")
    prod.add_argument("--max-tts-requests", type=int, default=None, help="Max new Gemini TTS API requests in this run (default: 5)")
    prod.add_argument("--recovery-dir", type=Path, default=None, help="Path to downloaded recovery artifacts from a previous run")
    prod.add_argument("--existing-mp4", type=Path, default=None, help="Existing final documentary MP4 path for QC_ONLY validation")
    prod.add_argument("--preferred-min-duration", type=float, default=None, help="Preferred minimum duration in seconds (default: 600)")
    prod.add_argument("--preferred-max-duration", type=float, default=None, help="Preferred maximum duration in seconds (default: 900)")
    prod.add_argument("--acceptable-min-duration", type=float, default=None, help="Acceptable minimum duration tolerance in seconds (default: 540)")
    prod.add_argument("--acceptable-max-duration", type=float, default=None, help="Acceptable maximum duration tolerance in seconds (default: 960)")
    prod.add_argument("--voice", default=DEFAULT_APPROVED_VOICE, help=f"Approved Gemini TTS voice (default: {DEFAULT_APPROVED_VOICE})")
    prod.add_argument("--model", default=DEFAULT_APPROVED_MODEL, help=f"Gemini TTS model (default: {DEFAULT_APPROVED_MODEL})")
    prod.add_argument("--chapters", nargs="*", default=None, help="Optional subset of chapter IDs")
    prod.add_argument("--no-render", action="store_true", help="Alias for --mode AUDIO_ONLY")
    prod.add_argument("--force-rerender", action="store_true", help="Force regenerate chapter MP4 videos")
    prod.add_argument("--bypass-voice-cache", action="store_true", help="Force regenerate chapter WAV audio")

    a = p.parse_args()
    repo_root = Path(__file__).resolve().parent

    if a.command == "doctor":
        for name in ("python", "node", "npm", "blender", "ffmpeg", "ffprobe", "git"):
            print(f"{name}: {shutil.which(name) or 'NOT ON PATH'}")
        deps = collect_dependency_versions(repo_root)
        api_key, key_src = resolve_gemini_api_key(repo_root)
        print(f"browser_executable: {deps['browser_executable']}")
        print(f"edge_tts: {deps['edge_tts']}")
        print(f"remotion: {deps['remotion']}")
        print(f"gemini_api_key: {'CONFIGURED (' + key_src + ')' if api_key else 'NOT CONFIGURED (set GEMINI_API_KEY in .env)'}")
        return 0

    if a.command == "prepare":
        try:
            pack = json.loads(a.pack.read_text(encoding="utf-8"))
            seconds = prepare(pack, a.out)
        except (ValueError, OSError, TypeError, KeyError) as exc:
            print(f"BLOCKED: {exc}")
            return 1
        print(f"PREPRODUCTION_ONLY: {seconds}s planned; review at {a.out}")
        return 0

    if a.command == "cast":
        try:
            pack = json.loads(a.pack.read_text(encoding="utf-8"))
            errors = validate(pack)
            if errors:
                raise ValueError("\n".join(errors))
            registry = build_cast_registry(pack)
            cont_errors = validate_cast_continuity(pack, registry)
            if cont_errors:
                raise ValueError("\n".join(cont_errors))
            a.out.mkdir(parents=True, exist_ok=True)
            out_file = a.out / "cast_registry.json"
            out_file.write_text(json.dumps(registry, ensure_ascii=False, indent=2), encoding="utf-8")
        except (ValueError, OSError, TypeError, KeyError) as exc:
            print(f"BLOCKED: {exc}")
            return 1
        print(f"CAST_READY: {len(registry['cast'])} episode-specific characters verified; saved to {out_file}")
        return 0

    if a.command == "audition":
        try:
            pack = json.loads(a.pack.read_text(encoding="utf-8"))
            errors = validate(pack)
            if errors:
                raise PipelineBlockedError("\n".join(errors))
            result = run_v11_audition(
                pack=pack,
                scene_id=a.scene,
                out_dir=a.out,
                repo_root=repo_root,
                voice=a.voice,
                audio_file=a.audio_file,
                render_video=not a.no_render,
                force_rerender=a.force_rerender,
            )
        except (PipelineBlockedError, ValueError, OSError, TypeError, KeyError) as exc:
            print(f"BLOCKED: {exc}")
            return 1
        print(f"{result['status']}: {result['output_mp4'] or result['review_path']}")
        print(f"Review package: {result['review_path']}")
        return 0

    if a.command == "preview":
        try:
            pack = json.loads(a.pack.read_text(encoding="utf-8"))
            errors = validate(pack)
            if errors:
                raise PipelineBlockedError("\n".join(errors))
            result = run_v11_cinematic_preview(
                pack=pack,
                out_dir=a.out,
                repo_root=repo_root,
                voice=a.voice,
                model=a.model,
                render_video=not a.no_render,
                force_rerender=a.force_rerender,
                bypass_voice_cache=a.bypass_voice_cache,
            )
        except (PipelineBlockedError, ValueError, OSError, TypeError, KeyError) as exc:
            print(f"BLOCKED: {exc}")
            return 1
        print(f"{result['status']}: {result['output_mp4'] or result['review_path']}")
        print(f"Review package: {result['review_path']}")
        return 0

    if a.command == "voice-audition":
        result = run_v12_voice_auditions(
            out_dir=a.out,
            repo_root=repo_root,
            voices=tuple(a.voices),
            model=a.model,
            bypass_cache=True,
        )
        print(f"{result['status']}: {result['review_path']}")
        if result["errors"]:
            for err in result["errors"]:
                print(f"BLOCKED [{err['voice_id']}]: {err['error']}")
            return 1
        return 0

    if a.command == "research":
        try:
            pack = json.loads(a.pack.read_text(encoding="utf-8"))
            report = export_research_report(pack, a.out)
        except (ResearchBlockedError, ValueError, OSError, KeyError) as exc:
            print(f"BLOCKED: {exc}")
            return 1
        print(f"READY_FOR_RESEARCH_REVIEW: {report}")
        return 0

    if a.command == "screenplay":
        try:
            pack = json.loads(a.pack.read_text(encoding="utf-8"))
            artifacts = export_documentary_deliverables(pack, a.out)
        except (ScreenplayBlockedError, ValueError, OSError, KeyError) as exc:
            print(f"BLOCKED: {exc}")
            return 1
        print(f"READY_FOR_SCREENPLAY_REVIEW ({artifacts['planned_seconds']}s): {artifacts['screenplay_md']}")
        print(f"Subtitles SRT: {artifacts['subtitles_srt']}")
        print(f"YouTube Package: {artifacts['youtube_package_md']}")
        return 0

    if a.command == "produce":
        try:
            pack = json.loads(a.pack.read_text(encoding="utf-8"))
            cfg = ProductionConfig.from_env(
                mode=("AUDIO_ONLY" if a.no_render else a.mode),
                max_new_tts_requests_per_run=a.max_tts_requests,
                force_regenerate_audio=True if a.bypass_voice_cache else None,
                force_regenerate_video=True if a.force_rerender else None,
                preferred_min_duration_seconds=a.preferred_min_duration,
                preferred_max_duration_seconds=a.preferred_max_duration,
                acceptable_min_duration_seconds=a.acceptable_min_duration,
                acceptable_max_duration_seconds=a.acceptable_max_duration,
            )
            result = produce_full_documentary(
                pack=pack,
                out_dir=a.out,
                repo_root=repo_root,
                voice=a.voice,
                model=a.model,
                render_video=(cfg.mode not in {"AUDIO_ONLY", "QC_ONLY"}),
                only_chapters=a.chapters,
                config=cfg,
                recovery_dir=a.recovery_dir,
                existing_mp4=a.existing_mp4,
            )
        except (PipelineBlockedError, ValueError, OSError, TypeError, KeyError) as exc:
            print(f"BLOCKED: {exc}")
            return 1
        print(f"{result['status']}: {result['output_mp4'] or result['execution_report']}")
        for warn in result.get("warnings") or []:
            print(f"WARNING: {warn}")
        print(f"Execution Report: {result['execution_report']}")
        print(f"QC Report: {result['qc_report']}")
        print(f"Recovery State: {result['recovery_dir']}")
        print(f"Deliverables ZIP: {result['zip_package']}")
        return 0

    return 1

if __name__ == "__main__":
    raise SystemExit(main())
