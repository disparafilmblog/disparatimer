# DisparaTimer — la publicación y el programa deben llevar el mismo número.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.

import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def version_del_programa():
    ruta = os.path.join(RAIZ, "firmware", "dt_version.py")
    texto = open(ruta, encoding="utf-8").read()
    encontrada = re.search(r'^VERSION = "([^"]+)"', texto, re.M)
    if not encontrada:
        raise SystemExit("No encuentro VERSION en dt_version.py")
    return encontrada.group(1)


def main():
    pedida = os.environ.get("VERSION_PEDIDA", "").strip()
    if pedida.startswith("v"):
        pedida = pedida[1:]
    real = version_del_programa()
    if not pedida:
        print(real)
        return 0
    if pedida != real:
        print("Pediste", pedida, "pero el programa dice", real)
        print("Cambia VERSION en firmware/dt_version.py y vuelve a publicar.")
        return 1
    print(real)
    return 0


if __name__ == "__main__":
    sys.exit(main())
