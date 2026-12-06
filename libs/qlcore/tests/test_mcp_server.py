import subprocess
from pathlib import Path

import pytest

# El servidor corre en el entorno core (el único con la librería mcp), no en research, donde corren las pruebas.
CORE = Path(__file__).resolve().parents[3] / "envs" / "core" / ".venv" / "Scripts" / "python.exe"


@pytest.mark.skipif(not CORE.exists(), reason="falta el entorno core")
def test_mcp_server_arranca_sin_pandas():
    """ADR-0033: el servidor MCP no importa pandas/numpy al arrancar (responde antes del límite del cliente)."""
    codigo = ("import sys, qlcore.mcp_server as m; "
              "print(int('pandas' in sys.modules), int('numpy' in sys.modules), len(m.mcp._tool_manager._tools))")
    r = subprocess.run([str(CORE), "-c", codigo], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]
    pandas, numpy, herramientas = map(int, r.stdout.split())
    assert (pandas, numpy) == (0, 0), "qlcore.mcp_server vuelve a importar pandas/numpy al arrancar"
    assert herramientas >= 17
