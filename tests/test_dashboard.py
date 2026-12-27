"""Pruebas del panel: las fuentes no se cuentan como fichas y la bitácora se descubre por fecha."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("leydo_hook", ROOT / "hooks" / "portada.py")
portada = importlib.util.module_from_spec(spec)
spec.loader.exec_module(portada)


def fila(slug, numero, fecha):
    return (f'<a class="leydo-doc" href="{slug}/">'
            f'<span class="leydo-doc-num">{numero}</span>'
            f'<span class="leydo-doc-date">{fecha}</span>'
            '<span class="leydo-doc-title">Documento</span></a>')


def archivo(ruta, contenido=""):
    return SimpleNamespace(src_uri=ruta, content_string=contenido)


class Files:
    def __init__(self, archivos):
        self.archivos = archivos

    def documentation_pages(self):
        return self.archivos


class DashboardTest(unittest.TestCase):
    def test_panel_no_duplica_ni_cuenta_fuentes(self):
        fuente = fila("ley-003-2026", "003-2026", "01/05/2026")
        ley = fila("ley-001-2026", "001-2026", "01/01/2026")
        decreto = fila("decreto-002-2026", "002-2026", "02/02/2026")
        sin_pagina = fila("decreto-003-2026", "003-2026", "03/03/2026")
        files = Files([
            archivo("leyes/2026/index.md", ley + ley),
            archivo("leyes/2026/ley-001-2026.md"),
            archivo("decretos/2026/index.md", decreto + sin_pagina),
            archivo("decretos/2026/decreto-002-2026.md"),
            archivo("fuentes/revision.md", fuente),
        ])
        filas, _, _ = portada.recolectar_catalogo(files)
        self.assertEqual(len(filas), 4)
        root = Path("/repo")
        def read_text(path, **kwargs):
            if path.name == "ley-001-2026.json":
                return json.dumps({"estado_revision": "pendiente_revision",
                                   "ruta_pdf_local": "archivos/leyes/2026/ley-001-2026.pdf"})
            if path.name == "decreto-002-2026.json":
                return json.dumps({"estado_revision": "aprobado", "ruta_pdf_local": ""})
            raise FileNotFoundError
        def is_file(path):
            return path.name == "ley-001-2026.pdf"
        with patch.object(Path, "read_text", read_text), patch.object(Path, "is_file", is_file):
            totales, anuales, calidad, ultimas = portada.estadisticas_panel(filas, files, root)
            salida = portada.render_panel("{{ panel_total }} {{ panel_leyes }} {{ panel_decretos }}", files,
                                           SimpleNamespace(docs_dir="/repo/docs"))
        self.assertEqual(salida, "2 1 1")
        self.assertEqual(sum(totales.values()), 2)
        self.assertEqual(anuales[("2026", "leyes")], 1)
        self.assertEqual(calidad["duplicados"], 1)
        self.assertEqual(calidad["sin_pagina"], 1)
        self.assertEqual(calidad["con_metadata"], 2)
        self.assertEqual(calidad["pdf_local"], 1)
        self.assertEqual(calidad["sin_pdf_local"], 1)
        self.assertEqual(calidad["aprobada"], 1)
        self.assertEqual(calidad["pendiente"], 1)
        self.assertEqual(str(ultimas["leyes"]), "2026-01-01")
        self.assertIsNone(portada.ruta_segura(root, "../fuera.pdf"))

    def test_logs_descubiertos_y_ordenados(self):
        files = Files([
            archivo("dashboard/logs/2026-12-01.md", "Resumen: Primera jornada"),
            archivo("dashboard/logs/index.md"),
            archivo("dashboard/logs/2026-12-27.md", "Resumen: Jornada reciente"),
            archivo("dashboard/logs/no-es-diario.md"),
        ])
        self.assertEqual(portada.fecha_log(files), ["2026-12-27", "2026-12-01"])
        self.assertEqual(portada.lista_logs(files, "logs/", 1), "- [2026-12-27](logs/2026-12-27.md)")
        self.assertIn("Jornada reciente", portada.resumen_ultimo_log(files))
        self.assertNotIn("Primera jornada", portada.resumen_ultimo_log(files))


if __name__ == "__main__":
    unittest.main()
