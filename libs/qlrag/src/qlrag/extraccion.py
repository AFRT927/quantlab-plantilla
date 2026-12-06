"""Extracción de PDFs a markdown con páginas (ADR-0028; contrato de ADR-0003).

Ruta por página: Docling detecta la estructura de cada página (texto, títulos, tablas, fórmulas, figuras,
zonas escaneadas) y aplica a cada elemento su modelo: TableFormer a las tablas, CodeFormula a las fórmulas
(LaTeX), OCR solo donde no hay capa de texto. Si Docling falla en un lote, esas páginas se extraen con el
texto del PDF (pypdfium2) y quedan marcadas para revisión: nunca se pierde una página en silencio.

Salida en `vault/raw/_procesado/<slug>/`:
  meta.yaml              título, autores, año, archivo original, huella
  NN-<capitulo>.md       texto con `<!-- p:N -->` al inicio de cada página original
  figuras/pNNNN-K.png    imágenes de las figuras, enlazadas desde el texto
  manifiesto.json        progreso por página, perfil, versiones, páginas para revisar, tiempos
  paginas/NNNN.md        trabajo intermedio por página (permite reanudar tras un apagado)
Idempotente: un PDF ya procesado con la misma huella y el mismo perfil no se repite.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import time
from pathlib import Path

import yaml

from . import __version__
from .config import PERFILES, PROCESADO, cargar, slug as hacer_slug
from .modelos import DOCLING

FORMATO = 1
_MATE = set("∑∫∏√∂∇≤≥≈≠±×÷∞∈∉⊂⊆∪∩∀∃→←↔⇒⇔αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΦΨΩ")


# ----------------------------------------------------------------------------- utilidades
_HUELLAS: dict = {}


def sha256(p: Path) -> str:
    """Huella del PDF, recordada por (ruta, tamaño, fecha) para no releer libros grandes en cada revisión."""
    from .config import RAG
    st = p.stat()
    clave = f"{p.resolve()}|{st.st_size}|{st.st_mtime_ns}"
    cache = RAG / ".huellas.json"
    if not _HUELLAS and cache.is_file():
        try:
            _HUELLAS.update(json.loads(cache.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
    if clave in _HUELLAS:
        return _HUELLAS[clave]
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    _HUELLAS[clave] = h.hexdigest()
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(_HUELLAS), encoding="utf-8")
    except OSError:
        pass
    return _HUELLAS[clave]


def _escribir_json(p: Path, data: dict) -> None:
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def leer_manifiesto(carpeta: Path) -> dict:
    try:
        return json.loads((carpeta / "manifiesto.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _abrir(pdf: Path):
    import pypdfium2 as pdfium
    return pdfium.PdfDocument(str(pdf))


# ----------------------------------------------------------------------------- triage
def triage(pdf: Path) -> list[dict]:
    """Clasificación barata de cada página con la capa de texto del PDF (sin modelos)."""
    doc = _abrir(pdf)
    out = []
    try:
        for i in range(len(doc)):
            page = doc[i]
            tp = page.get_textpage()
            txt = tp.get_text_range() or ""
            tp.close()
            page.close()
            lineas = [l for l in txt.splitlines() if l.strip()]
            numericas = sum(1 for l in lineas if len(re.findall(r"-?\d+[.,]?\d*%?", l)) >= 3)
            mate = sum(1 for c in txt if c in _MATE) + txt.count("=")
            out.append({"pagina": i + 1, "caracteres": len(txt.strip()),
                        "escaneada": len(txt.strip()) < 40,
                        "matematicas": mate, "lineas_numericas": numericas})
    finally:
        doc.close()
    return out


def texto_pdf(pdf: Path, paginas: list[int]) -> dict[int, str]:
    """Texto de la capa del PDF, sin modelos (respaldo y comparador)."""
    doc = _abrir(pdf)
    out = {}
    try:
        for p in paginas:
            page = doc[p - 1]
            tp = page.get_textpage()
            t = (tp.get_text_range() or "").replace("\r\n", "\n").replace("\r", "\n")
            tp.close()
            page.close()
            t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)            # guiones de fin de línea
            parrafos = [re.sub(r"\s*\n\s*", " ", b).strip() for b in re.split(r"\n\s*\n", t)]
            out[p] = "\n\n".join(b for b in parrafos if b)
    finally:
        doc.close()
    return out


def metadatos(pdf: Path) -> dict:
    doc = _abrir(pdf)
    try:
        m = {}
        try:
            m = doc.get_metadata_dict() or {}
        except Exception:  # noqa: BLE001
            pass
        toc = []
        try:
            for item in doc.get_toc():
                if getattr(item, "level", 1) != 0:
                    continue
                pi = getattr(item, "page_index", None)            # pypdfium2 4.x
                if pi is None:
                    dest = item.get_dest()                         # pypdfium2 5.x
                    pi = dest.get_index() if dest is not None else None
                titulo = item.get_title() if hasattr(item, "get_title") else getattr(item, "title", "")
                if pi is not None:
                    toc.append({"titulo": (titulo or "").strip(), "pagina": pi + 1})
        except Exception:  # noqa: BLE001
            pass
        anio = re.search(r"(19|20)\d{2}", m.get("CreationDate", "") or "")
        return {"titulo": (m.get("Title") or "").strip() or pdf.stem.replace("_", " "),
                "autores": [a.strip() for a in re.split(r"[;,&]| and ", m.get("Author") or "") if a.strip()],
                "anio": int(anio.group(0)) if anio else None, "paginas": len(doc), "capitulos": toc}
    finally:
        doc.close()


# ----------------------------------------------------------------------------- Docling
_CONV: dict = {}


def _convertidor(perfil: str):
    if perfil in _CONV:
        return _CONV[perfil]
    from .config import offline
    offline()
    from docling.datamodel.accelerator_options import AcceleratorOptions
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, TableFormerMode, TableStructureOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption
    import os
    p = PERFILES[perfil]
    opts = PdfPipelineOptions(
        artifacts_path=DOCLING if DOCLING.is_dir() else None,
        do_ocr=True, do_table_structure=True,
        table_structure_options=TableStructureOptions(
            do_cell_matching=True, mode=TableFormerMode.ACCURATE if p["tablas"] == "accurate" else TableFormerMode.FAST),
        do_formula_enrichment=p["formulas"], do_picture_description=p["descripcion_figuras"],
        generate_picture_images=True, images_scale=2.0,
        accelerator_options=AcceleratorOptions(num_threads=max(1, (os.cpu_count() or 2) - 1), device="auto"))
    conv = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    _CONV[perfil] = conv
    return conv


def version_extractor() -> dict:
    v = {"qlrag": __version__}
    try:
        from importlib.metadata import version
        v["docling"] = version("docling")
    except Exception:  # noqa: BLE001
        v["docling"] = None
    return v


def _figuras(doc, pagina: int, carpeta: Path) -> list[str]:
    bloques = []
    for k, pic in enumerate(getattr(doc, "pictures", []) or [], start=1):
        prov = getattr(pic, "prov", None) or []
        if not prov or prov[0].page_no != pagina:
            continue
        nombre = f"p{pagina:04d}-{k}.png"
        try:
            img = pic.get_image(doc)
            if img is not None:
                (carpeta / "figuras").mkdir(exist_ok=True)
                img.save(carpeta / "figuras" / nombre)
            else:
                nombre = ""
        except Exception:  # noqa: BLE001
            nombre = ""
        try:
            pie = (pic.caption_text(doc) or "").strip()
        except Exception:  # noqa: BLE001
            pie = ""
        desc = ""
        meta = getattr(pic, "meta", None)
        if meta is not None and getattr(meta, "description", None) is not None:
            desc = (getattr(meta.description, "text", "") or "").strip()
        partes = [f"**Figura (p. {pagina})**"] + ([pie] if pie else []) + ([f"Descripción: {desc}"] if desc else [])
        bloque = "> " + " ".join(partes)
        if nombre:
            bloque += f"\n> ![figura p. {pagina}](figuras/{nombre})"
        bloques.append(bloque)
    return bloques


def _docling_lote(pdf: Path, a: int, b: int, perfil: str, carpeta: Path) -> dict[int, str]:
    conv = _convertidor(perfil)
    res = conv.convert(str(pdf), page_range=(a, b), raises_on_error=True)
    doc = res.document
    claves = sorted(getattr(doc, "pages", {}) or {})
    desplazamiento = (a - 1) if claves and claves[0] == 1 and a != 1 and max(claves) <= b - a + 1 else 0
    out = {}
    for p in range(a, b + 1):
        md = doc.export_to_markdown(page_no=p - desplazamiento, image_placeholder="")
        figs = _figuras(doc, p - desplazamiento, carpeta)
        out[p] = "\n\n".join([md.strip()] + figs).strip()
    return out


# ----------------------------------------------------------------------------- calidad
def revisar(md: str, tri: dict, perfil: str, respaldo: bool) -> list[str]:
    motivos = []
    if respaldo:
        motivos.append("extraída sin modelos (solo la capa de texto del PDF)")
    texto = re.sub(r"<!--.*?-->|!\[.*?\]\(.*?\)", "", md)
    if tri["caracteres"] > 300 and len(texto.strip()) < 0.4 * tri["caracteres"]:
        motivos.append("posible pérdida de texto")
    if PERFILES[perfil]["formulas"] and "formula-not-decoded" in md:
        motivos.append("fórmulas sin convertir a LaTeX")
    for f in re.findall(r"\$\$(.+?)\$\$", md, flags=re.S):
        if f.count("{") != f.count("}"):
            motivos.append("fórmula con llaves desbalanceadas")
            break
    tokens = re.findall(r"\S+", texto)
    if len(tokens) > 40:
        buenas = sum(1 for t in tokens if re.fullmatch(r"[^\W\d_]{2,}[.,;:)]?", t))
        if buenas / len(tokens) < 0.45 and tri["escaneada"]:
            motivos.append("texto de OCR dudoso")
    return motivos


# ----------------------------------------------------------------------------- libro
def carpeta_para(pdf: Path) -> Path:
    """Carpeta estable del PDF: la que ya tenga su huella o ruta; si no, una nueva sin colisiones."""
    base = hacer_slug(pdf.stem)
    huella = sha256(pdf)
    candidatos = sorted(PROCESADO.glob(f"{base}*")) if PROCESADO.is_dir() else []
    for c in candidatos:
        m = leer_manifiesto(c)
        if m.get("sha256") == huella:
            return c
    for c in candidatos:
        m = leer_manifiesto(c)
        if m.get("archivo") == _rel(pdf):
            return c          # mismo archivo, contenido nuevo: se reprocesa en su carpeta
    c, n = PROCESADO / base, 2
    while c.exists():
        c, n = PROCESADO / f"{base}-{n}", n + 1
    return c


def _rel(pdf: Path) -> str:
    from qlcore.paths import ROOT
    try:
        return pdf.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(pdf)


def pendiente(pdf: Path) -> bool:
    c = carpeta_para(pdf)
    m = leer_manifiesto(c)
    return not (m.get("completo") and m.get("sha256") == sha256(pdf) and m.get("perfil") == cargar()["perfil"])


def procesar(pdf: Path, log=print, max_paginas: int | None = None, usar_docling: bool = True) -> dict:
    """Procesa (o reanuda) un PDF. `max_paginas` limita el trabajo de esta llamada (el vigilante avanza por tramos)."""
    cfg = cargar()
    perfil = cfg["perfil"]
    carpeta = carpeta_para(pdf)
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "paginas").mkdir(exist_ok=True)
    huella = sha256(pdf)
    m = leer_manifiesto(carpeta)
    if m.get("sha256") != huella or m.get("perfil") != perfil or m.get("formato") != FORMATO:
        for f in (carpeta / "paginas").glob("*.md"):
            f.unlink()
        meta = metadatos(pdf)
        m = {"formato": FORMATO, "slug": carpeta.name, "archivo": _rel(pdf), "sha256": huella,
             "perfil": perfil, "extractor": version_extractor(), "paginas_total": meta["paginas"],
             "hechas": [], "revision": {}, "segundos": {}, "completo": False,
             "iniciado": dt.datetime.now().isoformat(timespec="seconds")}
        (carpeta / "meta.yaml").write_text(yaml.safe_dump(
            {"titulo": meta["titulo"], "autores": meta["autores"], "anio": meta["anio"],
             "archivo": _rel(pdf), "sha256": huella, "paginas": meta["paginas"]},
            sort_keys=False, allow_unicode=True), encoding="utf-8")
        _escribir_json(carpeta / "manifiesto.json", m)
    if m.get("completo"):
        return m

    avisar_progreso(carpeta.name, pdf.name, len(set(m["hechas"])), m["paginas_total"], m["segundos"])
    tri = {t["pagina"]: t for t in triage(pdf)}
    hechas = set(m["hechas"])
    pendientes = [p for p in range(1, m["paginas_total"] + 1) if p not in hechas]
    if max_paginas:
        pendientes = pendientes[:max_paginas]
    lote = max(1, int(cfg["paginas_por_lote"]))
    tramos, actual = [], []
    for p in pendientes:
        if actual and (p != actual[-1] + 1 or len(actual) >= lote):
            tramos.append(actual)
            actual = []
        actual.append(p)
    if actual:
        tramos.append(actual)

    for tramo in tramos:
        a, b = tramo[0], tramo[-1]
        t0 = time.perf_counter()
        respaldo = not usar_docling
        paginas: dict[int, str] = {}
        if usar_docling:
            try:
                paginas = _docling_lote(pdf, a, b, perfil, carpeta)
            except Exception as e:  # noqa: BLE001 - se informa y se usa el respaldo
                log(f"  [aviso] Docling falló en pp. {a}-{b} ({type(e).__name__}: {e}); uso la capa de texto")
                respaldo = True
        if respaldo:
            paginas = texto_pdf(pdf, tramo)
        seg = (time.perf_counter() - t0) / len(tramo)
        for p in tramo:
            md = paginas.get(p, "")
            (carpeta / "paginas" / f"{p:04d}.md").write_text(md, encoding="utf-8")
            motivos = revisar(md, tri[p], perfil, respaldo)
            if motivos:
                m["revision"][str(p)] = motivos
            else:
                m["revision"].pop(str(p), None)
            m["segundos"][str(p)] = round(seg, 2)
            m["hechas"].append(p)
        _escribir_json(carpeta / "manifiesto.json", m)
        avisar_progreso(carpeta.name, pdf.name, len(set(m["hechas"])), m["paginas_total"], m["segundos"])
        log(f"  {carpeta.name}: páginas {a}-{b} listas ({len(m['hechas'])}/{m['paginas_total']})")

    if len(set(m["hechas"])) >= m["paginas_total"]:
        _ensamblar(pdf, carpeta, m)
        m["completo"] = True
        m["terminado"] = dt.datetime.now().isoformat(timespec="seconds")
        _escribir_json(carpeta / "manifiesto.json", m)
    return m


def avisar_progreso(libro: str, archivo: str, hechas: int, total: int, segundos: dict, fase: str = "extrayendo") -> None:
    """Deja en rag/progreso.json qué se está haciendo ahora (lo leen la app, la CLI y el agente)."""
    import os
    from .config import RAG
    seg = [float(v) for v in segundos.values()] if segundos else []
    try:
        RAG.mkdir(parents=True, exist_ok=True)
        _escribir_json(RAG / "progreso.json", {
            "pid": os.getpid(), "fase": fase, "libro": libro, "archivo": archivo, "hechas": hechas, "total": total,
            "segundos_por_pagina": round(sum(seg) / len(seg), 2) if seg else None,
            "actualizado": dt.datetime.now().isoformat(timespec="seconds")})
    except OSError:
        pass


def num_paginas(pdf: Path) -> int:
    doc = _abrir(pdf)
    try:
        return len(doc)
    finally:
        doc.close()


def _ensamblar(pdf: Path, carpeta: Path, m: dict) -> None:
    """Junta las páginas en capítulos `NN-<capitulo>.md` con marcadores `<!-- p:N -->` (ADR-0003)."""
    for f in carpeta.glob("[0-9][0-9]-*.md"):
        f.unlink()
    caps = metadatos(pdf)["capitulos"]
    cortes = [c for c in caps if 1 <= c["pagina"] <= m["paginas_total"]]
    if not cortes or cortes[0]["pagina"] != 1:
        cortes = [{"titulo": "inicio" if cortes else "texto", "pagina": 1}] + cortes
    for i, c in enumerate(cortes):
        fin = cortes[i + 1]["pagina"] - 1 if i + 1 < len(cortes) else m["paginas_total"]
        if fin < c["pagina"]:
            continue
        partes = []
        for p in range(c["pagina"], fin + 1):
            f = carpeta / "paginas" / f"{p:04d}.md"
            partes.append(f"<!-- p:{p} -->\n" + (f.read_text(encoding="utf-8") if f.is_file() else ""))
        nombre = f"{i + 1:02d}-{hacer_slug(c['titulo'])[:50] or 'capitulo'}.md"
        (carpeta / nombre).write_text("\n\n".join(partes).rstrip() + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------- lectura
_MARCA = re.compile(r"<!-- p:(\d+) -->")


def paginas_de(carpeta: Path) -> dict[int, str]:
    """Texto por página leído de los capítulos ensamblados (contrato de ADR-0003)."""
    out: dict[int, str] = {}
    for f in sorted(carpeta.glob("[0-9][0-9]-*.md")):
        partes = _MARCA.split(f.read_text(encoding="utf-8"))
        for i in range(1, len(partes) - 1, 2):
            out[int(partes[i])] = partes[i + 1].strip()
    return out


def libros() -> list[dict]:
    out = []
    for c in sorted(PROCESADO.iterdir()) if PROCESADO.is_dir() else []:
        m = leer_manifiesto(c)
        if not m:
            continue
        meta = {}
        if (c / "meta.yaml").is_file():
            meta = yaml.safe_load((c / "meta.yaml").read_text(encoding="utf-8")) or {}
        out.append({"slug": c.name, "titulo": meta.get("titulo"), "autores": meta.get("autores", []),
                    "anio": meta.get("anio"), "archivo": m.get("archivo"), "paginas": m.get("paginas_total"),
                    "hechas": len(set(m.get("hechas", []))), "completo": bool(m.get("completo")),
                    "perfil": m.get("perfil"), "por_revisar": len(m.get("revision", {})),
                    "sha256": m.get("sha256")})
    return out
