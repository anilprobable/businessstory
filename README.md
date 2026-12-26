# BusinessStory AI Studio — V1.3

A reusable, evidence-driven cinematic 2D Hinglish business documentary production platform (independent from MarketSense India).

## What V1.3 Produces (Any Existing Business)
- **Reusable 10–15 Minute Documentary Engine (`engine/documentary.py`, `studio.py produce`)**: Supports any company spec (e.g., Nokia, Reliance, Amul, Infosys, Tata Motors, Kodak, Netflix, Apple, Amazon) with optional decline chapter (`has_decline: false` supported).
- **Approved Gemini TTS Voice (`Achird` on `gemini-2.5-flash-preview-tts`)**: 1 API call per chapter (10 calls total for a full 10–15 min documentary), per-chapter emotional storytelling direction, persistent content-hash caching, and strict prohibition on robotic/silent fallbacks.
- **16 Reusable Painterly 2D Remotion Visual Templates (`DocumentaryChapterEngine.tsx`)**: Wide establishing landscapes, macro object close-ups, 2-bone IK medium character actions, Rembrandt close-up portraits, over-the-shoulder R&D labs, animated business timelines, business model diagrams, global expansion maps, strategic comparison charts, boardroom tension scenes, verified historical source cards, modern reinvention skylines, and reflective entrepreneur takeaways.
- **Chapter-Level Checkpointing, Audio Ducking & Section 17 QC**: Persistent resume checkpoints, FFmpeg sidechain-ducked documentary soundscape, FFprobe + `volumedetect` + `blackdetect` blank-frame verification, chapter verification frames, synchronized Hinglish `subtitles.srt`, 1280×720 YouTube thumbnail, 3 title alternatives, measured chapter timestamps, API cost report, and downloadable deliverables ZIP (`publish_enabled: false`).

## Windows Quick Start
```powershell
git clone -b dev https://github.com/anilprobable/businessstory.git
cd businessstory
python -m unittest discover -s tests -v
python studio.py doctor
```

### Run V1.3 Full Documentary Locally (with `.env` `GEMINI_API_KEY`)
```powershell
python studio.py produce episodes/nokia_v13_documentary.json --out output/nokia_v13_documentary --voice Achird
```

### Run via GitHub Actions (using repository `GEMINI_API_KEY` secret)
1. Open **Actions → V1.3 Full Documentary Production (10-15 Min)**.
2. Click **Run workflow** → choose **Branch: `dev`** → click **Run workflow**.
3. Download the complete `nokia-v13-full-documentary-<run>` artifact (1080p MP4, narration WAV/MP3, SRT, thumbnail, YouTube titles/description, QC report, and packaged ZIP).

## V1.5 Semi-Realistic Cinematic 2D Animation Engine (Prototype Branch)
```powershell
python studio_v15.py assess
python studio_v15.py render-prototype --assets docs/v15_prototype
python -m unittest discover -s tests -v
```
See [docs/V1_5_CINEMATIC_ANIMATION_ENGINE.md](docs/V1_5_CINEMATIC_ANIMATION_ENGINE.md) for the hardware assessment, approval-gated model evaluation, Character Reference Sheet, 8-scene 60s storyboard, and Streamlit integration guide.
