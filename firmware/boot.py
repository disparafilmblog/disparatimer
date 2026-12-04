# DisparaTimer — lo primero que ejecuta la Pico, antes del programa.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
#
# Este programa es software libre: puedes redistribuirlo y/o modificarlo
# bajo los términos de la Licencia Pública General de GNU, versión 3
# (GNU GPL v3.0 únicamente), publicada por la Free Software Foundation.
# Este programa se distribuye SIN NINGUNA GARANTÍA, ni siquiera la
# garantía implícita de COMERCIABILIDAD o IDONEIDAD PARA UN PROPÓSITO
# PARTICULAR. Consulta el archivo LICENSE.
#
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.
#
# Este archivo no se actualiza por Wi-Fi. Si el programa nuevo no
# arranca, este archivo devuelve la copia anterior.

"""Arranque seguro.

No importa el resto del programa: si esos archivos estuvieran dañados,
aquí todavía se puede volver atrás. GP4 y GP5 no se tocan.
"""

import sys

ARCHIVO_PENDIENTE = "actualizacion.pendiente"
ARCHIVO_INTENTOS = "intentos.arranque"
UMBRAL_INTENTOS = 2
PIN_AMPLIADORA = 16
PIN_SEGURIDAD = 17
PIN_FABRICA = 22


def _leer_lista(fs):
    if not fs.existe(ARCHIVO_PENDIENTE):
        return []
    try:
        texto = fs.leer(ARCHIVO_PENDIENTE).decode("utf-8", "replace")
    except Exception:
        return []
    nombres = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if linea and linea not in nombres:
            nombres.append(linea)
    return nombres


def _falta_alguno(fs, nombres):
    for nombre in nombres:
        if not fs.existe(nombre):
            return True
    return False


def _restaurar(fs, nombres):
    hecho = False
    for nombre in nombres:
        copia = nombre + ".copia"
        if fs.existe(copia):
            if fs.existe(nombre):
                fs.borrar(nombre)
            fs.renombrar(copia, nombre)
            hecho = True
    fs.borrar(ARCHIVO_PENDIENTE)
    fs.borrar(ARCHIVO_INTENTOS)
    return hecho


def _intentos(fs):
    if not fs.existe(ARCHIVO_INTENTOS):
        return 0
    try:
        return int(fs.leer(ARCHIVO_INTENTOS).decode().strip() or "0")
    except Exception:
        return 0


def _reparar_sueltas(fs):
    """Si un archivo desapareció a medias y queda su copia, la devuelve."""
    listar = getattr(fs, "listar", None)
    if listar is None:
        return False
    hecho = False
    for nombre in list(listar()):
        if not nombre.endswith(".copia"):
            continue
        base = nombre[: -len(".copia")]
        if base and not fs.existe(base):
            fs.renombrar(nombre, base)
            hecho = True
    return hecho


def revisar_actualizacion(fs):
    """Devuelve 'seguir' o 'reiniciar'.

    Si el programa nuevo no confirma el arranque, a la tercera vez
    se recuperan las copias. Si falta un archivo a medias, se
    recuperan enseguida.
    """
    if not fs.existe(ARCHIVO_PENDIENTE):
        if _reparar_sueltas(fs):
            return "reiniciar"
        if not fs.existe("main.py") and fs.existe("main.py.copia"):
            fs.renombrar("main.py.copia", "main.py")
            return "reiniciar"
        return "seguir"
    nombres = _leer_lista(fs)
    if not fs.existe("main.py") or _falta_alguno(fs, nombres):
        _restaurar(fs, nombres or ["main.py"])
        return "reiniciar"
    intentos = _intentos(fs) + 1
    fs.escribir(ARCHIVO_INTENTOS, str(intentos).encode("utf-8"))
    if intentos > UMBRAL_INTENTOS:
        _restaurar(fs, nombres)
        return "reiniciar"
    return "seguir"


def puente_fabrica(leer, esperar):
    """True si GP22 está unido a GND al encender."""
    if leer() != 0:
        return False
    esperar(40)
    if leer() != 0:
        return False
    esperar(40)
    return leer() == 0


def _disco_real():
    import os

    class _Fs(object):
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
            with open(nombre, "wb") as archivo:
                archivo.write(contenido)

        def borrar(self, nombre):
            try:
                os.remove(nombre)
            except OSError:
                return False
            return True

        def renombrar(self, origen, destino):
            try:
                os.remove(destino)
            except OSError:
                pass
            os.rename(origen, destino)

    return _Fs()


def _parpadear(led, esperar):
    if led is None:
        return
    n = 0
    while n < 6:
        if n % 2 == 0:
            led.on()
        else:
            led.off()
        esperar(120)
        n += 1
    led.on()


PAIS_WIFI = "XX"


def _poner_pais(modulo):
    if modulo is None:
        return
    funcion = getattr(modulo, "country", None)
    if funcion is None:
        return
    try:
        funcion(PAIS_WIFI)
    except Exception:
        pass


def fijar_pais(rp2=None, network=None):
    """Canales 12 y 13. El país va antes de la primera WLAN.

    Ponerlo con la radio ya encendida no cambia los canales. Si la
    radio ya estaba encendida, se apaga y se vuelve a encender.
    """
    if rp2 is None and network is None:
        try:
            import rp2
        except Exception:
            rp2 = None
        try:
            import network
        except Exception:
            network = None
    _poner_pais(rp2)
    _poner_pais(network)
    if network is None or not hasattr(network, "WLAN"):
        return
    modos = []
    for nombre in ("STA_IF", "AP_IF"):
        modo = getattr(network, nombre, None)
        if modo is not None and modo not in modos:
            modos.append(modo)
    for modo in modos:
        try:
            radio = network.WLAN(modo)
        except Exception:
            continue
        try:
            encendida = bool(radio.active())
        except Exception:
            encendida = False
        if not encendida:
            continue
        try:
            radio.active(False)
        except Exception:
            pass
        apagar = getattr(radio, "deinit", None)
        if apagar is not None:
            try:
                apagar()
            except Exception:
                pass
        _poner_pais(rp2)
        _poner_pais(network)
        try:
            radio.active(True)
        except Exception:
            pass


def arranque_placa():
    from machine import Pin
    import time

    Pin(PIN_AMPLIADORA, Pin.OUT).off()
    Pin(PIN_SEGURIDAD, Pin.OUT).on()
    led = None
    try:
        led = Pin("LED", Pin.OUT)
        led.on()
    except Exception:
        led = None

    def esperar(ms):
        time.sleep_ms(ms)

    try:
        puente = Pin(PIN_FABRICA, Pin.IN, Pin.PULL_UP)

        def leer():
            return puente.value()

        if puente_fabrica(leer, esperar):
            _parpadear(led, esperar)
            try:
                import os
                os.remove("config.json")
            except OSError:
                pass
    except Exception:
        Pin(PIN_AMPLIADORA, Pin.OUT).off()
        Pin(PIN_SEGURIDAD, Pin.OUT).on()

    try:
        if revisar_actualizacion(_disco_real()) == "reiniciar":
            import machine
            machine.reset()
    except Exception:
        Pin(PIN_AMPLIADORA, Pin.OUT).off()
        Pin(PIN_SEGURIDAD, Pin.OUT).on()


try:
    fijar_pais()
except Exception:
    pass

if sys.platform == "rp2":
    arranque_placa()
