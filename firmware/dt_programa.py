# DisparaTimer — programa principal del temporizador de ampliadora.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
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
# Modificado en diciembre de 2026 por Disparafilm:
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


VENTANA_INSTALADOR_MS = 3000


def ventana_instalador(esperar, milis=None):
    """True si el cable manda algo al arrancar: dejamos el intérprete libre."""
    if milis is None:
        milis = VENTANA_INSTALADOR_MS
    try:
        return bool(esperar(milis))
    except Exception:
        return False


def _hay_usb_hablando(milis):
    import select

    sonda = select.poll()
    try:
        sonda.register(sys.stdin, select.POLLIN)
        return bool(sonda.poll(milis))
    except Exception:
        return False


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
    conexion.listen(8)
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
    import dt_http
    import dt_rutas

    def despachar(metodo, ruta, cabeceras, cuerpo):
        return dt_rutas.atender(ctx, metodo, ruta, cabeceras, cuerpo)

    return dt_http.atender_pendientes(
        servidor, despachar, alimentar, dt_http.MAX_CUERPO
    )


def _encargo_antes_del_resto(alimentar, modulo_time, gc):
    """Baja la actualización antes de cargar la página y el Bluetooth."""
    try:
        import os

        os.stat("instalacion.encargo")
    except OSError:
        print("Encargo: no hay")
        return "nada"
    import dt_encargo

    accion = dt_encargo.cumplir_al_arranque(alimentar, modulo_time, gc)
    if accion == "reinicio":
        import machine

        machine.reset()
    return accion


def _programa():
    import gc
    import time

    _apagar_ya()
    perro = _Perro()
    perro.alimentar()
    _encargo_antes_del_resto(perro.alimentar, time, gc)

    import dt_archivos
    import dt_config
    import dt_exposicion
    import dt_ordenes
    import dt_protocolo
    import dt_red
    import dt_reles
    import dt_version

    print("DisparaTimer", dt_version.VERSION)
    print("© 2026 Disparafilm")
    print("Basado en el trabajo original de visogonzalez (GPL-3.0)")
    print("Licencia GNU GPL v3.0. Sin garantia.")

    disco = dt_archivos.Disco()
    ajustes = dt_config.cargar(disco)
    red_antes = ajustes.get("nombre_red")
    reles = dt_reles.crear()
    reloj_espera = _RelojSimple(time)

    def dormir(ms):
        time.sleep_ms(ms)

    red = dt_red.arrancar(ajustes, reloj_espera, dormir, perro.alimentar)
    dt_config.fijar_sufijo(dt_config.sufijo_de_mac(dt_red.mac_de(red["ap"])))
    if dt_config.hay_que_guardar_nombre(red_antes, ajustes):
        try:
            dt_config.guardar(disco, dt_config.para_disco(ajustes))
        except Exception as error:
            print("No guardé el nombre de la red:", error)
    red["anunciado"] = False
    from machine import Timer

    reloj = dt_exposicion.RelojPlaca(time, Timer)
    exposicion = dt_exposicion.Exposicion(reloj, reles, ajustes["ajuste_ms"])
    udp = _abrir_udp()
    web = _abrir_web()
    import dt_mdns

    ip_ap, ip_sta = "", ""
    try:
        ip_ap = red["ap"].ifconfig()[0]
    except Exception:
        pass
    try:
        if red["sta"].isconnected():
            ip_sta = red["sta"].ifconfig()[0]
    except Exception:
        pass
    mdns = dt_mdns.abrir(ip_ap or None, ip_sta or None)
    dns_ap = dt_mdns.abrir_dns()
    import dt_ble

    radio_ble = dt_ble.crear(ajustes.get("nombre_red") or None)
    import dt_actualizacion

    dt_actualizacion.confirmar_arranque(disco)
    dt_actualizacion.anunciar_memoria("Arranque: memoria")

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
    ctx.motivo_red = red.get("motivo") or ""
    ctx.ap = red["ap"]
    ctx.sta = red["sta"]
    ctx.ble = radio_ble

    def _tiene_internet():
        try:
            return bool(red["sta"].isconnected())
        except Exception:
            return False

    def _salida():
        return dt_red.datos_salida(red["sta"]) or {}

    def _en_github(hacer):
        """Apaga el Bluetooth durante el TLS y lo enciende al salir, bien o mal."""
        try:
            radio_ble.apagar()
            return hacer()
        finally:
            radio_ble.encender()

    def _leer_url(url, alimentar=None):
        def hacer():
            import dt_actualizacion

            dt_red.reafirmar_salida(red["sta"])
            gc.collect()
            datos = _salida() or {}
            return dt_actualizacion.leer_url(
                url,
                alimentar or perro.alimentar,
                origen=datos.get("ip"),
                dns=datos.get("dns"),
            )

        return _en_github(hacer)

    def _consultar_url(url, alimentar=None):
        def hacer():
            import dt_actualizacion

            dt_red.reafirmar_salida(red["sta"])
            gc.collect()
            datos = _salida() or {}
            return dt_actualizacion.consultar_url(
                url,
                alimentar or perro.alimentar,
                origen=datos.get("ip"),
                dns=datos.get("dns"),
            )

        return _en_github(hacer)

    ctx.consulta_diferida = True
    ctx.instalar_diferido = True
    ctx.tiene_internet = _tiene_internet
    ctx.escanear = lambda: dt_red.escanear_nombres(red["sta"], perro.alimentar)
    def _bajar_archivo(nombre, url, sha, alimentar=None):
        def hacer():
            import dt_bajar

            dt_red.reafirmar_salida(red["sta"])
            gc.collect()
            datos = _salida() or {}
            return dt_bajar.guardar_desde_url(
                disco,
                nombre,
                url,
                sha,
                alimentar or perro.alimentar,
                origen=datos.get("ip"),
                dns=datos.get("dns"),
            )

        return _en_github(hacer)

    def _bajar_texto(url, alimentar=None):
        def hacer():
            import dt_bajar

            dt_red.reafirmar_salida(red["sta"])
            gc.collect()
            datos = _salida() or {}
            return dt_bajar.bajar_texto(
                url,
                alimentar or perro.alimentar,
                origen=datos.get("ip"),
                dns=datos.get("dns"),
            )

        return _en_github(hacer)

    ctx.leer_url = _leer_url
    ctx.consultar_url = _consultar_url
    ctx.bajar_archivo = _bajar_archivo
    ctx.bajar_texto = _bajar_texto
    ctx.alimentar = perro.alimentar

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
    if mdns is not None:
        try:
            sonda.register(mdns, select.POLLIN)
        except Exception:
            mdns = None
    if dns_ap is not None:
        try:
            sonda.register(dns_ap, select.POLLIN)
        except Exception:
            dns_ap = None
    ctx.mdns_sta_unida = bool(ip_sta)
    ctx.mdns_anuncio = time.ticks_ms()
    if mdns is not None:
        if ip_ap:
            dt_mdns.anunciar(mdns, ip_ap)
        if ip_sta:
            dt_mdns.anunciar(mdns, ip_sta)
    vueltas = 0
    ultimo_led = time.ticks_ms()
    while True:
        perro.alimentar()
        if dt_red.avanzar(red, reloj_espera, perro.alimentar):
            if not red.get("anunciado"):
                red["anunciado"] = True
                ctx.aviso_red = red["aviso"]
                ctx.motivo_red = red.get("motivo") or ""
                if red.get("casa"):
                    print("Wi-Fi de casa conectado.")
                elif red["aviso"]:
                    print(red["aviso"])
        aviso = dt_ordenes.mensaje_fin(ctx)
        if aviso is not None:
            destino, datos = aviso
            if destino is not None and not dt_ordenes.es_origen_ble(destino):
                try:
                    udp.sendto(datos, destino)
                except OSError as error:
                    print("FIN:", error)
            if radio_ble.conectado():
                radio_ble.enviar(datos)
        if not getattr(ctx, "instalando", False):
            radio_ble.atender(ctx)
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
                    import dt_encargo
                    dt_encargo.sincronizar(ctx.disco)
                    # La respuesta HTTP ya salió. El móvil pinta el aviso
                    # y luego cambia el punto de acceso o se reinicia.
                    espera = 0
                    while espera < 2000:
                        perro.alimentar()
                        time.sleep_ms(200)
                        espera += 200
                    import machine
                    machine.reset()
            elif mdns is not None and _mismo_socket(entrada, mdns):
                try:
                    ip_ap = red["ap"].ifconfig()[0]
                except Exception:
                    ip_ap = ""
                try:
                    ip_sta = red["sta"].ifconfig()[0] if red["sta"].isconnected() else ""
                except Exception:
                    ip_sta = ""
                dt_mdns.atender(mdns, ip_ap, ip_sta)
            elif dns_ap is not None and _mismo_socket(entrada, dns_ap):
                try:
                    ip_ap = red["ap"].ifconfig()[0]
                except Exception:
                    ip_ap = "192.168.4.1"
                dt_mdns.atender_dns(dns_ap, ip_ap or "192.168.4.1")
        if not listos and not exposicion.activa:
            import dt_rutas

            if getattr(ctx, "descarga_pedida", False):
                dt_rutas.ejecutar_descarga_si_toca(ctx)
            elif (
                getattr(ctx, "instalacion", None)
                and ctx.instalacion.get("fase") == "descargada"
            ):
                # Nadie está mirando: igual se reinicia para cargar lo bajado.
                espera = 0
                while espera < 2000:
                    perro.alimentar()
                    time.sleep_ms(200)
                    espera += 200
                import machine
                machine.reset()
            elif (
                not getattr(ctx, "instalando", False)
                and getattr(ctx, "consulta_pedida", False)
            ):
                dt_rutas.ejecutar_consulta_si_toca(ctx)
        vueltas += 1
        if vueltas >= 200:
            vueltas = 0
            gc.collect()
            if mdns is not None and time.ticks_diff(time.ticks_ms(), ctx.mdns_anuncio) >= dt_mdns.ANUNCIO_MS:
                ctx.mdns_anuncio = time.ticks_ms()
                try:
                    ip_ap = red["ap"].ifconfig()[0]
                except Exception:
                    ip_ap = ""
                if ip_ap:
                    dt_mdns.anunciar(mdns, ip_ap)
                try:
                    if red["sta"].isconnected():
                        ip_sta = red["sta"].ifconfig()[0]
                        if ip_sta and ip_sta != "0.0.0.0":
                            dt_mdns.anunciar(mdns, ip_sta)
                except Exception:
                    pass
            if mdns is not None and not ctx.mdns_sta_unida:
                try:
                    if red["sta"].isconnected():
                        ip_nueva = red["sta"].ifconfig()[0]
                        if ip_nueva and ip_nueva != "0.0.0.0":
                            dt_mdns._unir_grupo(mdns, ip_nueva)
                            ctx.mdns_sta_unida = True
                except Exception:
                    ctx.mdns_sta_unida = True


ARCHIVO_INSTALADOR = "instalador.aqui"


def hay_instalador(existe=None):
    """True si el instalador del Mac dejó su marca antes de reiniciar."""
    if existe is None:
        def existe(nombre):
            try:
                import os
                os.stat(nombre)
                return True
            except OSError:
                return False
    try:
        return bool(existe(ARCHIVO_INSTALADOR))
    except Exception:
        return False


def arranque():
    _apagar_ya()
    try:
        if hay_instalador() or ventana_instalador(_hay_usb_hablando):
            try:
                print("Instalador en el cable. Interprete listo.")
            except Exception:
                pass
            return
        _programa()
    except KeyboardInterrupt:
        _apagar_ya()
        try:
            import machine
            machine.soft_reset()
        except Exception:
            return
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
