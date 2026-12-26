# Secure Online Deployment Guide — Streamlit Community Cloud (V1.4.1)

> **Deployment Status Notice:** All deployment files, dependency manifests, Streamlit configuration, and secrets templates are prepared and verified locally. Live cloud deployment requires connecting your GitHub account on Streamlit Community Cloud and verifying the assigned HTTPS URL manually.

---

## 1. Architecture & Resource-Limit Safety

- **Streamlit Community Cloud hosts ONLY the lightweight control plane** (`dashboard/app.py`).
- **No heavy video rendering runs inside Streamlit:** Remotion rendering, FFmpeg assembly, and Gemini TTS synthesis execute strictly in **GitHub Actions** (`full_documentary.yml`) or an authorized local worker.
- **No local port forwarding:** Never expose your local Windows machine (`localhost:8501`) via public tunnels or router port forwarding.
- **HTTPS by default:** Streamlit Community Cloud serves all apps over managed HTTPS.

---

## 2. Files Prepared in Repository

| File | Purpose |
|---|---|
| `requirements.txt` | Automatically detected by Streamlit Community Cloud (includes `-r requirements-dashboard.txt`, 5 lightweight packages only). |
| `requirements-dashboard.txt` | Core control-plane dependencies (`streamlit`, `requests`, `PyYAML`, `Pillow`, `pandas`). |
| `.streamlit/config.toml` | Secure server settings (`headless=true`, `enableCORS=true`, `enableXsrfProtection=true`). |
| `.streamlit/secrets.toml.example` | Server-side secrets template (never commit real `.streamlit/secrets.toml`). |
| `dashboard/app.py` | Main Streamlit entry point. |

---

## 3. Step-by-Step Deployment to Streamlit Community Cloud

1. **Review & approve branch:** Confirm `feature/v1.4-creator-dashboard` (or merge into `dev` after manual review).
2. Open [https://share.streamlit.io](https://share.streamlit.io) and sign in with your GitHub account.
3. Click **Create app → Yup, I have an app**:
   - **Repository:** `anilprobable/businessstory`
   - **Branch:** `feature/v1.4-creator-dashboard` *(or `dev` once merged)*
   - **Main file path:** `dashboard/app.py`
   - **Advanced settings → Python version:** `3.12`
4. Open **App Settings → Secrets** and configure server-side secrets (start in safe `DEMO` mode first!):

```toml
[dashboard]
app_mode = "DEMO"
default_language = "Hinglish"
operator_passphrase_sha256 = "<paste-sha256-hash-here>"
allow_production_dispatch = false
enable_paid_api = false
enable_robotic_fallback = false
default_max_new_tts_requests = 5

[github]
repo_owner = "anilprobable"
repo_name = "businessstory"
target_branch = "dev"
workflow_file = "full_documentary.yml"
token = ""

[azure_tts]
speech_key = ""
region = ""

[supabase]
url = ""
anon_key = ""
```

5. Click **Deploy!** and wait for the build to finish.
6. **Verify your live HTTPS URL** manually in an incognito browser window:
   - Confirm `DEMO MODE` badge appears.
   - Confirm all 10 sidebar modules load without errors.
   - Confirm private controls stay locked until authorized.

---

## 4. Enabling Authorized Production Mode (Optional, After Review)

1. Generate a strong operator passphrase hash locally:
   ```powershell
   python -c "import hashlib; print(hashlib.sha256(b'your-strong-passphrase').hexdigest())"
   ```
2. Create a **Fine-Grained GitHub Personal Access Token** scoped **strictly** to `anilprobable/businessstory`:
   - **Actions:** Read and write
   - **Contents:** Read-only
   - No other repositories or account permissions.
3. Update Streamlit Cloud **Secrets**:
   - Set `app_mode = "PRODUCTION"`
   - Set `allow_production_dispatch = true`
   - Set `operator_passphrase_sha256 = "<hash>"`
   - Set `[github] token = "<fine-grained-pat>"`
4. *(Recommended for persistent cloud projects)* Configure free-tier `[supabase] url` and `anon_key`, since local SQLite resets on Streamlit Cloud container restarts.
5. Sign in via **Settings → Operator Sign-In** before dispatching any production run.
