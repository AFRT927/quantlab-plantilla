"""QuantLab — app de administración (REQ-02, REQ-35 a REQ-38; ADR-0014, ADR-0023).

Es solo una ventana: todos los datos y acciones pasan por la herramienta `lab` con salida JSON.
Las credenciales viajan de esta app a `lab` por la entrada estándar; nunca por el agente ni por
argumentos de línea de comandos.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from qlcore import ROOT

IS_WIN = os.name == "nt"
SERIE = "#257de0"        # color de serie única (validado: contraste >= 3:1 en claro)
SERIE_OSCURO = "#338ced"  # mismo tono, paso para fondo oscuro

st.set_page_config(page_title="QuantLab · Administración", page_icon="🧪", layout="wide")


# ---------------------------------------------------------------- acceso a `lab`
_POLLUTERS = {"VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "CONDA_PREFIX",
              "CONDA_DEFAULT_ENV", "CONDA_SHLVL", "JUPYTER_PATH", "JUPYTER_CONFIG_DIR"}


def _lab_command() -> tuple[list[str], dict]:
    """Invoca la herramienta `lab` directamente con uv, replicando el entorno aislado de lab.cmd.

    No se pasa por lab.cmd a propósito: en Windows, los argumentos de un .cmd los interpreta cmd.exe,
    y una ruta escrita por el usuario con caracteres como & o | podría romper o desviar el comando."""
    tools = ROOT / ".tools"
    uv = tools / "bin" / ("uv.exe" if IS_WIN else "uv")
    env = {k: v for k, v in os.environ.items() if k not in _POLLUTERS}
    if not uv.exists():  # entorno incompleto: se usa el envoltorio (sin argumentos del usuario en juego)
        return [str(ROOT / ("lab.cmd" if IS_WIN else "lab"))], env
    appdata = os.environ.get("APPDATA") or str(Path.home() / ".config")
    localappdata = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".cache")
    env.update({
        "PATH": str(tools / "bin") + os.pathsep + env.get("PATH", ""),
        "UV_PYTHON_INSTALL_DIR": str(tools / "python"),
        "UV_PYTHON_PREFERENCE": "only-managed",
        "UV_PYTHON": (ROOT / ".python-version").read_text(encoding="utf-8").strip(),
        "UV_CACHE_DIR": str(Path(localappdata) / "QuantLab" / "uv-cache"),
        "UV_NO_CONFIG": "1",
        "SOPS_AGE_KEY_FILE": str(Path(appdata) / "QuantLab" / "age" / "keys.txt"),
        "QUANTLAB_ROOT": str(ROOT),
        "PYTHONNOUSERSITE": "1",
    })
    return [str(uv), "run", "--quiet", "--project", str(ROOT / "tools" / "lab"), "lab"], env


def lab(*args: str, stdin: str | None = None, timeout: int = 900) -> subprocess.CompletedProcess:
    cmd, env = _lab_command()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if IS_WIN else {}
    return subprocess.run([*cmd, *args], cwd=ROOT, input=stdin, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, env=env, **kw)


def _parse_json(text: str):
    for line in reversed(text.strip().splitlines()):
        line = line.strip()
        if line.startswith(("{", "[")):
            return json.loads(line)
    raise ValueError("lab no devolvió JSON")


@st.cache_data(ttl=120, show_spinner=False)
def lab_json(*args: str):
    r = lab(*args, "--json")
    try:
        return _parse_json(r.stdout)
    except (ValueError, json.JSONDecodeError):
        return {"_error": (r.stderr or r.stdout or "sin salida").strip()[-2000:]}


def run_action(label: str, *args: str, stdin: str | None = None) -> bool:
    """Ejecuta una acción de `lab`, muestra su salida y limpia la caché. Devuelve True si tuvo éxito."""
    with st.spinner(label):
        r = lab(*args, stdin=stdin)
    out = (r.stdout + ("\n" + r.stderr if r.stderr else "")).strip()
    st.cache_data.clear()
    if r.returncode == 0:
        st.success(out or "Listo.")
        return True
    st.error(out or f"Falló (código {r.returncode}).")
    return False


def error_box(data) -> bool:
    if isinstance(data, dict) and "_error" in data:
        st.error("No se pudo consultar el laboratorio:\n\n" + data["_error"])
        return True
    return False


def fmt_bytes(n) -> str:
    if n is None:
        return "—"
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return str(n)


def dark_theme() -> bool:
    try:
        return st.context.theme.type == "dark"
    except Exception:
        return False


def open_path(path: Path | str) -> None:
    if IS_WIN:
        os.startfile(str(path))  # noqa: S606
    else:
        st.info(f"Abre manualmente: {path}")


ESTADO = {"ok": ":green[✓]", "aviso": ":orange[!]", "falta": ":red[✗]"}


# ---------------------------------------------------------------- páginas
def page_estado() -> None:
    st.title("Estado del laboratorio")
    d = lab_json("doctor")
    if error_box(d):
        return
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Versión del harness", d["version_harness"])
    c2.metric("Problemas", d["problemas"])
    c3.metric("Avisos", d["avisos"])
    c4.metric("Chequeos", len(d["checks"]))
    if d["problemas"]:
        st.error("Hay problemas que resolver. Lo más rápido: **Actualizar o reparar** (abajo).")
    elif d["avisos"]:
        st.warning("Todo funciona; hay avisos que conviene atender.")
    else:
        st.success("Todo en orden.")

    b1, b2, b3 = st.columns(3)
    if b1.button("Actualizar diagnóstico", width="stretch"):
        st.cache_data.clear()
        st.rerun()
    if b2.button("Actualizar o reparar el laboratorio", width="stretch",
                 help="Ejecuta QuantLab-Setup.cmd en una ventana aparte. Puede pedir permiso de administrador."):
        if IS_WIN:
            subprocess.Popen(["cmd", "/c", "start", "QuantLab Setup", str(ROOT / "QuantLab-Setup.cmd")], cwd=ROOT)
            st.info("El instalador se abrió en otra ventana. Cuando termine, pulsa *Actualizar diagnóstico*.")
        else:
            st.info("El instalador solo funciona en Windows.")
    if b3.button("Abrir la wiki en Obsidian", width="stretch"):
        run_action("Abriendo Obsidian…", "obsidian", "abrir")

    current = None
    for c in d["checks"]:
        if c["seccion"] != current:
            current = c["seccion"]
            st.subheader(current)
        line = f"{ESTADO[c['estado']]} {c['texto']}"
        if c["arreglo"]:
            line += f"  \n&nbsp;&nbsp;&nbsp;&nbsp;*Solución:* {c['arreglo']}"
        st.markdown(line)

    with st.expander("Perfil de hardware y migraciones"):
        h = lab_json("hardware")
        if not error_box(h):
            g = h.get("gpu", {})
            st.markdown(f"**{h['sistema']}** · {h['nucleos_logicos']} núcleos · RAM **{h['ram_gb']} GB** · "
                        f"disco libre {h['disco_libre_gb']} GB · GPU: {g.get('nombre') or 'no detectada'}  \n"
                        f"Perfil: **{h['perfil']}** · lotes: {h['lote']}")
            for a in h.get("avisos", []):
                st.markdown(f":orange[!] {a}")
        m = lab_json("migrate")
        if not error_box(m):
            if not m["migraciones"]:
                st.write("No hay migraciones definidas.")
            for mi in m["migraciones"]:
                st.markdown(f"{':green[✓]' if mi['aplicada'] else ':orange[pendiente]'} `{mi['id']}` "
                            f"({mi['alcance']}): {mi['descripcion']}")


def _manual_sections() -> list[tuple[str, str]]:
    text = (ROOT / "docs" / "manual.md").read_text(encoding="utf-8")
    parts = re.split(r"(?m)^## ", text)
    head = parts[0]
    sections = [("Introducción", head)]
    for p in parts[1:]:
        title, _, body = p.partition("\n")
        sections.append((title.strip(), "## " + p))
    return sections


def page_manual() -> None:
    st.title("Manual de uso")
    sections = _manual_sections()
    q = st.text_input("Buscar en el manual", placeholder="Ej.: hold-out, credenciales, Obsidian, respaldo")
    if q:
        terms = q.lower().split()
        found = [(t, b) for t, b in sections if all(w in b.lower() for w in terms)]
        if not found:
            st.info("No encontré esa búsqueda en el manual. Prueba con otras palabras o pregúntale a Claude Code.")
            return
        st.caption(f"{len(found)} sección(es) contienen «{q}».")
        sections = found
    titles = [t for t, _ in sections]
    pick = st.selectbox("Sección", titles, index=0)
    body = dict(sections)[pick]
    if q:
        for w in sorted(set(q.split()), key=len, reverse=True):
            if len(w) >= 3:
                body = re.sub(f"(?i)(?<![`\\w])({re.escape(w)})(?![`\\w])", r"**\1**", body)
    st.markdown(body)
    st.divider()
    c1, c2 = st.columns(2)
    for col, name in ((c1, "manual.md"), (c2, "manual.txt")):
        f = ROOT / "docs" / name
        if f.exists():
            col.download_button(f"Descargar {name}", f.read_bytes(), file_name=f"QuantLab-{name}",
                                width="stretch")


def page_recursos() -> None:
    st.title("Disco y memoria")
    if st.button("Volver a medir"):
        st.cache_data.clear()
        st.rerun()

    st.header("Disco")
    with st.spinner("Midiendo el laboratorio…"):
        d = lab_json("info", "disco")
    if error_box(d):
        return
    c1, c2, c3 = st.columns(3)
    c1.metric("Laboratorio", fmt_bytes(d["total_laboratorio"]))
    c2.metric("Fuera de la carpeta (caché y registros)", fmt_bytes(d["total_externos"]))
    c3.metric("Libre en el disco", fmt_bytes(d["disco"]["libre"]),
              help=f"de {fmt_bytes(d['disco']['total'])}")

    parts = sorted(d["partes"], key=lambda x: x["bytes"])
    color = SERIE_OSCURO if dark_theme() else SERIE
    fig = go.Figure(go.Bar(
        x=[p["bytes"] / 1024 ** 2 for p in parts], y=[p["parte"] for p in parts], orientation="h",
        marker=dict(color=color, line=dict(width=0)), width=0.6,
        text=[fmt_bytes(p["bytes"]) for p in parts], textposition="outside", cliponaxis=False,
        customdata=[[p["descripcion"], fmt_bytes(p["bytes"])] for p in parts],
        hovertemplate="<b>%{y}</b><br>%{customdata[1]}<br>%{customdata[0]}<extra></extra>"))
    fig.update_layout(
        height=36 * len(parts) + 60, margin=dict(l=10, r=70, t=10, b=30),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False,
        xaxis=dict(title="MB", showgrid=True, gridcolor="rgba(128,128,128,0.15)", zeroline=False),
        yaxis=dict(showgrid=False), bargap=0.25, hoverlabel=dict(align="left"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with st.expander("Ver como tabla"):
        rows = [{"Parte": p["parte"], "Tamaño": fmt_bytes(p["bytes"]), "Bytes": p["bytes"],
                 "Qué es": p["descripcion"]} for p in sorted(d["partes"], key=lambda x: -x["bytes"])]
        rows += [{"Parte": e["parte"] + " (fuera)", "Tamaño": fmt_bytes(e["bytes"]), "Bytes": e["bytes"],
                  "Qué es": e["ruta"]} for e in d["externos"]]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption("Entornos, Python y caché se regeneran solos: no hace falta respaldarlos. "
               "Libros, datos y artefactos sí: pestaña Respaldo.")

    st.header("Memoria")
    m = lab_json("info", "memoria")
    if error_box(m):
        return
    s = m["sistema"]
    c1, c2, c3 = st.columns(3)
    c1.metric("RAM usada en el PC", f"{s['porcentaje']:.0f} %", help=f"{fmt_bytes(s['usada'])} de {fmt_bytes(s['total'])}")
    c2.metric("RAM disponible", fmt_bytes(s["disponible"]))
    c3.metric("Usada por el laboratorio", fmt_bytes(m["laboratorio"]), help=f"{len(m['procesos'])} proceso(s)")
    if m["procesos"]:
        st.dataframe(pd.DataFrame([{"Proceso": p["rol"], "Memoria": fmt_bytes(p["rss"]), "PID": p["pid"]}
                                   for p in m["procesos"]]), hide_index=True, width="stretch")


def page_credenciales() -> None:
    st.title("Credenciales de MetaTrader 5")
    st.caption("Se guardan cifradas en `secrets/mt5.yaml` y viajan así a GitHub. Desde aquí nunca se muestran. "
               "Escríbelas solo en esta app o en la consola, **nunca en el chat del agente**.")
    s = lab_json("secrets", "list")
    if error_box(s):
        return
    if not s["llave_existe"]:
        st.error("No hay llave de cifrado en este PC. Ejecuta *Actualizar o reparar* en la pestaña Estado.")
        return

    acc = s["cuentas"]
    if acc:
        st.dataframe(pd.DataFrame([{"Cuenta": a["alias"], "Tipo": a["tipo"]} for a in acc]),
                     hide_index=True, width="stretch")
    else:
        st.info("Aún no hay cuentas guardadas.")

    st.subheader("Agregar o actualizar una cuenta")
    with st.form("cuenta", clear_on_submit=True):
        c1, c2 = st.columns(2)
        alias = c1.text_input("Nombre de la cuenta", placeholder="icm-demo",
                              help="Si ya existe, se actualizan sus datos. Letras, números y guiones, sin espacios.")
        tipo = c2.radio("Tipo", ["demo", "real"], horizontal=True)
        login = c1.text_input("Login (número de cuenta)")
        server = c2.text_input("Servidor", placeholder="Broker-Demo")
        password = st.text_input("Contraseña", type="password")
        if st.form_submit_button("Guardar cifrada", type="primary"):
            if not (alias and login and server and password):
                st.error("Completa los cuatro campos.")
            else:
                payload = json.dumps({"login": login, "password": password, "server": server})
                run_action("Cifrando…", "secrets", "set-mt5", alias.strip(), "--stdin", "--tipo", tipo, stdin=payload)

    if acc:
        st.subheader("Clasificar o eliminar")
        c1, c2, c3 = st.columns([2, 1, 1])
        pick = c1.selectbox("Cuenta", [a["alias"] for a in acc])
        nuevo = c2.radio("Marcar como", ["demo", "real"], horizontal=True, key="tipo_existente")
        if c3.button("Guardar tipo", width="stretch"):
            run_action("Guardando…", "secrets", "set-tipo", pick, nuevo)
        borrar = st.checkbox(f"Confirmo que quiero eliminar la cuenta «{pick}»")
        if st.button("Eliminar cuenta", disabled=not borrar):
            run_action("Eliminando…", "secrets", "remove", pick)

    st.info("Tras cualquier cambio: **commit y Push** en GitHub Desktop, para que llegue a tus otros PCs.")

    with st.expander("Llave de cifrado"):
        st.markdown(f"La llave vive en `{s['llave']}`. **Respáldala** en tu gestor de contraseñas: "
                    "sin ella no podrás descifrar las credenciales en otro PC. No viaja en GitHub ni en los respaldos.")
        if st.button("Abrir la carpeta de la llave"):
            open_path(Path(s["llave"]).parent)
        st.markdown("**Cambiar la llave** (si sospechas que quedó expuesta): se crea una nueva, se vuelve a cifrar "
                    "todo y la anterior queda guardada junto a ella. Después debes respaldar la nueva y copiarla a tus otros PCs.")
        ok = st.checkbox("Entiendo que deberé respaldar la llave nueva")
        if st.button("Cambiar la llave", disabled=not ok):
            run_action("Rotando la llave…", "secrets", "rotate")


def page_terminales() -> None:
    st.title("Terminales MetaTrader 5")
    st.caption("Marca cada terminal como demo o real. Desde la Fase 3, el agente solo podrá operar en el probador "
               "o en terminales demo (REQ-13).")
    if st.button("Detectar terminales"):
        run_action("Buscando terminales…", "terminals", "detect")
    t = lab_json("terminals", "list")
    if error_box(t):
        return
    if not t:
        st.info("No se detectaron terminales MT5. Instala uno y pulsa *Detectar terminales*.")
        return
    st.dataframe(pd.DataFrame([{"Terminal": x["alias"], "Tipo": x["tipo"],
                                "Instalación": "portable" if x["portable"] else "estándar",
                                "Encontrado": "sí" if x["existe"] else "NO", "Ruta": x["ruta"]} for x in t]),
                 hide_index=True, width="stretch")
    c1, c2, c3 = st.columns([2, 1, 1])
    pick = c1.selectbox("Terminal", [x["alias"] for x in t])
    tipo = c2.radio("Marcar como", ["demo", "real"], horizontal=True)
    if c3.button("Guardar", width="stretch"):
        run_action("Guardando…", "terminals", "mark", pick, tipo)


def page_respaldo() -> None:
    st.title("Respaldo")
    st.caption("Respalda lo que no viaja en GitHub: datos de mercado, libros, libros procesados y artefactos de "
               "experimentos. Lo demás se regenera solo. La llave de cifrado se respalda aparte.")
    b = lab_json("backup", "list")
    if error_box(b):
        return
    p = b["pendiente_por_respaldar"]
    c1, c2 = st.columns(2)
    c1.metric("Contenido por respaldar", fmt_bytes(p["bytes"]), help=f"{p['archivos']} archivo(s)")
    c2.metric("Respaldos guardados", len(b["respaldos"]))

    st.subheader("Carpeta de respaldo")
    with st.form("destino"):
        dest = st.text_input("Carpeta (disco externo o carpeta sincronizada de OneDrive o Google Drive)",
                             value=b["destino"] or "", placeholder=r"D:\Respaldos\QuantLab")
        keep = st.number_input("Cuántos respaldos conservar", 1, 50, int(b.get("conservar") or 5))
        if st.form_submit_button("Guardar carpeta"):
            if dest.strip():
                run_action("Comprobando la carpeta…", "backup", "set-dest", dest.strip(), "--conservar", str(int(keep)))
            else:
                st.error("Escribe una carpeta.")

    if b["destino"]:
        if st.button("Crear respaldo ahora", type="primary"):
            run_action("Creando el respaldo (puede tardar con libros o datos grandes)…", "backup", "create")
        if b["respaldos"]:
            st.subheader("Respaldos")
            st.dataframe(pd.DataFrame([{"Archivo": r["archivo"], "Creado": r.get("creado", "—"),
                                        "Archivos": r.get("archivos"), "Tamaño": fmt_bytes(r.get("bytes")),
                                        "Equipo": r.get("equipo", ""),
                                        "Estado": r.get("error") or ("correcto" if r.get("de_este_laboratorio", True)
                                                                     else "de otro laboratorio")}
                                       for r in b["respaldos"]]), hide_index=True, width="stretch")
            st.subheader("Restaurar")
            pick = st.selectbox("Respaldo", [r["archivo"] for r in b["respaldos"]
                                             if "error" not in r and r.get("de_este_laboratorio", True)])
            over = st.checkbox("Reemplazar archivos que existan con otro contenido",
                               help="Si no lo marcas, solo se recupera lo que falta y no se toca nada existente.")
            sure = st.checkbox("Confirmo la restauración")
            if st.button("Restaurar", disabled=not (pick and sure)):
                args = ["backup", "restore", pick] + (["--sobrescribir"] if over else [])
                run_action("Restaurando y verificando huellas…", *args)

    st.divider()
    st.subheader("Llevar el laboratorio a otro PC")
    st.markdown("**Con todo tu contenido:** pulsa *Crear respaldo ahora*, guarda tu llave de cifrado "
                "(`%APPDATA%\\QuantLab\\age\\keys.txt`) y sube tus cambios con GitHub Desktop. En el otro PC: "
                "clona el repositorio, copia la llave y ejecuta el instalador; si encuentra la carpeta "
                f"`Respaldos-QuantLab` en Google Drive u OneDrive, restaura solo lo que falta. Detalle en el Manual, 12.3.")
    st.markdown("**Solo la tecnología, sin nada tuyo:** crea una **plantilla limpia**. Lleva el código, las reglas del "
                "agente y las versiones fijadas; no lleva la wiki, los PDFs, los experimentos, los EA propios, las "
                "credenciales ni la clasificación de tus cuentas, y empieza un repositorio nuevo sin historial. Antes de "
                "entregarla se verifica que no contenga secretos ni identificadores tuyos; si algo falla, no se crea.")
    with st.form("plantilla"):
        destino = st.text_input("Carpeta nueva para la plantilla (fuera del laboratorio)",
                                value=str(ROOT.parent / "quantlab-plantilla"))
        if st.form_submit_button("Crear plantilla limpia") and destino.strip():
            run_action("Creando y verificando la plantilla…", "plantilla", destino.strip())


def lab_fondo(*args: str) -> None:
    """Lanza una acción larga de `lab` sin esperar (sigue aunque se cierre la app)."""
    cmd, env = _lab_command()
    env["PYTHONIOENCODING"] = "utf-8"
    kw = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS} if IS_WIN else {"start_new_session": True}
    subprocess.Popen([*cmd, *args], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)


def _duracion(seg: float) -> str:
    seg = int(seg)
    if seg < 3600:
        return f"{max(1, seg // 60)} min"
    h, m = divmod(seg // 60, 60)
    return f"{h} h {m} min" if h < 48 else f"{h // 24} días {h % 24} h"


def page_biblioteca() -> None:
    st.title("Biblioteca de PDFs")
    st.caption("Deja tus libros y papers en PDF en la bandeja: se procesan solos en segundo plano (cada 15 minutos, "
               "con el equipo enchufado) y quedan disponibles para Claude con cita de libro y página. "
               "La wiki se consulta primero; la biblioteca aporta el pasaje literal.")
    e = lab_json("biblioteca", "estado")
    if error_box(e):
        return
    listos = sum(1 for b in e["libros"] if b["completo"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("PDFs en la bandeja", e["pdfs"])
    c2.metric("Pendientes", len(e["pendientes"]), help="\n".join(e["pendientes"]) or None)
    c3.metric("Listos para buscar", listos)
    c4.metric("Páginas por revisar", e["por_revisar"])
    m = e["modelos"]
    if not m["completo"]:
        st.warning("Faltan modelos de la biblioteca en este PC. Ejecuta el acceso directo **QuantLab - Instalar o "
                   "actualizar** (la primera vez descarga varios GB).")
    if e["procesando_pid"]:
        pr = e.get("progreso")
        if pr and pr.get("fase") == "indexando":
            st.info("Procesando en segundo plano: actualizando el índice de búsqueda.")
        elif pr and pr.get("total"):
            titulo = next((x["titulo"] for x in e["libros"] if x["slug"] == pr["libro"]), None) or pr["archivo"]
            st.info(f"Procesando en segundo plano: **{titulo}**, página {pr['hechas']} de {pr['total']}.")
            st.progress(min(1.0, pr["hechas"] / pr["total"]))
            partes = []
            if pr.get("segundos_por_pagina"):
                partes.append(f"{pr['segundos_por_pagina']:.0f} s por página en este PC")
            if pr.get("segundos_restantes_libro") is not None:
                partes.append(f"faltan ~{_duracion(pr['segundos_restantes_libro'])} para este libro")
            if pr.get("segundos_restantes") is not None and pr["segundos_restantes"] != pr.get("segundos_restantes_libro"):
                partes.append(f"~{_duracion(pr['segundos_restantes'])} para toda la bandeja")
            st.caption(" · ".join(partes) + (f" · actualizado {pr['actualizado'][11:16]}" if pr.get("actualizado") else ""))
        else:
            st.info("Procesando en segundo plano: preparando el siguiente libro.")
    b1, b2 = st.columns(2)
    if b1.button("Abrir la bandeja (carpeta de libros)", width="stretch"):
        (ROOT / "vault" / "raw" / "libros").mkdir(parents=True, exist_ok=True)
        open_path(ROOT / "vault" / "raw" / "libros")
    if b2.button("Procesar ahora", width="stretch", disabled=bool(e["procesando_pid"]) or not e["pendientes"]):
        lab_fondo("biblioteca", "vigilar")
        st.cache_data.clear()
        st.success("Procesando en segundo plano. Puedes cerrar la app; el avance se ve aquí al volver.")

    if e["libros"]:
        st.subheader("Libros")
        st.dataframe(pd.DataFrame([{"Libro": x["titulo"] or x["slug"], "Identificador": x["slug"],
                                    "Año": x["anio"], "Estado": "listo" if x["completo"] else f"{x['hechas']}/{x['paginas']}",
                                    "Perfil": x["perfil"], "Por revisar": x["por_revisar"]} for x in e["libros"]]),
                     hide_index=True, width="stretch")

    st.subheader("Perfil de extracción")
    perfiles = {"rapida": "Rápida: texto, tablas y OCR; fórmulas sin convertir",
                "formulas": "Fórmulas: además, fórmulas a LaTeX y tablas en modo preciso",
                "completa": "Completa: además, una descripción en texto de cada figura"}
    elegido = st.radio("Perfil", list(perfiles), index=list(perfiles).index(e["perfil"]),
                       format_func=lambda k: perfiles[k], label_visibility="collapsed")
    c1, c2 = st.columns(2)
    if c1.button("Guardar perfil", disabled=elegido == e["perfil"], width="stretch"):
        run_action("Guardando…", "biblioteca", "configurar", "--perfil", elegido)
        st.info("Los libros ya procesados se reprocesarán con el nuevo perfil en segundo plano.")
    if c2.button("Comparar perfiles con mis PDFs", width="stretch", disabled=not e["pdfs"]):
        lab_fondo("biblioteca", "comparar")
        st.success("Comparando en segundo plano (puede tardar varios minutos). El informe se abrirá en el navegador.")

    if e["por_revisar"]:
        st.subheader("Páginas por revisar")
        r = lab_json("biblioteca", "revisar")
        if not error_box(r):
            st.dataframe(pd.DataFrame([{"Libro": x["libro"], "Página": x["pagina"], "Motivo": "; ".join(x["motivos"])}
                                       for x in r]), hide_index=True, width="stretch")

    st.subheader("Probar una búsqueda")
    with st.form("buscar"):
        q = st.text_input("Pregunta (en español o en inglés)")
        if st.form_submit_button("Buscar") and q.strip():
            with st.spinner("Buscando (la primera búsqueda carga los modelos)…"):
                r = lab("biblioteca", "buscar", q.strip(), "--json")
            try:
                res = _parse_json(r.stdout)
            except (ValueError, json.JSONDecodeError):
                st.error((r.stderr or r.stdout or "sin salida").strip()[-2000:])
                res = []
            for x in res:
                st.markdown(f"**{x['cita']}** · {x['titulo']} — {x['seccion'] or ''}")
                st.text(x["texto"][:1200])
            if not res and r.returncode == 0:
                st.info("Sin resultados.")


def page_modelo() -> None:
    st.title("Modelo de IA")
    a = lab_json("agent", "estado")
    if error_box(a):
        return
    c1, c2, c3 = st.columns(3)
    c1.metric("Modelo por defecto", a.get("modelo_nombre") or a.get("modelo") or "—")
    c2.metric("Proveedor", a.get("proveedor") or "—")
    c3.metric("Adaptadores", ", ".join(a.get("adaptadores", [])) or "—")
    if a["sincronizado"]:
        st.success("El adaptador del agente está sincronizado con el núcleo del harness.")
    else:
        st.error("El adaptador está desincronizado:\n\n" + "\n".join(f"- {x}" for x in a["problemas"]))
    if st.button("Regenerar adaptadores"):
        run_action("Regenerando…", "agent", "sync")
    st.subheader("Procedimientos del agente (skills)")
    st.write(", ".join(f"`{s}`" for s in a.get("skills", [])))
    st.markdown("""
**Cambiar de modelo o de proveedor** es un cambio del harness (ADR-0009): se documenta con un ADR, se corren las
evaluaciones antes y después y, si hace falta, se migra. Pídeselo a Claude Code, por ejemplo:
*"quiero evaluar el cambio al modelo X; prepara el ADR y corre las evaluaciones"*.
Las reglas (`AGENTS.md`) y los procedimientos (`.agents/skills/`) están en formatos abiertos que otros agentes también leen.
""")


PAGES = {
    "Estado": page_estado,
    "Manual": page_manual,
    "Disco y memoria": page_recursos,
    "Credenciales": page_credenciales,
    "Terminales MT5": page_terminales,
    "Biblioteca": page_biblioteca,
    "Respaldo": page_respaldo,
    "Modelo de IA": page_modelo,
}

with st.sidebar:
    st.markdown("### QuantLab\nAdministración")
    choice = st.radio("Sección", list(PAGES), label_visibility="collapsed")
    st.divider()
    st.caption(f"Laboratorio en `{ROOT}`")
    st.caption("Esta app es solo una ventana: el laboratorio funciona igual con ella cerrada. "
               "Cerrar la pestaña no la detiene; para apagarla del todo: `lab stop admin`.")

PAGES[choice]()
