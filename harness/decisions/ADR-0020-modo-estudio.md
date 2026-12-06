# ADR-0020: Modo estudio (consulta sin ejecución)

- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-18

## Decisión
- Skill `estudio`: acompaña la lectura y la comprensión. Explica, relaciona el tema con la wiki, el RAG
  (cuando exista) y los experimentos previos, y detecta huecos.
- Separa siempre el origen: **[fuente]** con cita · **[evidencia propia]** con enlace a corrida o
  experimento · **[conocimiento general, no está en tus fuentes]**.
- No ejecuta código, experimentos ni descargas, y no escribe en la wiki salvo petición expresa
  (al final ofrece guardar notas de lectura o una síntesis).
- Recomendación de uso: modo de permisos de solo lectura (Plan) para garantizar que nada se modifica.
