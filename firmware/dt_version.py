# DisparaTimer — número de versión del firmware.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

VERSION = "1.0.0"
PROTOCOLO = 1


def detectar_chip(maquina):
    texto = (maquina or "").upper()
    if "RP2350" in texto or "PICO 2" in texto:
        return "rp2350"
    if "RP2040" in texto or "PICO" in texto:
        return "rp2040"
    return "desconocido"


def chip_de_esta_placa():
    try:
        import os
        return detectar_chip(os.uname().machine)
    except Exception:
        return "desconocido"
