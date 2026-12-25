# BusinessStory AI Studio — V1.2 Architecture Overview

## Module Map
- `studio.py`: Unified CLI exposing `doctor`, `prepare`, `cast`, `audition`, `preview`, `research`, `screenplay`, and `voice-audition`.
- `engine/tts.py`: Gemini TTS (`gemini-2.5-flash-preview-tts` / `gemini-2.5-pro-preview-tts`) voice audition engine, prior-narration provenance auditor, robotic-engine blocklist, cache bypass, and SHA-256 freshness verifier.
- `engine/research.py`: 17-dimension business intelligence validator, evidence report exporter, and optional opt-in Gemini research draft generator.
- `engine/screenplay.py`: 10–15 minute documentary screenplay validator (anti-static-hold enforcement, evidence vs. recreation labeling) and complete deliverables exporter (`screenplay.md`, `subtitles.srt`, `youtube_metadata.json`, `youtube_package.md`, `evidence_and_rights_report.md`).
- `engine/casting.py`: Episode-specific dynamic AI Casting Agent with multi-decade wardrobe/age progression, relationships, rig layer specs, and continuity checks.
- `engine/preview.py` & `engine/pipeline.py`: Per-shot Remotion rendering, content-hash scene caching, checkpointing, FFmpeg assembly with era-matched procedural sound beds, and FFprobe/volumedetect verification.
- `remotion/src/`:
  - `engine/PainterlyOverlay.tsx`: Organic ink displacement, wool/wood textures, 35mm film grain, and non-deceptive recreation/evidence overlays.
  - `engine/AnatomicalCharacters.tsx` & `engine/MobileEngineerArt.tsx`: Close-up Rembrandt portraits and 2-bone IK medium action character rigs.
  - `engine/BusinessVisuals.tsx`: Animated business timelines and verified historical evidence cards.
  - `scenes/NokiaCinematicShots.tsx` & `scenes/NokiaThumbnail.tsx`: 6-shot multi-camera Nokia preview and 1280×720 thumbnail still.

## Quality Gate Sequence
1. **Gate 1 (`research`)**: Evidence-grounded 17-dimension pack verified against HTTPS primary sources.
2. **Gate 2 (`screenplay`)**: 10–15 min conversational Hinglish script, dynamic camera plan, SRT & YouTube metadata reviewed.
3. **Gate 3 (`voice-audition`)**: Three fresh audio-only male Hinglish auditions (`Achird`, `Charon`, `Orus`) manually approved.
4. **Gate 4 (`preview`)**: 30–60s multi-shot cinematic preview rendered with approved voice and manually approved.
5. **Gate 5 (full render)**: Full 10–15 min 1080p MP4 rendered with per-shot caching, verified via FFprobe, packaged without auto-publishing.
