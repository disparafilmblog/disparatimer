# DisparaTimer — lectura y escritura de archivos en la Pico.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

import os


class Disco(object):
    """Operaciones mínimas, compartidas por la placa y las pruebas."""

    def existe(self, nombre):
        try:
            os.stat(nombre)
            return True
        except OSError:
            return False

    def leer(self, nombre):
        with open(nombre, "rb") as archivo:
            return archivo.read()

    def escribir(self, nombre, contenido):
        if isinstance(contenido, str):
            contenido = contenido.encode("utf-8")
        temporal = nombre + ".parte"
        with open(temporal, "wb") as archivo:
            archivo.write(contenido)
        if self.existe(nombre):
            os.remove(nombre)
        os.rename(temporal, nombre)
        self.sincronizar()

    def sincronizar(self):
        """El reinicio no espera: sin esto la flash se queda con lo viejo."""
        try:
            os.sync()
        except Exception:
            pass

    def abrir_escritura(self, nombre):
        return open(nombre, "wb")

    def abrir_lectura(self, nombre):
        return open(nombre, "rb")

    def borrar(self, nombre):
        try:
            os.remove(nombre)
            return True
        except OSError:
            return False

    def renombrar(self, origen, destino):
        if self.existe(destino):
            os.remove(destino)
        os.rename(origen, destino)

    def listar(self):
        return list(os.listdir())
