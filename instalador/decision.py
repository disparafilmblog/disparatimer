# DisparaTimer — qué paso toca, sin tocar la placa.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Decide si hay que instalar MicroPython o solo copiar el programa."""

import json
import re

URL_PUBLICACION = (
    "https://api.github.com/repos/disparafilmblog/disparatimer/releases/latest"
)


def interpretar_sonda(texto):
    datos = {}
    for linea in (texto or "").splitlines():
        if "|" not in linea:
            continue
        clave, valor = linea.split("|", 1)
        datos[clave.strip()] = valor.strip()
    return datos


def parsear_version(texto):
    """'1.29.0' o 'v1.29' -> (1, 29, 0). None si no es un número."""
    if not texto:
        return None
    limpio = texto.strip()
    if limpio[:1] in ("v", "V"):
        limpio = limpio[1:]
    partes = limpio.split(".")
    numeros = []
    for parte in partes:
        if not parte.isdigit():
            return None
        numeros.append(int(parte))
    if not numeros:
        return None
    while len(numeros) < 3:
        numeros.append(0)
    return tuple(numeros[:3])


def version_exigida(ultima, respaldo=(1, 29, 0)):
    """Versión con la que se compara la placa.

    ultima es el estable más nuevo (tupla o '1.30.0'). Si no se pudo
    mirar, se usa el respaldo 1.29.0.
    """
    numeros = ultima
    if isinstance(ultima, str):
        numeros = parsear_version(ultima)
    if numeros:
        return tuple(numeros)[:3]
    return tuple(respaldo)


def micropython_sirve(texto_sonda, esperada):
    """True si la placa ya tiene la versión esperada o una más nueva."""
    datos = interpretar_sonda(texto_sonda)
    numeros = parsear_version(datos.get("MP") or datos.get("RELEASE") or "")
    if numeros is None:
        return False
    return numeros >= tuple(esperada)


def decidir(hay_disco, texto_sonda, esperada):
    """'uf2' si hay que instalar el sistema, 'copiar' si basta el programa."""
    if hay_disco:
        return "uf2"
    if micropython_sirve(texto_sonda, esperada):
        return "copiar"
    return "uf2"


def mensaje_ya_instalado(version_texto):
    return "MicroPython " + version_texto + " ya instalado, me salto ese paso"


def mensaje_programa(version):
    return "Programa actualizado a la versión " + version


def version_de_publicacion(texto):
    try:
        datos = json.loads(texto or "")
    except (TypeError, ValueError):
        return None
    if not isinstance(datos, dict):
        return None
    etiqueta = str(datos.get("tag_name") or "").strip()
    if etiqueta[:1] in ("v", "V"):
        etiqueta = etiqueta[1:]
    if parsear_version(etiqueta) is None:
        return None
    return etiqueta


def consultar_publicacion(leer):
    """leer(url) devuelve texto o lanza. Si no hay red, devuelve None."""
    try:
        texto = leer(URL_PUBLICACION)
    except Exception:
        return None
    if isinstance(texto, bytes):
        texto = texto.decode("utf-8", "replace")
    return version_de_publicacion(texto)


def version_local(texto_py):
    encontrada = re.search(r'^VERSION = "([^"]+)"', texto_py or "", re.M)
    if not encontrada:
        return ""
    return encontrada.group(1)


def aviso_publicacion(publicada, local):
    """None si no hay nada útil que decir."""
    if not publicada or not local or publicada == local:
        return None
    if parsear_version(publicada) and parsear_version(local):
        if parsear_version(publicada) > parsear_version(local):
            return (
                "En internet hay una versión más nueva (" + publicada + "). "
                "Esta copia instala la " + local + "."
            )
    return None
