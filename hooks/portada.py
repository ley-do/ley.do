"""Presenta en la portada las mismas filas que publican los directorios."""
from collections import Counter
from html import unescape
import json
from pathlib import Path
import re

from mkdocs.utils import write_file


DIRECTORIO = re.compile(r"(constitucion|(?:leyes|decretos)/\d{4})/index\.md")
# La plantilla común de los tres directorios ya incluye el enlace y el título breve.
FILA = re.compile(
    r'<a class="leydo-doc" href="([\w-]+/)">\s*'
    r'<span class="leydo-doc-num">([^<]+)</span>\s*'
    r'<span class="leydo-doc-date">([^<]+)</span>\s*'
    r'<span class="leydo-doc-title">([^<]+)</span>\s*</a>'
)


def on_page_markdown(markdown, *, page, config, files):
    if not page.is_homepage:
        return markdown

    filas = []
    conteos = Counter()
    periodos = {}
    for archivo in files.documentation_pages():
        match = DIRECTORIO.fullmatch(archivo.src_uri)
        if not match:
            continue
        ruta = match[1]
        grupo = ruta.split("/")[0]
        for enlace, numero, fecha, titulo in FILA.findall(archivo.content_string):
            anio = numero[-4:]
            periodos.setdefault(grupo, set()).add(anio)
            conteos[grupo] += 1
            filas.append([f"{ruta}/{enlace}", numero, fecha, unescape(titulo)])

    # Ante el mismo número van primero las leyes. Conservamos el orden del directorio dentro de cada año.
    filas.sort(key=lambda fila: (int(fila[1][-4:]), fila[0].startswith("leyes/")), reverse=True)

    # Se carga solo al consultar. No modifica los documentos ni el índice de Material.
    write_file(
        json.dumps(filas, ensure_ascii=False, separators=(",", ":")).encode(),
        str(Path(config.site_dir) / "assets" / "catalogo.json"),
    )
    for grupo in ("constitucion", "leyes", "decretos"):
        anios = periodos.get(grupo, set())
        rango = f"{min(anios)}–{max(anios)}" if anios else ""
        markdown = markdown.replace("{{ " + grupo + " }}", f"{conteos[grupo]:,}")
        markdown = markdown.replace("{{ periodo_" + grupo + " }}", rango)
    return markdown.replace("{{ total }}", f"{len(filas):,}")
