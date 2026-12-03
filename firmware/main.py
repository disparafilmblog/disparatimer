# DisparaTimer — programa principal del temporizador de ampliadora.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
#
# Este programa es software libre: puedes redistribuirlo y/o modificarlo
# bajo los términos de la Licencia Pública General de GNU, versión 3,
# publicada por la Free Software Foundation.
# Este programa se distribuye SIN NINGUNA GARANTÍA, ni siquiera la
# garantía implícita de COMERCIABILIDAD o IDONEIDAD PARA UN PROPÓSITO
# PARTICULAR. Consulta el archivo LICENSE.
#
#   https://github.com/visogonzalez/DisparaTimer
# App Android de visogonzalez:
#   https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
#
# Modificado en diciembre de 2026 por Jesús Rodríguez de Medina (Disparafilm):
# la placa cuenta el tiempo, acepta órdenes de texto, sirve una página
# de ajustes y puede actualizarse. Un paquete que no es una orden sigue
# intercambiando los dos relés, como el main.py original.
#
# GP16: relé de la ampliadora. GP17: relé de la luz de seguridad.
# GP22: puente a GND al encender para volver a los ajustes de fábrica.
# GP4 y GP5: reservados para una sonda de luz. No usar.

import sys


def _apagar_ya():
    try:
        from machine import Pin
        Pin(16, Pin.OUT).off()
        Pin(17, Pin.OUT).on()
    except Exception:
        pass


class _Perro(object):
    def __init__(self):
        self._wdt = None
        try:
            from machine import WDT
            self._wdt = WDT(timeout=8000)
        except Exception as error:
            print("Sin perro guardian:", error)

    def alimentar(self):
        if self._wdt is not None:
            self._wdt.feed()


class _RelojSimple(object):
    """Reloj de ticks para la espera de la red, antes de crear el de exposición."""

    def __init__(self, modulo_time):
        self.time = modulo_time

    def ahora(self):
        return self.time.ticks_ms()

    def transcurrido(self, inicio):
        return self.time.ticks_diff(self.time.ticks_ms(), inicio)


def _abrir_udp():
    import socket
    from dt_protocolo import PUERTO

    conexion = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        conexion.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    except OSError:
        pass
    conexion.bind(("0.0.0.0", PUERTO))
    conexion.setblocking(False)
    return conexion


def _abrir_web():
    import socket

    conexion = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        conexion.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    except OSError:
        pass
    conexion.bind(("0.0.0.0", 80))
    conexion.listen(2)
    conexion.setblocking(False)
    return conexion


def _mismo_socket(entrada, conexion):
    if entrada == conexion:
        return True
    try:
        return entrada == conexion.fileno()
    except Exception:
        return False


def _atender_web(servidor, ctx, alimentar):
    import dt_actualizacion
    import dt_http
    import dt_rutas

    try:
        cliente, _direccion = servidor.accept()
    except OSError:
        return False
    try:
        cliente.settimeout(0.2)

        def recv():
            try:
                return cliente.recv(1024)
            except OSError:
                return b""

        leido = dt_http.leer_peticion(recv, alimentar, dt_actualizacion.MAX_BYTES)
        if leido is None:
            cliente.send(dt_http.formatear_respuesta(400, "text/plain", b"peticion"))
            return False
        estado, metodo, ruta, cabeceras, cuerpo = leido
        if estado == "grande":
            cliente.send(dt_http.formatear_respuesta(413, "application/json", b'{"ok":false,"error":"tamano"}'))
            return False
        codigo, tipo, respuesta, reiniciar = dt_rutas.atender(
            ctx, metodo, ruta, cabeceras, cuerpo
        )
        cliente.send(dt_http.formatear_respuesta(codigo, tipo, respuesta))
        return reiniciar
    except Exception as error:
        print("Web:", error)
        try:
            ctx.reles.apagar_ampliadora()
        except Exception:
            pass
        return False
    finally:
        try:
            cliente.close()
        except Exception:
            pass


def _programa():
    import gc
    import time

    import dt_actualizacion
    import dt_archivos
    import dt_config
    import dt_exposicion
    import dt_ordenes
    import dt_protocolo
    import dt_red
    import dt_reles
    import dt_version

    _apagar_ya()
    perro = _Perro()
    perro.alimentar()
    print("DisparaTimer", dt_version.VERSION)
    print("© 2026 Jesús Rodríguez de Medina (Disparafilm)")
    print("Basado en el trabajo original de Juan Carlos Viso (visogonzalez)")
    print("Licencia GNU GPL v3.0. Sin garantia.")

    disco = dt_archivos.Disco()
    ajustes = dt_config.cargar(disco)
    reles = dt_reles.crear()
    reloj_espera = _RelojSimple(time)

    def dormir(ms):
        time.sleep_ms(ms)

    red = dt_red.arrancar(ajustes, reloj_espera, dormir, perro.alimentar)
    from machine import Timer

    reloj = dt_exposicion.RelojPlaca(time, Timer)
    exposicion = dt_exposicion.Exposicion(reloj, reles, ajustes["ajuste_ms"])
    udp = _abrir_udp()
    web = _abrir_web()
    dt_actualizacion.confirmar_arranque(disco)

    class Ctx(object):
        pass

    ctx = Ctx()
    ctx.disco = disco
    ctx.ajustes = ajustes
    ctx.reles = reles
    ctx.exposicion = exposicion
    ctx.destino_fin = None
    ctx.version = dt_version.VERSION
    ctx.protocolo = dt_version.PROTOCOLO
    ctx.chip = dt_version.chip_de_esta_placa()
    ctx.aviso_red = red["aviso"]
    ctx.ap = red["ap"]
    ctx.sta = red["sta"]

    try:
        print("Red", ajustes["nombre_red"], red["ap"].ifconfig()[0])
    except Exception:
        print("Red", ajustes["nombre_red"])
    if red["aviso"]:
        print(red["aviso"])

    import select

    sonda = select.poll()
    sonda.register(udp, select.POLLIN)
    sonda.register(web, select.POLLIN)
    vueltas = 0
    ultimo_led = time.ticks_ms()
    while True:
        perro.alimentar()
        aviso = dt_ordenes.mensaje_fin(ctx)
        if aviso is not None:
            destino, datos = aviso
            try:
                udp.sendto(datos, destino)
            except OSError as error:
                print("FIN:", error)
        if exposicion.fallo:
            reles.apagar_ampliadora()
            exposicion.fallo = False
        if exposicion.activa and time.ticks_diff(time.ticks_ms(), ultimo_led) >= 200:
            reles.led_invertir()
            ultimo_led = time.ticks_ms()
        elif not exposicion.activa:
            reles.led_encendido()
        try:
            listos = sonda.poll(5)
        except Exception:
            listos = []
        for entrada, _evento in listos:
            if _mismo_socket(entrada, udp):
                try:
                    datos, origen = udp.recvfrom(1024)
                except OSError:
                    continue
                respuesta = dt_ordenes.procesar_udp(ctx, datos, origen)
                if respuesta is not None:
                    try:
                        udp.sendto(respuesta, origen)
                    except OSError as error:
                        print("UDP:", error)
            elif _mismo_socket(entrada, web):
                if _atender_web(web, ctx, perro.alimentar):
                    reles.apagar_ampliadora()
                    time.sleep_ms(300)
                    import machine
                    machine.reset()
        vueltas += 1
        if vueltas >= 200:
            vueltas = 0
            gc.collect()


def arranque():
    _apagar_ya()
    try:
        _programa()
    except Exception as error:
        _apagar_ya()
        try:
            print("FALLO", error)
        except Exception:
            pass
        try:
            import time
            time.sleep(1)
            import machine
            machine.reset()
        except Exception:
            pass


if sys.platform == "rp2":
    arranque()
