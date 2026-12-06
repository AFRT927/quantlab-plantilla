"""Invocar la herramienta `lab` desde las apps, sin pasar por cmd.exe (ver ADR-0023).

En Windows, los argumentos de un .cmd los interpreta cmd.exe; un texto con & o | podría romper o desviar
el comando. Aquí se invoca uv directamente, replicando el entorno aislado de lab.cmd."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from .paths import ROOT

IS_WIN = os.name == "nt"
_POLLUTERS = {"VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "CONDA_PREFIX",
              "CONDA_DEFAULT_ENV", "CONDA_SHLVL", "JUPYTER_PATH", "JUPYTER_CONFIG_DIR"}


def comando() -> tuple[list[str], dict]:
    tools = ROOT / ".tools"
    uv = tools / "bin" / ("uv.exe" if IS_WIN else "uv")
    env = {k: v for k, v in os.environ.items() if k not in _POLLUTERS}
    if not uv.exists():
        return [str(ROOT / ("lab.cmd" if IS_WIN else "lab"))], env
    appdata = os.environ.get("APPDATA") or str(Path.home() / ".config")
    local = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".cache")
    env.update({"PATH": str(tools / "bin") + os.pathsep + env.get("PATH", ""),
                "UV_PYTHON_INSTALL_DIR": str(tools / "python"), "UV_PYTHON_PREFERENCE": "only-managed",
                "UV_PYTHON": (ROOT / ".python-version").read_text(encoding="utf-8").strip(),
                "UV_CACHE_DIR": str(Path(local) / "QuantLab" / "uv-cache"), "UV_NO_CONFIG": "1",
                "SOPS_AGE_KEY_FILE": str(Path(appdata) / "QuantLab" / "age" / "keys.txt"),
                "QUANTLAB_ROOT": str(ROOT), "PYTHONNOUSERSITE": "1",
                "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    return [str(uv), "run", "--quiet", "--project", str(ROOT / "tools" / "lab"), "lab"], env


def run(*args: str, stdin: str | None = None, timeout: int = 900) -> subprocess.CompletedProcess:
    cmd, env = comando()
    kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if IS_WIN else {}
    return subprocess.run([*cmd, *args], cwd=ROOT, input=stdin, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, env=env, **kw)


def run_json(*args: str):
    r = run(*args, "--json")
    for line in reversed(r.stdout.strip().splitlines()):
        if line.strip().startswith(("{", "[")):
            return json.loads(line)
    raise RuntimeError((r.stderr or r.stdout or "lab no devolvió JSON").strip()[-2000:])
