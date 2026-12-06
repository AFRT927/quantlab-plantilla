"""Modelos de la biblioteca: descarga con versión fijada y verificación por SHA256 (ADR-0028, REQ-03, REQ-05).

Cómo se fija la versión sin depender de lo que publique hoy cada proyecto ("confianza en el primer uso"):
- El primer PC que descarga un modelo anota en `config/modelos.lock.yaml` (versionado) la revisión exacta
  (commit de Hugging Face) y el SHA256 de cada archivo.
- Cualquier otro PC descarga **esa** revisión y comprueba cada SHA256. Así el índice construido en un PC
  sirve en otro: mismos modelos, mismos vectores.
- En ejecución todo se carga desde `.tools/models` sin conexión (`config.offline()`).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import yaml

from .config import LOCK_MODELOS, MODELOS, cargar

DOCLING = MODELOS / "docling"
ESTAMPA = MODELOS / ".verificado.json"

# Archivos que trae cada repositorio pero el laboratorio no usa (ADR-0029): copias en otros formatos
# (ONNX), cabezas de búsqueda que no se usan, imágenes de la documentación. No se descargan, y si ya
# estaban se borran y salen del lock. Ahorra varios GB por PC.
PODA = {
    "BAAI--bge-m3": ["onnx/*", "imgs/*", "*.jpg", "*.webp", "colbert_linear.pt", "sparse_linear.pt"],
    "BAAI--bge-reranker-v2-m3": ["assets/*"],
    "docling/HuggingFaceTB--SmolVLM-256M-Instruct": ["onnx/*"],
}
# Licencia de los modelos sin ficha con metadatos (verificada en la documentación oficial del proyecto).
LICENCIAS_CONOCIDAS = {"docling/RapidOcr": "apache-2.0"}


# ----------------------------------------------------------------------------- utilidades
def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _archivos(carpeta: Path) -> list[Path]:
    return sorted(f for f in carpeta.rglob("*") if f.is_file() and ".cache" not in f.relative_to(carpeta).parts)


def _huella_rapida(carpeta: Path) -> str:
    fs = _archivos(carpeta)
    return f"{len(fs)}:{sum(f.stat().st_size for f in fs)}:{max((f.stat().st_mtime_ns for f in fs), default=0)}"


def _revision_hf(carpeta: Path) -> str | None:
    """Commit de Hugging Face que dejó `snapshot_download(local_dir=...)` en sus metadatos."""
    meta = carpeta / ".cache" / "huggingface" / "download"
    revs = set()
    for m in meta.rglob("*.metadata") if meta.is_dir() else []:
        primera = m.read_text(encoding="utf-8", errors="ignore").splitlines()[:1]
        if primera and len(primera[0].strip()) == 40:
            revs.add(primera[0].strip())
    return revs.pop() if len(revs) == 1 else None


def leer_lock() -> dict:
    if not LOCK_MODELOS.is_file():
        return {}
    return (yaml.safe_load(LOCK_MODELOS.read_text(encoding="utf-8")) or {}).get("modelos", {}) or {}


def _escribir_lock(modelos: dict) -> None:
    LOCK_MODELOS.write_text(
        "# Modelos de la biblioteca con versión fijada (ADR-0028). GENERADO por `lab biblioteca modelos`.\n"
        "# Versionado: todos los PCs descargan exactamente estas revisiones y verifican cada SHA256.\n"
        + yaml.safe_dump({"modelos": modelos}, sort_keys=True, allow_unicode=True), encoding="utf-8", newline="\n")


def _podable(clave: str, rel: str) -> bool:
    import fnmatch
    return any(fnmatch.fnmatch(rel, pat) for pat in PODA.get(clave, []))


def licencia(clave: str, carpeta: Path) -> str | None:
    """Licencia declarada en la ficha del modelo (README.md, campo `license:`)."""
    if clave in LICENCIAS_CONOCIDAS:
        return LICENCIAS_CONOCIDAS[clave]
    ficha = carpeta / "README.md"
    if ficha.is_file():
        import re
        texto = ficha.read_text(encoding="utf-8", errors="ignore")
        if texto.startswith("---"):
            m = re.search(r"^license:\s*([^\s#]+)", texto.split("---", 2)[1], flags=re.M)
            if m:
                return m.group(1).strip().strip("'\"")
    return None


def _entrada(clave: str, carpeta: Path, repo: str | None) -> dict:
    return {"repo": repo, "revision": _revision_hf(carpeta), "fijado": dt.date.today().isoformat(),
            "licencia": licencia(clave, carpeta),
            "archivos": {rel: _sha256(f) for f in _archivos(carpeta)
                         if not _podable(clave, rel := f.relative_to(carpeta).as_posix())}}


def podar(lock: dict, log=print) -> bool:
    """Borra los archivos que el laboratorio no usa y los quita del lock. Devuelve si cambió el lock."""
    cambio = False
    for clave, e in lock.items():
        carpeta = MODELOS / clave
        sobran = [r for r in e.get("archivos", {}) if _podable(clave, r)]
        if carpeta.is_dir():
            sobran_disco = [f for f in _archivos(carpeta) if _podable(clave, f.relative_to(carpeta).as_posix())]
            liberado = 0
            for f in sobran_disco:
                try:
                    tam = f.stat().st_size
                    f.unlink()
                    liberado += tam
                except OSError:      # en uso por otro proceso: se borra en la próxima instalación
                    pass
            for d in sorted((x for x in carpeta.rglob("*") if x.is_dir()), reverse=True):
                if not any(d.iterdir()):
                    d.rmdir()
            if sobran_disco:
                log(f"  {clave}: {len(sobran_disco)} archivo(s) que no se usan borrados ({liberado / 1e9:.2f} GB liberados)")
        for r in sobran:
            del e["archivos"][r]
            cambio = True
        if "licencia" not in e:
            e["licencia"] = licencia(clave, carpeta) if carpeta.is_dir() else None
            cambio = True
    return cambio


def carpeta_modelo(repo: str) -> Path:
    return MODELOS / repo.replace("/", "--")


# ----------------------------------------------------------------------------- descarga
def _bajar(repo: str, revision: str | None, destino: Path) -> None:
    from huggingface_hub import snapshot_download
    clave = destino.relative_to(MODELOS).as_posix()
    snapshot_download(repo_id=repo, revision=revision, local_dir=destino, ignore_patterns=PODA.get(clave) or None)


def _bajar_docling_sin_lock(solo_ocr: bool = False) -> None:
    from docling.utils.model_downloader import download_models
    # Todo lo que pueden necesitar los tres perfiles: cambiar de perfil no exige descargar nada más.
    todo = not solo_ocr
    download_models(output_dir=DOCLING, progress=True, with_layout=todo, with_tableformer=todo,
                    with_code_formula=todo, with_picture_classifier=False, with_smolvlm=todo,
                    with_rapidocr=True, with_easyocr=False)


def descargar(log=print) -> dict:
    """Converge `.tools/models` al lock (o crea el lock en el primer PC). Idempotente."""
    import os
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    os.environ.setdefault("HF_HOME", str(MODELOS / ".hf"))
    cfg = cargar()
    lock = leer_lock()
    nuevos, problemas = [], []

    # 1) Modelos de Docling (extracción).
    docl = {k: v for k, v in lock.items() if k.startswith("docling/")}
    if docl:
        for clave, e in docl.items():
            destino = MODELOS / clave
            if verificar_entrada(clave, e, rapido=True):
                continue
            if e.get("repo") and e.get("revision"):
                log(f"  descargando {e['repo']} @ {e['revision'][:10]}")
                _bajar(e["repo"], e["revision"], destino)
            else:
                log("  descargando modelos de OCR de Docling (sin repositorio fijable; se verifican por SHA256)")
                _bajar_docling_sin_lock(solo_ocr=True)
    else:
        log("  primera descarga de los modelos de extracción (Docling): se fijarán sus revisiones")
        _bajar_docling_sin_lock()
        for carpeta in sorted(p for p in DOCLING.iterdir() if p.is_dir()):
            clave = f"docling/{carpeta.name}"
            repo = carpeta.name.replace("--", "/") if _revision_hf(carpeta) else None
            lock[clave] = _entrada(clave, carpeta, repo)
            nuevos.append(clave)

    # 2) Embeddings y reordenador.
    for repo in (cfg["modelo_embeddings"], cfg["modelo_reordenador"]):
        clave = carpeta_modelo(repo).name
        destino = carpeta_modelo(repo)
        if clave in lock:
            if not verificar_entrada(clave, lock[clave], rapido=True):
                log(f"  descargando {repo} @ {lock[clave]['revision'][:10]}")
                _bajar(repo, lock[clave]["revision"], destino)
        else:
            log(f"  primera descarga de {repo}: se fijará su revisión")
            _bajar(repo, None, destino)
            lock[clave] = _entrada(clave, destino, repo)
            nuevos.append(clave)

    if podar(lock, log=log) or nuevos:
        _escribir_lock(lock)
    for clave, e in lock.items():
        if clave in nuevos:
            continue
        if not verificar_entrada(clave, e):
            problemas.append(clave)
    return {"fijados_ahora": nuevos, "verificados": len(lock) - len(nuevos) - len(problemas),
            "con_problemas": problemas}


# ----------------------------------------------------------------------------- verificación
def _estampas() -> dict:
    try:
        return json.loads(ESTAMPA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def verificar_entrada(clave: str, e: dict, rapido: bool = False) -> bool:
    """¿La carpeta tiene exactamente los archivos del lock? `rapido` acepta la estampa de una verificación previa."""
    carpeta = MODELOS / clave
    if not carpeta.is_dir():
        return False
    huella = _huella_rapida(carpeta)
    est = _estampas()
    if est.get(clave) == huella:
        return True
    if rapido and not e.get("archivos"):
        return False
    esperados = e.get("archivos", {})
    for rel, sha in esperados.items():
        f = carpeta / rel
        if not f.is_file() or _sha256(f) != sha:
            return False
    est[clave] = huella
    ESTAMPA.parent.mkdir(parents=True, exist_ok=True)
    ESTAMPA.write_text(json.dumps(est, indent=1), encoding="utf-8")
    return True


def estado() -> dict:
    lock = leer_lock()
    cfg = cargar()
    requeridos = {carpeta_modelo(cfg["modelo_embeddings"]).name, carpeta_modelo(cfg["modelo_reordenador"]).name}
    faltan = [r for r in requeridos if r not in lock] + ([] if any(k.startswith("docling/") for k in lock)
                                                         else ["docling (extracción)"])
    listos = {k: verificar_entrada(k, e, rapido=True) for k, e in lock.items()}
    tam = sum(f.stat().st_size for f in MODELOS.rglob("*") if f.is_file()) if MODELOS.is_dir() else 0
    return {"fijados": len(lock), "sin_fijar": faltan, "listos": sum(listos.values()),
            "licencias": {k: e.get("licencia") for k, e in lock.items()},
            "no_listos": [k for k, v in listos.items() if not v], "tamano_gb": round(tam / 1e9, 2),
            "completo": not faltan and all(listos.values())}


def dispositivo() -> str:
    """'cuda' si hay una GPU NVIDIA utilizable por PyTorch; si no, 'cpu' (mismos modelos, mismos resultados)."""
    try:
        import torch
        if torch.cuda.is_available():
            return "cuda"
    except Exception:  # noqa: BLE001
        pass
    return "cpu"
