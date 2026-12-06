# Migración: la raíz del repositorio pasa a ser la raíz del laboratorio

Versión de destino: harness 0.7.1 · Decisión: ADR-0022 · Se ejecuta **una sola vez por PC**.

Aplica si en este PC el repositorio git está en la carpeta contenedora y el laboratorio en una
subcarpeta (por ejemplo, repositorio en `Desktop\quantlab` y laboratorio en `Desktop\quantlab\quantlab`).
Un PC nuevo que clone el repositorio después de esta versión **no necesita esta migración**.

## Para el usuario (antes de llamar al agente)
1. Cierra Obsidian, Jupyter, las apps de Streamlit y **todas** las sesiones de Claude Code abiertas
   en la carpeta interior.
2. En GitHub Desktop pulsa **Fetch origin** y luego **Pull origin**. Los archivos versionados
   pasarán a la carpeta exterior; en la interior quedará solo lo que no viaja en git.
3. Abre Claude Code en la carpeta **exterior** (la que ahora contiene `AGENTS.md`) y escribe:
   *"Sigue docs/migraciones/2026-12-03-raiz-del-repositorio.md"*.

## Para el agente
Llamamos `RAIZ` a la carpeta exterior (raíz del repositorio) e `INTERIOR` a `RAIZ\quantlab`.
Trabaja en PowerShell o Git Bash según convenga. Si algo no coincide con lo descrito, **detente y pregunta**.

### 1. Comprobaciones previas
- `RAIZ` contiene `AGENTS.md`, `lab.cmd` y `QuantLab-Setup.cmd`, y `git -C RAIZ rev-parse --show-toplevel`
  devuelve `RAIZ`.
- `git status` está limpio. Si no, muestra los cambios y pregunta.
- `INTERIOR` existe y ya **no** contiene `AGENTS.md` (si lo contiene, el pull no se hizo: detente).

### 2. Validar el instalador con el PowerShell de Windows (sin ejecutarlo)
```powershell
$t=$null;$e=$null
[void][System.Management.Automation.Language.Parser]::ParseFile("$PWD\QuantLab-Setup.cmd",[ref]$t,[ref]$e)
if ($e.Count) { $e | % { "ERROR línea $($_.Extent.StartLineNumber): $($_.Message)" } } else { "Sintaxis OK" }
```
Con errores: detente e informa.

### 3. Inventario de `INTERIOR`
Lista recursivamente su contenido (con tamaños) y clasifícalo:

| Contenido en `INTERIOR` | Qué hacer |
| --- | --- |
| `data\` (salvo `.gitkeep`) | **Mover** a `RAIZ\data\` |
| `vault\raw\libros\`, `vault\raw\_procesado\` (salvo `.gitkeep`) | **Mover** a la misma ruta en `RAIZ` |
| `experiments\*\artifacts\` | **Mover** a la misma ruta en `RAIZ` |
| `config\local.yaml` | **Mover** a `RAIZ\config\` |
| `vault\.obsidian\workspace*.json` | Mover (opcional: solo conserva la disposición de paneles) |
| `.tools\`, `**\.venv\`, `config\terminals.yaml`, `config\registry.yaml` sin seguimiento, `__pycache__`, `.ipynb_checkpoints` | **Descartar**: el instalador los regenera |
| Cualquier otro archivo | **No decidas**: muéstralo al usuario y pregunta |

Nunca sobrescribas un archivo que ya exista en `RAIZ`: si hay conflicto, pregunta.

### 4. Mover lo que se conserva
Mueve lo marcado como "Mover", verifica que cada archivo llegó (mismo tamaño) y muestra un resumen.

### 5. Retirar `INTERIOR`
Muestra al usuario lo que queda en `INTERIOR` (solo debería ser lo descartable) y **pide confirmación**
antes de borrarlo. Si un archivo está en uso, pide cerrar el programa que lo usa.

### 6. Reconvergencia
Ejecuta el instalador en modo silencioso, avisando antes de que Windows puede pedir permiso:
```
cmd /c "set QL_NOPAUSE=1&& QuantLab-Setup.cmd -quiet"
```
Detectará el cambio de ubicación, reconstruirá entornos y kernels, volverá a registrar la bóveda en
Obsidian y actualizará los accesos directos.

### 7. Verificación
- `./lab doctor`: debe incluir `[ok] la raíz del repositorio es la raíz del laboratorio` y no reportar problemas.
- `./lab agent check` y `./lab wiki check` sin errores.
- `git status`: si hay cambios (por ejemplo `config/registry.yaml`), haz commit
  `env: migración a la raíz del repositorio (ADR-0022)`.
- Registra en `vault/wiki/log.md`: `## [AAAA-MM-DD] harness | Migración a la raíz del repositorio (ADR-0022)`.

### 8. Cierre para el usuario
Indícale que:
- haga **Push** en GitHub Desktop;
- en Obsidian, abra la bóveda `RAIZ\vault` y quite de la lista la bóveda antigua (la de `INTERIOR`);
- en Claude Code, desde ahora abra siempre la carpeta `RAIZ`; las sesiones antiguas de `INTERIOR` ya no sirven.
