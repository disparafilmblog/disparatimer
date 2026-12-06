# DisparaTimer — guardar un firmware nuevo y cambiarlo con red de seguridad.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Actualización por la red de la propia Pico.

1. El archivo llega entero y se guarda como nombre.nuevo.
2. Se comprueba el tamaño y, si vino, la suma SHA-256.
3. Al aplicar, el archivo que está en uso pasa a nombre.copia,
   el nuevo ocupa su sitio y se anota actualizacion.pendiente.
4. boot.py, que no se actualiza por la red, cuenta los arranques.
   Si el programa nuevo no confirma, devuelve las copias.

boot.py no se acepta aquí a propósito: si un boot.py malo se
instalara por la red, ya no habría quién deshiciera el cambio.
"""

import binascii
import hashlib
import json

ARCHIVO_PENDIENTE = "actualizacion.pendiente"
ARCHIVO_INTENTOS = "intentos.arranque"
UMBRAL_INTENTOS = 2
MAX_BYTES = 200000


ESTATICOS = (
    "dt_index.html.gz",
    "dt_estilos.css.gz",
    "dt_app.js.gz",
)
# Los mismos que publica el empaquetado, sin boot.py.
# La ficha de GitHub no se baja entera: con la etiqueta basta
# para armar la dirección de cada archivo.
ARCHIVOS_DE_ETIQUETA = (
    "main.py",
    "dt_version.mpy",
    "dt_protocolo.mpy",
    "dt_exposicion.mpy",
    "dt_reles.mpy",
    "dt_config.mpy",
    "dt_archivos.mpy",
    "dt_actualizacion.mpy",
    "dt_bajar.mpy",
    "dt_encargo.mpy",
    "dt_programa.mpy",
    "dt_red.mpy",
    "dt_mdns.mpy",
    "dt_ble.mpy",
    "dt_http.mpy",
    "dt_ordenes.mpy",
    "dt_rutas.mpy",
    "dt_pagina.mpy",
    "dt_index.html.gz",
    "dt_estilos.css.gz",
    "dt_app.js.gz",
    "SHA256SUMS.txt",
)


def _medio_valido(medio):
    if not medio:
        return False
    for caracter in medio:
        if caracter not in "abcdefghijklmnopqrstuvwxyz0123456789_":
            return False
    return True


def nombre_permitido(nombre):
    if nombre in ESTATICOS:
        return True
    if not nombre or nombre != nombre.strip():
        return False
    if "/" in nombre or "\\" in nombre or ".." in nombre:
        return False
    if nombre == "main.py":
        return True
    sufijo = ""
    if nombre.endswith(".py"):
        sufijo = ".py"
    elif nombre.endswith(".mpy"):
        sufijo = ".mpy"
    else:
        return False
    if not nombre.startswith("dt_"):
        return False
    return _medio_valido(nombre[3 : -len(sufijo)])


def _sha256(contenido):
    # MicroPython no tiene hexdigest.
    return binascii.hexlify(hashlib.sha256(contenido).digest()).decode()


def _sha_de_nombre(disco, nombre):
    """Suma el archivo a trozos, sin juntarlo en la RAM."""
    abrir = getattr(disco, "abrir_lectura", None)
    if not abrir:
        return _sha256(disco.leer(nombre))
    archivo = abrir(nombre)
    resumen = hashlib.sha256()
    try:
        while True:
            trozo = archivo.read(512)
            if not trozo:
                break
            resumen.update(trozo)
    finally:
        cerrar = getattr(archivo, "close", None)
        if cerrar:
            cerrar()
    return binascii.hexlify(resumen.digest()).decode()


def descartar_nuevos(disco):
    """Quita lo bajado a medias. No toca los archivos que ya están en uso."""
    for nombre in list(disco.listar()):
        if not nombre.endswith(".nuevo"):
            continue
        base = nombre[:-6]
        disco.borrar(nombre)
        disco.borrar(base + ".sha256")


def guardar_temporal(disco, nombre, contenido, sha_esperado=None, tamano_esperado=None):
    if not nombre_permitido(nombre):
        return False, "nombre"
    if not isinstance(contenido, (bytes, bytearray)):
        return False, "tamano"
    contenido = bytes(contenido)
    if len(contenido) < 1 or len(contenido) > MAX_BYTES:
        return False, "tamano"
    if tamano_esperado is not None and int(tamano_esperado) != len(contenido):
        return False, "tamano"
    digest = _sha256(contenido)
    if sha_esperado:
        if sha_esperado.strip().lower() != digest:
            return False, "hash"
    disco.escribir(nombre + ".nuevo", contenido)
    disco.escribir(nombre + ".sha256", digest.encode("ascii"))
    return True, digest


def _nombres_preparados(disco):
    encontrados = []
    for nombre in disco.listar():
        if nombre.endswith(".nuevo"):
            base = nombre[:-6]
            if nombre_permitido(base) and base not in encontrados:
                encontrados.append(base)
    encontrados.sort()
    return encontrados


def aplicar(disco, nombres=None, hashes=None):
    """Cambia los archivos ya comprobados. No reinicia la placa."""
    if nombres is None:
        nombres = _nombres_preparados(disco)
    else:
        nombres = list(nombres)
    if not nombres:
        return False, "vacio"
    vistos = []
    for nombre in nombres:
        if not nombre_permitido(nombre):
            return False, "nombre"
        if nombre in vistos:
            continue
        vistos.append(nombre)
    for nombre in vistos:
        if not disco.existe(nombre + ".nuevo") or not disco.existe(nombre + ".sha256"):
            return False, "falta"
        esperado = disco.leer(nombre + ".sha256").decode("ascii").strip()
        if _sha_de_nombre(disco, nombre + ".nuevo") != esperado:
            return False, "hash"
        if hashes and nombre in hashes:
            if hashes[nombre].strip().lower() != esperado:
                return False, "hash"
    # main.py se sustituye el último. La nota de pendiente se escribe
    # antes de mover nada, para que un corte de luz a medias se deshaga.
    orden = [n for n in vistos if n != "main.py"]
    if "main.py" in vistos:
        orden.append("main.py")
    disco.escribir(ARCHIVO_PENDIENTE, ("\n".join(orden) + "\n").encode("utf-8"))
    if disco.existe(ARCHIVO_INTENTOS):
        disco.borrar(ARCHIVO_INTENTOS)
    for nombre in orden:
        if disco.existe(nombre):
            disco.renombrar(nombre, nombre + ".copia")
        disco.renombrar(nombre + ".nuevo", nombre)
        if disco.existe(nombre + ".sha256"):
            disco.borrar(nombre + ".sha256")
        _quitar_py_gemelo(disco, nombre)
    return True, "ok"


def _quitar_py_gemelo(disco, nombre):
    """Si entra un .mpy, el .py viejo no puede quedarse: la Pico lo prefiere."""
    if not nombre.endswith(".mpy"):
        return
    base = nombre[:-4]
    disco.borrar(base + ".py")
    disco.borrar(base + ".py.copia")


def confirmar_arranque(disco):
    disco.borrar(ARCHIVO_PENDIENTE)
    disco.borrar(ARCHIVO_INTENTOS)


def version_a_numeros(texto):
    """(mayor, menor, parche, estable, pre).

    1.0.5-beta queda antes que 1.0.5, y 1.0.5-beta.2 después de
    1.0.5-beta.1. Sin expresiones regulares: la Pico va justa de memoria.
    """
    if not texto:
        return None
    limpio = str(texto).strip()
    if limpio[:1] in ("v", "V"):
        limpio = limpio[1:]
    base, sep, cola = limpio.partition("-")
    numeros = []
    for parte in base.split("."):
        cifras = ""
        for caracter in parte:
            if caracter < "0" or caracter > "9":
                break
            cifras += caracter
        if not cifras:
            return None
        numeros.append(int(cifras))
    if not numeros:
        return None
    while len(numeros) < 3:
        numeros.append(0)
    numeros = numeros[:3]
    if not sep:
        return tuple(numeros) + (1, 0)
    pre = 0
    punto = cola.rfind(".")
    if punto >= 0 and cola[punto + 1 :].isdigit():
        pre = int(cola[punto + 1 :])
    return tuple(numeros) + (0, pre)


def texto_version(version, prueba=False):
    """«2.0.3» o «2.0.3 beta». El número que se compara no cambia."""
    texto = str(version or "").strip()
    if texto[:1] in ("v", "V"):
        texto = texto[1:]
    beta = bool(prueba)
    marca = texto.find("-beta")
    if marca >= 0:
        beta = True
        texto = texto[:marca]
    if not texto:
        return ""
    if beta:
        return texto + " beta"
    return texto


def parsear_sumas(texto):
    if isinstance(texto, bytes):
        texto = texto.decode("utf-8", "replace")
    mapa = {}
    for linea in (texto or "").splitlines():
        linea = linea.strip()
        if not linea:
            continue
        trozos = linea.split()
        if len(trozos) < 2:
            continue
        mapa[trozos[-1]] = trozos[0].lower()
    return mapa


def _titulo_seccion(linea):
    texto = (linea or "").strip()
    if not texto.startswith("##"):
        return ""
    return texto.lstrip("#").strip().lower()


def partir_notas(cuerpo):
    """Separa las notas ## Español / ## English. Si no hay apartados, el mismo texto vale para ambos."""
    if isinstance(cuerpo, bytes):
        cuerpo = cuerpo.decode("utf-8", "replace")
    cuerpo = cuerpo or ""
    actual = ""
    bloques = {"es": [], "en": []}
    aliases = {
        "español": "es",
        "espanol": "es",
        "spanish": "es",
        "english": "en",
        "inglés": "en",
        "ingles": "en",
    }
    hay_apartados = False
    general = []
    for linea in cuerpo.replace("\r\n", "\n").split("\n"):
        clave = aliases.get(_titulo_seccion(linea))
        if clave:
            hay_apartados = True
            actual = clave
            continue
        if hay_apartados:
            if actual:
                bloques[actual].append(linea)
        else:
            general.append(linea)

    def _juntar(lineas):
        return "\n".join(lineas).strip()

    if hay_apartados:
        return {"es": _juntar(bloques["es"]), "en": _juntar(bloques["en"])}
    mismo = _juntar(general)
    return {"es": mismo, "en": mismo}


def archivos_a_bajar(archivos):
    """Solo lo que la placa va a escribir. Sin .py repetido, ni zip, ni ficha."""
    candidatos = []
    for item in archivos or []:
        if isinstance(item, dict):
            nombre = item.get("nombre") or ""
            ficha = item
        else:
            nombre = str(item or "")
            ficha = {"nombre": nombre}
        if nombre in ("boot.py", "SHA256SUMS.txt", "MANIFIESTO.txt"):
            continue
        if nombre.endswith(".zip"):
            continue
        if not nombre_permitido(nombre):
            continue
        candidatos.append(ficha)
    return sin_el_py_si_hay_mpy(candidatos)


def tamano_a_bajar(archivos):
    total = 0
    for item in archivos_a_bajar(archivos):
        try:
            total += int(item.get("tamano") or 0)
        except (TypeError, ValueError):
            continue
    return total


def sin_el_py_si_hay_mpy(nombres):
    """Si el mismo módulo viene en .py y en .mpy, se queda el .mpy.

    La Pico carga el .py si los dos están. main.py no tiene .mpy.
    """
    con_mpy = []
    for item in nombres:
        nombre = item.get("nombre") if isinstance(item, dict) else item
        if nombre and str(nombre).endswith(".mpy"):
            con_mpy.append(str(nombre)[:-4])
    if not con_mpy:
        return list(nombres)
    salida = []
    for item in nombres:
        nombre = item.get("nombre") if isinstance(item, dict) else item
        texto = str(nombre or "")
        if texto.endswith(".py") and texto[:-3] in con_mpy:
            continue
        salida.append(item)
    return salida


def _archivos_de(datos):
    archivos = []
    for asset in datos.get("assets") or []:
        nombre = asset.get("name") or ""
        url = asset.get("browser_download_url") or ""
        if (
            nombre in ESTATICOS
            or nombre == "SHA256SUMS.txt"
            or (nombre.endswith(".py") and nombre != "boot.py")
            or (nombre.endswith(".mpy") and nombre.startswith("dt_"))
        ):
            archivos.append({"nombre": nombre, "url": url, "sha256": ""})
    return sin_el_py_si_hay_mpy(archivos)


def elegir_publicacion(lista, incluir_pruebas):
    """La publicación más nueva según la versión. Nunca una anterior."""
    mejor = None
    mejor_ver = None
    for item in lista or []:
        if not isinstance(item, dict) or item.get("draft"):
            continue
        if not incluir_pruebas and item.get("prerelease"):
            continue
        ver = version_a_numeros(item.get("tag_name") or "")
        if not ver:
            continue
        if mejor_ver is None or ver > mejor_ver:
            mejor = item
            mejor_ver = ver
    return mejor


def _valor_json(texto, clave):
    """El valor de un campo, aunque el JSON esté cortado por la mitad."""
    marca = '"' + clave + '"'
    pos = texto.find(marca)
    if pos < 0:
        return None
    pos = texto.find(":", pos + len(marca))
    if pos < 0:
        return None
    pos += 1
    while pos < len(texto) and texto[pos] in " \t\r\n":
        pos += 1
    if pos >= len(texto):
        return None
    if texto[pos] == '"':
        fin = pos + 1
        while fin < len(texto):
            if texto[fin] == "\\" and fin + 1 < len(texto):
                fin += 2
                continue
            if texto[fin] == '"':
                return texto[pos + 1 : fin]
            fin += 1
        return None
    if texto.startswith("true", pos):
        return True
    if texto.startswith("false", pos):
        return False
    return None


def campos_de_version(texto):
    """tag_name y prerelease. Van antes de la lista de archivos."""
    if not isinstance(texto, str):
        texto = bytes(texto).decode("utf-8", "replace")
    etiqueta = _valor_json(texto, "tag_name")
    prueba = _valor_json(texto, "prerelease")
    if not isinstance(etiqueta, str) or not etiqueta:
        return None
    if not isinstance(prueba, bool):
        return None
    return {"tag_name": etiqueta, "prerelease": prueba}


def _desescapar(texto):
    """\\n y \\u00xx de un texto JSON, sin guardar la ficha entera."""
    salida = []
    i = 0
    n = len(texto)
    while i < n:
        if texto[i] != "\\" or i + 1 >= n:
            salida.append(texto[i])
            i += 1
            continue
        c = texto[i + 1]
        if c == "n":
            salida.append("\n")
        elif c == "r":
            salida.append("\r")
        elif c == "t":
            salida.append("\t")
        elif c == "u" and i + 5 < n:
            try:
                salida.append(chr(int(texto[i + 2 : i + 6], 16)))
            except ValueError:
                salida.append(c)
            else:
                i += 6
                continue
        else:
            salida.append(c)
        i += 2
    return "".join(salida)


def _version_ya_leida(datos):
    separador = b"\r\n\r\n"
    pos = datos.find(separador)
    if pos < 0:
        return False
    return campos_de_version(datos[pos + len(separador) :]) is not None


def _acumular_respuesta(leer):
    """Lee solo hasta la versión. La lista de archivos no cabe en la Pico.

    Las notas, si vienen detrás de esa lista, se quedan vacías. Seguir
    leyendo llena la memoria y la búsqueda falla.
    """
    datos = bytearray()
    while len(datos) < TOPE_RESPUESTA:
        parte = leer()
        if not parte:
            break
        datos.extend(parte)
        if _version_ya_leida(datos):
            break
    else:
        if not _version_ya_leida(datos):
            raise FalloHttps("memoria", "respuesta")
    return bytes(datos)


def parsear_manifiesto(texto, base_url=""):
    """MANIFIESTO.txt: versión, 0|1, y una línea «nombre tamaño sha256»."""
    if isinstance(texto, (bytes, bytearray)):
        texto = bytes(texto).decode("utf-8", "replace")
    if not isinstance(texto, str):
        return None
    lineas = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if linea:
            lineas.append(linea)
    if len(lineas) < 2:
        return None
    version = lineas[0]
    if version[:1] in ("v", "V"):
        version = version[1:]
    if not version or " " in version or "/" in version:
        return None
    if lineas[1] not in ("0", "1"):
        return None
    carpeta = base_url or ""
    if carpeta.endswith("MANIFIESTO.txt"):
        carpeta = carpeta[: -len("MANIFIESTO.txt")]
    archivos = []
    total = 0
    for linea in lineas[2:]:
        partes = linea.split()
        if len(partes) != 3:
            return None
        nombre, tam, sha = partes
        if not tam.isdigit() or not sha:
            return None
        if nombre in ("boot.py", "MANIFIESTO.txt"):
            continue
        url = carpeta + nombre if carpeta else url_de_archivo(version, nombre)
        archivos.append({
            "nombre": nombre,
            "tamano": int(tam),
            "sha256": sha,
            "url": url,
        })
        total += int(tam)
    archivos = archivos_a_bajar(archivos)
    total = tamano_a_bajar(archivos)
    return {
        "version": version,
        "prueba": lineas[1] == "1",
        "archivos": archivos,
        "tamano": total,
    }


def resumen_de_manifiesto(version_local, texto, base_url, incluir_pruebas):
    """La ficha pequeña, o None si el texto no es un manifiesto."""
    ficha = parsear_manifiesto(texto, base_url)
    if not ficha:
        return None
    local = version_a_numeros(version_local)
    remota = version_a_numeros(ficha["version"])
    hay_nueva = bool(local and remota and remota > local)
    if ficha["prueba"] and not incluir_pruebas:
        hay_nueva = False
    return {
        "version_local": version_local,
        "version_remota": ficha["version"],
        "hay_nueva": hay_nueva,
        "archivos": ficha["archivos"],
        "tamano": ficha["tamano"],
        "notas_es": "",
        "notas_en": "",
        "prueba": ficha["prueba"],
    }


def url_de_archivo(etiqueta, nombre):
    """Una sola dirección. No hace falta guardar la lista entera."""
    marca = str(etiqueta or "").strip()
    if not marca or not nombre:
        return ""
    if marca[:1] not in ("v", "V"):
        marca = "v" + marca
    return (
        "https://github.com/disparafilmblog/disparatimer/releases/download/"
        + marca
        + "/"
        + nombre
    )


def _archivos_por_etiqueta(etiqueta):
    marca = str(etiqueta or "").strip()
    if not marca:
        return []
    archivos = []
    for nombre in ARCHIVOS_DE_ETIQUETA:
        if nombre == "boot.py":
            continue
        archivos.append({
            "nombre": nombre,
            "url": url_de_archivo(marca, nombre),
            "sha256": "",
        })
    return archivos


def resumir_publicacion(version_local, cuerpo_json, incluir_pruebas=False):
    """Qué dice la publicación de GitHub respecto a esta placa."""
    if isinstance(cuerpo_json, bytes):
        texto = cuerpo_json.decode("utf-8", "replace")
    else:
        texto = cuerpo_json
    parcial = False
    try:
        datos = json.loads(texto)
    except (ValueError, TypeError):
        # La lista de archivos pasa de 24 KB. La etiqueta ya venía antes.
        campos = campos_de_version(texto)
        if not campos:
            raise ValueError("json")
        notas = _valor_json(texto, "body")
        datos = {
            "tag_name": campos["tag_name"],
            "prerelease": campos["prerelease"],
            "draft": False,
            "body": _desescapar(notas) if isinstance(notas, str) else "",
        }
        parcial = True
    if isinstance(datos, list):
        datos = elegir_publicacion(datos, incluir_pruebas) or {}
        parcial = False
    elif not incluir_pruebas and datos.get("prerelease"):
        datos = {}
    cruda = str(datos.get("tag_name") or "").strip()
    etiqueta = cruda[1:] if cruda[:1] in ("v", "V") else cruda
    archivos = _archivos_de(datos)
    if parcial and etiqueta:
        archivos = _archivos_por_etiqueta(cruda)
    local = version_a_numeros(version_local)
    remota = version_a_numeros(etiqueta)
    # Solo una versión más nueva. La beta del mismo número no cuenta.
    hay_nueva = bool(local and remota and remota > local)
    notas = partir_notas(datos.get("body") or "")
    return {
        "version_local": version_local,
        "version_remota": etiqueta,
        "hay_nueva": hay_nueva,
        "archivos": archivos,
        "notas_es": notas["es"],
        "notas_en": notas["en"],
        "prueba": bool(datos.get("prerelease")),
    }


def partir_respuesta_http(datos):
    if not datos or b"\r\n\r\n" not in datos:
        return 0, {}, b""
    cabeza, cuerpo = datos.split(b"\r\n\r\n", 1)
    lineas = cabeza.decode("utf-8", "replace").split("\r\n")
    try:
        codigo = int(lineas[0].split(" ")[1])
    except (IndexError, ValueError):
        codigo = 0
    cabeceras = {}
    for linea in lineas[1:]:
        if ":" not in linea:
            continue
        clave, valor = linea.split(":", 1)
        cabeceras[clave.strip().lower()] = valor.strip()
    largo = cabeceras.get("content-length")
    if largo and largo.isdigit():
        cuerpo = cuerpo[: int(largo)]
    return codigo, cabeceras, cuerpo


# Cada intento queda por debajo de los 8 s del perro guardián.
# Hay un segundo intento: el primero a veces se pierde al salir.
TIEMPO_HTTPS_S = 6
TIEMPO_DNS_S = 1
TOPE_RESPUESTA = 24576


class FalloHttps(Exception):
    def __init__(self, error, detalle=""):
        self.error = error
        self.detalle = detalle or ""


def mem_libre():
    try:
        import gc

        gc.collect()
        return gc.mem_free()
    except Exception:
        return None


def anunciar_memoria(etiqueta):
    """Escribe por serie la memoria libre y, si se puede, el bloque mayor."""
    libre = "-"
    bloque = "-"
    try:
        import gc

        gc.collect()
        pedir = getattr(gc, "mem_free", None)
        if pedir:
            libre = pedir()
        for nombre in ("max_free", "largest_free"):
            pedir = getattr(gc, nombre, None)
            if not pedir:
                continue
            bloque = pedir()
            break
    except Exception:
        libre = "-"
        bloque = "-"
    print(etiqueta, libre, "bloque", bloque)
    return libre, bloque


def clasificar_error(error):
    """Un código corto para la página y un detalle para /api/diagnostico."""
    if isinstance(error, MemoryError):
        return "memoria", "MemoryError"
    if isinstance(error, FalloHttps):
        return error.error, error.detalle
    numero = ""
    if isinstance(error, OSError) and getattr(error, "args", None):
        numero = error.args[0]
    detalle = ("errno " + str(numero)) if numero != "" else type(error).__name__
    texto = str(error).lower()
    if numero in (110, 116, -110, -116) or "timed out" in texto or "timeout" in texto:
        return "tiempo", detalle
    if isinstance(error, OSError) and (numero in (12, -12) or "memory" in texto):
        return "memoria", detalle
    if isinstance(error, OSError):
        return "red", detalle
    # Un fallo que no es de red (por ejemplo AttributeError) no es «memoria».
    return "interno", type(error).__name__


def _resultado(error, codigo, cuerpo, detalle="", antes=None):
    return {
        "error": error,
        "codigo": codigo,
        "cuerpo": cuerpo if isinstance(cuerpo, (bytes, bytearray)) else b"",
        "detalle": detalle or "",
        "mem_antes": antes,
        "mem_despues": mem_libre(),
    }
URL_ULTIMA = "https://api.github.com/repos/disparafilmblog/disparatimer/releases/latest"
# Solo la más nueva. La lista entera (varias publicaciones con todos
# sus archivos) no cabe en la memoria de la Pico.
URL_LISTA = "https://api.github.com/repos/disparafilmblog/disparatimer/releases?per_page=1"
# Ficha pequeña publicada junto a la versión: versión, tamaño y sha256.
# La placa no lee el JSON de la API de GitHub.
URL_MANIFIESTO = (
    "https://github.com/disparafilmblog/disparatimer/releases/latest/download/MANIFIESTO.txt"
)
# Canal fijo de las versiones de prueba. La publicación se llama «prueba»
# y se marca como prerelease, así nunca sustituye a Latest.
URL_MANIFIESTO_PRUEBA = (
    "https://github.com/disparafilmblog/disparatimer/releases/download/prueba/MANIFIESTO.txt"
)
ARCHIVO_NOTA = "actualizado.nota"
ARCHIVO_URL_MANIFIESTO = "manifiesto.url"


def es_ipv4(texto):
    partes = (texto or "").split(".")
    if len(partes) != 4:
        return False
    for parte in partes:
        if not parte.isdigit():
            return False
        valor = int(parte)
        if valor < 0 or valor > 255:
            return False
        if parte != str(valor):
            return False
    return True


def _u16(numero):
    return bytes([(numero >> 8) & 255, numero & 255])


def _etiquetas(nombre):
    partes = b""
    for etiqueta in nombre.encode("ascii").split(b"."):
        if not etiqueta or len(etiqueta) > 63:
            raise ValueError("dns")
        partes += bytes([len(etiqueta)]) + etiqueta
    return partes + b"\x00"


def construir_consulta_dns(nombre, ident=0x1234):
    cabeza = _u16(ident) + b"\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00"
    return cabeza + _etiquetas(nombre) + b"\x00\x01\x00\x01"


def _saltar_nombre(datos, pos):
    vistos = 0
    while pos < len(datos) and vistos < 20:
        marca = datos[pos]
        if marca == 0:
            return pos + 1
        if marca & 0xC0 == 0xC0:
            if pos + 1 >= len(datos):
                return None
            return pos + 2
        if marca & 0xC0:
            return None
        pos += 1 + marca
        vistos += 1
    return None


def parsear_respuesta_dns(datos, ident=None):
    if not datos or len(datos) < 12:
        return None
    recibido = (datos[0] << 8) | datos[1]
    if ident is not None and recibido != ident:
        return None
    flags = (datos[2] << 8) | datos[3]
    if flags & 0x000F:
        return None
    preguntas = (datos[4] << 8) | datos[5]
    respuestas = (datos[6] << 8) | datos[7]
    pos = 12
    indice = 0
    while indice < preguntas:
        pos = _saltar_nombre(datos, pos)
        if pos is None or pos + 4 > len(datos):
            return None
        pos += 4
        indice += 1
    indice = 0
    while indice < respuestas:
        pos = _saltar_nombre(datos, pos)
        if pos is None or pos + 10 > len(datos):
            return None
        tipo = (datos[pos] << 8) | datos[pos + 1]
        clase = (datos[pos + 2] << 8) | datos[pos + 3]
        largo = (datos[pos + 8] << 8) | datos[pos + 9]
        pos += 10
        if pos + largo > len(datos):
            return None
        if tipo == 1 and clase == 1 and largo == 4:
            return "%d.%d.%d.%d" % (
                datos[pos],
                datos[pos + 1],
                datos[pos + 2],
                datos[pos + 3],
            )
        pos += largo
        indice += 1
    return None


def _ident_dns():
    """Un identificador distinto en cada pregunta, para no mezclar respuestas."""
    try:
        import machine

        return machine.rng() & 0xFFFF or 1
    except Exception:
        pass
    try:
        import os

        crudo = os.urandom(2)
        return ((crudo[0] << 8) | crudo[1]) or 1
    except Exception:
        return 1


def consulta_dns(nombre, servidor, alimentar=None, origen=None, tiempo=None, _udp=None):
    """Resuelve un nombre A preguntando a un DNS concreto."""
    if tiempo is None:
        tiempo = TIEMPO_DNS_S
    ident = _ident_dns()
    try:
        peticion = construir_consulta_dns(nombre, ident)
    except (ValueError, UnicodeError, OSError):
        return None
    if _udp is not None:
        try:
            if alimentar:
                alimentar()
            respuesta = _udp(peticion, servidor)
        except Exception:
            return None
        return parsear_respuesta_dns(respuesta, ident)
    import socket

    crudo = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    crudo.settimeout(tiempo)
    try:
        if origen:
            try:
                crudo.bind((origen, 0))
            except OSError:
                pass
        if alimentar:
            alimentar()
        crudo.sendto(peticion, (servidor, 53))
        if alimentar:
            alimentar()
        datos, _remitente = crudo.recvfrom(512)
        return parsear_respuesta_dns(datos, ident)
    except OSError:
        return None
    finally:
        try:
            crudo.close()
        except OSError:
            pass
        if alimentar:
            alimentar()


# Durante una descarga se resuelve cada nombre una vez. Dos cadenas
# (github y el servidor de los archivos) caben de sobra.
_ips_descarga = {}


def vaciar_ips():
    _ips_descarga.clear()


def _guardar_ip(host, ip):
    if not host or not ip or host in _ips_descarga:
        return
    if len(_ips_descarga) >= 4:
        return
    _ips_descarga[host] = ip


def _dns_que_sirve(dns, origen=None):
    """False si ese DNS es la propia placa: preguntarle no resuelve internet."""
    if not dns or not es_ipv4(dns) or dns in ("0.0.0.0", "255.255.255.255", "192.168.4.1"):
        return False
    if origen and dns == origen:
        return False
    return True


def resolver_host(host, dns=None, origen=None, alimentar=None, _udp=None):
    """Devuelve una IPv4 o None. Prefiere el DNS de casa, no el de la red propia."""
    if es_ipv4(host):
        return host
    guardada = _ips_descarga.get(host)
    if guardada:
        return guardada
    servidores = []
    if _dns_que_sirve(dns, origen):
        servidores.append(dns)
    # Dos intentos de 1 s. El perro se alimenta en cada uno.
    # 1.1.1.1 y 8.8.8.8 cubren un router que no contesta.
    for extra in ("1.1.1.1", "8.8.8.8"):
        if extra not in servidores:
            servidores.append(extra)
    for servidor in servidores:
        intento = 0
        while intento < 2:
            intento += 1
            if alimentar:
                alimentar()
            ip = consulta_dns(
                host, servidor, alimentar=alimentar, origen=origen, _udp=_udp
            )
            if ip:
                _guardar_ip(host, ip)
                return ip
    if _udp is not None or not _dns_que_sirve(dns, origen):
        return None
    try:
        if alimentar:
            alimentar()
        import socket

        info = socket.getaddrinfo(host, 443)[0][-1]
        if alimentar:
            alimentar()
        if info and es_ipv4(info[0]):
            _guardar_ip(host, info[0])
            return info[0]
    except Exception:
        return None
    return None


def _alimentar_durante(alimentar, hacer):
    """Alimenta el perro cada segundo mientras una operación puede bloquearse."""
    temporizador = None
    try:
        if alimentar:
            alimentar()
            try:
                from machine import Timer

                temporizador = Timer(-1)
                temporizador.init(
                    mode=Timer.PERIODIC,
                    period=1000,
                    callback=lambda _t: alimentar(),
                )
            except Exception:
                temporizador = None
        return hacer()
    finally:
        if temporizador is not None:
            try:
                temporizador.deinit()
            except Exception:
                pass
        if alimentar:
            alimentar()


def consultar_url(url, alimentar=None, _abrir=None, saltos=0, origen=None, dns=None, _udp=None):
    """Lee una https y dice cómo fue. Sigue un salto.

    http:// solo se usa si manifiesto.url apunta a una prueba en casa.
    """
    antes = mem_libre()
    if url and url.startswith("http://"):
        import dt_bajar

        try:
            cuerpo = dt_bajar.bajar_texto(url, alimentar)
        except Exception as error:
            codigo, detalle = clasificar_error(error)
            return _resultado(codigo, 0, b"", detalle, antes)
        if isinstance(cuerpo, str):
            cuerpo = cuerpo.encode("utf-8")
        return _resultado("", 200, cuerpo or b"", "", antes)
    if saltos > 2 or not url or not url.startswith("https://"):
        return _resultado("direccion", 0, b"", "url", antes)
    resto = url[len("https://") :]
    host, _barra, ruta = resto.partition("/")
    ruta = "/" + ruta
    try:
        datos = _pedir_https(
            host, ruta, alimentar, _abrir, origen=origen, dns=dns, _udp=_udp
        )
    except MemoryError:
        return _resultado("memoria", 0, b"", "MemoryError", antes)
    except FalloHttps as error:
        return _resultado(error.error, 0, b"", error.detalle, antes)
    except Exception as error:
        codigo, detalle = clasificar_error(error)
        return _resultado(codigo, 0, b"", detalle, antes)
    if not datos:
        return _resultado("red", 0, b"", "vacio", antes)
    try:
        codigo, cabeceras, cuerpo = partir_respuesta_http(datos)
    except Exception as error:
        # Si partir la cabecera peta, no se pierde: antes salía como
        # «red» vacío y sin la memoria de antes.
        clase, _texto = clasificar_error(error)
        return _resultado(
            clase,
            0,
            b"",
            type(error).__name__ + " " + str(getattr(error, "args", ())),
            antes,
        )
    if codigo in (301, 302, 303, 307, 308):
        destino = cabeceras.get("location") or ""
        if destino.startswith("/"):
            destino = "https://" + host + destino
        return consultar_url(
            destino,
            alimentar,
            _abrir,
            saltos + 1,
            origen=origen,
            dns=dns,
            _udp=_udp,
        )
    if codigo != 200:
        return _resultado("http", codigo, cuerpo, "http " + str(codigo), antes)
    return _resultado("", codigo, cuerpo, "", antes)


def leer_url(url, alimentar=None, _abrir=None, saltos=0, origen=None, dns=None, _udp=None):
    """Lee una https. Si no hay red o no es 200, devuelve None. Sigue un salto."""
    resultado = consultar_url(
        url,
        alimentar,
        _abrir,
        saltos,
        origen=origen,
        dns=dns,
        _udp=_udp,
    )
    if resultado.get("codigo") == 200:
        return resultado.get("cuerpo")
    return None


def _envolver(ssl, crudo, host):
    """Cifra sin comprobar el certificado.

    La Pico no tiene hora ni almacén de autoridades. Con la comprobación
    puesta, GitHub falla aunque el Wi-Fi de casa esté bien. La clave del
    Wi-Fi es la cerradura, como en el resto de la actualización.
    """
    if (
        hasattr(ssl, "CERT_NONE")
        and hasattr(ssl, "SSLContext")
        and hasattr(ssl, "PROTOCOL_TLS_CLIENT")
    ):
        try:
            contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            contexto.verify_mode = ssl.CERT_NONE
            return contexto.wrap_socket(crudo, server_hostname=host)
        except Exception:
            pass
    if hasattr(ssl, "wrap_socket"):
        return ssl.wrap_socket(crudo, server_hostname=host)
    contexto = ssl.create_default_context()
    return contexto.wrap_socket(crudo, server_hostname=host)


def _abrir_seguro(host, alimentar, origen, dns, _udp):
    """Conecta y cifra. Quien llama cierra el socket."""
    import socket
    import ssl

    ip = resolver_host(host, dns=dns, origen=origen, alimentar=alimentar, _udp=_udp)
    if not ip:
        raise FalloHttps("dns", host)
    seguro = None
    crudo = None
    try:
        # Sin bind: lwIP no elige la interfaz por la IP local.
        # La salida a internet se arregla en dt_red, al rearmar la
        # STA después de cambiar el canal. Un segundo intento cubre
        # el primer paquete perdido.
        ultimo = None
        intento = 0
        while intento < 2:
            crudo = socket.socket()
            crudo.settimeout(TIEMPO_HTTPS_S)
            if alimentar:
                alimentar()
            try:
                crudo.connect((ip, 443))
                ultimo = None
                break
            except OSError as error:
                ultimo = error
                try:
                    crudo.close()
                except Exception:
                    pass
                crudo = None
                intento += 1
        if ultimo is not None:
            codigo, detalle = clasificar_error(ultimo)
            raise FalloHttps(codigo, "conexion " + detalle)
        if alimentar:
            alimentar()
        mem_libre()
        try:
            seguro = _envolver(ssl, crudo, host)
        except MemoryError:
            raise
        except Exception as error:
            codigo, detalle = clasificar_error(error)
            raise FalloHttps("tls" if codigo == "red" else codigo, detalle)
        return seguro, crudo
    except Exception:
        try:
            if seguro:
                seguro.close()
            elif crudo:
                crudo.close()
        except Exception:
            pass
        raise


def _pedir_https(host, ruta, alimentar, abrir, origen=None, dns=None, _udp=None):
    if abrir is not None:
        return abrir(host, ruta)
    mem_libre()

    def _trabajo():
        seguro, crudo = _abrir_seguro(host, alimentar, origen, dns, _udp)
        try:
            if alimentar:
                alimentar()
            peticion = (
                "GET {ruta} HTTP/1.0\r\nHost: {host}\r\n"
                "User-Agent: DisparaTimer\r\n"
                "Accept: application/vnd.github+json\r\n"
                "Connection: close\r\n\r\n"
            ).format(ruta=ruta, host=host)
            seguro.write(peticion.encode("ascii"))

            def leer():
                if alimentar:
                    alimentar()
                try:
                    return seguro.read(512)
                except Exception:
                    # Sin Content-Length, algunos SSL avisan al cerrar
                    # en vez de devolver vacío. Conservamos lo leído.
                    return b""

            return _acumular_respuesta(leer)
        finally:
            try:
                if seguro:
                    seguro.close()
                else:
                    crudo.close()
            except Exception:
                pass
            mem_libre()

    return _alimentar_durante(alimentar, _trabajo)
