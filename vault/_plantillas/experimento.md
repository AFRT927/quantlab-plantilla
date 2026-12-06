---
tipo: experimento
id: exp-AAAAMMDD-slug
estado: preregistrado | ejecutando | concluido
resultado: pendiente | apoya | rechaza | inconcluso
estrategia: "[[...]]"
granularidad: tick | M1
commit_preregistro: ""
commit_apertura_holdout: ""
commit_resultado: ""
pruebas_registradas: 0
usos_oos: 0
truncamiento: pendiente | superado | fallido
revision_critica: pendiente | superada | fallida
creado: {{date}}
actualizado: {{date}}
---
# {{title}}

> Esta página contiene diseño, decisión y lecciones. Las métricas viven en el registro de resultados
> (`experiments/<id>/runs/`), no aquí.

## Pre-registro (no editar tras el commit de pre-registro)
- **Hipótesis**:
- **Mecanismo económico**:
- **Universo**: ver `experiments/<id>/strategy.yaml` (instrumentos, temporalidades, papel).
- **Granularidad**: tick | M1 (historia de ticks disponible en el broker: ...)
- **In-sample**: AAAA-MM-DD → AAAA-MM-DD
- **Out-of-sample**: AAAA-MM-DD → AAAA-MM-DD · 1 evaluación obligatoria; reusos solo si el usuario insiste (tope 3)
- **Hold-out (sellado)**: AAAA-MM-DD → AAAA-MM-DD · usos previos en estos instrumentos: ...
- **Métrica principal y umbral**:
- **Criterio de rechazo**:
- **Presupuesto de variantes**:
- **Modelo de costos**:

## Ejecución
Qué se corrió y dónde: corridas (`run_id`), notebooks, backtests MT5. Sin tablas de métricas.

## Control de sesgos
| Control | Evidencia | Estado |
| --- | --- | --- |
| Anticipación: prueba de truncamiento | | |
| Anticipación: ejecución en t+1, etiquetas de tiempo, zona horaria, velas superiores cerradas, sin normalización con futuro, sin repintado | | |
| Pruebas múltiples: pruebas registradas y DSR | | |
| Usos del out-of-sample (presupuesto) | | |
| Selección de periodos (fijados en pre-registro) | | |
| Sobreajuste: estabilidad en parámetros vecinos | | |
| Costos realistas del broker | | |
| Sensibilidad al spread (factor de quiebre) | | |
| Dependencia de pocas operaciones / subperiodos | | |
| Fuga en ML: purging y embargo (si aplica) | | |
| Calidad y procedencia de datos | | |
| Supervivencia (si aplica) | | |
| Robustez de granularidad (M1 vs ticks) | | |
| Revisión crítica independiente | | |

## Decisión
En prosa: qué se concluye y con cuánta confianza. Resultado según la puerta de salida (ADR-0017).

## Lecciones
Qué aprendimos, incluso (sobre todo) si el resultado fue negativo.

## Preguntas que abre
