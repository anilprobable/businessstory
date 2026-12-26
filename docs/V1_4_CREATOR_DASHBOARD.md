# BusinessStory AI Studio V1.4 — No-Code AI Video Creator Dashboard

A lightweight, non-technical **Streamlit control plane** for BusinessStory AI Studio that lets creators plan, edit, approve, monitor, recover, and download 10–15 minute cinematic 2D Hinglish business documentaries without touching GitHub, Python, PowerShell, or API keys.

---

## 1. Architecture Overview

V1.4 strictly separates the **Creator Control Plane (Streamlit)** from the **Heavy Media Production Engine (V1.3.1 Remotion + FFmpeg + Gemini TTS on GitHub Actions)**.

```
Non-Technical Creator (Browser)
        │
        ▼
Streamlit Creator Dashboard (dashboard/app.py)
  ├── Theme & Responsive UI (Dark / Light)
  ├── 10 Workspace Modules (Home → Settings)
  ├── Validation & Security Layer (No shell injection, No paid API, No robotic voices)
  ├── SQLite Project & Job Repository (Metadata only — zero video blobs in DB)
  ├── Optional Supabase Sync Adapter (Future multi-user persistence)
  └── Control-Plane Mode Switch
        ├── DEMO MODE (Default): MockBackendService + real Nokia V1.3.1 artifacts (0 API calls)
        └── PRODUCTION MODE (Opt-in + Operator Auth): GitHub REST API → full_documentary.yml (V1.3.1)
```

### Core Architectural Safeguards
- **Zero Heavy Rendering in Streamlit:** Remotion rendering and FFmpeg video assembly remain on the V1.3.1 engine / GitHub Actions.
- **Zero-Paid-API Default (`$0.00`):** `ENABLE_PAID_API=false` is enforced across configuration, validation, and UI.
- **Approved Voice Lock:** Only approved natural male Indian Hinglish narrator `Achird` (`gemini-2.5-flash-preview-tts`) is allowed; robotic/system fallbacks (`eSpeak`, `pyttsx3`, Windows SAPI5, silent audio) are permanently blocked.
- **No Permanent Presenter:** Scene Studio enforces episode-specific dynamic casts derived from each company's historical eras.
- **Two Strict Modes:**
  - `DEMO MODE` (default): Uses real `episodes/nokia_v13_documentary.json` data, V1.3.1 Nokia recovery checkpoints, and authentic Nokia preview renders. Cannot trigger real workflows or consume Gemini TTS quota.
  - `PRODUCTION MODE` (disabled by default): Requires explicit server-side opt-in (`allow_production_dispatch = true`), a least-privilege GitHub token, operator SHA-256 passphrase sign-in, and manual user confirmation before dispatching workflows.

---

## 2. Application Structure

```text
dashboard/
├── app.py                              # Main Streamlit entry point
├── config/
│   ├── settings.py                     # Server-side config & secret loader (DEMO default)
│   └── dashboard.toml.example          # Non-secret studio configuration template
├── models/
│   └── schemas.py                      # Typed domain models, 11 production states, 10 stages
├── repositories/
│   ├── sqlite_repo.py                  # Local SQLite store (projects, jobs, idempotency, audit)
│   └── supabase_repo.py                # Optional Supabase PostgREST sync adapter
├── services/
│   ├── auth_service.py                 # Operator SHA-256 auth & private artifact authorization
│   ├── validation_service.py           # Form/workflow sanitization & shell-injection prevention
│   ├── quota_service.py                # Confirmed vs estimated quota, IST retry, 2–3 min batching planner
│   ├── github_service.py               # GitHub Actions REST client (blocked in DEMO mode)
│   ├── mock_backend.py                 # Deterministic zero-quota DEMO workflow simulator
│   ├── artifact_service.py             # Local media discovery + SRT/Screenplay/ZIP builder
│   ├── project_service.py              # Orchestration facade + duplicate submission guard
│   └── logging_service.py              # Secret-scrubbing troubleshooting logger
├── components/
│   ├── theme.py                        # Dark & Light CSS studio themes & semantic badges
│   └── layout.py                       # 10-module sidebar, demo banners, troubleshooting drawer
├── pages/                              # All 10 creator workspace modules
│   ├── home.py
│   ├── create_video.py
│   ├── my_projects.py
│   ├── story_editor.py
│   ├── voice_studio.py
│   ├── scene_studio.py
│   ├── production_tracker.py
│   ├── video_library.py
│   ├── quota_cost.py
│   └── settings.py
├── assets/nokia_previews/              # Optimized V1.2/V1.3 Nokia 2D preview artwork
├── mock_data/nokia_seed.py             # Real Nokia V1.3.1 pack loader + labeled demo projects
└── tests/test_dashboard.py             # 12 offline automated tests (incl. Streamlit AppTest)
```

---

## 3. Windows Local Quick Start (DEMO Mode)

### Option A — One-Click Windows Launch
Double-click `start_dashboard.bat` or run in PowerShell:

```powershell
.\start_dashboard.ps1
```

### Option B — Manual Installation & Startup
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dashboard.txt
.\.venv\Scripts\streamlit.exe run dashboard/app.py
```

Open `http://localhost:8501` in your browser. By default the dashboard starts in **DEMO MODE** (`BUSINESSSTORY_DASHBOARD_MODE=DEMO`) with zero external API calls.

---

## 4. Streamlit Community Cloud Deployment Guide

1. Push the branch containing the dashboard (`feature/v1.4-creator-dashboard`, or `dev` once approved and merged) to GitHub.
2. Open [Streamlit Community Cloud](https://share.streamlit.io/) and click **New app**.
3. Configure:
   - **Repository:** `anilprobable/businessstory`
   - **Branch:** `feature/v1.4-creator-dashboard` (or `dev` after merge)
   - **Main file path:** `dashboard/app.py`
   - **Python version:** `3.12`
4. Ensure `requirements-dashboard.txt` dependencies are installed (if deploying directly on Streamlit Cloud, either point requirements to `requirements-dashboard.txt` or copy its 5 lightweight packages into `requirements.txt` at deploy time).
5. Under **App Settings → Secrets**, paste the template from `.streamlit/secrets.toml.example`. Keep `app_mode = "DEMO"` until you are ready to enable controlled Production Mode.

---

## 5. Secure Secrets & Production Integration Guide

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` (gitignored; **never commit secrets**):

```toml
[dashboard]
app_mode = "PRODUCTION"
allow_production_dispatch = true
operator_passphrase_sha256 = "<sha256-hex-of-strong-passphrase>"
enable_paid_api = false
enable_robotic_fallback = false

[github]
repo_owner = "anilprobable"
repo_name = "businessstory"
target_branch = "dev"
workflow_file = "full_documentary.yml"
token = "<least-privilege-fine-grained-pat>"

[supabase]
url = ""
anon_key = ""
```

### Least-Privilege GitHub Fine-Grained PAT Scopes
When creating a GitHub Personal Access Token for `PRODUCTION` mode, restrict it to **only** `anilprobable/businessstory` with:
- **Actions:** Read and write (required to inspect runs and trigger `workflow_dispatch` on `full_documentary.yml`)
- **Contents:** Read-only
- No admin, billing, repo deletion, or org-wide permissions.

### Generating the Operator Passphrase Hash
```powershell
python -c "import hashlib; print(hashlib.sha256(b'your-strong-passphrase').hexdigest())"
```

---

## 6. Automated Test Results (Offline, Zero API Calls)

All tests execute strictly offline with zero Gemini TTS requests and zero Remotion renders:

- **V1.4 Creator Dashboard Suite (`dashboard/tests/test_dashboard.py`)**: **12 / 12 PASSED**
  - Real Streamlit `AppTest` startup and full navigation across all 10 sidebar modules
  - Project creation without forced downfall
  - Form & workflow parameter sanitization (shell injection, path traversal, robotic voice, paid API, unsupported resolution)
  - Hinglish screenplay editing & chapter reordering with network calls asserted forbidden
  - Mock V1.3.1 workflow simulation reusing cached Nokia Chapters 1–5
  - All 11 production states & 10 pipeline stages verified
  - Checkpoint recovery restore & forced regeneration extra confirmation guard
  - Quota telemetry (confirmed vs estimated, IST retry, `$0.00` paid spend, future 2–3 min batching planner)
  - Duplicate idempotency & overlapping active job prevention
  - Authorization enforcement (DEMO lock + Production operator SHA-256 login)
  - Download Centre 10 deliverables, ZIP bundle contents, and private artifact auth guard
  - Secret redaction across config `repr`, safe summary, and logger
- **Existing V1.0–V1.3.1 Engine Suite (`tests/`)**: **54 / 54 PASSED** (zero regressions)

Run both suites locally:
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s dashboard/tests -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## 7. Screenshots of All Major Pages

| Module | Preview |
|---|---|
| **Home Dashboard (Dark)** | ![Home Dark](screenshots/01_home_dark.png) |
| **Home Dashboard (Light Theme)** | ![Home Light](screenshots/11_home_light_theme.png) |
| **Create Video Wizard** | ![Create Video](screenshots/02_create_video_wizard.png) |
| **My Projects** | ![My Projects](screenshots/03_my_projects.png) |
| **Story Editor (Hinglish)** | ![Story Editor](screenshots/04_story_editor.png) |
| **Voice Studio (Achird Lock)** | ![Voice Studio](screenshots/05_voice_studio.png) |
| **Scene Studio (2D Storyboard)** | ![Scene Studio](screenshots/06_scene_studio.png) |
| **Production Tracker & V1.3.1 Recovery** | ![Production Tracker](screenshots/07_production_tracker_recovery.png) |
| **Video Library & Download Centre** | ![Video Library](screenshots/08_video_library_download_centre.png) |
| **Quota & Cost Dashboard** | ![Quota and Cost](screenshots/09_quota_and_cost.png) |
| **Settings & Security** | ![Settings](screenshots/10_settings_security.png) |

---

## 8. Known Limitations & Future Compatibility

### Current V1.4 Limitations
1. **Live Gemini Remaining Quota:** Google AI Studio does not expose a public REST endpoint for remaining free-tier daily TTS quota; Quota & Cost transparently labels recorded usage vs estimated remaining allowance.
2. **Large Media Files Outside Git & SQLite:** Generated `.mp4` and `.wav` files are intentionally excluded from Git and SQLite. Local files under `output/` and `cache/v1_3/` are auto-detected for playback and download; remote GitHub Actions artifacts require authenticated `PRODUCTION` mode access.
3. **Ephemeral Local SQLite on Streamlit Cloud:** Local SQLite resets on Streamlit Community Cloud container restarts; configure optional Supabase credentials (`[supabase]`) for durable cloud metadata persistence.
4. **Narration Batching:** The 2–3 minute audio block planner in Quota & Cost is read-only architecture readiness; the V1.3.1 per-chapter narration engine is intentionally untouched in V1.4.

### Future Compatibility (V1.5+)
Data models and adapters already carry clean extension seams (`channel_profile`, `owner_id`, `narration_batching_strategy`, `OptionalSupabaseSyncAdapter`, and `publish_enabled: false`) to support multi-user access, multiple YouTube channels, educational/cartoon storytelling formats, scheduled queues, optional n8n webhooks, additional approved neural voices, and human-approved publishing — while keeping this repository completely independent from MarketSense India.
