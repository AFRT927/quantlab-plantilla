# ADR-0004: Instalador único idempotente (instalar = actualizar = reparar)

- **Estado**: aceptado · **Fecha**: 2026-12-01 · **Versión**: 0.2.0

## Contexto
El investigador no debe ejecutar instalaciones ni descargas manuales, y actualizar un PC con una
instalación completa o parcial debe dar exactamente el mismo resultado que instalar en un PC vacío.

## Decisión
- `QuantLab-Setup.cmd`: un solo archivo autocontenido (doble clic), que puede ejecutarse fuera del
  repo en un PC vacío. Sigue el patrón de **estado deseado + convergencia**: cada paso comprueba el
  estado real y solo actúa sobre la diferencia.
- Herramientas vía winget: las de línea de comandos se mantienen en la última versión; las apps con
  autoactualización propia (Claude, Obsidian, GitHub Desktop) solo se aseguran presentes. Lo que
  requiere administrador se agrupa en una sola solicitud de UAC, y solo si hay algo que hacer.
- Clona el repo si falta; si existe, `git pull --ff-only` solo con el árbol limpio.
- **Autoactualización**: si el instalador del repo cambió tras el pull, se ejecuta la versión nueva.
- `lab setup` converge lo interno: `uv sync` exacto (elimina paquetes sobrantes), entornos locales
  reconstruidos desde cero si cambia su `requirements.txt`, eliminación de `.venv` y kernels
  huérfanos, detección de terminales, verificación de la llave age, registro de la bóveda en Obsidian.
- `-repair` borra todos los entornos y los reconstruye (rápido gracias a la caché de uv).
- Registro de cada ejecución en `%LOCALAPPDATA%\QuantLab\logs\`. Accesos directos en Escritorio y menú Inicio.

## Alternativas consideradas
- Instalador .exe (Inno Setup): sin firma de código dispara SmartScreen y oculta la lógica; no aporta
  sobre un .cmd transparente y versionado.
- `winget configure` (DSC): declarativo, pero exige administrador completo y no cubre entornos uv,
  kernels ni secretos.

## Consecuencias
Pasos humanos irreducibles: aceptar UAC cuando haya algo que instalar como administrador,
iniciar sesión en GitHub una vez por PC, aportar la llave age una vez por PC, y escribir las
credenciales MT5 solo la primera vez que existan.
