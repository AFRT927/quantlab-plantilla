# ADR-0013: Respaldo y portabilidad de lo que no viaja en git

- **Implementación**: parte general en harness 0.8.0 (ver ADR-0023); manifiestos del RAG en la Fase 4
- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-24, REQ-03

## Contexto
PDFs, libros procesados, índice del RAG, datos de mercado y artefactos de experimentos no van a GitHub
(tamaño y derechos de autor), pero deben poder migrarse a otro PC de forma limpia.

## Decisión
- Distinción explícita entre **fuentes** (PDFs, datos descargados: irrecuperables) y **derivados**
  (`_procesado/`: caro; índice: moderado; entornos: barato).
- **Manifiesto** por derivado: versión del parser, modelo de embeddings (con huella), parámetros.
- `lab backup` empaqueta fuentes, derivados caros y manifiestos en una **carpeta de respaldo elegida
  por el usuario** (disco externo o carpeta sincronizada de OneDrive/Google Drive usada solo como destino).
- `lab restore` (y el instalador en un PC nuevo) compara manifiestos con lo instalado y elige la vía
  más rápida: copiar si coincide, reindexar si cambió el modelo, reprocesar si cambió el parser.
- El registro de resultados ligero sí viaja en git (ADR-0019); sus artefactos pesados, por respaldo.

## Alternativas consideradas
- Git LFS: cuotas limitadas y problemas de derechos de autor sobre los libros.
- Laboratorio completo dentro de una carpeta sincronizada: corrompe entornos (ver ADR-0005).
