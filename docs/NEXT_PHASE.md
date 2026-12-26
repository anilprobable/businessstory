# BusinessStory AI Studio — Current Status & Next Phase Roadmap

## V1.3.1 — Quota-Aware Production & Automatic Recovery (Active on `dev` for Nokia)
- **Diagnosis of Run `51836596319`:** Completed Chapters 1–5 and hit Gemini TTS Free Tier HTTP 429 (`RESOURCE_EXHAUSTED`, 10 RPD) on Chapter 6.
- **V1.3.1 Safeguards Deployed on `dev`:**
  1. **5 Independent Stages (`engine/documentary.py`)**: Research/Evidence → Screenplay/Planning → Quota-Aware Narration (`Achird`) → Remotion 2D Rendering → Final Assembly/QC/ZIP.
  2. **Quota Budget & Smart 429 Classifier (`engine/quota.py`)**: Defaults to `MAX_NEW_TTS_REQUESTS_PER_RUN=5`, `ENABLE_PAID_API=false`, `ENABLE_ROBOTIC_FALLBACK=false`, `RESUME_ENABLED=true`.
  3. **Guaranteed Persistence (`engine/recovery.py` + `full_documentary.yml`)**: Mirrors verified WAVs/MP4s/hashes into `cache/v1_3/` and `<out>/recovery_state/` with `if: always()` upload and daily scheduled resume (`08:30 UTC / 14:00 IST`).
  4. **10–15 Min Pacing Verification**: Nokia documentary (`episodes/nokia_v13_documentary.json`) stays fully preserved and untouched.

---

## V1.4.1 — Universal No-Code Video Creator Dashboard (On `feature/v1.4-creator-dashboard`)
- **Universal Prompt-Based Creation:** Any company, business idea, industry analysis, comparison, startup journey, or fictional entrepreneurial story (11 auto-detected/selectable categories; no forced downfall; zero Nokia fallback for custom topics).
- **10 No-Code Studio Pages:** Home, Create Video, Research Studio (17 dimensions + timeline + source verification), Script Studio, Storyboard Studio, Multi-Provider Voice Studio, Production Centre (Pause/Resume/Retry/Cancel + V1.3.1 recovery), Project Library (Duplicate/Archive), Export Centre (10 deliverables + Section 18 Output Validation), and Settings.
- **Dynamic Production-Compatible Episode Generation:** Writes isolated per-project workspaces (`dashboard/data/projects/<project_id>/episode_pack.json`) validated directly against `engine.documentary.validate_v13_episode()`.
- **Multi-Provider TTS Architecture:** Provider A (Gemini TTS `Achird`), Provider B (optional Azure Neural TTS F0 scaffold), Provider C (AI4Bharat Indic Parler-TTS Apache-2.0 evaluation — approval required before downloading weights), Provider D (user-uploaded WAV/MP3 validator).
- **Secure Online Deployment Ready:** `requirements.txt`, `requirements-dashboard.txt`, `.streamlit/config.toml`, `.streamlit/secrets.toml.example`, and `docs/STREAMLIT_CLOUD_DEPLOYMENT.md`.

---

## Pending Approvals & V1.5 Roadmap (Do Not Start Without Operator Approval)
1. **Manual Review of Nokia V1.3.1 Full Documentary** once Chapters 6–10 complete on `dev`.
2. **Merge Approval** for `feature/v1.4-creator-dashboard` into `dev` and live Streamlit Community Cloud URL verification.
3. **Optional Provider Setup:** Supply Azure Speech F0 credentials (if desired) or approve hardware & ~3.5 GB weight download for local Apache-2.0 **AI4Bharat Indic Parler-TTS**.
4. **V1.5 Cinematic AI Animation Engine:** Activate modular ComfyUI + open-weight image generation + reference-image character consistency + optional Blender 2D/I2V providers (interfaces prepared in `dashboard/services/animation_providers.py`; zero large models downloaded in V1.4.1).
