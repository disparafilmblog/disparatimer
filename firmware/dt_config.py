# DisparaTimer — ajustes guardados en la Pico.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Ajustes de red y de calibración.

Los valores de fábrica coinciden con las unidades ya vendidas:
red DISPARATIMER, clave DISPARAFILM. El repositorio original de
visogonzalez usaba el nombre DISPARA; no se cambia el de fábrica
para que los móviles que ya están configurados sigan entrando.
"""

import json

ARCHIVO = "config.json"
AJUSTE_MIN = -2000
AJUSTE_MAX = 2000


def fabrica():
    return {
        "nombre_red": "DISPARATIMER",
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


def filtrar_nombre(valor):
    """Deja solo letras, números y guiones, máximo 20. El espacio pasa a guion."""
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
        if len(letras) >= NOMBRE_MAX:
            break
    return "".join(letras)


def validar(datos, anterior):
    """Devuelve (True, ajustes) o (False, motivo).

    Los campos que no vienen se dejan como estaban. Una clave de red
    en blanco conserva la anterior.
    """
    if not isinstance(datos, dict) or not isinstance(anterior, dict):
        return False, "json"
    if "nombre_red" in datos:
        nombre = _texto_red(datos.get("nombre_red", ""), 32)
        if nombre is None:
            return False, "nombre_red"
    else:
        nombre = anterior.get("nombre_red") or "DISPARATIMER"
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
        aparato = filtrar_nombre(crudo)
        if not aparato and crudo.strip():
            return False, "nombre"
    else:
        aparato = filtrar_nombre(anterior.get("nombre") or "")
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
    if "wifi_casa_clave" not in datos:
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
        "nombre_red": nombre,
        "clave_red": clave,
        "wifi_casa_activo": casa_activa,
        "wifi_casa_nombre": casa_nombre if casa_activa or casa_nombre else "",
        "wifi_casa_clave": casa_clave,
        "ajuste_ms": ajuste,
        "nombre": aparato,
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
