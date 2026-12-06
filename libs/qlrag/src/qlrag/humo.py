"""`lab biblioteca prueba-humo`: valida en el PC del usuario la cadena real de la Fase 4.

Trabaja en un laboratorio temporal (no toca la biblioteca del usuario) con un PDF sintético de contenido
conocido, pero con los modelos reales ya descargados en este PC.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path


def _paso(pasos, nombre, fn, critico=True):
    try:
        detalle = fn()
        pasos.append((nombre, True, critico))
        print(f"  [ok]    {nombre}  {detalle or ''}")
        return True
    except Exception as e:  # noqa: BLE001
        pasos.append((nombre, False, critico))
        etiqueta = "[FALLA]" if critico else "[aviso]"
        print(f"  {etiqueta} {nombre}: {type(e).__name__}: {e}")
        if not isinstance(e, (AssertionError, RuntimeError, FileNotFoundError)):
            print("          " + traceback.format_exc().strip().replace("\n", "\n          "))
        return False


def _interno() -> int:
    """Se ejecuta dentro del laboratorio temporal (QUANTLAB_ROOT apunta allí)."""
    from . import biblioteca as bib, extraccion as ex, indice, muestra
    from .config import BANDEJAS, PERFILES, cargar
    pasos: list = []
    pdf = muestra.crear(BANDEJAS[0] / "prueba-quantlab.pdf")
    perfil = cargar()["perfil"]
    print(f"  Perfil de extracción configurado: {perfil}")
    t0 = time.perf_counter()
    estado = {}

    def extraer():
        r = bib.procesar_pendientes(log=lambda m: None)
        estado["r"] = r
        libro = r["libros"][0]
        assert libro["completo"], "el libro no quedó completo"
        return f"{libro['paginas']} páginas en {time.perf_counter() - t0:.0f} s (incluye cargar modelos)"
    if not _paso(pasos, "3. Extracción con Docling e índice", extraer):
        return 1
    slug = estado["r"]["libros"][0]["libro"]
    carpeta = ex.PROCESADO / slug
    textos = ex.paginas_de(carpeta)

    def contrato():
        assert (carpeta / "meta.yaml").is_file(), "falta meta.yaml"
        caps = sorted(carpeta.glob("[0-9][0-9]-*.md"))
        assert len(caps) >= 2, f"se esperaban 2 capítulos y hay {len(caps)}"
        assert sorted(textos) == [1, 2, 3, 4, 5], f"páginas encontradas: {sorted(textos)}"
        assert "zorblax" in textos[2], "la frase de la página 2 no está en la página 2"
        return f"{len(caps)} capítulos con marcadores de página (ADR-0003)"
    _paso(pasos, "4. Contrato de _procesado y páginas correctas", contrato)
    m = ex.leer_manifiesto(carpeta)
    _paso(pasos, "5. Sin páginas extraídas por el respaldo sin modelos",
          lambda: "todas con Docling" if not any("sin modelos" in " ".join(v) for v in m["revision"].values())
          else (_ for _ in ()).throw(RuntimeError(f"Docling no se usó en: {m['revision']}")))

    def tabla():
        assert "|" in textos[3] and "Momentum" in textos[3], "la tabla no se reconstruyó"
        return "tabla reconstruida en markdown"
    _paso(pasos, "6. Tabla", tabla)

    def ocr():
        assert "quokka" in textos[5].lower() or "kelly" in textos[5].lower(), f"OCR: {textos[5][:120]!r}"
        return "texto de la página escaneada reconocido"
    _paso(pasos, "7. OCR de página escaneada", ocr)
    if PERFILES[perfil]["formulas"]:
        _paso(pasos, "8. Fórmula a LaTeX", lambda: "LaTeX encontrado" if "$" in textos[4] or "\\" in textos[4]
              else (_ for _ in ()).throw(RuntimeError("no se detectó LaTeX (puede ser normal en una fórmula sintética)")),
              critico=False)

    def busqueda():
        r = indice.buscar("¿Cómo corrige el sesgo de selección el ratio de Sharpe desinflado?", k=3)
        assert r, "sin resultados"
        assert r[0]["libro"] == slug and r[0]["pagina"] <= 2 <= r[0]["pagina_fin"], f"primer resultado: {r[0]['cita']}"
        return f"pregunta en español → {r[0]['cita']}"
    _paso(pasos, "9. Búsqueda híbrida con reordenador (español → inglés)", busqueda)

    def exacta():
        r = indice.buscar("zorblax", k=3)
        assert r and r[0]["pagina"] <= 2 <= r[0]["pagina_fin"], "la palabra exacta no llevó a la página 2"
        return "palabra exacta → página 2"
    _paso(pasos, "10. Vía de palabras exactas", exacta)
    return 0 if all(ok for _, ok, crit in pasos if crit) else 1


def prueba_humo() -> int:
    from qlcore.paths import ROOT
    from . import modelos
    from .config import CONFIG_FILE, LOCK_MODELOS, MODELOS
    print("Prueba de humo de la Fase 4 · biblioteca y RAG (laboratorio temporal; tu biblioteca no se toca)\n")
    pasos: list = []
    _paso(pasos, "1. Dispositivo de cálculo", lambda: modelos.dispositivo())

    def mods():
        e = modelos.estado()
        if not e["completo"]:
            raise RuntimeError(f"modelos incompletos: {e['sin_fijar'] + e['no_listos']} (ejecuta el instalador)")
        return f"{e['fijados']} modelos fijados y verificados · {e['tamano_gb']} GB"
    if not _paso(pasos, "2. Modelos descargados y verificados (SHA256)", mods):
        print("\nResultado: 1 paso(s) con falla")
        return 1

    tmp = Path(tempfile.mkdtemp(prefix="quantlab-humo-rag-"))
    try:
        for d in ("envs", "config", "vault/raw/libros", "vault/raw/papers", "vault/raw/_procesado", "rag"):
            (tmp / d).mkdir(parents=True, exist_ok=True)
        (tmp / "AGENTS.md").write_text("prueba", encoding="utf-8")
        for f in (CONFIG_FILE, LOCK_MODELOS):
            if f.is_file():
                shutil.copy(f, tmp / "config" / f.name)
        env = {**os.environ, "QUANTLAB_ROOT": str(tmp), "QUANTLAB_MODELOS": str(MODELOS),
               "PYTHONIOENCODING": "utf-8"}
        rc = subprocess.run([sys.executable, "-m", "qlrag.humo", "--interno"], env=env, cwd=str(ROOT)).returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n  Laboratorio temporal eliminado.")

    def tarea():
        if os.name != "nt":
            return "no aplica fuera de Windows"
        r = subprocess.run(["schtasks", "/Query", "/TN", r"QuantLab\Biblioteca"], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("no existe la tarea programada (ejecuta el instalador)")
        return "tarea 'QuantLab\\Biblioteca' registrada"
    ok_tarea = _paso(pasos, "11. Vigilante de la bandeja (tarea de Windows)", tarea)
    total_ok = rc == 0 and ok_tarea and all(ok for _, ok, crit in pasos if crit)
    print("\nResultado:", "TODO CORRECTO" if total_ok else "hay pasos con falla")
    return 0 if total_ok else 1


if __name__ == "__main__":
    if "--interno" in sys.argv:
        sys.exit(_interno())
    sys.exit(prueba_humo())
