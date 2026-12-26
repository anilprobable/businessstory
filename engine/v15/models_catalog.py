"""V1.5 Model & Creative Tool Evaluation Catalog (Section 13 & Phase E).

Documents exact download sizes, VRAM/RAM/disk requirements, inference times,
commercial-use licensing, OS compatibility, and CPU/low-VRAM alternatives.
Zero models are downloaded automatically; every large dependency is approval-gated.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ModelToolEvaluation:
    category: str
    name_version: str
    download_size_gb: float
    min_gpu_vram_gb: float
    recommended_gpu_vram_gb: float
    system_ram_gb: float
    disk_space_gb: float
    expected_inference_time: str
    commercial_license: str
    os_compatibility: str
    cpu_or_low_vram_alternative: str
    recommended_for_v15: bool
    status: str  # ACTIVE_INSTALLED | PENDING_HARDWARE_AND_APPROVAL | OPTIONAL_DEFERRED
    rationale: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


MODEL_AND_TOOL_CATALOG: tuple[ModelToolEvaluation, ...] = (
    ModelToolEvaluation(
        category="Final Video Compositing & Layered 2.5D / 2D Rigging",
        name_version="Remotion 4.0 + FFmpeg 9.1 (Existing Stack)",
        download_size_gb=0.0,
        min_gpu_vram_gb=0.0,
        recommended_gpu_vram_gb=0.0,
        system_ram_gb=4.0,
        disk_space_gb=0.5,
        expected_inference_time="1.5–4 min per 60s 1080p30 render on 4-core CPU",
        commercial_license="Remotion Free/Company license terms + FFmpeg LGPL/GPL",
        os_compatibility="Windows, Linux, macOS (CPU-native)",
        cpu_or_low_vram_alternative="Native CPU execution (active now).",
        recommended_for_v15=True,
        status="ACTIVE_INSTALLED",
        rationale="Minimum reliable compositor for layered 2.5D parallax, articulated 2D character overlays, cinematic cameras, lighting FX, and exact 30fps MP4 assembly.",
    ),
    ModelToolEvaluation(
        category="AI Image Generation (Primary Local Option)",
        name_version="ComfyUI + SDXL Base 1.0 (FP16 / GGUF)",
        download_size_gb=6.9,
        min_gpu_vram_gb=6.0,
        recommended_gpu_vram_gb=12.0,
        system_ram_gb=16.0,
        disk_space_gb=15.0,
        expected_inference_time="8–18s per 1344x768 illustration on RTX 3060 12GB (3–6 min on CPU)",
        commercial_license="CreativeML Open RAIL++-M (Commercial YouTube use permitted)",
        os_compatibility="Windows & Linux",
        cpu_or_low_vram_alternative="Pre-generated cached illustrations on CPU-only hosts; FP8/NF4 quantized checkpoints on 6–8GB VRAM GPUs.",
        recommended_for_v15=True,
        status="PENDING_HARDWARE_AND_APPROVAL",
        rationale="Best local balance of VRAM efficiency, ecosystem maturity (IP-Adapter + ControlNet), and semi-realistic painterly 2D illustration consistency.",
    ),
    ModelToolEvaluation(
        category="AI Image Generation (Higher Quality Option)",
        name_version="FLUX.1-schnell (Apache-2.0) / FLUX.1-dev",
        download_size_gb=12.0,
        min_gpu_vram_gb=8.0,
        recommended_gpu_vram_gb=16.0,
        system_ram_gb=24.0,
        disk_space_gb=25.0,
        expected_inference_time="10–25s per 1920x1080 frame on 16GB GPU (4-step schnell)",
        commercial_license="FLUX.1-schnell: Apache-2.0 (Commercial OK); FLUX.1-dev: Non-commercial license!",
        os_compatibility="Windows & Linux",
        cpu_or_low_vram_alternative="Q4_K_S GGUF quantization fits 8GB VRAM; not viable on 7.8GB RAM CPU-only laptop.",
        recommended_for_v15=True,
        status="PENDING_HARDWARE_AND_APPROVAL",
        rationale="Prefer Apache-2.0 FLUX.1-schnell strictly for commercial YouTube safety when a 12–16GB VRAM GPU worker is available.",
    ),
    ModelToolEvaluation(
        category="Character Consistency Conditioning",
        name_version="IP-Adapter FaceID Plus v2 + ControlNet OpenPose/Depth (SDXL)",
        download_size_gb=4.2,
        min_gpu_vram_gb=8.0,
        recommended_gpu_vram_gb=12.0,
        system_ram_gb=16.0,
        disk_space_gb=10.0,
        expected_inference_time="+2–4s overhead per image alongside SDXL",
        commercial_license="Apache-2.0 (verify InsightFace model commercial terms separately for FaceID; standard IP-Adapter Plus uses CLIP ViT-H MIT/Apache)",
        os_compatibility="Windows & Linux via ComfyUI",
        cpu_or_low_vram_alternative="Multi-view Character Reference Sheet + style/seed conditioning when GPU worker is absent.",
        recommended_for_v15=True,
        status="PENDING_HARDWARE_AND_APPROVAL",
        rationale="Enforces consistent face, hair, skin tone, clothing, and poses across 60–100 documentary shots once paired with a local/remote GPU worker.",
    ),
    ModelToolEvaluation(
        category="Image Segmentation & Depth Layering",
        name_version="Depth Anything V2 Small + BiRefNet / rembg (ONNX)",
        download_size_gb=0.6,
        min_gpu_vram_gb=0.0,
        recommended_gpu_vram_gb=4.0,
        system_ram_gb=8.0,
        disk_space_gb=2.0,
        expected_inference_time="1–3s per image on CPU (ONNX) / <0.3s on GPU",
        commercial_license="Apache-2.0 (Depth Anything V2 Small) + MIT (BiRefNet/rembg)",
        os_compatibility="Windows & Linux (CPU & GPU)",
        cpu_or_low_vram_alternative="Runs directly on CPU via ONNX Runtime; lightest tool to separate foreground characters from backgrounds for 2.5D parallax.",
        recommended_for_v15=True,
        status="PENDING_HARDWARE_AND_APPROVAL",
        rationale="Compact ~600 MB footprint enables automatic foreground/midground/background depth slicing even on modest hardware after approval.",
    ),
    ModelToolEvaluation(
        category="2D Character Animation & Rigging",
        name_version="Remotion Articulated 2D Layers + Optional Blender 4.x Grease Pencil / 2D Rig",
        download_size_gb=0.35,
        min_gpu_vram_gb=0.0,
        recommended_gpu_vram_gb=4.0,
        system_ram_gb=8.0,
        disk_space_gb=1.5,
        expected_inference_time="Real-time keyframe evaluation in Remotion; 2–5s/sec in Blender Eevee",
        commercial_license="GPLv3 (Blender outputs 100% commercially usable)",
        os_compatibility="Windows, Linux, macOS",
        cpu_or_low_vram_alternative="Remotion layered cutout & articulated rig system runs 100% on CPU today (active in V1.5 prototype).",
        recommended_for_v15=True,
        status="ACTIVE_INSTALLED",
        rationale="Avoids installing heavy Godot/Blender pipelines until needed; Remotion handles articulated head/torso/limb/prop & expression rigs natively.",
    ),
    ModelToolEvaluation(
        category="Advanced Local Image-to-Video (Engine C — Selective 10%)",
        name_version="Wan 2.1 I2V 1.3B / 14B (480p/720p, GGUF Q4)",
        download_size_gb=11.5,
        min_gpu_vram_gb=12.0,
        recommended_gpu_vram_gb=24.0,
        system_ram_gb=32.0,
        disk_space_gb=28.0,
        expected_inference_time="45–150s per 4–5s clip on RTX 4090/3090 (not viable on CPU-only)",
        commercial_license="Apache-2.0 (Commercial YouTube use permitted)",
        os_compatibility="Windows & Linux (NVIDIA CUDA required)",
        cpu_or_low_vram_alternative="Fallback to Engine A (Layered 2.5D parallax + atmospheric FX) + Engine B (Rigged 2D) on CPU-only hosts — zero paid cloud auto-launch.",
        recommended_for_v15=True,
        status="PENDING_HARDWARE_AND_APPROVAL",
        rationale="Best commercially licensed open-weight I2V candidate for selective hero shots (markets, factories, emotional peaks) once a 12–24GB VRAM GPU worker is available.",
    ),
)


def recommend_minimum_stack(execution_profile: str) -> dict[str, Any]:
    """Return the minimum reliable toolset tailored to the detected hardware profile."""
    if execution_profile == "CPU_ONLY":
        return {
            "execution_profile": "CPU_ONLY",
            "active_stack_now": [
                "Remotion 4.0 + FFmpeg 9.1 (Engine A Layered 2.5D + Engine B Articulated 2D Rigging)",
                "Pre-generated / cached semi-realistic 2D illustrated character & environment assets",
                "Original FFmpeg procedural ambient soundscape (zero copyrighted music, zero paid APIs)",
            ],
            "pending_hardware_or_approval": [
                "Depth Anything V2 Small + BiRefNet (~0.6 GB download — CPU-compatible after approval)",
                "ComfyUI + SDXL + IP-Adapter (requires 8–12 GB VRAM GPU + 25 GB free disk)",
                "Wan 2.1 I2V (requires 12–24 GB VRAM GPU + 28 GB free disk)",
            ],
            "can_run_local_i2v_now": False,
        }
    return {
        "execution_profile": execution_profile,
        "active_stack_now": [
            "Remotion 4.0 + FFmpeg 9.1",
            "ComfyUI + SDXL / FLUX.1-schnell (after approval)",
            "IP-Adapter + Depth Anything V2 Small (after approval)",
        ],
        "pending_hardware_or_approval": [
            "Wan 2.1 I2V (requires explicit download approval before fetching ~11.5 GB weights)",
        ],
        "can_run_local_i2v_now": execution_profile == "HIGH_VRAM_GPU",
    }
