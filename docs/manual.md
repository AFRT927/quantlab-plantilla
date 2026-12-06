# QuantLab — Manual de uso

Este manual está pensado para personas que nunca han programado ni usado Obsidian, Claude Code, GitHub o Python. Solo supone que usted conoce MATLAB, y lo usa como punto de partida para explicar cada pieza. Puede leerlo de corrido la primera vez y luego volver a él como consulta.

## Índice

1. Antes de empezar: cómo pensar QuantLab
2. Si usted viene de MATLAB
3. Las piezas del laboratorio
4. El mapa de carpetas
5. Instalación paso a paso
6. Credenciales de MetaTrader y seguridad
7. El día a día
8. Trabajar con la wiki
9. Hacer una investigación
10. Notebooks, aplicaciones y código externo
11. Cómo evoluciona el laboratorio
12. Actualizar, reparar, mudarse y desinstalar
13. Solución de problemas
14. Referencia rápida
15. Glosario
16. Estado actual y próximas fases

---

## 1. Antes de empezar: cómo pensar QuantLab

Imagine que contrata a un asistente de investigación brillante, incansable y muy ordenado. Usted le explica qué quiere averiguar; él lee la bibliografía, escribe el código, ejecuta las pruebas, le muestra los resultados y lo anota todo en un cuaderno de laboratorio impecable. Usted revisa, corrige y decide el siguiente paso.

Eso es QuantLab. Tres ideas lo resumen:

- **Usted conversa, el agente ejecuta.** Casi todo se hace escribiendo instrucciones en español en Claude Code. No necesita escribir código, aunque puede leerlo cuando quiera.
- **Nada se pierde.** Lo que se aprende queda en la wiki, con su fuente. Lo que se cambia queda en el historial de GitHub, con su motivo.
- **El agente tiene reglas.** Un manual de conducta (el *harness*) le impide improvisar: debe citar fuentes, registrar sus pruebas, pedir permiso para cambios importantes y nunca tocar sus contraseñas.

---

## 2. Si usted viene de MATLAB

Muchos conceptos de QuantLab ya los conoce con otro nombre. Esta tabla es su diccionario.

| En QuantLab | Equivalente en MATLAB | Qué es |
| --- | --- | --- |
| Python | El lenguaje de MATLAB | El lenguaje en que se escriben los análisis. QuantLab trae el suyo; usted no lo instala. |
| Paquete (pandas, numpy, scipy...) | Toolbox | Una caja de herramientas especializada que se agrega al lenguaje. |
| Entorno virtual | Una instalación de MATLAB con sus toolboxes exactos | Una copia aislada de Python con paquetes fijos, para que nada interfiera con nada. |
| Notebook de Jupyter | Live Script (.mlx) | Documento que mezcla texto, código, resultados y gráficos, por celdas. |
| Kernel | El motor que ejecuta el código | El proceso que corre las celdas de un notebook, con su entorno. |
| App de Streamlit | App Designer | Una aplicación con botones, tablas y gráficos que se abre en el navegador. |
| Carpeta del laboratorio | Carpeta actual + path | El espacio de trabajo. Las rutas se resuelven solas; no existe `addpath`. |
| Claude Code | Command Window, pero en español y con criterio | Donde usted da instrucciones; el agente escribe y ejecuta el código. |
| Git / GitHub | Historial de versiones, en la nube | Guarda cada cambio con fecha y motivo; permite volver atrás y compartir. |
| Markdown (.md) | Un .txt con formato sencillo | Texto plano donde `**así**` significa negrita y `#` un título. La wiki está escrita así. |

La diferencia de fondo: en MATLAB usted escribe el código; en QuantLab usted describe lo que quiere y revisa el resultado.

---

## 3. Las piezas del laboratorio

### 3.1 Claude Code: el investigador asistente

Claude Code es la pestaña **Code** de la aplicación **Claude Desktop**. Es el único lugar donde usted necesita trabajar. Allí escribe instrucciones como lo haría con un colega, por ejemplo: *"investiga si el RSI de 2 periodos tiene ventaja en EURUSD H1"*. El agente lee archivos, escribe código, lo ejecuta, interpreta los resultados y le pide permiso antes de los pasos importantes.

Cada conversación en esa pestaña se llama **sesión**. Puede tener varias abiertas, por ejemplo una dedicada a la wiki y otra a una investigación.

### 3.2 El harness: el manual de conducta del agente

Un agente sin reglas improvisa. El **harness** es lo que lo convierte en un investigador disciplinado. Está formado por:

- **`AGENTS.md`**: el manual de operación. El agente lo lee al comenzar cada sesión. Describe el laboratorio, las reglas de la wiki, el protocolo de investigación y lo que está prohibido. Está escrito en un formato abierto que entienden distintos modelos de IA; `CLAUDE.md` es solo un adaptador que lo importa (ver 11.1).
- **Skills**: procedimientos paso a paso que el agente sigue para tareas concretas. Viven en `.agents\skills\`. QuantLab trae ocho:

| Skill | Cuándo se activa |
| --- | --- |
| wiki-ingest | Cuando pide ingerir un libro, paper o artículo |
| wiki-query | Cuando hace una pregunta conceptual |
| estudio | Cuando quiere entender un tema o aclarar lo que está leyendo, sin ejecutar nada |
| wiki-editar | Cuando pide crear, corregir, fusionar, renombrar o eliminar algo de la wiki |
| wiki-lint | Cuando pide una auditoría de la wiki |
| research-new | Cuando quiere investigar una idea o estrategia |
| integrar-externo | Cuando trae un notebook, una app o código MQL5 de fuera |
| harness-change | Cuando el agente o usted proponen cambiar una regla |

  No necesita nombrarlas: el agente elige la correcta según lo que usted pida. Si quiere forzar una, escriba `/` en el chat y la verá en la lista.

- **ADR** (registros de decisiones): documentos breves que explican por qué cada regla es como es.
- **Un chequeo automático**: al abrir cada sesión, el agente revisa la salud del laboratorio y le avisa si algo está mal.

### 3.3 La wiki y Obsidian: la memoria

La wiki es un conjunto de archivos de texto en la carpeta `vault`. **Obsidian** es el programa con que usted la lee: muestra las páginas con formato, permite saltar de un enlace a otro y dibuja un **grafo** con todo el conocimiento conectado (atajo **Ctrl+G**).

El agente escribe la wiki; usted la lee, la revisa y, si algo no le convence, se lo dice al agente para que lo corrija. Puede editar a mano en Obsidian, pero es mejor pedirlo al agente: así se respetan las citas, los enlaces y el registro de cambios.

### 3.4 Python, entornos y la herramienta `lab`: la sala de máquinas

Los análisis corren en Python. QuantLab trae su propio Python (versión 3.12.12) y tres entornos:

| Entorno | Contiene | Lo usan |
| --- | --- | --- |
| core | Datos, conexión con MetaTrader 5, cálculo | Scripts y procesos del laboratorio |
| research | Lo de core más Jupyter y estadística | Los notebooks |
| apps | Streamlit y gráficos | Las aplicaciones |

La herramienta **`lab`** administra todo esto: crea los entornos, registra apps y notebooks, detecta los terminales de MetaTrader, cuida las credenciales y opera la wiki con seguridad. Normalmente la usa el agente. Usted solo la necesita en pocas ocasiones, que este manual indica.

### 3.5 Jupyter y Streamlit: análisis y aplicaciones

- Un **notebook de Jupyter** es un documento de análisis con código, gráficos y texto, como un Live Script.
- Una **app de Streamlit** es una pequeña aplicación con controles y gráficos que se abre en el navegador, como una app de App Designer.

El agente crea ambos a pedido. Usted también puede traer los suyos (sección 10).

### 3.6 MetaTrader 5: el banco de pruebas

MetaTrader 5 aporta los datos de mercado y el **probador de estrategias** (Strategy Tester). El agente lo maneja por usted, sin clics:

- **Descarga datos** de ticks y de velas de 1 minuto, guardando de dónde vienen (broker, servidor, hora del servidor) y revisando su calidad (huecos, saltos, duplicados).
- **Compila** los EAs de la carpeta `mql`, los instala en el terminal y **lanza backtests y optimizaciones** en el probador.
- **Lee las operaciones** y calcula las métricas, incluido el Deflated Sharpe Ratio.

El probador necesita que MetaTrader esté **cerrado**: el agente le pedirá permiso antes de cerrarlo, y lo hace de forma ordenada, como si usted pulsara la X. Las contraseñas nunca se escriben en los archivos del probador: MetaTrader usa la sesión que usted tenga guardada. Y el laboratorio no tiene ninguna función para enviar órdenes reales.

### 3.7 GitHub y GitHub Desktop: la caja fuerte con historial

**Git** registra cada cambio del laboratorio como un **commit**: una fotografía con fecha y motivo. **GitHub** guarda esas fotografías en la nube, en un repositorio privado. **GitHub Desktop** es el programa con botones para subir los cambios (**Push**) o traerlos (**Pull**).

El agente hace los commits; subirlos a GitHub lo decide usted.

### 3.8 El cifrado: el candado de las credenciales

Sus contraseñas de MetaTrader se guardan cifradas con dos herramientas, **sops** y **age**. En GitHub solo existe texto ilegible. La única forma de descifrarlo es una **llave** que vive en su computador y en su respaldo personal, nunca en el repositorio. El agente tiene prohibido descifrarla.

---

## 4. El mapa de carpetas

Todo el laboratorio vive en una carpeta, por ejemplo `C:\Users\<usuario>\quantlab`. Dentro encontrará:

| Carpeta o archivo | Qué guarda | Quién escribe |
| --- | --- | --- |
| `AGENTS.md` | El manual de operación del agente (formato abierto) | El agente, con su aprobación |
| `CLAUDE.md`, `.claude\` | Adaptador para Claude (generado a partir de `AGENTS.md` y `.agents\`) | La herramienta `lab` |
| `.agents\skills\` | Los procedimientos del agente (skills) | El agente, con su aprobación |
| `docs\` | Este manual, la descripción y el documento de requisitos | El agente, con su aprobación |
| `QuantLab-Setup.cmd` | El instalador (instalar = actualizar = reparar) | Nadie; se usa con doble clic |
| `lab.cmd` | La herramienta de administración | Nadie; se usa desde una consola |
| `vault\` | La bóveda de Obsidian | — |
| `vault\raw\` | Las fuentes originales: `libros`, `papers`, `articulos`, `datos`, `assets` | Usted (el agente nunca las modifica) |
| `vault\raw\libros\`, `vault\raw\papers\` | La bandeja de la biblioteca: un PDF dejado aquí se procesa solo | Usted |
| `vault\raw\_procesado\` | Los PDFs convertidos a texto, página por página, con fórmulas, tablas y figuras | La biblioteca |
| `rag\` | El índice de búsqueda de la biblioteca y su banco de preguntas de evaluación | La biblioteca |
| `vault\wiki\` | El conocimiento compilado | El agente |
| `vault\_plantillas\` | Plantillas de cada tipo de página | El agente, con su aprobación |
| `notebooks\` | Notebooks de Jupyter, una carpeta por proyecto | Ambos |
| `apps\streamlit\` | Apps de Streamlit, una carpeta por app | Ambos |
| `mql\` | Código MQL5: experts, indicators, scripts, include, libraries | Ambos |
| `experiments\` | El registro de resultados (evidencia): pre-registro, universo, corridas y métricas. Fuera de la wiki a propósito | El agente |
| `secrets\` | Credenciales de MetaTrader, cifradas | Usted, con `lab.cmd` |
| `harness\` | Decisiones (ADR), historial de cambios, versión, evaluaciones | El agente, con su aprobación |
| `envs\`, `libs\`, `tools\` | Entornos, librería compartida y herramienta `lab` | El agente |
| `config\` | Terminales detectados, registro de apps y notebooks, configuración de Jupyter y de la biblioteca | La herramienta `lab` |
| `data\` | Datos pesados (no viajan a GitHub) | El agente |
| `.tools\` | El Python y las herramientas propias del laboratorio | El instalador |

Dos reglas prácticas: lo que usted aporta como fuente va en `vault\raw\`; todo lo demás, déjelo en manos del agente.

---

## 5. Instalación paso a paso

La instalación técnica es un solo doble clic. Los pasos adicionales ocurren una única vez y existen por seguridad.

### 5.1 Desbloquear el archivo descargado

Si recibió el laboratorio como archivo `.zip`, antes de descomprimirlo haga clic derecho sobre él, elija **Propiedades**, marque **Desbloquear** (abajo) y pulse **Aceptar**. Así Windows no bloqueará el instalador por venir de internet. Si no ve la casilla, siga adelante.

### 5.2 Descomprimir en el lugar correcto

Clic derecho sobre el zip, **Extraer todo**, y como destino su carpeta de usuario: `C:\Users\<usuario>`. Evite **Documentos** y **Escritorio** si están sincronizados con OneDrive: la sincronización puede dañar los entornos.

**Compruebe que no quede una carpeta dentro de otra.** "Extraer todo" suele crear una carpeta con el nombre del zip y, dentro, la carpeta `quantlab`. La carpeta del laboratorio es la que **contiene directamente** `AGENTS.md`, `lab.cmd` y `QuantLab-Setup.cmd`. Si los ve un nivel más adentro, mueva esa carpeta interior a `C:\Users\<usuario>\quantlab` y borre la exterior vacía.

### 5.3 Ejecutar el instalador

Abra la carpeta `quantlab` y haga doble clic en **`QuantLab-Setup.cmd`**.

- Si aparece *"Windows protegió su PC"*, pulse **Más información** y luego **Ejecutar de todas formas**.
- Si Windows pide permiso de administrador, acéptelo. Lo pide una sola vez, para habilitar las rutas largas o instalar Git.

El instalador recorre seis etapas y las muestra en pantalla:

1. **Aplicaciones del sistema**: instala solo las que falten (Git, Obsidian, GitHub Desktop, Claude). Las que ya tenga no se tocan.
2. **Repositorio**: si la carpeta ya está en GitHub, trae los cambios más recientes.
3. **Herramientas propias**: descarga uv, age y sops, y verifica su huella digital (SHA256). Si una descarga no coincide, la rechaza.
4. **Python**: instala Python 3.12.12 dentro del laboratorio, aislado del resto del sistema.
5. **Laboratorio**: crea los entornos, registra los kernels de Jupyter, detecta los terminales de MetaTrader, crea su llave de cifrado y registra la bóveda en Obsidian.
6. **Accesos directos**: crea *"QuantLab - Instalar o actualizar"* y *"QuantLab - Administración"* en el Escritorio y en el menú Inicio.

La primera vez tarda entre 5 y 10 minutos. Al final debe leer **"QuantLab listo"**. Los avisos amarillos sobre Git o credenciales son normales en una primera instalación.

### 5.4 Respaldar la llave (paso crítico)

Pulse **Windows + R**, escriba `%APPDATA%\QuantLab\age` y pulse Enter. Abra `keys.txt` con el Bloc de notas y copie **todo** su contenido en su gestor de contraseñas o en otro lugar seguro fuera del computador.

Sin esa llave no podrá leer sus credenciales en otro computador. Nunca la suba a GitHub ni la pegue en un chat.

### 5.5 Publicar en GitHub como repositorio privado

1. Abra **GitHub Desktop** e inicie sesión con su cuenta de GitHub.
2. Menú **File → Add local repository** y elija la carpeta `quantlab` que **contiene directamente** `AGENTS.md` (nunca la carpeta que la contiene). Si elige una carpeta de más arriba, el laboratorio quedará un nivel adentro del repositorio: no recibirá actualizaciones y no se podrá instalar en otro PC. El diagnóstico lo detecta como "estructura anidada".
3. Le dirá que no es un repositorio: pulse **create a repository**, deje *Git ignore* y *License* en **None** y créelo.
4. Pulse **Publish repository** y deje marcada **Keep this code private**.

### 5.6 Abrir la bóveda en Obsidian

Abra Obsidian. Si es la primera vez que lo usa, verá una pantalla de bienvenida: elija **Abrir una carpeta como bóveda → Abrir** y seleccione la subcarpeta **`vault`** (no la carpeta `quantlab` completa). Si le pregunta si confía en el autor, acepte: el laboratorio solo usa funciones propias de Obsidian.

### 5.7 Abrir el laboratorio en Claude Code

1. Abra **Claude Desktop** y pulse la pestaña **Code**. Si estaba abierto durante la instalación, ciérrelo y ábralo de nuevo.
2. Debajo del cuadro de texto verá dos controles. El primero, **"Esta computadora"**, es el entorno correcto: déjelo así.
3. Pulse **"Elige una carpeta"** y seleccione la carpeta `quantlab` (la que contiene `CLAUDE.md`).
4. Escriba: **"lee CLAUDE.md y ejecuta ./lab doctor"** y pulse Enter.

El agente le mostrará una tabla de diagnóstico. Si todo dice *ok*, la instalación está completa.

---

## 6. Credenciales de MetaTrader y seguridad

### 6.1 Guardar o actualizar una cuenta

La forma más sencilla es la **app de administración** (ver 7.2), pestaña **Credenciales**:

1. Escriba un **nombre** para la cuenta (letras, números y guiones, sin espacios; por ejemplo `icm-demo`).
2. Indique si es **demo** o **real**.
3. Escriba el **login** (número de cuenta), el **servidor** tal como aparece en MetaTrader (por ejemplo `ICMarketsSC-Demo`) y la **contraseña**.
4. Pulse **Guardar cifrada**. Si el nombre ya existía, se actualizan sus datos.
5. En GitHub Desktop, haga commit y **Push**. El archivo `secrets\mt5.yaml` viaja cifrado.

También puede hacerlo en una consola abierta en la carpeta del laboratorio: `lab.cmd secrets set-mt5 mi-cuenta-demo`. La contraseña no se verá al escribirla; es normal.

Nunca escriba contraseñas en el chat de Claude: el agente tiene prohibido usarlas y le indicará la app.

### 6.2 Consultar, clasificar, eliminar y cambiar la llave

Todo está en la pestaña **Credenciales** de la app:

- **Ver** las cuentas guardadas (solo sus nombres y tipo; nunca las contraseñas).
- **Clasificar** una cuenta como demo o real. Es importante: desde la Fase 3, el agente solo podrá operar en el probador o en cuentas demo.
- **Eliminar** una cuenta (pide confirmación).
- **Cambiar la llave** de cifrado si sospecha que quedó expuesta: se crea una nueva y se vuelve a cifrar todo. Después debe respaldar la llave nueva y copiarla a sus otros computadores. La anterior queda guardada junto a ella por seguridad.

### 6.3 Reglas de oro

- La llave (`keys.txt`) va en su respaldo personal, nunca en GitHub ni en un chat.
- Las contraseñas se escriben solo en la app de administración o en la consola, nunca en el chat de Claude.
- El repositorio de GitHub debe ser **privado**.
- El agente tiene prohibido descifrar credenciales, imprimirlas o escribirlas en la wiki. Si alguna vez le pide verlas, debe negarse.

---

## 7. El día a día

### 7.1 La rutina

1. **Abra Claude Desktop → Code → su sesión** (o una nueva con la carpeta `quantlab`). El agente revisa la salud del laboratorio automáticamente.
2. **Tenga Obsidian abierto al lado** para ver crecer la wiki mientras el agente trabaja.
3. **Trabaje conversando.** Pida, revise, corrija, decida.
4. **Al terminar, abra GitHub Desktop y pulse Push.** Su trabajo queda respaldado en la nube.
5. **De vez en cuando, abra la app de administración** (7.2) para revisar el estado y, si agregó libros o datos, crear un respaldo.

### 7.2 La app de administración

Es el tablero de control del laboratorio. Se abre con el acceso directo **"QuantLab - Administración"** del Escritorio o del menú Inicio, y aparece en su navegador. Es solo una ventana: el laboratorio funciona igual con ella cerrada, y todo lo que hace también se puede pedir a Claude Code.

| Sección | Para qué sirve |
| --- | --- |
| Estado | Diagnóstico con semáforos (✓ correcto, ! aviso, ✗ problema) y la solución de cada punto. Botones para actualizar o reparar el laboratorio y abrir la wiki en Obsidian. Perfil de hardware y migraciones |
| Manual | Este manual completo, con buscador |
| Disco y memoria | Cuánto ocupa cada parte del laboratorio (gráfico y tabla) y cuánta memoria usan sus procesos: Jupyter, apps, terminales de MetaTrader |
| Credenciales | Agregar, actualizar, clasificar (demo o real) y eliminar cuentas; cambiar la llave |
| Terminales MT5 | Detectar terminales y marcarlos como demo o real |
| Biblioteca | Libros y papers procesados, pendientes y páginas por revisar; perfil de extracción; comparar perfiles; probar una búsqueda (ver 8.8) |
| Respaldo | Elegir la carpeta de respaldo, crear respaldos y restaurarlos (ver 12.5) |
| Modelo de IA | Modelo por defecto, estado de los adaptadores y procedimientos del agente |

Junto a ella está el **Explorador de resultados** (acceso directo *"QuantLab - Resultados"*), descrito en 9.5.

Por seguridad, la app solo responde en su propio computador: nadie en su red puede abrirla. Cerrar la pestaña del navegador no la apaga; si quiere apagarla del todo, en una consola: `lab.cmd stop admin`.

### 7.3 Los modos de permisos

Debajo del cuadro de texto hay un selector que define cuánta autonomía tiene el agente:

| Modo | Qué hace | Cuándo usarlo |
| --- | --- | --- |
| Manual | Pide permiso antes de editar archivos o ejecutar comandos | Sus primeras sesiones, para aprender cómo trabaja |
| Aceptar ediciones | Edita sin preguntar, pero pide permiso para comandos | Cuando confía en sus cambios de archivos |
| Plan | Explora y propone un plan sin modificar nada | Tareas complejas, antes de ejecutar |
| Automático | Actúa solo; un filtro de seguridad revisa cada acción | Cuando ya está cómodo y quiere velocidad |

Las protecciones del laboratorio (no descifrar credenciales, no cambiar sus reglas sin permiso) se mantienen en todos los modos.

### 7.4 Cómo pedir las cosas

Hable como hablaría con un colega. Sea específico en el objetivo y deje los detalles técnicos al agente. Algunos ejemplos:

- *"¿Qué sabemos en la wiki sobre el Deflated Sharpe Ratio?"*
- *"Ingiere vault/raw/papers/bailey-2014-deflated-sharpe.pdf"*
- *"Quiero investigar si el RSI de 2 periodos tiene ventaja en EURUSD H1"*
- *"Crea un notebook que compare la volatilidad de EURUSD y GBPUSD"*
- *"Esa explicación de la página de momentum no está clara, reescríbela"*

Si el agente no hace lo que esperaba, dígaselo con naturalidad: *"no, eso no; lo que quiero es..."*. Puede detenerlo en cualquier momento con la tecla **Esc**.

---

## 8. Trabajar con la wiki

### 8.1 Cómo está organizada

| Carpeta | Qué contiene |
| --- | --- |
| `fuentes\` | Una ficha por cada libro, paper o artículo ingerido |
| `autores\` | Los autores relevantes |
| `conceptos\` | Ideas y definiciones (Sharpe ratio, sobreajuste...) |
| `metodos\` | Técnicas aplicables (walk-forward, bootstrap...) |
| `estrategias\` | Estrategias de trading, con su estado y su historial |
| `experimentos\` | Un informe por cada experimento propio |
| `preguntas\` | Preguntas abiertas y contradicciones por resolver |
| `sintesis\` | Comparaciones y conclusiones que cruzan varias fuentes |

Tres archivos especiales coordinan todo: **`index.md`** es el catálogo de todas las páginas; **`log.md`** es la bitácora de todo lo que se ha hecho; **`overview.md`** es el panorama general.

### 8.2 Cómo se garantiza la exactitud

La wiki es tan valiosa como confiable. Por eso el agente sigue reglas estrictas:

- **Toda afirmación lleva cita**, con página: *(fuente, p. 152)*.
- **Lo que no viene de una fuente se marca**: **[inferencia]**, **[hipótesis]** u **[opinión del usuario]**.
- **Las fórmulas se copian exactas**, con su página.
- **Las contradicciones no se borran**: se muestran ambas versiones con sus citas y se abre una página en `preguntas\`.
- **Cada página declara su estado** (borrador, revisado, validado) y **su confianza** (baja, media, alta). Solo usted, o un experimento propio, puede marcar algo como *validado*.

Su mejor control de calidad es verificar de vez en cuando una cita contra la fuente original.

### 8.3 Agregar conocimiento: ingerir una fuente

1. Ponga el archivo en la subcarpeta correcta de `vault\raw\` (`papers`, `libros`, `articulos`...) con un nombre claro: `autor-año-titulo.pdf`, en minúsculas y con guiones.
2. En Claude Code: *"ingiere vault/raw/papers/autor-año-titulo.pdf"*.
3. El agente le resumirá las ideas clave y le preguntará qué enfatizar. Respóndale con sus prioridades.
4. Luego creará la ficha de la fuente y las páginas de conceptos, las enlazará, actualizará el índice y la bitácora, y hará commit.

No adjunte los PDF en el chat: deben vivir en `vault\raw\` para que las citas apunten a algo permanente.

Los PDF de `libros` y `papers` los convierte primero la biblioteca (8.8), en segundo plano. Los libros completos se ingieren capítulo por capítulo, nunca de golpe: *"ingiere el capítulo 3 de <libro>"*.

### 8.4 Estudiar sin ejecutar nada

Cuando está leyendo un libro y quiere más claridad sobre un tema, o entender cómo se relaciona con lo que ya existe, pídalo con naturalidad: *"estoy leyendo el capítulo 7 de López de Prado y no entiendo el purging; ¿cómo se relaciona con lo que tenemos?"*.

El agente activa el **modo estudio**: explica el tema a su nivel, lo conecta con la wiki, con los libros y con sus experimentos previos, y le dice qué falta. No ejecuta código ni experimentos, y no escribe en la wiki salvo que usted se lo pida. Cada afirmación viene marcada según su origen:

- **[fuente]**: lo dicen sus libros o papers, con cita y página.
- **[evidencia propia]**: lo mostraron sus experimentos.
- **[conocimiento general, no está en tus fuentes]**: lo aporta el agente.

Para tener la garantía de que nada se modifica, ponga Claude Code en modo **Plan** durante estas sesiones.

### 8.5 Consultar

Pregunte con naturalidad: *"¿qué dice la wiki sobre...?"*. El agente consulta el índice, lee las páginas relevantes (y, si hace falta, busca el pasaje literal en la biblioteca) y responde con citas, separando lo que dicen las fuentes, lo que concluyeron sus experimentos y lo que él deduce. Si la wiki no tiene la respuesta, se lo dirá y le propondrá qué fuente ingerir o qué experimento correr. Si la respuesta es valiosa, le ofrecerá guardarla en `sintesis\`.

### 8.6 Editar, corregir, fusionar, renombrar y eliminar

Pídalo en lenguaje natural: *"corrige en la página X que..."*, *"agrega a la página Y..."*, *"fusiona A con B"*, *"renombra Z"*, *"elimina tal página"*.

El agente sigue siempre el mismo ciclo: localiza el texto, le muestra el antes y el después, espera su confirmación, aplica el cambio, verifica y lo registra. Algunos detalles:

- Las **correcciones** dejan constancia en la propia página, y se aplican también donde el error se haya repetido.
- **Eliminar** significa **archivar**: la página sale del índice y se guarda en `wiki\_archivo\` como historial. Además, todo queda en el historial de GitHub.
- **Renombrar** actualiza automáticamente todos los enlaces que apuntaban a la página.

### 8.7 Auditar

Pida de vez en cuando *"haz una auditoría de la wiki"*. El agente revisará enlaces rotos, páginas huérfanas, contradicciones, afirmaciones superadas y conceptos sin página, corregirá lo mecánico y le propondrá lo demás.

### 8.8 La biblioteca de PDFs

La wiki guarda lo que usted ya entendió; la **biblioteca** guarda los libros y papers completos para encontrar el pasaje exacto. Funcionan juntas: el agente consulta primero la wiki y, cuando necesita la cita literal o verificar una página, busca en la biblioteca.

**Agregar un libro o paper.** Copie el PDF en `vault\raw\libros` (o `vault\raw\papers`). Nada más. Cada 15 minutos, con el equipo enchufado, una tarea de Windows revisa la bandeja y procesa lo nuevo en segundo plano, sin ventanas. Un libro de 400 páginas puede tardar desde unos minutos hasta muchas horas, según el perfil y el computador; si apaga el equipo a mitad, la próxima vez continúa donde quedó. El avance se ve en la app de administración, pestaña **Biblioteca**: qué libro se está procesando, en qué página va, cuántos segundos tarda cada página en su PC y cuánto falta para ese libro y para toda la bandeja.

**Qué hace con cada página.** Reconoce la estructura de la página y aplica a cada parte la herramienta adecuada: el texto se lee tal cual; las páginas escaneadas pasan por reconocimiento óptico (OCR); las tablas se reconstruyen con sus filas y columnas; las fórmulas se convierten a LaTeX; las figuras se guardan como imagen y su texto queda enlazado. El resultado vive en `vault\raw\_procesado\<libro>\`, con una marca de página en cada página original, para poder citar *(libro, página)*.

**Páginas por revisar.** Si una página sale dudosa (OCR de mala calidad, una fórmula que no se pudo convertir, texto que parece perdido), queda marcada. La pestaña Biblioteca lista esas páginas; el agente las contrasta con el PDF antes de citar de ellas.

**Elegir el perfil de extracción.** Hay tres perfiles, del más rápido al más completo:

| Perfil | Qué incluye | Cuándo conviene |
| --- | --- | --- |
| Rápida | Texto, tablas en modo rápido y OCR | Libros con poca matemática, o un PC lento |
| Fórmulas (por defecto) | Además, fórmulas a LaTeX y tablas en modo preciso | Libros cuantitativos |
| Completa | Además, una descripción en texto de cada figura | Libros con muchos gráficos que importan |

Para decidir con sus propios libros, pulse **Comparar perfiles con mis PDFs** en la pestaña Biblioteca (o pídale a Claude Code *"compara los perfiles de extracción con mis PDFs"*). Se toma una muestra de páginas con fórmulas, tablas, escaneos y texto, se procesa con cada perfil y se abre un informe en el navegador: la página original junto a lo que sacó cada perfil y el **tiempo estimado para toda su biblioteca en este computador**. Sus libros no salen de su PC. Después elija el perfil en la misma pestaña; cambiarlo reprocesa la biblioteca en segundo plano.

**Buscar.** Pregúntele a Claude Code: *"busca en mis libros qué dicen sobre el purging"*. La búsqueda combina el significado de la pregunta (funciona en español aunque el libro esté en inglés) con las palabras exactas, y ordena los resultados con un segundo modelo. Cada resultado trae su cita: `([[libro]], p. 152)`. También puede probar una búsqueda en la pestaña Biblioteca.

**Qué se lleva a la wiki.** El agente no copia los libros a la wiki: cuando encuentra algo valioso que no está, le ofrece incorporarlo resumido con sus palabras y con la cita.

**Los modelos y sus licencias.** Todos son gratuitos, corren en su PC y tienen licencias abiertas que permiten el uso en una organización. La licencia de cada uno queda anotada junto a su versión en `config\modelos.lock.yaml` y se puede consultar con `lab.cmd biblioteca modelos`.

| Modelo | Publica | Tarea | Licencia |
| --- | --- | --- | --- |
| Docling Layout Heron | IBM | Reconocer la estructura de cada página | Apache 2.0 |
| TableFormer (docling-models) | IBM | Reconstruir tablas | CDLA Permissive 2.0 |
| CodeFormula V2 | IBM | Fórmulas a LaTeX | CDLA Permissive 2.0 |
| SmolVLM 256M | Hugging Face | Describir figuras (perfil Completa) | Apache 2.0 |
| RapidOCR (PP-OCR) | Baidu / RapidAI | Leer páginas escaneadas | Apache 2.0 |
| BGE-M3 | BAAI | Buscar por significado, en varios idiomas | MIT |
| BGE Reranker v2 M3 | BAAI | Reordenar los resultados | Apache 2.0 |

**Calidad medida.** Al ingerir un capítulo, el agente agrega unas preguntas de prueba con su página correcta. `lab.cmd biblioteca evaluar` mide si la búsqueda las encuentra; cualquier cambio de modelo o de parámetros se acepta solo si no empeora esa medida.

**Privacidad y portabilidad.** Todo se procesa en su computador, sin enviar los libros a ningún servicio. Los modelos se descargan una vez por PC (unos 7 GB; solo los archivos que el laboratorio usa) con su versión exacta fijada, así que otro PC usa exactamente los mismos. Los PDF y lo procesado no van a GitHub (por tamaño y derechos de autor): viajan en el respaldo (12.5).

---

## 9. Hacer una investigación

Una investigación en QuantLab sigue el protocolo de un laboratorio profesional. Usted solo dice *"quiero investigar..."*; el agente conduce el proceso y le pide su decisión en los momentos clave.

### 9.1 Los tres periodos

Todo experimento divide la historia en tres tramos, fijados antes de mirar los datos:

| Periodo | Para qué sirve | Cuántas veces se usa |
| --- | --- | --- |
| In-sample (entrenamiento) | Diseñar y ajustar la estrategia | Las que haga falta |
| Out-of-sample (validación) | Validar la variante elegida en el in-sample | Siempre una vez (nunca queda sin usar); más veces solo si usted insiste, como máximo 3 |
| Hold-out (sellado) | Decidir si la estrategia tiene edge | Una sola vez, al final |

Probar muchas variantes en el in-sample hace que alguna parezca buena por azar. Por eso el laboratorio "desinfla" el resultado del in-sample según el número de pruebas (Deflated Sharpe Ratio): más pruebas exigen un resultado más fuerte. El out-of-sample se evalúa una vez, sin que usted tenga que autorizarlo, y nadie puede mirar sus datos antes; si usted insiste en usarlo otra vez, desde el segundo uso también se reporta desinflado. El hold-out se abre con su autorización expresa y queda registrado. Si la estrategia falla allí, no se ajusta y se repite: se rechaza o se formula una hipótesis nueva con otro periodo.

Los experimentos trabajan con granularidad de **tick** o de **1 minuto**. Si una estrategia diseñada con velas de 1 minuto depende de lo que ocurre dentro de la vela, se confirma con ticks reales.

### 9.2 Las etapas

1. **Antecedentes.** Qué se sabe, qué se probó antes, y si el hold-out previsto ya fue usado por otros experimentos.
2. **Pre-registro.** Hipótesis, mecanismo económico, universo (instrumentos y temporalidades), granularidad, los tres periodos, métrica y criterio de rechazo, presupuesto de variantes y modelo de costos. Se guarda con commit antes de ejecutar nada.
3. **Ejecución en in-sample**, registrando cada variante.
4. **Diagnósticos de la variante elegida**, en el in-sample: prueba de anticipación y sensibilidad al spread (9.3).
5. **Validación en out-of-sample**, una vez.
6. **Control de sesgos** (9.3) y revisión crítica independiente.
7. **Hold-out**, una sola vez.
8. **Decisión y documentación**, con la puerta de salida.

### 9.3 Protección contra sesgos

El más peligroso es el **sesgo de anticipación** (look-ahead): usar sin darse cuenta información que aún no existía en el momento de operar. El laboratorio lo detecta con la **prueba de truncamiento**, que corre sola en MetaTrader: hace el backtest con todo el in-sample y otra vez cortándolo en una o más fechas. Sin información del futuro, todas las operaciones anteriores al corte tienen que salir idénticas; si alguna cambia, la estrategia está "viendo el futuro" y no puede declararse ganadora.

La **sensibilidad al spread** mide cuánto depende el resultado del costo de operar, con el spread histórico multiplicado (por defecto la mitad, igual, 1.5, 2 y 3 veces). Hay dos métodos:

- **Rápido (por defecto).** Toma las operaciones del backtest que ya se hizo y recalcula cada una con el spread de su minuto multiplicado. Tarda segundos y no copia historiales. Es una aproximación: no ve operaciones que con otro spread se habrían abierto o cerrado de otra forma (por ejemplo, un stop muy cercano que se habría activado).
- **Exacto (si usted lo pide).** Crea en MetaTrader copias del instrumento con el spread multiplicado, sin tocar las velas, y repite el backtest en cada una. Es fiel, pero tarda un backtest por escenario: *"mide la sensibilidad al spread con el método exacto"*.

El informe muestra el resultado de cada escenario y el **factor de quiebre**: a partir de cuántas veces el spread la estrategia deja de ganar. Un factor de quiebre cercano a 1 es señal de fragilidad. Puede pedir otros factores: *"prueba el spread entre 0.8 y 4 veces"*.

Además, cada experimento completa una lista de verificación con evidencia: pruebas múltiples, selección de periodos, sobreajuste, costos realistas, dependencia de pocas operaciones, fugas de información en modelos de aprendizaje automático, calidad de datos, supervivencia y granularidad. Un experimento solo puede concluir que **hay edge** si superó la prueba de truncamiento, completó la lista, pasó el hold-out y resistió la revisión crítica de un segundo agente que intenta refutarlo. Esta **puerta de salida** la aplica el código: si falta algo, el resultado queda como *inconcluso*, y ningún experimento se cierra sin haber evaluado su out-of-sample.

### 9.4 Dónde quedan los resultados

Los números no van a la wiki, porque la contaminarían con ruido y con resultados que parecen conocimiento sin serlo. Viven en el **registro de resultados** (carpeta `experiments\`): cada corrida con su estrategia, parámetros, versión del código, datos, periodo, granularidad, costos y métricas por portafolio, por instrumento y por temporalidad. Sirve igual para estrategias de un solo activo o de varios.

En la wiki queda el conocimiento: la ficha de cada estrategia (qué explota, cómo funciona, su universo, su estado y sus lecciones) y un bloque de resultados que el laboratorio genera automáticamente con las cifras de validación y hold-out, ya desinfladas. Nadie lo escribe a mano.

El agente no emite recomendaciones de inversión: el laboratorio es una herramienta de investigación.

### 9.5 En la práctica: datos, probador y explorador

Usted conversa; el agente usa sus herramientas. Un recorrido típico:

1. *"Quiero investigar si un cruce de medias tiene ventaja en EURUSD H1"*. El agente revisa la wiki, consulta cuánta historia ofrece su broker y le propone el pre-registro con los tres periodos. Usted lo aprueba y el agente lo guarda con commit.
2. El agente **descarga los datos**, escribe o adapta el EA en `mql\experts`, lo compila y corre las variantes en el **in-sample**. Antes de cada backtest le pedirá permiso para cerrar MetaTrader si está abierto.
3. Cuando haya elegido una variante, el agente corre la prueba de anticipación y la sensibilidad al spread, y luego la evalúa **una vez en el out-of-sample**, sin pedirle autorización. Si después usted quiere evaluarla otra vez, debe **insistir**: se autoriza en el **Explorador de resultados**, sección *Experimentos y autorizaciones*, escribiendo el motivo y confirmando (como máximo 3 usos). El agente no puede autorizarse a sí mismo.
4. Con el resultado y la lista de control de sesgos completa, usted decide si **autoriza el hold-out**, una sola vez.
5. El agente documenta en la wiki las conclusiones y las lecciones; los números aparecen solos en la ficha de la estrategia.

El **Explorador de resultados** tiene cuatro secciones:

| Sección | Para qué sirve |
| --- | --- |
| Corridas | Todas las corridas con filtros por experimento, periodo e instrumento; detalle con métricas, curva de capital, desglose por instrumento y trazabilidad |
| Comparar | Hasta seis curvas de capital superpuestas, con su tabla |
| Experimentos y autorizaciones | Estado de cada experimento y el botón para insistir en otro uso del out-of-sample o autorizar el hold-out |
| Datos | Datos descargados, con su calidad y la hora del servidor |

Los sellos no son solo reglas: el código del laboratorio impide leer el hold-out sellado desde cualquier otro análisis, impide mirar el out-of-sample antes de su evaluación, impide repetirlo sin su autorización y calcula el DSR.

---

## 10. Notebooks, aplicaciones y código externo

### 10.1 Pedirlos al agente

- *"Crea un notebook para analizar..."* → aparece en `notebooks\<nombre>\`, conectado al kernel correcto.
- *"Crea una app de Streamlit que..."* → aparece en `apps\streamlit\<nombre>\`, con su entorno.

### 10.2 Abrir Jupyter usted mismo

En una consola abierta en la carpeta `quantlab`:

```
lab.cmd jupyter
```

Se abre JupyterLab en el navegador. Para la interfaz clásica de Jupyter Notebook: `lab.cmd jupyter --classic`. Para cerrarlo, vuelva a la consola y pulse **Ctrl+C**.

Si ya tenía Jupyter (por ejemplo con Anaconda o VS Code), también puede usarlo: verá los kernels **QuantLab (...)** en su lista y funcionarán aislados, con los paquetes del laboratorio.

### 10.3 Abrir una app de Streamlit

Pídaselo al agente (*"abre la app X"*) o, en una consola:

```
lab.cmd run nombre-de-la-app
```

Se abre en el navegador, en un puerto libre. Puede tener varias abiertas a la vez, e incluso convivir con otro Streamlit que ya tuviera.

### 10.4 Traer trabajo externo

Notebooks, apps o código MQL5 (expertos, indicadores, scripts) creados fuera del laboratorio o descargados de internet se integran así: *"integra este notebook: C:\ruta\archivo.ipynb"* (o una carpeta, o un archivo .mq5). Diga también de dónde viene. El agente:

1. **Lo importa**: lo copia al lugar correcto sin tocar el original y registra su procedencia con huella digital.
2. **Revisa su seguridad** antes de ejecutar nada: código que accede a internet, borra archivos, ejecuta programas, usa DLL o envía órdenes. Le explica lo que encontró.
3. **Lo hace funcionar**: crea su entorno y adapta las rutas.
4. **Evalúa su conocimiento**: qué implementa, si complementa o contradice la wiki, y le propone páginas nuevas.

Una regla importante: **el código ajeno no prueba que algo funcione**. Entra a la wiki como borrador de confianza baja, y las rentabilidades que prometa su autor se marcan como *no verificadas* hasta que un experimento propio las confirme.

Sobre MQL5: los archivos MQL4 se rechazan porque no son compatibles con MetaTrader 5, y un `.ex5` sin su código fuente se acepta pero queda marcado como *no auditable*.

---

## 11. Cómo evoluciona el laboratorio

### 11.1 Independiente del modelo de IA

El modelo por defecto es **Claude Opus 5.5**, pero el laboratorio no depende de él. Sus reglas (`AGENTS.md`), sus procedimientos (`.agents\skills\`) y sus herramientas están en formatos abiertos. Si cambia de versión de modelo, o incluso de proveedor (Gemini, ChatGPT), se regeneran los adaptadores y se corren las evaluaciones para confirmar que todo sigue funcionando. Ese cambio se trata como cualquier otro cambio del harness.

### 11.2 Cómo cambian las reglas

El harness no es fijo: mejora con el uso, de forma controlada.

1. El agente (o usted) detecta que una regla, un procedimiento o una plantilla podría mejorar, y lo propone con evidencia.
2. **Usted aprueba o rechaza.** Sin su aprobación no hay cambio.
3. El cambio se documenta en un **ADR** dentro de `harness\decisions\`: contexto, decisión, alternativas y consecuencias.
4. Sube la **versión** del harness (`harness\VERSION`) y se anota en `harness\CHANGELOG.md`.
5. Se corren las **evaluaciones** (`harness\evals\`): casos de prueba que verifican que el agente no empeoró en algo que antes hacía bien.

Las versiones siguen la convención *mayor.menor.parche*: un parche aclara redacción, una versión menor agrega una regla o procedimiento, y una mayor exige migrar páginas existentes.

Así, en cualquier momento puede responder a la pregunta *"¿por qué el laboratorio funciona así?"* leyendo su historia.

---

## 12. Actualizar, reparar, mudarse y desinstalar

### 12.1 Actualizar

Doble clic en el acceso directo **"QuantLab - Instalar o actualizar"**. Trae los cambios de GitHub, actualiza las herramientas y deja todo en orden. Si tiene cambios sin subir, no descarga código nuevo y se lo avisa: haga commit y Push en GitHub Desktop, y vuelva a ejecutarlo.

### 12.2 Reparar

Si algo se comporta de forma extraña, ejecute el mismo acceso directo. Para una reparación profunda que reconstruye todos los entornos desde cero, abra una consola en la carpeta `quantlab` y escriba:

```
QuantLab-Setup.cmd -repair
```

Si el laboratorio detecta que la carpeta cambió de lugar, que cambió el usuario de Windows o la versión de Python, se repara solo.

### 12.3 Mudarse a otro computador

**Con todo su contenido (migración total).**

En el computador actual:

1. En GitHub Desktop, haga commit de lo pendiente y pulse **Push origin**.
2. En la app de administración, pestaña **Respaldo**, pulse **Crear respaldo ahora** y espere a que Google Drive (u OneDrive) termine de sincronizarlo.
3. Tenga a mano su llave de cifrado (la línea que empieza con `AGE-SECRET-KEY-`, en su gestor de contraseñas).

En el computador nuevo:

1. Descargue solo el archivo `QuantLab-Setup.cmd` desde su repositorio en GitHub (web de GitHub → el archivo → botón de descarga) y ejecútelo con doble clic. Le pedirá la dirección del repositorio (por ejemplo `https://github.com/usuario/quantlab.git`) y que inicie sesión en GitHub en el navegador.
2. Cuando le pida la llave, pegue la línea `AGE-SECRET-KEY-...`.
3. Si Google Drive u OneDrive ya sincronizó la carpeta `Respaldos-QuantLab`, el instalador **la encuentra sola y restaura lo que falta**: libros, libros procesados, índice de la biblioteca, datos de mercado y artefactos de experimentos. Si todavía no estaba, elija la carpeta después en la pestaña **Respaldo** y pulse **Restaurar** (12.5).
4. Instale MetaTrader 5 de su bróker, inicie sesión con "Guardar contraseña" y vuelva a ejecutar el instalador para que lo detecte; llegará ya clasificado como demo o real.

El instalador solo restaura respaldos **de este mismo laboratorio**: cada respaldo lleva la identidad del laboratorio (el primer commit de su repositorio), así que nunca mezcla contenido de otro.

**Solo la tecnología, empezando de cero (plantilla limpia).** Sirve para empezar otro laboratorio sin nada de su trabajo, o para compartir la herramienta sin entregar sus investigaciones.

1. En la app de administración, pestaña **Respaldo**, sección *Llevar el laboratorio a otro PC*, pulse **Crear plantilla limpia** (o `lab.cmd plantilla ..\quantlab-nuevo`).
2. La plantilla lleva el código, las reglas del agente, las habilidades, la documentación y las versiones fijadas de herramientas y modelos. **No lleva**: la wiki (queda vacía, con su índice y plantillas), los PDFs, los experimentos, sus notebooks, apps y EA propios, las credenciales cifradas, la llave pública de cifrado, ni la clasificación de sus cuentas y terminales. Empieza un repositorio nuevo **sin historial**, así que tampoco viaja nada de commits anteriores.
3. Antes de entregarla, el laboratorio verifica que no contenga secretos, archivos de las carpetas de contenido ni ningún identificador suyo (alias de cuentas y terminales, llave pública, nombres de estrategias y experimentos). Si encuentra algo, **no crea la plantilla** y dice qué encontró.
4. **Todavía en el computador actual**, súbala a GitHub como un repositorio nuevo: GitHub Desktop → **File → Add local repository** → la carpeta de la plantilla → **Publish repository** (marque *Private*). Así el computador nuevo no necesita nada instalado previamente.
5. **En el computador nuevo**, que no necesita tener nada del laboratorio: descargue `QuantLab-Setup.cmd` desde ese repositorio nuevo en la web de GitHub y ejecútelo con doble clic; cuando pida la dirección del repositorio, indique la del nuevo. Creará una llave de cifrado **nueva** para ese laboratorio. Instale MetaTrader 5, cargue sus credenciales en la app y elija una carpeta de respaldo **nueva** (el laboratorio no acepta la carpeta de respaldos de otro).

### 12.4 Desinstalar

1. **Respalde la llave** si aún no lo hizo.
2. Borre la carpeta del laboratorio.
3. Borre `%LOCALAPPDATA%\QuantLab` y `%APPDATA%\QuantLab` (pegue cada ruta en **Windows + R**).
4. En `%APPDATA%\jupyter\kernels`, borre las carpetas que empiezan por `quantlab-`.
5. Borre los accesos directos del Escritorio y de la carpeta QuantLab del menú Inicio.
6. En Obsidian, quite la bóveda de la lista.

Sus otros programas quedan exactamente como estaban.

### 12.5 Respaldo de lo que no viaja en GitHub

GitHub guarda el código, la wiki y el registro de resultados, pero no los archivos grandes: datos de mercado, libros, libros procesados, el índice de la biblioteca y artefactos de experimentos. Para esos está el respaldo:

1. En la app de administración, pestaña **Respaldo**, elija una **carpeta de respaldo** fuera del laboratorio: un disco externo, o una carpeta de OneDrive o Google Drive (sincronizada solo como destino; el laboratorio sigue fuera de ella).
2. Desde ese momento el laboratorio se respalda **solo, cada domingo** (con el equipo encendido y enchufado), y únicamente si algo cambió desde el último respaldo. También puede pulsar **Crear respaldo ahora** cuando agregue libros o datos importantes. Se conservan los últimos respaldos (5 por defecto).
3. Para **restaurar**, elija un respaldo y confirme. Solo se recupera lo que falta; lo que exista con otro contenido no se toca, salvo que marque *Reemplazar*. Cada archivo se verifica con su huella digital.

La llave de cifrado **no** va en el respaldo, a propósito: se respalda aparte, en su gestor de contraseñas.

Al restaurar en otro PC, la biblioteca reutiliza lo ya procesado: si el índice fue creado con los mismos modelos, se usa tal cual; si no, se reconstruye solo a partir del texto procesado, sin volver a leer los PDF.

### 12.7 Protecciones automáticas al subir a GitHub

- **Revisor de secretos.** Antes de cada commit, el laboratorio revisa los archivos que se van a subir. Si encuentra algo que parece una contraseña, un número de cuenta de MetaTrader, una llave de cifrado o un archivo de credenciales sin cifrar, **bloquea el commit** y le dice qué archivo y qué línea. Las credenciales se guardan siempre cifradas, desde la app de administración.
- **Notebooks sin resultados.** Al subir un notebook, se quitan sus salidas (tablas, gráficos, números): en GitHub queda solo el código, y en su PC el notebook conserva todo. Así no se suben por error datos de cuentas o resultados.
- **Pruebas en Windows.** Cada cambio que llega a GitHub se prueba solo en una máquina Windows de GitHub (con MetaTrader y modelos simulados). Si algo falla, se ve en la pestaña *Actions* del repositorio antes de que llegue a su PC.

### 12.6 Migraciones automáticas

Cuando una versión nueva del laboratorio necesita transformar algo existente, lo hace con una **migración**: el instalador la aplica una sola vez, en orden, incluso si salta varias versiones. Antes crea un punto de restauración y, si algo falla, vuelve al estado anterior y lo informa. Si tiene cambios sin subir, la migración espera: haga commit en GitHub Desktop y vuelva a ejecutar el instalador.

---

## 13. Solución de problemas

| Síntoma | Causa y solución |
| --- | --- |
| GitHub Desktop no deja hacer commit y muestra *"Commit BLOQUEADO: posibles secretos"* | El revisor encontró algo que parece una contraseña o un número de cuenta en los archivos a subir (12.7). Quítelo de ese archivo (las credenciales se guardan cifradas desde la app) y vuelva a intentarlo. Si es un falso positivo, pídale a Claude Code que lo revise. |
| GitHub Desktop muestra notebooks modificados que usted no tocó | Es la primera vez que se aplica la limpieza de salidas (12.7). Haga commit: en GitHub quedan sin resultados y en su PC no cambia nada. |
| *"Windows protegió su PC"* al abrir el instalador | Windows desconfía de archivos descargados. Pulse **Más información → Ejecutar de todas formas**, o desbloquee el zip antes de extraerlo (5.1). |
| *"... no se reconoce como un comando interno o externo"* | Escribió una ruta de carpeta en la consola. Las rutas van en **Windows + R** o en la barra del Explorador. Para abrir la llave desde la consola: `notepad "%APPDATA%\QuantLab\age\keys.txt"`. |
| `lab.cmd` muestra *"the following arguments are required"* | Falta indicar qué hacer. Ejemplo: `lab.cmd secrets set-mt5 mi-cuenta`. Vea la referencia rápida (sección 14). |
| Obsidian muestra una pantalla de bienvenida | Es su primer uso. **Abrir una carpeta como bóveda → Abrir** → subcarpeta `vault` (5.6). |
| Claude Code no permite elegir una carpeta local | Reinicie Claude Desktop después de instalar Git. Verifique que el primer control diga **"Esta computadora"**. |
| El diagnóstico reporta herramientas faltantes | Ejecute el acceso directo de instalación. Si persiste, un antivirus pudo bloquear una herramienta: revise su cuarentena. |
| El instalador no descarga cambios nuevos | Hay cambios sin subir. Haga commit y Push en GitHub Desktop y repítalo. |
| Aviso de que el laboratorio está dentro de OneDrive | Mueva la carpeta a `C:\Users\<usuario>\quantlab` y ejecute el instalador desde allí. |
| El diagnóstico dice *"estructura anidada"* o el instalador avisa que el repositorio empieza en otra carpeta | El repositorio de GitHub quedó en la carpeta que contiene al laboratorio. Pídale a Claude Code: *"sigue docs/migraciones/2026-12-03-raiz-del-repositorio.md"*. |
| La app de administración no abre | Pruebe en una consola `lab.cmd admin`: verá el error. Si dice que falta el entorno, ejecute el acceso directo de instalación. |
| El diagnóstico avisa de una *migración pendiente* | Suele ser porque había cambios sin subir. Haga commit y Push en GitHub Desktop y ejecute el acceso directo de instalación. |
| Aviso de cuentas o terminales *sin clasificar* | En la app, pestañas Credenciales y Terminales MT5, márquelos como demo o real. La clasificación se guarda en GitHub: haga commit y Push, y en otro PC ya no tendrá que repetirla. |
| En Claude Code, `/mcp` no muestra `quantlab-mt5`, o el diagnóstico dice *servidor MCP sin aprobar* | Ejecute el acceso directo de instalación y abra una sesión nueva de Claude Code en la carpeta del laboratorio. Si el diagnóstico dice que usted lo desactivó, actívelo en `/mcp` o en el panel Conectores. |
| *Carpeta de respaldo no disponible* | El disco externo está desconectado o la carpeta cambió. Conéctelo o elija otra carpeta en la pestaña Respaldo. |
| El agente dice que *el terminal está abierto* | El probador necesita MetaTrader cerrado. Ciérrelo usted o dele permiso al agente para cerrarlo. |
| *No se pudo conectar con el terminal* o *no tiene una sesión iniciada* | Abra MetaTrader, inicie sesión en su cuenta demo con **Guardar contraseña** marcado, y repita. |
| Un backtest dice *no está autorizado* o *presupuesto agotado* | Es el sello funcionando. Autorice en el Explorador de resultados si es su decisión, o elija fechas del in-sample. |
| Un PDF dejado en la bandeja no se procesa | Debe estar en `vault\raw\libros` o `vault\raw\papers` y el equipo enchufado. En la pestaña Biblioteca pulse **Procesar ahora**. Si dice que faltan modelos, ejecute el acceso directo de instalación. El registro está en `%LOCALAPPDATA%\QuantLab\logs\biblioteca.log` |
| La biblioteca marca páginas *por revisar* | Es una advertencia, no un error: esas páginas se extrajeron con dudas. Pídale a Claude Code que las contraste con el PDF, o pruebe el perfil *Completa* o *Fórmulas* si eran fórmulas |
| Algo falló y no sabe por qué | En Claude Code escriba: *"lee el último registro en %LOCALAPPDATA%\QuantLab\logs, dime qué falló y corrígelo"*. |

Regla general: ante cualquier duda, pregúntele al agente. Conoce el laboratorio, puede leer sus registros y corregir el problema.

---

## 14. Referencia rápida

### 14.1 Frases para Claude Code

| Para... | Escriba algo como |
| --- | --- |
| Revisar la salud del laboratorio | *"ejecuta ./lab doctor"* |
| Agregar una fuente | *"ingiere vault/raw/papers/archivo.pdf"* |
| Buscar en los libros | *"busca en mis libros qué dicen sobre..."* |
| Elegir el perfil de extracción | *"compara los perfiles de extracción con mis PDFs"* |
| Consultar | *"¿qué sabemos sobre...?"* |
| Estudiar | *"estoy leyendo X y no entiendo Y; ¿cómo se relaciona con lo que tenemos?"* |
| Corregir la wiki | *"corrige en la página X que..."* |
| Eliminar o fusionar | *"archiva la página X"*, *"fusiona A con B"* |
| Auditar | *"haz una auditoría de la wiki"* |
| Investigar | *"quiero investigar si..."* |
| Medir la sensibilidad al spread | *"prueba cómo cambia la estrategia con el spread entre 0.5 y 3 veces"* (añada *"con el método exacto"* si quiere repetir los backtests) |
| Saber qué falta para cerrar un experimento | *"¿qué le falta al experimento X para pasar la puerta de salida?"* |
| Insistir en otro uso del out-of-sample | Autorícelo usted en el Explorador de resultados, con el motivo |
| Crear un análisis | *"crea un notebook que..."* |
| Crear una aplicación | *"crea una app de Streamlit que..."* |
| Integrar algo externo | *"integra este notebook/app/EA: C:\ruta"* |
| Guardar el trabajo | *"haz commit de los cambios"* (y luego Push en GitHub Desktop) |

### 14.2 Comandos `lab.cmd`

Se escriben en una consola abierta en la carpeta `quantlab` (barra de direcciones del Explorador → `cmd` → Enter).

| Comando | Qué hace |
| --- | --- |
| `lab.cmd` (sin nada) | Muestra la ayuda con ejemplos |
| `lab.cmd admin` | Abre la app de administración |
| `lab.cmd doctor` | Diagnóstico completo |
| `lab.cmd secrets set-mt5 <nombre>` | Guarda o actualiza una cuenta de MetaTrader |
| `lab.cmd secrets list` | Lista las cuentas guardadas |
| `lab.cmd secrets set-tipo <nombre> demo` | Clasifica una cuenta como demo o real |
| `lab.cmd secrets remove <nombre>` | Elimina una cuenta |
| `lab.cmd secrets rotate` | Cambia la llave de cifrado |
| `lab.cmd info disco` / `lab.cmd info memoria` | Consumo de disco y de memoria |
| `lab.cmd hardware` | Perfil del PC y requisitos mínimos |
| `lab.cmd backup create` / `list` / `restore <archivo>` | Respaldo de lo que no viaja en GitHub |
| `lab.cmd plantilla <carpeta>` | Copia limpia de la tecnología del laboratorio, sin ningún contenido suyo |
| `lab.cmd obsidian abrir` | Abre la wiki en Obsidian |
| `lab.cmd run resultados` | Abre el explorador de resultados |
| `lab.cmd mt5 prueba-humo` | Prueba la cadena completa de MetaTrader con el EA de ejemplo |
| `lab.cmd mt5 info` | Servidor, tipo de cuenta y versión del terminal |
| `lab.cmd datos historia EURUSD` | Cuánta historia ofrece el broker |
| `lab.cmd exp listar` | Experimentos y su estado |
| `lab.cmd test` | Pruebas automáticas del laboratorio |
| `lab.cmd biblioteca estado` | Libros, pendientes, índice y modelos de la biblioteca |
| `lab.cmd biblioteca buscar "pregunta"` | Búsqueda citada en la biblioteca |
| `lab.cmd biblioteca comparar` | Compara los perfiles de extracción con sus PDFs |
| `lab.cmd biblioteca prueba-humo` | Prueba la cadena completa de la biblioteca con un PDF de prueba |
| `lab.cmd mt5 prueba-humo` | Prueba la cadena completa de MetaTrader: datos, sellos, probador, anticipación, spread y out-of-sample |
| `lab.cmd exp verificar <experimento>` | Qué cumple y qué falta para cerrar un experimento |
| `lab.cmd wiki citas` | Comprueba que las páginas y fórmulas citadas en la wiki coinciden con los libros |
| `lab.cmd jupyter` | Abre JupyterLab (`--classic` para la interfaz clásica) |
| `lab.cmd run <app>` | Abre una app de Streamlit |
| `lab.cmd stop <app>` | Detiene una app abierta en segundo plano |
| `lab.cmd terminals detect` | Vuelve a detectar los terminales de MetaTrader |
| `lab.cmd sync` | Reorganiza entornos, apps y notebooks |
| `lab.cmd import <ruta>` | Importa trabajo externo |
| `lab.cmd wiki check` | Revisa la integridad de la wiki |
| `QuantLab-Setup.cmd -repair` | Reparación profunda |

---

## 15. Glosario

- **ADR** (*Architecture Decision Record*): documento breve que explica una decisión sobre el laboratorio y su porqué.
- **Agente**: la inteligencia artificial que trabaja en Claude Code siguiendo el harness.
- **age / sops**: herramientas de cifrado que protegen las credenciales.
- **Backtest**: prueba de una estrategia sobre datos históricos.
- **Bóveda (vault)**: la carpeta que Obsidian abre como wiki.
- **Commit**: fotografía de los cambios, con fecha y motivo, guardada por Git.
- **Consola (cmd)**: ventana de Windows donde se escriben comandos.
- **Deflated Sharpe Ratio**: versión del Sharpe ratio que descuenta el efecto de haber probado muchas variantes.
- **Factor de quiebre**: cuántas veces el spread histórico soporta una estrategia antes de dejar de ganar.
- **Entorno virtual**: copia aislada de Python con paquetes fijos.
- **Frontmatter**: bloque al inicio de cada página de la wiki con datos como tipo, estado y confianza.
- **Harness**: conjunto de reglas, procedimientos y herramientas que guían al agente.
- **Hook**: acción automática que se ejecuta en un momento dado, como el diagnóstico al abrir una sesión.
- **Ingerir**: leer una fuente e incorporar su conocimiento a la wiki.
- **OCR**: reconocimiento óptico de caracteres; convierte en texto una página escaneada.
- **RAG** (*retrieval-augmented generation*): que el agente busque pasajes en la biblioteca antes de responder, y los cite.
- **In-sample / out-of-sample**: periodo de datos usado para diseñar una estrategia / periodo reservado para validarla.
- **Prueba de truncamiento**: repetir un backtest cortando la historia para comprobar que la estrategia no usa información del futuro.
- **Puerta de salida**: requisitos que el código verifica antes de permitir que un experimento concluya que hay edge.
- **Spread**: diferencia entre el precio de compra y el de venta; es el principal costo de operar.
- **Kernel**: el proceso que ejecuta el código de un notebook.
- **Lint**: auditoría automática de la wiki.
- **Markdown**: texto plano con marcas sencillas de formato.
- **Pre-registro**: hipótesis y reglas de una investigación, escritas y guardadas antes de ver los datos.
- **Pull / Push**: traer cambios desde GitHub / subirlos a GitHub.
- **Repositorio**: la carpeta del laboratorio bajo control de versiones de Git.
- **SHA256**: huella digital de un archivo; si cambia un solo byte, la huella cambia.
- **Skill**: procedimiento paso a paso que el agente sigue para una tarea concreta.
- **Sobreajuste**: estrategia que se adapta al ruido de los datos históricos y fracasa con datos nuevos.
- **Walk-forward**: validación que avanza en el tiempo, entrenando y probando en ventanas sucesivas.
- **Wikilink**: enlace entre páginas de la wiki, escrito `[[nombre-de-pagina]]`.

---

## 16. Estado actual y próximas fases

### Disponible hoy

- Instalación, actualización y reparación con un doble clic, blindadas y respetuosas con lo ya instalado.
- La wiki completa: ingerir, consultar, editar, archivar y auditar.
- El protocolo de investigación con pre-registro.
- Notebooks y apps de Streamlit, propios y externos, con revisión de seguridad.
- Credenciales cifradas, con gestión completa y clasificación demo o real.
- App de administración: estado, manual, disco y memoria, credenciales, terminales, respaldo y modelo de IA.
- Perfil de hardware, migraciones automáticas y respaldo de lo que no viaja en GitHub.
- MetaTrader 5 automatizado: datos tick y M1, compilación, backtests y optimizaciones; sellos de periodos aplicados por código; registro de resultados fuera de la wiki; Explorador de resultados.
- Rigor aplicado por código (versión 0.11.0): out-of-sample evaluado siempre una vez, sin mirarlo antes; DSR en el in-sample y en los reusos del out-of-sample; prueba de anticipación automática; sensibilidad exacta al spread; puerta de salida; revisor de secretos, pruebas en Windows en GitHub y respaldo semanal. Se valida con `lab.cmd mt5 prueba-humo`.
- Biblioteca de PDFs: bandeja automática, extracción con fórmulas, tablas, OCR y figuras, búsqueda híbrida citada, perfiles comparables con sus propios libros (versión 0.10.0; se valida con `lab.cmd biblioteca prueba-humo`).
- Evolución controlada del harness.

El documento `docs\requisitos.md` lista todos los requisitos del laboratorio, numerados, con su criterio de aceptación, la decisión que los justifica, la fase en que se construyen y su estado.

### Mejoras ya identificadas

- Biblioteca: aceleración con GPU NVIDIA (hoy todo corre en CPU, en cualquier PC).
- Probar el laboratorio con otro proveedor de modelo de IA.
- Métricas adicionales de sobreajuste (por ejemplo, la probabilidad de sobreajuste por validación cruzada combinatoria, PBO).

### Nota para uso institucional

Si este manual o el material que produzca el laboratorio se entrega a alumnos, leads o clientes de Cronoss, debe aprobarlo antes un director de programa y debe indicarse desde el inicio que fue generado con apoyo de inteligencia artificial.
