# ADR-0027: Misma capacidad en cualquier PC sin pasos manuales repetidos

- **Estado**: aceptado
- **Fecha**: 2026-12-03
- **Versión del harness**: 0.9.2

## Contexto
REQ-03 pide que clonar, ejecutar el instalador y aportar la llave deje el laboratorio idéntico en cualquier
PC. Al validar la Fase 3 en el PC del usuario aparecieron dos pasos manuales que se repetirían en cada PC:

1. **El servidor MCP `quantlab-mt5` no aparecía en Claude Code.** Claude Code no deja que un repositorio
   apruebe sus propios servidores: `enabledMcpjsonServers` en `.claude/settings.json` del proyecto se
   ignora mientras la carpeta no sea de confianza. El usuario tuvo que activarlo a mano en el panel
   Conectores. Las aprobaciones de la configuración personal (`~/.claude/settings.json`) sí cuentan en
   cualquier carpeta ([documentación de MCP de Claude Code](https://code.claude.com/docs/en/mcp.md)).
2. **La clasificación demo/real de los terminales** vivía solo en `config/terminals.yaml`, que es propio de
   cada PC y no se versiona. En un PC nuevo había que volver a clasificar cada terminal.

El usuario pidió expresamente que cualquier actualización necesaria para tener los mismos alcances en
cualquier PC se haga (2026-12-03).

## Decisión
- `lab setup` (y por tanto el instalador) agrega `quantlab-mt5` a `enabledMcpjsonServers` de la
  configuración personal de Claude Code (`%USERPROFILE%\.claude\settings.json`, o `CLAUDE_CONFIG_DIR`).
  Solo agrega ese nombre; conserva todas las demás claves; guarda una copia `.bak`; escribe de forma
  atómica; no toca un archivo que no pueda leer; y respeta un `disabledMcpjsonServers` del usuario.
- `lab doctor` informa si el servidor está aprobado, pendiente o desactivado por el usuario.
- La clasificación demo/real de terminales pasa a `config/terminales-tipo.yaml` (versionado, por alias,
  sin rutas ni secretos). `lab terminals mark` escribe en los dos archivos; `lab terminals detect` aplica
  la clasificación conocida a un terminal que en este PC no tenga una.
- Migración `0002` (local): copia al archivo versionado lo ya clasificado en cada PC, sin sobrescribir.
- `write_yaml` escribe siempre con finales de línea LF.

## Seguridad (REQ-13)
Llevar "demo" a otro PC no debilita la barrera: al conectar, `qlcore.mt5conn` compara con el tipo que
informa el servidor y bloquea si la cuenta es real, sea cual sea la clasificación local.

## Alternativas consideradas
- Pedir al usuario que active el servidor en cada PC: es el paso manual que se quiere eliminar.
- `enableAllProjectMcpServers: true` en la configuración personal: aprobaría servidores de cualquier
  repositorio que el usuario abra. Se descartó; se aprueba solo `quantlab-mt5` por nombre.
- Versionar `config/terminals.yaml` completo: tiene rutas propias de cada PC. Se descartó.

## Consecuencias
- Un PC nuevo queda con `quantlab-mt5` disponible y los terminales conocidos ya clasificados.
- Tras la migración 0002, `config/terminales-tipo.yaml` aparece como archivo nuevo en GitHub Desktop: se
  sube con un commit normal.
- Un terminal nunca visto sigue llegando "sin clasificar", como debe ser.
