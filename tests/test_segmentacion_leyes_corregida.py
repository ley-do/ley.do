"""Regresiones de segmentación de leyes en recortes oficiales de Gaceta."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pymupdf

from scripts.normalizar_leyes_consultoria import extract


class SegmentacionLey(unittest.TestCase):
    @staticmethod
    def pdf(*pages: str):
        directory = tempfile.TemporaryDirectory()
        path = Path(directory.name) / "ley.pdf"
        with pymupdf.open() as doc:
            for text in pages:
                doc.new_page().insert_text((40, 50), text)
            doc.save(path)
        return directory, path

    def test_cita_a_otra_ley_no_trunca(self):
        directory, path = self.pdf(
            "Ley núm. 86-26\nEL CONGRESO NACIONAL\nConsiderando primero.",
            "Artículo 2.- Se cita el texto siguiente para referencia.\nLey núm. 72-02, citada dentro del articulado.\nArtículo 3.- Texto posterior.",
            "PROMULGO la presente Ley.\nDADA en Santo Domingo.\nRAQUEL PEÑA",
        )
        with directory:
            pages, state, trimmed = extract(path, 86, "26")
            self.assertEqual(len(pages), 3)
            self.assertEqual(trimmed, [])
            self.assertIn("Texto posterior", pages[1])

    def test_cita_en_misma_pagina_antes_de_promulgacion_no_trunca(self):
        directory, path = self.pdf(
            "Ley núm. 86-26\nArtículo 1. Remite a otra ley.\n"
            "Ley núm. 72-02, citada como referencia.\n"
            "Artículo 2. El texto continúa aquí.\n"
            "PROMULGO la presente ley.\nDADA en Santo Domingo.\nFirma"
        )
        with directory:
            pages, _, trimmed = extract(path, 86, "26")
            self.assertEqual(trimmed, [])
            self.assertEqual(len(pages), 1)
            self.assertIn("El texto continúa aquí", pages[0])
            self.assertIn("DADA en Santo Domingo", pages[0])

    def test_ley_vecina_despues_del_cierre_se_excluye(self):
        directory, path = self.pdf(
            "Ley núm. 36-26\nArticulado de 36.\nPROMULGO.\nDADA en Santo Domingo.\nLey núm. 37-26\nTexto ajeno."
        )
        with directory:
            pages, _, trimmed = extract(path, 36, "26")
            self.assertEqual(trimmed, [37])
            self.assertNotIn("Texto ajeno", " ".join(pages))

    def test_decreto_vecino_despues_del_cierre_se_excluye(self):
        directory, path = self.pdf(
            "Ley núm. 13-26\nSe cita el Dec. núm. 1-26.\nPROMULGO.\nDADA en Santo Domingo.\nDec. núm. 197-26\nTexto ajeno."
        )
        with directory:
            pages, _, trimmed = extract(path, 13, "26")
            self.assertEqual(trimmed, [197])
            self.assertIn("Dec. núm. 1-26", pages[0])
            self.assertNotIn("Texto ajeno", pages[0])
    def test_cierre_de_documento_anterior_no_trunca_el_actual(self):
        directory, path = self.pdf(
            "Ley núm. 99-17\nPROMULGO.\nDADA en Santo Domingo.\nLey núm. 61-18\nConsiderando primero.",
            "Artículo primero.\nLey núm. 41-18, citada como referencia.\nArtículo siguiente.",
            "PROMULGO la presente ley.\nDADA en Santo Domingo.\nFirma",
        )
        with directory:
            pages, _, trimmed = extract(path, 61, "18")
            self.assertEqual(len(pages), 3)
            self.assertEqual(trimmed, [])
            self.assertIn("Artículo siguiente", pages[1])


if __name__ == "__main__":
    unittest.main()
