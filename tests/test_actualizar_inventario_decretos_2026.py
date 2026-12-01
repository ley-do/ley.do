"""Controles de la transición al API oficial de consultas 2026."""
import copy
import unittest

from scripts.actualizar_inventario_decretos_2026 import PAGE_URL, update_inventory


class ActualizarInventarioTests(unittest.TestCase):
    def setUp(self):
        self.old = {
            "anio": "2026", "fecha_consulta": "2026-11-10",
            "documentos": {"decretos": [{"numero": "752-26", "document_id_consultoria": "antiguo",
                                        "url_documento_consultoria_descargar": "https://www.consultoria.gov.do/Consulta/Home/FileManagement?documentId=antiguo&managementType=2"}]},
            "resumen": {"total_registros_decretos_detectados": 1,
                        "total_identidades_numericas_detectadas": 1},
            "fuentes_oficiales_consultadas": ["https://www.consultoria.gov.do/consulta/"],
        }
        self.rows = [
            {"DocId": "antiguo", "Numero": "752-26"},
            {"DocId": 3406531, "Numero": "753-26", "TipoDocumento": 3,
             "Titulo": "Título oficial", "Gaceta": "11270", "FechaPromulgacion": "2026-10-26"},
        ]

    def test_agrega_solo_nuevo_y_preserva_trazabilidad_anterior(self):
        result, added = update_inventory(self.old, self.rows, "2026-12-01")
        self.assertEqual(self.old["fecha_consulta"], "2026-11-10")
        self.assertEqual(result["fecha_consulta"], "2026-12-01")
        self.assertEqual(result["documentos"]["decretos"][0], self.old["documentos"]["decretos"][0])
        self.assertEqual(result["resumen"]["total_registros_decretos_detectados"], 2)
        self.assertEqual(added[0]["numero"], "753-26")
        self.assertEqual(added[0]["url_fuente_oficial"], PAGE_URL)
        self.assertEqual(added[0]["url_documento_consultoria_descargar"],
                         "https://www.consultoria.gov.do/api/document/3406531")
        self.assertEqual(added[0]["fecha_documento"], "26/10/2026")

    def test_falla_si_fuente_omite_registro_previo(self):
        with self.assertRaisesRegex(ValueError, "ya no contiene IDs"):
            update_inventory(self.old, self.rows[1:], "2026-12-01")

    def test_falla_si_numero_anterior_cambia(self):
        rows = copy.deepcopy(self.rows)
        rows[0]["Numero"] = "752-29"
        with self.assertRaisesRegex(ValueError, "Números fuente anteriores cambiaron"):
            update_inventory(self.old, rows, "2026-12-01")

    def test_falla_si_documento_nuevo_duplicado_o_fuera_de_anio(self):
        for number in ("752-26", "753-29"):
            rows = copy.deepcopy(self.rows)
            rows[1]["Numero"] = number
            with self.subTest(number=number), self.assertRaisesRegex(ValueError, "ambigua"):
                update_inventory(self.old, rows, "2026-12-01")

    def test_falla_si_id_duplicado(self):
        with self.assertRaisesRegex(ValueError, "ID de documento duplicado"):
            update_inventory(self.old, self.rows + [self.rows[-1]], "2026-12-01")

    def test_falla_si_fecha_o_tipo_no_corresponde(self):
        for field, value in (("FechaPromulgacion", "2025-10-26"), ("TipoDocumento", 1)):
            rows = copy.deepcopy(self.rows)
            rows[1][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                update_inventory(self.old, rows, "2026-12-01")


if __name__ == "__main__":
    unittest.main()
