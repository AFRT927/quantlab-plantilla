"""Rutas y configuración de la biblioteca (ADR-0028).

`config/biblioteca.yaml` está versionado: la configuración elegida viaja a cualquier PC.
"""
from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path

import yaml

from qlcore.paths import CONFIG, RAW, ROOT

BANDEJAS = [RAW / "libros", RAW / "papers"]          # donde el usuario deja los PDFs
PROCESADO = RAW / "_procesado"                        # contrato de ADR-0003
RAG = ROOT / "rag"
INDICE = RAG / "indice"                               # derivado regenerable (va en el respaldo)
COMPARACIONES = RAG / "comparacion"                   # informes del comparador (contienen texto de libros: no se versionan)
EVALUACION = RAG / "evaluacion" / "preguntas.yaml"    # banco de preguntas (versionado)
# Se descargan por PC, con versión fijada. QUANTLAB_MODELOS permite compartirlos (prueba de humo aislada).
MODELOS = Path(os.environ.get("QUANTLAB_MODELOS") or ROOT / ".tools" / "models")
CONFIG_FILE = CONFIG / "biblioteca.yaml"
LOCK_MODELOS = CONFIG / "modelos.lock.yaml"

# Perfiles de extracción. El comparador mide cada uno con los PDFs del usuario y el usuario elige.
PERFILES = {
    "rapida": {"formulas": False, "tablas": "fast", "descripcion_figuras": False,
               "texto": "Texto, tablas en modo rápido y OCR; fórmulas sin convertir a LaTeX"},
    "formulas": {"formulas": True, "tablas": "accurate", "descripcion_figuras": False,
                 "texto": "Como la rápida, más fórmulas a LaTeX y tablas en modo preciso"},
    "completa": {"formulas": True, "tablas": "accurate", "descripcion_figuras": True,
                 "texto": "Como 'formulas', más una descripción en texto de cada figura"},
}

DEFECTO = {
    "perfil": "formulas",
    "modelo_embeddings": "BAAI/bge-m3",
    "modelo_reordenador": "BAAI/bge-reranker-v2-m3",
    "paginas_por_lote": 10,
    "fragmento_caracteres": 1800,
    "candidatos": 40,          # por cada vía (semántica y palabras exactas) antes de fusionar
    "reordenar": 20,           # cuántos candidatos fusionados pasan por el reordenador
}


def cargar() -> dict:
    data = {}
    if CONFIG_FILE.is_file():
        data = yaml.safe_load(CONFIG_FILE.read_text(encoding="utf-8")) or {}
    cfg = {**DEFECTO, **{k: v for k, v in data.items() if k in DEFECTO}}
    if cfg["perfil"] not in PERFILES:
        cfg["perfil"] = DEFECTO["perfil"]
    return cfg


def guardar(**cambios) -> dict:
    cfg = {**cargar(), **cambios}
    if cfg["perfil"] not in PERFILES:
        raise ValueError(f"Perfil desconocido: {cfg['perfil']} (usa {', '.join(PERFILES)})")
    CONFIG_FILE.write_text(
        "# Configuración de la biblioteca (ADR-0028). Versionada: viaja a cualquier PC.\n"
        "# Cambiarla con `lab biblioteca configurar` o desde la app de administración.\n"
        + yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")
    return cfg


def slug(texto: str) -> str:
    """Nombre de archivo de la wiki: minúsculas, guiones, sin tildes (AGENTS.md §4, regla 7)."""
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return re.sub(r"-{2,}", "-", t)[:80].strip("-") or "documento"


def pdfs() -> list[Path]:
    out = []
    for b in BANDEJAS:
        if b.is_dir():
            out += [p for p in sorted(b.rglob("*")) if p.suffix.lower() == ".pdf" and p.is_file()]
    return out


def offline() -> None:
    """En ejecución nada sale a internet: los modelos se cargan solo desde .tools/models."""
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    os.environ.setdefault("HF_HOME", str(MODELOS / ".hf"))
