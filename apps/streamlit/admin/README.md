# App de administración de QuantLab (ADR-0014, ADR-0023)

Ventana de administración del laboratorio. **No contiene lógica propia**: cada dato y cada acción
pasan por la herramienta `lab` (con `--json`), así que el laboratorio funciona igual con la app cerrada.

Abrir: acceso directo *QuantLab - Administración*, o `lab admin`.
Solo escucha en este PC (`127.0.0.1`), porque gestiona credenciales.
