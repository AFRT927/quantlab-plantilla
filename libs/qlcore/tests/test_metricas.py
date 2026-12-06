import math

import pandas as pd

from qlcore import metrics as mx


def test_sr_maximo_esperado_y_dsr():
    # E[max] de 100 normales estándar ~ 2.5 (aproximación de Bailey y López de Prado)
    assert 2.4 < mx.sr_max_esperado(100, 1.0) < 2.6
    assert mx.sr_max_esperado(1, 1.0) == 0.0
    base = mx.psr(0.1, 0.0, 250, 0.0, 3.0)
    assert 0.9 < base < 0.99
    assert mx.dsr(0.1, 250, 0.0, 3.0, 50, 0.002) < base     # más pruebas -> menos confianza


def test_metricas_por_instrumento_y_costos():
    ops = pd.DataFrame([
        {"tiempo": "2023-01-02 10:00", "simbolo": "", "entrada": "in", "beneficio": 10000, "comision": 0, "swap": 0},
        {"tiempo": "2023-01-02 10:00", "simbolo": "EURUSD", "entrada": "in", "beneficio": 0, "comision": -1, "swap": 0},
        {"tiempo": "2023-01-02 12:00", "simbolo": "EURUSD", "entrada": "out", "beneficio": 50, "comision": -1, "swap": 0},
        {"tiempo": "2023-01-03 12:00", "simbolo": "XAUUSD", "entrada": "out", "beneficio": -20, "comision": 0, "swap": -2},
        {"tiempo": "2023-01-04 12:00", "simbolo": "EURUSD", "entrada": "out", "beneficio": 30, "comision": 0, "swap": 0},
    ])
    m = mx.desde_operaciones(ops, 10000, {"EURUSD": "H1", "XAUUSD": "H4"})
    p = m["portafolio"]
    assert p["operaciones"] == 3
    assert math.isclose(p["resultado_neto"], 50 - 2 - 22 + 30)          # incluye la comisión de entrada
    assert set(m["por_instrumento"]) == {"EURUSD", "XAUUSD"}
    assert set(m["por_temporalidad"]) == {"H1", "H4"}
    assert m["por_instrumento"]["XAUUSD"]["resultado_neto"] == -22
