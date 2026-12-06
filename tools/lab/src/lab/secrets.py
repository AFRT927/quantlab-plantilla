"""Gestión de credenciales MT5 cifradas con sops + age. Nunca imprime valores."""
from __future__ import annotations

import getpass
import os
import shutil
import subprocess
from pathlib import Path

import yaml

from .common import ROOT, sh, tool


def _env() -> dict:
    e = dict(os.environ)
    e["SOPS_AGE_KEY_FILE"] = str(key_file())
    return e

SECRETS = ROOT / "secrets" / "mt5.yaml"
SOPS_CFG = ROOT / ".sops.yaml"


def key_file() -> Path:
    if env := os.environ.get("SOPS_AGE_KEY_FILE"):
        return Path(env)
    # Llave exclusiva de QuantLab: no se mezcla con otros usos de sops/age en el PC.
    base = Path(os.environ.get("APPDATA") or Path.home() / ".config")
    return base / "QuantLab" / "age" / "keys.txt"


def _public_key() -> str:
    out = subprocess.run([tool("age-keygen"), "-y", str(key_file())], capture_output=True, text=True)
    if out.returncode != 0 or not out.stdout.strip().startswith("age1"):
        raise SystemExit("El archivo de llave age no es válido.")
    return out.stdout.strip().splitlines()[0]


def _write_sops_cfg() -> None:
    regex = r"secrets[/\\].*\.yaml$"
    SOPS_CFG.write_text(
        "creation_rules:\n"
        f"  - path_regex: '{regex}'\n"
        f"    age: {_public_key()}\n",
        encoding="utf-8",
    )


def _can_decrypt() -> bool:
    r = subprocess.run([tool("sops"), "-d", "secrets/mt5.yaml"], cwd=ROOT, capture_output=True, text=True, env=_env())
    return r.returncode == 0


def ensure_key(interactive: bool) -> bool:
    """Converge al estado: llave presente, .sops.yaml coherente, secretos descifrables."""
    kf = key_file()
    if not kf.exists():
        if SECRETS.exists():
            # Ya hay secretos cifrados en el repo: hace falta la llave respaldada.
            if not interactive:
                print("  [FALTA] llave age para descifrar secrets/mt5.yaml")
                return False
            print("  Este repo tiene credenciales cifradas. Pega tu llave age respaldada")
            print("  (la línea que empieza con AGE-SECRET-KEY-) y pulsa Enter:")
            key = input("  > ").strip()
            if not key.startswith("AGE-SECRET-KEY-"):
                print("  [error] Eso no parece una llave age.")
                return False
            kf.parent.mkdir(parents=True, exist_ok=True)
            kf.write_text(key + chr(10), encoding="utf-8")
        else:
            init()
            return True
    if not SECRETS.exists():
        _write_sops_cfg()
        print("  [ok] llave age presente")
        return True
    if _can_decrypt():
        print("  [ok] llave age presente y credenciales descifrables")
        return True
    print("  [error] La llave no descifra secrets/mt5.yaml. ¿Es la llave correcta?")
    return False


def init() -> None:
    kf = key_file()
    if kf.exists():
        print(f"[ok] Llave age existente: {kf}")
    else:
        if not Path(tool("age-keygen")).is_file() and not shutil.which("age-keygen"):
            raise SystemExit("age no está instalado. Ejecuta QuantLab-Setup.cmd o: winget install FiloSottile.age")
        kf.parent.mkdir(parents=True, exist_ok=True)
        sh(["age-keygen", "-o", kf])
        print(f"[ok] Llave creada en {kf}")
        print("  >>> RESPALDA ESE ARCHIVO en tu gestor de contraseñas. Sin él no podrás descifrar en otro PC.")
    _write_sops_cfg()
    print("[ok] .sops.yaml actualizado")


def _decrypt() -> dict:
    if not SECRETS.exists():
        return {"accounts": {}}
    out = subprocess.run([tool("sops"), "-d", "secrets/mt5.yaml"], cwd=ROOT,
                         capture_output=True, text=True, check=True, env=_env()).stdout
    return yaml.safe_load(out) or {"accounts": {}}


ACCOUNTS_META = ROOT / "config" / "cuentas.yaml"  # alias -> tipo (demo|real). Sin secretos; versionado.
TIPOS = ("demo", "real")


def _encrypt_and_save(data: dict) -> None:
    tmp = ROOT / "secrets" / "_tmp_mt5.yaml"
    try:
        tmp.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
        enc = subprocess.run([tool("sops"), "-e", "secrets/_tmp_mt5.yaml"], cwd=ROOT,
                             capture_output=True, text=True, check=True, env=_env()).stdout
        SECRETS.write_text(enc, encoding="utf-8")
    finally:
        tmp.unlink(missing_ok=True)


def _meta() -> dict:
    from .common import read_yaml
    return read_yaml(ACCOUNTS_META, {}) or {}


def _save_meta(meta: dict) -> None:
    from .common import write_yaml
    write_yaml(ACCOUNTS_META, dict(sorted(meta.items())))


def _valid_alias(alias: str) -> None:
    import re
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", alias or ""):
        raise SystemExit("Alias inválido: usa letras, números, guiones o guion bajo, sin espacios (ej. icm-demo).")


def set_mt5(alias: str, tipo: str | None = None, from_stdin: bool = False) -> None:
    """Agrega o actualiza una cuenta. Interactivo (consola) o por stdin en JSON (app de administración).
    Los valores nunca se imprimen ni se pasan como argumentos de línea de comandos."""
    import json
    import sys
    _valid_alias(alias)
    if not SOPS_CFG.exists():
        raise SystemExit("Primero ejecuta: lab secrets init")
    if from_stdin:
        try:
            payload = json.loads(sys.stdin.read())
        except json.JSONDecodeError:
            raise SystemExit("Entrada inválida: se esperaba JSON con login, password y server.")
        login, password, server = (str(payload.get(k, "")).strip() for k in ("login", "password", "server"))
        password = str(payload.get("password", ""))
        tipo = tipo or payload.get("tipo")
    else:
        print(f"Credenciales para '{alias}' (no se mostrarán en pantalla):")
        login = input("  Login (número de cuenta): ").strip()
        password = getpass.getpass("  Contraseña: ")
        server = input("  Servidor (ej. Broker-Demo): ").strip()
        if not tipo:
            t = input("  ¿Es una cuenta demo o real? [demo/real]: ").strip().lower()
            tipo = t if t in TIPOS else None
    if not (login.isdigit() and password and server):
        raise SystemExit("Datos incompletos: el login debe ser numérico y la contraseña y el servidor no pueden estar vacíos.")
    if tipo not in TIPOS:
        raise SystemExit("Indica si la cuenta es 'demo' o 'real'.")
    data = _decrypt() if SECRETS.exists() else {"accounts": {}}
    existed = alias in (data.get("accounts") or {})
    data.setdefault("accounts", {})[alias] = {"login": login, "password": password, "server": server}
    _encrypt_and_save(data)
    meta = _meta()
    meta[alias] = {"tipo": tipo}
    _save_meta(meta)
    accion = "actualizada" if existed else "guardada"
    print(f"[ok] cuenta '{alias}' ({tipo}) {accion}, cifrada en secrets/mt5.yaml (segura para GitHub).")


def remove(alias: str) -> None:
    data = _decrypt()
    if alias not in (data.get("accounts") or {}):
        raise SystemExit(f"No existe la cuenta '{alias}'.")
    del data["accounts"][alias]
    _encrypt_and_save(data)
    meta = _meta()
    meta.pop(alias, None)
    _save_meta(meta)
    print(f"[ok] cuenta '{alias}' eliminada. Haz commit y Push para que se elimine también en tus otros PCs.")


def rotate() -> None:
    """Crea una llave nueva y vuelve a cifrar todo con ella. Si algo falla, todo vuelve a la llave anterior."""
    import datetime as dt
    kf = key_file()
    if not kf.exists():
        raise SystemExit("No hay llave actual.")
    data = _decrypt() if SECRETS.exists() else None  # falla aquí si la llave actual no sirve
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    old_key = kf.with_name(f"keys.anterior-{stamp}.txt")
    backups = {p: p.read_bytes() for p in (SOPS_CFG, SECRETS) if p.exists()}
    kf.replace(old_key)
    try:
        sh(["age-keygen", "-o", kf], capture=True)
        _write_sops_cfg()
        if data is not None:
            _encrypt_and_save(data)
            if not _can_decrypt():
                raise RuntimeError("la verificación con la llave nueva falló")
    except Exception as e:
        kf.unlink(missing_ok=True)
        old_key.replace(kf)
        for p, b in backups.items():
            p.write_bytes(b)
        raise SystemExit(f"No se pudo rotar la llave ({e}); se restauró la llave anterior.")
    print("[ok] llave nueva creada y credenciales cifradas de nuevo.")
    print(f"  Llave nueva: {kf}")
    print(f"  Llave anterior (guardada por seguridad): {old_key}")
    print("  >>> RESPALDA LA LLAVE NUEVA en tu gestor de contraseñas y copia el archivo a tus otros PCs.")
    print("  >>> Luego haz commit y Push: la llave anterior ya no sirve para las credenciales nuevas.")


def accounts() -> list[dict]:
    if not SECRETS.exists():
        return []
    # Las claves YAML no están cifradas con sops, así que se pueden listar sin descifrar.
    data = yaml.safe_load(SECRETS.read_text(encoding="utf-8")) or {}
    meta = _meta()
    return [{"alias": a, "tipo": (meta.get(a) or {}).get("tipo", "sin clasificar")}
            for a in (data.get("accounts") or {})]


def list_accounts() -> None:
    acc = accounts()
    if not acc:
        print("No hay cuentas guardadas.")
    for a in acc:
        print(f"  {a['alias']}  ({a['tipo']})")


def status() -> dict:
    return {"llave": str(key_file()), "llave_existe": key_file().exists(), "sops_cfg": SOPS_CFG.exists(),
            "cuentas": accounts()}


def set_tipo(alias: str, tipo: str) -> None:
    """Clasifica una cuenta existente como demo o real sin volver a pedir sus datos."""
    if tipo not in TIPOS:
        raise SystemExit("El tipo debe ser 'demo' o 'real'.")
    if alias not in {a["alias"] for a in accounts()}:
        raise SystemExit(f"No existe la cuenta '{alias}'.")
    meta = _meta()
    meta[alias] = {"tipo": tipo}
    _save_meta(meta)
    print(f"[ok] cuenta '{alias}' marcada como {tipo}.")
