# DisparaTimer — Bluetooth (Nordic UART) en la Pico W y la Pico 2 W.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Servicio Nordic UART (NUS) no bloqueante, junto al Wi-Fi.

Las órdenes de texto son las mismas que por UDP. aioble no viene en el
UF2 oficial 1.29.0; se usa el módulo bluetooth con IRQ.
"""

import dt_ordenes

UUID_SERVICIO = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
UUID_RX = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"
UUID_TX = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"
# UUID del servicio en little-endian, como va en el anuncio Bluetooth.
UUID_SERVICIO_LE = bytes((
    0x9E, 0xCA, 0xDC, 0x24, 0x0E, 0xE5, 0xA9, 0xE0,
    0x93, 0xF3, 0xA3, 0xB5, 0x01, 0x00, 0x40, 0x6E,
))
MTU_DEFECTO = 20
INTERVALO_ANUNCIO_US = 500000
PREFIJO_NOMBRE = "DisparaTimer-"

_IRQ_CENTRAL_CONNECT = 1
_IRQ_CENTRAL_DISCONNECT = 2
_IRQ_GATTS_WRITE = 3
_IRQ_MTU_EXCHANGED = 21

_FLAG_WRITE_NO_RESPONSE = 0x0004
_FLAG_WRITE = 0x0008
_FLAG_NOTIFY = 0x0010

_ADV_FLAGS = 0x01
_ADV_UUID128 = 0x07
_ADV_NOMBRE = 0x09


def es_origen_ble(origen):
    try:
        return origen is not None and origen[0] == "ble"
    except (TypeError, IndexError):
        return False


def nombre_anuncio(mac):
    """Nombre anunciado: DisparaTimer- más los 4 últimos hex de la MAC."""
    try:
        if mac and len(mac) >= 2:
            cola = "{:02X}{:02X}".format(mac[-2], mac[-1])
            return PREFIJO_NOMBRE + cola
    except Exception:
        pass
    return PREFIJO_NOMBRE + "0000"


def _pieza(tipo, valor):
    if isinstance(valor, str):
        valor = valor.encode("ascii")
    return bytes((len(valor) + 1, tipo)) + valor


def payload_anuncio(nombre):
    """Banderas y nombre. Cabe en los 31 bytes del anuncio."""
    return _pieza(_ADV_FLAGS, b"\x06") + _pieza(_ADV_NOMBRE, nombre)


def payload_respuesta(uuid_le=None):
    """Respuesta de exploración: UUID del servicio NUS."""
    if uuid_le is None:
        uuid_le = UUID_SERVICIO_LE
    return _pieza(_ADV_UUID128, uuid_le)


def trocear(datos, maximo=None):
    """Parte una respuesta en trozos del MTU (20 bytes por defecto)."""
    if maximo is None or maximo < 1:
        maximo = MTU_DEFECTO
    if isinstance(datos, str):
        datos = datos.encode("utf-8")
    if not datos:
        return []
    trozos = []
    i = 0
    while i < len(datos):
        trozos.append(datos[i : i + maximo])
        i += maximo
    return trozos


def extraer_ordenes(buffer, llegada):
    """Saca líneas terminadas en salto, o un paquete suelto sin salto."""
    if not llegada:
        return buffer, []
    if not isinstance(buffer, (bytes, bytearray)):
        buffer = b""
    if not isinstance(llegada, (bytes, bytearray)):
        llegada = bytes(llegada)
    buffer = bytes(buffer) + bytes(llegada)
    ordenes = []
    while True:
        n = -1
        for sep in (b"\n", b"\r"):
            i = buffer.find(sep)
            if i >= 0 and (n < 0 or i < n):
                n = i
        if n < 0:
            break
        ordenes.append(buffer[:n])
        buffer = buffer[n + 1 :]
        if buffer.startswith(b"\n") or buffer.startswith(b"\r"):
            buffer = buffer[1:]
    if llegada and not llegada.endswith((b"\n", b"\r")) and buffer:
        ordenes.append(buffer)
        buffer = b""
    return buffer, ordenes


class RadioInactiva(object):
    """Si el chip no tiene Bluetooth o no pudo arrancar."""

    activo = False
    nombre = ""

    def estado(self):
        return {
            "bluetooth": False,
            "bluetooth_nombre": "",
            "bluetooth_conectado": False,
            "bluetooth_pausa": bool(getattr(self, "en_pausa", False)),
        }

    def conectado(self):
        return False

    def enviar(self, datos):
        return

    def atender(self, ctx):
        return

    def callar(self):
        return

    def hablar(self):
        return

    def apagar(self):
        self.en_pausa = True

    def encender(self):
        self.en_pausa = False

    def fijar_nombre(self, nombre):
        if nombre:
            self.nombre = nombre


class RadioBle(object):
    def __init__(self, ble):
        self._ble = ble
        self.activo = False
        self.nombre = ""
        self._conn = None
        self._mtu = MTU_DEFECTO
        self._tx = None
        self._rx = None
        self._cola = []
        self._buffer = b""
        self._adv = b""
        self._resp = b""
        self.en_pausa = False

    def estado(self):
        return {
            "bluetooth": bool(self.activo),
            "bluetooth_nombre": self.nombre if self.activo else "",
            "bluetooth_conectado": self._conn is not None,
            "bluetooth_pausa": bool(self.en_pausa),
        }

    def conectado(self):
        return self._conn is not None

    def fijar_nombre(self, nombre):
        """Cambia el nombre anunciado. Si hay un teléfono unido, se aplica al salir."""
        if not nombre:
            return
        self.nombre = nombre
        if not self.activo:
            return
        self._adv = payload_anuncio(nombre)
        if self._conn is None:
            self._anunciar()

    def arrancar(self, nombre=None):
        ble = self._ble
        ble.active(True)
        try:
            ble.config(mtu=256)
        except Exception:
            pass
        mac = b""
        try:
            tipo_y_mac = ble.config("mac")
            mac = bytes(tipo_y_mac[1])
        except Exception:
            mac = b""
        if nombre:
            self.nombre = nombre
        else:
            self.nombre = nombre_anuncio(mac)
        import bluetooth

        uuid_servicio = bluetooth.UUID(UUID_SERVICIO)
        uuid_tx = bluetooth.UUID(UUID_TX)
        uuid_rx = bluetooth.UUID(UUID_RX)
        servicio = (
            uuid_servicio,
            (
                (uuid_tx, _FLAG_NOTIFY),
                (uuid_rx, _FLAG_WRITE | _FLAG_WRITE_NO_RESPONSE),
            ),
        )
        ble.irq(self._irq)
        ((self._tx, self._rx),) = ble.gatts_register_services((servicio,))
        try:
            ble.gatts_set_buffer(self._rx, 256, False)
        except Exception:
            pass
        self._adv = payload_anuncio(self.nombre)
        try:
            uuid_le = bytes(uuid_servicio)
            if len(uuid_le) != 16:
                uuid_le = UUID_SERVICIO_LE
        except Exception:
            uuid_le = UUID_SERVICIO_LE
        self._resp = payload_respuesta(uuid_le)
        self.activo = True
        self._anunciar()

    def _anunciar(self):
        try:
            self._ble.gap_advertise(
                INTERVALO_ANUNCIO_US,
                adv_data=self._adv,
                resp_data=self._resp,
            )
        except TypeError:
            try:
                self._ble.gap_advertise(INTERVALO_ANUNCIO_US, adv_data=self._adv)
            except Exception:
                pass
        except Exception:
            pass

    def _parar_anuncio(self):
        try:
            self._ble.gap_advertise(None)
        except Exception:
            pass

    def callar(self):
        """Deja de anunciar. El anuncio ocupa memoria que hace falta para bajar."""
        self._callado = True
        self._parar_anuncio()

    def hablar(self):
        if not self.activo or not getattr(self, "_callado", False):
            return
        self._callado = False
        self._anunciar()

    def apagar(self):
        """Corta el Bluetooth para dejar memoria al TLS. Avisa si hay un móvil."""
        self.en_pausa = True
        if self._conn is not None:
            self.enviar(b"AVISO bluetooth\n")
            try:
                self._ble.gap_disconnect(self._conn)
            except Exception:
                pass
            self._conn = None
        self._parar_anuncio()
        try:
            self._ble.active(False)
        except Exception:
            pass
        self.activo = False

    def encender(self):
        self.en_pausa = False
        try:
            self._ble.active(True)
        except Exception:
            return
        self.activo = True
        if self.nombre:
            self._adv = payload_anuncio(self.nombre)
        self._anunciar()

    def _irq(self, evento, datos):
        try:
            if evento == _IRQ_CENTRAL_CONNECT:
                conexion = datos[0]
                if self._conn is not None and self._conn != conexion:
                    try:
                        self._ble.gap_disconnect(conexion)
                    except Exception:
                        pass
                    return
                self._conn = conexion
                self._mtu = MTU_DEFECTO
                self._parar_anuncio()
            elif evento == _IRQ_CENTRAL_DISCONNECT:
                conexion = datos[0]
                if self._conn == conexion or self._conn is None:
                    self._conn = None
                    self._mtu = MTU_DEFECTO
                    self._buffer = b""
                self._anunciar()
            elif evento == _IRQ_GATTS_WRITE:
                conexion, mango = datos[0], datos[1]
                if self._conn != conexion or mango != self._rx:
                    return
                try:
                    recorte = bytes(self._ble.gatts_read(self._rx))
                except Exception:
                    return
                if recorte:
                    self._cola.append(recorte)
            elif evento == _IRQ_MTU_EXCHANGED:
                conexion, mtu = datos[0], datos[1]
                if self._conn == conexion:
                    try:
                        carga = int(mtu) - 3
                    except (TypeError, ValueError):
                        carga = MTU_DEFECTO
                    if carga < 1:
                        carga = MTU_DEFECTO
                    self._mtu = carga
        except Exception:
            return

    def enviar(self, datos):
        if self._conn is None or self._tx is None:
            return
        for trozo in trocear(datos, self._mtu):
            try:
                self._ble.gatts_notify(self._conn, self._tx, trozo)
            except Exception:
                return

    def atender(self, ctx):
        if not self._cola:
            return
        paquetes = self._cola
        self._cola = []
        origen = ("ble", self._conn if self._conn is not None else 0)
        for llegada in paquetes:
            self._buffer, ordenes = extraer_ordenes(self._buffer, llegada)
            for raw in ordenes:
                try:
                    respuesta = dt_ordenes.procesar_udp(ctx, raw, origen)
                except Exception:
                    continue
                if respuesta is not None:
                    self.enviar(respuesta)


def crear(nombre=None):
    """Arranca el anuncio NUS, o una radio inactiva si no se puede."""
    try:
        import bluetooth
    except ImportError:
        radio = RadioInactiva()
        if nombre:
            radio.nombre = nombre
        return radio
    try:
        ble = bluetooth.BLE()
        radio = RadioBle(ble)
        radio.arrancar(nombre)
        return radio
    except Exception as error:
        try:
            print("Bluetooth no disponible:", error)
        except Exception:
            pass
        radio = RadioInactiva()
        if nombre:
            radio.nombre = nombre
        return radio
