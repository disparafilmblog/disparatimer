# Pruebas a mano

Para comprobar un temporizador ya montado, sin tocar código.
Hazlas en este orden. Si un paso no sale como está escrito, para y
anota el número del paso.

La ampliadora tiene que estar apagada al empezar, y tiene que seguir
apagada cada vez que el texto lo diga. Si se enciende cuando no toca,
desenchufa el temporizador.

## 1. Al enchufar

1. Enchufa el temporizador a su fuente de 5 V.
2. La ampliadora sigue apagada.
3. La luz de seguridad está encendida.
4. El piloto de la placa se queda encendido.

## 2. La red

1. En el móvil, busca una red Wi-Fi nueva.
2. Entra en `DISPARATIMER`. La clave es `DISPARAFILM`, todo en mayúsculas.
3. El móvil avisa de que esa red no tiene internet. Es normal. Quédate en ella.

## 3. La página

1. Abre el navegador del móvil.
2. Escribe `http://192.168.4.1` y abre esa dirección.
3. Arriba solo dice «Ajustes de DisparaTimer» y, debajo, «Versión 1.0.0».
4. Si el móvil dice que la página no es segura por ser `http` y no `https`, entra igual. La placa no tiene certificado: es su propia red.

## 4. Probar los relés

1. En la página, pulsa «Encender ampliadora».
2. La ampliadora enciende y la luz de seguridad se apaga.
3. Pulsa «Apagar ampliadora».
4. La ampliadora se apaga y la luz de seguridad vuelve.
5. Pulsa «Probar 5 segundos».
6. La ampliadora enciende y, a los cinco segundos, se apaga sola. La luz de seguridad hace lo contrario.
7. Pulsa otra vez «Probar 5 segundos» y, antes de que acabe, pulsa «Parar».
8. La ampliadora se apaga en el momento. No se vuelve a encender sola.

## 5. La app que ya tienes

1. Abre la app de siempre, sin actualizarla.
2. Enfoca o dispara como haces siempre.
3. La ampliadora y la luz de seguridad se turnan, igual que antes.
4. Al terminar, déjalas como al principio: ampliadora apagada, luz de seguridad encendida. Si se quedó al revés, pulsa una vez más.

## 6. Otro nombre de red

Hazlo solo si tienes dos temporizadores en el mismo cuarto, o si quieres probar que el cambio se guarda.

1. En la página, cambia el nombre. Por ejemplo `CUARTO-2`.
2. Deja la clave en blanco si quieres conservar `DISPARAFILM`.
3. Pulsa «Guardar ajustes».
4. La página dice que se reinicia. El móvil pierde esa red.
5. Busca la red nueva y entra.
6. Abre otra vez `http://192.168.4.1`. El nombre nuevo tiene que salir en la página.
7. Para volver atrás, escribe otra vez `DISPARATIMER` y guarda.

## 7. Wi-Fi de casa que no existe

1. Marca «Usar también el Wi-Fi de casa».
2. Escribe un nombre que no exista, por ejemplo `RED-QUE-NO-ESTA`, y una clave de 8 letras.
3. Guarda.
4. Espera medio minuto y vuelve a entrar en la red del temporizador.
5. En la página tiene que salir un aviso de que no entró en el Wi-Fi de casa y que sigue con su red.
6. Quita la marca, guarda, y comprueba que el aviso ya no sale al volver a entrar.

## 8. Calibración

1. Pon el ajuste en `0` y prueba 5 segundos. Cuenta en voz alta o con el móvil.
2. Pon el ajuste en `1000` y vuelve a probar 5 segundos.
3. La luz tiene que durar un segundo más.
4. Vuelve a dejar el ajuste en `0` y guarda.

## 9. Programa y fábrica

1. En la página, en «Programa», o sale «Tienes la última versión» o «Hay un programa nuevo (versión …)» con un botón Instalar.
2. Si no hay internet, sale que no puede mirar. No es un fallo de los relés.
3. Pulsa «Volver a los ajustes de fábrica» y confirma. La red vuelve a `DISPARATIMER` / `DISPARAFILM`. El programa sigue.
4. El cable de GP22 a GND solo hace falta si olvidaste la clave y no entras a la página. Está explicado en Avanzado.

## 10. Instalar desde el Mac

Si la placa es nueva y no tiene sistema:

1. Haz doble clic en `Instalar DisparaTimer.command` con la Pico desenchufada, o enchufada sin el botón.
2. La ventana te pide el botón blanco. Desenchufa, mantén BOOTSEL, enchufa sin soltar y suelta.
3. No pulses teclas. Ella dice el modelo (Pico W o Pico 2 W), copia el sistema y luego el programa.
4. Al terminar, desenchufa el USB y enchufa la fuente de 5 V.
5. Repite las pruebas 1, 2 y 4.

Si MicroPython 1.29.0 ya está (la placa de una instalación anterior):

1. Enchufa por USB. No pulses el botón blanco.
2. Haz doble clic en el instalador.
3. Tiene que decir «MicroPython 1.29.0 ya instalado, me salto ese paso» y después «Programa actualizado a la versión 1.0.0».
4. No tiene que pedirte ninguna tecla para elegir.
5. Desenchufa el USB, enchufa la fuente y repite las pruebas 1, 2 y 4.

## 11. Placa antigua, por Chrome

1. Abre con Chrome o Edge la página de actualización (la dirección https del repositorio, carpeta docs). Safari no sirve.
2. Enchufa la Pico por USB, sin pulsar BOOTSEL.
3. Pulsa «Conectar» y elige la placa.
4. Tiene que decir la versión de MicroPython. Si dice que es antigua o que no está, para y usa el instalador del Mac.
5. Elige los archivos de la carpeta `firmware`, o pulsa «Traer la versión publicada» cuando ya exista una.
6. Pulsa «Copiar el programa».
7. Desenchufa el USB, enchufa la fuente y repite las pruebas 1, 2 y 4.
8. En la página de la placa, la versión tiene que ser `1.0.0`.

## Qué no puedes comprobar sin la placa

El ordenador donde se escribió este programa no tenía una Pico conectada.
Estas pruebas de la mesa son las que cierran el trabajo. Si el paso 4
o el paso 5 fallan, no sigas con el Wi-Fi de casa: anota qué viste.
