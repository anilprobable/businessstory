# BusinessStory AI Studio — V1.3.1 Engine + V1.4.1 Universal No-Code Creator Dashboard

A reusable, evidence-driven cinematic 2D Hinglish & multilingual business documentary production platform (strictly independent from MarketSense India).

## What V1.3.1 Produces (Active Documentary Engine)
- **Reusable 10–15 Minute Documentary Engine (`engine/documentary.py`, `studio.py produce`)**: Supports any company or business spec with optional decline chapter (`has_decline: false` supported).
- **Approved Gemini TTS Voice (`Achird` on `gemini-2.5-flash-preview-tts`)**: Quota-aware per-chapter synthesis, persistent content-hash caching, HTTP 429 recovery, and strict prohibition on robotic/silent fallbacks.
- **16 Reusable Painterly 2D Remotion Visual Templates (`DocumentaryChapterEngine.tsx`)**: Wide establishing landscapes, macro object close-ups, 2-bone IK character actions, close-up portraits, over-the-shoulder labs, timelines, business model diagrams, expansion maps, comparison charts, boardrooms, verified source cards, modern skylines, and entrepreneur takeaways.
- **Checkpointing, Recovery & QC**: Persistent resume checkpoints, FFmpeg sidechain-ducked documentary soundscape, FFprobe QC verification, synchronized Hinglish SRT, thumbnail, YouTube titles/description/tags, and downloadable deliverables ZIP (`publish_enabled: false`).

## What V1.4.1 Adds (Universal No-Code Creator Dashboard)
- **Universal Prompt-Based Creation**: Enter any company, business idea, industry, comparison, or fictional entrepreneurial story across **11 auto-detected video categories** (2–20 min or 30s preview; Hinglish, Hindi, English, Marathi; 16:9 / 9:16 / 1:1; 720p / 1080p).
- **10 No-Code Studio Modules**: Home, Create Video, Research Studio (17 dimensions + evidence classification), Script Studio, Storyboard Studio, Multi-Provider Voice Studio (Gemini / Azure F0 / Local Open-Source evaluation / User WAV-MP3 upload), Production Centre (Pause/Resume/Retry/Cancel + V1.3.1 recovery), Project Library (Duplicate/Archive), Export Centre (10 deliverables + output validation), and Settings.
- **Dynamic Isolated Episode Generation**: Generates real, V1.3.1-validated `episode_pack.json` files inside independent per-project workspaces (`dashboard/data/projects/<project_id>/`) without disturbing the ongoing Nokia documentary.
- **Future V1.5 Animation Readiness**: Extensible animation style selector and modular interfaces for ComfyUI, reference-image character consistency, Blender, and optional local I2V (zero large models downloaded in V1.4.1).

## Windows Quick Start — Creator Dashboard (Safe DEMO Mode)
```powershell
.\start_dashboard.ps1
# or manually:
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dashboard.txt
.\.venv\Scripts\streamlit.exe run dashboard/app.py
```
Open `http://localhost:8501`. Defaults strictly to **DEMO MODE** (`$0.00` paid API, 0 Gemini TTS requests).

## Automated Offline Tests (Zero API Calls)
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s dashboard/tests -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Documentation
- [V1.4.1 Creator Dashboard Architecture, Screenshots & Test Results](docs/V1_4_CREATOR_DASHBOARD.md)
- [Secure Online Deployment Guide (Streamlit Community Cloud)](docs/STREAMLIT_CLOUD_DEPLOYMENT.md)
- [Current Recovery Status & V1.5 Roadmap](docs/NEXT_PHASE.md)

## Run V1.3.1 Full Documentary Locally or via GitHub Actions
```powershell
python studio.py doctor
python studio.py produce episodes/nokia_v13_documentary.json --out output/nokia_v13_documentary --voice Achird
```
Or trigger **Actions → V1.3.1 Full Documentary Production (Quota-Aware & Resumable)** on branch `dev`.
