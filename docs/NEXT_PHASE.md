# V1.3.1 — Quota-Aware Production & Automatic Recovery Status

## Diagnosis of Run `51836596319`
- Completed Chapters 1–5 and hit Gemini TTS Free Tier HTTP 429 (`RESOURCE_EXHAUSTED`, 10 RPD) on Chapter 6.
- **Recovery Audit:** Chapters 1–5 WAV and MP4 files from run `51836596319` are **not recoverable** because `actions/cache@v4` skipped its post-save step on job failure and `upload-artifact@v4` only captured `output/nokia_v13_documentary/` (`9,130` bytes of metadata/logs, without `cache/v1_3/`).
- **CI Fix (`51836233717`):** `.github/workflows/ci.yml` lacked `ffmpeg` on `ubuntu-latest`, causing FFprobe/FFmpeg unit tests to fail. Fixed in V1.3.1.

## V1.3.1 Improvements Deployed
1. **5 Independent Stages (`engine/documentary.py`)**: Research/Evidence → Screenplay/Planning → Quota-Aware Narration (`Achird`) → Remotion 2D Rendering → Final Assembly/QC/ZIP.
2. **Quota Budget & Smart 429 Classifier (`engine/quota.py`)**: Defaults to `MAX_NEW_TTS_REQUESTS_PER_RUN=5`, `ENABLE_PAID_API=false`, `ENABLE_ROBOTIC_FALLBACK=false`, `RESUME_ENABLED=true`. Immediately halts on daily 429 (no retry waste), sets `status=PAUSED_QUOTA`, and records earliest retry time in UTC & IST.
3. **Guaranteed Persistence (`engine/recovery.py` + `full_documentary.yml`)**: Mirrors verified WAVs/MP4s/hashes into both `cache/v1_3/` and `<out>/recovery_state/`, uses explicit `actions/cache/save@v4` + `actions/upload-artifact@v4` with `if: always()`, auto-recovers previous run artifacts, and includes a concurrency-guarded daily scheduled resume (`08:30 UTC / 14:00 IST`) that exits early with 0 API calls once `READY_FOR_MANUAL_REVIEW` is reached.
4. **10–15 Min Pacing Verification**: Expanded source-grounded business analysis across Chapters 2, 3, 4, 6, 8, and 9 (`episodes/nokia_v13_documentary.json`) so measured `Achird` runtime lands squarely inside 10–15 minutes (`600–900s`) without filler or artificial slowing.

## V1.5 — Semi-Realistic Cinematic 2D Animation Engine (Isolated on `feature/v1.5-cinematic-animation`)
- Implemented modular `engine/v15/` (hardware inspector, model catalog, Character Bible, Scene Bible, AI Visual Director, 15-mode Cinematic Camera System, activity-based Business Model Visuals, Hybrid Engines A/B/C, isolated project store with single-scene recovery, continuity + FFprobe QC, and Streamlit integration bridge) plus `remotion/src/v15/` hybrid 2.5D compositor.
- Built and validated an original 60-second 1920×1080 30fps fictional Indian small-town manufacturing entrepreneur prototype (`docs/V1_5_CINEMATIC_ANIMATION_ENGINE.md`) with zero Gemini TTS quota usage and zero paid APIs.
- **Pending Approvals:** User review of the 60-second prototype before any full 10–15 minute V1.5 documentary production, branch merge, or optional GPU/model downloads (Depth Anything V2, ComfyUI+SDXL, Wan 2.1 I2V).
