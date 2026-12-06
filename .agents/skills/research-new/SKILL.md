---
name: research-new
description: Abrir y conducir una investigación o experimento cuantitativo en QuantLab con protocolo de laboratorio (pre-registro, tres periodos con hold-out sellado, presupuesto de out-of-sample, protocolo anti-sesgos, registro de resultados fuera de la wiki), usando las herramientas de datos y del probador de MT5. Usar cuando el usuario quiera investigar una idea, estrategia, anomalía o probar un EA.
---

# Nueva investigación

Normas: ADR-0015 a ADR-0019, ADR-0024 y ADR-0030. Herramientas: servidor MCP `quantlab-mt5` (preferido) o
`./lab datos|exp|mt5 ...`; en notebooks, `qlcore.data`, `qlcore.experiments`, `qlcore.results`.
Esto es investigación: no emitas recomendaciones de inversión.

## 1. Antecedentes
- Consulta la wiki (`wiki-query`), la biblioteca si hace falta el pasaje literal, y las corridas previas
  (`corridas`, explorador de resultados).
- `historia_disponible` del instrumento: decide la granularidad (tick o M1) con la historia real del broker.
- `verificar_fechas` para los periodos candidatos: si un hold-out ya está sellado o gastado, o si el OOS ya lo
  evaluó otro experimento en esos instrumentos (deja de ser virgen), adviértelo y propone otras fechas.

## 2. Pre-registro (antes de tocar datos), acordado con el usuario
Hipótesis y mecanismo económico; universo (instrumentos, temporalidades, papel); granularidad; **tres
periodos** sin solaparse; métrica, umbral y criterio de rechazo; presupuesto de variantes; costos.
- `crear_experimento` (la `estrategia` es el nombre de su ficha en `wiki/estrategias/`, sin `.md`).
- Crea o actualiza la ficha de estrategia (plantilla `estrategia`) y la página `wiki/experimentos/exp-<id>.md`.
- **Commit `exp: preregistro <id>` antes de ejecutar nada.** `params.yaml` y `preregistro.md` no se editan después.

## 3. In-sample
- `descargar_datos` para el in-sample (los demás periodos se pueden descargar, pero el OOS no se mira antes de su
  evaluación y el hold-out está sellado). Revisa los avisos de calidad y anótalos.
- Código del EA en `mql/experts/`; incluye `<QuantLab\Exportador.mqh>` y llama a `QL_ExportarOperaciones()`
  en `OnTester`. `compilar` hasta 0 errores.
- `backtest` / `optimizar` **solo en in-sample**. Cada corrida y cada pasada cuentan como prueba; cada corrida del
  in-sample trae su **DSR** con ese número de pruebas: repórtalo junto al Sharpe crudo.
- MetaTrader debe estar cerrado para el probador: **pide permiso** antes de usar `cerrar_terminal=True`.

## 4. Diagnósticos de la variante elegida (in-sample; no cuentan como pruebas)
- **`prueba_truncamiento`** con la EA y los **mismos parámetros** que irán al OOS. Si falla, la estrategia usa
  información del futuro: corrígela (es una variante nueva) antes de seguir.
- **`sensibilidad_spread`** con el spread histórico ×0.5, ×1, ×1.5, ×2, ×3 (o los factores que pida el usuario).
  Por defecto, **método rápido**: recalcula cada operación de la corrida del in-sample ya registrada (segundos,
  sin copiar historiales). Usa `metodo="exacto"` (símbolos personalizados, un backtest por escenario) solo si el
  usuario lo pide o si el resultado depende de stops o límites cercanos al precio, donde el rápido se queda corto.
  Reporta el **factor de quiebre** (desde qué spread deja de ganar). Cerca de 1 = fragilidad.

## 5. Out-of-sample (nunca queda virgen)
- Con el diseño cerrado (commit), `backtest` en el OOS: el **primer uso no necesita autorización**. Informa
  métrica cruda, PSR y número de pruebas del in-sample.
- **No repitas el OOS por iniciativa propia.** Solo si el usuario **insiste**, él autoriza otro uso con motivo
  (explorador de resultados o `lab exp autorizar <id> oos --nota "..."`; tope 3). Desde el segundo uso el OOS se
  reporta **desinflado (DSR)**. Un cambio después de mirar = variante nueva.

## 6. Control de sesgos
Completa con evidencia la tabla "Control de sesgos" de la página del experimento (cada fila con evidencia y
estado ✅ o "no aplica"). Pide la revisión crítica de un subagente que no vio tu razonamiento y anota
`revision_critica: superada|fallida` en el frontmatter. Si la estrategia depende de lo que ocurre dentro de la
vela y el experimento es M1, confírmala con ticks en una muestra (ADR-0018).

## 7. Hold-out (una sola vez)
Con la estrategia congelada, el truncamiento superado, la lista completa y la revisión crítica superada, pide al
usuario que autorice el hold-out. Commit `exp: apertura holdout <id>`, luego `backtest` en el hold-out.
Si falla: se rechaza o se formula una hipótesis nueva con otro hold-out. Nunca "ajustar y repetir".

## 8. Puerta de salida
`verificar_puerta` muestra qué falta. `cerrar_experimento` aplica la puerta por código: no se cierra sin OOS
evaluado, y `apoya` baja a `inconcluso` si falta el truncamiento, la lista, el hold-out o la revisión crítica.
El resultado de la página de la wiki debe coincidir con `experiments/<id>/cierre.yaml`.

## 9. Documentar sin contaminar la wiki
- `actualizar_bloques_wiki` (o `./lab exp wiki`) para el bloque automático de la ficha. **Nunca** escribas
  métricas a mano en la wiki; nunca resultados in-sample.
- Página del experimento: diseño, decisión y lecciones, con los `run_id`. Los fallidos son lecciones.
- Actualiza `preguntas/`, índice y log. Commit `exp: resultado <id>` + `wiki: ...`.
