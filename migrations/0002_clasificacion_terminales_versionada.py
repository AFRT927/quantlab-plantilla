"""Copia la clasificación demo/real de los terminales de este PC al archivo versionado (ADR-0027).

Antes, la clasificación vivía solo en config/terminals.yaml (propio de cada PC) y había que repetirla en
cada PC. Ahora viaja en config/terminales-tipo.yaml. Esta migración lleva allí lo ya clasificado aquí,
sin sobrescribir lo que el archivo versionado ya tenga."""
import yaml

ALCANCE = "local"
DESCRIPCION = "Clasificación demo/real de terminales en un archivo versionado"


def aplicar(ctx):
    origen = ctx.root / "config" / "terminals.yaml"
    destino = ctx.root / "config" / "terminales-tipo.yaml"
    locales = yaml.safe_load(origen.read_text(encoding="utf-8")) if origen.is_file() else {}
    actual = (yaml.safe_load(destino.read_text(encoding="utf-8")) if destino.is_file() else {}) or {}
    nuevos = {a: t["tipo"] for a, t in (locales or {}).items()
              if isinstance(t, dict) and t.get("tipo") in ("demo", "real") and a not in actual}
    if not nuevos:
        ctx.log("no hay clasificaciones nuevas que copiar")
        return
    destino.write_text(yaml.safe_dump({**actual, **nuevos}, sort_keys=False, allow_unicode=True),
                       encoding="utf-8", newline="\n")
    ctx.log(f"clasificación copiada: {', '.join(f'{a}={t}' for a, t in nuevos.items())}")
