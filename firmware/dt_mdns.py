# DisparaTimer — responder a disparatimer.local también en la red propia.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Respuestas mDNS mínimas (UDP 5353).

network.hostname() en la Pico W suele anunciarse solo en el Wi-Fi de
casa. En la red del temporizador (192.168.4.1) hace falta contestar
nosotros las preguntas A de «disparatimer.local».
"""

import dt_red

NOMBRE = "disparatimer"
SUFIJO = "local"
NOMBRE_COMPLETO = NOMBRE + "." + SUFIJO
PUERTO = 5353
MULTICAST = "224.0.0.251"
TIPO_A = 1
TIPO_ANY = 255
TTL_S = 120


def _u16(numero):
    return bytes([(numero >> 8) & 255, numero & 255])


def codificar_nombre(nombre):
    partes = b""
    limpio = (nombre or "").strip(".").lower()
    if not limpio:
        return None
    for etiqueta in limpio.split("."):
        if not etiqueta or len(etiqueta) > 63:
            return None
        try:
            raw = etiqueta.encode("ascii")
        except UnicodeError:
            return None
        partes += bytes([len(raw)]) + raw
    return partes + b"\x00"


def _leer_nombre(datos, pos, profundidad=0):
    if profundidad > 8 or pos is None or pos >= len(datos):
        return None, None
    etiquetas = []
    while pos < len(datos):
        marca = datos[pos]
        if marca == 0:
            return ".".join(etiquetas), pos + 1
        if marca & 0xC0 == 0xC0:
            if pos + 1 >= len(datos):
                return None, None
            destino = ((marca & 0x3F) << 8) | datos[pos + 1]
            resto, _fin = _leer_nombre(datos, destino, profundidad + 1)
            if resto is None:
                return None, None
            if resto:
                etiquetas.append(resto)
            return ".".join(etiquetas), pos + 2
        if marca & 0xC0:
            return None, None
        pos += 1
        if pos + marca > len(datos):
            return None, None
        try:
            etiquetas.append(datos[pos : pos + marca].decode("ascii"))
        except UnicodeError:
            return None, None
        pos += marca
    return None, None


def preguntas(datos):
    """Lista de (nombre, tipo, unicast) en las preguntas de un paquete DNS/mDNS."""
    if not datos or len(datos) < 12:
        return []
    cuantas = (datos[4] << 8) | datos[5]
    pos = 12
    lista = []
    i = 0
    while i < cuantas:
        nombre, pos = _leer_nombre(datos, pos)
        if nombre is None or pos is None or pos + 4 > len(datos):
            return lista
        tipo = (datos[pos] << 8) | datos[pos + 1]
        clase = (datos[pos + 2] << 8) | datos[pos + 3]
        pos += 4
        lista.append((nombre.lower().strip("."), tipo, bool(clase & 0x8000)))
        i += 1
    return lista


def es_pregunta_nuestra(datos):
    """(True, unicast) si preguntan por disparatimer.local A o ANY."""
    for nombre, tipo, unicast in preguntas(datos):
        if nombre == NOMBRE_COMPLETO and tipo in (TIPO_A, TIPO_ANY):
            return True, unicast
    return False, False


def _nombre_nuestro(datos):
    for nombre, _tipo, _unicast in preguntas(datos):
        if nombre == NOMBRE_COMPLETO:
            return True
    return False


def _trozo_preguntas(consulta):
    """Bytes de las preguntas, sin las secciones de después (EDNS)."""
    if not consulta or len(consulta) < 12:
        return None
    cuantas = (consulta[4] << 8) | consulta[5]
    if cuantas < 1:
        return None
    pos = 12
    i = 0
    while i < cuantas:
        _nombre, pos = _leer_nombre(consulta, pos)
        if pos is None or pos + 4 > len(consulta):
            return None
        pos += 4
        i += 1
    return consulta[12:pos], cuantas


def _flags_dns(consulta, rcode):
    """QR y AA, el RD de la pregunta, RA encendido."""
    pedidas = (consulta[2] << 8) | consulta[3]
    return 0x8000 | (pedidas & 0x7800) | 0x0400 | (pedidas & 0x0100) | 0x0080 | (rcode & 15)


def construir_respuesta(consulta, ip, mdns=True):
    """Paquete de respuesta A con la IP indicada.

    mDNS no repite la pregunta y marca la clase para vaciar caché.
    El DNS del punto de acceso sí la repite: Android y glibc tiran
    una respuesta con QDCOUNT 0.
    """
    if not consulta or len(consulta) < 2:
        return None
    partes = (ip or "").split(".")
    if len(partes) != 4:
        return None
    try:
        rdata = bytes([int(parte) for parte in partes])
    except ValueError:
        return None
    if mdns:
        nombre = codificar_nombre(NOMBRE_COMPLETO)
        if not nombre:
            return None
        return (
            consulta[:2]
            + _u16(0x8400)
            + _u16(0)
            + _u16(1)
            + _u16(0)
            + _u16(0)
            + nombre
            + _u16(TIPO_A)
            + _u16(0x8001)
            + _u16(0)
            + _u16(TTL_S)
            + _u16(4)
            + rdata
        )
    trozo = _trozo_preguntas(consulta)
    if not trozo:
        return None
    preguntas_bytes, cuantas = trozo
    # El nombre de la respuesta apunta a la pregunta (desplazamiento 12).
    return (
        consulta[:2]
        + _u16(_flags_dns(consulta, 0))
        + _u16(cuantas)
        + _u16(1)
        + _u16(0)
        + _u16(0)
        + preguntas_bytes
        + b"\xc0\x0c"
        + _u16(TIPO_A)
        + _u16(1)
        + _u16(0)
        + _u16(TTL_S)
        + _u16(4)
        + rdata
    )


def ip_para(origen, ip_ap, ip_sta, mascara_ap=None, mascara_sta=None):
    """Elige la IP que hay que anunciar según de dónde venga la pregunta."""
    if mascara_ap is None:
        mascara_ap = "255.255.255.0"
    if mascara_sta is None:
        mascara_sta = "255.255.255.0"
    if origen and ip_ap and dt_red.misma_subred(origen, ip_ap, mascara_ap):
        return ip_ap
    if origen and ip_sta and dt_red.misma_subred(origen, ip_sta, mascara_sta):
        return ip_sta
    return ip_ap or ip_sta


def _unir_grupo(conexion, ip_local):
    import socket
    import struct

    try:
        grupo = struct.pack(
            "4s4s", socket.inet_aton(MULTICAST), socket.inet_aton(ip_local)
        )
        conexion.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, grupo)
    except Exception:
        pass


def abrir(ip_ap=None, ip_sta=None):
    """Socket no bloqueante en 5353, o None si no se pudo."""
    import socket

    conexion = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        conexion.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    except OSError:
        pass
    try:
        conexion.bind(("0.0.0.0", PUERTO))
    except OSError:
        try:
            conexion.close()
        except OSError:
            pass
        return None
    conexion.setblocking(False)
    for ip in (ip_ap, ip_sta):
        if ip:
            _unir_grupo(conexion, ip)
    return conexion


PUERTO_DNS = 53


def _respuesta_vacia(consulta, rcode):
    """Sin respuestas y sin EDNS. rcode 0 si el nombre existe; 3 si no."""
    if not consulta or len(consulta) < 12:
        return None
    trozo = _trozo_preguntas(consulta)
    if not trozo:
        return None
    preguntas_bytes, cuantas = trozo
    return (
        consulta[:2]
        + _u16(_flags_dns(consulta, rcode))
        + _u16(cuantas)
        + _u16(0)
        + _u16(0)
        + _u16(0)
        + preguntas_bytes
    )


def abrir_dns():
    """UDP 53, sin bloquear. El DHCP de la red propia apunta aquí."""
    import socket

    conexion = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        conexion.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    except OSError:
        pass
    try:
        conexion.bind(("0.0.0.0", PUERTO_DNS))
    except OSError:
        try:
            conexion.close()
        except OSError:
            pass
        return None
    conexion.setblocking(False)
    return conexion


def _contestar_dns(datos, origen, ip):
    if not datos or not origen:
        return None
    if not dt_red.misma_subred(origen[0], ip, "255.255.255.0"):
        return None
    va, _unicast = es_pregunta_nuestra(datos)
    if va:
        return construir_respuesta(datos, ip, False)
    # AAAA (y el resto) de nuestro nombre: el nombre existe, no hay dato.
    if _nombre_nuestro(datos):
        return _respuesta_vacia(datos, 0)
    return _respuesta_vacia(datos, 3)


def atender_dns(conexion, ip_ap="192.168.4.1"):
    """Solo en la red propia. disparatimer.local -> 192.168.4.1.

    Lee hasta cuatro datagramas: el bucle principal hace una sola cosa
    a la vez y el búfer UDP es corto. Lo que llegue mientras atiende
    la página o el Bluetooth se puede perder igual.
    """
    if conexion is None:
        return False
    ip = ip_ap or "192.168.4.1"
    respondio = False
    vueltas = 0
    while vueltas < 4:
        vueltas += 1
        try:
            datos, origen = conexion.recvfrom(512)
        except OSError:
            return respondio
        paquete = _contestar_dns(datos, origen, ip)
        if not paquete:
            continue
        try:
            conexion.sendto(paquete, origen)
            respondio = True
        except OSError:
            return respondio
    return respondio


def atender(conexion, ip_ap, ip_sta, mascara_ap=None, mascara_sta=None):
    """Lee una pregunta pendiente y, si es nuestra, responde. No bloquea."""
    if conexion is None:
        return False
    try:
        datos, origen = conexion.recvfrom(512)
    except OSError:
        return False
    if not datos or not origen:
        return False
    va, _unicast = es_pregunta_nuestra(datos)
    if not va:
        return False
    ip = ip_para(origen[0], ip_ap, ip_sta, mascara_ap, mascara_sta)
    paquete = construir_respuesta(datos, ip)
    if not paquete:
        return False
    try:
        conexion.sendto(paquete, origen)
        return True
    except OSError:
        return False
