"""Diagnósticos de un experimento en el in-sample (ADR-0030): no son pruebas ni consumen periodos.

- **Prueba de truncamiento** (sesgo de anticipación, REQ-30): se corre el probador en el in-sample completo y
  otra vez cortado en uno o más puntos. Sin información del futuro, toda operación anterior al corte debe ser
  idéntica en ambas corridas (fecha, símbolo, tipo, volumen y precio). Cualquier diferencia significa que
  la estrategia usa datos posteriores al momento de decidir.
- **Sensibilidad al spread**, dos métodos con el mismo modelo de costo (el bid no cambia; el ask pasa a
  bid + spread × factor):
  * `rapido` (por defecto, ADR-0031): toma las operaciones de un backtest del in-sample (reutiliza la corrida
    registrada con la misma EA y parámetros; si no hay, corre una) y recalcula cada operación que se ejecuta
    al ask (compras) con el spread histórico de su minuto multiplicado. Segundos, sin copiar historiales.
    Primer orden: no ve operaciones que un spread distinto habría abierto o cerrado de otra forma.
  * `exacto`: un script MQL5 crea un símbolo personalizado con el spread multiplicado y el probador repite el
    backtest sobre él. Captura esos cambios de operaciones, pero cuesta un backtest y una copia por escenario.

Los resultados se guardan en `experiments/<id>/diagnosticos/` (versionados) y los usa la puerta de salida.
No cuentan para el DSR: no eligen entre variantes, miden la robustez de la variante.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import time
from pathlib import Path

import pandas as pd

from . import experiments as ex
from . import metrics as mx
from . import tester as ts
from .mt5conn import MT5Error

SCRIPT_SPREAD = "scripts/QL_SpreadSimbolo.mq5"
FACTORES = (0.5, 1.0, 1.5, 2.0, 3.0)


def _carpeta(exp: ex.Experimento) -> Path:
    d = exp.dir / "diagnosticos"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _guardar(exp: ex.Experimento, tipo: str, data: dict) -> Path:
    from .results import _commit, _limpio
    data = {"tipo": tipo, "experimento": exp.id, "fecha": dt.datetime.now().isoformat(timespec="seconds"),
            "commit": _commit(), **data}
    f = _carpeta(exp) / f"{tipo}-{dt.datetime.now():%Y%m%d-%H%M%S-%f}.json"
    f.write_text(json.dumps(_limpio(data), indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    data["archivo"] = str(f)
    return f


def listar(exp_id: str, tipo: str | None = None) -> list[dict]:
    d = ex.EXPERIMENTS / exp_id / "diagnosticos"
    out = []
    for f in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if tipo is None or r.get("tipo") == tipo:
            r["archivo"] = f.name
            out.append(r)
    return out


def _solo_in_sample(experimento, desde, hasta, simbolo, terminal_alias, cerrar):
    prep = ts.preparar(experimento, desde, hasta, simbolo, terminal_alias, cerrar)
    if prep[5] != "is":
        raise ex.SelloError("Los diagnósticos (truncamiento, spread) solo se corren dentro del in-sample: "
                            "no deben gastar ni mirar el out-of-sample o el hold-out (ADR-0030).")
    return prep


# ----------------------------------------------------------------------------- truncamiento
FIN_DE_PRUEBA = "end of test"   # comentario de MT5 en el cierre forzado de posiciones al acabar el probador


def _clave_operaciones(ops: pd.DataFrame, antes_de: dt.datetime) -> list[tuple]:
    """Operaciones anteriores al corte. Se excluyen los cierres forzados por el fin del probador: no los decide
    la estrategia, y en la corrida cortada caen antes del corte aunque la posición siga abierta en la completa
    (ADR-0032)."""
    forzado = (ops["comentario"].astype(str).str.strip().str.lower() == FIN_DE_PRUEBA
               if "comentario" in ops else pd.Series(False, index=ops.index))
    o = ops[(ops["simbolo"].astype(str) != "") & (pd.to_datetime(ops["tiempo"]) < antes_de) & ~forzado]
    return sorted((pd.Timestamp(r.tiempo).isoformat(), str(r.simbolo), str(r.tipo), str(r.entrada),
                   round(float(r.volumen), 4), round(float(r.precio), 6)) for r in o.itertuples())


def truncamiento(experimento: str, ea: str, desde, hasta, temporalidad: str = "H1", parametros: dict | None = None,
                 cortes: int = 2, simbolo: str | None = None, terminal_alias: str | None = None,
                 cerrar_si_abierto: bool = False) -> dict:
    exp, d0, d1, universo, simbolo, _, alias, t = _solo_in_sample(experimento, desde, hasta, simbolo,
                                                                  terminal_alias, cerrar_si_abierto)
    if (d1 - d0).days < (cortes + 1) * 7:
        raise ValueError("El rango es demasiado corto para cortarlo: usa al menos una semana por tramo.")
    completo = ts.ejecutar(experimento, ea, d0, d1, temporalidad, simbolo, parametros or {}, alias, t,
                           etiqueta="trunc-completo")
    resultados, aprobado = [], True
    for i in range(1, cortes + 1):
        corte = d0 + dt.timedelta(days=(d1 - d0).days * i // (cortes + 1))
        corto = ts.ejecutar(experimento, ea, d0, corte, temporalidad, simbolo, parametros or {}, alias, t,
                            compilar_antes=False, etiqueta=f"trunc-{i}")
        limite = dt.datetime.combine(corte, dt.time())          # el día del corte queda fuera en ambas
        a = _clave_operaciones(completo["operaciones"], limite)
        b = _clave_operaciones(corto["operaciones"], limite)
        dif_a, dif_b = [x for x in a if x not in b], [x for x in b if x not in a]
        ok = not dif_a and not dif_b
        aprobado &= ok
        resultados.append({"corte": str(corte), "operaciones_comparadas": len(a), "iguales": ok,
                           "solo_en_completa": dif_a[:5], "solo_en_cortada": dif_b[:5]})
    data = {"aprobado": aprobado and any(r["operaciones_comparadas"] for r in resultados),
            "ea": ea, "parametros": parametros or {}, "temporalidad": temporalidad, "simbolo": simbolo,
            "desde": str(d0), "hasta": str(d1), "cortes": resultados}
    if aprobado and not data["aprobado"]:
        data["motivo"] = "no hubo operaciones antes de los cortes: la prueba no es concluyente"
    data["archivo"] = _guardar(exp, "truncamiento", data).name
    return data


# ----------------------------------------------------------------------------- spread
def _nombre_simbolo(simbolo: str, factor: float) -> str:
    return f"{simbolo}.qlsp{int(round(factor * 100))}"


def _crear_simbolo(alias: str, t: dict, origen: str, destino: str, factor: float, d0: dt.date, d1: dt.date,
                   ticks: bool, timeout_s: int) -> dict:
    """Lanza el terminal con el script QL_SpreadSimbolo (sin ventanas de diálogo; se cierra solo)."""
    tag = f"{destino}-{dt.datetime.now():%Y%m%d%H%M%S%f}".replace(".", "_")
    datos = ts._datos(t)
    preset = f"QuantLab_{tag}.set"
    ts._utf16(datos / "MQL5" / "Presets" / preset, "\r\n".join([
        f"QL_Origen={origen}", f"QL_Destino={destino}", f"QL_Factor={factor}", f"QL_Desde={d0:%Y.%m.%d}",
        f"QL_Hasta={d1:%Y.%m.%d}", "QL_CalentamientoDias=400", f"QL_Ticks={'true' if ticks else 'false'}",
        f"QL_Tag={tag}"]) + "\r\n")
    ini = datos / "QuantLab" / "ini" / f"{tag}.ini"
    ts._utf16(ini, "\r\n".join(["[StartUp]", "Script=QuantLab\\QL_SpreadSimbolo", f"ScriptParameters={preset}",
                                f"Symbol={origen}", "Period=M1"]) + "\r\n")
    salida = ts._comun() / "QuantLab" / f"spread-{tag}.json"
    try:
        ts.lanzar(t, ini, timeout_s)
    except subprocess.TimeoutExpired:
        ts.cerrar_terminal(t)
        raise MT5Error(f"Crear {destino} superó {timeout_s} s.")
    fin = time.time() + 30
    while not salida.exists() and time.time() < fin:
        time.sleep(1)
    if not salida.exists():
        raise MT5Error(f"El script no dejó resultado para {destino}. Revisa el diario del terminal '{alias}'.")
    r = json.loads(salida.read_text(encoding="cp1252", errors="replace"))
    if not r.get("ok"):
        raise MT5Error(f"No se pudo crear {destino}: {r.get('error') or 'sin detalle'}")
    return r


def _con_comision(ops: pd.DataFrame, tasa_por_lote: dict[str, float], simbolo_real: str) -> pd.DataFrame:
    """Los símbolos personalizados no tienen la comisión del bróker: se imputa la medida en la corrida real."""
    o = ops.copy()
    o["comision"] = o["comision"].astype(float)
    if (o.loc[o["simbolo"].astype(str) != "", "comision"] == 0).all():
        tasa = tasa_por_lote.get(simbolo_real, 0.0)
        mask = o["simbolo"].astype(str) == simbolo_real
        o.loc[mask, "comision"] = o.loc[mask, "volumen"] * tasa
    return o


def _resumen(ops: pd.DataFrame, deposito: float) -> dict:
    p = mx.desde_operaciones(ops, deposito)["portafolio"]
    return {k: p.get(k) for k in ("operaciones", "resultado_neto", "profit_factor", "sharpe_anual",
                                  "max_drawdown_pct", "tasa_acierto")}


def _quiebre(escenarios: list[dict]) -> float | None:
    """Factor de spread en el que el resultado neto cruza a pérdidas (interpolación lineal)."""
    pts = sorted((e["factor"], e["resultado_neto"]) for e in escenarios if e.get("resultado_neto") is not None)
    for (f0, r0), (f1, r1) in zip(pts, pts[1:]):
        if r0 > 0 >= r1:
            return round(f0 + (f1 - f0) * r0 / (r0 - r1), 3)
    if pts and pts[0][1] <= 0:
        return pts[0][0]       # ya pierde con el menor spread probado
    return None


def _factores(factores) -> list[float]:
    fs = sorted({round(float(f), 3) for f in factores} | {1.0})
    if any(f < 0 for f in factores):
        raise ValueError("Los factores de spread no pueden ser negativos.")
    return fs


def spread(experimento: str, ea: str, desde, hasta, temporalidad: str = "H1", parametros: dict | None = None,
           factores: tuple[float, ...] | list[float] = FACTORES, simbolo: str | None = None,
           terminal_alias: str | None = None, cerrar_si_abierto: bool = False, timeout_s: int = 7200,
           metodo: str = "rapido") -> dict:
    """Sensibilidad al spread. `metodo`: 'rapido' (por defecto) o 'exacto' (símbolos personalizados)."""
    if metodo == "rapido":
        return spread_rapido(experimento, ea, desde, hasta, temporalidad, parametros, factores, simbolo,
                             terminal_alias, cerrar_si_abierto, timeout_s)
    if metodo != "exacto":
        raise ValueError("El método debe ser 'rapido' o 'exacto'.")
    exp, d0, d1, universo, simbolo, _, alias, t = _solo_in_sample(experimento, desde, hasta, simbolo,
                                                                  terminal_alias, cerrar_si_abierto)
    factores = _factores(factores)
    gran = exp.params.get("granularidad", "M1")
    c = ts.compilar(SCRIPT_SPREAD, alias)
    if not c["ok"]:
        raise MT5Error(f"No compiló {SCRIPT_SPREAD}: {c['detalle']}")
    real = ts.ejecutar(experimento, ea, d0, d1, temporalidad, simbolo, parametros or {}, alias, t,
                       etiqueta="spread-real", timeout_s=timeout_s)
    o = real["operaciones"]
    o = o[o["simbolo"].astype(str) != ""]
    tasa = {s: (g["comision"].sum() / g["volumen"].sum()) if g["volumen"].sum() else 0.0 for s, g in o.groupby("simbolo")}
    base = _resumen(real["operaciones"], real["deposito"])
    escenarios = []
    for f in factores:
        destino = _nombre_simbolo(simbolo, f)
        info = _crear_simbolo(alias, t, simbolo, destino, f, d0, d1, gran == "tick", timeout_s)
        r = ts.ejecutar(experimento, ea, d0, d1, temporalidad, simbolo, parametros or {}, alias, t,
                        compilar_antes=False, etiqueta=f"spread-{int(f * 100)}", simbolo_tester=destino,
                        timeout_s=timeout_s)
        escenarios.append({"factor": f, "simbolo_personalizado": destino, "ticks_copiados": info.get("ticks"),
                           "barras_copiadas": info.get("barras"),
                           **_resumen(_con_comision(r["operaciones"], tasa, simbolo), r["deposito"])})
    uno = next(e for e in escenarios if e["factor"] == 1.0)
    dif = None
    if base.get("resultado_neto") not in (None, 0):
        dif = round(abs((uno["resultado_neto"] or 0) - base["resultado_neto"]) / abs(base["resultado_neto"]), 4)
    data = {"metodo": "exacto", "ea": ea, "parametros": parametros or {}, "temporalidad": temporalidad, "simbolo": simbolo,
            "granularidad": gran, "desde": str(d0), "hasta": str(d1), "real": base, "escenarios": escenarios,
            "factor_quiebre": _quiebre(escenarios),
            "replica": {"diferencia_relativa": dif, "fiel": dif is None or dif <= 0.05,
                        "nota": "factor 1.0 sobre el símbolo personalizado frente al símbolo real"},
            "comision_por_lote_imputada": tasa,
            "limitaciones": ["Solo se modifica el spread del símbolo del gráfico del probador."] if len(universo) > 1 else []}
    data["archivo"] = _guardar(exp, "spread", data).name
    return data


# ----------------------------------------------------------------------------- spread rápido (ADR-0031)
def _operaciones_registradas(exp: ex.Experimento, ea: str, parametros: dict, d0: dt.date, d1: dt.date):
    """Operaciones de una corrida del in-sample ya registrada con la misma EA, parámetros y fechas."""
    from .paths import ROOT
    from .results import corridas
    for r in reversed(corridas(exp.id)):
        if (r.get("periodo") == "is" and (r.get("tester") or {}).get("ea") == ea and r.get("parametros") == parametros
                and r.get("desde") == str(d0) and r.get("hasta") == str(d1)):
            ruta = ROOT / (r.get("artefactos") or {}).get("operaciones", "")
            if ruta.is_file():
                return pd.read_parquet(ruta), r["run_id"], float(r.get("deposito") or 10000)
    return None, None, None


def _valor_punto(simbolos: list[str], terminal_alias: str | None) -> dict[str, dict]:
    """Valor de un punto por lote, en la moneda de la cuenta, según el terminal (no abre el probador)."""
    from .mt5conn import conectar
    out = {}
    with conectar(terminal_alias) as (mt5, _):
        for s in simbolos:
            mt5.symbol_select(s, True)
            i = mt5.symbol_info(s)
            if i is None or not getattr(i, "trade_tick_size", 0):
                raise MT5Error(f"El terminal no da el valor del tick de {s}.")
            out[s] = {"point": float(i.point), "valor_punto_lote": float(i.trade_tick_value) * float(i.point) / float(i.trade_tick_size)}
    return out


def _spreads_por_operacion(ops: pd.DataFrame, experimento: str, d0: dt.date, d1: dt.date,
                           terminal_alias: str | None) -> pd.Series:
    """Spread (en puntos) de la vela M1 de cada operación, con los datos descargados del in-sample."""
    from . import data
    sp = pd.Series(float("nan"), index=ops.index)
    for s in sorted(set(ops["simbolo"].astype(str)) - {""}):
        try:
            barras = data.cargar(s, "M1", d0, d1, experimento)
        except FileNotFoundError:
            data.descargar(s, "M1", d0, d1, terminal_alias)
            barras = data.cargar(s, "M1", d0, d1, experimento)
        b = barras[["tiempo", "spread"]].sort_values("tiempo")
        b["tiempo"] = pd.to_datetime(b["tiempo"]).dt.tz_localize(None)
        mask = ops["simbolo"].astype(str) == s
        o = ops.loc[mask, ["tiempo"]].copy()
        o["tiempo"] = pd.to_datetime(o["tiempo"]).dt.tz_localize(None)
        o = o.reset_index().sort_values("tiempo")
        m = pd.merge_asof(o, b, on="tiempo", direction="backward")
        sp.loc[m["index"].values] = m["spread"].fillna(b["spread"].median()).values
    return sp


def spread_rapido(experimento: str, ea: str, desde, hasta, temporalidad: str = "H1", parametros: dict | None = None,
                  factores=FACTORES, simbolo: str | None = None, terminal_alias: str | None = None,
                  cerrar_si_abierto: bool = False, timeout_s: int = 7200) -> dict:
    exp = ex.Experimento(experimento)
    d0, d1 = ex._date(desde), ex._date(hasta)
    for s in exp.instrumentos:
        if ex.guardia(s, d0, d1, experimento, evaluar=True)["periodo"] != "is":
            raise ex.SelloError("Los diagnósticos (truncamiento, spread) solo se corren dentro del in-sample: "
                                "no deben gastar ni mirar el out-of-sample o el hold-out (ADR-0030).")
    factores = _factores(factores)
    parametros = parametros or {}
    ops, run_id, deposito = _operaciones_registradas(exp, ea, parametros, d0, d1)
    origen = f"corrida registrada {run_id}"
    if ops is None:
        _, d0, d1, universo, simbolo, _, alias, t = _solo_in_sample(experimento, d0, d1, simbolo, terminal_alias,
                                                                    cerrar_si_abierto)
        r = ts.ejecutar(experimento, ea, d0, d1, temporalidad, simbolo, parametros, alias, t,
                        etiqueta="spread-base", timeout_s=timeout_s)
        ops, deposito, origen = r["operaciones"], r["deposito"], "un backtest de diagnóstico (no registrado)"
    ops = ops.copy()
    ops["comision"] = ops["comision"].astype(float)
    simbolos = sorted(set(ops["simbolo"].astype(str)) - {""})
    valores = _valor_punto(simbolos, terminal_alias) if simbolos else {}
    sp = _spreads_por_operacion(ops, experimento, d0, d1, terminal_alias) if simbolos else pd.Series(dtype=float)
    al_ask = ops["simbolo"].astype(str).isin(simbolos) & ops["tipo"].astype(str).str.lower().isin(["compra", "buy"])
    costo_base = pd.Series(0.0, index=ops.index)       # costo del spread histórico de cada operación al ask
    for s in simbolos:
        m = al_ask & (ops["simbolo"].astype(str) == s)
        costo_base[m] = sp[m] * valores[s]["valor_punto_lote"] * ops.loc[m, "volumen"].astype(float)
    escenarios = []
    for f in factores:
        o = ops.copy()
        o["comision"] = o["comision"] - (f - 1.0) * costo_base
        escenarios.append({"factor": f, **_resumen(o, deposito)})
    data = {"metodo": "rapido", "ea": ea, "parametros": parametros, "temporalidad": temporalidad,
            "desde": str(d0), "hasta": str(d1), "operaciones_desde": origen, "escenarios": escenarios,
            "factor_quiebre": _quiebre(escenarios),
            "spread_medio_puntos": {s: round(float(sp[ops["simbolo"].astype(str) == s].mean()), 2) for s in simbolos},
            "costo_spread_historico": round(float(costo_base.sum()), 2),
            "valor_punto_lote": {s: v["valor_punto_lote"] for s, v in valores.items()},
            "limitaciones": ["Aproximación de primer orden: no ve operaciones que un spread distinto habría abierto, "
                             "cerrado o activado (stops y límites) de otra forma. Para eso: método 'exacto'.",
                             "El valor del punto se toma del terminal hoy; en cruces cuya moneda de cotización no es "
                             "la de la cuenta varía algo en el tiempo."]}
    data["archivo"] = _guardar(exp, "spread", data).name
    return data

