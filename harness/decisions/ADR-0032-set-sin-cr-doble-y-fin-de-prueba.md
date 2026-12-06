# ADR-0032: archivos de MT5 sin `\r` doble y truncamiento sin cierres de fin de prueba

- **Estado**: aceptado
- **Fecha**: 2026-12-03
- **Versión del harness**: 0.11.2

## Contexto
La prueba de humo de MetaTrader (`lab mt5 prueba-humo`, terminal demo, EURUSD) falló en dos pasos:

1. **Spread exacto (13b)**: "El script no dejó resultado para EURUSD.qlsp100". El script `QL_SpreadSimbolo`
   corrió y cerró el terminal, pero no escribió `Common\Files\QuantLab\spread-<tag>.json`. El diario del
   probador mostraba además `QuantLab: no se pudo crear QuantLab\<run_id>\r.csv error 5004` para el
   exportador, por lo que todas las corridas caían al reporte HTML experimental.
   Causa: `tester._utf16` escribía con `Path.write_text`, que en Windows convierte cada `\n` en `\r\n`; como
   el texto ya llevaba `\r\n`, los `.set` quedaban con `\r\r\n` (comprobado en los bytes). MT5 deja ese `\r`
   dentro del valor (`QL_RunId`, `QL_Tag`, cualquier parámetro de texto), el nombre de archivo es inválido
   y `FileOpen` falla. El MetaTrader simulado de las pruebas leía con `splitlines()` y ocultaba el error.
2. **Truncamiento (12)**: la corrida cortada al 2026-08-31 tenía una operación de más: la salida del
   2026-08-28 23:57:59 con comentario `end of test`, el cierre que fuerza el probador al terminar. En la
   corrida completa esa posición cierra después del corte. No es anticipación: es un falso positivo.

## Decisión
- `tester._utf16` escribe con `newline=""` (los `.set` y `.ini` quedan con `\r\n`).
- `diagnosticos._clave_operaciones` excluye de la comparación las operaciones con comentario `end of test`.
- El MetaTrader simulado lee los `.set`/`.ini` como MT5 (separa por `\n`, quita un solo `\r`) y rechaza
  valores con `\r` sobrante; con `QL_Swing` genera posiciones que el fin de prueba cierra, como el real.
  Pruebas nuevas en `test_diagnosticos.py`.

## Alternativas consideradas
- Quitar los `\r\n` del texto y dejar que Windows los ponga: depende de la plataforma (en Linux, CI o
  pruebas quedarían solo `\n`). `newline=""` escribe exactamente lo que se pide.
- Truncamiento: excluir la última operación de la corrida cortada sin mirar el comentario. Podría ocultar
  una salida real de la estrategia justo antes del corte; el comentario identifica con precisión el cierre
  forzado. Excluirlo no oculta anticipación: la entrada de esa posición se sigue comparando.

## Consecuencias
- El exportador vuelve a funcionar: las corridas usan `exportador` en lugar de `reporte-html (experimental)`.
- Los EA con parámetros de texto reciben su valor exacto.
- El spread exacto puede escribir su resultado. Corridas anteriores no necesitan migración: lo leído del
  reporte HTML sigue siendo válido.
