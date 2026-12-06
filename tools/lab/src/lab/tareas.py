"""Tareas programadas de Windows del laboratorio (REQ-21, REQ-35, ADR-0028).

`QuantLab\\Biblioteca`: cada 15 minutos lanza el vigilante de la bandeja de PDFs sin ventana (pythonw).
El instalador la crea o la actualiza en cada PC (idempotente: /F la reemplaza). Por defecto, Windows la
ejecuta solo con el equipo enchufado; si se desenchufa a mitad de un libro, la próxima vez continúa.
"""
from __future__ import annotations

import subprocess

from .common import IS_WIN, ROOT

NOMBRE = r"QuantLab\Biblioteca"
RESPALDO = r"QuantLab\Respaldo"


def _pythonw():
    scripts = ROOT / "envs" / "rag" / ".venv" / "Scripts"
    for exe in ("pythonw.exe", "python.exe"):
        if (scripts / exe).is_file():
            return scripts / exe
    return None


def existe() -> bool:
    if not IS_WIN:
        return False
    return subprocess.run(["schtasks", "/Query", "/TN", NOMBRE], capture_output=True).returncode == 0


def asegurar() -> str:
    """Crea o actualiza la tarea. Devuelve un texto para el registro del instalador."""
    if not IS_WIN:
        return "no aplica fuera de Windows"
    py = _pythonw()
    if py is None:
        return "[aviso] falta el entorno rag: la tarea se creará en la próxima instalación"
    accion = f'"{py}" -m qlrag.vigilante'
    if len(accion) > 261:
        return f"[aviso] la ruta del laboratorio es demasiado larga para una tarea programada ({len(accion)} caracteres)"
    r = subprocess.run(["schtasks", "/Create", "/F", "/TN", NOMBRE, "/SC", "MINUTE", "/MO", "15", "/TR", accion],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return f"[aviso] no se pudo crear la tarea {NOMBRE}: {(r.stderr or r.stdout).strip()}"
    return f"[ok] tarea {NOMBRE} activa (cada 15 minutos, sin ventana)"


def respaldo_existe() -> bool:
    if not IS_WIN:
        return False
    return subprocess.run(["schtasks", "/Query", "/TN", RESPALDO], capture_output=True).returncode == 0


def asegurar_respaldo() -> str:
    """Respaldo semanal (domingo 13:07) sin ventana, solo si hay carpeta de destino y algo cambió (ADR-0030)."""
    if not IS_WIN:
        return "no aplica fuera de Windows"
    py = None
    for exe in ("pythonw.exe", "python.exe"):
        cand = ROOT / "tools" / "lab" / ".venv" / "Scripts" / exe
        if cand.is_file():
            py = cand
            break
    if py is None:
        return "[aviso] falta el entorno de la herramienta lab: la tarea de respaldo se creará en la próxima instalación"
    accion = f'"{py}" -m lab.cli backup create --si-hay-cambios'
    r = subprocess.run(["schtasks", "/Create", "/F", "/TN", RESPALDO, "/SC", "WEEKLY", "/D", "SUN", "/ST", "13:07",
                        "/TR", accion], capture_output=True, text=True)
    if r.returncode != 0:
        return f"[aviso] no se pudo crear la tarea {RESPALDO}: {(r.stderr or r.stdout).strip()}"
    return f"[ok] tarea {RESPALDO} activa (domingos 13:07, solo si hay cambios y carpeta de destino)"

