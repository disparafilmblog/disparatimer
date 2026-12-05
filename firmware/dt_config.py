# DisparaTimer — ajustes guardados en la Pico.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Ajustes de red y de calibración.

La red Wi-Fi propia es DT- más el nombre. Una placa nueva, sin
config.json, usa DT-DISPARATIMER. La clave de fábrica sigue siendo
DISPARAFILM. Un nombre que ya está en el archivo (el automático
DT- y 4 cifras, o uno escrito en la página) no se toca al actualizar
ni al reiniciar. disparatimer.local y 192.168.4.1 no cambian.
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
    """El nombre ya guardado. No lo cambia por el de fábrica."""
    previa = ((ajustes or {}).get("nombre_red") or "").strip()
    if previa.upper().startswith(PREFIJO_RED):
        previa = previa[len(PREFIJO_RED):]
    if previa:
        return previa
    return filtrar_nombre((ajustes or {}).get("nombre") or "", 32)


def preparar_arranque(ajustes, sufijo=None):
    """Nombre de la red al encender. No sustituye uno que ya existía.

    Sin archivo, el de fábrica es DT-DISPARATIMER. Si el archivo de una
    placa vieja no trae nombre, se usa DT- y las 4 cifras de la MAC y
    hay que guardarlo una vez.
    """
    previa = (ajustes.get("nombre_red") or "").strip()
    if previa:
        ajustes["nombre_red"] = previa
        return previa
    nombre = filtrar_nombre(ajustes.get("nombre") or "")
    if nombre:
        ssid = ssid_de(nombre)
        ajustes["nombre"] = ssid[len(PREFIJO_RED):] if ssid.startswith(PREFIJO_RED) else nombre
        ajustes["nombre_propio"] = True
    elif ajustes.get("_nombre_por_mac") and sufijo and _es_hex4(str(sufijo)):
        ssid = PREFIJO_RED + str(sufijo).upper()
        ajustes["nombre"] = ssid[len(PREFIJO_RED):]
        ajustes["nombre_propio"] = False
    else:
        ssid = SSID_FABRICA
        ajustes["nombre"] = ""
        ajustes["nombre_propio"] = False
    ajustes["nombre_red"] = ssid
    return ssid


def hay_que_guardar_nombre(antes, ajustes):
    """True solo si el arranque tuvo que rellenar un nombre que no estaba."""
    return (antes or "") != (ajustes.get("nombre_red") or "")


def para_disco(ajustes):
    """Lo que se escribe en config.json. Sin marcas internas."""
    limpio = {}
    for clave in (
        "nombre_red",
        "clave_red",
        "wifi_casa_activo",
        "wifi_casa_nombre",
        "wifi_casa_clave",
        "ajuste_ms",
        "nombre",
        "nombre_propio",
        "versiones_prueba",
    ):
        if clave in ajustes:
            limpio[clave] = ajustes[clave]
    return limpio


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
        # Vacío: la persona pide el nombre de fábrica. Cualquier otro
        # texto, también las 4 cifras viejas, se queda tal cual.
        if texto:
            red = ssid_de(texto)
            aparato = red[len(PREFIJO_RED):] if red.startswith(PREFIJO_RED) else texto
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
        if not limpio:
            red = SSID_FABRICA
            aparato = ""
            propio = False
        else:
            red = ssid_de(limpio)
            aparato = red[len(PREFIJO_RED):] if red.startswith(PREFIJO_RED) else limpio
            propio = True
    else:
        propio = bool(anterior.get("nombre_propio"))
        aparato = filtrar_nombre(anterior.get("nombre") or "")
        red = (anterior.get("nombre_red") or "").strip() or SSID_FABRICA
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


def _conservar(datos):
    """Un config ya escrito: nombre, claves y Wi-Fi se quedan."""
    base = fabrica()
    red = datos.get("nombre_red")
    if isinstance(red, str) and red.strip():
        base["nombre_red"] = red.strip()
    else:
        base["nombre_red"] = ""
    clave = datos.get("clave_red")
    if isinstance(clave, str) and clave != "":
        base["clave_red"] = clave
    if "wifi_casa_activo" in datos:
        base["wifi_casa_activo"] = bool(datos.get("wifi_casa_activo"))
    casa_nombre = datos.get("wifi_casa_nombre")
    if isinstance(casa_nombre, str):
        base["wifi_casa_nombre"] = casa_nombre.strip()
    casa_clave = datos.get("wifi_casa_clave")
    if isinstance(casa_clave, str):
        base["wifi_casa_clave"] = casa_clave
    try:
        ajuste = int(datos.get("ajuste_ms", 0))
    except (TypeError, ValueError):
        ajuste = 0
    if ajuste < AJUSTE_MIN or ajuste > AJUSTE_MAX:
        ajuste = 0
    base["ajuste_ms"] = ajuste
    base["nombre"] = filtrar_nombre(datos.get("nombre") or "")
    if "nombre_propio" in datos:
        base["nombre_propio"] = bool(datos.get("nombre_propio"))
    if "versiones_prueba" in datos:
        base["versiones_prueba"] = bool(datos.get("versiones_prueba"))
    if not base["nombre_red"] and not base["nombre"]:
        # Placa vieja sin nombre en el archivo: al arrancar se toma DT- y la MAC.
        base["_nombre_por_mac"] = True
    return base


def cargar(disco):
    if not disco.existe(ARCHIVO):
        return fabrica()
    try:
        datos = json.loads(disco.leer(ARCHIVO).decode("utf-8"))
    except (OSError, ValueError, UnicodeError):
        return fabrica()
    if not isinstance(datos, dict):
        return fabrica()
    return _conservar(datos)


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
