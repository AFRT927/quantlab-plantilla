"""Laboratorio temporal para probar la herramienta lab sin tocar el real."""
import os
import shutil
import sys
import tempfile
from pathlib import Path

REAL = Path(__file__).resolve().parents[3]
LAB = Path(tempfile.mkdtemp(prefix="lab-test-")) / "lab"
for d in ("envs", "vault/wiki/fuentes", "vault/wiki/conceptos", "vault/raw/_procesado/libro-x"):
    (LAB / d).mkdir(parents=True)
(LAB / "AGENTS.md").write_text("prueba", encoding="utf-8")
shutil.copy(REAL / "toolchain.json", LAB / "toolchain.json")
os.environ["QUANTLAB_ROOT"] = str(LAB)
sys.path.insert(0, str(REAL / "tools" / "lab" / "src"))
