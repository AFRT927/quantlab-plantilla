"""Datos de mercado tick y M1 con procedencia y control de calidad (REQ-26, ADR-0018, ADR-0024).

Almacenamiento: data/mercado/<servidor>/<SIMBOLO>/<M1|tick>/<AAAA-MM>.parquet
Cada partición tiene al lado un <AAAA-MM>.json con su procedencia: terminal, servidor, empresa, build,
desfase horario del servidor, fecha de descarga, filas, primer y último registro, SHA256 y calidad.
Los tiempos se guardan tal como los entrega MetaTrader: **hora del servidor** (no UTC); el manifiesto
indica el desfase estimado respecto a UTC.

Toda lectura pasa por `experiments.guardia`: los hold-outs sellados no se pueden leer.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import experiments as ex
from .paths import DATA

BASE = DATA / "mercado"
GRANULARIDADES = ("M1", "tick")
# MetaTrader carga la historia bajo demanda: la primera petición de un rango aún no sincronizado puede
# volver vacía aunque el servidor tenga los datos. Se reintenta antes de concluir "sin datos" (ADR-0025).
REINTENTOS_SYNC = 5
ESPERA_SYNC_S = 2.0
# Mínimo de barras M1 en una ventana de 10 días para considerar que ahí empieza la historia
# (evita reportar barras sueltas aisladas como inicio de la historia, ADR-0025).
MIN_BARRAS_HISTORIA = 1000


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "servidor"


def _utc(d: dt.date | dt.datetime) -> dt.datetime:
    if isinstance(d, dt.datetime):
        return d.replace(tzinfo=dt.timezone.utc) if d.tzinfo is None else d
    return dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc)


def _meses(desde: dt.date, hasta: dt.date) -> list[dt.date]:
    out, m = [], dt.date(desde.year, desde.month, 1)
    while m <= hasta:
        out.append(m)
        m = dt.date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    return out


def _fin_mes(m: dt.date) -> dt.date:
    return dt.date(m.year + (m.month == 12), m.month % 12 + 1, 1) - dt.timedelta(days=1)


def carpeta(servidor: str, simbolo: str, gran: str) -> Path:
    return BASE / _slug(servidor) / simbolo.upper() / gran


# ----------------------------------------------------------------------------- calidad
def calidad(df: pd.DataFrame, gran: str) -> dict:
    """Chequeos de calidad. No modifica los datos: informa."""
    if df.empty:
        return {"filas": 0, "avisos": ["sin datos"]}
    t = df["tiempo"]
    avisos, q = [], {"filas": int(len(df))}
    q["no_monotono"] = int((t.diff().dt.total_seconds() < 0).sum())
    if gran == "M1":
        q["duplicados"] = int(t.duplicated().sum())
        q["ohlc_incoherente"] = int(((df["high"] < df[["open", "close"]].max(axis=1)) |
                                     (df["low"] > df[["open", "close"]].min(axis=1))).sum())
        q["precios_no_positivos"] = int((df[["open", "high", "low", "close"]] <= 0).any(axis=1).sum())
        precio = df["close"]
        umbral_hueco = 60  # minutos sin barras en día hábil
    else:
        q["duplicados"] = int(df.duplicated(subset=["tiempo_ms", "bid", "ask"]).sum())
        q["bid_mayor_ask"] = int((df["bid"] > df["ask"]).sum())
        q["precios_no_positivos"] = int(((df["bid"] <= 0) | (df["ask"] <= 0)).sum())
        precio = (df["bid"] + df["ask"]) / 2
        umbral_hueco = 30
    dif = t.diff().dt.total_seconds() / 60
    habil = t.dt.day_of_week.between(0, 4) & t.shift().dt.day_of_week.between(0, 4)
    q["huecos"] = int(((dif > umbral_hueco) & habil).sum())
    r = np.log(precio.where(precio > 0)).diff().abs()
    mad = r.median()
    q["saltos"] = int((r > 25 * mad).sum()) if mad and mad > 0 else 0
    for k, v in q.items():
        if k != "filas" and v:
            avisos.append(f"{k}: {v}")
    q["avisos"] = avisos
    return q


# ----------------------------------------------------------------------------- descarga
def _con_reintentos(fn):
    """Llama `fn` hasta que devuelva datos o se agoten los reintentos (sincronización de la historia)."""
    for i in range(REINTENTOS_SYNC):
        arr = fn()
        if arr is not None and len(arr):
            return arr
        if i < REINTENTOS_SYNC - 1:
            time.sleep(ESPERA_SYNC_S)
    return None


def _bajar_mes(mt5, simbolo: str, gran: str, mes: dt.date) -> pd.DataFrame:
    ini, fin = _utc(mes), _utc(_fin_mes(mes) + dt.timedelta(days=1))
    if gran == "M1":
        arr = _con_reintentos(lambda: mt5.copy_rates_range(simbolo, mt5.TIMEFRAME_M1, ini, fin))
        if arr is None or len(arr) == 0:
            return pd.DataFrame()
        df = pd.DataFrame(arr)
        df["tiempo"] = pd.to_datetime(df.pop("time"), unit="s")
        return df.rename(columns={"tick_volume": "volumen_ticks", "real_volume": "volumen_real"})[
            ["tiempo", "open", "high", "low", "close", "volumen_ticks", "spread", "volumen_real"]]
    partes, d = [], ini
    while d < fin:  # ticks por días: un mes completo puede tener millones de registros
        hasta = min(d + dt.timedelta(days=1), fin)
        arr = mt5.copy_ticks_range(simbolo, d, hasta, mt5.COPY_TICKS_ALL)
        if arr is not None and len(arr):
            partes.append(pd.DataFrame(arr))
        d = hasta
    if not partes:
        return pd.DataFrame()
    df = pd.concat(partes, ignore_index=True)
    df["tiempo"] = pd.to_datetime(df["time_msc"], unit="ms")
    df = df.rename(columns={"time_msc": "tiempo_ms", "volume": "volumen", "volume_real": "volumen_real",
                            "flags": "banderas", "last": "ultimo"})
    return df[["tiempo", "tiempo_ms", "bid", "ask", "ultimo", "volumen", "volumen_real", "banderas"]].drop_duplicates()


def descargar(simbolo: str, gran: str, desde, hasta, terminal: str | None = None, cuenta: str | None = None,
              forzar: bool = False) -> dict:
    """Descarga y guarda por meses. Los meses ya completos no se vuelven a bajar (salvo `forzar`)."""
    from .mt5conn import conectar
    if gran not in GRANULARIDADES:
        raise ValueError("Granularidad: 'M1' o 'tick' (ADR-0018).")
    d0, d1 = ex._date(desde), ex._date(hasta)
    # Descargar no es mirar: se permite guardar fechas selladas (harán falta al abrir el hold-out),
    # pero `cargar` impedirá leerlas hasta entonces.
    try:
        avisos = ex.guardia(simbolo, d0, d1)["avisos"]
    except ex.SelloError as e:
        avisos = [f"El rango incluye un hold-out sellado: se guarda, pero no podrá leerse hasta que se abra. ({e})"]
    informe = {"simbolo": simbolo, "granularidad": gran, "meses": [], "avisos": avisos}
    hoy = dt.date.today()
    with conectar(terminal, cuenta) as (mt5, ses):
        if not mt5.symbol_select(simbolo, True):
            raise ValueError(f"El servidor {ses.servidor} no ofrece el símbolo '{simbolo}'.")
        info = mt5.symbol_info(simbolo)
        dest = carpeta(ses.servidor, simbolo, gran)
        dest.mkdir(parents=True, exist_ok=True)
        for mes in _meses(d0, d1):
            f = dest / f"{mes:%Y-%m}.parquet"
            completo = _fin_mes(mes) < hoy
            if f.exists() and completo and not forzar:
                informe["meses"].append({"mes": f"{mes:%Y-%m}", "estado": "ya estaba"})
                continue
            df = _bajar_mes(mt5, simbolo, gran, mes)
            if df.empty:
                informe["meses"].append({"mes": f"{mes:%Y-%m}", "estado": "sin datos en el servidor",
                                         "intentos": REINTENTOS_SYNC if gran == "M1" else 1})
                continue
            df.to_parquet(f, index=False)
            sha = hashlib.sha256(f.read_bytes()).hexdigest()
            q = calidad(df, gran)
            man = {"simbolo": simbolo, "granularidad": gran, "mes": f"{mes:%Y-%m}", "completo": completo,
                   "filas": int(len(df)), "primero": str(df["tiempo"].iloc[0]), "ultimo": str(df["tiempo"].iloc[-1]),
                   "zona_horaria": "hora del servidor", "desfase_servidor_utc_h": ses.desfase_servidor_h,
                   "terminal": ses.terminal, "servidor": ses.servidor, "empresa": ses.empresa,
                   "tipo_cuenta": ses.tipo_servidor, "build_terminal": ses.build,
                   "digitos": getattr(info, "digits", None), "punto": getattr(info, "point", None),
                   "descargado": dt.datetime.now().isoformat(timespec="seconds"), "sha256": sha, "calidad": q}
            f.with_suffix(".json").write_text(json.dumps(man, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
            informe["meses"].append({"mes": f"{mes:%Y-%m}", "estado": "descargado", "filas": len(df),
                                     "avisos_calidad": q["avisos"]})
        informe["servidor"] = ses.servidor
        informe["carpeta"] = str(dest)
    return informe


def historia_disponible(simbolo: str, terminal: str | None = None, cuenta: str | None = None) -> dict:
    """Primer tick y primera barra M1 que ofrece el servidor (antes de fijar periodos, ADR-0018)."""
    from .mt5conn import conectar
    with conectar(terminal, cuenta) as (mt5, ses):
        if not mt5.symbol_select(simbolo, True):
            raise ValueError(f"El servidor {ses.servidor} no ofrece el símbolo '{simbolo}'.")
        primer_tick = None
        arr = mt5.copy_ticks_from(simbolo, _utc(dt.date(2000, 1, 1)), 1, mt5.COPY_TICKS_ALL)
        if arr is not None and len(arr):
            primer_tick = str(pd.to_datetime(int(arr[0]["time_msc"]), unit="ms"))
        meses = _meses(dt.date(2000, 1, 1), dt.date.today())
        lo, hi, primer_m1 = 0, len(meses) - 1, None
        while lo <= hi:  # búsqueda binaria del primer mes con barras M1
            mid = (lo + hi) // 2
            ini = _utc(meses[mid])
            r = mt5.copy_rates_range(simbolo, mt5.TIMEFRAME_M1, ini, ini + dt.timedelta(days=10))
            if r is not None and len(r) >= MIN_BARRAS_HISTORIA:
                primer_m1 = str(pd.to_datetime(int(r[0]["time"]), unit="s"))
                hi = mid - 1
            else:
                lo = mid + 1
        return {"simbolo": simbolo, "servidor": ses.servidor, "primer_tick": primer_tick, "primera_barra_m1": primer_m1}


# ----------------------------------------------------------------------------- lectura
def catalogo() -> list[dict]:
    out = []
    for man in sorted(BASE.glob("*/*/*/*.json")) if BASE.is_dir() else []:
        try:
            m = json.loads(man.read_text(encoding="utf-8"))
            m["ruta"] = str(man.with_suffix(".parquet"))
            m["servidor_carpeta"] = man.parents[2].name
            out.append(m)
        except json.JSONDecodeError:
            continue
    return out


def cargar(simbolo: str, gran: str, desde, hasta, experimento: str | None = None,
           servidor: str | None = None) -> pd.DataFrame:
    """Carga datos verificando sellos (lanza SelloError si toca un hold-out sellado o un periodo no autorizado)."""
    d0, d1 = ex._date(desde), ex._date(hasta)
    g = ex.guardia(simbolo, d0, d1, experimento)
    bases = [BASE / _slug(servidor)] if servidor else sorted(p for p in BASE.iterdir() if p.is_dir()) if BASE.is_dir() else []
    candidatos = [b / simbolo.upper() / gran for b in bases if (b / simbolo.upper() / gran).is_dir()]
    if not candidatos:
        raise FileNotFoundError(f"No hay datos {gran} de {simbolo}. Descárgalos con: lab datos bajar {simbolo} {gran} ...")
    if len(candidatos) > 1:
        raise ValueError(f"Hay datos de {simbolo} de varios servidores ({[c.parents[1].name for c in candidatos]}); indica `servidor`.")
    base = candidatos[0]
    partes = [pd.read_parquet(base / f"{m:%Y-%m}.parquet") for m in _meses(d0, d1) if (base / f"{m:%Y-%m}.parquet").exists()]
    if not partes:
        raise FileNotFoundError(f"No hay datos de {simbolo} {gran} entre {d0} y {d1}.")
    df = pd.concat(partes, ignore_index=True)
    df = df[(df["tiempo"] >= pd.Timestamp(d0)) & (df["tiempo"] < pd.Timestamp(d1) + pd.Timedelta(days=1))].reset_index(drop=True)
    df.attrs.update({"simbolo": simbolo, "granularidad": gran, "servidor": base.parents[1].name,
                     "periodo": g["periodo"], "avisos": g["avisos"]})
    return df
