# Biblioteca de PDFs y RAG (Fase 4, ADR-0028)

- **Bandeja**: `vault/raw/libros/` y `vault/raw/papers/`. Un PDF dejado allí se procesa solo
  (tarea de Windows `QuantLab\Biblioteca`, cada 15 minutos, con el equipo enchufado).
- **Extracción** (Docling, perfil en `config/biblioteca.yaml`) a `vault/raw/_procesado/<slug>/`
  con el contrato de ADR-0003: `meta.yaml` + `NN-<capitulo>.md` con `<!-- p:N -->`, figuras y manifiesto.
- **Índice** en `rag/indice/` (LanceDB; no versionado, viaja en el respaldo): búsqueda híbrida
  (embeddings multilingües + BM25) con reordenador. Se reconstruye solo si cambia el modelo.
- **Modelos** en `.tools/models/`, con revisión y SHA256 fijados en `config/modelos.lock.yaml`.
- **Agente**: servidor MCP `quantlab-biblioteca` (buscar, leer_pagina, libros, estado, páginas por revisar).
- **Evaluación**: `rag/evaluacion/preguntas.yaml` y `lab biblioteca evaluar`.

La wiki se consulta primero; la biblioteca aporta el pasaje literal y verifica citas.
