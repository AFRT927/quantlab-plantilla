# Código MQL5 del laboratorio
Fuente única de verdad de EAs, indicadores, scripts e includes. Los terminales MT5 NO son el
lugar de trabajo: el laboratorio despliega desde aquí a `MQL5/<Experts|Indicators|...>/QuantLab/` de cada
terminal y compila con MetaEditor (`lab mt5 compilar`). `_registro.yaml` guarda la procedencia de lo importado.

- Includes propios: `mql/include/X.mqh` se usa como `#include <QuantLab\X.mqh>`.
- **Todo EA del laboratorio** incluye `<QuantLab\Exportador.mqh>` y llama a `QL_ExportarOperaciones()` en
  `OnTester()`: así el laboratorio lee las operaciones sin depender del idioma del reporte.
- `experts/QL_Ejemplo_Cruce.mq5`: EA de ejemplo para validar la cadena; no es una estrategia.
- `experts/` (OnTick) · `indicators/` (OnCalculate) · `scripts/` (OnStart) · `include/` (.mqh) · `libraries/`
- Archivos `.ex5` sin fuente: se aceptan pero quedan marcados como **no auditables**.
- MQL4 (`.mq4`) no es compatible con MT5: se rechaza con aviso.
