"""Servidor MCP `quantlab-mt5` (ADR-0021, ADR-0024): herramientas de datos, experimentos y probador.

Formato abierto (Model Context Protocol): lo usan Claude y otros agentes. Se arranca con `lab mcp`.
Deliberadamente NO hay herramientas para: enviar órdenes, autorizar out-of-sample u hold-out
(decisión exclusiva del usuario, en el explorador de resultados), ni leer credenciales.
"""
from __future__ import annotations

import json
from typing import Any

from mcp.server.mcpserver import MCPServer

from . import experiments as ex
# `data` y `results` (pandas, numpy) se importan dentro de cada herramienta: el servidor debe responder
# rápido al arrancar, antes del límite de conexión del cliente (ADR-0033).

mcp = MCPServer("quantlab-mt5", instructions=(
    "Herramientas del laboratorio QuantLab para MetaTrader 5. Sigue el protocolo de AGENTS.md §5: "
    "pre-registro antes de mirar datos; el out-of-sample se evalúa una vez, sin autorización, cuando el "
    "diseño del in-sample está cerrado (usos adicionales solo si el usuario insiste y lo autoriza él); el "
    "hold-out solo con autorización del usuario (no puedes autorizar nada tú); el probador necesita el terminal cerrado: pide permiso antes de "
    "usar cerrar_terminal=True. Fechas en formato AAAA-MM-DD."))


def _j(obj: Any) -> Any:
    return json.loads(json.dumps(obj, default=str, ensure_ascii=False))


def _seguro(fn, *a, **k) -> Any:
    try:
        return _j(fn(*a, **k))
    except ex.SelloError as e:
        return {"bloqueado": True, "motivo": str(e)}
    except Exception as e:  # noqa: BLE001 - el agente recibe el error legible
        return {"error": f"{type(e).__name__}: {e}"}


@mcp.tool()
def terminales() -> Any:
    """Terminales MT5 registrados con su clasificación demo/real."""
    from .mt5conn import terminales as t
    return _j([{"alias": a, "tipo": v.get("tipo", "sin clasificar"), "portable": v.get("portable")} for a, v in t().items()])


@mcp.tool()
def info_cuenta(terminal: str | None = None) -> Any:
    """Servidor, empresa, tipo de cuenta según el servidor, build y desfase horario. No expone el número de cuenta."""
    from .mt5conn import conectar

    def f():
        with conectar(terminal) as (_, s):
            return s.resumen()
    return _seguro(f)


@mcp.tool()
def historia_disponible(simbolo: str, terminal: str | None = None) -> Any:
    """Primer tick y primera barra M1 que ofrece el servidor para un símbolo (úsalo antes de fijar periodos)."""
    from . import data
    return _seguro(data.historia_disponible, simbolo, terminal)


@mcp.tool()
def descargar_datos(simbolo: str, granularidad: str, desde: str, hasta: str, terminal: str | None = None) -> Any:
    """Descarga datos 'M1' o 'tick' a data/mercado con procedencia y control de calidad (meses completos no se repiten)."""
    from . import data
    return _seguro(data.descargar, simbolo, granularidad, desde, hasta, terminal)


@mcp.tool()
def catalogo_datos() -> Any:
    """Datos descargados: servidor, símbolo, granularidad, mes, filas y avisos de calidad."""
    from . import data
    return _seguro(lambda: [{k: m.get(k) for k in ("servidor_carpeta", "simbolo", "granularidad", "mes", "filas")}
                            | {"avisos": m.get("calidad", {}).get("avisos", [])} for m in data.catalogo()])


@mcp.tool()
def crear_experimento(slug: str, estrategia: str, instrumentos: list[str], temporalidades: list[str],
                      granularidad: str, in_sample: list[str], out_of_sample: list[str], holdout: list[str],
                      hipotesis: str, variantes: int = 20, oos_tope: int = 3) -> Any:
    """Pre-registra un experimento. Periodos como [desde, hasta]. Después haz commit ANTES de ejecutar nada.
    `estrategia` debe ser el nombre de su ficha en wiki/estrategias (sin .md)."""
    return _seguro(lambda: {"experimento": ex.nuevo(slug, estrategia, instrumentos, temporalidades, granularidad,
                                                    {"in_sample": in_sample, "out_of_sample": out_of_sample,
                                                     "holdout": holdout}, hipotesis, variantes, oos_tope).name})


@mcp.tool()
def estado_experimento(experimento: str) -> Any:
    """Periodos, autorizaciones y usos de out-of-sample y hold-out de un experimento."""
    return _seguro(lambda: ex.Experimento(experimento).estado())


@mcp.tool()
def verificar_fechas(simbolo: str, desde: str, hasta: str, experimento: str | None = None,
                     para_backtest: bool = True) -> Any:
    """Comprueba si un rango puede usarse (sellos de hold-out, usos del out-of-sample) sin consumir nada.
    `para_backtest=False` pregunta por una lectura de datos (el OOS no se mira antes de evaluarlo)."""
    return _seguro(ex.guardia, simbolo, desde, hasta, experimento, para_backtest)


@mcp.tool()
def compilar(ruta_mql: str, terminal: str | None = None) -> Any:
    """Despliega mql/ al terminal y compila un .mq5 (ej. 'experts/QL_Ejemplo_Cruce.mq5')."""
    from . import tester
    return _seguro(tester.compilar, ruta_mql, terminal)


@mcp.tool()
def backtest(experimento: str, ea: str, desde: str, hasta: str, temporalidad: str = "H1",
             parametros: dict | None = None, terminal: str | None = None, cerrar_terminal: bool = False) -> Any:
    """Backtest en el Strategy Tester dentro de un experimento; registra la corrida. Las fechas deben caer en un
    solo periodo; out-of-sample y hold-out consumen una autorización del usuario. `cerrar_terminal=True` solo
    con permiso explícito del usuario en esta conversación."""
    from . import tester

    def f():
        r = tester.backtest(experimento, ea, desde, hasta, temporalidad, None, parametros or {}, terminal,
                            cerrar_si_abierto=cerrar_terminal)
        return {"run_id": r["run_id"], "periodo": r["periodo"], "numero_prueba": r["numero_prueba"],
                "portafolio": r["metricas"]["portafolio"], "por_instrumento": r["metricas"]["por_instrumento"]}
    return _seguro(f)


@mcp.tool()
def optimizar(experimento: str, ea: str, desde: str, hasta: str, rangos: dict, temporalidad: str = "H1",
              terminal: str | None = None, cerrar_terminal: bool = False) -> Any:
    """Optimización (solo in-sample). `rangos`: {param: {"valor","desde","paso","hasta"}} o valor fijo.
    Cada pasada cuenta como prueba para el DSR."""
    from . import tester
    return _seguro(tester.optimizar, experimento, ea, desde, hasta, rangos, temporalidad,
                   terminal_alias=terminal, cerrar_si_abierto=cerrar_terminal)


@mcp.tool()
def prueba_truncamiento(experimento: str, ea: str, desde: str, hasta: str, temporalidad: str = "H1",
                        parametros: dict | None = None, cortes: int = 2, terminal: str | None = None,
                        cerrar_terminal: bool = False) -> Any:
    """Prueba de anticipación (solo in-sample): corre el probador completo y cortado; las operaciones previas a
    cada corte deben ser idénticas. Requisito de la puerta de salida para `apoya`. No cuenta como prueba."""
    from . import diagnosticos as dgn
    return _seguro(dgn.truncamiento, experimento, ea, desde, hasta, temporalidad, parametros or {}, cortes,
                   None, terminal, cerrar_terminal)


@mcp.tool()
def sensibilidad_spread(experimento: str, ea: str, desde: str, hasta: str, temporalidad: str = "H1",
                        parametros: dict | None = None, factores: list[float] | None = None,
                        terminal: str | None = None, cerrar_terminal: bool = False, metodo: str = "rapido") -> Any:
    """Sensibilidad al spread (solo in-sample), con el spread histórico multiplicado (por defecto ×0.5, ×1, ×1.5,
    ×2, ×3). `metodo='rapido'` (por defecto): recalcula cada operación de la corrida ya registrada, en segundos.
    `metodo='exacto'`: símbolos personalizados y un backtest por escenario (solo si el usuario lo pide o el
    rápido deja dudas, p. ej. estrategias con stops cercanos). Devuelve el factor de quiebre."""
    from . import diagnosticos as dgn
    return _seguro(dgn.spread, experimento, ea, desde, hasta, temporalidad, parametros or {},
                   factores or list(dgn.FACTORES), None, terminal, cerrar_terminal, metodo=metodo)


@mcp.tool()
def verificar_puerta(experimento: str) -> Any:
    """Qué cumple y qué falta para cerrar el experimento (OOS evaluado, truncamiento, lista de sesgos,
    revisión crítica, hold-out, sensibilidad al spread)."""
    from . import puerta
    return _seguro(puerta.verificar, experimento)


@mcp.tool()
def cerrar_experimento(experimento: str, resultado: str, resumen: str = "") -> Any:
    """Cierra el experimento con la puerta de salida: 'apoya' baja a 'inconcluso' si falta algún requisito."""
    from . import puerta
    return _seguro(puerta.cerrar, experimento, resultado, resumen)


@mcp.tool()
def corridas(experimento: str | None = None) -> Any:
    """Tabla de corridas registradas (todas o de un experimento)."""
    from . import results
    return _seguro(lambda: results.tabla(experimento).to_dict("records"))


@mcp.tool()
def actualizar_bloques_wiki() -> Any:
    """Regenera el bloque automático de resultados en las fichas de wiki/estrategias."""
    from . import results
    return _seguro(lambda: {"paginas_actualizadas": results.actualizar_wiki()})


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
