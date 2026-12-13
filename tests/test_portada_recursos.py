"""Pruebas de regresión para actualizaciones con recursos en caché."""
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from mkdocs.config import load_config
from mkdocs.structure.files import File, Files

from hooks.portada import on_files


class PortadaRecursosTest(unittest.TestCase):
    def test_versiones_independientes_en_compilaciones_consecutivas(self):
        with TemporaryDirectory() as carpeta:
            config = load_config(config_file="mkdocs.yml", site_dir=carpeta)
            config.plugins.on_config(config)
            css = "assets/stylesheets/leydo.css"
            js = "assets/javascripts/leydo.js"

            def compilar(estilo, script):
                archivos = Files([
                    File.generated(config, css, content=estilo),
                    File.generated(config, js, content=script),
                ])
                on_files(archivos, config=config)
                rutas = config.extra_css[0], config.extra_javascript[0]
                for nombre, esperado in zip((css, js, *rutas), (estilo, script) * 2):
                    self.assertEqual(archivos.get_file_from_path(nombre).content_bytes, esperado)
                return rutas

            primera = compilar(b"estilo", b"script")
            self.assertNotEqual(primera[0], css)
            self.assertNotEqual(primera[1], js)
            self.assertEqual(primera, compilar(b"estilo", b"script"))
            segunda = compilar(b"cambio", b"script")
            self.assertNotEqual(primera[0], segunda[0])
            self.assertEqual(primera[1], segunda[1])
            tercera = compilar(b"cambio", b"otro")
            self.assertEqual(segunda[0], tercera[0])
            self.assertNotEqual(segunda[1], tercera[1])

    def test_iconos_acotados_sin_css(self):
        portada = Path("docs/index.md").read_text(encoding="utf-8")
        iconos = re.findall(r"<svg\b[^>]*>", portada)
        self.assertGreaterEqual(len(iconos), 4)
        for svg in iconos:
            for dimension in ("width", "height"):
                self.assertRegex(svg, rf'\b{dimension}="(?:[1-9]|[1-3]\d|40)"')
            self.assertIn('fill="none"', svg)
