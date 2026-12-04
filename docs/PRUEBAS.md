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
2. Entra en la red `DT-` y cuatro caracteres (por ejemplo `DT-5A04`). La clave es `DISPARAFILM`, todo en mayúsculas.
3. El móvil avisa de que esa red no tiene internet. Es normal. Quédate en ella.

## 3. La página

1. Abre el navegador del móvil.
2. Escribe `http://192.168.4.1` o `http://disparatimer.local` y abre esa dirección. Las dos tienen que funcionar en la red del temporizador.
3. Arriba se lee el logo, la marca «DISPARAFILM», el título «Ajustes de DisparaTimer» y, debajo, una línea pequeña «¿Necesitas ayuda? Visita la página de soporte.» Ese «página de soporte» abre https://soportetimer.disparafilm.com. A la derecha hay el interruptor ES/EN y un botón con «Versión 1.0.4». Ese botón lleva a «Buscar actualizaciones». En la primera tarjeta, `DT-` está escrito delante de la caja. La caja, si no has puesto nombre, está vacía. No hay sección Avanzado ni calibración.
4. La primera vez, la página sale en el idioma del navegador (español si empieza por `es`, si no inglés). El interruptor ES/EN lo cambia y se recuerda. Todos los textos de la página tienen que cambiar, también avisos y errores.
5. En el pie, centrado, se lee «Soporte · DisparaTimer · disparafilm.com · Instagram». Soporte abre https://soportetimer.disparafilm.com y DisparaTimer abre https://disparatimer.disparafilm.com, en una pestaña nueva.
6. Junto a Bluetooth, la red de casa y la ampliadora hay un punto de color: verde si está conectado o encendida, naranja si está conectando, rojo si falló o no hay Bluetooth, y gris si la ampliadora está apagada o no hay red de casa.
7. En «Red Wi-Fi», la flecha de la lista no se pega al borde derecho: queda con el mismo margen que el texto a la izquierda.
8. Si el móvil dice que la página no es segura por ser `http` y no `https`, entra igual. La placa no tiene certificado: es su propia red.

## 4. Probar los relés

1. En la tarjeta «Test», pulsa «Test».
2. La ampliadora enciende y la luz de seguridad se apaga. El texto dice «Ampliadora encendida».
3. Pulsa otra vez «Test».
4. La ampliadora se apaga y la luz de seguridad vuelve. El texto dice «Ampliadora apagada».
5. Pulsa «5 segundos».
6. El botón se queda pulsado y el texto pasa a una cuenta atrás (5, 4, 3…). La ampliadora enciende. Al terminar, el botón vuelve a decir «5 segundos» y la ampliadora se apaga sola. La luz de seguridad hace lo contrario. El punto de la ampliadora se pone verde mientras está encendida y gris al apagarse.

## 5. La app que ya tienes

1. Abre la app de siempre, sin actualizarla.
2. Enfoca o dispara como haces siempre.
3. La ampliadora y la luz de seguridad se turnan, igual que antes.
4. Al terminar, déjalas como al principio: ampliadora apagada, luz de seguridad encendida. Si se quedó al revés, pulsa una vez más.

## 6. Otro nombre del aparato

Hazlo si tienes dos temporizadores en el mismo cuarto, o si quieres probar que el cambio se guarda. Escribe el nombre en la caja, sin `DT-`. Antes de guardar, la página avisa de que el móvil se va a desconectar. Confirma. La red pasa a llamarse `DT-` más ese nombre. Vuelve a conectarte (clave `DISPARAFILM`) y abre la página: el nombre tiene que seguir en la caja.

1. En «Nombre de tu DisparaTimer», cambia el nombre. Por ejemplo `Cuarto-2`. Si escribes un espacio, se convierte en un guion. No admite tildes ni otros signos.
2. Pulsa «Guardar». El temporizador no debería reiniciarse.
3. El nombre nuevo tiene que quedar en el recuadro. En Bluetooth se anuncia con ese nombre.
4. Para volver atrás, escribe el nombre de antes (o `DisparaTimer-` y las cuatro cifras) y guarda.

## 7. Wi-Fi de casa

1. En «Conecta DisparaTimer a tu red Wi-Fi», abre la lista de redes. Tiene que buscar sola y salir una lista. Elige tu red de 2,4 GHz, o «Otra red».
2. La contraseña se ve escrita (no aparece oculta). Si ya había una guardada, sale rellena. Escríbela o déjala, y pulsa «Guardar».
3. Espera un minuto y vuelve a entrar en la red del temporizador, o ábrelo desde el Wi-Fi de casa en `http://disparatimer.local`.
4. Si entró, la página dice «Conectado a» y el nombre de tu red.
5. Si no entró, el aviso dice el motivo: clave incorrecta, red no encontrada o se agotó el tiempo. No es la misma frase para los tres.
6. Para dejar de usar el Wi-Fi de casa, en la lista elige «Elige una red» (en blanco) y guarda.

## 8. Actualizaciones y fábrica

1. En «Buscar actualizaciones» se lee la versión instalada. Habla del programa del temporizador, no de MicroPython.
2. La tarjeta «Buscar actualizaciones» no se queda en «Mirando…». Si el temporizador no está en el Wi-Fi de casa, sale «Conecta DisparaTimer a tu red Wi-Fi para buscar actualizaciones.» Si está en el Wi-Fi de casa y no hay una versión más nueva, sale «Tienes la última versión (1.0.4)» con el número que tenga. Si hay una más nueva, sale «Hay una versión nueva: X.Y.Z», las notas de esa versión en el idioma de la página y el botón Actualizar. Si falla al momento, abre `http://192.168.4.1/api/diagnostico` y anota `detalle`, `errno` y `transcurrido_ms`. `tiempo` solo sale si de verdad esperó. `reloj` dice si la placa pudo ponerse en hora.
3. Si la búsqueda falla (no hay respuesta, memoria, o no se entiende), la página no dice que ya tienes la última versión. Sale «No he podido comprobar si hay actualizaciones», el motivo y el botón «Reintentar».
4. El interruptor «Recibir versiones de prueba» viene apagado. Si lo enciendes, busca también las versiones de prueba y vuelve a mirar enseguida. Nunca ofrece una versión más antigua que la instalada.
5. Ya no hay un botón de fábrica en la página. Si hace falta volver a los ajustes de fábrica, usa el cable en GP22 (apartado 9). La red vuelve a `DT-` y los 4 caracteres de la placa, con la clave `DISPARAFILM`. El programa sigue.

## 9. Si olvidas la clave (cable en GP22)

No está en la página. Solo hace falta si no puedes entrar a los ajustes.

1. Apaga el temporizador.
2. Une el pin GP22 con el GND que está entre GP22 y GP21.
3. Enchufa. El piloto parpadea.
4. Quita el cable.
5. Se borran el nombre, la clave, el Wi-Fi de casa y la calibración. El programa se queda. La red vuelve a ser `DT-` y los 4 caracteres de la placa, con la clave `DISPARAFILM`.

## 10. Instalar desde el Mac

Si la placa es nueva y no tiene sistema:

1. Haz doble clic en `Instalar DisparaTimer.command` con la Pico desenchufada, o enchufada sin el botón.
2. La ventana te pide el botón blanco. Desenchufa, mantén BOOTSEL, enchufa sin soltar y suelta.
3. No pulses teclas. Al abrir se ve el recuadro «Actualización de software · DisparaTimer» y la versión. Ella dice el modelo (Pico W o Pico 2 W), copia el sistema (con una barra de progreso, si hace falta) y luego el programa, también con barra y el nombre de cada archivo.
4. Al terminar, desenchufa el USB y enchufa la fuente de 5 V.
5. Repite las pruebas 1, 2 y 4.

Si el MicroPython estable más nuevo ya está (la placa de una instalación anterior). Hoy ese estable es el 1.29.0. Sin internet, el instalador compara con el 1.29.0:

1. Enchufa por USB. No pulses el botón blanco.
2. Haz doble clic en el instalador. Si tarda unos segundos en hablar con la placa, espera: lo reintenta solo. No hace falta desenchufar a la primera.
3. Tiene que decir «MicroPython 1.29.0 ya instalado, me salto ese paso» (el número es el que tiene la placa). Mientras copia el programa se ve una barra con el porcentaje y el archivo. Al final dice «Programa actualizado a la versión 1.0.4».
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
8. En la página de la placa, la versión tiene que ser `1.0.4`.

## Qué no puedes comprobar sin la placa

El ordenador donde se escribió este programa no tenía una Pico conectada.
Estas pruebas de la mesa son las que cierran el trabajo. Si el paso 4
o el paso 5 fallan, no sigas con el Wi-Fi de casa: anota qué viste.

## 12. Bluetooth con la app LightBlue

Sirve para comprobar que el temporizador se deja encontrar y controlar
por Bluetooth, sin programar nada. Puedes hacerlo en un iPhone o en un
Mac. La app LightBlue es gratuita.

La ampliadora tiene que estar apagada al empezar.

1. Enchufa el temporizador a su fuente de 5 V y espera unos segundos.
2. En el iPhone o el Mac, instala LightBlue si no la tienes (en el App Store se llama «LightBlue»). Ábrela.
3. En la lista de aparatos cercanos tiene que salir uno que se llama «DisparaTimer-» y cuatro letras o números (por ejemplo DisparaTimer-1A2B). Esos cuatro cambian de una placa a otra.
4. Púlsalo para conectarte. No pide clave ni emparejamiento.
5. Si tienes abierta la página de ajustes, el texto de Bluetooth pasa a decir «conectado», junto al mismo nombre.
6. En LightBlue busca el servicio UART. A veces aparece como «Nordic UART Service» o con un identificador que acaba en CCA9E. Dentro hay dos valores: uno para escribir (RX) y otro para recibir avisos (TX).
7. En el valor de avisos (TX, el que acaba en 0003, o el que dice Notify), pulsa para suscribirte. En LightBlue suele decir «Listen» o «Subscribe». Tiene que quedar escuchando.
8. En el valor de escritura (RX, el que acaba en 0002, o el que dice Write), elige enviar texto (UTF-8 o «UTF-8 string», no hexadecimal). Escribe exactamente VERSION, todo en mayúsculas y sin espacios, y envíalo. No pasa nada si no pones un salto de línea al final.
9. En el valor de avisos tiene que aparecer una respuesta que, junta, dice: OK VERSION 1.0.4 1 y el chip (rp2040 o rp2350). A veces llega en dos trozos, porque Bluetooth reparte los mensajes largos; los trozos juntos son esa frase. La ampliadora sigue apagada.
10. En el mismo valor de escritura, envía EXPONER 5 (así, con un espacio y el número 5, en texto). La ampliadora enciende. En los avisos llega primero OK EXPONER 5.000 y un número (son los milisegundos). A los cinco segundos la ampliadora se apaga sola y llega otro aviso que dice FIN 5.000.
11. Si te desconectas en LightBlue, el temporizador se vuelve a dejar encontrar con el mismo nombre. Otro teléfono puede entrar, pero solo uno a la vez.

Si no sale en la lista, acércate, confirma que la placa está enchufada y que en la página pone «Bluetooth: activo» con el nombre. El Wi-Fi sigue funcionando igual mientras usas el Bluetooth.

