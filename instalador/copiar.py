# DisparaTimer — órdenes para copiar archivos a MicroPython.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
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

# Solo lee config.json. No lo escribe.
ORDEN_LEER_CONFIG = (
    "import ubinascii\n"
    "t=b''\n"
    "try:\n"
    "    f=open('config.json','rb')\n"
    "    t=f.read()\n"
    "    f.close()\n"
    "except Exception:\n"
    "    t=b''\n"
    "print('CFG|'+ubinascii.b2a_base64(t).decode().strip())\n"
)


# Un trozo grande: un archivo de 16 KB cabe de una vez en el REPL en bruto.
# El valor viejo (192) hacía cientos de viajes por el cable y alargaba minutos.
TAMANO_TROZO = 16384


def trozos(nombre, contenido, tamano=None, con_perro=True):
    """Órdenes para escribir un archivo. El perro se atiende en el mismo viaje."""
    if tamano is None:
        tamano = TAMANO_TROZO
    if not isinstance(contenido, (bytes, bytearray)) or not contenido:
        raise ValueError("vacio")
    ordenes = []
    primero = True
    inicio = 0
    cabeza = orden_perro() if con_perro else ""
    while inicio < len(contenido):
        parte = bytes(contenido[inicio : inicio + tamano])
        inicio += tamano
        codigo = base64.b64encode(parte).decode("ascii")
        modo = "wb" if primero else "ab"
        primero = False
        cola = ""
        if inicio >= len(contenido):
            cola = "print('TAM|' + str({0}))\n".format(len(contenido))
        ordenes.append(
            cabeza
            + "import ubinascii\n"
            "f=open({0!r},{1!r})\n"
            "f.write(ubinascii.a2b_base64({2!r}))\n"
            "f.close()\n".format(nombre, modo, codigo)
            + cola
        )
        # El perro solo hace falta al empezar cada viaje.
        cabeza = orden_perro() if con_perro else ""
    return ordenes


def orden_sha(nombre):
    """Pide a la placa el SHA-256 de un archivo, o SHA| si no está."""
    return (
        "h=''\n"
        "try:\n"
        "    import hashlib as _h\n"
        "    x=_h.sha256()\n"
        "    f=open({0!r},'rb')\n"
        "    b=f.read(1024)\n"
        "    while b:\n"
        "        x.update(b)\n"
        "        b=f.read(1024)\n"
        "    f.close()\n"
        "    import ubinascii\n"
        "    h=ubinascii.hexlify(x.digest()).decode()\n"
        "except Exception:\n"
        "    h=''\n"
        "print('SHA|'+h)\n"
    ).format(nombre)


def sha_de_respuesta(texto):
    for linea in (texto or "").splitlines():
        if linea.startswith("SHA|"):
            return linea.split("|", 1)[1].strip().lower()
    return ""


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


SUFIJO_NUEVO = ".nuevo"
SUFIJO_APARTE = ".aparte"
ARCHIVO_BANDERA = "instalador.aqui"


def nombre_nuevo(nombre):
    return nombre + SUFIJO_NUEVO


def orden_perro():
    """Apaga el perro guardián si el programa viejo lo dejó en marcha.

    No crea un WDT nuevo: machine.WDT() lo volvería a encender.
    En RP2040 el registro de control está en 0x40058000 y en RP2350
    en 0x400d8000; el bit 30 (0x40000000) es ENABLE. Al limpiarlo el
    contador queda parado. Además se recarga el contador al máximo
    por si el bit no se dejara limpiar.
    """
    return (
        "import machine,sys\n"
        "b=0x40058000\n"
        "try:\n"
        "    if '2350' in sys.implementation._machine:\n"
        "        b=0x400d8000\n"
        "except Exception:\n"
        "    pass\n"
        "try:\n"
        "    c=machine.mem32[b]\n"
        "    if c&0x40000000:\n"
        "        machine.mem32[b]=c&~0x40000000\n"
        "    machine.mem32[b+4]=0xffffff\n"
        "    print('PERRO|' + ('apagado' if not (machine.mem32[b]&0x40000000) else 'sigue'))\n"
        "except Exception as e:\n"
        "    print('PERRO|nose')\n"
    )


def orden_aparcar_main():
    """Aparta main.py (y su copia y la nota pendiente) para que un reinicio
    no vuelva a lanzar el programa viejo, que enciende el perro guardián.

    boot.py devuelve main.py.copia si falta main.py, y si hay nota
    pendiente cuenta intentos. Por eso se apartan los tres con el sufijo
    .aparte, que boot.py no reconoce.
    """
    return (
        "import os\n"
        "def mv(a,b):\n"
        "    try:\n"
        "        os.remove(b)\n"
        "    except OSError:\n"
        "        pass\n"
        "    try:\n"
        "        os.rename(a,b)\n"
        "    except OSError:\n"
        "        pass\n"
        "try:\n"
        "    os.stat('main.py')\n"
        "    mv('main.py','main.py.aparte')\n"
        "except OSError:\n"
        "    pass\n"
        "try:\n"
        "    os.stat('main.py.copia')\n"
        "    mv('main.py.copia','main.py.copia.aparte')\n"
        "except OSError:\n"
        "    pass\n"
        "try:\n"
        "    os.stat('actualizacion.pendiente')\n"
        "    mv('actualizacion.pendiente','actualizacion.pendiente.aparte')\n"
        "except OSError:\n"
        "    pass\n"
        "f=open('instalador.aqui','w')\n"
        "f.write('1')\n"
        "f.close()\n"
        "print('APARCADO')\n"
    )


def orden_canje_todos(nombres):
    """Pone en su sitio todos los .nuevo de golpe y reinicia la placa.

    Antes guarda el archivo que estaba en uso como .copia y deja la nota
    actualizacion.pendiente, para que boot.py pueda volver atrás si el
    programa nuevo no arranca.
    """
    orden = [n for n in nombres if n != "main.py"]
    if "main.py" in nombres:
        orden.append("main.py")
    lista = repr(orden)
    return (
        "import os\n"
        "ns={lista}\n"
        "def ex(n):\n"
        "    try:\n"
        "        os.stat(n)\n"
        "        return True\n"
        "    except OSError:\n"
        "        return False\n"
        "def rm(n):\n"
        "    try:\n"
        "        os.remove(n)\n"
        "    except OSError:\n"
        "        pass\n"
        "if ns:\n"
        "    f=open('actualizacion.pendiente','w')\n"
        "    f.write('\\n'.join(ns)+'\\n')\n"
        "    f.close()\n"
        "    rm('intentos.arranque')\n"
        "rm('instalador.aqui')\n"
        "for n in ns:\n"
        "    if ex(n+'.nuevo'):\n"
        "        if ex(n):\n"
        "            rm(n+'.copia')\n"
        "            os.rename(n,n+'.copia')\n"
        "        elif n=='main.py' and ex('main.py.aparte'):\n"
        "            rm('main.py.copia')\n"
        "            os.rename('main.py.aparte','main.py.copia')\n"
        "        os.rename(n+'.nuevo',n)\n"
        "if ex('main.py.aparte') and not ex('main.py'):\n"
        "    os.rename('main.py.aparte','main.py')\n"
        "for n in ('instalador.aqui','main.py.aparte','main.py.copia.aparte','actualizacion.pendiente.aparte'):\n"
        "    rm(n)\n"
        "import machine\n"
        "machine.reset()\n"
    ).format(lista=lista)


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
