# ADR-0034: Migración total y plantilla limpia

- **Estado**: aceptado
- **Fecha**: 2026-12-04
- **Versión del harness**: 0.12.0
- **Requisitos**: REQ-03, REQ-43 · Desarrolla: ADR-0013, ADR-0027

## Contexto
El usuario (investigador principal) pidió dos formas de llevar el laboratorio a otro PC: **total** (tecnología
más todo el contenido y conocimiento) y **limpia** (solo la tecnología, empezando de cero), con la condición
expresa de que la limpia **no migre ninguna información delicada**. Hasta 0.11 la migración total exigía elegir
a mano la carpeta de respaldo, y no existía forma de separar la tecnología del contenido: el repositorio mezcla
ambos y su historial conserva todo lo que alguna vez se subió.

## Decisión

### Plantilla limpia (`lab plantilla <carpeta>`, botón en la app)
- **Lista blanca**, no lista negra: solo se copian archivos versionados en prefijos y archivos de tecnología
  explícitos (código, reglas del agente, skills, harness, documentación, entornos con lockfile, apps del
  laboratorio, EA y script de ejemplo, plantillas de la wiki, configuración técnica y versiones de modelos).
  Algo nuevo no viaja hasta que se agregue a la lista a propósito.
- **Siempre fuera**: wiki (se crea vacía), bandeja de PDFs, `_procesado`, experimentos, notebooks y apps propios,
  EA propios, `secrets/`, `.sops.yaml` (llave pública del laboratorio), `config/cuentas.yaml`,
  `config/terminales-tipo.yaml` y todo archivo local.
- **Sin historial**: la copia empieza con `git init` y un único commit.
- **Verificación antes de entregar**: revisor de secretos sobre cada archivo; ningún archivo en carpetas de
  contenido fuera de los esqueletos; ninguna aparición de los identificadores de este laboratorio (alias de
  cuentas y terminales, llave pública, nombres de estrategias, experimentos y síntesis de la wiki, nombres de
  PDFs). Si algo falla, la copia se borra y no se entrega.
- `config/laboratorio.yaml` marca `origen: plantilla`. En el PC de destino el instalador crea una llave nueva.

### Migración total
- **Identidad del laboratorio**: el primer commit de su repositorio. Viaja sola con cualquier clon (no hay
  archivo que olvidar subir) y una plantilla, que empieza un repositorio nuevo, tiene otra.
- Cada respaldo anota esa identidad. La rotación **nunca borra** respaldos de otro laboratorio, `restore` no
  restaura respaldos ajenos (salvo `--forzar`) y `set-dest` rechaza una carpeta con respaldos solo ajenos.
- Respaldos anteriores a 0.12.0 (sin identidad): se aceptan en el laboratorio original, nunca en uno creado
  desde una plantilla.
- **Instalador**: si no hay carpeta de respaldo configurada, busca `Respaldos-QuantLab` en el perfil, OneDrive,
  Google Drive (`Mi unidad`/`My Drive`) y unidades D: a Z:; si hay respaldos de este laboratorio, configura la
  carpeta y restaura lo que falta (nunca reemplaza, verifica cada huella). Corre antes del vigilante de PDFs,
  para que lo restaurado no se vuelva a procesar.

## Alternativas consideradas
- Lista negra de contenido para la plantilla: cualquier carpeta de contenido nueva se filtraría sin aviso.
- Archivo `config/laboratorio.yaml` con un UUID como identidad: si no se sube antes de migrar, el PC nuevo
  generaría otro y no reconocería sus propios respaldos.
- Restaurar siempre sin preguntar en cualquier carpeta encontrada: podría traer contenido de otro laboratorio.

## Consecuencias
- Migración total: clonar, aportar la llave y ejecutar el instalador; el resto es automático si la carpeta de
  respaldo ya está sincronizada. MetaTrader 5 y los inicios de sesión siguen siendo manuales.
- Plantilla: un laboratorio funcional sin nada del usuario, listo para publicarse como repositorio privado nuevo.
