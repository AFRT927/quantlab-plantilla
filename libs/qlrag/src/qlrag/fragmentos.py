"""Fragmentación por estructura con recuperación contextual (ADR-0012, ADR-0028).

- Se respetan los bloques: una tabla o una fórmula display nunca se parte.
- Los títulos (`#`) definen la sección vigente; cada fragmento lleva un contexto que lo sitúa:
  "<título del libro> — <sección>". Ese contexto se indexa junto al texto, sin modelo de lenguaje
  (barato, reproducible y sin enviar los libros a ningún servicio).
- Cada fragmento conoce su página inicial y final para citar ([[slug]], p. N).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

VERSION = 1   # cambiarla obliga a reindexar (no a reextraer)


@dataclass
class Fragmento:
    id: str
    libro: str
    titulo: str
    pagina: int
    pagina_fin: int
    seccion: str
    texto: str
    figuras: list[str] = field(default_factory=list)

    @property
    def contexto(self) -> str:
        return f"{self.titulo} — {self.seccion}" if self.seccion else self.titulo

    @property
    def para_indexar(self) -> str:
        return f"{self.contexto}\n{self.texto}"


def _bloques(md: str) -> list[str]:
    """Bloques separados por líneas en blanco, pero con tablas y fórmulas `$$...$$` enteras."""
    bloques, actual, en_formula = [], [], False
    for linea in md.splitlines():
        s = linea.strip()
        if s.startswith("$$") and not (len(s) > 2 and s.endswith("$$") and s != "$$"):
            en_formula = not en_formula
            actual.append(linea)
            if not en_formula:
                bloques.append("\n".join(actual))
                actual = []
            continue
        if en_formula:
            actual.append(linea)
            continue
        es_tabla = s.startswith("|")
        if not s:
            if actual:
                bloques.append("\n".join(actual))
                actual = []
            continue
        if actual and (actual[-1].strip().startswith("|") != es_tabla):
            bloques.append("\n".join(actual))
            actual = []
        actual.append(linea)
    if actual:
        bloques.append("\n".join(actual))
    return [b for b in bloques if b.strip()]


def fragmentar(libro: str, titulo: str, paginas: dict[int, str], max_chars: int = 1800) -> list[Fragmento]:
    out: list[Fragmento] = []
    seccion = ""
    buf: list[str] = []
    ini = fin = None
    figs: list[str] = []

    def cerrar():
        nonlocal buf, ini, fin, figs
        if buf and ini is not None:
            texto = "\n\n".join(buf).strip()
            if texto:
                out.append(Fragmento(f"{libro}:{ini}:{len(out) + 1}", libro, titulo, ini, fin, seccion, texto, figs))
        buf, ini, fin, figs = [], None, None, []

    for p in sorted(paginas):
        for b in _bloques(paginas[p]):
            h = re.match(r"^(#{1,6})\s+(.+)$", b.strip())
            if h and "\n" not in b.strip():
                cerrar()
                seccion = h.group(2).strip()[:160]
                continue
            largo = sum(len(x) for x in buf)
            if buf and largo + len(b) > max_chars:
                ultimo = buf[-1] if len(buf[-1]) < max_chars // 4 and not buf[-1].lstrip().startswith(("|", "$$")) else None
                pfin = fin
                cerrar()
                if ultimo:                       # solapamiento: el último párrafo corto abre el siguiente
                    buf, ini, fin = [ultimo], pfin, pfin
            if ini is None:
                ini = p
            fin = p
            buf.append(b)
            figs += re.findall(r"\]\((figuras/[^)]+)\)", b)
            if len(b) > max_chars * 2:          # un bloque gigante (tabla enorme) va solo
                cerrar()
    cerrar()
    return out
