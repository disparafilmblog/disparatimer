# DisparaTimer — pruebas del instalador compartido (macOS, Windows y Linux).
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.

"""Simula el disco BOOTSEL, el puerto serie de MicroPython y las descargas."""

import base64
import hashlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "instalador"))
sys.path.insert(0, os.path.join(RAIZ, "instalador", "compartido"))

import copiar  # noqa: E402
import descargas  # noqa: E402
import equipo  # noqa: E402
import textos  # noqa: E402
from motor import Motor  # noqa: E402

FIRMWARE = os.path.join(RAIZ, "firmware")


def archivos_firmware():
    nombres = copiar.leer_manifiesto(os.path.join(FIRMWARE, "MANIFEST.txt"))
    salida = {}
    for n in nombres:
        with open(os.path.join(FIRMWARE, n), "rb") as f:
            salida[n] = f.read()
    return salida


def zip_y_sumas(archivos):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n, d in archivos.items():
            z.writestr(n, d)
    sumas = "\n".join(hashlib.sha256(d).hexdigest() + "  " + n for n, d in archivos.items()) + "\n"
    return buf.getvalue(), sumas


class PlacaFalsa(object):
    """Intérprete en bruto de MicroPython muy simplificado, con archivos."""

    def __init__(self, mp="1.29.0", maquina="Raspberry Pi Pico W with RP2040", archivos=None):
        self.mp = mp
        self.maquina = maquina
        self.archivos = dict(archivos or {})
        self.modo = "normal"
        self.buf = b""
        self.pendiente = b""
        self.reinicios = 0
        self.cerrada = False

    # interfaz Serie
    def cerrar(self):
        self.cerrada = True

    def tomar(self):
        d = self.buf
        self.buf = b""
        return d

    def _leer_un_rato(self, segundos):
        return self.buf

    def esperar(self, marca, segundos):
        return self.buf

    def escribir(self, datos):
        if isinstance(datos, str):
            datos = datos.encode()
        for b in datos:
            byte = bytes([b])
            if self.modo == "normal":
                if byte == b"\x01":
                    self.modo = "bruto"
                    self.buf += b"\r\nraw REPL; CTRL-B to exit\r\n>"
                elif byte == b"\x03":
                    self.buf += b"\r\n>>> "
                continue
            # modo bruto
            if byte == b"\x02":
                self.modo = "normal"
                continue
            if byte == b"\x04":
                self._ejecutar(self.pendiente.decode("utf-8"))
                self.pendiente = b""
                continue
            if byte == b"\x01":
                continue
            self.pendiente += byte

    def _ejecutar(self, codigo):
        salida = ""
        if "MP|" in codigo:
            salida = "MP|{0}\nMAQUINA|{1}\nRELEASE|1.29.0\n".format(self.mp, self.maquina)
        elif codigo.startswith("import dt_version"):
            if "dt_version.py" in self.archivos:
                m = re.search(rb'VERSION = "([^"]+)"', self.archivos["dt_version.py"])
                salida = "FW|" + m.group(1).decode() + "\n"
            else:
                self.buf += b"OK\x04Traceback (most recent call last):\r\nImportError\r\n\x04>"
                return
        elif "ubinascii.a2b_base64" in codigo:
            nombre = re.search(r"f=open\('([^']+)',\s*'([aw]b)'\)", codigo)
            datos = re.search(r"a2b_base64\('([^']*)'\)", codigo)
            contenido = base64.b64decode(datos.group(1))
            if nombre.group(2) == "wb":
                self.archivos[nombre.group(1)] = contenido
            else:
                self.archivos[nombre.group(1)] = self.archivos.get(nombre.group(1), b"") + contenido
            if "TAM|" in codigo:
                salida = "TAM|{0}\n".format(len(self.archivos[nombre.group(1)]))
        elif "hashlib" in codigo and "SHA|" in codigo:
            nombre = re.search(r"open\('([^']+)'", codigo).group(1)
            if nombre in self.archivos:
                salida = "SHA|" + hashlib.sha256(self.archivos[nombre]).hexdigest() + "\n"
            else:
                salida = "SHA|\n"
        elif "os.stat" in codigo and "TAM|" in codigo:
            nombre = re.search(r"os.stat\('([^']+)'\)", codigo).group(1)
            if nombre in self.archivos:
                salida = "TAM|{0}\n".format(len(self.archivos[nombre]))
            else:
                self.buf += b"OK\x04Traceback: OSError\x04>"
                return
        elif "APARCADO" in codigo:
            for a, b in (("main.py", "main.py.aparte"), ("main.py.copia", "main.py.copia.aparte")):
                if a in self.archivos:
                    self.archivos[b] = self.archivos.pop(a)
            salida = "APARCADO\n"
        elif "machine.reset" in codigo:
            self._canje(codigo)
            self.reinicios += 1
        elif "print('CFG|" in codigo:
            crudo = self.archivos.get("config.json", b"")
            if isinstance(crudo, str):
                crudo = crudo.encode()
            salida = "CFG|" + base64.b64encode(crudo).decode() + "\n"
        elif "PERRO|" in codigo:
            salida = "PERRO|apagado\n"
        self.buf += b"OK" + salida.encode() + b"\x04\x04>"

    def _canje(self, codigo):
        lista = re.search(r"ns=(\[[^\]]*\])", codigo)
        nombres = eval(lista.group(1)) if lista else []
        for n in nombres:
            if n + ".nuevo" in self.archivos:
                if n in self.archivos:
                    self.archivos[n + ".copia"] = self.archivos.pop(n)
                elif n == "main.py" and "main.py.aparte" in self.archivos:
                    self.archivos["main.py.copia"] = self.archivos.pop("main.py.aparte")
                self.archivos[n] = self.archivos.pop(n + ".nuevo")
        if "main.py.aparte" in self.archivos and "main.py" not in self.archivos:
            self.archivos["main.py"] = self.archivos.pop("main.py.aparte")


INFO_RP2040 = "UF2 Bootloader v3.0\r\nModel: Raspberry Pi RP2\r\nBoard-ID: RPI-RP2\r\n"
INFO_RP2350 = "UF2 Bootloader v2.0\r\nModel: Raspberry Pi RP2350\r\nBoard-ID: RP2350\r\n"


class EquipoFalso(object):
    def __init__(self, carpeta):
        self.carpeta = carpeta
        self.discos = []  # [(clave, ruta)]
        self.placas_serie = {}  # ruta -> PlacaFalsa
        self.uf2_copiado = []
        self.publicacion = None
        self.fallo_descarga = None
        self.t = 0.0
        self.al_copiar_uf2 = None

    def discos_bootsel(self):
        return [(c, r, "") for c, r in self.discos if os.path.exists(r)]

    def puertos_serie(self):
        return sorted(self.placas_serie)

    def abrir_serie(self, ruta):
        return self.placas_serie[ruta]

    def micropython(self, clave, cache, progreso=None):
        if self.fallo_descarga:
            raise self.fallo_descarga
        return b"UF2" * 1000

    def version_micropython(self, clave):
        return getattr(self, "ultima", (1, 29, 0))

    def firmware_publicado(self, cache, progreso=None):
        self.n_firmware = getattr(self, "n_firmware", 0) + 1
        if self.fallo_descarga:
            raise self.fallo_descarga
        return self.publicacion

    def cache(self):
        return self.carpeta


class Reloj(object):
    def __init__(self, equipo):
        self.equipo = equipo

    def __call__(self):
        return self.equipo.t

    def dormir(self, s):
        self.equipo.t += max(s, 0.01)
        # Simula que el disco BOOTSEL desaparece tras copiar el UF2.
        for _c, ruta in list(self.equipo.discos):
            destino = os.path.join(ruta, "firmware.uf2")
            if os.path.exists(destino):
                with open(destino, "rb") as f:
                    self.equipo.uf2_copiado.append(f.read())
                shutil.rmtree(ruta)
                self.equipo.placas_serie["/dev/ttyACM0"] = PlacaFalsa()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.hw = EquipoFalso(self.tmp)
        archivos = archivos_firmware()
        self.hw.publicacion = ("1.0.2", archivos)
        self.eventos = []
        self.reloj = Reloj(self.hw)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def motor(self):
        m = Motor(self.eventos.append, hardware=self.hw, reloj=self.reloj, dormir=self.reloj.dormir)
        return m

    def pantallas(self):
        return [(e.get("pantalla"), e.get("clave")) for e in self.eventos]


class Flujo(Base):
    def test_pico_virgen_en_bootsel(self):
        disco = os.path.join(self.tmp, "RPI-RP2")
        os.makedirs(disco)
        self.hw.discos = [("picow", disco)]
        ok = self.motor().ejecutar()
        self.assertTrue(ok, self.pantallas())
        self.assertEqual(self.eventos[-1]["pantalla"], "exito")
        self.assertEqual(self.eventos[-1]["datos"]["version"], "1.0.2")
        self.assertEqual(len(self.hw.uf2_copiado), 1)
        placa = self.hw.placas_serie["/dev/ttyACM0"]
        for nombre, datos in self.hw.publicacion[1].items():
            self.assertEqual(placa.archivos.get(nombre), datos, nombre)
        self.assertEqual(placa.reinicios, 1)
        pasos = [e.get("paso") for e in self.eventos if e.get("tipo") == "pantalla"]
        self.assertEqual(pasos, sorted(pasos))

    def test_pico_con_micropython_se_salta_el_sistema(self):
        self.hw.placas_serie["COM5"] = PlacaFalsa()
        ok = self.motor().ejecutar()
        self.assertTrue(ok, self.pantallas())
        self.assertIn(("progreso", "detectada_sistema"), self.pantallas())
        self.assertEqual(self.hw.uf2_copiado, [])

    def test_pico_con_programa_viejo_se_actualiza(self):
        viejos = {"main.py": b"# viejo\n", "boot.py": b"# boot viejo\n"}
        self.hw.placas_serie["COM5"] = PlacaFalsa(archivos=viejos)
        ok = self.motor().ejecutar()
        self.assertTrue(ok, self.pantallas())
        placa = self.hw.placas_serie["COM5"]
        self.assertEqual(placa.archivos["main.py"], self.hw.publicacion[1]["main.py"])
        self.assertEqual(placa.archivos["main.py.copia"], b"# viejo\n")
        self.assertNotIn("config.json", placa.archivos)

    def test_conserva_la_config_y_anuncia_1_0_8(self):
        config = (
            b'{"nombre_red":"DT-5A03","clave_red":"DISPARAFILM",'
            b'"wifi_casa_nombre":"Casa","wifi_casa_clave":"secreta",'
            b'"versiones_prueba":true}'
        )
        self.hw.publicacion = ("1.0.8", self.hw.publicacion[1])
        self.hw.placas_serie["COM5"] = PlacaFalsa(archivos={
            "main.py": b"# disparatimer\n",
            "config.json": config,
        })
        ok = self.motor().ejecutar()
        self.assertTrue(ok, self.pantallas())
        self.assertEqual(self.eventos[-1]["datos"]["version"], "1.0.8")
        copiando = [e for e in self.eventos if e.get("clave") == "programa_copiando"]
        self.assertTrue(copiando)
        self.assertEqual(copiando[0]["datos"]["version"], "1.0.8")
        placa = self.hw.placas_serie["COM5"]
        self.assertEqual(placa.archivos["config.json"], config)
        self.assertEqual(placa.archivos["main.py"], self.hw.publicacion[1]["main.py"])
        self.assertEqual(self.eventos[-1]["datos"]["red"], "DT-5A03")
        self.assertEqual(self.eventos[-1]["datos"]["clave_wifi"], "DISPARAFILM")

    def test_si_ya_esta_al_dia_no_descarga(self):
        self.hw.publicacion = ("1.0.8", self.hw.publicacion[1])
        self.hw.placas_serie["COM5"] = PlacaFalsa(archivos={
            "dt_version.py": b'VERSION = "1.0.8"\n',
            "main.py": b"viejo",
        })
        m = self.motor()
        m.eleccion_fija = "cerrar"
        self.assertTrue(m.ejecutar(), self.pantallas())
        self.assertIn(("pregunta", "ya_ultima"), self.pantallas())
        aviso = [e for e in self.eventos if e.get("clave") == "ya_ultima"][-1]
        self.assertEqual(aviso["datos"]["anterior"], "1.0.8")
        self.assertEqual(aviso["datos"]["publicada"], "1.0.8")
        self.assertEqual(getattr(self.hw, "n_firmware", 0), 0)
        self.assertEqual(self.hw.placas_serie["COM5"].archivos["main.py"], b"viejo")
        self.assertNotIn(("exito", "exito_titulo"), self.pantallas())

    def test_una_beta_es_anterior_y_se_instala(self):
        self.hw.publicacion = ("1.0.8", self.hw.publicacion[1])
        self.hw.placas_serie["COM5"] = PlacaFalsa(archivos={
            "dt_version.py": b'VERSION = "1.0.8-beta"\n',
            "main.py": b"beta",
        })
        self.assertTrue(self.motor().ejecutar(), self.pantallas())
        self.assertEqual(self.hw.n_firmware, 1)
        self.assertNotIn(("pregunta", "ya_ultima"), self.pantallas())
        self.assertEqual(self.eventos[-1]["datos"]["anterior"], "1.0.8-beta")
        self.assertEqual(self.eventos[-1]["datos"]["version"], "1.0.8")
        red, clave = descargas.red_de_fabrica()
        self.assertEqual(self.eventos[-1]["datos"]["red"], red)
        self.assertEqual(self.eventos[-1]["datos"]["clave_wifi"], clave)

    def test_reinstalar_igualmente_si_copia(self):
        self.hw.publicacion = ("1.0.8", self.hw.publicacion[1])
        self.hw.placas_serie["COM5"] = PlacaFalsa(archivos={
            "dt_version.py": b'VERSION = "1.0.9"\n',
            "main.py": b"nuevo",
        })
        m = self.motor()
        m.eleccion_fija = "reinstalar"
        self.assertTrue(m.ejecutar(), self.pantallas())
        self.assertEqual(self.hw.n_firmware, 1)
        self.assertEqual(
            self.hw.placas_serie["COM5"].archivos["main.py"],
            self.hw.publicacion[1]["main.py"],
        )

    def test_sin_version_legible_instala(self):
        self.hw.placas_serie["COM5"] = PlacaFalsa(archivos={"main.py": b"# visogonzalez\n"})
        self.assertTrue(self.motor().ejecutar(), self.pantallas())
        self.assertEqual(self.hw.n_firmware, 1)
        self.assertNotIn(("pregunta", "ya_ultima"), self.pantallas())

    def test_micropython_anterior_a_la_ultima_pide_bootsel(self):
        self.hw.placas_serie["COM5"] = PlacaFalsa(mp="1.29.0")
        self.hw.ultima = (1, 30, 0)
        m = self.motor()
        original = self.reloj.dormir

        def dormir(s):
            original(s)
            if ("instrucciones", "estado_sistema_viejo") in self.pantallas():
                m.cancelar.set()
        m.dormir = dormir
        self.assertFalse(m.ejecutar())
        self.assertIn(("instrucciones", "estado_sistema_viejo"), self.pantallas())

    def test_micropython_viejo_pide_bootsel(self):
        self.hw.placas_serie["COM5"] = PlacaFalsa(mp="1.20.0")
        m = self.motor()
        original = self.reloj.dormir

        def dormir(s):
            original(s)
            if ("instrucciones", "estado_sistema_viejo") in self.pantallas():
                m.cancelar.set()
        m.dormir = dormir
        self.assertFalse(m.ejecutar())
        self.assertIn(("instrucciones", "estado_sistema_viejo"), self.pantallas())

    def test_dos_discos(self):
        for n in ("RPI-RP2", "RP2350"):
            os.makedirs(os.path.join(self.tmp, n))
        self.hw.discos = [("picow", os.path.join(self.tmp, "RPI-RP2")),
                          ("pico2w", os.path.join(self.tmp, "RP2350"))]
        self.assertFalse(self.motor().ejecutar())
        self.assertEqual(self.eventos[-1]["clave"], "error_varias")

    def test_sin_internet(self):
        self.hw.placas_serie["COM5"] = PlacaFalsa()
        self.hw.fallo_descarga = descargas.ErrorInternet("x")
        self.assertFalse(self.motor().ejecutar())
        self.assertEqual(self.eventos[-1]["clave"], "error_internet_programa")
        self.assertEqual(self.eventos[-1]["datos"]["motivo"], "red")

    def test_descarga_danada(self):
        disco = os.path.join(self.tmp, "RPI-RP2")
        os.makedirs(disco)
        self.hw.discos = [("picow", disco)]
        self.hw.fallo_descarga = descargas.ErrorDescargaDanada("x")
        self.assertFalse(self.motor().ejecutar())
        self.assertEqual(self.eventos[-1]["clave"], "error_descarga_danada")
        self.assertFalse(os.path.exists(os.path.join(disco, "firmware.uf2")))


class Descargas(unittest.TestCase):
    def test_zip_correcto(self):
        a = archivos_firmware()
        z, s = zip_y_sumas(a)
        self.assertEqual(descargas.comprobar_firmware(z, s), a)

    def test_zip_cambiado(self):
        a = archivos_firmware()
        z, s = zip_y_sumas(a)
        a2 = dict(a)
        a2["main.py"] = a["main.py"] + b"# cambiado\n"
        z2, _ = zip_y_sumas(a2)
        with self.assertRaises(descargas.ErrorDescargaDanada):
            descargas.comprobar_firmware(z2, s)

    def test_falta_archivo(self):
        a = archivos_firmware()
        _z, s = zip_y_sumas(a)
        b = dict(a)
        del b["boot.py"]
        z2, _ = zip_y_sumas(b)
        with self.assertRaises(descargas.ErrorDescargaDanada):
            descargas.comprobar_firmware(z2, s)

    def test_un_fallo_de_certificado_no_se_esconde(self):
        def abrir(url, metodo="GET"):
            raise descargas.ErrorInternet(
                "SSL: CERTIFICATE_VERIFY_FAILED unable to get local issuer certificate"
            )

        original = descargas.abrir_url
        descargas.abrir_url = abrir
        try:
            with self.assertRaises(descargas.ErrorInternet) as ctx:
                descargas.etiqueta_ultima()
        finally:
            descargas.abrir_url = original
        self.assertIn("CERTIFICATE_VERIFY_FAILED", str(ctx.exception))
        self.assertNotIn("no se sabe", str(ctx.exception))

    def test_la_beta_va_antes_y_el_nombre_sale_del_firmware(self):
        self.assertFalse(descargas.ya_esta("1.0.8-beta", "1.0.8"))
        self.assertTrue(descargas.ya_esta("1.0.8", "1.0.8"))
        self.assertTrue(descargas.ya_esta("1.0.9", "1.0.8"))
        self.assertFalse(descargas.ya_esta("1.0.7", "1.0.8"))
        self.assertFalse(descargas.ya_esta("1.0.8", "2.0.0"))
        self.assertTrue(descargas.ya_esta("2.0.0", "1.0.8"))
        nombre, clave = descargas.red_mostrada(b'{"nombre":"Cuarto","clave_red":"clave-casa"}')
        self.assertEqual(nombre, "DT-Cuarto")
        self.assertEqual(clave, "clave-casa")
        fabrica_red, fabrica_clave = descargas.red_de_fabrica()
        self.assertEqual(descargas.red_mostrada(b""), (fabrica_red, fabrica_clave))
        self.assertEqual(fabrica_red, descargas._modulo_firmware("dt_config").SSID_FABRICA)

    def test_orden_main_al_final(self):
        orden = descargas.orden_de_copia(["main.py", "dt_red.py", "boot.py"])
        self.assertEqual(orden[0], "boot.py")
        self.assertEqual(orden[-1], "main.py")

    def test_si_hay_mpy_no_copia_el_py(self):
        quedo = descargas.para_la_placa({
            "boot.py": b"b",
            "main.py": b"m",
            "dt_red.py": b"py",
            "dt_red.mpy": b"mpy",
            "dt_index.html.gz": b"z",
        })
        self.assertNotIn("dt_red.py", quedo)
        self.assertIn("dt_red.mpy", quedo)
        self.assertIn("main.py", quedo)
        self.assertIn("boot.py", quedo)


class Discos(unittest.TestCase):
    def test_detecta_rp2040_y_rp2350(self):
        tmp = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(tmp, "ana", "RPI-RP2"))
            with open(os.path.join(tmp, "ana", "RPI-RP2", "INFO_UF2.TXT"), "w") as f:
                f.write(INFO_RP2040)
            os.environ["DISPARATIMER_RAICES_DISCOS"] = tmp
            hallados = equipo.discos_bootsel()
            self.assertEqual([h[0] for h in hallados], ["picow"])
            os.makedirs(os.path.join(tmp, "RP2350"))
            with open(os.path.join(tmp, "RP2350", "INFO_UF2.TXT"), "w") as f:
                f.write(INFO_RP2350)
            hallados = equipo.discos_bootsel()
            self.assertEqual(sorted(h[0] for h in hallados), ["pico2w", "picow"])
        finally:
            os.environ.pop("DISPARATIMER_RAICES_DISCOS", None)
            shutil.rmtree(tmp, ignore_errors=True)


class Textos(unittest.TestCase):
    def test_el_exito_no_deja_llaves(self):
        fabrica_red, fabrica_clave = descargas.red_de_fabrica()
        casos = (
            {"version": "1.0.8", "red": "DT-5A03", "clave_wifi": "secreta1"},
            {"version": "1.0.8"},
            {"version": "1.0.8", "red": "", "clave_wifi": ""},
            {"version": "1.0.8", "red": None, "clave_wifi": None},
            {"version": "1.0.8", "red": "DT-5A03", "clave_wifi": ""},
            {"version": "1.0.8", "red": "", "clave_wifi": "clave-casa"},
        )

        def lineas(datos, idioma):
            return textos.lineas_exito(datos, idioma, fabrica_red, fabrica_clave)

        for datos in casos:
            for idioma in ("es", "en"):
                for linea in lineas(datos, idioma):
                    self.assertNotIn("{", linea, linea)
                    self.assertNotIn("}", linea, linea)
        real = " ".join(lineas(casos[0], "es"))
        self.assertIn("DT-5A03", real)
        self.assertIn("secreta1", real)
        vacio = " ".join(lineas(casos[2], "en"))
        self.assertIn(fabrica_red, vacio)
        self.assertIn(fabrica_clave, vacio)
        solo_clave = " ".join(lineas(casos[5], "es"))
        self.assertIn(fabrica_red, solo_clave)
        self.assertIn("clave-casa", solo_clave)
        self.assertNotIn(fabrica_clave, solo_clave)

    def test_todo_bilingue(self):
        for clave, valor in textos.TEXTOS.items():
            self.assertTrue(valor.get("es"), clave)
            self.assertTrue(valor.get("en"), clave)

    def test_cable_micro_usb(self):
        for clave, valor in textos.TEXTOS.items():
            for idioma in ("es", "en"):
                self.assertNotIn("USB a micro", valor[idioma], clave)
                self.assertNotIn("USB to micro", valor[idioma], clave)


if __name__ == "__main__":
    unittest.main()
