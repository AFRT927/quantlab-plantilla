"""`lab mt5 prueba-humo`: valida en Windows la cadena real de las Fases 3 y 5 con el terminal del usuario.

Crea un experimento temporal, descarga un poco de historia, comprueba los sellos, compila y corre el EA
de ejemplo en el probador, registra la corrida y al final borra el experimento temporal (los datos
descargados se conservan). Cierra MetaTrader de forma ordenada cuando el probador lo necesita.
"""
from __future__ import annotations

import datetime as dt
import shutil
import traceback

from . import data, experiments as ex
from .paths import EXPERIMENTS

EA = "experts/QL_Ejemplo_Cruce.mq5"


def _mes_atras(d: dt.date, n: int) -> dt.date:
    y, m = d.year, d.month - n
    while m <= 0:
        m += 12
        y -= 1
    return dt.date(y, m, 1)


def prueba_humo(terminal: str | None = None, simbolo: str = "EURUSD") -> int:
    from . import tester
    from .mt5conn import conectar, terminal as term

    pasos: list[tuple[str, bool, str]] = []

    def paso(nombre, fn):
        try:
            detalle = fn()
            pasos.append((nombre, True, str(detalle or "")))
            print(f"  [ok]    {nombre}  {detalle or ''}")
            return True
        except Exception as e:  # noqa: BLE001 - es una prueba: se informa y se sigue
            pasos.append((nombre, False, f"{type(e).__name__}: {e}"))
            print(f"  [FALLA] {nombre}: {type(e).__name__}: {e}")
            if not isinstance(e, (ex.SelloError, PermissionError, RuntimeError, ValueError, FileNotFoundError)):
                print("          " + traceback.format_exc().strip().replace("\n", "\n          "))
            return False

    hoy = dt.date.today()
    hold = (_mes_atras(hoy, 1), dt.date(hoy.year, hoy.month, 1) - dt.timedelta(days=1))
    oos = (_mes_atras(hoy, 2), hold[0] - dt.timedelta(days=1))
    is_ = (_mes_atras(hoy, 4), oos[0] - dt.timedelta(days=1))
    alias, t = term(terminal)
    print(f"Prueba de humo de MetaTrader (Fases 3 y 5) · terminal '{alias}' · {simbolo}")
    print(f"  Periodos temporales: IS {is_[0]}→{is_[1]} · OOS {oos[0]}→{oos[1]} · hold-out {hold[0]}→{hold[1]}")
    print("  Aviso: MetaTrader se cerrará de forma ordenada antes del backtest.\n")

    exp_id = None
    try:
        def conexion():
            with conectar(alias) as (_, s):
                if s.tipo_servidor == "real":
                    return f"servidor {s.servidor} (cuenta REAL: solo lectura de datos; el probador no opera)"
                return f"servidor {s.servidor}, cuenta {s.tipo_servidor}, build {s.build}, desfase UTC {s.desfase_servidor_h} h"
        if not paso("1. Conexión con el terminal", conexion):
            return 1
        paso("2. Historia disponible", lambda: data.historia_disponible(simbolo, alias))

        def crear():
            nonlocal exp_id
            d = ex.nuevo(f"prueba-humo-{dt.datetime.now():%H%M%S}", "prueba-humo", [simbolo], ["H1"], "M1",
                         {"in_sample": is_, "out_of_sample": oos, "holdout": hold}, "Prueba técnica del laboratorio")
            exp_id = d.name
            return exp_id
        paso("3. Experimento temporal pre-registrado", crear)
        paso("4. Descarga M1 del in-sample", lambda: _resumen(data.descargar(simbolo, "M1", is_[0], is_[1], alias),
                                                               exigir_datos=True))
        paso("5. Descarga de ticks (1 día)", lambda: _resumen(data.descargar(simbolo, "tick", is_[0], is_[0] + dt.timedelta(days=1), alias)))
        paso("6. Lectura del in-sample", lambda: f"{len(data.cargar(simbolo, 'M1', is_[0], is_[1], exp_id))} barras")

        def sellado():
            try:
                data.cargar(simbolo, "M1", hold[0], hold[1])
            except ex.SelloError as e:
                return f"bloqueado como se esperaba ({str(e)[:60]}…)"
            raise AssertionError("el hold-out sellado se pudo leer")
        paso("7. El hold-out está sellado para todo el laboratorio", sellado)

        def oos_virgen():
            try:
                data.cargar(simbolo, "M1", oos[0], oos[1], exp_id)
            except ex.SelloError:
                return "no se puede mirar antes de su evaluación, como se esperaba"
            raise AssertionError("se pudieron leer datos del out-of-sample antes de evaluarlo")
        paso("8. El out-of-sample sigue virgen hasta su evaluación", oos_virgen)
        paso("9. Cierre ordenado de MetaTrader", lambda: "cerrado" if tester.cerrar_terminal(t) else
             (_ for _ in ()).throw(RuntimeError("MetaTrader no se cerró; ciérralo a mano y repite")))
        paso("10. Despliegue y compilación del EA de ejemplo",
             lambda: (lambda r: f"{r['errores']} errores" if r["ok"] else (_ for _ in ()).throw(RuntimeError(r["detalle"] or r["log"])))(tester.compilar(EA, alias)))
        paso("11. Backtest en el probador y registro de la corrida",
             lambda: (lambda r: f"{r['run_id']}: {r['metricas']['portafolio'].get('operaciones', 0)} operaciones, "
                                f"fuente {r['tester']['operaciones_desde']}")(
                 tester.backtest(exp_id, EA, is_[0], is_[1], "H1", terminal_alias=alias, compilar_antes=False,
                                 timeout_s=1800, cerrar_si_abierto=True)))

        def truncamiento():
            from . import diagnosticos as dg
            r = dg.truncamiento(exp_id, EA, is_[0], is_[1], "H1", cortes=1, terminal_alias=alias,
                                cerrar_si_abierto=True)
            c = r["cortes"][0]
            if not r["aprobado"]:
                raise RuntimeError(f"el EA de ejemplo no superó la prueba: {c}")
            return f"corte {c['corte']}: {c['operaciones_comparadas']} operaciones idénticas"
        paso("12. Prueba de anticipación (truncamiento)", truncamiento)

        def spread():
            from . import diagnosticos as dg
            r = dg.spread(exp_id, EA, is_[0], is_[1], "H1", factores=[2.0], terminal_alias=alias,
                          cerrar_si_abierto=True, metodo="exacto")
            e = {x["factor"]: x for x in r["escenarios"]}
            return (f"símbolo personalizado {e[2.0]['simbolo_personalizado']}; resultado ×1 {e[1.0]['resultado_neto']}, "
                    f"×2 {e[2.0]['resultado_neto']}; réplica fiel: {r['replica']['fiel']}")
        def spread_rapido():
            from . import diagnosticos as dg
            r = dg.spread(exp_id, EA, is_[0], is_[1], "H1", terminal_alias=alias)
            e = {x["factor"]: x for x in r["escenarios"]}
            return (f"{r['operaciones_desde']}; ×1 {e[1.0]['resultado_neto']}, ×3 {e[3.0]['resultado_neto']}; "
                    f"factor de quiebre {r['factor_quiebre'] or 'fuera del rango'}")
        paso("13. Sensibilidad al spread, método rápido (por defecto)", spread_rapido)
        paso("13b. Sensibilidad al spread, método exacto (símbolo personalizado)", spread)

        def oos_libre():
            r = tester.backtest(exp_id, EA, oos[0], oos[1], "H1", terminal_alias=alias, compilar_antes=False,
                                timeout_s=1800, cerrar_si_abierto=True)
            try:
                tester.backtest(exp_id, EA, oos[0], oos[1], "H1", terminal_alias=alias, compilar_antes=False,
                                timeout_s=1800, cerrar_si_abierto=True)
            except ex.SelloError:
                return f"{r['run_id']}: primera evaluación libre; la segunda exige que insistas"
            raise AssertionError("se pudo usar el out-of-sample dos veces sin autorización")
        paso("14. Out-of-sample: un uso libre, el segundo bloqueado", oos_libre)
    finally:
        if exp_id and (EXPERIMENTS / exp_id).exists():
            shutil.rmtree(EXPERIMENTS / exp_id, ignore_errors=True)
            print(f"\n  Experimento temporal {exp_id} eliminado (los datos descargados se conservan).")
    fallas = [p for p in pasos if not p[1]]
    print("\nResultado:", "TODO CORRECTO" if not fallas else f"{len(fallas)} paso(s) con falla")
    return 0 if not fallas else 1


def _resumen(inf: dict, exigir_datos: bool = False) -> str:
    estados = [m["estado"] for m in inf["meses"]]
    vacios = [m["mes"] for m in inf["meses"] if m["estado"] == "sin datos en el servidor"]
    if exigir_datos and vacios:
        raise RuntimeError(f"sin datos para {', '.join(vacios)} tras reintentar; "
                           "revisa la conexión del terminal o la historia del símbolo")
    avisos = sum(len(m.get("avisos_calidad", [])) for m in inf["meses"])
    return f"{len(estados)} mes(es): {', '.join(sorted(set(estados)))}; avisos de calidad: {avisos}"
