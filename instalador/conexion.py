# DisparaTimer — hablar con la Pico por el cable, con reintentos.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Entrada al intérprete en bruto (raw REPL).

El programa de la placa está ocupado con la red y el perro guardián
no se puede apagar. Un solo intento de 3 segundos suele fallar la
primera vez: el puerto aún no está listo, o la placa no suelta el
programa a la primera. Aquí se reintenta sola, se pide un rearranque
suave y no se pide desenchufar hasta agotar los intentos.
"""

CTRL_C = b"\x03"
CTRL_A = b"\x01"
CTRL_B = b"\x02"
CTRL_D = b"\x04"

INTENTOS_BRUTO = 5
ESPERA_BRUTO_S = 1.2
ESPERA_PUERTOS_S = 20
VENTANA_TRAS_REINICIO_S = 0.5

MENSAJE_SIN_PASO = (
    "No he podido hablar con la placa después de varios intentos. "
    "Desenchufa el cable USB, espera dos segundos, enchúfalo otra vez "
    "y vuelve a hacer doble clic. El cable tiene que servir para datos, "
    "no solo para cargar."
)


def esperar_puertos(limite_s, listar, dormir, reloj=None):
    """Espera a que aparezca un puerto serie. Devuelve la lista, o vacía."""
    if reloj is None:
        import time
        reloj = time.time
    fin = reloj() + float(limite_s)
    while reloj() < fin:
        hallados = listar() or []
        if hallados:
            return list(hallados)
        dormir(0.25)
    return list(listar() or [])


def estimular_bruto(serie, dormir):
    """Varios Ctrl-C y un Ctrl-A, que es lo que pide el intérprete en bruto."""
    serie.tomar()
    n = 0
    while n < 4:
        serie.escribir(CTRL_C)
        dormir(0.08)
        n += 1
    dormir(0.1)
    serie.tomar()
    serie.escribir(CTRL_A)


def intento_bruto(serie, dormir, espera_s=None):
    """Un intento. Devuelve (True, leido) si aparece «raw REPL»."""
    if espera_s is None:
        espera_s = ESPERA_BRUTO_S
    estimular_bruto(serie, dormir)
    visto = serie.esperar("raw REPL", espera_s)
    return (b"raw REPL" in visto), visto


def pedir_reinicio_suave(serie, dormir):
    """Vuelve al intérprete normal y manda Ctrl-D (rearranque suave)."""
    serie.escribir(CTRL_B)
    dormir(0.1)
    serie.tomar()
    serie.escribir(CTRL_D)
    dormir(0.2)


def _cerrar(serie):
    if serie is None:
        return
    try:
        serie.cerrar()
    except Exception:
        pass


def _elegir_puerto(preferido, listar):
    if listar is None:
        return preferido
    try:
        hallados = list(listar() or [])
    except Exception:
        return preferido
    if not hallados:
        return preferido
    if preferido in hallados:
        return preferido
    return hallados[0]


def entrar_en_bruto(
    serie,
    dormir,
    intentos=None,
    reiniciar=None,
    espera_s=None,
):
    """Reintenta entrar en raw REPL. «reiniciar» se llama entre intentos fallidos.

    No lanza el aviso de desenchufar hasta agotar los intentos.
    """
    if intentos is None:
        intentos = INTENTOS_BRUTO
    n = 0
    while n < intentos:
        ok, _visto = intento_bruto(serie, dormir, espera_s)
        if ok:
            return True
        if reiniciar is not None:
            try:
                reiniciar(serie, n)
            except Exception:
                pass
        n += 1
        if n < intentos:
            dormir(0.4 * n)
    raise RuntimeError(MENSAJE_SIN_PASO)


def abrir_en_bruto(
    ruta,
    fabrica_serie,
    dormir,
    intentos=None,
    listar=None,
    espera_s=None,
    espera_tras_reinicio=None,
):
    """Abre el puerto, entra en bruto, hace un rearranque suave y vuelve a entrar.

    El rearranque suave deja la placa sin el perro guardián, en la
    ventana de arranque, para poder copiar con calma.
    Devuelve (serie, ruta_usada).
    """
    if intentos is None:
        intentos = INTENTOS_BRUTO
    if espera_tras_reinicio is None:
        espera_tras_reinicio = VENTANA_TRAS_REINICIO_S
    actual = ruta
    serie = None
    n = 0
    try:
        while n < intentos:
            _cerrar(serie)
            serie = None
            actual = _elegir_puerto(actual, listar)
            try:
                serie = fabrica_serie(actual)
            except OSError:
                n += 1
                dormir(0.5 * n)
                continue
            ok, _visto = intento_bruto(serie, dormir, espera_s)
            if ok:
                try:
                    pedir_reinicio_suave(serie, dormir)
                except Exception:
                    pass
                _cerrar(serie)
                serie = None
                dormir(espera_tras_reinicio)
                actual = _elegir_puerto(actual, listar)
                try:
                    serie = fabrica_serie(actual)
                except OSError:
                    n += 1
                    dormir(0.5 * n)
                    continue
                ok, _visto = intento_bruto(serie, dormir, espera_s)
                if ok:
                    return serie, actual
            else:
                try:
                    pedir_reinicio_suave(serie, dormir)
                except Exception:
                    pass
            n += 1
            if n < intentos:
                dormir(0.5 * n)
        raise RuntimeError(MENSAJE_SIN_PASO)
    except Exception:
        _cerrar(serie)
        raise


def preparar_puerto(fd, modulo_termios, modulo_tty, modulo_fcntl=None):
    """Raw, 115200, CLOCAL/CREAD y DTR, como espera el puerto del Mac."""
    antes = modulo_termios.tcgetattr(fd)
    modulo_tty.setraw(fd)
    try:
        attrs = modulo_termios.tcgetattr(fd)
        attrs[2] = attrs[2] | modulo_termios.CREAD | modulo_termios.CLOCAL
        if hasattr(modulo_termios, "B115200"):
            attrs[4] = modulo_termios.B115200
            attrs[5] = modulo_termios.B115200
        attrs[6][modulo_termios.VMIN] = 0
        attrs[6][modulo_termios.VTIME] = 0
        modulo_termios.tcsetattr(fd, modulo_termios.TCSANOW, attrs)
    except Exception:
        pass
    if modulo_fcntl is not None:
        try:
            import struct
            tio_get = getattr(modulo_termios, "TIOCMGET", None)
            tio_set = getattr(modulo_termios, "TIOCMSET", None)
            dtr = getattr(modulo_termios, "TIOCM_DTR", 2)
            rts = getattr(modulo_termios, "TIOCM_RTS", 4)
            if tio_get is None:
                import sys
                if sys.platform == "darwin":
                    tio_get, tio_set = 0x4004746A, 0x8004746D
            if tio_get and tio_set:
                bits = struct.unpack("i", modulo_fcntl.ioctl(fd, tio_get, struct.pack("i", 0)))[0]
                bits = bits | dtr | rts
                modulo_fcntl.ioctl(fd, tio_set, struct.pack("i", bits))
        except Exception:
            pass
    return antes
