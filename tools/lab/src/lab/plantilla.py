"""`lab plantilla <carpeta>`: copia limpia de la tecnología del laboratorio, sin ningún contenido (ADR-0034).

Sirve para empezar de cero en otro PC o regalar el laboratorio sin entregar el propio trabajo.

Cómo garantiza que no se cuela nada delicado:
1. **Lista blanca**: solo se copian archivos *versionados* (nada local como `config/local.yaml`) que estén en
   una lista explícita de tecnología. Lo que no está en la lista no viaja, aunque se agregue en el futuro.
2. La wiki, la bandeja de PDFs, los experimentos, los notebooks y apps propios, los EA propios, las
   credenciales cifradas, `.sops.yaml` (llave pública de este laboratorio) y la clasificación de cuentas y
   terminales **no se copian**; la wiki y el banco de evaluación se crean vacíos.
3. **Repositorio nuevo, sin historial**: la copia empieza con `git init` y un único commit, así que el
   historial de este laboratorio (que contiene todo lo anterior) no viaja.
4. **Verificación final**: el revisor de secretos sobre todos los archivos, una lista de identificadores de
   este laboratorio (alias de cuentas y terminales, llave pública, títulos de la wiki) que no puede aparecer, y
   ningún archivo de las carpetas de contenido. Si algo falla, la copia se borra y no se entrega.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import subprocess
from pathlib import Path

from .common import ROOT, harness_version, read_yaml, tool

# ----------------------------------------------------------------------------- lista blanca
PREFIJOS = (".agents/", ".claude/", ".githooks/", ".github/", "tools/", "libs/", "harness/", "docs/",
            "migrations/", "mcp/", "envs/", "vault/_plantillas/", "vault/.obsidian/",
            "apps/streamlit/admin/", "apps/streamlit/resultados/")
ARCHIVOS = {".gitattributes", ".gitignore", ".mcp.json", ".python-version", "AGENTS.md", "CLAUDE.md",
            "QuantLab-Setup.cmd", "README.md", "lab", "lab.cmd", "toolchain.json",
            "apps/streamlit/README.md", "config/agent.yaml", "config/biblioteca.yaml", "config/modelos.lock.yaml",
            "config/migraciones.yaml", "config/jupyter/README.md", "experiments/README.md", "notebooks/README.md",
            "rag/README.md", "mql/README.md", "mql/include/Exportador.mqh", "mql/experts/QL_Ejemplo_Cruce.mq5",
            "mql/scripts/QL_SpreadSimbolo.mq5"}
# Carpetas de contenido: en la copia solo pueden tener .gitkeep o los esqueletos generados aquí.
CONTENIDO = ("vault/wiki/", "vault/raw/", "experiments/", "notebooks/", "secrets/", "data/", "rag/indice/",
             "apps/streamlit/", "mql/experts/", "mql/indicators/", "mql/scripts/", "mql/include/", "mql/libraries/")
PERMITIDOS_EN_CONTENIDO = {"experiments/README.md", "notebooks/README.md", "apps/streamlit/README.md",
                           "vault/wiki/index.md", "vault/wiki/log.md", "vault/wiki/overview.md",
                           "mql/include/Exportador.mqh", "mql/experts/QL_Ejemplo_Cruce.mq5",
                           "mql/scripts/QL_SpreadSimbolo.mq5"}
EXCLUIDOS_SIEMPRE = {".sops.yaml", "config/cuentas.yaml", "config/terminales-tipo.yaml", "config/laboratorio.yaml",
                     "config/local.yaml", "config/terminals.yaml", "config/registry.yaml", "secrets/mt5.yaml"}


def incluido(rel: str) -> bool:
    if rel in EXCLUIDOS_SIEMPRE:
        return False
    if rel in ARCHIVOS or rel.endswith("/.gitkeep"):
        return True
    return rel.startswith(PREFIJOS)


def _versionados(raiz: Path) -> list[str]:
    r = subprocess.run([tool("git"), "-C", str(raiz), "ls-files", "-z"], capture_output=True)
    if r.returncode != 0:
        raise SystemExit("La plantilla se genera desde un clon de git del laboratorio.")
    return sorted(x for x in r.stdout.decode("utf-8", "replace").split("\0") if x)


# ----------------------------------------------------------------------------- esqueletos
def _esqueletos(hoy: str) -> dict[str, str]:
    fm = lambda tipo: f"---\ntipo: {tipo}\nactualizado: {hoy}\n---\n"  # noqa: E731
    return {
        "vault/wiki/index.md": fm("indice") + "# Índice de la wiki\n\n> Catálogo de todas las páginas. El agente lo "
        "lee primero en cada consulta y lo actualiza en cada cambio.\n> Ver también: [[overview]] · [[log]]\n\n"
        + "".join(f"## {t}\n_(vacío)_\n\n" for t in ("Fuentes", "Autores", "Conceptos", "Métodos", "Estrategias",
                                                      "Experimentos", "Preguntas abiertas", "Síntesis")),
        "vault/wiki/log.md": fm("log") + f"# Bitácora\n\n## [{hoy}] inicio | laboratorio creado desde una plantilla limpia\n",
        "vault/wiki/overview.md": fm("overview") + "# Panorama\n\nTodavía no hay conocimiento compilado. "
        "Empieza ingiriendo una fuente (skill `wiki-ingest`).\n",
        "rag/evaluacion/preguntas.yaml": "# Banco de evaluación de la biblioteca (ADR-0028). Versionado.\n"
        "# La skill wiki-ingest agrega 3-5 preguntas por capítulo ingerido. Medir: `lab biblioteca evaluar`.\n"
        "preguntas: []\n",
        "config/laboratorio.yaml": "# Origen de este laboratorio (ADR-0034). Su identidad es el primer commit del repositorio.\n"
        f"origen: plantilla\ncreado: '{hoy}'\nversion_origen: {harness_version()}\n",
    }


# ----------------------------------------------------------------------------- verificación
def identificadores(raiz: Path) -> list[str]:
    """Cadenas propias de este laboratorio que no pueden aparecer en la plantilla."""
    ids: set[str] = set()
    for f in ("config/cuentas.yaml", "config/terminales-tipo.yaml", "config/terminals.yaml"):
        data = read_yaml(raiz / f, {}) or {}
        if isinstance(data, dict):
            ids |= {str(k) for k in data}
    sops = raiz / ".sops.yaml"
    if sops.is_file():
        ids |= set(re.findall(r"age1[0-9a-z]{20,}", sops.read_text(encoding="utf-8")))
    # Lo que delata el trabajo propio: estrategias, experimentos y síntesis (los conceptos y métodos públicos,
    # como el DSR, pueden aparecer en la documentación técnica sin revelar nada).
    for carpeta in ("estrategias", "experimentos", "sintesis"):
        d = raiz / "vault" / "wiki" / carpeta
        ids |= {p.stem for p in d.glob("*.md")} if d.is_dir() else set()
    exps = raiz / "experiments"
    for d in exps.iterdir() if exps.is_dir() else []:
        if d.is_dir():
            ids.add(d.name)
            est = read_yaml(d / "strategy.yaml", {}) or {}
            if isinstance(est, dict) and est.get("estrategia"):
                ids.add(str(est["estrategia"]))
    for p in (raiz / "vault" / "raw").rglob("*") if (raiz / "vault" / "raw").is_dir() else []:
        if p.is_file() and p.suffix.lower() == ".pdf":
            ids.add(p.stem)
    return sorted(i for i in ids if len(i) >= 6)


def verificar(destino: Path, prohibidos: list[str]) -> list[str]:
    from .seguridad import revisar_texto
    problemas = []
    for f in sorted(p for p in destino.rglob("*") if p.is_file() and ".git" not in p.relative_to(destino).parts):
        rel = f.relative_to(destino).as_posix()
        if rel.startswith(CONTENIDO) and not rel.endswith("/.gitkeep") and rel not in PERMITIDOS_EN_CONTENIDO \
                and not rel.startswith(("apps/streamlit/admin/", "apps/streamlit/resultados/")):
            problemas.append(f"{rel}: archivo de una carpeta de contenido")
        datos = f.read_bytes()
        if b"\0" in datos[:8000]:
            if f.suffix.lower() not in (".png", ".ico"):
                problemas.append(f"{rel}: archivo binario inesperado")
            continue
        texto = datos.decode("utf-8", "replace")
        problemas += revisar_texto(rel, texto)
        for p in prohibidos:
            if p in texto:
                problemas.append(f"{rel}: contiene un identificador de este laboratorio ({p[:12]}…)")
    return problemas


# ----------------------------------------------------------------------------- generar
def generar(destino: str | Path, raiz: Path = ROOT) -> dict:
    destino = Path(destino).expanduser().resolve()
    try:
        destino.relative_to(raiz.resolve())
        raise SystemExit("La plantilla no puede crearse dentro del laboratorio.")
    except ValueError:
        pass
    if destino.exists() and any(destino.iterdir()):
        raise SystemExit(f"La carpeta {destino} ya existe y no está vacía.")
    hoy = dt.date.today().isoformat()
    versionados = _versionados(raiz)
    copiar = [r for r in versionados if incluido(r)]
    excluidos = [r for r in versionados if not incluido(r)]
    prohibidos = identificadores(raiz)
    destino.mkdir(parents=True, exist_ok=True)
    try:
        for rel in copiar:
            src, dst = raiz / rel, destino / rel
            if not src.is_file():
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        for rel, texto in _esqueletos(hoy).items():
            p = destino / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(texto, encoding="utf-8", newline="\n")
        problemas = verificar(destino, prohibidos)
        if problemas:
            raise RuntimeError("La verificación encontró posible información delicada:\n  - " + "\n  - ".join(problemas[:30]))
        git = tool("git")

        def g(*args):
            r = subprocess.run([git, "-C", str(destino), *args], capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError(f"git {args[0]} falló: {r.stderr.strip()}")
        g("init", "-q", "-b", "main")
        g("add", "-A")
        for rel in ("lab", ".githooks/pre-commit"):          # mismo +x que en el original
            if (destino / rel).is_file():
                g("update-index", "--chmod=+x", rel)
        g("-c", "user.name=QuantLab", "-c", "user.email=quantlab@localhost", "-c", "core.hooksPath=/dev/null",
          "commit", "-q", "-m", f"estructura: laboratorio QuantLab desde plantilla limpia (harness {harness_version()})")
    except BaseException:
        shutil.rmtree(destino, ignore_errors=True)
        raise
    return {"destino": str(destino), "copiados": len(copiar), "excluidos": len(excluidos),
            "identificadores_vigilados": len(prohibidos), "version": harness_version(),
            "excluidos_ejemplo": sorted({e.split("/")[0] + ("/" + e.split("/")[1] if "/" in e else "")
                                         for e in excluidos})[:40]}


def mostrar(r: dict) -> None:
    print(f"[ok] Plantilla limpia creada en {r['destino']} (harness {r['version']})")
    print(f"     {r['copiados']} archivos de tecnología copiados · {r['excluidos']} archivos de contenido excluidos")
    print(f"     Verificación: sin secretos, sin carpetas de contenido y sin ninguno de los "
          f"{r['identificadores_vigilados']} identificadores de este laboratorio. Repositorio nuevo, sin historial.")
    print("\nSiguientes pasos:")
    print("  En ESTE PC: GitHub Desktop → File → Add local repository → esa carpeta → Publish repository (Private).")
    print("  En el PC NUEVO (sin nada instalado): descarga QuantLab-Setup.cmd de ese repositorio nuevo en la web de")
    print("  GitHub y ejecútalo; indica la dirección del repositorio nuevo. Creará una llave de cifrado NUEVA.")
    print("  Luego instala MetaTrader 5, carga tus credenciales en la app y elige una carpeta de respaldo nueva.")
