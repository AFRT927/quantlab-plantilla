# ADR-0003: Wiki en markdown puro; RAG como extensión futura

- **Estado**: aceptado · **Fecha**: 2026-12-01 · **Versión**: 0.1.0

Complementado por ADR-0012 (arquitectura del RAG).

## Contexto
La wiki debe ser legible por humanos (prosa, no solo código) y exacta. Los libros completos
superan lo que un índice puede cubrir, pero el usuario prefiere no mezclar RAG en la wiki ahora.

## Decisión
- La wiki es solo markdown, navegada vía `index.md`, con citas a página obligatorias.
- Contrato para el RAG futuro: cada fuente convertida vive en `vault/raw/_procesado/<slug>/`
  como `meta.yaml` + `NN-capitulo.md`, con marcadores `<!-- p:123 -->` al inicio de cada página
  original. El RAG (carpeta `rag/`) solo leerá esa carpeta y devolverá citas `(slug, página)`,
  que son compatibles con el formato de cita de la wiki.

## Alternativas consideradas
- Wiki híbrida con embeddings ahora: más complejidad sin necesidad inmediata.

## Consecuencias
Agregar RAG no exigirá migrar la wiki: solo indexar `_procesado/`.
