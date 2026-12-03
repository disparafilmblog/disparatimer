# DisparaTimer — instalador para el Mac.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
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

import copiar
import placas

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


def descargar(clave):
    datos = placas.PLACAS[clave]
    os.makedirs(DESCARGAS, exist_ok=True)
    destino = os.path.join(DESCARGAS, os.path.basename(datos["url"]))
    if os.path.isfile(destino) and _coincide(destino, datos):
        decir("Ya estaba descargado y la comprobación cuadra.")
        return destino
    decir("Descargando el sistema de la " + datos["nombre"] + "…")
    decir(datos["url"])
    urllib.request.urlretrieve(datos["url"], destino)
    if not _coincide(destino, datos):
        os.remove(destino)
        raise RuntimeError(
            "La descarga no coincide con la copia oficial. "
            "No se ha copiado nada a la placa. Vuelve a intentarlo con internet."
        )
    return destino


def _coincide(ruta, datos):
    if os.path.getsize(ruta) != datos["tamano"]:
        return False
    digest = hashlib.sha256()
    with open(ruta, "rb") as archivo:
        while True:
            bloque = archivo.read(65536)
            if not bloque:
                break
            digest.update(bloque)
    return digest.hexdigest() == datos["sha256"]


def copiar_uf2(origen, volumen):
    destino = os.path.join(volumen, os.path.basename(origen))
    decir("Copiando el sistema a la placa…")
    with open(origen, "rb") as entrada, open(destino, "wb") as salida:
        while True:
            bloque = entrada.read(65536)
            if not bloque:
                break
            salida.write(bloque)
        salida.flush()
        os.fsync(salida.fileno())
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
        self.antes = termios.tcgetattr(self.fd)
        tty.setraw(self.fd)
        self.buf = b""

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
    serie.escribir(b"\x03")
    time.sleep(0.15)
    serie.escribir(b"\x03")
    time.sleep(0.3)
    serie.tomar()
    serie.escribir(b"\x01")
    visto = serie.esperar("raw REPL", 3)
    if b"raw REPL" not in visto:
        raise RuntimeError(
            "La placa no dejó paso al instalador. Desenchúfala, enchúfala otra vez y repite enseguida."
        )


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
        serie._leer_un_rato(0.2)
    bruto = serie.tomar()
    if not copiar.respuesta_completa(bruto):
        raise RuntimeError(
            "La placa no contestó entero. Desenchúfala, enchúfala y vuelve a empezar."
        )
    return copiar.texto_de_respuesta(bruto)


def copiar_programa(ruta_serie):
    firmware = copiar.carpeta_firmware(__file__)
    manifiesto = os.path.join(firmware, "MANIFEST.txt")
    nombres = copiar.leer_manifiesto(manifiesto)
    directos, nombre_main = copiar.orden_de_copia(nombres)
    serie = Serie(ruta_serie)
    try:
        entrar_en_bruto(serie)
        decir("La placa responde. Miro qué sistema tiene.")
        texto = ejecutar(serie, copiar.SONDA, 4)
        decir(texto.strip() or "(sin datos de versión)")
        if "MP|" not in texto:
            raise RuntimeError(
                "La placa no dijo su versión. Desenchúfala, enchúfala y vuelve a empezar."
            )
        for nombre in directos:
            ejecutar(serie, copiar.orden_de_respaldo(nombre), 4)
            _enviar_archivo(serie, os.path.join(firmware, nombre), nombre)
        _enviar_archivo(serie, os.path.join(firmware, "main.py"), nombre_main)
        decir("Cambio el programa y reinicio la placa.")
        try:
            ejecutar(serie, copiar.orden_de_canje(directos + ["main.py"]), 3)
        except RuntimeError as error:
            # El reinicio corta el cable antes de la respuesta completa.
            # Un error de Python sí hay que verlo.
            if "Traceback" in str(error):
                raise
            decir("La placa se reinicia. Es normal que el cable se corte.")
        except OSError:
            decir("La placa se reinicia. Es normal que el cable se corte.")
    finally:
        serie.cerrar()


def _enviar_archivo(serie, ruta, nombre_en_placa):
    with open(ruta, "rb") as archivo:
        contenido = archivo.read()
    decir("Copiando " + nombre_en_placa + " (" + str(len(contenido)) + " bytes)…")
    for orden in copiar.trozos(nombre_en_placa, contenido):
        ejecutar(serie, orden, 4)
    salida = ejecutar(serie, copiar.orden_de_tamano(nombre_en_placa), 4)
    esperado = "TAM|" + str(len(contenido))
    if esperado not in salida:
        raise RuntimeError(
            "El archivo " + nombre_en_placa + " no llegó entero. Repite la instalación."
        )


def main():
    decir("DisparaTimer — instalación")
    decir("© 2026 Jesús Rodríguez de Medina (Disparafilm)")
    decir("Basado en el trabajo original de Juan Carlos Viso (visogonzalez)")
    decir("Licencia GNU GPL v3.0. Sin garantía.")
    decir("")
    if sys.platform != "darwin":
        decir("Este instalador de doble clic es para un Mac.")
        decir("En Windows usa la página de actualización con Chrome,")
        decir("después de copiar a mano el archivo UF2. Está explicado en el README.")
        esperar_enter_final()
        return 1
    decir("Paso 1 de 5. Busco la placa en modo de instalación.")
    decir("Si no la has preparado: desenchúfala, mantén el botón blanco BOOTSEL,")
    decir("enchufa el USB sin soltar y suelta el botón cuando aparezca un disco.")
    anteriores = puertos_serie()
    volumenes = buscar_volumenes()
    if not volumenes:
        decir("")
        decir("No veo la placa en modo de instalación.")
        decir("Pulsa C y Enter si MicroPython ya está y solo quieres copiar el programa.")
        decir("Cualquier otra tecla sale para que repitas el paso del botón BOOTSEL.")
        try:
            opcion = input("> ").strip().upper()
        except EOFError:
            opcion = ""
        if opcion != "C":
            esperar_enter_final()
            return 1
        if not anteriores:
            decir("Tampoco veo la placa por el cable. Revisa el cable y vuelve a empezar.")
            esperar_enter_final()
            return 1
        puerto = anteriores[0]
        decir("Uso " + puerto)
        try:
            copiar_programa(puerto)
        except Exception as error:
            decir("No pude copiar el programa.")
            decir(str(error))
            esperar_enter_final()
            return 1
        decir("Paso 5 de 5. Hecho. Desenchufa el USB y enchufa el temporizador a su fuente de 5 V.")
        esperar_enter_final()
        return 0
    if len(volumenes) > 1:
        decir("Hay más de una placa enchufada. Deja solo una y vuelve a empezar.")
        esperar_enter_final()
        return 1
    clave, ruta, info = volumenes[0]
    datos = placas.PLACAS[clave]
    decir("")
    decir("He encontrado una " + datos["nombre"] + " (chip " + datos["chip"] + ").")
    decir("El disco dice:")
    decir(info.strip())
    decir("")
    decir("Paso 2 de 5. Voy a instalar MicroPython " + datos["nombre"] + ".")
    decir("Es el sistema que permite ejecutar el programa. Cada chip lleva el suyo.")
    pausa("Si esta placa no es esa, cierra la ventana. Si sí, pulsa Enter.")
    try:
        decir("Paso 3 de 5. Descargo el archivo oficial y compruebo que no se ha cortado.")
        uf2 = descargar(clave)
        decir("Paso 4 de 5. Lo copio a la placa. Ella se reinicia sola: el disco desaparece.")
        copiar_uf2(uf2, ruta)
        time.sleep(2)
        decir("Paso 5 de 5. Copio el programa DisparaTimer.")
        puerto = esperar_puerto(anteriores)
        decir("Placa en " + puerto)
        copiar_programa(puerto)
    except Exception as error:
        decir("")
        decir("La instalación se ha detenido.")
        decir(str(error))
        esperar_enter_final()
        return 1
    decir("")
    decir("Hecho. Desenchufa el cable USB.")
    decir("Enchufa el temporizador a su fuente de 5 V.")
    decir("La ampliadora debe seguir apagada y la luz de seguridad encendida.")
    decir("En el móvil, la red se llama DISPARATIMER y la clave es DISPARAFILM.")
    esperar_enter_final()
    return 0


if __name__ == "__main__":
    sys.exit(main())
