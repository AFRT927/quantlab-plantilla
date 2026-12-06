# ADR-0002: Credenciales MT5 cifradas con sops + age

- **Estado**: aceptado · **Fecha**: 2026-12-01 · **Versión**: 0.1.0

## Contexto
El usuario quiere que las credenciales de sus cuentas MT5 viajen con el repo para portabilidad.
Subirlas en claro expone cuentas reales ante cualquier fuga del repo o de un token de GitHub.

## Decisión
`secrets/mt5.yaml` se versiona cifrado con sops (valores cifrados, claves legibles) usando una
llave age. La llave privada vive fuera del repo (`%APPDATA%\sops\age\keys.txt`) y el usuario la
respalda en su gestor de contraseñas. El agente nunca descifra en consola; el código accede vía
`qlcore.secrets` en tiempo de ejecución.

## Alternativas consideradas
- `.env` fuera de git: no es portable.
- git-crypt: cifra archivos enteros y es menos amigable en Windows.
- Texto plano en repo privado: riesgo inaceptable.

## Consecuencias
Mudanza de PC requiere copiar un archivo (la llave). Si se pierde la llave, se pierden los
secretos cifrados (se vuelven a cargar con `lab secrets set-mt5`).
