"""`lab setup`: lleva el laboratorio al estado deseado. Idempotente y autorreparable."""
from __future__ import annotations

from . import agent, doctor, envs, fingerprint, hardware, migrate, obsidian, secrets, tareas, terminals


def run(repair: bool, interactive: bool) -> int:
    print("\n[hardware]")
    prof = hardware.ensure()
    hardware.show(prof)
    if hardware.below_minimum(prof):
        print("  [aviso] el PC no cumple algún requisito mínimo: el laboratorio se instala igual, "
              "pero puede ir lento o fallar en tareas pesadas.")

    print("\n[migraciones]")
    migrate.run()

    reasons = fingerprint.needs_rebuild()
    if reasons:
        print("\n[autorreparación] los entornos ya no corresponden a este sistema:")
        for r in reasons:
            print(f"  - {r}")
        repair = True
    if fingerprint.os_changed():
        print("\n[info] Windows se actualizó desde la última verificación; se revalida todo.")
    if repair:
        print("\n[reparación] eliminando entornos para reconstruirlos desde cero")
        envs.repair()

    envs.sync_all()
    fingerprint.save()

    print("\n[terminales MT5]")
    terminals.show(terminals.detect())

    print("\n[secretos]")
    try:
        secrets.ensure_key(interactive)
    except SystemExit as e:
        print(f"  [error] {e}")

    print("\n[obsidian]")
    obsidian.register_vault()

    print("\n[respaldo]")
    from . import backup
    try:
        backup.converger()   # antes que el vigilante de PDFs: restaura lo ya procesado en vez de reprocesarlo
    except (SystemExit, OSError) as e:
        print(f"  [aviso] respaldo: {e}")

    print("\n[agente]")
    agent.sync()
    agent.aprobar_mcp()

    print("\n[biblioteca]")
    biblioteca_modelos()
    print("  " + tareas.asegurar())

    print("\n[seguridad y respaldo]")
    from . import seguridad
    for x in seguridad.instalar():
        print(f"  [ok] {x}")
    print("  " + tareas.asegurar_respaldo())

    print("\n[diagnóstico]")
    return doctor.run()


def biblioteca_modelos() -> None:
    """Descarga o verifica los modelos de la biblioteca (versiones fijadas en config/modelos.lock.yaml)."""
    from .envs import run_rag
    print("  modelos de la biblioteca (la primera vez descarga varios GB; después solo verifica)")
    if run_rag(["biblioteca", "modelos", "--descargar"]) != 0:
        print("  [aviso] no se pudieron preparar los modelos de la biblioteca; se reintentará en la próxima instalación")
