"""`lab migrate`: migraciones numeradas con punto de restauración y reversión (REQ-07, ADR-0011).

Cada migración es `migrations/NNNN_slug.py` y define:
    ALCANCE = "repo" | "local"   # repo: cambia archivos versionados; local: cambia este PC
    DESCRIPCION = "..."
    def aplicar(ctx): ...        # idempotente; lanza una excepción si falla
Estado: repo -> config/migraciones.yaml (versionado: otros PCs no la repiten)
        local -> .tools/migraciones-locales.json (por PC)
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import re
import shutil
import subprocess
import traceback
from dataclasses import dataclass
from pathlib import Path

from .common import ROOT, TOOLS, harness_version, read_yaml, tool, write_yaml

DIR = ROOT / "migrations"
REPO_STATE = ROOT / "config" / "migraciones.yaml"
LOCAL_STATE = TOOLS / "migraciones-locales.json"
SNAP = TOOLS / "restauracion"
NAME = re.compile(r"^(\d{4})_([a-z0-9_]+)\.py$")
# Archivos locales que se copian antes de cada migración y se restauran si falla.
LOCAL_FILES = [ROOT / "config" / "local.yaml", ROOT / "config" / "terminals.yaml", LOCAL_STATE]


@dataclass
class Ctx:
    root: Path
    id: str

    def log(self, msg: str) -> None:
        print(f"    {msg}")


def _git(*args, check=True) -> subprocess.CompletedProcess:
    return subprocess.run([tool("git"), "-C", str(ROOT), *args], capture_output=True, text=True, check=check)


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(f"qlmig_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if getattr(mod, "ALCANCE", None) not in ("repo", "local") or not callable(getattr(mod, "aplicar", None)):
        raise SystemExit(f"Migración inválida: {path.name} (requiere ALCANCE y aplicar)")
    return mod


def _applied() -> dict[str, set[str]]:
    repo = {m["id"] for m in (read_yaml(REPO_STATE, {}) or {}).get("aplicadas", [])}
    try:
        local = {m["id"] for m in json.loads(LOCAL_STATE.read_text(encoding="utf-8")).get("aplicadas", [])}
    except (FileNotFoundError, json.JSONDecodeError):
        local = set()
    return {"repo": repo, "local": local}


def _record(scope: str, mid: str, desc: str) -> None:
    entry = {"id": mid, "descripcion": desc, "fecha": dt.datetime.now().isoformat(timespec="seconds"),
             "version_harness": harness_version()}
    if scope == "repo":
        data = read_yaml(REPO_STATE, {}) or {}
        data.setdefault("aplicadas", []).append(entry)
        write_yaml(REPO_STATE, data)
    else:
        try:
            data = json.loads(LOCAL_STATE.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            data = {}
        data.setdefault("aplicadas", []).append(entry)
        LOCAL_STATE.parent.mkdir(parents=True, exist_ok=True)
        LOCAL_STATE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def all_migrations() -> list[dict]:
    out = []
    if not DIR.is_dir():
        return out
    for f in sorted(DIR.glob("*.py")):
        m = NAME.match(f.name)
        if not m:
            continue
        mod = _load(f)
        out.append({"id": f.stem, "numero": m.group(1), "alcance": mod.ALCANCE,
                    "descripcion": getattr(mod, "DESCRIPCION", ""), "ruta": f})
    return out


def pending() -> list[dict]:
    done = _applied()
    return [m for m in all_migrations() if m["id"] not in done[m["alcance"]]]


def status() -> dict:
    done = _applied()
    items = []
    for m in all_migrations():
        items.append({"id": m["id"], "alcance": m["alcance"], "descripcion": m["descripcion"],
                      "aplicada": m["id"] in done[m["alcance"]]})
    return {"migraciones": items, "pendientes": sum(1 for i in items if not i["aplicada"])}


def _snapshot(mid: str) -> Path:
    d = SNAP / mid
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for f in LOCAL_FILES:
        if f.exists():
            shutil.copy2(f, d / f.name)
    return d


def _restore_local(d: Path) -> None:
    for f in LOCAL_FILES:
        saved = d / f.name
        if saved.exists():
            shutil.copy2(saved, f)
        elif f.exists():
            f.unlink()


def run() -> int:
    todo = pending()
    if not todo:
        print("  [ok] sin migraciones pendientes")
        return 0
    for m in todo:
        mid, scope = m["id"], m["alcance"]
        print(f"  [migración] {mid} ({scope}): {m['descripcion']}")
        if scope == "repo":
            if _git("status", "--porcelain").stdout.strip():
                print("    [aviso] hay cambios sin guardar en el repositorio: la migración se aplaza.")
                print("            Haz commit en GitHub Desktop y vuelve a ejecutar el instalador.")
                return 1
            _git("tag", "-f", f"pre-migracion-{mid}")
        snap = _snapshot(mid)
        try:
            _load(m["ruta"]).aplicar(Ctx(ROOT, mid))
        except Exception:
            print("    [error] la migración falló; se restaura el estado anterior:")
            print("    " + traceback.format_exc().strip().replace("\n", "\n    "))
            if scope == "repo":
                _git("reset", "--hard", f"pre-migracion-{mid}", check=False)
            _restore_local(snap)
            print("    [ok] estado anterior restaurado. Registro completo arriba.")
            return 1
        _record(scope, mid, m["descripcion"])
        if scope == "repo":
            _git("add", "-A")
            if _git("status", "--porcelain").stdout.strip():
                _git("commit", "-q", "-m", f"migración: {mid}\n\n{m['descripcion']}")
        print("    [ok] aplicada")
    return 0


def show(st: dict) -> None:
    if not st["migraciones"]:
        print("No hay migraciones definidas.")
    for m in st["migraciones"]:
        mark = "aplicada " if m["aplicada"] else "PENDIENTE"
        print(f"  [{mark}] {m['id']} ({m['alcance']}): {m['descripcion']}")
