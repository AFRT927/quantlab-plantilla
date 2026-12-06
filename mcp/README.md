# Servidor MCP `quantlab-mt5` (ADR-0021, ADR-0024)

Código: `libs/qlcore/src/qlcore/mcp_server.py`. Arranque: `lab mcp` (lo hace el agente; registrado en
`.mcp.json`, generado por `lab agent sync`). Model Context Protocol es un formato abierto: lo usan Claude y otros agentes.

| Herramienta | Qué hace |
| --- | --- |
| `terminales` · `info_cuenta` | Terminales registrados (demo/real) · servidor, tipo de cuenta, build y desfase horario |
| `historia_disponible` · `descargar_datos` · `catalogo_datos` | Datos tick y M1 con procedencia y calidad |
| `crear_experimento` · `estado_experimento` · `verificar_fechas` | Pre-registro, sellos y usos del out-of-sample (el primero es libre; nadie autoriza desde aquí) |
| `compilar` · `backtest` · `optimizar` | Strategy Tester (optimizar solo en in-sample) |
| `prueba_truncamiento` · `sensibilidad_spread` | Diagnósticos en el in-sample: anticipación y spread exacto (ADR-0030) |
| `verificar_puerta` · `cerrar_experimento` | Puerta de salida aplicada por código |
| `corridas` · `actualizar_bloques_wiki` | Registro de resultados y bloque automático de la wiki |

Deliberadamente **no** hay herramientas para enviar órdenes, autorizar out-of-sample u hold-out, ni leer credenciales.

# Servidor MCP `quantlab-biblioteca` (ADR-0028)

Código: `libs/qlrag/src/qlrag/mcp_server.py`. Arranque: `lab mcp-biblioteca` (entorno `rag`). Solo lectura.

| Herramienta | Qué hace |
| --- | --- |
| `buscar` | Búsqueda híbrida (significado + palabras exactas) con reordenador; pasajes con `cita` `([[slug]], p. N)` |
| `leer_pagina` | Texto completo de una página procesada |
| `libros` · `estado_biblioteca` | Libros y papers, pendientes, perfil de extracción, índice y modelos |
| `paginas_por_revisar` | Páginas con extracción dudosa (OCR, fórmulas sin convertir, posible pérdida de texto) |

No procesa ni borra nada (eso lo hace el vigilante) y no envía el contenido de los libros a ningún servicio.

Los dos servidores quedan aprobados en la configuración personal de Claude Code al instalar (ADR-0027).

