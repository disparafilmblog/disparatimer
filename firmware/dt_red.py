# DisparaTimer — red propia y, si se pide, Wi-Fi de casa.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""La red propia siempre se enciende.

El Wi-Fi de casa se intenta antes, en el mismo canal, y sin el modo
de ahorro que corta la conexión. Si falla, se sigue con la red propia
y se dice el motivo (clave, red no encontrada o tiempo).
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
    """País España (canales 12 y 13) y nombre disparatimer.local."""
    try:
        import rp2
        rp2.country("ES")
    except Exception:
        try:
            import network
            network.country("ES")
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



def datos_salida(sta):
    """IP, máscara, puerta y DNS del Wi-Fi de casa, si está conectado."""
    try:
        if not sta or not sta.isconnected():
            return None
        ip, mascara, puerta, dns = sta.ifconfig()
        if not ip:
            return None
        return {"ip": ip, "mascara": mascara, "puerta": puerta, "dns": dns}
    except Exception:
        return None


def reafirmar_salida(sta):
    """Tras encender la red propia, vuelve a fijar la ruta de casa.

    En la Pico, al subir el punto de acceso a veces se pierde el DNS
    y la puerta del Wi-Fi de casa. Sin esto, la placa aparece conectada
    pero no llega a internet.
    """
    datos = datos_salida(sta)
    if not datos:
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


def _un_intento(sta, nombre, clave, reloj, dormir, alimentar, limite_ms):
    sta.active(True)
    try:
        sta.config(pm=PM_RENDIMIENTO)
    except Exception:
        pass
    try:
        sta.disconnect()
    except Exception:
        pass
    if clave:
        sta.connect(nombre, clave)
    else:
        sta.connect(nombre)
    inicio = reloj.ahora()
    ultimo = 1
    while reloj.transcurrido(inicio) < limite_ms:
        alimentar()
        try:
            conectado = bool(sta.isconnected())
        except Exception:
            conectado = False
        ultimo = _estado(sta)
        motivo = motivo_de_estado(ultimo, conectado)
        if motivo == "ok":
            return True, _canal(sta), "ok"
        # -1 aparece un momento mientras asocia. Solo cortamos ya
        # si la clave es mala o la red no existe.
        if motivo in ("clave", "no_encontrada"):
            return False, None, motivo
        dormir(PASO_MS)
    if ultimo == -1:
        return False, None, "fallo"
    return False, None, "tiempo"


def intentar_casa(sta, nombre, clave, reloj, dormir, alimentar, limite_ms=None):
    if limite_ms is None:
        limite_ms = ESPERA_CASA_MS
    nombre = (nombre or "").strip()
    ultimo = "tiempo"
    for _intento in (1, 2):
        ok, canal, motivo = _un_intento(
            sta, nombre, clave, reloj, dormir, alimentar, limite_ms
        )
        if ok or motivo in ("clave", "no_encontrada"):
            return ok, canal, motivo
        ultimo = motivo
    return False, None, ultimo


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
    casa_ok = False
    canal = None
    motivo = ""
    if ajustes.get("wifi_casa_activo") and (ajustes.get("wifi_casa_nombre") or "").strip():
        try:
            casa_ok, canal, motivo = intentar_casa(
                sta,
                ajustes.get("wifi_casa_nombre") or "",
                ajustes.get("wifi_casa_clave") or "",
                reloj,
                dormir,
                alimentar,
            )
        except Exception:
            casa_ok = False
            motivo = "fallo"
        if not casa_ok:
            try:
                sta.active(False)
            except Exception:
                pass
    else:
        try:
            sta.active(False)
        except Exception:
            pass
    aviso = texto_aviso(motivo)
    _configurar_ap(ap, ajustes["nombre_red"], ajustes["clave_red"], canal)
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
    if casa_ok:
        reafirmar_salida(sta)
    return {
        "ap": ap,
        "sta": sta,
        "casa": casa_ok,
        "aviso": aviso,
        "motivo": motivo,
    }
