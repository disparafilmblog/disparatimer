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
    ble = getattr(ctx, "ble", None)
    if ble is not None:
        try:
            datos.update(ble.estado())
        except Exception:
            datos["bluetooth"] = False
            datos["bluetooth_nombre"] = ""
            datos["bluetooth_conectado"] = False
    else:
        datos["bluetooth"] = False
        datos["bluetooth_nombre"] = ""
        datos["bluetooth_conectado"] = False
    datos.update(publica)
    # Las claves no salen. El campo queda vacío y, si se guarda vacío,
    # se conserva la que ya había.
    datos["sufijo"] = dt_config.SUFIJO_MAC
    datos["motivo_red"] = getattr(ctx, "motivo_red", "") or ""
    datos["versiones_prueba"] = bool((ctx.ajustes or {}).get("versiones_prueba", False))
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
            return _json(200, _estado_instalacion(ctx))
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
        return _json(200, _estado_instalacion(ctx))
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


def _consulta_actualizacion(ctx, base):
    """Guarda el último resultado, también cuando falla, para diagnosticar."""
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
        _mem_libre()
        ctx.cache_act = _mirar_actualizacion(ctx)
    finally:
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
    # Siempre la más nueva, una sola. Si no se quieren pruebas y esa
    # es una beta, se pregunta después por la última estable.
    url = dt_actualizacion.URL_LISTA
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
        return _consulta_actualizacion(ctx, base)
    cuerpo = resultado.get("cuerpo") or b""
    era_lista = cuerpo[:1] == b"[" or (
        isinstance(cuerpo, str) and cuerpo[:1] == "["
    )
    try:
        resumen = dt_actualizacion.resumir_publicacion(
            local, resultado["cuerpo"], incluir
        )
    except MemoryError:
        base["error"] = "memoria"
        base["codigo"] = resultado.get("codigo") or 200
        return _consulta_actualizacion(ctx, base)
    except (ValueError, TypeError):
        base["error"] = "json"
        base["codigo"] = resultado.get("codigo") or 200
        return _consulta_actualizacion(ctx, base)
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
    ctx.ultima_publicacion = resumen
    return _consulta_actualizacion(ctx, resumen)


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
    }


ARCHIVO_ENCARGO = "instalacion.encargo"
ARCHIVO_FALLO = "instalacion.error"


def _programar_instalacion(ctx, cuerpo):
    """Guarda el encargo y pide reinicio. La bajada va al arranque siguiente."""
    import dt_actualizacion

    etiqueta, nombres = _plan_corto(cuerpo)
    if etiqueta[:1] in ("v", "V"):
        etiqueta = etiqueta[1:]
    a_bajar = []
    for nombre in nombres:
        if nombre == "SHA256SUMS.txt":
            continue
        if dt_actualizacion.nombre_permitido(nombre) and nombre not in a_bajar:
            a_bajar.append(nombre)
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


def _sincronizar(disco):
    """Deja la escritura en la flash antes de reiniciar o de seguir."""
    if disco is None:
        return
    for nombre in ("sincronizar", "sync"):
        hacer = getattr(disco, nombre, None)
        if hacer:
            try:
                hacer()
            except Exception as error:
                print("Encargo: no sincronice", error)
    try:
        import os

        os.sync()
    except Exception:
        pass


def _leer_encargo(disco):
    import dt_actualizacion

    if not disco.existe(ARCHIVO_ENCARGO):
        return None
    try:
        texto = disco.leer(ARCHIVO_ENCARGO).decode("utf-8")
    except Exception:
        return "corrupto"
    lineas = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if linea:
            lineas.append(linea)
    if len(lineas) < 3 or lineas[0] not in ("0", "1"):
        return "corrupto"
    etiqueta = lineas[1]
    if not etiqueta or len(etiqueta) > 40 or "/" in etiqueta or " " in etiqueta:
        return "corrupto"
    nombres = []
    for nombre in lineas[2:]:
        if nombre in ("boot.py", "SHA256SUMS.txt"):
            continue
        if not dt_actualizacion.nombre_permitido(nombre):
            return "corrupto"
        if nombre not in nombres:
            nombres.append(nombre)
    if not nombres:
        return "corrupto"
    return {"intento": int(lineas[0]), "etiqueta": etiqueta, "nombres": nombres}


def _escribir_encargo(disco, intento, etiqueta, nombres):
    lineas = [str(intento), etiqueta]
    lineas.extend(nombres)
    disco.escribir(ARCHIVO_ENCARGO, ("\n".join(lineas) + "\n").encode("utf-8"))
    _sincronizar(disco)


def _guardar_fallo(disco, motivo, archivo, detalle):
    disco.escribir(
        ARCHIVO_FALLO,
        ((motivo or "red") + "\n" + (archivo or "") + "\n" + (detalle or "") + "\n").encode("utf-8"),
    )
    _sincronizar(disco)
    print("Encargo: fallo", motivo or "red", archivo or "-", detalle or "-")


def leer_fallo_instalacion(disco):
    """Lee el error del arranque. Se queda en la flash hasta el siguiente encargo."""
    if disco is None or not disco.existe(ARCHIVO_FALLO):
        return None
    try:
        lineas = disco.leer(ARCHIVO_FALLO).decode("utf-8", "replace").splitlines()
    except Exception:
        return None
    while len(lineas) < 3:
        lineas.append("")
    return {
        "error": lineas[0].strip(),
        "archivo": lineas[1].strip(),
        "detalle": lineas[2].strip(),
    }


def _abortar_encargo(disco, archivo, motivo, detalle):
    import dt_actualizacion

    dt_actualizacion.descartar_nuevos(disco)
    disco.borrar(ARCHIVO_ENCARGO)
    _guardar_fallo(disco, motivo, archivo, detalle)


def cumplir_encargo(disco, conectar, bajar_texto, bajar_archivo, alimentar=None):
    """Baja el encargo una sola vez. Devuelve reinicio, seguir o nada.

    Se llama al arrancar, antes del Bluetooth y del servidor web.
    El intento se marca en la flash antes de bajar: un reinicio a medias
    no vuelve a empezar.
    """
    import dt_actualizacion

    def comer():
        if alimentar:
            alimentar()

    encargo = _leer_encargo(disco)
    if encargo is None:
        print("Encargo: no hay")
        return "nada"
    if encargo == "corrupto":
        print("Encargo: corrupto")
        disco.borrar(ARCHIVO_ENCARGO)
        _guardar_fallo(disco, "encargo", "", "")
        return "seguir"
    etiqueta = encargo["etiqueta"]
    nombres = encargo["nombres"]
    print("Encargo: leido", etiqueta, "intento", encargo["intento"], "archivos", len(nombres))
    if encargo["intento"] != 0:
        _abortar_encargo(disco, "", "intento", "")
        return "seguir"
    _escribir_encargo(disco, 1, etiqueta, nombres)
    print("Encargo: conectando")
    comer()
    try:
        conectado = bool(conectar())
    except Exception as error:
        conectado = False
        print("Encargo: wifi", error)
    comer()
    if not conectado:
        print("Encargo: wifi no")
        _abortar_encargo(disco, "", "red", "")
        return "seguir"
    print("Encargo: wifi si")
    actual = "SHA256SUMS.txt"
    try:
        comer()
        print("Encargo: bajo", actual)
        texto = bajar_texto(dt_actualizacion.url_de_archivo(etiqueta, actual))
        if not texto:
            _abortar_encargo(disco, actual, "red", "")
            return "seguir"
        sumas = dt_actualizacion.parsear_sumas(texto)
        del texto
        listos = []
        hashes = {}
        for nombre in nombres:
            actual = nombre
            comer()
            print("Encargo: bajo", nombre)
            sha = (sumas.get(nombre) or "").strip()
            if not sha:
                _abortar_encargo(disco, nombre, "hash", "")
                return "seguir"
            resultado = bajar_archivo(
                nombre, dt_actualizacion.url_de_archivo(etiqueta, nombre), sha
            )
            if not resultado[0]:
                detalle = resultado[2] if len(resultado) > 2 else ""
                if resultado[1] == "memoria" and not detalle:
                    detalle = _texto_memoria()
                _abortar_encargo(disco, nombre, resultado[1], detalle)
                return "seguir"
            listos.append(nombre)
            hashes[nombre] = resultado[1]
        disco.borrar(ARCHIVO_ENCARGO)
        _sincronizar(disco)
        ok, motivo = dt_actualizacion.aplicar(disco, listos, hashes)
        _sincronizar(disco)
        if not ok:
            print("Encargo: aplicar", motivo)
            _abortar_encargo(disco, "", motivo, "")
            return "seguir"
        print("Encargo: aplicado")
        return "reinicio"
    except MemoryError:
        _abortar_encargo(disco, actual, "memoria", _texto_memoria())
        return "seguir"
    except Exception as error:
        codigo, detalle = dt_actualizacion.clasificar_error(error)
        if codigo == "memoria":
            detalle = _texto_memoria()
        elif codigo != "interno":
            detalle = ""
        _abortar_encargo(disco, actual, codigo, detalle)
        return "seguir"


def _texto_memoria():
    libre = _mem_libre()
    if libre is None:
        return ""
    return str(libre)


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


