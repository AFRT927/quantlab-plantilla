"""`lab info disco|memoria`: consumo de disco y memoria del laboratorio (REQ-37)."""
from __future__ import annotations

import os
from pathlib import Path

from .common import IS_WIN, ROOT, read_yaml

GB = 1024 ** 3


def _size(path: Path) -> tuple[int, int]:
    """(bytes, archivos) de una ruta, sin seguir enlaces simbólicos."""
    if not path.exists():
        return 0, 0
    if path.is_file():
        return path.stat().st_size, 1
    total = files = 0
    stack = [str(path)]
    while stack:
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    try:
                        if e.is_symlink():
                            continue
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        else:
                            total += e.stat(follow_symlinks=False).st_size
                            files += 1
                    except OSError:
                        continue
        except OSError:
            continue
    return total, files


def _venvs() -> list[Path]:
    found = []
    for base in (ROOT / "envs", ROOT / "tools", ROOT / "apps", ROOT / "notebooks"):
        if base.is_dir():
            found += [p for p in base.rglob(".venv") if p.is_dir()]
    return found


def _artifacts() -> list[Path]:
    return [p for p in (ROOT / "experiments").glob("*/artifacts") if p.is_dir()]


def _local_appdata() -> Path | None:
    v = os.environ.get("LOCALAPPDATA")
    return Path(v) / "QuantLab" if v else Path.home() / ".cache" / "QuantLab"


# (clave, etiqueta, descripción, rutas)  — el orden importa: lo que no cae en ninguna parte es "código y harness".
def _parts() -> list[tuple[str, str, str, list[Path]]]:
    raw = ROOT / "vault" / "raw"
    return [
        ("wiki", "Wiki", "Conocimiento compilado, plantillas y configuración de Obsidian",
         [ROOT / "vault" / "wiki", ROOT / "vault" / "_plantillas", ROOT / "vault" / ".obsidian"]),
        ("fuentes", "Fuentes: papers y artículos", "PDFs y archivos en raw/ salvo la biblioteca de libros",
         [raw / "papers", raw / "articulos", raw / "datos", raw / "assets"]),
        ("libros", "Biblioteca de libros (PDF)", "vault/raw/libros: entrada del RAG", [raw / "libros"]),
        ("procesado", "Libros procesados", "vault/raw/_procesado: texto con anclas de página", [raw / "_procesado"]),
        ("rag", "Índice del RAG", "Embeddings e índice de búsqueda (Fase 4)", [ROOT / "rag"]),
        ("datos", "Datos de mercado", "data/: ticks y velas en Parquet", [ROOT / "data"]),
        ("artefactos", "Experimentos: artefactos", "Reportes MT5, operaciones, curvas (no versionado)", _artifacts()),
        ("experimentos", "Experimentos: registro", "Pre-registros, estrategias y resultados (versionado)", [ROOT / "experiments"]),
        ("entornos", "Entornos Python", "Entornos virtuales de core, research, apps y componentes", _venvs()),
        ("toolchain", "Python y herramientas", ".tools: Python fijo, uv, age, sops", [ROOT / ".tools"]),
        ("git", "Historial de versiones", ".git: historial local del repositorio", [ROOT / ".git"]),
    ]


def disk() -> dict:
    total_root, files_root = _size(ROOT)
    parts, counted = [], 0
    for key, label, desc, paths in _parts():
        b = f = 0
        for p in paths:
            pb, pf = _size(p)
            b += pb
            f += pf
        if key == "experimentos":  # el registro sin los artefactos, que ya se contaron aparte
            art = sum(_size(p)[0] for p in _artifacts())
            b -= art
        parts.append({"clave": key, "parte": label, "descripcion": desc, "bytes": b, "archivos": f})
        counted += b
    parts.append({"clave": "codigo", "parte": "Código, harness y documentación",
                  "descripcion": "Herramienta lab, qlcore, apps, notebooks, docs, harness",
                  "bytes": max(total_root - counted, 0), "archivos": None})
    ext_base = _local_appdata()
    externos = []
    for key, label, sub in (("uvcache", "Caché de descargas (uv)", "uv-cache"),
                            ("logs", "Registros del instalador", "logs")):
        b, f = _size(ext_base / sub) if ext_base else (0, 0)
        externos.append({"clave": key, "parte": label, "ruta": str(ext_base / sub) if ext_base else "",
                         "bytes": b, "archivos": f})
    import shutil
    du = shutil.disk_usage(ROOT)
    return {"raiz": str(ROOT), "total_laboratorio": total_root, "partes": parts, "externos": externos,
            "total_externos": sum(e["bytes"] for e in externos),
            "disco": {"total": du.total, "usado": du.used, "libre": du.free}}


def _terminal_exes() -> dict[str, str]:
    terms = read_yaml(ROOT / "config" / "terminals.yaml", {}) or {}
    return {os.path.normcase(str(Path(t["exe"]))): alias for alias, t in terms.items() if t.get("exe")}


def _role(proc, cmd: list[str]) -> str:
    text = " ".join(cmd).lower()
    if "streamlit" in text:
        try:
            cwd = Path(proc.cwd())
            if cwd.parent.name == "streamlit":
                return "App de administración" if cwd.name == "admin" else f"App Streamlit: {cwd.name}"
        except Exception:
            pass
        return "App Streamlit"
    if "ipykernel" in text:
        return "Jupyter: kernel"
    if "jupyter" in text:
        return "Jupyter: servidor"
    if "lab.cli" in text or text.endswith(" lab") or "\\lab\\" in text or "/lab/" in text:
        return "Herramienta lab"
    return "Python del laboratorio"


def memory() -> dict:
    import psutil
    vm = psutil.virtual_memory()
    root_n = os.path.normcase(str(ROOT))
    terms = _terminal_exes()
    procs = []
    for p in psutil.process_iter(["pid", "name", "exe", "cmdline", "memory_info"]):
        try:
            exe = p.info.get("exe") or ""
            exe_n = os.path.normcase(exe)
            rss = p.info["memory_info"].rss if p.info.get("memory_info") else 0
            if exe_n in terms:
                role = f"MetaTrader 5: {terms[exe_n]}"
            elif exe_n.startswith(root_n):
                role = _role(p, p.info.get("cmdline") or [])
            else:
                continue
            procs.append({"pid": p.info["pid"], "proceso": p.info.get("name") or "", "rol": role, "rss": rss})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    procs.sort(key=lambda x: x["rss"], reverse=True)
    return {"sistema": {"total": vm.total, "disponible": vm.available, "usada": vm.total - vm.available,
                        "porcentaje": vm.percent},
            "laboratorio": sum(x["rss"] for x in procs), "procesos": procs}


def fmt_bytes(n: int | None) -> str:
    if n is None:
        return "—"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return str(n)


def show_disk(d: dict) -> None:
    print(f"Laboratorio en {d['raiz']}: {fmt_bytes(d['total_laboratorio'])}")
    for p in sorted(d["partes"], key=lambda x: x["bytes"], reverse=True):
        print(f"  {fmt_bytes(p['bytes']):>10}  {p['parte']}")
    print(f"Fuera de la carpeta: {fmt_bytes(d['total_externos'])}")
    for e in d["externos"]:
        print(f"  {fmt_bytes(e['bytes']):>10}  {e['parte']} ({e['ruta']})")
    print(f"Disco: {fmt_bytes(d['disco']['libre'])} libres de {fmt_bytes(d['disco']['total'])}")


def show_memory(m: dict) -> None:
    s = m["sistema"]
    print(f"RAM del sistema: {fmt_bytes(s['usada'])} usada de {fmt_bytes(s['total'])} ({s['porcentaje']:.0f} %)")
    print(f"Laboratorio: {fmt_bytes(m['laboratorio'])} en {len(m['procesos'])} proceso(s)")
    for p in m["procesos"]:
        print(f"  {fmt_bytes(p['rss']):>10}  {p['rol']}  (pid {p['pid']})")
