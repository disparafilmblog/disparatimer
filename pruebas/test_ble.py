# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE.

import unittest

import soporte

import dt_ble
import dt_ordenes
import dt_protocolo


class NombreYAnuncio(unittest.TestCase):
    def test_nombre_usa_los_cuatro_ultimos_hex(self):
        self.assertEqual(
            dt_ble.nombre_anuncio(bytes([0x00, 0x11, 0x22, 0x33, 0x1A, 0x2B])),
            "DisparaTimer-1A2B",
        )
        self.assertEqual(dt_ble.nombre_anuncio(b""), "DisparaTimer-0000")
        self.assertEqual(dt_ble.nombre_anuncio(None), "DisparaTimer-0000")

    def test_anuncio_y_respuesta_caben_en_31_bytes(self):
        nombre = "DisparaTimer-1A2B"
        anuncio = dt_ble.payload_anuncio(nombre)
        respuesta = dt_ble.payload_respuesta()
        self.assertLessEqual(len(anuncio), 31)
        self.assertLessEqual(len(respuesta), 31)
        self.assertIn(nombre.encode("ascii"), anuncio)
        self.assertEqual(respuesta[2:], dt_ble.UUID_SERVICIO_LE)
        self.assertEqual(anuncio[0], len(anuncio[2:2 + anuncio[0] - 1]) + 1)


class TroceadoYLineas(unittest.TestCase):
    def test_trocear_al_mtu_por_defecto(self):
        texto = b"OK VERSION 1.0.0 1 rp2040"
        self.assertEqual(len(texto), 25)
        trozos = dt_ble.trocear(texto)
        self.assertEqual(trozos, [texto[:20], texto[20:]])
        self.assertEqual(b"".join(trozos), texto)
        self.assertEqual(dt_ble.trocear(texto, 20), trozos)
        self.assertEqual(dt_ble.trocear(b"OK"), [b"OK"])
        self.assertEqual(dt_ble.trocear(b""), [])
        self.assertEqual(dt_ble.trocear(texto, 0), trozos)
        self.assertEqual(
            dt_ble.trocear(texto, 50),
            [texto],
        )

    def test_linea_con_salto_y_paquete_sin_salto(self):
        buf, ordenes = dt_ble.extraer_ordenes(b"", b"VERSION\n")
        self.assertEqual(ordenes, [b"VERSION"])
        self.assertEqual(buf, b"")
        buf, ordenes = dt_ble.extraer_ordenes(b"", b"VERSION")
        self.assertEqual(ordenes, [b"VERSION"])
        self.assertEqual(buf, b"")
        buf, ordenes = dt_ble.extraer_ordenes(b"", b"VERSION\r\nEXPONER 5\n")
        self.assertEqual(ordenes, [b"VERSION", b"EXPONER 5"])
        self.assertEqual(buf, b"")
        buf, ordenes = dt_ble.extraer_ordenes(b"", b"EXPONER 5\r")
        self.assertEqual(ordenes, [b"EXPONER 5"])


class FalsoBle(object):
    def __init__(self, mac=b"\x00\x11\x22\x33\x1a\x2b"):
        self._activo = False
        self._irq = None
        self.mac = mac
        self.mtu = 23
        self.anuncios = []
        self.notificaciones = []
        self.desconectados = []
        self._rx = b""
        self.tx_handle = 11
        self.rx_handle = 12

    def active(self, valor=None):
        if valor is None:
            return self._activo
        self._activo = bool(valor)
        return self._activo

    def irq(self, manejador):
        self._irq = manejador

    def config(self, *args, **kwargs):
        if args and args[0] == "mac":
            return (0, self.mac)
        return None

    def gatts_register_services(self, servicios):
        return ((self.tx_handle, self.rx_handle),)

    def gatts_set_buffer(self, handle, tamano, append=False):
        return None

    def gap_advertise(self, intervalo, adv_data=None, resp_data=None):
        self.anuncios.append((intervalo, adv_data, resp_data))

    def gap_disconnect(self, conexion):
        self.desconectados.append(conexion)

    def gatts_read(self, handle):
        return self._rx

    def gatts_notify(self, conexion, handle, datos):
        self.notificaciones.append((conexion, handle, bytes(datos)))

    def simular(self, evento, datos):
        self._irq(evento, datos)

    def escribir_rx(self, conexion, datos):
        self._rx = datos
        self.simular(dt_ble._IRQ_GATTS_WRITE, (conexion, self.rx_handle))


class RadioConFalso(unittest.TestCase):
    def setUp(self):
        self.ble = FalsoBle()
        self.radio = dt_ble.RadioBle(self.ble)
        # arrancar() importa bluetooth para los UUID; aquí registramos a mano.
        self.radio.nombre = dt_ble.nombre_anuncio(self.ble.mac)
        self.radio._tx = self.ble.tx_handle
        self.radio._rx = self.ble.rx_handle
        self.radio._adv = dt_ble.payload_anuncio(self.radio.nombre)
        self.radio._resp = dt_ble.payload_respuesta()
        self.radio.activo = True
        self.ble.irq(self.radio._irq)
        self.radio._anunciar()
        self.ctx = soporte.Contexto()

    def test_un_central_y_reanuncio_al_salir(self):
        self.assertEqual(self.radio.nombre, "DisparaTimer-1A2B")
        self.assertIsNotNone(self.ble.anuncios[-1][0])
        self.ble.simular(dt_ble._IRQ_CENTRAL_CONNECT, (7, 0, b"\x00"))
        self.assertTrue(self.radio.conectado())
        self.assertIsNone(self.ble.anuncios[-1][0])
        estado = self.radio.estado()
        self.assertTrue(estado["bluetooth"])
        self.assertEqual(estado["bluetooth_nombre"], "DisparaTimer-1A2B")
        self.assertTrue(estado["bluetooth_conectado"])
        # Un segundo central se rechaza.
        self.ble.simular(dt_ble._IRQ_CENTRAL_CONNECT, (8, 0, b"\x01"))
        self.assertEqual(self.ble.desconectados, [8])
        self.assertTrue(self.radio.conectado())
        self.ble.simular(dt_ble._IRQ_CENTRAL_DISCONNECT, (7, 0, b"\x00"))
        self.assertFalse(self.radio.conectado())
        self.assertEqual(self.ble.anuncios[-1][0], dt_ble.INTERVALO_ANUNCIO_US)

    def test_version_y_exponer_por_el_mismo_analizador(self):
        self.ble.simular(dt_ble._IRQ_CENTRAL_CONNECT, (7, 0, b"\x00"))
        self.ble.escribir_rx(7, b"VERSION")
        self.radio.atender(self.ctx)
        juntos = b"".join(t[2] for t in self.ble.notificaciones)
        self.assertEqual(juntos, b"OK VERSION 1.0.0 1 rp2040")
        self.assertEqual(self.ctx.reles.ampliadora, 0)
        for trozo in [t[2] for t in self.ble.notificaciones]:
            self.assertLessEqual(len(trozo), 20)
        self.ble.notificaciones = []
        self.ble.escribir_rx(7, b"EXPONER 5\n")
        self.radio.atender(self.ctx)
        self.assertTrue(self.ctx.exposicion.activa)
        self.assertEqual(self.ctx.reles.ampliadora, 1)
        self.assertTrue(dt_ordenes.es_origen_ble(self.ctx.destino_fin))
        inicio = b"".join(t[2] for t in self.ble.notificaciones)
        self.assertTrue(inicio.startswith(b"OK EXPONER 5.000 "))
        self.ble.notificaciones = []
        self.ctx.reloj.avanzar(5000)
        aviso = dt_ordenes.mensaje_fin(self.ctx)
        self.assertEqual(aviso[1], b"FIN 5.000")
        self.radio.enviar(aviso[1])
        self.assertEqual(self.ble.notificaciones[-1][2], b"FIN 5.000")
        self.assertEqual(self.ctx.reles.ampliadora, 0)

    def test_mtu_negociado_cambia_el_trozo(self):
        self.ble.simular(dt_ble._IRQ_CENTRAL_CONNECT, (7, 0, b"\x00"))
        self.ble.simular(dt_ble._IRQ_MTU_EXCHANGED, (7, 53))
        self.assertEqual(self.radio._mtu, 50)
        self.radio.enviar(b"ABCDEFGHIJ" * 6)
        self.assertEqual(len(self.ble.notificaciones[0][2]), 50)
        self.assertEqual(len(self.ble.notificaciones[1][2]), 10)

    def test_apagar_avisa_y_al_fallar_se_enciende(self):
        self.ble.simular(dt_ble._IRQ_CENTRAL_CONNECT, (7, 0, b"\x00"))
        self.radio.apagar()
        self.assertIn(b"AVISO bluetooth\n", [t[2] for t in self.ble.notificaciones])
        self.assertEqual(self.ble.desconectados, [7])
        self.assertFalse(self.ble.active())
        self.assertFalse(self.radio.activo)
        self.assertTrue(self.radio.estado()["bluetooth_pausa"])
        self.radio.encender()
        self.assertTrue(self.ble.active())
        self.assertTrue(self.radio.activo)
        self.assertFalse(self.radio.estado()["bluetooth_pausa"])
        self.assertIsNotNone(self.ble.anuncios[-1][0])

        radio = dt_ble.RadioInactiva()
        radio.apagar()
        self.assertTrue(radio.estado()["bluetooth_pausa"])
        radio.encender()
        self.assertFalse(radio.estado()["bluetooth_pausa"])


class MismoAnalizador(unittest.TestCase):
    def setUp(self):
        self.ctx = soporte.Contexto()

    def test_focus_enciende_y_apaga(self):
        self.assertEqual(dt_protocolo.analizar(b"FOCUS")["tipo"], "focus")
        self.assertTrue(dt_protocolo.analizar(b"FOCUS")["encender"])
        self.assertTrue(dt_protocolo.analizar(b"focus on")["encender"])
        self.assertFalse(dt_protocolo.analizar(b"FOCUS OFF")["encender"])
        self.assertEqual(dt_protocolo.analizar(b"FOCUS YA")["tipo"], "error")
        r = dt_ordenes.procesar_udp(self.ctx, b"FOCUS", ("ble", 1))
        self.assertEqual(r, b"OK FOCUS on")
        self.assertEqual(self.ctx.reles.ampliadora, 1)
        r = dt_ordenes.procesar_udp(self.ctx, b"FOCUS OFF", ("ble", 1))
        self.assertEqual(r, b"OK FOCUS off")
        self.assertEqual(self.ctx.reles.ampliadora, 0)

    def test_focus_cancela_una_exposicion(self):
        dt_ordenes.procesar_udp(self.ctx, b"EXPONER 8", ("ble", 1))
        self.assertTrue(self.ctx.exposicion.activa)
        r = dt_ordenes.procesar_udp(self.ctx, b"FOCUS", ("ble", 1))
        self.assertEqual(r, b"OK FOCUS on")
        self.assertFalse(self.ctx.exposicion.activa)
        self.assertIsNone(self.ctx.destino_fin)
        self.assertEqual(self.ctx.reles.ampliadora, 1)

    def test_clasico_por_ble_si_se_acepta(self):
        r = dt_ordenes.procesar_udp(self.ctx, b"FO", ("ble", 1))
        self.assertIsNone(r)
        self.assertEqual(self.ctx.reles.ampliadora, 1)

    def test_udp_version_sigue_igual(self):
        r = dt_ordenes.procesar_udp(self.ctx, b"VERSION", ("192.168.4.8", 9))
        self.assertEqual(r, b"OK VERSION 1.0.0 1 rp2040")


if __name__ == "__main__":
    unittest.main()
