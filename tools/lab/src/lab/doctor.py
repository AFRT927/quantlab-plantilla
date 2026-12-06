"""Diagnóstico del laboratorio. `--brief`: solo problemas (lo usa el hook de Claude Code)."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .common import IS_WIN, PYTHON_VERSION, ROOT, TOOLCHAIN, TOOLS, emit_json, harness_version, read_yaml, tool, venv_python
from .envs import SHARED
from . import agent, fingerprint
from .secrets import SECRETS, SOPS_CFG, key_file

OK, BAD, WARN = "[ok]  ", "[FALTA]", "[aviso]"
FIX = "doble clic en QuantLab-Setup.cmd"


def repo_layout() -> tuple[str, str]:
    """Comprueba que la raíz del repositorio git sea la raíz del laboratorio (ADR-0022).
    Devuelve (estado, detalle): estado en {"ok", "anidado", "sin-repo"}."""
    try:
        r = subprocess.run([tool("git"), "-C", str(ROOT), "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True)
    except OSError:
        return "sin-repo", "git no disponible"
    if r.returncode != 0:
        return "sin-repo", "la carpeta no está en un repositorio git"
    top = Path(r.stdout.strip()).resolve()
    if os.path.normcase(str(top)) != os.path.normcase(str(ROOT.resolve())):
        return "anidado", f"la raíz del repositorio es {top}, pero el laboratorio está en {ROOT}"
    return "ok", ""


def _biblioteca() -> list[tuple]:
    """Chequeos rápidos (sin cargar modelos ni releer PDFs): corren al iniciar cada sesión."""
    import json as _json
    from . import tareas
    out = []
    lock = (read_yaml(ROOT / "config" / "modelos.lock.yaml", {}) or {}).get("modelos", {}) or {}
    base = ROOT / ".tools" / "models"
    faltan = [k for k in lock if not (base / k).is_dir()]
    if not lock:
        out.append((WARN, "modelos de la biblioteca sin descargar", FIX))
    elif faltan:
        out.append((BAD, f"faltan {len(faltan)} modelo(s) de la biblioteca en este PC", FIX))
    else:
        out.append((OK, f"{len(lock)} modelos de la biblioteca con versión fijada"))
    if IS_WIN:
        out.append((OK, "vigilante de la bandeja (tarea programada)") if tareas.existe()
                   else (WARN, "falta la tarea programada del vigilante de PDFs", FIX))
    pdfs = [p for b in ("libros", "papers") for p in (ROOT / "vault" / "raw" / b).rglob("*")
            if p.suffix.lower() == ".pdf"] if (ROOT / "vault" / "raw").is_dir() else []
    hechos, revisar = set(), 0
    for m in (ROOT / "vault" / "raw" / "_procesado").glob("*/manifiesto.json"):
        try:
            d = _json.loads(m.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if d.get("completo"):
            hechos.add(d.get("archivo"))
        revisar += len(d.get("revision", {}))
    pend = [p for p in pdfs if p.relative_to(ROOT).as_posix() not in hechos]
    texto = f"{len(pdfs)} PDF(s) en la bandeja, {len(pend)} pendiente(s) de procesar"
    out.append((OK, texto + (f" · {revisar} página(s) por revisar" if revisar else "")))
    return out


def checks() -> list[dict]:
    """Lista estructurada de chequeos: {seccion, estado (ok|falta|aviso), texto, arreglo}."""
    from . import backup, hardware, migrate, obsidian
    items: list[dict] = []
    sec = {"v": ""}

    def section(t):
        sec["v"] = t

    def line(status, text, fix=FIX):
        estado = {OK: "ok", BAD: "falta", WARN: "aviso"}[status]
        items.append({"seccion": sec["v"], "estado": estado, "texto": text,
                      "arreglo": fix if estado != "ok" else ""})

    section("Toolchain (versiones fijas, verificadas por SHA256)")
    for name, t in TOOLCHAIN["tools"].items():
        stamp = TOOLS / "stamps" / f"{name}.txt"
        okstamp = stamp.exists() and stamp.read_text().strip() == f"{t['version']} {t['sha256']}"
        files_ok = all((TOOLS / "bin" / f).exists() for f in t["files"].values())
        line(OK if (okstamp and files_ok) else BAD, f"{name} {t['version']}")
    py_dir = TOOLS / "python"
    has_py = py_dir.is_dir() and any(PYTHON_VERSION in p.name for p in py_dir.iterdir())
    line(OK if has_py else BAD, f"Python {PYTHON_VERSION} aislado en .tools")
    pv = (ROOT / ".python-version").read_text().strip()
    line(OK if pv == PYTHON_VERSION else BAD, ".python-version coincide con toolchain.json",
         f"poner {PYTHON_VERSION} en .python-version")
    line(OK if os.path.isabs(tool("git")) else BAD, "git")

    section("Coherencia del sistema")
    estado, detalle = repo_layout()
    if estado == "ok":
        line(OK, "la raíz del repositorio es la raíz del laboratorio")
    elif estado == "anidado":
        line(BAD, f"estructura anidada: {detalle}",
             "ver docs/migraciones/2026-12-03-raiz-del-repositorio.md")
    else:
        line(WARN, f"sin repositorio git ({detalle})",
             "GitHub Desktop: File > Add local repository, eligiendo ESTA carpeta (la que contiene AGENTS.md)")
    reasons = fingerprint.needs_rebuild()
    line(OK if not reasons else BAD, "entornos coherentes con este PC" + (f" ({'; '.join(reasons)})" if reasons else ""))
    od = os.environ.get("OneDrive")
    in_od = bool(od) and str(ROOT).lower().startswith(od.lower())
    line(WARN if in_od else OK, "fuera de OneDrive", f"mover a {Path.home() / 'QuantLab'}")
    st = migrate.status()
    line(OK if st["pendientes"] == 0 else WARN,
         "migraciones al día" if st["pendientes"] == 0 else f"{st['pendientes']} migración(es) pendiente(s)")

    section("Hardware (ADR-0010)")
    prof = hardware.saved()
    if not prof:
        line(WARN, "perfil de hardware sin detectar")
    else:
        g = prof.get("gpu", {})
        line(OK, f"perfil {prof['perfil']}: RAM {prof['ram_gb']} GB, {prof['nucleos_logicos']} núcleos"
                 + (f", {g.get('nombre')}" if g.get("nvidia") else ""))
        for a in hardware.below_minimum(prof):
            line(WARN, a, "ver requisitos mínimos en docs/requisitos.md")

    section("Agente (ADR-0009)")
    line(OK if not agent.problems() else BAD, "adaptador del agente sincronizado", "lab agent sync")
    mst = agent.mcp_estado()
    if mst["error"]:
        line(WARN, f"servidores MCP del laboratorio: {mst['error']}", "revisa ese archivo")
    else:
        for n in mst["aprobados"]:
            line(OK, f"servidor MCP {n} aprobado en Claude Code")
        for n in mst["pendientes"]:
            line(WARN, f"servidor MCP {n} sin aprobar en Claude Code", FIX)
        for n in mst["desactivados"]:
            line(WARN, f"servidor MCP {n} desactivado por ti en Claude Code", "actívalo con /mcp")

    section("Entornos")
    for name in SHARED:
        line(OK if venv_python(ROOT / "envs" / name).exists() else BAD, f"envs/{name}")

    section("Biblioteca de PDFs (ADR-0028)")
    for item in _biblioteca():
        line(*item)

    section("Secretos")
    line(OK if key_file().exists() else BAD, f"llave age ({key_file()})")
    line(OK if SOPS_CFG.exists() else BAD, ".sops.yaml")
    if not SECRETS.exists():
        line(WARN, "sin credenciales MT5", "app de administración > Credenciales")
    else:
        from .secrets import accounts
        sin = [a["alias"] for a in accounts() if a["tipo"] not in ("demo", "real")]
        if sin:
            line(WARN, f"cuentas sin clasificar como demo o real: {', '.join(sin)}",
                 "app de administración > Credenciales")

    from . import seguridad
    sg = seguridad.estado()
    if (ROOT / ".git").exists():
        line(OK if sg["core.hooksPath"] == ".githooks" else WARN, "revisor de secretos antes de cada commit", FIX)
        line(OK if sg["filter.nblimpio.clean"] else WARN, "limpieza de salidas de notebooks al subirlos", FIX)

    section("MetaTrader 5")
    terms = read_yaml(ROOT / "config" / "terminals.yaml", {}) or {}
    line(OK if terms else WARN, f"{len(terms)} terminal(es) registrados", "lab terminals detect")
    for alias, t in terms.items():
        line(OK if Path(t["exe"]).exists() else BAD, f"terminal '{alias}' en su ruta", "lab terminals detect")
        if t.get("tipo") not in ("demo", "real"):
            line(WARN, f"terminal '{alias}' sin clasificar como demo o real", "app de administración > Terminales")

    section("Obsidian y respaldo")
    ob = obsidian.status()
    if ob["registrada"] is not None:
        line(OK if ob["registrada"] else WARN, "bóveda registrada en Obsidian", "lab obsidian abrir")
    cfg = backup.config()
    if not cfg.get("destino"):
        line(WARN, "sin carpeta de respaldo para datos y libros", "app de administración > Respaldo")
    elif not Path(cfg["destino"]).is_dir():
        line(WARN, f"carpeta de respaldo no disponible ({cfg['destino']})", "conectar el disco o elegir otra carpeta")
    else:
        line(OK, f"carpeta de respaldo: {cfg['destino']}")
        if IS_WIN:
            from . import tareas
            line(OK if tareas.respaldo_existe() else WARN, "respaldo semanal programado (domingos, si hay cambios)", FIX)
    return items


def run(brief: bool = False, as_json: bool = False) -> int:
    items = checks()
    bad = [i for i in items if i["estado"] == "falta"]
    if as_json:
        emit_json({"checks": items, "problemas": len(bad), "avisos": sum(1 for i in items if i["estado"] == "aviso"),
                   "version_harness": harness_version(), "raiz": str(ROOT)})
        return 1 if bad else 0
    label = {"ok": OK, "falta": BAD, "aviso": WARN}
    if brief:
        probs = [i for i in items if i["estado"] != "ok"]
        print("QuantLab: todo en orden." if not probs else
              "QuantLab — problemas detectados:\n" + "\n".join(
                  f"  {label[i['estado']]} {i['texto']} -> {i['arreglo']}" for i in probs))
    else:
        current = None
        for i in items:
            if i["seccion"] != current:
                current = i["seccion"]
                print(current)
            print(f"  {label[i['estado']]} {i['texto']}" + (f"  ->  {i['arreglo']}" if i["estado"] != "ok" else ""))
        print("\n" + ("Todo listo." if not bad else f"{len(bad)} problema(s) por resolver."))
    return 1 if bad else 0
