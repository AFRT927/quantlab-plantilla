# ADR-0016: Presupuesto de uso del out-of-sample con deflación

- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-29

## Decisión
- Por defecto el out-of-sample se evalúa **una vez**.
- Usos adicionales requieren autorización del usuario y tienen un **tope de 3** en total (configurable solo por ADR).
- Cada uso cuenta como una prueba en el **registro global de pruebas**; el Deflated Sharpe Ratio se
  calcula con el número real de pruebas, incluidas estas miradas.
- Cualquier cambio de la estrategia tras mirar el out-of-sample crea una **variante nueva** (cuenta como prueba).
- Agotado el presupuesto, el out-of-sample queda sellado como el hold-out.
- Los informes muestran siempre: usos del out-of-sample, métrica cruda y métrica desinflada.
