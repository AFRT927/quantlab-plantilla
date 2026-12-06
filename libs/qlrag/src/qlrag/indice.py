"""Índice híbrido y búsqueda citada (ADR-0012, ADR-0028; REQ-20).

- Índice en LanceDB (`rag/indice/`), un archivo por PC que viaja en el respaldo.
- Búsqueda híbrida: vía semántica (embeddings multilingües: preguntas en español, libros en inglés) y
  vía de palabras exactas (BM25 sobre el texto), fusionadas por rango recíproco (RRF); después un
  reordenador (cross-encoder) ordena los mejores candidatos.
- Cada resultado trae su cita: `([[slug]], p. N)`.
- El manifiesto registra el modelo (con su revisión fijada) y la versión del fragmentador: si cambian,
  se reconstruye el índice desde `_procesado/` sin volver a extraer los PDFs (REQ-24).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

from . import fragmentos as fr
from .config import INDICE, PROCESADO, cargar, offline
from .extraccion import leer_manifiesto, libros, paginas_de
from .modelos import carpeta_modelo, dispositivo, leer_lock

TABLA = "fragmentos"
FORMATO = 1


# ----------------------------------------------------------------------------- modelos
class Modelos:
    """Embeddings y reordenador cargados desde `.tools/models` (sin conexión)."""

    def __init__(self):
        offline()
        from sentence_transformers import CrossEncoder, SentenceTransformer
        cfg = cargar()
        dev = dispositivo()
        self._emb = SentenceTransformer(str(carpeta_modelo(cfg["modelo_embeddings"])), device=dev)
        self._rer = CrossEncoder(str(carpeta_modelo(cfg["modelo_reordenador"])), device=dev)

    def embeber(self, textos: list[str]) -> np.ndarray:
        return np.asarray(self._emb.encode(textos, batch_size=8, normalize_embeddings=True,
                                           show_progress_bar=False), dtype="float32")

    def reordenar(self, pregunta: str, textos: list[str]) -> list[float]:
        return [float(x) for x in self._rer.predict([(pregunta, t) for t in textos], batch_size=8,
                                                     show_progress_bar=False)]


_MOD: list = []
FABRICA = Modelos   # las pruebas lo reemplazan por modelos simulados


def modelos() -> Modelos:
    if not _MOD:
        _MOD.append(FABRICA())
    return _MOD[0]


def identidad_modelos() -> dict:
    cfg = cargar()
    lock = leer_lock()
    e = lock.get(carpeta_modelo(cfg["modelo_embeddings"]).name, {})
    return {"embeddings": cfg["modelo_embeddings"], "revision": e.get("revision"), "fragmentador": fr.VERSION,
            "formato": FORMATO}


# ----------------------------------------------------------------------------- manifiesto
def _man_path() -> Path:
    return INDICE / "manifiesto.json"


def manifiesto() -> dict:
    try:
        return json.loads(_man_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _guardar_man(m: dict) -> None:
    INDICE.mkdir(parents=True, exist_ok=True)
    tmp = _man_path().with_suffix(".tmp")
    tmp.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(_man_path())


def compatible() -> bool:
    m = manifiesto()
    return bool(m) and m.get("identidad") == identidad_modelos()


def _db():
    import lancedb
    INDICE.mkdir(parents=True, exist_ok=True)
    return lancedb.connect(str(INDICE))


def _existe(db) -> bool:
    lt = db.list_tables()
    return TABLA in (list(lt.tables) if hasattr(lt, "tables") else list(lt))


def _tabla(db, dim: int | None = None):
    if _existe(db):
        return db.open_table(TABLA)
    if dim is None:
        return None
    import pyarrow as pa
    schema = pa.schema([
        ("id", pa.string()), ("libro", pa.string()), ("titulo", pa.string()), ("pagina", pa.int32()),
        ("pagina_fin", pa.int32()), ("seccion", pa.string()), ("texto", pa.string()), ("contexto", pa.string()),
        ("figuras", pa.list_(pa.string())), ("buscable", pa.string()), ("vector", pa.list_(pa.float32(), dim))])
    return db.create_table(TABLA, schema=schema)


def pendientes_indice() -> dict:
    """Qué libros procesados faltan o sobran en el índice."""
    m = manifiesto() if compatible() else {}
    en_indice = m.get("libros", {})
    completos = {b["slug"]: b for b in libros() if b["completo"]}
    faltan = [s for s, b in completos.items()
              if en_indice.get(s, {}).get("sha256") != b["sha256"] or en_indice.get(s, {}).get("perfil") != b["perfil"]]
    sobran = [s for s in en_indice if s not in completos]
    return {"faltan": faltan, "sobran": sobran, "reconstruir": bool(manifiesto()) and not compatible()}


def actualizar(log=print) -> dict:
    """Converge el índice con `_procesado/`. Idempotente; si cambió el modelo o el fragmentador, reconstruye."""
    p = pendientes_indice()
    db = _db()
    if p["reconstruir"] or not manifiesto():
        if _existe(db):
            db.drop_table(TABLA)
        man = {"identidad": identidad_modelos(), "libros": {}}
        p = {"faltan": [b["slug"] for b in libros() if b["completo"]], "sobran": [], "reconstruir": False}
        if man["libros"] == {} and p["faltan"]:
            log("  índice nuevo o incompatible con los modelos actuales: se reconstruye desde _procesado/")
    else:
        man = manifiesto()
    if not p["faltan"] and not p["sobran"]:
        _guardar_man(man)
        return {"indexados": [], "retirados": [], "fragmentos": _contar(db)}
    cfg = cargar()
    tabla = _tabla(db)
    for s in p["sobran"]:
        if tabla is not None:
            tabla.delete(f"libro = '{_seguro(s)}'")
        man["libros"].pop(s, None)
    hechos = []
    for s in p["faltan"]:
        carpeta = PROCESADO / s
        m = leer_manifiesto(carpeta)
        meta_titulo = next((b["titulo"] for b in libros() if b["slug"] == s), s) or s
        frs = fr.fragmentar(s, meta_titulo, paginas_de(carpeta), cfg["fragmento_caracteres"])
        if not frs:
            log(f"  [aviso] {s}: sin texto que indexar")
            continue
        vecs = []
        for i in range(0, len(frs), 64):
            vecs.append(modelos().embeber([f.para_indexar for f in frs[i:i + 64]]))
        vec = np.vstack(vecs)
        tabla = _tabla(db, vec.shape[1])
        tabla.delete(f"libro = '{_seguro(s)}'")
        tabla.add([{"id": f.id, "libro": f.libro, "titulo": f.titulo, "pagina": f.pagina, "pagina_fin": f.pagina_fin,
                    "seccion": f.seccion, "texto": f.texto, "contexto": f.contexto, "figuras": f.figuras,
                    "buscable": f.para_indexar, "vector": v.tolist()} for f, v in zip(frs, vec)])
        man["libros"][s] = {"sha256": m.get("sha256"), "perfil": m.get("perfil"), "fragmentos": len(frs)}
        man["dimension"] = int(vec.shape[1])
        _guardar_man(man)
        hechos.append(s)
        log(f"  indexado {s}: {len(frs)} fragmentos")
    tabla = _tabla(db)
    if tabla is not None and _contar(db):
        from lancedb.index import FTS
        tabla.create_index("buscable", config=FTS(), replace=True)   # índice de palabras exactas (BM25)
    _guardar_man(man)
    return {"indexados": hechos, "retirados": p["sobran"], "fragmentos": _contar(db)}


def _contar(db) -> int:
    t = _tabla(db)
    return t.count_rows() if t is not None else 0


def _seguro(s: str) -> str:
    if not re.fullmatch(r"[a-z0-9-]+", s or ""):
        raise ValueError(f"Identificador de libro no válido: {s!r}")
    return s


# ----------------------------------------------------------------------------- búsqueda
def buscar(pregunta: str, k: int = 5, libro: str | None = None) -> list[dict]:
    if not pregunta.strip():
        return []
    db = _db()
    tabla = _tabla(db)
    if tabla is None:
        return []
    cfg = cargar()
    n = int(cfg["candidatos"])
    filtro = f"libro = '{_seguro(libro)}'" if libro else None
    qv = modelos().embeber([pregunta])[0]
    sem = tabla.search(qv).metric("cosine")
    sem = (sem.where(filtro, prefilter=True) if filtro else sem).limit(n).to_list()
    try:
        lex = tabla.search(pregunta, query_type="fts")
        lex = (lex.where(filtro, prefilter=True) if filtro else lex).limit(n).to_list()
    except Exception:  # noqa: BLE001 - sin índice de texto todavía: solo vía semántica
        lex = []
    # Fusión por rango recíproco (k=60, valor estándar).
    puntos: dict[str, float] = {}
    filas: dict[str, dict] = {}
    for lista in (sem, lex):
        for r, fila in enumerate(lista):
            puntos[fila["id"]] = puntos.get(fila["id"], 0.0) + 1.0 / (60 + r + 1)
            filas[fila["id"]] = fila
    orden = sorted(puntos, key=puntos.get, reverse=True)[: int(cfg["reordenar"])]
    if not orden:
        return []
    puntajes = modelos().reordenar(pregunta, [filas[i]["buscable"] for i in orden])
    final = sorted(zip(orden, puntajes), key=lambda x: x[1], reverse=True)[:k]
    out = []
    for i, s in final:
        f = filas[i]
        pag = f["pagina"] if f["pagina"] == f["pagina_fin"] else f"{f['pagina']}-{f['pagina_fin']}"
        out.append({"libro": f["libro"], "titulo": f["titulo"], "pagina": int(f["pagina"]),
                    "pagina_fin": int(f["pagina_fin"]), "seccion": f["seccion"], "texto": f["texto"],
                    "figuras": [f"vault/raw/_procesado/{f['libro']}/{x}" for x in (f["figuras"] or [])],
                    "puntaje": round(s, 4), "cita": f"([[{f['libro']}]], p. {pag})"})
    return out


def estado() -> dict:
    db = _db() if INDICE.is_dir() else None
    m = manifiesto()
    return {"fragmentos": _contar(db) if db is not None else 0, "libros": len(m.get("libros", {})),
            "compatible": compatible() if m else None, **pendientes_indice()}
