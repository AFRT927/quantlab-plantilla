"""Huella del sistema: detecta cambios externos (carpeta movida, Python distinto, usuario
distinto, actualización que alteró rutas) y decide si los entornos deben reconstruirse."""
from __future__ import annotations

import getpass
import json
import os
import platform

from .common import PYTHON_VERSION, ROOT, TOOLS

FILE = TOOLS / "state.json"


def current() -> dict:
    return {
        "root": os.path.normcase(str(ROOT.resolve())),
        "python": PYTHON_VERSION,
        "user": getpass.getuser(),
        "os": platform.platform(terse=True),
    }


def saved() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save() -> None:
    TOOLS.mkdir(exist_ok=True)
    FILE.write_text(json.dumps(current(), indent=2), encoding="utf-8")


def needs_rebuild() -> list[str]:
    """Razones por las que los entornos ya no son válidos (lista vacía = todo coherente)."""
    old, new = saved(), current()
    if not old:
        return []
    reasons = []
    if old.get("root") != new["root"]:
        reasons.append(f"la carpeta cambió de lugar ({old.get('root')} -> {new['root']})")
    if old.get("python") != new["python"]:
        reasons.append(f"cambió la versión de Python ({old.get('python')} -> {new['python']})")
    if old.get("user") != new["user"]:
        reasons.append(f"cambió el usuario de Windows ({old.get('user')} -> {new['user']})")
    return reasons


def os_changed() -> bool:
    old = saved()
    return bool(old) and old.get("os") != current()["os"]
