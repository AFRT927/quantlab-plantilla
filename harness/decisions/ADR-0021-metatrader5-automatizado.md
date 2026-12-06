# ADR-0021: MetaTrader 5 automatizado: alcance y barreras

- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-13, REQ-25

## Decisión
- Servidor MCP `quantlab-mt5` con herramientas: listar terminales, descargar históricos (tick y M1) con
  procedencia, compilar con MetaEditor, desplegar desde `mql/` al terminal elegido, lanzar backtests y
  optimizaciones del Strategy Tester con configuración generada, esperar y leer reportes, registrar
  corridas según ADR-0019.
- Solo MT5. Múltiples terminales inventariados en `config/terminals.yaml`; posibilidad de corridas en paralelo.
- **Barrera dura:** cada terminal y cuenta se marca `demo` o `real`; las herramientas rechazan cualquier
  operación que no sea del probador o de una cuenta `demo`. No es solo una regla del manual: está en el código.
- Las herramientas aplican los sellos de ADR-0015 y ADR-0016 (fechas no autorizadas se rechazan).
- Pruebas automáticas que detecten cambios de MetaQuotes en la interfaz de línea de comandos.
