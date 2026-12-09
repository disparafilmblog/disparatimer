# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE.

"""Lo que hace un móvil al abrir http://192.168.4.1."""

import gzip
import json
import unittest

import soporte

import dt_actualizacion
import dt_config
import dt_http
import dt_rutas


def peticion(linea):
    return (
        linea + " HTTP/1.1\r\n"
        "Host: 192.168.4.1\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).encode("ascii")


class Cliente(object):
    """Solo acepta `tope` bytes por send, como el Wi-Fi de la Pico."""

    def __init__(self, datos, tope=100):
        self.entrada = datos
        self.salida = b""
        self.tope = tope
        self.cerrado = False

    def recv(self, n):
        if not self.entrada:
            return b""
        trozo = self.entrada[:n]
        self.entrada = self.entrada[n:]
        return trozo

    def send(self, datos):
        if not isinstance(datos, (bytes, bytearray)):
            datos = bytes(datos)
        n = min(self.tope, len(datos))
        self.salida += datos[:n]
        return n

    def settimeout(self, _segundos):
        return None

    def close(self):
        self.cerrado = True


class Servidor(object):
    def __init__(self, clientes):
        self.clientes = list(clientes)

    def accept(self):
        if not self.clientes:
            raise OSError("vacio")
        return self.clientes.pop(0), ("192.168.4.2", 1234)


def partir_respuesta(datos):
    cabeza, cuerpo = datos.split(b"\r\n\r\n", 1)
    lineas = cabeza.decode("ascii").split("\r\n")
    codigo = int(lineas[0].split(" ")[1])
    cabeceras = {}
    for linea in lineas[1:]:
        clave, valor = linea.split(":", 1)
        cabeceras[clave.strip().lower()] = valor.strip()
    return codigo, cabeceras, cuerpo


class Navegador(unittest.TestCase):
    def setUp(self):
        self.ctx = soporte.Contexto()
        self.ctx.disco = soporte.Memoria()
        self.ctx.ajustes = dt_config.fabrica()
        self.ctx.ap = self
        self.ctx.sta = self

    def ifconfig(self):
        return ("192.168.4.1", "", "", "")

    def isconnected(self):
        return False

    def _despachar(self, metodo, ruta, cabeceras, cuerpo):
        return dt_rutas.atender(self.ctx, metodo, ruta, cabeceras, cuerpo)

    def _servir(self, lineas, tope=120):
        clientes = [Cliente(peticion(linea), tope) for linea in lineas]
        servidor = Servidor(clientes)
        reiniciar = dt_http.atender_pendientes(
            servidor, self._despachar, lambda: None, dt_actualizacion.MAX_BYTES
        )
        self.assertFalse(reiniciar)
        for cliente in clientes:
            self.assertTrue(cliente.cerrado)
            codigo, cabeceras, cuerpo = partir_respuesta(cliente.salida)
            self.assertEqual(int(cabeceras["content-length"]), len(cuerpo))
            self.assertEqual(cabeceras["connection"].lower(), "close")
        return [partir_respuesta(c.salida) for c in clientes]

    def test_envio_corto_entrega_la_pagina_entera(self):
        codigo, cab, crudo = self._servir(["GET /"], tope=80)[0]
        self.assertEqual(codigo, 200)
        self.assertEqual(cab.get("content-encoding"), "gzip")
        self.assertEqual(int(cab["content-length"]), len(crudo))
        cuerpo = gzip.decompress(crudo)
        self.assertIn(b"Ajustes de DisparaTimer", cuerpo)
        self.assertGreater(len(cuerpo), 4000)
        self.assertLess(len(crudo), len(cuerpo))

    def test_secuencia_real_del_movil(self):
        respuestas = self._servir(
            [
                "GET /",
                "GET /favicon.ico",
                "GET /generate_204",
                "GET /hotspot-detect.html",
                "GET /api/estado",
            ]
        )
        self.assertEqual(respuestas[0][0], 200)
        self.assertEqual(respuestas[0][1].get("cache-control"), "no-cache")
        self.assertIn(b"Ajustes de DisparaTimer", gzip.decompress(respuestas[0][2]))
        self.assertEqual(respuestas[1][0], 404)
        self.assertEqual(respuestas[1][2], b"")
        self.assertEqual(respuestas[2][0], 404)
        self.assertNotIn("location", respuestas[2][1])
        self.assertEqual(respuestas[3][0], 404)
        self.assertNotIn("location", respuestas[3][1])
        estado = json.loads(respuestas[4][2].decode("utf-8"))
        self.assertEqual(estado["nombre_red"], "DT-DISPARATIMER")
        self.assertEqual(estado["clave_red"], "DISPARAFILM")
        self.assertEqual(estado["wifi_casa_clave"], "")

    def test_una_peticion_rota_no_tumba_las_demas(self):
        def despachar(metodo, ruta, cabeceras, cuerpo):
            if ruta == "/romper":
                raise RuntimeError("falla")
            return dt_rutas.atender(self.ctx, metodo, ruta, cabeceras, cuerpo)

        clientes = [
            Cliente(peticion("GET /"), 90),
            Cliente(peticion("GET /romper"), 90),
            Cliente(b"esto no es http", 90),
            Cliente(peticion("GET /api/estado"), 90),
        ]
        dt_http.atender_pendientes(
            Servidor(clientes), despachar, lambda: None, dt_actualizacion.MAX_BYTES
        )
        pagina = partir_respuesta(clientes[0].salida)
        rota = partir_respuesta(clientes[1].salida)
        basura = partir_respuesta(clientes[2].salida)
        estado = partir_respuesta(clientes[3].salida)
        self.assertEqual(pagina[0], 200)
        self.assertEqual(int(pagina[1]["content-length"]), len(pagina[2]))
        self.assertEqual(rota[0], 500)
        self.assertEqual(basura[0], 400)
        self.assertEqual(estado[0], 200)
        self.assertIn(b"DT-DISPARATIMER", estado[2])


class MemoriaJusta(unittest.TestCase):
    """La página entera tiene que salir aunque no quepa una copia más en memoria."""

    def test_cabecera_sola_es_igual_que_la_de_siempre(self):
        cuerpo = dt_pagina_bytes()
        for codigo in (200, 302, 404, 500):
            self.assertEqual(
                dt_http.cabecera_respuesta(codigo, "text/html; charset=utf-8", len(cuerpo)) + cuerpo,
                dt_http.formatear_respuesta(codigo, "text/html; charset=utf-8", cuerpo),
            )

    def test_no_se_junta_la_cabecera_con_la_pagina(self):
        cuerpo = dt_pagina_bytes()
        juntados = []
        original = dt_http.formatear_respuesta

        def espia(codigo, tipo, datos):
            juntados.append(len(datos))
            return original(codigo, tipo, datos)

        dt_http.formatear_respuesta = espia
        try:
            cliente = Cliente(peticion("GET /"), 512)
            dt_http.atender_pendientes(
                Servidor([cliente]),
                lambda m, r, c, b: (200, "text/html; charset=utf-8", cuerpo, False),
                lambda: None,
                dt_actualizacion.MAX_BYTES,
            )
        finally:
            dt_http.formatear_respuesta = original
        self.assertEqual(juntados, [])
        codigo, cabeceras, recibido = partir_respuesta(cliente.salida)
        self.assertEqual(codigo, 200)
        self.assertEqual(recibido, cuerpo)
        self.assertEqual(int(cabeceras["content-length"]), len(cuerpo))


def dt_pagina_bytes():
    import dt_pagina

    return dt_pagina.html_pagina()


if __name__ == "__main__":
    unittest.main()
