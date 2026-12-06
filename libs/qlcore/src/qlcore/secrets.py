"""Acceso a credenciales cifradas (sops + age) en tiempo de ejecución.

Nunca imprimas ni registres lo que devuelve este módulo.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from functools import lru_cache

import yaml

from .paths import ROOT

SECRETS_FILE = ROOT / "secrets" / "mt5.yaml"


@lru_cache(maxsize=1)
def _load_all() -> dict:
    if not SECRETS_FILE.exists():
        raise FileNotFoundError("No hay secretos. Ejecuta: lab secrets set-mt5 <alias>")
    sops = next((str(p) for p in (ROOT / ".tools" / "bin" / "sops.exe", ROOT / ".tools" / "bin" / "sops")
                 if p.is_file()), shutil.which("sops"))
    if not sops:
        raise RuntimeError("sops no está disponible. Ejecuta QuantLab-Setup.cmd")
    out = subprocess.run(
        [sops, "-d", "secrets/mt5.yaml"], cwd=ROOT, capture_output=True, text=True, check=True,
        env={**os.environ, "SOPS_AGE_KEY_FILE": os.environ.get("SOPS_AGE_KEY_FILE") or str(
            Path(os.environ.get("APPDATA") or Path.home() / ".config") / "QuantLab" / "age" / "keys.txt")},
    ).stdout
    return yaml.safe_load(out) or {}


def mt5_account(alias: str) -> dict:
    """Devuelve {'login': int, 'password': str, 'server': str} para el alias dado."""
    accounts = _load_all().get("accounts", {})
    if alias not in accounts:
        raise KeyError(f"No hay credenciales para '{alias}'. Disponibles: {list(accounts)}")
    acc = dict(accounts[alias])
    acc["login"] = int(acc["login"])
    return acc
