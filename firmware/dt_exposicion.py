# DisparaTimer — cuenta del tiempo de exposición.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Temporizador no bloqueante.

La luz se apaga en la alarma (ticks / temporizador de la placa).
El bucle principal solo envía el aviso FIN cuando ve el resultado.
"""


class Exposicion(object):
    def __init__(self, reloj, reles, ajuste_ms=0):
        self.reloj = reloj
        self.reles = reles
        self.ajuste_ms = int(ajuste_ms)
        self.activa = False
        self.fin_pendiente = False
        self.fallo = False
        self.duracion_ms = 0
        self.inicio = 0
        self.generacion = 0
        self.pedido = "0.000"

    def fijar_ajuste(self, ajuste_ms):
        self.ajuste_ms = int(ajuste_ms)

    def iniciar(self, segundos):
        if self.activa:
            return False, "ocupado", 0
        base = int(round(float(segundos) * 1000.0))
        total = base + self.ajuste_ms
        if total < 1:
            total = 1
        try:
            self.reles.encender_ampliadora()
        except Exception:
            self.fallo = True
            try:
                self.reles.apagar_ampliadora()
            except Exception:
                pass
            return False, "reles", 0
        self.activa = True
        self.fin_pendiente = False
        self.fallo = False
        self.duracion_ms = total
        self.inicio = self.reloj.ahora()
        self.pedido = "{:.3f}".format(float(segundos))
        self.generacion += 1
        gen = self.generacion

        def alarma(_ignorado):
            self._al_vencer(gen)

        try:
            self.reloj.programar(total, alarma)
        except Exception:
            self._apagar_seguro()
            self.activa = False
            self.fallo = True
            return False, "reloj", 0
        return True, "ok", total

    def _apagar_seguro(self):
        try:
            self.reles.apagar_ampliadora()
        except Exception:
            self.fallo = True

    def _al_vencer(self, gen):
        if gen != self.generacion or not self.activa:
            return
        self.generacion += 1
        self._apagar_seguro()
        self.activa = False
        self.fin_pendiente = True

    def parar(self):
        estaba = self.activa
        self.generacion += 1
        try:
            self.reloj.cancelar()
        except Exception:
            self.fallo = True
        self.activa = False
        self.fin_pendiente = False
        self._apagar_seguro()
        return estaba

    def cancelar_por_clasico(self):
        """Anula la cuenta sin tocar los relés.

        El paquete clásico ya los intercambia él mismo.
        """
        self.generacion += 1
        try:
            self.reloj.cancelar()
        except Exception:
            self.fallo = True
        self.activa = False
        self.fin_pendiente = False

    def vigilar(self):
        """Por si la alarma no saltó: corta la luz al llegar el tiempo."""
        if self.activa and self.restante_ms() <= 0:
            self._al_vencer(self.generacion)

    def tomar_fin(self):
        if not self.fin_pendiente:
            return None
        self.fin_pendiente = False
        return self.pedido

    def restante_ms(self):
        if not self.activa:
            return 0
        queda = self.duracion_ms - self.reloj.transcurrido(self.inicio)
        if queda < 0:
            return 0
        return queda

    def restante_s(self):
        return self.restante_ms() / 1000.0


class RelojPlaca(object):
    """Alarma de un disparo con machine.Timer. La cuenta usa ticks_ms."""

    def __init__(self, modulo_time, fabrica_timer):
        self.time = modulo_time
        self.fabrica_timer = fabrica_timer
        self._timer = None

    def ahora(self):
        return self.time.ticks_ms()

    def transcurrido(self, inicio):
        return self.time.ticks_diff(self.time.ticks_ms(), inicio)

    def programar(self, dentro_ms, callback):
        if self._timer is None:
            try:
                self._timer = self.fabrica_timer(-1)
            except Exception:
                self._timer = self.fabrica_timer()
        periodo = int(dentro_ms)
        if periodo < 1:
            periodo = 1

        def _cb(_temporizador):
            callback(None)

        modo = getattr(self.fabrica_timer, "ONE_SHOT", 1)
        self._timer.init(mode=modo, period=periodo, callback=_cb)

    def cancelar(self):
        if self._timer is None:
            return
        try:
            self._timer.deinit()
        except Exception:
            pass
