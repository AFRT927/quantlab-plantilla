"""Orquestación de la biblioteca: qué falta, procesar lo pendiente, estado para la app y el agente."""
from __future__ import annotations

import os
import time
from pathlib import Path

import yaml

from . import extraccion as ex, indice, modelos
from .config import EVALUACION, PERFILES, RAG, cargar, pdfs

CERROJO = RAG / ".procesando.lock"
PROGRESO = RAG / "progreso.json"


def _vivo(pid: int) -> bool:
    try:
        import psutil
        return psutil.pid_exists(pid)
    except Exception:  # noqa: BLE001
        return False


class Ocupado(RuntimeError):
    pass


class Cerrojo:
    """Un solo proceso a la vez (vigilante, botón de la app o agente)."""

    def __enter__(self):
        RAG.mkdir(parents=True, exist_ok=True)
        if CERROJO.is_file():
            try:
                pid = int(CERROJO.read_text().strip() or 0)
            except ValueError:
                pid = 0
            if pid and pid != os.getpid() and _vivo(pid):
                raise Ocupado(f"La biblioteca ya se está procesando (proceso {pid}).")
        CERROJO.write_text(str(os.getpid()))
        return self

    def __exit__(self, *exc):
        try:
            CERROJO.unlink()
        except OSError:
            pass


def procesando() -> int | None:
    try:
        pid = int(CERROJO.read_text().strip() or 0)
    except (OSError, ValueError):
        return None
    return pid if pid and _vivo(pid) else None


def pendientes() -> list[Path]:
    return [p for p in pdfs() if ex.pendiente(p)]


def procesar_pendientes(log=print, max_paginas: int | None = None, usar_docling: bool = True) -> dict:
    """Extrae los PDFs pendientes (uno tras otro, reanudables) y actualiza el índice."""
    with Cerrojo():
        hechos = []
        restante = max_paginas
        for pdf in pendientes():
            log(f"Procesando {pdf.name}")
            previo = ex.leer_manifiesto(ex.carpeta_para(pdf))
            antes = len(set(previo.get("hechas", []))) if previo.get("sha256") == ex.sha256(pdf) else 0
            m = ex.procesar(pdf, log=log, max_paginas=restante, usar_docling=usar_docling)
            hechos.append({"libro": m["slug"], "completo": m["completo"], "hechas": len(set(m["hechas"])),
                           "paginas": m["paginas_total"], "por_revisar": len(m["revision"])})
            if restante is not None:
                restante -= max(1, len(set(m["hechas"])) - antes)
                if restante <= 0:
                    break
        if modelos_listos_para_indice():
            ex.avisar_progreso("", "", 0, 0, {}, fase="indexando")
            idx = indice.actualizar(log=log)
        else:
            idx = {"aviso": "modelos no descargados"}
        PROGRESO.unlink(missing_ok=True)
        return {"libros": hechos, "indice": idx}


def modelos_listos_para_indice() -> bool:
    if indice.FABRICA is not indice.Modelos:
        return True      # modelos simulados (pruebas)
    cfg = cargar()
    return all(modelos.carpeta_modelo(r).is_dir() for r in (cfg["modelo_embeddings"], cfg["modelo_reordenador"]))


def reprocesar(libro: str) -> dict:
    """Marca un libro para extraerlo de nuevo desde cero (p. ej., tras corregir un problema de modelos)."""
    from .indice import _seguro
    carpeta = ex.PROCESADO / _seguro(libro)
    m = ex.leer_manifiesto(carpeta)
    if not m:
        raise KeyError(f"No existe el libro '{libro}' en vault/raw/_procesado")
    with Cerrojo():
        (carpeta / "manifiesto.json").unlink()
    return {"libro": libro, "estado": "pendiente: el vigilante lo procesará de nuevo"}


def por_revisar(libro: str | None = None) -> list[dict]:
    out = []
    for b in ex.libros():
        if libro and b["slug"] != libro:
            continue
        m = ex.leer_manifiesto(ex.PROCESADO / b["slug"])
        for p, motivos in sorted(m.get("revision", {}).items(), key=lambda x: int(x[0])):
            out.append({"libro": b["slug"], "pagina": int(p), "motivos": motivos})
    return out


def progreso(pend: list[Path] | None = None) -> dict | None:
    """Qué se procesa ahora, cuánto lleva y cuánto falta (estimado con la velocidad real de este PC)."""
    import json
    pid = procesando()
    if not pid or not PROGRESO.is_file():
        return None
    try:
        p = json.loads(PROGRESO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if p.get("pid") != pid:
        return None
    vel = p.get("segundos_por_pagina")
    if vel is None:     # aún sin páginas en este libro: la velocidad de otros libros con el mismo perfil
        tiempos = [float(v) for b in ex.libros() if b["perfil"] == cargar()["perfil"]
                   for v in ex.leer_manifiesto(ex.PROCESADO / b["slug"]).get("segundos", {}).values()]
        vel = sum(tiempos) / len(tiempos) if tiempos else None
    otras = 0
    for pdf in (pend if pend is not None else pendientes()):
        if pdf.name != p.get("archivo"):
            try:
                otras += ex.num_paginas(pdf)
            except Exception:  # noqa: BLE001
                pass
    faltan_libro = max(0, (p.get("total") or 0) - (p.get("hechas") or 0))
    p["paginas_restantes"] = faltan_libro + otras
    p["segundos_restantes"] = round(vel * p["paginas_restantes"]) if vel else None
    p["segundos_restantes_libro"] = round(vel * faltan_libro) if vel else None
    return p


def estado() -> dict:
    cfg = cargar()
    pend = pendientes()
    return {"perfil": cfg["perfil"], "perfil_texto": PERFILES[cfg["perfil"]]["texto"],
            "pdfs": len(pdfs()), "pendientes": [p.name for p in pend], "procesando_pid": procesando(),
            "progreso": progreso(pend),
            "libros": ex.libros(), "por_revisar": len(por_revisar()), "indice": indice.estado(),
            "modelos": modelos.estado(), "dispositivo": modelos.dispositivo()}


# ----------------------------------------------------------------------------- evaluación
def evaluar(k: int = 5) -> dict:
    """Banco de preguntas con página correcta conocida: aciertos en los k primeros y MRR."""
    if not EVALUACION.is_file():
        return {"preguntas": 0, "aviso": f"No hay banco de preguntas en {EVALUACION}"}
    banco = (yaml.safe_load(EVALUACION.read_text(encoding="utf-8")) or {}).get("preguntas", []) or []
    aciertos, rr, detalle = 0, 0.0, []
    for q in banco:
        res = indice.buscar(q["pregunta"], k=k)
        pos = next((i + 1 for i, r in enumerate(res)
                    if r["libro"] == q["libro"] and r["pagina"] <= int(q["pagina"]) <= r["pagina_fin"]), None)
        aciertos += pos is not None
        rr += 1 / pos if pos else 0
        detalle.append({"pregunta": q["pregunta"], "libro": q["libro"], "pagina": q["pagina"], "posicion": pos})
    n = len(banco)
    return {"preguntas": n, f"aciertos_en_{k}": round(aciertos / n, 3) if n else None,
            "mrr": round(rr / n, 3) if n else None, "detalle": detalle}


def esperar_libre(segundos: int = 0) -> bool:
    fin = time.time() + segundos
    while procesando() and time.time() < fin:
        time.sleep(2)
    return procesando() is None
