import unittest
from scripts.conciliar_cobertura_2026 import proyectar

def dato(id_, numero, tipo=3):
    return {"DocId": id_, "Numero": numero, "FechaPromulgacion": "2026-12-08",
            "Gaceta": "11272", "TipoDocumento": tipo, "Nombre": "No copiar",
            "Cedula": "No copiar", "Titulo": "No copiar"}

class CoberturaTest(unittest.TestCase):
    def test_dos_registros_no_se_funden(self):
        r, _ = proyectar([dato(11, "866-26"), dato(12, "866-26")], {}, "decreto", 3)
        self.assertEqual([x["id_fuente"] for x in r], ["11", "12"])
        self.assertTrue(all("repite" in x["requiere_conciliacion"] for x in r))
        self.assertNotIn("No copiar", str(r))

    def test_reedicion_no_es_ley_nueva_del_anio(self):
        [r], _ = proyectar([dato(11, "74-25", 1)], {}, "ley", 1)
        self.assertIn("reedición", r["requiere_conciliacion"])

    def test_no_reescribe_el_inventario_previo(self):
        filas, [cambio] = proyectar([dato(11, "866-26")], {"11": "868-26"}, "decreto", 3)
        self.assertEqual(filas, [])
        self.assertEqual(cambio["numero_anterior"], "868-26")
        self.assertEqual(cambio["numero_actual"], "866-26")
        with self.assertRaisesRegex(ValueError, "Faltan registros"):
            proyectar([], {"11": "868-26"}, "decreto", 3)
