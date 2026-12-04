# Protocolo DisparaTimer

Documento para quien programa la app del móvil. El temporizador es una
Raspberry Pi Pico W o Pico 2 W con MicroPython. La app no tiene que
distinguir el chip: la placa lo dice en la respuesta de versión.

- Puerto UDP: **5005**
- Dirección: la IP de la placa. En su propia red es `192.168.4.1`. También `http://disparatimer.local`, en la red propia y en la de casa.
- Texto UTF-8, una orden por paquete
- Las palabras de la orden van en ASCII, sin tilde
- La respuesta no lleva salto de línea al final
- Versión de este protocolo: **1**
- Firmware de esta entrega: **1.0.4**

DisparaTimer. © 2026 Disparafilm. Basado en el trabajo original de
[visogonzalez](https://github.com/visogonzalez/DisparaTimer) (GPL-3.0).
[App iOS](https://apps.apple.com/es/app/disparatimer/id6744536272) -
[App Android](https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer).

## 0. Dos idiomas, y cómo pasar al nuevo

La placa entiende **a la vez** el idioma viejo y el nuevo.

**Idioma viejo (las apps que ya están publicadas).** Es el de
`main.py` de visogonzalez: cualquier paquete UDP que no sea una orden
del idioma nuevo **intercambia los dos relés y no responde**. Así
siguen funcionando la app Android `com.ebookfrenzy.disparafilmtimer`
y la app iOS de Ángel (DisparaTimer 1.4.0, build 77, en el App Store).
El repositorio `angeldrj/Disparatimer` solo tiene el código 1.0 de
abril de 2025, así que no damos por conocidos otros mensajes: si no
reconocemos la orden, se hace el intercambio clásico.

**Idioma nuevo.** Una línea de texto por mensaje (`VERSION`, `EXPONER`,
`PARAR`, `ESTADO`, `FOCUS`). La consulta de presentación es `VERSION`. Si hay
respuesta `OK VERSION …`, la app usa el idioma nuevo. Si no hay
respuesta en unos 500 ms, la placa es antigua: la app usa el idioma
viejo, manda un segundo paquete para dejar la ampliadora apagada, y
puede decir a la persona que hay un programa nuevo. Cómo actualizar:
entrar en la red del temporizador y abrir `http://192.168.4.1`.

Las órdenes son siempre **una línea de texto UTF-8**. El mismo texto
vale por UDP (puerto 5005) y por Bluetooth (servicio Nordic UART).
No hace falta emparejar. Los ajustes de red y del programa siguen
en la página de la placa, no van por este idioma.

## 1. Cómo saber si la placa es nueva

La app abre **un solo** socket UDP y lo deja abierto. Las respuestas,
incluido el aviso de fin, vuelven a ese mismo socket. Si cada orden
sale por un socket nuevo, el aviso de fin se pierde.

1. Enviar el paquete `VERSION`.
2. Esperar unos 500 ms.
3. Si llega `OK VERSION …`, la placa es nueva: usar el modo exacto.
4. Si no llega nada, es una placa antigua. Esa placa intercambia los
   relés con cualquier paquete, también con `VERSION`. Hay que enviar
   **un segundo paquete cualquiera** (basta un byte) para dejar otra
   vez la ampliadora apagada, y seguir en el modo clásico.

Ejemplo del primer paquete, en hexadecimal: `56 45 52 53 49 4F 4E`

Respuesta de una placa nueva:

```text
OK VERSION 1.0.4 1 rp2040
```

Los tres datos, separados por un espacio, son:

| Campo | Significado |
| --- | --- |
| `1.0.4` | Versión del programa |
| `1` | Versión del protocolo |
| `rp2040` o `rp2350` | Chip. `rp2040` es Pico W. `rp2350` es Pico 2 W. |

Las órdenes de este documento siguen valiendo si el número de protocolo
sube. Una app que entienda el protocolo 1 puede usarlas con una placa
más nueva. Si no hay respuesta a `VERSION`, no intentar `EXPONER`:
esa palabra, en una placa antigua, solo intercambia los relés.

## 2. Estado de las luces

Al enchufar, y después de cada error, la ampliadora está apagada y la
luz de seguridad encendida.

| Orden o suceso | Ampliadora | Luz de seguridad |
| --- | --- | --- |
| Arranque | apagada | encendida |
| `EXPONER` aceptado | encendida | apagada |
| Se cumple el tiempo, o `PARAR` | apagada | encendida |
| Paquete que no es una orden | se invierten las dos | se invierten las dos |

`PARAR` no invierte: deja siempre la ampliadora apagada.
Un paquete clásico sí invierte, como el firmware original.

## 3. Órdenes

### `VERSION`

Sin más texto. No toca los relés.

```text
VERSION
```

```text
OK VERSION 1.0.4 1 rp2350
```

### `EXPONER 12.5`

El número son segundos. Vale el punto o la coma: `12.5` y `12,5`.
De 0,001 a 999,999 segundos. La placa cuenta el tiempo; la app no
debe volver a mover los relés hasta el fin o hasta `PARAR`.

Respuesta inmediata, con el tiempo pedido a 3 decimales y los
milisegundos reales de luz (ya con la calibración de la placa):

```text
OK EXPONER 12.500 12500
```

Si la calibración suma 50 ms, el tercer número es `12550`. El aviso
de fin sigue diciendo el tiempo que pidió la app, no el ajustado.

Cuando la luz se apaga, al mismo socket:

```text
FIN 12.500
```

La luz se apaga en la propia placa aunque el aviso `FIN` se pierda.
Si no llega, preguntar con `ESTADO`.

Errores, sin tocar la luz si ya había una exposición en curso:

```text
ERROR tiempo
ERROR ocupado
ERROR reles
ERROR reloj
```

`ocupado` significa que ya hay una exposición. Hay que `PARAR` antes
de pedir otra. Un número fuera de rango, negativo o mal escrito
responde `ERROR tiempo` y **no** entra en el modo clásico.

### `PARAR`

Corta la exposición y apaga la ampliadora. También vale si no había
ninguna: deja el estado seguro.

```text
PARAR
```

```text
OK PARAR
```

No llega un `FIN` después.

### `ESTADO`

```text
ESTADO
```

```text
OK ESTADO reposo
OK ESTADO manual
OK ESTADO exponiendo 3.200
```

| Texto | Qué está pasando |
| --- | --- |
| `reposo` | Ampliadora apagada, sin cuenta |
| `manual` | Ampliadora encendida sin cuenta (un paquete clásico la dejó así) |
| `exponiendo 3.200` | Quedan 3,2 segundos de una orden `EXPONER` |


### `FOCUS`

Enciende o apaga la ampliadora a mano, para enfocar, sin cuenta atrás.

```text
FOCUS
FOCUS ON
FOCUS OFF
```

```text
OK FOCUS on
OK FOCUS off
```

`FOCUS` y `FOCUS ON` encienden la ampliadora y apagan la luz de seguridad.
`FOCUS OFF` deja la ampliadora apagada y la luz de seguridad encendida.
Si había una exposición en marcha, se cancela (sin `FIN`) y luego se
aplica el foco.

No confundir con `FO` o `FO_OFF` del idioma viejo: esas siguen siendo
paquetes clásicos y no responden.

## 4. Modo clásico

Cualquier paquete que no empiece por `VERSION`, `EXPONER`, `PARAR`,
`ESTADO` o `FOCUS` intercambia los dos relés y **no responde**. Un paquete vacío
también. Es el comportamiento del `main.py` original: las apps que ya
están en los móviles siguen igual, sin actualización.

Ese intercambio clásico **solo se acepta desde la red del temporizador**
(`192.168.4.x` por defecto). Así las apps publicadas, que hablan con
`192.168.4.1`, siguen igual. Un paquete clásico que llegue por el Wi-Fi
de casa se ignora, para que un aviso de la red no encienda la
ampliadora. Las órdenes nuevas (`VERSION`, `EXPONER`, `PARAR`,
`ESTADO`, `FOCUS`) sí valen en las dos redes y por Bluetooth.

Si llega un paquete clásico en medio de un `EXPONER`, se cancela la
cuenta y además se intercambian los relés (el paquete clásico siempre
los intercambia). La ampliadora, que estaba encendida, queda apagada.

## 5. Actualizar el programa

El programa de DisparaTimer (no MicroPython) se mira en la página, en
la tarjeta «Programa». La placa lo comprueba ella misma solo si ya
entró en el Wi-Fi de casa.

La publicación está en:

```text
GET https://api.github.com/repos/disparafilmblog/disparatimer/releases?per_page=1
```

La página pide esa lista tanto para la versión estable como para las
de prueba. Si las pruebas están apagadas y lo único nuevo es una
versión de prueba, la placa mira después `releases/latest`. La
consulta no se hace dentro de la petición que pinta la página: la
página enseña lo local y la placa mira GitHub cuando está libre.

Si hay una versión más nueva, el botón Instalar pide a la placa que
baje los `.py` y los tres archivos comprimidos de la página (menos
`boot.py`), compruebe el SHA-256 y reinicie. `boot.py` solo se
instala por USB.

```text
POST /api/actualizacion/instalar
Content-Type: application/json

{"archivos": [{"nombre": "main.py", "url": "https://…", "sha256": "…"}]}
```

La placa apaga la ampliadora, cambia los archivos y se reinicia.
Respuesta `{"ok": true, "reinicio": true}`. Durante una exposición
responde 409 y `error: ocupado`.

Si el móvil está en la red del temporizador y la placa no tiene el
Wi-Fi de casa, ni el móvil ni la placa llegan a GitHub. La página lo
dice en unos segundos: «Conecta DisparaTimer a tu red Wi-Fi para
buscar actualizaciones.» No se queda en «Mirando…».

Si la placa sí está en el Wi-Fi de casa y no hay una versión más
nueva, la página dice «Tienes la última versión (1.0.4)», con el
número instalado. Si hay una más nueva, dice «Hay una versión nueva:
X.Y.Z», enseña las notas de esa publicación en el idioma de la página
(`## Español` / `## English` en el texto de la publicación) y aparece
el botón Actualizar. La lista pide solo la publicación más nueva
(`per_page=1`) para no llenar la memoria, y puede ofrecer una versión
de prueba más nueva si esa opción está encendida; nunca una más antigua.

Si la comprobación falla, la página no dice que ya tienes la última
versión. Sale «No he podido comprobar si hay actualizaciones», el
motivo y «Reintentar». `GET /api/actualizacion` y `GET
/api/diagnostico` devuelven el último error (`red`, `dns`, `tls`,
`tiempo`, `json`, `memoria`, `no_publicacion`, `http`, `sin_internet`),
más `codigo`, `detalle`, `mem_libre`, `notas_es`, `notas_en` y `prueba`.
`tls` es un fallo al abrir la conexión segura. `tiempo` es que el
servidor tardó demasiado. `detalle` lleva el número del fallo del
sistema cuando lo hay.

El instalador del Mac copia los archivos por el cable USB. No usa
esta página.

## 6. Página de la placa y Wi-Fi

`http://192.168.4.1` deja cambiar el nombre y la clave de su red, el
Wi-Fi de casa y probar los relés. Sirve para una persona; la app no
tiene que usarla. La calibración no se enseña en la página: se
conserva el valor guardado (de fábrica es 0). El cable de GP22 para
volver a los ajustes de fábrica, si se olvida la clave, está
explicado en `README.md` y en `docs/PRUEBAS.md`, no en esta página.

La red de casa se elige en una lista. «Actualizar» vuelve a buscar.
«Otra red (escribir a mano)» sirve si la lista no la muestra. El
nombre se recorta. La clave no: los espacios y los signos cuentan.
Una clave en blanco conserva la anterior.

Antes de entrar en casa la placa pone el país en España (canales 12
y 13), el nombre `disparatimer` y apaga el ahorro de energía del
chip. Apaga su propia red, entra en casa y luego vuelve a encender
su red en el mismo canal. El chip no puede usar dos canales a la vez.

Espera hasta 30 segundos y, si se le acaba el tiempo, lo intenta una
vez más. Si la clave es mala o la red no existe, para enseguida. La
página dice el motivo:

- clave incorrecta
- red no encontrada (tiene que ser de 2,4 GHz)
- se agotó el tiempo

Si entra, la página muestra la dirección de casa (por ejemplo
`192.168.1.40`). `http://disparatimer.local` vale tanto en la red del
temporizador (responde `192.168.4.1`) como en la de casa (responde la
dirección de casa).

La calibración se suma a los milisegundos de `EXPONER`. Un valor
positivo alarga la luz. `FIN` no cambia: sigue siendo el tiempo pedido.


## 7. Bluetooth

La placa anuncia el nombre `DisparaTimer-XXXX` (las cuatro últimas
cifras hexadecimales de su dirección) y el servicio Nordic UART
estándar:

- servicio: `6E400001-B5A3-F393-E0A9-E50E24DCCA9E`
- RX (escribir): `6E400002-…` (escritura con o sin respuesta)
- TX (avisos): `6E400003-…` (notificaciones)

No pide emparejamiento. Solo acepta un teléfono a la vez. Si se
desconecta, vuelve a anunciarse. El Wi-Fi (su red y la de casa) sigue
funcionando a la vez.

Se escribe la misma línea de texto en RX (con o sin salto de línea al
final). Las respuestas y los avisos (`OK …`, `FIN …`, cambios de
estado que ya contempla este idioma) salen por TX. Si un aviso no
cabe en un solo paquete (el tamaño por defecto es 20 bytes), llega en
varios trozos que, juntos, son el mismo texto que por UDP.

Una prueba a mano con la app LightBlue está en `docs/PRUEBAS.md`.

## 8. Qué no entra en este protocolo

Los pines GP4 (datos) y GP5 (reloj) quedan libres para una sonda de
luz en una fase posterior. No hay órdenes de medida. No hay que
reservar nada en la app todavía.

## 9. Ejemplo mínimo

```text
→ VERSION
← OK VERSION 1.0.4 1 rp2040

→ EXPONER 2.5
← OK EXPONER 2.500 2500

   … la ampliadora está encendida 2,5 s …

← FIN 2.500

→ ESTADO
← OK ESTADO reposo
```

Paquete clásico, el de las apps actuales, sea cual sea su contenido:

```text
→ (cualquier cosa que no sea una orden)
← (silencio; los dos relés se invierten)
```
