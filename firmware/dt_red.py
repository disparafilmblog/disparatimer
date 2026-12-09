# DisparaTimer — red propia y, si se pide, Wi-Fi de casa.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""La red propia se enciende enseguida.

El Wi-Fi de casa se intenta a la vez, en segundo plano, sin el modo
de ahorro que corta la conexión. Cuando entra, la red propia pasa a
su canal. Si falla, se dice el motivo (clave, red no encontrada o tiempo).
"""

# Sin ahorro de energía. El valor viejo 0x111022 dejaba el chip dormido
# y el Wi-Fi de casa no llegaba a entrar.
PM_RENDIMIENTO = 0xA11140
ESPERA_CASA_MS = 30000
PASO_MS = 250
NOMBRE_LOCAL = "disparatimer"


def texto_aviso(motivo):
    if motivo == "clave":
        return "La clave del Wi-Fi de casa no es correcta."
    if motivo == "no_encontrada":
        return "No encuentro esa red. Tiene que ser de 2,4 GHz."
    if motivo == "tiempo":
        return (
            "Se agotó el tiempo al entrar en el Wi-Fi de casa. "
            "Sigo con la red del temporizador."
        )
    if motivo == "ok" or not motivo:
        return ""
    return (
        "No pude entrar en el Wi-Fi de casa. "
        "Sigo con la red del temporizador."
    )


def motivo_de_estado(codigo, conectado):
    """Traduce wlan.status() de la Pico."""
    if conectado or codigo == 3:
        return "ok"
    if codigo == -3:
        return "clave"
    if codigo == -2:
        return "no_encontrada"
    if codigo == -1:
        return "fallo"
    return "espera"


def nombres_de_escaneo(filas):
    """Saca los nombres de lo que devuelve el escaneo de la Pico."""
    vistos = []
    for fila in filas or []:
        if not fila:
            continue
        nombre = fila[0]
        if isinstance(nombre, bytes):
            try:
                nombre = nombre.decode("utf-8")
            except Exception:
                continue
        nombre = str(nombre).replace("\x00", "").strip()
        if nombre and nombre not in vistos:
            vistos.append(nombre)
    return vistos


def escanear_nombres(sta, alimentar=None):
    try:
        sta.active(True)
        if alimentar:
            alimentar()
        filas = sta.scan()
    except Exception:
        return []
    return nombres_de_escaneo(filas)


def esperar_conexion(listo, reloj, dormir, alimentar, limite_ms, paso_ms):
    inicio = reloj.ahora()
    while reloj.transcurrido(inicio) < limite_ms:
        alimentar()
        if listo():
            return True
        dormir(paso_ms)
    alimentar()
    return False


def preparar_radio():
    """En esta placa ES no abre los canales 12 y 13; XX sí. Nombre disparatimer.local."""
    try:
        import rp2
        rp2.country("XX")
    except Exception:
        pass
    try:
        import network
        network.country("XX")
    except Exception:
        pass
    try:
        import network
        network.hostname(NOMBRE_LOCAL)
    except Exception:
        pass


def _configurar_ap(ap, nombre, clave, canal):
    datos = {"essid": nombre, "password": clave, "pm": PM_RENDIMIENTO}
    if canal:
        datos["channel"] = canal
    try:
        ap.config(**datos)
    except Exception:
        datos.pop("pm", None)
        if canal:
            try:
                ap.config(**datos)
                return
            except Exception:
                datos.pop("channel", None)
        ap.config(essid=nombre, password=clave)


def _estado(sta):
    try:
        return sta.status()
    except Exception:
        try:
            return 3 if sta.isconnected() else 1
        except Exception:
            return 1


def _canal(sta):
    try:
        return sta.config("channel")
    except Exception:
        return None



# El DNS de lwIP es uno solo para las dos redes. 192.168.4.1 es el
# de los móviles del punto de acceso, no el que usa la placa.
_DNS_RED_PROPIA = "192.168.4.1"
_dns_casa_guardado = ""


def _dns_de_casa(dns, ip):
    if not dns or dns in ("0.0.0.0", "255.255.255.255", _DNS_RED_PROPIA):
        return False
    if ip and dns == ip:
        return False
    return True


def datos_salida(sta):
    """IP, máscara, puerta y DNS del Wi-Fi de casa, si está conectado."""
    global _dns_casa_guardado
    try:
        if not sta or not sta.isconnected():
            return None
        ip, mascara, puerta, dns = sta.ifconfig()
        if not ip:
            return None
        if _dns_de_casa(dns, ip):
            _dns_casa_guardado = dns
        elif _dns_casa_guardado:
            dns = _dns_casa_guardado
        return {"ip": ip, "mascara": mascara, "puerta": puerta, "dns": dns}
    except Exception:
        return None


def reafirmar_salida(sta):
    """Tras encender la red propia, vuelve a fijar la ruta de casa.

    En la Pico, al subir el punto de acceso a veces se pierde el DNS
    y la puerta del Wi-Fi de casa. Sin esto, la placa aparece conectada
    pero no llega a internet. No se vuelve a escribir 192.168.4.1:
    ese valor es el DNS de los móviles, no el del router.
    """
    datos = datos_salida(sta)
    if not datos or not _dns_de_casa(datos.get("dns"), datos.get("ip")):
        return False
    try:
        sta.ifconfig((datos["ip"], datos["mascara"], datos["puerta"], datos["dns"]))
        return True
    except Exception:
        return False


def misma_subred(ip_a, ip_b, mascara="255.255.255.0"):
    """True si las dos IPv4 están en la misma subred."""
    def numeros(texto):
        partes = (texto or "").split(".")
        if len(partes) != 4:
            return None
        valores = []
        for parte in partes:
            if not parte.isdigit():
                return None
            valor = int(parte)
            if valor < 0 or valor > 255:
                return None
            valores.append(valor)
        return valores

    a = numeros(ip_a)
    b = numeros(ip_b)
    m = numeros(mascara)
    if not a or not b or not m:
        return False
    i = 0
    while i < 4:
        if (a[i] & m[i]) != (b[i] & m[i]):
            return False
        i += 1
    return True


def _empezar_intento(estado, reloj):
    sta = estado["sta"]
    sta.active(True)
    try:
        sta.config(pm=PM_RENDIMIENTO)
    except Exception:
        pass
    try:
        sta.disconnect()
    except Exception:
        pass
    if estado["casa_clave"]:
        sta.connect(estado["casa_nombre"], estado["casa_clave"])
    else:
        sta.connect(estado["casa_nombre"])
    estado["inicio"] = reloj.ahora()
    estado["intento"] = estado.get("intento", 0) + 1


def _aplicar_canal(ap, canal):
    if not ap or not canal:
        return False
    try:
        ap.config(channel=canal)
        return True
    except Exception:
        pass
    try:
        ap.active(False)
        ap.config(channel=canal)
        ap.active(True)
        return True
    except Exception:
        return False


def _rearmar_salida(estado):
    """La STA vuelve a ser la puerta de salida, después del canal.

    Al poner el canal, la Pico apaga y enciende el punto de acceso y
    lo deja como ruta por defecto. lwIP manda el tráfico de fuera por
    esa ruta y no hace caso del bind. El TCP a GitHub caduca (errno
    110). El DNS de casa sí responde: el router está en su subred.
    """
    sta = estado["sta"]
    datos = datos_salida(sta)
    if not datos:
        return False
    try:
        sta.active(False)
        sta.active(True)
        try:
            sta.config(pm=PM_RENDIMIENTO)
        except Exception:
            pass
        sta.ifconfig((datos["ip"], datos["mascara"], datos["puerta"], datos["dns"]))
        if estado.get("casa_clave"):
            sta.connect(estado["casa_nombre"], estado["casa_clave"])
        else:
            sta.connect(estado["casa_nombre"])
        return True
    except Exception:
        return False


def _casa_ok(estado):
    if not estado.get("canal_aplicado"):
        canal = _canal(estado["sta"])
        estado["canal"] = canal
        if _aplicar_canal(estado.get("ap"), canal):
            estado["canal_aplicado"] = True
            if _rearmar_salida(estado):
                return False
        estado["canal_aplicado"] = True
    reafirmar_salida(estado["sta"])
    estado["casa"] = True
    estado["motivo"] = "ok"
    estado["aviso"] = ""
    estado["fase"] = "lista"
    return True


def _cerrar_casa(estado, motivo):
    estado["casa"] = False
    estado["motivo"] = motivo
    estado["aviso"] = texto_aviso(motivo)
    estado["fase"] = "lista"
    try:
        estado["sta"].active(False)
    except Exception:
        pass


def avanzar(estado, reloj, alimentar):
    """Un vistazo al Wi-Fi de casa. No se queda esperando.

    True cuando el intento ya terminó (entró, falló o no había que hacerlo).
    """
    if estado.get("fase") != "casa":
        return True
    if alimentar:
        alimentar()
    sta = estado["sta"]
    try:
        conectado = bool(sta.isconnected())
    except Exception:
        conectado = False
    codigo = _estado(sta)
    motivo = motivo_de_estado(codigo, conectado)
    if motivo == "ok":
        if not _casa_ok(estado):
            # El canal dejó el punto de acceso como salida. Se rearma
            # la STA y se espera a que vuelva a entrar, sin darla por buena.
            estado["inicio"] = reloj.ahora()
            return False
        return True
    # -1 y -2 salen un momento al empezar a buscar. Solo la clave
    # mala corta ya. «No encontrada» espera al límite del intento.
    if motivo == "clave":
        _cerrar_casa(estado, motivo)
        return True
    if reloj.transcurrido(estado["inicio"]) < estado["limite_ms"]:
        return False
    if motivo == "no_encontrada":
        if estado.get("intento", 1) < 2:
            try:
                _empezar_intento(estado, reloj)
                return False
            except Exception:
                pass
        _cerrar_casa(estado, "no_encontrada")
        return True
    final = "fallo" if codigo == -1 else "tiempo"
    if estado.get("intento", 1) < 2:
        try:
            _empezar_intento(estado, reloj)
            return False
        except Exception:
            final = "fallo"
    _cerrar_casa(estado, final)
    return True


def completar(estado, reloj, dormir, alimentar):
    """Sigue con el Wi-Fi de casa hasta que termine. Lo usan las pruebas."""
    while estado.get("fase") == "casa":
        if avanzar(estado, reloj, alimentar):
            break
        dormir(PASO_MS)
    return estado


def intentar_casa(sta, nombre, clave, reloj, dormir, alimentar, limite_ms=None):
    if limite_ms is None:
        limite_ms = ESPERA_CASA_MS
    estado = {
        "ap": None,
        "sta": sta,
        "casa": False,
        "aviso": "",
        "motivo": "",
        "fase": "casa",
        "casa_nombre": (nombre or "").strip(),
        "casa_clave": clave or "",
        "limite_ms": limite_ms,
        "intento": 0,
        "canal": None,
    }
    _empezar_intento(estado, reloj)
    completar(estado, reloj, dormir, alimentar)
    return bool(estado["casa"]), estado.get("canal"), estado["motivo"]


def _dns_en_la_red_propia(ap):
    """No cambia el DNS de la placa.

    El servidor DHCP del punto de acceso ya anuncia 192.168.4.1 a los
    móviles (recibe la IP del AP y la máscara, no el DNS de la placa).
    ifconfig() escribe el DNS único de lwIP: si aquí se pone
    192.168.4.1, la placa deja de usar el DNS de casa.
    """
    return None


def mac_de(ap):
    """Los bytes de la MAC del punto de acceso, o vacío si aún no se puede."""
    try:
        mac = ap.config("mac")
    except Exception:
        return b""
    if isinstance(mac, (tuple, list)):
        mac = mac[-1]
    try:
        return bytes(mac)
    except Exception:
        return b""


def arrancar(ajustes, reloj, dormir, alimentar, fabrica_wlan=None):
    en_placa = fabrica_wlan is None
    if en_placa:
        preparar_radio()
        import network

        def fabrica_wlan(modo):
            return network.WLAN(modo)

        modo_ap = network.AP_IF
        modo_sta = network.STA_IF
    else:
        modo_ap = fabrica_wlan.AP_IF
        modo_sta = fabrica_wlan.STA_IF
    ap = fabrica_wlan(modo_ap)
    try:
        ap.active(False)
    except Exception:
        pass
    sta = fabrica_wlan(modo_sta)
    # La red propia primero, para que la página conteste sin esperar a casa.
    # Si el archivo ya tiene nombre, se usa ese. No se cambia al actualizar.
    import dt_config

    mac = mac_de(ap)
    if not mac:
        try:
            ap.active(True)
        except Exception:
            pass
        mac = mac_de(ap)
    sufijo = dt_config.sufijo_de_mac(mac)
    ssid = dt_config.preparar_arranque(ajustes, sufijo or None)
    _configurar_ap(ap, ssid, ajustes["clave_red"], None)
    if not ap.active():
        ap.active(True)
    encendido = esperar_conexion(
        lambda: bool(ap.active()),
        reloj,
        dormir,
        alimentar,
        8000,
        PASO_MS,
    )
    if not encendido:
        raise RuntimeError("red")
    estado = {
        "ap": ap,
        "sta": sta,
        "casa": False,
        "aviso": "",
        "motivo": "",
        "fase": "lista",
        "casa_nombre": (ajustes.get("wifi_casa_nombre") or "").strip(),
        "casa_clave": ajustes.get("wifi_casa_clave") or "",
        "limite_ms": ESPERA_CASA_MS,
        "intento": 0,
        "canal": None,
        "inicio": reloj.ahora(),
    }
    if ajustes.get("wifi_casa_activo") and estado["casa_nombre"]:
        try:
            _empezar_intento(estado, reloj)
            estado["fase"] = "casa"
        except Exception:
            _cerrar_casa(estado, "fallo")
    else:
        try:
            sta.active(False)
        except Exception:
            pass
    return estado
