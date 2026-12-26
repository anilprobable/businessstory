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
