"""CLI del entorno core: `lab datos|exp|mt5 ...` delega aquí (python -m qlcore.cli). Ver ADR-0024."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys


def _out(obj, as_json: bool, texto=None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if as_json:
        print(json.dumps(obj, ensure_ascii=False, default=str))
    elif texto:
        texto(obj)
    else:
        print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def _params(pairs: list[str]) -> dict:
    out = {}
    for p in pairs or []:
        k, _, v = p.partition("=")
        if not _:
            raise SystemExit(f"Parámetro mal escrito: {p} (usa nombre=valor)")
        for conv in (int, float):
            try:
                v = conv(v)
                break
            except ValueError:
                continue
        out[k] = v
    return out


def main(argv=None) -> int:
    from . import data, experiments as ex, results
    p = argparse.ArgumentParser(prog="lab")
    sub = p.add_subparsers(dest="grupo", required=True)

    # ---------------- datos
    pd_ = sub.add_parser("datos", help="Datos de mercado tick y M1")
    sd = pd_.add_subparsers(dest="accion", required=True)
    b = sd.add_parser("bajar"); b.add_argument("simbolo"); b.add_argument("granularidad", choices=["M1", "tick"])
    b.add_argument("desde"); b.add_argument("hasta"); b.add_argument("--terminal"); b.add_argument("--cuenta")
    b.add_argument("--forzar", action="store_true")
    h = sd.add_parser("historia"); h.add_argument("simbolo"); h.add_argument("--terminal"); h.add_argument("--cuenta")
    sd.add_parser("catalogo")
    for x in (b, h):
        x.add_argument("--json", action="store_true")
    sd.choices["catalogo"].add_argument("--json", action="store_true")

    # ---------------- experimentos
    pe = sub.add_parser("exp", help="Experimentos, sellos y resultados")
    se = pe.add_subparsers(dest="accion", required=True)
    n = se.add_parser("nuevo")
    n.add_argument("slug"); n.add_argument("--estrategia", required=True)
    n.add_argument("--instrumentos", required=True, help="Separados por coma: EURUSD,XAUUSD")
    n.add_argument("--temporalidades", default="H1"); n.add_argument("--granularidad", choices=["M1", "tick"], required=True)
    n.add_argument("--is", dest="is_", nargs=2, required=True, metavar=("DESDE", "HASTA"))
    n.add_argument("--oos", nargs=2, required=True, metavar=("DESDE", "HASTA"))
    n.add_argument("--holdout", nargs=2, required=True, metavar=("DESDE", "HASTA"))
    n.add_argument("--hipotesis", default=""); n.add_argument("--variantes", type=int, default=20)
    n.add_argument("--oos-tope", type=int, default=3)
    se.add_parser("listar")
    e = se.add_parser("estado"); e.add_argument("id")
    a = se.add_parser("autorizar"); a.add_argument("id"); a.add_argument("tipo", choices=["oos", "holdout"])
    a.add_argument("--nota", default="")
    c = se.add_parser("corridas"); c.add_argument("id", nargs="?")
    se.add_parser("index"); se.add_parser("wiki")
    g = se.add_parser("guardia"); g.add_argument("simbolo"); g.add_argument("desde"); g.add_argument("hasta")
    g.add_argument("--experimento")
    for nombre in ("truncamiento", "spread"):
        d = se.add_parser(nombre)
        d.add_argument("id"); d.add_argument("ea"); d.add_argument("desde"); d.add_argument("hasta")
        d.add_argument("--temporalidad", default="H1"); d.add_argument("--simbolo"); d.add_argument("--terminal")
        d.add_argument("--param", action="append", help="nombre=valor (repetible)")
        d.add_argument("--cerrar-terminal", action="store_true")
    se.choices["truncamiento"].add_argument("--cortes", type=int, default=2)
    se.choices["spread"].add_argument("--factores", default="0.5,1,1.5,2,3",
                                      help="Multiplicadores del spread histórico, separados por coma")
    se.choices["spread"].add_argument("--metodo", choices=["rapido", "exacto"], default="rapido",
                                      help="rapido (por defecto): recalcula cada operación; exacto: símbolos personalizados")
    dg_ = se.add_parser("diagnosticos"); dg_.add_argument("id")
    vf = se.add_parser("verificar"); vf.add_argument("id")
    ce = se.add_parser("cerrar"); ce.add_argument("id"); ce.add_argument("resultado", choices=["apoya", "rechaza", "inconcluso"])
    ce.add_argument("--resumen", default="")
    for x in se.choices.values():
        x.add_argument("--json", action="store_true")

    # ---------------- MetaTrader 5
    pm = sub.add_parser("mt5", help="MetaTrader 5 y Strategy Tester")
    sm = pm.add_subparsers(dest="accion", required=True)
    i = sm.add_parser("info"); i.add_argument("--terminal"); i.add_argument("--cuenta")
    dp = sm.add_parser("desplegar"); dp.add_argument("--terminal")
    co = sm.add_parser("compilar"); co.add_argument("ruta"); co.add_argument("--terminal")
    bt = sm.add_parser("backtest")
    bt.add_argument("experimento"); bt.add_argument("ea"); bt.add_argument("desde"); bt.add_argument("hasta")
    bt.add_argument("--temporalidad", default="H1"); bt.add_argument("--simbolo"); bt.add_argument("--terminal")
    bt.add_argument("--cuenta"); bt.add_argument("--param", action="append", help="nombre=valor (repetible)")
    bt.add_argument("--cerrar-terminal", action="store_true", help="Cerrar MT5 de forma ordenada si está abierto")
    op = sm.add_parser("optimizar")
    op.add_argument("experimento"); op.add_argument("ea"); op.add_argument("desde"); op.add_argument("hasta")
    op.add_argument("--rango", action="append", required=True, help="nombre=valor:desde:paso:hasta (repetible)")
    op.add_argument("--temporalidad", default="H1"); op.add_argument("--terminal")
    op.add_argument("--cerrar-terminal", action="store_true")
    ph = sm.add_parser("prueba-humo"); ph.add_argument("--terminal"); ph.add_argument("--simbolo", default="EURUSD")
    for x in sm.choices.values():
        x.add_argument("--json", action="store_true")

    a = p.parse_args(argv)
    js = getattr(a, "json", False)
    try:
        if a.grupo == "datos":
            if a.accion == "bajar":
                _out(data.descargar(a.simbolo, a.granularidad, a.desde, a.hasta, a.terminal, a.cuenta, a.forzar), js)
            elif a.accion == "historia":
                _out(data.historia_disponible(a.simbolo, a.terminal, a.cuenta), js)
            else:
                _out([{k: m.get(k) for k in ("servidor_carpeta", "simbolo", "granularidad", "mes", "filas", "completo")}
                      | {"avisos": m.get("calidad", {}).get("avisos", [])} for m in data.catalogo()], js)
        elif a.grupo == "exp":
            if a.accion == "nuevo":
                d = ex.nuevo(a.slug, a.estrategia, a.instrumentos.split(","), a.temporalidades.split(","), a.granularidad,
                             {"in_sample": a.is_, "out_of_sample": a.oos, "holdout": a.holdout}, a.hipotesis,
                             a.variantes, a.oos_tope)
                _out({"experimento": d.name, "carpeta": str(d)}, js)
            elif a.accion == "listar":
                _out([ex.Experimento(e).estado() for e in ex.listar()], js)
            elif a.accion == "estado":
                _out(ex.Experimento(a.id).estado(), js)
            elif a.accion == "autorizar":
                _out(ex.Experimento(a.id).autorizar(a.tipo, a.nota), js)
            elif a.accion == "corridas":
                t = results.tabla(a.id)
                _out(t.to_dict("records"), js, lambda _: print(t.to_string(index=False) if not t.empty else "Sin corridas."))
            elif a.accion == "index":
                _out({"base": str(results.indexar())}, js)
            elif a.accion == "wiki":
                _out({"paginas_actualizadas": results.actualizar_wiki()}, js)
            elif a.accion == "guardia":
                _out(ex.guardia(a.simbolo, a.desde, a.hasta, a.experimento), js)
            elif a.accion == "truncamiento":
                from . import diagnosticos as dgn
                r = dgn.truncamiento(a.id, a.ea, a.desde, a.hasta, a.temporalidad, _params(a.param), a.cortes,
                                     a.simbolo, a.terminal, a.cerrar_terminal)
                _out(r, js, lambda r: print(("SUPERADA" if r["aprobado"] else "NO SUPERADA") + f" · {r['archivo']}\n"
                                            + "\n".join(f"  corte {c['corte']}: {c['operaciones_comparadas']} operaciones, "
                                                        + ("iguales" if c["iguales"] else "DIFERENTES") for c in r["cortes"])))
                return 0 if r["aprobado"] else 4
            elif a.accion == "spread":
                from . import diagnosticos as dgn
                r = dgn.spread(a.id, a.ea, a.desde, a.hasta, a.temporalidad, _params(a.param),
                               [float(x) for x in a.factores.split(",")], a.simbolo, a.terminal, a.cerrar_terminal,
                               metodo=a.metodo)
                def _txt(r):
                    print(f"Sensibilidad al spread (método {r['metodo']}) · {r['archivo']}")
                    for e in r["escenarios"]:
                        print(f"  ×{e['factor']:<4} operaciones {e['operaciones']}, resultado {e['resultado_neto']}, "
                              f"PF {e['profit_factor']}, Sharpe anual {e['sharpe_anual']}")
                    print(f"  Factor de quiebre: {r['factor_quiebre'] or 'no pierde en el rango probado'}"
                          + (f" · réplica fiel: {r['replica']['fiel']}" if "replica" in r else ""))
                _out(r, js, _txt)
            elif a.accion == "diagnosticos":
                from . import diagnosticos as dgn
                _out(dgn.listar(a.id), js)
            elif a.accion == "verificar":
                from . import puerta
                _out(puerta.verificar(a.id), js)
            elif a.accion == "cerrar":
                from . import puerta
                _out(puerta.cerrar(a.id, a.resultado, a.resumen), js)
        else:
            from . import tester
            from .mt5conn import conectar
            if a.accion == "info":
                with conectar(a.terminal, a.cuenta) as (_, ses):
                    _out(ses.resumen(), js)
            elif a.accion == "desplegar":
                _out(tester.desplegar(a.terminal), js)
            elif a.accion == "compilar":
                r = tester.compilar(a.ruta, a.terminal)
                _out(r, js)
                return 0 if r["ok"] else 1
            elif a.accion == "backtest":
                r = tester.backtest(a.experimento, a.ea, a.desde, a.hasta, a.temporalidad, a.simbolo,
                                    _params(a.param), a.terminal, a.cuenta, cerrar_si_abierto=a.cerrar_terminal)
                _out({k: r[k] for k in ("run_id", "periodo", "numero_prueba")} | {"metricas": r["metricas"]["portafolio"]}, js)
            elif a.accion == "optimizar":
                rangos = {}
                for r_ in a.rango:
                    k, _, v = r_.partition("=")
                    val, d0, paso, d1 = v.split(":")
                    rangos[k] = {"valor": val, "desde": d0, "paso": paso, "hasta": d1}
                _out(tester.optimizar(a.experimento, a.ea, a.desde, a.hasta, rangos, a.temporalidad,
                                      terminal_alias=a.terminal, cerrar_si_abierto=a.cerrar_terminal), js)
            elif a.accion == "prueba-humo":
                from .humo import prueba_humo
                return prueba_humo(a.terminal, a.simbolo)
    except (ex.SelloError, PermissionError) as err:
        print(f"[bloqueado] {err}", file=sys.stderr)
        return 3
    except (FileNotFoundError, FileExistsError, ValueError, RuntimeError, KeyError) as err:
        print(f"[error] {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
