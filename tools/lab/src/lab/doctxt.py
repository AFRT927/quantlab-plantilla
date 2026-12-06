"""`lab docs txt`: genera las versiones en texto plano de los documentos (docs/*.txt) desde el markdown.

El markdown es la fuente única; el texto plano se regenera para que ambos formatos nunca se separen.
"""
from __future__ import annotations

import re
import textwrap

from .common import ROOT

ANCHO = 92
DOCS = ["descripcion", "manual", "requisitos"]


def _plano(t: str) -> str:
    t = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", t)
    t = re.sub(r"`([^`]+)`", r"\1", t)
    return t.replace("&nbsp;", " ")


def _envolver(t: str, sangria: str = "", siguiente: str | None = None) -> list[str]:
    return textwrap.wrap(t, ANCHO, initial_indent=sangria, subsequent_indent=siguiente if siguiente is not None else sangria,
                         break_long_words=False, break_on_hyphens=False) or [sangria.rstrip()]


def _tabla(filas: list[list[str]]) -> list[str]:
    filas = [[_plano(c.strip()) for c in f] for f in filas]
    n = max(len(f) for f in filas)
    filas = [f + [""] * (n - len(f)) for f in filas]
    natural = [max(len(f[i]) for f in filas) for i in range(n)]
    disponible = ANCHO - 3 * (n - 1)
    anchos = natural[:]
    if sum(anchos) > disponible:
        # Reparto justo: las columnas cortas conservan su ancho; las largas se reparten el resto.
        restantes, presupuesto = list(range(n)), disponible
        anchos = [0] * n
        while restantes:
            cuota = presupuesto // len(restantes)
            cortas = [i for i in restantes if natural[i] <= cuota]
            if not cortas:
                for i in restantes:
                    anchos[i] = max(6, cuota)
                break
            for i in cortas:
                anchos[i] = natural[i]
                presupuesto -= natural[i]
                restantes.remove(i)
        sobra = disponible - sum(anchos)
        if sobra > 0:
            anchos[max(range(n), key=lambda i: natural[i] - anchos[i])] += sobra

    def partir(texto, w):
        return textwrap.wrap(texto, w, break_long_words=True, break_on_hyphens=False) or [""]
    envueltas = [[partir(c, anchos[i]) for i, c in enumerate(f)] for f in filas]
    altos = [max(len(c) for c in f) for f in envueltas]
    out = []
    for k, f in enumerate(envueltas):
        for j in range(altos[k]):
            out.append(" | ".join((f[i][j] if j < len(f[i]) else "").ljust(anchos[i]) for i in range(n)).rstrip())
        if k == 0:
            out.append("-+-".join("-" * a for a in anchos))
        elif k < len(envueltas) - 1 and (altos[k] > 1 or altos[k + 1] > 1):
            out.append("")      # separa las filas de varias líneas para que se lean
    return out


def convertir(md: str) -> str:
    lineas = md.splitlines()
    es_manual = any(l.strip() == "## Índice" for l in lineas)
    out: list[str] = []
    i, primera_h2 = 0, True
    while i < len(lineas):
        l = lineas[i]
        s = l.strip()
        if s.startswith("```"):
            i += 1
            while i < len(lineas) and not lineas[i].strip().startswith("```"):
                out.append("    " + lineas[i])
                i += 1
            out.append("")
            i += 1
            continue
        if s.startswith("|"):
            filas = []
            while i < len(lineas) and lineas[i].strip().startswith("|"):
                celdas = lineas[i].strip().strip("|").split("|")
                if not all(re.fullmatch(r"\s*:?-{2,}:?\s*", c) for c in celdas):
                    filas.append(celdas)
                i += 1
            out += _tabla(filas) + [""]
            continue
        if s.startswith("# "):
            t = _plano(s[2:]).upper()
            out += ["=" * ANCHO, t, "=" * ANCHO, ""]
        elif s.startswith("## "):
            t = _plano(s[3:]).upper()
            if es_manual and not primera_h2:
                out += ["*" * ANCHO, ""]
            primera_h2 = False
            out += [t, "-" * len(t), ""]
        elif s.startswith("### "):
            t = _plano(s[4:])
            out += [t, "~" * len(t), ""]
        elif re.match(r"^\s*[-*] ", l):
            nivel = (len(l) - len(l.lstrip())) // 2
            texto = _plano(re.sub(r"^\s*[-*] ", "", l))
            while i + 1 < len(lineas) and lineas[i + 1].startswith("  " * (nivel + 1)) and \
                    not re.match(r"^\s*([-*]|\d+\.) ", lineas[i + 1]):
                i += 1
                texto += " " + _plano(lineas[i].strip())
            pre = "  " + "    " * nivel
            out += _envolver(texto, pre + ("• " if nivel == 0 else "◦ "), pre + "  ")
            if not (i + 1 < len(lineas) and re.match(r"^\s*([-*]|\d+\.) ", lineas[i + 1])):
                out.append("")
        elif re.match(r"^\s*\d+\. ", l):
            m = re.match(r"^(\s*)(\d+)\. (.*)$", l)
            nivel = len(m.group(1)) // 2
            texto = _plano(m.group(3))
            while i + 1 < len(lineas) and lineas[i + 1].startswith("   ") and \
                    not re.match(r"^\s*([-*]|\d+\.) ", lineas[i + 1]):
                i += 1
                texto += " " + _plano(lineas[i].strip())
            pre = "  " + "    " * nivel
            marca = f"{m.group(2)}. "
            out += _envolver(texto, pre + marca, pre + " " * len(marca))
            if not (i + 1 < len(lineas) and re.match(r"^\s*([-*]|\d+\.) ", lineas[i + 1])):
                out.append("")
        elif s.startswith(">"):
            bloque = []
            while i < len(lineas) and lineas[i].strip().startswith(">"):
                bloque.append(re.sub(r"^\s*>\s?", "", lineas[i]))
                i += 1
            texto = _plano(" ".join(b.strip() for b in bloque if not b.strip().startswith("[!")))
            out += _envolver(texto, "    ") + [""]
            continue
        elif s in ("---", "***"):
            if not es_manual:          # en el manual, la separación la pone el título de sección
                out += ["-" * ANCHO, ""]
        elif not s:
            if out and out[-1] != "":
                out.append("")
        else:
            parrafo = [s]
            while i + 1 < len(lineas) and lineas[i + 1].strip() and not re.match(
                    r"^\s*(#|[-*] |\d+\. |\||>|```)", lineas[i + 1]):
                i += 1
                parrafo.append(lineas[i].strip())
            out += _envolver(_plano(" ".join(parrafo))) + [""]
        i += 1
    texto = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", texto).strip() + "\n"


def generar() -> list[str]:
    hechos = []
    for nombre in DOCS:
        md = ROOT / "docs" / f"{nombre}.md"
        if md.is_file():
            (ROOT / "docs" / f"{nombre}.txt").write_text(convertir(md.read_text(encoding="utf-8")),
                                                       encoding="utf-8", newline="\n")
            hechos.append(f"docs/{nombre}.txt")
    return hechos
