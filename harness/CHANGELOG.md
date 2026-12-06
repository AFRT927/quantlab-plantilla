# Changelog del harness

Formato: versión semántica. Cada entrada enlaza el ADR que la justifica.

## [0.12.0] — 2026-12-04
- `lab plantilla`: copia limpia de la tecnología (lista blanca, sin historial, verificada contra secretos e
  identificadores propios; si algo falla no se crea). Botón en la app, pestaña Respaldo.
- Migración total: los respaldos llevan la identidad del laboratorio (primer commit); el instalador encuentra
  `Respaldos-QuantLab` y restaura solo lo que falta y solo de este laboratorio.
  ([[ADR-0034-migracion-total-y-plantilla-limpia]])

## [0.11.3] — 2026-12-03
- Servidores MCP: límite de conexión de 30 s a 120 s (`MCP_TIMEOUT` en `.claude/settings.json`) y
  `quantlab-mt5` arranca sin cargar pandas ni numpy (4,7 s → 2,7 s en caliente); `quantlab-mt5` superaba
  los 30 s en arranques en frío. ([[ADR-0033-arranque-de-servidores-mcp]])

## [0.11.2] — 2026-12-03
- Corrección: los `.set`/`.ini` de MT5 se escribían con `\r\r\n` y cada valor llevaba un `\r` de más; fallaban
  el exportador de operaciones (error 5004) y el spread exacto. La prueba de truncamiento ya no cuenta el
  cierre forzado `end of test` como anticipación. ([[ADR-0032-set-sin-cr-doble-y-fin-de-prueba]])

## [0.11.1] — 2026-12-03
- Sensibilidad al spread: método **rápido por defecto** (recalcula cada operación de la corrida registrada con el
  spread de su minuto multiplicado; segundos, sin copiar historiales); el exacto queda como opción.
  ([[ADR-0031-spread-rapido-por-defecto]])

## [0.11.0] — 2026-12-03 — Fase 5
- Out-of-sample: un uso libre y obligatorio (nunca queda virgen), sin mirar sus datos antes; reusos solo si el
  usuario insiste. DSR en el in-sample siempre y en el OOS desde el segundo uso. ([[ADR-0030-fase-5-rigor]])
- Prueba de truncamiento automática (`lab exp truncamiento`) y puerta de salida por código (`lab exp cerrar`).
- Sensibilidad exacta al spread con símbolos personalizados de MT5 (`lab exp spread`, factor de quiebre).
- Revisor de secretos antes de cada commit, limpieza de notebooks, pruebas en Windows en GitHub Actions,
  respaldo semanal programado y verificación de citas (`lab wiki citas`).

## [0.10.1] — 2026-12-03
- Biblioteca: no se descargan (y se borran si ya estaban) los archivos de modelos que no se usan
  (~4-5 GB menos por PC); la licencia de cada modelo queda en `config/modelos.lock.yaml`.
- Avance visible: libro en curso, página, segundos por página y tiempo restante en la app, la CLI y el MCP.
- Requisitos REQ-20, 21, 22 y 24 validados. ([[ADR-0029-biblioteca-espacio-avance-licencias]])

## [0.10.0] — 2026-12-03 — Fase 4
- Biblioteca de PDFs: bandeja automática (`vault/raw/libros`, `vault/raw/papers`) con vigilante como tarea
  de Windows; extracción con Docling por perfiles (texto, OCR, tablas, fórmulas a LaTeX, figuras);
  control de calidad por página; contrato de ADR-0003. ([[ADR-0028-fase-4-biblioteca-rag]])
- Índice híbrido en LanceDB (bge-m3 + BM25 + reordenador bge-reranker-v2-m3) con citas por página;
  servidor MCP `quantlab-biblioteca`; `lab biblioteca` (estado, buscar, comparar, configurar, revisar,
  evaluar, prueba-humo); pestaña Biblioteca en la app.
- Modelos con revisión y SHA256 fijados en `config/modelos.lock.yaml`; índice reconstruible desde
  `_procesado/`; banco de evaluación `rag/evaluacion/preguntas.yaml`.
- Skills `estudio`, `wiki-query` y `wiki-ingest` usan la biblioteca; `lab test` incluye qlrag;
  `lab docs txt` regenera los documentos en texto plano desde el markdown.

## [0.9.2] — 2026-12-03
- `lab test` ya comprueba el probador simulado en Windows: los `.exe` simulados se lanzan con Python.
  ([[ADR-0026-pruebas-windows-y-archivos-locales]])
- `config/registry.yaml` deja de versionarse (rutas propias de cada PC); `.json` con finales de línea LF,
  para que `.mcp.json` no aparezca modificado.
- Paridad entre PCs: el instalador aprueba `quantlab-mt5` en la configuración personal de Claude Code y la
  clasificación demo/real de terminales viaja en `config/terminales-tipo.yaml` (migración 0002).
  ([[ADR-0027-paridad-entre-pcs]])

## [0.9.1] — 2026-12-03
- Descarga M1: reintenta mientras MetaTrader sincroniza la historia, en vez de concluir "sin datos en
  el servidor" a la primera. ([[ADR-0025-descarga-m1-sincronizacion]])
- `historia_disponible` ignora barras sueltas: pide al menos 1000 barras en la ventana de 10 días.
- Prueba de humo: el paso 4 falla si algún mes queda sin datos. Hay 3 pruebas nuevas y un caso de eval
  nuevo (`sin-datos-no-es-concluyente`).

## [0.9.0] — 2026-12-03 — Fase 3
- MetaTrader 5 automatizado en `qlcore`: datos tick/M1 con procedencia y calidad, despliegue y compilación,
  Strategy Tester y optimización sin clics, sin contraseñas en disco. ([[ADR-0024-fase-3-mt5-automatizado]])
- Sellos con código: hold-out sellado para todo el laboratorio, autorizaciones del usuario con tope,
  registro de usos; DSR con el número real de pruebas (corridas + pasadas de optimización).
- Registro de resultados (`result.json`), bloque automático de la wiki (`lab exp wiki`), índice DuckDB.
- Servidor MCP `quantlab-mt5` (`lab mcp`, `.mcp.json` generado); `lab datos|exp|mt5|test`.
- Explorador de resultados con autorizaciones por botón; acceso directo *QuantLab - Resultados*.
- `Exportador.mqh` y EA de ejemplo; `lab mt5 prueba-humo`; 16 pruebas con MetaTrader simulado.
- Permisos: confirmación para `lab exp autorizar`; prohibido editar autorizaciones, usos y pre-registros.
- Skill `research-new` reescrita con las herramientas reales.

## [0.8.0] — 2026-12-03 — Fase 2
- App de administración (`lab admin`, acceso directo): Estado, Manual con buscador, Disco y memoria,
  Credenciales, Terminales MT5, Respaldo y Modelo de IA; solo una ventana sobre `lab --json`;
  escucha solo en 127.0.0.1. ([[ADR-0023-fase-2-administracion]])
- Credenciales completas: actualizar, eliminar, clasificar demo/real (`config/cuentas.yaml`) y rotar
  la llave con reversión; entrada por stdin; el agente tiene prohibido cargarlas o rotarlas.
- `lab hardware` (perfil y mínimos, ADR-0010), `lab migrate` con reversión (ADR-0011),
  `lab backup` con manifiesto y huellas (ADR-0013), `lab info disco|memoria`, `lab terminals mark`.
- Obsidian: apertura directa en el primer uso y limpieza de registros obsoletos; `lab obsidian abrir`.
- `lab` sin argumentos muestra ayuda en español; errores en español.
- Requisitos cumplidos: REQ-02, REQ-07, REQ-12, REQ-35 a REQ-37; parciales: REQ-08, REQ-38.

## [0.7.1] — 2026-12-03
- Corrección estructural: la raíz del repositorio pasa a ser la raíz del laboratorio; guía de migración
  local en `docs/migraciones/`; `lab doctor` y el instalador detectan la estructura anidada; la raíz se
  reconoce por `AGENTS.md`; `lab` recupera su permiso de ejecución. ([[ADR-0022-raiz-del-repositorio]])

## [0.7.0] — 2026-12-03
- Núcleo del harness agnóstico al modelo: `AGENTS.md` + `.agents/skills`, adaptador de Claude generado
  con `lab agent sync`, modelo por defecto Claude Opus 5.5. ([[ADR-0009-harness-agnostico-al-modelo]])
- Documento de requisitos `docs/requisitos.md` (REQ-01 a REQ-38) y manual en `docs/`.
- Protocolo de investigación: tres periodos con hold-out sellado, presupuesto de out-of-sample con
  deflación, protocolo anti-sesgos con prueba de truncamiento y puerta de salida, granularidad tick/M1.
  ([[ADR-0015-tres-periodos-y-holdout-sellado]], [[ADR-0016-presupuesto-out-of-sample]],
  [[ADR-0017-protocolo-anti-sesgos]], [[ADR-0018-granularidad]])
- Separación de fuentes, evidencia y conocimiento; registro de resultados fuera de la wiki; plantillas
  de experimento y estrategia actualizadas (multi-activo). ([[ADR-0019-separacion-fuentes-evidencia-conocimiento]])
- Skill `estudio` (consulta sin ejecución). ([[ADR-0020-modo-estudio]])
- Decisiones de diseño para fases siguientes: hardware, migraciones, RAG, respaldo, app de
  administración, MetaTrader 5. (ADR-0010 a ADR-0014, ADR-0021)

## [0.6.0] — 2026-12-01
- Integración de componentes externos (`lab import`, skill `integrar-externo`, carpeta `mql/`),
  edición segura de la wiki (`lab wiki`, skill `wiki-editar`), Streamlit aislado con puertos
  automáticos y modo segundo plano. ([[ADR-0008-externos-y-edicion-wiki]])

## [0.5.0] — 2026-12-01
- Convivencia con Jupyter existente: kernels aislados, notebooks convergen a su kernel, entorno
  limpio de variables ajenas, configuración propia y `lab jupyter`. ([[ADR-0007-convivencia-jupyter]])

## [0.4.0] — 2026-12-01
- Convivencia con instalaciones existentes: lo instalado no se toca, detección por rutas y Store,
  llave age exclusiva de QuantLab. ([[ADR-0006-convivencia-instalaciones-existentes]])

## [0.3.0] — 2026-12-01
- Toolchain hermético en `.tools/` (uv 0.13.4, age 1.2.1, sops 3.13.2, Python 3.12.12) con SHA256,
  huella del sistema con autorreparación, rutas largas, chequeo al iniciar sesión. ([[ADR-0005-blindaje-toolchain-hermetico]])

## [0.2.0] — 2026-12-01
- Instalador único idempotente `QuantLab-Setup.cmd` (reemplaza `bootstrap.ps1`), `lab setup`,
  sincronización limpia de entornos y kernels, registro automático de la bóveda. ([[ADR-0004-instalador-idempotente]])

## [0.1.0] — 2026-12-01
- Estructura inicial del laboratorio, CLAUDE.md, skills de wiki, investigación y cambio de harness. ([[ADR-0001-arquitectura-base]])
- Secretos MT5 cifrados con sops+age. ([[ADR-0002-secretos-sops-age]])
- Wiki en markdown puro; RAG como extensión futura. ([[ADR-0003-wiki-markdown-rag-futuro]])
