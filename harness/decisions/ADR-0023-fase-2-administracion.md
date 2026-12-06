# ADR-0023: Fase 2 — app de administración, interfaz JSON de `lab` y mantenimiento

- **Estado**: aceptado · **Fecha**: 2026-12-03 · **Versión**: 0.8.0
- **Requisitos**: REQ-02, REQ-07, REQ-08, REQ-12, REQ-35 a REQ-38 · **Implementa**: ADR-0010, ADR-0011, ADR-0013 (parte general), ADR-0014

## Contexto
La Fase 2 debía dar al investigador, que no programa, una forma de administrar todo el laboratorio
sin comandos, y completar el mantenimiento: credenciales, hardware, migraciones y respaldo.

## Decisión
1. **La app es solo una ventana** (ADR-0014). `apps/streamlit/admin/` no contiene lógica propia: cada
   dato y acción pasa por `lab` con la opción `--json` (contrato: una línea JSON en UTF-8 en la salida
   estándar). Si la app se cierra o falla, el laboratorio funciona igual por `lab` y por el agente.
   - Pestañas: Estado · Manual (lee `docs/manual.md`, con buscador) · Disco y memoria · Credenciales ·
     Terminales MT5 · Respaldo · Modelo de IA.
   - Solo escucha en `127.0.0.1`, porque gestiona credenciales. Se abre con `lab admin` o con el acceso
     directo *QuantLab - Administración*; si ya está abierta, se reutiliza.
2. **Credenciales completas** (REQ-12): `set-mt5` (agregar o actualizar), `set-tipo`, `remove`, `rotate`.
   - La app envía los datos a `lab` por la **entrada estándar**, nunca como argumentos (que serían visibles
     en la lista de procesos) ni a través del agente.
   - Cada cuenta se clasifica `demo` o `real` en `config/cuentas.yaml` (versionado, sin secretos); los
     terminales, en `config/terminals.yaml`. Es la base de la barrera técnica de REQ-13 (Fase 3).
   - `rotate` crea una llave nueva, vuelve a cifrar, verifica, y si algo falla restaura la anterior.
3. **Perfil de hardware** (ADR-0010): `lab hardware` detecta sistema, núcleos, RAM, GPU NVIDIA y disco,
   lo guarda en `config/local.yaml` y avisa si no se cumplen los mínimos. `lab setup` lo ejecuta siempre.
4. **Migraciones** (ADR-0011): `migrations/NNNN_slug.py` con alcance `repo` o `local`; punto de
   restauración (etiqueta git + copia de la configuración local), reversión automática ante fallo,
   aplazamiento si hay cambios sin guardar, commit `migración:` y registro en `config/migraciones.yaml`
   (repo) o `.tools/migraciones-locales.json` (local). `lab setup` las aplica antes de converger.
5. **Respaldo** (ADR-0013, parte general): `lab backup create|list|restore|set-dest`. Zip con manifiesto
   y SHA256 por archivo, en una carpeta elegida por el usuario fuera del laboratorio, con rotación.
   La restauración no sobrescribe archivos distintos salvo que se pida, verifica cada huella y rechaza
   rutas fuera del laboratorio. La llave nunca entra al respaldo. Los manifiestos de derivados del RAG
   llegan en la Fase 4.
   - El adaptador de Claude (`.claude/settings.json`) prohíbe al agente `secrets set-mt5` y `secrets rotate`:
     cargar credenciales y cambiar la llave son acciones exclusivas del usuario.
6. **Disco y memoria** (REQ-37): `lab info disco|memoria`, por partes del laboratorio y por proceso.
7. **Obsidian**: la bóveda se registra marcada para abrirse al iniciar cuando ninguna otra lo está
   (corrige la pantalla de bienvenida del primer uso); se limpian registros obsoletos; `lab obsidian abrir`.
8. **CLI amable**: `lab` sin argumentos muestra ayuda en español con ejemplos; errores en español.

## Verificación
Probado en esta versión: ciclo completo de credenciales con llave de prueba (agregar, actualizar,
eliminar, rotar; tras rotar, la llave anterior ya no descifra; ningún valor en claro en el archivo);
migraciones (éxito con commit, fallo con reversión de archivos versionados y locales, aplazamiento con
árbol sucio, no repetición); respaldo (rotación, restauración de faltantes, conflictos sin sobrescribir,
rechazo de rutas maliciosas); Obsidian (primer uso, otra bóveda abierta, registros obsoletos,
idempotencia); app (las 7 secciones sin excepciones con el probador de Streamlit, capturas revisadas);
sintaxis del instalador con el analizador de PowerShell.

## Consecuencias
Lo exclusivo de Windows (GPU vía `nvidia-smi`, accesos directos, apertura de carpetas) se valida en la
primera ejecución en el PC del usuario. Las apps nuevas que gestionen datos sensibles deben, como esta,
escuchar solo en `127.0.0.1`.
