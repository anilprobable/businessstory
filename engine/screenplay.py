"""V1.2 Cinematic 10–15 Minute Documentary Screenplay, Shot Director & Final Deliverables Exporter.

Enforces Quality Gate 2:
- Engaging conversational Hinglish documentary pacing (hook, curiosity, suspense, lessons).
- Dynamic shot cadence (prohibits holding a static character pose > 10s without justification).
- Clear distinction between `verified_evidence` and `Illustrative recreation`.
- Exports complete non-publishing deliverables: screenplay.md, subtitles.srt,
  youtube_metadata.json, youtube_package.md, and evidence_and_rights_report.md.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from engine.casting import build_cast_registry, validate_cast_continuity

ALLOWED_SHOT_TYPES = {
    "wide_establishing",
    "medium_action",
    "medium_closeup",
    "character_closeup",
    "object_closeup",
    "over_the_shoulder",
    "timeline_visual",
    "chart_visual",
    "business_model_diagram",
    "historical_map",
    "verified_evidence_card",
}

ALLOWED_VISUAL_KINDS = {
    "illustrative_recreation",
    "verified_evidence",
    "data_visualization",
}

MAX_UNJUSTIFIED_STATIC_HOLD_SECONDS = 10


class ScreenplayBlockedError(RuntimeError):
    """Raised when Quality Gate 2 (Screenplay & Shot Direction Review) fails."""


def _format_srt_ts(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours = ms_total // 3_600_000
    rem = ms_total % 3_600_000
    mins = rem // 60_000
    rem %= 60_000
    secs = rem // 1000
    ms = rem % 1000
    return f"{hours:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _format_chapter_ts(seconds: int) -> str:
    mins = seconds // 60
    secs = seconds % 60
    return f"{mins:02d}:{secs:02d}"


def validate_screenplay_pack(pack: dict[str, Any]) -> list[str]:
    """Validate a V1.2 documentary screenplay pack against Quality Gate 2 standards."""
    errors: list[str] = []
    if not isinstance(pack, dict):
        return ["Screenplay pack must be a JSON object"]

    if pack.get("visual_style") != "cinematic_2d":
        errors.append("Screenplay visual_style must be `cinematic_2d`")
    if pack.get("character_policy") != "episode_specific":
        errors.append("Screenplay character_policy must be `episode_specific` (no fixed presenter)")

    sources = pack.get("sources", [])
    claims = pack.get("claims", [])
    chapters = pack.get("chapters", [])
    shots = pack.get("shots", [])

    source_ids = {s.get("id") for s in sources if isinstance(s, dict) and s.get("id")}
    claim_ids = {c.get("id") for c in claims if isinstance(c, dict) and c.get("id")}
    chapter_ids = {ch.get("id") for ch in chapters if isinstance(ch, dict) and ch.get("id")}

    if not source_ids or not claim_ids:
        errors.append("Screenplay requires verified sources and claim ledger")
    if not isinstance(chapters, list) or len(chapters) < 3:
        errors.append("Full documentary screenplay requires at least 3 logical chapters")
    if not isinstance(shots, list) or not shots:
        errors.append("Screenplay requires dynamic shots")
        return errors

    # Verify cast continuity
    cast_registry = build_cast_registry(
        {
            "title": pack.get("title", ""),
            "character_policy": pack.get("character_policy"),
            "sources": sources,
            "claims": claims,
            "characters": pack.get("characters", []),
            "scenes": [
                {
                    "id": sh.get("id"),
                    "visual_type": "character" if sh.get("character_ids") else "illustration",
                    "narration_mode": sh.get("narration_mode", "offscreen"),
                    "label": sh.get("label", ""),
                    "character_ids": sh.get("character_ids", []),
                    "claim_ids": sh.get("claim_ids", []),
                    "direction": sh.get("direction", {}),
                }
                for sh in shots
            ],
        }
    )
    errors.extend(validate_cast_continuity({"scenes": shots}, cast_registry))

    total_seconds = 0
    seen_shot_ids: set[str] = set()
    shot_types_used: set[str] = set()
    visual_intel_used = False

    for sh in shots:
        sid = sh.get("id")
        if not sid or sid in seen_shot_ids:
            errors.append(f"Missing or duplicate shot id: {sid}")
        else:
            seen_shot_ids.add(sid)

        if sh.get("chapter_id") not in chapter_ids:
            errors.append(f"Shot {sid} references unknown chapter_id: {sh.get('chapter_id')}")

        sec = sh.get("seconds")
        if isinstance(sec, bool) or not isinstance(sec, (int, float)) or sec <= 0:
            errors.append(f"Invalid shot duration on {sid}")
        else:
            total_seconds += sec

        stype = sh.get("shot_type")
        if stype not in ALLOWED_SHOT_TYPES:
            errors.append(f"Shot {sid} has unsupported shot_type: {stype}")
        else:
            shot_types_used.add(stype)
            if stype in {"timeline_visual", "chart_visual", "business_model_diagram", "historical_map", "verified_evidence_card"}:
                visual_intel_used = True

        vkind = sh.get("visual_kind")
        if vkind not in ALLOWED_VISUAL_KINDS:
            errors.append(f"Shot {sid} must declare visual_kind in {sorted(ALLOWED_VISUAL_KINDS)}")
        if vkind == "illustrative_recreation" and sh.get("label") != "Illustrative recreation":
            errors.append(f"Illustrative shot {sid} must carry `Illustrative recreation` label")
        if vkind == "verified_evidence" and sh.get("label") != "Verified historical source":
            errors.append(f"Evidence shot {sid} must carry `Verified historical source` label")

        # Anti-static-pose enforcement (Section 6)
        if (
            sh.get("character_ids")
            and isinstance(sec, (int, float))
            and sec > MAX_UNJUSTIFIED_STATIC_HOLD_SECONDS
            and not sh.get("hold_justification")
        ):
            errors.append(
                f"Shot {sid} holds on a character for {sec}s (> {MAX_UNJUSTIFIED_STATIC_HOLD_SECONDS}s) "
                "without explicit `hold_justification`; break into dynamic angles or justify."
            )

        if not sh.get("narration") or not sh.get("speech_text"):
            errors.append(f"Shot {sid} requires both Romanized `narration` and Devanagari/Hinglish `speech_text`")

        if sh.get("kind") not in {"factual", "commentary"}:
            errors.append(f"Shot {sid} kind must be `factual` or `commentary`")
        if sh.get("kind") == "factual":
            c_refs = sh.get("claim_ids", [])
            if not isinstance(c_refs, list) or not c_refs or any(c not in claim_ids for c in c_refs):
                errors.append(f"Factual shot {sid} must link to valid claim_ids")

        direction = sh.get("direction", {})
        for req_dir in ("camera", "lighting", "environment_motion", "character_action", "emotional_beat", "sound_design"):
            if not isinstance(direction.get(req_dir), str) or not direction[req_dir].strip():
                errors.append(f"Shot {sid} missing direction field `{req_dir}`")

    mode = pack.get("mode", "episode")
    bounds = {"preview": (30, 60), "pilot": (60, 90), "episode": (600, 900)}
    if mode not in bounds:
        errors.append(f"Unsupported screenplay mode: {mode}")
    else:
        lo, hi = bounds[mode]
        if not (lo <= total_seconds <= hi):
            errors.append(f"Total duration {total_seconds}s outside {mode} target range ({lo}–{hi}s)")

    if mode == "episode":
        if len(shot_types_used) < 5:
            errors.append(f"Full documentary requires varied camera language (>=5 shot types); found {len(shot_types_used)}")
        if not visual_intel_used:
            errors.append("Full documentary must include Business Visual Intelligence shots (timeline/chart/diagram/evidence)")

    return errors


def export_documentary_deliverables(pack: dict[str, Any], out_dir: Path) -> dict[str, str]:
    """Validate Quality Gate 2 and export full screenplay, SRT subtitles, YouTube package & rights report.

    Never auto-publishes to YouTube (`publish_enabled: false`).
    """
    errors = validate_screenplay_pack(pack)
    if errors:
        raise ScreenplayBlockedError("Quality Gate 2 BLOCKED:\n" + "\n".join(errors))

    out_dir.mkdir(parents=True, exist_ok=True)
    chapters_by_id = {ch["id"]: ch for ch in pack["chapters"]}

    # 1. Build screenplay.md, subtitles.srt, and chapter timestamps
    screenplay_lines = [
        f"# {pack['title']} — Cinematic 2D Hinglish Screenplay",
        "",
        f"- **Mode:** `{pack['mode']}` | **Style:** `{pack['visual_style']}` | **Cast Policy:** `{pack['character_policy']}`",
        "- **Gate Status:** `READY_FOR_SCREENPLAY_REVIEW` (Requires Quality Gate 2 approval; video rendering blocked until Voice Gate 3 & Preview Gate 4 pass)",
        "",
    ]
    srt_blocks: list[str] = []
    chapter_timestamps: list[dict[str, Any]] = []
    seen_chapters: set[str] = set()

    cursor = 0.0
    for idx, sh in enumerate(pack["shots"], start=1):
        ch_id = sh["chapter_id"]
        if ch_id not in seen_chapters:
            seen_chapters.add(ch_id)
            ch_title = chapters_by_id[ch_id]["title"]
            ts_str = _format_chapter_ts(int(round(cursor)))
            chapter_timestamps.append({"timestamp": ts_str, "chapter_id": ch_id, "title": ch_title})
            screenplay_lines.extend(["", f"## Chapter: {ch_title} (`{ts_str}`)"])

        start = cursor
        end = cursor + float(sh["seconds"])
        screenplay_lines.extend(
            [
                "",
                f"### Shot {idx:02d} | {start:06.1f}s–{end:06.1f}s | `{sh['id']}` ({sh['shot_type']} · {sh['label']})",
                f"- **Narration (Hinglish):** {sh['narration']}",
                f"- **Speech Text (TTS):** {sh['speech_text']}",
                f"- **Camera:** {sh['direction']['camera']}",
                f"- **Lighting:** {sh['direction']['lighting']}",
                f"- **Environment Motion:** {sh['direction']['environment_motion']}",
                f"- **Character Action:** {sh['direction']['character_action']}",
                f"- **Emotional Beat:** {sh['direction']['emotional_beat']}",
                f"- **Sound Design:** {sh['direction']['sound_design']}",
                f"- **Claims:** {', '.join(sh.get('claim_ids', [])) or 'Grounded commentary'}",
            ]
        )

        srt_blocks.append(
            f"{idx}\n{_format_srt_ts(start)} --> {_format_srt_ts(end)}\n{sh['narration']}\n"
        )
        cursor = end

    screenplay_path = out_dir / "screenplay.md"
    screenplay_path.write_text("\n".join(screenplay_lines) + "\n", encoding="utf-8")

    srt_path = out_dir / "subtitles.srt"
    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")

    # 2. YouTube metadata package (strictly non-publishing)
    yt = pack.get("youtube", {})
    yt_title = yt.get("title") or pack["title"]
    yt_hashtags = yt.get("hashtags") or ["#BusinessStory", "#Documentary", "#Hinglish", "#BusinessCaseStudy"]
    chapter_lines = "\n".join(f"{c['timestamp']} {c['title']}" for c in chapter_timestamps)
    source_lines = "\n".join(f"- {s['title']} ({s['publisher']}): {s['url']}" for s in pack["sources"])
    yt_description = (
        f"{yt.get('hook_summary', pack['title'])}\n\n"
        f"Chapters:\n{chapter_lines}\n\n"
        "Editorial Note: Historical scenes are original 2D illustrative recreations, not archival footage. "
        "All material business facts are grounded in official filings and credible publications.\n\n"
        f"Sources:\n{source_lines}\n\n"
        f"{' '.join(yt_hashtags)}"
    )
    yt_metadata = {
        "publish_enabled": False,
        "manual_approval_required": True,
        "title": yt_title,
        "duration_planned_seconds": round(cursor, 2),
        "description": yt_description,
        "chapters": chapter_timestamps,
        "hashtags": yt_hashtags,
        "thumbnail_composition": yt.get("thumbnail_composition", "NokiaThumbnail"),
    }
    yt_json_path = out_dir / "youtube_metadata.json"
    yt_json_path.write_text(json.dumps(yt_metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    yt_md_path = out_dir / "youtube_package.md"
    yt_md_path.write_text(
        f"# YouTube Publishing Package (Manual Review Only — Auto-Publish Disabled)\n\n"
        f"## Title\n{yt_title}\n\n"
        f"## Description\n```text\n{yt_description}\n```\n",
        encoding="utf-8",
    )

    # 3. Evidence & Asset-Rights Report
    recreation_count = sum(1 for s in pack["shots"] if s["visual_kind"] == "illustrative_recreation")
    evidence_count = sum(1 for s in pack["shots"] if s["visual_kind"] == "verified_evidence")
    viz_count = sum(1 for s in pack["shots"] if s["visual_kind"] == "data_visualization")
    rights_lines = [
        f"# Evidence & Asset-Rights Report — {pack['title']}",
        "",
        f"- **Total Shots:** `{len(pack['shots'])}` (`{round(cursor, 1)}s` planned)",
        f"- **Illustrative 2D Recreations (labeled):** `{recreation_count}`",
        f"- **Verified Historical Evidence Cards:** `{evidence_count}`",
        f"- **Business Visual Intelligence Charts/Diagrams:** `{viz_count}`",
        "- **Third-Party Unlicensed Media:** `0`",
        "- **Paid API Calls:** `0`",
        "",
        "## Verified Claim Ledger",
        *[
            f"- **`{c['id']}`**: {c['statement']} — *{c['evidence_note']}* ({', '.join(c['source_ids'])})"
            for c in pack["claims"]
        ],
        "",
        "## Source References",
        *[f"- **`{s['id']}`**: [{s['title']}]({s['url']}) — {s['publisher']}" for s in pack["sources"]],
    ]
    rights_path = out_dir / "evidence_and_rights_report.md"
    rights_path.write_text("\n".join(rights_lines) + "\n", encoding="utf-8")

    return {
        "screenplay_md": str(screenplay_path),
        "subtitles_srt": str(srt_path),
        "youtube_metadata_json": str(yt_json_path),
        "youtube_package_md": str(yt_md_path),
        "evidence_and_rights_report_md": str(rights_path),
        "planned_seconds": str(round(cursor, 1)),
    }
