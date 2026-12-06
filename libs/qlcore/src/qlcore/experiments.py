"""Experimentos: periodos pre-registrados, sellado, autorizaciones y usos (ADR-0015, ADR-0016, ADR-0024).

Archivos por experimento (`experiments/<id>/`, versionados):
    params.yaml          periodos, granularidad, presupuestos, costos (pre-registro; inmutable tras su commit)
    strategy.yaml        estrategia y universo (instrumentos, temporalidades, papel)
    autorizaciones.yaml  autorizaciones del usuario para out-of-sample y hold-out (solo vía app o `lab exp autorizar`)
    usos.yaml            cada evaluación en out-of-sample u hold-out (lo escribe el laboratorio)

Reglas que este módulo hace cumplir con código (no solo con texto):
- Los datos del hold-out de un experimento quedan **sellados para todo el laboratorio** en sus
  instrumentos hasta que ese experimento lo abre; después quedan "gastados" (se permiten con aviso).
- Out-of-sample (ADR-0030): **el primer uso no necesita autorización y es obligatorio** (el OOS nunca
  queda virgen: la puerta de salida lo exige). Cada uso adicional exige que el usuario insista
  (`lab exp autorizar <id> oos --nota "motivo"`), con tope de 3 usos. Si otro experimento ya evaluó ese
  OOS en los mismos instrumentos, ya no es virgen: también el primer uso exige autorización.
- Hold-out: una única autorización y un único uso.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from .paths import EXPERIMENTS

PERIODOS = ("in_sample", "out_of_sample", "holdout")
CORTO = {"in_sample": "is", "out_of_sample": "oos", "holdout": "holdout"}
OOS_TOPE_MAXIMO = 3
SLUG = re.compile(r"^\d{8}-[a-z0-9]+(-[a-z0-9]+)*$")


class SelloError(PermissionError):
    """Se intentó usar datos de un periodo sellado o sin autorización."""


def _read(p: Path, default):
    if not p.exists():
        return default
    return yaml.safe_load(p.read_text(encoding="utf-8")) or default


def _write(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def _date(v) -> dt.date:
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    return dt.date.fromisoformat(str(v))


@dataclass(frozen=True)
class Ventana:
    desde: dt.date
    hasta: dt.date  # inclusive

    def solapa(self, desde: dt.date, hasta: dt.date) -> bool:
        return not (hasta < self.desde or desde > self.hasta)


class Experimento:
    def __init__(self, exp_id: str):
        self.id = exp_id
        self.dir = EXPERIMENTS / exp_id
        if not (self.dir / "params.yaml").exists():
            raise FileNotFoundError(f"No existe el experimento '{exp_id}' (falta experiments/{exp_id}/params.yaml)")
        self.params = _read(self.dir / "params.yaml", {})
        self.strategy = _read(self.dir / "strategy.yaml", {})

    # ---------------- definición
    @property
    def estrategia(self) -> str:
        return self.strategy.get("estrategia") or self.params.get("estrategia") or self.id

    @property
    def instrumentos(self) -> list[str]:
        uni = self.strategy.get("universo") or []
        return sorted({u["instrumento"] for u in uni if isinstance(u, dict) and u.get("instrumento")})

    def ventana(self, periodo: str) -> Ventana:
        p = (self.params.get("periodos") or {}).get(periodo)
        if not p:
            raise ValueError(f"{self.id}: el pre-registro no define el periodo '{periodo}'")
        return Ventana(_date(p["desde"]), _date(p["hasta"]))

    def ventanas(self) -> dict[str, Ventana]:
        return {k: self.ventana(k) for k in PERIODOS}

    @property
    def oos_tope(self) -> int:
        pres = self.params.get("presupuesto") or {}
        return max(1, min(int(pres.get("oos_tope", OOS_TOPE_MAXIMO)), OOS_TOPE_MAXIMO))

    def oos_ajeno(self) -> list[str]:
        """Otros experimentos que ya evaluaron un OOS que se solapa con el propio en algún instrumento común."""
        if not (self.params.get("periodos") or {}).get("out_of_sample"):
            return []
        mio = self.ventana("out_of_sample")
        out = []
        for eid in listar():
            if eid == self.id:
                continue
            try:
                otro = Experimento(eid)
                if not set(otro.instrumentos) & set(self.instrumentos) or otro.contar("oos")[1] == 0:
                    continue
                w = otro.ventana("out_of_sample")
            except (ValueError, KeyError, FileNotFoundError):
                continue
            if w.solapa(mio.desde, mio.hasta):
                out.append(eid)
        return out

    def oos_permitidos(self) -> int:
        """Usos de OOS permitidos hasta ahora: 1 libre (si el OOS es virgen) + cada insistencia del usuario."""
        aut, _ = self.contar("oos")
        libre = 0 if self.oos_ajeno() else 1
        return min(self.oos_tope, libre + aut)

    # ---------------- autorizaciones y usos
    def autorizaciones(self) -> list[dict]:
        return _read(self.dir / "autorizaciones.yaml", {}).get("autorizaciones", [])

    def usos(self) -> list[dict]:
        return _read(self.dir / "usos.yaml", {}).get("usos", [])

    def contar(self, tipo: str) -> tuple[int, int]:
        """(autorizaciones, usos) para 'oos' u 'holdout'."""
        return (sum(1 for a in self.autorizaciones() if a["tipo"] == tipo),
                sum(1 for u in self.usos() if u["tipo"] == tipo))

    def holdout_abierto(self) -> bool:
        return self.contar("holdout")[1] > 0

    def autorizar(self, tipo: str, nota: str = "") -> dict:
        """Solo debe invocarse por acción explícita del usuario (app o `lab exp autorizar`)."""
        if tipo not in ("oos", "holdout"):
            raise ValueError("El tipo debe ser 'oos' u 'holdout'.")
        aut, usos = self.contar(tipo)
        if tipo == "oos":
            if self.oos_permitidos() > usos:
                raise ValueError(f"{self.id}: todavía queda una evaluación de out-of-sample disponible sin "
                                 "autorización; la autorización solo se usa para insistir en un uso adicional.")
            if self.oos_permitidos() >= self.oos_tope:
                raise SelloError(f"{self.id}: tope de usos del out-of-sample alcanzado ({usos}/{self.oos_tope}).")
            if not nota.strip():
                raise ValueError("Para insistir en otro uso del out-of-sample hay que anotar el motivo (--nota).")
        if tipo == "holdout" and aut >= 1:
            raise SelloError(f"{self.id}: el hold-out ya fue autorizado; se usa una sola vez.")
        data = _read(self.dir / "autorizaciones.yaml", {})
        entry = {"tipo": tipo, "fecha": dt.datetime.now().isoformat(timespec="seconds"), "nota": nota}
        data.setdefault("autorizaciones", []).append(entry)
        _write(self.dir / "autorizaciones.yaml", data)
        return entry

    def registrar_uso(self, tipo: str, run_id: str) -> None:
        self.exigir(tipo)
        data = _read(self.dir / "usos.yaml", {})
        data.setdefault("usos", []).append(
            {"tipo": tipo, "run_id": run_id, "fecha": dt.datetime.now().isoformat(timespec="seconds")})
        _write(self.dir / "usos.yaml", data)

    def exigir(self, tipo: str) -> None:
        """Lanza SelloError si no queda una autorización disponible para evaluar en ese periodo."""
        if tipo == "is":
            return
        aut, usos = self.contar(tipo)
        if tipo == "oos":
            if usos < self.oos_permitidos():
                return
            if usos >= self.oos_tope:
                raise SelloError(f"{self.id}: el out-of-sample ya se usó {usos} veces (tope {self.oos_tope}).")
            ajenos = self.oos_ajeno()
            motivo = (f"ese out-of-sample ya lo evaluaron {', '.join(ajenos)} en los mismos instrumentos, "
                      "así que no es virgen" if ajenos and usos == 0 else "ya se usó")
            raise SelloError(f"{self.id}: {motivo}. Otro uso solo si el usuario insiste: lo autoriza en el "
                             f"explorador de resultados o con `lab exp autorizar {self.id} oos --nota \"motivo\"`.")
        nombre = "hold-out"
        if aut == 0:
            raise SelloError(f"{self.id}: el {nombre} no está autorizado. Lo autoriza el usuario en el "
                             f"explorador de resultados o con `lab exp autorizar {self.id} {tipo}`.")
        if usos >= aut:
            raise SelloError(f"{self.id}: el hold-out ya se usó: no se repite (ADR-0015).")

    def estado(self) -> dict:
        v = self.ventanas() if (self.params.get("periodos")) else {}
        aut_o, uso_o = self.contar("oos")
        aut_h, uso_h = self.contar("holdout")
        return {"id": self.id, "estrategia": self.estrategia, "instrumentos": self.instrumentos,
                "granularidad": self.params.get("granularidad"),
                "periodos": {k: {"desde": str(w.desde), "hasta": str(w.hasta)} for k, w in v.items()},
                "oos": {"usos": uso_o, "insistencias": aut_o, "tope": self.oos_tope,
                        "disponibles": max(0, self.oos_permitidos() - uso_o) if v else 0,
                        "ya_usado_por": self.oos_ajeno() if v else [], "pendiente": uso_o == 0},
                "holdout": {"autorizaciones": aut_h, "usos": uso_h, "abierto": uso_h > 0}}


def sumar_pruebas(exp_id: str, n: int, motivo: str) -> None:
    """Pruebas que no generan corrida (pasadas de optimización): cuentan para el DSR (ADR-0016)."""
    p = EXPERIMENTS / exp_id / "pruebas_extra.yaml"
    data = _read(p, {})
    data.setdefault("lotes", []).append({"pruebas": int(n), "motivo": motivo,
                                         "fecha": dt.datetime.now().isoformat(timespec="seconds")})
    _write(p, data)


def pruebas_extra(exp_id: str) -> int:
    return sum(l["pruebas"] for l in _read(EXPERIMENTS / exp_id / "pruebas_extra.yaml", {}).get("lotes", []))


def listar() -> list[str]:
    if not EXPERIMENTS.is_dir():
        return []
    return sorted(p.name for p in EXPERIMENTS.iterdir() if (p / "params.yaml").exists())


def clasificar(exp: Experimento, desde: dt.date, hasta: dt.date) -> str:
    """Periodo más restrictivo que toca el rango: 'holdout' > 'oos' > 'is'."""
    w = exp.ventanas()
    if w["holdout"].solapa(desde, hasta):
        return "holdout"
    if w["out_of_sample"].solapa(desde, hasta):
        return "oos"
    return "is"


def guardia(instrumento: str, desde, hasta, experimento: str | None = None, evaluar: bool = False) -> dict:
    """Comprueba que un rango de datos pueda leerse o evaluarse. Lanza SelloError si no.

    Devuelve {'periodo': 'is'|'oos'|'holdout'|'libre', 'avisos': [...]}.
    - Hold-out de OTRO experimento, aún sellado, en el mismo instrumento -> bloqueado.
    - Hold-out ya gastado de otro experimento -> permitido con aviso.
    - Periodo propio: el rango debe caer entero en un solo periodo; 'oos'/'holdout' exigen un uso disponible.
    - `evaluar=False` (lectura de datos, p. ej. un notebook): el out-of-sample no se puede mirar antes de su
      evaluación registrada (ADR-0030); después de usarlo, se puede releer con aviso.
    """
    d0, d1 = _date(desde), _date(hasta)
    avisos: list[str] = []
    for eid in listar():
        if eid == experimento:
            continue
        try:
            otro = Experimento(eid)
            if instrumento not in otro.instrumentos or not (otro.params.get("periodos") or {}).get("holdout"):
                continue
            h = otro.ventana("holdout")
        except (ValueError, KeyError, FileNotFoundError):
            continue
        if h.solapa(d0, d1):
            if otro.holdout_abierto():
                avisos.append(f"{instrumento} {h.desde}→{h.hasta} es el hold-out ya gastado de {eid}: "
                              "no es un periodo virgen (ADR-0015).")
            else:
                raise SelloError(f"{instrumento} {d0}→{d1} toca el hold-out SELLADO del experimento {eid} "
                                 f"({h.desde}→{h.hasta}). Elige otras fechas o espera a que ese experimento lo abra.")
    if experimento is None:
        return {"periodo": "libre", "avisos": avisos}
    exp = Experimento(experimento)
    periodo = clasificar(exp, d0, d1)
    w = exp.ventana({"is": "in_sample", "oos": "out_of_sample", "holdout": "holdout"}[periodo])
    if (periodo != "is" and not (w.desde <= d0 and d1 <= w.hasta)) or \
            (periodo == "is" and exp.ventana("out_of_sample").desde <= d1):
        raise SelloError(f"{d0}→{d1} mezcla periodos de {experimento}: cada evaluación o lectura debe caer "
                         f"entera en el in-sample, el out-of-sample o el hold-out.")
    if periodo == "oos" and not evaluar:
        if exp.contar("oos")[1] == 0:
            raise SelloError(f"{experimento}: el out-of-sample no se mira antes de su evaluación registrada "
                             "(un backtest del diseño cerrado). Así sigue virgen hasta ese momento (ADR-0030).")
        avisos.append(f"{experimento}: releer el out-of-sample ya evaluado no es una prueba nueva; "
                      "no ajustes el diseño con lo que veas aquí.")
        return {"periodo": periodo, "avisos": avisos}
    exp.exigir(periodo)
    return {"periodo": periodo, "avisos": avisos}


def nuevo(slug: str, estrategia: str, instrumentos: list[str], temporalidades: list[str], granularidad: str,
          periodos: dict[str, tuple[str, str]], hipotesis: str = "", variantes: int = 20, oos_tope: int = OOS_TOPE_MAXIMO,
          deposito: float = 10000, moneda: str = "USD", apalancamiento: int = 100) -> Path:
    """Crea el esqueleto de un experimento pre-registrado. Valida el orden y no solapamiento de periodos."""
    hoy = dt.date.today().strftime("%Y%m%d")
    exp_id = slug if SLUG.match(slug) else f"{hoy}-{slug}"
    if not SLUG.match(exp_id):
        raise ValueError("Nombre inválido: minúsculas, números y guiones (ej. rsi2-eurusd).")
    if granularidad not in ("tick", "M1"):
        raise ValueError("La granularidad debe ser 'tick' o 'M1' (ADR-0018).")
    ws = {k: Ventana(_date(periodos[k][0]), _date(periodos[k][1])) for k in PERIODOS}
    orden = [ws[k] for k in PERIODOS]
    for w in orden:
        if w.desde > w.hasta:
            raise ValueError("Cada periodo debe empezar antes de terminar.")
    for a, b in zip(orden, orden[1:]):
        if not a.hasta < b.desde:
            raise ValueError("Los periodos deben ir en orden (in-sample < out-of-sample < hold-out) sin solaparse.")
    d = EXPERIMENTS / exp_id
    if d.exists():
        raise FileExistsError(f"Ya existe experiments/{exp_id}")
    _write(d / "params.yaml", {
        "id": exp_id, "estrategia": estrategia, "granularidad": granularidad,
        "periodos": {k: {"desde": str(w.desde), "hasta": str(w.hasta)} for k, w in ws.items()},
        "presupuesto": {"variantes": variantes, "oos_usos": 1, "oos_tope": max(1, min(oos_tope, OOS_TOPE_MAXIMO))},
        "costos": {"modelo": "broker", "nota": "spread real del probador; comisión y swap del símbolo"},
        "cuenta_probador": {"deposito": deposito, "moneda": moneda, "apalancamiento": apalancamiento},
    })
    _write(d / "strategy.yaml", {
        "estrategia": estrategia,
        "universo": [{"instrumento": i, "temporalidades": temporalidades, "papel": "operado"} for i in instrumentos],
    })
    (d / "preregistro.md").write_text(
        f"# Pre-registro {exp_id}\n\n- **Hipótesis**: {hipotesis or '(completar antes del commit)'}\n"
        f"- **Estrategia**: {estrategia}\n- **Universo**: {', '.join(instrumentos)} · {', '.join(temporalidades)}\n"
        f"- **Granularidad**: {granularidad}\n" + "".join(
            f"- **{k}**: {w.desde} → {w.hasta}\n" for k, w in ws.items()) +
        "\nEste archivo y `params.yaml` no se editan después del commit de pre-registro.\n", encoding="utf-8")
    (d / "runs").mkdir(exist_ok=True)
    return d
