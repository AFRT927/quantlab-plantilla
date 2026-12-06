"""Registra la bóveda en Obsidian y la abre sin configuración manual.

Obsidian guarda sus bóvedas en %APPDATA%\\obsidian\\obsidian.json. Si la bóveda queda marcada como
abierta ("open": true), Obsidian la abre al arrancar en lugar de mostrar la pantalla de bienvenida;
solo se marca así cuando ninguna otra bóveda del usuario está abierta, para no alterar su uso habitual."""
from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from urllib.parse import quote

from .common import IS_WIN, ROOT

VAULT = ROOT / "vault"


def _cfg() -> Path | None:
    appdata = os.environ.get("APPDATA")
    return Path(appdata) / "obsidian" / "obsidian.json" if appdata else None


def _load(cfg: Path) -> dict:
    try:
        return json.loads(cfg.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _same(a: str, b: str) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def status() -> dict:
    cfg = _cfg()
    if not cfg:
        return {"registrada": None, "abierta_al_iniciar": None, "obsoletas": [], "detalle": "fuera de Windows"}
    vaults = _load(cfg).get("vaults", {})
    mine = [v for v in vaults.values() if _same(v.get("path", ""), str(VAULT))]
    stale = [v["path"] for v in vaults.values()
             if Path(v.get("path", "")).name == "vault" and not _same(v["path"], str(VAULT))
             and not Path(v["path"]).exists()]
    return {"registrada": bool(mine), "abierta_al_iniciar": bool(mine and mine[0].get("open")),
            "obsoletas": stale, "detalle": str(VAULT)}


def register_vault() -> None:
    cfg = _cfg()
    if not cfg:
        print("  [aviso] fuera de Windows: registro de bóveda omitido")
        return
    data = _load(cfg)
    vaults = data.setdefault("vaults", {})
    # Quita registros de esta bóveda en rutas que ya no existen (p. ej. tras mover el laboratorio).
    for k in [k for k, v in vaults.items() if Path(v.get("path", "")).name == "vault"
              and not _same(v["path"], str(VAULT)) and not Path(v["path"]).exists()]:
        del vaults[k]
    mine = [k for k, v in vaults.items() if _same(v.get("path", ""), str(VAULT))]
    other_open = any(v.get("open") for k, v in vaults.items() if k not in mine)
    if mine:
        if not other_open:
            vaults[mine[0]]["open"] = True
        print("  [ok] bóveda registrada en Obsidian")
    else:
        entry = {"path": str(VAULT), "ts": int(time.time() * 1000)}
        if not other_open:
            entry["open"] = True  # primer uso: Obsidian la abre directamente, sin pantalla de bienvenida
        vaults[uuid.uuid4().hex[:16]] = entry
        print("  [ok] bóveda agregada a Obsidian (si estaba abierto, ciérralo y vuelve a abrirlo)")
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(json.dumps(data), encoding="utf-8")


def open_vault() -> None:
    """Abre la bóveda en Obsidian (registrándola antes si hace falta)."""
    register_vault()
    target = VAULT / "wiki" / "index.md"
    uri = "obsidian://open?path=" + quote(str(target), safe="")
    if IS_WIN:
        os.startfile(uri)  # noqa: S606 — abre el protocolo registrado por Obsidian
        print("[ok] abriendo la wiki en Obsidian")
    else:
        print(f"Abre en Obsidian: {uri}")
