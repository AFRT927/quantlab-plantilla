# ADR-0025: Descarga M1 tolerante a la sincronización de la historia de MetaTrader

- **Estado**: aceptado
- **Fecha**: 2026-12-03
- **Versión del harness**: 0.9.1

## Contexto
La primera ejecución de `lab mt5 prueba-humo` (2026-12-03) falló en el paso 6 ("Lectura del in-sample":
no había barras M1 de EURUSD entre 2026-08-01 y 2026-09-30). En el paso 4 la descarga había dicho
"sin datos en el servidor" para esos meses, y aun así el paso salió como correcto.

Diagnóstico: minutos después, la misma llamada `copy_rates_range` devolvió 29.506 barras de agosto y
30.904 de septiembre, y `lab datos bajar` descargó los dos meses sin problemas. MetaTrader carga la
historia bajo demanda: si el rango todavía no está sincronizado, la primera petición puede volver vacía
aunque el servidor tenga los datos. `qlcore.data` tomaba esa respuesta vacía como definitiva.

Además, `historia_disponible` informaba como primera barra M1 una barra aislada (2017-12-14 22:00): en
esa ventana de 10 días solo había 1 barra, y esa fecha engaña al fijar periodos (ADR-0018).

## Decisión
- `libs/qlcore/src/qlcore/data.py`:
  - La descarga M1 reintenta `REINTENTOS_SYNC` = 5 veces, con `ESPERA_SYNC_S` = 2 s entre intentos,
    antes de dar un mes por "sin datos en el servidor". El informe incluye cuántos `intentos` hubo.
  - `historia_disponible` solo cuenta una ventana de 10 días como inicio de la historia si tiene al
    menos `MIN_BARRAS_HISTORIA` = 1000 barras M1.
- `libs/qlcore/src/qlcore/humo.py`: el paso 4 de la prueba de humo falla si algún mes queda sin datos.
- Simulador `tests/fakes/MetaTrader5.py`: puede simular una historia sin sincronizar y tiene una barra
  aislada. Hay 3 pruebas nuevas en `test_datos_y_probador.py`.

## Alternativas consideradas
- Forzar la sincronización con `copy_rates_from_pos` antes de descargar: depende del límite de barras
  del terminal y no garantiza que el rango pedido esté cargado. Se descartó.
- Reintentar también los ticks: no hizo falta, porque la descarga de ticks no falló en la prueba.
  Se deja abierto si aparece el mismo síntoma.

## Consecuencias
- Un mes de verdad vacío (antes de la historia del servidor) cuesta unos 8 s más en reintentos.
- Falta de datos real ahora sale como falla en la prueba de humo, en vez de esconderse hasta la lectura.
- No hay nada que migrar.
- Las 5 pruebas del probador simulado (`fake_terminal.py` copiado como `.exe`) ya fallaban en Windows
  antes de este cambio (WinError 216). Ese problema está fuera del alcance de este ADR.
