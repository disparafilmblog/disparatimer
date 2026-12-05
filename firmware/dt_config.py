# DisparaTimer — ajustes guardados en la Pico.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Ajustes de red y de calibración.

La red Wi-Fi propia es DT- más el nombre. Si no hay nombre elegido,
es DT-DISPARATIMER. La clave de fábrica sigue siendo DISPARAFILM.
Un nombre automático viejo (DT- y 4 cifras de la placa, o
DISPARATIMER) pasa a DT-DISPARATIMER al arrancar. Un nombre escrito
en la página se queda. disparatimer.local y 192.168.4.1 no cambian.
"""

import json

ARCHIVO = "config.json"
AJUSTE_MIN = -2000
AJUSTE_MAX = 2000


def fabrica():
    return {
        "nombre_red": "DT-DISPARATIMER",
        "nombre_propio": False,
        "clave_red": "DISPARAFILM",
        "wifi_casa_activo": False,
        "wifi_casa_nombre": "",
        "wifi_casa_clave": "",
        "ajuste_ms": 0,
        "nombre": "",
        "versiones_prueba": False,
    }


def _texto_red(valor, maximo):
    if not isinstance(valor, str):
        return None
    valor = valor.strip()
    if len(valor) < 1 or len(valor) > maximo:
        return None
    for caracter in valor:
        codigo = ord(caracter)
        if codigo < 32 or codigo > 126:
            return None
    return valor


def _clave(valor, permitir_vacio):
    if not isinstance(valor, str):
        return None
    if valor == "" and permitir_vacio:
        return ""
    if len(valor) < 8 or len(valor) > 63:
        return None
    for caracter in valor:
        codigo = ord(caracter)
        if codigo < 32 or codigo > 126:
            return None
    return valor


NOMBRE_MAX = 20


def filtrar_nombre(valor, maximo=None):
    """Deja solo letras, números y guiones. El espacio pasa a guion."""
    if maximo is None:
        maximo = NOMBRE_MAX
    if not isinstance(valor, str):
        return ""
    letras = []
    for caracter in valor:
        if caracter in (" ", "_"):
            caracter = "-"
        codigo = ord(caracter)
        ok = (
            (65 <= codigo <= 90)
            or (97 <= codigo <= 122)
            or (48 <= codigo <= 57)
            or caracter == "-"
        )
        if ok:
            letras.append(caracter)
        if len(letras) >= maximo:
            break
    return "".join(letras)


PREFIJO_RED = "DT-"
NOMBRE_FABRICA = "DISPARATIMER"
SSID_FABRICA = PREFIJO_RED + NOMBRE_FABRICA
SUFIJO_MAC = "0000"
# Nombres viejos de fábrica. No son un nombre elegido por la persona.
_RED_DE_FABRICA = ("", "DISPARATIMER", "DISPARA", "DT-0000", "DT-DISPARATIMER")


def fijar_sufijo(valor):
    """Los 4 hex de la MAC de esta placa. Lo pone el arranque."""
    global SUFIJO_MAC
    texto = filtrar_nombre(valor or "", 4)
    if len(texto) == 4:
        SUFIJO_MAC = texto.upper()


def sufijo_de_mac(mac):
    if isinstance(mac, (bytes, bytearray)) and len(mac) >= 2:
        return "{:02X}{:02X}".format(mac[-2], mac[-1])
    return ""


def _es_hex4(texto):
    if len(texto) != 4:
        return False
    for caracter in texto:
        if caracter not in "0123456789abcdefABCDEF":
            return False
    return True


def _parece_automatica(nombre_red):
    """True si el nombre es el de fábrica o el automático viejo DT- y 4 hex."""
    previa = (nombre_red or "").strip()
    if previa.upper() in _RED_DE_FABRICA:
        return True
    if previa.upper().startswith(PREFIJO_RED):
        previa = previa[len(PREFIJO_RED):]
    if previa.lower().startswith("disparatimer"):
        previa = previa[len("disparatimer"):].lstrip("-")
    return (not previa) or _es_hex4(previa)


def ssid_de(nombre, sufijo=None):
    """DT- más el nombre. Vacío: DT-DISPARATIMER. El sufijo ya no entra en el nombre."""
    texto = filtrar_nombre(nombre or "", 32)
    if texto.upper().startswith(PREFIJO_RED):
        texto = texto[len(PREFIJO_RED):]
    while texto.startswith("-"):
        texto = texto[1:]
    if not texto:
        return SSID_FABRICA
    if len(texto) > NOMBRE_MAX:
        texto = texto[:NOMBRE_MAX]
    return PREFIJO_RED + texto


def semilla(ajustes):
    """De dónde sale el nombre de la red si la persona no acaba de escribir uno."""
    propio = bool((ajustes or {}).get("nombre_propio"))
    nombre = filtrar_nombre((ajustes or {}).get("nombre") or "", 32)
    if propio and nombre:
        return nombre
    if nombre and not _es_hex4(nombre) and not _parece_automatica(nombre):
        return nombre
    previa = ((ajustes or {}).get("nombre_red") or "").strip()
    if _parece_automatica(previa):
        return ""
    return previa


def validar(datos, anterior):
    """Devuelve (True, ajustes) o (False, motivo).

    Los campos que no vienen se dejan como estaban. Una clave en
    blanco, de la red propia o de casa, conserva la anterior.
    """
    if not isinstance(datos, dict) or not isinstance(anterior, dict):
        return False, "json"
    if "clave_red" not in datos or datos.get("clave_red", "") == "":
        clave = anterior.get("clave_red", "")
    else:
        clave = _clave(datos.get("clave_red"), False)
    if _clave(clave, False) is None:
        return False, "clave_red"
    if "nombre" in datos:
        crudo = datos.get("nombre")
        if not isinstance(crudo, str):
            return False, "nombre"
        if not filtrar_nombre(crudo, 32) and crudo.strip():
            return False, "nombre"
        texto = filtrar_nombre(crudo, 32)
        # El firmware viejo guardaba en "nombre" las 4 cifras automáticas
        # (5A03) sin nombre_propio. Eso no es un nombre escrito a mano.
        # La página, al guardar, manda solo "nombre": un nombre de verdad se queda.
        red_auto = False
        if "nombre_red" in datos and isinstance(datos.get("nombre_red"), str):
            red_auto = _parece_automatica(datos.get("nombre_red"))
        if texto and not _parece_automatica(texto) and not red_auto:
            red = ssid_de(texto)
            aparato = red[len(PREFIJO_RED):]
            propio = True
        else:
            red = SSID_FABRICA
            aparato = ""
            propio = False
    elif "nombre_red" in datos:
        crudo_red = datos.get("nombre_red", "")
        if not isinstance(crudo_red, str):
            return False, "nombre_red"
        limpio = crudo_red.strip()
        if limpio and _texto_red(limpio, 32) is None:
            return False, "nombre_red"
        red = ssid_de(limpio)
        aparato = filtrar_nombre(anterior.get("nombre") or "")
        propio = bool(anterior.get("nombre_propio"))
        if not _parece_automatica(red):
            aparato = red[len(PREFIJO_RED):]
            propio = True
        elif not propio:
            aparato = ""
            red = SSID_FABRICA
    else:
        propio = bool(anterior.get("nombre_propio"))
        aparato = filtrar_nombre(anterior.get("nombre") or "")
        red = ssid_de(semilla(anterior))
        if not propio and _parece_automatica(red):
            aparato = ""
            red = SSID_FABRICA
    if "ajuste_ms" not in datos:
        try:
            ajuste = int(anterior.get("ajuste_ms", 0))
        except (TypeError, ValueError):
            ajuste = 0
    else:
        try:
            ajuste = int(datos.get("ajuste_ms", 0))
        except (TypeError, ValueError):
            return False, "ajuste"
    if ajuste < AJUSTE_MIN or ajuste > AJUSTE_MAX:
        return False, "ajuste"
    if "wifi_casa_nombre" in datos:
        casa_nombre = datos.get("wifi_casa_nombre", "")
        if not isinstance(casa_nombre, str):
            return False, "wifi_casa"
        casa_nombre = casa_nombre.strip()
        casa_activa = bool(casa_nombre)
    else:
        casa_nombre = anterior.get("wifi_casa_nombre", "") or ""
        if "wifi_casa_activo" in datos:
            casa_activa = bool(datos.get("wifi_casa_activo"))
        else:
            casa_activa = bool(anterior.get("wifi_casa_activo", False)) and bool(casa_nombre)
    if "wifi_casa_clave" not in datos or datos.get("wifi_casa_clave", "") == "":
        casa_clave = anterior.get("wifi_casa_clave", "")
    else:
        casa_clave_nueva = datos.get("wifi_casa_clave", "")
        if not isinstance(casa_clave_nueva, str):
            return False, "wifi_casa"
        casa_clave = casa_clave_nueva
    if casa_activa:
        if _texto_red(casa_nombre, 32) is None:
            return False, "wifi_casa"
        if _clave(casa_clave, True) is None:
            return False, "wifi_casa"
    else:
        if casa_nombre and _texto_red(casa_nombre, 32) is None:
            return False, "wifi_casa"
        if casa_clave and _clave(casa_clave, True) is None:
            return False, "wifi_casa"
    if "versiones_prueba" in datos:
        prueba = bool(datos.get("versiones_prueba"))
    else:
        prueba = bool(anterior.get("versiones_prueba", False))
    return True, {
        "nombre_red": red,
        "clave_red": clave,
        "wifi_casa_activo": casa_activa,
        "wifi_casa_nombre": casa_nombre if casa_activa or casa_nombre else "",
        "wifi_casa_clave": casa_clave,
        "ajuste_ms": ajuste,
        "nombre": aparato,
        "nombre_propio": propio,
        "versiones_prueba": prueba,
    }


def cargar(disco):
    if not disco.existe(ARCHIVO):
        return fabrica()
    try:
        datos = json.loads(disco.leer(ARCHIVO).decode("utf-8"))
    except (OSError, ValueError, UnicodeError):
        return fabrica()
    ok, resultado = validar(datos, datos if isinstance(datos, dict) else fabrica())
    if not ok:
        return fabrica()
    return resultado


def guardar(disco, ajustes):
    disco.escribir(ARCHIVO, json.dumps(ajustes))


def cambia_la_red(antes, despues):
    claves = (
        "nombre_red",
        "clave_red",
        "wifi_casa_activo",
        "wifi_casa_nombre",
        "wifi_casa_clave",
    )
    for clave in claves:
        if antes.get(clave) != despues.get(clave):
            return True
    return False


def vista_publica(ajustes):
    """Ajustes que se pueden enseñar. Nunca incluye claves."""
    return {
        "nombre_red": ajustes.get("nombre_red", ""),
        "wifi_casa_activo": bool(ajustes.get("wifi_casa_activo", False)),
        "wifi_casa_nombre": ajustes.get("wifi_casa_nombre", ""),
        "ajuste_ms": int(ajustes.get("ajuste_ms", 0)),
        "nombre": filtrar_nombre(ajustes.get("nombre") or ""),
        "versiones_prueba": bool(ajustes.get("versiones_prueba", False)),
    }
