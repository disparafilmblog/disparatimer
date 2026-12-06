# DisparaTimer — construye el instalador compartido con PyInstaller.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.

"""Uso: python construir.py [carpeta_salida]

- Windows: un solo archivo Instalar-DisparaTimer-Windows.exe
- Linux:   un solo archivo Instalar-DisparaTimer-Linux
- macOS:   Instalar-DisparaTimer-macOS.zip con Instalar DisparaTimer.app
"""

import os
import shutil
import stat
import subprocess
import sys
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
INSTALADOR = os.path.dirname(AQUI)
RAIZ = os.path.dirname(INSTALADOR)
NOMBRE_APP = "Instalar DisparaTimer"


def sistema():
    if sys.platform == "darwin":
        return "macOS"
    if sys.platform.startswith("win"):
        return "Windows"
    return "Linux"


def construir(salida):
    so = sistema()
    trabajo = os.path.join(AQUI, "construccion")
    shutil.rmtree(trabajo, ignore_errors=True)
    os.makedirs(salida, exist_ok=True)
    sep = ";" if so == "Windows" else ":"
    orden = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--windowed",
        "--name", NOMBRE_APP,
        "--distpath", os.path.join(trabajo, "dist"),
        "--workpath", os.path.join(trabajo, "build"),
        "--specpath", trabajo,
        "--paths", INSTALADOR,
        "--paths", AQUI,
        "--add-data", os.path.join(AQUI, "recursos") + sep + "recursos",
        "--add-data", os.path.join(RAIZ, "firmware", "dt_config.py") + sep + "firmware",
        "--add-data", os.path.join(RAIZ, "firmware", "dt_actualizacion.py") + sep + "firmware",
        "--hidden-import", "serial.tools.list_ports",
        "--hidden-import", "certifi",
        "--collect-data", "certifi",
        "--exclude-module", "numpy",
        "--exclude-module", "PIL",
    ]
    if so != "macOS":
        orden.append("--onefile")
    if so == "Windows":
        orden += ["--icon", os.path.join(AQUI, "recursos", "icono.ico")]
    if so == "macOS":
        orden += ["--icon", os.path.join(AQUI, "recursos", "icono.icns"),
                  "--osx-bundle-identifier", "com.disparafilm.instalardisparatimer",
                  "--target-architecture", "universal2"]
    orden.append(os.path.join(AQUI, "principal.py"))
    subprocess.check_call(orden)
    dist = os.path.join(trabajo, "dist")
    if so == "macOS":
        app = os.path.join(dist, NOMBRE_APP + ".app")
        # Textos de permiso y versión dentro del paquete.
        plist = os.path.join(app, "Contents", "Info.plist")
        _ajustar_plist(plist)
        destino = os.path.join(salida, "Instalar-DisparaTimer-macOS.zip")
        if os.path.exists(destino):
            os.remove(destino)
        subprocess.check_call(["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", app, destino])
    else:
        extension = ".exe" if so == "Windows" else ""
        origen = os.path.join(dist, NOMBRE_APP + extension)
        destino = os.path.join(salida, "Instalar-DisparaTimer-{0}{1}".format(so, extension))
        shutil.copy2(origen, destino)
        os.chmod(destino, os.stat(destino).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print("Creado", destino)
    return destino


def _ajustar_plist(plist):
    try:
        import plistlib

        with open(plist, "rb") as archivo:
            datos = plistlib.load(archivo)
        datos["CFBundleDisplayName"] = NOMBRE_APP
        datos["NSHighResolutionCapable"] = True
        datos["LSApplicationCategoryType"] = "public.app-category.utilities"
        with open(plist, "wb") as archivo:
            plistlib.dump(datos, archivo)
    except Exception as error:
        print("No se pudo ajustar Info.plist:", error)


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "dist-instalador")
    construir(os.path.abspath(destino))
