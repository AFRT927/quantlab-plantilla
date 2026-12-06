# ADR-0001: Arquitectura base de QuantLab

- **Estado**: aceptado · **Fecha**: 2026-12-01 · **Versión**: 0.1.0

## Contexto
Se necesita un laboratorio cuantitativo operado íntegramente desde Claude Code, portable entre
PCs Windows, con MetaTrader 5, Jupyter, Streamlit y una wiki en Obsidian que acumule conocimiento.

## Decisión
- Monorepo único versionado en GitHub (privado). Claude Code como harness (`CLAUDE.md` + skills).
- `uv` para entornos: 3 entornos compartidos (core/research/apps) + entornos locales solo para
  componentes externos con dependencias propias. Los venvs no se versionan; se reconstruyen desde lockfiles.
- Herramienta `lab` como única interfaz para entornos, terminales y secretos.
- Bóveda de Obsidian dentro del repo (`vault/`), con patrón LLM-Wiki (raw / wiki / esquema).
- Cambios del harness con ADR + changelog + semver + evals.

## Alternativas consideradas
- conda: más lento y pesado; peor reproducibilidad entre PCs.
- Un venv por app: desorden y duplicación; se reserva solo para componentes incompatibles.
- Repos separados para wiki y código: rompe los enlaces entre experimentos y conocimiento.

## Consecuencias
Portabilidad = clonar + `bootstrap.ps1` + copiar la llave age. Datos pesados y libros viajan aparte.
