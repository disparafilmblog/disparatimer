# DisparaTimer — servidor web mínimo.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""HTTP sencillo para la página de ajustes y la subida del programa.

No guarda el cuerpo entero en una sola lectura: quien llama puede
pasar un lector por trozos. Aquí se parte una petición ya leída,
con un tope de tamaño.
"""

MOTIVOS = {
    200: "OK",
    204: "No Content",
    400: "Bad Request",
    404: "Not Found",
    409: "Conflict",
    413: "Payload Too Large",
    500: "Error",
}


def partir_cabecera(datos):
    """Devuelve (metodo, ruta, cabeceras, cuerpo_ya_leido) o None."""
    separador = b"\r\n\r\n"
    if separador not in datos:
        return None
    cabeza, cuerpo = datos.split(separador, 1)
    try:
        texto = cabeza.decode("utf-8")
    except UnicodeError:
        return None
    lineas = texto.split("\r\n")
    if not lineas or " " not in lineas[0]:
        return None
    trozos = lineas[0].split(" ")
    if len(trozos) < 2:
        return None
    metodo = trozos[0].upper()
    ruta = trozos[1].split("?", 1)[0]
    if not ruta.startswith("/"):
        return None
    cabeceras = {}
    for linea in lineas[1:]:
        if ":" not in linea:
            continue
        clave, valor = linea.split(":", 1)
        cabeceras[clave.strip().lower()] = valor.strip()
    return metodo, ruta, cabeceras, cuerpo


def longitud_cuerpo(cabeceras):
    texto = cabeceras.get("content-length", "0")
    try:
        valor = int(texto)
    except ValueError:
        return None
    if valor < 0:
        return None
    return valor


def leer_peticion(recv, alimentar, max_cuerpo, max_pausas=80):
    """Lee una petición. recv devuelve bytes, b'' si hay que reintentar, o None si se cerró."""
    datos = b""
    pausas = 0
    while b"\r\n\r\n" not in datos:
        alimentar()
        if len(datos) > 8192:
            return None
        parte = recv()
        if parte is None:
            return None
        if parte == b"":
            pausas += 1
            if pausas > max_pausas:
                return None
            continue
        pausas = 0
        datos += parte
    partido = partir_cabecera(datos)
    if partido is None:
        return None
    metodo, ruta, cabeceras, cuerpo = partido
    largo = longitud_cuerpo(cabeceras)
    if largo is None:
        return None
    if largo > max_cuerpo:
        return ("grande", metodo, ruta, cabeceras, b"")
    pausas = 0
    while len(cuerpo) < largo:
        alimentar()
        parte = recv()
        if parte is None:
            return None
        if parte == b"":
            pausas += 1
            if pausas > max_pausas:
                return None
            continue
        pausas = 0
        cuerpo += parte
    return ("ok", metodo, ruta, cabeceras, cuerpo[:largo])


def formatear_respuesta(codigo, tipo, cuerpo):
    if isinstance(cuerpo, str):
        cuerpo = cuerpo.encode("utf-8")
    motivo = MOTIVOS.get(codigo, "OK")
    cabecera = (
        "HTTP/1.0 {codigo} {motivo}\r\n"
        "Content-Type: {tipo}\r\n"
        "Content-Length: {largo}\r\n"
        "Connection: close\r\n"
        "Access-Control-Allow-Origin: *\r\n"
        "Access-Control-Allow-Headers: Content-Type, X-Archivo, X-Sha256, X-Tamano\r\n"
        "Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n"
        "\r\n"
    ).format(codigo=codigo, motivo=motivo, tipo=tipo, largo=len(cuerpo))
    return cabecera.encode("ascii") + cuerpo
