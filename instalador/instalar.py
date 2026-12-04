# DisparaTimer — instalador para el Mac.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Doble clic en el Mac: MicroPython y, después, el programa.

No hace falta saber programar. Cada paso se explica en la ventana.
"""

import hashlib
import os
import select
import sys
import termios
import time
import tty
import urllib.request

import conexion
import copiar
import decision
import placas
import presentacion

AQUI = os.path.dirname(os.path.abspath(__file__))
DESCARGAS = os.path.join(AQUI, "descargas")
VOLUMENES = "/Volumes"


def decir(texto):
    print(texto, flush=True)


def pausa(mensaje="Pulsa Enter para seguir."):
    try:
        input(mensaje + " ")
    except EOFError:
        pass


def esperar_enter_final():
    pausa("Puedes cerrar esta ventana. Pulsa Enter.")


def buscar_volumenes():
    if not os.path.isdir(VOLUMENES):
        return []
    encontrados = []
    for nombre in os.listdir(VOLUMENES):
        ruta = os.path.join(VOLUMENES, nombre)
        info_ruta = os.path.join(ruta, "INFO_UF2.TXT")
        if os.path.isfile(info_ruta):
            with open(info_ruta, encoding="utf-8", errors="replace") as archivo:
                info = archivo.read()
            clave = placas.clasificar(nombre, info)
            if clave:
                encontrados.append((clave, ruta, info))
    return encontrados


_FICHAS = {}


def _leer_texto(url):
    peticion = urllib.request.Request(
        url, headers={"User-Agent": "DisparaTimer-Instalador"}
    )
    with urllib.request.urlopen(peticion, timeout=30) as respuesta:
        return respuesta.read().decode("utf-8", "replace")


def ficha_de(clave):
    """Estable más nuevo de esa placa. 1.29.0 si la página no responde."""
    if clave not in _FICHAS:
        _FICHAS[clave] = placas.ficha_estable(clave, _leer_texto)
    return _FICHAS[clave]


def descargar(clave):
    ficha = ficha_de(clave)
    datos = placas.PLACAS[clave]
    os.makedirs(DESCARGAS, exist_ok=True)
    destino = os.path.join(DESCARGAS, ficha["nombre"])
    if os.path.isfile(destino) and _coincide(destino, ficha):
        decir("Ya estaba descargado y la comprobación cuadra.")
        return destino
    decir("Descargando el sistema de la " + datos["nombre"] + "…")
    decir(ficha["url"])
    urllib.request.urlretrieve(ficha["url"], destino)
    if not _coincide(destino, ficha):
        os.remove(destino)
        raise RuntimeError(
            "La descarga no coincide con la copia oficial. "
            "No se ha copiado nada a la placa. Vuelve a intentarlo con internet."
        )
    return destino


def _coincide(ruta, ficha):
    with open(ruta, "rb") as archivo:
        return placas.descarga_valida(archivo.read(), ficha)


def copiar_uf2(origen, volumen):
    destino = os.path.join(volumen, os.path.basename(origen))
    decir("Copiando el sistema (MicroPython) a la placa…")
    total = os.path.getsize(origen)
    escrito = 0
    with open(origen, "rb") as entrada, open(destino, "wb") as salida:
        while True:
            bloque = entrada.read(65536)
            if not bloque:
                break
            salida.write(bloque)
            escrito += len(bloque)
            presentacion.mostrar_barra(escrito, total, "MicroPython")
        salida.flush()
        os.fsync(salida.fileno())
    presentacion.mostrar_barra(total, total, "MicroPython", terminar=True)
    decir("Esperando a que la placa se reinicie…")
    limite = time.time() + 40
    while time.time() < limite:
        if not os.path.exists(volumen):
            return
        time.sleep(0.5)
    raise RuntimeError(
        "La placa no se reinició. Desenchúfala, vuelve a pulsar BOOTSEL y repite."
    )


def puertos_serie():
    carpeta = "/dev"
    if not os.path.isdir(carpeta):
        return []
    nombres = []
    for nombre in os.listdir(carpeta):
        if nombre.startswith("cu.usbmodem") or nombre.startswith("ttyACM"):
            nombres.append(os.path.join(carpeta, nombre))
    nombres.sort()
    return nombres


def esperar_puerto(anteriores):
    limite = time.time() + 40
    while time.time() < limite:
        ahora = puertos_serie()
        nuevos = [p for p in ahora if p not in anteriores]
        if nuevos:
            return nuevos[0]
        if len(ahora) == 1:
            return ahora[0]
        time.sleep(0.5)
    if puertos_serie():
        return puertos_serie()[0]
    raise RuntimeError(
        "No aparece el puerto de la placa. Prueba otro cable: tiene que servir para datos, no solo para cargar."
    )


class Serie(object):
    def __init__(self, ruta):
        self.fd = os.open(ruta, os.O_RDWR | os.O_NOCTTY)
        try:
            import fcntl
        except ImportError:
            fcntl = None
        self.antes = conexion.preparar_puerto(self.fd, termios, tty, fcntl)
        self.buf = b""
        time.sleep(0.05)

    def cerrar(self):
        try:
            termios.tcsetattr(self.fd, termios.TCSANOW, self.antes)
        except Exception:
            pass
        os.close(self.fd)

    def escribir(self, datos):
        if isinstance(datos, str):
            datos = datos.encode("utf-8")
        os.write(self.fd, datos)

    def _leer_un_rato(self, segundos):
        limite = time.time() + segundos
        while time.time() < limite:
            listos, _, _ = select.select([self.fd], [], [], 0.2)
            if not listos:
                continue
            try:
                parte = os.read(self.fd, 512)
            except OSError:
                continue
            if parte:
                self.buf += parte
        return self.buf

    def esperar(self, marca, segundos):
        if isinstance(marca, str):
            marca = marca.encode("utf-8")
        limite = time.time() + segundos
        while time.time() < limite:
            if marca in self.buf:
                return self.buf
            self._leer_un_rato(0.3)
        return self.buf

    def tomar(self):
        datos = self.buf
        self.buf = b""
        return datos


def entrar_en_bruto(serie):
    conexion.entrar_en_bruto(serie, time.sleep)


def ejecutar(serie, codigo, segundos=4):
    serie.tomar()
    if not codigo.endswith("\n"):
        codigo += "\n"
    serie.escribir(codigo.encode("utf-8"))
    serie.escribir(b"\x04")
    limite = time.time() + segundos
    while time.time() < limite:
        if copiar.respuesta_completa(serie.buf):
            break
        serie._leer_un_rato(0.05)
    bruto = serie.tomar()
    if not copiar.respuesta_completa(bruto):
        raise RuntimeError(
            "La placa no contestó entero. Desenchúfala, enchúfala y vuelve a empezar."
        )
    return copiar.texto_de_respuesta(bruto)


def sondear(ruta_serie):
    """Lee MicroPython y, si está, la versión del programa. None si no contesta."""
    serie = None
    try:
        serie, _ruta = conexion.abrir_en_bruto(
            ruta_serie, Serie, time.sleep, listar=puertos_serie
        )
        texto = ejecutar(serie, copiar.SONDA, 4)
        try:
            texto += "\n" + ejecutar(serie, copiar.SONDA_PROGRAMA, 4)
        except Exception:
            pass
        if "MP|" not in texto:
            return None
        return texto
    except Exception:
        return None
    finally:
        if serie is not None:
            try:
                serie.cerrar()
            except Exception:
                pass


def sondear_primero(puertos):
    for puerto in puertos:
        texto = sondear(puerto)
        if texto:
            return puerto, texto
    return None, ""


def explicar_bootsel(version_vista, exigida="1.29.0"):
    if version_vista:
        decir("MicroPython es " + version_vista + ". Hace falta " + exigida + " o más nuevo.")
        decir("Hay que instalar el sistema de la placa otra vez.")
    else:
        decir("No veo MicroPython en la placa.")
        decir("Hay que instalar el sistema antes del programa.")
    decir("")
    decir("1. Desenchufa la Pico.")
    decir("2. Mantén pulsado el botón blanco. Se llama BOOTSEL y es pequeño.")
    decir("3. Sin soltarlo, enchufa el cable USB al Mac. Tiene que servir para datos.")
    decir("4. Suelta el botón.")
    decir("")
    decir("Cuando el Mac vea la placa, sigo yo solo. No pulses ninguna tecla.")


def esperar_un_volumen(segundos):
    limite = time.time() + segundos
    while time.time() < limite:
        hallados = buscar_volumenes()
        if len(hallados) > 1:
            raise RuntimeError(
                "Hay más de una placa enchufada. Deja solo una y vuelve a empezar."
            )
        if len(hallados) == 1:
            return hallados[0]
        time.sleep(0.5)
    return None


def instalar_sistema(clave, ruta, anteriores):
    datos = placas.PLACAS[clave]
    decir("Instalo el sistema de la " + datos["nombre"] + " (chip " + datos["chip"] + ").")
    uf2 = descargar(clave)
    copiar_uf2(uf2, ruta)
    time.sleep(2)
    return esperar_puerto(anteriores)


def terminar_bien(version):
    decir(decision.mensaje_programa(version))
    avisar_si_hay_version_en_internet(version)
    decir("")
    decir("Hecho. Desenchufa el cable USB.")
    decir("Enchufa el temporizador a su fuente de 5 V.")
    decir("La ampliadora debe seguir apagada y la luz de seguridad encendida.")
    decir("En el móvil, la red se llama DT- y los 4 últimos caracteres de la placa. La clave es DISPARAFILM.")
    esperar_enter_final()


def avisar_si_hay_version_en_internet(local):
    def leer(url):
        with urllib.request.urlopen(url, timeout=4) as respuesta:
            return respuesta.read()

    publicada = decision.consultar_publicacion(leer)
    aviso = decision.aviso_publicacion(publicada, local)
    if aviso:
        decir(aviso)


REINTENTOS_CORTE = 6
ESPERA_PUERTO_CORTE_S = 25


class CorteDeCable(Exception):
    """El puerto USB desapareció (la placa se reinició)."""


def _es_corte(error):
    if isinstance(error, CorteDeCable):
        return True
    if isinstance(error, OSError):
        return True
    texto = str(error)
    return "no contestó entero" in texto or "Device not configured" in texto


def ejecutar_seguro(serie, codigo, segundos=4):
    try:
        return ejecutar(serie, codigo, segundos)
    except OSError as error:
        raise CorteDeCable(str(error))


def _soltar_perro(serie):
    """Apaga el perro guardián del programa viejo, si sigue en marcha."""
    try:
        salida = ejecutar_seguro(serie, copiar.orden_perro(), 4)
    except RuntimeError:
        return ""
    for linea in salida.splitlines():
        if linea.startswith("PERRO|"):
            return linea.split("|", 1)[1].strip()
    return ""


def _abrir_para_copiar(ruta_serie):
    serie, ruta = conexion.abrir_en_bruto(
        ruta_serie, Serie, time.sleep, listar=puertos_serie
    )
    _soltar_perro(serie)
    return serie, ruta


def _reconectar(ruta_serie):
    """Espera a que vuelva el puerto y entra otra vez en bruto."""
    decir("Se cortó el cable un momento (la placa se reinició). Espero y sigo yo solo…")
    hallados = conexion.esperar_puertos(ESPERA_PUERTO_CORTE_S, puertos_serie, time.sleep)
    if not hallados:
        raise RuntimeError(
            "No vuelve a aparecer la placa por el cable. Desenchufa el USB, "
            "enchúfalo otra vez y vuelve a hacer doble clic."
        )
    preferido = ruta_serie if ruta_serie in hallados else hallados[0]
    return _abrir_para_copiar(preferido)


def copiar_programa(ruta_serie):
    firmware = copiar.carpeta_firmware(__file__)
    manifiesto = os.path.join(firmware, "MANIFEST.txt")
    nombres = copiar.leer_manifiesto(manifiesto)
    directos, _nombre_main = copiar.orden_de_copia(nombres)
    cola = list(directos) + ["main.py"]
    serie = None
    cortes = 0
    while True:
        try:
            if serie is None:
                serie, ruta_serie = _abrir_para_copiar(ruta_serie)
            decir("La placa responde. Miro qué sistema tiene.")
            texto = ejecutar_seguro(serie, copiar.SONDA, 4)
            decir(texto.strip() or "(sin datos de versión)")
            if "MP|" not in texto:
                raise RuntimeError(
                    "La placa no dijo su versión. Desenchúfala, enchúfala y vuelve a empezar."
                )
            # Aparta el programa viejo: si la placa se reinicia, no vuelve a
            # arrancar main.py (que enciende el perro guardián).
            ejecutar_seguro(serie, copiar.orden_aparcar_main(), 4)
            _soltar_perro(serie)
            break
        except Exception as error:
            if not _es_corte(error) or cortes >= REINTENTOS_CORTE:
                if serie is not None:
                    try:
                        serie.cerrar()
                    except Exception:
                        pass
                raise
            cortes += 1
            if serie is not None:
                try:
                    serie.cerrar()
                except Exception:
                    pass
            serie, ruta_serie = _reconectar(ruta_serie)
    try:
        total = len(cola)
        decir("Copio el programa (" + str(total) + " archivos)…")
        cortes = 0
        indice = 0
        pendientes = []
        while indice < total:
            nombre = cola[indice]
            ruta = os.path.join(firmware, nombre)
            try:
                cambio = _enviar_archivo(
                    serie, ruta, copiar.nombre_nuevo(nombre), indice, total
                )
                if cambio:
                    pendientes.append(nombre)
                indice += 1
            except Exception as error:
                if not _es_corte(error) or cortes >= REINTENTOS_CORTE:
                    raise
                cortes += 1
                presentacion.cerrar_linea()
                try:
                    serie.cerrar()
                except Exception:
                    pass
                serie, ruta_serie = _reconectar(ruta_serie)
                # Repite este archivo desde el principio (se escribe en .nuevo).
        presentacion.mostrar_barra(total, total, "listo", terminar=True)
        if pendientes:
            decir("Cambio el programa y reinicio la placa.")
        else:
            decir("El programa ya estaba al día. Reinicio la placa.")
        _soltar_perro(serie)
        try:
            ejecutar(serie, copiar.orden_canje_todos(pendientes), 3)
        except RuntimeError as error:
            if "Traceback" in str(error):
                raise
            decir("La placa se reinicia. Es normal que el cable se corte.")
        except OSError:
            decir("La placa se reinicia. Es normal que el cable se corte.")
    finally:
        presentacion.cerrar_linea()
        try:
            serie.cerrar()
        except Exception:
            pass


def _sha_en_placa(serie, nombre):
    try:
        texto = ejecutar_seguro(serie, copiar.orden_sha(nombre), 4)
    except Exception:
        return ""
    return copiar.sha_de_respuesta(texto)


def _enviar_archivo(serie, ruta, nombre_en_placa, indice=0, total=1):
    """Escribe el archivo en .nuevo. Devuelve True si había que copiarlo."""
    with open(ruta, "rb") as archivo:
        contenido = archivo.read()
    local = hashlib.sha256(contenido).hexdigest()
    visto = nombre_en_placa.replace(copiar.SUFIJO_NUEVO, "")
    candidatos = [nombre_en_placa, visto]
    if visto == "main.py":
        candidatos.append("main.py.aparte")
    for candidato in candidatos:
        if _sha_en_placa(serie, candidato) == local:
            presentacion.mostrar_barra(indice + 1, total, visto + " (ya estaba)")
            return False
    ordenes = copiar.trozos(nombre_en_placa, contenido)
    trozos = len(ordenes)
    salida = ""
    for i, orden in enumerate(ordenes):
        presentacion.mostrar_barra(
            indice + ((i + 1) / float(trozos)),
            total,
            visto,
        )
        salida = ejecutar_seguro(serie, orden, 8)
    esperado = "TAM|" + str(len(contenido))
    if esperado not in (salida or ""):
        salida = ejecutar_seguro(serie, copiar.orden_de_tamano(nombre_en_placa), 4)
    if esperado not in salida:
        raise RuntimeError(
            "El archivo " + visto + " no llegó entero. Repite la instalación."
        )
    return True


def version_de_esta_copia():
    ruta = os.path.join(copiar.carpeta_firmware(__file__), "dt_version.py")
    with open(ruta, encoding="utf-8") as archivo:
        return decision.version_local(archivo.read())


def copiar_y_cerrar(puerto):
    copiar_programa(puerto)
    terminar_bien(version_de_esta_copia())
    return 0


def main():
    decir(presentacion.cabecera(version_de_esta_copia()))
    decir("© 2026 Disparafilm")
    decir("Basado en el trabajo original de visogonzalez (GPL-3.0)")
    decir("Licencia GNU GPL v3.0. Sin garantía.")
    decir("")
    if sys.platform != "darwin":
        decir("Este instalador de doble clic es para un Mac.")
        decir("En Windows usa la página de actualización con Chrome,")
        decir("después de copiar a mano el archivo UF2. Está explicado en el README.")
        esperar_enter_final()
        return 1
    anteriores = puertos_serie()
    # Respaldo oculto, por si el cable contesta pero la lectura falla.
    if os.environ.get("DISPARATIMER_SOLO_COPIAR") == "1" and anteriores:
        try:
            return copiar_y_cerrar(anteriores[0])
        except Exception as error:
            presentacion.cerrar_linea()
            decir("No pude copiar el programa.")
            decir(str(error))
            esperar_enter_final()
            return 1
    volumenes = buscar_volumenes()
    if len(volumenes) > 1:
        decir("Hay más de una placa enchufada. Deja solo una y vuelve a empezar.")
        esperar_enter_final()
        return 1
    if not volumenes:
        decir("Miro si la placa ya tiene el sistema, por el cable USB.")
        if not anteriores:
            decir("Espero a que el Mac vea la placa por el cable…")
            anteriores = conexion.esperar_puertos(
                conexion.ESPERA_PUERTOS_S, puertos_serie, time.sleep
            )
        puerto, texto = sondear_primero(anteriores)
        datos_sonda = decision.interpretar_sonda(texto)
        clave_vista = placas.clave_de_maquina(datos_sonda.get("MAQUINA"))
        ficha = ficha_de(clave_vista or "picow")
        esperada = decision.version_exigida(ficha.get("version"))
        if puerto and decision.decidir(False, texto, esperada) == "copiar":
            datos = decision.interpretar_sonda(texto)
            decir(decision.mensaje_ya_instalado(datos.get("MP") or datos.get("RELEASE")))
            if datos.get("FW"):
                decir("El programa que hay ahora es la versión " + datos["FW"] + ".")
            try:
                return copiar_y_cerrar(puerto)
            except Exception as error:
                presentacion.cerrar_linea()
                decir("No pude copiar el programa.")
                decir(str(error))
                esperar_enter_final()
                return 1
        explicar_bootsel(
            (datos_sonda.get("MP") if texto else "") or "",
            ".".join(str(n) for n in esperada),
        )
        try:
            hallado = esperar_un_volumen(180)
        except RuntimeError as error:
            decir(str(error))
            esperar_enter_final()
            return 1
        if not hallado:
            decir("No apareció la placa. Vuelve a hacer doble clic y repite el botón blanco.")
            esperar_enter_final()
            return 1
        volumenes = [hallado]
        anteriores = puertos_serie()
    clave, ruta, info = volumenes[0]
    decir("Veo la placa lista para el sistema.")
    decir(info.strip())
    try:
        puerto = instalar_sistema(clave, ruta, anteriores)
        decir("Placa en " + puerto)
        return copiar_y_cerrar(puerto)
    except Exception as error:
        decir("")
        decir("La instalación se ha detenido.")
        decir(str(error))
        esperar_enter_final()
        return 1


if __name__ == "__main__":
    sys.exit(main())
