# DisparaTimer — guardar un firmware nuevo y cambiarlo con red de seguridad.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Actualización por la red de la propia Pico.

1. El archivo llega entero y se guarda como nombre.nuevo.
2. Se comprueba el tamaño y, si vino, la suma SHA-256.
3. Al aplicar, el archivo que está en uso pasa a nombre.copia,
   el nuevo ocupa su sitio y se anota actualizacion.pendiente.
4. boot.py, que no se actualiza por la red, cuenta los arranques.
   Si el programa nuevo no confirma, devuelve las copias.

boot.py no se acepta aquí a propósito: si un boot.py malo se
instalara por la red, ya no habría quién deshiciera el cambio.
"""

import hashlib
import json

ARCHIVO_PENDIENTE = "actualizacion.pendiente"
ARCHIVO_INTENTOS = "intentos.arranque"
UMBRAL_INTENTOS = 2
MAX_BYTES = 200000


def nombre_permitido(nombre):
    if not nombre or nombre != nombre.strip():
        return False
    if "/" in nombre or "\\" in nombre or ".." in nombre:
        return False
    if nombre == "main.py":
        return True
    if not nombre.startswith("dt_") or not nombre.endswith(".py"):
        return False
    medio = nombre[3:-3]
    if not medio:
        return False
    for caracter in medio:
        if caracter not in "abcdefghijklmnopqrstuvwxyz0123456789_":
            return False
    return True


def _sha256(contenido):
    return hashlib.sha256(contenido).hexdigest()


def guardar_temporal(disco, nombre, contenido, sha_esperado=None, tamano_esperado=None):
    if not nombre_permitido(nombre):
        return False, "nombre"
    if not isinstance(contenido, (bytes, bytearray)):
        return False, "tamano"
    contenido = bytes(contenido)
    if len(contenido) < 1 or len(contenido) > MAX_BYTES:
        return False, "tamano"
    if tamano_esperado is not None and int(tamano_esperado) != len(contenido):
        return False, "tamano"
    digest = _sha256(contenido)
    if sha_esperado:
        if sha_esperado.strip().lower() != digest:
            return False, "hash"
    disco.escribir(nombre + ".nuevo", contenido)
    disco.escribir(nombre + ".sha256", digest.encode("ascii"))
    return True, digest


def _nombres_preparados(disco):
    encontrados = []
    for nombre in disco.listar():
        if nombre.endswith(".nuevo"):
            base = nombre[:-6]
            if nombre_permitido(base) and base not in encontrados:
                encontrados.append(base)
    encontrados.sort()
    return encontrados


def aplicar(disco, nombres=None, hashes=None):
    """Cambia los archivos ya comprobados. No reinicia la placa."""
    if nombres is None:
        nombres = _nombres_preparados(disco)
    else:
        nombres = list(nombres)
    if not nombres:
        return False, "vacio"
    vistos = []
    for nombre in nombres:
        if not nombre_permitido(nombre):
            return False, "nombre"
        if nombre in vistos:
            continue
        vistos.append(nombre)
    for nombre in vistos:
        if not disco.existe(nombre + ".nuevo") or not disco.existe(nombre + ".sha256"):
            return False, "falta"
        contenido = disco.leer(nombre + ".nuevo")
        esperado = disco.leer(nombre + ".sha256").decode("ascii").strip()
        if _sha256(contenido) != esperado:
            return False, "hash"
        if hashes and nombre in hashes:
            if hashes[nombre].strip().lower() != esperado:
                return False, "hash"
    # main.py se sustituye el último. La nota de pendiente se escribe
    # antes de mover nada, para que un corte de luz a medias se deshaga.
    orden = [n for n in vistos if n != "main.py"]
    if "main.py" in vistos:
        orden.append("main.py")
    disco.escribir(ARCHIVO_PENDIENTE, ("\n".join(orden) + "\n").encode("utf-8"))
    if disco.existe(ARCHIVO_INTENTOS):
        disco.borrar(ARCHIVO_INTENTOS)
    for nombre in orden:
        if disco.existe(nombre):
            disco.renombrar(nombre, nombre + ".copia")
        disco.renombrar(nombre + ".nuevo", nombre)
        if disco.existe(nombre + ".sha256"):
            disco.borrar(nombre + ".sha256")
    return True, "ok"


def confirmar_arranque(disco):
    disco.borrar(ARCHIVO_PENDIENTE)
    disco.borrar(ARCHIVO_INTENTOS)


def version_a_numeros(texto):
    if not texto:
        return None
    limpio = str(texto).strip()
    if limpio[:1] in ("v", "V"):
        limpio = limpio[1:]
    numeros = []
    for parte in limpio.split("."):
        if not parte.isdigit():
            return None
        numeros.append(int(parte))
    if not numeros:
        return None
    while len(numeros) < 3:
        numeros.append(0)
    return tuple(numeros[:3])


def parsear_sumas(texto):
    if isinstance(texto, bytes):
        texto = texto.decode("utf-8", "replace")
    mapa = {}
    for linea in (texto or "").splitlines():
        linea = linea.strip()
        if not linea:
            continue
        trozos = linea.split()
        if len(trozos) < 2:
            continue
        mapa[trozos[-1]] = trozos[0].lower()
    return mapa


def resumir_publicacion(version_local, cuerpo_json):
    """Qué dice la última publicación de GitHub respecto a esta placa."""
    if isinstance(cuerpo_json, bytes):
        cuerpo_json = cuerpo_json.decode("utf-8", "replace")
    datos = json.loads(cuerpo_json)
    etiqueta = str(datos.get("tag_name") or "").strip()
    if etiqueta[:1] in ("v", "V"):
        etiqueta = etiqueta[1:]
    archivos = []
    for asset in datos.get("assets") or []:
        nombre = asset.get("name") or ""
        url = asset.get("browser_download_url") or ""
        if nombre == "SHA256SUMS.txt" or (nombre.endswith(".py") and nombre != "boot.py"):
            archivos.append({"nombre": nombre, "url": url, "sha256": ""})
    local = version_a_numeros(version_local)
    remota = version_a_numeros(etiqueta)
    hay_nueva = bool(local and remota and remota > local)
    return {
        "version_local": version_local,
        "version_remota": etiqueta,
        "hay_nueva": hay_nueva,
        "archivos": archivos,
    }


def partir_respuesta_http(datos):
    if not datos or b"\r\n\r\n" not in datos:
        return 0, {}, b""
    cabeza, cuerpo = datos.split(b"\r\n\r\n", 1)
    lineas = cabeza.decode("latin-1").split("\r\n")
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
    largo = cabeceras.get("content-length")
    if largo and largo.isdigit():
        cuerpo = cuerpo[: int(largo)]
    return codigo, cabeceras, cuerpo


def leer_url(url, alimentar=None, _abrir=None, saltos=0):
    """Lee una https. Si no hay red, devuelve None. Sigue un salto."""
    if saltos > 2 or not url or not url.startswith("https://"):
        return None
    resto = url[len("https://") :]
    host, barra, ruta = resto.partition("/")
    ruta = "/" + ruta
    try:
        datos = _pedir_https(host, ruta, alimentar, _abrir)
    except Exception:
        return None
    if not datos:
        return None
    codigo, cabeceras, cuerpo = partir_respuesta_http(datos)
    if codigo in (301, 302, 303, 307, 308):
        destino = cabeceras.get("location") or ""
        if destino.startswith("/"):
            destino = "https://" + host + destino
        return leer_url(destino, alimentar, _abrir, saltos + 1)
    if codigo != 200:
        return None
    return cuerpo


def _pedir_https(host, ruta, alimentar, abrir):
    if abrir is not None:
        return abrir(host, ruta)
    import socket
    import ssl

    info = socket.getaddrinfo(host, 443)[0][-1]
    crudo = socket.socket()
    crudo.settimeout(8)
    seguro = None
    try:
        crudo.connect(info)
        if hasattr(ssl, "wrap_socket"):
            seguro = ssl.wrap_socket(crudo, server_hostname=host)
        else:
            contexto = ssl.create_default_context()
            seguro = contexto.wrap_socket(crudo, server_hostname=host)
        peticion = (
            "GET {ruta} HTTP/1.0\r\nHost: {host}\r\n"
            "User-Agent: DisparaTimer\r\nConnection: close\r\n\r\n"
        ).format(ruta=ruta, host=host)
        seguro.write(peticion.encode("ascii"))
        datos = b""
        while len(datos) < 400000:
            if alimentar:
                alimentar()
            parte = seguro.read(512)
            if not parte:
                break
            datos += parte
        return datos
    finally:
        try:
            if seguro:
                seguro.close()
            else:
                crudo.close()
        except Exception:
            pass
