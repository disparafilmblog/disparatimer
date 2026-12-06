# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE.

import base64
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

import soporte

INSTALADOR = os.path.join(soporte.RAIZ, "instalador")
if INSTALADOR not in sys.path:
    sys.path.insert(0, INSTALADOR)

import conexion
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
        self.assertTrue(placas.ficha_respaldo("picow")["respaldo"])
        self.assertEqual(placas.ficha_respaldo("pico2w")["version"], (1, 29, 0))

    def test_version_minima(self):
        self.assertFalse(placas.version_suficiente("picow", (1, 22, 0)))
        self.assertTrue(placas.version_suficiente("picow", (1, 23, 0)))
        self.assertFalse(placas.version_suficiente("pico2w", (1, 23, 0)))
        self.assertTrue(placas.version_suficiente("pico2w", (1, 24, 0)))

    def test_elige_el_estable_mas_nuevo(self):
        html = """
        <h3>Releases</h3>
        <a href="/resources/firmware/RPI_PICO_W-20260406-v1.28.0.uf2">v1.28.0</a>
        <a href="/resources/firmware/RPI_PICO_W-20260824-v1.29.0.uf2">v1.29.0</a>
        <a href="/resources/firmware/RPI_PICO_W-20270101-v1.30.0.uf2">v1.30.0</a>
        <h3>Preview builds</h3>
        <a href="/resources/firmware/RPI_PICO_W-20271201-v1.31.0-preview.9.uf2">preview</a>
        """
        ficha = placas.interpretar_pagina(html, "picow")
        self.assertEqual(ficha["version"], (1, 30, 0))
        self.assertNotIn("preview", ficha["nombre"])
        self.assertTrue(ficha["url"].startswith("https://micropython.org/"))
        pico2 = """
        <a href="/resources/firmware/RPI_PICO2_W-RISCV-20260824-v1.29.0.uf2">riscv</a>
        <a href="/resources/firmware/RPI_PICO2_W-20260406-v1.28.0.uf2">viejo</a>
        <a href="/resources/firmware/RPI_PICO2_W-20260824-v1.29.0.uf2">estable</a>
        <h3>Preview builds</h3>
        <a href="/resources/firmware/RPI_PICO2_W-20261203-v1.30.0-preview.1.uf2">preview</a>
        """
        elegida = placas.interpretar_pagina(pico2, "pico2w")
        self.assertEqual(elegida["nombre"], "RPI_PICO2_W-20260824-v1.29.0.uf2")
        self.assertNotIn("RISCV", elegida["nombre"])

    def test_sin_internet_usa_el_respaldo(self):
        def leer(_url):
            raise OSError("sin red")

        ficha = placas.ficha_estable("picow", leer)
        self.assertTrue(ficha["respaldo"])
        self.assertEqual(ficha["version"], (1, 29, 0))
        self.assertIn("v1.29.0.uf2", ficha["url"])

    def test_el_uf2_tiene_que_ser_de_esa_placa(self):
        def archivo(*familias):
            trozos = [bloque_uf2(familia) for familia in familias]
            return b"".join(trozos)

        self.assertTrue(placas.uf2_valido(archivo(placas.FAMILIA_RP2040), "picow"))
        self.assertFalse(placas.uf2_valido(archivo(placas.FAMILIA_RP2350_ARM), "picow"))
        self.assertTrue(
            placas.uf2_valido(
                archivo(placas.FAMILIA_ABSOLUTA, placas.FAMILIA_RP2350_ARM),
                "pico2w",
            )
        )
        self.assertFalse(
            placas.uf2_valido(
                archivo(placas.FAMILIA_ABSOLUTA, placas.FAMILIA_RP2350_RISCV),
                "pico2w",
            )
        )
        respaldo = placas.ficha_respaldo("picow")
        self.assertFalse(placas.descarga_valida(b"no es uf2", respaldo))
        bueno = archivo(placas.FAMILIA_RP2040)
        en_linea = {
            "clave": "picow",
            "sha256": "",
            "tamano": 0,
        }
        self.assertTrue(placas.descarga_valida(bueno, en_linea))


def bloque_uf2(familia):
    datos = bytearray(512)
    struct.pack_into(
        "<IIIIIIII",
        datos,
        0,
        placas.MAGIA_UF2_0,
        placas.MAGIA_UF2_1,
        0x2000,
        0x10000000,
        256,
        0,
        1,
        familia,
    )
    struct.pack_into("<I", datos, 508, placas.MAGIA_UF2_FIN)
    return bytes(datos)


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
        self.assertEqual(decision.version_exigida(None), (1, 29, 0))
        self.assertEqual(decision.version_exigida("1.30.0"), (1, 30, 0))
        self.assertEqual(decision.version_exigida((1, 30, 0)), (1, 30, 0))
        self.assertFalse(decision.micropython_sirve("MP|1.29.0\n", (1, 30, 0)))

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
        self.assertNotIn("Hace falta 1.29.0", texto)
        self.assertIn("ficha_de", texto)
        self.assertIn("version_exigida", frases)
        readme = open(os.path.join(soporte.RAIZ, "README.md"), encoding="utf-8").read()
        pruebas = open(os.path.join(soporte.RAIZ, "docs", "PRUEBAS.md"), encoding="utf-8").read()
        self.assertNotIn("pulsar C", readme)
        self.assertIn("se salta ese paso", readme)
        self.assertIn("me salto ese paso", pruebas)
        self.assertIn("presentacion", texto)
        self.assertIn("mostrar_barra", texto)
        self.assertIn("conexion", texto)
        self.assertIn("abrir_en_bruto", texto)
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

    def test_un_archivo_cabe_en_pocos_trozos(self):
        firmware = os.path.join(soporte.RAIZ, "firmware")
        total = 0
        for nombre in copiar.leer_manifiesto(os.path.join(firmware, "MANIFEST.txt")):
            with open(os.path.join(firmware, nombre), "rb") as archivo:
                contenido = archivo.read()
            n = len(copiar.trozos(nombre + ".nuevo", contenido))
            self.assertLessEqual(n, 2, nombre)
            total += n
        # Antes, con trozos de 192 bytes, había casi 600 viajes.
        self.assertLessEqual(total, 24)

    def test_sha_y_respuesta(self):
        codigo = copiar.orden_sha("boot.py")
        compile(codigo, "<sha>", "exec")
        self.assertEqual(copiar.sha_de_respuesta("SHA|abc\n"), "abc")
        self.assertEqual(copiar.sha_de_respuesta("nada"), "")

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
            self.assertIn("dt_version.mpy", texto)
            self.assertIn("dt_version.py", texto)
            self.assertNotIn("config.json", texto)
            manifiesto = open(os.path.join(carpeta, "MANIFIESTO.txt"), encoding="utf-8").read().splitlines()
            self.assertEqual(manifiesto[0], "2.0.3-beta")
            self.assertEqual(manifiesto[1], "1")
            linea_main = [linea for linea in manifiesto if linea.startswith("main.py ")][0]
            partes = linea_main.split()
            self.assertEqual(int(partes[1]), os.path.getsize(os.path.join(carpeta, "main.py")))
            self.assertEqual(len(partes[2]), 64)
            self.assertNotIn("MANIFIESTO.txt", paquete.namelist())
            self.assertTrue(any(linea.startswith("dt_version.mpy ") for linea in manifiesto))
            self.assertFalse(any(linea.startswith("dt_version.py ") for linea in manifiesto))
            self.assertFalse(any(linea.startswith("firmware.zip ") for linea in manifiesto))
            with zipfile.ZipFile(os.path.join(carpeta, "Instalar-DisparaTimer-mac.zip")) as paquete:
                dentro = paquete.namelist()
                self.assertIn("firmware/dt_version.mpy", dentro)
                self.assertNotIn("firmware/dt_version.py", dentro)
            with zipfile.ZipFile(os.path.join(carpeta, "Instalar-DisparaTimer-mac.zip")) as paquete:
                info = paquete.getinfo("instalador/Instalar DisparaTimer.command")
                modo = (info.external_attr >> 16) & 0o777
                self.assertEqual(info.create_system, 3)
                self.assertEqual(modo, 0o755)

    def test_el_numero_tiene_que_coincidir(self):
        orden = [sys.executable, os.path.join(soporte.RAIZ, "herramientas", "comprobar_version.py")]
        bueno = dict(os.environ, VERSION_PEDIDA="2.0.3-beta")
        malo = dict(os.environ, VERSION_PEDIDA="9.9.9")
        self.assertEqual(subprocess.run(orden, env=bueno, cwd=soporte.RAIZ).returncode, 0)
        self.assertEqual(subprocess.run(orden, env=malo, cwd=soporte.RAIZ).returncode, 1)
        flujo = open(
            os.path.join(soporte.RAIZ, ".github", "workflows", "publicar.yml"),
            encoding="utf-8",
        ).read()
        self.assertIn("prerelease:", flujo)
        self.assertIn("--prerelease", flujo)
        self.assertIn("release create prueba", flujo)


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


class SerieFalsa(object):
    def __init__(self, plan):
        """plan: lista de lecturas que devuelve esperar(), en orden."""
        self.plan = list(plan)
        self.escritos = []
        self.buf = b""
        self.cerrado = False

    def escribir(self, datos):
        if isinstance(datos, str):
            datos = datos.encode("utf-8")
        self.escritos.append(datos)

    def esperar(self, marca, segundos):
        if self.plan:
            self.buf = self.plan.pop(0)
        return self.buf

    def tomar(self):
        datos = self.buf
        self.buf = b""
        return datos

    def cerrar(self):
        self.cerrado = True


class Conexion(unittest.TestCase):
    def test_espera_al_puerto(self):
        vistos = [[], [], ["/dev/cu.usbmodem1"]]
        def listar():
            return vistos.pop(0) if vistos else ["/dev/cu.usbmodem1"]
        pasos = []
        def dormir(_s):
            pasos.append(1)
        hallados = conexion.esperar_puertos(10, listar, dormir, reloj=lambda: 0 if len(pasos) < 5 else 20)
        # With reloj jumping to 20 after some sleeps, may get empty or the port
        # Use a reloj that stays inside the window until the port appears.
        vistos2 = [[], ["/dev/cu.usbmodem1"]]
        reloj = [0]
        def ahora():
            return reloj[0]
        def listar2():
            return vistos2.pop(0) if vistos2 else ["/dev/cu.usbmodem1"]
        def dormir2(s):
            reloj[0] += 0.4
        self.assertEqual(
            conexion.esperar_puertos(10, listar2, dormir2, reloj=ahora),
            ["/dev/cu.usbmodem1"],
        )

    def test_entra_a_la_segunda(self):
        serie = SerieFalsa([b"", b"raw REPL; CTRL-B to exit\r\n>"])
        dormidos = []
        self.assertTrue(conexion.entrar_en_bruto(serie, lambda s: dormidos.append(s), intentos=5, espera_s=0.01))
        self.assertGreaterEqual(serie.escritos.count(conexion.CTRL_A), 2)
        self.assertGreaterEqual(serie.escritos.count(conexion.CTRL_C), 8)
        self.assertTrue(any(d > 0 for d in dormidos))

    def test_agota_los_intentos_antes_de_pedir_desenchufar(self):
        serie = SerieFalsa([b""] * 10)
        with self.assertRaises(RuntimeError) as error:
            conexion.entrar_en_bruto(serie, lambda s: None, intentos=5, espera_s=0.01)
        self.assertIn("varios intentos", str(error.exception))
        self.assertEqual(serie.escritos.count(conexion.CTRL_A), 5)

    def test_abrir_reintenta_y_hace_reinicio_suave(self):
        planes = [
            SerieFalsa([b"raw REPL>"]),  # primer intento ok, luego soft reset
            SerieFalsa([b"raw REPL>"]),  # reentrada
        ]
        creadas = []
        def fabrica(_ruta):
            serie = planes.pop(0)
            creadas.append(serie)
            return serie
        serie, ruta = conexion.abrir_en_bruto(
            "/dev/cu.usbmodem1",
            fabrica,
            lambda s: None,
            intentos=3,
            espera_s=0.01,
            espera_tras_reinicio=0,
        )
        self.assertEqual(ruta, "/dev/cu.usbmodem1")
        self.assertEqual(len(creadas), 2)
        self.assertIn(conexion.CTRL_B, creadas[0].escritos)
        self.assertIn(conexion.CTRL_D, creadas[0].escritos)
        self.assertTrue(creadas[0].cerrado)
        self.assertIs(serie, creadas[1])
        self.assertFalse(serie.cerrado)



if __name__ == "__main__":
    unittest.main()
