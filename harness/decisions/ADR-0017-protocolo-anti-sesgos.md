# ADR-0017: Protocolo anti-sesgos

- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-30

## Contexto
Ningún sistema elimina todos los sesgos; sí puede detectarlos sistemáticamente e impedir conclusiones sin revisarlos.

## Decisión
1. **Detector de anticipación (look-ahead): prueba de truncamiento obligatoria.** Las señales calculadas
   con toda la serie deben ser idénticas a las calculadas con la serie truncada en cada fecha t. Si difieren,
   el experimento se bloquea. Controles adicionales: ejecución en t+1, etiquetas de tiempo de velas,
   zona horaria y horario de verano del broker, velas de temporalidad superior solo cerradas,
   normalizaciones solo con pasado, sin relleno hacia atrás, indicadores que repintan, vela en curso en MQL5.
2. **Lista de verificación obligatoria** (sección "Control de sesgos" de la plantilla de experimento),
   con evidencia por punto: pruebas múltiples, selección de periodos, sobreajuste de parámetros,
   costos realistas, dependencia de pocas operaciones, fuga en modelos de ML (purging y embargo),
   calidad de datos, supervivencia, granularidad, confirmación (revisión crítica independiente).
3. **Puerta de salida:** un experimento solo puede concluir `resultado: apoya` si superó la prueba de
   truncamiento, completó la lista, abrió el hold-out según ADR-0015 y pasó la revisión crítica.
   Si falta algo, el resultado máximo es `inconcluso`.
4. **Revisión crítica:** un subagente sin acceso al razonamiento previo intenta refutar el resultado.

## Consecuencias
La prueba de truncamiento y los chequeos automáticos se implementan en `qlcore` (Fases 3 y 5);
hasta entonces el agente los ejecuta en el notebook del experimento.
