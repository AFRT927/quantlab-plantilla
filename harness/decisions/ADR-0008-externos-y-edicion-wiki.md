# ADR-0008: Integración de componentes externos y edición segura de la wiki

- **Estado**: aceptado · **Fecha**: 2026-12-01 · **Versión**: 0.6.0

## Contexto
El usuario integrará notebooks, apps y código MQL5 creados fuera del laboratorio o descargados,
y necesita modificar información puntual de la wiki sin romper enlaces ni perder historial.

## Decisión
- `lab import`: clasifica (notebook / app / MQL5), copia sin tocar el original, registra
  procedencia con SHA256 (`ORIGEN.yaml` o `mql/_registro.yaml`) y escanea patrones de riesgo
  (DLLs, órdenes, red, borrado, ejecución de comandos). MQL4 se rechaza; `.ex5` sin fuente se
  marca no auditable.
- Skill `integrar-externo`: revisión de seguridad antes de ejecutar y evaluación del conocimiento.
  El código externo nunca es evidencia: páginas en `borrador`/`confianza: baja` y afirmaciones del
  autor marcadas como no verificadas.
- `lab wiki` (determinista): `check`, `backlinks`, `rename` (reescribe enlaces con alias y
  secciones), `archive` (no se borra conocimiento; se archiva y sale del índice).
- Skill `wiki-editar`: localizar → mostrar → confirmar → aplicar → verificar → registrar.
- Streamlit: entorno propio, puerto libre automático, modo headless (sin la pregunta inicial que
  bloquearía al agente), segundo plano con `lab stop`, y preparación automática del entorno.

## Consecuencias
Lo mecánico (enlaces, índice, procedencia) lo garantiza código probado; el criterio (qué es
conocimiento, qué es riesgo) lo aporta el agente con aprobación del usuario.
