# DisparaTimer — responder a disparatimer.local también en la red propia.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Respuestas mDNS mínimas.

En la Pico el chip solo apunta la lista multicast a la Wi-Fi de casa.
Un socket en 0.0.0.0, además, sale por la ruta por defecto (esa misma
Wi-Fi). El Mac y el iPad, unidos a la red DT-, no oyen nada: .local
no pregunta al DNS unicast. El anuncio de la red propia se manda como
trama Ethernet por la antena del punto de acceso, y se abre el
multicast de esa antena para que el mDNS de la placa pueda contestar.
"""

import dt_red

NOMBRE = "disparatimer"
SUFIJO = "local"
NOMBRE_COMPLETO = NOMBRE + "." + SUFIJO
NOMBRE_HTTP = "_http._tcp.local"
INSTANCIA_HTTP = "DisparaTimer._http._tcp.local"
PUERTO = 5353
MULTICAST = "224.0.0.251"
MULTICAST_MAC = b"\x01\x00\x5e\x00\x00\xfb"
MULTICAST_IP = b"\xe0\x00\x00\xfb"
# El número que pide MicroPython no es el del chip: el bit bajo dice
# «escribir» y el resto es el comando. 0x20c lee, 0x20f escribe.
IOCTL_GET_VAR = 0x20C
IOCTL_SET_VAR = 0x20F
_MCAST_MAX = 10
TIPO_A = 1
TIPO_PTR = 12
TIPO_SRV = 33
TIPO_ANY = 255
TTL_S = 120
# Sin hilo: lo manda el bucle que ya existe. Al principio, más a menudo,
# para que quien acaba de unirse no espere medio minuto.
ANUNCIO_MS = 30000
ANUNCIO_RAPIDO_MS = 2000
ANUNCIOS_RAPIDOS = 15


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


def _nombres_aceptados(cortos):
    if cortos:
        return (NOMBRE_COMPLETO, NOMBRE)
    return (NOMBRE_COMPLETO,)


def _pregunta_a(datos, cortos=False):
    """(True, unicast) si piden nuestro nombre en A o ANY.

    En el DNS del punto de acceso también vale «disparatimer», sin
    .local: algunos Android preguntan así. En mDNS solo el nombre largo.
    """
    aceptados = _nombres_aceptados(cortos)
    for nombre, tipo, unicast in preguntas(datos):
        if nombre in aceptados and tipo in (TIPO_A, TIPO_ANY):
            return True, unicast
    return False, False


def es_pregunta_nuestra(datos):
    """(True, unicast) si preguntan por disparatimer.local A o ANY."""
    return _pregunta_a(datos, False)


def es_pregunta_http(datos):
    """(True, unicast) si buscan el servicio _http._tcp.local."""
    for nombre, tipo, unicast in preguntas(datos):
        if nombre == NOMBRE_HTTP and tipo in (TIPO_PTR, TIPO_ANY):
            return True, unicast
    return False, False


def _nombre_nuestro(datos, cortos=False):
    aceptados = _nombres_aceptados(cortos)
    for nombre, _tipo, _unicast in preguntas(datos):
        if nombre in aceptados:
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


def _ip_bytes(ip):
    partes = (ip or "").split(".")
    if len(partes) != 4:
        return None
    try:
        return bytes([int(parte) for parte in partes])
    except ValueError:
        return None


def _rr(nombre, tipo, clase, rdata):
    cod = codificar_nombre(nombre)
    if not cod or rdata is None:
        return b""
    return (
        cod
        + _u16(tipo)
        + _u16(clase)
        + _u16(0)
        + _u16(TTL_S)
        + _u16(len(rdata))
        + rdata
    )


def construir_anuncio(ip):
    """A de disparatimer.local y el servicio web, en un solo paquete corto."""
    rdata = _ip_bytes(ip)
    if not rdata:
        return None
    instancia = codificar_nombre(INSTANCIA_HTTP)
    destino = codificar_nombre(NOMBRE_COMPLETO)
    if not instancia or not destino:
        return None
    cuerpo = (
        _rr(NOMBRE_COMPLETO, TIPO_A, 0x8001, rdata)
        + _rr(NOMBRE_HTTP, TIPO_PTR, 1, instancia)
        + _rr(INSTANCIA_HTTP, TIPO_SRV, 0x8001, _u16(0) + _u16(0) + _u16(80) + destino)
    )
    return _u16(0) + _u16(0x8400) + _u16(0) + _u16(3) + _u16(0) + _u16(0) + cuerpo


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


def _interfaz_multicast(conexion, ip):
    """El anuncio sale por esta interfaz, no por la otra red."""
    try:
        import socket

        crudo = socket.inet_aton(ip)
        opcion = getattr(socket, "IP_MULTICAST_IF", 6)
        try:
            conexion.setsockopt(socket.IPPROTO_IP, opcion, crudo)
        except OSError:
            pass
        ttl = getattr(socket, "IP_MULTICAST_TTL", 5)
        try:
            conexion.setsockopt(socket.IPPROTO_IP, ttl, 255)
        except OSError:
            conexion.setsockopt(socket.IPPROTO_IP, ttl, b"\xff")
    except Exception:
        return


def abrir(ip_ap=None, ip_sta=None):
    """Socket en la IP del punto de acceso. Nunca en 0.0.0.0.

    0.0.0.0 sale por la ruta por defecto, que es la Wi-Fi de casa
    cuando está conectada. La pregunta del móvil hay que contestarla
    desde 192.168.4.1.
    """
    if not ip_ap:
        return None
    import socket

    conexion = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        conexion.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    except OSError:
        pass
    try:
        conexion.bind((ip_ap, PUERTO))
    except OSError:
        try:
            conexion.close()
        except OSError:
            pass
        return None
    conexion.setblocking(False)
    _unir_grupo(conexion, ip_ap)
    return conexion


def _suma_ip(datos):
    if len(datos) & 1:
        datos += b"\x00"
    total = 0
    i = 0
    n = len(datos)
    while i < n:
        total += (datos[i] << 8) | datos[i + 1]
        i += 2
    while total > 0xFFFF:
        total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


def _checksum_udp(origen, destino, bloque):
    """Suma UDP. En mDNS no puede quedar a cero: el móvil tira el paquete."""
    pseudo = origen + destino + b"\x00\x11" + _u16(len(bloque))
    suma = _suma_ip(pseudo + bloque)
    if suma == 0:
        return 0xFFFF
    return suma


def trama_anuncio(mac, ip):
    """Ethernet + IPv4 + UDP 5353. Sale por la antena, no por lwIP."""
    carga = construir_anuncio(ip)
    ipb = _ip_bytes(ip)
    if not carga or not ipb or not mac or len(mac) != 6:
        return None
    udp_len = 8 + len(carga)
    ip_len = 20 + udp_len
    cab = bytearray(20)
    cab[0] = 0x45
    cab[2] = (ip_len >> 8) & 255
    cab[3] = ip_len & 255
    cab[8] = 255
    cab[9] = 17
    cab[12:16] = ipb
    cab[16:20] = MULTICAST_IP
    suma = _suma_ip(bytes(cab))
    cab[10] = (suma >> 8) & 255
    cab[11] = suma & 255
    udp = bytearray(8)
    udp[0] = (PUERTO >> 8) & 255
    udp[1] = PUERTO & 255
    udp[2] = udp[0]
    udp[3] = udp[1]
    udp[4] = (udp_len >> 8) & 255
    udp[5] = udp_len & 255
    suma_udp = _checksum_udp(ipb, MULTICAST_IP, bytes(udp) + carga)
    udp[6] = (suma_udp >> 8) & 255
    udp[7] = suma_udp & 255
    eth = bytearray(14)
    eth[0:6] = MULTICAST_MAC
    eth[6:12] = mac
    eth[12] = 0x08
    eth[13] = 0x00
    return bytes(eth) + bytes(cab) + bytes(udp) + carga


def _lista_multicast(datos):
    """Saca las MAC de la respuesta del chip. Si no cabe, lista vacía."""
    if not datos or len(datos) < 4:
        return []
    n = datos[0] | (datos[1] << 8) | (datos[2] << 16) | (datos[3] << 24)
    if n > _MCAST_MAX:
        return []
    macs = []
    pos = 4
    i = 0
    while i < n and pos + 6 <= len(datos):
        macs.append(bytes(datos[pos : pos + 6]))
        pos += 6
        i += 1
    return macs


def _buf_multicast(macs):
    n = len(macs)
    if n > _MCAST_MAX:
        n = _MCAST_MAX
        macs = macs[:n]
    buf = bytearray(11 + 4 + _MCAST_MAX * 6)
    buf[0:10] = b"mcast_list"
    buf[11] = n & 255
    pos = 15
    for mac in macs:
        buf[pos : pos + 6] = mac
        pos += 6
    return buf


def activar_multicast(interfaz):
    """La antena del punto de acceso oye solo 224.0.0.251.

    allmulti es el modo monitor del chip: en el punto de acceso deja
    de atender a los móviles. La lista lleva una sola dirección.
    """
    if interfaz is None or not hasattr(interfaz, "ioctl"):
        return False
    macs = []
    try:
        lectura = bytearray(11 + 4 + _MCAST_MAX * 6)
        lectura[0:10] = b"mcast_list"
        interfaz.ioctl(IOCTL_GET_VAR, lectura)
        macs = _lista_multicast(lectura)
    except Exception:
        macs = []
    if MULTICAST_MAC not in macs and len(macs) < _MCAST_MAX:
        macs.append(MULTICAST_MAC)
    try:
        interfaz.ioctl(IOCTL_SET_VAR, _buf_multicast(macs))
        return True
    except Exception:
        return False


def anunciar_en_ap(interfaz, ip=None):
    """Un anuncio disparatimer.local por la antena del punto de acceso."""
    if interfaz is None or not hasattr(interfaz, "send_ethernet"):
        return False
    if not ip:
        try:
            ip = interfaz.ifconfig()[0]
        except Exception:
            ip = "192.168.4.1"
    try:
        mac = interfaz.config("mac")
    except Exception:
        return False
    try:
        mac = bytes(mac)
    except Exception:
        return False
    trama = trama_anuncio(mac, ip or "192.168.4.1")
    if not trama:
        return False
    try:
        interfaz.send_ethernet(trama)
        return True
    except Exception:
        return False


def preparar_ap(interfaz, ip=None):
    oyo = activar_multicast(interfaz)
    dijo = anunciar_en_ap(interfaz, ip)
    return oyo or dijo


def anunciar(conexion, ip):
    """Aviso sin que nadie pregunte. Lo oye quien esté en esa interfaz."""
    if conexion is None:
        return False
    paquete = construir_anuncio(ip)
    if not paquete:
        return False
    _interfaz_multicast(conexion, ip)
    try:
        conexion.sendto(paquete, (MULTICAST, PUERTO))
        return True
    except OSError:
        return False


def _enviar_mdns(conexion, paquete, origen, ip, unicast):
    if not paquete:
        return False
    _interfaz_multicast(conexion, ip)
    envio = False
    try:
        conexion.sendto(paquete, (MULTICAST, PUERTO))
        envio = True
    except OSError:
        pass
    if unicast and origen:
        try:
            conexion.sendto(paquete, origen)
            envio = True
        except OSError:
            pass
    return envio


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
    va, _unicast = _pregunta_a(datos, True)
    if va:
        return construir_respuesta(datos, ip, False)
    # AAAA de nuestro nombre: el nombre existe, no hay dato.
    if _nombre_nuestro(datos, True):
        return _respuesta_vacia(datos, 0)
    # El resto (captive.apple.com, generate_204…) se ignora. El original
    # no tenía servidor DNS: un NXDOMAIN hace que el iPhone dé la red
    # por rota y se vaya a datos móviles.
    return None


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
    va, unicast = es_pregunta_nuestra(datos)
    http, unicast_http = es_pregunta_http(datos)
    if not va and not http:
        return False
    ip = ip_para(origen[0], ip_ap, ip_sta, mascara_ap, mascara_sta)
    if va:
        paquete = construir_respuesta(datos, ip)
    else:
        paquete = construir_anuncio(ip)
        if paquete and len(datos) >= 2:
            paquete = datos[:2] + paquete[2:]
        unicast = unicast_http
    return _enviar_mdns(conexion, paquete, origen, ip, unicast)
