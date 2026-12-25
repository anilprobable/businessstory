"""V1.0 offline preproduction validator and review exporter."""
import argparse
import json
import shutil
from pathlib import Path
from urllib.parse import urlsplit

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
    return cursor

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    build = sub.add_parser("prepare")
    build.add_argument("pack", type=Path)
    build.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.command == "doctor":
        for name in ("python", "node", "npm", "blender", "ffmpeg", "ffprobe", "git"):
            print(f"{name}: {shutil.which(name) or 'NOT ON PATH'}")
        return 0
    try:
        pack = json.loads(a.pack.read_text(encoding="utf-8"))
        seconds = prepare(pack, a.out)
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(f"BLOCKED: {exc}")
        return 1
    print(f"PREPRODUCTION_ONLY: {seconds}s planned; review at {a.out}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
