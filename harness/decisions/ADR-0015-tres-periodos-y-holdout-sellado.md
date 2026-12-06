# ADR-0015: Tres periodos y hold-out sellado

- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-27, REQ-28

## Contexto
Con solo in-sample y out-of-sample, el out-of-sample termina usándose para elegir entre variantes y deja
de ser independiente. Hace falta un periodo virgen que decida si existe edge.

## Decisión
- Todo experimento declara en su pre-registro tres periodos sin solapamiento y en orden temporal:
  **in-sample** (diseño), **out-of-sample** (validación, ver ADR-0016) y **hold-out** (decisión).
- **Hold-out sellado:** se usa una sola vez, al final, con autorización explícita del usuario y commit de apertura.
- **Sin segunda oportunidad:** si falla en el hold-out, la estrategia se rechaza o se formula una
  hipótesis nueva que exige un hold-out distinto (en la práctica, datos posteriores o forward-test).
- **Registro global de uso** por instrumento y periodo: un hold-out usado por otros experimentos se
  marca como "gastado" y el agente lo advierte.
- El forward-test en cuenta demo es la validación definitiva.
- **Implementación técnica (Fase 3):** el cargador de datos de `qlcore` y las herramientas de backtest
  rechazan fechas de un hold-out no autorizado. Hasta entonces, la regla la aplica el agente y la verifica la auditoría.
