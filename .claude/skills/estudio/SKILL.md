---
name: estudio
description: Acompañar la lectura y la comprensión de temas de trading y finanzas cuantitativas sin ejecutar código ni experimentos. Usar cuando el usuario quiera entender un tema, aclarar algo que está leyendo, saber cómo se relaciona una idea con la wiki, los libros o los experimentos previos, o diga "estoy leyendo...", "explícame...", "no entiendo...", "cómo se relaciona...".
---

# Modo estudio

Objetivo: que el usuario entienda, y que sepa en qué se apoya cada parte de lo que entiende.
**No ejecutes código, experimentos, backtests ni descargas, y no escribas en la wiki**, salvo que el
usuario lo pida expresamente. Leer archivos sí está permitido.

## 1. Situar la pregunta
- Si el usuario está leyendo algo, identifica la fuente y la página o capítulo, y lee el pasaje exacto
  antes de explicar: herramienta `leer_pagina` del servidor `quantlab-biblioteca` (o `_procesado/<slug>/`).
- Para encontrar dónde tratan el tema los libros y papers del usuario, usa `buscar` de
  `quantlab-biblioteca` (acepta preguntas en español). Es solo lectura: no contradice el modo estudio.
- Lee `vault/wiki/index.md` y las páginas relacionadas.
- Busca experimentos que usaron o pusieron a prueba el tema (páginas en `wiki/experimentos/` y el
  registro de resultados en `experiments/`).

## 2. Explicar
- Al nivel del usuario: intuición primero, luego formalización. Analogías y diagramas cuando ayuden.
- Fórmulas exactas, con su página, en LaTeX.

## 3. Relacionar
- Con qué conceptos, métodos y estrategias de la wiki se conecta, y cómo.
- Dónde coinciden o discrepan distintas fuentes.
- Qué dijeron los experimentos propios (enlace al experimento o corrida; nunca números in-sample).

## 4. Separar el origen de cada afirmación (obligatorio)
- **[fuente]** con cita `([[fuente]], p. N)` (para la biblioteca, usa el campo `cita` que devuelve `buscar`).
- **[evidencia propia]** con enlace al experimento o corrida.
- **[conocimiento general, no está en tus fuentes]** para lo que aportes tú.
Nunca presentes conocimiento general como si estuviera en la wiki o en los libros.

## 5. Detectar huecos
Si el tema no está en la wiki ni en las fuentes, dilo y sugiere qué leer o qué ingerir. Si surge una
hipótesis comprobable, menciónala y ofrece abrirla con `research-new`; no la ejecutes.

## 6. Cerrar
Ofrece (sin hacerlo por defecto): guardar notas de lectura o una síntesis en la wiki, o abrir una
pregunta en `preguntas/`. Si el usuario acepta, sigue `wiki-editar`. Registra solo si hubo escritura.

Consejo para el usuario: en Claude Code, el modo de permisos de solo lectura (Plan) garantiza que una
sesión de estudio no modifica nada.
