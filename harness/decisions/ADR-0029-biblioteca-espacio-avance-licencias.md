# ADR-0029: Biblioteca — menos espacio, avance visible y licencias documentadas

- **Estado**: aceptado
- **Fecha**: 2026-12-03
- **Versión del harness**: 0.10.1
- **Requisitos**: REQ-02, REQ-08, REQ-24, REQ-38 · Precisa: ADR-0028

## Contexto
La primera instalación de la Fase 4 en el PC del usuario (prueba de humo superada) dejó tres hallazgos:

1. Los modelos ocupan **11.83 GB**, no los ~6 GB estimados. El lock muestra que se descargan archivos que el
   laboratorio no usa: la copia ONNX completa de BGE-M3 (`onnx/`), sus cabezas ColBERT y dispersa, 24
   variantes ONNX de SmolVLM e imágenes de documentación.
2. Con dos libros de más de 500 páginas en proceso, el usuario no podía saber si algo avanzaba: la app solo
   decía "procesando en segundo plano".
3. El laboratorio se usa en una organización: la licencia de cada modelo debe quedar documentada, no solo
   haberse revisado al elegirlo.

## Decisión
- **Poda** (`qlrag.modelos.PODA`): patrones por modelo que no se descargan (`ignore_patterns`) y, si ya
  estaban, se borran y salen de `config/modelos.lock.yaml`. Cubre `onnx/`, `colbert_linear.pt`,
  `sparse_linear.pt` e imágenes de BGE-M3; `assets/` del reordenador; `onnx/` de SmolVLM (Docling usa sus
  pesos de PyTorch). No se poda nada de los modelos de Docling cuyo motor pueda elegir ONNX.
- **Licencia en el lock**: se lee del campo `license:` de la ficha de cada modelo (README.md); RapidOCR, sin
  ficha, se toma de la documentación oficial del proyecto (Apache 2.0). Tabla en el manual (8.8).
  Verificado el 2026-12-03: BGE-M3 MIT; BGE Reranker v2 M3, Docling Layout Heron y SmolVLM-256M Apache 2.0;
  docling-models (TableFormer) y CodeFormulaV2 CDLA Permissive 2.0; RapidOCR y sus modelos Apache 2.0.
- **Avance visible**: el proceso escribe `rag/progreso.json` cada 10 páginas (libro, páginas hechas,
  segundos por página en este PC). `lab biblioteca estado`, la herramienta MCP `estado_biblioteca` y la
  pestaña Biblioteca muestran el libro en curso, la barra de avance y el tiempo restante para ese libro y
  para toda la bandeja, calculado con la velocidad real medida.

## Consecuencias
- Unos 4-5 GB menos por PC. En el PC actual, la próxima instalación borra lo sobrante y reescribe el lock:
  `config/modelos.lock.yaml` aparece modificado y se sube con un commit.
- La estimación de tiempo mejora a medida que avanza (usa las páginas ya hechas).
- REQ-20, REQ-21, REQ-22 y REQ-24 pasan a ✅ tras la prueba de humo y la elección del perfil `completa`.
