# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE.

import json
import os
import unittest

import soporte

import dt_actualizacion
import dt_bajar
import dt_mdns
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
                if args and not kwargs:
                    if args[0] == "channel":
                        return 6
                    if args[0] == "mac":
                        return b"\x28\xcd\xc1\x00\x5a\x04"
                self.kwargs = dict(self.kwargs or {})
                self.kwargs.update(kwargs)
                self.configs = getattr(self, "configs", 0) + 1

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

    def _preparar(self, casa_ok, activo):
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
        return resultado, fabrica, alimentados, reloj, dormir

    def _arrancar(self, casa_ok, activo):
        resultado, fabrica, alimentados, reloj, dormir = self._preparar(casa_ok, activo)
        dt_red.completar(resultado, reloj, dormir, lambda: alimentados.append(1))
        return resultado, fabrica, alimentados

    def test_si_la_casa_falla_sigue_la_red_propia(self):
        resultado, fabrica, alimentados = self._arrancar(False, True)
        self.assertFalse(resultado["casa"])
        self.assertEqual(resultado["motivo"], "tiempo")
        self.assertIn("tiempo", resultado["aviso"])
        ap = [item for item in fabrica.creados if item.modo == 1][-1]
        self.assertTrue(ap.activo)
        self.assertEqual(ap.kwargs["pm"], dt_red.PM_RENDIMIENTO)
        self.assertTrue(alimentados)

    def test_la_red_propia_arranca_sin_esperar_a_casa(self):
        resultado, fabrica, _alimentados, reloj, dormir = self._preparar(False, True)
        ap = [item for item in fabrica.creados if item.modo == 1][-1]
        self.assertTrue(ap.activo)
        self.assertEqual(reloj.ms, 0)
        self.assertEqual(resultado["fase"], "casa")
        self.assertFalse(resultado["casa"])
        dt_red.completar(resultado, reloj, dormir, lambda: None)
        self.assertEqual(resultado["motivo"], "tiempo")
        self.assertGreaterEqual(reloj.ms, dt_red.ESPERA_CASA_MS)

    def test_casa_ok_comparte_canal(self):
        resultado, fabrica, _alimentados = self._arrancar(True, True)
        self.assertTrue(resultado["casa"])
        self.assertEqual(resultado["aviso"], "")
        ap = [item for item in fabrica.creados if item.modo == 1][-1]
        self.assertEqual(ap.kwargs["channel"], 6)
        self.assertEqual(ap.kwargs["essid"], "DT-DISPARATIMER")

    def test_tras_el_canal_la_salida_vuelve_a_casa(self):
        # El canal enciende el punto de acceso al final y se queda la ruta.
        # Hay que rearmar la STA y no dar la casa por buena hasta que vuelva.
        class Sta(object):
            def __init__(self):
                self.activo = True
                self.entradas = 0
                self.pasos = []
                self.cfg = ("192.168.1.40", "255.255.255.0", "192.168.1.1", "192.168.1.1")

            def active(self, valor=None):
                if valor is None:
                    return self.activo
                self.activo = bool(valor)
                self.pasos.append("sta-on" if self.activo else "sta-off")

            def config(self, *args, **kwargs):
                if args and args[0] == "channel" and not kwargs:
                    return 13
                self.pasos.append("sta-config")
                return None

            def disconnect(self):
                self.pasos.append("sta-disconnect")

            def connect(self, *_args):
                self.entradas += 1
                self.pasos.append("sta-connect")

            def isconnected(self):
                return self.activo and self.entradas >= 1 and self.pasos[-1] != "sta-off"

            def ifconfig(self, valor=None):
                if valor is None:
                    return self.cfg
                self.pasos.append("sta-ifconfig")
                self.cfg = valor

            def status(self):
                return 3 if self.isconnected() else 1

        class Ap(object):
            def __init__(self):
                self.pasos = []
                self.canal = None

            def active(self, valor=None):
                return True

            def config(self, *args, **kwargs):
                if kwargs.get("channel"):
                    self.canal = kwargs["channel"]
                    self.pasos.append("ap-canal")
                return None

        reloj = RelojPaso()
        sta = Sta()
        ap = Ap()
        estado = {
            "ap": ap,
            "sta": sta,
            "casa": False,
            "aviso": "",
            "motivo": "",
            "fase": "casa",
            "casa_nombre": "Lowi8ED0",
            "casa_clave": "secreta",
            "limite_ms": 30000,
            "intento": 1,
            "canal": None,
            "inicio": 0,
        }
        sta.connect("Lowi8ED0", "secreta")
        self.assertFalse(dt_red.avanzar(estado, reloj, lambda: None))
        self.assertFalse(estado["casa"])
        self.assertEqual(estado["fase"], "casa")
        self.assertEqual(ap.canal, 13)
        self.assertIn("sta-off", sta.pasos)
        self.assertIn("sta-ifconfig", sta.pasos)
        self.assertEqual(sta.pasos.index("sta-off") > ap.pasos.index("ap-canal"), True)
        self.assertTrue(dt_red.avanzar(estado, reloj, lambda: None))
        self.assertTrue(estado["casa"])
        self.assertEqual(estado["fase"], "lista")
        self.assertEqual(ap.pasos.count("ap-canal"), 1)
        self.assertGreaterEqual(sta.entradas, 2)

    def test_clave_mala_corta_enseguida(self):
        class Sta(object):
            def __init__(self):
                self.nombre = ""
                self.clave = ""

            def active(self, valor=None):
                return True

            def config(self, *args, **kwargs):
                return 11

            def disconnect(self):
                return None

            def connect(self, nombre, clave=""):
                self.nombre = nombre
                self.clave = clave

            def isconnected(self):
                return False

            def status(self):
                return -3

        reloj = RelojPaso()

        def dormir(ms):
            reloj.ms += ms

        sta = Sta()
        ok, _canal, motivo = dt_red.intentar_casa(
            sta, "  Mi Red  ", "p@ss w0rd!", reloj, dormir, lambda: None, 30000
        )
        self.assertFalse(ok)
        self.assertEqual(motivo, "clave")
        self.assertEqual(sta.nombre, "Mi Red")
        self.assertEqual(sta.clave, "p@ss w0rd!")
        self.assertLess(reloj.ms, 1000)
        self.assertIn("clave", dt_red.texto_aviso("clave"))
        self.assertIn("2,4", dt_red.texto_aviso("no_encontrada"))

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
        self.assertEqual(datos["nombre_red"], "DT-DISPARATIMER")
        self.assertEqual(datos["clave_red"], "DISPARAFILM")
        self.assertEqual(datos["wifi_casa_clave"], "")
        self.assertTrue(datos["clave_red_puesta"])
        self.assertFalse(datos["wifi_casa_clave_puesta"])
        self.assertEqual(datos["nombre"], "")
        self.assertEqual(datos["ip_propia"], "192.168.4.1")
        self.assertFalse(datos["bluetooth"])
        self.assertEqual(datos["bluetooth_nombre"], "")
        self.assertFalse(datos["bluetooth_conectado"])
        self.assertEqual(datos.get("motivo_red", ""), "")
        self.assertFalse(datos["versiones_prueba"])

    def test_estado_trae_motivo_y_versiones_de_prueba(self):
        self.ctx.motivo_red = "clave"
        self.ctx.ajustes["versiones_prueba"] = True
        _c, _t, cuerpo, _r = dt_rutas.atender(self.ctx, "GET", "/api/estado", {}, b"")
        datos = json.loads(cuerpo.decode())
        self.assertEqual(datos["motivo_red"], "clave")
        self.assertTrue(datos["versiones_prueba"])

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
        self.assertEqual(self.ctx.ajustes["nombre_red"], "DT-CUARTO-B")
        self.ctx.ajustes["ajuste_ms"] = 25
        self.ctx.exposicion.fijar_ajuste(25)
        codigo, _tipo, cuerpo, reiniciar = dt_rutas.atender(
            self.ctx,
            "POST",
            "/api/ajustes",
            {},
            json.dumps({"nombre_red": "CUARTO-B"}).encode(),
        )
        self.assertEqual(codigo, 200)
        self.assertFalse(reiniciar)
        self.assertEqual(self.ctx.ajustes["ajuste_ms"], 25)
        self.assertEqual(self.ctx.exposicion.ajuste_ms, 25)

    def test_guardar_nombre_no_reinicia(self):
        class Ble(object):
            def __init__(self):
                self.nombre = "DisparaTimer-0000"
            def fijar_nombre(self, nombre):
                self.nombre = nombre
            def estado(self):
                return {
                    "bluetooth": True,
                    "bluetooth_nombre": self.nombre,
                    "bluetooth_conectado": False,
                }
        self.ctx.ble = Ble()
        codigo, _tipo, cuerpo, reiniciar = dt_rutas.atender(
            self.ctx,
            "POST",
            "/api/ajustes",
            {},
            json.dumps({"nombre": "Cuarto 2"}).encode(),
        )
        self.assertEqual(codigo, 200)
        self.assertTrue(reiniciar)
        self.assertEqual(self.ctx.ajustes["nombre"], "Cuarto-2")
        self.assertEqual(self.ctx.ble.nombre, "DT-Cuarto-2")
        self.assertEqual(self.ctx.ajustes["nombre_red"], "DT-Cuarto-2")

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

    def test_pagina_sin_subida_manual(self):
        codigo, _tipo, respuesta, _r = dt_rutas.atender(
            self.ctx, "POST", "/api/firmware", {"x-archivo": "main.py"}, b"print(1)\n"
        )
        self.assertEqual(codigo, 404)
        codigo, tipo, pagina, _r = dt_rutas.atender(self.ctx, "GET", "/", {}, b"")
        self.assertEqual(codigo, 200)
        self.assertEqual(tipo, "text/html; charset=utf-8")
        import gzip
        html = gzip.open(pagina.ruta_archivo, "rb").read()
        pagina = html + dt_pagina.css_pagina() + dt_pagina.js_pagina()
        self.assertNotIn(b"GP22", pagina)
        self.assertNotIn(b"Avanzado", pagina)
        self.assertNotIn(b'id="ajuste"', pagina)
        self.assertIn(b"id6744536272", pagina)
        self.assertNotIn("Jesús".encode("utf-8"), pagina)
        self.assertIn(b"DISPARAFILM", pagina)
        self.assertIn(b'class="marca"', pagina)
        self.assertIn(b'class="pastilla"', pagina)
        self.assertIn(b"text-align: center", pagina)
        self.assertIn(b"M11.69 21.6H22.11V25.2", pagina)
        self.assertNotIn(b'stroke="#F4F4EF"', pagina)
        self.assertIn(b"#993333", pagina)
        self.assertIn(b"#0F0F0F", pagina)
        self.assertIn(b"#F4F4EF", pagina)
        self.assertIn(b"#FBE4E0", pagina)
        self.assertNotIn(b"Futura", pagina)
        self.assertIn("Nombre de tu DisparaTimer".encode("utf-8"), pagina)
        self.assertIn("El nombre que aparecerá cuando lo busques por Bluetooth o Wi-Fi.".encode("utf-8"), pagina)
        self.assertIn("The name that will appear when you look for it over Bluetooth or Wi-Fi.".encode("utf-8"), pagina)
        self.assertIn(b'id="prefijo_red"', pagina)
        self.assertIn(b'class="prefijo-red"', pagina)
        self.assertNotIn(b"conPrefijo", pagina)
        self.assertNotIn("Tiene que empezar por DT-".encode("utf-8"), pagina)
        self.assertIn("La red Wi-Fi pasará a llamarse DT-xxx.".encode("utf-8"), pagina)
        self.assertIn("¿Instalar la versión {v} ({kb} KB)?".encode("utf-8"), pagina)
        self.assertIn("No se pudo descargar la actualización.".encode("utf-8"), pagina)
        self.assertIn("Actualización completada".encode("utf-8"), pagina)
        self.assertIn("Descargando… {n} de {m} KB".encode("utf-8"), pagina)
        self.assertIn(b"/api/actualizacion/aceptar", pagina)
        self.assertIn(b"de_nuevo", pagina)
        self.assertIn(b"display: none !important", pagina)
        self.assertIn(b".cortina.oculto", pagina)
        self.assertIn(b'id="cortina"', pagina)
        self.assertNotIn("Déjala vacía para no cambiarla.".encode("utf-8"), pagina)
        self.assertNotIn(b'id="pista_clave"', pagina)
        self.assertIn("No hay actualizaciones disponibles. Tienes la versión {v}.".encode("utf-8"), pagina)
        self.assertIn("Revisa que tu DisparaTimer esté conectado a tu Wi-Fi.".encode("utf-8"), pagina)
        self.assertIn("Buscar de nuevo".encode("utf-8"), pagina)
        self.assertIn("Instalar actualización".encode("utf-8"), pagina)
        self.assertIn("Actualización no completada".encode("utf-8"), pagina)
        self.assertIn("No pudo encontrar el servidor.".encode("utf-8"), pagina)
        self.assertIn("Iba por {a}.".encode("utf-8"), pagina)
        self.assertNotIn(b"window.confirm", pagina)
        self.assertIn("The Wi-Fi network will be called DT-xxx.".encode("utf-8"), pagina)
        self.assertIn(b'href="https://github.com/visogonzalez/DisparaTimer" target="_blank" rel="noopener"', pagina)
        self.assertIn(b'id="enlace_ios" target="_blank" rel="noopener"', pagina)
        self.assertIn(b'id="enlace_android" target="_blank" rel="noopener"', pagina)
        self.assertIn("Puedes conectar tu dispositivo por Bluetooth para controlarlo.".encode("utf-8"), pagina)
        self.assertIn("Conecta DisparaTimer a tu red Wi-Fi".encode("utf-8"), pagina)
        self.assertIn("Opcional, pero necesario para actualizar tu DisparaTimer.".encode("utf-8"), pagina)
        self.assertIn("Cambia la contraseña para acceder al Wi-Fi generado por tu DisparaTimer.".encode("utf-8"), pagina)
        self.assertIn("Buscar actualizaciones".encode("utf-8"), pagina)
        self.assertIn("Prueba tu DisparaTimer desde aquí.".encode("utf-8"), pagina)
        self.assertIn(b'id="test_rele"', pagina)
        self.assertIn(b">5 segundos<", pagina)
        self.assertIn("App iOS".encode("utf-8"), pagina)
        self.assertIn("disparafilm.com".encode("utf-8"), pagina)
        self.assertIn(b"https://disparafilm.com", pagina)
        self.assertIn(b"https://instagram.disparafilm.com", pagina)
        self.assertIn(b">Instagram<", pagina)
        self.assertIn(b'target="_blank"', pagina)
        self.assertIn("App Android".encode("utf-8"), pagina)
        self.assertIn("elegir_red".encode("utf-8"), pagina)
        self.assertIn("Otra red".encode("utf-8"), pagina)
        self.assertNotIn("Usar también el Wi-Fi de casa".encode("utf-8"), pagina)
        self.assertNotIn("En blanco = no cambiar".encode("utf-8"), pagina)
        self.assertNotIn("Dirección en casa".encode("utf-8"), pagina)
        self.assertIn(b">Actualizar<", pagina)
        self.assertNotIn(b'id="casa_activa"', pagina)
        self.assertNotIn(b'id="buscar_redes"', pagina)
        self.assertNotIn(b'id="fabrica"', pagina)
        self.assertNotIn("Encender ampliadora".encode("utf-8"), pagina)
        self.assertIn("Tienes la última versión (".encode("utf-8"), pagina)
        self.assertIn("You have the latest version (".encode("utf-8"), pagina)
        self.assertIn("Hay una versión nueva: ".encode("utf-8"), pagina)
        self.assertIn("Conecta DisparaTimer a tu red Wi-Fi para buscar actualizaciones.".encode("utf-8"), pagina)
        self.assertIn("No he podido comprobar si hay actualizaciones.".encode("utf-8"), pagina)
        self.assertIn("I could not check for updates.".encode("utf-8"), pagina)
        self.assertIn("Recibir versiones de prueba".encode("utf-8"), pagina)
        self.assertIn("Receive test versions".encode("utf-8"), pagina)
        self.assertIn("página de soporte".encode("utf-8"), pagina)
        self.assertIn(b"https://soportetimer.disparafilm.com", pagina)
        self.assertIn(b"https://disparatimer.disparafilm.com", pagina)
        self.assertIn(">Soporte<".encode("utf-8"), pagina)
        self.assertIn(b"appearance: none", pagina)
        self.assertIn(b"-webkit-appearance: none", pagina)
        self.assertIn(b"background-position: right 0.8rem center", pagina)
        self.assertIn(b"padding-right: 2.4rem", pagina)
        self.assertIn(b'data-version="2.0.4-beta"', pagina)
        self.assertIn(b"dt_idioma", pagina)
        self.assertIn(b'id="idioma_es"', pagina)
        self.assertIn(b'id="idioma_en"', pagina)
        self.assertIn(b'id="versiones_prueba"', pagina)
        self.assertIn(b'id="reintentar"', pagina)
        self.assertIn(b"class=\"punto", pagina)
        self.assertIn(b"leerEstado(true)", pagina)
        self.assertIn(b'type="text"', pagina)
        self.assertNotIn(b'type="password"', pagina)
        self.assertNotIn(b'type="file"', pagina)
        self.assertNotIn("Subir archivos".encode("utf-8"), pagina)
        self.assertNotIn(b"Futura", pagina)
        self.assertEqual(html, dt_pagina.html_pagina())
        self.assertIn(b'href="/estilos.css"', html)
        self.assertIn(b'src="/app.js"', html)

    def test_no_instala_durante_una_exposicion(self):
        self.ctx.exposicion.iniciar(3)
        codigo, _tipo, respuesta, _r = dt_rutas.atender(
            self.ctx, "POST", "/api/actualizacion/instalar", {}, b"{}"
        )
        self.assertEqual(codigo, 409)

    def test_estado_muestra_la_ip_de_casa(self):
        class Sta(object):
            def isconnected(self):
                return True

            def ifconfig(self):
                return ("192.168.1.40", "", "", "")

        self.ctx.sta = Sta()
        _c, _t, cuerpo, _r = dt_rutas.atender(self.ctx, "GET", "/api/estado", {}, b"")
        datos = json.loads(cuerpo.decode())
        self.assertEqual(datos["ip_casa"], "192.168.1.40")
        self.assertTrue(datos["wifi_casa_conectada"])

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


    def test_actualizar_desde_1_0_0_trae_la_pagina_y_el_nombre(self):
        """Una placa con 1.0.0 instala la página nueva y el tratamiento del nombre."""
        import hashlib

        firmware = soporte.FIRMWARE
        antiguos = {
            "dt_pagina.py": "Ajustes antiguos sin disparafilm.com",
            "dt_config.py": "config antigua sin filtrar_nombre",
            "main.py": "main 1.0.0",
            "dt_version.py": 'VERSION = "1.0.0"\n',
        }
        for nombre, texto in antiguos.items():
            self.ctx.disco.escribir(nombre, texto.encode("utf-8"))
        # Un config.json de 1.0.0, sin el campo nombre.
        self.ctx.disco.escribir(
            "config.json",
            b'{"nombre_red":"DISPARATIMER","clave_red":"DISPARAFILM","wifi_casa_activo":false,"wifi_casa_nombre":"","wifi_casa_clave":"","ajuste_ms":0}',
        )

        manifiestos = []
        with open(os.path.join(firmware, "MANIFEST.txt"), encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.split("#", 1)[0].strip()
                if linea:
                    manifiestos.append(linea)
        self.assertIn("dt_pagina.mpy", manifiestos)
        self.assertIn("dt_config.mpy", manifiestos)
        self.assertIn("dt_ble.mpy", manifiestos)
        self.assertIn("dt_rutas.mpy", manifiestos)
        self.assertNotIn("dt_pagina.py", manifiestos)

        contenidos = {}
        sumas = []
        for nombre in manifiestos:
            datos = open(os.path.join(firmware, nombre), "rb").read()
            contenidos[nombre] = datos
            sumas.append(hashlib.sha256(datos).hexdigest() + "  " + nombre)
        contenidos["SHA256SUMS.txt"] = ("\n".join(sumas) + "\n").encode("utf-8")

        # Como lo haría una placa 1.0.0: todos los .py menos boot.py, y las sumas.
        cuerpo_github = json.dumps({
            "tag_name": "v1.0.3-beta",
            "assets": [
                {"name": n, "browser_download_url": "https://example/" + n}
                for n in list(manifiestos) + ["SHA256SUMS.txt"]
            ],
        })
        resumen = dt_actualizacion.resumir_publicacion("1.0.0", cuerpo_github)
        self.assertTrue(resumen["hay_nueva"])
        self.assertEqual(resumen["version_remota"], "1.0.3-beta")
        nombres_ota = [item["nombre"] for item in resumen["archivos"]]
        for clave in ("dt_pagina.mpy", "dt_config.mpy", "main.py", "dt_ble.mpy", "dt_rutas.mpy", "dt_version.mpy", "SHA256SUMS.txt"):
            self.assertIn(clave, nombres_ota)
        self.assertNotIn("boot.py", nombres_ota)
        for nombre in nombres_ota:
            if nombre.endswith(".py") or nombre.endswith(".mpy"):
                self.assertTrue(dt_actualizacion.nombre_permitido(nombre), nombre)

        def leer(url, _alimentar=None):
            return contenidos.get(url.rsplit("/", 1)[-1])

        self.ctx.leer_url = leer
        codigo, _tipo, cuerpo, reiniciar = dt_rutas.atender(
            self.ctx,
            "POST",
            "/api/actualizacion/instalar",
            {},
            json.dumps({"archivos": resumen["archivos"]}).encode(),
        )
        self.assertEqual(codigo, 200, cuerpo)
        self.assertTrue(reiniciar)
        self.assertTrue(json.loads(cuerpo.decode())["ok"])
        import gzip
        pagina = gzip.decompress(self.ctx.disco.leer("dt_index.html.gz"))
        self.assertIn(b"disparafilm.com", pagina)
        self.assertIn(b"https://instagram.disparafilm.com", pagina)
        self.assertIn(b"M11.69 21.6H22.11V25.2", pagina)
        self.assertTrue(dt_actualizacion.nombre_permitido("dt_index.html.gz"))
        self.assertTrue(dt_actualizacion.nombre_permitido("dt_config.mpy"))
        self.assertNotIn(b"Ajustes antiguos", pagina)
        self.assertFalse(self.ctx.disco.existe("dt_config.py"))
        self.assertEqual(self.ctx.disco.leer("dt_config.mpy")[:1], b"M")
        texto_config = open(os.path.join(firmware, "dt_config.py"), encoding="utf-8").read()
        self.assertIn("def filtrar_nombre", texto_config)
        texto_version = open(os.path.join(firmware, "dt_version.py"), encoding="utf-8").read()
        self.assertIn('VERSION = "2.0.4-beta"', texto_version)
        # boot.py no se toca; el config de la placa se conserva y 1.0.4 lo entiende.
        self.assertFalse(self.ctx.disco.existe("boot.py.copia") or self.ctx.disco.existe("boot.py"))
        crudo_config = self.ctx.disco.leer("config.json")
        self.assertEqual(
            crudo_config,
            b'{"nombre_red":"DISPARATIMER","clave_red":"DISPARAFILM","wifi_casa_activo":false,"wifi_casa_nombre":"","wifi_casa_clave":"","ajuste_ms":0}',
        )
        cargado = dt_config.cargar(self.ctx.disco)
        self.assertEqual(cargado["nombre_red"], "DISPARATIMER")
        self.assertEqual(cargado["nombre"], "")
        self.assertEqual(cargado["clave_red"], "DISPARAFILM")


class PaginaNueva(unittest.TestCase):
    def setUp(self):
        self.ctx = soporte.Contexto()
        self.ctx.disco = soporte.Memoria()
        self.ctx.ajustes = dt_config.fabrica()
        self.ctx.ap = self
        self.ctx.sta = self
        self.ctx.version = "1.0.0"
        self.ctx.tiene_internet = lambda: False

    def ifconfig(self):
        return ("192.168.4.1", "", "", "")

    def isconnected(self):
        return False

    def test_fabrica_deja_el_programa(self):
        self.ctx.disco.escribir(dt_config.ARCHIVO, b'{"nombre_red":"OTRA"}')
        codigo, _t, cuerpo, reiniciar = dt_rutas.atender(
            self.ctx, "POST", "/api/fabrica", {}, b"{}"
        )
        self.assertEqual(codigo, 200)
        self.assertTrue(reiniciar)
        self.assertFalse(self.ctx.disco.existe(dt_config.ARCHIVO))
        self.assertTrue(json.loads(cuerpo.decode())["ok"])

    def test_lista_de_redes(self):
        self.ctx.escanear = lambda: ["Casa", "Taller"]
        _c, _t, cuerpo, _r = dt_rutas.atender(self.ctx, "GET", "/api/redes", {}, b"")
        self.assertEqual(json.loads(cuerpo.decode())["redes"], ["Casa", "Taller"])
        self.assertEqual(
            dt_red.nombres_de_escaneo([(b"Casa\x00",), ("",), (b"Otra",), (b"Casa",)]),
            ["Casa", "Otra"],
        )

    def test_publicacion_mas_nueva(self):
        cuerpo = json.dumps({
            "tag_name": "v1.2.0",
            "assets": [
                {"name": "main.py", "browser_download_url": "https://example/main.py"},
                {"name": "boot.py", "browser_download_url": "https://example/boot.py"},
                {"name": "SHA256SUMS.txt", "browser_download_url": "https://example/sums"},
            ],
        })
        resumen = dt_actualizacion.resumir_publicacion("1.0.0", cuerpo)
        self.assertTrue(resumen["hay_nueva"])
        nombres = [item["nombre"] for item in resumen["archivos"]]
        self.assertIn("main.py", nombres)
        self.assertNotIn("boot.py", nombres)
        self.assertFalse(dt_actualizacion.resumir_publicacion("1.2.0", cuerpo)["hay_nueva"])
        _c, _t, datos, _r = dt_rutas.atender(self.ctx, "GET", "/api/actualizacion", {}, b"")
        self.assertFalse(json.loads(datos.decode())["internet"])


    def test_publicacion_404_no_dice_sin_internet(self):
        self.ctx.tiene_internet = lambda: True
        self.ctx.consultar_url = lambda _url: {
            "error": "http",
            "codigo": 404,
            "cuerpo": b'{"message":"Not Found"}',
        }
        _c, _t, datos, _r = dt_rutas.atender(self.ctx, "GET", "/api/actualizacion", {}, b"")
        cuerpo = json.loads(datos.decode())
        self.assertTrue(cuerpo["internet"])
        self.assertEqual(cuerpo["error"], "no_publicacion")
        self.assertFalse(cuerpo["hay_nueva"])

    def test_publicacion_con_red_caida(self):
        self.ctx.tiene_internet = lambda: True
        self.ctx.consultar_url = lambda _url: {
            "error": "dns",
            "codigo": 0,
            "cuerpo": b"",
        }
        _c, _t, datos, _r = dt_rutas.atender(self.ctx, "GET", "/api/actualizacion", {}, b"")
        cuerpo = json.loads(datos.decode())
        self.assertTrue(cuerpo["internet"])
        self.assertEqual(cuerpo["error"], "dns")
        _c, _t, diagnostico, _r = dt_rutas.atender(self.ctx, "GET", "/api/diagnostico", {}, b"")
        visto = json.loads(diagnostico.decode())
        self.assertEqual(visto["error"], "dns")
        self.assertTrue(visto["internet"])

    def test_versiones_de_prueba_piden_la_lista_y_no_reinician(self):
        vistas = []
        self.ctx.tiene_internet = lambda: True
        self.ctx.ajustes["versiones_prueba"] = True

        def consultar(url):
            vistas.append(url)
            return {
                "error": "",
                "codigo": 200,
                "cuerpo": json.dumps([
                    {
                        "tag_name": "v1.0.2",
                        "prerelease": False,
                        "draft": False,
                        "body": "",
                        "assets": [],
                    },
                    {
                        "tag_name": "v1.2.0",
                        "prerelease": True,
                        "draft": False,
                        "body": "## Español\n- Beta\n\n## English\n- Beta",
                        "assets": [{"name": "main.py", "browser_download_url": "https://x/main.py"}],
                    },
                ]).encode(),
            }

        self.ctx.consultar_url = consultar
        _c, _t, datos, _r = dt_rutas.atender(self.ctx, "GET", "/api/actualizacion", {}, b"")
        cuerpo = json.loads(datos.decode())
        self.assertEqual(
            vistas,
            [dt_actualizacion.URL_MANIFIESTO_PRUEBA, dt_actualizacion.URL_MANIFIESTO],
        )
        self.assertNotIn("api.github.com", dt_actualizacion.URL_MANIFIESTO)
        self.assertNotIn("api.github.com", dt_actualizacion.URL_MANIFIESTO_PRUEBA)
        self.assertIn("/prueba/", dt_actualizacion.URL_MANIFIESTO_PRUEBA)
        self.assertIn("per_page=1", dt_actualizacion.URL_LISTA)
        self.assertTrue(cuerpo["hay_nueva"])
        self.assertEqual(cuerpo["version_remota"], "1.2.0")
        self.assertTrue(cuerpo["prueba"])
        self.assertEqual(cuerpo["notas_es"], "- Beta")
        self.assertEqual(cuerpo["notas_en"], "- Beta")
        codigo, _tipo, respuesta, reiniciar = dt_rutas.atender(
            self.ctx,
            "POST",
            "/api/ajustes",
            {},
            json.dumps({"versiones_prueba": True}).encode(),
        )
        self.assertEqual(codigo, 200)
        self.assertFalse(reiniciar)
        self.assertTrue(json.loads(respuesta.decode())["ok"])
        _c, _t, diagnostico, _r = dt_rutas.atender(self.ctx, "GET", "/api/diagnostico", {}, b"")
        visto = json.loads(diagnostico.decode())
        self.assertEqual(visto["version_remota"], "1.2.0")
        self.assertEqual(visto["error"], "")

    def test_el_canal_de_prueba_no_se_queda_con_la_estable_vieja(self):
        self.ctx.version = "2.0.1"
        self.ctx.ajustes["versiones_prueba"] = True
        self.ctx.tiene_internet = lambda: True
        vistas = []

        def consultar(url):
            vistas.append(url)
            if url == dt_actualizacion.URL_MANIFIESTO_PRUEBA:
                return {
                    "error": "",
                    "codigo": 200,
                    "cuerpo": b"2.0.3-beta\n1\nmain.py 4 aaaa\n",
                }
            return {
                "error": "",
                "codigo": 200,
                "cuerpo": b"2.0.0\n0\nmain.py 4 bbbb\n",
            }

        self.ctx.consultar_url = consultar
        _c, _t, datos, _r = dt_rutas.atender(self.ctx, "GET", "/api/actualizacion", {}, b"")
        cuerpo = json.loads(datos.decode())
        self.assertEqual(
            vistas,
            [dt_actualizacion.URL_MANIFIESTO_PRUEBA, dt_actualizacion.URL_MANIFIESTO],
        )
        self.assertTrue(cuerpo["hay_nueva"])
        self.assertEqual(cuerpo["version_remota"], "2.0.3-beta")
        self.assertEqual(cuerpo["remota_vista"], "2.0.3 beta")
        self.assertEqual(cuerpo["version_vista"], "2.0.1")
        self.assertTrue(cuerpo["prueba"])
        self.assertEqual(dt_actualizacion.texto_version("2.0.3"), "2.0.3")
        self.assertEqual(dt_actualizacion.texto_version("2.0.3-beta"), "2.0.3 beta")
        self.assertEqual(dt_actualizacion.texto_version("2.0.4", True), "2.0.4 beta")

        def falla(url):
            if url == dt_actualizacion.URL_MANIFIESTO_PRUEBA:
                return {"error": "red", "codigo": 0, "cuerpo": b""}
            return {
                "error": "",
                "codigo": 200,
                "cuerpo": b"2.0.0\n0\nmain.py 4 bbbb\n",
            }

        self.ctx.consultar_url = falla
        _c, _t, datos, _r = dt_rutas.atender(self.ctx, "GET", "/api/actualizacion", {}, b"")
        cuerpo = json.loads(datos.decode())
        self.assertFalse(cuerpo["hay_nueva"])
        self.assertEqual(cuerpo["error"], "red")

    def test_la_cabecera_de_github_no_usa_latin1(self):
        firmware = os.path.join(os.path.dirname(__file__), "..", "firmware")
        for carpeta, _dirs, nombres in os.walk(firmware):
            for nombre in nombres:
                if not nombre.endswith(".py"):
                    continue
                ruta = os.path.join(carpeta, nombre)
                with open(ruta, encoding="utf-8") as archivo:
                    self.assertNotIn("latin-1", archivo.read(), ruta)
        http = (
            b"HTTP/1.1 200 OK\r\n"
            b"Server: GitHub.com\r\n"
            b"Content-Type: application/json; charset=utf-8\r\n"
            b"Content-Length: 13\r\n"
            b"\r\n"
            b'{"ok": true}'
        )
        codigo, cabeceras, cuerpo = dt_actualizacion.partir_respuesta_http(http)
        self.assertEqual(codigo, 200)
        self.assertEqual(cabeceras.get("server"), "GitHub.com")
        self.assertEqual(cuerpo, b'{"ok": true}')
        self.ctx.tiene_internet = lambda: True

        def consultar(_url):
            raise LookupError("unknown encoding: latin-1")

        self.ctx.consultar_url = consultar
        dt_rutas.atender(self.ctx, "GET", "/api/actualizacion", {}, b"")
        _c, _t, diagnostico, _r = dt_rutas.atender(
            self.ctx, "GET", "/api/diagnostico", {}, b""
        )
        visto = json.loads(diagnostico.decode())
        self.assertIn("LookupError", visto.get("detalle") or "")
        self.assertIn("unknown encoding: latin-1", visto.get("detalle") or "")
        self.assertNotEqual((visto.get("error"), visto.get("detalle") or ""), ("red", ""))

    def test_una_excepcion_no_se_queda_en_red_sin_detalle(self):
        self.ctx.tiene_internet = lambda: True

        def consultar(_url):
            raise OSError(110, "timed out")

        self.ctx.consultar_url = consultar
        dt_rutas.atender(self.ctx, "GET", "/api/actualizacion", {}, b"")
        _c, _t, diagnostico, _r = dt_rutas.atender(
            self.ctx, "GET", "/api/diagnostico", {}, b""
        )
        visto = json.loads(diagnostico.decode())
        self.assertEqual(visto["error"], "tiempo")
        self.assertIn("110", visto["detalle"])
        self.assertNotEqual((visto["error"], visto["detalle"]), ("red", ""))

    def test_un_json_de_mas_de_24_kb_deja_la_etiqueta(self):
        relleno = ",".join(
            '{"name":"archivo-%04d.py","browser_download_url":"https://example/%04d"}' % (i, i)
            for i in range(800)
        )
        cuerpo = (
            '{"tag_name": "v9.9.9", "prerelease": false, "draft": false, "assets":['
            + relleno
            + '], "body": "## Espa\\u00f1ol\\n- Una\\n\\n## English\\n- One"}'
        )
        bruto = cuerpo.encode("utf-8")
        self.assertGreater(len(bruto), dt_actualizacion.TOPE_RESPUESTA)
        http = (
            b"HTTP/1.0 200 OK\r\nContent-Length: "
            + str(len(bruto)).encode("ascii")
            + b"\r\n\r\n"
            + bruto
        )
        trozos = [http[i : i + 512] for i in range(0, len(http), 512)]

        def leer():
            if not trozos:
                return b""
            return trozos.pop(0)

        class BytearrayPico(bytearray):
            """Como en la Pico: borrar un trozo lanza TypeError."""

            def __delitem__(self, indice):
                raise TypeError("'bytearray' object doesn't support item deletion")

        dt_actualizacion.bytearray = BytearrayPico
        try:
            datos = dt_actualizacion._acumular_respuesta(leer)
        finally:
            del dt_actualizacion.bytearray
        self.assertLess(len(datos), dt_actualizacion.TOPE_RESPUESTA)
        self.assertNotIn(b"archivo-0799.py", datos)
        self.assertTrue(trozos)
        codigo, _cab, recibido = dt_actualizacion.partir_respuesta_http(datos)
        self.assertEqual(codigo, 200)
        resumen = dt_actualizacion.resumir_publicacion("1.0.4", recibido)
        self.assertEqual(resumen["version_remota"], "9.9.9")
        self.assertEqual(resumen["notas_es"], "")
        self.assertEqual(resumen["notas_en"], "")
        self.assertTrue(resumen["hay_nueva"])
        self.assertIn(
            "https://github.com/disparafilmblog/disparatimer/releases/download/v9.9.9/main.py",
            [item["url"] for item in resumen["archivos"]],
        )
        self.assertNotIn("boot.py", [item["nombre"] for item in resumen["archivos"]])
        self.ctx.tiene_internet = lambda: True
        self.ctx.consultar_url = lambda _url: {
            "error": "",
            "codigo": 200,
            "cuerpo": recibido,
            "detalle": "",
        }
        _c, _t, datos_api, _r = dt_rutas.atender(
            self.ctx, "GET", "/api/actualizacion", {}, b""
        )
        visto = json.loads(datos_api.decode())
        self.assertEqual(visto["error"], "")
        self.assertEqual(visto["version_remota"], "9.9.9")
        self.assertNotIn("memoria", datos_api.decode())
        _c, _t, diagnostico, _r = dt_rutas.atender(
            self.ctx, "GET", "/api/diagnostico", {}, b""
        )
        self.assertEqual(json.loads(diagnostico.decode())["error"], "")

    def test_las_notas_si_ya_venian_y_no_se_lee_el_resto(self):
        relleno = ",".join(
            '{"name":"archivo-%04d.py","browser_download_url":"https://example/%04d"}' % (i, i)
            for i in range(400)
        )
        cuerpo = (
            '{"body": "## Espa\\u00f1ol\\n- Hola\\n\\n## English\\n- Hi", '
            '"tag_name": "v1.2.0", "prerelease": true, "assets":['
            + relleno
            + "]}"
        )
        bruto = cuerpo.encode("utf-8")
        http = b"HTTP/1.0 200 OK\r\n\r\n" + bruto
        trozos = [http[i : i + 512] for i in range(0, len(http), 512)]

        def leer():
            if not trozos:
                return b""
            return trozos.pop(0)

        datos = dt_actualizacion._acumular_respuesta(leer)
        self.assertTrue(trozos)
        self.assertNotIn(b"archivo-0399.py", datos)
        _codigo, _cab, recibido = dt_actualizacion.partir_respuesta_http(datos)
        resumen = dt_actualizacion.resumir_publicacion("1.0.4", recibido, True)
        self.assertEqual(resumen["version_remota"], "1.2.0")
        self.assertEqual(resumen["notas_es"], "- Hola")
        self.assertEqual(resumen["notas_en"], "- Hi")
        self.assertEqual(resumen["error"] if "error" in resumen else "", "")

    def test_el_firmware_no_borra_trozos_de_bytearray(self):
        """MicroPython: del datos[i:] sobre bytearray es TypeError."""
        firmware = os.path.join(os.path.dirname(__file__), "..", "firmware")
        for nombre in os.listdir(firmware):
            if not nombre.endswith(".py"):
                continue
            ruta = os.path.join(firmware, nombre)
            with open(ruta, encoding="utf-8") as archivo:
                texto = archivo.read()
            lineas = texto.splitlines()
            for numero, linea in enumerate(lineas, 1):
                limpio = linea.split("#", 1)[0]
                if "del " not in limpio or "[" not in limpio or ":" not in limpio:
                    continue
                self.fail("del de un trozo en %s:%s: %s" % (nombre, numero, linea.strip()))

    def test_la_consulta_fallida_queda_en_el_diagnostico(self):
        self.ctx.tiene_internet = lambda: True

        def reventar(_url):
            raise MemoryError

        self.ctx.consultar_url = reventar
        _c, _t, datos, _r = dt_rutas.atender(self.ctx, "GET", "/api/actualizacion", {}, b"")
        cuerpo = json.loads(datos.decode())
        self.assertEqual(cuerpo["error"], "memoria")
        self.assertFalse(cuerpo["hay_nueva"])
        _c, _t, diagnostico, _r = dt_rutas.atender(self.ctx, "GET", "/api/diagnostico", {}, b"")
        self.assertEqual(json.loads(diagnostico.decode())["error"], "memoria")


class DnsYSalida(unittest.TestCase):
    def test_misma_subred(self):
        self.assertTrue(dt_red.misma_subred("192.168.4.1", "192.168.4.20"))
        self.assertFalse(dt_red.misma_subred("192.168.4.1", "192.168.1.10"))
        self.assertFalse(dt_red.misma_subred("no-ip", "192.168.4.1"))

    def test_reafirmar_salida(self):
        class Sta(object):
            def __init__(self):
                self.conectado = True
                self.cfg = ("192.168.1.40", "255.255.255.0", "192.168.1.1", "192.168.1.1")
                self.puesto = None

            def isconnected(self):
                return self.conectado

            def ifconfig(self, valor=None):
                if valor is None:
                    return self.cfg
                self.puesto = valor

        sta = Sta()
        self.assertEqual(dt_red.datos_salida(sta)["dns"], "192.168.1.1")
        self.assertTrue(dt_red.reafirmar_salida(sta))
        self.assertEqual(sta.puesto, sta.cfg)
        sta.conectado = False
        self.assertFalse(dt_red.reafirmar_salida(sta))
        dt_red._dns_casa_guardado = ""
        sta.conectado = True
        sta.puesto = None
        sta.cfg = ("192.168.1.40", "255.255.255.0", "192.168.1.1", "192.168.4.1")
        self.assertFalse(dt_red.reafirmar_salida(sta))
        self.assertIsNone(sta.puesto)
        sta.cfg = ("192.168.1.40", "255.255.255.0", "192.168.1.1", "192.168.0.1")
        self.assertEqual(dt_red.datos_salida(sta)["dns"], "192.168.0.1")
        sta.cfg = ("192.168.1.40", "255.255.255.0", "192.168.1.1", "192.168.4.1")
        self.assertEqual(dt_red.datos_salida(sta)["dns"], "192.168.0.1")
        self.assertTrue(dt_red.reafirmar_salida(sta))
        self.assertEqual(sta.puesto[3], "192.168.0.1")
        dt_red._dns_casa_guardado = ""

    def test_dns_a_y_consultar_404(self):
        consulta = dt_actualizacion.construir_consulta_dns("api.github.com", 0x1234)
        self.assertTrue(consulta.startswith(dt_actualizacion._u16(0x1234)))
        # Respuesta mínima: misma pregunta y una respuesta A 1.2.3.4
        # con puntero al nombre.
        respuesta = consulta[:12]
        # ancount = 1
        respuesta = respuesta[:6] + dt_actualizacion._u16(1) + respuesta[8:]
        respuesta += consulta[12:]  # la pregunta
        respuesta += b"\xc0\x0c" + dt_actualizacion._u16(1) + dt_actualizacion._u16(1)
        respuesta += b"\x00\x00\x00\x3c" + dt_actualizacion._u16(4) + bytes([1, 2, 3, 4])
        self.assertEqual(dt_actualizacion.parsear_respuesta_dns(respuesta, 0x1234), "1.2.3.4")

        dt_actualizacion.vaciar_ips()

        def udp(peticion, servidor):
            self.assertEqual(servidor, "192.168.1.1")
            return peticion[:2] + respuesta[2:]

        self.assertEqual(
            dt_actualizacion.resolver_host(
                "api.github.com", dns="192.168.1.1", _udp=udp
            ),
            "1.2.3.4",
        )
        llamadas = []

        def udp_cache(peticion, servidor):
            llamadas.append(servidor)
            return peticion[:2] + respuesta[2:]

        self.assertEqual(
            dt_actualizacion.resolver_host(
                "api.github.com", dns="192.168.1.1", _udp=udp_cache
            ),
            "1.2.3.4",
        )
        self.assertEqual(llamadas, [])
        dt_actualizacion.vaciar_ips()
        vistos = []

        def udp_propio(peticion, servidor):
            vistos.append(servidor)
            return None

        self.assertIsNone(
            dt_actualizacion.resolver_host(
                "github.com", dns="192.168.4.1", origen="192.168.1.40", _udp=udp_propio
            )
        )
        self.assertNotIn("192.168.4.1", vistos)
        self.assertEqual(vistos.count("1.1.1.1"), 2)
        self.assertEqual(vistos.count("8.8.8.8"), 2)
        self.assertFalse(dt_actualizacion._dns_que_sirve("192.168.4.1"))
        self.assertFalse(dt_actualizacion._dns_que_sirve("192.168.1.40", "192.168.1.40"))

        def abrir(_host, _ruta):
            return b"HTTP/1.0 404 Not Found\r\nContent-Length: 2\r\n\r\n{}"

        resultado = dt_actualizacion.consultar_url(
            "https://api.github.com/repos/x/y/releases/latest", _abrir=abrir
        )
        self.assertEqual(resultado["codigo"], 404)
        self.assertEqual(resultado["error"], "http")
        self.assertIn("detalle", resultado)

        def abrir_lento(_host, _ruta):
            raise OSError(110, "timed out")

        lento = dt_actualizacion.consultar_url(
            "https://api.github.com/repos/x/y/releases?per_page=1",
            _abrir=abrir_lento,
        )
        self.assertEqual(lento["error"], "tiempo")
        self.assertIn("110", lento["detalle"])
        self.assertIsNone(
            dt_actualizacion.leer_url(
                "https://api.github.com/repos/x/y/releases/latest", _abrir=abrir
            )
        )

    def test_el_tcp_no_se_ata_a_la_ip_y_reintenta(self):
        import sys

        sockets = []

        class FalsoSocket:
            def __init__(self):
                self.binds = []
                sockets.append(self)

            def settimeout(self, _segundos):
                pass

            def bind(self, direccion):
                self.binds.append(direccion)

            def connect(self, _direccion):
                if len(sockets) == 1:
                    raise OSError(110, "timed out")

            def close(self):
                pass

        class ModuloSocket:
            @staticmethod
            def socket():
                return FalsoSocket()

        import socket as socket_real
        import ssl  # noqa: F401  carga ssl con el socket de verdad

        original = dt_actualizacion.resolver_host
        dt_actualizacion.resolver_host = lambda *_a, **_k: "1.2.3.4"
        sys.modules["socket"] = ModuloSocket
        try:
            dt_actualizacion._pedir_https(
                "api.github.com", "/repos/x", lambda: None, None, origen="192.168.1.20"
            )
        except Exception:
            pass
        finally:
            dt_actualizacion.resolver_host = original
            sys.modules["socket"] = socket_real
        self.assertEqual(len(sockets), 2)
        self.assertEqual(sockets[0].binds, [])
        self.assertEqual(sockets[1].binds, [])


class Mdns(unittest.TestCase):
    def test_pregunta_y_respuesta_a(self):
        consulta = (
            dt_mdns._u16(0x1234)
            + dt_mdns._u16(0)
            + dt_mdns._u16(1)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns.codificar_nombre("disparatimer.local")
            + dt_mdns._u16(1)
            + dt_mdns._u16(1)
        )
        va, unicast = dt_mdns.es_pregunta_nuestra(consulta)
        self.assertTrue(va)
        self.assertFalse(unicast)
        paquete = dt_mdns.construir_respuesta(consulta, "192.168.4.1")
        self.assertEqual(paquete[:2], dt_mdns._u16(0x1234))
        self.assertEqual(paquete[2:4], dt_mdns._u16(0x8400))
        self.assertEqual(paquete[4:6], dt_mdns._u16(0))
        self.assertIn(bytes([192, 168, 4, 1]), paquete)
        self.assertTrue(dt_mdns.es_pregunta_nuestra(consulta)[0])
        otra = consulta[:-4] + dt_mdns._u16(12) + dt_mdns._u16(1)  # PTR
        self.assertFalse(dt_mdns.es_pregunta_nuestra(otra)[0])

    def test_ip_segun_el_origen(self):
        self.assertEqual(
            dt_mdns.ip_para("192.168.4.8", "192.168.4.1", "192.168.1.40"),
            "192.168.4.1",
        )
        self.assertEqual(
            dt_mdns.ip_para("192.168.1.10", "192.168.4.1", "192.168.1.40"),
            "192.168.1.40",
        )

    def test_el_dns_de_la_red_propia_resuelve_el_nombre(self):
        consulta = (
            dt_mdns._u16(0x2222)
            + dt_mdns._u16(0)
            + dt_mdns._u16(1)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns.codificar_nombre("disparatimer.local")
            + dt_mdns._u16(1)
            + dt_mdns._u16(1)
        )

        class Sock(object):
            def __init__(self, datos, origen):
                self._datos = datos
                self.origen = origen
                self.enviado = None

            def recvfrom(self, _n):
                if self._datos is None:
                    raise OSError("vacio")
                datos = self._datos
                self._datos = None
                return datos, self.origen

            def sendto(self, datos, destino):
                self.enviado = (datos, destino)

        propio = Sock(consulta, ("192.168.4.8", 53000))
        self.assertTrue(dt_mdns.atender_dns(propio, "192.168.4.1"))
        respuesta = propio.enviado[0]
        self.assertEqual(respuesta[2:4], dt_mdns._u16(0x8480))
        self.assertEqual(respuesta[4:6], dt_mdns._u16(1))
        self.assertEqual(respuesta[6:8], dt_mdns._u16(1))
        self.assertEqual(respuesta[10:12], dt_mdns._u16(0))
        self.assertEqual(respuesta[12 : 12 + len(consulta) - 12], consulta[12:])
        self.assertIn(bytes([192, 168, 4, 1]), respuesta)
        self.assertLess(len(respuesta), 90)
        casa = Sock(consulta, ("192.168.1.20", 53000))
        self.assertFalse(dt_mdns.atender_dns(casa, "192.168.4.1"))
        self.assertIsNone(casa.enviado)
        edns = b"\x00" + dt_mdns._u16(41) + dt_mdns._u16(512) + b"\x00\x00\x00\x00" + dt_mdns._u16(0)
        otra = (
            dt_mdns._u16(0x3333)
            + dt_mdns._u16(0x0100)
            + dt_mdns._u16(1)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns._u16(1)
            + dt_mdns.codificar_nombre("example.com")
            + dt_mdns._u16(1)
            + dt_mdns._u16(1)
            + edns
        )
        ajena = Sock(otra, ("192.168.4.8", 53000))
        self.assertTrue(dt_mdns.atender_dns(ajena, "192.168.4.1"))
        vacia = ajena.enviado[0]
        self.assertEqual(vacia[2:4], dt_mdns._u16(0x8583))
        self.assertEqual(vacia[4:6], dt_mdns._u16(1))
        self.assertEqual(vacia[6:8], dt_mdns._u16(0))
        self.assertEqual(vacia[10:12], dt_mdns._u16(0))
        self.assertNotIn(edns, vacia)
        self.assertEqual(len(vacia), 12 + len(otra) - 12 - len(edns))
        aaaa = (
            dt_mdns._u16(0x4444)
            + dt_mdns._u16(0x0100)
            + dt_mdns._u16(1)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns.codificar_nombre("disparatimer.local")
            + dt_mdns._u16(28)
            + dt_mdns._u16(1)
        )
        sin_v6 = Sock(aaaa, ("192.168.4.8", 53000))
        self.assertTrue(dt_mdns.atender_dns(sin_v6, "192.168.4.1"))
        solo_v4 = sin_v6.enviado[0]
        self.assertEqual(solo_v4[2:4], dt_mdns._u16(0x8580))
        self.assertEqual(solo_v4[4:6], dt_mdns._u16(1))
        self.assertEqual(solo_v4[6:8], dt_mdns._u16(0))
        self.assertEqual(solo_v4[12:], aaaa[12:])

        class Ap(object):
            def __init__(self):
                self.cfg = ("192.168.4.1", "255.255.255.0", "192.168.4.1", "0.0.0.0")

            def ifconfig(self, valor=None):
                if valor is None:
                    return self.cfg
                self.cfg = valor

        ap = Ap()
        dt_red._dns_en_la_red_propia(ap)
        self.assertEqual(ap.cfg[3], "0.0.0.0")

    def test_anuncio_en_la_red_propia_y_nombre_corto(self):
        anuncio = dt_mdns.construir_anuncio("192.168.4.1")
        self.assertLess(len(anuncio), 320)
        self.assertIn(b"disparatimer", anuncio)
        self.assertIn(b"_http", anuncio)
        self.assertIn(b"_tcp", anuncio)
        self.assertIn(dt_mdns._u16(80), anuncio)
        self.assertIn(bytes([192, 168, 4, 1]), anuncio)
        self.assertEqual(anuncio[6:8], dt_mdns._u16(3))
        casa = dt_mdns.construir_anuncio("192.168.1.40")
        self.assertIn(bytes([192, 168, 1, 40]), casa)
        self.assertNotIn(bytes([192, 168, 4, 1]), casa)

        corto = (
            dt_mdns._u16(0x5555)
            + dt_mdns._u16(0x0100)
            + dt_mdns._u16(1)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns.codificar_nombre("disparatimer")
            + dt_mdns._u16(1)
            + dt_mdns._u16(1)
        )
        self.assertFalse(dt_mdns.es_pregunta_nuestra(corto)[0])

        class Sock(object):
            def __init__(self, datos, origen):
                self._datos = datos
                self.origen = origen
                self.envios = []

            def recvfrom(self, _n):
                if self._datos is None:
                    raise OSError("vacio")
                datos = self._datos
                self._datos = None
                return datos, self.origen

            def sendto(self, datos, destino):
                self.envios.append((datos, destino))

            def setsockopt(self, *_a):
                return None

        propio = Sock(corto, ("192.168.4.8", 53000))
        self.assertTrue(dt_mdns.atender_dns(propio, "192.168.4.1"))
        self.assertIn(bytes([192, 168, 4, 1]), propio.envios[0][0])
        self.assertEqual(propio.envios[0][1], ("192.168.4.8", 53000))

        consulta = (
            dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns._u16(1)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns.codificar_nombre("disparatimer.local")
            + dt_mdns._u16(1)
            + dt_mdns._u16(1)
        )
        mdns = Sock(consulta, ("192.168.4.8", 5353))
        self.assertTrue(dt_mdns.atender(mdns, "192.168.4.1", "192.168.1.40"))
        self.assertEqual(mdns.envios[0][1], (dt_mdns.MULTICAST, dt_mdns.PUERTO))
        self.assertIn(bytes([192, 168, 4, 1]), mdns.envios[0][0])
        self.assertEqual(len(mdns.envios), 1)

        unicast = consulta[:-4] + dt_mdns._u16(1) + dt_mdns._u16(0x8001)
        directo = Sock(unicast, ("192.168.4.8", 5353))
        self.assertTrue(dt_mdns.atender(directo, "192.168.4.1", ""))
        destinos = [envio[1] for envio in directo.envios]
        self.assertIn((dt_mdns.MULTICAST, dt_mdns.PUERTO), destinos)
        self.assertIn(("192.168.4.8", 5353), destinos)

        ptr = (
            dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns._u16(1)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns._u16(0)
            + dt_mdns.codificar_nombre("_http._tcp.local")
            + dt_mdns._u16(12)
            + dt_mdns._u16(1)
        )
        servicio = Sock(ptr, ("192.168.4.8", 5353))
        self.assertTrue(dt_mdns.atender(servicio, "192.168.4.1", ""))
        self.assertIn(b"_http", servicio.envios[0][0])
        self.assertIn(dt_mdns._u16(80), servicio.envios[0][0])

        class Vacio(object):
            def sendto(self, datos, destino):
                self.destino = destino
                self.datos = datos

            def setsockopt(self, *_a):
                return None

        aviso = Vacio()
        self.assertTrue(dt_mdns.anunciar(aviso, "192.168.4.1"))
        self.assertEqual(aviso.destino, (dt_mdns.MULTICAST, dt_mdns.PUERTO))
        self.assertIn(bytes([192, 168, 4, 1]), aviso.datos)
        self.assertFalse(dt_mdns.anunciar(None, "192.168.4.1"))

    def test_el_anuncio_de_la_red_propia_sale_por_su_antena(self):
        mac = b"\x11\x22\x33\x44\x55\x66"
        trama = dt_mdns.trama_anuncio(mac, "192.168.4.1")
        self.assertIsNotNone(trama)
        self.assertEqual(trama[0:6], dt_mdns.MULTICAST_MAC)
        self.assertEqual(trama[6:12], mac)
        self.assertEqual(trama[12:14], b"\x08\x00")
        self.assertEqual(trama[26:30], bytes([192, 168, 4, 1]))
        self.assertEqual(trama[30:34], dt_mdns.MULTICAST_IP)
        self.assertEqual(trama[34:36], dt_mdns._u16(dt_mdns.PUERTO))
        self.assertEqual(trama[36:38], dt_mdns._u16(dt_mdns.PUERTO))
        self.assertEqual(dt_mdns._suma_ip(trama[14:34]), 0)
        udp_len = (trama[38] << 8) | trama[39]
        pseudo = trama[26:30] + trama[30:34] + b"\x00\x11" + trama[38:40]
        self.assertNotEqual(trama[40:42], b"\x00\x00")
        self.assertEqual(dt_mdns._suma_ip(pseudo + trama[34 : 34 + udp_len]), 0)
        self.assertIn(b"disparatimer", trama)
        self.assertIsNone(dt_mdns.trama_anuncio(b"\x00", "192.168.4.1"))

        class Antena(object):
            def __init__(self):
                self.orden = None
                self.trama = None

            def ioctl(self, orden, buf):
                self.orden = (orden, bytes(buf))

            def config(self, clave):
                self.assert_clave = clave
                return mac

            def ifconfig(self):
                return ("192.168.4.1", "255.255.255.0", "192.168.4.1", "0.0.0.0")

            def send_ethernet(self, datos):
                self.trama = datos

        ap = Antena()
        self.assertTrue(dt_mdns.preparar_ap(ap, "192.168.4.1"))
        self.assertEqual(ap.orden[0], dt_mdns.IOCTL_SET_VAR)
        self.assertIn(b"mcast_list\x00", ap.orden[1])
        self.assertIn(dt_mdns.MULTICAST_MAC, ap.orden[1])
        self.assertNotIn(b"allmulti", ap.orden[1])
        self.assertEqual(ap.trama[0:6], dt_mdns.MULTICAST_MAC)
        self.assertEqual(ap.trama[6:12], mac)
        self.assertFalse(dt_mdns.activar_multicast(object()))
        self.assertFalse(dt_mdns.anunciar_en_ap(object(), "192.168.4.1"))

    def test_atender_no_bloquea_si_no_hay_datos(self):
        class Sock(object):
            def recvfrom(self, _n):
                raise OSError("vacio")
        self.assertFalse(dt_mdns.atender(Sock(), "192.168.4.1", ""))


class VentanaInstalador(unittest.TestCase):
    def test_ventana(self):
        import dt_programa as programa
        self.assertTrue(programa.ventana_instalador(lambda _ms: [1], 100))
        self.assertFalse(programa.ventana_instalador(lambda _ms: [], 100))
        def falla(_ms):
            raise OSError("stdin")
        self.assertFalse(programa.ventana_instalador(falla, 100))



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
            if nombre.startswith("dt_") and nombre.endswith(".py")
        ]
        esperados = ["boot.py", "main.py"] + [
            nombre[:-3] + ".mpy" for nombre in sorted(presentes)
        ]
        self.assertEqual(sorted(n for n in lista if n.endswith(".py") or n.endswith(".mpy")), sorted(esperados))
        for nombre in presentes:
            self.assertNotIn(nombre, lista)
        self.assertIn("dt_index.html.gz", lista)
        self.assertIn("dt_estilos.css.gz", lista)
        self.assertIn("dt_app.js.gz", lista)
        import gzip
        pares = (
            ("www/index.html", "dt_index.html.gz"),
            ("www/estilos.css", "dt_estilos.css.gz"),
            ("www/app.js", "dt_app.js.gz"),
        )
        for fuente, comprimido in pares:
            crudo = open(os.path.join(soporte.FIRMWARE, fuente), "rb").read()
            self.assertEqual(
                gzip.decompress(open(os.path.join(soporte.FIRMWARE, comprimido), "rb").read()),
                crudo,
                comprimido,
            )
        for nombre in lista:
            self.assertTrue(os.path.isfile(os.path.join(soporte.FIRMWARE, nombre)))

    def test_el_javascript_vale_y_los_gz_coinciden(self):
        import gzip
        import shutil
        import subprocess

        node = shutil.which("node")
        if node:
            resultado = subprocess.run(
                [node, "--check", os.path.join(soporte.FIRMWARE, "www", "app.js")],
                capture_output=True,
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr.decode("utf-8", "replace"))
        pares = (
            ("www/index.html", "dt_index.html.gz"),
            ("www/estilos.css", "dt_estilos.css.gz"),
            ("www/app.js", "dt_app.js.gz"),
        )
        for fuente, comprimido in pares:
            crudo = open(os.path.join(soporte.FIRMWARE, fuente), "rb").read()
            self.assertEqual(
                gzip.decompress(open(os.path.join(soporte.FIRMWARE, comprimido), "rb").read()),
                crudo,
                comprimido,
            )

    def test_el_prefijo_no_se_duplica_y_el_estado_no_borra_redes(self):
        import json
        import shutil
        import subprocess

        node = shutil.which("node")
        if not node:
            self.skipTest("node no está instalado")
        programa = r"""
const fs = require("fs");
const vm = require("vm");
function El() {
  this.value = "";
  this.textContent = "";
  this.className = "";
  this.checked = false;
  this.tagName = "DIV";
  this.options = [];
  this._on = {};
  var self = this;
  Object.defineProperty(this, "innerHTML", {
    get: function () { return ""; },
    set: function () { self.options = []; }
  });
}
El.prototype.addEventListener = function (tipo, fn) { this._on[tipo] = fn; };
El.prototype.appendChild = function (nodo) { this.options.push(nodo); return nodo; };
El.prototype.insertBefore = function (nodo, antes) {
  var i = this.options.indexOf(antes);
  if (i < 0) this.options.push(nodo);
  else this.options.splice(i, 0, nodo);
  return nodo;
};
El.prototype.setAttribute = function () {};
El.prototype.getAttribute = function () { return ""; };
const elementos = {};
function elemento(id) {
  if (!elementos[id]) elementos[id] = new El();
  return elementos[id];
}
const document = {
  title: "",
  documentElement: { lang: "" },
  activeElement: null,
  getElementById: elemento,
  createElement: function () { return new El(); },
  querySelectorAll: function () { return []; }
};
const sandbox = {
  document: document,
  navigator: { language: "es" },
  localStorage: { getItem: function () { return null; }, setItem: function () {} },
  fetch: function () {
    function Luego(fn) { this.fn = fn; }
    Luego.prototype.then = function (ok) {
      var valor = this.fn();
      if (valor && valor.then) return valor.then(ok);
      return new Luego(function () { return ok(valor); });
    };
    Luego.prototype.catch = function () { return this; };
    return new Luego(function () {
      return { json: function () { return new Luego(function () { return {}; }); } };
    });
  },
  setTimeout: function () { return 0; },
  clearTimeout: function () {},
  console: console
};
sandbox.window = sandbox;
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), sandbox);
const nombre = elemento("nombre");
function editar(valor) {
  nombre.value = valor;
  nombre._on.input.call(nombre);
  return nombre.value;
}
const fallos = [];
if (editar("DT-Cuarto") !== "Cuarto") fallos.push("DT-Cuarto se queda con el prefijo");
if (editar("DTCuarto") !== "DTCuarto") fallos.push("DTCuarto se reescribe");
if (editar("DTCuarto").indexOf("DT-DT") === 0) fallos.push("prefijo duplicado");
if (editar("T-5A03") !== "T-5A03") fallos.push("un retroceso mete DT-");
sandbox.nombreEditado = false;
sandbox.llenarRedes(["Lowi8ED0", "Vecino", "Cafeteria", "Movistar", "Orange"], "Lowi8ED0");
const lista = elemento("elegir_red");
sandbox.pintarEstado({
  version: "1.0.4",
  nombre: "Cuarto",
  nombre_red: "DT-Cuarto",
  sufijo: "5A03",
  wifi_casa_nombre: "Lowi8ED0",
  wifi_casa_conectada: true,
  estado: "reposo",
  bluetooth: true
});
["Vecino", "Cafeteria", "Movistar", "Orange", "Lowi8ED0"].forEach(function (red) {
  var esta = lista.options.some(function (op) { return op.value === red; });
  if (!esta) fallos.push("falta " + red);
});
if (nombre.value !== "Cuarto") fallos.push("el nombre pintado es " + nombre.value);
if (elemento("pastilla_version").textContent !== "v1.0.4") fallos.push("version " + elemento("pastilla_version").textContent);
if (fallos.length) {
  console.error(fallos.join("\n"));
  process.exit(1);
}
"""
        resultado = subprocess.run(
            [node, "-e", programa, os.path.join(soporte.FIRMWARE, "www", "app.js")],
            capture_output=True,
        )
        self.assertEqual(
            resultado.returncode,
            0,
            resultado.stderr.decode("utf-8", "replace") + resultado.stdout.decode("utf-8", "replace"),
        )
    def test_cabeceras_citan_al_autor_original(self):
        for nombre in ("main.py", "boot.py", "dt_protocolo.py"):
            texto = open(os.path.join(soporte.FIRMWARE, nombre), encoding="utf-8").read()
            self.assertIn("© 2026 Disparafilm", texto, nombre)
            self.assertNotIn("Jesús", texto, nombre)
            self.assertIn("Basado en el trabajo original de visogonzalez (GPL-3.0)", texto, nombre)
            self.assertIn("GPL", texto, nombre)
            self.assertIn("com.ebookfrenzy.disparafilmtimer", texto, nombre)




class DescargaEnFlash(unittest.TestCase):
    def _flujo(self, mensajes):
        class Flujo(object):
            def __init__(self):
                self.pedidos = []
                self._trozos = []
                self.mensajes = list(mensajes)

            def __call__(self, host, ruta):
                self.pedidos.append((host, ruta))
                datos = self.mensajes.pop(0)
                self._trozos = [datos[i : i + 512] for i in range(0, len(datos), 512)]
                return self

            def write(self, _datos):
                return None

            def read(self, _n):
                if not self._trozos:
                    return b""
                return self._trozos.pop(0)

            def close(self):
                return None

        return Flujo()

    def _http(self, linea, cabeceras, cuerpo=b""):
        texto = linea + "\r\n"
        for clave, valor in cabeceras:
            texto += clave + ": " + valor + "\r\n"
        texto += "\r\n"
        return texto.encode("ascii") + cuerpo

    def test_baja_mas_de_24_kb_tras_una_redireccion_larga(self):
        import hashlib

        cuerpo = b"Z" * 25000
        self.assertGreater(len(cuerpo), dt_actualizacion.TOPE_RESPUESTA)
        destino = "https://release-assets.githubusercontent.com/" + ("a" * 860)
        self.assertGreater(len(destino), 900)
        suma = hashlib.sha256(cuerpo).hexdigest()
        flujo = self._flujo([
            self._http(
                "HTTP/1.1 302 Found",
                [("Location", destino), ("Content-Length", "0")],
            ),
            self._http(
                "HTTP/1.0 200 OK",
                [("Content-Length", str(len(cuerpo)))],
                cuerpo,
            ),
        ])
        disco = soporte.Memoria({"dt_version.py": b"vieja\n"})
        comidas = []
        ok, digest = dt_bajar.guardar_desde_url(
            disco,
            "dt_version.py",
            "https://github.com/disparafilmblog/disparatimer/releases/download/v1.0.5-beta/dt_version.py",
            suma,
            alimentar=lambda: comidas.append(1),
            _conectar=flujo,
        )
        self.assertTrue(ok, digest)
        self.assertEqual(digest, suma)
        self.assertEqual(disco.leer("dt_version.py.nuevo"), cuerpo)
        self.assertEqual(disco.leer("dt_version.py"), b"vieja\n")
        self.assertEqual(flujo.pedidos[0][0], "github.com")
        self.assertEqual(flujo.pedidos[1][0], "release-assets.githubusercontent.com")
        self.assertGreater(len(comidas), 10)
        ok_aplicar, motivo = dt_actualizacion.aplicar(disco, ["dt_version.py"], {"dt_version.py": suma})
        self.assertTrue(ok_aplicar, motivo)
        self.assertEqual(disco.leer("dt_version.py"), cuerpo)
        self.assertFalse(disco.existe("dt_version.py.nuevo"))

    def test_sha_incorrecto_no_cambia_nada(self):
        cuerpo = b"archivo-bueno"
        flujo = self._flujo([
            self._http("HTTP/1.0 200 OK", [("Content-Length", str(len(cuerpo)))], cuerpo),
        ])
        disco = soporte.Memoria({"main.py": b"viejo\n"})
        ok, motivo = dt_bajar.guardar_desde_url(
            disco,
            "main.py",
            "https://github.com/x/y/releases/download/v1/main.py",
            "0" * 64,
            _conectar=flujo,
        )
        self.assertFalse(ok)
        self.assertEqual(motivo, "hash")
        self.assertEqual(disco.leer("main.py"), b"viejo\n")
        self.assertFalse(disco.existe("main.py.nuevo"))
        self.assertFalse(disco.existe("main.py.sha256"))

    def test_un_corte_borra_los_nuevo(self):
        import hashlib

        bueno = b"version-nueva\n"
        suma = hashlib.sha256(bueno).hexdigest()
        cortado = self._http(
            "HTTP/1.0 200 OK",
            [("Content-Length", "30000")],
            b"x" * 1000,
        )
        flujo = self._flujo([
            self._http("HTTP/1.0 200 OK", [("Content-Length", str(len(bueno)))], bueno),
            cortado,
        ])
        disco = soporte.Memoria({
            "dt_version.py": b"vieja\n",
            "main.py": b"viejo\n",
        })
        ok, _digest = dt_bajar.guardar_desde_url(
            disco,
            "dt_version.py",
            "https://github.com/x/y/releases/download/v1/dt_version.py",
            suma,
            _conectar=flujo,
        )
        self.assertTrue(ok)
        self.assertTrue(disco.existe("dt_version.py.nuevo"))
        ok, motivo = dt_bajar.guardar_desde_url(
            disco,
            "main.py",
            "https://github.com/x/y/releases/download/v1/main.py",
            "ab" * 32,
            _conectar=flujo,
        )
        self.assertFalse(ok)
        self.assertEqual(motivo, "red")
        dt_actualizacion.descartar_nuevos(disco)
        self.assertEqual(disco.leer("dt_version.py"), b"vieja\n")
        self.assertEqual(disco.leer("main.py"), b"viejo\n")
        self.assertFalse(disco.existe("dt_version.py.nuevo"))
        self.assertFalse(disco.existe("main.py.nuevo"))
        self.assertFalse(disco.existe("dt_version.py.sha256"))

    def test_la_pagina_recibe_el_archivo_y_el_motivo(self):
        ctx = soporte.Contexto()
        ctx.disco = soporte.Memoria()
        ctx.bajar_texto = lambda url, alimentar=None: b"main.py  " + (b"ab" * 32) + b"\n"
        ctx.bajar_archivo = lambda nombre, url, sha, alimentar=None: (False, "memoria")
        codigo, _tipo, cuerpo, reiniciar = dt_rutas.atender(
            ctx,
            "POST",
            "/api/actualizacion/instalar",
            {},
            json.dumps({
                "archivos": [
                    {"nombre": "SHA256SUMS.txt", "url": "https://example/SHA256SUMS.txt"},
                    {"nombre": "main.py", "url": "https://example/main.py"},
                ]
            }).encode(),
        )
        self.assertEqual(codigo, 400)
        self.assertFalse(reiniciar)
        datos = json.loads(cuerpo.decode())
        self.assertEqual(datos["error"], "memoria")
        self.assertEqual(datos["archivo"], "main.py")
        js = open(os.path.join(soporte.FIRMWARE, "www", "app.js"), encoding="utf-8").read()
        self.assertIn("d.archivo", js)

    def test_la_suma_funciona_sin_hexdigest(self):
        """Como el sha256 de MicroPython: tiene digest y no tiene hexdigest."""
        import binascii
        import hashlib

        original = hashlib.sha256

        class ShaPico(object):
            def __init__(self, datos=b""):
                self._real = original(datos)

            def update(self, trozo):
                self._real.update(trozo)

            def digest(self):
                return self._real.digest()

        self.assertFalse(hasattr(ShaPico(), "hexdigest"))
        cuerpo = b"abc-pico"
        esperado = binascii.hexlify(original(cuerpo).digest()).decode()
        dt_bajar.hashlib.sha256 = lambda datos=b"": ShaPico(datos)
        try:
            flujo = self._flujo([
                self._http(
                    "HTTP/1.0 200 OK",
                    [("Content-Length", str(len(cuerpo)))],
                    cuerpo,
                ),
            ])
            disco = soporte.Memoria()
            ok, digest = dt_bajar.guardar_desde_url(
                disco,
                "main.py",
                "https://github.com/x/y/releases/download/v1/main.py",
                esperado,
                _conectar=flujo,
            )
        finally:
            dt_bajar.hashlib.sha256 = original
        self.assertTrue(ok, digest)
        self.assertEqual(digest, esperado)

    def test_un_error_raro_sale_como_interno(self):
        fallo = AttributeError("'sha256' object has no attribute 'hexdigest'")
        codigo, detalle = dt_actualizacion.clasificar_error(fallo)
        self.assertEqual(codigo, "interno")
        self.assertEqual(detalle, "AttributeError")
        self.assertEqual(dt_actualizacion.clasificar_error(OSError(113, "ehostunreach"))[0], "red")
        ctx = soporte.Contexto()
        ctx.disco = soporte.Memoria({"main.py": b"viejo\n"})

        def texto(_url, _alimentar=None):
            raise fallo

        ctx.bajar_texto = texto
        ctx.bajar_archivo = lambda *_args, **_kwargs: (True, "no-debe-usarse")
        codigo_http, _tipo, cuerpo, _reiniciar = dt_rutas.atender(
            ctx,
            "POST",
            "/api/actualizacion/instalar",
            {},
            json.dumps({
                "archivos": [
                    {"nombre": "SHA256SUMS.txt", "url": "https://example/SHA256SUMS.txt"},
                    {"nombre": "main.py", "url": "https://example/main.py"},
                ]
            }).encode(),
        )
        self.assertEqual(codigo_http, 400)
        datos = json.loads(cuerpo.decode())
        self.assertEqual(datos["error"], "interno")
        self.assertEqual(datos["detalle"], "AttributeError")
        self.assertEqual(datos["archivo"], "SHA256SUMS.txt")
        self.assertEqual(ctx.disco.leer("main.py"), b"viejo\n")
        js = open(os.path.join(soporte.FIRMWARE, "www", "app.js"), encoding="utf-8").read()
        self.assertIn("err_interno", js)
        self.assertIn("Internal error.", js)


class InstalacionAlArrancar(unittest.TestCase):
    def _ctx(self):
        ctx = soporte.Contexto()
        ctx.disco = soporte.Memoria({"main.py": b"viejo\n", "dt_version.py": b"vieja\n"})
        ctx.instalar_diferido = True
        ctx.version = "1.0.4"
        ctx.ajustes = dt_config.fabrica()
        return ctx

    def _pedido(self, ctx):
        return dt_rutas.atender(
            ctx,
            "POST",
            "/api/actualizacion/instalar",
            {},
            json.dumps({
                "etiqueta": "v1.0.5-beta",
                "nombres": ["SHA256SUMS.txt", "main.py", "dt_version.py", "boot.py"],
            }).encode(),
        )

    def test_el_encargo_se_cumple_al_arranque_y_no_se_repite(self):
        ctx = self._ctx()
        contenido = b"nuevo\n"
        digest = dt_actualizacion._sha256(contenido)
        llamadas = []
        comidas = []

        def texto(url):
            llamadas.append(url)
            return (digest + "  main.py\n" + digest + "  dt_version.py\n").encode()

        def bajar(nombre, url, _sha):
            llamadas.append(url)
            ctx.disco.escribir(nombre + ".nuevo", contenido)
            ctx.disco.escribir(nombre + ".sha256", digest.encode("ascii"))
            return (True, digest)

        codigo, _tipo, respuesta, reiniciar = self._pedido(ctx)
        self.assertEqual(codigo, 200)
        self.assertTrue(reiniciar)
        datos = json.loads(respuesta.decode())
        self.assertTrue(datos["pendiente"])
        self.assertTrue(datos["reinicio"])
        self.assertEqual(llamadas, [])
        guardado = ctx.disco.leer(dt_rutas.ARCHIVO_ENCARGO).decode()
        self.assertTrue(guardado.startswith("0\n1.0.5-beta\n"))
        self.assertNotIn("http", guardado)
        accion = dt_rutas.cumplir_encargo(
            ctx.disco, lambda: True, texto, bajar, lambda: comidas.append(1)
        )
        self.assertEqual(accion, "reinicio")
        self.assertTrue(comidas)
        self.assertEqual(ctx.disco.leer("main.py"), contenido)
        self.assertEqual(ctx.disco.leer("dt_version.py"), contenido)
        self.assertFalse(ctx.disco.existe("main.py.nuevo"))
        self.assertFalse(ctx.disco.existe(dt_rutas.ARCHIVO_ENCARGO))
        self.assertEqual(
            dt_rutas.cumplir_encargo(ctx.disco, lambda: True, texto, bajar),
            "nada",
        )

    def test_un_fallo_a_mitad_borra_lo_nuevo_y_no_repite(self):
        ctx = self._ctx()
        digest = dt_actualizacion._sha256(b"nuevo\n")
        bajados = []

        def texto(_url):
            return (digest + "  main.py\n" + digest + "  dt_version.py\n").encode()

        def bajar(nombre, _url, _sha):
            bajados.append(nombre)
            if nombre == "dt_version.py":
                ctx.disco.escribir(nombre + ".nuevo", b"a-medias")
                return (False, "hash")
            ctx.disco.escribir(nombre + ".nuevo", b"nuevo\n")
            ctx.disco.escribir(nombre + ".sha256", digest.encode("ascii"))
            return (True, digest)

        self._pedido(ctx)
        accion = dt_rutas.cumplir_encargo(ctx.disco, lambda: True, texto, bajar)
        self.assertEqual(accion, "seguir")
        self.assertEqual(bajados, ["main.py", "dt_version.py"])
        self.assertEqual(ctx.disco.leer("main.py"), b"viejo\n")
        self.assertEqual(ctx.disco.leer("dt_version.py"), b"vieja\n")
        self.assertFalse(ctx.disco.existe("main.py.nuevo"))
        self.assertFalse(ctx.disco.existe("dt_version.py.nuevo"))
        self.assertFalse(ctx.disco.existe(dt_rutas.ARCHIVO_ENCARGO))
        codigo, _tipo, cuerpo, _r = dt_rutas.atender(ctx, "GET", "/api/estado", {}, b"")
        aviso = json.loads(cuerpo.decode())
        self.assertEqual(aviso["instalacion_error"], "hash")
        self.assertEqual(aviso["instalacion_archivo"], "dt_version.py")
        codigo, _tipo, cuerpo, _r = dt_rutas.atender(ctx, "GET", "/api/estado", {}, b"")
        self.assertEqual(json.loads(cuerpo.decode())["instalacion_error"], "hash")
        codigo, _tipo, cuerpo, _r = dt_rutas.atender(
            ctx, "GET", "/api/actualizacion/instalar", {}, b""
        )
        visto = json.loads(cuerpo.decode())
        self.assertEqual(visto["estado"], "error")
        self.assertEqual(visto["error"], "hash")
        self.assertEqual(visto["archivo"], "dt_version.py")
        self.assertTrue(ctx.disco.existe(dt_rutas.ARCHIVO_FALLO))
        self.assertEqual(
            dt_rutas.cumplir_encargo(ctx.disco, lambda: True, texto, bajar),
            "nada",
        )

    def test_un_encargo_corrupto_no_baja_nada(self):
        ctx = self._ctx()
        ctx.disco.escribir(dt_rutas.ARCHIVO_ENCARGO, b"esto no vale")
        llamadas = []
        accion = dt_rutas.cumplir_encargo(
            ctx.disco,
            lambda: True,
            lambda url: llamadas.append(url),
            lambda *args: llamadas.append(args),
        )
        self.assertEqual(accion, "seguir")
        self.assertEqual(llamadas, [])
        self.assertFalse(ctx.disco.existe(dt_rutas.ARCHIVO_ENCARGO))
        self.assertEqual(ctx.disco.leer("main.py"), b"viejo\n")
        codigo, _tipo, cuerpo, _r = dt_rutas.atender(ctx, "GET", "/api/estado", {}, b"")
        self.assertEqual(json.loads(cuerpo.decode())["instalacion_error"], "encargo")

    def test_un_intento_ya_empezado_no_se_repite(self):
        ctx = self._ctx()
        ctx.disco.escribir(
            dt_rutas.ARCHIVO_ENCARGO,
            b"1\n1.0.5-beta\nmain.py\n",
        )
        ctx.disco.escribir("main.py.nuevo", b"a-medias")
        llamadas = []
        accion = dt_rutas.cumplir_encargo(
            ctx.disco,
            lambda: True,
            lambda url: llamadas.append(url),
            lambda *args: llamadas.append(args),
        )
        self.assertEqual(accion, "seguir")
        self.assertEqual(llamadas, [])
        self.assertFalse(ctx.disco.existe(dt_rutas.ARCHIVO_ENCARGO))
        self.assertFalse(ctx.disco.existe("main.py.nuevo"))
        self.assertEqual(ctx.disco.leer("main.py"), b"viejo\n")
        codigo, _tipo, cuerpo, _r = dt_rutas.atender(ctx, "GET", "/api/estado", {}, b"")
        self.assertEqual(json.loads(cuerpo.decode())["instalacion_error"], "intento")

    def test_el_ciclo_completo_sobrevive_al_reinicio(self):
        class DiscoQueOlvida(soporte.Memoria):
            def __init__(self, iniciales=None):
                soporte.Memoria.__init__(self, iniciales)
                self.firme = dict(self.datos)

            def sync(self):
                self.firme = dict(self.datos)

            def reiniciar(self):
                self.datos = dict(self.firme)

        ctx = self._ctx()
        ctx.disco = DiscoQueOlvida({"main.py": b"viejo\n", "dt_version.py": b"vieja\n"})
        contenido = b"nuevo\n"
        digest = dt_actualizacion._sha256(contenido)
        comidas = []

        def texto(url):
            self.assertIn("/v1.0.5-beta/", url)
            return (digest + "  main.py\n" + digest + "  dt_version.py\n").encode()

        def bajar(nombre, url, _sha):
            self.assertIn("/v1.0.5-beta/", url)
            ctx.disco.escribir(nombre + ".nuevo", contenido)
            ctx.disco.escribir(nombre + ".sha256", digest.encode("ascii"))
            return (True, digest)

        def conectar():
            self.assertGreater(len(comidas), 0)
            return True

        codigo, _tipo, _respuesta, reiniciar = self._pedido(ctx)
        self.assertEqual(codigo, 200)
        self.assertTrue(reiniciar)
        ctx.disco.reiniciar()
        self.assertTrue(ctx.disco.existe(dt_rutas.ARCHIVO_ENCARGO))
        accion = dt_rutas.cumplir_encargo(
            ctx.disco, conectar, texto, bajar, lambda: comidas.append(1)
        )
        self.assertEqual(accion, "reinicio")
        self.assertEqual(ctx.disco.leer("main.py"), contenido)
        self.assertFalse(ctx.disco.existe(dt_rutas.ARCHIVO_ENCARGO))
        self.assertGreaterEqual(len(comidas), 4)

    def test_el_arranque_temprano_va_antes_de_la_web(self):
        import dt_programa as programa

        texto = open(programa.__file__, encoding="utf-8").read()
        cuerpo = texto.split("def _programa(", 1)[1].split("\ndef ", 1)[0]
        llamada = cuerpo.find("_encargo_antes_del_resto")
        self.assertGreater(llamada, 0)
        for nombre in (
            "dt_rutas",
            "dt_ble",
            "dt_pagina",
            "dt_http",
            "dt_exposicion",
            "dt_ordenes",
            "dt_mdns",
            "dt_reles",
        ):
            pos = cuerpo.find("import " + nombre)
            if pos >= 0:
                self.assertLess(llamada, pos, nombre)
        modulo = open(
            os.path.join(os.path.dirname(programa.__file__), "dt_encargo.py"),
            encoding="utf-8",
        ).read()
        for nombre in ("dt_rutas", "dt_ble", "dt_pagina", "dt_http"):
            self.assertNotIn(nombre, modulo)
        self.assertIn("dt_encargo.mpy", dt_actualizacion.ARCHIVOS_DE_ETIQUETA)
        main_txt = open(os.path.join(soporte.FIRMWARE, "main.py"), encoding="utf-8").read()
        self.assertIn("import dt_programa", main_txt)
        self.assertNotIn("import dt_ble", main_txt)
        for nombre in ("_leer_url", "_consultar_url", "_bajar_archivo", "_bajar_texto"):
            trozo = texto.split("def " + nombre + "(", 1)[1].split("\n    def ", 1)[0]
            self.assertIn("_en_github", trozo, nombre)

    def test_el_arranque_temprano_baja_y_alimenta(self):
        import dt_encargo

        class Reloj(object):
            def ticks_ms(self):
                return 0

            def ticks_diff(self, ahora, inicio):
                return 0

            def sleep_ms(self, _ms):
                return None

        class Gc(object):
            def collect(self):
                return None

            def mem_free(self):
                return 180000

            def max_free(self):
                return 90000

        class Sta(object):
            def isconnected(self):
                return True

        disco = soporte.Memoria({"main.py": b"viejo\n"})
        disco.escribir(dt_encargo.ARCHIVO_ENCARGO, b"0\n1.0.5-beta\nmain.py\n")
        contenido = b"nuevo\n"
        digest = dt_actualizacion._sha256(contenido)
        comidas = []
        vistos = []

        def texto(url):
            vistos.append(url)
            return (digest + "  main.py\n").encode()

        def bajar(nombre, url, _sha):
            vistos.append(url)
            disco.escribir(nombre + ".nuevo", contenido)
            disco.escribir(nombre + ".sha256", digest.encode("ascii"))
            return (True, digest)

        def arrancar():
            comidas.append("wifi")
            return {"sta": Sta()}

        accion = dt_encargo.cumplir_al_arranque(
            lambda: comidas.append("perro"),
            Reloj(),
            Gc(),
            disco=disco,
            arrancar=arrancar,
            completar=lambda red: comidas.append("casa"),
            bajar_texto=texto,
            bajar_archivo=bajar,
        )
        self.assertEqual(accion, "reinicio")
        self.assertEqual(disco.leer("main.py"), contenido)
        self.assertFalse(disco.existe(dt_encargo.ARCHIVO_ENCARGO))
        self.assertIn("perro", comidas)
        self.assertIn("wifi", comidas)
        self.assertIn("casa", comidas)
        self.assertTrue(any("SHA256SUMS.txt" in url for url in vistos))
        self.assertTrue(any(url.endswith("/main.py") for url in vistos))

    def test_el_salto_viejo_baja_el_bytecode_y_borra_el_py(self):
        """1.0.5 baja una lista fija, sin dt_programa. El puente lo completa."""
        import re

        import dt_encargo

        viejos = (
            "main.py",
            "dt_version.py",
            "dt_protocolo.py",
            "dt_exposicion.py",
            "dt_reles.py",
            "dt_config.py",
            "dt_archivos.py",
            "dt_actualizacion.py",
            "dt_bajar.py",
            "dt_encargo.py",
            "dt_red.py",
            "dt_mdns.py",
            "dt_ble.py",
            "dt_http.py",
            "dt_ordenes.py",
            "dt_rutas.py",
            "dt_pagina.py",
            "dt_index.html.gz",
            "dt_estilos.css.gz",
            "dt_app.js.gz",
            "SHA256SUMS.txt",
        )
        self.assertNotIn("dt_programa.py", viejos)
        self.assertNotIn("dt_programa.mpy", viejos)
        main_txt = open(os.path.join(soporte.FIRMWARE, "main.py"), encoding="utf-8").read()
        importes = re.findall(r"^import (\w+)", main_txt, re.M)
        self.assertIn("dt_programa", importes)
        self.assertLess(importes.index("dt_encargo"), importes.index("dt_programa"))
        for nombre in importes:
            if nombre == "dt_programa":
                break
            self.assertIn(nombre + ".py", viejos, nombre)
        for nombre in viejos:
            if nombre.endswith(".py") and nombre != "main.py":
                self.assertTrue(os.path.isfile(os.path.join(soporte.FIRMWARE, nombre)), nombre)

        disco = soporte.Memoria()
        for nombre in viejos:
            if nombre == "SHA256SUMS.txt":
                continue
            disco.escribir(nombre, b"puente-" + nombre.encode("ascii"))
        self.assertEqual(dt_encargo.preparar_bytecode(disco, "1.0.6"), "pendiente")
        encargo = disco.leer(dt_encargo.ARCHIVO_ENCARGO).decode("utf-8")
        self.assertIn("dt_programa.mpy", encargo)
        self.assertIn("dt_config.mpy", encargo)
        self.assertNotIn("dt_config.py", encargo)
        self.assertNotIn("dt_programa.py", encargo)
        cuerpos = {}
        lineas = []
        for linea in encargo.splitlines()[2:]:
            cuerpo = b"M" + linea.encode("ascii")
            cuerpos[linea] = cuerpo
            lineas.append(dt_actualizacion._sha256(cuerpo) + "  " + linea)

        def texto(_url):
            return ("\n".join(lineas) + "\n").encode("ascii")

        def bajar(nombre, _url, _sha):
            digest = dt_actualizacion._sha256(cuerpos[nombre])
            disco.escribir(nombre + ".nuevo", cuerpos[nombre])
            disco.escribir(nombre + ".sha256", digest.encode("ascii"))
            return (True, digest)

        accion = dt_encargo.cumplir_encargo(disco, lambda: True, texto, bajar, lambda: None)
        self.assertEqual(accion, "reinicio")
        self.assertEqual(disco.leer("dt_programa.mpy")[:1], b"M")
        self.assertEqual(disco.leer("dt_config.mpy")[:1], b"M")
        self.assertFalse(disco.existe("dt_config.py"))
        self.assertFalse(disco.existe("dt_programa.py"))
        self.assertFalse(disco.existe("dt_encargo.py"))
        self.assertEqual(dt_encargo.preparar_bytecode(disco, "1.0.6"), "nada")

    def test_una_placa_nueva_no_instala_py_y_mpy(self):
        cuerpo = json.dumps({
            "tag_name": "v1.0.6",
            "assets": [
                {"name": "main.py", "browser_download_url": "https://example/main.py"},
                {"name": "dt_config.py", "browser_download_url": "https://example/dt_config.py"},
                {"name": "dt_config.mpy", "browser_download_url": "https://example/dt_config.mpy"},
                {"name": "dt_programa.py", "browser_download_url": "https://example/dt_programa.py"},
                {"name": "dt_programa.mpy", "browser_download_url": "https://example/dt_programa.mpy"},
                {"name": "SHA256SUMS.txt", "browser_download_url": "https://example/SHA256SUMS.txt"},
            ],
        })
        resumen = dt_actualizacion.resumir_publicacion("1.0.4", cuerpo)
        nombres = [item["nombre"] for item in resumen["archivos"]]
        self.assertIn("main.py", nombres)
        self.assertIn("dt_config.mpy", nombres)
        self.assertIn("dt_programa.mpy", nombres)
        self.assertNotIn("dt_config.py", nombres)
        self.assertNotIn("dt_programa.py", nombres)
        import dt_encargo

        self.ctx = soporte.Contexto()
        self.ctx.disco = soporte.Memoria()
        self.ctx.instalar_diferido = True
        codigo, _t, cuerpo_r, reiniciar = dt_rutas.atender(
            self.ctx,
            "POST",
            "/api/actualizacion/instalar",
            {},
            json.dumps({"etiqueta": "1.0.6", "nombres": nombres + ["dt_config.py", "dt_programa.py"]}).encode(),
        )
        self.assertEqual(codigo, 200, cuerpo_r)
        self.assertTrue(reiniciar)
        guardado = self.ctx.disco.leer(dt_encargo.ARCHIVO_ENCARGO).decode("utf-8")
        self.assertNotIn("dt_config.py", guardado)
        self.assertNotIn("dt_programa.py", guardado)
        self.assertIn("dt_config.mpy", guardado)


class DescargaConManifiesto(unittest.TestCase):
    def test_el_manifiesto_trae_tamano_y_sha(self):
        sha = "ab" * 32
        texto = "1.0.6-beta\n1\nmain.py 11 %s\nboot.py 4 %s\n" % (sha, sha)
        ficha = dt_actualizacion.parsear_manifiesto(
            texto, "http://192.168.1.20:8000/MANIFIESTO.txt"
        )
        self.assertEqual(ficha["version"], "1.0.6-beta")
        self.assertTrue(ficha["prueba"])
        self.assertEqual(ficha["tamano"], 11)
        doble = (
            "1.0.6\n0\nmain.py 10 %s\ndt_config.py 200 %s\ndt_config.mpy 40 %s\n"
            "firmware.zip 1000 %s\nSHA256SUMS.txt 20 %s\n"
        ) % (sha, sha, sha, sha, sha)
        justa = dt_actualizacion.parsear_manifiesto(doble, "")
        nombres = [item["nombre"] for item in justa["archivos"]]
        self.assertEqual(nombres, ["main.py", "dt_config.mpy"])
        self.assertEqual(justa["tamano"], 50)
        self.assertEqual(ficha["archivos"][0]["sha256"], sha)
        self.assertEqual(ficha["archivos"][0]["url"], "http://192.168.1.20:8000/main.py")
        self.assertEqual(len(ficha["archivos"]), 1)
        resumen = dt_actualizacion.resumen_de_manifiesto("1.0.4", texto, "", True)
        self.assertTrue(resumen["hay_nueva"])
        self.assertEqual(resumen["tamano"], 11)
        self.assertFalse(
            dt_actualizacion.resumen_de_manifiesto("1.0.4", texto, "", False)["hay_nueva"]
        )

    def test_un_fallo_a_medias_no_toca_la_version_que_anda(self):
        import gc

        ctx = soporte.Contexto()
        ctx.disco = soporte.Memoria({"main.py": b"viejo\n"})
        ctx.instalar_diferido = True
        ctx.version = "1.0.4"
        ctx.ajustes = dt_config.fabrica()
        bueno = b"nuevo-main\n"
        sha = dt_actualizacion._sha256(bueno)
        ctx.ultima_publicacion = {
            "archivos": [
                {
                    "nombre": "main.py",
                    "tamano": len(bueno),
                    "sha256": sha,
                    "url": "https://example/main.py",
                },
                {
                    "nombre": "dt_version.mpy",
                    "tamano": 4,
                    "sha256": "aa",
                    "url": "https://example/dt_version.mpy",
                },
            ]
        }
        muestras = []

        def libre():
            muestras.append(50000 - len(muestras) * 1000)
            return muestras[-1]

        anterior = getattr(gc, "mem_free", None)
        gc.mem_free = libre

        def bajar(nombre, _url, _sha):
            if nombre != "main.py":
                ctx.disco.escribir(nombre + ".nuevo", b"xxxx")
                return (False, "red")
            ctx.disco.escribir(nombre + ".nuevo", bueno)
            ctx.disco.escribir(nombre + ".sha256", sha.encode("ascii"))
            dt_bajar.fijar_avance(lambda n: None)
            return (True, sha)

        ctx.bajar_archivo = bajar
        try:
            codigo, _t, cuerpo, reiniciar = dt_rutas.atender(
                ctx,
                "POST",
                "/api/actualizacion/instalar",
                {},
                b'{"etiqueta":"1.0.5"}',
            )
            self.assertEqual(codigo, 200)
            self.assertFalse(reiniciar)
            self.assertEqual(json.loads(cuerpo.decode())["total"], len(bueno) + 4)
            dt_rutas.ejecutar_descarga_si_toca(ctx)
            self.assertEqual(ctx.disco.leer("main.py"), b"viejo\n")
            self.assertTrue(ctx.disco.existe("main.py.nuevo"))
            _c, _t, cuerpo, _r = dt_rutas.atender(
                ctx, "GET", "/api/actualizacion/instalar", {}, b""
            )
            medio = json.loads(cuerpo.decode())
            self.assertEqual(medio["estado"], "bajando")
            self.assertEqual(medio["hecho"], len(bueno))
            self.assertEqual(medio["total"], len(bueno) + 4)
            dt_rutas.ejecutar_descarga_si_toca(ctx)
            dt_rutas.ejecutar_descarga_si_toca(ctx)
            dt_rutas.ejecutar_descarga_si_toca(ctx)
            self.assertEqual(ctx.disco.leer("main.py"), b"viejo\n")
            self.assertTrue(ctx.disco.existe("main.py.nuevo"))
            self.assertEqual(ctx.instalacion["intentos"], 3)
            _c, _t, cuerpo, _r = dt_rutas.atender(
                ctx, "GET", "/api/actualizacion/instalar", {}, b""
            )
            fallo = json.loads(cuerpo.decode())
            self.assertEqual(fallo["estado"], "error")
            self.assertTrue(muestras)
            self.assertEqual(ctx.instalacion["mem_min"], min(muestras))
        finally:
            if anterior is None:
                del gc.mem_free
            else:
                gc.mem_free = anterior

    def test_al_terminar_deja_la_nota_y_la_pagina_la_ve_una_vez(self):
        ctx = soporte.Contexto()
        ctx.disco = soporte.Memoria({"main.py": b"viejo\n"})
        ctx.instalar_diferido = True
        ctx.version = "1.0.4"
        ctx.ajustes = dt_config.fabrica()
        ctx.ap = self
        ctx.sta = self
        bueno = b"nuevo-main\n"
        sha = dt_actualizacion._sha256(bueno)
        ctx.ultima_publicacion = {
            "archivos": [
                {
                    "nombre": "main.py",
                    "tamano": len(bueno),
                    "sha256": sha,
                    "url": "https://example/main.py",
                }
            ]
        }

        def bajar(nombre, _url, _sha):
            ctx.disco.escribir(nombre + ".nuevo", bueno)
            ctx.disco.escribir(nombre + ".sha256", sha.encode("ascii"))
            return (True, sha)

        ctx.bajar_archivo = bajar
        dt_rutas.atender(
            ctx, "POST", "/api/actualizacion/instalar", {}, b'{"etiqueta":"1.0.5"}'
        )
        dt_rutas.ejecutar_descarga_si_toca(ctx)
        self.assertEqual(ctx.disco.leer("main.py"), bueno)
        self.assertEqual(ctx.disco.leer("actualizado.nota"), b"1.0.4 1.0.5\n")
        _c, _t, cuerpo, reiniciar = dt_rutas.atender(
            ctx, "GET", "/api/actualizacion/instalar", {}, b""
        )
        visto = json.loads(cuerpo.decode())
        self.assertEqual(visto["estado"], "descargada")
        self.assertEqual(visto["hecho"], visto["total"])
        self.assertTrue(reiniciar)
        self.assertTrue(visto["reinicio"])
        ctx.instalando = False
        ctx.version = "1.0.5"
        _c, _t, cuerpo, _r = dt_rutas.atender(ctx, "GET", "/api/estado", {}, b"")
        self.assertEqual(json.loads(cuerpo.decode())["actualizado"], "1.0.5")
        self.assertEqual(json.loads(cuerpo.decode()).get("mdns"), "disparatimer.local")
        _c, _t, cuerpo, _r = dt_rutas.atender(ctx, "GET", "/api/estado", {}, b"")
        self.assertEqual(json.loads(cuerpo.decode())["actualizado"], "1.0.5")
        self.assertTrue(ctx.disco.existe("actualizado.nota"))
        codigo, _t, cuerpo, _r = dt_rutas.atender(
            ctx, "POST", "/api/actualizacion/aceptar", {}, b"{}"
        )
        self.assertEqual(codigo, 200)
        self.assertFalse(ctx.disco.existe("actualizado.nota"))
        _c, _t, cuerpo, _r = dt_rutas.atender(ctx, "GET", "/api/estado", {}, b"")
        self.assertNotIn("actualizado", json.loads(cuerpo.decode()))

    def test_reintentar_vuelve_a_leer_el_manifiesto(self):
        ctx = soporte.Contexto()
        ctx.disco = soporte.Memoria()
        ctx.instalar_diferido = True
        ctx.version = "1.0.4"
        ctx.ajustes = dt_config.fabrica()
        ctx.tiene_internet = lambda: True
        viejo = b"viejo-plan"
        nuevo = b"plan-nuevo\n"
        sha_viejo = "aa" * 32
        sha_nuevo = dt_actualizacion._sha256(nuevo)
        ctx.ultima_publicacion = {
            "hay_nueva": True,
            "version_remota": "1.0.5",
            "archivos": [{
                "nombre": "main.py",
                "tamano": len(viejo),
                "sha256": sha_viejo,
                "url": "https://example/viejo.py",
            }],
        }
        vistas = []

        def consultar(url):
            vistas.append(url)
            texto = "1.0.6\n0\nmain.py %s %s\n" % (len(nuevo), sha_nuevo)
            return {"error": "", "codigo": 200, "cuerpo": texto.encode("utf-8")}

        ctx.consultar_url = consultar
        codigo, _t, cuerpo, _r = dt_rutas.atender(
            ctx,
            "POST",
            "/api/actualizacion/instalar",
            {},
            b'{"etiqueta":"1.0.5","de_nuevo":true}',
        )
        datos = json.loads(cuerpo.decode())
        self.assertEqual(codigo, 200)
        self.assertTrue(datos["ok"])
        self.assertEqual(datos["version"], "1.0.6")
        self.assertEqual(datos["total"], len(nuevo))
        self.assertEqual(vistas, [dt_actualizacion.URL_MANIFIESTO])
        self.assertEqual(ctx.instalacion["archivos"][0]["sha256"], sha_nuevo)

    def test_no_reinstala_la_misma_version_y_el_reintento_sigue(self):
        ctx = soporte.Contexto()
        ctx.disco = soporte.Memoria()
        ctx.instalar_diferido = True
        ctx.version = "1.0.7-beta"
        ctx.ajustes = dt_config.fabrica()
        ctx.ultima_publicacion = {"hay_nueva": False, "version_remota": "1.0.7-beta"}
        codigo, _t, cuerpo, _r = dt_rutas.atender(
            ctx,
            "POST",
            "/api/actualizacion/instalar",
            {},
            b'{"etiqueta":"1.0.7-beta"}',
        )
        self.assertEqual(json.loads(cuerpo.decode())["error"], "sin_nueva")
        self.assertFalse(getattr(ctx, "descarga_pedida", False))

        ctx.version = "1.0.4"
        bueno = b"nuevo-main\n"
        sha = dt_actualizacion._sha256(bueno)
        ctx.ultima_publicacion = {
            "hay_nueva": True,
            "archivos": [
                {
                    "nombre": "main.py",
                    "tamano": len(bueno),
                    "sha256": sha,
                    "url": "https://example/main.py",
                },
                {
                    "nombre": "dt_version.mpy",
                    "tamano": 4,
                    "sha256": "bb" * 32,
                    "url": "https://example/dt_version.mpy",
                },
            ],
        }
        ctx.disco.escribir("main.py.nuevo", bueno)
        ctx.disco.escribir("main.py.sha256", sha.encode("ascii"))
        pedidos = []

        def bajar(nombre, _url, _sha):
            pedidos.append(nombre)
            return (False, "dns")

        ctx.bajar_archivo = bajar
        codigo, _t, cuerpo, _r = dt_rutas.atender(
            ctx, "POST", "/api/actualizacion/instalar", {}, b'{"etiqueta":"1.0.5"}'
        )
        datos = json.loads(cuerpo.decode())
        self.assertEqual(datos["hecho"], len(bueno))
        self.assertEqual(ctx.instalacion["indice"], 1)
        dt_rutas.ejecutar_descarga_si_toca(ctx)
        dt_rutas.ejecutar_descarga_si_toca(ctx)
        dt_rutas.ejecutar_descarga_si_toca(ctx)
        self.assertEqual(pedidos, ["dt_version.mpy", "dt_version.mpy", "dt_version.mpy"])
        self.assertTrue(ctx.disco.existe("main.py.nuevo"))

    def test_reintenta_un_corte_y_no_un_404_ni_un_hash(self):
        ctx = soporte.Contexto()
        for motivo in ("dns", "tiempo", "red", "tls"):
            trabajo = {"indice": 0, "archivos": [], "intentos": 0, "hecho": 0}
            self.assertTrue(dt_rutas._puede_reintentar(ctx, trabajo, motivo))
            self.assertEqual(trabajo["intentos"], 1)
        trabajo = {"indice": 0, "archivos": [], "intentos": 2, "hecho": 0}
        self.assertFalse(dt_rutas._puede_reintentar(ctx, trabajo, "dns"))
        self.assertFalse(dt_rutas._puede_reintentar(ctx, {"intentos": 0}, "http"))
        self.assertFalse(dt_rutas._puede_reintentar(ctx, {"intentos": 0}, "hash"))

        def vacio():
            return b""

        try:
            dt_bajar._leer_cabeza(vacio, None)
        except dt_actualizacion.FalloHttps as error:
            self.assertEqual(error.error, "red")
            self.assertEqual(error.detalle, "cabecera")
        else:
            self.fail("un corte de cabecera tiene que fallar")
        self.assertTrue(
            dt_rutas._puede_reintentar(
                ctx, {"indice": 0, "archivos": [], "intentos": 0}, "red"
            )
        )

        ctx.disco = soporte.Memoria()
        ctx.instalar_diferido = True
        ctx.version = "1.0.4"
        ctx.ajustes = dt_config.fabrica()
        ctx.ultima_publicacion = {
            "hay_nueva": True,
            "archivos": [{
                "nombre": "main.py",
                "tamano": 4,
                "sha256": "cc" * 32,
                "url": "https://example/main.py",
            }],
        }
        ctx.bajar_archivo = lambda *_a: (False, "http")
        dt_rutas.atender(
            ctx, "POST", "/api/actualizacion/instalar", {}, b'{"etiqueta":"1.0.8"}'
        )
        dt_rutas.ejecutar_descarga_si_toca(ctx)
        self.assertEqual(ctx.instalacion["fase"], "error")
        self.assertEqual(ctx.instalacion["error"], "http")
        self.assertEqual(int(ctx.instalacion.get("intentos") or 0), 0)

    def ifconfig(self):
        return ("192.168.4.1", "", "", "")

    def isconnected(self):
        return False


if __name__ == "__main__":
    unittest.main()
