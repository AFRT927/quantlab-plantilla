---
name: wiki-ingest
description: Ingerir una fuente (libro, paper, artículo, transcripción, datos) de vault/raw/ a la wiki de QuantLab. Usar cuando el usuario diga "ingiere", "procesa este libro/paper", "agrega esto a la wiki" o deje un archivo nuevo en vault/raw/.
---

# Ingesta de una fuente

1. **Identifica la fuente** en `vault/raw/`. Nunca la modifiques ni la muevas.
2. **PDFs**: la biblioteca los convierte sola en `vault/raw/_procesado/<slug>/` (texto por página con
   `<!-- p:N -->`, fórmulas en LaTeX, tablas, figuras). Usa ese `<slug>` como nombre de la ficha
   `fuentes/<slug>.md`, para que las citas de la wiki y de la biblioteca coincidan. Comprueba con
   `libros` / `estado_biblioteca` de `quantlab-biblioteca` que esté listo; si aún está pendiente, díselo
   al usuario (se procesa en segundo plano) o lee el PDF por rangos. Revisa `paginas_por_revisar` y
   contrasta esas páginas con el PDF antes de citar fórmulas o tablas de ellas.
   **Libros largos (>80 páginas)**: ingiere **capítulo por capítulo** (un archivo `NN-*.md` por capítulo),
   una pasada por capítulo, registrando cada una en el log. No resumas un libro entero en una sola pasada.
3. **Lee** `vault/wiki/index.md` y las páginas existentes relacionadas.
4. **Conversa con el usuario** (3–6 viñetas): ideas clave, qué es nuevo frente a la wiki,
   contradicciones detectadas. Pregunta qué enfatizar. Si el usuario pidió modo lote, omite este paso.
5. **Escribe/actualiza páginas** usando `vault/_plantillas/`:
   - `fuentes/<slug>.md`: ficha completa y resumen por capítulo/sección con páginas.
   - `conceptos/`, `metodos/`, `autores/`: crea o amplía. Prosa explicativa + fórmulas exactas con página.
   - Contradicciones → bloque `> [!warning] Contradicción` + página en `preguntas/`.
6. **Actualiza** `index.md` (todas las páginas nuevas) y `overview.md` si cambió el panorama.
7. **Registra** en `log.md`: `## [AAAA-MM-DD] ingest | <título> (cap. X)` + lista de páginas tocadas.
8. **Verifica** antes de cerrar: cada afirmación nueva tiene cita con página; cada página nueva
   tiene al menos un enlace entrante.
8b. **Banco de evaluación de la biblioteca**: agrega a `rag/evaluacion/preguntas.yaml` de 3 a 5
   preguntas por capítulo ingerido cuya respuesta esté en una página concreta
   (`- {pregunta: "...", libro: <slug>, pagina: N}`). Así `lab biblioteca evaluar` mide si la búsqueda
   encuentra la página correcta antes de aceptar cambios de modelo o de parámetros.
9. **Commit**: `wiki: ingest <slug> cap. X`.
