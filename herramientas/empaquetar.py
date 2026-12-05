# DisparaTimer — prepara los archivos de una publicación.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.

import hashlib
import os
import stat
import sys
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRMWARE = os.path.join(RAIZ, "firmware")


def lista_firmware():
    nombres = []
    with open(os.path.join(FIRMWARE, "MANIFEST.txt"), encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.split("#", 1)[0].strip()
            if linea:
                nombres.append(linea)
    return nombres


def info_de_archivo(origen, nombre_en_zip):
    """Prepara la ficha del zip conservando el permiso de ejecución.

    En macOS el doble clic solo abre un .command si el zip dice que es
    ejecutable (sistema Unix y modo 755).
    """
    info = zipfile.ZipInfo(nombre_en_zip)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    permisos = stat.S_IMODE(os.stat(origen).st_mode)
    if nombre_en_zip.endswith(".command") or permisos & 0o111:
        permisos = 0o755
    else:
        permisos = 0o644
    info.external_attr = (stat.S_IFREG | permisos) << 16
    return info


def anadir_al_zip(paquete, origen, nombre_en_zip):
    info = info_de_archivo(origen, nombre_en_zip)
    with open(origen, "rb") as archivo:
        paquete.writestr(info, archivo.read())


def fuentes_puente():
    """Los .py que una placa 1.0.4 todavía sabe bajar. El cable no los copia."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import compilar_mpy

    return [nombre for nombre in compilar_mpy.modulos()]


def _version_publicada():
    ruta = os.path.join(FIRMWARE, "dt_version.py")
    texto = open(ruta, encoding="utf-8").read()
    marca = 'VERSION = "'
    inicio = texto.find(marca)
    if inicio < 0:
        return "0"
    inicio += len(marca)
    fin = texto.find('"', inicio)
    return texto[inicio:fin] or "0"


def _escribir_manifiesto(destino, sumas):
    """Ficha corta para la placa: versión, si es prueba, tamaño y sha256."""
    version = _version_publicada()
    prueba = "1" if ("beta" in version or "-" in version) else "0"
    lineas = [version, prueba]
    con_mpy = set()
    for _digest, nombre in sumas:
        if nombre.endswith(".mpy"):
            con_mpy.add(nombre[:-4])
    for digest, nombre in sumas:
        if nombre in ("boot.py", "MANIFIESTO.txt", "SHA256SUMS.txt"):
            continue
        if nombre.endswith(".zip"):
            continue
        if nombre.endswith(".py") and nombre[:-3] in con_mpy:
            continue
        tam = os.path.getsize(os.path.join(destino, nombre))
        lineas.append("{} {} {}".format(nombre, tam, digest))
    ruta = os.path.join(destino, "MANIFIESTO.txt")
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(lineas) + "\n")


def empaquetar(destino):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import compilar_mpy

    compilar_mpy.compilar()
    os.makedirs(destino, exist_ok=True)
    nombres = lista_firmware()
    puente = fuentes_puente()
    publicados = list(nombres)
    for nombre in puente:
        if nombre not in publicados:
            publicados.append(nombre)
    sumas = []
    for nombre in publicados:
        origen = os.path.join(FIRMWARE, nombre)
        with open(origen, "rb") as archivo:
            contenido = archivo.read()
        with open(os.path.join(destino, nombre), "wb") as salida:
            salida.write(contenido)
        digest = hashlib.sha256(contenido).hexdigest()
        sumas.append((digest, nombre))
    zip_ruta = os.path.join(destino, "firmware.zip")
    with zipfile.ZipFile(zip_ruta, "w", zipfile.ZIP_DEFLATED) as paquete:
        for nombre in publicados:
            anadir_al_zip(paquete, os.path.join(FIRMWARE, nombre), nombre)
    mac_zip = os.path.join(destino, "Instalar-DisparaTimer-mac.zip")
    instalador = os.path.join(RAIZ, "instalador")
    with zipfile.ZipFile(mac_zip, "w", zipfile.ZIP_DEFLATED) as paquete:
        for nombre in os.listdir(instalador):
            origen = os.path.join(instalador, nombre)
            if not os.path.isfile(origen) or nombre == "descargas":
                continue
            anadir_al_zip(paquete, origen, "instalador/" + nombre)
        for nombre in nombres:
            anadir_al_zip(
                paquete,
                os.path.join(FIRMWARE, nombre),
                "firmware/" + nombre,
            )
    lineas = ["{}  {}".format(digest, nombre) for digest, nombre in sumas]
    with open(os.path.join(destino, "SHA256SUMS.txt"), "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(lineas) + "\n")
    _escribir_manifiesto(destino, sumas)
    notas = os.path.join(destino, "NOTAS.md")
    with open(notas, "w", encoding="utf-8") as archivo:
        archivo.write(
            "Firmware DisparaTimer.\n\n"
            "La app con internet descarga estos archivos y los sube a la Pico "
            "por la red del propio temporizador. No subas boot.py por esa vía: "
            "solo se instala por USB.\n\n"
            "Detalle del protocolo: docs/PROTOCOLO.md del repositorio.\n"
            "Licencia: GNU GPL v3.0 únicamente.\n"
            "© 2026 Disparafilm.\n"
            "Basado en el trabajo original de visogonzalez (GPL-3.0).\n"
            "El instalador de Mac está en Instalar-DisparaTimer-mac.zip "
            "y el archivo .command es ejecutable.\n"
        )
    return publicados


if __name__ == "__main__":
    ruta = os.path.join(RAIZ, "dist")
    creados = empaquetar(ruta)
    print("Empaquetados", len(creados), "archivos en", ruta)
