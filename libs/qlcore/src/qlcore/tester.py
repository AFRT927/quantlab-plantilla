"""Strategy Tester de MT5 sin clics (REQ-25, ADR-0021, ADR-0024).

Flujo de `backtest`: guardia de periodos -> desplegar mql/ al terminal -> compilar con MetaEditor ->
.set de parámetros + .ini del probador -> lanzar terminal64.exe /config -> esperar -> leer operaciones
(exportador QuantLab o, en su defecto, el reporte HTML) -> registrar la corrida (results.registrar).

Seguridad: el .ini NUNCA lleva contraseña. El probador usa la sesión guardada en el terminal.
Los backtests son simulaciones: el probador no envía órdenes al mercado.
"""
from __future__ import annotations

import datetime as dt
import html
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import pandas as pd

from . import experiments as ex
from . import results
from .mt5conn import MT5Error, cuentas_meta, terminal
from .paths import ROOT

MQL = ROOT / "mql"
# carpeta del laboratorio -> carpeta en <datos del terminal>/MQL5/<destino>/QuantLab/
MAPA = {"experts": "Experts", "indicators": "Indicators", "scripts": "Scripts", "include": "Include", "libraries": "Libraries"}
MODELO = {"tick": 4, "M1": 1}   # 4 = cada tick basado en ticks reales · 1 = OHLC de 1 minuto
PERIODOS_MT5 = {"M1", "M2", "M3", "M4", "M5", "M6", "M10", "M12", "M15", "M20", "M30",
                "H1", "H2", "H3", "H4", "H6", "H8", "H12", "D1", "W1", "MN1"}
ENTRADA = {"0": "in", "1": "out", "2": "inout", "3": "out_by", "in": "in", "out": "out", "in/out": "inout",
           "out by": "out_by", "entrada": "in", "salida": "out", "entrada/salida": "inout"}


def _datos(t: dict) -> Path:
    return Path(t["data_path"])


def _comun() -> Path:
    base = Path(os.environ.get("APPDATA") or Path.home())
    return base / "MetaQuotes" / "Terminal" / "Common" / "Files"


def corriendo(t: dict) -> bool:
    """¿Hay un terminal64.exe en ejecución con esta misma instalación? (el probador necesita el terminal cerrado)."""
    try:
        import psutil
    except ImportError:
        return False
    objetivo = os.path.normcase(str(Path(t["exe"])))
    for p in psutil.process_iter(["exe"]):
        try:
            if p.info.get("exe") and os.path.normcase(p.info["exe"]) == objetivo:
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False


def cerrar_terminal(t: dict, espera_s: int = 60) -> bool:
    """Cierra el terminal de forma ordenada (como pulsar la X; nunca forzado). Solo con permiso del usuario."""
    try:
        import psutil
    except ImportError:
        return False
    objetivo = os.path.normcase(str(Path(t["exe"])))
    pids = [p.pid for p in psutil.process_iter(["exe"])
            if p.info.get("exe") and os.path.normcase(p.info["exe"]) == objetivo]
    for pid in pids:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(pid)], capture_output=True)  # sin /F: cierre ordenado
        else:
            psutil.Process(pid).terminate()
    fin = time.time() + espera_s
    while time.time() < fin and corriendo(t):
        time.sleep(1)
    return not corriendo(t)


def desplegar(terminal_alias: str | None = None) -> dict:
    """Copia mql/ a la carpeta MQL5 del terminal (solo bajo .../QuantLab/, nunca toca lo demás)."""
    alias, t = terminal(terminal_alias)
    mql5 = _datos(t) / "MQL5"
    if not mql5.is_dir():
        raise MT5Error(f"No encuentro la carpeta MQL5 del terminal '{alias}' en {mql5}")
    copiados = 0
    for origen, destino in MAPA.items():
        src = MQL / origen
        if not src.is_dir():
            continue
        dst = mql5 / destino / "QuantLab"
        for f in src.rglob("*"):
            if f.is_file() and f.suffix.lower() in (".mq5", ".mqh", ".ex5", ".set"):
                target = dst / f.relative_to(src)
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists() or target.read_bytes() != f.read_bytes():
                    shutil.copy2(f, target)
                    copiados += 1
    return {"terminal": alias, "destino": str(mql5), "copiados": copiados}


def _leer_log(p: Path) -> str:
    raw = p.read_bytes() if p.exists() else b""
    for enc in ("utf-16", "utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return ""


def compilar(ruta_mql: str, terminal_alias: str | None = None) -> dict:
    """Compila un .mq5 de mql/ (ej. 'experts/QL_Ejemplo_Cruce.mq5') en el terminal elegido."""
    alias, t = terminal(terminal_alias)
    rel = Path(ruta_mql)
    if not (MQL / rel).is_file():
        raise FileNotFoundError(f"No existe mql/{ruta_mql}")
    desplegar(alias)
    carpeta = MAPA[rel.parts[0]]
    fuente = _datos(t) / "MQL5" / carpeta / "QuantLab" / Path(*rel.parts[1:])
    editor = Path(t["install_path"]) / "metaeditor64.exe"
    if not editor.exists():
        raise MT5Error(f"No encuentro MetaEditor en {editor}")
    log = _datos(t) / "QuantLab" / f"compilar-{rel.stem}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    ex5 = fuente.with_suffix(".ex5")
    antes = ex5.stat().st_mtime if ex5.exists() else 0
    cmd = [str(editor), f"/compile:{fuente}", f"/log:{log}"] + (["/portable"] if t.get("portable") else [])
    subprocess.run(cmd, capture_output=True, timeout=300)
    texto = _leer_log(log)
    m = re.findall(r"(\d+)\s+(?:error|errores|errors)", texto, flags=re.I)
    errores = int(m[-1]) if m else None
    ok = ex5.exists() and ex5.stat().st_mtime > antes and (errores in (None, 0))
    return {"ok": ok, "errores": errores, "ex5": str(ex5), "log": str(log),
            "detalle": "\n".join(l for l in texto.splitlines() if re.search(r"error|warning|advertencia", l, re.I))[-3000:]}


def lanzar(t: dict, ini: Path, timeout_s: int) -> None:
    """Lanza terminal64.exe con un .ini (probador o script de arranque) y espera a que se cierre."""
    subprocess.run([t["exe"], f"/config:{ini}"] + (["/portable"] if t.get("portable") else []), timeout=timeout_s)


def _utf16(p: Path, texto: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    # newline="": el texto ya trae \r\n; sin esto Windows escribe \r\r\n y MT5 deja un \r al final de cada
    # valor (QL_RunId, QL_Tag...), con lo que FileOpen falla con error 5004 (ADR-0032).
    p.write_text(texto, encoding="utf-16", newline="")


def _ini(t: dict, ea_rel: str, simbolo: str, periodo: str, modelo: int, desde: dt.date, hasta: dt.date,
         deposito: float, moneda: str, apalancamiento: int, set_name: str, reporte: str, optimizar: int = 0,
         criterio: int = 0, login: int | None = None, servidor: str | None = None) -> str:
    lineas = []
    if login and servidor:  # sin contraseña: el terminal usa la que tenga guardada
        lineas += ["[Common]", f"Login={login}", f"Server={servidor}", ""]
    lineas += ["[Tester]", f"Expert=QuantLab\\{ea_rel}", f"ExpertParameters={set_name}", f"Symbol={simbolo}",
               f"Period={periodo}", f"Model={modelo}", "ExecutionMode=0", f"Optimization={optimizar}",
               f"OptimizationCriterion={criterio}", f"FromDate={desde:%Y.%m.%d}", f"ToDate={hasta:%Y.%m.%d}",
               "ForwardMode=0", f"Deposit={int(deposito)}", f"Currency={moneda}", f"Leverage={apalancamiento}",
               "UseLocal=1", "UseRemote=0", "UseCloud=0", "Visual=0", f"Report={reporte}", "ReplaceReport=1",
               "ShutdownTerminal=1"]
    return "\r\n".join(lineas) + "\r\n"


def _set(parametros: dict, run_id: str) -> str:
    vals = {"QL_RunId": run_id, **parametros}
    lineas = []
    for k, v in vals.items():
        if isinstance(v, dict):  # optimización: {"valor", "desde", "paso", "hasta"}
            lineas.append(f"{k}={v['valor']}||{v['desde']}||{v['paso']}||{v['hasta']}||Y")
        else:
            lineas.append(f"{k}={'true' if v is True else 'false' if v is False else v}")
    return "\r\n".join(lineas) + "\r\n"


def leer_exportador(csv: Path) -> pd.DataFrame:
    """Operaciones escritas por mql/include/Exportador.mqh (independiente del idioma del terminal)."""
    # FILE_ANSI escribe en la página de códigos de Windows (cp1252 en sistemas en español/inglés)
    df = pd.read_csv(csv, encoding="cp1252", dtype={"simbolo": str, "comentario": str}, keep_default_na=False)
    df["tiempo"] = pd.to_datetime(df["tiempo"], format="%Y.%m.%d %H:%M:%S")
    df["entrada"] = df["entrada"].astype(str).map(ENTRADA).fillna("in")
    for c in ("volumen", "precio", "comision", "swap", "beneficio", "comision_fee"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    return df


_FECHA = re.compile(r"^\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}(:\d{2})?$")


def leer_reporte_html(p: Path) -> pd.DataFrame:
    """Alternativa (experimental): tabla de transacciones del reporte HTML del probador.
    Se identifica por forma, no por idioma: 13 columnas, fecha en la 1.ª y número de transacción en la 2.ª."""
    texto = _leer_log(p)
    filas = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", texto, flags=re.S | re.I):
        celdas = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S | re.I)]
        if len(celdas) == 13 and _FECHA.match(celdas[0]) and celdas[1].isdigit():
            filas.append(celdas)
    num = lambda s: float(s.replace(" ", "").replace("\xa0", "") or 0)  # noqa: E731
    ops = pd.DataFrame([{"ticket": int(f[1]), "tiempo": pd.to_datetime(f[0].replace(".", "-", 2)), "simbolo": f[2],
                         "tipo": f[3], "entrada": ENTRADA.get(f[4].lower(), "in"), "volumen": num(f[5]),
                         "precio": num(f[6]), "comision": num(f[8]), "swap": num(f[9]), "beneficio": num(f[10]),
                         "comision_fee": 0.0, "comentario": f[12]} for f in filas])
    return ops


def ejecutar(experimento: str, ea: str, d0: dt.date, d1: dt.date, temporalidad: str, simbolo: str,
             parametros: dict, alias: str, t: dict, cuenta: str | None = None, compilar_antes: bool = True,
             timeout_s: int = 7200, etiqueta: str = "", simbolo_tester: str | None = None) -> dict:
    """Corre el probador una vez y devuelve las operaciones. No consulta sellos ni registra nada:
    lo hacen `backtest` (corrida) y los diagnósticos (`qlcore.diagnosticos`). `simbolo_tester`
    permite correr sobre un símbolo personalizado (sensibilidad al spread)."""
    exp = ex.Experimento(experimento)
    gran = exp.params.get("granularidad", "M1")
    cfg = exp.params.get("cuenta_probador") or {}
    deposito, moneda, apal = float(cfg.get("deposito", 10000)), cfg.get("moneda", "USD"), int(cfg.get("apalancamiento", 100))
    if compilar_antes:
        c = compilar(ea, alias)
        if not c["ok"]:
            raise MT5Error(f"No compiló {ea} ({c['errores']} errores). Detalle:\n{c['detalle']}\nLog: {c['log']}")
    run_tag = f"{experimento}-{etiqueta + '-' if etiqueta else ''}{dt.datetime.now():%Y%m%d%H%M%S%f}"[:120]
    datos = _datos(t)
    set_name = f"QuantLab_{run_tag}.set"
    _utf16(datos / "MQL5" / "Profiles" / "Tester" / set_name, _set(parametros or {}, run_tag))
    reporte_rel = f"QuantLab\\reportes\\{run_tag}"
    (datos / "QuantLab" / "reportes").mkdir(parents=True, exist_ok=True)
    login = servidor = None
    if cuenta:
        from .secrets import mt5_account
        cred = mt5_account(cuenta)
        login, servidor = cred["login"], cred["server"]
    ea_rel = str(Path(*Path(ea).parts[1:]).with_suffix(".ex5")).replace("/", "\\")
    ini = datos / "QuantLab" / "ini" / f"{run_tag}.ini"
    _utf16(ini, _ini(t, ea_rel, simbolo_tester or simbolo, temporalidad, MODELO[gran], d0, d1, deposito, moneda, apal,
                     set_name, reporte_rel, login=login, servidor=servidor))
    csv = _comun() / "QuantLab" / f"{run_tag}.csv"
    inicio = time.time()
    cmd = [t["exe"], f"/config:{ini}"] + (["/portable"] if t.get("portable") else [])
    try:
        subprocess.run(cmd, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        raise MT5Error(f"El probador superó {timeout_s} s. Revisa el terminal '{alias}'.")
    reporte = next((p for p in (datos / "QuantLab" / "reportes").glob(f"{run_tag}.*")), None)
    if csv.exists() and csv.stat().st_mtime >= inicio - 5:
        ops, fuente_ops = leer_exportador(csv), "exportador"
    elif reporte:
        ops, fuente_ops = leer_reporte_html(reporte), "reporte-html (experimental)"
    else:
        raise MT5Error("El probador terminó sin reporte ni operaciones exportadas. Revisa el diario del probador "
                       f"en {datos / 'Tester' / 'logs'} y que el EA incluya Exportador.mqh.")
    if simbolo_tester and simbolo_tester != simbolo and "simbolo" in ops:
        ops["simbolo"] = ops["simbolo"].replace(simbolo_tester, simbolo)
    artef = {}
    destino = exp.dir / "artifacts" / "tester" / run_tag
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, ruta in (("reporte", reporte), ("ini", ini), ("operaciones_csv", csv if csv.exists() else None)):
        if ruta and Path(ruta).exists():
            shutil.copy2(ruta, destino / Path(ruta).name)
            artef[nombre] = destino / Path(ruta).name
    return {"operaciones": ops, "fuente": fuente_ops, "artefactos": artef, "run_tag": run_tag,
            "deposito": deposito, "granularidad": gran, "modelo": MODELO[gran]}


def preparar(experimento: str, desde, hasta, simbolo: str | None, terminal_alias: str | None,
             cerrar_si_abierto: bool) -> tuple:
    """Sellos, universo y terminal listos para correr el probador. Devuelve (exp, d0, d1, universo, simbolo,
    periodo, alias, t)."""
    exp = ex.Experimento(experimento)
    d0, d1 = ex._date(desde), ex._date(hasta)
    universo = exp.instrumentos or ([simbolo] if simbolo else [])
    if not universo:
        raise ValueError("El experimento no declara instrumentos en strategy.yaml.")
    simbolo = simbolo or universo[0]
    periodos = {ex.guardia(s, d0, d1, experimento, evaluar=True)["periodo"] for s in universo}
    if len(periodos) != 1:
        raise ex.SelloError(f"Las fechas {d0}→{d1} mezclan periodos {sorted(periodos)}: un backtest debe caer en uno solo.")
    periodo = periodos.pop()
    exp.exigir(periodo)
    alias, t = terminal(terminal_alias)
    if corriendo(t) and not (cerrar_si_abierto and cerrar_terminal(t)):
        raise MT5Error(f"El terminal '{alias}' está abierto y el probador necesita que esté cerrado. "
                       "Ciérralo, o pide al agente que lo cierre de forma ordenada (--cerrar-terminal).")
    return exp, d0, d1, universo, simbolo, periodo, alias, t


def backtest(experimento: str, ea: str, desde, hasta, temporalidad: str = "H1", simbolo: str | None = None,
             parametros: dict | None = None, terminal_alias: str | None = None, cuenta: str | None = None,
             compilar_antes: bool = True, timeout_s: int = 7200, cerrar_si_abierto: bool = False) -> dict:
    """Ejecuta un backtest dentro de un experimento y registra la corrida.

    `ea`: ruta en mql/ (ej. 'experts/QL_Ejemplo_Cruce.mq5'). `simbolo`: el del gráfico del probador
    (por defecto, el primer instrumento del universo; un EA multi-activo opera los demás desde ahí)."""
    if temporalidad not in PERIODOS_MT5:
        raise ValueError(f"Temporalidad no válida: {temporalidad}")
    exp, d0, d1, universo, simbolo, periodo, alias, t = preparar(experimento, desde, hasta, simbolo,
                                                                 terminal_alias, cerrar_si_abierto)
    r = ejecutar(experimento, ea, d0, d1, temporalidad, simbolo, parametros or {}, alias, t, cuenta,
                 compilar_antes, timeout_s)
    temporalidades = {s: temporalidad for s in universo}
    return results.registrar(
        experimento, periodo, d0, d1, r["operaciones"], parametros or {}, universo, temporalidades, r["granularidad"],
        "mt5-tester", r["deposito"],
        extra={"tester": {"terminal": alias, "ea": ea, "simbolo_grafico": simbolo, "modelo": r["modelo"],
                          "temporalidad": temporalidad, "operaciones_desde": r["fuente"],
                          "cuenta_tipo": (cuentas_meta().get(cuenta) or {}).get("tipo") if cuenta else None}},
        artefactos=r["artefactos"])


def leer_optimizacion(p: Path) -> pd.DataFrame:
    """Lee el reporte XML (SpreadsheetML) de una optimización: una fila por pasada."""
    texto = _leer_log(p)
    filas = []
    for row in re.findall(r"<Row[^>]*>(.*?)</Row>", texto, flags=re.S | re.I):
        filas.append([html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                      for c in re.findall(r"<Cell[^>]*>(.*?)</Cell>", row, flags=re.S | re.I)])
    if len(filas) < 2:
        return pd.DataFrame()
    cab, datos = filas[0], [f for f in filas[1:] if len(f) == len(filas[0])]
    df = pd.DataFrame(datos, columns=cab)
    for c in df.columns:
        conv = pd.to_numeric(df[c].str.replace(" ", "", regex=False), errors="coerce")
        if conv.notna().all():
            df[c] = conv
    return df


def optimizar(experimento: str, ea: str, desde, hasta, parametros: dict, temporalidad: str = "H1",
              simbolo: str | None = None, terminal_alias: str | None = None, genetico: bool = True,
              timeout_s: int = 6 * 3600, cerrar_si_abierto: bool = False) -> dict:
    """Optimización en el probador. **Solo en in-sample.** Cada pasada cuenta como prueba para el DSR.

    `parametros`: {nombre: valor fijo | {"valor","desde","paso","hasta"}}. Devuelve las pasadas
    (artefacto) y el número de pruebas añadido al experimento; no registra corrida (no hay una estrategia elegida)."""
    exp = ex.Experimento(experimento)
    d0, d1 = ex._date(desde), ex._date(hasta)
    universo = exp.instrumentos
    simbolo = simbolo or universo[0]
    for s in universo:
        if ex.guardia(s, d0, d1, experimento, evaluar=True)["periodo"] != "is":
            raise ex.SelloError("La optimización solo se permite dentro del in-sample (ADR-0016).")
    alias, t = terminal(terminal_alias)
    if corriendo(t) and not (cerrar_si_abierto and cerrar_terminal(t)):
        raise MT5Error(f"El terminal '{alias}' está abierto. Ciérralo o usa --cerrar-terminal.")
    c = compilar(ea, alias)
    if not c["ok"]:
        raise MT5Error(f"No compiló {ea}: {c['detalle']}")
    gran = exp.params.get("granularidad", "M1")
    cfg = exp.params.get("cuenta_probador") or {}
    run_tag = f"{experimento}-opt-{dt.datetime.now():%Y%m%d%H%M%S}"
    datos = _datos(t)
    set_name = f"QuantLab_{run_tag}.set"
    _utf16(datos / "MQL5" / "Profiles" / "Tester" / set_name, _set(parametros, run_tag))
    ea_rel = str(Path(*Path(ea).parts[1:]).with_suffix(".ex5")).replace("/", "\\")
    ini = datos / "QuantLab" / "ini" / f"{run_tag}.ini"
    _utf16(ini, _ini(t, ea_rel, simbolo, temporalidad, MODELO[gran], d0, d1, float(cfg.get("deposito", 10000)),
                     cfg.get("moneda", "USD"), int(cfg.get("apalancamiento", 100)), set_name,
                     f"QuantLab\\reportes\\{run_tag}", optimizar=2 if genetico else 1))
    lanzar(t, ini, timeout_s)
    xml = next((p for p in (datos / "QuantLab" / "reportes").glob(f"{run_tag}*.xml")), None)
    if not xml:
        raise MT5Error("La optimización terminó sin reporte XML. Revisa el diario del probador.")
    pasadas = leer_optimizacion(xml)
    destino = exp.dir / "artifacts" / "tester" / run_tag
    destino.mkdir(parents=True, exist_ok=True)
    pasadas.to_parquet(destino / "pasadas.parquet", index=False)
    shutil.copy2(xml, destino / xml.name)
    ex.sumar_pruebas(experimento, len(pasadas), f"optimización {run_tag}")
    return {"pasadas": int(len(pasadas)), "artefacto": str(destino / "pasadas.parquet"),
            "columnas": list(pasadas.columns)}
