# DisparaTimer — encontrar la Pico en el ordenador (disco BOOTSEL y puerto serie).
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Busca el disco RPI-RP2 / RP2350 y los puertos serie de MicroPython.

Funciona en macOS, Windows y Linux. Las pruebas pueden cambiar las
carpetas donde se busca con DISPARATIMER_RAICES_DISCOS (separadas por
os.pathsep) y la lista de puertos con un objeto falso.
"""

import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
INSTALADOR = os.path.dirname(AQUI)
if INSTALADOR not in sys.path:
    sys.path.insert(0, INSTALADOR)

import placas  # noqa: E402

VID_RASPBERRY = 0x2E8A


def sistema():
    if sys.platform == "darwin":
        return "mac"
    if sys.platform.startswith("win"):
        return "windows"
    return "linux"


def raices_de_discos():
    """Carpetas donde el sistema monta los discos extraíbles."""
    forzado = os.environ.get("DISPARATIMER_RAICES_DISCOS")
    if forzado:
        return [r for r in forzado.split(os.pathsep) if r]
    so = sistema()
    if so == "mac":
        return ["/Volumes"]
    if so == "windows":
        return _letras_windows()
    raices = []
    usuario = os.environ.get("USER") or os.environ.get("LOGNAME") or ""
    for base in ("/media", "/run/media"):
        if usuario:
            raices.append(os.path.join(base, usuario))
        raices.append(base)
    raices.append("/mnt")
    # Discos montados por el usuario en cualquier otro sitio.
    for punto in _montajes_linux():
        if punto not in raices:
            raices.append(punto)
    return raices


def _letras_windows():
    letras = []
    try:
        import ctypes

        mascara = ctypes.windll.kernel32.GetLogicalDrives()
        for i in range(26):
            if mascara & (1 << i):
                letras.append(chr(ord("A") + i) + ":\\")
    except Exception:
        for letra in "DEFGHIJKLMNOPQRSTUVWXYZ":
            letras.append(letra + ":\\")
    return letras


def _montajes_linux():
    puntos = []
    try:
        with open("/proc/mounts", encoding="utf-8", errors="replace") as archivo:
            for linea in archivo:
                partes = linea.split()
                if len(partes) < 3:
                    continue
                punto = partes[1].replace("\\040", " ")
                tipo = partes[2]
                if tipo in ("vfat", "msdos", "exfat") and punto not in puntos:
                    puntos.append(punto)
    except OSError:
        pass
    return puntos


def _candidatos(raiz, profundidad=2):
    """La raíz y sus subcarpetas hasta dos niveles (p. ej. /media/ana/RPI-RP2)."""
    salida = [raiz]
    if profundidad <= 0:
        return salida
    try:
        nombres = os.listdir(raiz)
    except OSError:
        return salida
    for nombre in nombres:
        ruta = os.path.join(raiz, nombre)
        if os.path.isdir(ruta) and not os.path.islink(ruta):
            salida.extend(_candidatos(ruta, profundidad - 1))
    return salida


def _leer_info(ruta):
    info_ruta = os.path.join(ruta, "INFO_UF2.TXT")
    if not os.path.isfile(info_ruta):
        return None
    try:
        with open(info_ruta, encoding="utf-8", errors="replace") as archivo:
            return archivo.read()
    except OSError:
        return ""


def discos_bootsel():
    """Lista de (clave_placa, ruta, info) de discos en modo instalación."""
    vistos = set()
    encontrados = []
    for raiz in raices_de_discos():
        for ruta in _candidatos(raiz):
            real = os.path.realpath(ruta)
            if real in vistos:
                continue
            info = _leer_info(ruta)
            if info is None:
                continue
            vistos.add(real)
            nombre = os.path.basename(ruta.rstrip("\\/")) or ruta
            clave = placas.clasificar(nombre, info)
            if clave:
                encontrados.append((clave, ruta, info))
    return encontrados


class Puerto(object):
    def __init__(self, ruta, vid=None, pid=None, descripcion=""):
        self.ruta = ruta
        self.vid = vid
        self.pid = pid
        self.descripcion = descripcion or ""

    @property
    def es_raspberry(self):
        return self.vid == VID_RASPBERRY

    def __repr__(self):
        return "Puerto({0!r}, vid={1!r})".format(self.ruta, self.vid)


def puertos_serie():
    """Puertos serie que pueden ser una Pico con MicroPython.

    Si pyserial sabe el fabricante USB, solo se quedan los de Raspberry Pi
    (VID 2E8A). Si no lo sabe, se usan los nombres típicos.
    """
    try:
        from serial.tools import list_ports
    except Exception:
        return _puertos_por_nombre()
    salida = []
    try:
        lista = list(list_ports.comports())
    except Exception:
        return _puertos_por_nombre()
    con_vid = False
    for p in lista:
        if p.vid is not None:
            con_vid = True
        if p.vid == VID_RASPBERRY:
            salida.append(Puerto(p.device, p.vid, p.pid, p.description))
    if salida or con_vid:
        salida.sort(key=lambda x: x.ruta)
        return salida
    return _puertos_por_nombre()


def _puertos_por_nombre():
    salida = []
    so = sistema()
    if so == "windows":
        try:
            from serial.tools import list_ports

            for p in list_ports.comports():
                salida.append(Puerto(p.device, p.vid, p.pid, p.description))
        except Exception:
            pass
        return salida
    carpeta = "/dev"
    try:
        nombres = os.listdir(carpeta)
    except OSError:
        return salida
    for nombre in nombres:
        if so == "mac" and nombre.startswith("cu.usbmodem"):
            salida.append(Puerto(os.path.join(carpeta, nombre)))
        elif so == "linux" and nombre.startswith("ttyACM"):
            salida.append(Puerto(os.path.join(carpeta, nombre)))
    salida.sort(key=lambda x: x.ruta)
    return salida


def carpeta_cache():
    """Carpeta donde se guardan las descargas, propia de cada sistema."""
    so = sistema()
    if so == "windows":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "DisparaTimer", "descargas")
    if so == "mac":
        return os.path.join(os.path.expanduser("~"), "Library", "Caches", "DisparaTimer")
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "disparatimer")
