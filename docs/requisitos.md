# QuantLab — Documento de requisitos

Versión del documento: 1.0 · Harness de referencia: 0.12.0 · Fecha: 2026-12-03

Este documento fija lo que QuantLab debe cumplir. Cada requisito tiene un identificador estable
(REQ-NN), un criterio de aceptación verificable, la decisión que lo justifica (ADR) y la fase en que
se construye. Un requisito solo cambia mediante un ADR nuevo.

**Estados:** ✅ cumplido · 🟡 parcial · ⏳ pendiente (se indica la fase)

## A. Principios generales

| ID | Requisito | Criterio de aceptación | ADR | Fase | Estado |
| --- | --- | --- | --- | --- | --- |
| REQ-01 | Todo el trabajo se dirige conversando con el agente, sin procesos manuales fuera de él | Toda operación habitual tiene una instrucción en lenguaje natural documentada en el manual | 0001 | — | ✅ |
| REQ-02 | Uso posible por personas que no programan | Ninguna tarea habitual exige escribir código; las que hoy exigen un comando tendrán un botón en la app de administración | 0014, 0023 | 2 | ✅ |
| REQ-03 | Portabilidad entre PCs Windows | Clonar + ejecutar el instalador + aportar la llave deja el laboratorio idéntico; la raíz del repositorio es la raíz del laboratorio | 0001, 0004, 0022, 0027 | — | ✅ |
| REQ-04 | Instalar, actualizar y reparar con un doble clic, idempotente | Ejecutar el instalador en un PC vacío, parcial o completo da el mismo estado final | 0004 | — | ✅ |
| REQ-05 | Blindaje ante actualizaciones de Windows | Herramientas y Python con versión fija verificada por SHA256; autorreparación ante cambios de ruta, usuario o Python | 0005 | — | ✅ |
| REQ-06 | Convivencia con software preinstalado (Python, Jupyter, Streamlit, Obsidian...) | El instalador no modifica lo existente; los kernels y apps del laboratorio funcionan aislados | 0006, 0007, 0008 | — | ✅ |
| REQ-07 | Actualizar sobre versiones antiguas sin romper nada | Migraciones numeradas, aplicadas en orden, con respaldo previo automático y reversión ante fallo | 0011, 0023 | 2 | ✅ |
| REQ-08 | Funciona en cualquier PC Windows que cumpla los mínimos, con o sin GPU NVIDIA | Perfil de hardware detectado al instalar; mismos resultados en CPU y GPU; aviso claro si no se cumplen los mínimos | 0010, 0023 | 2, 4 | 🟡 (perfil y mínimos listos; la biblioteca corre en CPU en cualquier PC; la variante con GPU NVIDIA queda pendiente, ADR-0028) |
| REQ-09 | Agnóstico al modelo de IA; Claude Opus 5.5 por defecto | Núcleo del harness en formatos abiertos (AGENTS.md, Agent Skills, MCP); adaptadores por proveedor generados; cambio de proveedor con un comando | 0009 | 0.7.0 y 2 | 🟡 |
| REQ-10 | El harness evoluciona de forma controlada y trazable | Todo cambio con ADR, versión semántica, changelog y evaluaciones | 0001 | — | ✅ |
| REQ-41 | Pruebas automáticas en Windows en cada cambio | GitHub Actions corre el revisor de secretos y las pruebas de qlcore, qlrag y lab con MetaTrader y modelos simulados | 0030 | 5 | ✅ |
| REQ-42 | Respaldo programado | Respaldo semanal automático, solo si hay carpeta de destino y algo cambió | 0013, 0030 | 5 | 🟡 (se crea con el instalador; se confirma en el diagnóstico) |
| REQ-43 | Migrar a otro PC en dos modalidades | Total: el instalador encuentra y restaura solo los respaldos de este laboratorio. Limpia: `lab plantilla` copia solo la tecnología, sin contenido ni historial, y se bloquea si detecta secretos o identificadores propios | 0013, 0034 | 5 | 🟡 (probado con pruebas automáticas; se confirma en la primera migración real) |

## B. Seguridad

| ID | Requisito | Criterio de aceptación | ADR | Fase | Estado |
| --- | --- | --- | --- | --- | --- |
| REQ-11 | Credenciales MT5 versionadas en GitHub, cifradas | Solo texto cifrado en el repositorio; la llave nunca en el repositorio; el agente no puede descifrar | 0002, 0006 | — | ✅ |
| REQ-12 | Gestión completa de credenciales | Agregar, actualizar, eliminar cuentas y rotar la llave sin conocimientos técnicos | 0002, 0023 | 2 | ✅ |
| REQ-13 | El agente nunca opera cuentas reales | Las herramientas de MT5 solo operan en el probador o en cuentas marcadas como demo; bloqueo técnico, no solo una regla | 0021, 0024 | 3 | ✅ (sin funciones de orden; forward-test exige demo verificado por el servidor) |
| REQ-14 | Código externo revisado antes de ejecutarse | Importación con procedencia, huella y escaneo de riesgos; revisión explicada al usuario | 0008 | — | ✅ |
| REQ-40 | Ningún secreto llega a GitHub por error | Revisor automático antes de cada commit (llaves, contraseñas, logins, archivos de `secrets/` sin cifrar); notebooks sin salidas al subirlos | 0030 | 5 | ✅ |

## C. Conocimiento: wiki, estudio y RAG

| ID | Requisito | Criterio de aceptación | ADR | Fase | Estado |
| --- | --- | --- | --- | --- | --- |
| REQ-15 | Wiki en markdown, legible por humanos, mantenida por el agente | Páginas en prosa, con plantillas, índice, bitácora y grafo en Obsidian | 0003 | — | ✅ |
| REQ-16 | Exactitud: toda afirmación citada o marcada | Cita (fuente, página) o etiqueta [inferencia]/[hipótesis]/[opinión del usuario]; auditoría lo verifica | 0003 | — | ✅ |
| REQ-17 | Edición segura de información específica | Crear, corregir, fusionar, renombrar y archivar sin romper enlaces ni perder historial | 0008 | — | ✅ |
| REQ-18 | Consultar y estudiar sin ejecutar experimentos ni código | Skill `estudio`: explica, relaciona con wiki, RAG y experimentos, separa el origen de cada afirmación; no ejecuta nada salvo pedido expreso | 0020 | 0.7.0 | ✅ |
| REQ-19 | Separación entre fuentes, evidencia y conocimiento | Resultados de experimentos fuera de la wiki; en la wiki solo prosa y un bloque de resultados generado automáticamente | 0019, 0024 | 3 | ✅ |
| REQ-20 | RAG sobre los libros en PDF, complementario a la wiki | Búsqueda híbrida con reordenador; resultados citados (libro, página); la wiki se consulta primero | 0012, 0028 | 4 | ✅ (validado en Windows con `lab biblioteca prueba-humo`, 2026-12-03) |
| REQ-21 | Ingesta automática de PDFs | Un PDF dejado en la bandeja queda indexado sin intervención; procesos idempotentes por huella; páginas dudosas marcadas para revisión | 0012, 0028 | 4 | ✅ (vigilante como tarea de Windows; validado con la prueba de humo) |
| REQ-22 | Fórmulas, tablas e imágenes de los libros aprovechadas | Fórmulas a LaTeX, tablas reconstruidas, figuras descritas en texto y enlazadas a la imagen original | 0012, 0028 | 4 | ✅ (perfil `completa` elegido por el usuario tras comparar con sus libros, 2026-12-03) |
| REQ-23 | Absorción selectiva del RAG en la wiki | Lo recuperado y valioso se incorpora con cita durante consultas e investigaciones; la wiki no copia los libros | 0012, 0028 | 4 | 🟡 (skills `wiki-query`, `estudio` y `wiki-ingest` usan la biblioteca; se confirma con el uso) |
| REQ-24 | RAG portable entre PCs | Respaldo con manifiesto; restauración que reutiliza lo compatible y regenera lo demás automáticamente | 0013, 0028 | 4 | ✅ (modelos con revisión, SHA256 y licencia fijados; índice reconstruible desde `_procesado/`) |

## D. Investigación y experimentos

| ID | Requisito | Criterio de aceptación | ADR | Fase | Estado |
| --- | --- | --- | --- | --- | --- |
| REQ-25 | MetaTrader 5 automatizado, con múltiples terminales | Descargar datos, compilar, desplegar, backtest y optimización sin intervención manual en el terminal | 0021, 0024 | 3 | ✅ (validado en Windows con `lab mt5 prueba-humo`, 2026-12-03) |
| REQ-26 | Granularidad mínima de tick o de 1 minuto | Granularidad declarada en el pre-registro y respetada en datos y probador; confirmación con ticks para estrategias sensibles a lo que ocurre dentro de la vela | 0018, 0024 | 3 | ✅ |
| REQ-27 | Tres periodos: in-sample, out-of-sample y hold-out | Fechas fijadas en el pre-registro, antes de ver datos | 0015, 0024 | 3 | ✅ |
| REQ-28 | Hold-out sellado, usado una sola vez, decide si hay edge | Bloqueo técnico de acceso a sus fechas hasta autorización; apertura registrada; registro global de uso por instrumento | 0015, 0024 | 3 | ✅ (sellado técnico global; autorización por el usuario) |
| REQ-29 | Out-of-sample usado una vez; más usos limitados y desinflados | Una evaluación obligatoria y libre (nunca queda virgen; nadie mira sus datos antes); usos adicionales solo si el usuario insiste, tope 3; DSR en el in-sample siempre y en el OOS desde el segundo uso | 0016, 0024, 0030 | 3 | 🟡 (implementado en 0.11.0; se valida con `lab mt5 prueba-humo`, paso 14) |
| REQ-30 | Protección contra sesgos, en especial el de anticipación | Prueba de truncamiento obligatoria; lista de verificación anti-sesgos completa; puerta de salida que impide concluir "hay edge" sin ellas | 0017, 0024, 0030 | 5 | 🟡 (truncamiento automático y puerta de salida por código; se valida con `lab mt5 prueba-humo`, paso 12) |
| REQ-31 | Registro de resultados estructurado y trazable | Cada corrida con estrategia, parámetros, commit, huella de datos, periodo, granularidad, costos y métricas por portafolio, instrumento y temporalidad | 0019, 0024 | 3 | ✅ |
| REQ-32 | Estrategias mono y multi-activo con un mismo esquema | Universo declarado con instrumentos, temporalidades y papel de cada uno | 0019, 0024 | 3 | ✅ |
| REQ-33 | Notebooks y apps Streamlit, propios y externos, integrados | Creación e importación con entorno y kernel correctos | 0007, 0008 | — | ✅ |
| REQ-34 | Explorador de resultados | App que compara corridas, curvas y métricas por activo, temporalidad y periodo | 0019, 0024 | 3 | ✅ |
| REQ-39 | Sensibilidad de la estrategia al spread | Spread histórico multiplicado por encima y por debajo, con factor de quiebre: método rápido por defecto (recalcula cada operación) y exacto opcional (símbolos personalizados de MT5) | 0030, 0031 | 5 | 🟡 (implementado; se valida con `lab mt5 prueba-humo`, paso 13) |

## E. App de administración

| ID | Requisito | Criterio de aceptación | ADR | Fase | Estado |
| --- | --- | --- | --- | --- | --- |
| REQ-35 | El laboratorio funciona con la app cerrada | Toda la lógica vive en `lab` y en archivos; procesos de fondo como tareas de Windows | 0014, 0023 | 2 | ✅ |
| REQ-36 | La app incluye el manual completo | Manual navegable y con buscador, leído del mismo archivo del repositorio | 0014, 0023 | 2 | ✅ |
| REQ-37 | La app muestra consumo de disco y memoria | Disco total y por parte del laboratorio; RAM total, del laboratorio y por proceso | 0014, 0023 | 2 | ✅ |
| REQ-38 | La app concentra la configuración | Estado, credenciales, terminales, biblioteca, respaldo y modelo de IA, con botones | 0014, 0023 | 2 | ✅ |

## Requisitos mínimos de hardware (preliminares; se confirman con la prueba de humo de la Fase 4 en el PC del usuario)

| Recurso | Laboratorio básico | Con RAG y extracción de fórmulas |
| --- | --- | --- |
| Sistema | Windows 10 u 11 de 64 bits | Windows 10 u 11 de 64 bits |
| RAM | 8 GB | 16 GB recomendados |
| Disco libre | 20 GB + datos | 20 GB + datos + ~9 GB (entorno y modelos de la biblioteca) + ~3× el tamaño de la biblioteca |
| GPU | No necesaria | No necesaria (la versión 0.10.0 usa la CPU; la aceleración con GPU NVIDIA está pendiente) |
