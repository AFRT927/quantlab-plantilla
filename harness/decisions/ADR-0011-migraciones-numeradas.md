# ADR-0011: Migraciones numeradas con respaldo previo

- **Implementación**: harness 0.8.0, ver ADR-0023
- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.7.0 · **Requisitos**: REQ-07

## Contexto
Instalar una versión nueva sobre una antigua (incluso con varias versiones de diferencia) debe dejar
todo funcionando, sin pasos manuales.

## Decisión
- Cada componente con estado (wiki, harness, configuración, registro de resultados, índice del RAG)
  declara una **versión de esquema**.
- `migrations/NNNN-descripcion.py`: migraciones numeradas, idempotentes, aplicadas en orden por `lab setup`.
  Se saltan versiones intermedias aplicando todas las pendientes.
- **Antes de migrar** se crea un punto de restauración automático (etiqueta git + copia de lo no versionado).
  Si una migración falla, se revierte y se informa.
- Un cambio mayor del harness (semver) exige su migración.

## Consecuencias
Se implementa en la Fase 2 junto con la app de administración.
