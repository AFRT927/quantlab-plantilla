import pytest
import yaml

from qlcore import diagnosticos as dg, experiments as ex, puerta, tester
from qlcore.paths import WIKI

EA = "experts/QL_Ejemplo_Cruce.mq5"


def test_truncamiento_superado_y_fallido(lab, exp_basico):
    r = dg.truncamiento(exp_basico, EA, "2023-01-02", "2023-02-28", parametros={"MediaRapida": 10})
    assert r["aprobado"] and all(c["iguales"] for c in r["cortes"]) and r["cortes"][0]["operaciones_comparadas"] > 0
    malo = dg.truncamiento(exp_basico, EA, "2023-01-02", "2023-02-28", parametros={"QL_UsaFuturo": True})
    assert not malo["aprobado"] and any(not c["iguales"] for c in malo["cortes"])
    assert len(dg.listar(exp_basico, "truncamiento")) == 2
    assert tester.backtest(exp_basico, EA, "2023-01-02", "2023-02-28")["numero_prueba"] == 1   # no cuentan como pruebas


def test_truncamiento_ignora_cierre_forzado_de_fin_de_prueba(lab, exp_basico):
    """ADR-0032: el cierre 'end of test' de la corrida cortada no es anticipación."""
    r = dg.truncamiento(exp_basico, EA, "2023-01-02", "2023-02-28", parametros={"QL_Swing": True})
    assert r["aprobado"], r["cortes"]


def test_archivos_de_mt5_sin_retorno_de_carro_doble(tmp_path):
    """ADR-0032: los .set/.ini deben quedar con \\r\\n, no \\r\\r\\n (MT5 dejaría un \\r en cada valor)."""
    p = tmp_path / "x.set"
    tester._utf16(p, "QL_RunId=abc\r\nQL_Tag=def\r\n")
    crudo = p.read_bytes().decode("utf-16")
    assert "\r\r" not in crudo and crudo.count("\r\n") == 2


def test_diagnosticos_solo_en_in_sample(lab, exp_basico):
    with pytest.raises(ex.SelloError, match="in-sample"):
        dg.truncamiento(exp_basico, EA, "2023-03-01", "2023-03-31")
    with pytest.raises(ex.SelloError, match="in-sample"):
        dg.spread(exp_basico, EA, "2023-03-01", "2023-03-31")
    with pytest.raises(ex.SelloError, match="in-sample"):
        dg.spread(exp_basico, EA, "2023-03-01", "2023-03-31", metodo="exacto")
    assert ex.Experimento(exp_basico).estado()["oos"]["usos"] == 0          # no gastó el OOS


def test_sensibilidad_al_spread_exacta(lab, exp_basico):
    r = dg.spread(exp_basico, EA, "2023-01-02", "2023-02-28", factores=[0.5, 1.5, 2], metodo="exacto")
    fs = [e["factor"] for e in r["escenarios"]]
    assert fs == [0.5, 1.0, 1.5, 2.0]                                      # el ×1 se agrega siempre
    netos = [e["resultado_neto"] for e in r["escenarios"]]
    assert netos == sorted(netos, reverse=True)                            # más spread, peor resultado
    assert r["escenarios"][0]["simbolo_personalizado"] == "EURUSD.qlsp50"
    assert 1.0 < r["factor_quiebre"] < 1.5
    assert r["replica"]["fiel"]                                            # ×1 personalizado ≈ real (comisión imputada)
    assert r["comision_por_lote_imputada"]["EURUSD"] < 0


def _pagina(exp_id, lista_ok=True, revision="superada"):
    estado = "✅" if lista_ok else ""
    filas = "\n".join(f"| {c} | evidencia | {estado} |" for c in ("Anticipación: prueba de truncamiento",
                                                                   "Costos realistas del broker"))
    p = WIKI / "experimentos" / f"exp-{exp_id}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"---\ntipo: experimento\nrevision_critica: {revision}\n---\n# X\n\n## Control de sesgos\n"
                 f"| Control | Evidencia | Estado |\n| --- | --- | --- |\n{filas}\n\n## Decisión\n", encoding="utf-8")


def test_puerta_de_salida(lab, exp_basico):
    with pytest.raises(ex.SelloError, match="virgen"):                    # el OOS nunca queda virgen
        puerta.cerrar(exp_basico, "rechaza")
    params = {"MediaRapida": 10}
    tester.backtest(exp_basico, EA, "2023-01-02", "2023-02-28", parametros=params)
    tester.backtest(exp_basico, EA, "2023-03-01", "2023-03-31", parametros=params)
    _pagina(exp_basico, lista_ok=False)
    c = puerta.cerrar(exp_basico, "apoya")
    assert c["resultado"] == "inconcluso" and len(c["faltaba_para_apoya"]) == 3   # truncamiento, lista, hold-out
    dg.truncamiento(exp_basico, EA, "2023-01-02", "2023-02-28", parametros=params)
    _pagina(exp_basico)
    ex.Experimento(exp_basico).autorizar("holdout")
    tester.backtest(exp_basico, EA, "2023-04-01", "2023-04-30", parametros=params)
    c = puerta.cerrar(exp_basico, "apoya", "todo en orden")
    assert c["resultado"] == "apoya" and not c["faltaba_para_apoya"]
    guardado = yaml.safe_load((lab / "experiments" / exp_basico / "cierre.yaml").read_text(encoding="utf-8"))
    assert guardado["resultado"] == "apoya"


def test_truncamiento_de_otros_parametros_no_vale(lab, exp_basico):
    dg.truncamiento(exp_basico, EA, "2023-01-02", "2023-02-28", parametros={"MediaRapida": 99})
    tester.backtest(exp_basico, EA, "2023-03-01", "2023-03-31", parametros={"MediaRapida": 10})
    assert not puerta.verificar(exp_basico)["truncamiento"]


def test_prueba_de_humo_completa_con_mt5_simulado(lab, capsys):
    from qlcore import humo
    rc = humo.prueba_humo()
    salida = capsys.readouterr().out
    assert rc == 0, salida
    for paso in ("12. Prueba de anticipación", "13. Sensibilidad al spread, método rápido",
                 "13b. Sensibilidad al spread, método exacto", "14. Out-of-sample"):
        assert f"[ok]    {paso}" in salida


def test_spread_rapido_reutiliza_la_corrida_y_no_abre_el_probador(lab, exp_basico, monkeypatch):
    params = {"MediaRapida": 10}
    run = tester.backtest(exp_basico, EA, "2023-01-02", "2023-02-28", parametros=params)
    llamadas = []
    monkeypatch.setattr(tester, "ejecutar", lambda *a, **k: llamadas.append(1))
    r = dg.spread(exp_basico, EA, "2023-01-02", "2023-02-28", parametros=params)
    assert llamadas == [] and run["run_id"] in r["operaciones_desde"]           # cero backtests
    netos = [e["resultado_neto"] for e in r["escenarios"]]
    assert [e["factor"] for e in r["escenarios"]] == [0.5, 1.0, 1.5, 2.0, 3.0]
    assert netos == sorted(netos, reverse=True)
    uno = next(e for e in r["escenarios"] if e["factor"] == 1.0)
    assert uno["resultado_neto"] == pytest.approx(run["metricas"]["portafolio"]["resultado_neto"])  # ×1 = corrida real
    # 20 compras de 0.10 lotes, spread 8 puntos, 1 USD por punto y lote: 16 USD de spread histórico
    assert r["costo_spread_historico"] == pytest.approx(16.0)
    assert netos[0] - netos[1] == pytest.approx(8.0)                              # ×0.5 ahorra la mitad
    assert r["metodo"] == "rapido" and r["limitaciones"]


def test_spread_rapido_sin_corrida_hace_un_solo_backtest(lab, exp_basico):
    r = dg.spread(exp_basico, EA, "2023-01-02", "2023-02-28", factores=[2, 20])
    assert "diagnóstico" in r["operaciones_desde"]
    assert 2.0 < r["factor_quiebre"] < 20.0
    assert tester.backtest(exp_basico, EA, "2023-01-02", "2023-02-28")["numero_prueba"] == 1   # no cuenta como prueba
