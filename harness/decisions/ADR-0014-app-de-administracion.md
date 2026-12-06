# ADR-0014: App de administración opcional

- **Implementación**: harness 0.8.0, ver ADR-0023
- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-02, REQ-35 a REQ-38

## Decisión
- La app (Streamlit, `apps/streamlit/admin/`) es **solo una ventana**: no contiene lógica propia.
  Llama a `lab` y lee archivos. El laboratorio funciona igual con la app cerrada.
- Procesos de fondo (vigilante de la biblioteca, tareas programadas) son tareas de Windows independientes.
- Pestañas mínimas: Estado · Manual (lee `docs/manual.md`, con buscador) · Disco y memoria (total y por
  parte; RAM del sistema, del laboratorio y por proceso) · Credenciales · Terminales MT5 · Biblioteca/RAG
  · Respaldo · Modelo de IA.
- Toda acción que hoy exige un comando tendrá un botón; las que requieren secretos piden los datos en
  la propia app, nunca a través del agente.
