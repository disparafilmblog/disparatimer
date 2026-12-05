# DisparaTimer — compila los módulos a .mpy.
# © 2026 Disparafilm
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.

"""Genera los .mpy. No se escriben a mano.

Versión: MicroPython 1.29.0, la del .uf2 de respaldo del instalador
(RPI_PICO_W-20260824-v1.29.0.uf2 y RPI_PICO2_W-20260824-v1.29.0.uf2).
El instalador, si hay internet, puede bajar un MicroPython más nuevo.
Un .mpy de otra versión no carga. Si cambia ese .uf2, hay que cambiar
VERSION_MPY de aquí.

boot.py y main.py se quedan en texto. main.py solo importa el programa.
"""

import os
import shutil
import subprocess
import sys

VERSION_MPY = "1.29.0"
ETIQUETA = "v" + VERSION_MPY
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRMWARE = os.path.join(RAIZ, "firmware")
CACHE = os.path.join(RAIZ, "herramientas", ".cache")
_BINARIO = "mpy-cross.exe" if sys.platform == "win32" else "mpy-cross"
CRUZ = os.path.join(CACHE, "mpy-cross-" + VERSION_MPY + (".exe" if sys.platform == "win32" else ""))


def _cruz():
    if os.path.isfile(CRUZ) and os.access(CRUZ, os.X_OK):
        return CRUZ
    os.makedirs(CACHE, exist_ok=True)
    fuentes = os.path.join(CACHE, "micropython-" + VERSION_MPY)
    if not os.path.isdir(fuentes):
        subprocess.check_call(
            [
                "git",
                "clone",
                "--depth",
                "1",
                "--branch",
                ETIQUETA,
                "https://github.com/micropython/micropython.git",
                fuentes,
            ]
        )
    subprocess.check_call(["make", "-C", os.path.join(fuentes, "mpy-cross"), "-j"])
    origen = os.path.join(fuentes, "mpy-cross", "build", _BINARIO)
    shutil.copy2(origen, CRUZ)
    os.chmod(CRUZ, 0o755)
    return CRUZ


def modulos():
    nombres = []
    for nombre in sorted(os.listdir(FIRMWARE)):
        if nombre.startswith("dt_") and nombre.endswith(".py"):
            nombres.append(nombre)
    return nombres


def compilar():
    cruz = _cruz()
    hechos = []
    for nombre in modulos():
        origen = os.path.join(FIRMWARE, nombre)
        destino = os.path.join(FIRMWARE, nombre[:-3] + ".mpy")
        subprocess.check_call([cruz, "-o", destino, origen])
        hechos.append(os.path.basename(destino))
    return hechos


if __name__ == "__main__":
    lista = compilar()
    print("MicroPython", VERSION_MPY)
    for nombre in lista:
        py = os.path.join(FIRMWARE, nombre[:-4] + ".py")
        mpy = os.path.join(FIRMWARE, nombre)
        print(nombre, os.path.getsize(py), os.path.getsize(mpy))
    print("Compilados", len(lista))
