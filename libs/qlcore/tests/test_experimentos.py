import pytest

from qlcore import experiments as ex


def test_periodos_deben_ir_en_orden():
    with pytest.raises(ValueError):
        ex.nuevo("20261201-malo", "x", ["EURUSD"], ["H1"], "M1",
                 {"in_sample": ("2023-01-01", "2023-03-31"), "out_of_sample": ("2023-03-15", "2023-04-30"),
                  "holdout": ("2023-05-01", "2023-05-31")})
    with pytest.raises(ValueError):
        ex.nuevo("20261201-malo2", "x", ["EURUSD"], ["H1"], "H1",
                 {"in_sample": ("2023-01-01", "2023-01-31"), "out_of_sample": ("2023-02-01", "2023-02-28"),
                  "holdout": ("2023-03-01", "2023-03-31")})


def test_in_sample_libre_oos_primer_uso_libre_holdout_exige_autorizacion(exp_basico):
    assert ex.guardia("EURUSD", "2023-01-10", "2023-01-20", exp_basico)["periodo"] == "is"
    assert ex.guardia("EURUSD", "2023-03-05", "2023-03-20", exp_basico, evaluar=True)["periodo"] == "oos"  # 1.er uso libre
    with pytest.raises(ex.SelloError, match="no se mira"):   # pero no se puede mirar antes de evaluarlo
        ex.guardia("EURUSD", "2023-03-05", "2023-03-20", exp_basico)
    with pytest.raises(ex.SelloError, match="mezcla"):
        ex.guardia("EURUSD", "2023-02-20", "2023-03-05", exp_basico, evaluar=True)
    with pytest.raises(ex.SelloError):
        ex.guardia("EURUSD", "2023-04-05", "2023-04-20", exp_basico)
    assert ex.Experimento(exp_basico).estado()["oos"]["pendiente"]


def test_oos_reusos_solo_si_el_usuario_insiste(exp_basico):
    e = ex.Experimento(exp_basico)
    with pytest.raises(ValueError):                 # el primer uso no se autoriza: es libre
        e.autorizar("oos", "quiero")
    e.registrar_uso("oos", "r1")
    with pytest.raises(ex.SelloError):              # segundo uso sin insistencia
        e.exigir("oos")
    with pytest.raises(ValueError):                 # insistir exige motivo
        e.autorizar("oos")
    e.autorizar("oos", "revisar con costos corregidos")       # tope 2 en este experimento
    e.registrar_uso("oos", "r2")
    with pytest.raises(ex.SelloError):              # tope alcanzado
        e.autorizar("oos", "otra vez")
    st = e.estado()["oos"]
    assert st["usos"] == 2 and st["insistencias"] == 1 and st["disponibles"] == 0 and not st["pendiente"]


def test_oos_ya_evaluado_por_otro_experimento_no_es_virgen(exp_basico):
    ex.Experimento(exp_basico).registrar_uso("oos", "r1")
    otro = ex.nuevo("20261201-gemelo", "z", ["EURUSD"], ["H1"], "M1",
                    {"in_sample": ("2022-01-03", "2023-02-28"), "out_of_sample": ("2023-03-10", "2023-03-31"),
                     "holdout": ("2023-05-01", "2023-05-31")}).name
    o = ex.Experimento(otro)
    assert o.oos_ajeno() == [exp_basico]
    with pytest.raises(ex.SelloError, match="no es virgen"):
        o.exigir("oos")
    o.autorizar("oos", "lo pido igual")
    o.exigir("oos")


def test_holdout_unico(exp_basico):
    e = ex.Experimento(exp_basico)
    e.autorizar("holdout")
    with pytest.raises(ex.SelloError):
        e.autorizar("holdout")
    e.registrar_uso("holdout", "r3")
    with pytest.raises(ex.SelloError):              # no se repite
        e.exigir("holdout")
    assert e.estado()["holdout"]["abierto"]


def test_holdout_sellado_para_todo_el_laboratorio(exp_basico):
    with pytest.raises(ex.SelloError):              # lectura libre, sin experimento
        ex.guardia("EURUSD", "2023-04-10", "2023-04-12")
    otro = ex.nuevo("20261201-otro", "y", ["EURUSD"], ["H1"], "M1",
                    {"in_sample": ("2023-03-01", "2023-04-30"), "out_of_sample": ("2023-05-01", "2023-05-31"),
                     "holdout": ("2023-06-01", "2023-06-30")}).name
    with pytest.raises(ex.SelloError):              # el in-sample del otro toca el hold-out sellado
        ex.guardia("EURUSD", "2023-04-01", "2023-04-10", otro)
    assert ex.guardia("XAUUSD", "2023-04-10", "2023-04-12")["periodo"] == "libre"  # otro instrumento
    e = ex.Experimento(exp_basico)
    e.autorizar("holdout")
    e.registrar_uso("holdout", "r1")
    g = ex.guardia("EURUSD", "2023-04-10", "2023-04-12")
    assert g["avisos"] and "gastado" in g["avisos"][0]
