# DisparaTimer — bajar un firmware a la flash, a trozos.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.

"""La ficha de GitHub se lee en dt_actualizacion. Aquí el archivo va a la flash.

No se junta el cuerpo en la RAM: cada trozo se escribe y se suma.
"""

import binascii
import hashlib

import dt_actualizacion as base


# La cabecera Location de GitHub mide unos 900 caracteres.
# El cuerpo del archivo no se guarda aquí: va directo a la flash.
TOPE_CABECERA = 8192
TROZO_DESCARGA = 512
_al_pasar = None


def fijar_avance(funcion):
    """La página suma estos bytes. None apaga el aviso."""
    global _al_pasar
    _al_pasar = funcion


def _avisar(n):
    if _al_pasar and n:
        _al_pasar(n)


def _partir_https(url):
    resto = url[len("https://") :]
    host, _barra, ruta = resto.partition("/")
    return host, "/" + ruta


def _cabeza_http(bloque):
    texto = bloque.decode("utf-8", "replace")
    lineas = texto.split("\r\n")
    try:
        codigo = int(lineas[0].split(" ")[1])
    except (IndexError, ValueError):
        codigo = 0
    cabeceras = {}
    for linea in lineas[1:]:
        if ":" not in linea:
            continue
        clave, valor = linea.split(":", 1)
        cabeceras[clave.strip().lower()] = valor.strip()
    return codigo, cabeceras


def _leer_cabeza(leer, alimentar):
    """Lee solo las cabeceras, aunque la Location sea larga."""
    datos = bytearray()
    while b"\r\n\r\n" not in datos:
        if len(datos) > TOPE_CABECERA:
            raise base.FalloHttps("http", "cabecera")
        if alimentar:
            alimentar()
        parte = leer()
        if not parte:
            break
        datos.extend(parte)
    marca = b"\r\n\r\n"
    pos = datos.find(marca)
    if pos < 0:
        # Se cortó antes de las cabeceras. No es un 404: se puede reintentar.
        raise base.FalloHttps("red", "cabecera")
    codigo, cabeceras = _cabeza_http(bytes(datos[:pos]))
    return codigo, cabeceras, bytes(datos[pos + len(marca) :])


def _volcar_cuerpo(leer, cabeceras, resto, escribir, alimentar):
    """Escribe el cuerpo a trozos. Si se corta antes del tamaño, falla."""
    largo = cabeceras.get("content-length")
    esperado = int(largo) if largo and largo.isdigit() else None
    llevo = [0]

    def tomar(trozo):
        if not trozo:
            return True
        if esperado is not None:
            queda = esperado - llevo[0]
            if queda <= 0:
                return False
            if len(trozo) > queda:
                trozo = trozo[:queda]
        escribir(trozo)
        _avisar(len(trozo))
        llevo[0] += len(trozo)
        if esperado is not None and llevo[0] >= esperado:
            return False
        return True

    if resto:
        tomar(resto)
    while esperado is None or llevo[0] < esperado:
        if alimentar:
            alimentar()
        parte = leer()
        if not parte:
            break
        if not tomar(parte):
            break
    if esperado is not None and llevo[0] != esperado:
        raise base.FalloHttps("red", "corto")


def _anunciar_memoria():
    """Justo antes del TLS: libre, y el bloque seguido si el puerto lo dice."""
    import gc

    try:
        gc.collect()
    except Exception:
        pass
    libre = "-"
    bloque = "-"
    pedir = getattr(gc, "mem_free", None)
    if pedir:
        try:
            libre = pedir()
        except Exception:
            libre = "-"
    for nombre in ("max_free", "largest_free"):
        pedir = getattr(gc, nombre, None)
        if not pedir:
            continue
        try:
            bloque = pedir()
            break
        except Exception:
            bloque = "-"
    print("Encargo: memoria", libre, "bloque", bloque)


def _partir_http(url):
    resto = url[len("http://") :]
    host, _barra, ruta = resto.partition("/")
    return host, "/" + ruta


def _abrir_plano(host, alimentar):
    """HTTP sin cifrar, solo para una prueba en la red de casa."""
    import socket

    puerto = 80
    if ":" in host:
        host, texto = host.rsplit(":", 1)
        if texto.isdigit():
            puerto = int(texto)
    crudo = socket.socket()
    crudo.settimeout(base.TIEMPO_HTTPS_S)
    if alimentar:
        alimentar()
    try:
        crudo.connect((host, puerto))
    except Exception:
        try:
            crudo.close()
        except Exception:
            pass
        raise
    return crudo, None


def _bajar_cuerpo(url, escribir, alimentar, origen, dns, _conectar, _udp, saltos):
    plano = bool(url and url.startswith("http://"))
    if saltos > 2 or not url or (not plano and not url.startswith("https://")):
        raise base.FalloHttps("direccion", "url")
    if plano:
        host, ruta = _partir_http(url)
    else:
        host, ruta = _partir_https(url)
    if _conectar is not None:
        seguro = _conectar(host, ruta)
        crudo = None
    elif plano:
        _anunciar_memoria()
        seguro, crudo = _abrir_plano(host, alimentar)
    else:
        _anunciar_memoria()
        seguro, crudo = base._abrir_seguro(host, alimentar, origen, dns, _udp)
    salto = None
    try:
        peticion = (
            "GET {ruta} HTTP/1.0\r\nHost: {host}\r\n"
            "User-Agent: DisparaTimer\r\n"
            "Accept: application/octet-stream\r\n"
            "Connection: close\r\n\r\n"
        ).format(ruta=ruta, host=host)
        seguro.write(peticion.encode("ascii"))

        def leer():
            try:
                return seguro.read(TROZO_DESCARGA)
            except Exception as error:
                codigo, detalle = base.clasificar_error(error)
                raise base.FalloHttps(codigo, detalle)

        codigo, cabeceras, resto = _leer_cabeza(leer, alimentar)
        if codigo in (301, 302, 303, 307, 308):
            destino = cabeceras.get("location") or ""
            if destino.startswith("/"):
                destino = "https://" + host + destino
            if not destino.startswith("https://"):
                raise base.FalloHttps("direccion", "url")
            salto = destino
        elif codigo != 200:
            raise base.FalloHttps("http" if codigo else "red", "http " + str(codigo))
        else:
            resumen = hashlib.sha256()

            def anotar(trozo):
                resumen.update(trozo)
                escribir(trozo)

            _volcar_cuerpo(leer, cabeceras, resto, anotar, alimentar)
            # MicroPython no tiene hexdigest.
            return binascii.hexlify(resumen.digest()).decode()
    finally:
        try:
            if seguro:
                seguro.close()
            elif crudo:
                crudo.close()
        except Exception:
            pass
    return _bajar_cuerpo(salto, escribir, alimentar, origen, dns, _conectar, _udp, saltos + 1)


def descargar_cuerpo(url, escribir, alimentar=None, origen=None, dns=None, _conectar=None, _udp=None):
    """Baja un archivo a trozos. No junta el cuerpo en la RAM."""
    return base._alimentar_durante(
        alimentar,
        lambda: _bajar_cuerpo(url, escribir, alimentar, origen, dns, _conectar, _udp, 0),
    )


def bajar_texto(url, alimentar=None, origen=None, dns=None, _conectar=None, tope=16384):
    """Para SHA256SUMS, que cabe. Un firmware no pasa por aquí."""
    partes = []
    total = [0]

    def escribir(trozo):
        total[0] += len(trozo)
        if total[0] > tope:
            raise base.FalloHttps("memoria", "sumas")
        partes.append(trozo)

    descargar_cuerpo(
        url, escribir, alimentar=alimentar, origen=origen, dns=dns, _conectar=_conectar
    )
    return b"".join(partes)


def guardar_desde_url(
    disco, nombre, url, sha_esperado, alimentar=None, origen=None, dns=None, _conectar=None
):
    """Escribe nombre.nuevo en la flash y comprueba la suma en el mismo paso."""
    if not base.nombre_permitido(nombre):
        return False, "nombre"
    esperado = (sha_esperado or "").strip().lower()
    if not esperado:
        return False, "hash"
    temporal = nombre + ".nuevo"
    disco.borrar(temporal)
    archivo = disco.abrir_escritura(temporal)
    try:
        digest = descargar_cuerpo(
            url,
            archivo.write,
            alimentar=alimentar,
            origen=origen,
            dns=dns,
            _conectar=_conectar,
        )
    except MemoryError:
        disco.borrar(temporal)
        return False, "memoria"
    except base.FalloHttps as error:
        disco.borrar(temporal)
        return False, error.error or "red"
    except Exception as error:
        disco.borrar(temporal)
        codigo, detalle = base.clasificar_error(error)
        if codigo == "interno":
            return False, codigo, detalle
        return False, codigo
    finally:
        cerrar = getattr(archivo, "close", None)
        if cerrar:
            try:
                cerrar()
            except Exception:
                pass
    if digest != esperado:
        disco.borrar(temporal)
        disco.borrar(nombre + ".sha256")
        return False, "hash"
    disco.escribir(nombre + ".sha256", digest.encode("ascii"))
    return True, digest


