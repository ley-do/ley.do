#!/usr/bin/env python3
"""Genera una cola de contraste local; no publica ni transcribe normas.

Entradas: las respuestas de la consulta oficial de leyes y decretos de 2026.
Las fechas del portal se conservan como tales. No se copian títulos, nombres,
cédulas u otros datos de las fichas. Las filas se identifican por DocId.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re

FUENTE = "https://www.consultoria.gov.do/consultas?tab=legislacion"
NUMERO = re.compile(r"[1-9][0-9]{0,3}-[0-9]{2}")
ID = re.compile(r"[1-9][0-9]{0,12}")


def proyectar(registros, anteriores, tipo, codigo):
    """No mezcla original, reedición ni coincidencias solo por número."""
    por_numero = Counter(r.get("Numero") for r in registros)
    ids = set()
    nuevos = []
    cambios = []
    for r in registros:
        id_ = str(r.get("DocId", ""))
        if not ID.fullmatch(id_) or id_ in ids:
            raise ValueError(f"ID fuente faltante o repetido ({tipo}): {id_}")
        ids.add(id_)
        if str(r.get("TipoDocumento")) != str(codigo):
            raise ValueError(f"Tipo fuente inesperado: {id_}")
        if id_ in anteriores:
            if r.get("Numero") != anteriores[id_]:
                cambios.append({"tipo": tipo, "id_fuente": id_, "numero_anterior": anteriores[id_],
                                "numero_actual": r.get("Numero"),
                                "estado": "no modificar el archivo sin cotejo"})
            continue
        numero = str(r.get("Numero", ""))
        fecha = date.fromisoformat(r["FechaPromulgacion"])
        if fecha.year != 2026 or not NUMERO.fullmatch(numero):
            raise ValueError(f"Número o fecha no utilizable: {id_}")
        aviso = (
            "Año del número distinto a la fecha del registro; cotejar si es una reedición."
            if not numero.endswith("-26") else
            "El portal repite este número. Cotejar originales; no renumerar."
            if por_numero[numero] > 1 else
            ""
        )
        gaceta = str(r.get("Gaceta") or "")
        nuevos.append({
            "tipo": tipo, "id_fuente": id_, "numero_segun_portal": numero,
            "fecha_segun_portal": fecha.isoformat(),
            "gaceta_segun_portal": gaceta if gaceta.isdecimal() else None,
            "original_fuente": f"https://www.consultoria.gov.do/api/document/{id_}",
            "requiere_conciliacion": aviso or None,
            "estado": "pendiente_revision",
        })
    faltan = set(anteriores) - ids
    if faltan:
        raise ValueError(f"Faltan registros anteriores ({tipo}): {sorted(faltan)}")
    return sorted(nuevos, key=lambda i: (i["fecha_segun_portal"], int(i["numero_segun_portal"].split("-")[0]), i["id_fuente"])), cambios


def leer(path):
    return json.loads(path.read_text(encoding="utf-8"))


def generar(repo, leyes, decretos, consulta):
    date.fromisoformat(consulta)
    leyes_prev = leer(repo / "fuentes/consultoria_inventario_2026_leyes_decretos.json")["documentos"]["leyes"]
    decretos_prev = leer(repo / "fuentes/consultoria_decretos_2026_api_2026-12-01.json")["registros"]
    nuevas_leyes, cambios_leyes = proyectar(leyes, {str(x["document_id_consultoria"]): x["numero"] for x in leyes_prev}, "ley", 1)
    nuevos_decretos, cambios_decretos = proyectar(decretos, {str(x["DocId"]): x["Numero"] for x in decretos_prev}, "decreto", 3)
    return {
        "consulta": consulta, "fuente": FUENTE,
        "alcance": "Contraste de metadatos de la consulta oficial contra los inventarios anteriores. No es un catálogo legal, no certifica exhaustividad, vigencia, fechas o texto, y no reemplaza la aprobación humana.",
        "conteos": {
            "registros_leyes_fuente": len(leyes),
            "nuevas_leyes_numeradas_2026": sum(x["numero_segun_portal"].endswith("-26") for x in nuevas_leyes),
            "registros_leyes_otro_anio_por_conciliar": sum(not x["numero_segun_portal"].endswith("-26") for x in nuevas_leyes),
            "registros_decretos_fuente": len(decretos),
            "nuevos_registros_decretos": len(nuevos_decretos),
        },
        "cambios_detectados_en_registros_previos": cambios_leyes + cambios_decretos,
        "cola": nuevas_leyes + nuevos_decretos,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, default=Path("."))
    p.add_argument("--leyes", required=True, type=Path)
    p.add_argument("--decretos", required=True, type=Path)
    p.add_argument("--consulta", required=True)
    p.add_argument("--salida", required=True, type=Path)
    args = p.parse_args()
    salida = args.salida.resolve()
    publicado = (args.repo / "docs").resolve()
    if salida == publicado or publicado in salida.parents:
        p.error("La cola no se guarda bajo docs/: requiere revisión antes de publicación.")
    informe = generar(args.repo, leer(args.leyes), leer(args.decretos), args.consulta)
    with salida.open("x", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(informe["conteos"], ensure_ascii=False))


if __name__ == "__main__":
    main()
