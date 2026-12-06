"""Gestión de entornos y componentes (apps Streamlit y notebooks)."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tomllib
from pathlib import Path

from .common import IS_WIN, PYTHON_VERSION, ROOT, clean_env, read_yaml, rel, sh, venv_python, write_yaml

SHARED = ["core", "research", "apps", "rag"]
KINDS = {  # carpeta -> entorno por defecto
    "app": (ROOT / "apps" / "streamlit", "apps"),
    "notebook": (ROOT / "notebooks", "research"),
}
APP_ENTRIES = ["app.py", "streamlit_app.py", "Home.py", "main.py"]


def _deps(pyproject: Path) -> str:
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    return " ".join(data.get("project", {}).get("dependencies", []))


def _kernel(py: Path, name: str, label: str) -> None:
    # El kernel lleva su propio entorno: aunque lo lance el Jupyter de Anaconda, VS Code u otro,
    # se ejecuta aislado (sin PYTHONPATH ajeno ni paquetes de usuario) y encuentra QuantLab.
    sh([py, "-m", "ipykernel", "install", "--user", "--name", name, "--display-name", label,
        "--env", "PYTHONPATH", "", "--env", "PYTHONNOUSERSITE", "1",
        "--env", "QUANTLAB_ROOT", str(ROOT)])


def _kernel_for(cfg: dict, comp: Path) -> tuple[str, str]:
    if cfg["env"] == "local":
        return f"quantlab-nb-{comp.name}", f"QuantLab nb ({comp.name})"
    return f"quantlab-{cfg['env']}", f"QuantLab ({cfg['env']})"


def _converge_notebooks(comp: Path, kernel: tuple[str, str]) -> None:
    """Cada notebook de la carpeta queda apuntando al kernel de QuantLab que le corresponde,
    aunque venga de otro PC o se haya guardado con otro kernel."""
    name, label = kernel
    for nb in comp.rglob("*.ipynb"):
        if ".ipynb_checkpoints" in nb.parts:
            continue
        try:
            data = json.loads(nb.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            print(f"  [aviso] notebook ilegible, se omite: {rel(nb)}")
            continue
        ks = data.setdefault("metadata", {}).get("kernelspec", {})
        if ks.get("name") == name:
            continue
        old = ks.get("name", "ninguno")
        data["metadata"]["kernelspec"] = {"name": name, "display_name": label, "language": "python"}
        nb.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  kernel ajustado: {rel(nb)} ({old} -> {name})")


def sync_shared(name: str) -> dict:
    d = ROOT / "envs" / name
    print(f"\n[entorno] {name}")
    sh(["uv", "sync", "--project", d])
    py = venv_python(d)
    if "ipykernel" in _deps(d / "pyproject.toml"):
        _kernel(py, f"quantlab-{name}", f"QuantLab ({name})")
    return {"python": rel(py)}


def _read_labtoml(comp: Path) -> dict:
    f = comp / "lab.toml"
    return tomllib.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _write_labtoml(comp: Path, cfg: dict) -> None:
    lines = [f'{k} = "{v}"' for k, v in cfg.items()]
    (comp / "lab.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _guess_entry(comp: Path) -> str | None:
    for e in APP_ENTRIES:
        if (comp / e).exists():
            return e
    pys = sorted(comp.glob("*.py"))
    return pys[0].name if pys else None


def sync_component(kind: str, comp: Path) -> dict:
    default_env = KINDS[kind][1]
    cfg = _read_labtoml(comp)
    if "env" not in cfg:
        if (comp / "pyproject.toml").exists() or (comp / "requirements.txt").exists():
            cfg["env"] = "local"   # componente externo con dependencias propias
        else:
            cfg["env"] = default_env
    if kind == "app" and "entry" not in cfg:
        if entry := _guess_entry(comp):
            cfg["entry"] = entry
    _write_labtoml(comp, cfg)

    env = cfg["env"]
    if env == "local":
        print(f"\n[{kind} local] {comp.name}")
        if (comp / "pyproject.toml").exists():
            sh(["uv", "sync", "--project", comp])
        else:
            req = comp / "requirements.txt"
            digest = hashlib.sha256(req.read_bytes() + kind.encode() + PYTHON_VERSION.encode()).hexdigest()
            stamp = comp / ".venv" / ".lab-hash"
            if not (stamp.exists() and stamp.read_text() == digest and venv_python(comp).exists()):
                # Reconstrucción limpia: nada de restos de instalaciones previas.
                shutil.rmtree(comp / ".venv", ignore_errors=True)
                sh(["uv", "venv", comp / ".venv", "--python", PYTHON_VERSION])
                extra = ["streamlit"] if kind == "app" else ["ipykernel"]
                sh(["uv", "pip", "install", "--python", venv_python(comp), "-r", req, *extra,
                    "-e", ROOT / "libs" / "qlcore"])
                stamp.write_text(digest)
            else:
                print(f"  sin cambios ({rel(req)})")
        py = venv_python(comp)
        if kind == "notebook":
            _kernel(py, f"quantlab-nb-{comp.name}", f"QuantLab nb ({comp.name})")
    elif env in SHARED:
        if kind == "notebook" and env != "research":
            raise SystemExit(f"{rel(comp)}/lab.toml: los notebooks usan 'research' o 'local'")
        py = venv_python(ROOT / "envs" / env)
        # Si antes tenía entorno propio y ya no, se elimina el sobrante.
        shutil.rmtree(comp / ".venv", ignore_errors=True)
    else:
        raise SystemExit(f"{rel(comp)}/lab.toml: entorno desconocido '{env}'")
    info = {"path": rel(comp), "env": env, "python": rel(py)}
    if kind == "app" and "entry" in cfg:
        info["entry"] = cfg["entry"]
    if kind == "notebook":
        k = _kernel_for(cfg, comp)
        _converge_notebooks(comp, k)
        info["kernel"] = k[0]
    return info


def components(kind: str) -> list[Path]:
    base = KINDS[kind][0]
    return sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith((".", "_")))


def _kernels_dir() -> Path:
    if IS_WIN:
        return Path(os.environ["APPDATA"]) / "jupyter" / "kernels"
    return Path.home() / ".local" / "share" / "jupyter" / "kernels"


def _clean_kernels(expected: set[str]) -> None:
    kd = _kernels_dir()
    if not kd.is_dir():
        return
    for k in kd.iterdir():
        if k.name.startswith("quantlab-") and k.name not in expected:
            shutil.rmtree(k, ignore_errors=True)
            print(f"  kernel obsoleto eliminado: {k.name}")


def repair() -> None:
    """Borra todos los entornos (salvo el de la propia herramienta lab) para reconstruirlos."""
    targets = [ROOT / "envs" / n / ".venv" for n in SHARED]
    for kind in KINDS:
        targets += [c / ".venv" for c in components(kind)]
    for t in targets:
        if t.exists():
            shutil.rmtree(t, ignore_errors=True)
            print(f"  eliminado {rel(t)}")


def sync_all() -> None:
    registry = {"envs": {}, "apps": {}, "notebooks": {}}
    for name in SHARED:
        registry["envs"][name] = sync_shared(name)
    for kind, key in (("app", "apps"), ("notebook", "notebooks")):
        for comp in components(kind):
            registry[key][comp.name] = sync_component(kind, comp)
    expected = {"quantlab-research"} | {
        f"quantlab-nb-{n}" for n, c in registry["notebooks"].items() if c["env"] == "local"}
    _clean_kernels(expected)
    write_yaml(ROOT / "config" / "registry.yaml", registry)
    print(f"\n[ok] Registro actualizado: config/registry.yaml "
          f"({len(registry['apps'])} apps, {len(registry['notebooks'])} notebooks)")


def _free_port(start: int = 8501) -> int:
    import socket
    for port in range(start, start + 100):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sk:
            if sk.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise SystemExit("No hay puertos libres entre 8501 y 8600.")


RUNS = ROOT / ".tools" / "run"


def run_app(name: str, background: bool = False) -> None:
    """Lanza una app con SU entorno, ignorando cualquier Streamlit del sistema.
    - Puerto libre automático (varias apps a la vez, o junto a otro Streamlit ya abierto).
    - Modo headless: sin la pregunta de email del primer arranque que bloquearía al agente.
    - Respeta la configuración propia de la app (.streamlit/config.toml en su carpeta)."""
    import time
    import webbrowser
    reg = read_yaml(ROOT / "config" / "registry.yaml", {}) or {}
    app = reg.get("apps", {}).get(name)
    if not app or not (ROOT / app["python"]).exists():
        # App nueva, importada o con entorno roto: se prepara sola en vez de fallar.
        print(f"[preparando] entorno de '{name}'")
        sync_all()
        app = (read_yaml(ROOT / "config" / "registry.yaml", {}) or {}).get("apps", {}).get(name)
        if not app:
            raise SystemExit(f"No existe la app '{name}' en apps/streamlit/")
    comp = ROOT / app["path"]
    port = _free_port()
    env = clean_env()
    env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
    env["STREAMLIT_SERVER_HEADLESS"] = "true"
    cmd = [str(ROOT / app["python"]), "-m", "streamlit", "run", app["entry"], "--server.port", str(port)]
    url = f"http://localhost:{port}"
    kw = {"cwd": comp, "env": env}
    if background:
        if IS_WIN:
            kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        log = (RUNS / f"{name}.log")
        RUNS.mkdir(parents=True, exist_ok=True)
        kw["stdout"] = kw["stderr"] = open(log, "w", encoding="utf-8")
    proc = subprocess.Popen(cmd, **kw)
    import socket
    for _ in range(60):
        time.sleep(0.5)
        with socket.socket() as sk:
            if sk.connect_ex(("127.0.0.1", port)) == 0:
                break
    print(f"[ok] {name} en {url}")
    webbrowser.open(url)
    if background:
        (RUNS / f"{name}.json").write_text(json.dumps({"pid": proc.pid, "port": port, "url": url}))
    else:
        try:
            proc.wait()
        except KeyboardInterrupt:
            proc.terminate()


def stop_app(name: str) -> None:
    f = RUNS / f"{name}.json"
    if not f.exists():
        print(f"{name} no está corriendo en segundo plano.")
        return
    pid = json.loads(f.read_text())["pid"]
    if IS_WIN:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    else:
        import signal
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    f.unlink()
    print(f"[ok] {name} detenida")


APP_TEMPLATE = '''"""{name} — app de QuantLab."""
import streamlit as st
from qlcore import ROOT

st.set_page_config(page_title="{name}", layout="wide")
st.title("{name}")
st.caption(f"QuantLab en {{ROOT}}")
'''


def new_component(kind: str, name: str) -> None:
    comp = KINDS[kind][0] / name
    if comp.exists():
        raise SystemExit(f"Ya existe: {rel(comp)}")
    comp.mkdir(parents=True)
    if kind == "app":
        (comp / "app.py").write_text(APP_TEMPLATE.format(name=name), encoding="utf-8")
        _write_labtoml(comp, {"env": "apps", "entry": "app.py"})
    else:
        _write_labtoml(comp, {"env": "research"})
        (comp / "README.md").write_text(
            f"# {name}\n\nKernel: QuantLab (research). Enlazar con su página en la wiki.\n",
            encoding="utf-8")
    print(f"[ok] Creado {rel(comp)}. Ejecuta: lab sync")


def run_jupyter(classic: bool = False) -> None:
    """Abre el Jupyter de QuantLab con configuración propia (ignora ~/.jupyter del sistema)."""
    py = venv_python(ROOT / "envs" / "research")
    if not py.exists():
        raise SystemExit("Falta el entorno research. Ejecuta QuantLab-Setup.cmd")
    env = clean_env()
    env["JUPYTER_CONFIG_DIR"] = str(ROOT / "config" / "jupyter")
    app = "notebook" if classic else "lab"
    cmd = [str(py), "-m", "jupyter", app, f"--ServerApp.root_dir={ROOT}"]
    print("  $", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, env=env)


def run_admin() -> None:
    """Abre la app de administración; si ya está corriendo, solo abre el navegador."""
    import socket
    import webbrowser
    f = RUNS / "admin.json"
    if f.exists():
        try:
            info = json.loads(f.read_text())
            with socket.socket() as sk:
                if sk.connect_ex(("127.0.0.1", int(info["port"]))) == 0:
                    print(f"[ok] la app de administración ya está abierta en {info['url']}")
                    webbrowser.open(info["url"])
                    return
        except (ValueError, KeyError, OSError):
            pass
        f.unlink(missing_ok=True)
    run_app("admin", background=True)


def run_core(argv: list[str]) -> int:
    """Ejecuta `lab datos|exp|mt5|mcp ...` en el entorno core (donde están MetaTrader5, pandas y mcp)."""
    py = venv_python(ROOT / "envs" / "core")
    if not py.exists():
        print("Falta el entorno core. Ejecuta QuantLab-Setup.cmd")
        return 1
    env = clean_env()
    env["PYTHONIOENCODING"] = "utf-8"
    mod = ["-m", "qlcore.mcp_server"] if argv[0] == "mcp" else ["-m", "qlcore.cli", *argv]
    return subprocess.run([str(py), *mod], cwd=ROOT, env=env).returncode


def run_rag(argv: list[str]) -> int:
    """Ejecuta `lab biblioteca ...` y `lab mcp-biblioteca` en el entorno rag (Docling, LanceDB, modelos)."""
    py = venv_python(ROOT / "envs" / "rag")
    if not py.exists():
        print("Falta el entorno rag. Ejecuta QuantLab-Setup.cmd")
        return 1
    env = clean_env()
    env["PYTHONIOENCODING"] = "utf-8"
    mod = ["-m", "qlrag.mcp_server"] if argv[0] == "mcp-biblioteca" else ["-m", "qlrag.cli", *argv[1:]]
    return subprocess.run([str(py), *mod], cwd=ROOT, env=env).returncode


def run_tests(extra: list[str]) -> int:
    """Pruebas de qlcore (MetaTrader 5 simulado, entorno research) y de qlrag (modelos simulados, entorno rag)."""
    rc = 0
    for nombre, carpeta, entorno in (("qlcore", ROOT / "libs" / "qlcore" / "tests", "research"),
                                     ("qlrag", ROOT / "libs" / "qlrag" / "tests", "rag"),
                                     ("lab", ROOT / "tools" / "lab" / "tests", "research")):
        py = venv_python(ROOT / "envs" / entorno)
        if not py.exists():
            print(f"Falta el entorno {entorno}. Ejecuta QuantLab-Setup.cmd")
            rc = 1
            continue
        print(f"\n[pruebas de {nombre}]")
        rc |= subprocess.run([str(py), "-m", "pytest", str(carpeta), "-q", "-p", "no:cacheprovider", *extra],
                             cwd=ROOT, env=clean_env()).returncode
    return rc
