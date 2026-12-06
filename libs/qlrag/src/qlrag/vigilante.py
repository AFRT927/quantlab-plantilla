"""Vigilante de la bandeja de PDFs (REQ-21, REQ-35): lo lanza una tarea de Windows cada 15 minutos.

Sin ventana (pythonw), con prioridad baja, un solo proceso a la vez. Si ya hay uno trabajando, sale.
Procesa los PDFs nuevos o cambiados y actualiza el índice; si se apaga el PC, el siguiente arranque
continúa donde quedó. Registro en %LOCALAPPDATA%\\QuantLab\\logs\\biblioteca.log.
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import traceback
from pathlib import Path


def _log_path() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "state") / "QuantLab" / "logs"
    base.mkdir(parents=True, exist_ok=True)
    return base / "biblioteca.log"


def _prioridad_baja() -> None:
    try:
        import psutil
        p = psutil.Process()
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS if os.name == "nt" else 10)
    except Exception:  # noqa: BLE001
        pass


def main() -> int:
    from . import biblioteca as bib
    from .modelos import DOCLING
    ruta = _log_path()
    if ruta.is_file() and ruta.stat().st_size > 5_000_000:
        ruta.replace(ruta.with_suffix(".log.1"))
    with ruta.open("a", encoding="utf-8") as f:
        def log(msg: str) -> None:
            f.write(f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}\n")
            f.flush()
        if bib.procesando():
            return 0
        pend = bib.pendientes()
        idx = bib.indice.pendientes_indice()
        if not pend and not idx["faltan"] and not idx["sobran"] and not idx["reconstruir"]:
            return 0
        if pend and not DOCLING.is_dir():
            log("Hay PDFs pendientes, pero faltan los modelos de extracción: ejecuta el instalador.")
            return 1
        _prioridad_baja()
        log(f"Inicio: {len(pend)} PDF(s) pendiente(s)")
        try:
            r = bib.procesar_pendientes(log=log)
            log(f"Fin: {r}")
            return 0
        except bib.Ocupado:
            return 0
        except Exception:  # noqa: BLE001
            log("ERROR\n" + traceback.format_exc())
            return 1


if __name__ == "__main__":
    sys.exit(main())
