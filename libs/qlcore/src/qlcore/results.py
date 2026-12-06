"""Registro de resultados fuera de la wiki (ADR-0019) y bloque automático de las fichas de estrategia.

Cada corrida: experiments/<id>/runs/<run_id>/result.json (versionado, pequeño).
Artefactos pesados: experiments/<id>/artifacts/<run_id>/ (no versionado; viaja por respaldo).
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
import subprocess
from pathlib import Path

import pandas as pd

from . import experiments as ex
from . import metrics as mx
from .paths import EXPERIMENTS, ROOT, WIKI

ESQUEMA = 1
MARCA_INI = "<!-- resultados:auto -->"
MARCA_FIN = "<!-- /resultados:auto -->"


def _commit() -> str:
    try:
        r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
        sucio = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "libs", "mql", "experiments"],
                               capture_output=True, text=True).stdout.strip()
        return (r.stdout.strip() + ("+cambios" if sucio else "")) if r.returncode == 0 else ""
    except OSError:
        return ""


def corridas(exp_id: str | None = None) -> list[dict]:
    base = [EXPERIMENTS / exp_id] if exp_id else [p for p in EXPERIMENTS.iterdir() if p.is_dir()] if EXPERIMENTS.is_dir() else []
    out = []
    for d in base:
        for f in sorted((d / "runs").glob("*/result.json")) if (d / "runs").is_dir() else []:
            try:
                out.append(json.loads(f.read_text(encoding="utf-8")))
            except json.JSONDecodeError:
                continue
    return out


def _nuevo_id(exp_dir: Path, periodo: str) -> str:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    n = len(list((exp_dir / "runs").glob("*"))) + 1 if (exp_dir / "runs").is_dir() else 1
    return f"r{n:03d}-{periodo}-{stamp}"


def _limpio(obj):
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None if math.isnan(obj) else ("inf" if obj > 0 else "-inf")
    if isinstance(obj, dict):
        return {k: _limpio(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_limpio(v) for v in obj]
    return obj


def registrar(exp_id: str, periodo: str, desde, hasta, operaciones: pd.DataFrame, parametros: dict,
              simbolos: list[str], temporalidades: dict[str, str], granularidad: str, fuente: str,
              deposito: float, extra: dict | None = None, artefactos: dict[str, Path] | None = None) -> dict:
    """Registra una corrida. Para 'oos' y 'holdout' exige autorización disponible y consume un uso.

    `temporalidades`: símbolo -> temporalidad (para el alcance por temporalidad)."""
    if periodo not in ("is", "oos", "holdout"):
        raise ValueError("periodo debe ser is, oos u holdout")
    exp = ex.Experimento(exp_id)
    for s in simbolos:  # el rango debe estar en el periodo declarado y no tocar hold-outs sellados ajenos
        g = ex.guardia(s, desde, hasta, exp_id, evaluar=True)
        if g["periodo"] != periodo:
            raise ex.SelloError(f"Las fechas {desde}→{hasta} corresponden al periodo '{g['periodo']}', no a '{periodo}'.")
    exp.exigir(periodo)
    run_id = _nuevo_id(exp.dir, periodo)
    met = mx.desde_operaciones(operaciones, deposito, temporalidades)
    previas = corridas(exp_id)
    # DSR (ADR-0030): en el in-sample siempre, con todas sus pruebas (corridas + pasadas de optimización);
    # en el out-of-sample solo desde el segundo uso, con N = usos del OOS. El hold-out (uso único) no se desinfla.
    def _srs(per):
        return [c.get("metricas", {}).get("portafolio", {}).get("sharpe_diario") for c in previas
                if c.get("periodo") == per] + [met["portafolio"].get("sharpe_diario")]
    if periodo == "is":
        mx.desinflar(met, _srs("is"), ex.pruebas_extra(exp_id))
    elif periodo == "oos" and any(c.get("periodo") == "oos" for c in previas):
        mx.desinflar(met, _srs("oos"), 0)
    res = {
        "esquema": ESQUEMA, "run_id": run_id, "experimento": exp_id, "estrategia": exp.estrategia,
        "fecha": dt.datetime.now().isoformat(timespec="seconds"), "commit": _commit(),
        "periodo": periodo, "desde": str(desde), "hasta": str(hasta), "granularidad": granularidad,
        "simbolos": simbolos, "temporalidades": temporalidades, "parametros": parametros,
        "fuente": fuente, "numero_prueba": len(previas) + 1 + ex.pruebas_extra(exp_id), "deposito": deposito,
        "metricas": met, **(extra or {}),
    }
    run_dir = exp.dir / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    art_dir = exp.dir / "artifacts" / run_id
    art_dir.mkdir(parents=True, exist_ok=True)
    operaciones.to_parquet(art_dir / "operaciones.parquet", index=False)
    res["artefactos"] = {"operaciones": (art_dir / "operaciones.parquet").relative_to(ROOT).as_posix()}
    for nombre, ruta in (artefactos or {}).items():
        res["artefactos"][nombre] = Path(ruta).relative_to(ROOT).as_posix() if Path(ruta).is_relative_to(ROOT) else str(ruta)
    (run_dir / "result.json").write_text(json.dumps(_limpio(res), indent=2, ensure_ascii=False), encoding="utf-8")
    if periodo in ("oos", "holdout"):
        exp.registrar_uso(periodo, run_id)
    return res


def tabla(exp_id: str | None = None) -> pd.DataFrame:
    rows = []
    for c in corridas(exp_id):
        p = c.get("metricas", {}).get("portafolio", {})
        rows.append({"experimento": c["experimento"], "run_id": c["run_id"], "estrategia": c["estrategia"],
                     "periodo": c["periodo"], "desde": c["desde"], "hasta": c["hasta"],
                     "simbolos": ",".join(c["simbolos"]), "prueba": c.get("numero_prueba"),
                     "operaciones": p.get("operaciones"), "resultado_neto": p.get("resultado_neto"),
                     "profit_factor": p.get("profit_factor"), "sharpe_anual": p.get("sharpe_anual"),
                     "psr_0": p.get("psr_0"), "dsr": p.get("dsr"), "max_drawdown_pct": p.get("max_drawdown_pct"),
                     "fecha": c["fecha"], "commit": c.get("commit")})
    return pd.DataFrame(rows)


def indexar(destino: Path | None = None) -> Path:
    """Base DuckDB de consulta reconstruida desde los result.json (derivado, no versionado)."""
    import duckdb
    destino = destino or (ROOT / "data" / "resultados.duckdb")
    destino.parent.mkdir(parents=True, exist_ok=True)
    df = tabla()
    con = duckdb.connect(str(destino))
    con.execute("DROP TABLE IF EXISTS corridas")
    if not df.empty:
        con.register("df", df)
        con.execute("CREATE TABLE corridas AS SELECT * FROM df")
    con.close()
    return destino


# ------------------------------------------------------------------ bloque automático de la wiki
def _f(v, pct=False, dec=2) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    if isinstance(v, str):
        return v
    return f"{v * 100:.1f} %" if pct else f"{v:,.{dec}f}"


def bloque_estrategia(estrategia: str) -> str:
    runs = [c for c in corridas() if c.get("estrategia") == estrategia and c["periodo"] in ("oos", "holdout")]
    if not runs:
        return ("_Generado automáticamente desde el registro de resultados (solo out-of-sample y hold-out, "
                "métricas desinfladas). No editar a mano. Aún no hay evaluaciones fuera de muestra._")
    runs.sort(key=lambda c: c["fecha"])
    lines = ["_Generado automáticamente desde el registro de resultados (`lab exp wiki`). Solo out-of-sample y "
             "hold-out; DSR con el número real de pruebas. No editar a mano._", "",
             "| Corrida | Periodo | Fechas | Instrumentos | Operaciones | Resultado neto | Sharpe anual | DSR | Máx. drawdown |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for c in runs:
        p = c["metricas"]["portafolio"]
        lines.append(f"| `{c['run_id']}` ({c['experimento']}) | {c['periodo']} | {c['desde']} → {c['hasta']} | "
                     f"{', '.join(c['simbolos'])} | {p.get('operaciones', 0)} | {_f(p.get('resultado_neto'))} | "
                     f"{_f(p.get('sharpe_anual'))} | {_f(p.get('dsr'), pct=True)} | {_f(p.get('max_drawdown_pct'), pct=True)} |")
    ult = runs[-1]
    if len(ult["metricas"].get("por_instrumento", {})) > 1:
        lines += ["", f"Por instrumento en `{ult['run_id']}`:", "",
                  "| Instrumento | Operaciones | Resultado neto | Sharpe anual |", "| --- | --- | --- | --- |"]
        for s, m in ult["metricas"]["por_instrumento"].items():
            lines.append(f"| {s} | {m.get('operaciones', 0)} | {_f(m.get('resultado_neto'))} | {_f(m.get('sharpe_anual'))} |")
    return "\n".join(lines)


def actualizar_wiki() -> list[str]:
    """Regenera el bloque entre marcas en cada ficha de `wiki/estrategias/`. Devuelve las páginas cambiadas."""
    cambiadas = []
    for page in sorted((WIKI / "estrategias").glob("*.md")):
        text = page.read_text(encoding="utf-8")
        if MARCA_INI not in text or MARCA_FIN not in text:
            continue
        nuevo = re.sub(re.escape(MARCA_INI) + r".*?" + re.escape(MARCA_FIN),
                       lambda _: f"{MARCA_INI}\n{bloque_estrategia(page.stem)}\n{MARCA_FIN}", text, flags=re.S)
        if nuevo != text:
            page.write_text(nuevo, encoding="utf-8")
            cambiadas.append(page.stem)
    return cambiadas
