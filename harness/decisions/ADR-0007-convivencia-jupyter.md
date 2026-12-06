# ADR-0007: Convivencia con instalaciones de Jupyter existentes

- **Estado**: aceptado · **Fecha**: 2026-12-01 · **Versión**: 0.5.0

## Contexto
Muchos PCs ya tienen Jupyter (Anaconda, pip, VS Code). Riesgos: notebooks del laboratorio
ejecutados con un kernel ajeno (resultados no reproducibles); variables globales como
`PYTHONPATH`/`PYTHONHOME` de Anaconda contaminando los entornos; la configuración global
`~/.jupyter` alterando el Jupyter del laboratorio.

## Decisión
- Kernels `quantlab-*` registrados con entorno propio en `kernel.json` (`PYTHONPATH` vacío,
  `PYTHONNOUSERSITE=1`, `QUANTLAB_ROOT`): cualquier Jupyter que los lance los ejecuta aislados.
- `lab sync` hace converger cada notebook de `notebooks/<carpeta>/` al kernel de su carpeta.
- Todos los procesos del laboratorio arrancan con un entorno limpio (sin `PYTHONPATH`,
  `PYTHONHOME`, `CONDA_*`, `VIRTUAL_ENV`, `JUPYTER_PATH`, `JUPYTER_CONFIG_DIR` heredados).
- `lab jupyter` abre JupyterLab o Notebook clásico del entorno research con `JUPYTER_CONFIG_DIR`
  propio (`config/jupyter/`), ignorando `~/.jupyter`.

## Alternativas consideradas
- Ocultar los kernels a Jupyter externos: quitaría flexibilidad sin ganar seguridad, porque los
  kernels ya se ejecutan aislados.

## Consecuencias
Se puede usar el Jupyter de QuantLab o el preexistente con idéntico resultado; el Jupyter del
usuario y sus kernels no se modifican.
