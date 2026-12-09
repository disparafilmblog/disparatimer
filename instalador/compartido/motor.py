# DisparaTimer — pasos del instalador compartido, sin ventana.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Hace la instalación de principio a fin y avisa a la ventana de cada paso.

1. Espera a la Pico: disco BOOTSEL (RPI-RP2 / RP2350) o puerto serie con
   MicroPython (si ya lo tiene, se salta el sistema).
2. Sistema: descarga el MicroPython estable más nuevo de esa placa
   (1.29.0 solo si no hay internet) y lo copia al disco.
3. Espera a que aparezca el puerto serie de MicroPython.
4. Programa: descarga la última publicación, la comprueba y la copia.
5. Listo.
"""

import hashlib
import os
import sys
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
INSTALADOR = os.path.dirname(AQUI)
if INSTALADOR not in sys.path:
    sys.path.insert(0, INSTALADOR)

import conexion  # noqa: E402
import copiar  # noqa: E402
import decision  # noqa: E402
import placas  # noqa: E402

import descargas  # noqa: E402
import equipo  # noqa: E402
from serie import Serie, SinPermiso  # noqa: E402

PASOS = ("conectar", "sistema", "programa", "listo")

ESPERA_REINICIO_UF2_S = 60
ESPERA_PUERTO_S = 60
ESPERA_PUERTO_CORTE_S = 25
REINTENTOS_CORTE = 6
SONDEO_CADA_S = 3
INTERVALO_S = 0.5


class Cancelado(Exception):
    pass


def _motivo_internet(error):
    """certificado si falló el SSL; si no, es la red."""
    bajo = str(error).lower()
    if "certificate" in bajo or "ssl" in bajo:
        return "certificado"
    return "red"


class ErrorInstalacion(Exception):
    """Error con una clave de texto para la ventana (textos.py)."""

    def __init__(self, clave, **datos):
        Exception.__init__(self, clave)
        self.clave = clave
        self.datos = datos


class EquipoReal(object):
    """Acceso real a discos, puertos y red. Las pruebas lo sustituyen."""

    def discos_bootsel(self):
        return equipo.discos_bootsel()

    def puertos_serie(self):
        return [p.ruta for p in equipo.puertos_serie()]

    def abrir_serie(self, ruta):
        return Serie(ruta)

    def micropython(self, clave, cache, progreso=None):
        return descargas.micropython(clave, cache, progreso)

    def version_micropython(self, clave):
        return descargas.version_estable(clave)

    def firmware_publicado(self, cache, progreso=None):
        return descargas.firmware_publicado(cache, progreso)

    def cache(self):
        return equipo.carpeta_cache()


class Motor(object):
    def __init__(self, avisar, hardware=None, reloj=None, dormir=None):
        self.avisar = avisar
        self.hw = hardware or EquipoReal()
        self.reloj = reloj or time.time
        self.dormir = dormir or time.sleep
        self.cancelar = threading.Event()
        self._eleccion = None
        self._eleccion_lista = threading.Event()
        self.eleccion_fija = None
        self.version = ""
        self.anterior = ""
        self.red = ""
        self.clave = ""
        self.placa = None
        self._versiones_mp = {}

    # ------------------------------------------------------------ avisos
    def _comprobar_cancelado(self):
        if self.cancelar.is_set():
            raise Cancelado()

    def _pausa(self, segundos):
        fin = self.reloj() + segundos
        while self.reloj() < fin:
            self._comprobar_cancelado()
            self.dormir(min(0.1, max(0.0, fin - self.reloj())))

    def elegir(self, valor):
        """La ventana responde a «Reinstalar igualmente»."""
        self._eleccion = valor
        self._eleccion_lista.set()

    def pantalla(self, nombre, paso, clave, progreso=None, placa=None, **datos):
        self.avisar({
            "tipo": "pantalla",
            "pantalla": nombre,
            "paso": paso,
            "clave": clave,
            "progreso": progreso,
            "placa": placa if placa is not None else self.placa,
            "datos": datos,
        })

    # ---------------------------------------------------------- principal
    def ejecutar(self):
        try:
            self.pantalla("instrucciones", 0, "estado_esperando")
            modo, dato = self._esperar_pico()
            if modo == "bootsel":
                puerto = self._instalar_sistema(dato)
            else:
                puerto = dato
            if self._instalar_programa(puerto) != "ya":
                datos = {"version": self.version, "red": self.red, "clave_wifi": self.clave}
                if self.anterior:
                    datos["anterior"] = self.anterior
                self.pantalla("exito", 3, "exito_titulo", **datos)
            return True
        except Cancelado:
            return False
        except ErrorInstalacion as error:
            self.avisar({
                "tipo": "error",
                "pantalla": "error",
                "clave": error.clave,
                "datos": error.datos,
            })
            return False
        except SinPermiso:
            self.avisar({"tipo": "error", "pantalla": "error", "clave": "error_permiso", "datos": {}})
            return False
        except Exception as error:  # cualquier fallo imprevisto, con mensaje claro
            self.avisar({
                "tipo": "error",
                "pantalla": "error",
                "clave": "error_sin_respuesta",
                "datos": {},
                "detalle": repr(error),
            })
            return False

    # ------------------------------------------------------ 1. esperar Pico
    def _esperar_pico(self):
        ultimo_sondeo = {}
        while True:
            self._comprobar_cancelado()
            discos = self.hw.discos_bootsel()
            puertos = self.hw.puertos_serie()
            if len(discos) > 1:
                raise ErrorInstalacion("error_varias")
            if len(discos) == 1:
                self.avisar_bootsel = False
                clave, ruta, _info = discos[0]
                self.placa = clave
                return "bootsel", ruta
            buenos = []
            for puerto in puertos:
                ahora = self.reloj()
                previo = ultimo_sondeo.get(puerto)
                if previo is not None and ahora - previo[0] < SONDEO_CADA_S:
                    texto = previo[1]
                else:
                    texto = self._sondear(puerto)
                    ultimo_sondeo[puerto] = (ahora, texto)
                if texto and "MP|" in texto:
                    buenos.append((puerto, texto))
            for viejo in list(ultimo_sondeo):
                if viejo not in puertos:
                    del ultimo_sondeo[viejo]
            if len(buenos) > 1:
                raise ErrorInstalacion("error_varias")
            if len(buenos) == 1:
                puerto, texto = buenos[0]
                datos = decision.interpretar_sonda(texto)
                version_mp = datos.get("MP") or datos.get("RELEASE") or ""
                self.placa = _placa_de_maquina(datos.get("MAQUINA", ""))
                if not self._micropython_al_dia(version_mp):
                    # Sistema demasiado viejo: se pide el botón BOOTSEL.
                    self.avisar_bootsel = True
                    self.pantalla(
                        "instrucciones", 0, "estado_sistema_viejo",
                        version=version_mp or "?",
                    )
                    self._pausa(INTERVALO_S)
                    continue
                self.avisar_bootsel = False
                self.pantalla(
                    "progreso", 2, "detectada_sistema" if self.placa else "detectada_sistema_sin_placa",
                    progreso=None, version=version_mp,
                )
                self._pausa(1.5)
                return "serie", puerto
            if not puertos and getattr(self, "avisar_bootsel", False):
                # Se desenchufó para pulsar BOOTSEL: volver a las instrucciones.
                self.avisar_bootsel = False
                self.pantalla("instrucciones", 0, "estado_esperando")
            self._pausa(INTERVALO_S)

    def _version_exigida(self):
        """El estable más nuevo de esta placa, o 1.29.0 si no hay internet."""
        clave = self.placa or "picow"
        if clave in self._versiones_mp:
            return self._versiones_mp[clave]
        pedir = getattr(self.hw, "version_micropython", None)
        exigida = placas.MICROPYTHON_RECOMENDADO
        if pedir is not None:
            try:
                numeros = decision.version_exigida(pedir(clave))
                if numeros:
                    exigida = numeros
            except Exception:
                exigida = placas.MICROPYTHON_RECOMENDADO
        if self.placa in placas.PLACAS:
            exigida = max(tuple(exigida), tuple(placas.PLACAS[self.placa]["minima"]))
        self._versiones_mp[clave] = tuple(exigida)
        return self._versiones_mp[clave]

    def _micropython_al_dia(self, version_mp):
        numeros = decision.parsear_version(version_mp)
        if numeros is None:
            return False
        return tuple(numeros) >= self._version_exigida()

    def _sondear(self, ruta):
        """Lee la versión de MicroPython. None si no contesta."""
        serie = None
        try:
            serie = self.hw.abrir_serie(ruta)
            ok, _visto = conexion.intento_bruto(serie, self.dormir, 1.0)
            if not ok:
                # Puede estar ocupada: un Ctrl-C más y otro intento.
                ok, _visto = conexion.intento_bruto(serie, self.dormir, 1.0)
            if not ok:
                return None
            texto = _ejecutar(serie, copiar.SONDA, 4, self.dormir)
            if "MP|" not in texto:
                return None
            try:
                texto += "\n" + _ejecutar(serie, copiar.SONDA_PROGRAMA, 3, self.dormir)
            except Exception:
                pass
            # Salir del modo bruto sin reiniciar.
            try:
                serie.escribir(conexion.CTRL_B)
            except Exception:
                pass
            return texto
        except SinPermiso:
            raise
        except Exception:
            return None
        finally:
            if serie is not None:
                try:
                    serie.cerrar()
                except Exception:
                    pass

    # ---------------------------------------------------------- 2. sistema
    def _instalar_sistema(self, volumen):
        self.pantalla("progreso", 1, "detectada_bootsel", progreso=0.0)
        self._pausa(1.0)

        def progreso(hecho, total):
            fraccion = (float(hecho) / total) if total else 0.0
            self.pantalla("progreso", 1, "sistema_descargando", progreso=0.5 * min(1.0, fraccion))

        self.pantalla("progreso", 1, "sistema_descargando", progreso=0.0)
        try:
            uf2 = self.hw.micropython(self.placa, self.hw.cache(), progreso)
        except descargas.ErrorDescargaDanada:
            raise ErrorInstalacion("error_descarga_danada")
        except descargas.ErrorDiscoLleno:
            raise ErrorInstalacion("error_disco_lleno")
        except descargas.ErrorInternet as error:
            raise ErrorInstalacion("error_internet_sistema", motivo=_motivo_internet(error))
        self._comprobar_cancelado()
        self._copiar_uf2(uf2, volumen)
        self.pantalla("progreso", 1, "sistema_reinicio", progreso=1.0)
        return self._esperar_puerto(ESPERA_PUERTO_S)

    def _copiar_uf2(self, uf2, volumen):
        destino = os.path.join(volumen, "firmware.uf2")
        total = len(uf2)
        escrito = 0
        self.pantalla("progreso", 1, "sistema_copiando", progreso=0.5)
        try:
            with open(destino, "wb") as salida:
                while escrito < total:
                    self._comprobar_cancelado()
                    bloque = uf2[escrito:escrito + 32768]
                    salida.write(bloque)
                    escrito += len(bloque)
                    self.pantalla(
                        "progreso", 1, "sistema_copiando",
                        progreso=0.5 + 0.5 * escrito / float(total),
                    )
                salida.flush()
                try:
                    os.fsync(salida.fileno())
                except OSError:
                    pass
        except OSError:
            # La Pico se reinicia al recibir el UF2 y el disco desaparece.
            # Si ya se había escrito (casi) todo, es lo normal.
            if escrito >= total - 32768 and not os.path.exists(volumen):
                return
            if not os.path.exists(volumen) and escrito > 0:
                return
            raise ErrorInstalacion("error_copia_sistema")
        # Esperar a que el disco desaparezca (la placa se reinicia).
        fin = self.reloj() + ESPERA_REINICIO_UF2_S
        while self.reloj() < fin:
            self._comprobar_cancelado()
            if not os.path.exists(volumen):
                return
            self.dormir(0.5)
        raise ErrorInstalacion("error_copia_sistema")

    def _esperar_puerto(self, limite_s):
        fin = self.reloj() + limite_s
        while self.reloj() < fin:
            self._comprobar_cancelado()
            puertos = self.hw.puertos_serie()
            if puertos:
                self._pausa(1.0)
                puertos = self.hw.puertos_serie() or puertos
                return puertos[0]
            self.dormir(0.3)
        raise ErrorInstalacion("error_sin_puerto")

    def _version_publicada(self):
        """La de releases/latest, sin bajar el zip. En pruebas, la simulada."""
        simulada = getattr(self.hw, "publicacion", None)
        if simulada:
            return simulada[0]
        return descargas.version_de_etiqueta(descargas.etiqueta_ultima())

    def _leer_fw(self, puerto):
        """VERSION de la placa. Vacío si es el firmware viejo o no contesta."""
        serie = None
        try:
            serie, _ruta = self._abrir_en_bruto(puerto)
            texto = _ejecutar(serie, copiar.SONDA_PROGRAMA, 3, self.dormir)
        except SinPermiso:
            raise
        except Exception:
            return ""
        finally:
            try:
                if serie is not None:
                    serie.escribir(conexion.CTRL_B)
            except Exception:
                pass
            _cerrar(serie)
        for linea in (texto or "").splitlines():
            if linea.startswith("FW|"):
                return linea.split("|", 1)[1].strip()
        return ""

    def _preguntar_reinstalar(self, anterior, publicada):
        self.pantalla(
            "pregunta", 2, "ya_ultima",
            anterior=anterior, version=anterior, publicada=publicada,
        )
        if self.eleccion_fija:
            return self.eleccion_fija
        self._eleccion_lista.clear()
        while not self._eleccion_lista.is_set():
            self._comprobar_cancelado()
            self.dormir(0.05)
        return self._eleccion

    # --------------------------------------------------------- 4. programa
    def _instalar_programa(self, puerto):
        self.anterior = self._leer_fw(puerto)
        if self.anterior:
            try:
                publicada = self._version_publicada()
            except descargas.ErrorDescargaDanada:
                raise ErrorInstalacion("error_descarga_danada")
            except descargas.ErrorDiscoLleno:
                raise ErrorInstalacion("error_disco_lleno")
            except descargas.ErrorInternet as error:
                raise ErrorInstalacion("error_internet_programa", motivo=_motivo_internet(error))
            if descargas.ya_esta(self.anterior, publicada):
                if self._preguntar_reinstalar(self.anterior, publicada) != "reinstalar":
                    return "ya"
        self.pantalla("progreso", 2, "programa_descargando", progreso=0.0)

        def progreso(hecho, total):
            fraccion = (float(hecho) / total) if total else 0.0
            self.pantalla("progreso", 2, "programa_descargando", progreso=0.1 * min(1.0, fraccion))

        try:
            version, archivos = self.hw.firmware_publicado(self.hw.cache(), progreso)
        except descargas.ErrorDescargaDanada:
            raise ErrorInstalacion("error_descarga_danada")
        except descargas.ErrorDiscoLleno:
            raise ErrorInstalacion("error_disco_lleno")
        except descargas.ErrorInternet as error:
            raise ErrorInstalacion("error_internet_programa", motivo=_motivo_internet(error))
        self.version = version
        self._comprobar_cancelado()
        archivos = descargas.para_la_placa(archivos)
        cola = descargas.orden_de_copia(list(archivos))
        self._copiar_archivos(puerto, cola, archivos, version)

    def _abrir_en_bruto(self, puerto):
        try:
            serie, ruta = conexion.abrir_en_bruto(
                puerto, self.hw.abrir_serie, self.dormir, listar=self.hw.puertos_serie
            )
        except SinPermiso:
            raise
        except RuntimeError:
            raise ErrorInstalacion("error_sin_respuesta")
        _soltar_perro(serie, self.dormir)
        return serie, ruta

    def _reconectar(self, puerto):
        self.pantalla("progreso", 2, "reconectando")
        fin = self.reloj() + ESPERA_PUERTO_CORTE_S
        hallados = []
        while self.reloj() < fin:
            self._comprobar_cancelado()
            hallados = self.hw.puertos_serie()
            if hallados:
                break
            self.dormir(0.3)
        if not hallados:
            raise ErrorInstalacion("error_sin_respuesta")
        preferido = puerto if puerto in hallados else hallados[0]
        return self._abrir_en_bruto(preferido)

    def _copiar_archivos(self, puerto, cola, archivos, version):
        serie = None
        cortes = 0
        while True:
            try:
                if serie is None:
                    serie, puerto = self._abrir_en_bruto(puerto)
                texto = _ejecutar(serie, copiar.SONDA, 4, self.dormir)
                if "MP|" not in texto:
                    raise ErrorInstalacion("error_sin_respuesta")
                _ejecutar(serie, copiar.orden_aparcar_main(), 4, self.dormir)
                _soltar_perro(serie, self.dormir)
                break
            except ErrorInstalacion:
                _cerrar(serie)
                raise
            except Exception as error:
                if not _es_corte(error) or cortes >= REINTENTOS_CORTE:
                    _cerrar(serie)
                    if isinstance(error, SinPermiso):
                        raise
                    raise ErrorInstalacion("error_sin_respuesta")
                cortes += 1
                _cerrar(serie)
                serie = None
                serie, puerto = self._reconectar(puerto)
        try:
            total = len(cola)
            pendientes = []
            cortes = 0
            indice = 0
            while indice < total:
                self._comprobar_cancelado()
                nombre = cola[indice]
                datos = {"version": version, "hecho": indice + 1, "total": total}
                if self.anterior:
                    datos["anterior"] = self.anterior
                self.pantalla(
                    "progreso", 2, "programa_copiando",
                    progreso=0.1 + 0.9 * indice / float(total),
                    **datos,
                )
                try:
                    if _enviar_archivo(serie, archivos[nombre], nombre, self.dormir):
                        pendientes.append(nombre)
                    indice += 1
                except Exception as error:
                    if not _es_corte(error) or cortes >= REINTENTOS_CORTE:
                        if isinstance(error, ErrorInstalacion):
                            raise
                        raise ErrorInstalacion("error_sin_respuesta")
                    cortes += 1
                    _cerrar(serie)
                    serie, puerto = self._reconectar(puerto)
            self.red, self.clave = _red_de_la_placa(serie, self.dormir)
            self.pantalla("progreso", 2, "programa_reinicio", progreso=1.0, version=version)
            _soltar_perro(serie, self.dormir)
            try:
                _ejecutar(serie, copiar.orden_canje_todos(pendientes), 3, self.dormir)
            except Exception:
                # La placa se reinicia: es normal que el cable se corte.
                pass
        finally:
            _cerrar(serie)


# ------------------------------------------------------------------ ayudas

def _placa_de_maquina(maquina):
    texto = (maquina or "").upper()
    if "PICO 2 W" in texto or "PICO2 W" in texto:
        return "pico2w"
    if "PICO W" in texto:
        return "picow"
    return None


def _cerrar(serie):
    if serie is None:
        return
    try:
        serie.cerrar()
    except Exception:
        pass


def _es_corte(error):
    if isinstance(error, OSError):
        return True
    texto = str(error)
    return "no contestó entero" in texto or "Device not configured" in texto


def _ejecutar(serie, codigo, segundos, dormir):
    serie.tomar()
    if not codigo.endswith("\n"):
        codigo += "\n"
    serie.escribir(codigo.encode("utf-8"))
    serie.escribir(b"\x04")
    limite = time.time() + segundos
    while time.time() < limite:
        if copiar.respuesta_completa(serie.buf):
            break
        serie._leer_un_rato(0.05)
    bruto = serie.tomar()
    if not copiar.respuesta_completa(bruto):
        raise OSError("La placa no contestó entero")
    return copiar.texto_de_respuesta(bruto)


def _soltar_perro(serie, dormir):
    try:
        salida = _ejecutar(serie, copiar.orden_perro(), 4, dormir)
    except Exception:
        return ""
    for linea in salida.splitlines():
        if linea.startswith("PERRO|"):
            return linea.split("|", 1)[1].strip()
    return ""


def _red_de_la_placa(serie, dormir):
    """Lee config.json. Si no está, el nombre y la clave de fábrica del firmware."""
    try:
        texto = _ejecutar(serie, copiar.ORDEN_LEER_CONFIG, 4, dormir)
    except Exception:
        return descargas.red_de_fabrica()
    marca = "CFG|"
    crudo = b""
    for linea in (texto or "").splitlines():
        if linea.startswith(marca):
            import base64
            try:
                crudo = base64.b64decode(linea.split("|", 1)[1].strip())
            except Exception:
                crudo = b""
            break
    return descargas.red_mostrada(crudo)


def _sha_en_placa(serie, nombre, dormir):
    try:
        texto = _ejecutar(serie, copiar.orden_sha(nombre), 4, dormir)
    except RuntimeError:
        return ""
    return copiar.sha_de_respuesta(texto)


def _enviar_archivo(serie, contenido, nombre, dormir):
    """Escribe el archivo como nombre.nuevo. True si hubo que copiarlo."""
    local = hashlib.sha256(contenido).hexdigest()
    nombre_nuevo = copiar.nombre_nuevo(nombre)
    candidatos = [nombre_nuevo, nombre]
    if nombre == "main.py":
        candidatos.append("main.py.aparte")
    for candidato in candidatos:
        if _sha_en_placa(serie, candidato, dormir) == local:
            return False
    salida = ""
    for orden in copiar.trozos(nombre_nuevo, contenido):
        salida = _ejecutar(serie, orden, 10, dormir)
    esperado = "TAM|" + str(len(contenido))
    if esperado not in (salida or ""):
        salida = _ejecutar(serie, copiar.orden_de_tamano(nombre_nuevo), 4, dormir)
    if esperado not in salida:
        raise ErrorInstalacion("error_archivo", nombre=nombre)
    return True
