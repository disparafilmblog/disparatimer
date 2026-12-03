# DisparaTimer — relés de la ampliadora y de la luz de seguridad.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""GP16 ampliadora, GP17 luz de seguridad.

Al crear el objeto la ampliadora queda apagada y la luz de seguridad
encendida, igual que el firmware original. GP4 y GP5 no se usan:
quedan reservados para una sonda de luz I2C en una fase posterior.
"""

PIN_AMPLIADORA = 16
PIN_SEGURIDAD = 17
# Reservados para el sensor AS7341 (datos y reloj). No usar.
PIN_I2C_DATOS = 4
PIN_I2C_RELOJ = 5
PIN_FABRICA = 22


class Reles(object):
    def __init__(self, fabrica_pin):
        salida = fabrica_pin.OUT
        self.ampliadora = fabrica_pin(PIN_AMPLIADORA, salida)
        self.seguridad = fabrica_pin(PIN_SEGURIDAD, salida)
        self.led = None
        try:
            self.led = fabrica_pin("LED", salida)
        except Exception:
            self.led = None
        self.apagar_ampliadora()
        self.led_encendido()

    def apagar_ampliadora(self):
        self.ampliadora.off()
        self.seguridad.on()

    def encender_ampliadora(self):
        self.ampliadora.on()
        self.seguridad.off()

    def intercambiar(self):
        self.ampliadora.toggle()
        self.seguridad.toggle()

    def ampliadora_encendida(self):
        return self.ampliadora.value() == 1

    def led_encendido(self):
        if self.led is not None:
            self.led.on()

    def led_apagado(self):
        if self.led is not None:
            self.led.off()

    def led_invertir(self):
        if self.led is not None:
            self.led.toggle()


def crear(fabrica_pin=None):
    if fabrica_pin is None:
        from machine import Pin as fabrica_pin
    return Reles(fabrica_pin)
