---
name: wiki-lint
description: Auditoría de salud de la wiki de QuantLab. Usar cuando el usuario pida "lint", "revisa la wiki", "auditoría", o periódicamente tras varias ingestas.
---

# Auditoría de la wiki

## Chequeos deterministas: `./lab wiki check`
- Wikilinks rotos.
- Páginas huérfanas (sin enlaces entrantes).
- Desincronización entre `index.md` y los archivos reales.
- Frontmatter incompleto o con valores inválidos.
- Afirmaciones sin cita (párrafos con datos/fórmulas sin `[[...]]`).

## Exactitud de citas: `./lab wiki citas`
- Cada cita `([[fuente]], p. N)` apunta a una fuente existente y a una página que existe en el libro procesado.
- Cada fórmula display (`$$...$$`) justo antes de una cita coincide con alguna fórmula de esa página de la
  fuente (regla 3: transcribir exacta). Si no coincide, compárala con el PDF (`leer_pagina` de
  `quantlab-biblioteca`) y corrígela; si la página procesada no tiene LaTeX, verifícala contra el PDF.

## Chequeos semánticos
- Contradicciones entre páginas no señaladas.
- Afirmaciones superadas por fuentes o experimentos más recientes.
- Conceptos mencionados sin página propia.
- Preguntas abiertas en `preguntas/` que ya podrían responderse.
- Sugerencias: qué fuentes ingerir o qué experimentos correr a continuación.

## Salida
1. Informe al usuario agrupado por severidad.
2. Corrige automáticamente solo lo mecánico (enlaces, índice, frontmatter). Lo semántico, propónlo.
3. Log: `## [AAAA-MM-DD] lint | N hallazgos, M corregidos`. Commit `wiki: lint`.
4. Si un mismo tipo de defecto se repite, propone un cambio de harness (skill `harness-change`).
