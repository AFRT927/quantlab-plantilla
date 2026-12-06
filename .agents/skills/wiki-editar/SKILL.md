---
name: wiki-editar
description: Crear, actualizar, corregir, fusionar, renombrar o eliminar (archivar) información específica de la wiki de QuantLab. Usar cuando el usuario pida cambiar, corregir, agregar, quitar, mover o reorganizar algo concreto de la wiki ("corrige...", "agrega a la página de...", "elimina...", "fusiona...", "renombra...", "eso está mal en la wiki").
---

# Edición puntual de la wiki

Toda edición sigue: **localizar → mostrar → confirmar → aplicar → verificar → registrar**.

1. **Localizar**: busca en `index.md` y con búsqueda de texto. Muestra al usuario el fragmento
   actual exacto y la propuesta de cambio, antes de escribir. Si afecta a varias páginas, lístalas.
2. **Aplicar según la operación**:
   - **Crear**: plantilla de `vault/_plantillas/`, nombre en minúsculas-con-guiones, al menos un
     enlace entrante desde una página relacionada, alta en `index.md`.
   - **Actualizar / agregar**: añade sin borrar lo citado previamente; cita la nueva información.
     Sube `actualizado:`.
   - **Corregir un error**: reemplaza el texto erróneo y deja constancia breve al final de la
     página (`> [!info] Corregido el AAAA-MM-DD: <qué y por qué>`). Si el error se propagó, corrige
     también las páginas que lo repetían (busca la afirmación, no solo el enlace).
   - **Opinión del usuario**: se registra como **[opinión del usuario]**, nunca como hecho.
   - **Fusionar A en B**: mueve el contenido de A a B conservando citas, reemplaza los enlaces a A
     por B (lista con `./lab wiki backlinks A`) y archiva A con `./lab wiki archive A`.
   - **Renombrar**: `./lab wiki rename <actual> <nuevo>` (actualiza todos los enlaces).
   - **Eliminar**: por defecto `./lab wiki archive <página>` (sale del índice, se conserva como
     historial; git guarda todo). Borrado definitivo solo si el usuario lo pide expresamente y
     tras ver `./lab wiki backlinks <página>`.
   - **Revertir**: usa el historial de git del archivo; muestra la versión anterior antes de restaurar.
3. **Verificar**: `./lab wiki check` sin errores nuevos.
4. **Registrar**: log `## [AAAA-MM-DD] edit | <operación>: <página>` con motivo. Commit `wiki: ...`.
5. Si el cambio revela un defecto recurrente (p. ej. citas mal hechas), propone `harness-change`.
