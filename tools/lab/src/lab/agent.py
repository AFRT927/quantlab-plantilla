"""`lab agent`: adaptadores del agente generados desde el núcleo neutral (ADR-0009).

Núcleo (se edita):      AGENTS.md, .agents/skills/
Adaptador de Claude:    CLAUDE.md, .claude/skills/  (GENERADOS, no editar)
`.claude/settings.json` también es del adaptador, pero se mantiene a mano vía ADR: aquí no se toca.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path

from .common import ROOT, read_yaml

CORE_SKILLS = ROOT / ".agents" / "skills"
CLAUDE_SKILLS = ROOT / ".claude" / "skills"
CLAUDE_MD = ROOT / "CLAUDE.md"
LEEME = "LEEME-GENERADO.md"
LEEME_TEXT = "Copia generada desde .agents/skills por `lab agent sync`. No editar aquí.\n"
CLAUDE_MD_TEXT = (
    "<!-- Adaptador para Claude, GENERADO por `lab agent sync`. No editar: las reglas están en AGENTS.md. -->\n"
    "@AGENTS.md\n"
)
SUPPORTED = {"claude"}
MCP_JSON = ROOT / ".mcp.json"
# Servidores MCP del laboratorio (formato abierto). En Windows, un .cmd necesita `cmd /c`.
# ${CLAUDE_PROJECT_DIR:-.}: raíz del proyecto, o la carpeta actual si la variable no llega.
MCP_TEXT = json.dumps({"mcpServers": {
    "quantlab-mt5": {"command": "cmd", "args": ["/c", "${CLAUDE_PROJECT_DIR:-.}\\lab.cmd", "mcp"]},
    "quantlab-biblioteca": {"command": "cmd", "args": ["/c", "${CLAUDE_PROJECT_DIR:-.}\\lab.cmd", "mcp-biblioteca"]},
}}, indent=2) + "\n"


MCP_SERVIDORES = ("quantlab-mt5", "quantlab-biblioteca")


def user_settings() -> Path:
    """Configuración personal de Claude Code (~/.claude/settings.json, o CLAUDE_CONFIG_DIR si está definida)."""
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(base) if base else Path.home() / ".claude") / "settings.json"


def _leer_user_settings() -> tuple[dict | None, str]:
    f = user_settings()
    if not f.is_file():
        return {}, ""
    try:
        data = json.loads(f.read_text(encoding="utf-8-sig") or "{}")
    except (OSError, ValueError) as e:
        return None, f"no se pudo leer {f} ({type(e).__name__}); no se tocó"
    return (data, "") if isinstance(data, dict) else (None, f"{f} no es un objeto JSON; no se tocó")


def mcp_estado() -> dict:
    """¿Está aprobado cada servidor MCP del laboratorio en la configuración personal? (ADR-0027)

    Un repositorio no puede aprobar sus propios servidores (`.claude/settings.json` del proyecto se ignora
    en carpetas no confiadas), pero la configuración personal sí cuenta en cualquier carpeta."""
    data, err = _leer_user_settings()
    if data is None:
        return {"archivo": str(user_settings()), "error": err, "aprobados": [], "pendientes": [], "desactivados": []}
    on, off = set(data.get("enabledMcpjsonServers") or []), set(data.get("disabledMcpjsonServers") or [])
    return {"archivo": str(user_settings()), "error": "",
            "aprobados": [n for n in MCP_SERVIDORES if n in on and n not in off],
            "pendientes": [n for n in MCP_SERVIDORES if n not in on and n not in off],
            "desactivados": [n for n in MCP_SERVIDORES if n in off]}


def aprobar_mcp(quiet: bool = False) -> int:
    """Añade los servidores del laboratorio a `enabledMcpjsonServers` de la configuración personal.

    Solo agrega esos nombres: no cambia ninguna otra clave, respeta un servidor que el usuario haya
    desactivado y no toca un archivo que no se pueda leer. Guarda una copia `.bak` antes de escribir."""
    st = mcp_estado()
    if st["error"]:
        print(f"  [aviso] {st['error']}")
        return 1
    for n in st["desactivados"]:
        print(f"  [aviso] '{n}' está desactivado en tu configuración personal de Claude Code; se respeta. "
              "Actívalo con /mcp si lo quieres.")
    if not st["pendientes"]:
        if not quiet and st["aprobados"]:
            print("  [ok] servidores MCP del laboratorio aprobados en tu configuración de Claude Code")
        return 0
    f = user_settings()
    data, _ = _leer_user_settings()
    lista = list(data.get("enabledMcpjsonServers") or [])
    data["enabledMcpjsonServers"] = lista + [n for n in st["pendientes"] if n not in lista]
    f.parent.mkdir(parents=True, exist_ok=True)
    if f.is_file():
        shutil.copy2(f, f.with_name(f.name + ".bak"))
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, f)
    print(f"  [ok] aprobado en tu configuración de Claude Code: {', '.join(st['pendientes'])} "
          "(se activa en la próxima sesión)")
    return 0


def _norm(data: bytes) -> bytes:
    # Git en Windows puede convertir LF<->CRLF al hacer checkout; la huella ignora esa diferencia.
    return data.replace(b"\r\n", b"\n")


def _digest(p: Path) -> str:
    return hashlib.sha256(_norm(p.read_bytes())).hexdigest()


def _tree(base: Path, skip: set[str] = frozenset()) -> dict[str, str]:
    if not base.is_dir():
        return {}
    return {f.relative_to(base).as_posix(): _digest(f)
            for f in sorted(base.rglob("*")) if f.is_file() and f.relative_to(base).as_posix() not in skip}


def problems() -> list[str]:
    """Diferencias entre el núcleo y el adaptador de Claude (vacío = sincronizado)."""
    out: list[str] = []
    if not CORE_SKILLS.is_dir():
        return ["no existe .agents/skills (núcleo)"]
    core, copy = _tree(CORE_SKILLS), _tree(CLAUDE_SKILLS, {LEEME})
    for f in sorted(core.keys() - copy.keys()):
        out.append(f"falta en .claude/skills: {f}")
    for f in sorted(copy.keys() - core.keys()):
        out.append(f"sobra en .claude/skills: {f}")
    for f in sorted(core.keys() & copy.keys()):
        if core[f] != copy[f]:
            out.append(f"distinto en .claude/skills: {f}")
    leeme = CLAUDE_SKILLS / LEEME
    if not leeme.is_file() or _norm(leeme.read_bytes()).decode("utf-8") != LEEME_TEXT:
        out.append(f".claude/skills/{LEEME} ausente o modificado")
    if not CLAUDE_MD.is_file() or _norm(CLAUDE_MD.read_bytes()).decode("utf-8") != CLAUDE_MD_TEXT:
        out.append("CLAUDE.md ausente o modificado")
    if not MCP_JSON.is_file() or _norm(MCP_JSON.read_bytes()).decode("utf-8") != MCP_TEXT:
        out.append(".mcp.json ausente o modificado")
    return out


def sync(quiet: bool = False) -> int:
    if not CORE_SKILLS.is_dir():
        print("[error] no existe .agents/skills: no hay núcleo desde el que generar el adaptador.")
        return 1
    if CLAUDE_SKILLS.exists():
        shutil.rmtree(CLAUDE_SKILLS)
    shutil.copytree(CORE_SKILLS, CLAUDE_SKILLS)
    (CLAUDE_SKILLS / LEEME).write_text(LEEME_TEXT, encoding="utf-8", newline="\n")
    CLAUDE_MD.write_text(CLAUDE_MD_TEXT, encoding="utf-8", newline="\n")
    MCP_JSON.write_text(MCP_TEXT, encoding="utf-8", newline="\n")
    n = len(_tree(CORE_SKILLS))
    if not quiet:
        print(f"[ok] adaptador de Claude regenerado: CLAUDE.md + .claude/skills ({n} archivo(s) desde .agents/skills)")
    return 0


def check() -> int:
    probs = problems()
    if probs:
        print("[FALTA] adaptador del agente desincronizado -> lab agent sync")
        for p in probs:
            print(f"  - {p}")
        return 1
    print("[ok] adaptador del agente sincronizado con el núcleo")
    return 0


def usar(proveedor: str) -> int:
    proveedor = proveedor.strip().lower()
    if proveedor not in SUPPORTED:
        print(f"[no aplicado] El adaptador para '{proveedor}' aún no existe: requiere un ADR e implementación "
              "(ADR-0009). No se cambió nada.")
        return 1
    cfg = read_yaml(ROOT / "config" / "agent.yaml", {}) or {}
    print(f"Proveedor '{proveedor}' (modelo por defecto: {cfg.get('modelo_nombre', '?')}). Regenerando adaptador...")
    return sync()


def estado() -> dict:
    cfg = read_yaml(ROOT / "config" / "agent.yaml", {}) or {}
    probs = problems()
    return {"proveedor": cfg.get("proveedor"), "modelo": cfg.get("modelo"),
            "modelo_nombre": cfg.get("modelo_nombre"), "adaptadores": cfg.get("adaptadores", []),
            "soportados": sorted(SUPPORTED), "sincronizado": not probs, "problemas": probs,
            "skills": sorted(p.name for p in CORE_SKILLS.iterdir() if p.is_dir()) if CORE_SKILLS.is_dir() else []}


def run(action: str, proveedor: str | None = None) -> int:
    if action == "sync":
        return sync()
    if action == "check":
        return check()
    if not proveedor:
        print("uso: lab agent usar <proveedor>   (hoy: claude)")
        return 2
    return usar(proveedor)
