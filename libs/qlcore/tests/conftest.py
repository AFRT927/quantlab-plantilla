"""Laboratorio aislado para las pruebas de qlcore, con MetaTrader 5 simulado."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
import yaml

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[2]
_BASE = Path(tempfile.mkdtemp(prefix="qlcore-test-"))
LAB = _BASE / "lab"
MT5 = _BASE / "mt5"

# --- laboratorio mínimo (antes de importar qlcore: la raíz se fija al importar)
for d in ("envs", "config", "experiments", "data", "vault/wiki/estrategias"):
    (LAB / d).mkdir(parents=True, exist_ok=True)
(LAB / "AGENTS.md").write_text("prueba", encoding="utf-8")
shutil.copytree(REPO / "mql", LAB / "mql")
MT5.mkdir()
for exe in ("terminal64.exe", "metaeditor64.exe"):
    shutil.copyfile(AQUI / "fakes" / "fake_terminal.py", MT5 / exe)  # sin permiso de ejecución, como en Windows
(MT5 / "MQL5").mkdir()
(LAB / "config" / "terminals.yaml").write_text(yaml.safe_dump({
    "broker-prueba": {"install_path": str(MT5), "exe": str(MT5 / "terminal64.exe"), "data_path": str(MT5),
                      "portable": False, "tipo": "demo"}}), encoding="utf-8")
os.environ["QUANTLAB_ROOT"] = str(LAB)
os.environ["APPDATA"] = str(_BASE / "appdata")
sys.path.insert(0, str(AQUI / "fakes"))


class _SubprocesoSimulado:
    """Lanza el MetaTrader simulado con el Python de las pruebas.

    Los `.exe` simulados son scripts de Python: Windows se niega a ejecutarlos (WinError 216). Por eso
    las pruebas los lanzan como `python script`, igual en Windows y en Linux (ADR-0026). Todo lo demás
    pasa al `subprocess` real sin cambios.
    """

    def __getattr__(self, nombre):
        return getattr(subprocess, nombre)

    @staticmethod
    def run(cmd, *a, **k):
        if isinstance(cmd, (list, tuple)) and cmd and Path(str(cmd[0])).parent == MT5:
            cmd = [sys.executable, str(cmd[0]), *cmd[1:]]
        return subprocess.run(cmd, *a, **k)


@pytest.fixture(autouse=True)
def mt5_simulado_lanzable(monkeypatch):
    from qlcore import tester
    monkeypatch.setattr(tester, "subprocess", _SubprocesoSimulado())
    yield


@pytest.fixture(autouse=True)
def limpio():
    """Cada prueba empieza sin experimentos ni datos (los sellos son globales)."""
    for d in ("experiments", "data"):
        shutil.rmtree(LAB / d, ignore_errors=True)
        (LAB / d).mkdir()
    for f in (LAB / "vault" / "wiki" / "estrategias").glob("*.md"):
        f.unlink()
    yield


@pytest.fixture
def lab():
    return LAB


@pytest.fixture
def exp_basico():
    from qlcore import experiments as ex
    d = ex.nuevo("20261201-prueba", "cruce-medias", ["EURUSD"], ["H1"], "M1",
                 {"in_sample": ("2023-01-02", "2023-02-28"), "out_of_sample": ("2023-03-01", "2023-03-31"),
                  "holdout": ("2023-04-01", "2023-04-30")}, "hipótesis de prueba", oos_tope=2)
    return d.name
