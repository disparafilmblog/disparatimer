# DisparaTimer — qué hacer con cada paquete UDP.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

import dt_protocolo
import dt_red



def _mascara_ap(ctx):
    try:
        cfg = ctx.ap.ifconfig()
        if len(cfg) > 1 and cfg[1]:
            return cfg[1]
    except Exception:
        pass
    return "255.255.255.0"


def en_red_propia(ctx, origen):
    """El idioma clásico solo se acepta desde la red del temporizador."""
    try:
        ip = origen[0]
        propia = ctx.ap.ifconfig()[0]
    except Exception:
        return True
    if not propia:
        return True
    return dt_red.misma_subred(ip, propia, _mascara_ap(ctx))


def procesar_udp(ctx, datos, origen):
    """Ejecuta una orden.

    Devuelve los bytes de respuesta, o None si el paquete es clásico
    (en ese caso no se contesta, como el firmware original).
    """
    orden = dt_protocolo.analizar(datos)
    tipo = orden["tipo"]
    if tipo == "clasico":
        if not en_red_propia(ctx, origen):
            return None
        if ctx.exposicion.activa:
            ctx.exposicion.cancelar_por_clasico()
        ctx.reles.intercambiar()
        ctx.destino_fin = None
        return None
    if tipo == "error":
        return dt_protocolo.texto_error(orden["motivo"]).encode("utf-8")
    if tipo == "version":
        return dt_protocolo.texto_version(
            ctx.version, ctx.protocolo, ctx.chip
        ).encode("utf-8")
    if tipo == "estado":
        modo = dt_protocolo.describir_estado(ctx.exposicion, ctx.reles)
        return dt_protocolo.texto_estado(modo).encode("utf-8")
    if tipo == "parar":
        ctx.exposicion.parar()
        ctx.destino_fin = None
        return dt_protocolo.texto_parar().encode("utf-8")
    if tipo == "exponer":
        ok, motivo, milis = ctx.exposicion.iniciar(orden["segundos"])
        if not ok:
            return dt_protocolo.texto_error(motivo).encode("utf-8")
        ctx.destino_fin = origen
        return dt_protocolo.texto_exponer(orden["segundos"], milis).encode("utf-8")
    return None


def mensaje_fin(ctx):
    """Si la exposición terminó, devuelve (destino, bytes) o None."""
    ctx.exposicion.vigilar()
    pedido = ctx.exposicion.tomar_fin()
    if not pedido or ctx.destino_fin is None:
        if pedido:
            ctx.exposicion.fin_pendiente = False
        return None
    destino = ctx.destino_fin
    ctx.destino_fin = None
    return destino, dt_protocolo.texto_fin(pedido).encode("utf-8")
