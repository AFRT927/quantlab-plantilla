# ADR-0005: Blindaje ante cambios del sistema (toolchain hermético + autorreparación)

- **Estado**: aceptado · **Fecha**: 2026-12-01 · **Versión**: 0.3.0

## Contexto
El laboratorio debe sobrevivir a actualizaciones de Windows y a cambios externos sin intervención.
Riesgos reales identificados: alteraciones del PATH; alias de Microsoft Store que secuestran
`python`; instalaciones del sistema actualizadas a versiones incompatibles; carpetas redirigidas a
OneDrive; carpeta del laboratorio movida o PC nuevo (los venvs guardan rutas absolutas); límite de
260 caracteres en rutas; reinicios a mitad de una instalación; descargas corruptas o alteradas.

## Decisión
1. **Toolchain hermético**: uv, age, sops dentro de `.tools/bin`, con versión fija y SHA256 en
   `toolchain.json` (checksums tomados de los archivos oficiales del proyecto). Descarga atómica
   (`.part` + verificación + renombrado), 3 reintentos, nunca se instala algo no verificado.
2. **Python fijo y aislado**: 3.12.12 gestionado por uv dentro de `.tools/python`, con
   `UV_PYTHON` y `UV_PYTHON_PREFERENCE=only-managed`: ningún Python del sistema puede colarse.
   `UV_NO_CONFIG` evita que configuraciones globales de uv interfieran.
3. **Sin dependencia del PATH**: `lab.cmd`/`lab` y el código Python resuelven herramientas por ruta
   absoluta. Git se busca también en sus rutas conocidas si el PATH se alteró.
4. **Huella del sistema** (`.tools/state.json`: ruta, Python, usuario, versión de Windows): si
   cambia la ruta, el Python o el usuario, `lab setup` reconstruye los entornos automáticamente.
5. Rutas largas habilitadas en Windows y en git; aviso si el laboratorio queda dentro de OneDrive.
6. Hook `SessionStart` de Claude Code: `lab doctor --brief` en cada sesión; el agente avisa antes
   de trabajar si algo se rompió.

## Alternativas consideradas
- Herramientas vía winget con versión fija: winget no garantiza checksum propio ni ruta estable.
- Contenedores (Docker/WSL): MetaTrader 5 y su backtester requieren Windows nativo.

## Consecuencias
Una actualización de Windows no puede cambiar las versiones del laboratorio; si altera algo
del entorno, el chequeo de sesión lo detecta y el instalador lo repara. Riesgos residuales: Smart
App Control o un antivirus bloqueando binarios descargados (doctor lo detecta como faltante);
cambios de MetaQuotes en la línea de comandos del terminal (se cubrirán con pruebas en la Fase 3).
