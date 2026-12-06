# ADR-0022: La raíz del repositorio es la raíz del laboratorio

- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.1 · **Requisitos**: REQ-03, REQ-04

## Contexto
Al publicar el laboratorio con GitHub Desktop, el repositorio se creó en la carpeta *contenedora*
(`Desktop\quantlab`) y el laboratorio quedó en una subcarpeta (`Desktop\quantlab\quantlab`). En GitHub
todo aparecía bajo `quantlab/`. Consecuencias detectadas:
- El instalador buscaba `.git` en la carpeta del laboratorio, no lo encontraba y **nunca traía
  actualizaciones** (aviso "esta carpeta aún no es un repo git").
- En un PC nuevo, el clon dejaba el laboratorio un nivel más adentro y el instalador **fallaba**: se
  rompía la portabilidad (REQ-03).
Nada lo detectaba: el diagnóstico no comprobaba la relación entre repositorio y laboratorio.

## Decisión
1. **Regla**: la carpeta que contiene `AGENTS.md` y `lab.cmd` es la raíz del repositorio git. Nunca
   hay carpetas intermedias.
2. **Corrección del repositorio**: el contenido de `quantlab/` se movió a la raíz con `git mv`
   (historial conservado) y se eliminó el `.gitattributes` duplicado creado por GitHub Desktop.
3. **Migración local**: guía `docs/migraciones/2026-12-03-raiz-del-repositorio.md`, ejecutada por el
   agente en el PC, que conserva lo no versionado (datos, libros, artefactos) y regenera lo derivado.
4. **Salvaguardas permanentes**:
   - `lab doctor` compara `git rev-parse --show-toplevel` con la raíz del laboratorio: estructura
     anidada = problema (FALTA) con enlace a la guía; sin repositorio = aviso con la instrucción exacta.
     Como el diagnóstico corre al iniciar cada sesión, cualquier regresión se ve de inmediato.
   - El instalador reconoce la raíz por `AGENTS.md` (o `CLAUDE.md`) + `lab.cmd`; advierte la estructura
     anidada y, al clonar en un PC nuevo, se detiene con un mensaje claro si el laboratorio está en una
     subcarpeta del repositorio.
   - `lab` y `qlcore` reconocen la raíz por `AGENTS.md` o `CLAUDE.md`.
5. El archivo `lab` recupera su permiso de ejecución en git (se había perdido al versionarlo desde Windows).

## Verificación
- Pruebas en este cambio: diagnóstico correcto en estructura plana, anidada y sin repositorio; sintaxis
  del instalador validada con el analizador de PowerShell; función de detección probada con carpetas
  reales (correcta, anidada, vacía, cadena vacía).
- Caso de evaluación nuevo: `estructura-anidada-detectada`.

## Consecuencias
Toda actualización posterior asume la estructura plana; el diagnóstico la vigila en cada sesión.
