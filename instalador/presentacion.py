# DisparaTimer — textos y barras del instalador del Mac.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Cabecera y barras de progreso para la ventana del Terminal."""

import sys

RESET = "\033[0m"
ROJO = "\033[1;31m"
CREMA = "\033[97m"
SUAVE = "\033[0;37m"
ANCHO_CAJA = 48
ANCHO_BARRA = 16


def _visible(texto, ancho):
    if len(texto) > ancho:
        texto = texto[:ancho]
    return texto + " " * (ancho - len(texto))


def cabecera(version):
    """Caja de «actualización de software» y los pasos, en español."""
    interior = ANCHO_CAJA - 2
    linea_arriba = ROJO + "┏" + "━" * interior + "┓" + RESET
    linea_abajo = ROJO + "┗" + "━" * interior + "┛" + RESET
    vacia = ROJO + "┃" + RESET + " " * interior + ROJO + "┃" + RESET

    def fila(texto, color=CREMA):
        return (
            ROJO + "┃" + RESET + color + _visible("  " + texto, interior) + RESET
            + ROJO + "┃" + RESET
        )

    version = version or ""
    lineas = [
        "",
        linea_arriba,
        fila("Actualización de software · DisparaTimer", ROJO),
        vacia,
        fila("Versión a instalar: " + version, CREMA),
        linea_abajo,
        "",
        SUAVE + "Qué voy a hacer:" + RESET,
        "  1. Compruebo si la placa ya tiene el sistema.",
        "  2. Instalo MicroPython solo si hace falta.",
        "  3. Copio el programa a la placa.",
        "  4. Te digo cuándo puedes desenchufar.",
        "",
    ]
    return "\n".join(lineas)


def barra(hecho, total, etiqueta="", ancho=None):
    """Devuelve «[████░░░░] 50 % · dt_pagina.py»."""
    if ancho is None:
        ancho = ANCHO_BARRA
    try:
        hecho = float(hecho)
        total = float(total)
    except (TypeError, ValueError):
        hecho, total = 0.0, 1.0
    if total <= 0:
        total = 1.0
    if hecho < 0:
        hecho = 0.0
    if hecho > total:
        hecho = total
    porcentaje = int((100.0 * hecho) / total + 0.5)
    if porcentaje > 100:
        porcentaje = 100
    llenos = int((ancho * hecho) / total + 0.5)
    if llenos > ancho:
        llenos = ancho
    if hecho >= total:
        llenos = ancho
        porcentaje = 100
    texto = "[" + "█" * llenos + "░" * (ancho - llenos) + "] "
    texto += str(porcentaje) + " %"
    if etiqueta:
        texto += " · " + etiqueta
    return texto


def mostrar_barra(hecho, total, etiqueta="", destino=None, terminar=False):
    """Actualiza la misma línea. Al terminar, salta de línea."""
    if destino is None:
        destino = sys.stdout
    linea = barra(hecho, total, etiqueta)
    destino.write("\r" + linea + "    ")
    destino.flush()
    if terminar or hecho >= total:
        destino.write("\n")
        destino.flush()
    global _linea_abierta
    _linea_abierta = not (terminar or hecho >= total)
    return linea


_linea_abierta = False


def cerrar_linea(destino=None):
    """Si la barra se quedó a medias en su línea, salta de línea."""
    global _linea_abierta
    if not _linea_abierta:
        return
    if destino is None:
        destino = sys.stdout
    destino.write("\n")
    destino.flush()
    _linea_abierta = False
