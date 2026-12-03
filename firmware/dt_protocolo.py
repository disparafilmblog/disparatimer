# DisparaTimer — lectura de órdenes UDP.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Órdenes de texto y el modo clásico.

Un paquete que no es una orden conocida se marca como «clasico»:
el programa intercambia los dos relés y no responde, igual que el
firmware original de visogonzalez.
"""

PUERTO = 5005
MIN_SEGUNDOS = 0.001
MAX_SEGUNDOS = 999.999
VERBOS = ("VERSION", "EXPONER", "PARAR", "ESTADO", "FOCUS")


def _numero(texto):
    texto = texto.strip().replace(",", ".")
    if not texto or texto.count(".") > 1:
        return None
    permitido = "0123456789."
    for caracter in texto:
        if caracter not in permitido:
            return None
    if texto == ".":
        return None
    try:
        return float(texto)
    except ValueError:
        return None


def analizar(datos):
    """Devuelve un diccionario con la clave «tipo».

    tipos: clasico, version, exponer, parar, estado, focus, error.
    """
    if not datos:
        return {"tipo": "clasico"}
    try:
        texto = datos.decode("utf-8")
    except UnicodeError:
        return {"tipo": "clasico"}
    texto = texto.strip()
    if not texto:
        return {"tipo": "clasico"}
    partes = texto.split(None, 1)
    verbo = partes[0].upper()
    resto = partes[1] if len(partes) > 1 else ""
    if verbo not in VERBOS:
        return {"tipo": "clasico"}
    if verbo == "VERSION":
        if resto.strip():
            return {"tipo": "error", "motivo": "orden"}
        return {"tipo": "version"}
    if verbo == "PARAR":
        if resto.strip():
            return {"tipo": "error", "motivo": "orden"}
        return {"tipo": "parar"}
    if verbo == "ESTADO":
        if resto.strip():
            return {"tipo": "error", "motivo": "orden"}
        return {"tipo": "estado"}
    if verbo == "FOCUS":
        extra = resto.strip().upper()
        if not extra or extra in ("ON", "1", "SI"):
            return {"tipo": "focus", "encender": True}
        if extra in ("OFF", "0", "NO"):
            return {"tipo": "focus", "encender": False}
        return {"tipo": "error", "motivo": "orden"}
    numero = resto.strip()
    if (not numero) or any(caracter.isspace() for caracter in numero):
        return {"tipo": "error", "motivo": "tiempo"}
    segundos = _numero(numero)
    if segundos is None:
        return {"tipo": "error", "motivo": "tiempo"}
    if segundos < MIN_SEGUNDOS or segundos > MAX_SEGUNDOS:
        return {"tipo": "error", "motivo": "tiempo"}
    return {"tipo": "exponer", "segundos": segundos}


def texto_version(version, protocolo, chip):
    return "OK VERSION {} {} {}".format(version, protocolo, chip)


def texto_exponer(segundos, milisegundos):
    return "OK EXPONER {:.3f} {}".format(segundos, int(milisegundos))


def texto_fin(segundos_texto):
    return "FIN {}".format(segundos_texto)


def texto_parar():
    return "OK PARAR"


def texto_estado(modo):
    return "OK ESTADO {}".format(modo)


def texto_focus(encender):
    return "OK FOCUS {}".format("on" if encender else "off")


def texto_error(motivo):
    return "ERROR {}".format(motivo)


def describir_estado(exposicion, reles):
    if exposicion.activa:
        return "exponiendo {:.3f}".format(exposicion.restante_s())
    if reles.ampliadora_encendida():
        return "manual"
    return "reposo"
