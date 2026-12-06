"""`lab backup`: respaldo y restauración de lo que no viaja en git (ADR-0013).

Incluye fuentes y derivados caros; excluye lo que se regenera (entornos, .tools) y la llave age,
que el usuario respalda aparte por seguridad."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import socket
import subprocess
import zipfile
from pathlib import Path

from .common import IS_WIN, ROOT, harness_version, local_get, local_set, read_yaml, tool

PREFIX = "QuantLab-respaldo-"
MANIFEST = "manifiesto.json"
FORMATO = 1
# Patrones relativos a la raíz. Se excluyen los .gitkeep (los aporta git).
SOURCES = ["data", "vault/raw/libros", "vault/raw/_procesado", "experiments/*/artifacts", "rag/indice"]


CARPETA_SUGERIDA = "Respaldos-QuantLab"


def laboratorio() -> dict:
    """Identidad de este laboratorio (ADR-0034): el primer commit de su repositorio. Viaja sola con cualquier
    clon (no hay archivo que olvidar subir) y una plantilla, que empieza un repositorio nuevo, tiene otra.
    `origen` (config/laboratorio.yaml) marca los laboratorios creados desde una plantilla."""
    r = subprocess.run([tool("git"), "-C", str(ROOT), "rev-list", "--max-parents=0", "HEAD"],
                       capture_output=True, text=True)
    raices = sorted(r.stdout.split()) if r.returncode == 0 else []
    d = read_yaml(ROOT / "config" / "laboratorio.yaml", {}) or {}
    return {"id": raices[0] if raices else None, "origen": d.get("origen", "original")}


def compatible(m: dict) -> bool:
    """¿El respaldo es de este laboratorio? Los anteriores a 0.12.0 no tienen identidad: se aceptan solo
    en el laboratorio original, nunca en uno creado desde una plantilla."""
    yo = laboratorio()
    suyo = (m.get("laboratorio") or {}).get("id")
    if suyo and yo["id"]:
        return suyo == yo["id"]
    return yo["origen"] == "original"


def _respaldos(carpeta: Path) -> list[tuple[Path, dict | None]]:
    out = []
    for b in sorted(carpeta.glob(f"{PREFIX}*.zip")):
        try:
            out.append((b, _read_manifest(b)))
        except (zipfile.BadZipFile, KeyError, json.JSONDecodeError, OSError):
            out.append((b, None))
    return out


def config() -> dict:
    cfg = local_get("respaldo", {}) or {}
    cfg.setdefault("conservar", 5)
    return cfg


def set_dest(path: str, forzar: bool = False) -> Path:
    dest = Path(path).expanduser()
    try:
        dest.resolve().relative_to(ROOT.resolve())
        raise SystemExit("El destino no puede estar dentro del laboratorio.")
    except ValueError:
        pass
    dest.mkdir(parents=True, exist_ok=True)
    ajenos = [b.name for b, m in _respaldos(dest) if m is not None and not compatible(m)]
    propios = [b.name for b, m in _respaldos(dest) if m is not None and compatible(m)]
    if ajenos and not propios and not forzar:
        raise SystemExit(f"{dest} tiene respaldos de OTRO laboratorio ({len(ajenos)}). Elige una carpeta nueva: "
                         "mezclarlos haría que la rotación borre respaldos ajenos o que se restaure contenido ajeno.")
    probe = dest / ".quantlab-prueba"
    try:
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
    except OSError as e:
        raise SystemExit(f"No se puede escribir en {dest}: {e}")
    cfg = config()
    cfg["destino"] = str(dest)
    local_set("respaldo", cfg)
    return dest


def _dest() -> Path:
    d = config().get("destino")
    if not d:
        raise SystemExit("No hay carpeta de respaldo configurada. Elige una en la app de administración "
                         "(pestaña Respaldo) o con: lab backup set-dest <carpeta>")
    p = Path(d)
    if not p.is_dir():
        raise SystemExit(f"La carpeta de respaldo no está disponible: {p} (¿disco externo desconectado?)")
    return p


def _files() -> list[Path]:
    out = []
    for pattern in SOURCES:
        for base in ROOT.glob(pattern):
            if base.is_file():
                out.append(base)
            elif base.is_dir():
                out += [f for f in base.rglob("*") if f.is_file() and f.name != ".gitkeep"]
    return sorted(set(out))


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _commit() -> str:
    r = subprocess.run([tool("git"), "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def hay_cambios() -> bool:
    """¿Cambió algo (archivos nuevos, borrados o modificados) desde el último respaldo?"""
    d = config().get("destino")
    if not d or not Path(d).is_dir():
        return True
    previos = sorted(Path(d).glob(f"{PREFIX}*.zip"))
    if not previos:
        return True
    try:
        m = _read_manifest(previos[-1])
    except (zipfile.BadZipFile, KeyError, json.JSONDecodeError):
        return True
    creado = dt.datetime.fromisoformat(m["creado"]).timestamp()
    actuales = {f.relative_to(ROOT).as_posix(): f for f in _files()}
    if set(actuales) != set(m["archivos"]):
        return True
    return any(f.stat().st_mtime > creado or f.stat().st_size != m["archivos"][r]["bytes"] for r, f in actuales.items())


def create() -> dict:
    dest = _dest()
    files = _files()
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    target = dest / f"{PREFIX}{stamp}.zip"
    part = target.with_suffix(".zip.part")
    manifest = {"formato": FORMATO, "creado": dt.datetime.now().isoformat(timespec="seconds"),
                "equipo": socket.gethostname(), "commit": _commit(), "version_harness": harness_version(),
                "laboratorio": laboratorio(),
                "fuentes": SOURCES, "archivos": {}}
    with zipfile.ZipFile(part, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as z:
        for f in files:
            rel = f.relative_to(ROOT).as_posix()
            manifest["archivos"][rel] = {"sha256": _sha(f), "bytes": f.stat().st_size}
            z.write(f, rel)
        manifest["total_bytes"] = sum(v["bytes"] for v in manifest["archivos"].values())
        z.writestr(MANIFEST, json.dumps(manifest, indent=2, ensure_ascii=False))
    os.replace(part, target)
    removed = _rotate(dest)
    return {"archivo": str(target), "archivos": len(files), "bytes": manifest["total_bytes"],
            "eliminados_por_rotacion": removed}


def _rotate(dest: Path) -> list[str]:
    keep = int(config().get("conservar", 5))
    backups = [b for b, m in _respaldos(dest) if m is not None and compatible(m)]   # nunca borra respaldos ajenos
    old = backups[:-keep] if keep > 0 else []
    for b in old:
        b.unlink()
    return [b.name for b in old]


def _read_manifest(zpath: Path) -> dict:
    with zipfile.ZipFile(zpath) as z:
        return json.loads(z.read(MANIFEST).decode("utf-8"))


def listing() -> dict:
    cfg = config()
    out = {"destino": cfg.get("destino"), "conservar": cfg.get("conservar"), "respaldos": [],
           "incluye": SOURCES, "pendiente_por_respaldar": None}
    d = cfg.get("destino")
    if d and Path(d).is_dir():
        for b in sorted(Path(d).glob(f"{PREFIX}*.zip"), reverse=True):
            try:
                m = _read_manifest(b)
                out["respaldos"].append({"archivo": b.name, "creado": m["creado"], "equipo": m.get("equipo"),
                                         "de_este_laboratorio": compatible(m),
                                         "archivos": len(m["archivos"]), "bytes": m.get("total_bytes", 0),
                                         "version_harness": m.get("version_harness")})
            except (zipfile.BadZipFile, KeyError, json.JSONDecodeError):
                out["respaldos"].append({"archivo": b.name, "error": "respaldo dañado o incompleto"})
    files = _files()
    out["pendiente_por_respaldar"] = {"archivos": len(files), "bytes": sum(f.stat().st_size for f in files)}
    return out


def restore(name: str, overwrite: bool = False, forzar: bool = False) -> dict:
    zpath = Path(name)
    if not zpath.is_file():
        zpath = _dest() / name
    if not zpath.is_file():
        raise SystemExit(f"No existe el respaldo: {name}")
    m = _read_manifest(zpath)
    if not compatible(m) and not forzar:
        raise SystemExit(f"{zpath.name} es de otro laboratorio: no se restaura (evita mezclar contenido ajeno).")
    result = {"restaurados": [], "identicos": [], "conflictos": [], "errores": []}
    with zipfile.ZipFile(zpath) as z:
        for rel, info in m["archivos"].items():
            target = (ROOT / rel).resolve()
            try:
                target.relative_to(ROOT.resolve())
            except ValueError:
                result["errores"].append(f"{rel}: ruta fuera del laboratorio, se ignora")
                continue
            if target.exists():
                if _sha(target) == info["sha256"]:
                    result["identicos"].append(rel)
                    continue
                if not overwrite:
                    result["conflictos"].append(rel)
                    continue
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + ".restaurando")
            with z.open(rel) as src, open(tmp, "wb") as dst:
                while chunk := src.read(1 << 20):
                    dst.write(chunk)
            if _sha(tmp) != info["sha256"]:
                tmp.unlink()
                result["errores"].append(f"{rel}: la huella no coincide (respaldo dañado)")
                continue
            os.replace(tmp, target)
            result["restaurados"].append(rel)
    return result


def show_list(d: dict) -> None:
    from .info import fmt_bytes
    print(f"Destino: {d['destino'] or '(no configurado)'} · se conservan {d['conservar']} respaldos")
    p = d["pendiente_por_respaldar"]
    print(f"Contenido actual por respaldar: {p['archivos']} archivo(s), {fmt_bytes(p['bytes'])}")
    for b in d["respaldos"]:
        if "error" in b:
            print(f"  {b['archivo']}: {b['error']}")
        else:
            print(f"  {b['archivo']}  {b['archivos']} archivo(s), {fmt_bytes(b['bytes'])}, {b['creado']}")


def show_restore(r: dict) -> None:
    print(f"Restaurados: {len(r['restaurados'])} · idénticos (sin cambios): {len(r['identicos'])}")
    if r["conflictos"]:
        print(f"Conflictos (no se tocaron, existen con otro contenido): {len(r['conflictos'])}")
        for c in r["conflictos"][:20]:
            print(f"  - {c}")
        print("  Para reemplazarlos: lab backup restore <archivo> --sobrescribir")
    for e in r["errores"]:
        print(f"  [error] {e}")


# ----------------------------------------------------------------------------- migración total (ADR-0034)
def candidatas() -> list[Path]:
    """Carpetas donde suele quedar la carpeta de respaldo sincronizada (Google Drive, OneDrive, el perfil)."""
    home = Path.home()
    raices = [home]
    for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        if os.environ.get(var):
            raices.append(Path(os.environ[var]))
    raices += [p for p in home.glob("OneDrive*")] + [p for p in home.glob("Google Drive*")]
    if IS_WIN:
        import string
        raices += [Path(f"{l}:\\") for l in string.ascii_uppercase[3:] if Path(f"{l}:\\").exists()]
    out, vistos = [], set()
    for r in raices:
        for base in (r, r / "Mi unidad", r / "My Drive"):
            for c in [base / CARPETA_SUGERIDA] + (list(base.glob("Respaldos-QuantLab*")) if base.is_dir() else []):
                try:
                    clave = str(c.resolve()).lower()
                except OSError:
                    continue
                if clave not in vistos and c.is_dir():
                    vistos.add(clave)
                    out.append(c)
    return out


def autodetectar() -> dict | None:
    """La carpeta con el respaldo más reciente de ESTE laboratorio, si existe."""
    mejor = None
    for c in candidatas():
        for b, m in _respaldos(c):
            if m is not None and compatible(m) and (mejor is None or m["creado"] > mejor["creado"]):
                mejor = {"carpeta": c, "archivo": b, "creado": m["creado"], "archivos": len(m["archivos"])}
    return mejor


def converger(log=print) -> None:
    """Para el instalador: si no hay carpeta de respaldo, busca la de este laboratorio y restaura lo que falte.

    Restaurar nunca reemplaza archivos existentes y verifica cada huella: repetirlo no cambia nada."""
    if config().get("destino"):
        d = config()["destino"]
        log(f"  [ok] carpeta de respaldo: {d}" if Path(d).is_dir() else f"  [aviso] carpeta de respaldo no disponible: {d}")
        return
    hallado = autodetectar()
    if not hallado:
        log("  [aviso] sin carpeta de respaldo: elígela en la app de administración (pestaña Respaldo)")
        return
    set_dest(str(hallado["carpeta"]))
    log(f"  [ok] encontré los respaldos de este laboratorio en {hallado['carpeta']}")
    log(f"  restaurando {hallado['archivo'].name} ({hallado['archivos']} archivos; solo lo que falta)...")
    r = restore(str(hallado["archivo"]))
    log(f"  [ok] restaurados {len(r['restaurados'])}, ya presentes {len(r['identicos'])}, "
        f"conflictos sin tocar {len(r['conflictos'])}, errores {len(r['errores'])}")

