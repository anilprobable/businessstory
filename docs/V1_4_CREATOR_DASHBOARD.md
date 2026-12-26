# BusinessStory AI Studio V1.4.1 — Universal No-Code Video Creator Dashboard

A browser-accessible, non-technical **Streamlit control plane** for creating 2–20 minute evidence-based business documentaries on **any company, business idea, industry, comparison, or custom prompt** without code, JSON editing, or terminal commands.

---

## 1. Architecture Overview

V1.4.1 cleanly separates the **No-Code Creator Control Plane (Streamlit)** from the **Production & Rendering Engine (V1.3.1 Remotion + FFmpeg + GitHub Actions)** while preparing modular interfaces for **Multi-Provider TTS** and the future **V1.5 Cinematic Animation Engine**.

```text
Creator (Browser — Local or Streamlit Community Cloud HTTPS)
        │
        ▼
BusinessStory Creator Dashboard (dashboard/app.py)
  ├── 10 Studio Modules (Home → Settings, Dark & Light Themes)
  ├── Universal Prompt Parser & 11-Category Auto-Detector (story_director.py)
  ├── 17-Dimension Evidence Research Engine (research_engine.py)
  ├── Dynamic V1.3.1 Episode Pack Generator & Output Validator (episode_generator.py)
  ├── Multi-Provider TTS Registry (Gemini / Azure F0 / Local Open-Source / User WAV-MP3)
  ├── Future V1.5 Animation Provider Interfaces (animation_providers.py)
  ├── SQLite Project & Job Store + Optional Supabase Sync (metadata only, 0 video blobs)
  └── Mode & Authorization Gate
        ├── DEMO MODE (Default): Mock execution, isolated workspaces, 0 AI calls
        └── PRODUCTION MODE (Opt-in + Operator SHA-256 Auth): GitHub Actions dispatch
```

---

## 2. What Is Working, What Is Mocked, and What Requires External Credentials / Approval

| Capability | Status in V1.4.1 | Notes |
|---|---|---|
| Universal prompt creation & 11-category auto-detection | **Working (Offline)** | Tested on Amul, D-Mart, Cloud Kitchen, Indian Startup, Fictional Tea Stall, and Nokia. |
| 17-dimension Research Studio & evidence classification | **Working (Offline)** | Zero fabricated figures/quotes; fictional & hypothetical stories prominently labeled. |
| Dynamic isolated episode packs (`dashboard/data/projects/<id>/episode_pack.json`) | **Working & Validated** | Validated directly against `engine.documentary.validate_v13_episode()`. Never falls back to Nokia. |
| Script Studio, Storyboard Studio, Project Library (Duplicate/Archive), Export Centre | **Working (Offline)** | Zero AI calls when editing/saving; 10 export items + Section 18 output checklist. |
| Provider A — Gemini TTS (`Achird`) | **Preserved / Mocked in Dev** | Zero live TTS requests made in V1.4.1 testing; live synthesis requires `GEMINI_API_KEY` in GitHub Actions / local `.env`. |
| Provider B — Azure Neural TTS (F0 Free Tier) | **Interface Ready / Mocked** | SSML Hinglish builder ready; requires `AZURE_SPEECH_KEY` & `AZURE_SPEECH_REGION` (F0 tier only). |
| Provider C — Local Open-Source TTS (AI4Bharat Indic Parler-TTS) | **Evaluated / Approval-Gated** | Apache-2.0 candidate documented (~3.5 GB download, 8+ GB VRAM GPU recommended). **No weights downloaded without approval.** |
| Provider D — User-Uploaded Narration (WAV/MP3) | **Working (Offline)** | Validates format, sample rate, duration & rejects silent audio; saves in project folder. |
| V1.5 Cinematic Animation Engine (ComfyUI / Blender / I2V) | **Interface Ready / Coming Soon** | Modular contracts prepared; styles 3–6 labeled *Coming Soon*; Nokia stays on V1.3.1 renderer. |
| Streamlit Community Cloud Deployment | **Prepared (Not Yet Deployed)** | `requirements.txt`, `.streamlit/config.toml`, secrets template & guide ready; live HTTPS URL must be verified after publishing. |

---

## 3. Local Windows Launch Command (DEMO Mode)

```powershell
.\start_dashboard.ps1
# or directly:
.\.venv\Scripts\streamlit.exe run dashboard/app.py
```

See [docs/STREAMLIT_CLOUD_DEPLOYMENT.md](STREAMLIT_CLOUD_DEPLOYMENT.md) for secure HTTPS deployment to Streamlit Community Cloud, operator authentication setup, and server-side secrets configuration.

---

## 4. Automated Test Results (Offline, Zero API Calls)

- **V1.4.1 Dashboard Suite (`dashboard/tests/test_dashboard.py`)**: **11 / 11 PASSED**
  - Real Streamlit `AppTest` startup & navigation across all 10 V1.4.1 pages
  - Multi-topic dynamic creation & `validate_v13_episode()` verification across **Amul**, **D-Mart**, **Cloud Kitchen**, **Indian Startup**, and **Fictional Tea Stall**
  - Research Studio 17-dimension editing, HTTPS source validation & Gate 1 approval
  - Multi-provider TTS (Gemini, Azure F0 SSML, AI4Bharat Indic Parler-TTS evaluation, WAV upload quality + silent-audio rejection, robotic voice blocklist)
  - Project isolation, duplicate/archive, Pause/Resume/Retry/Cancel, duplicate/overlap submission protection, Section 18 output validation, operator auth, Export Centre ZIP, and secret redaction (GitHub, Gemini, Azure, Supabase)
- **Existing V1.0–V1.3.1 Engine Suite (`tests/`)**: **54 / 54 PASSED** (zero regressions; Nokia untouched)

---

## 5. V1.4.1 Dashboard Screenshots

| Module | Preview |
|---|---|
| **Home Dashboard (Dark)** | ![Home Dark](screenshots/01_home_dark.png) |
| **Home Dashboard (Light Theme)** | ![Home Light](screenshots/11_home_light_theme.png) |
| **Create Video (Universal Prompt & 11 Categories)** | ![Create Video](screenshots/02_create_video_universal.png) |
| **Research Studio (17 Dimensions & Evidence)** | ![Research Studio](screenshots/03_research_studio.png) |
| **Script Studio** | ![Script Studio](screenshots/04_script_studio.png) |
| **Storyboard Studio (Dynamic Cast & V1.5 Contracts)** | ![Storyboard Studio](screenshots/05_storyboard_studio.png) |
| **Voice Studio (Multi-Provider TTS & Upload)** | ![Voice Studio](screenshots/06_voice_studio_multiprovider.png) |
| **Production Centre (Pause/Resume/Retry/Cancel)** | ![Production Centre](screenshots/07_production_centre.png) |
| **Project Library (Duplicate & Archive)** | ![Project Library](screenshots/08_project_library.png) |
| **Export Centre & Output Validation** | ![Export Centre](screenshots/09_export_centre.png) |
| **Settings, Quota, V1.5 Animation & Cloud** | ![Settings](screenshots/10_settings_security.png) |
