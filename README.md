# BusinessStory AI Studio — V1.2

An evidence-driven, cinematic 2D Hinglish business documentary studio (independent from MarketSense India).

## Architecture & Capabilities (V1.2)
- **Quality Gate 1 — Business Research & Intelligence Engine (`engine/research.py`)**: 17-dimension evidence-grounded business intelligence validator and exporter covering founder origins, business model, strategic decisions & causal reasoning, financials/market share, competition, failures, reinvention, current verified position, and entrepreneur lessons. Includes grounded Nokia research pack (`episodes/nokia_research.json`).
- **Quality Gate 2 — Cinematic 10–15 Min Screenplay & Deliverables (`engine/screenplay.py`)**: Validates dynamic camera pacing (blocks unjustified >10s static character holds), enforces `"Illustrative recreation"` vs. `"Verified historical source"` labeling, and exports `screenplay.md`, `subtitles.srt`, `youtube_metadata.json` (`publish_enabled: false`), `youtube_package.md`, and `evidence_and_rights_report.md`. Includes complete 11-minute Nokia documentary pack (`episodes/nokia_full_documentary.json`).
- **Quality Gate 3 — Gemini TTS Voice Auditions & Diagnostics (`engine/tts.py`)**: Diagnoses prior narration provenance, permanently disables robotic fallbacks (`eSpeak`, `pyttsx3`, Windows SAPI5, silence), bypasses old voice cache, verifies fresh SHA-256 hashes, and runs 3 male North Indian Hinglish storyteller auditions (`Achird`, `Charon`, `Orus`) via Gemini 2.5 TTS (`gemini-2.5-flash-preview-tts`). Reports explicit `BLOCKED` status with exact API/key/quota errors if unavailable.
- **Quality Gate 4 — Multi-Shot Painterly 2D Cinema Engine (`remotion/`, `engine/preview.py`)**: Remotion 2D compositor with painterly surface textures, 35mm film grain, Rembrandt character close-ups, 2-bone IK medium action rigs, multi-plane 2.5D parallax camera, Business Visual Intelligence components (`AnimatedBusinessTimeline`, `VerifiedEvidenceCard`, `NokiaThumbnail`), per-shot caching, checkpointing, FFmpeg editorial assembly, and FFprobe verification.

## Windows Quick Start

```powershell
git clone -b dev https://github.com/anilprobable/businessstory.git
cd businessstory
python -m unittest discover -s tests -v
python studio.py doctor
```

### Configure Gemini API Key (Local Only — Never Commit)
Copy `.env.example` to `.env` and set your Google AI Studio key:
```dotenv
GEMINI_API_KEY=your_key_here
```

### Run V1.2 Quality Gates in Order
```powershell
# Gate 1: Research & Evidence Verification (Nokia)
python studio.py research episodes/nokia_research.json --out output/nokia_gate1_research

# Gate 2: 10–15 Min Screenplay, SRT & YouTube Deliverables (Nokia)
python studio.py screenplay episodes/nokia_full_documentary.json --out output/nokia_gate2_screenplay

# Gate 3: Fresh Audio-Only Male Voice Auditions (Achird, Charon, Orus)
python studio.py voice-audition --out output/voice_auditions_v12

# Gate 4: 30–60s Multi-Shot Cinematic Preview (after Voice Approval)
python studio.py preview episodes/nokia_pilot.json --out output/nokia_preview
```

### Remotion Compositor Setup & Typecheck
```powershell
cd remotion
npm install
npm run typecheck
```

## Safeguards
- **No fixed presenter**: Dynamic episode-specific casting only.
- **Zero robotic fallbacks**: Missing credentials or API quota errors report `BLOCKED` explicitly.
- **Zero auto-publishing**: All YouTube packages ship with `publish_enabled: false`.
- **Secrets & media excluded**: `.env`, `output/`, `cache/`, `node_modules/`, `*.mp4`, `*.mp3`, `*.wav` are gitignored.
