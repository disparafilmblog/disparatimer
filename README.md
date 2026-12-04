# DisparaTimer

Temporizador de ampliadora para el laboratorio. La placa enciende la ampliadora el tiempo que le pides y apaga la luz de seguridad mientras tanto. El móvil sigue pudiendo usarse como hasta ahora.

Funciona en la Raspberry Pi Pico W y en la Pico 2 W. El programa detecta cuál es.

Al enchufar, la ampliadora está apagada y la luz de seguridad encendida. Si algo falla, la ampliadora se queda apagada.

## De quién es

DisparaTimer. © 2026 Disparafilm. Basado en el trabajo original de [visogonzalez](https://github.com/visogonzalez/DisparaTimer) (GPL-3.0). [App iOS](https://apps.apple.com/es/app/disparatimer/id6744536272) - [App Android](https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer).

El programa de la placa ahora cuenta el tiempo, tiene página de ajustes, se puede actualizar y también se deja controlar por Bluetooth (el mismo texto que por Wi-Fi). Un paquete que no es una orden sigue intercambiando los dos relés, como el programa original, para que las apps que ya están instaladas no cambien.

Licencia: **GNU GPL v3.0** únicamente. El texto está en `LICENSE`. Se puede copiar, modificar y vender el aparato. Quien reciba el programa puede pedir el código y cambiarlo. No se puede cerrar. No hay garantía.

## Conexiones que ya tienes

- Alimentación de 5 V y 2 A al pin VSYS.
- Relé de la ampliadora en GP16.
- Relé de la luz de seguridad en GP17.

No uses GP4 ni GP5. Quedan libres para una sonda de luz más adelante.

## Red de fábrica

- Nombre: `DT-` y los 4 últimos caracteres de la placa, por ejemplo `DT-5A04`. Si le pones un nombre, la red pasa a ser `DT-` más ese nombre.
- Clave: `DISPARAFILM`
- Página de ajustes: <http://192.168.4.1> o <http://disparatimer.local>
- Bluetooth: anuncia el mismo nombre que la red Wi-Fi. Cómo probarlo con LightBlue está en `docs/PRUEBAS.md`.

Una unidad que todavía tenga la red `DISPARATIMER` pasa sola a `DT-` y esos 4 caracteres la primera vez que arranca este programa. `http://192.168.4.1` y `http://disparatimer.local` siguen igual.

## 1. Placa nueva, en un Mac

1. Enchufa la Pico al Mac con un cable USB de datos. No pulses ningún botón.
2. En la carpeta `instalador`, haz doble clic en `Instalar DisparaTimer.command`.
3. La ventana mira sola la placa:
   - Si ya está el MicroPython estable más nuevo (si no hay internet, el 1.29.0 o uno más nuevo), dice que se salta ese paso y copia el programa.
   - Si no está, o es más viejo, te pide el botón blanco (BOOTSEL): desenchufa, mantén el botón, enchufa sin soltar y suelta. Ella sigue sola cuando ve el disco.
4. Si la ventana dice que falta Python, instálalo desde <https://www.python.org/downloads/macos/> y vuelve a hacer doble clic.
5. Al terminar, quita el USB y enchufa la fuente de 5 V.
6. La ampliadora sigue apagada. En el móvil, entra en la red `DT-` y cuatro caracteres. La clave es `DISPARAFILM`.

Si cierras la ventana a mitad, no pasa nada grave: vuelve a hacer doble clic.

## 2. Placa que ya está en un temporizador

La primera vez, hazlo por el cable. Así entra también el archivo que deshace un programa malo. Después, la app podrá actualizar por la red de la propia placa, sin el Wi-Fi de casa.

1. Abre Chrome o Edge. Safari no sirve.
2. Cuando el repositorio sea público, la página estará en `https://disparafilmblog.github.io/disparatimer/`. Cómo activarla está en `docs/PUBLICAR.md`. Mientras sea privado, en el Mac usa el mismo instalador del apartado 1: enchufa por USB, sin el botón blanco, y haz doble clic. Si el sistema ya está, copia el programa solo.
3. Enchufa la Pico por USB, sin el botón blanco.
4. Pulsa «Conectar» y elige la placa.
5. Si avisa de que MicroPython no está o es antiguo, usa el instalador del Mac. No sigas.
6. Elige los archivos de la carpeta `firmware`, o «Traer la versión publicada» cuando exista.
7. Pulsa «Copiar el programa».
8. Quita el USB, enchufa la fuente de 5 V y abre `http://192.168.4.1` o `http://disparatimer.local`. Tiene que salir la versión `1.0.4`.

## 3. Cambiar el nombre si hay varios en el mismo cuarto

1. Conéctate a la red del temporizador.
2. Abre `http://192.168.4.1` o `http://disparatimer.local`.
3. Escribe otro nombre. La clave, si la cambias, tiene que tener entre 8 y 63 caracteres. En blanco significa «dejar la de ahora».
4. Guarda. La placa se reinicia. En el móvil, entra en la red nueva.

El Wi-Fi de casa es opcional y tiene que ser de 2,4 GHz. Si no entra, la página dice el motivo (clave, red no encontrada o tiempo) y sigue con su red. Si entra, muestra la dirección de casa. `http://disparatimer.local` vale en la red del temporizador y en la de casa. No hace falta para exponer. Para mirar si hay programa nuevo, sí hace falta: el móvil unido solo a la red del temporizador no tiene internet.

## 4. Volver a los ajustes de fábrica

Si hace falta volver a los ajustes de fábrica, une GP22 con GND al enchufar (está en `docs/PRUEBAS.md`). Se borran el nombre, la clave, el Wi-Fi de casa y la calibración. El programa se queda. La red vuelve a ser `DT-` y los 4 caracteres de la placa, con la clave `DISPARAFILM`.

Si olvidaste la clave y no puedes entrar: apaga, une GP22 con el GND que está entre GP22 y GP21, enchufa, espera el parpadeo y quita el cable.

## 5. Si algo no cuadra

La lista de lo que tienes que ver en cada paso está en `docs/PRUEBAS.md`.

La ampliadora apagada al enchufar es la señal de que el programa arrancó en estado seguro. Si el piloto parpadea sin parar y la red no aparece, espera un minuto: un programa nuevo que no arranca se retira solo y vuelve el anterior. Si tampoco, repite la copia por el cable.

## Para quien hace la app

El contrato de las órdenes está en `docs/PROTOCOLO.md`.
Cómo se publica una versión, en `docs/PUBLICAR.md`.
