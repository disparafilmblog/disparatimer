# DisparaTimer — descargar MicroPython y la última versión publicada.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Descargas comprobadas.

- MicroPython: el .uf2 estable más nuevo de micropython.org para la placa.
  Se comprueba que sea un UF2 de ese chip y no el RISC-V. Si la página
  no responde, se usa el 1.29.0 guardado en instalador/placas.py y su suma.
- DisparaTimer: la última publicación de GitHub (releases/latest), con
  firmware.zip comprobado archivo a archivo contra SHA256SUMS.txt.

La versión se averigua por la redirección de
https://github.com/<repo>/releases/latest hacia /releases/tag/vX.Y.Z,
sin usar la API (que tiene un límite de consultas por hora).
"""

import hashlib
import io
import json
import os
import re
import ssl
import urllib.error
import urllib.request
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
INSTALADOR = os.path.dirname(AQUI)
import sys  # noqa: E402

if INSTALADOR not in sys.path:
    sys.path.insert(0, INSTALADOR)

import placas  # noqa: E402

REPOSITORIO = "disparafilmblog/disparatimer"
URL_ULTIMA = "https://github.com/" + REPOSITORIO + "/releases/latest"
URL_DESCARGA = "https://github.com/" + REPOSITORIO + "/releases/download/{etiqueta}/{archivo}"
URL_API = "https://api.github.com/repos/" + REPOSITORIO + "/releases/latest"
TIEMPO_RED_S = 30
AGENTE = "DisparaTimer-Instalador"


class ErrorInternet(Exception):
    """No se pudo llegar a internet."""


class ErrorDescargaDanada(Exception):
    """Lo descargado no coincide con la suma oficial."""


class ErrorDiscoLleno(Exception):
    pass


def _contexto_ssl():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        try:
            return ssl.create_default_context()
        except Exception:
            return None


def abrir_url(url, metodo="GET"):
    peticion = urllib.request.Request(url, headers={"User-Agent": AGENTE}, method=metodo)
    try:
        return urllib.request.urlopen(peticion, timeout=TIEMPO_RED_S, context=_contexto_ssl())
    except urllib.error.HTTPError:
        raise
    except Exception as error:
        raise ErrorInternet(str(error))


def descargar_bytes(url, progreso=None):
    try:
        with abrir_url(url) as respuesta:
            total = respuesta.headers.get("Content-Length")
            try:
                total = int(total) if total else 0
            except ValueError:
                total = 0
            trozos = []
            hecho = 0
            while True:
                parte = respuesta.read(65536)
                if not parte:
                    break
                trozos.append(parte)
                hecho += len(parte)
                if progreso:
                    progreso(hecho, total)
            return b"".join(trozos)
    except urllib.error.HTTPError as error:
        raise ErrorInternet("HTTP {0}".format(error.code))


def sha256(datos):
    return hashlib.sha256(datos).hexdigest()


def _guardar(ruta, datos):
    try:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        temporal = ruta + ".parcial"
        with open(temporal, "wb") as archivo:
            archivo.write(datos)
        os.replace(temporal, ruta)
    except OSError as error:
        if getattr(error, "errno", None) == 28:
            raise ErrorDiscoLleno(str(error))
        raise


def _leer_si_existe(ruta):
    try:
        with open(ruta, "rb") as archivo:
            return archivo.read()
    except OSError:
        return None


# ---------------------------------------------------------------- MicroPython

_FICHAS = {}


def ficha_micropython(clave):
    """Ficha del estable más nuevo, recordada durante esta ejecución."""
    clave = clave or "picow"
    if clave not in _FICHAS:
        def leer(url):
            return descargar_bytes(url).decode("utf-8", "replace")

        _FICHAS[clave] = placas.ficha_estable(clave, leer)
    return _FICHAS[clave]


def version_estable(clave):
    """Tupla (mayor, menor, parche) contra la que se compara la placa."""
    return tuple(ficha_micropython(clave)["version"])


def micropython(clave, cache, progreso=None):
    """Devuelve los bytes del UF2 de MicroPython para la placa, comprobados."""
    ficha = ficha_micropython(clave)
    destino = os.path.join(cache, ficha["nombre"])
    guardado = _leer_si_existe(destino)
    if guardado is not None and placas.descarga_valida(guardado, ficha):
        if progreso:
            progreso(len(guardado), len(guardado))
        return guardado
    datos = descargar_bytes(ficha["url"], progreso)
    if not placas.descarga_valida(datos, ficha):
        raise ErrorDescargaDanada(os.path.basename(destino))
    _guardar(destino, datos)
    return datos


# ------------------------------------------------------------ Publicación

def etiqueta_ultima():
    """'v1.0.2'. Primero por redirección, luego por la API.

    Si la red o el certificado fallan, se conserva ese error. No se
    cambia por «no se sabe la última versión».
    """
    fallo = None
    try:
        with abrir_url(URL_ULTIMA) as respuesta:
            final = respuesta.geturl()
        encontrada = re.search(r"/releases/tag/([^/?#]+)", final or "")
        if encontrada:
            return encontrada.group(1)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ErrorInternet("sin publicaciones")
    except ErrorInternet as error:
        fallo = error
    try:
        datos = json.loads(descargar_bytes(URL_API).decode("utf-8", "replace"))
        etiqueta = str(datos.get("tag_name") or "")
        if etiqueta:
            return etiqueta
    except ErrorInternet as error:
        if fallo is None:
            fallo = error
    except ValueError:
        pass
    if fallo is not None:
        raise fallo
    raise ErrorInternet("no se sabe la última versión")


def version_de_etiqueta(etiqueta):
    etiqueta = (etiqueta or "").strip()
    if etiqueta[:1] in ("v", "V"):
        etiqueta = etiqueta[1:]
    return etiqueta


def _modulo_firmware(nombre):
    """Carga dt_config o dt_actualizacion del firmware, también dentro del .app."""
    import importlib.util

    bases = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bases.append(os.path.join(meipass, "firmware"))
    bases.append(os.path.join(os.path.dirname(AQUI), "..", "firmware"))
    ruta = None
    for base in bases:
        candidato = os.path.join(base, nombre + ".py")
        if os.path.isfile(candidato):
            ruta = candidato
            break
    if ruta is None:
        raise ImportError(nombre)
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _version_a_numeros(texto):
    return _modulo_firmware("dt_actualizacion").version_a_numeros(texto)


def ya_esta(en_placa, publicada):
    """True si la placa tiene esa versión o una más nueva. Una beta va antes."""
    placa = _version_a_numeros(en_placa)
    ultima = _version_a_numeros(publicada)
    if placa is None or ultima is None:
        return False
    return placa >= ultima


def red_de_fabrica():
    """Nombre y clave de una placa nueva, los del firmware."""
    config = _modulo_firmware("dt_config")
    fabrica = config.fabrica()
    return fabrica["nombre_red"], fabrica["clave_red"]


def red_mostrada(crudo):
    """Nombre de la red y clave que usará la placa. No escribe nada."""
    config = _modulo_firmware("dt_config")
    fabrica = config.fabrica()
    if not crudo:
        return fabrica["nombre_red"], fabrica["clave_red"]
    try:
        if isinstance(crudo, bytes):
            datos = json.loads(crudo.decode("utf-8", "replace"))
        else:
            datos = json.loads(crudo)
    except (ValueError, TypeError):
        return fabrica["nombre_red"], fabrica["clave_red"]
    if not isinstance(datos, dict):
        return fabrica["nombre_red"], fabrica["clave_red"]
    ajustes = dict(datos)
    if not (ajustes.get("nombre_red") or "").strip():
        config.preparar_arranque(ajustes)
    nombre = (ajustes.get("nombre_red") or "").strip() or fabrica["nombre_red"]
    clave = ajustes.get("clave_red")
    if not isinstance(clave, str) or clave == "":
        clave = fabrica["clave_red"]
    return nombre, clave


def leer_sumas(texto):
    """SHA256SUMS.txt -> {nombre: sha}."""
    sumas = {}
    for linea in (texto or "").splitlines():
        partes = linea.split()
        if len(partes) >= 2 and len(partes[0]) == 64:
            nombre = partes[-1].lstrip("*")
            sumas[nombre] = partes[0].lower()
    return sumas


def firmware_publicado(cache, progreso=None):
    """Devuelve (version, {nombre: bytes}) de la última publicación, comprobado."""
    etiqueta = etiqueta_ultima()
    version = version_de_etiqueta(etiqueta)
    carpeta = os.path.join(cache, "publicacion-" + version)
    sumas_guardadas = _leer_si_existe(os.path.join(carpeta, "SHA256SUMS.txt"))
    zip_guardado = _leer_si_existe(os.path.join(carpeta, "firmware.zip"))
    if sumas_guardadas is not None and zip_guardado is not None:
        try:
            archivos = comprobar_firmware(zip_guardado, sumas_guardadas.decode("utf-8", "replace"))
            if progreso:
                progreso(1, 1)
            return version, archivos
        except ErrorDescargaDanada:
            pass
    base = URL_DESCARGA.format(etiqueta=etiqueta, archivo="{archivo}")
    sumas = descargar_bytes(base.format(archivo="SHA256SUMS.txt"))
    paquete = descargar_bytes(base.format(archivo="firmware.zip"), progreso)
    archivos = comprobar_firmware(paquete, sumas.decode("utf-8", "replace"))
    _guardar(os.path.join(carpeta, "SHA256SUMS.txt"), sumas)
    _guardar(os.path.join(carpeta, "firmware.zip"), paquete)
    return version, archivos


def comprobar_firmware(paquete, texto_sumas):
    """Abre firmware.zip y comprueba cada archivo con SHA256SUMS.txt.

    Tienen que estar todos los archivos de la lista de sumas (salvo los
    zips y el propio SHA256SUMS) y coincidir su suma.
    """
    sumas = leer_sumas(texto_sumas)
    esperados = [
        n for n in sumas
        if not n.lower().endswith(".zip") and n != "SHA256SUMS.txt"
    ]
    if not esperados or "main.py" not in esperados or "boot.py" not in esperados:
        raise ErrorDescargaDanada("SHA256SUMS.txt")
    try:
        z = zipfile.ZipFile(io.BytesIO(paquete))
    except zipfile.BadZipFile:
        raise ErrorDescargaDanada("firmware.zip")
    archivos = {}
    with z:
        for info in z.infolist():
            nombre = os.path.basename(info.filename)
            if not nombre or info.is_dir():
                continue
            if "/" in info.filename.strip("/") and not info.filename.startswith("./"):
                # Solo archivos en la raíz del zip.
                continue
            archivos[nombre] = z.read(info)
    for nombre in esperados:
        if nombre not in archivos:
            raise ErrorDescargaDanada(nombre)
        if sha256(archivos[nombre]) != sumas[nombre]:
            raise ErrorDescargaDanada(nombre)
    return {n: archivos[n] for n in esperados}


def para_la_placa(archivos):
    """Si hay .mpy, no se copia el .py del mismo módulo: la Pico usaría el .py."""
    nombres = list(archivos)
    con_mpy = set()
    for nombre in nombres:
        if nombre.endswith(".mpy"):
            con_mpy.add(nombre[:-4])
    quedarse = []
    for nombre in nombres:
        if nombre.endswith(".py") and nombre[:-3] in con_mpy:
            continue
        quedarse.append(nombre)
    if isinstance(archivos, dict):
        return {nombre: archivos[nombre] for nombre in quedarse}
    return quedarse


def orden_de_copia(nombres):
    """Módulos y boot.py primero; main.py al final, para el canje."""
    otros = sorted(n for n in nombres if n not in ("boot.py", "main.py"))
    cola = []
    if "boot.py" in nombres:
        cola.append("boot.py")
    cola.extend(otros)
    if "main.py" in nombres:
        cola.append("main.py")
    return cola
