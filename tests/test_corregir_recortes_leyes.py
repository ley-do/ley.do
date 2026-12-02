"""Auditoría negativa y cobertura del lote correctivo de leyes."""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import corregir_recortes_leyes as correction

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'fuentes/auditoria_recortes_leyes_2016_2026.json'


class CorreccionRecortesTests(unittest.TestCase):
    def test_73_paquetes_corregidos_y_ningun_candidato_pendiente(self):
        result = correction.audit(ROOT, REPORT)
        self.assertEqual(result, {'documentos': 73, 'errores': []})
        self.assertEqual(correction.plan(ROOT), [])
        content = json.loads(REPORT.read_text(encoding='utf-8'))
        self.assertEqual(len({(x['year'],x['number']) for x in content['documentos']}), 73)
        self.assertTrue(all(x['sha256_markdown_anterior'] != x['sha256_markdown_corregido'] for x in content['documentos']))

    def test_modificar_un_markdown_bloquea_la_auditoria(self):
        original_sha = correction.sha
        with patch.object(correction, 'sha', side_effect=lambda path: '0'*64 if path.name == 'ley-013-2026.md' else original_sha(path)):
            with self.assertRaisesRegex(ValueError,'ley-013-2026'):
                correction.audit(ROOT, REPORT)

    def test_fecha_del_pdf_alterada_en_metadata_se_rechaza(self):
        original_loads = json.loads
        target = (2025, 47)
        def tampered(text, *args, **kwargs):
            value = original_loads(text, *args, **kwargs)
            if isinstance(value, dict) and value.get('tipo_auditoria') == 'correccion_recortes_leyes_2016_2026':
                value['documentos'] = [row for row in value['documentos']
                                       if (row['year'],row['number']) == target]
                value['documentos_corregidos'] = 1
            elif isinstance(value, dict) and value.get('document_id_consultoria') == '3403699':
                value['fecha_texto_pdf_detectada'] = '01/01/2025'
            return value
        with patch.object(correction, 'changed_identities', return_value={target}):
            with patch.object(correction.json,'loads', side_effect=tampered):
                with self.assertRaisesRegex(ValueError,'ley-047-2025'):
                    correction.audit(ROOT, REPORT)

    def test_procedencia_falsificada_se_rechaza(self):
        original_loads = json.loads
        target = (2025, 47)
        for field, forged in (
            ('url_documento_oficial','https://evil.invalid/forged'),
            ('url_fuente_oficial','https://evil.invalid/fuente'),
            ('institucion_fuente','Institución inventada'),
            ('gaceta_oficial','00000'),
            ('fecha_consulta','2001-01-01'),
        ):
            with self.subTest(field=field):
                def tampered(text, *args, **kwargs):
                    value = original_loads(text, *args, **kwargs)
                    if isinstance(value,dict) and value.get('tipo_auditoria') == 'correccion_recortes_leyes_2016_2026':
                        value['documentos'] = [row for row in value['documentos']
                                               if (row['year'],row['number']) == target]
                        value['documentos_corregidos'] = 1
                    elif isinstance(value,dict) and value.get('document_id_consultoria') == '3403699':
                        value[field] = forged
                    return value
                with patch.object(correction,'changed_identities',return_value={target}):
                    with patch.object(correction.json,'loads',side_effect=tampered):
                        with self.assertRaisesRegex(ValueError,'ley-047-2025'):
                            correction.audit(ROOT,REPORT)

    def test_reporte_incompleto_se_rechaza_aunque_ajuste_conteo(self):
        original_loads = json.loads
        def incomplete(text, *args, **kwargs):
            value = original_loads(text, *args, **kwargs)
            if isinstance(value, dict) and value.get('tipo_auditoria') == 'correccion_recortes_leyes_2016_2026':
                value['documentos'].pop()
                value['documentos_corregidos'] = len(value['documentos'])
            return value
        with patch.object(correction.json,'loads',side_effect=incomplete):
            with self.assertRaisesRegex(ValueError,'Cobertura'):
                correction.audit(ROOT,REPORT)

    def test_rutas_ajenas_y_traversal_se_rechazan(self):
        for relative in ('../../secreto.pdf','C:/secreto.pdf',
                         'archivos/leyes/2025/../ley-047-2025.pdf'):
            with self.subTest(relative=relative):
                with self.assertRaisesRegex(ValueError,'Ruta'):
                    correction.safe_artifact(ROOT,relative,'archivos',2025,'ley-047-2025','pdf')


if __name__ == '__main__':
    unittest.main()
