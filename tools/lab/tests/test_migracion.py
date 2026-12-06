"""Plantilla limpia y migración total (ADR-0034)."""
import json
import subprocess
import zipfile
from pathlib import Path

import pytest

from conftest import LAB


def _git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          capture_output=True, text=True, check=True).stdout


def _laboratorio_con_contenido(base: Path) -> Path:
    src = base / "origen"
    archivos = {
        "AGENTS.md": "# manual\n", "lab": "#!/bin/sh\n", "README.md": "QuantLab\n",
        "tools/lab/src/lab/x.py": "print('tecnología')\n",
        "libs/qlcore/src/qlcore/y.py": "# ver [[deflated-sharpe-ratio]]\n",
        "config/agent.yaml": "modelo: x\n", "config/cuentas.yaml": "Cuenta-Personal-1:\n  tipo: demo\n",
        "config/terminales-tipo.yaml": "broker-secreto-mt5: demo\n",
        ".sops.yaml": "creation_rules:\n  - age: age1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq\n",
        "secrets/mt5.yaml": "login: ENC[x]\nsops:\n  age: []\n", "secrets/.gitkeep": "",
        "vault/wiki/index.md": "- [[mi-estrategia-secreta]]\n", "vault/wiki/estrategias/mi-estrategia-secreta.md": "reglas\n",
        "vault/wiki/estrategias/.gitkeep": "", "vault/wiki/conceptos/sharpe-ratio.md": "concepto\n",
        "vault/raw/papers/libro.pdf": "%PDF-1.4\n", "vault/_plantillas/estrategia.md": "plantilla\n",
        "experiments/20261201-cruce/params.yaml": "x: 1\n", "experiments/20261201-cruce/strategy.yaml": "estrategia: mi-estrategia-secreta\n",
        "experiments/README.md": "registro\n", "mql/experts/MiEA.mq5": "// reglas exactas\n",
        "mql/experts/QL_Ejemplo_Cruce.mq5": "// ejemplo\n", "notebooks/analisis/n.ipynb": "{}\n",
        "apps/streamlit/mia/app.py": "x\n", "apps/streamlit/admin/app.py": "admin\n",
    }
    for rel, t in archivos.items():
        (src / rel).parent.mkdir(parents=True, exist_ok=True)
        (src / rel).write_text(t, encoding="utf-8")
    _git(src.parent, "init", "-q", str(src))
    _git(src, "add", "-A")
    _git(src, "commit", "-q", "-m", "inicio")
    return src


def test_plantilla_no_lleva_contenido_ni_historial(tmp_path):
    from lab import plantilla
    src = _laboratorio_con_contenido(tmp_path)
    r = plantilla.generar(tmp_path / "limpia", raiz=src)
    dst = Path(r["destino"])
    copiados = set(_git(dst, "ls-files").split())
    assert {"AGENTS.md", "tools/lab/src/lab/x.py", "mql/experts/QL_Ejemplo_Cruce.mq5", "apps/streamlit/admin/app.py",
            "vault/_plantillas/estrategia.md", "experiments/README.md", "config/agent.yaml"} <= copiados
    for prohibido in ("config/cuentas.yaml", "config/terminales-tipo.yaml", ".sops.yaml", "secrets/mt5.yaml",
                      "vault/wiki/estrategias/mi-estrategia-secreta.md", "vault/wiki/conceptos/sharpe-ratio.md",
                      "vault/raw/papers/libro.pdf", "experiments/20261201-cruce/params.yaml", "mql/experts/MiEA.mq5",
                      "notebooks/analisis/n.ipynb", "apps/streamlit/mia/app.py"):
        assert prohibido not in copiados, prohibido
    assert "mi-estrategia-secreta" not in (dst / "vault/wiki/index.md").read_text(encoding="utf-8")
    assert len(_git(dst, "log", "--oneline").splitlines()) == 1          # sin el historial del original
    assert "origen: plantilla" in (dst / "config/laboratorio.yaml").read_text(encoding="utf-8")


def test_plantilla_se_bloquea_si_la_tecnologia_menciona_contenido_propio(tmp_path):
    from lab import plantilla
    src = _laboratorio_con_contenido(tmp_path)
    (src / "docs").mkdir()
    (src / "docs/manual.md").write_text("Ejemplo: la estrategia mi-estrategia-secreta compra en...\n", encoding="utf-8")
    _git(src, "add", "-A")
    _git(src, "commit", "-q", "-m", "fuga")
    with pytest.raises(RuntimeError, match="identificador"):
        plantilla.generar(tmp_path / "limpia", raiz=src)
    assert not (tmp_path / "limpia").exists()                            # nada a medias


def _respaldo(carpeta: Path, nombre: str, lab_id, archivos: dict):
    carpeta.mkdir(parents=True, exist_ok=True)
    import hashlib
    m = {"formato": 1, "creado": nombre, "archivos": {k: {"sha256": hashlib.sha256(v).hexdigest(), "bytes": len(v)}
                                                       for k, v in archivos.items()}}
    if lab_id is not None:
        m["laboratorio"] = {"id": lab_id, "origen": "original"}
    with zipfile.ZipFile(carpeta / f"QuantLab-respaldo-{nombre}.zip", "w") as z:
        for k, v in archivos.items():
            z.writestr(k, v)
        z.writestr("manifiesto.json", json.dumps(m))


def test_respaldos_de_otro_laboratorio_no_se_mezclan(tmp_path, monkeypatch):
    from lab import backup
    monkeypatch.setattr(backup, "laboratorio", lambda: {"id": "AAA", "origen": "original"})
    monkeypatch.setattr(backup, "candidatas", lambda: [tmp_path / "Respaldos-QuantLab", tmp_path / "otro"])
    _respaldo(tmp_path / "otro", "20261201-000000", "ZZZ", {"data/x.txt": b"ajeno"})
    assert backup.autodetectar() is None
    with pytest.raises(SystemExit, match="OTRO laboratorio"):
        backup.set_dest(str(tmp_path / "otro"))
    _respaldo(tmp_path / "Respaldos-QuantLab", "20261202-000000", "AAA", {"data/mercado/a.txt": b"propio"})
    _respaldo(tmp_path / "Respaldos-QuantLab", "20261201-000000", None, {"data/b.txt": b"antiguo"})  # sin identidad
    h = backup.autodetectar()
    assert h["archivo"].name == "QuantLab-respaldo-20261202-000000.zip"
    monkeypatch.setattr(backup, "local_get", lambda k, d=None: {})
    guardado = {}
    monkeypatch.setattr(backup, "local_set", lambda k, v: guardado.update({k: v}))
    backup.converger(log=lambda m: None)
    assert guardado["respaldo"]["destino"].endswith("Respaldos-QuantLab")
    assert (LAB / "data/mercado/a.txt").read_bytes() == b"propio"


def test_plantilla_no_acepta_respaldos_sin_identidad(monkeypatch, tmp_path):
    from lab import backup
    monkeypatch.setattr(backup, "laboratorio", lambda: {"id": "BBB", "origen": "plantilla"})
    assert not backup.compatible({"archivos": {}})                        # anterior a 0.12.0: solo el original
    assert backup.compatible({"laboratorio": {"id": "BBB"}})
    monkeypatch.setattr(backup, "laboratorio", lambda: {"id": "AAA", "origen": "original"})
    assert backup.compatible({"archivos": {}})
