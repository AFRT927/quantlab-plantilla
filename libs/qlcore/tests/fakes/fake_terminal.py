#!/usr/bin/env python3
"""terminal64.exe / metaeditor64.exe simulados: imitan lo que el laboratorio espera de MT5."""
import os
import sys
from pathlib import Path

nombre = Path(sys.argv[0]).name
arg = {a.split(":", 1)[0].lstrip("/"): a.split(":", 1)[1] if ":" in a else "" for a in sys.argv[1:]}

if nombre.startswith("metaeditor"):
    src = Path(arg["compile"])
    errores = 1 if "Roto" in src.name else 0
    if not errores:
        src.with_suffix(".ex5").write_bytes(b"ex5")
    Path(arg["log"]).write_text(f"{src.name} : result: {errores} errors, 0 warnings", encoding="utf-16")
    sys.exit(0)

def leer_cfg(p: Path) -> dict:
    """Como MT5: separa por \\n y quita un solo \\r; un \\r sobrante quedaría dentro del valor (ADR-0032)."""
    lineas = [l[:-1] if l.endswith("\r") else l for l in p.read_bytes().decode("utf-16").split("\n")]
    cfg = dict(l.split("=", 1) for l in lineas if "=" in l)
    malos = [k for k, v in cfg.items() if "\r" in v]
    assert not malos, f"{p.name}: valores con \\r sobrante (MT5 los leería mal): {malos}"
    return cfg


cfg = leer_cfg(Path(arg["config"]))
assert "Password" not in cfg, "el .ini nunca debe llevar contraseña"
datos = Path(__file__).resolve().parent
comun = Path(os.environ["APPDATA"]) / "MetaQuotes" / "Terminal" / "Common" / "Files" / "QuantLab"
comun.mkdir(parents=True, exist_ok=True)
if "Script" in cfg:   # script de arranque (QL_SpreadSimbolo): crea el "símbolo personalizado"
    pre = leer_cfg(datos / "MQL5" / "Presets" / cfg["ScriptParameters"])
    (comun / f"spread-{pre['QL_Tag']}.json").write_text(
        '{"ok": true, "ticks": 1000, "barras": 500, "error": ""}', encoding="cp1252")
    sys.exit(0)
setf = datos / "MQL5" / "Profiles" / "Tester" / cfg["ExpertParameters"]
params = leer_cfg(setf)
run = params["QL_RunId"]
if cfg["Optimization"] != "0":
    rep = datos / (cfg["Report"].replace("\\", "/") + ".xml")
    rep.parent.mkdir(parents=True, exist_ok=True)
    filas = "".join(f"<Row><Cell><Data>{i}</Data></Cell><Cell><Data>{100 + i}</Data></Cell></Row>" for i in range(7))
    rep.write_text(f"<Workbook><Row><Cell><Data>Pass</Data></Cell><Cell><Data>Profit</Data></Cell></Row>{filas}</Workbook>",
                   encoding="utf-16")
    sys.exit(0)
desde = cfg["FromDate"].replace(".", "-")
hasta = cfg["ToDate"].replace(".", "-")
lineas = ["ticket,tiempo,simbolo,tipo,entrada,volumen,precio,comision,swap,beneficio,comision_fee,magic,posicion,comentario",
          f"1,{cfg['FromDate']} 00:00:00,,balance,in,0,0,0,0,10000,0,0,0,deposito"]
import datetime as dt
d0, d1 = dt.date.fromisoformat(desde), dt.date.fromisoformat(hasta)
simbolo = cfg["Symbol"]
factor = int(simbolo.rsplit(".qlsp", 1)[1]) / 100 if ".qlsp" in simbolo else 1.0
comision = "0" if ".qlsp" in simbolo else "-0.35"            # los personalizados no traen comisión del bróker
futuro = params.get("QL_UsaFuturo") == "true"                  # EA "tramposa": decide con el último día del test
for i in range(20):
    dia = d0 + dt.timedelta(days=i)
    if dia > d1:
        break
    pnl = [35, -20, 50, -10, 15][i % 5] - (factor - 1) * 30
    precio = 1.1 + (0.01 if futuro and d1.day % 2 else 0)
    lineas.append(f"{2*i+2},{dia:%Y.%m.%d} 10:00:00,{simbolo},compra,in,0.10,{precio},{comision},0,0,0,270001,{i},")
    lineas.append(f"{2*i+3},{dia:%Y.%m.%d} 15:00:00,{simbolo},venta,out,0.10,{precio},{comision},0,{pnl},0,270001,{i},cierre ñ")
# QL_Swing: además abre cada día a las 16:00 y cierra al día siguiente a las 09:00. Como en MT5, el ToDate
# queda fuera; la posición del último día la cierra el probador con el comentario "end of test".
if params.get("QL_Swing") == "true":
    dias = [d for d in (d0 + dt.timedelta(days=i) for i in range(20)) if d < d1]
    for i, dia in enumerate(dias):
        t = 1000 + 2 * i
        lineas.append(f"{t},{dia:%Y.%m.%d} 16:00:00,{simbolo},compra,in,0.10,1.1,{comision},0,0,0,270001,{t},")
        fin = dia == dias[-1]
        cierre = f"{dia:%Y.%m.%d} 23:57:59" if fin else f"{dia + dt.timedelta(days=1):%Y.%m.%d} 09:00:00"
        lineas.append(f"{t+1},{cierre},{simbolo},venta,out,0.10,{1.1 if fin else 1.101},{comision},0,5,0,"
                      f"270001,{t},{'end of test' if fin else 'swing'}")
(comun / f"{run}.csv").write_bytes(("\n".join(lineas) + "\n").encode("cp1252"))
rep = datos / (cfg["Report"].replace("\\", "/") + ".htm")
rep.parent.mkdir(parents=True, exist_ok=True)
rep.write_text("<html>reporte simulado</html>", encoding="utf-16")
