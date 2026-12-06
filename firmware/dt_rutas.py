# DisparaTimer — respuestas de la página y de la API.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

import json

import dt_config
import dt_encargo
import dt_protocolo

ARCHIVO_ENCARGO = dt_encargo.ARCHIVO_ENCARGO
ARCHIVO_FALLO = dt_encargo.ARCHIVO_FALLO
leer_fallo_instalacion = dt_encargo.leer_fallo_instalacion
_sincronizar = dt_encargo.sincronizar
cumplir_encargo = dt_encargo.cumplir_encargo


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
    ble = getattr(ctx, "ble", None)
    if ble is not None:
        try:
            datos.update(ble.estado())
        except Exception:
            datos["bluetooth"] = False
            datos["bluetooth_nombre"] = ""
            datos["bluetooth_conectado"] = False
            datos["bluetooth_pausa"] = False
    else:
        datos["bluetooth"] = False
        datos["bluetooth_nombre"] = ""
        datos["bluetooth_conectado"] = False
        datos["bluetooth_pausa"] = False
    datos.update(publica)
    # La página de esta placa enseña las claves en claro. Una app que
    # guarda sin mandarlas no las borra: el campo vacío conserva la anterior.
    ajustes = ctx.ajustes or {}
    datos["clave_red"] = ajustes.get("clave_red") or ""
    datos["wifi_casa_clave"] = ajustes.get("wifi_casa_clave") or ""
    datos["mdns"] = "disparatimer.local"
    nota = _nota_actualizacion(getattr(ctx, "disco", None))
    if nota:
        datos["actualizado"] = nota
    datos["clave_red_puesta"] = bool((ctx.ajustes or {}).get("clave_red"))
    datos["wifi_casa_clave_puesta"] = bool((ctx.ajustes or {}).get("wifi_casa_clave"))
    datos["sufijo"] = dt_config.SUFIJO_MAC
    datos["motivo_red"] = getattr(ctx, "motivo_red", "") or ""
    datos["versiones_prueba"] = bool((ctx.ajustes or {}).get("versiones_prueba", False))
    import dt_actualizacion

    datos["version_vista"] = dt_actualizacion.texto_version(ctx.version)
    disco = getattr(ctx, "disco", None)
    if disco is not None:
        fallo = leer_fallo_instalacion(disco)
        if fallo:
            datos["instalacion_error"] = fallo["error"]
            datos["instalacion_archivo"] = fallo["archivo"]
            datos["instalacion_detalle"] = fallo["detalle"]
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
    if getattr(ctx, "instalando", False):
        if metodo == "GET" and ruta == "/api/actualizacion/instalar":
            return _respuesta_instalacion(ctx)
        return _json(409, {"ok": False, "error": "ocupado"})
    if metodo == "OPTIONS":
        return 204, "text/plain; charset=utf-8", b"", False
    if metodo == "GET" and ruta == "/favicon.ico":
        return 404, "image/x-icon", b"", False
    if metodo == "GET" and ruta in RUTAS_PORTAL:
        return 302, "text/plain; charset=utf-8", b"", False
    if metodo == "GET" and ruta in ("/", "/estilos.css", "/app.js"):
        import dt_pagina

        est = dt_pagina.estatico(ruta)
        if est is None:
            return _json(404, {"ok": False, "error": "ruta"})
        return 200, est.tipo_archivo, est, False
    if metodo == "GET" and ruta == "/api/estado":
        return _json(200, estado(ctx))
    if metodo == "GET" and ruta == "/api/redes":
        return _json(200, {"redes": _redes(ctx)})
    if metodo == "GET" and ruta == "/api/actualizacion":
        if getattr(ctx, "consulta_diferida", False):
            return _json(200, _programar_consulta(ctx, False))
        return _json(200, _mirar_actualizacion(ctx))
    if metodo == "POST" and ruta == "/api/actualizacion":
        if getattr(ctx, "consulta_diferida", False):
            return _json(200, _programar_consulta(ctx, True))
        return _json(200, _mirar_actualizacion(ctx))
    if metodo == "GET" and ruta == "/api/diagnostico":
        return _json(200, _diagnostico(ctx))
    if metodo == "GET" and ruta == "/api/actualizacion/instalar":
        return _respuesta_instalacion(ctx)
    if metodo == "POST" and ruta == "/api/actualizacion/instalar":
        return _instalar_publicacion(ctx, cuerpo)
    if metodo == "POST" and ruta == "/api/actualizacion/aceptar":
        return _aceptar_nota(ctx)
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


def _leer_nota(disco):
    """La nota se queda hasta que la página pulse Aceptar."""
    import dt_actualizacion

    nombre = dt_actualizacion.ARCHIVO_NOTA
    if disco is None or not disco.existe(nombre):
        return ""
    try:
        texto = disco.leer(nombre).decode("utf-8", "replace").strip()
    except Exception:
        texto = ""
    partes = texto.split()
    if len(partes) >= 2:
        return partes[1]
    return texto


def _nota_actualizacion(disco):
    return _leer_nota(disco)


def _aceptar_nota(ctx):
    """Solo el botón Aceptar de la página borra el aviso."""
    import dt_actualizacion

    disco = getattr(ctx, "disco", None)
    nombre = dt_actualizacion.ARCHIVO_NOTA
    if disco is not None and disco.existe(nombre):
        try:
            disco.borrar(nombre)
        except Exception:
            pass
    return _json(200, {"ok": True})


def _url_del_manifiesto(ctx):
    """GitHub Latest, o la línea de manifiesto.url si se está probando en casa."""
    import dt_actualizacion

    disco = getattr(ctx, "disco", None)
    nombre = dt_actualizacion.ARCHIVO_URL_MANIFIESTO
    if disco is not None and disco.existe(nombre):
        try:
            texto = disco.leer(nombre).decode("utf-8", "replace").strip()
        except Exception:
            texto = ""
        if texto.startswith("http://") or texto.startswith("https://"):
            return texto.split()[0]
    return dt_actualizacion.URL_MANIFIESTO


def _consulta_actualizacion(ctx, base):
    """Guarda el último resultado, también cuando falla, para diagnosticar."""
    import dt_actualizacion

    local = base.get("version_local") or getattr(ctx, "version", "")
    base["version_vista"] = dt_actualizacion.texto_version(local)
    base["remota_vista"] = dt_actualizacion.texto_version(
        base.get("version_remota") or "", base.get("prueba")
    )
    ctx.ultima_consulta = dict(base)
    return base


def _mem_libre():
    try:
        import gc

        gc.collect()
        return gc.mem_free()
    except Exception:
        return None


def _diagnostico(ctx):
    datos = dict(getattr(ctx, "ultima_consulta", None) or {})
    datos["version"] = ctx.version
    import dt_actualizacion

    datos["version_vista"] = dt_actualizacion.texto_version(ctx.version)
    datos["chip"] = getattr(ctx, "chip", "")
    datos["wifi_casa_conectada"] = bool(estado(ctx).get("wifi_casa_conectada"))
    datos["versiones_prueba"] = bool((ctx.ajustes or {}).get("versiones_prueba", False))
    datos["mem_libre"] = _mem_libre()
    if "archivos" in datos:
        datos["archivos"] = [
            item.get("nombre") if isinstance(item, dict) else item
            for item in (datos.get("archivos") or [])
        ]
    return datos


def _programar_consulta(ctx, forzar):
    """Pide la búsqueda y responde ya. El trabajo de GitHub va en el bucle."""
    if forzar:
        ctx.cache_act = None
        ctx.consulta_pedida = True
    if getattr(ctx, "consulta_ocupada", False):
        return _respuesta_pendiente(ctx)
    cache = getattr(ctx, "cache_act", None)
    if cache and not getattr(ctx, "consulta_pedida", False):
        return cache
    tiene = getattr(ctx, "tiene_internet", None)
    if not tiene or not tiene():
        base = _mirar_actualizacion(ctx)
        ctx.cache_act = base
        return base
    ctx.consulta_pedida = True
    return _respuesta_pendiente(ctx)


def _respuesta_pendiente(ctx):
    return {
        "internet": True,
        "pendiente": True,
        "version_local": ctx.version,
        "version_remota": "",
        "hay_nueva": False,
        "archivos": [],
        "error": "",
        "codigo": 0,
        "detalle": "",
        "notas_es": "",
        "notas_en": "",
        "prueba": False,
        "versiones_prueba": bool((ctx.ajustes or {}).get("versiones_prueba", False)),
    }


def ejecutar_consulta_si_toca(ctx):
    """La llama el bucle cuando no hay nadie esperando en la página."""
    if not getattr(ctx, "consulta_pedida", False):
        return
    if getattr(ctx, "exposicion", None) is not None and ctx.exposicion.activa:
        return
    ctx.consulta_pedida = False
    ctx.consulta_ocupada = True
    try:
        import dt_actualizacion

        _mem_libre()
        dt_actualizacion.anunciar_memoria("Busqueda: memoria antes")
        ctx.cache_act = _mirar_actualizacion(ctx)
    finally:
        try:
            import dt_actualizacion

            dt_actualizacion.anunciar_memoria("Busqueda: memoria despues")
        except Exception:
            pass
        ctx.consulta_ocupada = False


def _detalle_de(error):
    """Tipo y argumentos, para /api/diagnostico."""
    return type(error).__name__ + " " + str(getattr(error, "args", ()))


def _mirar_actualizacion(ctx):
    import dt_actualizacion

    local = ctx.version
    incluir = bool((ctx.ajustes or {}).get("versiones_prueba", False))
    base = {
        "internet": False,
        "version_local": local,
        "version_remota": "",
        "hay_nueva": False,
        "archivos": [],
        "error": "sin_internet",
        "codigo": 0,
        "notas_es": "",
        "notas_en": "",
        "prueba": False,
        "versiones_prueba": incluir,
        "detalle": "",
        "pendiente": False,
    }
    tiene = getattr(ctx, "tiene_internet", None)
    if not tiene or not tiene():
        return _consulta_actualizacion(ctx, base)
    base["internet"] = True
    # La ficha pequeña (tamaño y sha256). No el JSON grande de GitHub.
    # Con el canal de prueba se lee primero esa ficha. Si se lee antes
    # la estable y la segunda petición falla, la placa se queda con la
    # estable (más vieja) y dice que ya está al día.
    url_fija = _url_del_manifiesto(ctx)
    personalizada = url_fija != dt_actualizacion.URL_MANIFIESTO
    if incluir and not personalizada:
        url = dt_actualizacion.URL_MANIFIESTO_PRUEBA
    else:
        url = url_fija
    consultar = getattr(ctx, "consultar_url", None)
    leer = getattr(ctx, "leer_url", None)
    resultado = None
    try:
        if consultar:
            resultado = consultar(url)
        elif leer:
            cuerpo = leer(url)
            if cuerpo:
                resultado = {"error": "", "codigo": 200, "cuerpo": cuerpo}
            else:
                resultado = {"error": "red", "codigo": 0, "cuerpo": b""}
        else:
            resultado = {"error": "red", "codigo": 0, "cuerpo": b""}
    except MemoryError as error:
        resultado = {
            "error": "memoria",
            "codigo": 0,
            "cuerpo": b"",
            "detalle": _detalle_de(error),
        }
    except Exception as error:
        codigo, _texto = dt_actualizacion.clasificar_error(error)
        resultado = {
            "error": codigo,
            "codigo": 0,
            "cuerpo": b"",
            "detalle": _detalle_de(error),
        }
    if not resultado or resultado.get("error") or not resultado.get("cuerpo"):
        codigo = (resultado or {}).get("codigo") or 0
        base["codigo"] = codigo
        base["detalle"] = (resultado or {}).get("detalle") or ""
        base["mem_antes"] = (resultado or {}).get("mem_antes")
        base["mem_despues"] = (resultado or {}).get("mem_despues")
        if codigo in (401, 403, 404):
            # Repo privado, sin publicaciones, o la API no deja verlas.
            base["error"] = "no_publicacion"
        else:
            base["error"] = (resultado or {}).get("error") or "red"
        if not (incluir and not personalizada):
            return _consulta_actualizacion(ctx, base)
        cuerpo = b""
    else:
        cuerpo = resultado.get("cuerpo") or b""
        resultado["cuerpo"] = b""
    era_lista = cuerpo[:1] == b"[" or (
        isinstance(cuerpo, str) and cuerpo[:1] == "["
    )
    resumen = None
    if cuerpo:
        try:
            resumen = dt_actualizacion.resumen_de_manifiesto(
                local, cuerpo, url, incluir
            )
            if resumen is None:
                resumen = dt_actualizacion.resumir_publicacion(
                    local, cuerpo, incluir
                )
        except MemoryError:
            base["error"] = "memoria"
            base["codigo"] = resultado.get("codigo") or 200
            return _consulta_actualizacion(ctx, base)
        except (ValueError, TypeError):
            if not (incluir and not personalizada):
                base["error"] = "json"
                base["codigo"] = resultado.get("codigo") or 200
                return _consulta_actualizacion(ctx, base)
            resumen = None
    cuerpo = b""
    if resumen is None and not (incluir and not personalizada):
        codigo = (resultado or {}).get("codigo") or 0
        base["codigo"] = codigo
        base["error"] = (resultado or {}).get("error") or "red"
        if codigo in (401, 403, 404):
            base["error"] = "no_publicacion"
        return _consulta_actualizacion(ctx, base)
    if resumen is not None:
        if not incluir and era_lista and not resumen.get("version_remota"):
            _mem_libre()
            return _mirar_en(ctx, base, dt_actualizacion.URL_ULTIMA, incluir, False)
        resumen["internet"] = True
        resumen["error"] = ""
        resumen["codigo"] = resultado.get("codigo") or 200
        resumen["detalle"] = resultado.get("detalle") or ""
        resumen["mem_antes"] = resultado.get("mem_antes")
        resumen["mem_despues"] = resultado.get("mem_despues")
        resumen["versiones_prueba"] = incluir
        resumen["pendiente"] = False
    if incluir and not personalizada:
        fallo_canal = "" if resumen is not None else (base.get("error") or "red")
        resumen = _quedarse_con_la_mas_nueva(
            ctx, resumen, dt_actualizacion.URL_MANIFIESTO, local, incluir
        )
        if fallo_canal and not (resumen and resumen.get("hay_nueva")):
            base["error"] = fallo_canal
            base["internet"] = True
            base["hay_nueva"] = False
            return _consulta_actualizacion(ctx, base)
    if not resumen:
        base["error"] = base.get("error") or "no_publicacion"
        return _consulta_actualizacion(ctx, base)
    ctx.ultima_publicacion = resumen
    return _consulta_actualizacion(ctx, resumen)


def _quedarse_con_la_mas_nueva(ctx, resumen, url, local, incluir):
    """Segunda ficha, pequeña. Se suelta el texto antes de comparar."""
    import dt_actualizacion

    consultar = getattr(ctx, "consultar_url", None)
    leer = getattr(ctx, "leer_url", None)
    try:
        if consultar:
            resultado = consultar(url)
        elif leer:
            cuerpo = leer(url)
            resultado = (
                {"error": "", "codigo": 200, "cuerpo": cuerpo}
                if cuerpo
                else {"error": "red", "codigo": 0, "cuerpo": b""}
            )
        else:
            return resumen
    except Exception:
        return resumen
    if not resultado or resultado.get("error") or not resultado.get("cuerpo"):
        return resumen
    cuerpo = resultado.get("cuerpo") or b""
    resultado["cuerpo"] = b""
    try:
        candidato = dt_actualizacion.resumen_de_manifiesto(local, cuerpo, url, incluir)
        if candidato is None:
            candidato = dt_actualizacion.resumir_publicacion(local, cuerpo, incluir)
    except Exception:
        return resumen
    cuerpo = b""
    if not candidato or not candidato.get("version_remota"):
        return resumen
    candidato["internet"] = True
    candidato["error"] = ""
    candidato["codigo"] = resultado.get("codigo") or 200
    candidato["detalle"] = ""
    candidato["versiones_prueba"] = incluir
    candidato["pendiente"] = False
    actual = dt_actualizacion.version_a_numeros((resumen or {}).get("version_remota") or "")
    nueva = dt_actualizacion.version_a_numeros(candidato.get("version_remota") or "")
    if resumen is None or (nueva and (not actual or nueva > actual)):
        return candidato
    return resumen


def _mirar_en(ctx, base, url, incluir, puede_seguir):
    """Una segunda pregunta, ya con la primera respuesta soltada."""
    import dt_actualizacion

    consultar = getattr(ctx, "consultar_url", None)
    leer = getattr(ctx, "leer_url", None)
    try:
        if consultar:
            resultado = consultar(url)
        elif leer:
            cuerpo = leer(url)
            resultado = (
                {"error": "", "codigo": 200, "cuerpo": cuerpo}
                if cuerpo
                else {"error": "red", "codigo": 0, "cuerpo": b""}
            )
        else:
            resultado = {"error": "red", "codigo": 0, "cuerpo": b""}
    except MemoryError as error:
        resultado = {
            "error": "memoria",
            "codigo": 0,
            "cuerpo": b"",
            "detalle": _detalle_de(error),
        }
    except Exception as error:
        codigo, _texto = dt_actualizacion.clasificar_error(error)
        resultado = {
            "error": codigo,
            "codigo": 0,
            "cuerpo": b"",
            "detalle": _detalle_de(error),
        }
    if not resultado or resultado.get("error") or not resultado.get("cuerpo"):
        base["codigo"] = (resultado or {}).get("codigo") or 0
        base["detalle"] = (resultado or {}).get("detalle") or ""
        base["error"] = (resultado or {}).get("error") or "red"
        if base["codigo"] in (401, 403, 404):
            base["error"] = "no_publicacion"
        return _consulta_actualizacion(ctx, base)
    try:
        resumen = dt_actualizacion.resumir_publicacion(ctx.version, resultado["cuerpo"], incluir)
    except (MemoryError, ValueError, TypeError):
        base["error"] = "json"
        base["detalle"] = "segunda"
        return _consulta_actualizacion(ctx, base)
    resumen["internet"] = True
    resumen["error"] = ""
    resumen["codigo"] = resultado.get("codigo") or 200
    resumen["detalle"] = resultado.get("detalle") or ""
    resumen["versiones_prueba"] = incluir
    resumen["pendiente"] = False
    ctx.ultima_publicacion = resumen
    return _consulta_actualizacion(ctx, resumen)


def _fallo_archivo(disco, nombre, motivo, detalle=""):
    import dt_actualizacion

    dt_actualizacion.descartar_nuevos(disco)
    datos = {"ok": False, "error": motivo or "red", "archivo": nombre}
    if detalle:
        datos["detalle"] = detalle
    return _json(400, datos)


def _instalar_en_flash(ctx, archivos):
    """Baja cada archivo a la flash. Si uno falla, no cambia nada."""
    import dt_actualizacion

    alimentar = getattr(ctx, "alimentar", None)
    texto = None
    for item in archivos:
        if item.get("nombre") == "SHA256SUMS.txt" and item.get("url"):
            try:
                texto = ctx.bajar_texto(item["url"], alimentar)
            except MemoryError:
                return _fallo_archivo(ctx.disco, "SHA256SUMS.txt", "memoria")
            except Exception as error:
                codigo, detalle = dt_actualizacion.clasificar_error(error)
                return _fallo_archivo(
                    ctx.disco,
                    "SHA256SUMS.txt",
                    codigo,
                    detalle if codigo == "interno" else "",
                )
            break
    if not texto:
        return _fallo_archivo(ctx.disco, "SHA256SUMS.txt", "red")
    sumas = dt_actualizacion.parsear_sumas(texto)
    nombres = []
    hashes = {}
    for item in archivos:
        nombre = item.get("nombre") or ""
        if nombre == "boot.py" or not dt_actualizacion.nombre_permitido(nombre):
            continue
        sha = sumas.get(nombre) or item.get("sha256") or ""
        try:
            resultado = ctx.bajar_archivo(nombre, item.get("url") or "", sha, alimentar)
        except MemoryError:
            return _fallo_archivo(ctx.disco, nombre, "memoria")
        except Exception as error:
            codigo, detalle = dt_actualizacion.clasificar_error(error)
            return _fallo_archivo(
                ctx.disco, nombre, codigo, detalle if codigo == "interno" else ""
            )
        if not resultado[0]:
            detalle = resultado[2] if len(resultado) > 2 else ""
            return _fallo_archivo(ctx.disco, nombre, resultado[1], detalle)
        info = resultado[1]
        nombres.append(nombre)
        hashes[nombre] = info
    ctx.reles.apagar_ampliadora()
    ok, motivo = dt_actualizacion.aplicar(ctx.disco, nombres, hashes)
    if not ok:
        return _fallo_archivo(ctx.disco, "", motivo)
    return _json(200, {"ok": True, "reinicio": True}, True)


def _etiqueta_de_url(url):
    marca = "/releases/download/"
    pos = (url or "").find(marca)
    if pos < 0:
        return ""
    resto = url[pos + len(marca) :]
    etiqueta, _barra, _nombre = resto.partition("/")
    if etiqueta[:1] in ("v", "V"):
        etiqueta = etiqueta[1:]
    return etiqueta


def _plan_corto(cuerpo):
    """Solo la etiqueta y los nombres. Las direcciones largas no se guardan."""
    datos = _leer_json(cuerpo) or {}
    etiqueta = str(datos.get("etiqueta") or "").strip()
    nombres = []
    crudos = datos.get("nombres")
    if not crudos:
        crudos = datos.get("archivos") or []
    for item in crudos:
        if isinstance(item, str):
            nombre = item
            url = ""
        else:
            nombre = item.get("nombre") or ""
            url = item.get("url") or ""
        if not etiqueta and url:
            etiqueta = _etiqueta_de_url(url)
        if nombre and nombre != "boot.py" and nombre not in nombres:
            nombres.append(nombre)
    return etiqueta, nombres


def _respuesta_instalacion(ctx):
    datos = _estado_instalacion(ctx)
    reiniciar = bool(datos.pop("_reiniciar", False))
    return _json(200, datos, reiniciar)


def _estado_instalacion(ctx):
    trabajo = getattr(ctx, "instalacion", None)
    if not trabajo:
        base = {
            "ok": True,
            "pendiente": False,
            "bajando": False,
            "estado": "reposo",
            "archivo": "",
            "hecho": 0,
            "total": 0,
            "error": "",
            "detalle": "",
            "reinicio": False,
        }
        fallo = leer_fallo_instalacion(getattr(ctx, "disco", None))
        if fallo and fallo.get("error"):
            base["ok"] = False
            base["estado"] = "error"
            base["error"] = fallo["error"]
            base["archivo"] = fallo["archivo"]
            base["detalle"] = fallo["detalle"]
        return base
    reiniciar = bool(trabajo.get("reinicio")) and not trabajo.get("aviso_dado")
    if reiniciar:
        trabajo["aviso_dado"] = True
    return {
        "ok": not trabajo.get("error"),
        "pendiente": bool(trabajo.get("pendiente")),
        "bajando": bool(trabajo.get("bajando")),
        "estado": trabajo.get("fase") or "reposo",
        "archivo": trabajo.get("archivo") or "",
        "hecho": int(trabajo.get("hecho") or 0),
        "total": int(trabajo.get("total") or 0),
        "error": trabajo.get("error") or "",
        "detalle": trabajo.get("detalle") or "",
        "reinicio": bool(trabajo.get("reinicio")),
        "_reiniciar": reiniciar,
    }


def _anotar_memoria_descarga(trabajo):
    import dt_actualizacion

    libre = dt_actualizacion.mem_libre()
    if libre is None:
        return
    previo = trabajo.get("mem_min")
    if previo is None or libre < previo:
        trabajo["mem_min"] = libre
    print("Descarga: memoria", libre)


def _hecho_previo(trabajo):
    hecho = 0
    indice = int(trabajo.get("indice") or 0)
    for previo in (trabajo.get("archivos") or [])[:indice]:
        hecho += int(previo.get("tamano") or 0)
    return hecho


def _pausar(ms, alimentar):
    """Espera en la placa, alimentando el perro. En el ordenador no espera."""
    try:
        import time

        dormir = time.sleep_ms
    except Exception:
        return
    falta = int(ms)
    while falta > 0:
        if alimentar:
            try:
                alimentar()
            except Exception:
                pass
        paso = 200 if falta > 200 else falta
        try:
            dormir(paso)
        except Exception:
            return
        falta -= paso


_ERRORES_CON_REINTENTO = ("dns", "tiempo", "red", "tls")


def _puede_reintentar(ctx, trabajo, motivo):
    """Hasta 3 veces el mismo archivo, con un segundo entre medias."""
    if motivo not in _ERRORES_CON_REINTENTO:
        return False
    hechos = int(trabajo.get("intentos") or 0) + 1
    trabajo["intentos"] = hechos
    if hechos >= 3:
        return False
    trabajo["hecho"] = _hecho_previo(trabajo)
    _pausar(1000, getattr(ctx, "alimentar", None))
    return True


def _fallar_descarga(ctx, trabajo, archivo, motivo, detalle):
    # Los archivos ya comprobados se quedan: Reintentar sigue por el que falló.
    ctx.descarga_pedida = False
    ctx.instalando = False
    trabajo["fase"] = "error"
    trabajo["bajando"] = False
    trabajo["pendiente"] = False
    trabajo["error"] = motivo or "red"
    trabajo["archivo"] = archivo or ""
    trabajo["detalle"] = detalle or ""
    _anotar_memoria_descarga(trabajo)
    print("Descarga: memoria minima", trabajo.get("mem_min"))


def _cerrar_descarga(ctx, trabajo):
    import dt_actualizacion

    ctx.descarga_pedida = False
    nombres = [item["nombre"] for item in trabajo.get("archivos") or []]
    hashes = {}
    for item in trabajo.get("archivos") or []:
        hashes[item["nombre"]] = item["sha256"]
    ok, motivo = dt_actualizacion.aplicar(ctx.disco, nombres, hashes)
    if not ok:
        _fallar_descarga(ctx, trabajo, "", motivo, "")
        return
    anterior = ctx.version or ""
    nuevo = trabajo.get("etiqueta") or ""
    try:
        ctx.disco.escribir(
            dt_actualizacion.ARCHIVO_NOTA,
            (anterior + " " + nuevo + "\n").encode("utf-8"),
        )
    except Exception:
        pass
    trabajo["fase"] = "descargada"
    trabajo["bajando"] = False
    trabajo["pendiente"] = False
    trabajo["hecho"] = trabajo.get("total") or 0
    trabajo["reinicio"] = True
    trabajo["error"] = ""
    _anotar_memoria_descarga(trabajo)
    print("Descarga: memoria minima", trabajo.get("mem_min"))


def ejecutar_descarga_si_toca(ctx):
    """Baja un archivo y vuelve al bucle, para que la página vea el avance."""
    if not getattr(ctx, "descarga_pedida", False):
        return
    trabajo = getattr(ctx, "instalacion", None)
    if not trabajo or trabajo.get("fase") != "bajando":
        ctx.descarga_pedida = False
        return
    if getattr(ctx, "exposicion", None) is not None and ctx.exposicion.activa:
        return
    archivos = trabajo.get("archivos") or []
    indice = int(trabajo.get("indice") or 0)
    if indice >= len(archivos):
        _cerrar_descarga(ctx, trabajo)
        return
    item = archivos[indice]
    trabajo["archivo"] = item.get("nombre") or ""
    _anotar_memoria_descarga(trabajo)
    bajar = getattr(ctx, "bajar_archivo", None)
    if not bajar:
        _fallar_descarga(ctx, trabajo, trabajo["archivo"], "red", "")
        return
    try:
        import dt_bajar

        def avanzar(n):
            trabajo["hecho"] = int(trabajo.get("hecho") or 0) + int(n or 0)
            tope = int(trabajo.get("total") or 0)
            if tope and trabajo["hecho"] > tope:
                trabajo["hecho"] = tope

        dt_bajar.fijar_avance(avanzar)
        resultado = bajar(item["nombre"], item["url"], item["sha256"])
    except MemoryError:
        _fallar_descarga(ctx, trabajo, trabajo["archivo"], "memoria", "")
        return
    except Exception as error:
        import dt_actualizacion

        codigo, detalle = dt_actualizacion.clasificar_error(error)
        if _puede_reintentar(ctx, trabajo, codigo):
            return
        _fallar_descarga(ctx, trabajo, trabajo["archivo"], codigo, detalle)
        return
    finally:
        try:
            import dt_bajar

            dt_bajar.fijar_avance(None)
        except Exception:
            pass
    if not resultado or not resultado[0]:
        motivo = resultado[1] if resultado and len(resultado) > 1 else "red"
        detalle = resultado[2] if resultado and len(resultado) > 2 else ""
        if _puede_reintentar(ctx, trabajo, motivo):
            return
        _fallar_descarga(ctx, trabajo, trabajo["archivo"], motivo, detalle)
        return
    trabajo["intentos"] = 0
    trabajo["indice"] = indice + 1
    hecho = 0
    for previo in archivos[: trabajo["indice"]]:
        hecho += int(previo.get("tamano") or 0)
    trabajo["hecho"] = hecho
    _anotar_memoria_descarga(trabajo)
    if trabajo["indice"] >= len(archivos):
        _cerrar_descarga(ctx, trabajo)


def _ya_comprobado(disco, nombre, sha):
    if not disco.existe(nombre + ".nuevo"):
        return False
    crudo = disco.leer(nombre + ".sha256") or b""
    try:
        texto = crudo.decode().strip().lower()
    except Exception:
        return False
    return bool(sha) and texto == sha.strip().lower()


def _empezar_descarga(ctx, etiqueta):
    """Usa la ficha ya leída. No rearranca hasta que todo está comprobado."""
    import dt_actualizacion

    dt_actualizacion.vaciar_ips()
    anterior = (getattr(ctx, "instalacion", None) or {}).get("etiqueta") or ""
    if anterior and anterior != etiqueta:
        dt_actualizacion.descartar_nuevos(ctx.disco)
    previa = getattr(ctx, "ultima_publicacion", None) or {}
    crudos = dt_actualizacion.archivos_a_bajar(previa.get("archivos") or [])
    archivos = []
    total = 0
    for item in crudos:
        if not isinstance(item, dict):
            continue
        nombre = item.get("nombre") or ""
        try:
            tam = int(item.get("tamano") or 0)
        except (TypeError, ValueError):
            tam = 0
        sha = (item.get("sha256") or "").strip()
        url = item.get("url") or ""
        if tam <= 0 or not sha or not url:
            continue
        archivos.append({"nombre": nombre, "tamano": tam, "sha256": sha, "url": url})
        total += tam
    if not etiqueta or not archivos:
        return None
    indice = 0
    hecho = 0
    while indice < len(archivos) and _ya_comprobado(
        ctx.disco, archivos[indice]["nombre"], archivos[indice]["sha256"]
    ):
        hecho += int(archivos[indice]["tamano"] or 0)
        indice += 1
    ctx.instalacion = {
        "fase": "bajando",
        "pendiente": True,
        "bajando": True,
        "hecho": hecho,
        "total": total,
        "archivo": "",
        "error": "",
        "detalle": "",
        "reinicio": False,
        "indice": indice,
        "intentos": 0,
        "archivos": archivos,
        "etiqueta": etiqueta,
        "mem_min": None,
    }
    ctx.descarga_pedida = True
    ctx.instalando = True
    return _json(200, {
        "ok": True,
        "pendiente": True,
        "hecho": hecho,
        "total": total,
        "estado": "bajando",
        "version": etiqueta,
    })


def _programar_instalacion(ctx, cuerpo):
    """Guarda el encargo y pide reinicio. La bajada va al arranque siguiente."""
    import dt_actualizacion

    etiqueta, nombres = _plan_corto(cuerpo)
    if etiqueta[:1] in ("v", "V"):
        etiqueta = etiqueta[1:]
    pedido = _leer_json(cuerpo) or {}
    if pedido.get("de_nuevo"):
        fresco = _mirar_actualizacion(ctx)
        if not fresco or not fresco.get("hay_nueva"):
            return _json(200, {
                "ok": False,
                "error": (fresco or {}).get("error") or "sin_nueva",
            })
        etiqueta = fresco.get("version_remota") or etiqueta
        if etiqueta[:1] in ("v", "V"):
            etiqueta = etiqueta[1:]
    else:
        previa = getattr(ctx, "ultima_publicacion", None) or {}
        if "hay_nueva" in previa and not previa.get("hay_nueva"):
            return _json(200, {"ok": False, "error": "sin_nueva"})
    local = getattr(ctx, "version", None) or ""
    if local[:1] in ("v", "V"):
        local = local[1:]
    if etiqueta and local and etiqueta == local:
        return _json(200, {"ok": False, "error": "sin_nueva"})
    directa = _empezar_descarga(ctx, etiqueta)
    if directa is not None:
        return directa
    a_bajar = []
    for nombre in nombres:
        if nombre == "SHA256SUMS.txt":
            continue
        if dt_actualizacion.nombre_permitido(nombre) and nombre not in a_bajar:
            a_bajar.append(nombre)
    a_bajar = dt_actualizacion.sin_el_py_si_hay_mpy(a_bajar)
    if not etiqueta or not a_bajar or len(etiqueta) > 40 or "/" in etiqueta:
        return _json(400, {"ok": False, "error": "vacio"})
    lineas = ["0", etiqueta]
    lineas.extend(a_bajar)
    ctx.disco.escribir(ARCHIVO_ENCARGO, ("\n".join(lineas) + "\n").encode("utf-8"))
    if ctx.disco.existe(ARCHIVO_FALLO):
        ctx.disco.borrar(ARCHIVO_FALLO)
    _sincronizar(ctx.disco)
    print("Encargo: guardado", etiqueta, len(a_bajar))
    return _json(200, {"ok": True, "pendiente": True, "reinicio": True}, True)



def _instalar_publicacion(ctx, cuerpo):
    import dt_actualizacion

    if _ocupado(ctx):
        return _json(409, {"ok": False, "error": "ocupado"})
    if getattr(ctx, "instalar_diferido", False):
        return _programar_instalacion(ctx, cuerpo)
    datos = _leer_json(cuerpo) or {}
    archivos = datos.get("archivos")
    if not archivos:
        previa = getattr(ctx, "ultima_publicacion", None) or {}
        archivos = previa.get("archivos")
    if not archivos:
        return _json(400, {"ok": False, "error": "vacio"})
    archivos = dt_actualizacion.sin_el_py_si_hay_mpy(archivos)
    if getattr(ctx, "bajar_archivo", None) and getattr(ctx, "bajar_texto", None):
        return _instalar_en_flash(ctx, archivos)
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
        if nombre == "boot.py" or not dt_actualizacion.nombre_permitido(nombre):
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
    nombre_ble = resultado.get("nombre_red") or ""
    ble = getattr(ctx, "ble", None)
    if nombre_ble and ble is not None:
        try:
            ble.fijar_nombre(nombre_ble)
        except Exception:
            pass
    return _json(
        200,
        {
            "ok": True,
            "reinicio": reiniciar,
            "nombre": resultado.get("nombre") or "",
            "nombre_red": resultado.get("nombre_red") or "",
        },
        reiniciar,
    )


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


