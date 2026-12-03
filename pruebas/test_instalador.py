# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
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
import decision
import presentacion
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


class RespuestaPlaca(unittest.TestCase):
    def test_orden_sin_salida_como_en_la_pico_w(self):
        # Medido en una Pico W, MicroPython 1.29.0, raw REPL.
        bruto = b"OK\x04\x04>"
        self.assertTrue(copiar.respuesta_completa(bruto))
        salida, error = copiar.interpretar_respuesta_raw(bruto)
        self.assertEqual(salida, b"")
        self.assertEqual(error, b"")
        self.assertEqual(copiar.texto_de_respuesta(bruto), "")
        # El fallo era leer el trozo de después del primer 0x04: ahí está el error, vacío.
        self.assertEqual(bruto.split(b"\x04")[1], b"")

    def test_version_y_tamano_van_pegados_a_ok(self):
        sonda = (
            b"OKMP|1.29.0\r\n"
            b"MAQUINA|Raspberry Pi Pico W with RP2040\r\n"
            b"RELEASE|1.29.0\r\n"
            b"\x04\x04>"
        )
        salida, error = copiar.interpretar_respuesta_raw(sonda)
        self.assertIn(b"MP|1.29.0", salida)
        self.assertIn(b"Pico W", salida)
        self.assertEqual(error, b"")
        tam = b"OKTAM|6033\r\n\x04\x04>"
        self.assertIn(b"TAM|6033", copiar.interpretar_respuesta_raw(tam)[0])
        self.assertFalse(copiar.respuesta_completa(b"OK\x04\x04"))
        self.assertFalse(copiar.respuesta_completa(b"OKTAM|6033\r\n\x04"))

    def test_el_error_va_entre_los_dos_cortes(self):
        bruto = b"OK\x04Traceback (most recent call last):\r\nNameError: x\r\n\x04>"
        salida, error = copiar.interpretar_respuesta_raw(bruto)
        self.assertEqual(salida, b"")
        self.assertIn(b"Traceback", error)
        with self.assertRaises(RuntimeError):
            copiar.texto_de_respuesta(bruto)

    def test_la_pagina_web_lee_igual(self):
        js = open(os.path.join(soporte.RAIZ, "docs", "actualizar.js"), encoding="utf-8").read()
        inicio = js.index("function textoDe")
        fin = js.index("function ordenTrozo")
        programa = js[inicio:fin] + r"""
const casos = [
  ["OK\x04\x04>", "", ""],
  ["OKTAM|6033\r\n\x04\x04>", "TAM|6033\r\n", ""],
  ["OK\x04Traceback (most recent call last):\r\n\x04>", "", "Traceback (most recent call last):\r\n"],
];
for (const [bruto, salida, error] of casos) {
  const bytes = new TextEncoder().encode(bruto);
  if (!respuestaCompleta(bytes)) throw new Error("incompleta " + bruto);
  const leido = interpretarRaw(bytes);
  if (leido.salida !== salida || leido.error !== error) {
    throw new Error(JSON.stringify(leido) + " != " + salida + " / " + error);
  }
}
if (respuestaCompleta(new TextEncoder().encode("OK\x04\x04"))) {
  throw new Error("falta el aviso final");
}
"""
        hecho = subprocess.run(
            ["node", "--input-type=module", "-e", programa],
            capture_output=True,
            text=True,
        )
        self.assertEqual(hecho.returncode, 0, hecho.stderr or hecho.stdout)


class Decision(unittest.TestCase):
    def test_se_salta_el_sistema_si_ya_esta_al_dia(self):
        texto = (
            "MP|1.29.0\n"
            "MAQUINA|Raspberry Pi Pico W with RP2040\n"
            "RELEASE|1.29.0\n"
            "FW|1.0.0\n"
        )
        self.assertEqual(decision.decidir(False, texto, (1, 29, 0)), "copiar")
        self.assertEqual(
            decision.mensaje_ya_instalado("1.29.0"),
            "MicroPython 1.29.0 ya instalado, me salto ese paso",
        )
        self.assertTrue(decision.micropython_sirve("MP|1.30.0\n", (1, 29, 0)))

    def test_pide_el_boton_si_falta_o_es_viejo(self):
        self.assertEqual(decision.decidir(False, "", (1, 29, 0)), "uf2")
        self.assertEqual(decision.decidir(False, "MP|1.26.0\n", (1, 29, 0)), "uf2")
        self.assertEqual(
            decision.decidir(True, "MP|1.29.0\n", (1, 29, 0)),
            "uf2",
        )

    def test_internet_opcional(self):
        self.assertEqual(
            decision.version_de_publicacion('{"tag_name": "v1.2.0"}'),
            "1.2.0",
        )
        self.assertIsNone(decision.version_de_publicacion("no es json"))
        self.assertIsNone(decision.consultar_publicacion(lambda url: (_ for _ in ()).throw(OSError("sin red"))))
        aviso = decision.aviso_publicacion("1.2.0", "1.0.0")
        self.assertIn("1.2.0", aviso)
        self.assertIn("1.0.0", aviso)
        self.assertIsNone(decision.aviso_publicacion(None, "1.0.0"))

    def test_el_instalador_ya_no_pide_la_tecla_c(self):
        texto = open(os.path.join(INSTALADOR, "instalar.py"), encoding="utf-8").read()
        frases = open(os.path.join(INSTALADOR, "decision.py"), encoding="utf-8").read()
        self.assertNotIn("Pulsa C", texto)
        self.assertIn("mensaje_ya_instalado", texto)
        self.assertIn("ya instalado, me salto ese paso", frases)
        self.assertIn("Programa actualizado a la versión", frases)
        self.assertIn("DISPARATIMER_SOLO_COPIAR", texto)
        readme = open(os.path.join(soporte.RAIZ, "README.md"), encoding="utf-8").read()
        pruebas = open(os.path.join(soporte.RAIZ, "docs", "PRUEBAS.md"), encoding="utf-8").read()
        self.assertNotIn("pulsar C", readme)
        self.assertIn("se salta ese paso", readme)
        self.assertIn("me salto ese paso", pruebas)
        self.assertIn("presentacion", texto)
        self.assertIn("mostrar_barra", texto)
        comando = open(
            os.path.join(INSTALADOR, "Instalar DisparaTimer.command"), encoding="utf-8"
        ).read()
        self.assertIn("python3", comando)
        self.assertIn("Actualización de software · DisparaTimer", comando)


class Presentacion(unittest.TestCase):
    def test_cabecera_y_barra(self):
        caja = presentacion.cabecera("1.0.0")
        self.assertIn("Actualización de software · DisparaTimer", caja)
        self.assertIn("Versión a instalar: 1.0.0", caja)
        self.assertIn("1. Compruebo si la placa ya tiene el sistema.", caja)
        self.assertIn("2. Instalo MicroPython solo si hace falta.", caja)
        self.assertEqual(
            presentacion.barra(1, 2, "dt_pagina.py", ancho=8),
            "[████░░░░] 50 % · dt_pagina.py",
        )
        self.assertEqual(
            presentacion.barra(2, 2, "main.py", ancho=8),
            "[████████] 100 % · main.py",
        )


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
            with zipfile.ZipFile(os.path.join(carpeta, "Instalar-DisparaTimer-mac.zip")) as paquete:
                info = paquete.getinfo("instalador/Instalar DisparaTimer.command")
                modo = (info.external_attr >> 16) & 0o777
                self.assertEqual(info.create_system, 3)
                self.assertEqual(modo, 0o755)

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
        self.assertIn("© 2026 Disparafilm", pagina)
        self.assertIn("github.com/visogonzalez/DisparaTimer", pagina)
        self.assertIn("id6744536272", pagina)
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
