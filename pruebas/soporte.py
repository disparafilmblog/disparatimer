# DisparaTimer — utilidades de prueba (no se copian a la placa).
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRMWARE = os.path.join(RAIZ, "firmware")
if FIRMWARE not in sys.path:
    sys.path.insert(0, FIRMWARE)


def _asegurar_mpy():
    """Los .mpy no están en git. Se generan si faltan."""
    if os.path.isfile(os.path.join(FIRMWARE, "dt_version.mpy")):
        return
    herramientas = os.path.join(RAIZ, "herramientas")
    if herramientas not in sys.path:
        sys.path.insert(0, herramientas)
    import compilar_mpy

    compilar_mpy.compilar()


_asegurar_mpy()


class Memoria(object):
    def __init__(self, iniciales=None):
        self.datos = {}
        if iniciales:
            for nombre, valor in iniciales.items():
                self.escribir(nombre, valor)

    def existe(self, nombre):
        return nombre in self.datos

    def leer(self, nombre):
        return self.datos[nombre]

    def escribir(self, nombre, contenido):
        if isinstance(contenido, str):
            contenido = contenido.encode("utf-8")
        self.datos[nombre] = bytes(contenido)

    def abrir_escritura(self, nombre):
        memoria = self

        class Salida(object):
            def write(self, datos):
                if isinstance(datos, str):
                    datos = datos.encode("utf-8")
                previo = memoria.datos.get(nombre, b"")
                memoria.datos[nombre] = previo + bytes(datos)

            def close(self):
                return None

        self.datos[nombre] = b""
        return Salida()

    def abrir_lectura(self, nombre):
        datos = self.datos[nombre]

        class Entrada(object):
            def __init__(self):
                self.pos = 0

            def read(self, n=512):
                trozo = datos[self.pos : self.pos + n]
                self.pos += len(trozo)
                return trozo

            def close(self):
                return None

        return Entrada()

    def borrar(self, nombre):
        self.datos.pop(nombre, None)
        return True

    def renombrar(self, origen, destino):
        if destino in self.datos:
            del self.datos[destino]
        self.datos[destino] = self.datos.pop(origen)

    def listar(self):
        return list(self.datos.keys())


class RelojManual(object):
    def __init__(self):
        self.ms = 0
        self.cb = None
        self.cuando = None

    def ahora(self):
        return self.ms

    def transcurrido(self, inicio):
        return self.ms - inicio

    def programar(self, dentro, callback):
        self.cb = callback
        self.cuando = self.ms + int(dentro)

    def cancelar(self):
        self.cb = None
        self.cuando = None

    def avanzar(self, delta, disparar=True):
        self.ms += delta
        if (
            disparar
            and self.cb is not None
            and self.cuando is not None
            and self.ms >= self.cuando
        ):
            cb = self.cb
            self.cb = None
            self.cuando = None
            cb(None)


class RelesFalsos(object):
    def __init__(self):
        self.ampliadora = 0
        self.seguridad = 1
        self.led = 1
        self.fallo_encender = False

    def encender_ampliadora(self):
        if self.fallo_encender:
            raise RuntimeError("rele")
        self.ampliadora = 1
        self.seguridad = 0

    def apagar_ampliadora(self):
        self.ampliadora = 0
        self.seguridad = 1

    def intercambiar(self):
        self.ampliadora ^= 1
        self.seguridad ^= 1

    def ampliadora_encendida(self):
        return self.ampliadora == 1

    def led_encendido(self):
        self.led = 1

    def led_apagado(self):
        self.led = 0

    def led_invertir(self):
        self.led ^= 1


class Contexto(object):
    def __init__(self, reloj=None, reles=None):
        import dt_exposicion

        self.reles = reles or RelesFalsos()
        self.reloj = reloj or RelojManual()
        self.exposicion = dt_exposicion.Exposicion(self.reloj, self.reles, 0)
        self.destino_fin = None
        self.version = "1.0.0"
        self.protocolo = 1
        self.chip = "rp2040"
        self.aviso_red = ""
        self.ajustes = None
        self.disco = None
        self.ap = None
        self.sta = None
