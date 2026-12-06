"""Conexión con terminales MetaTrader 5 y barrera demo/real (REQ-13, ADR-0021, ADR-0024).

Barrera, en tres capas:
1. Este laboratorio NO expone ninguna función para enviar órdenes reales: no hay envoltorio de
   `order_send` en qlcore, ni herramienta MCP que opere. Los backtests corren en el probador.
2. `conectar(..., para_operar=True)` (reservado para un futuro forward-test) exige terminal y cuenta
   clasificados como demo Y que el servidor confirme `trade_mode == DEMO`. Si no, lanza `BarreraError`.
3. Las herramientas del agente nunca piden credenciales: las lee `qlcore.secrets` en memoria.
"""
from __future__ import annotations

import contextlib
import datetime as dt
from dataclasses import dataclass

import yaml

from .paths import CONFIG

TRADE_MODE = {0: "demo", 1: "concurso", 2: "real"}


class BarreraError(PermissionError):
    """Operación no permitida sobre una cuenta o terminal real (REQ-13)."""


class MT5Error(RuntimeError):
    pass


def _mt5():
    try:
        import MetaTrader5 as mt5  # solo existe en Windows
        return mt5
    except ImportError as e:
        raise MT5Error("El paquete MetaTrader5 solo funciona en Windows con un terminal MT5 instalado.") from e


def terminales() -> dict:
    return yaml.safe_load((CONFIG / "terminals.yaml").read_text(encoding="utf-8")) if (CONFIG / "terminals.yaml").exists() else {}


def cuentas_meta() -> dict:
    p = CONFIG / "cuentas.yaml"
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else {}


def terminal(alias: str | None) -> tuple[str, dict]:
    terms = terminales()
    if not terms:
        raise MT5Error("No hay terminales registrados. Ejecuta: lab terminals detect")
    if alias is None:
        if len(terms) > 1:
            raise MT5Error(f"Hay varios terminales; indica cuál: {', '.join(terms)}")
        alias = next(iter(terms))
    if alias not in terms:
        raise MT5Error(f"Terminal desconocido '{alias}'. Disponibles: {', '.join(terms)}")
    return alias, terms[alias]


@dataclass
class Sesion:
    terminal: str
    cuenta: str | None
    login: int
    servidor: str
    empresa: str
    tipo_servidor: str      # demo | concurso | real (lo que dice el servidor)
    moneda: str
    build: int
    ruta_datos: str
    ruta_comun: str
    desfase_servidor_h: float | None  # hora del servidor - UTC, estimada

    def resumen(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if k != "login"}  # el número de cuenta no se expone


def _desfase(mt5, simbolo: str = "EURUSD") -> float | None:
    """Estima hora_servidor - UTC con el último tick (el servidor marca sus horas como si fueran UTC)."""
    with contextlib.suppress(Exception):
        mt5.symbol_select(simbolo, True)
        t = mt5.symbol_info_tick(simbolo)
        if t and t.time:
            ahora = dt.datetime.now(dt.timezone.utc).timestamp()
            horas = (t.time - ahora) / 3600
            if abs(horas) <= 14:  # mercado abierto: tick reciente
                return round(horas * 2) / 2
    return None


@contextlib.contextmanager
def conectar(terminal_alias: str | None = None, cuenta: str | None = None, para_operar: bool = False):
    """Abre una sesión con el terminal; la cierra al salir. `cuenta` = alias de credenciales (opcional:
    sin cuenta se usa la sesión que el terminal tenga iniciada)."""
    mt5 = _mt5()
    alias, t = terminal(terminal_alias)
    if para_operar and t.get("tipo") != "demo":
        raise BarreraError(f"El terminal '{alias}' no está marcado como demo: no se permite operar (REQ-13).")
    kw = {"path": t["exe"], "timeout": 60_000, "portable": bool(t.get("portable"))}
    if cuenta:
        meta = cuentas_meta().get(cuenta, {})
        if para_operar and meta.get("tipo") != "demo":
            raise BarreraError(f"La cuenta '{cuenta}' no está marcada como demo: no se permite operar (REQ-13).")
        from .secrets import mt5_account
        cred = mt5_account(cuenta)
        kw.update(login=cred["login"], password=cred["password"], server=cred["server"])
    if not mt5.initialize(**kw):
        err = mt5.last_error()
        raise MT5Error(f"No se pudo conectar con '{alias}': {err}. ¿Está instalado y con la sesión iniciada?")
    try:
        acc, term = mt5.account_info(), mt5.terminal_info()
        if acc is None or term is None:
            raise MT5Error("El terminal no tiene una sesión de cuenta iniciada. Inicia sesión en MT5 y repite.")
        tipo = TRADE_MODE.get(acc.trade_mode, str(acc.trade_mode))
        if para_operar and tipo != "demo":
            raise BarreraError(f"El servidor informa que la cuenta es '{tipo}': no se permite operar (REQ-13).")
        ver = mt5.version()
        yield mt5, Sesion(terminal=alias, cuenta=cuenta, login=acc.login, servidor=acc.server, empresa=acc.company,
                          tipo_servidor=tipo, moneda=acc.currency, build=int(ver[1]) if ver else 0,
                          ruta_datos=term.data_path, ruta_comun=term.commondata_path,
                          desfase_servidor_h=_desfase(mt5))
    finally:
        mt5.shutdown()
