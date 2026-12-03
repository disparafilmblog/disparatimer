# DisparaTimer

Temporizador de ampliadora para el laboratorio. La placa enciende la ampliadora el tiempo que le pides y apaga la luz de seguridad mientras tanto. El móvil sigue pudiendo usarse como hasta ahora.

Funciona en la Raspberry Pi Pico W y en la Pico 2 W. El programa detecta cuál es.

Al enchufar, la ampliadora está apagada y la luz de seguridad encendida. Si algo falla, la ampliadora se queda apagada.

## De quién es

El firmware y el proyecto DisparaTimer los empezó **visogonzalez** (Juan Carlos Viso).

- Repositorio original: <https://github.com/visogonzalez/DisparaTimer>
- App Android: <https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer>

Este repositorio es una versión modificada en diciembre de 2026 por Disparafilm. El programa de la placa ahora cuenta el tiempo, tiene página de ajustes y se puede actualizar. Un paquete que no es una orden sigue intercambiando los dos relés, como el programa original, para que las apps que ya están instaladas no cambien.

Licencia: **GNU GPL v3.0** únicamente. El texto está en `LICENSE`. Se puede copiar, modificar y vender el aparato. Quien reciba el programa puede pedir el código y cambiarlo. No se puede cerrar. No hay garantía.

## Conexiones que ya tienes

- Alimentación de 5 V y 2 A al pin VSYS.
- Relé de la ampliadora en GP16.
- Relé de la luz de seguridad en GP17.

No uses GP4 ni GP5. Quedan libres para una sonda de luz más adelante.

## Red de fábrica

- Nombre: `DISPARATIMER`
- Clave: `DISPARAFILM`
- Página de ajustes: <http://192.168.4.1>

En el repositorio original la red se llamaba `DISPARA`. Las unidades ya vendidas usan `DISPARATIMER`. Este programa mantiene ese nombre para que los móviles no haya que reconfigurarlos.

## 1. Placa nueva, en un Mac

1. Desenchufa la placa.
2. Mantén pulsado el botón blanco (BOOTSEL).
3. Sin soltarlo, enchufa el cable USB al Mac. Tiene que ser un cable de datos.
4. Suelta el botón. Aparece un disco.
5. En la carpeta `instalador`, haz doble clic en `Instalar DisparaTimer.command`.
6. Lee la ventana. Dice si ha visto una Pico W o una Pico 2 W, y qué hace cada paso:
   1. Busca la placa.
   2. Te dice qué modelo va a preparar.
   3. Descarga el sistema MicroPython de ese modelo y comprueba que no se ha cortado.
   4. Lo copia. El disco desaparece: la placa se reinicia sola.
   5. Copia el programa DisparaTimer y reinicia otra vez.
7. Si la ventana dice que falta Python, instálalo desde <https://www.python.org/downloads/macos/> y vuelve a hacer doble clic.
8. Al terminar, quita el USB y enchufa la fuente de 5 V.
9. La ampliadora sigue apagada. En el móvil, entra en la red `DISPARATIMER`.

Si cierras la ventana a mitad, no pasa nada grave: desenchufa y empieza de nuevo desde el botón blanco.

## 2. Placa que ya está en un temporizador

La primera vez, hazlo por el cable. Así entra también el archivo que deshace un programa malo. Después, la app podrá actualizar por la red de la propia placa, sin el Wi-Fi de casa.

1. Abre Chrome o Edge. Safari no sirve.
2. Cuando el repositorio sea público, la página estará en `https://disparafilmblog.github.io/disparatimer/`. Cómo activarla está en `docs/PUBLICAR.md`. Mientras sea privado, en el Mac puedes usar el mismo instalador del apartado 1: si la placa ya tiene sistema, la ventana te deja pulsar C para copiar solo el programa.
3. Enchufa la Pico por USB, sin el botón blanco.
4. Pulsa «Conectar» y elige la placa.
5. Si avisa de que MicroPython no está o es antiguo, usa el instalador del Mac. No sigas.
6. Elige los archivos de la carpeta `firmware`, o «Traer la versión publicada» cuando exista.
7. Pulsa «Copiar el programa».
8. Quita el USB, enchufa la fuente de 5 V y abre `http://192.168.4.1`. Tiene que salir la versión `1.0.0`.

## 3. Cambiar el nombre si hay varios en el mismo cuarto

1. Conéctate a la red del temporizador.
2. Abre `http://192.168.4.1`.
3. Escribe otro nombre. La clave, si la cambias, tiene que tener entre 8 y 63 caracteres. En blanco significa «dejar la de ahora».
4. Guarda. La placa se reinicia. En el móvil, entra en la red nueva.

El Wi-Fi de casa es opcional. Si no consigue entrar, vuelve solo a su red. No hace falta para exponer ni para actualizar.

## 4. Volver a los ajustes de fábrica

No borra el programa. Borra el nombre de la red, la clave y la calibración.

1. Apaga el temporizador.
2. Une con un cable el pin **GP22** y el pin **GND** que está entre GP22 y GP21.
3. Enchufa. El piloto parpadea.
4. Quita el cable y vuelve a enchufar.
5. La red vuelve a ser `DISPARATIMER` / `DISPARAFILM`.

Si dejas el cable puesto, cada encendido borra los ajustes.

## 5. Si algo no cuadra

La lista de lo que tienes que ver en cada paso está en `docs/PRUEBAS.md`.

La ampliadora apagada al enchufar es la señal de que el programa arrancó en estado seguro. Si el piloto parpadea sin parar y la red no aparece, espera un minuto: un programa nuevo que no arranca se retira solo y vuelve el anterior. Si tampoco, repite la copia por el cable.

## Para quien hace la app

El contrato de las órdenes está en `docs/PROTOCOLO.md`.
Cómo se publica una versión, en `docs/PUBLICAR.md`.
