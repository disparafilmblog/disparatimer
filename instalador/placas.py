# DisparaTimer — qué placa es y qué MicroPython le corresponde.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Pico W (chip RP2040) y Pico 2 W (chip RP2350) no comparten el mismo archivo.

En modo de instalación el disco se llama RPI-RP2 o RP2350. No se usa el
archivo RISC-V de la Pico 2 W: el programa está probado en el modo normal.
"""

PLACAS = {
    "picow": {
        "nombre": "Pico W",
        "chip": "RP2040",
        "volumen": "RPI-RP2",
        "url": "https://micropython.org/resources/firmware/RPI_PICO_W-20260824-v1.29.0.uf2",
        "sha256": "f918c0a082c6daf53e27998b7f990ba5f065db2e298b21a34024532a20786794",
        "tamano": 1811456,
        "minima": (1, 23, 0),
    },
    "pico2w": {
        "nombre": "Pico 2 W",
        "chip": "RP2350",
        "volumen": "RP2350",
        "url": "https://micropython.org/resources/firmware/RPI_PICO2_W-20260824-v1.29.0.uf2",
        "sha256": "c49c7ed93eb7eeaaa78436b17bd4329e5d4ccbaebc1e79503ad75e0a29c4530e",
        "tamano": 1774080,
        "minima": (1, 24, 0),
    },
}

MICROPYTHON_RECOMENDADO = (1, 29, 0)


def clasificar(volumen, info):
    """Devuelve 'picow', 'pico2w' o None."""
    texto = ((volumen or "") + "\n" + (info or "")).upper()
    if "2350" in texto or "PICO 2" in texto or "PICO2" in texto:
        return "pico2w"
    if "2040" in texto or "RPI-RP2" in texto or "RP2" in texto:
        return "picow"
    return None


def version_suficiente(placa, numeros):
    """numeros es (mayor, menor, parche)."""
    if placa not in PLACAS:
        return False
    return tuple(numeros) >= PLACAS[placa]["minima"]
