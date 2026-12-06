from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import yaml


def find_root() -> Path:
    if env := os.environ.get("QUANTLAB_ROOT"):
        return Path(env).resolve()
    for start in (Path.cwd(), Path(__file__).resolve()):
        for p in (start, *start.parents):
            if ((p / "AGENTS.md").is_file() or (p / "CLAUDE.md").is_file()) and (p / "envs").is_dir():
                return p
    raise SystemExit("No se encontró la raíz de QuantLab.")


ROOT = find_root()
IS_WIN = os.name == "nt"
TOOLS = ROOT / ".tools"
TOOLCHAIN = json.loads((ROOT / "toolchain.json").read_text(encoding="utf-8"))
PYTHON_VERSION: str = TOOLCHAIN["python"]
_HERMETIC = {"uv", "uvx", "sops", "age", "age-keygen"}


def tool(name: str) -> str:
    """Ruta absoluta a una herramienta: primero el toolchain propio, nunca depende del PATH si existe."""
    for cand in (TOOLS / "bin" / f"{name}.exe", TOOLS / "bin" / name):
        if cand.is_file():
            return str(cand)
    found = shutil.which(name)
    if found:
        return found
    return name  # fallará con un mensaje claro; doctor lo reporta


def venv_python(project_dir: Path) -> Path:
    v = project_dir / ".venv"
    return v / ("Scripts/python.exe" if IS_WIN else "bin/python")


# Variables que otras instalaciones (Anaconda, Pythons del sistema) pueden dejar definidas
# y que contaminarían los entornos de QuantLab.
_POLLUTERS = {"VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME", "CONDA_PREFIX", "CONDA_DEFAULT_ENV",
              "CONDA_SHLVL", "PYTHONSTARTUP", "JUPYTER_PATH", "JUPYTER_CONFIG_DIR"}


def clean_env() -> dict:
    env = {k: v for k, v in os.environ.items() if k not in _POLLUTERS}
    env["PYTHONNOUSERSITE"] = "1"
    env["QUANTLAB_ROOT"] = str(ROOT)
    return env


def sh(cmd, cwd: Path | None = None, capture: bool = False, check: bool = True):
    cmd = [str(c) for c in cmd]
    if cmd and cmd[0] in _HERMETIC:
        cmd[0] = tool(cmd[0])
    if not capture:
        print("  $", " ".join(cmd))
    env = clean_env()
    env["UV_PYTHON"] = PYTHON_VERSION
    env["UV_PYTHON_PREFERENCE"] = "only-managed"
    env.setdefault("SOPS_AGE_KEY_FILE", str(Path(os.environ.get("APPDATA") or Path.home() / ".config")
                                         / "QuantLab" / "age" / "keys.txt"))
    return subprocess.run(cmd, cwd=cwd or ROOT, check=check, text=True,
                          capture_output=capture, env=env)


def rel(p: Path) -> str:
    return Path(os.path.abspath(p)).relative_to(ROOT).as_posix()


def read_yaml(p: Path, default=None):
    if not p.exists():
        return default
    return yaml.safe_load(p.read_text(encoding="utf-8")) or default


def write_yaml(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")


LOCAL_CFG = ROOT / "config" / "local.yaml"  # específico de este PC, no versionado


def local_get(key: str, default=None):
    return (read_yaml(LOCAL_CFG, {}) or {}).get(key, default)


def local_set(key: str, value) -> None:
    data = read_yaml(LOCAL_CFG, {}) or {}
    data[key] = value
    write_yaml(LOCAL_CFG, data)


def emit_json(obj) -> None:
    """Salida JSON para la app de administración (ADR-0023): UTF-8, una sola línea de datos."""
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, default=str))


def harness_version() -> str:
    try:
        return (ROOT / "harness" / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "?"
