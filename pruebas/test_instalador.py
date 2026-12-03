# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Copyright (C) 2026 Disparafilm
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE.

import base64
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

import soporte

INSTALADOR = os.path.join(soporte.RAIZ, "instalador")
if INSTALADOR not in sys.path:
    sys.path.insert(0, INSTALADOR)

import copiar
import placas


class Placas(unittest.TestCase):
    def test_no_confunde_el_chip(self):
        self.assertEqual(placas.clasificar("RPI-RP2", "Board-ID: RPI-RP2"), "picow")
        self.assertEqual(placas.clasificar("RP2350", "Model: Raspberry Pi RP2350"), "pico2w")
        self.assertEqual(placas.clasificar("RP2350", ""), "pico2w")
        self.assertIsNone(placas.clasificar("Macintosh HD", ""))

    def test_el_archivo_no_es_el_riscv(self):
        self.assertNotIn("RISCV", placas.PLACAS["pico2w"]["url"])
        self.assertIn("RPI_PICO_W-20260824-v1.29.0.uf2", placas.PLACAS["picow"]["url"])
        self.assertIn("RPI_PICO2_W-20260824-v1.29.0.uf2", placas.PLACAS["pico2w"]["url"])

    def test_version_minima(self):
        self.assertFalse(placas.version_suficiente("picow", (1, 22, 0)))
        self.assertTrue(placas.version_suficiente("picow", (1, 23, 0)))
        self.assertFalse(placas.version_suficiente("pico2w", (1, 23, 0)))
        self.assertTrue(placas.version_suficiente("pico2w", (1, 24, 0)))


class Copia(unittest.TestCase):
    def test_los_trozos_reconstruyen_el_archivo(self):
        contenido = os.urandom(500)
        unido = b""
        primero = True
        for orden in copiar.trozos("main.py.nuevo", contenido, 64):
            compile(orden, "<trozo>", "exec")
            codigo = re.search(r"a2b_base64\('([^']+)'\)", orden).group(1)
            modo = re.search(r"open\('main.py.nuevo','(wb|ab)'\)", orden).group(1)
            self.assertEqual(modo, "wb" if primero else "ab")
            primero = False
            unido += base64.b64decode(codigo)
        self.assertEqual(unido, contenido)

    def test_el_canje_es_python_y_deja_nota(self):
        codigo = copiar.orden_de_canje()
        compilable = codigo.replace("import machine\n", "").replace("machine.reset()\n", "pass\n")
        compile(compilable, "<canje>", "exec")
        self.assertIn("main.py.nuevo", codigo)
        self.assertIn("actualizacion.pendiente", codigo)
        self.assertIn("main.py\\n", codigo)
        con_modulos = copiar.orden_de_canje(["dt_version.py", "main.py"])
        compile(
            con_modulos.replace("import machine\n", "").replace("machine.reset()\n", "pass\n"),
            "<canje2>",
            "exec",
        )
        self.assertIn("dt_version.py", con_modulos)
        compile(copiar.orden_de_respaldo("dt_version.py"), "<respaldo>", "exec")

    def test_manifiesto_lleva_main(self):
        nombres = copiar.leer_manifiesto(os.path.join(soporte.FIRMWARE, "MANIFEST.txt"))
        directos, principal = copiar.orden_de_copia(nombres)
        self.assertEqual(principal, "main.py.nuevo")
        self.assertIn("boot.py", directos)
        self.assertNotIn("main.py", directos)


class Empaquetado(unittest.TestCase):
    def test_el_zip_trae_el_firmware_y_las_sumas(self):
        sys.path.insert(0, os.path.join(soporte.RAIZ, "herramientas"))
        import empaquetar

        with tempfile.TemporaryDirectory() as carpeta:
            nombres = empaquetar.empaquetar(carpeta)
            self.assertIn("main.py", nombres)
            self.assertIn("boot.py", nombres)
            with zipfile.ZipFile(os.path.join(carpeta, "firmware.zip")) as paquete:
                self.assertEqual(sorted(paquete.namelist()), sorted(nombres))
            texto = open(os.path.join(carpeta, "SHA256SUMS.txt"), encoding="utf-8").read()
            self.assertIn("main.py", texto)
            self.assertNotIn("config.json", texto)

    def test_el_numero_tiene_que_coincidir(self):
        orden = [sys.executable, os.path.join(soporte.RAIZ, "herramientas", "comprobar_version.py")]
        bueno = dict(os.environ, VERSION_PEDIDA="1.0.0")
        malo = dict(os.environ, VERSION_PEDIDA="9.9.9")
        self.assertEqual(subprocess.run(orden, env=bueno, cwd=soporte.RAIZ).returncode, 0)
        self.assertEqual(subprocess.run(orden, env=malo, cwd=soporte.RAIZ).returncode, 1)


class Paginas(unittest.TestCase):
    def test_la_pagina_usb_avisa_del_navegador(self):
        pagina = open(os.path.join(soporte.RAIZ, "docs", "index.html"), encoding="utf-8").read()
        for frase in ("Chrome", "Edge", "Safari", "BOOTSEL", "MicroPython", "main.py"):
            self.assertIn(frase, pagina)
        estilo = open(os.path.join(soporte.RAIZ, "docs", "estilo.css"), encoding="utf-8").read()
        self.assertIn("--color-fondo", estilo)
        self.assertIn("--color-acento", estilo)

    def test_el_protocolo_explica_el_modo_clasico(self):
        texto = open(os.path.join(soporte.RAIZ, "docs", "PROTOCOLO.md"), encoding="utf-8").read()
        self.assertIn("VERSION", texto)
        self.assertIn("EXPONER", texto)
        self.assertIn("boot.py", texto)
        self.assertIn("visogonzalez", texto)


if __name__ == "__main__":
    unittest.main()
