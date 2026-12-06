# QuantLab — Descripción

## Qué es QuantLab

QuantLab es un laboratorio de investigación cuantitativa que se dirige conversando. Usted plantea una idea en lenguaje natural, y un agente de inteligencia artificial la investiga, la prueba y deja el resultado documentado, ordenado y conectado con todo lo que ya se sabe.

Su propósito es que una sola persona investigue con el rigor y la velocidad de un equipo profesional. Usted es el investigador principal: guía, pregunta y decide. Las herramientas hacen el resto, sin que tenga que programar, instalar programas ni ordenar archivos a mano.

## Un cerebro que no olvida

El corazón de QuantLab es una **wiki**: una enciclopedia personal que el propio agente escribe y mantiene. Cada libro que se lee, cada paper que se estudia y cada experimento que se ejecuta deja allí su huella, en prosa clara y con la cita exacta de su origen, página incluida.

La idea viene de Andrej Karpathy, uno de los investigadores más influyentes en inteligencia artificial. Su propuesta es tan sencilla como poderosa: en lugar de releer las fuentes cada vez que surge una pregunta, el agente las lee una sola vez y compila lo aprendido en páginas interconectadas. El conocimiento se acumula como el interés compuesto, y cada investigación nueva parte de todas las anteriores.

Esa memoria no es una caja negra. Usted la lee en Obsidian como un libro vivo, con un grafo que muestra cómo se conecta cada idea con las demás. Puede corregirla, discutirla y pedir que se reorganice. Es, literalmente, una extensión de su propia cabeza.

Junto a la wiki vive una **biblioteca**: los libros y papers completos, en PDF, convertidos a texto página por página, con sus fórmulas, tablas y figuras. Basta dejar un PDF en una carpeta para que se procese solo. Cuando el agente necesita el pasaje exacto o verificar una cita, lo busca allí, aunque la pregunta esté en español y el libro en inglés, y lo cita con libro y página. Todo ocurre en su computador: los libros no se envían a ningún servicio.

## Rigor de laboratorio, no de aficionado

En finanzas cuantitativas, el enemigo principal no es la falta de ideas, sino el autoengaño. Basta probar suficientes variantes de una estrategia para que alguna parezca excelente por puro azar. QuantLab incorpora las defensas que usan los laboratorios serios:

- La hipótesis se escribe y se guarda **antes** de mirar los datos.
- La historia se divide en tres tramos: entrenamiento, validación y un **hold-out sellado** que se abre una sola vez y decide si existe edge.
- Cada variante y cada mirada a los datos de validación quedan registradas, y los resultados se "desinflan" en consecuencia, para medir con honestidad si un resultado es real o es suerte.
- Una prueba automática detecta el sesgo de anticipación (usar información del futuro), y ningún experimento puede declarar éxito sin superar una lista de controles contra sesgos.
- Los resultados numéricos viven en un registro aparte y no contaminan la wiki, que guarda solo conocimiento.
- Los resultados negativos se documentan con el mismo cuidado que los positivos, porque también son conocimiento.
- Toda afirmación de la wiki lleva su fuente; lo que es deducción propia se marca como tal.

## Un agente que aprende a trabajar mejor

El comportamiento del agente está definido por un **harness**: un manual de conducta, procedimientos paso a paso y herramientas propias. Cuando el agente detecta que una regla puede mejorar, lo propone; usted lo aprueba; y el cambio queda registrado con su fecha, su versión y la razón que lo motivó. El laboratorio mejora con el uso, y siempre se puede saber por qué es como es.

## Hecho para durar

- **Una sola carpeta.** Todo el laboratorio vive en un lugar, ordenado y centralizado.
- **Un solo doble clic.** El mismo archivo instala, actualiza y repara. Funciona igual en un computador vacío, a medio instalar o completo.
- **Blindado.** Trae sus propias herramientas con versiones fijas y verificadas criptográficamente. Una actualización de Windows no puede alterarlo, y si algo externo cambia, el laboratorio lo detecta y se repara solo.
- **Respetuoso.** No toca los programas que usted ya tenga instalados (Python, Jupyter, Streamlit, Obsidian) ni interfiere con ellos.
- **Portable.** Se muda a otro computador clonándolo desde GitHub.
- **Independiente del modelo.** Funciona con Claude Opus 5.5 por defecto, pero sus reglas están en formatos abiertos y puede migrar a otros modelos de IA.
- **Seguro.** Las credenciales de MetaTrader viajan cifradas. Ni siquiera el agente puede leerlas.

## Lo que integra

QuantLab une en un solo sistema a Claude Code (el agente), Obsidian (la lectura de la wiki), GitHub (la copia de seguridad con historial), Python con Jupyter y Streamlit (el análisis y las aplicaciones) y MetaTrader 5 (los datos y el probador de estrategias). Usted conversa con uno solo; los demás trabajan detrás. Y para todo lo administrativo (estado, credenciales, respaldos, consumo de recursos) tiene una **app de administración** con botones, sin escribir un solo comando.

## En una frase

QuantLab convierte una conversación en investigación cuantitativa rigurosa, y convierte cada investigación en conocimiento permanente.
