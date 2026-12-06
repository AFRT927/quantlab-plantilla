# ADR-0031: Sensibilidad al spread — método rápido por defecto, exacto opcional

- **Estado**: aceptado
- **Fecha**: 2026-12-03
- **Versión del harness**: 0.11.1
- **Requisitos**: REQ-39 · Modifica: ADR-0030

## Contexto
ADR-0030 implementó solo el método exacto (símbolos personalizados con el spread multiplicado y un backtest por
escenario), por elección del usuario. Al revisarlo, el usuario (investigador principal) pidió un método mucho
más liviano por defecto: copiar historiales con cinco multiplicadores es pesado (copias de ticks y barras, y
un backtest por escenario).

## Decisión
- **Método rápido, por defecto**: con el mismo modelo de costo que el exacto (el bid no cambia; el ask pasa a
  bid + spread × factor), recalcula las operaciones de un backtest del in-sample. Cada operación ejecutada al
  ask (las compras: aperturas largas y cierres de cortos) paga `(factor − 1) × spread del minuto × valor del
  punto por lote × lotes` adicionales (o los ahorra si el factor es menor que 1).
  * Operaciones: reutiliza la corrida registrada con la misma EA, parámetros y fechas (cero backtests); si no
    existe, corre un único backtest de diagnóstico, no registrado y sin contar como prueba.
  * Spread: campo `spread` de la vela M1 de cada operación, de los datos descargados del in-sample (los
    descarga si faltan). Valor del punto: `trade_tick_value × point / trade_tick_size` del terminal.
  * Funciona también con estrategias multi-activo (cada operación usa los datos de su símbolo).
- **Método exacto, opcional** (`--metodo exacto` / `metodo="exacto"`): sin cambios respecto de ADR-0030. El
  agente lo usa solo si el usuario lo pide o si la estrategia depende de stops o límites cercanos al precio.
- La prueba de humo de MT5 valida los dos (pasos 13 y 13b).

## Consecuencias
- La medida habitual pasa de minutos u horas a segundos.
- Limitación declarada en cada informe: el método rápido es de primer orden; no ve operaciones que un spread
  distinto habría abierto, cerrado o activado de otra forma. El valor del punto se toma hoy del terminal.
