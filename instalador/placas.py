# DisparaTimer — qué placa es y qué MicroPython le corresponde.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Pico W (chip RP2040) y Pico 2 W (chip RP2350) no comparten el mismo archivo.

En modo de instalación el disco se llama RPI-RP2 o RP2350. No se usa el
archivo RISC-V de la Pico 2 W: el programa está probado en el modo normal.

Al instalar se mira la página oficial y se coge el .uf2 estable más nuevo.
Los datos de abajo son solo el respaldo si esa página no se puede leer.
"""

import hashlib
import re
import struct

# Familia de cada bloque UF2. Medido en los archivos oficiales 1.29.0.
FAMILIA_RP2040 = 0xE48BFF56
FAMILIA_ABSOLUTA = 0xE48BFF57
FAMILIA_RP2350_ARM = 0xE48BFF59
FAMILIA_RP2350_RISCV = 0xE48BFF5A
MAGIA_UF2_0 = 0x0A324655
MAGIA_UF2_1 = 0x9E5D5157
MAGIA_UF2_FIN = 0x0AB16F30

PAGINAS = {
    "picow": "https://micropython.org/download/RPI_PICO_W/",
    "pico2w": "https://micropython.org/download/RPI_PICO2_W/",
}
PREFIJOS = {
    "picow": "RPI_PICO_W-",
    "pico2w": "RPI_PICO2_W-",
}
FAMILIAS_VALIDAS = {
    "picow": {FAMILIA_RP2040},
    "pico2w": {FAMILIA_ABSOLUTA, FAMILIA_RP2350_ARM},
}
FAMILIA_OBLIGATORIA = {
    "picow": FAMILIA_RP2040,
    "pico2w": FAMILIA_RP2350_ARM,
}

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


def clave_de_maquina(maquina):
    """'picow', 'pico2w' o None a partir del texto que dice la placa."""
    texto = (maquina or "").upper()
    if "PICO 2 W" in texto or "PICO2 W" in texto or "PICO2W" in texto:
        return "pico2w"
    if "PICO W" in texto or "PICOW" in texto:
        return "picow"
    return None


def _version_de_nombre(nombre):
    encontrada = re.search(r"-v(\d+)\.(\d+)\.(\d+)\.uf2$", nombre)
    if not encontrada:
        return None
    return tuple(int(parte) for parte in encontrada.groups())


def interpretar_pagina(html, clave):
    """El .uf2 estable más nuevo de la página de descarga.

    No elige los de 'Preview builds', ni los que llevan preview, dirty
    o RISCV en el nombre. None si la página no trae ninguno.
    """
    if clave not in PREFIJOS:
        return None
    texto = html or ""
    corte = re.search(r"Preview builds", texto, re.I)
    if corte:
        texto = texto[:corte.start()]
    prefijo = PREFIJOS[clave]
    mejor = None
    for href in re.findall(r'href="([^"]+\.uf2)"', texto):
        nombre = href.rsplit("/", 1)[-1]
        bajo = nombre.lower()
        if "preview" in bajo or "dirty" in bajo or "riscv" in bajo:
            continue
        if not nombre.startswith(prefijo):
            continue
        version = _version_de_nombre(nombre)
        fecha = re.search(r"-(\d{8})-v", nombre)
        if version is None or not fecha:
            continue
        candidato = (version, fecha.group(1), nombre, href)
        if mejor is None or candidato[:2] > mejor[:2]:
            mejor = candidato
    if mejor is None:
        return None
    version, _fecha, nombre, href = mejor
    if href.startswith("http://") or href.startswith("https://"):
        url = href
    elif href.startswith("/"):
        url = "https://micropython.org" + href
    else:
        url = "https://micropython.org/" + href
    return {
        "clave": clave,
        "nombre": nombre,
        "url": url,
        "version": version,
        "version_texto": ".".join(str(n) for n in version),
        "sha256": "",
        "tamano": 0,
        "respaldo": False,
    }


def ficha_respaldo(clave):
    """MicroPython 1.29.0, con su suma, para cuando no hay internet."""
    datos = PLACAS[clave]
    nombre = datos["url"].rsplit("/", 1)[-1]
    version = _version_de_nombre(nombre) or MICROPYTHON_RECOMENDADO
    return {
        "clave": clave,
        "nombre": nombre,
        "url": datos["url"],
        "version": tuple(version),
        "version_texto": ".".join(str(n) for n in version),
        "sha256": datos["sha256"],
        "tamano": datos["tamano"],
        "respaldo": True,
    }


def ficha_estable(clave, leer_texto):
    """Ficha del estable más nuevo. Si leer_texto falla, la de 1.29.0.

    leer_texto(url) devuelve el HTML de la página. Puede lanzar.
    """
    if clave not in PLACAS:
        raise KeyError(clave)
    try:
        html = leer_texto(PAGINAS[clave])
        if isinstance(html, bytes):
            html = html.decode("utf-8", "replace")
        elegida = interpretar_pagina(html, clave)
        if elegida:
            respaldo = ficha_respaldo(clave)
            if elegida["url"] == respaldo["url"]:
                elegida["sha256"] = respaldo["sha256"]
                elegida["tamano"] = respaldo["tamano"]
            return elegida
    except Exception:
        pass
    return ficha_respaldo(clave)


def _familias_uf2(datos):
    if not datos or len(datos) % 512 != 0:
        return None
    familias = set()
    total = len(datos) // 512
    indice = 0
    while indice < total:
        bloque = datos[indice * 512:(indice + 1) * 512]
        magia0, magia1, _marcas, _dir, carga, _n, _de, familia = struct.unpack_from(
            "<IIIIIIII", bloque, 0
        )
        fin = struct.unpack_from("<I", bloque, 508)[0]
        if magia0 != MAGIA_UF2_0 or magia1 != MAGIA_UF2_1 or fin != MAGIA_UF2_FIN:
            return None
        if carga > 476:
            return None
        familias.add(familia)
        indice += 1
    return familias


def uf2_valido(datos, clave):
    """True si el archivo es un UF2 de esa placa y no es el de RISC-V."""
    if clave not in FAMILIAS_VALIDAS:
        return False
    familias = _familias_uf2(datos)
    if not familias:
        return False
    if FAMILIA_RP2350_RISCV in familias:
        return False
    if not familias <= FAMILIAS_VALIDAS[clave]:
        return False
    return FAMILIA_OBLIGATORIA[clave] in familias


def descarga_valida(datos, ficha):
    """Suma oficial si es el respaldo; si no, estructura UF2 de esa placa."""
    if not datos or not ficha:
        return False
    suma = ficha.get("sha256") or ""
    if suma:
        if ficha.get("tamano") and len(datos) != ficha["tamano"]:
            return False
        return hashlib.sha256(datos).hexdigest() == suma
    return uf2_valido(datos, ficha.get("clave"))
