import pytest


def test_fragmentos_no_parten_tablas_ni_formulas():
    from qlrag.fragmentos import fragmentar
    tabla = "\n".join(["| a | b |", "|---|---|"] + [f"| {i} | {i * 2} |" for i in range(60)])
    formula = "$$\n\\sigma^2 = \\frac{1}{n-1}\\sum_i (x_i-\\mu)^2\n$$"
    paginas = {1: "# Capítulo uno\n\n" + "Texto largo. " * 100, 2: tabla, 3: "Antes.\n\n" + formula + "\n\nDespués."}
    frs = fragmentar("libro", "Libro", paginas, max_chars=600)
    assert any(f.texto.strip() == tabla for f in frs), "la tabla debe quedar entera en un fragmento"
    assert any(formula in f.texto for f in frs), "la fórmula debe quedar entera"
    assert all(f.seccion == "Capítulo uno" for f in frs)
    assert frs[0].contexto == "Libro — Capítulo uno"
    assert {f.pagina for f in frs} >= {1, 2, 3}


def test_slug():
    from qlrag.config import slug
    assert slug("Advances in Financial Machine Learning (López de Prado).pdf") == \
        "advances-in-financial-machine-learning-lopez-de-prado-pdf"


def test_configuracion_versionada(lab):
    from qlrag.config import cargar, guardar
    assert cargar()["perfil"] == "formulas"
    guardar(perfil="completa")
    assert "perfil: completa" in (lab / "config/biblioteca.yaml").read_text(encoding="utf-8")
    with pytest.raises(ValueError):
        guardar(perfil="inventado")


def test_lock_de_modelos_fija_revision_y_verifica(lab, monkeypatch):
    from qlrag import modelos
    carpeta = modelos.MODELOS / "BAAI--modelo"
    (carpeta / ".cache/huggingface/download").mkdir(parents=True)
    (carpeta / "pesos.bin").write_bytes(b"x" * 1000)
    (carpeta / ".cache/huggingface/download/pesos.bin.metadata").write_text("a" * 40 + "\netag\n123\n")
    e = modelos._entrada("BAAI--modelo", carpeta, "BAAI/modelo")
    assert e["revision"] == "a" * 40 and list(e["archivos"]) == ["pesos.bin"]
    modelos._escribir_lock({"BAAI--modelo": e})
    assert modelos.leer_lock()["BAAI--modelo"]["revision"] == "a" * 40
    assert modelos.verificar_entrada("BAAI--modelo", e)
    (carpeta / "pesos.bin").write_bytes(b"y" * 1000)          # alterado: debe fallar
    modelos.ESTAMPA.unlink()
    assert not modelos.verificar_entrada("BAAI--modelo", e)


def test_descarga_usa_la_revision_del_lock(lab, monkeypatch):
    from qlrag import modelos
    llamadas = []

    def bajar(repo, revision, destino):
        llamadas.append((repo, revision))
        destino.mkdir(parents=True, exist_ok=True)
        (destino / "w.bin").write_bytes(repo.encode())
    monkeypatch.setattr(modelos, "_bajar", bajar)
    monkeypatch.setattr(modelos, "_bajar_docling_sin_lock", lambda solo_ocr=False: None)
    import hashlib
    lock = {"docling/x--layout": {"repo": "x/layout", "revision": "b" * 40,
                                  "archivos": {"w.bin": hashlib.sha256(b"x/layout").hexdigest()}},
            "BAAI--bge-m3": {"repo": "BAAI/bge-m3", "revision": "c" * 40,
                             "archivos": {"w.bin": hashlib.sha256(b"BAAI/bge-m3").hexdigest()}},
            "BAAI--bge-reranker-v2-m3": {"repo": "BAAI/bge-reranker-v2-m3", "revision": "d" * 40,
                                         "archivos": {"w.bin": hashlib.sha256(b"BAAI/bge-reranker-v2-m3").hexdigest()}}}
    modelos._escribir_lock(lock)
    r = modelos.descargar(log=lambda m: None)
    assert ("x/layout", "b" * 40) in llamadas and ("BAAI/bge-m3", "c" * 40) in llamadas
    assert r["fijados_ahora"] == [] and r["con_problemas"] == []
    llamadas.clear()
    modelos.descargar(log=lambda m: None)
    assert llamadas == []                                       # ya verificados: no se descarga de nuevo
    assert modelos.estado()["completo"]


def test_servidor_mcp_herramientas():
    import asyncio
    from qlrag.mcp_server import mcp
    nombres = {t.name for t in asyncio.run(mcp.list_tools())}
    assert nombres == {"buscar", "leer_pagina", "libros", "estado_biblioteca", "paginas_por_revisar"}


def test_poda_libera_espacio_y_registra_licencia(lab):
    from qlrag import modelos
    carpeta = modelos.MODELOS / "BAAI--bge-m3"
    (carpeta / "onnx").mkdir(parents=True)
    (carpeta / "onnx/model.onnx").write_bytes(b"o" * 500)
    (carpeta / "colbert_linear.pt").write_bytes(b"c")
    (carpeta / "pytorch_model.bin").write_bytes(b"p" * 100)
    (carpeta / "README.md").write_bytes(b"---\nlicense: mit\n---\n# BGE-M3\n")   # bytes exactos (Windows)
    import hashlib
    lock = {"BAAI--bge-m3": {"repo": "BAAI/bge-m3", "revision": "a" * 40, "archivos": {
        "onnx/model.onnx": hashlib.sha256(b"o" * 500).hexdigest(), "colbert_linear.pt": hashlib.sha256(b"c").hexdigest(),
        "pytorch_model.bin": hashlib.sha256(b"p" * 100).hexdigest(),
        "README.md": hashlib.sha256(b"---\nlicense: mit\n---\n# BGE-M3\n").hexdigest()}}}
    assert modelos.podar(lock, log=lambda m: None)
    assert set(lock["BAAI--bge-m3"]["archivos"]) == {"pytorch_model.bin", "README.md"}
    assert lock["BAAI--bge-m3"]["licencia"] == "mit"
    assert not (carpeta / "onnx").exists() and not (carpeta / "colbert_linear.pt").exists()
    assert modelos.verificar_entrada("BAAI--bge-m3", lock["BAAI--bge-m3"])
    assert not modelos.podar(lock, log=lambda m: None)            # idempotente


def test_entrada_nueva_excluye_lo_que_no_se_usa(lab):
    from qlrag import modelos
    carpeta = modelos.MODELOS / "docling" / "HuggingFaceTB--SmolVLM-256M-Instruct"
    (carpeta / "onnx").mkdir(parents=True)
    (carpeta / "onnx/x.onnx").write_bytes(b"x")
    (carpeta / "model.safetensors").write_bytes(b"m")
    e = modelos._entrada("docling/HuggingFaceTB--SmolVLM-256M-Instruct", carpeta, "HuggingFaceTB/SmolVLM-256M-Instruct")
    assert list(e["archivos"]) == ["model.safetensors"]
    assert modelos.licencia("docling/RapidOcr", carpeta) == "apache-2.0"
