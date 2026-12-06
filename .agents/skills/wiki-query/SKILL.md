---
name: wiki-query
description: Responder preguntas usando la wiki de QuantLab como base de conocimiento. Usar ante cualquier pregunta conceptual de trading o finanzas cuantitativas, o cuando el usuario pregunte "qué sabemos de...", "según la wiki...".
---

# Consulta a la wiki

1. Lee `vault/wiki/index.md`. Identifica páginas relevantes y léelas completas.
2. Sigue los enlaces un nivel más si hace falta.
3. Si la wiki no alcanza, o hace falta el pasaje literal para verificar una cita, consulta la biblioteca
   con el servidor `quantlab-biblioteca`: `buscar` (búsqueda híbrida, preguntas en español o inglés) y
   `leer_pagina` para el contexto. Cita con el campo `cita` de cada resultado: `([[slug]], p. N)`.
   Si el resultado viene de una página marcada para revisar (`paginas_por_revisar`), verifica contra el PDF.
   **Absorción selectiva (REQ-23):** si lo recuperado es valioso y no está en la wiki, ofrece incorporarlo
   resumido con tus palabras y con cita (sigue `wiki-editar`); nunca copies pasajes largos de los libros.
4. **Responde con citas**: `([[pagina]])` para la wiki y `([[fuente]], p. N)` para fuentes.
   Separa claramente: lo que dicen las fuentes / lo que concluyeron experimentos propios /
   tu inferencia (marcada **[inferencia]**).
5. Si la wiki no tiene la respuesta, dilo explícitamente y propone qué fuente ingerir o
   qué experimento correr. Nunca rellenes con conocimiento no citado presentado como de la wiki.
6. Si la respuesta es una síntesis valiosa, ofrece archivarla en `sintesis/` (actualiza índice y log).
7. Registra: `## [AAAA-MM-DD] query | <pregunta resumida>`.
