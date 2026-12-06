"""Operaciones mecánicas sobre la wiki, deterministas y seguras.
El agente decide QUÉ cambiar (skill wiki-editar); este módulo garantiza que los enlaces,
el índice y el archivo queden íntegros."""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import yaml

from .common import ROOT

VAULT = ROOT / "vault"
WIKI = VAULT / "wiki"
ARCHIVE = WIKI / "_archivo"
SPECIAL = {"index", "log", "overview"}
LINK = re.compile(r"(!?)\[\[([^\]|#]+)(#[^\]|]*)?(\|[^\]]*)?\]\]")
VALID = {
    "estado": {"borrador", "revisado", "validado", "archivado", "idea", "investigando", "descartada",
               "preregistrado", "ejecutando", "concluido", "abierta", "respondida"},
    "confianza": {"baja", "media", "alta"},
}


def _pages() -> dict[str, Path]:
    return {p.stem: p for p in WIKI.rglob("*.md")}


def _content_pages() -> dict[str, Path]:
    return {k: p for k, p in _pages().items()
            if k not in SPECIAL and ARCHIVE not in p.parents}


def _frontmatter(text: str) -> dict | None:
    if not text.startswith("---"):
        return None
    try:
        end = text.index("\n---", 3)
        return yaml.safe_load(text[3:end]) or {}
    except (ValueError, yaml.YAMLError):
        return None


def _links(text: str) -> list[str]:
    return [m.group(2).strip() for m in LINK.finditer(text)]


def _targets() -> set[str]:
    """Todo lo enlazable en la bóveda: notas por nombre y adjuntos por nombre con extensión."""
    names = set()
    for p in VAULT.rglob("*"):
        if p.is_file() and ".obsidian" not in p.parts:
            names.add(p.stem if p.suffix == ".md" else p.name)
            names.add(p.relative_to(VAULT).with_suffix("").as_posix())
    return names


def check() -> int:
    pages, content, targets = _pages(), _content_pages(), _targets()
    errors, warns = [], []
    inbound = {k: 0 for k in content}
    index_text = (WIKI / "index.md").read_text(encoding="utf-8")
    index_links = set(_links(index_text))

    for name, p in pages.items():
        text = p.read_text(encoding="utf-8")
        for t in _links(text):
            base = t.split("/")[-1]
            if t not in targets and base not in targets:
                errors.append(f"enlace roto en {name}: [[{t}]]")
            elif base in inbound and name not in SPECIAL and base != name:
                inbound[base] += 1
        if name in content:
            fm = _frontmatter(text)
            if fm is None:
                errors.append(f"{name}: sin frontmatter válido")
                continue
            for field in ("tipo", "estado", "actualizado"):
                if not fm.get(field):
                    errors.append(f"{name}: falta '{field}' en frontmatter")
            for field, ok in VALID.items():
                v = fm.get(field)
                if v and str(v) not in ok:
                    errors.append(f"{name}: {field}='{v}' no es válido")

    for k in content:
        if k not in index_links:
            errors.append(f"{k}: no está en index.md")
        if inbound[k] == 0:
            warns.append(f"{k}: página huérfana (ninguna otra página la enlaza)")
    for t in index_links:
        if t not in pages and t not in targets:
            errors.append(f"index.md enlaza a [[{t}]], que no existe")

    for e in errors:
        print(f"  [error] {e}")
    for w in warns:
        print(f"  [aviso] {w}")
    print(f"\nwiki: {len(content)} páginas · {len(errors)} errores · {len(warns)} avisos")
    return 1 if errors else 0


def backlinks(page: str) -> list[str]:
    found = []
    for name, p in _pages().items():
        if name != page and page in _links(p.read_text(encoding="utf-8")):
            found.append(name)
    return sorted(found)


def _rewrite_links(old: str, new: str) -> int:
    changed = 0
    for p in VAULT.rglob("*.md"):
        if ".obsidian" in p.parts:
            continue
        text = p.read_text(encoding="utf-8")

        def repl(m):
            if m.group(2).strip() != old:
                return m.group(0)
            return f"{m.group(1)}[[{new}{m.group(3) or ''}{m.group(4) or ''}]]"

        new_text = LINK.sub(repl, text)
        if new_text != text:
            p.write_text(new_text, encoding="utf-8")
            changed += 1
    return changed


def rename(old: str, new: str) -> int:
    pages = _pages()
    if old not in pages:
        raise SystemExit(f"No existe la página '{old}'")
    if new in pages:
        raise SystemExit(f"Ya existe una página '{new}'")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", new):
        raise SystemExit("Nombre inválido: minúsculas, números y guiones, sin tildes.")
    src = pages[old]
    src.rename(src.with_name(f"{new}.md"))
    n = _rewrite_links(old, new)
    print(f"[ok] {old} -> {new} · enlaces actualizados en {n} archivo(s)")
    return 0


def archive(page: str) -> int:
    """No se borra conocimiento: se archiva con fecha, sale del índice y se informa quién lo enlaza.
    El historial completo queda además en git."""
    pages = _pages()
    if page not in pages or page in SPECIAL:
        raise SystemExit(f"No se puede archivar '{page}'")
    src = pages[page]
    text = src.read_text(encoding="utf-8")
    today = dt.date.today().isoformat()
    text = re.sub(r"^estado:.*$", "estado: archivado", text, count=1, flags=re.M)
    text = re.sub(r"^actualizado:.*$", f"actualizado: {today}", text, count=1, flags=re.M)
    text = text.replace("\n---\n", f"\n---\n\n> [!note] Archivada el {today}. Ya no forma parte del "
                        "conocimiento vigente; se conserva como historial.\n", 1)
    ARCHIVE.mkdir(exist_ok=True)
    (ARCHIVE / src.name).write_text(text, encoding="utf-8")
    src.unlink()
    idx = WIKI / "index.md"
    lines = [l for l in idx.read_text(encoding="utf-8").splitlines()
             if f"[[{page}]]" not in l and f"[[{page}|" not in l]
    idx.write_text("\n".join(lines) + "\n", encoding="utf-8")
    refs = backlinks(page)
    print(f"[ok] {page} archivada en wiki/_archivo/ y retirada del índice")
    if refs:
        print("  Páginas que aún la enlazan (actualízalas o marca el enlace como histórico):")
        for r in refs:
            print(f"   - {r}")
    return 0


# ----------------------------------------------------------------------------- exactitud de citas (ADR-0030)
CITA = re.compile(r"\(\[\[([^\]|#]+)(?:\|[^\]]*)?\]\],\s*pp?\.\s*(\d+)(?:\s*[-–]\s*(\d+))?\)")
FORMULA = re.compile(r"\$\$(.+?)\$\$", re.S)
MARCA = re.compile(r"<!-- p:(\d+) -->")


def _paginas_procesadas(slug: str) -> dict[int, str] | None:
    carpeta = VAULT / "raw" / "_procesado" / slug
    if not carpeta.is_dir():
        return None
    out: dict[int, str] = {}
    for f in sorted(carpeta.glob("[0-9][0-9]-*.md")):
        partes = MARCA.split(f.read_text(encoding="utf-8"))
        for i in range(1, len(partes) - 1, 2):
            out[int(partes[i])] = partes[i + 1]
    return out


def _norm_latex(t: str) -> str:
    t = re.sub(r"\\(left|right|displaystyle|,|;|!|quad|qquad)", "", t)
    t = re.sub(r"\\(mathrm|text|operatorname)\{([^}]*)\}", r"\2", t)
    return re.sub(r"[\s{}]", "", t)


def citas() -> int:
    """Verifica las citas de la wiki contra la biblioteca: la fuente existe, la página existe y, si hay una
    fórmula junto a la cita, coincide con alguna fórmula de esa página de la fuente."""
    import difflib
    paginas = _content_pages()
    cache: dict[str, dict | None] = {}
    problemas, revisadas, formulas = [], 0, 0
    for nombre, ruta in sorted(paginas.items()):
        texto = ruta.read_text(encoding="utf-8")
        rel = ruta.relative_to(WIKI).as_posix()
        for m in CITA.finditer(texto):
            slug, p0 = m.group(1).strip(), int(m.group(2))
            p1 = int(m.group(3) or p0)
            revisadas += 1
            if slug not in cache:
                cache[slug] = _paginas_procesadas(slug)
            fuente = cache[slug]
            if fuente is None:
                if slug not in paginas:
                    problemas.append(f"{rel}: cita a [[{slug}]], que no es una página de la wiki ni un libro procesado")
                continue
            if not any(p in fuente for p in range(p0, p1 + 1)):
                problemas.append(f"{rel}: cita p. {p0} de {slug}, que no existe en el libro procesado "
                                 f"(páginas 1-{max(fuente) if fuente else 0})")
                continue
            # Fórmulas display a menos de 400 caracteres antes de la cita.
            for f in FORMULA.finditer(texto, max(0, m.start() - 400), m.start()):
                formulas += 1
                fw = _norm_latex(f.group(1))
                candidatas = [_norm_latex(x.group(1)) for p in range(p0, p1 + 1)
                              for x in FORMULA.finditer(fuente.get(p, ""))]
                if not candidatas:
                    problemas.append(f"{rel}: fórmula citada de {slug} p. {p0}: la página procesada no tiene "
                                     "fórmulas en LaTeX para comparar (verifícala contra el PDF)")
                elif max(difflib.SequenceMatcher(None, fw, c).ratio() for c in candidatas) < 0.92:
                    problemas.append(f"{rel}: fórmula citada de {slug} p. {p0} no coincide con ninguna fórmula de "
                                     "esa página (regla 3 de exactitud: transcribir exacta)")
    for x in problemas:
        print(f"  [aviso] {x}")
    print(f"{revisadas} cita(s) con página revisadas, {formulas} fórmula(s) comparadas, {len(problemas)} aviso(s).")
    return 1 if problemas else 0


def run(action: str, page: str | None, new: str | None) -> int:
    if action == "check":
        return check()
    if action == "citas":
        return citas()
    if not page:
        raise SystemExit(f"'{action}' requiere el nombre de la página")
    if action == "backlinks":
        refs = backlinks(page)
        print("\n".join(f"  {r}" for r in refs) or "  (ninguna)")
        return 0
    if action == "rename":
        if not new:
            raise SystemExit("rename requiere: <actual> <nuevo>")
        return rename(page, new)
    return archive(page)
