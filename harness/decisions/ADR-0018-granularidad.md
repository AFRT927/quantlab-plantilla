# ADR-0018: Granularidad mínima de tick o 1 minuto

- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-26

## Decisión
- Granularidades admitidas: **tick** (ticks reales del broker) o **M1**. Se declara en el pre-registro.
- Datos en Parquet particionado por instrumento y mes, con procedencia (broker, servidor, zona horaria,
  fecha de descarga, huella), en `data/` (no versionado; viaja por respaldo).
- Probador MT5: "cada tick basado en ticks reales" o "OHLC de 1 minuto", según lo declarado.
- **Robustez de granularidad:** estrategias sensibles a lo que ocurre dentro de la vela (stops o
  objetivos ajustados, scalping) diseñadas en M1 deben confirmarse con ticks en una muestra; si el
  resultado cambia materialmente, prevalece el de ticks.
- Antes de fijar periodos, el agente informa cuánta historia de ticks ofrece el broker.
