# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE.

"""Instalador: el perro guardián del programa viejo no debe cortar la copia."""

import contextlib
import io
import os
import sys
import tempfile
import types
import unittest

import base64
import soporte  # noqa: F401

_ub = types.ModuleType("ubinascii")
_ub.a2b_base64 = base64.b64decode
import binascii
_ub.hexlify = binascii.hexlify
sys.modules["ubinascii"] = _ub

sys.path.insert(0, os.path.join(soporte.RAIZ, "instalador"))

import conexion  # noqa: E402
import copiar  # noqa: E402
import instalar  # noqa: E402
import presentacion  # noqa: E402

PUERTO = "/dev/cu.usbmodemSIM"


class PlacaSimulada(object):
    """Placa falsa: sistema de archivos en una carpeta y perro guardián.

    El programa viejo (2ae7f06) enciende el perro al arrancar main.py.
    Si nadie lo alimenta en 8 s, reinicio hardware: el USB desaparece.
    """

    def __init__(self, carpeta, main_viejo):
        self.carpeta = carpeta
        self.main_viejo = main_viejo
        self.ahora = 1000.0
        self.wdt = True
        self.limite = self.ahora + 8.0
        self.reinicios_perro = 0
        self.reinicios_orden = 0
        self.cortar_en_orden = None
        self.ordenes = 0
        self.registros = {0x40058000: 0x47000000, 0x40058004: 0}
        self.arranques_main = 0

    # reloj
    def dormir(self, s):
        self.ahora += s
        self.comprobar()

    def reloj(self):
        return self.ahora

    def comprobar(self):
        if self.wdt and self.ahora > self.limite:
            self.reinicios_perro += 1
            self.reinicio_hardware()
            raise OSError(6, "Device not configured")

    def reinicio_hardware(self):
        self.wdt = False
        self.limite = None
        self.arrancar()

    def arrancar(self):
        antes = os.getcwd()
        os.chdir(self.carpeta)
        try:
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    exec(compile(open("boot.py").read(), "boot.py", "exec"), {})
            except Exception:
                pass
            if os.path.exists("main.py"):
                self.arranques_main += 1
                if self.main_viejo or not os.path.exists("instalador.aqui"):
                    self.wdt = True
                    self.limite = self.ahora + 8.0
        finally:
            os.chdir(antes)

    def modulo_machine(self):
        placa = self

        class Mem32(object):
            def __getitem__(self, a):
                return placa.registros[a]

            def __setitem__(self, a, v):
                placa.registros[a] = v
                if a == 0x40058000:
                    placa.wdt = bool(v & 0x40000000)
                if a == 0x40058004 and placa.wdt:
                    placa.limite = placa.ahora + 8.0

        m = types.ModuleType("machine")
        m.mem32 = Mem32()

        def reset():
            raise ReinicioOrdenado()

        m.reset = reset
        return m


class ReinicioOrdenado(BaseException):
    pass


class SerieSimulada(object):
    def __init__(self, placa):
        self.placa = placa
        self.buf = b""
        self.pend = b""
        self.raw = False
        self.caida = False

    def escribir(self, datos):
        if self.caida:
            raise OSError(6, "Device not configured")
        if isinstance(datos, str):
            datos = datos.encode()
        if datos == conexion.CTRL_A:
            self.raw = True
            self.buf += b"raw REPL; CTRL-B to exit\r\n>"
        elif datos == conexion.CTRL_B:
            self.raw = False
        elif datos == conexion.CTRL_D and self.raw:
            codigo = self.pend.decode()
            self.pend = b""
            self.placa.ordenes += 1
            if self.placa.cortar_en_orden == self.placa.ordenes:
                self.placa.cortar_en_orden = None
                self.caida = True
                raise OSError(6, "Device not configured")
            salida = io.StringIO()
            error = b""
            antes = os.getcwd()
            os.chdir(self.placa.carpeta)
            previo = sys.modules.get("machine")
            sys.modules["machine"] = self.placa.modulo_machine()
            try:
                with contextlib.redirect_stdout(salida):
                    exec(compile(codigo, "<raw>", "exec"), {})
            except ReinicioOrdenado:
                self.placa.reinicios_orden += 1
                self.placa.reinicio_hardware()
                self.caida = True
            except Exception as e:
                error = ("Traceback (most recent call last):\n%r" % e).encode()
            finally:
                os.chdir(antes)
                if previo is not None:
                    sys.modules["machine"] = previo
                else:
                    sys.modules.pop("machine", None)
            self.buf += b"OK" + salida.getvalue().encode() + b"\x04" + error + b"\x04>"
        elif datos not in (conexion.CTRL_C, conexion.CTRL_D):
            if self.raw:
                self.pend += datos

    def esperar(self, marca, segundos):
        self.placa.dormir(0.3)
        return self.buf

    def _leer_un_rato(self, segundos):
        self.placa.dormir(0.2)
        return self.buf

    def tomar(self):
        d = self.buf
        self.buf = b""
        return d

    def cerrar(self):
        pass


class Base(unittest.TestCase):
    main_viejo = True

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.placa_dir = os.path.join(self.tmp.name, "placa")
        os.mkdir(self.placa_dir)
        # Programa viejo (2ae7f06): boot.py sencillo y main.py que enciende
        # el perro guardián nada más arrancar. La simulación enciende el
        # perro cuando existe main.py, sin depender del historial de git.
        viejos = {
            "boot.py": b"# boot viejo\n",
            "main.py": b"# main viejo 2ae7f06: WDT(timeout=8000) al arrancar\n",
        }
        for nombre, datos in viejos.items():
            with open(os.path.join(self.placa_dir, nombre), "wb") as f:
                f.write(datos)
        self.placa = PlacaSimulada(self.placa_dir, self.main_viejo)
        self.series = []
        placa = self.placa

        def fabrica(_ruta):
            s = SerieSimulada(placa)
            self.series.append(s)
            return s

        self._guardado = (instalar.Serie, instalar.puertos_serie, instalar.time.sleep,
                          instalar.time.time, conexion.VENTANA_TRAS_REINICIO_S)
        instalar.Serie = fabrica
        instalar.puertos_serie = lambda: [PUERTO]
        instalar.time.sleep = placa.dormir
        instalar.time.time = placa.reloj
        self.salida = io.StringIO()

    def tearDown(self):
        (instalar.Serie, instalar.puertos_serie, instalar.time.sleep,
         instalar.time.time, _v) = self._guardado
        self.tmp.cleanup()

    def copiar(self):
        with contextlib.redirect_stdout(self.salida):
            instalar.copiar_programa(PUERTO)


class CopiaConPerroViejo(Base):
    def test_copia_entera_aunque_el_perro_viejo_este_en_marcha(self):
        self.copiar()
        self.assertEqual(self.placa.reinicios_perro, 0, self.salida.getvalue())
        fw = os.path.join(soporte.RAIZ, "firmware")
        for nombre in copiar.leer_manifiesto(os.path.join(fw, "MANIFEST.txt")):
            with open(os.path.join(self.placa_dir, nombre), "rb") as a:
                with open(os.path.join(fw, nombre), "rb") as b:
                    self.assertEqual(a.read(), b.read(), nombre)
        self.assertFalse(os.path.exists(os.path.join(self.placa_dir, "instalador.aqui")))
        self.assertFalse(os.path.exists(os.path.join(self.placa_dir, "main.py.aparte")))

    def test_segunda_pasada_salta_lo_igual(self):
        self.copiar()
        escrituras = self.placa.ordenes
        self.assertLess(escrituras, 80, self.salida.getvalue())
        # Segunda vez: los archivos ya son los nuevos.
        self.placa.ordenes = 0
        self.salida = __import__("io").StringIO()
        self.placa.wdt = True
        self.placa.limite = self.placa.ahora + 8.0
        self.copiar()
        self.assertLess(self.placa.ordenes, escrituras)
        self.assertIn("ya estaba", self.salida.getvalue())

    def test_corte_a_mitad_reanuda_y_no_deja_boot_a_medias(self):
        # Corta el cable en una orden durante la copia de boot.py.
        self.placa.cortar_en_orden = 12
        original = open(os.path.join(self.placa_dir, "boot.py"), "rb").read()
        self.copiar()
        texto = self.salida.getvalue()
        self.assertIn("sigo yo solo", texto)
        fw = os.path.join(soporte.RAIZ, "firmware")
        with open(os.path.join(self.placa_dir, "boot.py"), "rb") as a:
            with open(os.path.join(fw, "boot.py"), "rb") as b:
                self.assertEqual(a.read(), b.read())
        self.assertNotEqual(original, b"")


class Ordenes(unittest.TestCase):
    def test_orden_perro_no_crea_wdt(self):
        codigo = copiar.orden_perro()
        self.assertNotIn("WDT(", codigo)
        self.assertIn("0x40000000", codigo)

    def test_barra_termina_en_salto_antes_del_error(self):
        b = io.StringIO()
        presentacion.mostrar_barra(1, 16, "boot.py", destino=b)
        presentacion.cerrar_linea(b)
        self.assertTrue(b.getvalue().endswith("\n"))


class BanderaFirmware(unittest.TestCase):
    def test_main_no_arranca_si_hay_marca_del_instalador(self):
        import dt_programa
        self.assertTrue(dt_programa.hay_instalador(lambda n: n == "instalador.aqui"))
        self.assertFalse(dt_programa.hay_instalador(lambda n: False))


if __name__ == "__main__":
    unittest.main()
