# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE.

import os
import json
import unittest

import soporte

import boot
import dt_actualizacion
import dt_config
import dt_exposicion
import dt_reles
import dt_version


class Pines(unittest.TestCase):
    def test_arranque_seguro_e_intercambio(self):
        class Pin(object):
            OUT = 1

            def __init__(self, numero, modo):
                self.numero = numero
                self.v = 0

            def on(self):
                self.v = 1

            def off(self):
                self.v = 0

            def toggle(self):
                self.v ^= 1

            def value(self):
                return self.v

        reles = dt_reles.Reles(Pin)
        self.assertEqual(reles.ampliadora.numero, 16)
        self.assertEqual(reles.seguridad.numero, 17)
        self.assertEqual(reles.ampliadora.value(), 0)
        self.assertEqual(reles.seguridad.value(), 1)
        reles.intercambiar()
        self.assertEqual(reles.ampliadora.value(), 1)
        self.assertEqual(reles.seguridad.value(), 0)
        reles.apagar_ampliadora()
        self.assertEqual(reles.ampliadora.value(), 0)

    def test_no_se_usan_gp4_ni_gp5(self):
        for nombre in os.listdir(soporte.FIRMWARE):
            if not nombre.endswith(".py"):
                continue
            ruta = os.path.join(soporte.FIRMWARE, nombre)
            texto = open(ruta, encoding="utf-8").read()
            self.assertNotIn("Pin(4", texto, nombre)
            self.assertNotIn("Pin(5", texto, nombre)
            self.assertNotIn("Pin(PIN_I2C", texto, nombre)


class Configuracion(unittest.TestCase):
    def test_fabrica_es_la_de_las_unidades_vendidas(self):
        datos = dt_config.fabrica()
        self.assertEqual(datos["nombre_red"], "DT-DISPARATIMER")
        self.assertEqual(datos["clave_red"], "DISPARAFILM")
        self.assertEqual(datos["ajuste_ms"], 0)
        self.assertFalse(datos["wifi_casa_activo"])
        self.assertFalse(datos["versiones_prueba"])

    def test_archivo_ausente_o_roto(self):
        disco = soporte.Memoria()
        self.assertEqual(dt_config.cargar(disco)["nombre_red"], "DT-DISPARATIMER")
        disco.escribir("config.json", b"{roto")
        self.assertEqual(dt_config.cargar(disco)["clave_red"], "DISPARAFILM")

    def test_guardar_calibracion_no_borra_la_clave(self):
        anterior = dt_config.fabrica()
        ok, nuevo = dt_config.validar(
            {
                "nombre_red": "CUARTO-2",
                "clave_red": "",
                "wifi_casa_activo": False,
                "wifi_casa_nombre": "",
                "wifi_casa_clave": "",
                "ajuste_ms": "40",
            },
            anterior,
        )
        self.assertTrue(ok)
        self.assertEqual(nuevo["clave_red"], "DISPARAFILM")
        self.assertEqual(nuevo["ajuste_ms"], 40)
        self.assertTrue(dt_config.cambia_la_red(anterior, dict(nuevo, nombre_red="OTRA")))
        disco = soporte.Memoria()
        dt_config.guardar(disco, nuevo)
        self.assertEqual(dt_config.cargar(disco)["ajuste_ms"], 40)
        ok, conservado = dt_config.validar(
            {
                "nombre_red": "CUARTO-2",
                "clave_red": "",
                "wifi_casa_activo": False,
                "wifi_casa_nombre": "",
                "wifi_casa_clave": "",
            },
            nuevo,
        )
        self.assertTrue(ok)
        self.assertEqual(conservado["ajuste_ms"], 40)

    def test_rechazos(self):
        base = dt_config.fabrica()
        ok, motivo = dt_config.validar(dict(base, clave_red="corta"), base)
        self.assertFalse(ok)
        self.assertEqual(motivo, "clave_red")
        ok, motivo = dt_config.validar(dict(base, ajuste_ms=9000), base)
        self.assertEqual(motivo, "ajuste")
        ok, nuevo = dt_config.validar(
            dict(base, wifi_casa_nombre="", wifi_casa_clave=""),
            base,
        )
        self.assertTrue(ok, nuevo)
        self.assertFalse(nuevo["wifi_casa_activo"])
        ok, nuevo = dt_config.validar(
            {
                "nombre_red": "DISPARATIMER",
                "clave_red": "",
                "wifi_casa_activo": True,
                "wifi_casa_nombre": "  Casa  ",
                "wifi_casa_clave": "a!b@c#12",
                "ajuste_ms": 0,
            },
            base,
        )
        self.assertTrue(ok, nuevo)
        self.assertEqual(nuevo["wifi_casa_nombre"], "Casa")
        self.assertEqual(nuevo["wifi_casa_clave"], "a!b@c#12")
        ok, seguido = dt_config.validar(
            {"wifi_casa_nombre": "Casa", "wifi_casa_clave": ""},
            nuevo,
        )
        self.assertTrue(ok, seguido)
        self.assertEqual(seguido["wifi_casa_clave"], "a!b@c#12")

    def test_nombre_del_aparato(self):
        self.assertEqual(dt_config.filtrar_nombre("Mi cuarto!"), "Mi-cuarto")
        self.assertEqual(dt_config.filtrar_nombre("DisparaTimer-1A2B"), "DisparaTimer-1A2B")
        self.assertEqual(len(dt_config.filtrar_nombre("A" * 30)), 20)
        base = dt_config.fabrica()
        ok, nuevo = dt_config.validar({"nombre": "Cuarto 2"}, base)
        self.assertTrue(ok)
        self.assertEqual(nuevo["nombre"], "Cuarto-2")
        self.assertEqual(nuevo["nombre_red"], "DT-Cuarto-2")
        self.assertTrue(dt_config.cambia_la_red(base, nuevo))
        self.assertEqual(dt_config.ssid_de("", "5A04"), "DT-DISPARATIMER")
        self.assertEqual(dt_config.ssid_de("Cuarto-2", "5A04"), "DT-Cuarto-2")
        self.assertEqual(dt_config.ssid_de("5A03"), "DT-5A03")
        disco_auto = soporte.Memoria()
        crudo_auto = b'{"nombre_red":"DT-5A03","clave_red":"DISPARAFILM","nombre":"","ajuste_ms":0}'
        disco_auto.escribir("config.json", crudo_auto)
        cargado_auto = dt_config.cargar(disco_auto)
        self.assertEqual(cargado_auto["nombre_red"], "DT-5A03")
        self.assertEqual(cargado_auto["nombre"], "")
        self.assertEqual(disco_auto.leer("config.json"), crudo_auto)
        disco_propio = soporte.Memoria()
        disco_propio.escribir(
            "config.json",
            b'{"nombre_red":"DT-Cuarto","clave_red":"DISPARAFILM","nombre":"Cuarto","ajuste_ms":0}',
        )
        self.assertEqual(dt_config.cargar(disco_propio)["nombre_red"], "DT-Cuarto")
        # El config real de la placa: las 4 cifras iban en "nombre" y no hay nombre_propio.
        disco_placa = soporte.Memoria()
        disco_placa.escribir(
            "config.json",
            b'{"nombre_red": "DT-5A03", "clave_red": "DISPARAFILM", "wifi_casa_activo": true, "wifi_casa_nombre": "Casa", "wifi_casa_clave": "clave-casa", "ajuste_ms": 0, "nombre": "5A03", "versiones_prueba": true}',
        )
        cargado_placa = dt_config.cargar(disco_placa)
        self.assertEqual(cargado_placa["nombre_red"], "DT-5A03")
        self.assertEqual(cargado_placa["nombre"], "5A03")
        self.assertEqual(cargado_placa["clave_red"], "DISPARAFILM")
        self.assertTrue(cargado_placa["wifi_casa_activo"])
        self.assertEqual(cargado_placa["wifi_casa_nombre"], "Casa")
        self.assertEqual(cargado_placa["wifi_casa_clave"], "clave-casa")
        self.assertTrue(cargado_placa["versiones_prueba"])
        ok, motivo = dt_config.validar({"nombre": "!!!"}, base)
        self.assertFalse(ok)
        self.assertEqual(motivo, "nombre")
        # Un config antiguo, sin el campo nombre, sigue cargando.
        disco = soporte.Memoria()
        disco.escribir("config.json", b'{"nombre_red":"DISPARATIMER","clave_red":"DISPARAFILM","wifi_casa_activo":false,"wifi_casa_nombre":"","wifi_casa_clave":"","ajuste_ms":0}')
        antiguo = dt_config.cargar(disco)
        self.assertEqual(antiguo["nombre"], "")
        self.assertEqual(antiguo["nombre_red"], "DISPARATIMER")
        # La clave vieja de fábrica no se cambia sola.
        disco_clave = soporte.Memoria()
        disco_clave.escribir(
            "config.json",
            b'{"nombre_red":"DT-Cuarto","clave_red":"DISPARATIMER","nombre":"Cuarto","ajuste_ms":0}',
        )
        self.assertEqual(dt_config.cargar(disco_clave)["clave_red"], "DISPARATIMER")

    def test_la_actualizacion_no_cambia_el_nombre(self):
        import dt_red

        crudo = (
            b'{"nombre_red": "DT-5A03", "clave_red": "DISPARATIMER", '
            b'"wifi_casa_activo": true, "wifi_casa_nombre": "Casa", '
            b'"wifi_casa_clave": "clave-casa", "ajuste_ms": 12, '
            b'"nombre": "5A03", "versiones_prueba": true}'
        )
        disco = soporte.Memoria()
        disco.escribir("config.json", crudo)
        ajustes = dt_config.cargar(disco)
        self.assertEqual(ajustes["nombre_red"], "DT-5A03")
        self.assertEqual(ajustes["clave_red"], "DISPARATIMER")
        self.assertEqual(ajustes["wifi_casa_clave"], "clave-casa")
        self.assertEqual(disco.leer("config.json"), crudo)
        ok, solo_clave = dt_config.validar({"clave_red": ""}, ajustes)
        self.assertTrue(ok)
        self.assertEqual(solo_clave["nombre_red"], "DT-5A03")
        self.assertEqual(solo_clave["clave_red"], "DISPARATIMER")
        self.assertFalse(dt_config.cambia_la_red(ajustes, solo_clave))
        ok, mismo = dt_config.validar({"nombre": "5A03"}, ajustes)
        self.assertTrue(ok)
        self.assertEqual(mismo["nombre_red"], "DT-5A03")
        ok, fabrica = dt_config.validar({"nombre": ""}, ajustes)
        self.assertTrue(ok)
        self.assertEqual(fabrica["nombre_red"], "DT-DISPARATIMER")

        class Wlan(object):
            def __init__(self, modo):
                self.modo = modo
                self.activo = False
                self.kwargs = None

            def active(self, valor=None):
                if valor is None:
                    return self.activo
                self.activo = bool(valor)

            def config(self, *args, **kwargs):
                if args and not kwargs and args[0] == "mac":
                    return b"\x28\xcd\xc1\x00\x5a\x03"
                self.kwargs = dict(self.kwargs or {})
                self.kwargs.update(kwargs)

            def connect(self, *_args):
                return None

            def disconnect(self):
                return None

            def isconnected(self):
                return False

        class Fabrica(object):
            AP_IF = 1
            STA_IF = 0

            def __init__(self):
                self.creados = []

            def __call__(self, modo):
                wlan = Wlan(modo)
                self.creados.append(wlan)
                return wlan

        class Reloj(object):
            def ahora(self):
                return 0

            def transcurrido(self, inicio):
                return 0

        antes = ajustes["nombre_red"]
        fabrica_wlan = Fabrica()
        dt_red.arrancar(ajustes, Reloj(), lambda _ms: None, lambda: None, fabrica_wlan)
        ap = [item for item in fabrica_wlan.creados if item.modo == 1][-1]
        self.assertEqual(ap.kwargs["essid"], "DT-5A03")
        self.assertEqual(ajustes["nombre_red"], "DT-5A03")
        self.assertEqual(ajustes["clave_red"], "DISPARATIMER")
        self.assertEqual(ajustes["wifi_casa_clave"], "clave-casa")
        self.assertFalse(dt_config.hay_que_guardar_nombre(antes, ajustes))
        self.assertEqual(disco.leer("config.json"), crudo)

        fresco = dt_config.cargar(soporte.Memoria())
        self.assertEqual(fresco["nombre_red"], "DT-DISPARATIMER")
        self.assertFalse(dt_config.hay_que_guardar_nombre(fresco["nombre_red"], fresco))

        disco_viejo = soporte.Memoria()
        disco_viejo.escribir(
            "config.json",
            b'{"clave_red":"DISPARAFILM","wifi_casa_nombre":"Casa","wifi_casa_clave":"clave-casa","ajuste_ms":0}',
        )
        sin_nombre = dt_config.cargar(disco_viejo)
        self.assertTrue(sin_nombre.get("_nombre_por_mac"))
        antes_vacio = sin_nombre["nombre_red"]
        dt_red.arrancar(sin_nombre, Reloj(), lambda _ms: None, lambda: None, Fabrica())
        self.assertEqual(sin_nombre["nombre_red"], "DT-5A03")
        self.assertTrue(dt_config.hay_que_guardar_nombre(antes_vacio, sin_nombre))
        guardado = dt_config.para_disco(sin_nombre)
        self.assertNotIn("_nombre_por_mac", guardado)
        self.assertEqual(guardado["nombre_red"], "DT-5A03")
        self.assertEqual(guardado["clave_red"], "DISPARAFILM")
        self.assertEqual(guardado["wifi_casa_clave"], "clave-casa")

    def test_versiones_de_prueba_no_reinician_la_red(self):
        base = dt_config.fabrica()
        self.assertFalse(base["versiones_prueba"])
        ok, nuevo = dt_config.validar({"versiones_prueba": True}, base)
        self.assertTrue(ok)
        self.assertTrue(nuevo["versiones_prueba"])
        self.assertFalse(dt_config.cambia_la_red(base, nuevo))
        vista = dt_config.vista_publica(nuevo)
        self.assertTrue(vista["versiones_prueba"])

    def test_la_vista_no_lleva_claves(self):
        vista = dt_config.vista_publica(dt_config.fabrica())
        self.assertNotIn("clave_red", vista)
        self.assertNotIn("wifi_casa_clave", vista)


class Actualizacion(unittest.TestCase):
    def test_notas_y_versiones_de_prueba(self):
        cuerpo = (
            "## Español\n"
            "- Una mejora\n"
            "\n"
            "## English\n"
            "- One improvement\n"
        )
        notas = dt_actualizacion.partir_notas(cuerpo)
        self.assertEqual(notas["es"], "- Una mejora")
        self.assertEqual(notas["en"], "- One improvement")
        mismo = dt_actualizacion.partir_notas("texto suelto")
        self.assertEqual(mismo["es"], "texto suelto")
        self.assertEqual(mismo["en"], "texto suelto")
        lista = [
            {"tag_name": "v1.0.2", "prerelease": False, "draft": False, "body": "", "assets": []},
            {
                "tag_name": "v1.1.0",
                "prerelease": True,
                "draft": False,
                "body": cuerpo,
                "assets": [{"name": "main.py", "browser_download_url": "https://x/main.py"}],
            },
        ]
        con_prueba = dt_actualizacion.resumir_publicacion("1.0.2", json.dumps(lista), True)
        self.assertTrue(con_prueba["hay_nueva"])
        self.assertEqual(con_prueba["version_remota"], "1.1.0")
        self.assertTrue(con_prueba["prueba"])
        self.assertEqual(con_prueba["notas_es"], "- Una mejora")
        self.assertEqual(con_prueba["notas_en"], "- One improvement")
        sin_prueba = dt_actualizacion.resumir_publicacion("1.0.2", json.dumps(lista), False)
        self.assertFalse(sin_prueba["hay_nueva"])
        self.assertEqual(sin_prueba["version_remota"], "1.0.2")
        self.assertFalse(sin_prueba["prueba"])
        no_baja = dt_actualizacion.resumir_publicacion("1.1.0", json.dumps({
            "tag_name": "v1.0.2",
            "prerelease": False,
            "assets": [],
        }))
        self.assertFalse(no_baja["hay_nueva"])

    def test_la_beta_va_antes_que_la_estable_del_mismo_numero(self):
        orden = dt_actualizacion.version_a_numeros
        self.assertLess(orden("1.0.5-beta"), orden("1.0.5"))
        self.assertLess(orden("1.0.5"), orden("1.0.6-beta"))
        self.assertLess(orden("1.0.5-beta.1"), orden("1.0.5-beta.2"))
        self.assertLess(orden("v1.0.5-beta"), orden("1.0.5"))
        sha = "ab" * 32
        estable = "1.0.5\n0\nmain.py 4 %s\n" % sha
        misma_beta = "1.0.5-beta\n1\nmain.py 4 %s\n" % sha
        beta_nueva = "1.0.6-beta\n1\nmain.py 4 %s\n" % sha
        beta_vieja = "1.0.4-beta\n1\nmain.py 4 %s\n" % sha
        sube = dt_actualizacion.resumen_de_manifiesto("1.0.5-beta", estable, "", False)
        self.assertTrue(sube["hay_nueva"])
        self.assertEqual(sube["version_remota"], "1.0.5")
        no_baja_a_beta = dt_actualizacion.resumen_de_manifiesto("1.0.5", misma_beta, "", True)
        self.assertFalse(no_baja_a_beta["hay_nueva"])
        vieja = dt_actualizacion.resumen_de_manifiesto("1.0.5", beta_vieja, "", True)
        self.assertFalse(vieja["hay_nueva"])
        apagada = dt_actualizacion.resumen_de_manifiesto("1.0.4", beta_nueva, "", False)
        self.assertFalse(apagada["hay_nueva"])
        encendida = dt_actualizacion.resumen_de_manifiesto("1.0.4", beta_nueva, "", True)
        self.assertTrue(encendida["hay_nueva"])

    def test_la_2_0_0_actualiza_una_placa_1_0_8(self):
        orden = dt_actualizacion.version_a_numeros
        self.assertLess(orden("1.0.8"), orden("2.0.0"))
        sha = "ab" * 32
        manifiesto = "2.0.0\n0\nmain.py 4 %s\n" % sha
        sube = dt_actualizacion.resumen_de_manifiesto("1.0.8", manifiesto, "", False)
        self.assertTrue(sube["hay_nueva"])
        self.assertEqual(sube["version_remota"], "2.0.0")
        self.assertLess(orden("2.0.0"), orden("2.0.1"))
        self.assertLess(orden("2.0.1"), orden("2.0.2"))
        self.assertLess(orden("2.0.2"), orden("2.0.3-beta"))
        self.assertLess(orden("2.0.3-beta"), orden("2.0.3"))
        self.assertLess(orden("2.0.3-beta"), orden("2.0.4-beta"))
        self.assertLess(orden("2.0.4-beta"), orden("2.0.4"))
        self.assertLess(orden("2.0.4"), orden("2.0.5-beta"))
        self.assertLess(orden("2.0.5-beta"), orden("2.0.5"))

    def test_hash_tamano_y_nombre(self):
        disco = soporte.Memoria({"main.py": b"print(1)\n"})
        ok, motivo = dt_actualizacion.guardar_temporal(disco, "../main.py", b"print(2)\n")
        self.assertFalse(ok)
        self.assertEqual(motivo, "nombre")
        ok, motivo = dt_actualizacion.guardar_temporal(disco, "boot.py", b"print(2)\n")
        self.assertEqual(motivo, "nombre")
        ok, motivo = dt_actualizacion.guardar_temporal(
            disco, "main.py", b"print(2)\n", "deadbeef"
        )
        self.assertEqual(motivo, "hash")
        self.assertEqual(disco.leer("main.py"), b"print(1)\n")
        ok, digest = dt_actualizacion.guardar_temporal(
            disco, "main.py", b"print(2)\n", None, len(b"print(2)\n")
        )
        self.assertTrue(ok)
        self.assertEqual(len(digest), 64)

    def test_cambio_y_vuelta_atras(self):
        disco = soporte.Memoria({"main.py": b"viejo\n", "dt_version.py": b"v=1\n"})
        self.assertTrue(dt_actualizacion.guardar_temporal(disco, "main.py", b"nuevo\n")[0])
        self.assertTrue(
            dt_actualizacion.guardar_temporal(disco, "dt_version.py", b"v=2\n")[0]
        )
        ok, motivo = dt_actualizacion.aplicar(disco)
        self.assertTrue(ok, motivo)
        self.assertEqual(disco.leer("main.py"), b"nuevo\n")
        self.assertEqual(disco.leer("main.py.copia"), b"viejo\n")
        self.assertTrue(disco.existe(boot.ARCHIVO_PENDIENTE))
        self.assertEqual(boot.revisar_actualizacion(disco), "seguir")
        self.assertEqual(boot.revisar_actualizacion(disco), "seguir")
        self.assertEqual(boot.revisar_actualizacion(disco), "reiniciar")
        self.assertEqual(disco.leer("main.py"), b"viejo\n")
        self.assertEqual(disco.leer("dt_version.py"), b"v=1\n")
        self.assertFalse(disco.existe(boot.ARCHIVO_PENDIENTE))

    def test_corte_a_medias_restaura_enseguida(self):
        disco = soporte.Memoria({"main.py": b"viejo\n"})
        dt_actualizacion.guardar_temporal(disco, "main.py", b"nuevo\n")
        dt_actualizacion.aplicar(disco)
        del disco.datos["main.py"]
        self.assertEqual(boot.revisar_actualizacion(disco), "reiniciar")
        self.assertEqual(disco.leer("main.py"), b"viejo\n")

    def test_copia_suelta_sin_nota_se_recupera(self):
        disco = soporte.Memoria({"dt_version.py.copia": b"v=1\n"})
        self.assertEqual(boot.revisar_actualizacion(disco), "reiniciar")
        self.assertEqual(disco.leer("dt_version.py"), b"v=1\n")

    def test_confirmar_borra_la_nota(self):
        disco = soporte.Memoria({"main.py": b"viejo\n"})
        dt_actualizacion.guardar_temporal(disco, "main.py", b"nuevo\n")
        dt_actualizacion.aplicar(disco)
        dt_actualizacion.confirmar_arranque(disco)
        self.assertEqual(boot.revisar_actualizacion(disco), "seguir")
        self.assertEqual(disco.leer("main.py"), b"nuevo\n")

    def test_el_mpy_borra_el_py_viejo(self):
        disco = soporte.Memoria({
            "dt_version.py": b"viejo\n",
            "dt_version.py.copia": b"mas\n",
        })
        self.assertTrue(dt_actualizacion.nombre_permitido("dt_version.mpy"))
        self.assertFalse(dt_actualizacion.nombre_permitido("boot.mpy"))
        self.assertFalse(dt_actualizacion.nombre_permitido("main.mpy"))
        self.assertTrue(dt_actualizacion.guardar_temporal(disco, "dt_version.mpy", b"Mnuevo")[0])
        ok, motivo = dt_actualizacion.aplicar(disco)
        self.assertTrue(ok, motivo)
        self.assertEqual(disco.leer("dt_version.mpy"), b"Mnuevo")
        self.assertFalse(disco.existe("dt_version.py"))
        self.assertFalse(disco.existe("dt_version.py.copia"))

    def test_anunciar_memoria_escribe_libre_y_bloque(self):
        import gc
        import io
        from contextlib import redirect_stdout

        gc.mem_free = lambda: 120000
        gc.max_free = lambda: 80000
        try:
            salida = io.StringIO()
            with redirect_stdout(salida):
                libre, bloque = dt_actualizacion.anunciar_memoria("Arranque: memoria")
            self.assertEqual(libre, 120000)
            self.assertEqual(bloque, 80000)
            self.assertIn("Arranque: memoria 120000 bloque 80000", salida.getvalue())
        finally:
            del gc.mem_free
            del gc.max_free

    def test_mismos_nombres_que_boot(self):
        self.assertEqual(dt_actualizacion.ARCHIVO_PENDIENTE, boot.ARCHIVO_PENDIENTE)
        self.assertEqual(dt_actualizacion.ARCHIVO_INTENTOS, boot.ARCHIVO_INTENTOS)
        self.assertEqual(dt_actualizacion.UMBRAL_INTENTOS, boot.UMBRAL_INTENTOS)
        texto = open(os.path.join(soporte.FIRMWARE, "boot.py"), encoding="utf-8").read()
        self.assertNotIn("import dt_", texto)


class Fabrica(unittest.TestCase):
    def test_puente(self):
        lecturas = [0, 0, 0]

        def leer():
            return lecturas.pop(0)

        self.assertTrue(boot.puente_fabrica(leer, lambda ms: None))
        self.assertFalse(boot.puente_fabrica(lambda: 1, lambda ms: None))
        sueltas = [0, 1]

        def leer_suelta():
            return sueltas.pop(0)

        self.assertFalse(boot.puente_fabrica(leer_suelta, lambda ms: None))


class PaisWifi(unittest.TestCase):
    def test_el_pais_va_antes_de_la_primera_wlan(self):
        class Modulo(object):
            def __init__(self):
                self.orden = []
                self.STA_IF = 0
                self.AP_IF = 1

            def country(self, codigo):
                self.orden.append(("pais", codigo))

            def WLAN(self, modo):
                self.orden.append(("wlan", modo))
                return self

            def active(self, valor=None):
                return False

        modulo = Modulo()
        boot.fijar_pais(rp2=modulo, network=modulo)
        self.assertIn(("pais", "XX"), modulo.orden)
        self.assertIn(("wlan", 0), modulo.orden)
        self.assertLess(modulo.orden.index(("pais", "XX")), modulo.orden.index(("wlan", 0)))


class Chip(unittest.TestCase):
    def test_deteccion(self):
        self.assertEqual(
            dt_version.detectar_chip("Raspberry Pi Pico W with RP2040"), "rp2040"
        )
        self.assertEqual(
            dt_version.detectar_chip("Raspberry Pi Pico 2 W with RP2350"), "rp2350"
        )
        self.assertEqual(dt_version.detectar_chip("otra"), "desconocido")


class Decimas(unittest.TestCase):
    def test_tiempos_que_no_son_exactos_en_binario(self):
        reloj = soporte.RelojManual()
        reles = soporte.RelesFalsos()
        exp = dt_exposicion.Exposicion(reloj, reles, 0)
        ok, _motivo, milis = exp.iniciar(0.1)
        self.assertTrue(ok)
        self.assertEqual(milis, 100)
        ok, _motivo, milis = dt_exposicion.Exposicion(
            soporte.RelojManual(), soporte.RelesFalsos(), 0
        ).iniciar(0.3)
        self.assertEqual(milis, 300)


if __name__ == "__main__":
    unittest.main()
