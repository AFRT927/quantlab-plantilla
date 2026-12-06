---
name: integrar-externo
description: Integrar al laboratorio notebooks, apps Streamlit o código MQL5 (EAs, indicadores, scripts, includes) creados fuera de QuantLab o descargados de internet, y evaluar qué conocimiento aportan a la wiki. Usar cuando el usuario diga "integra/importa/agrega este notebook/app/EA/indicador", entregue una ruta o carpeta externa, o mencione código descargado.
---

# Integrar un componente externo

## 1. Importar (mecánico)
`./lab import "<ruta>" --origin "<URL o descripción>" [--name <nombre>]`
Copia (el original no se toca), clasifica, registra procedencia y hace una revisión de seguridad.
Si no sabes la procedencia, pregúntala: sin origen no hay trazabilidad.

## 2. Revisión de seguridad (obligatoria antes de ejecutar nada)
- Lee el código. Para cada hallazgo del escáner, explica al usuario qué hace realmente esa parte.
- **Bloquea y consulta** si hay: DLLs (`#import "*.dll"`), envío de órdenes fuera del tester,
  red hacia destinos no explicados, borrado de archivos, ejecución de comandos, `pickle` de origen
  desconocido. Un `.ex5` sin fuente es no auditable: solo se usa en terminales demo y se dice así.
- Nunca ejecutes código importado con credenciales de cuenta real.

## 3. Hacerlo funcionar
- Notebooks/apps: `./lab sync`. Si faltan dependencias, añádelas a su `requirements.txt` (entorno
  local) o, si encajan en un entorno compartido, propón hacerlo. Prueba: ejecuta el notebook o
  `./lab run <app> --background` y verifica que arranca; luego `./lab stop <app>`.
- Reemplaza rutas absolutas del autor original por `from qlcore import ROOT, DATA, ...`.
- MQL5: queda en `mql/`; compilación y despliegue a terminales llegan con el servidor MCP (Fase 3).

## 4. Evaluar el conocimiento (aquí está el valor)
Lee el componente y responde, con el usuario:
- ¿Qué implementa? (estrategia, indicador, método estadístico, utilidad de datos).
- ¿Ya existe en la wiki? Usa `index.md`. ¿Coincide, lo complementa o lo contradice?
- ¿Hay ideas nuevas que merezcan página propia?

Propón y, con aprobación, crea o actualiza páginas (`estrategias/`, `metodos/`, `conceptos/`):
- Fuente = el componente: `([[mql/experts/x.mq5]])` o la ruta del notebook, y su origen externo.
- **El código no es evidencia de que algo funcione**: `estado: borrador`, `confianza: baja`, hasta
  que un experimento propio lo valide. Las afirmaciones del autor (rentabilidades, win rate) van
  como **[afirmación del autor, no verificada]**.
- Enlaza la página con la implementación (`implementacion:` / `ea_mql5:` en el frontmatter).
- Si sugiere hipótesis comprobables, crea páginas en `preguntas/` o propone `research-new`.
- Si no aporta conocimiento nuevo (utilidad genérica), basta con registrarlo en el log.

## 5. Cerrar
Log: `## [AAAA-MM-DD] import | <nombre> (<tipo>, origen)` + páginas tocadas. `./lab wiki check`.
Commit: `app:`, `nb:` o `mql:` + `wiki:` si hubo páginas.
