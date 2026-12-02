"""Reordenamiento exacto de portadas anuales sin alterar tarjetas."""
import unittest

from scripts.ordenar_portadas_decretos import reorder


class PortadasDecretosOrdenTests(unittest.TestCase):
    def setUp(self):
        self.cards = [f'<a class="leydo-doc" href="decreto-{n:03d}-2025/"><span>{n:03d} · fecha · título</span></a>' for n in (1,3,8)]
        self.prefix = '# Decretos 2025\n<div class="leydo-year-summary"><strong>3</strong> decretos</div>\n<div class="leydo-doclist">\n'
        self.suffix = '\n</div>\n## Notas editoriales\nSe conserva.\n'

    def test_invierte_solo_las_tarjetas(self):
        text=self.prefix+'\n'.join(self.cards)+self.suffix
        result,count=reorder(text,2025)
        self.assertEqual(count,3)
        self.assertTrue(result.startswith(self.prefix))
        self.assertTrue(result.endswith(self.suffix))
        self.assertLess(result.index('decreto-008-2025/'),result.index('decreto-001-2025/'))
        self.assertEqual(result.count('leydo-doc"'),3)
        self.assertEqual(reorder(result,2025),(result,3))

    def test_rechaza_conteo_incoherente(self):
        with self.assertRaisesRegex(ValueError,'conteo'):
            reorder(self.prefix.replace('<strong>3</strong>','<strong>4</strong>')+'\n'.join(self.cards)+self.suffix,2025)

    def test_rechaza_anio_ajeno(self):
        with self.assertRaisesRegex(ValueError,'año'):
            reorder(self.prefix+'\n'.join(self.cards).replace('decreto-003-2025/','decreto-003-2024/')+self.suffix,2025)


if __name__=='__main__':
    unittest.main()
