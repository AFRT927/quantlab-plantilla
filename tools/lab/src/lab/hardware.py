"""`lab hardware`: perfil de hardware y requisitos mínimos (REQ-08, ADR-0010).

El perfil decide variantes (CPU o GPU NVIDIA) y tamaños de lote; nunca cambia los resultados."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess

from .common import IS_WIN, ROOT, local_get, local_set

GB = 1024 ** 3
# Mínimos publicados en docs/requisitos.md (preliminares; se validan en la Fase 4).
MIN_RAM_GB = 8
REC_RAM_GB_RAG = 16
MIN_DISCO_LIBRE_GB = 20


def _nvidia() -> dict:
    smi = shutil.which("nvidia-smi")
    if not smi and IS_WIN:
        cand = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "nvidia-smi.exe")
        smi = cand if os.path.isfile(cand) else None
    if smi:
        try:
            out = subprocess.run([smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=15)
            if out.returncode == 0 and out.stdout.strip():
                name, mem = [x.strip() for x in out.stdout.strip().splitlines()[0].split(",")]
                return {"nvidia": True, "nombre": name, "vram_gb": round(float(mem) / 1024, 1), "fuente": "nvidia-smi"}
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    if IS_WIN:
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-Command",
                                  "(Get-CimInstance Win32_VideoController).Name -join ';'"],
                                 capture_output=True, text=True, timeout=30)
            names = [n for n in out.stdout.strip().split(";") if n]
            nv = [n for n in names if "nvidia" in n.lower()]
            if nv:
                return {"nvidia": True, "nombre": nv[0], "vram_gb": None, "fuente": "windows"}
            return {"nvidia": False, "nombre": names[0] if names else None, "vram_gb": None, "fuente": "windows"}
        except (OSError, subprocess.SubprocessError):
            pass
    return {"nvidia": False, "nombre": None, "vram_gb": None, "fuente": "no detectada"}


def detect() -> dict:
    import psutil
    gpu = _nvidia()
    ram = psutil.virtual_memory().total / GB
    free = shutil.disk_usage(ROOT).free / GB
    prof = {
        "sistema": platform.platform(terse=True),
        "windows": IS_WIN,
        "version_windows": platform.release() if IS_WIN else None,
        "64_bits": platform.machine().endswith("64"),
        "cpu": platform.processor() or platform.machine(),
        "nucleos_logicos": psutil.cpu_count(logical=True),
        "ram_gb": round(ram, 1),
        "disco_libre_gb": round(free, 1),
        "gpu": gpu,
        "perfil": "gpu-nvidia" if gpu["nvidia"] else "cpu",
        "lote": "normal" if ram >= REC_RAM_GB_RAG else "pequeño",
    }
    prof["avisos"] = check(prof)
    return prof


def check(prof: dict) -> list[str]:
    avisos = []
    if IS_WIN and prof.get("version_windows") not in ("10", "11"):
        avisos.append(f"Windows {prof.get('version_windows')}: se requiere Windows 10 u 11")
    if not prof.get("64_bits"):
        avisos.append("El sistema no es de 64 bits: se requiere un sistema de 64 bits")
    if prof["ram_gb"] < MIN_RAM_GB - 0.5:
        avisos.append(f"RAM {prof['ram_gb']} GB: por debajo del mínimo de {MIN_RAM_GB} GB")
    elif prof["ram_gb"] < REC_RAM_GB_RAG - 0.5:
        avisos.append(f"RAM {prof['ram_gb']} GB: suficiente para el laboratorio básico; para el RAG con "
                      f"fórmulas se recomiendan {REC_RAM_GB_RAG} GB (funcionará, más lento)")
    if prof["disco_libre_gb"] < MIN_DISCO_LIBRE_GB:
        avisos.append(f"Disco libre {prof['disco_libre_gb']} GB: por debajo de los {MIN_DISCO_LIBRE_GB} GB recomendados")
    return avisos


def ensure() -> dict:
    """Detecta y guarda el perfil en config/local.yaml (lo usa lab setup)."""
    prof = detect()
    local_set("hardware", prof)
    return prof


def saved() -> dict | None:
    return local_get("hardware")


def below_minimum(prof: dict) -> list[str]:
    """Solo los avisos que incumplen un mínimo (no las recomendaciones)."""
    return [a for a in prof.get("avisos", []) if "por debajo del mínimo" in a or "se requiere" in a
            or "por debajo de los" in a]


def show(prof: dict) -> None:
    g = prof["gpu"]
    print(f"Sistema: {prof['sistema']} · {prof['nucleos_logicos']} núcleos · RAM {prof['ram_gb']} GB · "
          f"disco libre {prof['disco_libre_gb']} GB")
    print(f"GPU: {g['nombre'] or 'no detectada'}" + (f" ({g['vram_gb']} GB)" if g.get("vram_gb") else ""))
    print(f"Perfil: {prof['perfil']} · lotes: {prof['lote']}")
    for a in prof["avisos"]:
        print(f"  [aviso] {a}")
    if not prof["avisos"]:
        print("  [ok] cumple los requisitos mínimos y recomendados")
