"""Comparador de perfiles de extracción con los PDFs del usuario (ADR-0028).

Toma una muestra de páginas de cada tipo (fórmulas, tablas, escaneadas, texto), las procesa con cada
perfil y genera un informe HTML local: la página original junto a lo que sacó cada perfil, con el tiempo
por página y la proyección para toda la biblioteca en este PC. Los libros no salen del PC.
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import io
import time
import webbrowser
from pathlib import Path

from . import extraccion as ex
from .config import COMPARACIONES, PERFILES, cargar, pdfs as todos_pdfs, slug

CUOTAS = {"formulas": 4, "tablas": 3, "escaneada": 2, "texto": 1}


def categoria(t: dict) -> str:
    if t["escaneada"]:
        return "escaneada"
    if t["matematicas"] >= 8:
        return "formulas"
    if t["lineas_numericas"] >= 4:
        return "tablas"
    return "texto"


def muestrear(pdf: Path, n: int = 10) -> list[tuple[int, str]]:
    tri = ex.triage(pdf)
    por_cat: dict[str, list[dict]] = {c: [] for c in CUOTAS}
    for t in tri:
        por_cat[categoria(t)].append(t)
    clave = {"formulas": "matematicas", "tablas": "lineas_numericas", "escaneada": "pagina", "texto": "caracteres"}
    elegidas: list[tuple[int, str]] = []
    for cat, cuota in CUOTAS.items():
        cands = sorted(por_cat[cat], key=lambda t: t[clave[cat]], reverse=True)[: cuota * 4]
        cands = sorted(cands, key=lambda t: t["pagina"])
        paso = max(1, len(cands) // max(1, cuota))
        elegidas += [(t["pagina"], cat) for t in cands[::paso][:cuota]]
    resto = [t for t in tri if t["pagina"] not in {p for p, _ in elegidas}]
    while len(elegidas) < min(n, len(tri)) and resto:
        t = resto.pop(len(resto) // 2)
        elegidas.append((t["pagina"], categoria(t)))
    return sorted(elegidas[:n])


def _imagen(pdf: Path, pagina: int) -> str:
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(pdf))
    try:
        img = doc[pagina - 1].render(scale=1.4).to_pil()
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode()
    finally:
        doc.close()


def _convertir(pdf: Path, pagina: int, perfil: str) -> tuple[str, str, float]:
    conv = ex._convertidor(perfil)
    t0 = time.perf_counter()
    res = conv.convert(str(pdf), page_range=(pagina, pagina), raises_on_error=True)
    seg = time.perf_counter() - t0
    doc = res.document
    claves = sorted(getattr(doc, "pages", {}) or {})
    p = pagina if pagina in claves or not claves else claves[0]
    cuerpo = doc.export_to_html(page_no=p, formula_to_mathml=True)
    md = doc.export_to_markdown(page_no=p, image_placeholder="<!-- figura -->")
    return cuerpo, md, seg


def _cuerpo(html_doc: str) -> str:
    i, j = html_doc.find("<body"), html_doc.rfind("</body>")
    if i < 0 or j < 0:
        return html_doc
    return html_doc[html_doc.find(">", i) + 1: j]


def comparar(archivos: list[Path] | None = None, paginas: int = 10, perfiles: list[str] | None = None,
             log=print, abrir: bool = True) -> Path:
    archivos = archivos or todos_pdfs()[:3]
    if not archivos:
        raise FileNotFoundError("No hay PDFs en vault/raw/libros ni vault/raw/papers")
    perfiles = perfiles or list(PERFILES)
    tiempos: dict[str, dict[str, list[float]]] = {p: {c: [] for c in CUOTAS} for p in perfiles}
    secciones = []
    for perfil in perfiles:            # calentamiento: la carga de modelos no cuenta en el tiempo por página
        log(f"Cargando modelos del perfil '{perfil}'...")
        _convertir(archivos[0], 1, perfil)
    for pdf in archivos:
        muestra = muestrear(pdf, paginas)
        texto = ex.texto_pdf(pdf, [p for p, _ in muestra])
        for pagina, cat in muestra:
            log(f"{pdf.name} p. {pagina} ({cat})")
            cols = [("Texto del PDF (sin modelos)", "<pre>" + html.escape(texto.get(pagina, "")) + "</pre>", "", None)]
            for perfil in perfiles:
                try:
                    cuerpo, md, seg = _convertir(pdf, pagina, perfil)
                    tiempos[perfil][cat].append(seg)
                    cols.append((f"Perfil «{perfil}»", _cuerpo(cuerpo), md, seg))
                except Exception as e:  # noqa: BLE001
                    cols.append((f"Perfil «{perfil}»", f"<p class='err'>Falló: {html.escape(str(e))}</p>", "", None))
            celdas = "".join(
                f"<div class='col'><h4>{html.escape(t)}{f' · {s:.1f} s' if s is not None else ''}</h4>"
                f"<div class='out'>{c}</div>"
                + (f"<details><summary>Markdown</summary><pre>{html.escape(m)}</pre></details>" if m else "")
                + "</div>" for t, c, m, s in cols)
            secciones.append(
                f"<section><h3>{html.escape(pdf.name)} · página {pagina} · tipo: {cat}</h3>"
                f"<div class='fila'><div class='col orig'><h4>Página original</h4>"
                f"<img alt='página {pagina}' src='data:image/png;base64,{_imagen(pdf, pagina)}'></div>{celdas}</div></section>")

    # Proyección para toda la biblioteca en este PC.
    conteo = {c: 0 for c in CUOTAS}
    for pdf in todos_pdfs() or archivos:
        for t in ex.triage(pdf):
            conteo[categoria(t)] += 1
    filas = []
    for perfil in perfiles:
        prom = {c: (sum(v) / len(v)) if v else None for c, v in tiempos[perfil].items()}
        conocidos = [x for x in prom.values() if x is not None]
        base = sum(conocidos) / len(conocidos) if conocidos else 0
        horas = sum(conteo[c] * (prom[c] if prom[c] is not None else base) for c in CUOTAS) / 3600
        filas.append(f"<tr><td><b>{perfil}</b><br><small>{html.escape(PERFILES[perfil]['texto'])}</small></td>"
                     + "".join(f"<td>{'—' if prom[c] is None else f'{prom[c]:.1f} s'}</td>" for c in CUOTAS)
                     + f"<td><b>{horas:.1f} h</b></td></tr>")
    total = sum(conteo.values())
    actual = cargar()["perfil"]
    salida = COMPARACIONES / f"{dt.datetime.now():%Y%m%d-%H%M}-{slug(archivos[0].stem)[:40]}.html"
    COMPARACIONES.mkdir(parents=True, exist_ok=True)
    salida.write_text(_PLANTILLA.format(
        fecha=f"{dt.datetime.now():%Y-%m-%d %H:%M}", actual=actual, total=total,
        conteo=" · ".join(f"{c}: {n}" for c, n in conteo.items()), filas="".join(filas),
        cats="".join(f"<th>{c}</th>" for c in CUOTAS), secciones="".join(secciones)), encoding="utf-8")
    if abrir:
        try:
            webbrowser.open(salida.as_uri())
        except Exception:  # noqa: BLE001
            pass
    return salida


_PLANTILLA = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Comparación de lectores</title>
<style>
:root{{--bg:#fff;--fg:#1d1d1f;--mut:#6e6e73;--bd:#d9d9de;--card:#f6f6f8;--acc:#257de0}}
@media (prefers-color-scheme:dark){{:root{{--bg:#151517;--fg:#ececf0;--mut:#a1a1aa;--bd:#33333a;--card:#1e1e22;--acc:#338ced}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;margin:0;padding:16px 24px}}
h1{{font-size:22px;margin:4px 0}} h3{{margin:28px 0 8px;font-size:16px}} h4{{margin:0 0 6px;font-size:13px;color:var(--mut)}}
small,.mut{{color:var(--mut)}} table{{border-collapse:collapse;margin:8px 0 16px}} td,th{{border:1px solid var(--bd);padding:6px 10px;text-align:left;vertical-align:top}}
.fila{{display:flex;gap:12px;overflow-x:auto}} .col{{flex:0 0 360px;background:var(--card);border:1px solid var(--bd);border-radius:8px;padding:10px;max-height:720px;overflow:auto}}
.orig img{{width:100%;border:1px solid var(--bd)}} pre{{white-space:pre-wrap;font-size:12px}} .err{{color:#d03b3b}}
.out table{{font-size:12px}} .out img{{max-width:100%}}
</style></head><body>
<h1>Comparación de perfiles de extracción</h1>
<p class="mut">{fecha} · perfil configurado ahora: <b>{actual}</b> · páginas en la biblioteca: {total} ({conteo})</p>
<p>Compara cada columna con la página original: ¿las fórmulas son correctas?, ¿las tablas conservan filas y columnas?,
¿se leyó bien el texto escaneado? Luego dile a Claude qué perfil prefieres (por ejemplo, <i>"usa el perfil formulas"</i>).</p>
<table><tr><th>Perfil</th>{cats}<th>Tiempo estimado para toda la biblioteca en este PC</th></tr>{filas}</table>
<p class="mut">Tiempo por página según el tipo de página. La primera carga de modelos no cuenta.</p>
{secciones}
</body></html>"""
