from pathlib import Path

from conftest import LAB


def test_revisor_de_secretos():
    from lab import seguridad as s
    assert s.revisar_texto("secrets/mt5.yaml", "login: 12345678\npassword: hunter22\n")  # ql-permitir (caso de prueba)
    assert any("sops" in h for h in s.revisar_texto("secrets/mt5.yaml", "a: 1\n"))
    assert not s.revisar_texto("secrets/mt5.yaml", "login: ENC[AES256_GCM,data:x]\nsops:\n  age: []\n")
    assert s.revisar_texto("notas.md", "AGE-SECRET-KEY-1" + "Q" * 40)
    assert s.revisar_texto("x.py", 'kw = {"password": "MiClave123"}')  # ql-permitir (caso de prueba)
    assert not s.revisar_texto("x.py", 'password = cred["password"]')
    assert not s.revisar_texto("doc.md", "password: <tu-clave>\npassword: secreto  # ql-permitir\n")
    assert s.revisar_texto(".env", "X=1")


def test_limpieza_de_notebooks():
    import json
    from lab import seguridad as s
    nb = {"cells": [{"cell_type": "code", "execution_count": 3, "outputs": [{"text": "cuenta 123"}],
                     "source": ["1"], "metadata": {"scrolled": True}}], "metadata": {"widgets": {}},
          "nbformat": 4, "nbformat_minor": 5}
    limpio = json.loads(s.limpiar_notebook(json.dumps(nb)))
    assert limpio["cells"][0]["outputs"] == [] and limpio["cells"][0]["execution_count"] is None
    assert s.limpiar_notebook("no es json") == "no es json"


def _libro(texto_p5: str):
    (LAB / "vault/raw/_procesado/libro-x/01-texto.md").write_text(
        "<!-- p:4 -->\nnada\n\n<!-- p:5 -->\n" + texto_p5, encoding="utf-8")


def test_citas_y_formulas(capsys):
    from lab import wiki
    _libro("La varianza:\n\n$$\n\\sigma^2 = \\frac{1}{n-1}\\sum_i (x_i - \\mu)^2\n$$\n")
    pag = LAB / "vault/wiki/conceptos/varianza.md"
    pag.write_text("La varianza muestral\n\n$$\\sigma^{2}=\\frac{1}{n-1}\\sum_{i}(x_i-\\mu)^2$$\n"
                   "([[libro-x]], p. 5)\n", encoding="utf-8")
    assert wiki.citas() == 0
    pag.write_text("$$\\sigma^2=\\frac{1}{n}\\sum_i |x_i|$$ ([[libro-x]], p. 5)\n"
                   "Otra ([[libro-x]], p. 99) y ([[no-existe]], p. 1)\n", encoding="utf-8")
    assert wiki.citas() == 1
    salida = capsys.readouterr().out
    assert "no coincide" in salida and "p. 99" in salida and "no-existe" in salida
