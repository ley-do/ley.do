"""Presenta en la portada las mismas filas que publican los directorios."""
from collections import Counter
from datetime import datetime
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


def recolectar_catalogo(files):
    """Una fuente de filas para la portada y el panel; no incluye fuentes editoriales."""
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

    return filas, conteos, periodos


LOG_DIARIO = re.compile(r"dashboard/logs/(\d{4}-\d{2}-\d{2})\.md")


def fecha_log(files):
    """Devuelve las fechas de las entradas Markdown, de la más reciente a la antigua."""
    dias = [match[1] for archivo in files.documentation_pages()
            if (match := LOG_DIARIO.fullmatch(archivo.src_uri))]
    return sorted(set(dias), reverse=True)


def ruta_segura(raiz, ruta):
    """Las rutas de metadatos deben quedarse dentro del repositorio."""
    if not isinstance(ruta, str) or not ruta or Path(ruta).is_absolute():
        return None
    destino = (raiz / ruta).resolve()
    if not destino.is_relative_to(raiz):
        return None
    return destino


def estadisticas_panel(filas, files, raiz):
    """Cruza las rutas únicas del catálogo con la metadata individual, sin inferir vigencia."""
    paginas = {archivo.src_uri for archivo in files.documentation_pages()}
    unicas = {fila[0]: fila for fila in filas}
    totales = Counter()
    anuales = Counter()
    calidad = Counter()
    ultimas = {}
    for ruta, fila in unicas.items():
        grupo = ruta.split("/")[0]
        stem = ruta.rstrip("/")
        if stem + ".md" not in paginas:
            calidad["sin_pagina"] += 1
            continue
        totales[grupo] += 1
        try:
            fecha = datetime.strptime(fila[2].strip(), "%d/%m/%Y").date()
            ultimas[grupo] = max(fecha, ultimas.get(grupo, fecha))
        except ValueError:
            pass
        if grupo in ("leyes", "decretos"):
            anuales[(stem.split("/")[1], grupo)] += 1

        try:
            meta = json.loads((raiz / "datos" / (stem + ".json")).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            calidad["sin_metadata"] += 1
            continue
        if not isinstance(meta, dict):
            calidad["sin_metadata"] += 1
            continue
        calidad["con_metadata"] += 1
        estado = meta.get("estado_revision")
        if estado == "pendiente_revision":
            calidad["pendiente"] += 1
        elif estado in ("aprobado", "publicado"):
            calidad["aprobada"] += 1
        else:
            calidad["otro_estado"] += 1

        pdf = ruta_segura(raiz, meta.get("ruta_pdf_local"))
        if pdf and pdf.is_file():
            calidad["pdf_local"] += 1
        else:
            calidad["sin_pdf_local"] += 1
    calidad["duplicados"] = len(filas) - len(unicas)
    return totales, anuales, calidad, ultimas


def numero_es(valor):
    return f"{valor:,}".replace(",", ".")


def lista_logs(files, prefijo="", limite=None):
    dias = fecha_log(files)
    return "\n".join(f"- [{dia}]({prefijo}{dia}.md)" for dia in dias[:limite]) or "Aún no hay entradas."


def resumen_ultimo_log(files):
    dias = fecha_log(files)
    if not dias:
        return "Aún no hay entradas."
    dia = dias[0]
    entrada = next(archivo for archivo in files.documentation_pages()
                   if archivo.src_uri == f"dashboard/logs/{dia}.md")
    resumen = next((linea.removeprefix("Resumen:").strip()
                    for linea in entrada.content_string.splitlines()
                    if linea.startswith("Resumen:")), "")
    vinculo = f"[{dia}](logs/{dia}.md)"
    return f"**{vinculo}** — {resumen}" if resumen else vinculo


def render_panel(markdown, files, config):
    filas, _, _ = recolectar_catalogo(files)
    totales, anuales, calidad, ultimas = estadisticas_panel(filas, files, Path(config.docs_dir).resolve().parent)
    anos = sorted({anio for anio, _ in anuales}, reverse=True)
    tabla = ["| Año | Leyes | Decretos | Total |", "| --- | ---: | ---: | ---: |"]
    for anio in anos:
        leyes = anuales[(anio, "leyes")]
        decretos = anuales[(anio, "decretos")]
        tabla.append(f"| {anio} | {numero_es(leyes)} | {numero_es(decretos)} | {numero_es(leyes + decretos)} |")
    campos = {
        "total": sum(totales.values()),
        "constitucion": totales["constitucion"],
        "leyes": totales["leyes"],
        "decretos": totales["decretos"],
        "duplicados": calidad["duplicados"],
        "sin_pagina": calidad["sin_pagina"],
        "con_metadata": calidad["con_metadata"],
        "sin_metadata": calidad["sin_metadata"],
        "pendiente": calidad["pendiente"],
        "aprobada": calidad["aprobada"],
        "otro_estado": calidad["otro_estado"],
        "pdf_local": calidad["pdf_local"],
        "sin_pdf_local": calidad["sin_pdf_local"],
    }
    for clave, valor in campos.items():
        markdown = markdown.replace("{{ panel_" + clave + " }}", numero_es(valor))
    for grupo in ("constitucion", "leyes", "decretos"):
        fecha = ultimas.get(grupo)
        markdown = markdown.replace("{{ ultima_" + grupo + " }}",
                                    fecha.strftime("%d/%m/%Y") if fecha else "Sin fecha")
    return (markdown.replace("{{ tabla_anual }}", "\n".join(tabla))
            .replace("{{ resumen_log }}", resumen_ultimo_log(files))
            .replace("{{ ultimos_logs }}", lista_logs(files, "logs/", 5)))


def on_page_markdown(markdown, *, page, config, files):
    # La nota editorial no cambia la transcripción ni su huella archivada.
    if page.file.src_uri == "leyes/2025/ley-074-2025.md":
        nota = """
## Versiones y reformas
Esta ficha conserva el documento original de 2025. Antes de usarlo como texto aplicable, consulte la [edición oficial que incorpora la Ley 44-26](https://www.consultoria.gov.do/api/document/3406136) y la [reforma posterior, Ley 88-26](https://www.consultoria.gov.do/uploads/1793899193920-c383fdaf-5f07-40eb-a07f-3942aa9d644e.pdf).

[Ver la guía de versiones del Código Penal](../../guias/verificar-una-norma.md) · [Ver la guía sobre IA y justicia](../../guias/ia-y-justicia.md)

"""
        return markdown.replace("\n## Texto\n", "\n" + nota + "## Texto\n", 1)
    if page.file.src_uri == "dashboard/index.md":
        return render_panel(markdown, files, config)
    if page.file.src_uri == "dashboard/logs/index.md":
        return markdown.replace("{{ todos_logs }}", lista_logs(files))
    if not page.is_homepage:
        return markdown

    filas, conteos, periodos = recolectar_catalogo(files)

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
