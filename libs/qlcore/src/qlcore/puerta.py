"""Puerta de salida de un experimento (ADR-0017, ADR-0030; REQ-30), aplicada por código.

`cerrar(id, resultado)` verifica y deja `experiments/<id>/cierre.yaml`:
- **Siempre**: el out-of-sample se evaluó al menos una vez (nunca queda virgen).
- **Para `apoya`**, además: prueba de truncamiento superada con la misma EA y parámetros evaluados en el
  out-of-sample; lista "Control de sesgos" completa con evidencia en la página del experimento;
  revisión crítica independiente superada; hold-out usado una vez.
  Si falta algo, el resultado queda como máximo en `inconcluso`, con los motivos anotados.
"""
from __future__ import annotations

import datetime as dt
import re

import yaml

from . import diagnosticos as dg
from . import experiments as ex
from .paths import WIKI
from .results import _commit, corridas

RESULTADOS = ("apoya", "rechaza", "inconcluso")
ESTADOS_OK = {"✅", "ok", "superado", "superada", "cumple", "cumplido", "no aplica", "n/a", "na", "sí", "si"}


def _pagina(exp_id: str):
    for nombre in (f"exp-{exp_id}.md", f"{exp_id}.md"):
        p = WIKI / "experimentos" / nombre
        if p.is_file():
            return p
    return None


def _frontmatter(texto: str) -> dict:
    if texto.startswith("---"):
        try:
            return yaml.safe_load(texto.split("---", 2)[1]) or {}
        except yaml.YAMLError:
            return {}
    return {}


def lista_sesgos(exp_id: str) -> dict:
    """Lee la tabla "Control de sesgos" de la página del experimento."""
    p = _pagina(exp_id)
    if not p:
        return {"pagina": None, "filas": [], "incompletas": ["no existe la página del experimento en la wiki"]}
    texto = p.read_text(encoding="utf-8")
    m = re.search(r"^## Control de sesgos\s*$(.*?)(?=^## |\Z)", texto, flags=re.M | re.S)
    filas, incompletas = [], []
    for linea in (m.group(1).splitlines() if m else []):
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if len(celdas) < 3 or celdas[0] in ("Control", "") or set(celdas[0]) <= set("-: "):
            continue
        control, evidencia, estado = celdas[0], celdas[1], celdas[2]
        ok = bool(evidencia) and estado.lower().strip("* ") in ESTADOS_OK
        filas.append({"control": control, "evidencia": evidencia, "estado": estado, "ok": ok})
        if not ok:
            incompletas.append(control)
    if not filas:
        incompletas.append("la página no tiene la tabla 'Control de sesgos'")
    return {"pagina": p.relative_to(WIKI).as_posix(), "filas": filas, "incompletas": incompletas,
            "frontmatter": _frontmatter(texto)}


def verificar(exp_id: str) -> dict:
    exp = ex.Experimento(exp_id)
    st = exp.estado()
    runs = corridas(exp_id)
    oos = [r for r in runs if r.get("periodo") == "oos"]
    ultimo_oos = oos[-1] if oos else None
    trunc = [d for d in dg.listar(exp_id, "truncamiento") if d.get("aprobado")]
    if ultimo_oos:
        ea = (ultimo_oos.get("tester") or {}).get("ea")
        trunc = [d for d in trunc if d.get("ea") == ea and d.get("parametros") == ultimo_oos.get("parametros")]
    lista = lista_sesgos(exp_id)
    revision = str((lista.get("frontmatter") or {}).get("revision_critica", "")).lower()
    spread = dg.listar(exp_id, "spread")
    return {
        "oos_evaluado": st["oos"]["usos"] >= 1,
        "truncamiento": bool(trunc),
        "lista_sesgos": not lista["incompletas"],
        "lista_incompleta": lista["incompletas"],
        "revision_critica": revision == "superada",
        "holdout_usado": st["holdout"]["usos"] == 1,
        "sensibilidad_spread": bool(spread),
        "factor_quiebre_spread": spread[-1].get("factor_quiebre") if spread else None,
    }


def cerrar(exp_id: str, resultado: str, resumen: str = "") -> dict:
    if resultado not in RESULTADOS:
        raise ValueError(f"El resultado debe ser uno de: {', '.join(RESULTADOS)}")
    exp = ex.Experimento(exp_id)
    v = verificar(exp_id)
    if not v["oos_evaluado"]:
        raise ex.SelloError(f"{exp_id}: el out-of-sample nunca queda virgen. Evalúa la variante elegida una vez en "
                            "el out-of-sample antes de cerrar el experimento (ADR-0030).")
    motivos = []
    final = resultado
    if resultado == "apoya":
        faltan = {"truncamiento": "prueba de truncamiento superada con la EA y los parámetros evaluados en el OOS",
                  "lista_sesgos": "lista 'Control de sesgos' completa con evidencia",
                  "revision_critica": "revisión crítica independiente superada (revision_critica: superada)",
                  "holdout_usado": "hold-out evaluado una vez"}
        motivos = [texto for k, texto in faltan.items() if not v[k]]
        if motivos:
            final = "inconcluso"
    data = {"experimento": exp_id, "resultado_pedido": resultado, "resultado": final,
            "fecha": dt.datetime.now().isoformat(timespec="seconds"), "commit": _commit(),
            "resumen": resumen, "verificaciones": v, "faltaba_para_apoya": motivos}
    (exp.dir / "cierre.yaml").write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return data
