# BusinessStory AI Studio V1.5 — Semi-Realistic Cinematic 2D Animation Engine

An automated, modular, hardware-aware **semi-realistic cinematic 2D hybrid animation engine** designed to turn any business story into a prestige animated documentary (1920×1080, 16:9, 30 FPS) rather than an animated PowerPoint slideshow.

---

## 1. Hardware & Environment Assessment (Measured Locally)

| Resource | Detected Value | Implication |
|---|---|---|
| **CPU** | Intel Core i5-8365U (4 cores / 8 threads @ 1.60 GHz) | Suitable for Remotion + FFmpeg 1080p30 composition & layered 2.5D/2D rendering |
| **System RAM** | 7.82 GB | Insufficient for heavy local 16–32 GB diffusion/I2V inference |
| **GPU / VRAM** | Intel UHD Graphics 620 (Integrated; **no CUDA/NVIDIA GPU**) | Local CUDA diffusion & I2V models cannot run locally |
| **Free Disk (C:)** | 4.42 GB | Strictly prohibits downloading 6–28 GB local model checkpoints on drive C: |
| **Installed Tools** | Python 3.14.3, Node.js, npm, Remotion 4.0.290, FFmpeg 9.1, FFprobe 9.1 | **Active now** for full 1080p30 hybrid rendering & QC |
| **Not Installed** | Blender, Godot, ComfyUI, CUDA | Deferred until hardware & explicit approval |
| **Selected Profile** | `CPU_ONLY` | Decouples illustrated asset generation from CPU-native Remotion + FFmpeg compositing |

---

## 2. Recommended Model & Tool Evaluation (Approval-Gated)

No large AI models were downloaded during V1.5 development. All external weights require explicit operator approval and adequate GPU/disk resources:

| Category | Model / Tool | Download Size | Min / Rec VRAM | System RAM | Disk Needed | Expected Inference | Commercial License | OS | CPU / Low-VRAM Alternative | Status |
|---|---|---:|---:|---:|---:|---|---|---|---|---|
| **Compositor & 2.5D/2D Engine** | Remotion 4.0 + FFmpeg 9.1 | 0 GB (installed) | 0 GB | 4 GB | 0.5 GB | 1.5–4 min / 60s 1080p30 on CPU | Remotion terms + FFmpeg LGPL/GPL | Win/Linux/macOS | Native CPU (active now) | **Implemented & Tested** |
| **Local Image Gen (Primary)** | ComfyUI + SDXL Base 1.0 (FP16/GGUF) | 6.9 GB | 6 / 12 GB | 16 GB | 15 GB | 8–18s / frame on 12GB GPU | CreativeML Open RAIL++-M (Commercial OK) | Win/Linux | Pre-generated cached assets on CPU; FP8/NF4 on 6–8GB GPU | **Pending Hardware & Approval** |
| **Local Image Gen (High Quality)** | FLUX.1-schnell (Apache-2.0) | 12.0 GB | 8 / 16 GB | 24 GB | 25 GB | 10–25s / frame (4-step) | Apache-2.0 (Commercial OK; avoid non-commercial FLUX.1-dev) | Win/Linux | GGUF Q4 on 8GB VRAM | **Pending Hardware & Approval** |
| **Character Consistency** | IP-Adapter Plus / FaceID v2 + ControlNet OpenPose/Depth | 4.2 GB | 8 / 12 GB | 16 GB | 10 GB | +2–4s / frame | Apache-2.0 (verify InsightFace commercial terms for FaceID) | Win/Linux | Multi-view Character Reference Sheet + style lock | **Pending Hardware & Approval** |
| **Segmentation & Depth Layering** | Depth Anything V2 Small + BiRefNet (ONNX) | 0.6 GB | 0 / 4 GB | 8 GB | 2 GB | 1–3s / frame on CPU | Apache-2.0 + MIT | Win/Linux | CPU ONNX runtime | **Pending Approval** |
| **2D Character Rigging** | Remotion Articulated Layers + Optional Blender 4.x | 0.35 GB (optional) | 0 / 4 GB | 8 GB | 1.5 GB | Real-time in Remotion | GPLv3 (Blender outputs commercially usable) | Win/Linux/macOS | Remotion CPU layers active now | **Implemented & Tested (Remotion)** |
| **Selective AI I2V (Engine C)** | Wan 2.1 I2V (1.3B / 14B Q4 GGUF) | 11.5 GB | 12 / 24 GB | 32 GB | 28 GB | 45–150s / 4–5s clip on 24GB GPU | Apache-2.0 (Commercial OK) | Win/Linux (CUDA) | Auto-routes to Engine A/B on CPU hosts | **Pending Hardware & Approval** |

---

## 3. Hybrid Animation Architecture (`engine/v15/` + `remotion/src/v15/`)

- **Engine A — Cinematic Layered 2.5D Animation (~60% target, Active Now):** Semi-realistic illustrated plates separated into multi-plane background, midground, and foreground depth layers with parallax, 7 cinematic camera movements (`slow_pan`, `tracking_shot`, `push_in`, `pull_out`, `tilt`, `layered_parallax`, `focus_transition`), rack-focus simulation, volumetric sunbeams, drifting haze, animated lathe cutting sparks, dust motes, tungsten flicker, and metallic specular glint.
- **Engine B — Articulated 2D Character & Interaction Motion (~30% target, Active Now):** Natural eased human breathing, micro-posture sway, facial expression progression across scenes, authentic 5-finger character-object interactions (vernier caliper, ledger & pen, lathe handwheel, finished machined bushing, stamped purchase order, dispatch clipboard), and character-to-character staging (over-the-shoulder pitch, buyer inspection reaction, workshop teamwork).
- **Engine C — Selective AI Image-to-Video (~10% target, Pending Hardware & Approval):** Interface and routing prepared in `engine/v15/visual_director.py` and `engine/v15/hybrid_engines.py`; automatically routes cleanly to Engine A/B on CPU-only machines without launching paid cloud GPUs.

### Module Structure
```text
engine/v15/
├── hardware.py           # Real CPU/RAM/GPU/disk/tool inspection & profile selection
├── models_catalog.py     # Structured model evaluation & minimum stack recommender
├── schemas.py            # CharacterBible, SceneBible, StoryboardShot, AudioDesignCue, V15ProjectConfig
├── character_engine.py   # Dynamic story-specific Character Bible (10 expressions, 8 poses/views, SHA-256 continuity hash)
├── environment_engine.py # 19 business environment types & Scene Bible continuity rules
├── camera_system.py      # 8 framing angles + 7 movements; blocks repetitive identical zooms
├── visual_director.py    # AI Visual Director (4-8s shots, 21 attributes, hybrid routing)
├── business_visuals.py   # Activity-based business model visualization (15 mechanics, zero invented numbers)
├── hybrid_engines.py     # Hybrid A/B/C status, content-hash scene cache & original FFmpeg ambient soundscape
├── quality_control.py    # Continuity QC + real FFprobe & FFmpeg blackdetect MP4 verification
├── project_store.py      # Isolated per-project workspace & single-scene invalidation/recovery
├── streamlit_bridge.py   # Documented JSON/Python integration contract for Streamlit V1.4.1
└── prototype_builder.py  # Orchestrates & validates the 60-second 1080p30 prototype

remotion/src/v15/
├── types.ts              # V1.5 composition & shot schemas
├── CinematicCamera.tsx   # Multi-plane 2.5D parallax, camera curves, focus rack & organic breathing
├── AtmosphericFX.tsx     # Volumetric sunlight, morning mist, lathe sparks, dust motes, tungsten flicker & glint
└── V15CinematicPrototype.tsx # Full 60s prototype + single-scene composition
```

---

## 4. Original 60-Second Prototype — *Small-Town Workshop: First Breakthrough*

**Content Classification:** *Illustrative fictional business story* (zero reuse of Nokia documentary assets or Gemini TTS quota).

### Master Character Reference Sheet — Rohan Verma
Consistent 29-year-old small-town Indian precision-manufacturing entrepreneur (front, three-quarter, side profile + 4 expressive close-up portraits):

![Rohan Verma Character Reference Sheet](v15_prototype/character_reference_rohan.jpg)

### 8-Scene Storyboard (Exact 60.0s · 1920×1080 · 30 FPS)

| Scene | Timing | Framing & Camera | Emotional Beat & Interaction | Preview |
|---|---|---|---|---|
| **Scene 1** (`s01_morning_town`) | 0–7s (7s) | Wide Establishing · Slow Pan | Golden sunrise Indian industrial lane, commuters, chai steam, Rohan opening his workshop | ![Scene 1](v15_prototype/scene_01_morning_town.jpg) |
| **Scene 2** (`s02_workshop_craft`) | 7–15s (8s) | Medium Shot · Tracking Shot | Rohan measuring a brass cylinder on his benchtop lathe with a vernier caliper | ![Scene 2](v15_prototype/scene_02_workshop_craft.jpg) |
| **Scene 3** (`s03_financial_pressure`) | 15–22s (7s) | Close-Up · Push-In | Late-evening tungsten lamp over red ledger, bills & calculator — deep financial worry | ![Scene 3](v15_prototype/scene_03_financial_pressure.jpg) |
| **Scene 4** (`s04_customer_pitch`) | 22–30s (8s) | Over-the-Shoulder · Layered Parallax | Rohan earnestly pitching machined samples to distributor Vikram Mehta | ![Scene 4](v15_prototype/scene_04_customer_pitch.jpg) |
| **Scene 5** (`s05_process_upgrade`) | 30–38s (8s) | Low-Angle · Tilt | Precision lathe upgrade with bright animated orange cutting sparks | ![Scene 5](v15_prototype/scene_05_process_upgrade.jpg) |
| **Scene 6** (`s06_product_inspection`) | 38–45s (7s) | Extreme Close-Up · Focus Transition | Vikram inspecting gleaming finished part with impressed smile; Rohan reacting | ![Scene 6](v15_prototype/scene_06_product_inspection.jpg) |
| **Scene 7** (`s07_first_order`) | 45–53s (8s) | Medium Shot · Push-In | Golden-hour relief holding the stamped first commercial purchase order | ![Scene 7](v15_prototype/scene_07_first_order.jpg) |
| **Scene 8** (`s08_thriving_workshop`) | 53–60s (7s) | High-Angle · Pull-Out | Thriving sunlit workshop with Rohan & technician Arjun packing bulk orders | ![Scene 8](v15_prototype/scene_08_thriving_workshop.jpg) |

---

## 5. Rendering & CLI Instructions (Zero Paid APIs, Zero Gemini Quota)

```powershell
# 1. Inspect local hardware, installed tools & recommended minimum stack
python studio_v15.py assess

# 2. Prepare Character Bible, Scene Bible & 8-shot Storyboard in isolated project store
python studio_v15.py prepare-prototype --assets docs/v15_prototype

# 3. Render 60s 1920x1080 30fps MP4 + individual scene clips + FFprobe/blackdetect QC
python studio_v15.py render-prototype --assets docs/v15_prototype

# 4. Run full automated V1.5 + existing V1.0-V1.3.1 test suites
python -m unittest discover -s tests -v
```

Generated MP4 videos are stored outside Git under `output/v15_projects/v15_proto_rohan_manufacturing/` (`final_video/v15_smalltown_entrepreneur_prototype_60s_1080p.mp4` and `rendered_scenes/s01..s08.mp4`).

---

## 6. Streamlit Creator Dashboard V1.4.1 Integration Guide

`engine/v15/streamlit_bridge.py` exposes a clean, non-breaking contract (`python studio_v15.py bridge-schema`) ready for future wiring into the Streamlit dashboard without modifying `feature/v1.4-creator-dashboard`:
- **Animation Style Option:** `Semi-Realistic Cinematic 2D — V1.5` (`semi_realistic_cinematic_2d_v15`)
- **Quality Profiles:** `fast_preview`, `standard_cinematic`, `high_quality_cinematic`
- **Supported Actions:** `create_v15_storyboard`, `preview_character_bible`, `approve_character`, `preview_environment_backgrounds`, `preview_storyboard_scenes`, `regenerate_single_scene`, `approve_voice_profile`, `render_60s_preview`, `render_full_production_after_approval`, `pause_and_resume_scene_recovery`, `export_final_mp4`.

---

## 7. Honest Status Matrix, Known Limitations & Next Steps

| Capability | Status |
|---|---|
| Hardware/environment assessment & model evaluation | **Implemented and tested** |
| Character Bible, Scene Bible, AI Visual Director, Camera System, Business Visuals, Project Store & Recovery | **Implemented and tested** |
| Original 60s 1920×1080 30fps cinematic MP4 prototype + 8 individual scene previews + FFprobe/blackdetect QC | **Implemented, rendered & visually validated** |
| Original procedural ambient soundscape (zero copyrighted music, zero TTS quota) | **Implemented and tested** |
| Local ComfyUI + SDXL / FLUX + IP-Adapter automated asset generation | **Pending hardware (CUDA 8–16GB VRAM + 25GB disk) & approval** |
| Local Depth Anything V2 + BiRefNet automatic foreground/background slicing | **Pending model download approval (~0.6 GB)** |
| Engine C local AI Image-to-Video (Wan 2.1 I2V) | **Pending hardware (12–24GB VRAM + 28GB disk) & approval** |
| Full 10–15 min V1.5 documentary production & merging into `dev` | **Pending user review & approval of the 60s prototype** |
