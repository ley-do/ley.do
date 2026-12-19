"""Presenta en la portada las mismas filas que publican los directorios."""
from collections import Counter
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re

from mkdocs.structure.files import File
from mkdocs.utils import write_file


DIRECTORIO = re.compile(r"(constitucion|(?:leyes|decretos)/\d{4})/index\.md")
# La plantilla común de los tres directorios ya incluye el enlace y el título breve.
FILA = re.compile(
    r'<a class="leydo-doc" href="([\w-]+/)">\s*'
    r'<span class="leydo-doc-num">([^<]+)</span>\s*'
    r'<span class="leydo-doc-date">([^<]+)</span>\s*'
    r'<span class="leydo-doc-title">([^<]+)</span>\s*</a>'
)


def on_files(files, *, config):
    """El HTML y sus recursos deben coincidir aun con versiones anteriores en caché."""
    for recursos, ruta in (
        (config.extra_css, "assets/stylesheets/leydo.css"),
        (config.extra_javascript, "assets/javascripts/leydo.js"),
    ):
        original = files.get_file_from_path(ruta)
        contenido = original.content_bytes
        base, extension = ruta.rsplit(".", 1)
        version = sha256(contenido).hexdigest()[:12]
        destino = f"{base}.{version}.{extension}"
        # Conservar también la ruta estable para las páginas que ya están abiertas.
        files.append(File.generated(config, destino, content=contenido))
        for i, recurso in enumerate(recursos):
            # mkdocs serve puede reutilizar la configuración entre dos compilaciones.
            if isinstance(recurso, str) and re.fullmatch(
                rf"{re.escape(base)}(?:\.[a-f0-9]{{12}})?\.{extension}", recurso
            ):
                recursos[i] = destino
    return files


def on_page_markdown(markdown, *, page, config, files):
    # La nota editorial no cambia la transcripción ni su huella archivada.
    if page.file.src_uri == "leyes/2025/ley-074-2025.md":
        nota = """
## Versiones y reformas
Esta ficha conserva el documento original de 2025. Antes de usarlo como texto aplicable, consulte la [edición oficial que incorpora la Ley 44-26](https://www.consultoria.gov.do/api/document/3406136) y la [reforma posterior, Ley 88-26](https://www.consultoria.gov.do/uploads/1793899193920-c383fdaf-5f07-40eb-a07f-3942aa9d644e.pdf).

[Ver la guía de versiones del Código Penal](../../guias/verificar-una-norma.md) · [Ver la guía sobre IA y justicia](../../guias/ia-y-justicia.md)

"""
        return markdown.replace("\n## Texto\n", "\n" + nota + "## Texto\n", 1)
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
