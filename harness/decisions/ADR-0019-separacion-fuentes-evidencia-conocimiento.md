# ADR-0019: Separación de fuentes, evidencia y conocimiento

- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-19, REQ-31, REQ-32, REQ-34

## Contexto
Los resultados numéricos de experimentos contaminan la wiki: ruido de muchas variantes presentado como
conocimiento, resultados in-sample leídos como evidencia, números espurios recuperados por el agente
como hechos, y cifras copiadas a mano que divergen del resultado real.

## Decisión
- Tres capas separadas:
  - **Fuentes** (libros y papers): PDFs + RAG.
  - **Evidencia** (lo medido): **registro de resultados** en `experiments/`, fuera de la bóveda.
  - **Conocimiento** (lo comprendido): wiki, solo prosa.
- **Registro de resultados:**
  - `experiments/<id>/preregistro.md` y `params.yaml`.
  - `experiments/<id>/strategy.yaml`: definición de la estrategia con su **universo** (instrumentos,
    temporalidades y papel de cada uno: `señal`, `operado` o ambos). Mono-activo = universo de uno.
  - `experiments/<id>/runs/<run_id>/result.json` (versionado): estrategia, parámetros, commit, huella de
    datos, periodo (is/oos/holdout), fechas, granularidad, modelo de costos, terminal, número de prueba
    global y métricas en tres alcances: portafolio, por instrumento, por temporalidad.
  - `experiments/<id>/artifacts/` (no versionado): reportes MT5, operaciones, curvas.
  - Base DuckDB de consulta reconstruible desde los `result.json` (derivado, no versionado).
- **En la wiki:**
  - Ficha de estrategia en prosa: mecanismo que explota, reglas en lenguaje claro, universo, estado, lecciones.
  - Bloque de resultados **generado automáticamente** entre marcas `<!-- resultados:auto -->` y
    `<!-- /resultados:auto -->`, solo con resultados out-of-sample y hold-out desinflados, con su run_id.
  - Página de experimento: hipótesis, diseño, decisión y lecciones; enlaza corridas, no copia tablas de métricas.
- **Reglas:** ningún número de desempeño en la wiki fuera del bloque automático; nunca resultados
  in-sample en la wiki; experimentos fallidos se documentan como lecciones; el RAG no indexa resultados.
- **Explorador de resultados** (app Streamlit) sobre el mismo registro.

## Consecuencias
El bloque automático y la base de consulta se implementan en la Fase 3; mientras tanto, el agente no
escribe métricas en la wiki y deja el bloque con la nota "pendiente de generación".
