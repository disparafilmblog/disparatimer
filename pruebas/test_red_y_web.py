# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE.

import json
import os
import unittest

import soporte

import dt_config
import dt_http
import dt_pagina
import dt_red
import dt_rutas


class RelojPaso(object):
    def __init__(self):
        self.ms = 0

    def ahora(self):
        return self.ms

    def transcurrido(self, inicio):
        return self.ms - inicio


class Red(unittest.TestCase):
    def _fabrica(self, casa_ok):
        class Wlan(object):
            def __init__(self, modo):
                self.modo = modo
                self.activo = False
                self.conectado = False
                self.kwargs = None

            def active(self, valor=None):
                if valor is None:
                    return self.activo
                self.activo = bool(valor)

            def connect(self, *_args):
                self.conectado = casa_ok

            def isconnected(self):
                return self.activo and self.conectado

            def config(self, *args, **kwargs):
                if args and args[0] == "channel":
                    return 6
                self.kwargs = kwargs

        class Fabrica(object):
            AP_IF = 1
            STA_IF = 0

            def __init__(self):
                self.creados = []

            def __call__(self, modo):
                wlan = Wlan(modo)
                self.creados.append(wlan)
                return wlan

        return Fabrica()

    def _arrancar(self, casa_ok, activo):
        reloj = RelojPaso()
        ajustes = dt_config.fabrica()
        ajustes["wifi_casa_activo"] = activo
        ajustes["wifi_casa_nombre"] = "CASA"
        ajustes["wifi_casa_clave"] = "clave-casa"
        alimentados = []

        def dormir(ms):
            reloj.ms += ms

        fabrica = self._fabrica(casa_ok)
        resultado = dt_red.arrancar(
            ajustes, reloj, dormir, lambda: alimentados.append(1), fabrica
        )
        return resultado, fabrica, alimentados

    def test_si_la_casa_falla_sigue_la_red_propia(self):
        resultado, fabrica, alimentados = self._arrancar(False, True)
        self.assertFalse(resultado["casa"])
        self.assertIn("Wi-Fi de casa", resultado["aviso"])
        ap = fabrica.creados[-1]
        self.assertTrue(ap.activo)
        self.assertEqual(ap.kwargs["pm"], dt_red.PM_ORIGINAL)
        self.assertTrue(alimentados)

    def test_casa_ok_comparte_canal(self):
        resultado, fabrica, _alimentados = self._arrancar(True, True)
        self.assertTrue(resultado["casa"])
        self.assertEqual(resultado["aviso"], "")
        ap = fabrica.creados[-1]
        self.assertEqual(ap.kwargs["channel"], 6)
        self.assertEqual(ap.kwargs["essid"], "DISPARATIMER")

    def test_espera(self):
        reloj = RelojPaso()
        llamadas = {"n": 0}

        def listo():
            llamadas["n"] += 1
            return llamadas["n"] >= 3

        def dormir(ms):
            reloj.ms += ms

        self.assertTrue(
            dt_red.esperar_conexion(listo, reloj, dormir, lambda: None, 1000, 100)
        )
        self.assertFalse(
            dt_red.esperar_conexion(lambda: False, reloj, dormir, lambda: None, 500, 100)
        )


class Web(unittest.TestCase):
    def setUp(self):
        self.ctx = soporte.Contexto()
        self.ctx.disco = soporte.Memoria()
        self.ctx.ajustes = dt_config.fabrica()
        self.ctx.ap = self
        self.ctx.sta = self
        self._conectado = False

    def ifconfig(self):
        return ("192.168.4.1", "", "", "")

    def isconnected(self):
        return self._conectado

    def test_estado_sin_claves(self):
        codigo, _tipo, cuerpo, reiniciar = dt_rutas.atender(
            self.ctx, "GET", "/api/estado", {}, b""
        )
        self.assertEqual(codigo, 200)
        self.assertFalse(reiniciar)
        datos = json.loads(cuerpo.decode())
        self.assertEqual(datos["nombre_red"], "DISPARATIMER")
        self.assertNotIn("clave_red", datos)
        self.assertNotIn("wifi_casa_clave", datos)
        self.assertEqual(datos["ip_propia"], "192.168.4.1")

    def test_guardar_ajuste_no_reinicia_y_la_red_si(self):
        codigo, _tipo, cuerpo, reiniciar = dt_rutas.atender(
            self.ctx,
            "POST",
            "/api/ajustes",
            {},
            json.dumps({"ajuste_ms": 25, "nombre_red": "DISPARATIMER"}).encode(),
        )
        self.assertEqual(codigo, 200)
        self.assertFalse(reiniciar)
        self.assertEqual(self.ctx.exposicion.ajuste_ms, 25)
        codigo, _tipo, cuerpo, reiniciar = dt_rutas.atender(
            self.ctx,
            "POST",
            "/api/ajustes",
            {},
            json.dumps({"nombre_red": "CUARTO-B", "ajuste_ms": 25}).encode(),
        )
        self.assertTrue(reiniciar)
        self.assertEqual(self.ctx.ajustes["nombre_red"], "CUARTO-B")

    def test_reles_y_prueba(self):
        codigo, _tipo, cuerpo, _r = dt_rutas.atender(
            self.ctx, "POST", "/api/reles", {}, json.dumps({"accion": "intercambiar"}).encode()
        )
        self.assertEqual(json.loads(cuerpo.decode())["estado"], "manual")
        codigo, _tipo, cuerpo, _r = dt_rutas.atender(
            self.ctx, "POST", "/api/exponer", {}, json.dumps({"segundos": 5}).encode()
        )
        self.assertTrue(json.loads(cuerpo.decode())["ok"])
        self.assertEqual(self.ctx.reles.ampliadora, 1)
        codigo, _tipo, cuerpo, _r = dt_rutas.atender(
            self.ctx, "POST", "/api/parar", {}, b"{}"
        )
        self.assertEqual(self.ctx.reles.ampliadora, 0)

    def test_subida_y_pagina(self):
        cuerpo = b"print('hola')\n"
        codigo, _tipo, respuesta, _r = dt_rutas.atender(
            self.ctx,
            "POST",
            "/api/firmware",
            {"x-archivo": "main.py", "x-tamano": str(len(cuerpo))},
            cuerpo,
        )
        datos = json.loads(respuesta.decode())
        self.assertTrue(datos["ok"], datos)
        codigo, _tipo, respuesta, reiniciar = dt_rutas.atender(
            self.ctx,
            "POST",
            "/api/firmware/aplicar",
            {},
            json.dumps({"archivos": ["main.py"], "hashes": {"main.py": datos["sha256"]}}).encode(),
        )
        self.assertTrue(reiniciar)
        self.assertEqual(self.ctx.disco.leer("main.py"), cuerpo)
        self.assertEqual(self.ctx.reles.ampliadora, 0)
        codigo, tipo, pagina, _r = dt_rutas.atender(self.ctx, "GET", "/", {}, b"")
        self.assertEqual(codigo, 200)
        self.assertIn(b"GP22", pagina)
        self.assertIn(b"DISPARATIMER", pagina)
        self.assertEqual(pagina, dt_pagina.html_pagina())

    def test_no_sube_durante_una_exposicion(self):
        self.ctx.exposicion.iniciar(3)
        codigo, _tipo, respuesta, _r = dt_rutas.atender(
            self.ctx, "POST", "/api/firmware", {"x-archivo": "main.py"}, b"print(1)\n"
        )
        self.assertEqual(codigo, 409)

    def test_parser_http(self):
        crudo = (
            b"POST /api/parar HTTP/1.1\r\n"
            b"Content-Length: 2\r\n"
            b"X-Archivo: main.py\r\n"
            b"\r\n"
            b"{}"
        )
        metodo, ruta, cab, cuerpo = dt_http.partir_cabecera(crudo)
        self.assertEqual(metodo, "POST")
        self.assertEqual(ruta, "/api/parar")
        self.assertEqual(cab["x-archivo"], "main.py")
        self.assertEqual(cuerpo, b"{}")
        respuesta = dt_http.formatear_respuesta(200, "text/plain", "ok")
        self.assertTrue(respuesta.startswith(b"HTTP/1.0 200 OK\r\n"))
        self.assertIn(b"\r\n\r\nok", respuesta)


class Manifiesto(unittest.TestCase):
    def test_todos_los_py_estan_en_la_lista(self):
        ruta = os.path.join(soporte.FIRMWARE, "MANIFEST.txt")
        lista = []
        for linea in open(ruta, encoding="utf-8"):
            linea = linea.split("#", 1)[0].strip()
            if linea:
                lista.append(linea)
        presentes = [
            nombre
            for nombre in os.listdir(soporte.FIRMWARE)
            if nombre.endswith(".py")
        ]
        self.assertEqual(sorted(lista), sorted(presentes))
        for nombre in lista:
            self.assertTrue(os.path.isfile(os.path.join(soporte.FIRMWARE, nombre)))


class Aviso(unittest.TestCase):
    def test_cabeceras_citan_al_autor_original(self):
        for nombre in ("main.py", "boot.py", "dt_protocolo.py"):
            texto = open(os.path.join(soporte.FIRMWARE, nombre), encoding="utf-8").read()
            self.assertIn("Jesús Rodríguez de Medina (Disparafilm)", texto, nombre)
            self.assertIn("Basado en el trabajo original de Juan Carlos Viso (visogonzalez)", texto, nombre)
            self.assertIn("GPL", texto, nombre)
            self.assertIn("com.ebookfrenzy.disparafilmtimer", texto, nombre)


if __name__ == "__main__":
    unittest.main()
