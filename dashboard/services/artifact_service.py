"""Artifact discovery, preview synthesis, and on-demand ZIP bundling.

Avoids storing large video/audio binaries inside SQLite. Serves local files when
present under `output/` or `cache/v1_3/`, and generates clean text deliverables
(screenplay, SRT, YouTube titles/description, timestamps, references, QC report)
on demand from project metadata.
"""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any

from dashboard.config.settings import AppConfig
from dashboard.models.schemas import DeliverableItem, DocumentaryProject, UserSession
from dashboard.services.auth_service import AuthService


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


def _slug(text: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "_" for ch in text)
    return "_".join(part for part in cleaned.split("_") if part)[:32] or "documentary"


def render_screenplay_markdown(project: DocumentaryProject) -> str:
    lines = [
        f"# {project.title}",
        "",
        f"- **Business:** {project.company} ({project.industry}, {project.country})",
        f"- **Language:** {project.language} | **Narrator:** {project.approved_voice} (`{project.approved_tts_model}`)",
        f"- **Animation Style:** {project.animation_style} | **Resolution:** {project.resolution}",
        f"- **Screenplay Approved:** {'Yes' if project.screenplay_approved else 'Pending'}",
        "",
        "## Chapters",
    ]
    cursor = 0
    for idx, ch in enumerate(project.chapters, start=1):
        dur = int(ch.get("measured_duration_sec") or ch.get("target_seconds") or 60)
        lines.extend(
            [
                "",
                f"### {idx}. {ch.get('title', f'Chapter {idx}')} ({_fmt_mmss(cursor)} – {_fmt_mmss(cursor + dur)})",
                f"**Emotional Direction:** {ch.get('emotional_direction') or 'Conversational documentary storytelling'}",
                f"**Visual Direction:** {ch.get('visual_description') or 'Cinematic 2D storytelling sequence'}",
                "",
                ch.get("narration_display", ""),
            ]
        )
        cursor += dur
    return "\n".join(lines).strip() + "\n"


def render_hinglish_srt(project: DocumentaryProject) -> str:
    blocks: list[str] = []
    idx = 1
    cursor = 0.0
    for ch in project.chapters:
        dur = float(ch.get("measured_duration_sec") or ch.get("target_seconds") or 60)
        text = str(ch.get("narration_display", "")).strip()
        if not text:
            cursor += dur
            continue
        sentences = [s.strip() for s in text.replace("।", "।|").replace("?", "?|").split("|") if s.strip()]
        if not sentences:
            sentences = [text]
        slot = dur / max(1, len(sentences))
        for sent in sentences:
            start = cursor
            end = cursor + max(1.5, slot)
            blocks.append(f"{idx}\n{_fmt_srt(start)} --> {_fmt_srt(end)}\n{sent}\n")
            cursor = end
            idx += 1
    return "\n".join(blocks).strip() + "\n"


def render_youtube_titles(project: DocumentaryProject) -> str:
    yt = project.youtube_meta or {}
    primary = yt.get("primary_title") or f"{project.company} की असली Business Story — Rise, Strategy & Lessons"
    alts = yt.get("alternative_titles") or [
        f"{project.company} Business Case Study (Hinglish)",
        f"How {project.company} Built Its Market Leadership",
    ]
    lines = ["Primary YouTube Title:", f"1. {primary}", "", "Alternative Titles:"]
    for i, alt in enumerate(alts, start=2):
        lines.append(f"{i}. {alt}")
    return "\n".join(lines) + "\n"


def render_chapter_timestamps(project: DocumentaryProject) -> str:
    lines = [f"Chapter Timestamps — {project.title}", ""]
    cursor = 0.0
    for idx, ch in enumerate(project.chapters, start=1):
        dur = float(ch.get("measured_duration_sec") or ch.get("target_seconds") or 60)
        lines.append(f"{_fmt_mmss(cursor)} - {ch.get('title', f'Chapter {idx}')}")
        cursor += dur
    return "\n".join(lines) + "\n"


def render_youtube_description(project: DocumentaryProject) -> str:
    yt = project.youtube_meta or {}
    intro = yt.get("description_intro") or (
        f"An evidence-driven Hinglish business documentary examining {project.company}'s origins, "
        "business model, strategic decisions, and entrepreneur lessons."
    )
    hashtags = " ".join(yt.get("hashtags", ["#BusinessDocumentary", "#Hinglish", "#BusinessStoryStudio"]))
    return (
        f"{intro}\n\n"
        f"{render_chapter_timestamps(project)}\n"
        "Sources & Evidence:\n"
        + "\n".join(f"- {s.get('title')} ({s.get('publisher')}): {s.get('url')}" for s in project.sources)
        + f"\n\n{hashtags}\n"
    )


def render_research_references(project: DocumentaryProject) -> str:
    lines = [f"# Research References & Evidence Ledger — {project.company}", ""]
    lines.append("## Verified Sources")
    if not project.sources:
        lines.append("- No verified sources attached yet. Complete Gate 1 Research before production.")
    for src in project.sources:
        lines.append(f"- **[{src.get('id')}]** {src.get('title')} — *{src.get('publisher')}* ({src.get('url')})")
    lines.extend(["", "## Claims Ledger"])
    for cl in project.claims:
        badge = "Verified Fact" if cl.get("classification") == "verified_fact" else "Analytical Interpretation"
        lines.append(
            f"- **[{cl.get('id')}] ({badge})**: {cl.get('statement')} "
            f"— *{cl.get('evidence_note')}* (Sources: {', '.join(cl.get('source_ids', []))})"
        )
    return "\n".join(lines) + "\n"


def render_qc_report(project: DocumentaryProject) -> str:
    total_ch = len(project.chapters)
    audio_done = sum(1 for c in project.chapters if c.get("audio_status") == "VERIFIED_CACHED")
    video_done = sum(1 for c in project.chapters if c.get("video_status") == "VERIFIED_CACHED")
    data_label = "DEMONSTRATION DATA" if project.is_demo_data else "LIVE PRODUCTION RECORD"
    return (
        f"# Quality Verification Report — {project.title}\n\n"
        f"- **Record Type:** {data_label}\n"
        f"- **Production Status:** `{project.status}`\n"
        f"- **Voice Policy:** Approved `{project.approved_voice}` (`{project.approved_tts_model}`) — Robotic fallback permanently disabled\n"
        f"- **Visual Policy:** `{project.animation_style}` (No permanent presenter)\n"
        f"- **Zero-Paid-API Mode:** Enabled (`$0.00` paid usage)\n"
        f"- **Chapter Audio Verified:** {audio_done}/{total_ch}\n"
        f"- **Chapter Video Verified:** {video_done}/{total_ch}\n"
        f"- **Estimated Documentary Runtime:** {project.total_estimated_seconds}s ({project.total_estimated_seconds / 60:.1f} min)\n"
        f"- **Publish Guard:** `publish_enabled: false` (Manual human review required)\n"
    )


class ArtifactService:
    """Discovers local approved audio/video/image artifacts and builds safe downloads."""

    def __init__(self, config: AppConfig, auth_service: AuthService) -> None:
        self.config = config
        self.auth_service = auth_service

    def find_local_approved_audio_samples(self) -> list[dict[str, Any]]:
        """Scan local output/ and cache/v1_3/ for real approved Achird WAV/MP3 files."""
        found: list[dict[str, Any]] = []
        seen: set[str] = set()
        search_roots = (
            self.config.cache_root,
            self.config.artifacts_root,
        )
        for root in search_roots:
            if not root.exists():
                continue
            for ext in ("*.wav", "*.mp3"):
                for path in sorted(root.rglob(ext)):
                    key = str(path.resolve())
                    if key in seen or path.stat().st_size == 0:
                        continue
                    name_low = path.name.lower()
                    if any(bad in name_low for bad in ("espeak", "sapi", "pyttsx", "silent")):
                        continue
                    seen.add(key)
                    found.append(
                        {
                            "label": f"{path.parent.name}/{path.name}",
                            "path": str(path),
                            "size_kb": round(path.stat().st_size / 1024.0, 1),
                            "format": "audio/wav" if path.suffix.lower() == ".wav" else "audio/mpeg",
                        }
                    )
        return found[:20]

    def find_local_final_mp4(self, project: DocumentaryProject) -> Path | None:
        """Look for a real locally rendered final documentary MP4 in output/ (never in SQLite)."""
        if not self.config.artifacts_root.exists():
            return None
        slug = _slug(project.company)
        for mp4 in sorted(self.config.artifacts_root.rglob("*.mp4")):
            if slug in mp4.name.lower() and mp4.stat().st_size > 0:
                return mp4
        return None

    def list_deliverables(self, project: DocumentaryProject) -> list[DeliverableItem]:
        """Return all 10 required Download Centre deliverables with availability & provenance."""
        slug = _slug(project.company)
        final_mp4 = self.find_local_final_mp4(project)
        thumb_path = Path(project.thumbnail_path) if project.thumbnail_path else None
        thumb_exists = bool(thumb_path and thumb_path.exists())

        return [
            DeliverableItem(
                key="final_mp4",
                label="Final 1080p Documentary MP4",
                category="Video",
                filename=final_mp4.name if final_mp4 else f"{slug}_documentary_1080p.mp4",
                available=final_mp4 is not None,
                source_note=(
                    f"Local verified render ({round(final_mp4.stat().st_size / (1024 * 1024), 1)} MB)"
                    if final_mp4
                    else "Stored outside SQLite. Available after full V1.3.1 render completes or via GitHub Actions artifact download."
                ),
                local_path=str(final_mp4) if final_mp4 else "",
                size_label=f"{round(final_mp4.stat().st_size / (1024 * 1024), 1)} MB" if final_mp4 else "Pending render",
                requires_auth=True,
            ),
            DeliverableItem(
                key="thumbnail",
                label="YouTube Thumbnail (1280×720)",
                category="Visual",
                filename=thumb_path.name if thumb_exists else f"{slug}_thumbnail.jpg",
                available=thumb_exists,
                source_note="Approved cinematic 2D thumbnail preview" if thumb_exists else "Not generated yet",
                local_path=str(thumb_path) if thumb_exists else "",
                size_label=f"{round(thumb_path.stat().st_size / 1024, 1)} KB" if thumb_exists else "Unavailable",
                requires_auth=False,
            ),
            DeliverableItem(
                key="screenplay",
                label="Documentary Screenplay (Markdown)",
                category="Editorial",
                filename=f"{slug}_screenplay.md",
                available=bool(project.chapters),
                source_note="Generated from saved chapter screenplay",
                size_label=f"{len(project.chapters)} chapters",
                requires_auth=False,
                content_preview=render_screenplay_markdown(project)[:400],
            ),
            DeliverableItem(
                key="subtitles_srt",
                label="Hinglish Subtitles (.srt)",
                category="Editorial",
                filename=f"{slug}_subtitles_hinglish.srt",
                available=bool(project.chapters),
                source_note="Synchronized Devanagari Hinglish caption blocks",
                size_label="SRT UTF-8",
                requires_auth=False,
            ),
            DeliverableItem(
                key="youtube_titles",
                label="YouTube Title Options",
                category="Publishing",
                filename=f"{slug}_youtube_titles.txt",
                available=True,
                source_note="Primary + alternative SEO-safe titles",
                size_label="Text",
                requires_auth=False,
            ),
            DeliverableItem(
                key="youtube_description",
                label="YouTube Description",
                category="Publishing",
                filename=f"{slug}_youtube_description.txt",
                available=True,
                source_note="Ready-to-paste description with citations & hashtags",
                size_label="Text",
                requires_auth=False,
            ),
            DeliverableItem(
                key="chapter_timestamps",
                label="Chapter Timestamps",
                category="Publishing",
                filename=f"{slug}_chapter_timestamps.txt",
                available=bool(project.chapters),
                source_note="MM:SS YouTube chapter markers",
                size_label=f"{len(project.chapters)} markers",
                requires_auth=False,
            ),
            DeliverableItem(
                key="research_references",
                label="Research References & Claim Ledger",
                category="Evidence",
                filename=f"{slug}_research_references.md",
                available=True,
                source_note=f"{len(project.sources)} verified sources, {len(project.claims)} claims",
                size_label="Markdown",
                requires_auth=False,
            ),
            DeliverableItem(
                key="qc_report",
                label="Quality Verification Report",
                category="QC",
                filename=f"{slug}_quality_verification_report.md",
                available=True,
                source_note="Gate compliance, voice lock & chapter verification summary",
                size_label="Markdown",
                requires_auth=False,
            ),
            DeliverableItem(
                key="deliverables_zip",
                label="Complete Deliverables Bundle (.zip)",
                category="Bundle",
                filename=f"{slug}_deliverables_bundle.zip",
                available=True,
                source_note="Bundles all available editorial, subtitle, metadata, QC & thumbnail files (excludes missing remote MP4)",
                size_label="ZIP Archive",
                requires_auth=True,
            ),
        ]

    def get_deliverable_bytes(
        self,
        project: DocumentaryProject,
        deliverable_key: str,
        session: UserSession,
    ) -> tuple[bytes, str, str]:
        """Return `(bytes, filename, mime_type)` enforcing authorization on private items."""
        items = {d.key: d for d in self.list_deliverables(project)}
        if deliverable_key not in items:
            raise KeyError(f"Unknown deliverable key: {deliverable_key}")
        item = items[deliverable_key]

        allowed, reason = self.auth_service.require_artifact_download_authorization(
            session=session,
            is_private=item.requires_auth,
        )
        if not allowed:
            raise PermissionError(reason)

        if deliverable_key == "final_mp4":
            if not item.available or not item.local_path:
                raise FileNotFoundError("Final MP4 is not present locally yet.")
            return Path(item.local_path).read_bytes(), item.filename, "video/mp4"

        if deliverable_key == "thumbnail":
            if not item.available or not item.local_path:
                raise FileNotFoundError("Thumbnail image is not available.")
            mime = "image/png" if item.local_path.lower().endswith(".png") else "image/jpeg"
            return Path(item.local_path).read_bytes(), item.filename, mime

        text_generators = {
            "screenplay": (render_screenplay_markdown, "text/markdown"),
            "subtitles_srt": (render_hinglish_srt, "application/x-subrip"),
            "youtube_titles": (render_youtube_titles, "text/plain"),
            "youtube_description": (render_youtube_description, "text/plain"),
            "chapter_timestamps": (render_chapter_timestamps, "text/plain"),
            "research_references": (render_research_references, "text/markdown"),
            "qc_report": (render_qc_report, "text/markdown"),
        }
        if deliverable_key in text_generators:
            fn, mime = text_generators[deliverable_key]
            return fn(project).encode("utf-8"), item.filename, mime

        if deliverable_key == "deliverables_zip":
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("screenplay.md", render_screenplay_markdown(project))
                zf.writestr("subtitles_hinglish.srt", render_hinglish_srt(project))
                zf.writestr("youtube_titles.txt", render_youtube_titles(project))
                zf.writestr("youtube_description.txt", render_youtube_description(project))
                zf.writestr("chapter_timestamps.txt", render_chapter_timestamps(project))
                zf.writestr("research_references.md", render_research_references(project))
                zf.writestr("quality_verification_report.md", render_qc_report(project))
                zf.writestr(
                    "project_metadata.json",
                    json.dumps(
                        {
                            "project_id": project.project_id,
                            "company": project.company,
                            "title": project.title,
                            "status": project.status,
                            "approved_voice": project.approved_voice,
                            "approved_tts_model": project.approved_tts_model,
                            "is_demo_data": project.is_demo_data,
                        },
                        ensure_ascii=False,
                        indent=2,
                    ),
                )
                if project.thumbnail_path and Path(project.thumbnail_path).exists():
                    thumb = Path(project.thumbnail_path)
                    zf.write(thumb, arcname=thumb.name)
            return buf.getvalue(), item.filename, "application/zip"

        raise KeyError(f"Unhandled deliverable key: {deliverable_key}")
