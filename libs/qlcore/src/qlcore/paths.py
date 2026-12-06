"""Rutas absolutas del laboratorio, independientes del PC donde esté clonado."""
from __future__ import annotations

import os
from pathlib import Path


def _find_root() -> Path:
    if env := os.environ.get("QUANTLAB_ROOT"):
        return Path(env).resolve()
    for start in (Path.cwd(), Path(__file__).resolve()):
        for p in (start, *start.parents):
            if ((p / "AGENTS.md").is_file() or (p / "CLAUDE.md").is_file()) and (p / "envs").is_dir():
                return p
    raise RuntimeError("No se encontró la raíz de QuantLab (define QUANTLAB_ROOT).")


ROOT = _find_root()
VAULT = ROOT / "vault"
WIKI = VAULT / "wiki"
RAW = VAULT / "raw"
DATA = ROOT / "data"
EXPERIMENTS = ROOT / "experiments"
CONFIG = ROOT / "config"
