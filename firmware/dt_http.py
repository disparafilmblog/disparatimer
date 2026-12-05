# DisparaTimer — servidor web mínimo.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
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

MAX_CUERPO = 200000

MOTIVOS = {
    200: "OK",
    204: "No Content",
    302: "Found",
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


def leer_peticion(recv, alimentar, max_cuerpo, max_pausas=4):
    """Lee una petición. recv devuelve bytes, b'' si hay que reintentar, o None si se cerró.

    Un cliente que abre y no escribe no puede retener el servidor:
    el bucle es de uno en uno y el otro móvil esperaría detrás.
    """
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


def cabecera_respuesta(codigo, tipo, largo, codificacion="", cache=""):
    """Solo la cabecera HTTP, sin el cuerpo.

    Así la página se manda sin hacer una copia entera de ella
    (cabecera + cuerpo), que en la Pico se queda sin memoria.
    """
    motivo = MOTIVOS.get(codigo, "OK")
    extra = ""
    if codigo == 302:
        extra = "Location: http://192.168.4.1/\r\n"
    cod = ""
    if codificacion:
        cod = "Content-Encoding: " + codificacion + "\r\n"
    control = ""
    if cache:
        control = "Cache-Control: " + cache + "\r\n"
    cabecera = (
        "HTTP/1.0 {codigo} {motivo}\r\n"
        "Content-Type: {tipo}\r\n"
        "Content-Length: {largo}\r\n"
        "{cod}"
        "{control}"
        "Connection: close\r\n"
        "{extra}"
        "Access-Control-Allow-Origin: *\r\n"
        "Access-Control-Allow-Headers: Content-Type, X-Archivo, X-Sha256, X-Tamano\r\n"
        "Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n"
        "\r\n"
    ).format(
        codigo=codigo,
        motivo=motivo,
        tipo=tipo,
        largo=largo,
        extra=extra,
        cod=cod,
        control=control,
    )
    return cabecera.encode("ascii")


def formatear_respuesta(codigo, tipo, cuerpo):
    if isinstance(cuerpo, str):
        cuerpo = cuerpo.encode("utf-8")
    return cabecera_respuesta(codigo, tipo, len(cuerpo)) + cuerpo


TROZO = 512


def enviar_todo(enviar, datos, alimentar, max_intentos=80):
    """Envía todos los bytes. Un solo send() en la Pico suele cortarse.

    Avanza con un índice sobre una vista de memoria: no se copia lo que
    queda por enviar en cada vuelta.
    """
    if isinstance(datos, str):
        datos = datos.encode("utf-8")
    vista = memoryview(datos)
    posicion = 0
    intentos = 0
    while posicion < len(vista):
        if alimentar:
            alimentar()
        try:
            trozo = vista[posicion:posicion + TROZO]
            if not isinstance(trozo, bytes):
                # Por si la vista no se puede mandar tal cual: copia pequeña.
                trozo = bytes(trozo)
            n = enviar(trozo)
        except OSError:
            n = 0
        if not n:
            intentos += 1
            if intentos > max_intentos:
                raise OSError("envio")
            continue
        intentos = 0
        posicion += n


def enviar_respuesta(enviar, codigo, tipo, cuerpo, alimentar):
    """Manda cabecera y cuerpo por separado, sin juntarlos en memoria."""
    if isinstance(cuerpo, str):
        cuerpo = cuerpo.encode("utf-8")
    enviar_todo(enviar, cabecera_respuesta(codigo, tipo, len(cuerpo)), alimentar)
    if cuerpo:
        enviar_todo(enviar, cuerpo, alimentar)


def enviar_archivo(enviar, ruta, tipo, codificacion, alimentar):
    """Lee un archivo de la flash en trozos de 512 y los manda tal cual.

    No junta el archivo en una sola cadena. Sirve para la página ya
    comprimida.
    """
    import os

    largo = os.stat(ruta)[6]
    enviar_todo(
        enviar,
        cabecera_respuesta(200, tipo, largo, codificacion, "no-cache"),
        alimentar,
    )
    archivo = open(ruta, "rb")
    try:
        while True:
            if alimentar:
                alimentar()
            trozo = archivo.read(TROZO)
            if not trozo:
                break
            enviar_todo(enviar, trozo, alimentar)
    finally:
        archivo.close()


def atender_cliente(cliente, despachar, alimentar, max_cuerpo):
    """Una petición. Un fallo aquí no para el servidor."""
    try:
        try:
            cliente.settimeout(1)
        except Exception:
            pass

        def recv():
            try:
                return cliente.recv(1024)
            except OSError:
                return b""

        leido = leer_peticion(recv, alimentar, max_cuerpo)
        if leido is None:
            enviar_respuesta(
                cliente.send, 400, "text/plain; charset=utf-8", b"peticion", alimentar
            )
            return False
        estado, metodo, ruta, cabeceras, cuerpo = leido
        if estado == "grande":
            enviar_respuesta(
                cliente.send, 413, "application/json", b'{"ok":false,"error":"tamano"}', alimentar
            )
            return False
        try:
            codigo, tipo, respuesta, reiniciar = despachar(metodo, ruta, cabeceras, cuerpo)
        except Exception as error:
            print("Web ruta:", ruta, error)
            enviar_respuesta(
                cliente.send, 500, "text/plain; charset=utf-8", b"error", alimentar
            )
            return False
        ruta_archivo = getattr(respuesta, "ruta_archivo", None)
        if ruta_archivo:
            enviar_archivo(
                cliente.send,
                ruta_archivo,
                getattr(respuesta, "tipo_archivo", tipo),
                getattr(respuesta, "codificacion", ""),
                alimentar,
            )
        else:
            enviar_respuesta(cliente.send, codigo, tipo, respuesta, alimentar)
        try:
            import gc
            gc.collect()
        except Exception:
            pass
        return bool(reiniciar)
    except Exception as error:
        print("Web:", error)
        return False
    finally:
        try:
            cliente.close()
        except Exception:
            pass


def atender_pendientes(servidor, despachar, alimentar, max_cuerpo):
    """Acepta todas las conexiones que esperan. Una mala no cierra las otras."""
    reiniciar = False
    while True:
        try:
            cliente, _direccion = servidor.accept()
        except OSError:
            break
        if atender_cliente(cliente, despachar, alimentar, max_cuerpo):
            reiniciar = True
    return reiniciar
