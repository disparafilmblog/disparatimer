# DisparaTimer — arranque. El programa de verdad está en dt_programa.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer

# Una placa vieja (1.0.2, 1.0.4, 1.0.5) solo baja estos nombres, no
# dt_programa. Si faltan los .mpy, se bajan ahora y se reinicia.
# Al segundo arranque ya está el bytecode y entra dt_programa.

import dt_archivos
import dt_encargo
import dt_version

_disco = dt_archivos.Disco()
dt_encargo.preparar_bytecode(_disco, dt_version.VERSION)
if dt_encargo.hay():
    import gc
    import time

    class _Perro(object):
        def __init__(self):
            self._wdt = None
            try:
                from machine import WDT

                self._wdt = WDT(timeout=8000)
            except Exception:
                self._wdt = None

        def alimentar(self):
            if self._wdt is not None:
                self._wdt.feed()

    _perro = _Perro()
    _accion = dt_encargo.cumplir_al_arranque(_perro.alimentar, time, gc, disco=_disco)
    if _accion == "reinicio":
        import machine

        machine.reset()

import dt_programa
