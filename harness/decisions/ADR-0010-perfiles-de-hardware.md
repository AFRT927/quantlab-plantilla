# ADR-0010: Perfiles de hardware y requisitos mínimos

- **Implementación**: harness 0.8.0, ver ADR-0023
- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-08

## Contexto
El laboratorio debe correr en cualquier PC Windows que cumpla unos mínimos, con o sin GPU NVIDIA y
con distinta memoria, sin que el usuario configure nada.

## Decisión
- El instalador detecta CPU, RAM, GPU NVIDIA y disco, y guarda un **perfil** en `config/local.yaml` (no versionado).
- Las dependencias pesadas (librerías de aprendizaje automático del RAG) se instalan en su variante
  CPU o CUDA según el perfil, en un entorno separado (`rag`).
- Con RAM limitada se procesa por lotes pequeños y se eligen modelos livianos.
- **Invariante:** el perfil cambia la velocidad, nunca el resultado. Mismo parser, mismo modelo de
  embeddings con la misma huella en todos los perfiles.
- Requisitos mínimos publicados en `docs/requisitos.md`; el instalador avisa con un mensaje claro si no se cumplen.

## Consecuencias
Los mínimos son preliminares y se validan con pruebas reales en la Fase 4.
