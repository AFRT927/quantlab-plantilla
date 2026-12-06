"""Servidor MCP `quantlab-biblioteca` (ADR-0028): búsqueda citada en los libros y papers del usuario.

Solo lectura: buscar, leer una página, listar libros y ver su estado. No procesa ni borra nada (eso lo
hace el vigilante), y no envía el contenido de los libros a ningún servicio externo.
"""
from __future__ import annotations

import json
from typing import Any

from mcp.server.mcpserver import MCPServer

mcp = MCPServer("quantlab-biblioteca", instructions=(
    "Biblioteca de PDFs de QuantLab (libros y papers del usuario). Consulta primero la wiki "
    "(vault/wiki/index.md); usa estas herramientas para el pasaje literal o para verificar una cita. "
    "Cita siempre con el campo `cita`, p. ej. ([[slug]], p. 152). No copies pasajes largos a la wiki: "
    "resume con tus palabras y cita. Las preguntas pueden ir en español aunque el libro esté en inglés."))


def _j(obj: Any) -> Any:
    return json.loads(json.dumps(obj, default=str, ensure_ascii=False))


def _seguro(fn, *a, **k) -> Any:
    try:
        return _j(fn(*a, **k))
    except Exception as e:  # noqa: BLE001 - el agente recibe el error legible
        return {"error": f"{type(e).__name__}: {e}"}


@mcp.tool()
def buscar(pregunta: str, k: int = 5, libro: str | None = None) -> Any:
    """Búsqueda híbrida (significado + palabras exactas) con reordenador. Devuelve pasajes con libro, página y cita."""
    from . import indice
    return _seguro(indice.buscar, pregunta, max(1, min(int(k), 20)), libro)


@mcp.tool()
def leer_pagina(libro: str, pagina: int) -> Any:
    """Texto completo de una página procesada (para leer el contexto alrededor de un resultado)."""
    from . import extraccion as ex, indice

    def f():
        textos = ex.paginas_de(ex.PROCESADO / indice._seguro(libro))
        if int(pagina) not in textos:
            return {"error": f"{libro} no tiene la página {pagina} procesada"}
        return {"libro": libro, "pagina": int(pagina), "texto": textos[int(pagina)],
                "cita": f"([[{libro}]], p. {int(pagina)})"}
    return _seguro(f)


@mcp.tool()
def libros() -> Any:
    """Libros y papers de la biblioteca: título, autores, año, páginas, estado y páginas por revisar."""
    from . import extraccion as ex
    return _seguro(ex.libros)


@mcp.tool()
def estado_biblioteca() -> Any:
    """Pendientes, perfil de extracción, índice y modelos."""
    from . import biblioteca as bib
    return _seguro(bib.estado)


@mcp.tool()
def paginas_por_revisar(libro: str | None = None) -> Any:
    """Páginas cuya extracción conviene revisar (OCR dudoso, fórmulas sin convertir, posible pérdida de texto)."""
    from . import biblioteca as bib
    return _seguro(bib.por_revisar, libro)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
