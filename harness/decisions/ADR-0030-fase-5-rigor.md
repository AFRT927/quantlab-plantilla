# ADR-0030: Fase 5 — rigor aplicado por código, sensibilidad al spread y protecciones automáticas

- **Estado**: aceptado (pendiente de validar en Windows con `lab mt5 prueba-humo`, pasos 12 a 14)
- **Fecha**: 2026-12-03
- **Versión del harness**: 0.11.0
- **Requisitos**: REQ-29, REQ-30, REQ-39 a REQ-42 · Modifica: ADR-0016, ADR-0017 · Desarrolla: ADR-0024

## Contexto
El protocolo exigía una prueba de anticipación y una puerta de salida, pero solo como reglas de texto. Al
pedir la Fase 5, el usuario (investigador principal) fijó además estas reglas (2026-12-03):
- "El OOS nunca debería quedar virgen, al igual que el hold-out; solo si yo insisto se cede a usarlo más."
  Aclaró con una elección explícita: **todo experimento evalúa su OOS una vez sin pedir autorización**;
  los usos adicionales solo si él insiste.
- "El DSR debe calcularse para el in-sample y, si el OOS se usa más de una vez, en el OOS."
- Pruebas variando el spread por encima y por debajo del histórico; eligió el **método exacto** (repetir el
  backtest en MT5 con ticks modificados), no la aproximación por operación.

## Decisión

### Out-of-sample (modifica ADR-0016)
- Primer uso libre y **obligatorio**: la puerta de salida no cierra un experimento sin OOS evaluado.
- **Nadie mira el OOS antes de su evaluación**: la lectura de datos del OOS (`qlcore.data.cargar`, notebooks)
  está bloqueada hasta que exista su primer uso registrado; así el OOS sigue siendo virgen hasta ese momento.
- Cada uso adicional exige que el usuario insista: autorización con motivo obligatorio; tope 3.
- Si otro experimento ya evaluó un OOS que se solapa en los mismos instrumentos, ese OOS ya no es virgen:
  también el primer uso exige autorización (cierra la vía de "experimento nuevo para OOS nuevo").
- Un rango que mezcla periodos se rechaza siempre.

### DSR por periodo (modifica ADR-0016)
- In-sample: siempre, con N = corridas del in-sample + pasadas de optimización.
- Out-of-sample: desde el segundo uso, con N = usos del OOS. El primero se reporta crudo (con su PSR).
- Hold-out: uso único, sin desinflar.

### Prueba de truncamiento automática (REQ-30)
`lab exp truncamiento` / `prueba_truncamiento`: corre el probador en el in-sample completo y cortado en
uno o más puntos; las operaciones anteriores a cada corte deben ser idénticas (fecha, símbolo, tipo,
volumen, precio). Se guarda en `experiments/<id>/diagnosticos/`. Para `apoya`, la puerta exige una prueba
superada con la misma EA y los mismos parámetros evaluados en el OOS.

### Sensibilidad exacta al spread (REQ-39)
- Script `mql/scripts/QL_SpreadSimbolo.mq5`, lanzado sin intervención con `[StartUp]` del terminal: crea un
  símbolo personalizado copia del original con el spread × factor. **El bid no cambia** (mismas velas y
  señales) y el ask pasa a bid + spread × factor; copia barras M1 (con su spread escalado, y 400 días antes
  para el calentamiento) y, si el experimento es de ticks, los ticks reales.
- Un backtest por factor (por defecto ×0.5, ×1, ×1.5, ×2, ×3; el ×1 siempre se incluye). Los símbolos
  personalizados no tienen la comisión del bróker: se imputa la comisión por lote medida en la corrida real.
- Se informa el **factor de quiebre** (desde qué spread deja de ganar) y la fidelidad de la réplica (×1
  personalizado frente al símbolo real, tolerancia 5 %).
- Solo en el in-sample y sin contar como prueba: mide la robustez de la variante, no elige entre variantes.
- Limitación: en estrategias multi-activo solo se modifica el símbolo del gráfico del probador.

### Puerta de salida por código (modifica ADR-0017)
`lab exp cerrar` / `cerrar_experimento` escribe `experiments/<id>/cierre.yaml`. Sin OOS evaluado no cierra.
`apoya` exige truncamiento superado, lista "Control de sesgos" completa (cada fila con evidencia y estado
✅/no aplica, leída de la página de la wiki), `revision_critica: superada` y hold-out usado; si falta algo,
el resultado queda en `inconcluso` con los motivos. `diagnosticos/` y `cierre.yaml` no los edita el agente.

### Protecciones automáticas
- **Revisor de secretos** (REQ-40): gancho `pre-commit` (`.githooks/`) activado por el instalador en cada clon;
  bloquea llaves age, contraseñas, logins de MT5, llaves privadas, tokens y archivos de `secrets/` sin cifrar.
  Excepción explícita por línea: `ql-permitir`.
- **Notebooks**: filtro `clean` de git que quita salidas y contadores al subir; la copia local las conserva.
- **Pruebas en Windows en cada cambio** (REQ-41): GitHub Actions (`windows-latest`) corre el revisor de
  secretos sobre todo el repositorio y las pruebas de qlcore, qlrag y lab con MetaTrader y modelos simulados.
- **Respaldo semanal** (REQ-42): tarea `QuantLab\Respaldo` (domingos), solo si hay carpeta de destino y algo cambió.
- **Exactitud de citas** (REQ-16): `lab wiki citas` comprueba páginas y fórmulas citadas contra la biblioteca.

## Alternativas consideradas
- Sensibilidad al spread por recálculo de cada operación: rápida, pero no ve operaciones que un spread distinto
  abriría o cerraría. El usuario eligió el método exacto.
- Escalar el spread alrededor del precio medio: cambiaría las velas (bid) y con ellas las señales, mezclando dos
  efectos. Se mantiene el bid.
- Mantener la autorización para el primer uso del OOS: contradice la regla del usuario.

## Consecuencias
- Los experimentos creados antes de 0.11.0 siguen las reglas nuevas (no había experimentos reales abiertos).
- Validación pendiente en Windows: `lab mt5 prueba-humo` (pasos 12 a 14: truncamiento, spread y OOS) y la
  compilación real de `QL_SpreadSimbolo.mq5`.
