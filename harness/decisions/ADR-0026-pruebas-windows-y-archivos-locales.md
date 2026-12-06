# ADR-0026: Pruebas del probador en Windows y archivos propios de cada PC fuera de git

- **Estado**: aceptado
- **Fecha**: 2026-12-03
- **Versión del harness**: 0.9.2

## Contexto
Tras la primera prueba de humo en el PC del usuario (ADR-0025) quedaron tres defectos:

1. `lab test` fallaba en Windows en 5 pruebas del probador (WinError 216). El MetaTrader simulado es un
   script de Python copiado como `terminal64.exe` y `metaeditor64.exe`. Linux lo ejecuta por su shebang;
   Windows se niega. En Windows, `lab test` no estaba comprobando el probador.
2. `config/registry.yaml` aparecía como modificado después de cada `lab sync`. Guarda rutas propias del
   PC (`.venv/Scripts/python.exe` en Windows, `.venv/bin/python` en Linux), así que nunca debió
   versionarse. La guía de migración de ADR-0022 ya lo trataba como archivo sin seguimiento.
3. `.mcp.json` aparecía como modificado con `git diff` vacío. Solo diferían los finales de línea:
   `lab agent sync` lo escribe con LF y Git lo había descargado con CRLF.

## Decisión
- `libs/qlcore/tests/conftest.py`: los `.exe` simulados se lanzan como `python script` en todos los
  sistemas, envolviendo el `subprocess` del módulo `tester` solo dentro de las pruebas. Se copian sin
  permiso de ejecución, para que Linux reproduzca la situación de Windows. El código de producción
  (`qlcore.tester`) no cambia.
- `config/registry.yaml` sale del repositorio y entra en `.gitignore`. `lab sync` (y por tanto el
  instalador) lo regenera; `lab run` lo regenera solo si falta.
- `.gitattributes`: `*.json text eol=lf`, igual que `*.yaml` y `*.md`.
- AGENTS.md §1: el mapa de `config/` lista `registry.yaml` entre los archivos no versionados.

## Alternativas consideradas
- Compilar un `.exe` simulado real: exige un compilador en cada PC. Se descartó.
- Variable de entorno en `qlcore.tester` para lanzar con Python: añade un gancho de pruebas al código
  de producción. Se descartó.
- Rutas relativas sin `Scripts`/`bin` en `registry.yaml`: el archivo seguiría cambiando con cada app o
  notebook nuevo, que también es estado del PC. Se descartó.

## Consecuencias
- `lab test` cubre el probador simulado también en Windows (19 pruebas).
- Al hacer Pull, Git borra `config/registry.yaml` del PC; el instalador lo vuelve a crear. Si se lanza una
  app antes, `lab run` también lo regenera.
- No hay nada que migrar.
