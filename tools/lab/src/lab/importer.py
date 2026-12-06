"""`lab import <ruta>`: integra notebooks, apps Streamlit y código MQL5 externos.
Clasifica, copia (el original no se toca), registra procedencia y hace una revisión de
seguridad. La integración del conocimiento a la wiki la hace el agente (skill integrar-externo)."""
from __future__ import annotations

import datetime as dt
import hashlib
import re
import shutil
from pathlib import Path

from .common import ROOT, read_yaml, rel, write_yaml

# Patrones que no son necesariamente maliciosos, pero obligan a revisar antes de ejecutar.
RISKY_PY = {
    r"\bsubprocess\b|os\.system|os\.popen": "ejecuta comandos del sistema",
    r"\beval\(|\bexec\(": "ejecuta código dinámico",
    r"shutil\.rmtree|os\.remove|os\.unlink": "borra archivos",
    r"\brequests\b|urllib|httpx|\bsocket\b|websocket": "accede a la red",
    r"pickle\.load|joblib\.load": "deserializa datos (puede ejecutar código)",
    r"order_send|OrderSend": "puede enviar órdenes reales",
}
RISKY_MQL = {
    r"#import\s+\"[^\"]+\.dll\"": "importa DLL externas (código nativo no auditable)",
    r"\bWebRequest\s*\(": "accede a la red",
    r"\bFileDelete\s*\(|\bFolderDelete\s*\(": "borra archivos",
    r"ShellExecute": "ejecuta programas",
    r"\bOrderSend\s*\(|CTrade": "opera (revisar que solo corra en tester/demo)",
}
MQL_EXT = {".mq5", ".mqh", ".ex5", ".mq4", ".ex4"}


def _slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "importado"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _scan(files: list[Path], patterns: dict) -> list[str]:
    hits = []
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if f.suffix == ".ipynb":
            text = text.replace("\\n", "\n").replace('\\"', '"')
        for rx, why in patterns.items():
            if re.search(rx, text):
                hits.append(f"{f.name}: {why}")
    return hits


def _classify(src: Path) -> str:
    files = [src] if src.is_file() else [p for p in src.rglob("*") if p.is_file()]
    exts = {p.suffix.lower() for p in files}
    if exts & MQL_EXT:
        return "mql"
    if ".ipynb" in exts:
        return "notebook"
    for p in files:
        if p.suffix == ".py" and re.search(r"import streamlit|from streamlit",
                                           p.read_text(encoding="utf-8", errors="ignore")):
            return "app"
    raise SystemExit("No reconozco el contenido: espero .ipynb, una app Streamlit o archivos MQL5.")


def _mql_kind(p: Path) -> str:
    if p.suffix.lower() == ".mqh":
        return "include"
    if p.suffix.lower() == ".ex5":
        return "experts"  # sin fuente no se puede saber; se marca no auditable
    t = p.read_text(encoding="utf-8", errors="ignore")
    if "OnCalculate" in t:
        return "indicators"
    if "OnTick" in t or "OnTester" in t:
        return "experts"
    if "OnStart" in t:
        return "scripts"
    return "libraries"


def _provenance(origin: str, files: list[Path]) -> dict:
    return {"origen": origin, "importado": dt.date.today().isoformat(),
            "archivos": {f.name: _sha(f) for f in files}}


def run(path: str, name: str | None, origin: str | None) -> None:
    src = Path(path).expanduser().resolve()
    if not src.exists():
        raise SystemExit(f"No existe: {src}")
    kind = _classify(src)
    origin = origin or str(src)
    slug = _slug(name or src.stem)
    print(f"[import] {src.name} -> tipo: {kind}")

    if kind == "mql":
        files = [src] if src.is_file() else [p for p in src.rglob("*") if p.suffix.lower() in MQL_EXT]
        reg_file = ROOT / "mql" / "_registro.yaml"
        reg = read_yaml(reg_file, {}) or {}
        placed = []
        for f in files:
            if f.suffix.lower() in {".mq4", ".ex4"}:
                print(f"  [rechazado] {f.name}: MQL4 no es compatible con MT5")
                continue
            dest = ROOT / "mql" / _mql_kind(f) / f.name
            if dest.exists() and _sha(dest) != _sha(f):
                dest = dest.with_name(f"{dest.stem}__{dt.date.today():%Y%m%d}{dest.suffix}")
                print(f"  [aviso] ya existía otra versión; se guarda como {dest.name}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
            placed.append(dest)
            reg[rel(dest)] = {**_provenance(origin, [f]),
                              "auditable": f.suffix.lower() != ".ex5"}
            print(f"  copiado a {rel(dest)}" + ("  (sin fuente: NO auditable)" if f.suffix.lower() == ".ex5" else ""))
        write_yaml(reg_file, reg)
        hits = _scan([p for p in placed if p.suffix.lower() in {".mq5", ".mqh"}], RISKY_MQL)
    else:
        base = ROOT / ("notebooks" if kind == "notebook" else "apps/streamlit")
        dest = base / slug
        if dest.exists():
            raise SystemExit(f"Ya existe {rel(dest)}. Usa --name para otro nombre.")
        if src.is_file():
            dest.mkdir(parents=True)
            shutil.copy2(src, dest / src.name)
            req = src.parent / "requirements.txt"
            if req.exists():
                shutil.copy2(req, dest / "requirements.txt")
        else:
            shutil.copytree(src, dest, ignore=shutil.ignore_patterns(
                ".venv", "venv", "__pycache__", ".ipynb_checkpoints", ".git"))
        files = [p for p in dest.rglob("*") if p.is_file()]
        write_yaml(dest / "ORIGEN.yaml", _provenance(origin, files))
        print(f"  copiado a {rel(dest)} (procedencia en ORIGEN.yaml)")
        hits = _scan([p for p in files if p.suffix in {".py", ".ipynb"}], RISKY_PY)

    if hits:
        print("\n[revisión de seguridad] revisar ANTES de ejecutar:")
        for h in hits:
            print(f"  - {h}")
    else:
        print("\n[revisión de seguridad] sin patrones de riesgo evidentes (no sustituye la revisión).")
    if kind != "mql":
        print("\nSiguiente: lab sync (crea/asigna su entorno y kernel)")
