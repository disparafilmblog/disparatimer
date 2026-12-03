# DisparaTimer — respuestas de la página y de la API.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

import json

import dt_actualizacion
import dt_config
import dt_pagina
import dt_protocolo


def _json(codigo, obj, reiniciar=False):
    cuerpo = json.dumps(obj).encode("utf-8")
    return codigo, "application/json; charset=utf-8", cuerpo, reiniciar


def _ips(ctx):
    ip_propia = "192.168.4.1"
    ip_casa = ""
    try:
        ip_propia = ctx.ap.ifconfig()[0]
    except Exception:
        pass
    try:
        if ctx.sta.isconnected():
            ip_casa = ctx.sta.ifconfig()[0]
    except Exception:
        pass
    return ip_propia, ip_casa


def estado(ctx):
    ip_propia, ip_casa = _ips(ctx)
    publica = dt_config.vista_publica(ctx.ajustes)
    modo = dt_protocolo.describir_estado(ctx.exposicion, ctx.reles)
    datos = {
        "version": ctx.version,
        "protocolo": ctx.protocolo,
        "chip": ctx.chip,
        "estado": modo,
        "aviso_red": ctx.aviso_red,
        "ip_propia": ip_propia,
        "ip_casa": ip_casa,
        "wifi_casa_conectada": bool(ip_casa),
    }
    datos.update(publica)
    return datos


# El móvil, al entrar en la red, pide estas rutas para ver si hay internet.
RUTAS_PORTAL = (
    "/generate_204",
    "/gen_204",
    "/hotspot-detect.html",
    "/library/test/success.html",
    "/connecttest.txt",
    "/ncsi.txt",
    "/success.txt",
    "/canonical.html",
    "/fwlink",
)


def atender(ctx, metodo, ruta, cabeceras, cuerpo):
    """Devuelve codigo, tipo, cuerpo, reiniciar."""
    metodo = (metodo or "").upper()
    if metodo == "HEAD":
        metodo = "GET"
    if metodo == "OPTIONS":
        return 204, "text/plain; charset=utf-8", b"", False
    if metodo == "GET" and ruta == "/favicon.ico":
        return 404, "image/x-icon", b"", False
    if metodo == "GET" and ruta in RUTAS_PORTAL:
        return 302, "text/plain; charset=utf-8", b"", False
    if metodo == "GET" and ruta == "/":
        return 200, "text/html; charset=utf-8", dt_pagina.html_pagina(), False
    if metodo == "GET" and ruta == "/api/estado":
        return _json(200, estado(ctx))
    if metodo == "GET" and ruta == "/api/redes":
        return _json(200, {"redes": _redes(ctx)})
    if metodo == "GET" and ruta == "/api/actualizacion":
        return _json(200, _mirar_actualizacion(ctx))
    if metodo == "POST" and ruta == "/api/actualizacion/instalar":
        return _instalar_publicacion(ctx, cuerpo)
    if metodo == "POST" and ruta == "/api/fabrica":
        return _volver_fabrica(ctx)
    if metodo == "POST" and ruta == "/api/ajustes":
        return _guardar_ajustes(ctx, cuerpo)
    if metodo == "POST" and ruta == "/api/reles":
        return _reles(ctx, cuerpo)
    if metodo == "POST" and ruta == "/api/exponer":
        return _exponer(ctx, cuerpo)
    if metodo == "POST" and ruta == "/api/parar":
        ctx.exposicion.parar()
        ctx.destino_fin = None
        return _json(200, {"ok": True, "estado": "reposo"})
    if metodo == "POST" and ruta == "/api/firmware":
        return _firmware(ctx, cabeceras, cuerpo)
    if metodo == "POST" and ruta == "/api/firmware/aplicar":
        return _aplicar(ctx, cuerpo)
    if metodo == "POST" and ruta == "/api/reiniciar":
        ctx.reles.apagar_ampliadora()
        return _json(200, {"ok": True, "reinicio": True}, True)
    return _json(404, {"ok": False, "error": "ruta"})


def _redes(ctx):
    escanear = getattr(ctx, "escanear", None)
    if not escanear:
        return []
    try:
        redes = escanear() or []
    except Exception:
        return []
    return list(redes)


def _mirar_actualizacion(ctx):
    local = ctx.version
    base = {
        "internet": False,
        "version_local": local,
        "version_remota": "",
        "hay_nueva": False,
        "archivos": [],
    }
    tiene = getattr(ctx, "tiene_internet", None)
    leer = getattr(ctx, "leer_url", None)
    if not tiene or not leer or not tiene():
        return base
    cuerpo = None
    try:
        cuerpo = leer(
            "https://api.github.com/repos/disparafilmblog/disparatimer/releases/latest"
        )
    except Exception:
        cuerpo = None
    if not cuerpo:
        base["internet"] = True
        base["error"] = "red"
        return base
    try:
        resumen = dt_actualizacion.resumir_publicacion(local, cuerpo)
    except (ValueError, TypeError):
        base["internet"] = True
        base["error"] = "json"
        return base
    resumen["internet"] = True
    ctx.ultima_publicacion = resumen
    return resumen


def _instalar_publicacion(ctx, cuerpo):
    if _ocupado(ctx):
        return _json(409, {"ok": False, "error": "ocupado"})
    datos = _leer_json(cuerpo) or {}
    archivos = datos.get("archivos")
    if not archivos:
        previa = getattr(ctx, "ultima_publicacion", None) or {}
        archivos = previa.get("archivos")
    if not archivos:
        return _json(400, {"ok": False, "error": "vacio"})
    leer = getattr(ctx, "leer_url", None)
    if not leer:
        return _json(400, {"ok": False, "error": "red"})
    alimentar = getattr(ctx, "alimentar", None)
    sumas = {}
    for item in archivos:
        if item.get("nombre") == "SHA256SUMS.txt" and item.get("url"):
            bajado = leer(item["url"], alimentar)
            if not bajado:
                return _json(400, {"ok": False, "error": "red"})
            sumas = dt_actualizacion.parsear_sumas(bajado)
    nombres = []
    hashes = {}
    for item in archivos:
        nombre = item.get("nombre") or ""
        if nombre == "boot.py" or not nombre.endswith(".py"):
            continue
        bajado = leer(item.get("url") or "", alimentar)
        if not bajado:
            return _json(400, {"ok": False, "error": "red"})
        sha = sumas.get(nombre) or item.get("sha256") or ""
        if not sha:
            return _json(400, {"ok": False, "error": "hash"})
        ok, info = dt_actualizacion.guardar_temporal(
            ctx.disco, nombre, bajado, sha, len(bajado)
        )
        if not ok:
            return _json(400, {"ok": False, "error": info})
        nombres.append(nombre)
        hashes[nombre] = info
    ctx.reles.apagar_ampliadora()
    ok, motivo = dt_actualizacion.aplicar(ctx.disco, nombres, hashes)
    if not ok:
        return _json(400, {"ok": False, "error": motivo})
    return _json(200, {"ok": True, "reinicio": True}, True)


def _volver_fabrica(ctx):
    ctx.disco.borrar(dt_config.ARCHIVO)
    try:
        ctx.reles.apagar_ampliadora()
    except Exception:
        pass
    return _json(200, {"ok": True, "reinicio": True}, True)


def _leer_json(cuerpo):
    if not cuerpo:
        return {}
    try:
        datos = json.loads(cuerpo.decode("utf-8"))
    except (UnicodeError, ValueError):
        return None
    if not isinstance(datos, dict):
        return None
    return datos


def _guardar_ajustes(ctx, cuerpo):
    datos = _leer_json(cuerpo)
    if datos is None:
        return _json(400, {"ok": False, "error": "json"})
    ok, resultado = dt_config.validar(datos, ctx.ajustes)
    if not ok:
        return _json(400, {"ok": False, "error": resultado})
    reiniciar = dt_config.cambia_la_red(ctx.ajustes, resultado)
    dt_config.guardar(ctx.disco, resultado)
    ctx.ajustes = resultado
    ctx.exposicion.fijar_ajuste(resultado["ajuste_ms"])
    return _json(200, {"ok": True, "reinicio": reiniciar}, reiniciar)


def _ocupado(ctx):
    return ctx.exposicion.activa


def _reles(ctx, cuerpo):
    if _ocupado(ctx):
        return _json(409, {"ok": False, "error": "ocupado"})
    datos = _leer_json(cuerpo)
    if datos is None:
        return _json(400, {"ok": False, "error": "json"})
    accion = datos.get("accion", "")
    if accion == "ampliadora_on":
        ctx.reles.encender_ampliadora()
    elif accion == "ampliadora_off":
        ctx.reles.apagar_ampliadora()
    elif accion == "intercambiar":
        ctx.reles.intercambiar()
    else:
        return _json(400, {"ok": False, "error": "accion"})
    modo = dt_protocolo.describir_estado(ctx.exposicion, ctx.reles)
    return _json(200, {"ok": True, "estado": modo})


def _exponer(ctx, cuerpo):
    datos = _leer_json(cuerpo)
    if datos is None:
        return _json(400, {"ok": False, "error": "json"})
    try:
        segundos = float(datos.get("segundos"))
    except (TypeError, ValueError):
        return _json(400, {"ok": False, "error": "tiempo"})
    if segundos < dt_protocolo.MIN_SEGUNDOS or segundos > dt_protocolo.MAX_SEGUNDOS:
        return _json(400, {"ok": False, "error": "tiempo"})
    ok, motivo, milis = ctx.exposicion.iniciar(segundos)
    if not ok:
        return _json(409, {"ok": False, "error": motivo})
    ctx.destino_fin = None
    return _json(200, {"ok": True, "milisegundos": milis})


def _firmware(ctx, cabeceras, cuerpo):
    if _ocupado(ctx):
        return _json(409, {"ok": False, "error": "ocupado"})
    nombre = cabeceras.get("x-archivo", "")
    sha = cabeceras.get("x-sha256") or None
    tamano = cabeceras.get("x-tamano")
    if isinstance(cuerpo, str):
        cuerpo = cuerpo.encode("utf-8")
    ok, info = dt_actualizacion.guardar_temporal(
        ctx.disco, nombre, cuerpo, sha, tamano
    )
    if not ok:
        codigo = 413 if info == "tamano" else 400
        return _json(codigo, {"ok": False, "error": info})
    return _json(200, {"ok": True, "archivo": nombre, "sha256": info, "tamano": len(cuerpo)})


def _aplicar(ctx, cuerpo):
    if _ocupado(ctx):
        return _json(409, {"ok": False, "error": "ocupado"})
    datos = _leer_json(cuerpo)
    if datos is None:
        return _json(400, {"ok": False, "error": "json"})
    nombres = datos.get("archivos")
    hashes = datos.get("hashes")
    if nombres is not None and not isinstance(nombres, list):
        return _json(400, {"ok": False, "error": "nombre"})
    if hashes is not None and not isinstance(hashes, dict):
        return _json(400, {"ok": False, "error": "hash"})
    ctx.reles.apagar_ampliadora()
    ok, motivo = dt_actualizacion.aplicar(ctx.disco, nombres, hashes)
    if not ok:
        return _json(400, {"ok": False, "error": motivo})
    return _json(200, {"ok": True, "reinicio": True}, True)
