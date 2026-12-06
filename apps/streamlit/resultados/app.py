"""QuantLab — Explorador de resultados (REQ-34, ADR-0019, ADR-0024).

Lee el registro de resultados (experiments/*/runs/*/result.json) sin modificarlo. La única acción que
escribe es **autorizar** out-of-sample u hold-out: es una decisión del investigador, por eso vive aquí
(un botón que pulsa una persona) y no en las herramientas del agente.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from qlcore import data, experiments as ex, labcli, results
from qlcore.paths import ROOT

st.set_page_config(page_title="QuantLab · Resultados", page_icon="📈", layout="wide")

# Paleta categórica validada (claro / oscuro); con leyenda y tabla por el aviso de contraste en claro.
CLARO = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
OSCURO = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23"]
MAX_COMPARAR = len(CLARO)


def oscuro() -> bool:
    try:
        return st.context.theme.type == "dark"
    except Exception:
        return False


def paleta() -> list[str]:
    return OSCURO if oscuro() else CLARO


def fmt(v, pct=False, dec=2):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    if isinstance(v, str):
        return v
    return f"{v * 100:.1f} %" if pct else f"{v:,.{dec}f}"


@st.cache_data(ttl=60, show_spinner=False)
def corridas() -> list[dict]:
    return results.corridas()


def curva(c: dict) -> pd.Series | None:
    ruta = (c.get("artefactos") or {}).get("operaciones")
    if not ruta or not (ROOT / ruta).exists():
        return None
    ops = pd.read_parquet(ROOT / ruta)
    ops["tiempo"] = pd.to_datetime(ops["tiempo"])
    for col in ("beneficio", "comision", "swap", "comision_fee"):
        if col not in ops:
            ops[col] = 0.0
    ops = ops[ops["simbolo"].astype(str) != ""]
    ops["resultado"] = ops["beneficio"] + ops["comision"] + ops["swap"] + ops["comision_fee"]
    return (c.get("deposito", 0) + ops.sort_values("tiempo").set_index("tiempo")["resultado"].cumsum())


def grafico(series: dict[str, pd.Series]) -> go.Figure:
    fig = go.Figure()
    for (nombre, s), color in zip(series.items(), paleta()):
        fig.add_trace(go.Scatter(x=s.index, y=s.values, mode="lines", name=nombre, line=dict(color=color, width=2),
                                 hovertemplate="%{x|%Y-%m-%d %H:%M}<br>%{y:,.2f}<extra>" + nombre + "</extra>"))
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), hovermode="x unified",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom"),
                      yaxis=dict(title="Capital", gridcolor="rgba(128,128,128,0.15)"),
                      xaxis=dict(showgrid=False), showlegend=len(series) > 1)
    return fig


PERIODO = {"is": "in-sample", "oos": "out-of-sample", "holdout": "hold-out"}


def page_corridas() -> None:
    st.title("Corridas")
    runs = corridas()
    if not runs:
        st.info("Aún no hay corridas registradas. Aparecerán aquí cuando el agente ejecute backtests dentro de un experimento.")
        return
    df = results.tabla()
    c1, c2, c3 = st.columns(3)
    exps = c1.multiselect("Experimento", sorted(df["experimento"].unique()), placeholder="Todos")
    pers = c2.multiselect("Periodo", ["is", "oos", "holdout"], format_func=PERIODO.get, placeholder="Todos")
    simbs = sorted({s for x in df["simbolos"] for s in x.split(",")})
    sim = c3.multiselect("Instrumento", simbs, placeholder="Todos")
    f = df
    if exps:
        f = f[f["experimento"].isin(exps)]
    if pers:
        f = f[f["periodo"].isin(pers)]
    if sim:
        f = f[f["simbolos"].apply(lambda x: any(s in x.split(",") for s in sim))]
    vista = f.assign(periodo=f["periodo"].map(PERIODO))[
        ["run_id", "experimento", "periodo", "desde", "hasta", "simbolos", "prueba", "operaciones",
         "resultado_neto", "profit_factor", "sharpe_anual", "dsr", "max_drawdown_pct"]]
    vista = vista.rename(columns={"run_id": "Corrida", "experimento": "Experimento", "periodo": "Periodo",
                                  "desde": "Desde", "hasta": "Hasta", "simbolos": "Instrumentos",
                                  "prueba": "Prueba n.º", "operaciones": "Operaciones"})
    st.dataframe(vista, hide_index=True, width="stretch", column_config={
        "dsr": st.column_config.NumberColumn("DSR", format="percent"),
        "max_drawdown_pct": st.column_config.NumberColumn("Máx. DD", format="percent"),
        "sharpe_anual": st.column_config.NumberColumn("Sharpe anual", format="%.2f"),
        "profit_factor": st.column_config.NumberColumn("Profit factor", format="%.2f"),
        "resultado_neto": st.column_config.NumberColumn("Resultado neto", format="%.2f")})
    st.caption("El DSR (Deflated Sharpe Ratio) solo se calcula fuera de muestra: es la probabilidad de que el Sharpe "
               "sea real, descontando el número de pruebas hechas en el experimento.")
    if f.empty:
        return
    pick = st.selectbox("Ver detalle de", list(f["run_id"]))
    c = next(r for r in runs if r["run_id"] == pick)
    p = c["metricas"]["portafolio"]
    st.subheader(f"{pick} · {PERIODO[c['periodo']]} · {c['desde']} → {c['hasta']}")
    m = st.columns(6)
    m[0].metric("Operaciones", p.get("operaciones", 0))
    m[1].metric("Resultado neto", fmt(p.get("resultado_neto")))
    m[2].metric("Profit factor", fmt(p.get("profit_factor")))
    m[3].metric("Sharpe anual", fmt(p.get("sharpe_anual")))
    m[4].metric("DSR" if "dsr" in p else "PSR (vs 0)", fmt(p.get("dsr", p.get("psr_0")), pct=True))
    m[5].metric("Máx. drawdown", fmt(p.get("max_drawdown_pct"), pct=True))
    s = curva(c)
    if s is not None and len(s):
        st.plotly_chart(grafico({pick: s}), width="stretch", config={"displayModeBar": False})
    if c["metricas"].get("por_instrumento"):
        st.markdown("**Por instrumento**")
        st.dataframe(pd.DataFrame([{"Instrumento": k, "Operaciones": v.get("operaciones"),
                                    "Resultado neto": v.get("resultado_neto"), "Sharpe anual": v.get("sharpe_anual"),
                                    "Máx. DD": v.get("max_drawdown_pct")} for k, v in c["metricas"]["por_instrumento"].items()]),
                     hide_index=True, width="stretch")
    with st.expander("Trazabilidad"):
        st.json({k: c.get(k) for k in ("commit", "fuente", "numero_prueba", "granularidad", "parametros", "tester",
                                       "artefactos", "temporalidades")})


def page_comparar() -> None:
    st.title("Comparar corridas")
    runs = corridas()
    if len(runs) < 2:
        st.info("Hacen falta al menos dos corridas para comparar.")
        return
    ids = [r["run_id"] for r in runs]
    pick = st.multiselect(f"Corridas (hasta {MAX_COMPARAR})", ids, max_selections=MAX_COMPARAR, placeholder="Elige corridas")
    if not pick:
        return
    sel = [r for r in runs if r["run_id"] in pick]
    series = {r["run_id"]: s for r in sel if (s := curva(r)) is not None and len(s)}
    if series:
        st.plotly_chart(grafico(series), width="stretch", config={"displayModeBar": False})
    st.dataframe(pd.DataFrame([{
        "Corrida": r["run_id"], "Periodo": PERIODO[r["periodo"]], "Fechas": f"{r['desde']} → {r['hasta']}",
        "Operaciones": r["metricas"]["portafolio"].get("operaciones"),
        "Resultado neto": r["metricas"]["portafolio"].get("resultado_neto"),
        "Sharpe anual": r["metricas"]["portafolio"].get("sharpe_anual"),
        "DSR": r["metricas"]["portafolio"].get("dsr"),
        "Máx. DD": r["metricas"]["portafolio"].get("max_drawdown_pct")} for r in sel]), hide_index=True, width="stretch")
    st.caption("Comparar corridas de periodos distintos no es comparar estrategias: el in-sample siempre se ve mejor.")


def page_experimentos() -> None:
    st.title("Experimentos y autorizaciones")
    ids = ex.listar()
    if not ids:
        st.info("No hay experimentos pre-registrados todavía.")
        return
    filas = []
    for e in ids:
        s = ex.Experimento(e).estado()
        filas.append({"Experimento": e, "Estrategia": s["estrategia"], "Instrumentos": ", ".join(s["instrumentos"]),
                      "Out-of-sample": ("pendiente (primera evaluación libre)" if s["oos"]["pendiente"] and s["oos"]["disponibles"]
                                        else f"{s['oos']['usos']} uso(s) · {s['oos']['insistencias']} insistencia(s) · tope {s['oos']['tope']}"),
                      "Hold-out": "abierto (gastado)" if s["holdout"]["abierto"] else
                      ("autorizado" if s["holdout"]["autorizaciones"] else "sellado")})
    st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")

    st.subheader("Autorizar una evaluación")
    st.markdown("""
Autorizar es **tu decisión como investigador**: el agente no puede hacerlo por ti.

- **Out-of-sample**: la **primera** evaluación no necesita tu autorización y es obligatoria (el OOS nunca queda
  sin usar), pero nadie puede mirar esos datos antes. Aquí solo autorizas **insistir** en un uso adicional
  (tope 3); desde el segundo uso, el resultado del OOS se reporta desinflado (DSR). Si otro experimento ya
  evaluó ese OOS en los mismos instrumentos, también el primer uso necesita tu autorización.
- **Hold-out**: se autoriza **una vez** y se usa **una vez**. Autorízalo solo con la estrategia congelada, la prueba de
  anticipación superada y la lista de control de sesgos completa. Si falla, no se ajusta ni se repite.
""")
    e = st.selectbox("Experimento", ids)
    s = ex.Experimento(e).estado()
    for k, v in s["periodos"].items():
        st.caption(f"{k}: {v['desde']} → {v['hasta']}")
    if s["oos"]["disponibles"]:
        st.info(f"Out-of-sample: queda {s['oos']['disponibles']} evaluación disponible sin autorización.")
    tipo = st.radio("Qué autorizar", ["oos", "holdout"], horizontal=True,
                    format_func=lambda t: "Insistir en otro uso del out-of-sample" if t == "oos" else "El hold-out (única vez)")
    nota = st.text_input("Motivo (queda registrado)", placeholder="Ej.: variante elegida en in-sample: media 10/30")
    seguro = st.checkbox("Confirmo que es mi decisión y que entiendo que consume presupuesto de forma irreversible")
    if st.button("Autorizar", type="primary", disabled=not (seguro and nota.strip())):
        r = labcli.run("exp", "autorizar", e, tipo, "--nota", nota.strip())
        if r.returncode == 0:
            st.success(f"Autorizado. Haz commit y Push para que quede en el historial.\n\n{r.stdout.strip()}")
            st.cache_data.clear()
        else:
            st.error((r.stderr or r.stdout).strip())


def page_datos() -> None:
    st.title("Datos descargados")
    cat = data.catalogo()
    if not cat:
        st.info("Aún no hay datos. Pídele al agente, por ejemplo: «descarga EURUSD M1 de 2024».")
        return
    st.dataframe(pd.DataFrame([{"Servidor": m.get("servidor_carpeta"), "Símbolo": m.get("simbolo"),
                                "Granularidad": m.get("granularidad"), "Mes": m.get("mes"), "Filas": m.get("filas"),
                                "Completo": "sí" if m.get("completo") else "en curso",
                                "Desfase UTC (h)": m.get("desfase_servidor_utc_h"),
                                "Avisos de calidad": "; ".join(m.get("calidad", {}).get("avisos", [])) or "—",
                                "Descargado": m.get("descargado")} for m in cat]), hide_index=True, width="stretch")
    st.caption("Las horas están en hora del servidor del broker. Los meses sellados por un hold-out se guardan, "
               "pero no se pueden leer hasta que ese experimento lo abra.")


PAGES = {"Corridas": page_corridas, "Comparar": page_comparar,
         "Experimentos y autorizaciones": page_experimentos, "Datos": page_datos}
with st.sidebar:
    st.markdown("### QuantLab\nResultados")
    choice = st.radio("Sección", list(PAGES), label_visibility="collapsed")
    st.divider()
    if st.button("Recargar"):
        st.cache_data.clear()
        st.rerun()
    st.caption("Solo lectura del registro de resultados, salvo las autorizaciones. "
               "Los números viven aquí, no en la wiki (ADR-0019).")
PAGES[choice]()
