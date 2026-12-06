# ADR-0006: Convivencia con instalaciones existentes

- **Estado**: aceptado · **Fecha**: 2026-12-01 · **Versión**: 0.4.0

## Contexto
El PC principal ya tiene Obsidian, Claude, GitHub Desktop, Python y posiblemente otras
herramientas. El instalador no debe duplicarlas, modificarlas ni interferir con ellas, y
QuantLab no debe verse afectado por ellas.

## Decisión
- **Lo existente no se toca**: las apps del sistema (Git, Obsidian, GitHub Desktop, Claude) solo se
  instalan si faltan; nunca se reinstalan ni se actualizan (se actualizan solas).
- **Detección robusta**: rutas de instalación conocidas y paquetes de Microsoft Store antes que
  winget, que no siempre reconoce apps instaladas desde su web.
- **Aislamiento total del toolchain**: QuantLab no modifica PATH ni variables globales, no instala
  paquetes en el Python del sistema, ignora configuraciones globales de uv (`UV_NO_CONFIG`) y usa
  caché propia.
- **Llave age exclusiva** en `%APPDATA%\QuantLab\age\keys.txt` (vía `SOPS_AGE_KEY_FILE`), separada
  de cualquier otro uso de sops/age.
- Kernels de Jupyter con prefijo `quantlab-`: la limpieza solo afecta a esos.
- La bóveda se agrega a Obsidian sin alterar las bóvedas existentes.

## Consecuencias
Instalar QuantLab en un PC con software previo es seguro y reversible: borrar la carpeta, la
caché `%LOCALAPPDATA%\QuantLab` y los kernels `quantlab-*` deja el PC como estaba.
