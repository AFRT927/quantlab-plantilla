# ADR-0028: Fase 4 — Biblioteca de PDFs y RAG

- **Estado**: aceptado (pendiente de validar con `lab biblioteca prueba-humo` en Windows)
- **Fecha**: 2026-12-03
- **Versión del harness**: 0.10.0
- **Requisitos**: REQ-08, REQ-20 a REQ-24, REQ-35, REQ-38 · Desarrolla: ADR-0012 · Respeta: ADR-0003, ADR-0013, ADR-0027

## Contexto
ADR-0012 fijó la arquitectura del RAG. Esta fase la construye. Dos condiciones prácticas la marcaron:
los PDFs del usuario son muy largos y no se adjuntan al chat, y el entorno donde se desarrolla el
laboratorio no tiene acceso a los repositorios de modelos. Por eso la elección del extractor se hace
**en el PC del usuario**, con sus libros, y la validación final es una prueba de humo allí (como en la Fase 3).

## Decisión

### Extracción (REQ-22)
- **Docling** (licencia MIT; modelos con licencias permisivas) como extractor único con ruta por página:
  su modelo de diseño detecta texto, títulos, tablas, fórmulas, figuras y zonas escaneadas, y aplica a
  cada elemento su modelo (TableFormer, CodeFormula a LaTeX, OCR RapidOCR solo donde no hay capa de texto).
  Se descartaron extractores con licencias que restringen el uso comercial o exigen publicar el código,
  porque el laboratorio se usa en una organización.
- **Tres perfiles** (`rapida`, `formulas` por defecto, `completa` con descripción de figuras), en
  `config/biblioteca.yaml` (versionado). `lab biblioteca comparar` toma una muestra de páginas de cada
  tipo de los PDFs del usuario, las procesa con cada perfil y genera un informe HTML local con la página
  original al lado y la proyección de tiempo para toda la biblioteca en ese PC. **El perfil lo elige el usuario.**
- Por lotes de páginas, reanudable; si Docling falla en un lote, esas páginas salen de la capa de texto
  del PDF y quedan marcadas para revisión (nunca se pierde una página en silencio).
- Control de calidad por página: posible pérdida de texto, fórmulas sin convertir o con llaves
  desbalanceadas, OCR dudoso. Lista consultable por la app, la CLI y el agente.
- Salida con el contrato de ADR-0003 (`meta.yaml`, `NN-<capitulo>.md` con `<!-- p:N -->`, capítulos
  según los marcadores del PDF). **Cambio respecto de ADR-0012:** las figuras se guardan en
  `_procesado/<slug>/figuras/` (no en `raw/assets/`), para que cada libro procesado sea autocontenido
  y viaje entero en el respaldo; su pie y descripción se indexan y enlazan a la imagen.

### Índice y búsqueda (REQ-20)
- Fragmentos por estructura que no parten tablas ni fórmulas; **recuperación contextual sin modelo de
  lenguaje**: cada fragmento lleva "<título> — <sección>" (barato, reproducible y sin enviar los libros
  fuera). Cambio menor respecto de ADR-0012, que no fijaba cómo generar ese contexto.
- LanceDB en `rag/indice/`: vía semántica con **BAAI/bge-m3** (multilingüe: preguntas en español,
  libros en inglés) y vía de palabras exactas (BM25), fusionadas por rango recíproco, y reordenador
  **BAAI/bge-reranker-v2-m3**. Resultado con cita `([[slug]], p. N)`.
- Servidor MCP `quantlab-biblioteca` (solo lectura) y CLI `lab biblioteca`.
- Banco de evaluación `rag/evaluacion/preguntas.yaml` (aciertos en k y MRR, `lab biblioteca evaluar`);
  la skill `wiki-ingest` lo alimenta con preguntas de página conocida.

### Automatización (REQ-21, REQ-35)
- Tarea de Windows `QuantLab\Biblioteca` cada 15 minutos, sin ventana (`pythonw`), prioridad baja,
  un solo proceso a la vez (cerrojo con PID). Windows la ejecuta con el equipo enchufado.
- La app de administración tiene la pestaña **Biblioteca** (REQ-38): estado, perfil, comparar,
  procesar ahora, páginas por revisar y prueba de búsqueda.

### Portabilidad (REQ-03, REQ-24)
- Entorno `envs/rag` con lockfile. Modelos en `.tools/models/` con **revisión fijada por confianza en
  el primer uso**: el primer PC anota en `config/modelos.lock.yaml` (versionado) el commit de Hugging Face
  y el SHA256 de cada archivo; los demás PCs descargan esa revisión exacta y verifican cada SHA256.
  En ejecución, todo se carga sin conexión.
- El índice registra el modelo (con revisión) y la versión del fragmentador: si cambian, se reconstruye
  desde `_procesado/` sin reextraer los PDFs. Libros, `_procesado/` e índice viajan en el respaldo (ADR-0013).
- `quantlab-biblioteca` se aprueba en la configuración personal de Claude Code al instalar (ADR-0027).

### Hardware (REQ-08)
- Todo corre en CPU en cualquier PC. La aceleración con GPU NVIDIA queda **pendiente**: el PyTorch de
  Windows en PyPI es solo CPU y la variante CUDA requiere otro índice de paquetes que debe fijarse con su
  propio lockfile en un PC que la use. El PC actual del usuario (MX330, 2 GB) no la aprovecharía.

## Alternativas consideradas
- Marker o MinerU: buenos con fórmulas, pero con licencias (GPL/AGPL, pesos con restricción comercial)
  inadecuadas para una organización.
- Generar el contexto de cada fragmento con un modelo de lenguaje: más caro, no reproducible y obligaría
  a enviar fragmentos de los libros a un servicio externo o a correr otro modelo local pesado.
- Fijar las revisiones de los modelos a mano: imposible verificarlas desde el entorno de desarrollo;
  la confianza en el primer uso deja la misma garantía de reproducibilidad con verificación criptográfica.

## Consecuencias
- Primera instalación: ~2 GB de entorno y ~12 GB de modelos por PC (medido en el PC del usuario); ADR-0029 lo reduce a ~7 GB.
- Un libro de cientos de páginas tarda de minutos a horas según el perfil y la CPU, en segundo plano.
- Tras la primera descarga, `config/modelos.lock.yaml` aparece como archivo nuevo: se sube con un commit.
- Estado de REQ-20 a REQ-24: 🟡 hasta superar la prueba de humo en Windows.
