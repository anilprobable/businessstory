"""Isolated Story-Specific Project Store & Per-Scene Recovery Checkpoints (Section 19)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from engine.v15.schemas import (
    AudioDesignCue,
    CharacterBibleEntry,
    SceneBible,
    StoryboardShot,
    V15ProjectConfig,
    utc_now_iso,
)

PROJECT_SUBDIRS: tuple[str, ...] = (
    "character_refs",
    "backgrounds",
    "storyboard",
    "animation_plans",
    "rendered_scenes",
    "audio",
    "captions",
    "qc",
    "recovery",
    "final_video",
)


class V15ProjectStore:
    """Manages an isolated V1.5 documentary project directory and scene-level recovery."""

    def __init__(self, root_dir: Path, project_id: str) -> None:
        self.project_id = project_id
        self.project_dir = Path(root_dir) / project_id
        self.project_dir.mkdir(parents=True, exist_ok=True)
        for sub in PROJECT_SUBDIRS:
            (self.project_dir / sub).mkdir(parents=True, exist_ok=True)
        self.recovery_file = self.project_dir / "recovery" / "scene_recovery_state.json"

    def save_json(self, relative_path: str, payload: Any) -> Path:
        dst = self.project_dir / relative_path
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return dst

    def save_project_bundle(
        self,
        config: V15ProjectConfig,
        characters: list[CharacterBibleEntry],
        scene_bible: SceneBible,
        shots: list[StoryboardShot],
        audio_cues: list[AudioDesignCue],
        research_sources: list[dict[str, str]] | None = None,
    ) -> dict[str, str]:
        paths = {
            "config": str(self.save_json("project_config.json", config.to_dict())),
            "research_sources": str(self.save_json("research_sources.json", research_sources or [])),
            "narration_script": str(
                self.save_json(
                    "narration_script.json",
                    [{"shot_id": s.shot_id, "chapter_id": s.chapter_id, "narration": s.narration_segment} for s in shots],
                )
            ),
            "character_bible": str(self.save_json("character_bible.json", [c.to_dict() for c in characters])),
            "scene_bible": str(self.save_json("scene_bible.json", scene_bible.to_dict())),
            "storyboard": str(self.save_json("storyboard/storyboard.json", [s.to_dict() for s in shots])),
            "audio_design": str(self.save_json("audio/audio_design_plan.json", [a.to_dict() for a in audio_cues])),
        }
        return paths

    def load_recovery_state(self) -> dict[str, Any]:
        if not self.recovery_file.exists():
            return {"project_id": self.project_id, "scenes": {}, "updated_at": utc_now_iso()}
        return json.loads(self.recovery_file.read_text(encoding="utf-8"))

    def record_scene_render(
        self,
        shot_id: str,
        cache_key: str,
        clip_path: str,
        approved: bool = False,
        status: str = "RENDERED",
    ) -> dict[str, Any]:
        state = self.load_recovery_state()
        state["scenes"][shot_id] = {
            "cache_key": cache_key,
            "clip_path": clip_path,
            "status": status,
            "approved": approved,
            "updated_at": utc_now_iso(),
        }
        state["updated_at"] = utc_now_iso()
        self.save_json("recovery/scene_recovery_state.json", state)
        return state

    def invalidate_single_scene(self, shot_id: str) -> dict[str, Any]:
        """Mark ONLY a single failed scene for regeneration without touching other scenes."""
        state = self.load_recovery_state()
        if shot_id in state.get("scenes", {}):
            state["scenes"][shot_id]["status"] = "NEEDS_REGENERATION"
            state["scenes"][shot_id]["approved"] = False
            state["scenes"][shot_id]["updated_at"] = utc_now_iso()
            self.save_json("recovery/scene_recovery_state.json", state)
        return state

    def can_reuse_cached_scene(self, shot_id: str, cache_key: str) -> Path | None:
        state = self.load_recovery_state()
        entry = state.get("scenes", {}).get(shot_id)
        if not entry or entry.get("status") != "RENDERED" or entry.get("cache_key") != cache_key:
            return None
        clip = Path(entry.get("clip_path", ""))
        if clip.exists() and clip.stat().st_size > 0:
            return clip
        return None
