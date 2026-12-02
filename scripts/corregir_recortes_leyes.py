#!/usr/bin/env python3
"""Repara recortes falsos de leyes, sin alterar PDFs y con auditoría reproducible."""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

import pymupdf

from scripts.normalizar_leyes_consultoria import extract, fecha_dado, write_package

MONTHS = {name: number for number, name in enumerate((
    'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
    'septiembre', 'octubre', 'noviembre', 'diciembre'), 1)}
MONTHS['setiembre'] = 9
DADA_DATE = re.compile(
    r'\bDAD[AO]\b[\s\S]{0,600}?\ba\s+los\s+[\s\S]{0,100}?\((\d{1,2})\)\s+'
    r'd[ií]as?\s+del\s+mes\s+de\s+([a-záéíóú]+)\s+del\s+a[nñ]o'
    r'[\s\S]{0,150}?\((\d{4})\)', re.I)


def safe_artifact(repo: Path, relative: str, category: str, year: int, stem: str, suffix: str) -> Path:
    expected = f'{category}/leyes/{year}/{stem}.{suffix}'
    if relative != expected or PurePosixPath(relative).is_absolute():
        raise ValueError(f'Ruta fuera del paquete: {relative}')
    path = repo
    for segment in PurePosixPath(relative).parts:
        path = path / segment
        if path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction()):
            raise ValueError(f'Enlace simbólico o junction no permitido: {relative}')
    root = (repo/category/'leyes'/str(year)).resolve()
    if not path.resolve().is_relative_to(root):
        raise ValueError(f'Ruta fuera del directorio de artefactos: {relative}')
    return path


def pdf_date(pdf: Path) -> str:
    """Contrasta la última cláusula presidencial directamente en el PDF, sin extract()."""
    with pymupdf.open(pdf) as document:
        raw = '\n'.join(page.get_text('text') for page in document[max(0,len(document)-2):])
    anchor = raw.upper().rfind('PROMULGO')
    match = DADA_DATE.search(raw, anchor) if anchor >= 0 else None
    if match is None or match[2].lower() not in MONTHS:
        raise ValueError(f'Fecha de promulgación no localizable: {pdf.name}')
    observed = date(int(match[3]), MONTHS[match[2].lower()], int(match[1]))
    return observed.strftime('%d/%m/%Y')


def changed_identities(repo: Path) -> set[tuple[int,int]]:
    """Deriva cobertura del diff frente al ancestro de main, no del reporte editable."""
    base = subprocess.run(['git','merge-base','HEAD','origin/main'],cwd=repo,
                          capture_output=True,text=True,check=True).stdout.strip()
    changed = subprocess.run(['git','diff','--name-only',base,'--','docs/leyes','datos/leyes'],
                             cwd=repo,capture_output=True,text=True,check=True).stdout.splitlines()
    groups: dict[str,set[tuple[int,int]]] = {'docs':set(),'datos':set()}
    for path in changed:
        match = re.fullmatch(r'(docs|datos)/leyes/(20\d{2})/ley-(\d+)-\2\.(md|json)',path)
        if match is None or (match[1],match[4]) not in {('docs','md'),('datos','json')}:
            raise ValueError(f'Cambio documental fuera del alcance: {path}')
        groups[match[1]].add((int(match[2]),int(match[3])))
    if not groups['docs'] or groups['docs'] != groups['datos']:
        raise ValueError('Cobertura modificada incompleta entre Markdown y JSON')
    return groups['docs']


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def plan(repo: Path) -> list[dict]:
    """Detecta candidatos y comprueba TODOS antes de autorizar una sola escritura."""
    repo = repo.resolve()
    rows = []
    for path in sorted((repo/'datos/leyes').glob('20*/*.json')):
        match = re.fullmatch(r'ley-(\d+)-(20\d{2})',path.stem)
        if match is None or path.parent.name != match[2]:
            raise ValueError(f'Nombre de paquete inválido: {path}')
        number, year = int(match[1]), int(match[2])
        stem = path.stem
        safe_artifact(repo,path.relative_to(repo).as_posix(),'datos',year,stem,'json')
        old = json.loads(path.read_text(encoding='utf-8'))
        if int(old['anio']) != year or int(old['numero']) != number:
            raise ValueError(f'Metadata incompatible con el nombre: {path}')
        if not old['ruta_pdf_local']:
            if 'no versionado en Git' in old.get('notas',''):
                continue  # PDF oficial >100 MB, referenciado por URL y hash pero no local.
            raise ValueError(f'Ruta PDF vacía sin justificación: {path}')
        pdf = safe_artifact(repo,old['ruta_pdf_local'],'archivos',year,stem,'pdf')
        md_file = safe_artifact(repo,old['ruta_markdown'],'docs',year,stem,'md')
        if not pdf.is_file():
            raise ValueError(f'PDF esperado no disponible: {pdf}')
        markdown = md_file.read_text(encoding='utf-8')
        with pymupdf.open(pdf) as original:
            page_count = len(original)
            ending = original[-1].get_text('text')
        markers = [int(n) for n in re.findall(r'(?m)^### Página (\d+) del PDF$', markdown)]
        if not markers or len(markers) >= page_count or 'PROMULGO' in markdown.upper() or 'PROMULGO' not in ending.upper():
            continue
        if sha(pdf) != old['sha256_pdf_original'] or sha(md_file) != old['sha256_markdown']:
            raise ValueError(f"Hash original distinto: {path}")
        year, number = int(old['anio']), int(old['numero'])
        inventory_path = repo/f'fuentes/consultoria_inventario_{year}_leyes_decretos.json'
        inventory = json.loads(inventory_path.read_text(encoding='utf-8'))
        source = [item for item in inventory['documentos']['leyes']
                  if str(item.get('document_id_consultoria')) == str(old.get('document_id_consultoria'))
                  and str(item.get('numero', '')).split('-')[0].lstrip('0') == str(number)]
        if len(source) != 1 or old.get('estado_revision') != 'pendiente_revision':
            raise ValueError(f"Identidad oficial o revisión no conciliada: {path}")
        if source[0].get('url_documento_consultoria_descargar') != old.get('url_pdf_original'):
            raise ValueError(f"URL del PDF original distinta: {path}")
        pages, state, trimmed = extract(pdf, number, str(year)[-2:])
        body = '\n'.join(pages).upper()
        if (state != 'extraido_desde_pdf_oficial' or len(pages) != page_count
                or 'PROMULGO' not in body or not re.search(r'\bDAD[AO]\b', body)):
            raise ValueError(f"Extracción corregida sin cierre íntegro: {path}")
        date, date_state = fecha_dado(pages)
        rows.append({'year':year,'number':number,'old_pages':len(markers),'pdf_pages':page_count,
                     'sha256_pdf_original':old['sha256_pdf_original'],'sha256_markdown_anterior':old['sha256_markdown'],
                     'fecha_fuente':old.get('fecha',''),'fecha_pdf_detectada':date,
                     'estado_fecha_pdf':date_state,'vecinos_excluidos':trimmed,
                     '_source':source[0], '_pages':pages})
    return rows


def apply(repo: Path, report_path: Path) -> dict:
    repo = repo.resolve()
    candidates = plan(repo)
    if not candidates:
        raise ValueError('No se detectaron recortes pendientes; se rehúsa sobrescribir la auditoría')
    published = []
    for row in candidates:
        year, number = row['year'], row['number']
        stem, state, count, hpdf, hmd = write_package(repo, year, row['_source'], row['_pages'], 'extraido_desde_pdf_oficial', row['vecinos_excluidos'])
        if count != row['pdf_pages'] or hpdf != row['sha256_pdf_original']:
            raise ValueError(f'El PDF cambió durante la reparación: {year}-{number}')
        metadata = json.loads((repo/f'datos/leyes/{year}/{stem}.json').read_text(encoding='utf-8'))
        md_file = repo/f'docs/leyes/{year}/{stem}.md'
        if (metadata['sha256_markdown'] != sha(md_file) or metadata['fecha'] != row['fecha_fuente']
                or metadata['estado_revision'] != 'pendiente_revision'
                or metadata['document_id_consultoria'] != row['_source']['document_id_consultoria']):
            raise ValueError(f'Metadata alterada fuera del alcance: {year}-{number}')
        published.append({k:v for k,v in row.items() if not k.startswith('_')} | {'sha256_markdown_corregido':hmd})
    report = {'tipo_auditoria':'correccion_recortes_leyes_2016_2026',
              'alcance':'PDF oficiales locales y transcripciones publicadas antes de esta corrección',
              'documentos_corregidos':len(published),'errores':[],
              'advertencias':['Los textos derivados siguen pendientes de cotejo humano; el PDF oficial prevalece.'],
              'documentos':published}
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    return report


def audit(repo: Path, report_path: Path) -> dict:
    repo = repo.resolve()
    report = json.loads(report_path.read_text(encoding='utf-8'))
    expected = changed_identities(repo)
    rows = report['documentos']
    actual = [(row['year'],row['number']) for row in rows]
    if (len(actual) != len(set(actual)) or set(actual) != expected
            or report['documentos_corregidos'] != len(expected)):
        raise ValueError(f'Cobertura de la auditoría incompleta o duplicada: reporte={len(actual)}, diff={len(expected)}')
    failures = []
    inventories = {}
    for row in rows:
        year, number = row['year'], row['number']
        stem = f'ley-{number:03d}-{year}'
        pdf_rel = f'archivos/leyes/{year}/{stem}.pdf'
        md_rel = f'docs/leyes/{year}/{stem}.md'
        json_rel = f'datos/leyes/{year}/{stem}.json'
        pdf = safe_artifact(repo,pdf_rel,'archivos',year,stem,'pdf')
        md_file = safe_artifact(repo,md_rel,'docs',year,stem,'md')
        json_file = safe_artifact(repo,json_rel,'datos',year,stem,'json')
        meta = json.loads(json_file.read_text(encoding='utf-8'))
        for key, relative in (('ruta_pdf_local',pdf_rel),('ruta_markdown',md_rel),('ruta_json',json_rel)):
            safe_artifact(repo,meta[key],relative.split('/')[0],year,stem,relative.rsplit('.',1)[-1])
        md = md_file.read_text(encoding='utf-8')
        with pymupdf.open(pdf) as document:
            count = len(document)
        source_date = pdf_date(pdf)
        if year not in inventories:
            inv = repo/f'fuentes/consultoria_inventario_{year}_leyes_decretos.json'
            inventories[year] = json.loads(inv.read_text(encoding='utf-8'))['documentos']['leyes']
        sources = [entry for entry in inventories[year]
                   if str(entry.get('document_id_consultoria')) == str(meta.get('document_id_consultoria'))
                   and str(entry.get('numero','')).split('-')[0].lstrip('0') == str(number)]
        source = sources[0] if len(sources) == 1 else {}
        date_source = source.get('fecha_documento','')
        provenance_fields = {
            'url_fuente_oficial':'url_fuente_oficial',
            'url_documento_oficial':'url_documento_consultoria_abrir',
            'url_pdf_original':'url_documento_consultoria_descargar',
            'institucion_fuente':'institucion_fuente',
            'gaceta_oficial':'gaceta_oficial',
            'fecha_consulta':'fecha_consulta',
        }
        provenance_matches = all(meta.get(key) == source.get(source_key)
                                 for key,source_key in provenance_fields.items())
        numbers = [int(n) for n in re.findall(r'(?m)^### Página (\d+) del PDF$', md)]
        discrepancy = date_source != source_date
        alert = any(date_source in note and source_date in note for note in meta.get('alertas_revision',[]))
        if (count != row['pdf_pages'] or numbers != list(range(1,count+1))
                or sha(pdf) != row['sha256_pdf_original'] or sha(pdf) != meta['sha256_pdf_original']
                or sha(md_file) != row['sha256_markdown_corregido']
                or meta['sha256_markdown'] != row['sha256_markdown_corregido']
                or meta['fecha'] != row['fecha_fuente'] or meta['fecha'] != date_source
                or meta.get('fecha_metadata_fuente',meta['fecha']) != date_source
                or meta.get('fecha_texto_pdf_detectada') != source_date
                or row['fecha_pdf_detectada'] != source_date
                or row.get('estado_fecha_pdf') != 'detectada'
                or meta.get('estado_fecha_texto_pdf') != 'detectada'
                or (discrepancy and not (alert and date_source in md and source_date in md))
                or meta['estado_revision'] != 'pendiente_revision'
                or meta.get('tipo_documento') != 'ley'
                or int(meta.get('numero','-1')) != number or int(meta.get('anio','-1')) != year
                or not provenance_matches
                or 'PROMULGO' not in md.upper() or not re.search(r'\bDAD[AO]\b',md.upper())):
            failures.append(stem)
    if failures:
        raise ValueError(f'Auditoría de correcciones fallida: {failures}')
    return {'documentos':len(rows),'errores':failures}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    parser.add_argument('--reporte', type=Path, default=Path('fuentes/auditoria_recortes_leyes_2016_2026.json'))
    parser.add_argument('--aplicar', action='store_true', help='Escribe los Markdown/JSON derivados tras validar todos los candidatos')
    args = parser.parse_args(argv)
    report = args.reporte if args.reporte.is_absolute() else args.repo/args.reporte
    result = apply(args.repo,report) if args.aplicar else audit(args.repo,report)
    print(json.dumps({'documentos':result.get('documentos_corregidos',result.get('documentos')),
                      'errores':result.get('errores',[])},ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
