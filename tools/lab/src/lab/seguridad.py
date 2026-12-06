"""Protecciones de git (ADR-0030): revisor de secretos antes de cada commit y limpieza de notebooks.

- `lab seguridad revisar` (lo llama el gancho `.githooks/pre-commit`): bloquea el commit si un archivo
  preparado contiene una llave age, una contraseña, un login de MT5, llaves privadas, tokens conocidos o
  un archivo de `secrets/` sin cifrar. Una línea se puede excluir a propósito con el comentario
  `ql-permitir` (para documentación o pruebas que muestran el formato).
- `lab seguridad nb-limpiar` (filtro `clean` de git para `*.ipynb`): quita salidas y contadores de
  ejecución de los notebooks **en lo que se sube**; la copia de trabajo conserva sus salidas.
- `lab seguridad instalar`: configura ambas cosas en este clon (lo hace el instalador en cada PC).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys

from .common import ROOT

REGLAS = [
    ("llave privada de age", re.compile(r"AGE-SECRET-KEY-1[0-9A-Z]{20,}")),
    ("llave privada", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY")),
    ("contraseña", re.compile(r"(?i)\b(?:password|passwd|pwd|contrase(?:ñ|n)a)\b\s*[:=]\s*[\"']?(?!\s*$)(?!ENC\[)"
                              r"(?![\"']?\s*(?:<|\{|\$|\*{3}|x{3}))[^\s\"',;]{4,}")),
    ("login de MT5", re.compile(r"(?i)\blogin\b\s*[:=]\s*[\"']?\d{5,12}\b")),
    ("token de GitHub", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("llave de API de Anthropic", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("llave de AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
]
ARCHIVOS_PROHIBIDOS = [re.compile(p) for p in (r"(^|/)\.env(\..*)?$", r"(^|/)keys\.txt$", r"\.age-key$")]
EXCEPTUADOS = {"tools/lab/src/lab/seguridad.py"}     # este archivo contiene los patrones
# En código, una contraseña solo cuenta si está escrita como texto literal (no `password = variable`).
CODIGO = (".py", ".mq5", ".mqh", ".js", ".ts", ".ps1", ".cmd", ".sh")
CONTRASENA_EN_CODIGO = re.compile(r"(?i)\b(?:password|passwd|pwd|contrase(?:ñ|n)a)\w*\b[\"']?\s*[:=]\s*"
                                  r"[\"'](?!\s*[\"'])(?!\{|\$|<|\*{3})[^\"'\s]{4,}[\"']")


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)


def _preparados() -> list[str]:
    r = _git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    return [x for x in r.stdout.decode("utf-8", "replace").split("\0") if x]


def revisar_texto(ruta: str, texto: str) -> list[str]:
    hallazgos = []
    if ruta in EXCEPTUADOS:
        return hallazgos
    if any(p.search(ruta) for p in ARCHIVOS_PROHIBIDOS):
        hallazgos.append(f"{ruta}: este tipo de archivo nunca se sube (credenciales locales)")
    if ruta.startswith("secrets/") and ruta.endswith((".yaml", ".yml", ".json", ".env")) and \
            ("sops:" not in texto and '"sops"' not in texto):
        hallazgos.append(f"{ruta}: está en secrets/ pero no está cifrado con sops")
    for n, linea in enumerate(texto.splitlines(), 1):
        if "ql-permitir" in linea or "ENC[" in linea:
            continue
        for nombre, rx in REGLAS:
            if nombre == "contraseña" and ruta.endswith(CODIGO):
                rx = CONTRASENA_EN_CODIGO
            if rx.search(linea):
                hallazgos.append(f"{ruta}:{n}: posible {nombre}")
    return hallazgos


def revisar(rutas: list[str] | None = None) -> list[str]:
    """Revisa lo preparado para el commit (o las rutas dadas, en disco)."""
    hallazgos = []
    for ruta in (rutas if rutas is not None else _preparados()):
        if rutas is None:
            r = _git("show", f":{ruta}")
            datos = r.stdout if r.returncode == 0 else b""
        else:
            p = ROOT / ruta
            datos = p.read_bytes() if p.is_file() else b""
        if b"\0" in datos[:8000]:          # binario
            if any(p.search(ruta) for p in ARCHIVOS_PROHIBIDOS):
                hallazgos.append(f"{ruta}: este tipo de archivo nunca se sube")
            continue
        hallazgos += revisar_texto(ruta, datos.decode("utf-8", "replace"))
    return hallazgos


def limpiar_notebook(texto: str) -> str:
    """Quita salidas, contadores y metadatos volátiles. Si no es JSON válido, lo deja igual."""
    try:
        nb = json.loads(texto)
    except json.JSONDecodeError:
        return texto
    for celda in nb.get("cells", []):
        if celda.get("cell_type") == "code":
            celda["outputs"] = []
            celda["execution_count"] = None
        md = celda.get("metadata", {})
        for k in ("execution", "collapsed", "scrolled"):
            md.pop(k, None)
    meta = nb.get("metadata", {})
    meta.pop("widgets", None)
    return json.dumps(nb, ensure_ascii=False, indent=1) + "\n"


def instalar() -> list[str]:
    """Activa el gancho de secretos y el filtro de notebooks en este clon (idempotente)."""
    hechos = []
    if not (ROOT / ".git").exists():
        return ["no es un clon de git: nada que configurar"]
    for clave, valor in (("core.hooksPath", ".githooks"),
                         ("filter.nblimpio.clean", "./lab seguridad nb-limpiar"),
                         ("filter.nblimpio.smudge", "cat"),
                         ("filter.nblimpio.required", "false")):
        actual = _git("config", "--local", "--get", clave).stdout.decode().strip()
        if actual != valor:
            _git("config", "--local", clave, valor)
            hechos.append(f"{clave} = {valor}")
    return hechos or ["ya estaba configurado"]


def estado() -> dict:
    return {k: _git("config", "--local", "--get", k).stdout.decode().strip() or None
            for k in ("core.hooksPath", "filter.nblimpio.clean")}


def main_revisar() -> int:
    hallazgos = revisar()
    if not hallazgos:
        return 0
    print("\n[QuantLab] Commit BLOQUEADO: posibles secretos en los archivos a subir.\n", file=sys.stderr)
    for h in hallazgos:
        print("  - " + h, file=sys.stderr)
    print("\nQuita esos datos (las credenciales se guardan cifradas con la app de administración) y vuelve a\n"
          "intentarlo. Si es un falso positivo (p. ej. documentación), añade el comentario ql-permitir a esa línea.\n",
          file=sys.stderr)
    return 1


def main_limpiar() -> int:
    datos = sys.stdin.buffer.read().decode("utf-8", "replace")
    sys.stdout.buffer.write(limpiar_notebook(datos).encode("utf-8"))
    return 0
