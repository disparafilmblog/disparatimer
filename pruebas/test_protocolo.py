# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE.

import unittest

import soporte

import dt_ordenes
import dt_protocolo


class Protocolo(unittest.TestCase):
    def test_version_y_estado_y_parar(self):
        self.assertEqual(dt_protocolo.analizar(b"VERSION")["tipo"], "version")
        self.assertEqual(dt_protocolo.analizar(b"version\r\n")["tipo"], "version")
        self.assertEqual(dt_protocolo.analizar(b"PARAR")["tipo"], "parar")
        self.assertEqual(dt_protocolo.analizar(b"ESTADO")["tipo"], "estado")
        self.assertEqual(dt_protocolo.analizar(b"FOCUS")["tipo"], "focus")

    def test_exponer_punto_y_coma(self):
        punto = dt_protocolo.analizar(b"EXPONER 12.5")
        coma = dt_protocolo.analizar(b"exponer 12,5")
        self.assertEqual(punto["segundos"], 12.5)
        self.assertEqual(coma["segundos"], 12.5)

    def test_tiempo_invalido_no_es_clasico(self):
        for paquete in (b"EXPONER", b"EXPONER -1", b"EXPONER 0", b"EXPONER 1000", b"EXPONER 12 5"):
            orden = dt_protocolo.analizar(paquete)
            self.assertEqual(orden["tipo"], "error", paquete)
            self.assertEqual(orden["motivo"], "tiempo")

    def test_verbo_con_basura(self):
        self.assertEqual(dt_protocolo.analizar(b"VERSION ahora")["tipo"], "error")
        self.assertEqual(dt_protocolo.analizar(b"PARAR ya")["tipo"], "error")

    def test_clasico(self):
        for paquete in (b"", b" ", b"\x00\x01", b"FO", b"START", b"1", "hola".encode()):
            self.assertEqual(dt_protocolo.analizar(paquete)["tipo"], "clasico", paquete)

    def test_respuestas(self):
        self.assertEqual(
            dt_protocolo.texto_version("1.0.0", 1, "rp2040"),
            "OK VERSION 1.0.0 1 rp2040",
        )
        self.assertEqual(dt_protocolo.texto_exponer(12.5, 12550), "OK EXPONER 12.500 12550")
        self.assertEqual(dt_protocolo.texto_fin("12.500"), "FIN 12.500")
        self.assertEqual(dt_protocolo.texto_error("ocupado"), "ERROR ocupado")


class Ordenes(unittest.TestCase):
    def setUp(self):
        self.ctx = soporte.Contexto()

    def test_version_no_toca_reles(self):
        antes = (self.ctx.reles.ampliadora, self.ctx.reles.seguridad)
        respuesta = dt_ordenes.procesar_udp(self.ctx, b"VERSION", ("1.2.3.4", 9))
        self.assertEqual(respuesta, b"OK VERSION 1.0.0 1 rp2040")
        self.assertEqual((self.ctx.reles.ampliadora, self.ctx.reles.seguridad), antes)

    def test_clasico_intercambia_y_no_responde(self):
        respuesta = dt_ordenes.procesar_udp(self.ctx, b"FO", ("1.2.3.4", 9))
        self.assertIsNone(respuesta)
        self.assertEqual(self.ctx.reles.ampliadora, 1)
        self.assertEqual(self.ctx.reles.seguridad, 0)
        dt_ordenes.procesar_udp(self.ctx, b"\x00", ("1.2.3.4", 9))
        self.assertEqual(self.ctx.reles.ampliadora, 0)
        self.assertEqual(self.ctx.reles.seguridad, 1)

    def test_exponer_y_fin(self):
        respuesta = dt_ordenes.procesar_udp(self.ctx, b"EXPONER 12.5", ("10.0.0.2", 4000))
        self.assertEqual(respuesta, b"OK EXPONER 12.500 12500")
        self.assertEqual(self.ctx.reles.ampliadora, 1)
        self.ctx.reloj.avanzar(12499)
        self.assertIsNone(dt_ordenes.mensaje_fin(self.ctx))
        self.assertEqual(self.ctx.reles.ampliadora, 1)
        self.ctx.reloj.avanzar(1)
        aviso = dt_ordenes.mensaje_fin(self.ctx)
        self.assertEqual(aviso[0], ("10.0.0.2", 4000))
        self.assertEqual(aviso[1], b"FIN 12.500")
        self.assertEqual(self.ctx.reles.ampliadora, 0)
        self.assertEqual(self.ctx.reles.seguridad, 1)

    def test_parar_apaga(self):
        dt_ordenes.procesar_udp(self.ctx, b"EXPONER 10", ("10.0.0.2", 1))
        self.ctx.reloj.avanzar(1000, disparar=False)
        respuesta = dt_ordenes.procesar_udp(self.ctx, b"PARAR", ("10.0.0.2", 1))
        self.assertEqual(respuesta, b"OK PARAR")
        self.assertEqual(self.ctx.reles.ampliadora, 0)
        self.ctx.reloj.avanzar(20000)
        self.assertIsNone(dt_ordenes.mensaje_fin(self.ctx))

    def test_clasico_durante_exposicion_no_vuelve_a_cortar(self):
        dt_ordenes.procesar_udp(self.ctx, b"EXPONER 5", ("10.0.0.2", 1))
        self.assertIsNone(dt_ordenes.procesar_udp(self.ctx, b"x", ("10.0.0.2", 1)))
        self.assertEqual(self.ctx.reles.ampliadora, 0)
        self.ctx.reloj.avanzar(10000)
        self.assertIsNone(dt_ordenes.mensaje_fin(self.ctx))
        self.assertEqual(self.ctx.reles.ampliadora, 0)

    def test_ocupado_no_toca_la_luz(self):
        dt_ordenes.procesar_udp(self.ctx, b"EXPONER 5", ("10.0.0.2", 1))
        respuesta = dt_ordenes.procesar_udp(self.ctx, b"EXPONER 2", ("10.0.0.2", 1))
        self.assertEqual(respuesta, b"ERROR ocupado")
        self.assertEqual(self.ctx.reles.ampliadora, 1)

    def test_estado(self):
        texto = dt_ordenes.procesar_udp(self.ctx, b"ESTADO", ("1.1.1.1", 1))
        self.assertEqual(texto, b"OK ESTADO reposo")
        dt_ordenes.procesar_udp(self.ctx, b"x", ("1.1.1.1", 1))
        texto = dt_ordenes.procesar_udp(self.ctx, b"ESTADO", ("1.1.1.1", 1))
        self.assertEqual(texto, b"OK ESTADO manual")

    def test_ajuste_alarga_la_luz(self):
        self.ctx.exposicion.fijar_ajuste(50)
        respuesta = dt_ordenes.procesar_udp(self.ctx, b"EXPONER 12.5", ("1.1.1.1", 1))
        self.assertEqual(respuesta, b"OK EXPONER 12.500 12550")
        self.ctx.reloj.avanzar(12549)
        self.assertEqual(self.ctx.reles.ampliadora, 1)
        self.ctx.reloj.avanzar(1)
        self.assertEqual(dt_ordenes.mensaje_fin(self.ctx)[1], b"FIN 12.500")

    def test_respaldo_si_la_alarma_no_salta(self):
        dt_ordenes.procesar_udp(self.ctx, b"EXPONER 1", ("1.1.1.1", 1))
        self.ctx.reloj.avanzar(1000, disparar=False)
        aviso = dt_ordenes.mensaje_fin(self.ctx)
        self.assertEqual(aviso[1], b"FIN 1.000")
        self.assertEqual(self.ctx.reles.ampliadora, 0)

    def test_fallo_al_encender_deja_la_ampliadora_apagada(self):
        self.ctx.reles.fallo_encender = True
        respuesta = dt_ordenes.procesar_udp(self.ctx, b"EXPONER 2", ("1.1.1.1", 1))
        self.assertEqual(respuesta, b"ERROR reles")
        self.assertEqual(self.ctx.reles.ampliadora, 0)
        self.assertEqual(self.ctx.reles.seguridad, 1)

    def test_clasico_solo_desde_la_red_propia(self):
        class Ap(object):
            def ifconfig(self):
                return ("192.168.4.1", "255.255.255.0", "192.168.4.1", "0.0.0.0")

        self.ctx.ap = Ap()
        self.assertEqual(self.ctx.reles.ampliadora, 0)
        self.assertIsNone(dt_ordenes.procesar_udp(self.ctx, b"START", ("192.168.1.10", 5005)))
        self.assertEqual(self.ctx.reles.ampliadora, 0)
        self.assertIsNone(dt_ordenes.procesar_udp(self.ctx, b"START", ("192.168.4.8", 5005)))
        self.assertEqual(self.ctx.reles.ampliadora, 1)
        respuesta = dt_ordenes.procesar_udp(self.ctx, b"PARAR", ("192.168.1.10", 9))
        self.assertEqual(respuesta, b"OK PARAR")
        self.assertEqual(self.ctx.reles.ampliadora, 0)


if __name__ == "__main__":
    unittest.main()
