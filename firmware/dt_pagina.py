# DisparaTimer — página de ajustes que sirve la propia Pico.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""La página no vive en este módulo.

El HTML, el CSS y el JavaScript están comprimidos en tres archivos
junto a este. El servidor los lee de la flash de 512 en 512 bytes.
Así no hace falta juntar los 32 KB en la memoria de la Pico.

Si cambias firmware/www/, vuelve a generar los .gz con el mismo
contenido. Las pruebas comprueban que coinciden.
"""

import os

ARCHIVOS = {
    "/": ("dt_index.html.gz", "text/html; charset=utf-8"),
    "/estilos.css": ("dt_estilos.css.gz", "text/css; charset=utf-8"),
    "/app.js": ("dt_app.js.gz", "application/javascript; charset=utf-8"),
}


class Estatico(object):
    """Un archivo de la flash. No es el contenido: solo dónde está."""

    def __init__(self, ruta, tipo):
        self.ruta_archivo = ruta
        self.tipo_archivo = tipo
        self.codificacion = "gzip"


def _carpeta():
    try:
        aqui = __file__
    except NameError:
        return ""
    if "/" in aqui:
        return aqui.rsplit("/", 1)[0]
    return ""


def ruta_de(nombre):
    carpeta = _carpeta()
    if carpeta:
        candidato = carpeta + "/" + nombre
        try:
            os.stat(candidato)
            return candidato
        except OSError:
            pass
    return nombre


def estatico(ruta):
    item = ARCHIVOS.get(ruta)
    if not item:
        return None
    nombre, tipo = item
    camino = ruta_de(nombre)
    try:
        os.stat(camino)
    except OSError:
        return None
    return Estatico(camino, tipo)


def _leer_gz(nombre):
    import gzip

    with gzip.open(ruta_de(nombre), "rb") as archivo:
        return archivo.read()


def html_pagina():
    """Solo para las pruebas. En la placa no se llama: se lee el archivo a trozos."""
    return _leer_gz("dt_index.html.gz")


def css_pagina():
    return _leer_gz("dt_estilos.css.gz")


def js_pagina():
    return _leer_gz("dt_app.js.gz")
