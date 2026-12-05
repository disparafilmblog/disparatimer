# DisparaTimer — bajar una actualización al arrancar, con la memoria aún entera.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.

"""Solo el encargo. No importa la página, el Bluetooth ni el servidor web.

Se llama al principio del arranque, antes de esos módulos. Si se cargan
antes, el montón queda troceado y el TLS de GitHub no cabe.
"""

ARCHIVO_ENCARGO = "instalacion.encargo"
ARCHIVO_FALLO = "instalacion.error"


def preparar_bytecode(disco, version):
    """Si faltan los .mpy, encarga bajarlos de la versión que acaba de entrar.

    Una placa 1.0.2, 1.0.4 o 1.0.5 solo baja los .py que ya conocía.
    Este encargo, al arrancar el puente, trae el bytecode y borra esos .py.
    """
    import dt_actualizacion

    if disco is None or disco.existe(ARCHIVO_ENCARGO):
        return "nada"
    faltan = []
    for nombre in dt_actualizacion.ARCHIVOS_DE_ETIQUETA:
        if not (nombre.endswith(".mpy") or nombre in dt_actualizacion.ESTATICOS):
            continue
        if not disco.existe(nombre):
            faltan.append(nombre)
    if not faltan:
        return "nada"
    etiqueta = str(version or "").strip()
    if not etiqueta or len(etiqueta) > 40 or "/" in etiqueta or " " in etiqueta:
        return "nada"
    _escribir(disco, 0, etiqueta, faltan)
    print("Encargo: falta bytecode", len(faltan))
    return "pendiente"


def hay():
    try:
        import os

        os.stat(ARCHIVO_ENCARGO)
        return True
    except OSError:
        return False


def sincronizar(disco):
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


def anunciar_memoria(gc):
    """Memoria libre, y el bloque seguido si el puerto lo dice."""
    libre = "-"
    bloque = "-"
    if gc is not None:
        try:
            gc.collect()
        except Exception:
            pass
        pedir = getattr(gc, "mem_free", None)
        if pedir:
            try:
                libre = pedir()
            except Exception:
                libre = "-"
        for nombre in ("max_free", "largest_free"):
            pedir = getattr(gc, nombre, None)
            if not pedir:
                continue
            try:
                bloque = pedir()
                break
            except Exception:
                bloque = "-"
    print("Encargo: memoria", libre, "bloque", bloque)
    if libre == "-":
        return ""
    return str(libre)


def _leer(disco):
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


def _escribir(disco, intento, etiqueta, nombres):
    lineas = [str(intento), etiqueta]
    lineas.extend(nombres)
    disco.escribir(ARCHIVO_ENCARGO, ("\n".join(lineas) + "\n").encode("utf-8"))
    sincronizar(disco)


def _fallo(disco, motivo, archivo, detalle):
    disco.escribir(
        ARCHIVO_FALLO,
        ((motivo or "red") + "\n" + (archivo or "") + "\n" + (detalle or "") + "\n").encode("utf-8"),
    )
    sincronizar(disco)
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


def _abortar(disco, archivo, motivo, detalle):
    import dt_actualizacion

    dt_actualizacion.descartar_nuevos(disco)
    disco.borrar(ARCHIVO_ENCARGO)
    _fallo(disco, motivo, archivo, detalle)


def cumplir_encargo(disco, conectar, bajar_texto, bajar_archivo, alimentar=None, gc=None):
    """Baja el encargo una sola vez. Devuelve reinicio, seguir o nada."""
    import dt_actualizacion

    def comer():
        if alimentar:
            alimentar()

    encargo = _leer(disco)
    if encargo is None:
        print("Encargo: no hay")
        return "nada"
    if encargo == "corrupto":
        print("Encargo: corrupto")
        disco.borrar(ARCHIVO_ENCARGO)
        _fallo(disco, "encargo", "", "")
        return "seguir"
    etiqueta = encargo["etiqueta"]
    nombres = encargo["nombres"]
    print("Encargo: leido", etiqueta, "intento", encargo["intento"], "archivos", len(nombres))
    if encargo["intento"] != 0:
        _abortar(disco, "", "intento", "")
        return "seguir"
    _escribir(disco, 1, etiqueta, nombres)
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
        _abortar(disco, "", "red", "")
        return "seguir"
    print("Encargo: wifi si")
    actual = "SHA256SUMS.txt"
    try:
        comer()
        anunciar_memoria(gc)
        print("Encargo: bajo", actual)
        texto = bajar_texto(dt_actualizacion.url_de_archivo(etiqueta, actual))
        if not texto:
            _abortar(disco, actual, "red", "")
            return "seguir"
        sumas = dt_actualizacion.parsear_sumas(texto)
        del texto
        listos = []
        hashes = {}
        for nombre in nombres:
            actual = nombre
            comer()
            anunciar_memoria(gc)
            print("Encargo: bajo", nombre)
            sha = (sumas.get(nombre) or "").strip()
            if not sha:
                _abortar(disco, nombre, "hash", "")
                return "seguir"
            resultado = bajar_archivo(
                nombre, dt_actualizacion.url_de_archivo(etiqueta, nombre), sha
            )
            if not resultado[0]:
                detalle = resultado[2] if len(resultado) > 2 else ""
                if resultado[1] == "memoria" and not detalle:
                    detalle = anunciar_memoria(gc)
                _abortar(disco, nombre, resultado[1], detalle)
                return "seguir"
            listos.append(nombre)
            hashes[nombre] = resultado[1]
        disco.borrar(ARCHIVO_ENCARGO)
        sincronizar(disco)
        ok, motivo = dt_actualizacion.aplicar(disco, listos, hashes)
        sincronizar(disco)
        if not ok:
            print("Encargo: aplicar", motivo)
            _abortar(disco, "", motivo, "")
            return "seguir"
        print("Encargo: aplicado")
        return "reinicio"
    except MemoryError:
        _abortar(disco, actual, "memoria", anunciar_memoria(gc))
        return "seguir"
    except Exception as error:
        codigo, detalle = dt_actualizacion.clasificar_error(error)
        if codigo == "memoria":
            detalle = anunciar_memoria(gc)
        elif codigo != "interno":
            detalle = ""
        _abortar(disco, actual, codigo, detalle)
        return "seguir"


class _Reloj(object):
    def __init__(self, modulo):
        self.time = modulo

    def ahora(self):
        return self.time.ticks_ms()

    def transcurrido(self, inicio):
        return self.time.ticks_diff(self.time.ticks_ms(), inicio)


def cumplir_al_arranque(alimentar, modulo_time, gc, disco=None, arrancar=None, completar=None, datos_salida=None, bajar_texto=None, bajar_archivo=None):
    """Wi-Fi, perro y bajada. Sin página, sin Bluetooth y sin servidor."""
    if disco is None:
        import dt_archivos

        disco = dt_archivos.Disco()
    if arrancar is None:
        import dt_config
        import dt_red

        ajustes = dt_config.cargar(disco)
        reloj = _Reloj(modulo_time)

        def dormir(ms):
            if alimentar:
                alimentar()
            modulo_time.sleep_ms(ms)

        red = dt_red.arrancar(ajustes, reloj, dormir, alimentar)

        def conectar():
            dt_red.completar(red, reloj, dormir, alimentar)
            try:
                return bool(red["sta"].isconnected())
            except Exception:
                return False

        def salida():
            return dt_red.datos_salida(red["sta"]) or {}

        def texto(url):
            import dt_bajar

            if alimentar:
                alimentar()
            datos = salida()
            return dt_bajar.bajar_texto(
                url, alimentar, origen=datos.get("ip"), dns=datos.get("dns")
            )

        def archivo(nombre, url, sha):
            import dt_bajar

            if alimentar:
                alimentar()
            datos = salida()
            return dt_bajar.guardar_desde_url(
                disco,
                nombre,
                url,
                sha,
                alimentar,
                origen=datos.get("ip"),
                dns=datos.get("dns"),
            )
    else:
        red = arrancar()

        def conectar():
            if alimentar:
                alimentar()
            if completar:
                completar(red)
            sta = red.get("sta") if isinstance(red, dict) else None
            try:
                return bool(sta.isconnected())
            except Exception:
                return False

        def texto(url):
            if alimentar:
                alimentar()
            return bajar_texto(url)

        def archivo(nombre, url, sha):
            if alimentar:
                alimentar()
            return bajar_archivo(nombre, url, sha)

    accion = cumplir_encargo(disco, conectar, texto, archivo, alimentar, gc)
    if accion == "reinicio":
        sincronizar(disco)
    return accion
