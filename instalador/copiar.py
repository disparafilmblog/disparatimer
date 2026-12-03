# DisparaTimer — órdenes para copiar archivos a MicroPython.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Texto que se envía al intérprete de la placa, en trozos pequeños.

main.py se escribe como main.py.nuevo y solo al final sustituye al
anterior. Si el nuevo no arranca, boot.py recupera la copia.
"""

import base64
import os


SONDA = (
    "import sys, os\n"
    "u = os.uname()\n"
    "v = sys.implementation.version\n"
    "print('MP|' + str(v[0]) + '.' + str(v[1]) + '.' + str(v[2]))\n"
    "print('MAQUINA|' + u.machine)\n"
    "print('RELEASE|' + u.release)\n"
)

SONDA_PROGRAMA = (
    "import dt_version\n"
    "print('FW|' + dt_version.VERSION)\n"
)


def trozos(nombre, contenido, tamano=192):
    if not isinstance(contenido, (bytes, bytearray)) or not contenido:
        raise ValueError("vacio")
    ordenes = []
    primero = True
    inicio = 0
    while inicio < len(contenido):
        parte = bytes(contenido[inicio : inicio + tamano])
        inicio += tamano
        codigo = base64.b64encode(parte).decode("ascii")
        modo = "wb" if primero else "ab"
        primero = False
        ordenes.append(
            "import ubinascii\n"
            "f=open({0!r},{1!r})\n"
            "f.write(ubinascii.a2b_base64({2!r}))\n"
            "f.close()\n".format(nombre, modo, codigo)
        )
    return ordenes


def orden_de_tamano(nombre):
    return "import os\nprint('TAM|' + str(os.stat({0!r})[6]))\n".format(nombre)


def respuesta_completa(bruto):
    """True cuando ya llegó OK/salida, el error y el aviso '>' final."""
    if not isinstance(bruto, (bytes, bytearray)):
        return False
    vistos = 0
    segundo = -1
    for indice, byte in enumerate(bruto):
        if byte == 4:
            vistos += 1
            if vistos == 2:
                segundo = indice
    if vistos < 2:
        return False
    return b">" in bruto[segundo + 1 :]


def interpretar_respuesta_raw(bruto):
    """Lee lo que contesta la Pico en raw REPL.

    Formato medido en una Pico W con MicroPython 1.29.0:
    b'OK' + salida + b'\\x04' + error + b'\\x04' + b'>'
    Una orden sin salida es exactamente b'OK\\x04\\x04>'.
    La salida va pegada a OK, no después del primer \\x04.
    """
    if not isinstance(bruto, (bytes, bytearray)):
        bruto = b""
    partes = bytes(bruto).split(b"\x04")
    cabeza = partes[0] if partes else b""
    if cabeza.startswith(b"OK"):
        salida = cabeza[2:]
    else:
        salida = cabeza
    error = partes[1] if len(partes) > 1 else b""
    return salida, error


def texto_de_respuesta(bruto):
    """Devuelve la salida como texto, o lanza si la placa mandó un error."""
    salida, error = interpretar_respuesta_raw(bruto)
    if b"Traceback" in error or b"Traceback" in salida:
        aviso = error or salida
        raise RuntimeError(aviso.decode("utf-8", "replace"))
    return salida.decode("utf-8", "replace")


def orden_de_respaldo(nombre):
    """Pasa el archivo actual a nombre.copia antes de escribir el nuevo."""
    copia = nombre + ".copia"
    return (
        "import os\n"
        "try:\n"
        "    os.remove({copia!r})\n"
        "except OSError:\n"
        "    pass\n"
        "try:\n"
        "    os.rename({nombre!r}, {copia!r})\n"
        "except OSError:\n"
        "    pass\n"
    ).format(copia=copia, nombre=nombre)


def orden_de_canje(nombres=None):
    if not nombres:
        nombres = ["main.py"]
    nota = "\n".join(nombres) + "\n"
    return (
        "import os\n"
        "def ren(a, b):\n"
        "    try:\n"
        "        os.remove(b)\n"
        "    except OSError:\n"
        "        pass\n"
        "    os.rename(a, b)\n"
        "try:\n"
        "    ren('main.py', 'main.py.copia')\n"
        "except OSError:\n"
        "    pass\n"
        "ren('main.py.nuevo', 'main.py')\n"
        "f=open('actualizacion.pendiente','w')\n"
        "f.write({nota})\n"
        "f.close()\n"
        "import machine\n"
        "machine.reset()\n"
    ).format(nota=repr(nota))


def leer_manifiesto(ruta):
    nombres = []
    with open(ruta, encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.split("#", 1)[0].strip()
            if linea:
                nombres.append(linea)
    return nombres


def orden_de_copia(nombres):
    """Módulos y boot.py primero. main.py se queda para el canje."""
    directos = []
    tiene_main = False
    for nombre in nombres:
        if nombre == "main.py":
            tiene_main = True
        else:
            directos.append(nombre)
    if not tiene_main:
        raise ValueError("falta main.py")
    return directos, "main.py.nuevo"


def carpeta_firmware(aqui):
    return os.path.normpath(os.path.join(os.path.dirname(aqui), "..", "firmware"))
