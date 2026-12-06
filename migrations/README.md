# Migraciones numeradas (ADR-0011)

Cuando una versión nueva del laboratorio necesita transformar algo existente (archivos de la wiki,
configuración, registro de resultados, índices), se escribe una migración aquí. `lab setup` (y por
tanto el instalador) las aplica en orden, una sola vez, y saltando versiones intermedias si hace falta.

```
migrations/NNNN_slug.py
    ALCANCE = "repo" | "local"
    DESCRIPCION = "Qué hace, en una frase"
    def aplicar(ctx):   # ctx.root (raíz), ctx.id, ctx.log("mensaje")
        ...             # idempotente; si algo sale mal, lanza una excepción
```

- **repo**: cambia archivos versionados. Exige el repositorio sin cambios pendientes; antes crea la
  etiqueta `pre-migracion-NNNN_slug`; si falla, vuelve a ella. Si tiene éxito, hace commit
  `migración: NNNN_slug` y la anota en `config/migraciones.yaml`, para que otros PCs no la repitan.
- **local**: cambia solo este PC (`config/local.yaml`, `.tools/`...). Se anota en
  `.tools/migraciones-locales.json`.
- En ambos casos se copian antes los archivos locales de configuración y se restauran si falla.

Comandos: `lab migrate` (aplicar pendientes) · `lab migrate --list` (estado).
Toda migración nueva es un cambio de harness: requiere ADR o mención en el changelog.
