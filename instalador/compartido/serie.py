# DisparaTimer — puerto serie con pyserial, igual en macOS, Windows y Linux.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Ofrece la misma interfaz que la clase Serie del instalador del Mac
(tomar, escribir, esperar, cerrar) para que conexion.py funcione sin cambios.
"""

import time

import serial


class SinPermiso(OSError):
    """El sistema no deja abrir el puerto."""


class Serie(object):
    def __init__(self, ruta):
        try:
            self.puerto = serial.Serial()
            self.puerto.port = ruta
            self.puerto.baudrate = 115200
            self.puerto.timeout = 0
            self.puerto.write_timeout = 5
            # DTR encendido: MicroPython solo manda datos al puerto si lo ve.
            self.puerto.dtr = True
            self.puerto.rts = True
            self.puerto.open()
        except serial.SerialException as error:
            if _es_permiso(error):
                raise SinPermiso(str(error))
            raise OSError(str(error))
        self.buf = b""
        time.sleep(0.05)

    def cerrar(self):
        try:
            self.puerto.close()
        except Exception:
            pass

    def escribir(self, datos):
        if isinstance(datos, str):
            datos = datos.encode("utf-8")
        try:
            self.puerto.write(datos)
        except serial.SerialException as error:
            raise OSError(str(error))

    def _leer_un_rato(self, segundos):
        limite = time.time() + segundos
        while time.time() < limite:
            try:
                n = self.puerto.in_waiting
            except (serial.SerialException, OSError) as error:
                raise OSError(str(error))
            if n:
                try:
                    parte = self.puerto.read(n)
                except (serial.SerialException, OSError) as error:
                    raise OSError(str(error))
                if parte:
                    self.buf += parte
                    return self.buf
            time.sleep(0.01)
        return self.buf

    def esperar(self, marca, segundos):
        if isinstance(marca, str):
            marca = marca.encode("utf-8")
        limite = time.time() + segundos
        while time.time() < limite:
            if marca in self.buf:
                return self.buf
            self._leer_un_rato(0.1)
        return self.buf

    def tomar(self):
        datos = self.buf
        self.buf = b""
        return datos


def _es_permiso(error):
    texto = str(error).lower()
    return (
        "permission" in texto
        or "access is denied" in texto
        or "acceso denegado" in texto
        or "permiso" in texto
    )
