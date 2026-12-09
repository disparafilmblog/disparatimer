# DisparaTimer — textos del instalador compartido, en español y en inglés.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

"""Todos los textos que ve quien instala. Cada clave tiene 'es' y 'en'."""

IDIOMAS = ("es", "en")

TEXTOS = {
    "titulo_ventana": {
        "es": "Instalar DisparaTimer",
        "en": "Install DisparaTimer",
    },
    "marca": {"es": "DISPARATIMER", "en": "DISPARATIMER"},
    "titulo": {
        "es": "Instalar DisparaTimer",
        "en": "Install DisparaTimer",
    },
    "subtitulo": {
        "es": "Para una Raspberry Pi Pico W o Pico 2 W nueva",
        "en": "For a new Raspberry Pi Pico W or Pico 2 W",
    },
    # Pasos de la barra superior
    "paso_conectar": {"es": "Conectar", "en": "Connect"},
    "paso_sistema": {"es": "Sistema", "en": "System"},
    "paso_programa": {"es": "Programa", "en": "Program"},
    "paso_listo": {"es": "Listo", "en": "Done"},
    # Pantalla de instrucciones
    "instr_titulo": {
        "es": "Conecta tu Pico",
        "en": "Connect your Pico",
    },
    "instr_1": {
        "es": "Mantén pulsado el botón blanco BOOTSEL de la Pico.",
        "en": "Hold down the white BOOTSEL button on the Pico.",
    },
    "instr_2": {
        "es": "Sin soltarlo, conecta la Pico a este ordenador con un cable micro-USB.",
        "en": "While holding it, connect the Pico to this computer with a micro-USB cable.",
    },
    "instr_3": {
        "es": "Suelta el botón. Yo sigo solo.",
        "en": "Release the button. I will take it from here.",
    },
    "instr_ya": {
        "es": "Si tu Pico ya tiene DisparaTimer o MicroPython, conéctala con el cable micro-USB sin pulsar el botón.",
        "en": "If your Pico already has DisparaTimer or MicroPython, connect it with the micro-USB cable without pressing the button.",
    },
    "estado_sistema_viejo": {
        "es": "Tu Pico tiene un sistema antiguo (MicroPython {version}). Desconéctala y vuelve a conectarla con el botón BOOTSEL pulsado.",
        "en": "Your Pico has an old system (MicroPython {version}). Unplug it and connect it again while holding the BOOTSEL button.",
    },
    "instr_internet": {
        "es": "Este ordenador necesita conexión a internet.",
        "en": "This computer needs an internet connection.",
    },
    "estado_esperando": {
        "es": "Esperando a que conectes la Pico…",
        "en": "Waiting for you to connect the Pico…",
    },
    # Detección
    "detectada_bootsel": {
        "es": "He encontrado tu {placa}. Le instalo el sistema.",
        "en": "Found your {placa}. Installing the system.",
    },
    "detectada_sistema": {
        "es": "He encontrado tu {placa}. Ya tiene el sistema (MicroPython {version}), me salto ese paso.",
        "en": "Found your {placa}. It already has the system (MicroPython {version}), skipping that step.",
    },
    "detectada_sistema_sin_placa": {
        "es": "He encontrado tu Pico. Ya tiene el sistema (MicroPython {version}), me salto ese paso.",
        "en": "Found your Pico. It already has the system (MicroPython {version}), skipping that step.",
    },
    # Sistema
    "sistema_descargando": {
        "es": "Descargando el sistema (MicroPython) para tu {placa}…",
        "en": "Downloading the system (MicroPython) for your {placa}…",
    },
    "sistema_copiando": {
        "es": "Copiando el sistema a tu {placa}…",
        "en": "Copying the system to your {placa}…",
    },
    "sistema_reinicio": {
        "es": "El sistema está copiado. Espero a que la Pico se reinicie…",
        "en": "The system is copied. Waiting for the Pico to restart…",
    },
    "sistema_no_tocar": {
        "es": "No desconectes el cable hasta que termine.",
        "en": "Do not unplug the cable until it finishes.",
    },
    # Programa
    "programa_descargando": {
        "es": "Descargando la última versión de DisparaTimer…",
        "en": "Downloading the latest version of DisparaTimer…",
    },
    "programa_copiando": {
        "es": "Copiando DisparaTimer {version} a la Pico ({hecho} de {total})…",
        "en": "Copying DisparaTimer {version} to the Pico ({hecho} of {total})…",
    },
    "programa_reinicio": {
        "es": "DisparaTimer está copiado. Reinicio la Pico…",
        "en": "DisparaTimer is copied. Restarting the Pico…",
    },
    "reconectando": {
        "es": "La Pico se reinició un momento. Espero y sigo yo solo…",
        "en": "The Pico restarted for a moment. Waiting and carrying on by myself…",
    },
    # Éxito
    "exito_titulo": {
        "es": "¡Listo! DisparaTimer {version} está instalado",
        "en": "Done! DisparaTimer {version} is installed",
    },
    "exito_1": {
        "es": "Ya puedes desconectar el cable micro-USB.",
        "en": "You can now unplug the micro-USB cable.",
    },
    "exito_versiones": {
        "es": "Había la versión {anterior}. Se instala la {version}.",
        "en": "It had version {anterior}. Installing {version}.",
    },
    "exito_3": {
        "es": "En el móvil, busca la red Wi-Fi {red}. La clave es {clave_wifi}.",
        "en": "On your phone, look for the Wi-Fi network {red}. The password is {clave_wifi}.",
    },
    "ya_ultima": {
        "es": "Tu DisparaTimer ya tiene la última versión ({version})",
        "en": "Your DisparaTimer already has the latest version ({version})",
    },
    "ya_detalle": {
        "es": "En la placa está la {anterior}. La publicada es la {publicada}.",
        "en": "The board has {anterior}. The published one is {publicada}.",
    },
    "boton_reinstalar": {
        "es": "Reinstalar igualmente",
        "en": "Reinstall anyway",
    },
    "exito_cierre": {
        "es": "Esta ventana se cerrará sola en {segundos} s.",
        "en": "This window will close by itself in {segundos} s.",
    },
    # Botones
    "boton_cerrar": {"es": "Cerrar", "en": "Close"},
    "boton_reintentar": {"es": "Reintentar", "en": "Try again"},
    # Errores
    "error_titulo": {
        "es": "La instalación se ha detenido",
        "en": "The installation has stopped",
    },
    "error_varias": {
        "es": "Hay más de una Pico conectada. Deja solo una y pulsa Reintentar.",
        "en": "More than one Pico is connected. Leave only one and press Try again.",
    },
    "error_internet_sistema": {
        "es": "No he podido descargar el sistema de la Pico. Comprueba que este ordenador tiene internet y pulsa Reintentar.",
        "en": "I could not download the Pico system. Check that this computer is online and press Try again.",
    },
    "error_internet_programa": {
        "es": "No he podido descargar DisparaTimer de internet. Comprueba la conexión de este ordenador y pulsa Reintentar.",
        "en": "I could not download DisparaTimer from the internet. Check this computer's connection and press Try again.",
    },
    "motivo_certificado": {
        "es": "El ordenador no reconoce el certificado de internet.",
        "en": "This computer does not trust the internet certificate.",
    },
    "motivo_red": {
        "es": "No hay conexión con el servidor.",
        "en": "There is no connection to the server.",
    },
    "error_descarga_danada": {
        "es": "La descarga no llegó bien y no coincide con la copia oficial. No he copiado nada a la Pico. Pulsa Reintentar.",
        "en": "The download did not arrive correctly and does not match the official copy. Nothing was copied to the Pico. Press Try again.",
    },
    "error_copia_sistema": {
        "es": "No he podido copiar el sistema a la Pico. Desconecta el cable, vuelve a conectarla con el botón BOOTSEL pulsado y pulsa Reintentar.",
        "en": "I could not copy the system to the Pico. Unplug the cable, connect it again while holding the BOOTSEL button, and press Try again.",
    },
    "error_sin_puerto": {
        "es": "La Pico no vuelve a aparecer después de instalar el sistema. Prueba con otro cable micro-USB: tiene que servir para datos, no solo para cargar. Después pulsa Reintentar.",
        "en": "The Pico does not appear again after installing the system. Try another micro-USB cable: it must carry data, not just charging. Then press Try again.",
    },
    "error_sin_respuesta": {
        "es": "No he podido hablar con la Pico. Desconecta el cable micro-USB, espera dos segundos, vuelve a conectarla y pulsa Reintentar. El cable tiene que servir para datos, no solo para cargar.",
        "en": "I could not talk to the Pico. Unplug the micro-USB cable, wait two seconds, connect it again and press Try again. The cable must carry data, not just charging.",
    },
    "error_permiso": {
        "es": "Este ordenador no me deja usar el cable de la Pico. Cierra el instalador, vuelve a abrirlo y, si sigue igual, reinicia el ordenador.",
        "en": "This computer does not let me use the Pico cable. Close the installer, open it again and, if it keeps happening, restart the computer.",
    },
    "error_archivo": {
        "es": "El archivo {nombre} no llegó entero a la Pico. Pulsa Reintentar.",
        "en": "The file {nombre} did not arrive complete on the Pico. Press Try again.",
    },
    "error_disco_lleno": {
        "es": "No queda sitio en este ordenador para la descarga. Libera un poco de espacio y pulsa Reintentar.",
        "en": "There is no space left on this computer for the download. Free up some space and press Try again.",
    },
    "pie": {
        "es": "© 2026 Disparafilm · Basado en el trabajo original de visogonzalez (GPL-3.0)",
        "en": "© 2026 Disparafilm · Based on the original work by visogonzalez (GPL-3.0)",
    },
}

NOMBRES_PLACA = {
    "picow": {"es": "Pico W", "en": "Pico W"},
    "pico2w": {"es": "Pico 2 W", "en": "Pico 2 W"},
}


def datos_de_exito(datos, red_fabrica, clave_fabrica):
    """Rellena red y clave. Un valor vacío no cuenta: se usa el de fábrica."""
    datos = dict(datos or {})
    datos.setdefault("version", "")
    if not datos.get("red"):
        datos["red"] = red_fabrica
    if not datos.get("clave_wifi"):
        datos["clave_wifi"] = clave_fabrica
    return datos


def lineas_exito(datos, idioma, red_fabrica, clave_fabrica):
    """Textos de la pantalla final, ya con el nombre y la clave puestos."""
    datos = datos_de_exito(datos, red_fabrica, clave_fabrica)
    lineas = [texto("exito_titulo", idioma, **datos)]
    if datos.get("anterior"):
        lineas.append(texto("exito_versiones", idioma, **datos))
    for clave in ("exito_1", "exito_3"):
        lineas.append(texto(clave, idioma, **datos))
    return lineas


def texto(clave, idioma="es", **datos):
    """Devuelve el texto en el idioma pedido (español si no existe)."""
    entrada = TEXTOS[clave]
    base = entrada.get(idioma) or entrada["es"]
    if datos:
        try:
            return base.format(**datos)
        except (KeyError, IndexError):
            return base
    return base


def nombre_placa(clave, idioma="es"):
    entrada = NOMBRES_PLACA.get(clave)
    if not entrada:
        return "Pico"
    return entrada.get(idioma) or entrada["es"]
