"""Métricas de desempeño a partir de operaciones, y Sharpe probabilístico y desinflado.

Referencias: Bailey & López de Prado (2012) "The Sharpe Ratio Efficient Frontier" (PSR) y
(2014) "The Deflated Sharpe Ratio" (DSR). Ver la página de la wiki [[deflated-sharpe-ratio]].
Todas las razones de Sharpe aquí son **diarias y no anualizadas** salvo que el nombre diga `_anual`.
"""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
import pandas as pd

_N = NormalDist()
EULER = 0.5772156649015329
DIAS_ANIO = 252


def psr(sr: float, sr_ref: float, n: int, asimetria: float, curtosis: float) -> float:
    """Probabilistic Sharpe Ratio: P[SR verdadero > sr_ref]. `curtosis` es la curtosis completa (normal = 3)."""
    if n < 2:
        return float("nan")
    den = 1 - asimetria * sr + (curtosis - 1) / 4 * sr ** 2
    if den <= 0:
        return float("nan")
    return _N.cdf((sr - sr_ref) * math.sqrt(n - 1) / math.sqrt(den))


def sr_max_esperado(n_pruebas: int, var_sr: float) -> float:
    """Máximo Sharpe esperado entre N pruebas independientes sin habilidad (umbral del DSR)."""
    if n_pruebas < 2 or var_sr <= 0:
        return 0.0
    a = _N.inv_cdf(1 - 1 / n_pruebas)
    b = _N.inv_cdf(1 - 1 / (n_pruebas * math.e))
    return math.sqrt(var_sr) * ((1 - EULER) * a + EULER * b)


def dsr(sr: float, n: int, asimetria: float, curtosis: float, n_pruebas: int, var_sr: float) -> float:
    """Deflated Sharpe Ratio: PSR contra el máximo esperado por azar dadas N pruebas."""
    return psr(sr, sr_max_esperado(n_pruebas, var_sr), n, asimetria, curtosis)


def _drawdown(curva: pd.Series) -> tuple[float, float]:
    pico = curva.cummax()
    dd = curva - pico
    pct = (dd / pico.where(pico > 0)).min()
    return float(dd.min()), float(pct) if pd.notna(pct) else float("nan")


def _bloque(cierres: pd.DataFrame, deposito: float) -> dict:
    """Métricas de un conjunto de cierres (filas con 'tiempo' y 'resultado' = profit+comisión+swap+fee)."""
    if cierres.empty:
        return {"operaciones": 0}
    r = cierres["resultado"]
    ganan, pierden = r[r > 0].sum(), r[r < 0].sum()
    curva = deposito + r.cumsum()
    dd_abs, dd_pct = _drawdown(pd.concat([pd.Series([deposito]), curva], ignore_index=True))
    diario = r.groupby(cierres["tiempo"].dt.normalize()).sum()
    # Rendimiento diario sobre el capital al inicio de cada día (días sin cierres no se rellenan:
    # el probador solo ve días con mercado; ver limitaciones en ADR-0024).
    capital = deposito + diario.cumsum().shift(1, fill_value=0)
    ret = diario / capital
    out = {
        "operaciones": int(len(r)),
        "resultado_neto": float(r.sum()),
        "ganancia_bruta": float(ganan), "perdida_bruta": float(pierden),
        "profit_factor": float(ganan / -pierden) if pierden < 0 else float("inf") if ganan > 0 else float("nan"),
        "tasa_acierto": float((r > 0).mean()),
        "resultado_medio": float(r.mean()),
        "max_drawdown": dd_abs, "max_drawdown_pct": dd_pct,
        "dias": int(len(ret)),
    }
    if len(ret) >= 2 and ret.std(ddof=1) > 0:
        sr = float(ret.mean() / ret.std(ddof=1))
        asim = float(ret.skew()) if len(ret) > 2 else 0.0
        curt = float(ret.kurt() + 3) if len(ret) > 3 else 3.0
        out.update({"sharpe_diario": sr, "sharpe_anual": sr * math.sqrt(DIAS_ANIO),
                    "asimetria": asim, "curtosis": curt, "psr_0": psr(sr, 0.0, len(ret), asim, curt)})
    return out


def desde_operaciones(ops: pd.DataFrame, deposito: float, temporalidad_por_simbolo: dict[str, str] | None = None) -> dict:
    """Métricas en tres alcances (ADR-0019) a partir de las operaciones exportadas.

    `ops` necesita: tiempo (datetime), simbolo, entrada ('in'|'out'|'inout'|'out_by'), beneficio, comision,
    swap y opcionalmente comision_fee. Solo las salidas (cierres) generan resultado; las comisiones de
    entrada se imputan también, para no inflar el resultado."""
    if ops.empty:
        return {"portafolio": {"operaciones": 0}, "por_instrumento": {}, "por_temporalidad": {}}
    o = ops.copy()
    o["tiempo"] = pd.to_datetime(o["tiempo"])
    for c in ("beneficio", "comision", "swap", "comision_fee"):
        if c not in o:
            o[c] = 0.0
    o["resultado"] = o["beneficio"] + o["comision"] + o["swap"] + o["comision_fee"]
    o = o[o["simbolo"].astype(str) != ""]  # quita depósitos y ajustes de balance
    cierres = o[o["entrada"].isin(["out", "inout", "out_by"])].copy()
    # costos de entrada sin beneficio: se suman al cierre del mismo instrumento más cercano
    entradas = o[o["entrada"] == "in"]
    if not entradas.empty and (entradas["resultado"] != 0).any() and not cierres.empty:
        costos = entradas.groupby("simbolo")["resultado"].sum()
        for s, c in costos.items():
            idx = cierres.index[cierres["simbolo"] == s]
            if len(idx):
                cierres.loc[idx[-1], "resultado"] += c
    cierres = cierres.sort_values("tiempo")
    port = _bloque(cierres, deposito)
    por_inst = {s: _bloque(g, deposito) for s, g in cierres.groupby("simbolo")}
    por_tf: dict[str, dict] = {}
    if temporalidad_por_simbolo:
        cierres["temporalidad"] = cierres["simbolo"].map(temporalidad_por_simbolo).fillna("?")
        por_tf = {tf: _bloque(g, deposito) for tf, g in cierres.groupby("temporalidad")}
    return {"portafolio": port, "por_instrumento": por_inst, "por_temporalidad": por_tf}


def desinflar(metricas: dict, sharpes_de_pruebas: list[float], pruebas_extra: int = 0) -> dict:
    """Añade al portafolio el DSR usando el número real de pruebas y la varianza de sus Sharpe.
    `pruebas_extra`: pruebas sin Sharpe comparable (p. ej. pasadas de optimización); suben N."""
    p = metricas.get("portafolio", {})
    if "sharpe_diario" not in p:
        return metricas
    srs = [s for s in sharpes_de_pruebas if s is not None and not math.isnan(s)]
    n_pruebas = max(len(srs) + int(pruebas_extra), 1)
    var = float(np.var(srs, ddof=1)) if len(srs) >= 2 else 0.0
    p["pruebas"] = n_pruebas
    p["sr_umbral_azar"] = sr_max_esperado(n_pruebas, var)
    p["dsr"] = dsr(p["sharpe_diario"], p["dias"], p["asimetria"], p["curtosis"], n_pruebas, var)
    return metricas
