# Registro de resultados (evidencia)

Fuera de la wiki a propósito (ADR-0019): aquí vive lo medido; en la wiki, lo comprendido.

```
experiments/<AAAAMMDD-slug>/
  preregistro.md        pre-registro (inmutable tras su commit)
  params.yaml           parámetros y presupuestos
  strategy.yaml         definición y universo: instrumentos, temporalidades, papel
  autorizaciones.yaml   autorizaciones del usuario (out-of-sample, hold-out): solo vía explorador o `lab exp autorizar`
  usos.yaml             evaluaciones fuera de muestra consumidas (lo escribe el laboratorio)
  pruebas_extra.yaml    pasadas de optimización (cuentan para el DSR)
  runs/<run_id>/result.json   una corrida: qué, cómo, cuándo y métricas (versionado)
  artifacts/            reportes MT5, operaciones, curvas (no versionado; viaja por respaldo)
```

`result.json` registra: estrategia, parámetros, commit, huella de datos, periodo (is / oos / holdout),
fechas, granularidad, modelo de costos, terminal, número de prueba global y métricas por portafolio,
por instrumento y por temporalidad. Una base DuckDB de consulta se reconstruye desde estos archivos.

Se crea con `lab exp nuevo` (o la herramienta MCP `crear_experimento`). Los sellos de periodos y el
presupuesto de out-of-sample los aplica el código (`qlcore.experiments`, ADR-0024).
