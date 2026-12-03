# DisparaTimer — guardar un firmware nuevo y cambiarlo con red de seguridad.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Actualización por la red de la propia Pico.

1. El archivo llega entero y se guarda como nombre.nuevo.
2. Se comprueba el tamaño y, si vino, la suma SHA-256.
3. Al aplicar, el archivo que está en uso pasa a nombre.copia,
   el nuevo ocupa su sitio y se anota actualizacion.pendiente.
4. boot.py, que no se actualiza por la red, cuenta los arranques.
   Si el programa nuevo no confirma, devuelve las copias.

boot.py no se acepta aquí a propósito: si un boot.py malo se
instalara por la red, ya no habría quién deshiciera el cambio.
"""

import hashlib

ARCHIVO_PENDIENTE = "actualizacion.pendiente"
ARCHIVO_INTENTOS = "intentos.arranque"
UMBRAL_INTENTOS = 2
MAX_BYTES = 200000


def nombre_permitido(nombre):
    if not nombre or nombre != nombre.strip():
        return False
    if "/" in nombre or "\\" in nombre or ".." in nombre:
        return False
    if nombre == "main.py":
        return True
    if not nombre.startswith("dt_") or not nombre.endswith(".py"):
        return False
    medio = nombre[3:-3]
    if not medio:
        return False
    for caracter in medio:
        if caracter not in "abcdefghijklmnopqrstuvwxyz0123456789_":
            return False
    return True


def _sha256(contenido):
    return hashlib.sha256(contenido).hexdigest()


def guardar_temporal(disco, nombre, contenido, sha_esperado=None, tamano_esperado=None):
    if not nombre_permitido(nombre):
        return False, "nombre"
    if not isinstance(contenido, (bytes, bytearray)):
        return False, "tamano"
    contenido = bytes(contenido)
    if len(contenido) < 1 or len(contenido) > MAX_BYTES:
        return False, "tamano"
    if tamano_esperado is not None and int(tamano_esperado) != len(contenido):
        return False, "tamano"
    digest = _sha256(contenido)
    if sha_esperado:
        if sha_esperado.strip().lower() != digest:
            return False, "hash"
    disco.escribir(nombre + ".nuevo", contenido)
    disco.escribir(nombre + ".sha256", digest.encode("ascii"))
    return True, digest


def _nombres_preparados(disco):
    encontrados = []
    for nombre in disco.listar():
        if nombre.endswith(".nuevo"):
            base = nombre[:-6]
            if nombre_permitido(base) and base not in encontrados:
                encontrados.append(base)
    encontrados.sort()
    return encontrados


def aplicar(disco, nombres=None, hashes=None):
    """Cambia los archivos ya comprobados. No reinicia la placa."""
    if nombres is None:
        nombres = _nombres_preparados(disco)
    else:
        nombres = list(nombres)
    if not nombres:
        return False, "vacio"
    vistos = []
    for nombre in nombres:
        if not nombre_permitido(nombre):
            return False, "nombre"
        if nombre in vistos:
            continue
        vistos.append(nombre)
    for nombre in vistos:
        if not disco.existe(nombre + ".nuevo") or not disco.existe(nombre + ".sha256"):
            return False, "falta"
        contenido = disco.leer(nombre + ".nuevo")
        esperado = disco.leer(nombre + ".sha256").decode("ascii").strip()
        if _sha256(contenido) != esperado:
            return False, "hash"
        if hashes and nombre in hashes:
            if hashes[nombre].strip().lower() != esperado:
                return False, "hash"
    # main.py se sustituye el último. La nota de pendiente se escribe
    # antes de mover nada, para que un corte de luz a medias se deshaga.
    orden = [n for n in vistos if n != "main.py"]
    if "main.py" in vistos:
        orden.append("main.py")
    disco.escribir(ARCHIVO_PENDIENTE, ("\n".join(orden) + "\n").encode("utf-8"))
    if disco.existe(ARCHIVO_INTENTOS):
        disco.borrar(ARCHIVO_INTENTOS)
    for nombre in orden:
        if disco.existe(nombre):
            disco.renombrar(nombre, nombre + ".copia")
        disco.renombrar(nombre + ".nuevo", nombre)
        if disco.existe(nombre + ".sha256"):
            disco.borrar(nombre + ".sha256")
    return True, "ok"


def confirmar_arranque(disco):
    disco.borrar(ARCHIVO_PENDIENTE)
    disco.borrar(ARCHIVO_INTENTOS)
