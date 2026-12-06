"""Detección e inventario de terminales MetaTrader 5."""
from __future__ import annotations

import os
import re
from pathlib import Path

from .common import ROOT, read_yaml, write_yaml

FILE = ROOT / "config" / "terminals.yaml"
# Clasificación demo/real por alias, versionada: viaja con el laboratorio a cualquier PC (ADR-0027).
# Las rutas siguen siendo de cada PC (terminals.yaml). La barrera no depende solo de esto: al conectar,
# qlcore compara con lo que informa el servidor y bloquea si la cuenta es real (REQ-13).
CLASIFICACION = ROOT / "config" / "terminales-tipo.yaml"


def clasificacion() -> dict:
    return {k: v for k, v in (read_yaml(CLASIFICACION, {}) or {}).items() if v in ("demo", "real")}


def _read_origin(p: Path) -> str:
    raw = p.read_bytes()
    for enc in ("utf-16", "utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc).strip()
        except UnicodeDecodeError:
            continue
    return ""


def _slug(text: str) -> str:
    s = re.sub(r"(?i)metatrader\s*5|terminal", "", text)
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "mt5"


def _entry(install: Path, data: Path, portable: bool) -> dict:
    return {"install_path": str(install), "exe": str(install / "terminal64.exe"),
            "data_path": str(data), "portable": portable}


def detect() -> dict:
    found: dict[str, dict] = {}
    seen: set[str] = set()

    # 1) Instalaciones normales: %APPDATA%\MetaQuotes\Terminal\<hash>\origin.txt
    base = Path(os.environ.get("APPDATA", "")) / "MetaQuotes" / "Terminal"
    if base.is_dir():
        for d in base.iterdir():
            origin = d / "origin.txt"
            if not origin.is_file():
                continue
            install = Path(_read_origin(origin))
            if (install / "terminal64.exe").is_file():
                found.setdefault(_slug(install.name), []).append(_entry(install, d, False))
                seen.add(str(install).lower())

    # 2) Instalaciones portables (carpeta MQL5 junto al exe) en Program Files y C:\MT5*
    roots = [Path(os.environ.get(v, "")) for v in ("ProgramFiles", "ProgramFiles(x86)")]
    roots += list(Path("C:/").glob("MT5*")) if Path("C:/").exists() else []
    for r in roots:
        if not r or not r.is_dir():
            continue
        for exe in r.glob("*/terminal64.exe"):
            inst = exe.parent
            if str(inst).lower() in seen:
                continue
            if (inst / "MQL5").is_dir():
                found.setdefault(_slug(inst.name), []).append(_entry(inst, inst, True))
                seen.add(str(inst).lower())

    # Alias únicos
    result: dict[str, dict] = {}
    for alias, items in found.items():
        for i, item in enumerate(items):
            result[alias if i == 0 else f"{alias}-{i + 1}"] = item

    # Conservar campos que el usuario haya añadido (p. ej. cuenta asociada)
    old = read_yaml(FILE, {}) or {}
    for alias, item in result.items():
        for k, v in old.get(alias, {}).items():
            item.setdefault(k, v)
    # Clasificación conocida en otro PC (o antes de reinstalar): se aplica si aquí no hay una.
    conocida = clasificacion()
    for alias, item in result.items():
        if "tipo" not in item and alias in conocida:
            item["tipo"] = conocida[alias]
    write_yaml(FILE, result)
    return result


def show(terms: dict) -> None:
    if not terms:
        print("No se detectaron terminales MT5. Instala uno o agrégalo a config/terminals.yaml.")
        return
    for alias, t in terms.items():
        tag = "portable" if t["portable"] else "estándar"
        print(f"  {alias:<22} {tag:<9} {t.get('tipo', 'sin clasificar'):<15} {t['install_path']}")


def list_terminals() -> None:
    show(read_yaml(FILE, {}) or {})


TIPOS = ("demo", "real", "sin clasificar")


def terminals() -> list[dict]:
    out = []
    for alias, t in (read_yaml(FILE, {}) or {}).items():
        out.append({"alias": alias, "tipo": t.get("tipo", "sin clasificar"), "portable": t.get("portable"),
                    "ruta": t.get("install_path"), "datos": t.get("data_path"),
                    "existe": Path(t.get("exe", "")).exists()})
    return out


def mark(alias: str, tipo: str) -> None:
    """Marca un terminal como demo o real (base de la barrera de REQ-13)."""
    if tipo not in ("demo", "real"):
        raise SystemExit("El tipo debe ser 'demo' o 'real'.")
    data = read_yaml(FILE, {}) or {}
    if alias not in data:
        raise SystemExit(f"No existe el terminal '{alias}'. Ejecuta: lab terminals detect")
    data[alias]["tipo"] = tipo
    write_yaml(FILE, data)
    write_yaml(CLASIFICACION, {**clasificacion(), alias: tipo})
    print(f"[ok] terminal '{alias}' marcado como {tipo}.")
