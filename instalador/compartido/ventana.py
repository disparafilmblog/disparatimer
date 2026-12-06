# DisparaTimer — ventana del instalador compartido (tkinter).
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Ventana sencilla con los colores de Disparafilm y cambio ES/EN."""

import os
import queue
import sys
import threading
import tkinter as tk
import tkinter.font as tkfont

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)

import descargas  # noqa: E402
import textos  # noqa: E402
from motor import Motor  # noqa: E402

FONDO = "#0F0F0F"
TARJETA = "#181816"
BORDE = "#2A2A28"
ACENTO = "#993333"
ACENTO_CLARO = "#B34A4A"
CREMA = "#F4F4EF"
SUAVE = "#BDBDB6"
ROSADO = "#FBE4E0"
VERDE = "#4CAF6A"
APAGADO = "#3A3A38"

ANCHO = 720
ALTO = 640
# Escala de Tk en una pantalla Linux normal (72 ppp): ahí 1 punto = 1 píxel.
CIERRE_AUTOMATICO_S = 60


def recurso(nombre):
    base = getattr(sys, "_MEIPASS", None)
    if base:
        ruta = os.path.join(base, "recursos", nombre)
        if os.path.exists(ruta):
            return ruta
    return os.path.join(AQUI, "recursos", nombre)


def _fuente_disponible(raiz):
    familias = set(tkfont.families(raiz))
    for nombre in ("Inter", "Segoe UI", "SF Pro Text", "Helvetica Neue", "Noto Sans", "DejaVu Sans", "Liberation Sans"):
        if nombre in familias:
            return nombre
    return "TkDefaultFont"


class Ventana(object):
    def __init__(self, raiz, idioma="es", fabrica_motor=None, arrancar=True):
        self.raiz = raiz
        self.idioma = idioma if idioma in textos.IDIOMAS else "es"
        self.fabrica_motor = fabrica_motor or (lambda avisar: Motor(avisar))
        self.cola = queue.Queue()
        self.motor = None
        self.hilo = None
        self.estado = {
            "pantalla": "instrucciones",
            "paso": 0,
            "clave": "estado_esperando",
            "progreso": None,
            "placa": None,
            "datos": {},
        }
        self.cierre_restante = None
        self.familia = _fuente_disponible(raiz)
        raiz.title(textos.texto("titulo_ventana", self.idioma))
        raiz.configure(bg=FONDO)
        raiz.geometry("{0}x{1}".format(ANCHO, ALTO))
        raiz.minsize(ANCHO, ALTO)
        self.alto = ALTO
        raiz.resizable(False, False)
        self.lienzo = tk.Canvas(raiz, width=ANCHO, height=ALTO, bg=FONDO, highlightthickness=0)
        self.lienzo.pack(fill="both", expand=True)
        self.logo = None
        self.logo_png = None
        try:
            with open(recurso("logo.png"), "rb") as archivo:
                self.logo_png = archivo.read()
            self.logo = self._logo_suave(52)
            try:
                raiz.iconphoto(True, self._logo_suave(64))
            except Exception:
                pass
        except Exception:
            self.logo = None
        self.zonas = []
        self.lienzo.bind("<Button-1>", self._clic)
        self.lienzo.bind("<Motion>", self._mover)
        raiz.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.dibujar()
        self.raiz.after(80, self._leer_cola)
        if arrancar:
            self.arrancar()

    def _logo_suave(self, lado):
        """Logo reducido con suavizado: primero el PNG ya preparado, luego Pillow, luego Tk."""
        ruta = recurso("logo-{0}.png".format(lado))
        if os.path.exists(ruta):
            try:
                return tk.PhotoImage(file=ruta)
            except Exception:
                pass
        try:
            import io

            from PIL import Image, ImageTk

            imagen = Image.open(io.BytesIO(self.logo_png)).convert("RGBA")
            imagen = imagen.resize((lado, lado), Image.LANCZOS)
            return ImageTk.PhotoImage(imagen)
        except Exception:
            imagen = tk.PhotoImage(data=self.logo_png)
            factor = max(1, int(round(imagen.width() / float(lado))))
            return imagen.subsample(factor, factor)

    # ------------------------------------------------------------ motor
    def arrancar(self):
        self.cierre_restante = None
        self.estado = {
            "pantalla": "instrucciones",
            "paso": 0,
            "clave": "estado_esperando",
            "progreso": None,
            "placa": None,
            "datos": {},
        }
        self.motor = self.fabrica_motor(self.cola.put)
        self.hilo = threading.Thread(target=self.motor.ejecutar, daemon=True)
        self.hilo.start()
        self.dibujar()

    def _leer_cola(self):
        try:
            while True:
                evento = self.cola.get_nowait()
                self._aplicar(evento)
        except queue.Empty:
            pass
        self.raiz.after(80, self._leer_cola)

    def _aplicar(self, evento):
        if not isinstance(evento, dict):
            return
        antes = dict(self.estado)
        for clave in ("pantalla", "paso", "clave", "progreso", "placa", "datos"):
            if clave in evento:
                self.estado[clave] = evento[clave]
        if self.estado["pantalla"] == "exito" and self.cierre_restante is None:
            self.cierre_restante = CIERRE_AUTOMATICO_S
            self.raiz.after(1000, self._cuenta_cierre)
        if antes != self.estado:
            self.dibujar()

    def _cuenta_cierre(self):
        if self.cierre_restante is None or self.estado["pantalla"] != "exito":
            return
        self.cierre_restante -= 1
        if self.cierre_restante <= 0:
            self.cerrar()
            return
        self.dibujar()
        self.raiz.after(1000, self._cuenta_cierre)

    def mostrar(self, estado):
        """Para capturas y pruebas: pone un estado sin motor."""
        self.estado.update(estado)
        self.dibujar()

    def cambiar_idioma(self, idioma):
        if idioma in textos.IDIOMAS and idioma != self.idioma:
            self.idioma = idioma
            self.raiz.title(textos.texto("titulo_ventana", self.idioma))
            self.dibujar()

    def cerrar(self):
        if self.motor is not None:
            self.motor.cancelar.set()
        try:
            self.raiz.destroy()
        except Exception:
            pass

    # ------------------------------------------------------------ dibujo
    def t(self, clave, **datos):
        return textos.texto(clave, self.idioma, **datos)

    def fuente(self, tamano, negrita=False):
        return (self.familia, tamano, "bold" if negrita else "normal")

    def redondeado(self, x1, y1, x2, y2, r, **kw):
        puntos = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.lienzo.create_polygon(puntos, smooth=True, **kw)

    def dibujar(self):
        c = self.lienzo
        c.delete("all")
        self._ajustar_alto(ALTO)
        self.zonas = []
        self._cabecera()
        self._pasos()
        pantalla = self.estado["pantalla"]
        if pantalla == "instrucciones":
            self._instrucciones()
        elif pantalla == "progreso":
            self._progreso()
        elif pantalla == "exito":
            self._exito()
        elif pantalla == "error":
            self._error()
        elif pantalla == "pregunta":
            self._pregunta()
        c.create_text(ANCHO / 2, self.alto - 22, text=self.t("pie"), fill="#7D7D78", font=self.fuente(9))

    def _cabecera(self):
        c = self.lienzo
        if self.logo is not None:
            c.create_image(32, 22, image=self.logo, anchor="nw")
        c.create_text(98, 32, text=self.t("marca"), fill=SUAVE, font=self.fuente(9, True), anchor="w")
        c.create_text(98, 54, text=self.t("titulo"), fill=CREMA, font=self.fuente(19, True), anchor="w")
        # Selector de idioma
        ancho_op = 44
        alto_op = 30
        x2 = ANCHO - 32
        x1 = x2 - 2 * ancho_op
        y1 = 32
        self.redondeado(x1, y1, x2, y1 + alto_op, alto_op / 2, outline=ACENTO, width=1, fill=FONDO)
        for i, idioma in enumerate(("es", "en")):
            ox1 = x1 + i * ancho_op
            ox2 = ox1 + ancho_op
            if idioma == self.idioma:
                self.redondeado(ox1 + 2, y1 + 2, ox2 - 2, y1 + alto_op - 2, (alto_op - 4) / 2, fill=ACENTO, outline=ACENTO)
            c.create_text((ox1 + ox2) / 2, y1 + alto_op / 2, text=idioma.upper(), fill=CREMA, font=self.fuente(11, True))
            self.zonas.append((ox1, y1, ox2, y1 + alto_op, ("idioma", idioma)))
        c.create_line(32, 92, ANCHO - 32, 92, fill=ACENTO, width=1)

    def _pasos(self):
        c = self.lienzo
        nombres = ("paso_conectar", "paso_sistema", "paso_programa", "paso_listo")
        actual = self.estado.get("paso", 0)
        if self.estado["pantalla"] == "error":
            actual = self.estado.get("paso", 0)
        margen = 110
        ancho = (ANCHO - 2 * margen) / 3.0
        y = 128
        for i in range(3):
            x_a = margen + i * ancho
            x_b = margen + (i + 1) * ancho
            color = ACENTO if i < actual else APAGADO
            c.create_line(x_a + 16, y, x_b - 16, y, fill=color, width=3)
        for i, nombre in enumerate(nombres):
            x = margen + i * ancho
            if i < actual or (self.estado["pantalla"] == "exito"):
                relleno, borde, letra = ACENTO, ACENTO, CREMA
                texto_color = SUAVE
            elif i == actual:
                relleno, borde, letra = FONDO, ACENTO_CLARO, CREMA
                texto_color = CREMA
            else:
                relleno, borde, letra = FONDO, APAGADO, SUAVE
                texto_color = SUAVE
            c.create_oval(x - 15, y - 15, x + 15, y + 15, fill=relleno, outline=borde, width=2)
            if i < actual or self.estado["pantalla"] == "exito":
                c.create_text(x, y, text="✓", fill=letra, font=self.fuente(13, True))
            else:
                c.create_text(x, y, text=str(i + 1), fill=letra, font=self.fuente(12, True))
            c.create_text(x, y + 30, text=self.t(nombre), fill=texto_color, font=self.fuente(10, i == actual))

    def _tarjeta(self, y1=186, y2=592):
        return self.redondeado(32, y1, ANCHO - 32, y2, 16, fill=TARJETA, outline=BORDE, width=1)

    def _instrucciones(self):
        c = self.lienzo
        self._tarjeta()
        x = 64
        y = 222
        c.create_text(x, y, text=self.t("instr_titulo"), fill=CREMA, font=self.fuente(20, True), anchor="w")
        y += 44
        for i, clave in enumerate(("instr_1", "instr_2", "instr_3"), start=1):
            ident = c.create_text(x + 46, y, text=self.t(clave), fill=CREMA, font=self.fuente(13), anchor="w",
                                  width=ANCHO - 2 * 64 - 46)
            caja = c.bbox(ident)
            cy = (caja[1] + caja[3]) / 2.0
            c.create_oval(x, cy - 15, x + 30, cy + 15, fill=ACENTO, outline=ACENTO)
            c.create_text(x + 15, cy, text=str(i), fill=CREMA, font=self.fuente(12, True))
            c.tag_raise(ident)
            y = caja[3] + 26
        y -= 6
        c.create_line(x, y, ANCHO - 64, y, fill=BORDE)
        y += 18
        ident = c.create_text(x, y, text=self.t("instr_ya"), fill=SUAVE, font=self.fuente(11), anchor="nw",
                              width=ANCHO - 2 * 64)
        y = c.bbox(ident)[3] + 8
        ident = c.create_text(x, y, text=self.t("instr_internet"), fill=SUAVE, font=self.fuente(11), anchor="nw")
        contenido_abajo = c.bbox(ident)[3]
        # Estado: debajo del contenido, pegado abajo de la tarjeta.
        clave = self.estado.get("clave") or "estado_esperando"
        color = ROSADO if clave == "estado_sistema_viejo" else SUAVE
        self._estado_abajo(self.t(clave, **self._datos()), color, puntos=True, ancho=ANCHO - 160,
                           minimo_arriba=contenido_abajo + 16)

    def _datos(self):
        datos = dict(self.estado.get("datos") or {})
        placa = self.estado.get("placa")
        datos["placa"] = textos.nombre_placa(placa, self.idioma) if placa else "Pico"
        return datos

    def _ajustar_alto(self, alto):
        """Cambia el alto de la ventana si hace falta (letras más grandes)."""
        alto = int(round(alto))
        if alto == getattr(self, "alto", ALTO):
            return
        self.alto = alto
        self.lienzo.configure(height=alto)
        self.raiz.geometry("{0}x{1}".format(ANCHO, alto))
        self.raiz.minsize(ANCHO, alto)

    def _estado_abajo(self, texto, color=SUAVE, puntos=False, ancho=None, minimo_arriba=None):
        """Franja de estado pegada abajo de la tarjeta.

        Si el contenido de arriba llega más abajo (letras más altas en otro
        sistema), la franja y la ventana bajan para que nada se pise.
        """
        c = self.lienzo
        alto_franja = 68
        y2 = ALTO - 64
        y1 = y2 - alto_franja
        if minimo_arriba is not None and minimo_arriba > y1:
            y1 = minimo_arriba
            y2 = y1 + alto_franja
        tarjeta_abajo = y2 + 16
        self._ajustar_alto(tarjeta_abajo + 48)
        tarjeta = self._tarjeta(186, tarjeta_abajo)
        self.lienzo.tag_lower(tarjeta)
        self.redondeado(48, y1, ANCHO - 48, y2, 12, fill="#121211", outline=BORDE)
        cy = (y1 + y2) / 2.0
        if puntos:
            c.create_oval(68, cy - 5, 78, cy + 5, fill=ACENTO_CLARO, outline=ACENTO_CLARO)
            c.create_text(92, cy, text=texto, fill=color, font=self.fuente(12), anchor="w",
                          width=ancho or (ANCHO - 160))
        else:
            c.create_text(68, cy, text=texto, fill=color, font=self.fuente(12), anchor="w", width=ANCHO - 136)

    def _barra(self, x1, y, x2, fraccion):
        self.redondeado(x1, y, x2, y + 12, 6, fill="#2A2A28", outline="#2A2A28")
        if fraccion is None:
            return
        fraccion = max(0.0, min(1.0, float(fraccion)))
        if fraccion > 0:
            ancho = max(12, (x2 - x1) * fraccion)
            self.redondeado(x1, y, x1 + ancho, y + 12, 6, fill=ACENTO_CLARO, outline=ACENTO_CLARO)

    def _progreso(self):
        c = self.lienzo
        self._tarjeta()
        datos = self._datos()
        clave = self.estado.get("clave") or ""
        try:
            mensaje = self.t(clave, **datos)
        except Exception:
            mensaje = self.t(clave)
        c.create_text(ANCHO / 2, 300, text=mensaje, fill=CREMA, font=self.fuente(17, True),
                      width=ANCHO - 140, justify="center")
        if datos.get("anterior") and datos.get("version"):
            c.create_text(ANCHO / 2, 348, text=self.t("exito_versiones", **datos), fill=SUAVE,
                          font=self.fuente(12), width=ANCHO - 140, justify="center")
        progreso = self.estado.get("progreso")
        y_barra = 430 if datos.get("anterior") else 380
        if progreso is not None:
            self._barra(96, y_barra, ANCHO - 96, progreso)
            c.create_text(ANCHO / 2, y_barra + 32, text="{0} %".format(int(round(100 * progreso))), fill=SUAVE,
                          font=self.fuente(11))
        c.create_text(ANCHO / 2, 510, text=self.t("sistema_no_tocar"), fill=SUAVE, font=self.fuente(11))

    def _exito(self):
        c = self.lienzo
        self._tarjeta()
        cx = ANCHO / 2
        c.create_oval(cx - 32, 214, cx + 32, 278, fill=VERDE, outline=VERDE)
        c.create_line(cx - 15, 247, cx - 4, 258, cx + 17, 234, fill=CREMA, width=5, capstyle="round", joinstyle="round")
        datos = self._datos()
        datos.setdefault("version", "")
        if not datos.get("red") or not datos.get("clave_wifi"):
            red, clave = descargas.red_de_fabrica()
            datos.setdefault("red", red)
            datos.setdefault("clave_wifi", clave)
        ident = c.create_text(cx, 302, text=self.t("exito_titulo", **datos), fill=CREMA, font=self.fuente(19, True),
                              width=ANCHO - 120, justify="center", anchor="n")
        y = c.bbox(ident)[3] + 18
        if datos.get("anterior"):
            ident = c.create_text(cx, y, text=self.t("exito_versiones", **datos), fill=SUAVE,
                                  font=self.fuente(12), width=ANCHO - 140, justify="center", anchor="n")
            y = c.bbox(ident)[3] + 8
        for clave in ("exito_1", "exito_3"):
            ident = c.create_text(cx, y, text=self.t(clave), fill=ROSADO if clave == "exito_3" else SUAVE,
                                  font=self.fuente(12), width=ANCHO - 140, justify="center", anchor="n")
            y = c.bbox(ident)[3] + 8
        by1 = max(y + 18, 440)
        self._boton(cx - 80, by1, cx + 80, by1 + 42, self.t("boton_cerrar"), ("cerrar",), principal=True)
        if self.cierre_restante is not None:
            c.create_text(cx, by1 + 58, text=self.t("exito_cierre", segundos=self.cierre_restante), fill="#7D7D78",
                          font=self.fuente(9))

    def _pregunta(self):
        c = self.lienzo
        self._tarjeta()
        cx = ANCHO / 2
        datos = self._datos()
        c.create_text(cx, 280, text=self.t("ya_ultima", **datos), fill=CREMA, font=self.fuente(18, True),
                      width=ANCHO - 140, justify="center")
        c.create_text(cx, 360, text=self.t("ya_detalle", **datos), fill=SUAVE, font=self.fuente(13),
                      width=ANCHO - 160, justify="center")
        self._boton(cx - 250, 440, cx - 16, 492, self.t("boton_cerrar"), ("cerrar",), principal=True)
        self._boton(cx + 16, 440, cx + 250, 492, self.t("boton_reinstalar"), ("reinstalar",), principal=False)

    def _error(self):
        c = self.lienzo
        self._tarjeta()
        cx = ANCHO / 2
        c.create_oval(cx - 34, 220, cx + 34, 288, fill=ACENTO, outline=ACENTO)
        c.create_text(cx, 254, text="!", fill=CREMA, font=self.fuente(30, True))
        c.create_text(cx, 322, text=self.t("error_titulo"), fill=CREMA, font=self.fuente(19, True))
        clave = self.estado.get("clave") or "error_sin_respuesta"
        datos = dict(self.estado.get("datos") or {})
        motivo = datos.pop("motivo", "")
        try:
            mensaje = self.t(clave, **datos)
        except Exception:
            mensaje = self.t("error_sin_respuesta")
        if motivo in ("certificado", "red"):
            mensaje = mensaje + "\n\n" + self.t("motivo_" + motivo)
        c.create_text(cx, 384, text=mensaje, fill=ROSADO, font=self.fuente(12), width=ANCHO - 160, justify="center")
        self._boton(cx - 180, 466, cx - 10, 508, self.t("boton_reintentar"), ("reintentar",), principal=True)
        self._boton(cx + 10, 466, cx + 180, 508, self.t("boton_cerrar"), ("cerrar",), principal=False)

    def _boton(self, x1, y1, x2, y2, texto, accion, principal=True):
        if principal:
            self.redondeado(x1, y1, x2, y2, 10, fill=ACENTO, outline=ACENTO)
        else:
            self.redondeado(x1, y1, x2, y2, 10, fill=TARJETA, outline=ACENTO, width=1)
        self.lienzo.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=texto, fill=CREMA, font=self.fuente(13, True))
        self.zonas.append((x1, y1, x2, y2, accion))

    # ------------------------------------------------------------ ratón
    def _zona_en(self, x, y):
        for x1, y1, x2, y2, accion in self.zonas:
            if x1 <= x <= x2 and y1 <= y <= y2:
                return accion
        return None

    def _mover(self, evento):
        accion = self._zona_en(evento.x, evento.y)
        self.lienzo.configure(cursor="hand2" if accion else "")

    def _clic(self, evento):
        accion = self._zona_en(evento.x, evento.y)
        if not accion:
            return
        if accion[0] == "idioma":
            self.cambiar_idioma(accion[1])
        elif accion[0] == "cerrar":
            self.cerrar()
        elif accion[0] == "reintentar":
            if self.motor is not None:
                self.motor.cancelar.set()
            self.arrancar()
        elif accion[0] == "reinstalar":
            if self.motor is not None:
                self.motor.elegir("reinstalar")
