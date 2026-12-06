---
name: harness-change
description: Proponer y aplicar un cambio al harness de QuantLab (CLAUDE.md, skills, plantillas, reglas de la wiki, herramienta lab). Usar cuando el agente o el usuario detecten que una regla o flujo debe mejorar.
---

# Cambio controlado del harness

1. **Propón** al usuario: problema observado (con evidencia: ejemplos, entradas del log),
   cambio propuesto, alternativas consideradas, riesgo. Espera aprobación explícita.
2. **ADR**: crea `harness/decisions/ADR-NNNN-<slug>.md` desde `harness/decisions/_plantilla.md`
   (número siguiente al último). Estado `aceptado`.
3. **Aplica** el cambio mínimo necesario.
4. **Versión** (semver) en `harness/VERSION`: patch = redacción/aclaración; minor = regla, skill o
   plantilla nueva; major = cambio que obliga a migrar páginas existentes (incluye plan de migración).
5. **Changelog**: entrada en `harness/CHANGELOG.md` con versión, fecha, resumen y enlace al ADR.
6. **Evals**: corre los casos de `harness/evals/casos.yaml` afectados. Si alguno empeora, revierte y reporta.
   Si el cambio cubre un caso nuevo, agrega un caso de eval.
7. **Commit**: `harness: vX.Y.Z <resumen> (ADR-NNNN)`.
