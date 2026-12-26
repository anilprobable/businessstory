"""Hardware & Environment Assessment + Execution Profile Selector (V1.5 Section 14).

Inspects local CPU, RAM, GPU/VRAM, free disk space, and installed creative tools
without assuming GitHub Actions runners have GPUs or launching paid cloud instances.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class HardwareProfile:
    os_name: str
    cpu_model: str
    cpu_cores: int
    ram_total_gb: float
    free_disk_gb: float
    gpu_name: str
    gpu_vram_gb: float
    has_cuda: bool
    installed_tools: dict[str, str | None] = field(default_factory=dict)
    execution_profile: str = "CPU_ONLY"  # CPU_ONLY | LOW_VRAM_GPU | HIGH_VRAM_GPU | CLOUD_WORKER_OPTIONAL
    supported_engines: list[str] = field(default_factory=list)
    hardware_notes: list[str] = field(default_factory=list)
    cloud_gpu_cost_warning: str = (
        "Optional cloud GPU rendering is NOT enabled automatically. External GPU instances incur hourly billing "
        "and require explicit operator approval before provisioning."
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _detect_windows_hardware() -> tuple[str, float, str, float]:
    cpu = platform.processor() or "Unknown CPU"
    ram_gb = 0.0
    gpu_name = "Unknown GPU"
    vram_gb = 0.0
    try:
        cmd = (
            "$c=(Get-CimInstance Win32_Processor | Select -First 1).Name;"
            "$r=[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,2);"
            "$g=Get-CimInstance Win32_VideoController | Select -First 1;"
            "$gn=$g.Name; $gv=[math]::Round(([double]$g.AdapterRAM)/1GB,2);"
            "Write-Output \"$c||$r||$gn||$gv\""
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", cmd],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0 and "||" in proc.stdout:
            parts = proc.stdout.strip().splitlines()[-1].split("||")
            if len(parts) == 4:
                cpu = parts[0].strip() or cpu
                ram_gb = float(parts[1] or 0.0)
                gpu_name = parts[2].strip() or gpu_name
                vram_gb = float(parts[3] or 0.0)
    except Exception:
        pass
    return cpu, ram_gb, gpu_name, vram_gb


def _detect_nvidia_vram() -> tuple[bool, str, float]:
    if not shutil.which("nvidia-smi"):
        return False, "", 0.0
    try:
        proc = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            first = proc.stdout.strip().splitlines()[0]
            name, mem_mb = [p.strip() for p in first.split(",", 1)]
            return True, name, round(float(mem_mb) / 1024.0, 2)
    except Exception:
        pass
    return False, "", 0.0


def inspect_hardware_and_environment(work_dir: Path | None = None) -> HardwareProfile:
    """Assess actual local hardware, disk space, and creative rendering tools."""
    target = Path(work_dir) if work_dir else Path.cwd()
    free_disk_gb = round(shutil.disk_usage(target).free / (1024 ** 3), 2)
    cpu_cores = os.cpu_count() or 1

    if platform.system() == "Windows":
        cpu_model, ram_gb, gpu_name, gpu_vram_gb = _detect_windows_hardware()
    else:
        cpu_model = platform.processor() or platform.machine()
        ram_gb = 0.0
        try:
            mem_bytes = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
            ram_gb = round(mem_bytes / (1024 ** 3), 2)
        except Exception:
            ram_gb = 8.0
        gpu_name = "Integrated / Non-CUDA GPU"
        gpu_vram_gb = 0.0

    has_cuda, nv_name, nv_vram = _detect_nvidia_vram()
    if has_cuda:
        gpu_name = nv_name
        gpu_vram_gb = nv_vram

    tools = {
        name: shutil.which(name)
        for name in ("python", "node", "npm", "ffmpeg", "ffprobe", "blender", "godot", "nvidia-smi")
    }

    notes: list[str] = []
    if has_cuda and gpu_vram_gb >= 12.0 and free_disk_gb >= 25.0:
        profile = "HIGH_VRAM_GPU"
        supported = ["engine_a_layered_25d", "engine_b_rigged_2d", "engine_c_local_i2v"]
        notes.append(f"CUDA GPU detected ({gpu_name}, {gpu_vram_gb} GB VRAM) — capable of local SDXL/FLUX & selective I2V.")
    elif has_cuda and gpu_vram_gb >= 6.0 and free_disk_gb >= 15.0:
        profile = "LOW_VRAM_GPU"
        supported = ["engine_a_layered_25d", "engine_b_rigged_2d"]
        notes.append(f"Low-VRAM CUDA GPU ({gpu_name}, {gpu_vram_gb} GB VRAM) — supports quantized image generation + layered 2.5D/rigged animation.")
    else:
        profile = "CPU_ONLY"
        supported = ["engine_a_layered_25d", "engine_b_rigged_2d"]
        notes.append(
            f"CPU-only profile selected ({cpu_model}, {ram_gb} GB RAM, {gpu_name}, {free_disk_gb} GB free disk, no CUDA GPU)."
        )
        notes.append(
            "Local heavy diffusion/I2V model downloads (SDXL/FLUX/Wan 2.1) are NOT feasible on current disk/GPU and are strictly gated behind approval & hardware availability."
        )
        notes.append(
            "Asset generation is cleanly decoupled from Remotion + FFmpeg 1080p composition so pre-generated/cached illustrated assets render smoothly on CPU."
        )

    if free_disk_gb < 10.0:
        notes.append(f"Low free disk space warning ({free_disk_gb} GB free): avoid large model downloads on drive C:.")

    return HardwareProfile(
        os_name=f"{platform.system()} {platform.release()}",
        cpu_model=cpu_model,
        cpu_cores=cpu_cores,
        ram_total_gb=ram_gb,
        free_disk_gb=free_disk_gb,
        gpu_name=gpu_name,
        gpu_vram_gb=gpu_vram_gb,
        has_cuda=has_cuda,
        installed_tools=tools,
        execution_profile=profile,
        supported_engines=supported,
        hardware_notes=notes,
    )
