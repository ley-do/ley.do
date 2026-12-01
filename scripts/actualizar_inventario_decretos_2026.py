#!/usr/bin/env python3
"""Incorpora registros nuevos de la consulta oficial sin reescribir los anteriores."""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import tempfile
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

BASE = "https://www.consultoria.gov.do"
SEARCH_URL = BASE + "/api/consultas/search"
PAGE_URL = BASE + "/consultas?tab=legislacion"
PAYLOAD = {
    "DocumentTypeCode": 3, "DocumentNumber": "", "GacetaOficial": "",
    "FullText": "", "Name": "", "LastName": "", "Identification": "",
    "Charge": "", "Institution": 0, "President": 0, "Consultor": 0,
    "Career": 0, "Guild": 0, "PensionType": 0,
    "PublicationYear": "2026", "sessionId": "anonymous",
}


def fetch_rows(opener=urllib.request.urlopen):
    request = urllib.request.Request(
        SEARCH_URL, data=json.dumps(PAYLOAD).encode("utf-8"), method="POST",
        headers={"User-Agent": "LEY.DO-inventario/1.0", "Referer": PAGE_URL,
                 "Content-Type": "application/json"},
    )
    with opener(request, timeout=90) as response:
        if response.url != SEARCH_URL or response.status not in (200, 201):
            raise ValueError("Respuesta inesperada de la consulta oficial")
        data = response.read(10_000_001)
        if len(data) > 10_000_000:
            raise ValueError("Respuesta oficial demasiado grande")
    rows = json.loads(data)
    if not isinstance(rows, list):
        raise ValueError("La consulta oficial no devolvió una lista")
    return rows


def update_inventory(existing, fresh, consulted):
    date.fromisoformat(consulted)
    if existing.get("anio") != "2026" or not isinstance(existing.get("documentos", {}).get("decretos"), list):
        raise ValueError("Inventario anterior incompatible")
    previous = existing["documentos"]["decretos"]
    old_ids = [str(row.get("document_id_consultoria") or "") for row in previous]
    new_ids = [str(row.get("DocId") or "") for row in fresh]
    if not old_ids or not new_ids or "" in old_ids + new_ids:
        raise ValueError("ID de documento vacío")
    if len(set(old_ids)) != len(old_ids) or len(set(new_ids)) != len(new_ids):
        raise ValueError("ID de documento duplicado")
    by_id = {str(row["DocId"]): row for row in fresh}
    old_by_id = dict(zip(old_ids, previous))
    missing = set(old_ids) - set(new_ids)
    if missing:
        raise ValueError(f"La fuente ya no contiene IDs anteriores: {sorted(missing)}")
    changed = [id_ for id_ in old_ids if old_by_id[id_]["numero"] != by_id[id_].get("Numero")]
    if changed:
        raise ValueError(f"Números fuente anteriores cambiaron: {changed}")
    old_numbers = {row["numero"] for row in previous}
    additions = []
    for row in fresh:
        id_ = str(row["DocId"])
        if id_ in old_by_id:
            continue
        number = str(row.get("Numero") or "")
        if not re.fullmatch(r"[1-9]\d*-26", number) or number in old_numbers:
            raise ValueError(f"Identidad nueva ambigua; requiere decisión: ID {id_}, {number}")
        issued = date.fromisoformat(str(row.get("FechaPromulgacion") or ""))
        if issued.year != 2026 or not str(row.get("Titulo") or "").strip():
            raise ValueError(f"Fecha o título incompatible: ID {id_}")
        if not str(row.get("TipoDocumento")) == "3":
            raise ValueError(f"Tipo de documento incompatible: ID {id_}")
        pdf_url = f"{BASE}/api/document/{id_}"
        additions.append({
            "tipo_documento": "decreto", "numero": number, "anio": "2026",
            "titulo": row["Titulo"], "gaceta_oficial": str(row.get("Gaceta") or ""),
            "fecha_documento": issued.strftime("%d/%m/%Y"),
            "fecha_documento_iso": issued.isoformat(),
            "institucion_fuente": "Consultoría Jurídica del Poder Ejecutivo",
            "url_fuente_oficial": PAGE_URL,
            "url_documento_consultoria_abrir": pdf_url,
            "url_documento_consultoria_descargar": pdf_url,
            "document_id_consultoria": id_, "url_pdf_original": "",
            "fecha_consulta": consulted,
            "estado_inventario": "detectado_en_consulta_oficial_pendiente_verificacion_pdf",
            "observaciones": "Registro del portal oficial nuevo. PDF pendiente de validación individual antes de normalización.",
        })
        old_numbers.add(number)
    additions.sort(key=lambda row: int(row["numero"].split("-")[0]))
    result = copy.deepcopy(existing)
    result["documentos"]["decretos"].extend(additions)
    sources = result.setdefault("fuentes_oficiales_consultadas", [])
    for url in (PAGE_URL, SEARCH_URL):
        if url not in sources:
            sources.append(url)
    summary = result["resumen"]
    summary["total_registros_decretos_detectados"] = len(previous) + len(additions)
    summary["total_identidades_numericas_detectadas"] += len(additions)
    summary["actualizacion_fuente"] = (
        f"Consulta oficial {consulted}: {len(additions)} registros nuevos; "
        "los documentos anteriores conservan sus URLs y fechas de consulta originales."
    )
    result["fecha_consulta"] = consulted
    return result, additions


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", delete=False,
                                         dir=path.parent, prefix=path.name + ".", suffix=".tmp") as handle:
            temporary = Path(handle.name)
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--fecha-consulta", required=True)
    args = parser.parse_args()
    inventory_path = args.repo / "fuentes/consultoria_decretos_2026_inventario.json"
    snapshot_path = args.repo / f"fuentes/consultoria_decretos_2026_api_{args.fecha_consulta}.json"
    if snapshot_path.exists():
        raise SystemExit(f"No se sobrescribe un snapshot existente: {snapshot_path}")
    old = json.loads(inventory_path.read_text(encoding="utf-8"))
    fresh = fetch_rows()
    updated, additions = update_inventory(old, fresh, args.fecha_consulta)
    if not additions:
        print("No se detectaron registros nuevos; inventario intacto")
        return
    atomic_json(snapshot_path, {
        "fecha_consulta": args.fecha_consulta, "url_fuente_oficial": SEARCH_URL,
        "pagina_consulta": PAGE_URL, "parametros": PAYLOAD, "registros": fresh,
        "advertencia": "Snapshot de registros, no certifica PDFs ni exhaustividad.",
    })
    atomic_json(inventory_path, updated)
    print(json.dumps({"registros_fuente": len(fresh), "nuevos": len(additions),
                      "numeros_nuevos": [x["numero"] for x in additions]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
