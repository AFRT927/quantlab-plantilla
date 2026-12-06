# QuantLab

Laboratorio de investigación cuantitativa operado desde **Claude Code**, con wiki de
conocimiento en **Obsidian** (patrón LLM-Wiki de Karpathy), **MetaTrader 5**, **Jupyter** y
**Streamlit**. Portable entre PCs Windows.

## Instalar, actualizar o reparar: siempre lo mismo
Doble clic en **`QuantLab-Setup.cmd`** (o en el acceso directo *QuantLab - Instalar o actualizar*
que crea en el Escritorio). Funciona igual en un PC vacío, a medias o completo: revisa todo y
corrige solo lo que falte o esté desactualizado.

- **PC nuevo**: descarga solo `QuantLab-Setup.cmd` desde tu repo en GitHub y ejecútalo. Te pedirá
  la URL del repo (una vez), iniciar sesión en GitHub (una vez) y tu llave age (una vez).
- **Algo se rompió**: `QuantLab-Setup.cmd -repair` reconstruye todos los entornos desde cero.
- Registro de cada ejecución: `%LOCALAPPDATA%\QuantLab\logs\`.

## App de administración
Acceso directo **QuantLab - Administración** (o `lab.cmd admin`): estado con semáforos, manual con
buscador, consumo de disco y memoria, credenciales, terminales MT5, respaldo y modelo de IA. Es solo
una ventana sobre `lab`: el laboratorio funciona igual con ella cerrada. Solo responde en este PC.

## MetaTrader 5 y resultados
El agente descarga datos tick y M1, compila EAs y corre el Strategy Tester (servidor MCP `quantlab-mt5`,
o `lab.cmd datos|exp|mt5`). Los sellos de periodos y el presupuesto de out-of-sample los aplica el código.
Acceso directo **QuantLab - Resultados**: corridas, comparaciones y autorizaciones (decisión del investigador).
Validación en Windows: `lab.cmd mt5 prueba-humo`.

## Estructura: la raíz del repositorio es la raíz del laboratorio
La carpeta que contiene `AGENTS.md`, `lab.cmd` y este README **es** la raíz del repositorio git, sin
carpetas intermedias (ADR-0022). Al agregarla en GitHub Desktop, elige exactamente esta carpeta.
`lab doctor` lo verifica en cada sesión; si alguna vez reporta "estructura anidada", sigue
[la guía de migración](docs/migraciones/2026-12-03-raiz-del-repositorio.md).

## Blindaje ante actualizaciones de Windows
uv, age, sops y Python viven dentro de `.tools\` con versiones fijas verificadas por SHA256
(`toolchain.json`): Windows Update no puede cambiarlos. Si algo externo cambia (ruta, usuario,
PATH), Claude Code lo detecta al iniciar la sesión y el instalador lo repara solo.

## PC con software ya instalado
Lo que ya tienes (Obsidian, Claude, GitHub Desktop, Python, Anaconda, Jupyter...) no se
reinstala, no se actualiza y no se modifica. QuantLab trae su propio Python y herramientas en
`.tools\` y no toca el PATH ni el Python del sistema. Para desinstalar sin rastro: borra la
carpeta, `%LOCALAPPDATA%\QuantLab`, `%APPDATA%\QuantLab` (¡respalda antes la llave!) y los
kernels `quantlab-*` de Jupyter.

## Si ya tienes Jupyter (Anaconda, Notebook, VS Code)
Abre el de QuantLab con `lab.cmd jupyter` (o `lab.cmd jupyter --classic`). Tu Jupyter también
verá los kernels **QuantLab (...)** y los ejecutará aislados, así que puedes usarlo si prefieres.
Los notebooks que copies a `notebooks\<carpeta>\` quedan apuntando al kernel correcto con `lab sync`.

## Si ya tienes Streamlit
No se usa ni se modifica. Las apps de QuantLab se abren con `lab.cmd run <app>`, cada una con su
entorno y en un puerto libre, así que pueden convivir con cualquier Streamlit que ya tengas abierto.

## Integrar trabajo externo
Pídeselo a Claude ("integra este notebook / app / EA"), o: `lab.cmd import <ruta> --origin <url>`.
Se copia (el original no se toca), se registra su procedencia, se revisa su seguridad y Claude
evalúa qué conocimiento aporta a la wiki.

## Lo único que siempre es tuyo
1. Aceptar el permiso de administrador de Windows cuando haya algo que instalar.
2. **Respaldar tu llave age** (`%APPDATA%\QuantLab\age\keys.txt`) en tu gestor de contraseñas.
3. Escribir las credenciales MT5 la primera vez: `lab.cmd secrets set-mt5 <alias>`.
   Quedan cifradas en `secrets/mt5.yaml` y viajan con el repo.

## Qué no viaja con git
`data/`, los libros de `vault/raw/libros/`, su versión procesada y los artefactos de experimentos.
Respáldalos desde la app de administración (pestaña Respaldo) o con `lab.cmd backup create`.
Evita instalar QuantLab dentro de OneDrive (la sincronización de entornos virtuales da problemas);
por defecto va en `%USERPROFILE%\QuantLab`.

## Documentación
- [Manual de uso](docs/manual.md)
- [Descripción del laboratorio](docs/descripcion.md)
- [Requisitos](docs/requisitos.md)

## Mapa
Ver `AGENTS.md`.
