# ADR-0024: Fase 3 — MetaTrader 5 automatizado, sellos con código y registro de resultados

- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.9.0
- **Requisitos**: REQ-13, REQ-25 a REQ-29, REQ-31, REQ-32, REQ-34 · **Implementa**: ADR-0015, ADR-0016,
  ADR-0018, ADR-0019, ADR-0021

## Contexto
Hasta la 0.8.0 los sellos de periodos, el presupuesto de out-of-sample y la separación de resultados eran
reglas que el agente cumplía de palabra. La Fase 3 conecta el laboratorio con MetaTrader 5 y convierte esas
reglas en código que se aplica en cada lectura de datos, cada backtest y cada registro.

## Decisión
1. **Lógica en `qlcore`** (entorno core, donde están MetaTrader5, pandas y mcp), expuesta de tres formas
   equivalentes: funciones Python (notebooks), `lab datos|exp|mt5 ...` (delegado al entorno core) y el
   servidor MCP `quantlab-mt5` (`lab mcp`, registrado en `.mcp.json` por `lab agent sync`).
2. **Sellos con código** (`qlcore.experiments`): el hold-out de un experimento queda sellado para todo el
   laboratorio en sus instrumentos hasta que se abre; después queda "gastado" (se permite con aviso).
   Out-of-sample: una evaluación por autorización y tope ≤ 3 del pre-registro. Hold-out: una autorización y un
   uso. `data.cargar`, `tester.backtest`, `tester.optimizar` (solo in-sample) y `results.registrar` llaman a la
   guardia; descargar datos sellados se permite (no es mirar), leerlos no.
3. **Autorizar es del usuario**: botón en el explorador de resultados, o `lab exp autorizar`, que Claude Code
   somete a confirmación (`permissions.ask`). El servidor MCP no tiene herramienta para autorizar. El adaptador
   prohíbe al agente editar `autorizaciones.yaml`, `usos.yaml`, `params.yaml` y `preregistro.md`.
   *Alcance honesto*: es una barrera contra errores y atajos, no contra un agente malicioso; la trazabilidad
   (archivos versionados, commits) permite auditarlo.
4. **Barrera demo/real (REQ-13)**: no existe en el laboratorio ninguna función ni herramienta que envíe órdenes;
   los backtests corren en el probador. `conectar(para_operar=True)` (reservado al forward-test) exige terminal y
   cuenta marcados demo y que el servidor confirme `trade_mode` demo.
5. **Datos tick y M1** (`qlcore.data`): Parquet por mes en `data/mercado/<servidor>/<SÍMBOLO>/<M1|tick>/`, con
   manifiesto (procedencia, hora del servidor y desfase estimado respecto a UTC, build, SHA256, calidad: huecos,
   saltos, duplicados, OHLC incoherente, bid>ask). Los meses completos no se vuelven a descargar.
   `historia_disponible` informa el primer tick y la primera barra M1 del servidor.
6. **Probador sin clics** (`qlcore.tester`): despliega `mql/` bajo `MQL5/*/QuantLab/`, compila con MetaEditor,
   escribe `.set` y `.ini` (UTF-16) y lanza `terminal64.exe /config`. **El .ini nunca lleva contraseña**: el
   probador usa la sesión guardada en el terminal. MT5 solo admite una instancia por carpeta de datos: si el
   terminal está abierto, el backtest se niega, salvo que el usuario permita cerrarlo de forma ordenada
   (`taskkill` sin /F). Modelo según granularidad: tick → 4 (ticks reales), M1 → 1 (OHLC de 1 minuto).
7. **Operaciones independientes del idioma**: `mql/include/Exportador.mqh` escribe las transacciones en
   `Common/Files/QuantLab/<run>.csv` desde `OnTester`. Alternativa experimental: tabla del reporte HTML
   identificada por su forma (13 columnas), no por textos.
8. **Métricas** (`qlcore.metrics`): por portafolio, instrumento y temporalidad; Sharpe diario sobre el capital,
   PSR y **DSR con el número real de pruebas** (corridas + pasadas de optimización) y la varianza de sus Sharpe.
9. **Registro** (`qlcore.results`): `experiments/<id>/runs/<run>/result.json` (versionado: commit del código,
   parámetros, periodo, granularidad, fuente, número de prueba, métricas); operaciones y reportes en
   `artifacts/` (no versionado). `lab exp wiki` regenera el bloque `<!-- resultados:auto -->` de cada ficha de
   estrategia (solo out-of-sample y hold-out). `lab exp index` crea la base DuckDB de consulta.
10. **Explorador de resultados** (`apps/streamlit/resultados`, acceso directo *QuantLab - Resultados*):
    corridas, comparación (paleta validada, con leyenda y tabla), experimentos con autorizaciones y datos.
11. **Pruebas**: `lab test` corre 16 pruebas con un MetaTrader simulado (`libs/qlcore/tests/fakes`).
    `lab mt5 prueba-humo` valida en Windows la cadena real con el EA de ejemplo `QL_Ejemplo_Cruce`.

## Limitaciones conocidas
- El Sharpe diario usa los días con cierres; días sin operaciones no se rellenan con cero.
- La lectura del reporte HTML y la de optimizaciones (XML) son experimentales hasta validarlas en Windows.
- Un EA multi-activo debe abrir sus otros símbolos desde el gráfico del primero; el registro lleva el universo
  completo y las métricas se separan por instrumento.

## Consecuencias
Lo exclusivo de Windows (paquete MetaTrader5, MetaEditor, probador) se valida con `lab mt5 prueba-humo` en el PC
del usuario; cualquier diferencia se corrige con un parche documentado.
