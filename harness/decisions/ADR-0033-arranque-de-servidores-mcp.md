# ADR-0033: arranque de los servidores MCP dentro del límite del cliente

- **Estado**: aceptado
- **Fecha**: 2026-12-03
- **Versión del harness**: 0.11.3

## Contexto
Al iniciar una sesión, `quantlab-mt5` falló con `CONNECT_TIMEOUT` (límite de 30 s de Claude Code). Los
registros de conexión de Claude Code muestran que los tiempos venían subiendo: 5,7 s → 7 s → 26 s → 31,4 s
(falla). En la misma sesión, `quantlab-biblioteca` tardó 24,6 s, también al borde.

En caliente, `quantlab-mt5` respondía a `initialize` en 4,7 s, también con los dos servidores y
`lab doctor` arrancando a la vez (no es contención). Por capas: `lab.cmd`/`uv run` 0,2 s; `import pandas`
~2,5 s; `import mcp` ~2,3 s. En frío (primera sesión tras un rato o un reinicio), la lectura de disco y el
antivirus multiplican esos tiempos [inferencia: no se pudo reproducir el arranque en frío, pero cuadra con
los registros]. El servidor importaba pandas y numpy al arrancar (vía `data` y `results`) sin necesitarlos.

## Decisión
- `.claude/settings.json`: `"env": {"MCP_TIMEOUT": "120000"}` (límite de conexión de 30 s a 120 s).
- `qlcore.mcp_server`: `data` y `results` se importan dentro de cada herramienta; al arrancar no se cargan
  pandas ni numpy. Prueba nueva `test_mcp_server.py` que lo vigila (corre con el Python del entorno core).
  En caliente, la respuesta a `initialize` pasa de 4,7 s a 2,7 s.

## Alternativas consideradas
- Excluir `envs/` del antivirus de Windows: debilita una protección del sistema; decisión del usuario,
  no del harness.
- Lanzar el Python de `core` directamente desde `.mcp.json` sin `lab.cmd`: la capa de `uv run` cuesta
  0,2 s, y se perdería el entorno hermético que fija `lab.cmd`.
- Solo subir el límite: cubre el fallo, pero cada sesión seguiría pagando el arranque lento.

## Consecuencias
- Los servidores tienen margen en arranques en frío y `quantlab-mt5` arranca más rápido en cada sesión.
- La primera herramienta que necesite pandas paga su importación (2-3 s) en esa llamada, no al arrancar.
- `MCP_TIMEOUT` solo aplica a Claude Code; otros agentes tienen su propio límite (ADR-0009).
