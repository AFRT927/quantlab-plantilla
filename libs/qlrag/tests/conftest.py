"""Laboratorio aislado para las pruebas de qlrag, con modelos simulados (sin descargas)."""
import hashlib
import os
import re
import shutil
import tempfile
from pathlib import Path

import numpy as np
import pytest

_BASE = Path(tempfile.mkdtemp(prefix="qlrag-test-"))
LAB = _BASE / "lab"
for d in ("envs", "config", "vault/raw/libros", "vault/raw/papers", "vault/raw/_procesado", "rag"):
    (LAB / d).mkdir(parents=True, exist_ok=True)
(LAB / "AGENTS.md").write_text("prueba", encoding="utf-8")
os.environ["QUANTLAB_ROOT"] = str(LAB)
os.environ["QUANTLAB_MODELOS"] = str(_BASE / "modelos")

SINONIMOS = {"sesgo": "bias", "seleccion": "selection", "selección": "selection", "desinflado": "deflated",
             "ratio": "ratio", "sharpe": "sharpe", "criterio": "criterion", "riqueza": "wealth"}


def _tokens(t: str) -> list[str]:
    return [SINONIMOS.get(w, w) for w in re.findall(r"[a-záéíóúñ]+", t.lower())]


class ModelosFalsos:
    """Embeddings de bolsa de palabras (con un mini diccionario español→inglés) y reordenador por solapamiento."""
    DIM = 64

    def embeber(self, textos):
        out = np.zeros((len(textos), self.DIM), dtype="float32")
        for i, t in enumerate(textos):
            for w in _tokens(t):
                out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % self.DIM] += 1
            n = np.linalg.norm(out[i])
            out[i] /= n if n else 1
        return out

    def reordenar(self, pregunta, textos):
        q = set(_tokens(pregunta))
        return [len(q & set(_tokens(t))) / (len(q) or 1) for t in textos]


@pytest.fixture(autouse=True)
def limpio(monkeypatch):
    from qlrag import indice, extraccion
    monkeypatch.setattr(indice, "FABRICA", ModelosFalsos)
    indice._MOD.clear()
    extraccion._HUELLAS.clear()
    for d in ("vault/raw/libros", "vault/raw/papers", "vault/raw/_procesado", "rag"):
        shutil.rmtree(LAB / d, ignore_errors=True)
        (LAB / d).mkdir(parents=True)
    for f in ("biblioteca.yaml", "modelos.lock.yaml"):
        (LAB / "config" / f).unlink(missing_ok=True)
    yield


@pytest.fixture
def lab():
    return LAB


@pytest.fixture
def pdf_prueba():
    from qlrag import muestra
    return muestra.crear(LAB / "vault" / "raw" / "libros" / "Prueba QuantLab.pdf")
