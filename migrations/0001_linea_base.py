"""Línea base del sistema de migraciones (harness 0.8.0, ADR-0011).

No cambia nada: marca este PC como incorporado al sistema de migraciones, para que las
migraciones futuras se apliquen en orden a partir de aquí."""

ALCANCE = "local"
DESCRIPCION = "Línea base del sistema de migraciones (no modifica nada)"


def aplicar(ctx):
    ctx.log("este PC queda incorporado al sistema de migraciones")
