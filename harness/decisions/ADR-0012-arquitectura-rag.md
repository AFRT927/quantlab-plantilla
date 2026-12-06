# ADR-0012: Arquitectura del RAG

- **Estado**: aceptado (desarrollado y precisado por ADR-0028) · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-20 a REQ-23 · Reemplaza parcialmente: ADR-0003 (que sigue vigente en su contrato)

## Contexto
La wiki contiene conocimiento comprendido y selectivo; hace falta además recuperar el pasaje literal y
exacto de libros completos en PDF, localmente y en cualquier hardware.

## Decisión
- **Papel:** la wiki se consulta primero; el RAG la complementa con pasajes literales citados
  (libro, página) y sirve para verificar citas. No la sustituye.
- **Solo PDFs**, depositados en `vault/raw/libros/` (bandeja de entrada).
- **Extracción con ruta por página:** texto digital, escaneado (OCR), tablas y fórmulas (a LaTeX), cada
  una con la herramienta que mejor la resuelve. El parser se elige con una prueba sobre libros reales del
  usuario, no por rankings generales. Salida en el contrato de ADR-0003 (`_procesado/<slug>/`, marcas `<!-- p:N -->`).
- **Figuras:** imagen extraída a `raw/assets/` con su página; descripción textual indexada y enlazada a la imagen.
- **Fragmentación por estructura** (secciones y párrafos, sin partir fórmulas ni tablas) con
  **recuperación contextual** (cada fragmento lleva una frase que lo sitúa en su libro y capítulo).
- **Recuperación híbrida** (semántica + palabras exactas) con **reordenador**, todo local.
  Modelo de embeddings multilingüe con versión y huella fijas en `.tools/models/`. Índice en LanceDB.
- **Exposición** al agente mediante un servidor MCP.
- **Automatización:** un vigilante (tarea de Windows) detecta PDFs nuevos por huella y los procesa;
  el chequeo de sesión es red de seguridad. Páginas de baja calidad quedan marcadas para revisión.
  Indexar es automático; ingerir en la wiki requiere al agente y la aprobación del usuario.
- **Evaluación:** banco de preguntas con página correcta conocida; se mide la recuperación antes de
  aceptar cambios de parser, modelo o parámetros.

## Consecuencias
El índice es un derivado regenerable (ver ADR-0013). Cambiar de modelo de embeddings obliga a reindexar.
