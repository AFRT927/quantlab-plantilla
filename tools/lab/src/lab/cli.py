"""Punto de entrada: lab <comando>."""
from __future__ import annotations

import argparse
import json
import sys

# Mensajes de argparse en español (argparse busca la función `_` en tiempo de ejecución).
_ES = {
    "usage: ": "uso: ",
    "positional arguments": "argumentos",
    "options": "opciones",
    "show this help message and exit": "muestra esta ayuda y sale",
    "the following arguments are required: %s": "faltan estos datos: %s",
    "invalid choice: %(value)r (choose from %(choices)s)": "opción no válida: %(value)r (elige entre: %(choices)s)",
    "unrecognized arguments: %s": "no reconozco: %s",
    "%(prog)s: error: %(message)s\n": "%(prog)s: error: %(message)s\n"
                                     "Escribe 'lab' sin nada más para ver la ayuda con ejemplos.\n",
    "expected one argument": "falta un valor",
    "argument %(argument_name)s: %(message)s": "%(message)s",
}
argparse._ = lambda s: _ES.get(s, s)  # noqa: E731

AYUDA = """\
QuantLab — herramienta de administración

Lo habitual es pedirle las cosas a Claude Code o usar la app de administración
(acceso directo "QuantLab - Administración", o: lab admin). Estos son los comandos:

  Día a día
    lab admin                         Abre la app de administración
    lab doctor                        Diagnóstico completo del laboratorio
    lab jupyter                       Abre Jupyter (añade --classic para la interfaz clásica)
    lab run <app>  /  lab stop <app>  Abre o detiene una app de Streamlit
    lab obsidian abrir                Abre la wiki en Obsidian

  Credenciales de MetaTrader 5 (cifradas; nunca se muestran)
    lab secrets set-mt5 <nombre>      Agrega o actualiza una cuenta (ej.: lab secrets set-mt5 icm-demo)
    lab secrets set-tipo <nombre> demo|real
    lab secrets remove <nombre>       Elimina una cuenta
    lab secrets list                  Lista las cuentas
    lab secrets rotate                Cambia la llave de cifrado (respáldala después)

  MetaTrader 5, datos y experimentos (Fase 3; lo habitual es pedírselo a Claude)
    lab mt5 info                      Servidor, tipo de cuenta y build del terminal
    lab mt5 prueba-humo               Prueba de toda la cadena con el EA de ejemplo
    lab datos historia EURUSD         Cuánta historia de ticks y M1 ofrece el servidor
    lab datos bajar EURUSD M1 2024-01-01 2024-06-30
    lab exp listar | estado <id> | corridas [<id>] | wiki
    lab exp autorizar <id> oos|holdout   (decisión del investigador; pide confirmación)
    lab mt5 backtest <experimento> experts/<EA>.mq5 <desde> <hasta> [--temporalidad H1]

  Biblioteca de PDFs (Fase 4; deja el PDF en vault\\raw\\libros y se procesa solo)
    lab biblioteca estado             Libros, pendientes, índice y modelos
    lab biblioteca buscar "pregunta"  Búsqueda citada (libro, página)
    lab biblioteca comparar           Compara los perfiles de extracción con tus PDFs (informe)
    lab biblioteca configurar --perfil rapida|formulas|completa
    lab biblioteca revisar            Páginas cuya extracción conviene revisar
    lab biblioteca prueba-humo        Prueba de toda la cadena con un PDF de prueba

  Mantenimiento
    lab info disco  /  lab info memoria   Consumo de disco y de memoria
    lab hardware                      Perfil del PC y requisitos mínimos
    lab backup create | list | restore <archivo> | set-dest <carpeta>
    lab migrate [--list]              Migraciones pendientes
    lab terminals detect | list | mark <terminal> demo|real
    lab sync                          Reorganiza entornos, apps y notebooks
    lab wiki check                    Revisa la integridad de la wiki
    lab test                          Pruebas automáticas (MetaTrader y modelos simulados)

  Instalar, actualizar o reparar: doble clic en QuantLab-Setup.cmd

Ayuda de un comando: lab <comando> --help
"""


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(AYUDA)
        return
    if argv[0] in ("datos", "exp", "mt5", "mcp"):
        from .envs import run_core
        sys.exit(run_core(argv))
    if argv[0] in ("biblioteca", "mcp-biblioteca"):
        from .envs import run_rag
        sys.exit(run_rag(argv))
    if argv[0] == "test":
        from .envs import run_tests
        sys.exit(run_tests(argv[1:]))
    from . import (agent, backup, doctor, envs, hardware, importer, info, migrate, obsidian,
                   secrets, setup, terminals, wiki)
    from .common import emit_json

    p = argparse.ArgumentParser(prog="lab", description="Administración de QuantLab")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="comando")

    pd = sub.add_parser("doctor", help="Diagnóstico completo")
    pd.add_argument("--brief", action="store_true", help="Solo problemas")
    pd.add_argument("--json", action="store_true", help="Salida JSON (app de administración)")
    pu = sub.add_parser("setup", help="Converger todo al estado deseado (lo usa el instalador)")
    pu.add_argument("--repair", action="store_true", help="Reconstruir entornos desde cero")
    pu.add_argument("--non-interactive", action="store_true", help="Sin preguntas")
    sub.add_parser("sync", help="Crear/actualizar entornos, apps y notebooks")
    sub.add_parser("admin", help="Abrir la app de administración")

    pn = sub.add_parser("new", help="Crear app o notebook")
    pn.add_argument("kind", choices=["app", "notebook"])
    pn.add_argument("name")

    pr = sub.add_parser("run", help="Ejecutar una app Streamlit")
    pr.add_argument("app")
    pr.add_argument("--background", action="store_true", help="Dejarla corriendo (la usa el agente)")
    pst = sub.add_parser("stop", help="Detener una app lanzada en segundo plano")
    pst.add_argument("app")

    pi = sub.add_parser("import", help="Integrar notebook, app Streamlit o código MQL5 externo")
    pi.add_argument("path")
    pi.add_argument("--name", help="Nombre en el laboratorio")
    pi.add_argument("--origin", help="URL o descripción de la procedencia")

    ppl = sub.add_parser("plantilla", help="Copia limpia de la tecnología del laboratorio, sin contenido")
    ppl.add_argument("destino", help="Carpeta nueva (fuera del laboratorio), p. ej. ..\\quantlab-nuevo")
    pdx = sub.add_parser("docs", help="Regenerar los documentos en texto plano desde el markdown")
    pdx.add_argument("accion", choices=["txt"])
    pw = sub.add_parser("wiki", help="Operaciones mecánicas seguras sobre la wiki")
    pw.add_argument("action", choices=["check", "citas", "backlinks", "rename", "archive"])
    pw.add_argument("page", nargs="?")
    pw.add_argument("new", nargs="?")

    pj = sub.add_parser("jupyter", help="Abrir el Jupyter de QuantLab")
    pj.add_argument("--classic", action="store_true", help="Interfaz clásica de Jupyter Notebook")

    pt = sub.add_parser("terminals", help="Terminales MT5")
    pt.add_argument("action", choices=["detect", "list", "mark"])
    pt.add_argument("alias", nargs="?")
    pt.add_argument("tipo", nargs="?", choices=["demo", "real"])
    pt.add_argument("--json", action="store_true")

    ps = sub.add_parser("secrets", help="Credenciales cifradas")
    ps.add_argument("action", choices=["init", "set-mt5", "set-tipo", "remove", "rotate", "list"])
    ps.add_argument("alias", nargs="?")
    ps.add_argument("tipo_pos", nargs="?", choices=["demo", "real"], metavar="tipo")
    ps.add_argument("--tipo", choices=["demo", "real"], help="Para set-mt5: demo o real")
    ps.add_argument("--stdin", action="store_true", help="Para set-mt5: leer los datos en JSON desde la entrada estándar")
    ps.add_argument("--json", action="store_true")

    pa = sub.add_parser("agent", help="Adaptadores del agente de IA (ADR-0009)")
    pa.add_argument("action", choices=["sync", "check", "usar", "estado"])
    pa.add_argument("proveedor", nargs="?", help="Para 'usar': proveedor (hoy solo claude)")
    pa.add_argument("--json", action="store_true")

    pinf = sub.add_parser("info", help="Consumo de disco o memoria")
    pinf.add_argument("que", choices=["disco", "memoria"])
    pinf.add_argument("--json", action="store_true")

    ph = sub.add_parser("hardware", help="Perfil del PC y requisitos mínimos")
    ph.add_argument("--json", action="store_true")

    pm = sub.add_parser("migrate", help="Aplicar migraciones pendientes")
    pm.add_argument("--list", action="store_true", help="Solo mostrar el estado")
    pm.add_argument("--json", action="store_true")

    pb = sub.add_parser("backup", help="Respaldo de lo que no viaja en git")
    pb.add_argument("action", choices=["create", "list", "restore", "set-dest"])
    pb.add_argument("target", nargs="?", help="restore: archivo de respaldo · set-dest: carpeta")
    pb.add_argument("--sobrescribir", action="store_true", help="restore: reemplazar archivos distintos")
    pb.add_argument("--conservar", type=int, help="set-dest: cuántos respaldos conservar (por defecto 5)")
    pb.add_argument("--forzar", action="store_true", help="set-dest/restore: aceptar respaldos de otro laboratorio")
    pb.add_argument("--json", action="store_true")

    pb.add_argument("--si-hay-cambios", action="store_true", help="create: solo si algo cambió desde el último")
    psg = sub.add_parser("seguridad", help="Revisor de secretos y limpieza de notebooks en git")
    psg.add_argument("action", choices=["revisar", "nb-limpiar", "instalar", "estado"])
    psg.add_argument("rutas", nargs="*", help="revisar: archivos en disco (por defecto, lo preparado para commit)")
    po = sub.add_parser("obsidian", help="Bóveda en Obsidian")
    po.add_argument("action", choices=["abrir", "registrar", "estado"])
    po.add_argument("--json", action="store_true")

    a = p.parse_args(argv)
    js = getattr(a, "json", False)

    if a.cmd == "doctor":
        sys.exit(doctor.run(a.brief, js))
    elif a.cmd == "setup":
        sys.exit(setup.run(a.repair, not a.non_interactive))
    elif a.cmd == "sync":
        envs.sync_all()
    elif a.cmd == "admin":
        envs.run_admin()
    elif a.cmd == "new":
        envs.new_component(a.kind, a.name)
    elif a.cmd == "import":
        importer.run(a.path, a.name, a.origin)
    elif a.cmd == "plantilla":
        from . import plantilla
        try:
            r = plantilla.generar(a.destino)
        except RuntimeError as e:
            print(f"[bloqueado] No se creó la plantilla. {e}", file=sys.stderr)
            sys.exit(1)
        if js:
            print(json.dumps(r, ensure_ascii=False))
        else:
            plantilla.mostrar(r)
    elif a.cmd == "docs":
        from .doctxt import generar
        for f in generar():
            print(f"[ok] {f}")
    elif a.cmd == "wiki":
        sys.exit(wiki.run(a.action, a.page, a.new))
    elif a.cmd == "agent":
        if a.action == "estado":
            st = agent.estado()
            emit_json(st) if js else print(
                f"Modelo: {st['modelo_nombre']} ({st['proveedor']}) · adaptadores: {', '.join(st['adaptadores'])} · "
                f"{'sincronizado' if st['sincronizado'] else 'DESINCRONIZADO: lab agent sync'}")
            return
        sys.exit(agent.run(a.action, a.proveedor))
    elif a.cmd == "jupyter":
        envs.run_jupyter(a.classic)
    elif a.cmd == "run":
        envs.run_app(a.app, a.background)
    elif a.cmd == "stop":
        envs.stop_app(a.app)
    elif a.cmd == "terminals":
        if a.action == "detect":
            terms = terminals.detect()
            emit_json(terminals.terminals()) if js else terminals.show(terms)
        elif a.action == "list":
            emit_json(terminals.terminals()) if js else terminals.list_terminals()
        else:
            if not (a.alias and a.tipo):
                p.error("uso: lab terminals mark <terminal> demo|real")
            terminals.mark(a.alias, a.tipo)
    elif a.cmd == "secrets":
        if a.action == "init":
            secrets.init()
        elif a.action == "list":
            emit_json(secrets.status()) if js else secrets.list_accounts()
        elif a.action == "rotate":
            secrets.rotate()
        else:
            if not a.alias:
                p.error(f"{a.action} requiere el nombre de la cuenta, ej.: lab secrets {a.action} icm-demo")
            if a.action == "set-mt5":
                secrets.set_mt5(a.alias, a.tipo or a.tipo_pos, a.stdin)
            elif a.action == "set-tipo":
                if not (a.tipo or a.tipo_pos):
                    p.error("uso: lab secrets set-tipo <cuenta> demo|real")
                secrets.set_tipo(a.alias, a.tipo or a.tipo_pos)
            else:
                secrets.remove(a.alias)
    elif a.cmd == "info":
        data = info.disk() if a.que == "disco" else info.memory()
        if js:
            emit_json(data)
        else:
            info.show_disk(data) if a.que == "disco" else info.show_memory(data)
    elif a.cmd == "hardware":
        prof = hardware.ensure()
        emit_json(prof) if js else hardware.show(prof)
    elif a.cmd == "migrate":
        if a.list or js:
            st = migrate.status()
            emit_json(st) if js else migrate.show(st)
        else:
            sys.exit(migrate.run())
    elif a.cmd == "seguridad":
        from . import seguridad
        if a.action == "revisar":
            if a.rutas:
                h = seguridad.revisar(a.rutas)
                print("\n".join(h) if h else "[ok] sin posibles secretos")
                sys.exit(1 if h else 0)
            sys.exit(seguridad.main_revisar())
        elif a.action == "nb-limpiar":
            sys.exit(seguridad.main_limpiar())
        elif a.action == "instalar":
            for x in seguridad.instalar():
                print(f"[ok] {x}")
        else:
            print(json.dumps(seguridad.estado(), ensure_ascii=False))
    elif a.cmd == "backup":
        if a.action == "set-dest":
            if not a.target:
                p.error("uso: lab backup set-dest <carpeta>")
            dest = backup.set_dest(a.target, a.forzar)
            if a.conservar:
                from .common import local_get, local_set
                cfg = local_get("respaldo", {}) or {}
                cfg["conservar"] = max(1, a.conservar)
                local_set("respaldo", cfg)
            print(f"[ok] carpeta de respaldo: {dest}")
        elif a.action == "list":
            d = backup.listing()
            emit_json(d) if js else backup.show_list(d)
        elif a.action == "create":
            if a.si_hay_cambios and not backup.hay_cambios():
                print("[ok] nada cambió desde el último respaldo: no se crea otro")
                return
            r = backup.create()
            if js:
                emit_json(r)
            else:
                from .info import fmt_bytes
                print(f"[ok] respaldo creado: {r['archivo']} ({r['archivos']} archivo(s), {fmt_bytes(r['bytes'])})")
                print("  Recuerda: la llave age NO va en el respaldo; respáldala aparte.")
        else:
            if not a.target:
                p.error("uso: lab backup restore <archivo> [--sobrescribir]")
            r = backup.restore(a.target, a.sobrescribir, a.forzar)
            emit_json(r) if js else backup.show_restore(r)
    elif a.cmd == "obsidian":
        if a.action == "abrir":
            obsidian.open_vault()
        elif a.action == "registrar":
            obsidian.register_vault()
        else:
            st = obsidian.status()
            emit_json(st) if js else print(st)


if __name__ == "__main__":
    main()
