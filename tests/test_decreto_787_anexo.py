"""Regresión documental: la paginación del 787 y su anexo son verificables."""
import json
import re
import unittest
from pathlib import Path

import pymupdf

from scripts.auditar_decretos_consultoria import _check_physical_page_mapping

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "archivos/decretos/2026/decreto-787-2026.pdf"
MD = ROOT / "docs/decretos/2026/decreto-787-2026.md"
META = ROOT / "datos/decretos/2026/decreto-787-2026.json"


class Anexo787Tests(unittest.TestCase):
    def test_pdf_con_anexo_escaneado_y_cierre_en_pagina_62(self):
        with pymupdf.open(PDF) as document:
            self.assertEqual(len(document), 62)
            self.assertTrue(all(len(document[i].get_image_info()) > 0 for i in range(13, 61)))
            self.assertTrue(all(len(document[i].get_text("text")) < 100 for i in range(13, 61)))
            self.assertIn("ARTÍCULO 15", document[61].get_text("text"))
            self.assertIn("NÚMERO: 788-26", document[61].get_text("text"))

    def test_markdown_y_metadata_confiesan_omision_y_pagina_real(self):
        content = MD.read_text(encoding="utf-8")
        metadata = json.loads(META.read_text(encoding="utf-8"))
        markers = [int(n) for n in re.findall(r"(?m)^### Página (\d+) del PDF[ \t]*$", content)]
        self.assertEqual(markers, list(range(1, 14)) + [62])
        self.assertEqual(metadata["paginas_pdf_transcritas"], markers)
        self.assertEqual(metadata["paginas_anexo_pdf_sin_texto"], {"desde": 14, "hasta": 61})
        self.assertLess(content.index('warning "Anexo sin transcripción"'), content.index("## Texto"))
        self.assertIn("Consultoría", content[content.index('warning "Anexo sin transcripción"'):content.index("## Texto")])
        self.assertIn("48 páginas", content)
        self.assertEqual(_check_physical_page_mapping(PDF, content, metadata), [])

    def test_auditor_detecta_numero_de_pagina_falseado(self):
        content = MD.read_text(encoding="utf-8")
        metadata = json.loads(META.read_text(encoding="utf-8"))
        altered = content.replace("### Página 62 del PDF", "### Página 14 del PDF", 1)
        self.assertTrue(_check_physical_page_mapping(PDF, altered, metadata))
        metadata["paginas_pdf_transcritas"] = list(range(1, 15))
        self.assertTrue(_check_physical_page_mapping(PDF, altered, metadata))


if __name__ == "__main__":
    unittest.main()
