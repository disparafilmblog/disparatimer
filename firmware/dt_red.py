# DisparaTimer — red propia y, si se pide, Wi-Fi de casa.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""La red propia siempre se enciende.

Si el Wi-Fi de casa está activado y no responde, se apaga el intento
y se sigue solo con la red del temporizador. El valor pm = 0x111022
es el mismo que usaba el main.py original de visogonzalez.
"""

PM_ORIGINAL = 0x111022
ESPERA_CASA_MS = 15000
PASO_MS = 200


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


def _configurar_ap(ap, nombre, clave, canal):
    datos = {"essid": nombre, "password": clave, "pm": PM_ORIGINAL}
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


def arrancar(ajustes, reloj, dormir, alimentar, fabrica_wlan=None):
    if fabrica_wlan is None:
        import network

        def fabrica_wlan(modo):
            return network.WLAN(modo)

        modo_ap = network.AP_IF
        modo_sta = network.STA_IF
    else:
        modo_ap = fabrica_wlan.AP_IF
        modo_sta = fabrica_wlan.STA_IF

    sta = fabrica_wlan(modo_sta)
    casa_ok = False
    canal = None
    aviso = ""
    if ajustes.get("wifi_casa_activo") and ajustes.get("wifi_casa_nombre"):
        try:
            sta.active(True)
            clave = ajustes.get("wifi_casa_clave") or ""
            if clave:
                sta.connect(ajustes["wifi_casa_nombre"], clave)
            else:
                sta.connect(ajustes["wifi_casa_nombre"])
            casa_ok = esperar_conexion(
                sta.isconnected,
                reloj,
                dormir,
                alimentar,
                ESPERA_CASA_MS,
                PASO_MS,
            )
            if casa_ok:
                try:
                    canal = sta.config("channel")
                except Exception:
                    canal = None
            else:
                aviso = (
                    "No entré en el Wi-Fi de casa. "
                    "Sigo con la red del temporizador."
                )
                try:
                    sta.active(False)
                except Exception:
                    pass
        except Exception:
            casa_ok = False
            aviso = (
                "No entré en el Wi-Fi de casa. "
                "Sigo con la red del temporizador."
            )
            try:
                sta.active(False)
            except Exception:
                pass
    else:
        try:
            sta.active(False)
        except Exception:
            pass

    ap = fabrica_wlan(modo_ap)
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
    return {
        "ap": ap,
        "sta": sta,
        "casa": casa_ok,
        "aviso": aviso,
    }
