import json

import pytest
import yaml


def _procesar(**k):
    from qlrag import biblioteca as bib
    return bib.procesar_pendientes(log=lambda m: None, usar_docling=False, **k)


def test_extraccion_contrato_adr0003(pdf_prueba, lab):
    from qlrag import extraccion as ex
    r = _procesar()
    libro = r["libros"][0]
    assert libro["libro"] == "prueba-quantlab" and libro["completo"] and libro["paginas"] == 5
    carpeta = lab / "vault/raw/_procesado/prueba-quantlab"
    meta = yaml.safe_load((carpeta / "meta.yaml").read_text(encoding="utf-8"))
    assert meta["titulo"] == "Prueba QuantLab" and meta["paginas"] == 5
    caps = sorted(p.name for p in carpeta.glob("[0-9][0-9]-*.md"))
    assert caps == ["01-introduction.md", "02-results.md"]
    assert "<!-- p:1 -->" in (carpeta / caps[0]).read_text(encoding="utf-8")
    textos = ex.paginas_de(carpeta)
    assert sorted(textos) == [1, 2, 3, 4, 5]
    assert "zorblax" in textos[2] and "Momentum" in textos[3]


def test_paginas_sin_modelos_quedan_para_revisar(pdf_prueba):
    from qlrag import biblioteca as bib
    _procesar()
    rev = bib.por_revisar()
    assert {r["pagina"] for r in rev} == {1, 2, 3, 4, 5}
    assert all(any("sin modelos" in m for m in r["motivos"]) for r in rev)


def test_idempotente_y_reanudable(pdf_prueba, lab):
    from qlrag import biblioteca as bib, extraccion as ex
    r = _procesar(max_paginas=2)
    assert not r["libros"][0]["completo"] and r["libros"][0]["hechas"] == 2
    assert bib.pendientes()                       # sigue pendiente
    r = _procesar()
    assert r["libros"][0]["completo"]
    assert bib.pendientes() == []
    assert _procesar()["libros"] == []            # nada que hacer: idempotente
    m = ex.leer_manifiesto(lab / "vault/raw/_procesado/prueba-quantlab")
    assert sorted(m["hechas"]) == [1, 2, 3, 4, 5]


def test_cambio_de_perfil_reprocesa(pdf_prueba):
    from qlrag import biblioteca as bib
    from qlrag.config import guardar
    _procesar()
    guardar(perfil="rapida")
    assert bib.pendientes()
    r = _procesar()
    assert r["libros"][0]["completo"]


def test_mismo_nombre_distinto_pdf_no_pisa(pdf_prueba, lab):
    from qlrag import muestra
    _procesar()
    otro = lab / "vault/raw/papers/Prueba QuantLab.pdf"
    muestra.crear(otro)
    otro.write_bytes(otro.read_bytes() + b"\n% distinto\n")
    r = _procesar()
    assert r["libros"][0]["libro"] == "prueba-quantlab-2"


def test_busqueda_hibrida_citada(pdf_prueba):
    from qlrag import indice
    _procesar()
    r = indice.buscar("sesgo de selección del ratio de Sharpe desinflado", k=3)
    assert r and r[0]["libro"] == "prueba-quantlab"
    assert r[0]["pagina"] <= 2 <= r[0]["pagina_fin"]
    assert r[0]["cita"].startswith("([[prueba-quantlab]], p. ")
    r = indice.buscar("zorblax", k=1)
    assert r[0]["pagina"] <= 2 <= r[0]["pagina_fin"]
    assert indice.buscar("zorblax", k=1, libro="prueba-quantlab")
    with pytest.raises(ValueError):
        indice.buscar("x", libro="x' OR 1=1 --")


def test_indice_se_reconstruye_si_cambia_el_modelo(pdf_prueba, lab):
    from qlrag import indice
    from qlrag.config import guardar
    _procesar()
    assert indice.compatible()
    guardar(modelo_embeddings="otro/modelo")
    assert not indice.compatible()
    assert indice.pendientes_indice()["reconstruir"]
    indice.actualizar(log=lambda m: None)
    assert indice.compatible() and indice.estado()["fragmentos"] > 0


def test_libro_retirado_sale_del_indice(pdf_prueba, lab):
    import shutil
    from qlrag import indice
    _procesar()
    shutil.rmtree(lab / "vault/raw/_procesado/prueba-quantlab")
    r = indice.actualizar(log=lambda m: None)
    assert r["retirados"] == ["prueba-quantlab"] and r["fragmentos"] == 0


def test_evaluacion(pdf_prueba, lab):
    from qlrag import biblioteca as bib
    _procesar()
    (lab / "rag/evaluacion").mkdir(parents=True)
    (lab / "rag/evaluacion/preguntas.yaml").write_text(yaml.safe_dump({"preguntas": [
        {"pregunta": "zorblax", "libro": "prueba-quantlab", "pagina": 2},
        {"pregunta": "Kelly criterion logarithm wealth quokka", "libro": "prueba-quantlab", "pagina": 5}]}),
        encoding="utf-8")
    e = bib.evaluar(k=3)
    assert e["preguntas"] == 2 and e["detalle"][0]["posicion"] == 1


def test_cerrojo_un_solo_proceso(lab):
    from qlrag import biblioteca as bib
    (lab / "rag").mkdir(exist_ok=True)
    import os
    import subprocess
    import sys
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        (lab / "rag/.procesando.lock").write_text(str(p.pid))
        with pytest.raises(bib.Ocupado):
            with bib.Cerrojo():
                pass
    finally:
        p.kill()
    (lab / "rag/.procesando.lock").write_text("999999")      # proceso muerto: se libera
    with bib.Cerrojo():
        assert (lab / "rag/.procesando.lock").read_text() == str(os.getpid())


def test_estado_para_la_app(pdf_prueba):
    from qlrag import biblioteca as bib
    e = bib.estado()
    assert e["pdfs"] == 1 and e["pendientes"] == ["Prueba QuantLab.pdf"]
    json.dumps(e, default=str)


def test_progreso_y_tiempo_restante(pdf_prueba, lab, monkeypatch):
    import os
    from qlrag import biblioteca as bib, extraccion as ex
    _procesar(max_paginas=2)
    (lab / "rag/.procesando.lock").write_text(str(os.getpid()))
    ex.avisar_progreso("prueba-quantlab", "Prueba QuantLab.pdf", 2, 5, {"1": 3.0, "2": 5.0})
    p = bib.progreso()
    assert p["hechas"] == 2 and p["total"] == 5 and p["segundos_por_pagina"] == 4.0
    assert p["paginas_restantes"] == 3 and p["segundos_restantes"] == 12
    assert bib.estado()["progreso"]["libro"] == "prueba-quantlab"
    (lab / "rag/.procesando.lock").write_text("999999")           # proceso muerto: sin progreso
    assert bib.progreso() is None
    (lab / "rag/.procesando.lock").unlink()
