# DisparaTimer — instalador compartido para macOS, Windows y Linux.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Doble clic: abre la ventana y hace la instalación sola.

Opciones para pruebas:
  --idioma en|es              idioma inicial
  --pantalla NOMBRE           muestra una pantalla fija (sin tocar la placa)
  --captura ARCHIVO.png       guarda una captura de la ventana y sale
"""

import locale
import re
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)

PANTALLAS_DEMO = {
    "instrucciones": {"pantalla": "instrucciones", "paso": 0, "clave": "estado_esperando"},
    "sistema-viejo": {"pantalla": "instrucciones", "paso": 0, "clave": "estado_sistema_viejo",
                      "datos": {"version": "1.20.0"}},
    "sistema": {"pantalla": "progreso", "paso": 1, "clave": "sistema_copiando", "progreso": 0.72,
                "placa": "picow"},
    "ya-tiene-sistema": {"pantalla": "progreso", "paso": 2, "clave": "detectada_sistema",
                         "placa": "pico2w", "datos": {"version": "1.29.0"}},
    "programa": {"pantalla": "progreso", "paso": 2, "clave": "programa_copiando", "progreso": 0.55,
                 "placa": "picow", "datos": {"version": "1.0.2", "hecho": 9, "total": 16}},
    "exito": {"pantalla": "exito", "paso": 3, "clave": "exito_titulo", "datos": {"version": "1.0.2"}},
    "error-internet": {"pantalla": "error", "paso": 2, "clave": "error_internet_programa"},
    "error-cable": {"pantalla": "error", "paso": 1, "clave": "error_sin_puerto"},
}


def idioma_del_sistema():
    forzada = os.environ.get("DISPARATIMER_IDIOMA", "").lower()
    if forzada in ("es", "en"):
        return forzada
    codigo = ""
    try:
        if sys.platform.startswith("win"):
            import ctypes

            ident = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            codigo = locale.windows_locale.get(ident, "")
        elif sys.platform == "darwin":
            import subprocess

            codigo = subprocess.check_output(
                ["defaults", "read", "-g", "AppleLanguages"], stderr=subprocess.DEVNULL, timeout=3
            ).decode("utf-8", "replace")
        else:
            codigo = os.environ.get("LANG", "")
    except Exception:
        codigo = ""
    if not codigo:
        try:
            codigo = locale.getlocale()[0] or ""
        except Exception:
            codigo = ""
    codigo = codigo.lower()
    # Inglés solo si el sistema está claramente en inglés; si no se sabe, español.
    if re.search(r"(^|[^a-z])en([^a-z]|$)", codigo) and not re.search(r"(^|[^a-z])es([^a-z]|$)", codigo):
        return "en"
    return "es"


def _opcion(nombre):
    if nombre in sys.argv:
        i = sys.argv.index(nombre)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


def main():
    import tkinter as tk

    from ventana import Ventana

    idioma = _opcion("--idioma") or idioma_del_sistema()
    pantalla = _opcion("--pantalla")
    captura = _opcion("--captura")
    raiz = tk.Tk()
    demo = pantalla in PANTALLAS_DEMO
    ventana = Ventana(raiz, idioma=idioma, arrancar=not demo)
    if demo:
        ventana.mostrar(PANTALLAS_DEMO[pantalla])
        if pantalla == "exito":
            ventana.cierre_restante = 60
            ventana.dibujar()
    if captura:
        def guardar():
            raiz.update_idletasks()
            raiz.update()
            try:
                _capturar(raiz, captura)
            finally:
                raiz.destroy()
        raiz.after(600, guardar)
    raiz.mainloop()
    return 0


def _capturar(raiz, destino):
    """Captura la ventana. Mac: screencapture. Windows: el escritorio. Linux: xwd."""
    import subprocess

    x = raiz.winfo_rootx()
    y = raiz.winfo_rooty()
    w = max(raiz.winfo_width(), 1)
    h = max(raiz.winfo_height(), 1)
    try:
        from PIL import ImageGrab

        imagen = ImageGrab.grab(bbox=(x, y, x + w, y + h))
        imagen.save(destino)
        return
    except Exception:
        pass
    if sys.platform == "darwin":
        rect = "%d,%d,%d,%d" % (x, y, w, h)
        subprocess.check_call(["screencapture", "-x", "-R", rect, destino])
        return
    if sys.platform == "win32":
        _capturar_windows(x, y, w, h, destino)
        return
    ident = raiz.winfo_id()
    subprocess.check_call(["xwd", "-id", str(ident), "-out", destino + ".xwd"])
    subprocess.check_call(["convert", destino + ".xwd", destino])
    os.remove(destino + ".xwd")


def _capturar_windows(x, y, w, h, destino):
    """Guarda un PNG con lo que hay en el escritorio. Sin librerías nuevas."""
    import subprocess

    ruta = os.path.abspath(destino).replace("'", "''")
    orden = (
        "Add-Type -AssemblyName System.Drawing;"
        "$b=New-Object System.Drawing.Bitmap(%d,%d);"
        "$g=[System.Drawing.Graphics]::FromImage($b);"
        "$g.CopyFromScreen(%d,%d,0,0,$b.Size);"
        "$b.Save('%s',[System.Drawing.Imaging.ImageFormat]::Png)"
    ) % (w, h, x, y, ruta)
    subprocess.check_call(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", orden]
    )


if __name__ == "__main__":
    sys.exit(main())
