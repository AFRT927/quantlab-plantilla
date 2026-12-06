import json
from pathlib import Path

import pytest

from qlcore import data, experiments as ex, results, tester
from qlcore.mt5conn import BarreraError, conectar

EA = "experts/QL_Ejemplo_Cruce.mq5"


def test_descarga_m1_manifiesto_calidad_y_reanudacion(lab, exp_basico):
    inf = data.descargar("EURUSD", "M1", "2023-01-02", "2023-02-28")
    assert [m["estado"] for m in inf["meses"]] == ["descargado", "descargado"]
    man = json.loads((Path(inf["carpeta"]) / "2023-01.json").read_text(encoding="utf-8"))
    assert man["servidor"] == "Broker-Demo" and man["sha256"] and man["zona_horaria"] == "hora del servidor"
    assert man["calidad"]["duplicados"] == 0 and man["calidad"]["ohlc_incoherente"] == 0
    assert man["desfase_servidor_utc_h"] == 2.0
    inf2 = data.descargar("EURUSD", "M1", "2023-01-02", "2023-02-28")
    assert {m["estado"] for m in inf2["meses"]} == {"ya estaba"}
    df = data.cargar("EURUSD", "M1", "2023-01-10", "2023-01-20", exp_basico)
    assert len(df) > 1000 and df["tiempo"].is_monotonic_increasing
    assert df.attrs["periodo"] == "is"


def test_descarga_de_hold_out_se_guarda_pero_no_se_lee(exp_basico):
    inf = data.descargar("EURUSD", "M1", "2023-04-01", "2023-04-30")
    assert any("sellado" in a for a in inf["avisos"])
    with pytest.raises(ex.SelloError):
        data.cargar("EURUSD", "M1", "2023-04-03", "2023-04-10")


def test_ticks_e_historia_disponible():
    inf = data.descargar("EURUSD", "tick", "2023-01-02", "2023-01-03")
    assert inf["meses"][0]["estado"] == "descargado"
    h = data.historia_disponible("EURUSD")
    assert h["primer_tick"].startswith("2023-01-02") and h["primera_barra_m1"].startswith("2023-01-02")


def test_descarga_m1_reintenta_si_la_historia_no_esta_sincronizada(monkeypatch):
    import MetaTrader5
    monkeypatch.setattr(data, "ESPERA_SYNC_S", 0)
    monkeypatch.setitem(MetaTrader5._estado, "sin_sincronizar", 2)  # las dos primeras peticiones vuelven vacías
    inf = data.descargar("EURUSD", "M1", "2023-01-02", "2023-01-31")
    assert inf["meses"][0]["estado"] == "descargado"


def test_descarga_m1_sin_datos_tras_reintentos_y_humo_lo_marca_como_falla(monkeypatch):
    from qlcore import humo
    monkeypatch.setattr(data, "ESPERA_SYNC_S", 0)
    inf = data.descargar("EURUSD", "M1", "2022-06-01", "2022-06-30")  # antes de la historia del servidor
    assert inf["meses"][0]["estado"] == "sin datos en el servidor"
    assert inf["meses"][0]["intentos"] == data.REINTENTOS_SYNC
    with pytest.raises(RuntimeError, match="2022-06"):
        humo._resumen(inf, exigir_datos=True)
    assert "sin datos" in humo._resumen(inf)


def test_historia_disponible_ignora_barras_sueltas():
    h = data.historia_disponible("EURUSD")  # el simulador tiene una barra aislada en 2017-12-14
    assert h["primera_barra_m1"].startswith("2023-01-02")


def test_barrera_demo_real(lab, monkeypatch):
    with conectar() as (_, s):
        assert s.tipo_servidor == "demo" and "login" not in s.resumen()
    import MetaTrader5
    monkeypatch.setattr(MetaTrader5, "TRADE_MODE", 2)
    with pytest.raises(BarreraError):
        with conectar(para_operar=True):
            pass


def test_compilacion_y_errores():
    assert tester.compilar(EA)["ok"]
    roto = Path(tester.MQL) / "experts" / "QL_Roto.mq5"
    roto.write_text("x", encoding="utf-8")
    try:
        r = tester.compilar("experts/QL_Roto.mq5")
        assert not r["ok"] and r["errores"] == 1
    finally:
        roto.unlink()


def test_backtest_in_sample_registra_corrida_sin_contrasena(lab, exp_basico):
    r = tester.backtest(exp_basico, EA, "2023-01-02", "2023-02-28", "H1", parametros={"MediaRapida": 12})
    p = r["metricas"]["portafolio"]
    assert r["periodo"] == "is" and p["operaciones"] == 20 and r["tester"]["operaciones_desde"] == "exportador"
    assert abs(p["resultado_neto"] - sum([35, -20, 50, -10, 15] * 4) + 20 * 0.7) < 1e-6
    rj = Path(lab) / "experiments" / exp_basico / "runs" / r["run_id"] / "result.json"
    assert json.loads(rj.read_text(encoding="utf-8"))["parametros"] == {"MediaRapida": 12}
    ini = next((Path(lab).parent / "mt5" / "QuantLab" / "ini").glob(f"{exp_basico}-*.ini")).read_text(encoding="utf-16")
    assert "Password" not in ini and "Model=1" in ini


def test_oos_consumo_y_bloqueos(lab, exp_basico):
    with pytest.raises(ex.SelloError):          # mezcla de periodos
        tester.backtest(exp_basico, EA, "2023-02-15", "2023-03-15")
    r_is = tester.backtest(exp_basico, EA, "2023-01-02", "2023-02-28")
    assert "dsr" in r_is["metricas"]["portafolio"] and r_is["metricas"]["portafolio"]["pruebas"] == 1  # DSR en IS
    r = tester.backtest(exp_basico, EA, "2023-03-01", "2023-03-31")        # primer uso del OOS: libre
    assert r["periodo"] == "oos" and "dsr" not in r["metricas"]["portafolio"]  # un solo uso: sin desinflar
    with pytest.raises(ex.SelloError):          # segundo uso sin insistencia
        tester.backtest(exp_basico, EA, "2023-03-01", "2023-03-31")
    ex.Experimento(exp_basico).autorizar("oos", "insisto")
    r2 = tester.backtest(exp_basico, EA, "2023-03-01", "2023-03-31")
    assert r2["metricas"]["portafolio"]["pruebas"] == 2 and "dsr" in r2["metricas"]["portafolio"]  # DSR en OOS > 1
    with pytest.raises(ex.SelloError):          # optimizar fuera del in-sample
        tester.optimizar(exp_basico, EA, "2023-03-01", "2023-03-31", {"MediaRapida": {"valor": 10, "desde": 5, "paso": 5, "hasta": 30}})


def test_optimizacion_suma_pruebas_al_dsr_del_in_sample(lab, exp_basico):
    o = tester.optimizar(exp_basico, EA, "2023-01-02", "2023-02-28",
                         {"MediaRapida": {"valor": 10, "desde": 5, "paso": 5, "hasta": 30}})
    assert o["pasadas"] == 7
    r = tester.backtest(exp_basico, EA, "2023-01-02", "2023-02-28")
    assert r["numero_prueba"] == 8 and r["metricas"]["portafolio"]["pruebas"] == 8


def test_bloque_wiki_solo_fuera_de_muestra(lab, exp_basico):
    pagina = Path(lab) / "vault" / "wiki" / "estrategias" / "cruce-medias.md"
    pagina.write_text("# Cruce\n\n<!-- resultados:auto -->\nviejo\n<!-- /resultados:auto -->\n", encoding="utf-8")
    tester.backtest(exp_basico, EA, "2023-01-02", "2023-02-28")
    results.actualizar_wiki()
    assert "Aún no hay evaluaciones fuera de muestra" in pagina.read_text(encoding="utf-8")
    r = tester.backtest(exp_basico, EA, "2023-03-01", "2023-03-31")
    assert results.actualizar_wiki() == ["cruce-medias"]
    t = pagina.read_text(encoding="utf-8")
    assert r["run_id"] in t and "| oos |" in t and "viejo" not in t and "| is |" not in t


def test_reporte_html_por_forma():
    fila = lambda *c: "<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"  # noqa: E731
    html = ("<table>" + fila("Fecha", "Transacción", *["x"] * 11) +
            fila("2023.01.02 10:00:00", "2", "EURUSD", "buy", "in", "0.10", "1.1", "3", "-0.35", "0", "0", "10 000.00", "") +
            fila("2023.01.02 15:00:00", "3", "EURUSD", "sell", "out", "0.10", "1.1", "4", "-0.35", "0", "1 234.50", "11 234.15", "") +
            "</table>")
    p = Path(data.BASE.parent) / "reporte.htm"
    p.write_text(html, encoding="utf-16")
    ops = tester.leer_reporte_html(p)
    assert list(ops["entrada"]) == ["in", "out"] and ops["beneficio"].iloc[1] == 1234.5
