"""Simulador mínimo del paquete MetaTrader5 para pruebas (la API real solo existe en Windows)."""
import datetime as dt
import os
from collections import namedtuple

import numpy as np

TIMEFRAME_M1 = 1
COPY_TICKS_ALL = -1
PRIMER_DIA = dt.datetime(2023, 1, 2, tzinfo=dt.timezone.utc)   # el "servidor" tiene historia desde aquí
TRADE_MODE = int(os.environ.get("FAKE_MT5_TRADE_MODE", "0"))     # 0 demo, 2 real
BARRA_SUELTA = dt.datetime(2017, 12, 14, 22, 0, tzinfo=dt.timezone.utc)  # barra aislada, como en servidores reales
_estado = {"init": None, "sin_sincronizar": 0}   # nº de llamadas a copy_rates_range que vuelven vacías (historia cargando)

Cuenta = namedtuple("Cuenta", "login trade_mode server company currency")
Terminal = namedtuple("Terminal", "data_path commondata_path")
Simbolo = namedtuple("Simbolo", "digits point trade_tick_value trade_tick_size")
Tick = namedtuple("Tick", "time")


def initialize(**kw):
    _estado["init"] = kw
    return True


def last_error():
    return (0, "ok")


def shutdown():
    _estado["init"] = None


def account_info():
    return Cuenta(12345678, TRADE_MODE, "Broker-Demo", "Broker de Prueba", "USD")


def terminal_info():
    p = _estado["init"]["path"]
    return Terminal(os.path.dirname(p), os.path.join(os.path.dirname(p), "Common"))


def version():
    return (500, 4500, "01 Dec 2026")


def symbol_select(s, enable=True):
    return s in ("EURUSD", "XAUUSD")


def symbol_info(s):
    return Simbolo(5, 0.00001, 1.0, 0.00001)


def symbol_info_tick(s):
    return Tick(int(dt.datetime.now(dt.timezone.utc).timestamp()) + 2 * 3600)


def _rango(ini, fin, paso_s):
    ini, fin = max(ini, PRIMER_DIA), fin
    if ini >= fin:
        return np.array([], dtype=np.int64)
    t = np.arange(int(ini.timestamp()), int(fin.timestamp()), paso_s)
    dias = ((t // 86400) + 4) % 7          # 1970-01-01 fue jueves -> 0 = lunes
    return t[dias < 5]


def copy_rates_range(s, tf, ini, fin):
    if _estado["sin_sincronizar"] > 0:
        _estado["sin_sincronizar"] -= 1
        return None
    t = _rango(ini, fin, 60)
    if ini <= BARRA_SUELTA < fin:
        t = np.r_[int(BARRA_SUELTA.timestamp()), t].astype(np.int64)
    if not len(t):
        return None
    rng = np.random.default_rng(int(t[0]))
    c = 1.10 + np.cumsum(rng.normal(0, 0.0002, len(t)))
    o = np.r_[c[0], c[:-1]]
    dt_ = np.dtype([("time", "i8"), ("open", "f8"), ("high", "f8"), ("low", "f8"), ("close", "f8"),
                    ("tick_volume", "i8"), ("spread", "i4"), ("real_volume", "i8")])
    a = np.zeros(len(t), dtype=dt_)
    a["time"], a["open"], a["close"] = t, o, c
    a["high"], a["low"] = np.maximum(o, c) + 0.0001, np.minimum(o, c) - 0.0001
    a["tick_volume"], a["spread"] = 10, 8
    return a


def copy_ticks_range(s, ini, fin, flags):
    t = _rango(ini, fin, 600)
    if not len(t):
        return None
    dt_ = np.dtype([("time", "i8"), ("bid", "f8"), ("ask", "f8"), ("last", "f8"), ("volume", "i8"),
                    ("time_msc", "i8"), ("flags", "i4"), ("volume_real", "f8")])
    a = np.zeros(len(t), dtype=dt_)
    a["time"], a["time_msc"] = t, t * 1000
    a["bid"], a["ask"] = 1.1, 1.10008
    return a


def copy_ticks_from(s, desde, n, flags):
    return copy_ticks_range(s, max(desde, PRIMER_DIA), max(desde, PRIMER_DIA) + dt.timedelta(days=7), flags)[:n]
