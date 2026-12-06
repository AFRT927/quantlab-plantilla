"""CLI del entorno rag: `lab biblioteca ...` delega aquí (python -m qlrag.cli). Ver ADR-0028."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _out(obj, as_json: bool, texto=None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if as_json:
        print(json.dumps(obj, ensure_ascii=False, default=str))
    elif texto:
        texto(obj)
    else:
        print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def _txt_estado(e: dict) -> None:
    print(f"Perfil de extracción: {e['perfil']} — {e['perfil_texto']}")
    print(f"PDFs en la bandeja: {e['pdfs']} · pendientes: {len(e['pendientes'])}"
          + (f" · procesando ahora (proceso {e['procesando_pid']})" if e["procesando_pid"] else ""))
    pr = e.get("progreso")
    if pr and pr.get("total"):
        resto = pr.get("segundos_restantes")
        print(f"Ahora: {pr['libro']} · página {pr['hechas']} de {pr['total']}"
              + (f" · {pr['segundos_por_pagina']:.0f} s/página" if pr.get("segundos_por_pagina") else "")
              + (f" · faltan ~{resto / 3600:.1f} h para toda la bandeja" if resto else ""))
    for b in e["libros"]:
        estado = "listo" if b["completo"] else f"{b['hechas']}/{b['paginas']} páginas"
        print(f"  - {b['slug']}: {estado}" + (f" · {b['por_revisar']} página(s) por revisar" if b["por_revisar"] else ""))
    i, m = e["indice"], e["modelos"]
    print(f"Índice: {i['fragmentos']} fragmentos de {i['libros']} libro(s)"
          + (f" · faltan {len(i['faltan'])}" if i["faltan"] else ""))
    print(f"Modelos: {'listos' if m['completo'] else 'incompletos (ejecuta el instalador)'} · {m['tamano_gb']} GB · "
          f"dispositivo {e['dispositivo']}")


def _txt_buscar(rs: list) -> None:
    if not rs:
        print("Sin resultados.")
    for r in rs:
        print(f"\n{r['cita']}  {r['titulo']} — {r['seccion'] or ''}  (puntaje {r['puntaje']})")
        print(r["texto"][:900] + ("…" if len(r["texto"]) > 900 else ""))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="lab biblioteca")
    sub = p.add_subparsers(dest="accion", required=True)
    sub.add_parser("estado")
    pr = sub.add_parser("procesar"); pr.add_argument("--max-paginas", type=int)
    pr.add_argument("--sin-modelos", action="store_true", help="Solo la capa de texto del PDF (diagnóstico)")
    b = sub.add_parser("buscar"); b.add_argument("pregunta"); b.add_argument("-k", type=int, default=5)
    b.add_argument("--libro")
    pg = sub.add_parser("pagina"); pg.add_argument("libro"); pg.add_argument("numero", type=int)
    sub.add_parser("libros")
    rv = sub.add_parser("revisar"); rv.add_argument("--libro")
    c = sub.add_parser("comparar"); c.add_argument("pdf", nargs="*"); c.add_argument("--paginas", type=int, default=10)
    c.add_argument("--perfiles", help="Separados por coma (por defecto, todos)")
    c.add_argument("--no-abrir", action="store_true")
    cf = sub.add_parser("configurar"); cf.add_argument("--perfil", required=True, choices=["rapida", "formulas", "completa"])
    m = sub.add_parser("modelos"); m.add_argument("--descargar", action="store_true")
    rp = sub.add_parser("reprocesar"); rp.add_argument("libro")
    sub.add_parser("indexar")
    ev = sub.add_parser("evaluar"); ev.add_argument("-k", type=int, default=5)
    sub.add_parser("vigilar")
    sub.add_parser("prueba-humo")
    for x in sub.choices.values():
        x.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    js = getattr(a, "json", False)

    from . import biblioteca as bib, extraccion as ex, indice, modelos
    try:
        if a.accion == "estado":
            _out(bib.estado(), js, _txt_estado)
        elif a.accion == "procesar":
            _out(bib.procesar_pendientes(max_paginas=a.max_paginas, usar_docling=not a.sin_modelos), js)
        elif a.accion == "buscar":
            _out(indice.buscar(a.pregunta, a.k, a.libro), js, _txt_buscar)
        elif a.accion == "pagina":
            textos = ex.paginas_de(ex.PROCESADO / indice._seguro(a.libro))
            if a.numero not in textos:
                raise KeyError(f"{a.libro} no tiene la página {a.numero} procesada")
            _out({"libro": a.libro, "pagina": a.numero, "texto": textos[a.numero],
                  "cita": f"([[{a.libro}]], p. {a.numero})"}, js, lambda r: print(r["texto"]))
        elif a.accion == "libros":
            _out(ex.libros(), js)
        elif a.accion == "revisar":
            _out(bib.por_revisar(a.libro), js)
        elif a.accion == "comparar":
            from .comparar import comparar
            ruta = comparar([Path(x) for x in a.pdf] or None, a.paginas,
                            a.perfiles.split(",") if a.perfiles else None, abrir=not a.no_abrir)
            _out({"informe": str(ruta)}, js, lambda r: print(f"Informe: {r['informe']}"))
        elif a.accion == "configurar":
            from .config import guardar
            _out(guardar(perfil=a.perfil), js, lambda c: print(
                f"Perfil '{c['perfil']}' guardado en config/biblioteca.yaml. Los libros se reprocesarán "
                "con este perfil en segundo plano."))
        elif a.accion == "modelos":
            if not a.descargar:
                _out(modelos.estado(), js)
            else:
                try:
                    r = modelos.descargar()
                except Exception as e:  # noqa: BLE001 - red caída, disco lleno...: mensaje legible
                    print(f"[error] no se pudieron descargar los modelos ({type(e).__name__}: {str(e)[:300]}). "
                          "Se reintentará en la próxima instalación; lo ya descargado se conserva.", file=sys.stderr)
                    return 1
                _out(r, js, lambda r: print(
                    f"  [ok] modelos: {r['verificados']} verificados, {len(r['fijados_ahora'])} fijados ahora"
                    + (f"; con problemas: {', '.join(r['con_problemas'])}" if r["con_problemas"] else "")
                    + ("\n  Sube config/modelos.lock.yaml con un commit para que otros PCs usen estas versiones."
                       if r["fijados_ahora"] else "")))
                return 1 if r["con_problemas"] else 0
        elif a.accion == "reprocesar":
            _out(bib.reprocesar(a.libro), js)
        elif a.accion == "indexar":
            with bib.Cerrojo():
                _out(indice.actualizar(), js)
        elif a.accion == "evaluar":
            _out(bib.evaluar(a.k), js)
        elif a.accion == "vigilar":
            from .vigilante import main as vig
            return vig()
        elif a.accion == "prueba-humo":
            from .humo import prueba_humo
            return prueba_humo()
    except bib.Ocupado as e:
        print(f"[ocupado] {e}", file=sys.stderr)
        return 2
    except (FileNotFoundError, ValueError, KeyError, RuntimeError) as e:
        print(f"[error] {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
