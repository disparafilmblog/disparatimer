# Guía para la app iOS de DisparaTimer

Para Ángel David Rodríguez (GitHub `angeldrj`), que mantiene la app iOS
en SwiftUI: repositorio `angeldrj/Disparatimer`, rama `port-release-v1.3`.

Esta guía describe el firmware oficial **2.0.0**. El tag `v2.0.0` apunta
al commit `90a0441707a8f101f4e507836809e64a3851c609`. La versión del
protocolo de texto sigue siendo **1**. El número de programa y el número
de protocolo no son lo mismo.

Todo lo que sigue sale del código de ese commit y de `docs/PROTOCOLO.md`.
Donde el documento y el código no dicen lo mismo, manda el código de
2.0.0 y aquí se avisa. Lo que no está hecho va marcado como **PENDIENTE**.

`docs/PROTOCOLO.md` todavía dice «Firmware de esta entrega: 1.0.4» y, en
el apartado de Bluetooth, un nombre `DisparaTimer-XXXX`. Eso ya no es
cierto en 2.0.0. `docs/PRUEBAS.md`, sección 12, repite ese nombre viejo
y el número 1.0.4. Las órdenes de texto de `docs/PROTOCOLO.md` sí siguen
valiendo: el código las implementa igual.

App publicada de la que habla el protocolo: DisparaTimer 1.4.0, build 77,
<https://apps.apple.com/es/app/disparatimer/id6744536272>. El protocolo
dice que el repositorio `angeldrj/Disparatimer` que se usó al escribirlo
solo tenía el código 1.0 de abril de 2025, así que la placa no da por
conocidos otros mensajes: lo que no reconoce lo trata como el idioma viejo.

Licencia del firmware: GNU GPL v3.0 únicamente. Basado en
<https://github.com/visogonzalez/DisparaTimer>.

---

## 1. Arquitectura de la placa, en lo que le importa a la app

La placa es una Raspberry Pi Pico W o una Pico 2 W, con MicroPython.
La app no elige el chip. Lo dice la placa en `OK VERSION`.

| Texto del chip | Placa |
| --- | --- |
| `rp2040` | Pico W. El texto de `os.uname().machine` contiene `RP2040` o `PICO`. |
| `rp2350` | Pico 2 W. Contiene `RP2350` o `PICO 2`. |
| `desconocido` | No se pudo leer, o el texto no encaja. |

Código: `firmware/dt_version.py`, `detectar_chip`.

Al arrancar, el programa (`firmware/dt_programa.py`) hace esto, en este
orden:

1. Apaga la ampliadora y deja la luz de seguridad encendida.
2. Lee `config.json` si existe. Si no, usa los valores de fábrica.
3. Enciende el punto de acceso Wi-Fi **antes** de intentar la red de casa,
   para que la página conteste sin esperar.
4. Abre UDP en el puerto 5005, en `0.0.0.0`.
5. Abre HTTP en el puerto 80, `listen(8)`.
6. Prepara el anuncio mDNS por la antena del punto de acceso y, si el
   puerto está libre, un socket UDP 5353 solo en la IP del punto de acceso.
7. Abre un DNS UDP en el puerto 53, en `0.0.0.0`.
8. Arranca Bluetooth (Nordic UART).
9. Entra en un solo bucle. No hay hilos. Atiende UDP, HTTP, mDNS, DNS,
   el fin de la exposición y Bluetooth, de uno en uno.

### Punto de acceso

El nombre de la red es `DT-` más un nombre. De fábrica, sin `config.json`:

- Red: `DT-DISPARATIMER`
- Clave: `DISPARAFILM`

La página no deja quitar el prefijo `DT-`. El nombre que escribe la
persona se recorta a letras, números y guiones, 20 caracteres como máximo.
El espacio y `_` pasan a `-`. El SSID resultante es `DT-` más ese nombre.
La clave de la red propia, si se cambia, tiene que medir entre 8 y 63
caracteres imprimibles (códigos 32 a 126). Una clave en blanco al guardar
**conserva la anterior**; no la borra.

Si el archivo es de una placa vieja y no trae nombre, el arranque usa
`DT-` y las cuatro cifras hexadecimales de la MAC del punto de acceso, y
lo guarda una vez. Ejemplo: `DT-1A2B`.

La dirección que el código usa cuando no puede leer `ifconfig` es
`192.168.4.1`. El firmware no escribe esa dirección: la lee de
`ap.ifconfig()[0]`. La máscara, cuando hace falta compararla y la placa
no la da, se toma como `255.255.255.0`. El servidor DHCP es el del punto
de acceso de MicroPython, no uno escrito en este repositorio. El comentario
de `firmware/dt_red.py` (`_dns_en_la_red_propia`) dice que ese DHCP anuncia
`192.168.4.1` a los móviles: reciben la IP del punto de acceso y la
máscara, no el DNS que usa la propia placa para salir a internet.

El hostname mDNS es fijo: `disparatimer`. No es el nombre de la red
`DT-…`. Cambiar el SSID no cambia `disparatimer.local`.

El país del chip se pone en `XX` antes de encender la radio, porque con
`ES` no se abren los canales 12 y 13. El ahorro de energía del chip se
apaga (`pm = 0xA11140`).

### Wi-Fi de casa

Opcional. Se guarda en `config.json` (`wifi_casa_nombre`,
`wifi_casa_clave`, `wifi_casa_activo`). Tiene que ser una red de 2,4 GHz.
El chip no usa dos canales a la vez: apaga su red, entra en la de casa y
vuelve a encender su red en el canal de casa.

Espera hasta 30 segundos (`ESPERA_CASA_MS`) y, si se le acaba el tiempo,
lo intenta una vez más. Si la clave es mala o la red no existe, para enseguida.
La página dice el motivo: clave incorrecta, red no encontrada, o tiempo
agotado. Si entra, `ip_casa` es la dirección que le dio el router de casa
(el protocolo pone de ejemplo `192.168.1.40`).

La placa **no comparte internet** con el móvil que está en `DT-`. No hay
código que reenvíe paquetes IP ni que haga NAT. El móvil en `DT-` llega a
la placa. No llega a internet a través de ella, aunque la placa sí esté
unida a la Wi-Fi de casa. La placa usa esa Wi-Fi para ella: mirar GitHub
y bajar una actualización.

### Relés

| Función | Pin |
| --- | --- |
| Ampliadora | GP16 |
| Luz de seguridad | GP17 |
| Vuelta a fábrica (cable, no es de la app) | GP22 |
| Sonda de luz, reservados | GP4 datos, GP5 reloj. **PENDIENTE**. No hay órdenes de medida. |

Al crear los relés, y al arrancar: ampliadora apagada, luz de seguridad
encendida. El LED de la Pico se queda encendido en reposo y parpadea cada
200 ms mientras hay una exposición.

### Página y OTA, en lo que le afecta a la app

`http://192.168.4.1` y `http://disparatimer.local` sirven la página de
ajustes. La app no tiene que reproducirla: el protocolo dice que los
ajustes de red y del programa siguen en la página. La API HTTP existe y
está descrita en la sección 6 por si la app quiere leer versión, estado
o nombre, o disparar una actualización.

La actualización del programa de DisparaTimer (no de MicroPython) la hace
la propia placa, y solo si ya está en la Wi-Fi de casa. Sin esa red, ni
el móvil ni la placa llegan a GitHub. `boot.py` no se actualiza por la
red: solo por USB, porque es el archivo que deshace un programa que no
arranca.

El instalador de ordenador copia por el cable. No usa la página. Cómo
probarlo está en la sección 8.

---

## 2. Placa antigua y placa nueva

### Qué hace la antigua

El `main.py` original está en el repositorio de Juan Carlos Viso, no en
este:

<https://github.com/visogonzalez/DisparaTimer/blob/master/Raspberry/main.py>

Hace solo esto:

- Enciende un punto de acceso llamado `DISPARA`, clave `DISPARAFILM`.
- Apaga la interfaz de estación. No se une a la Wi-Fi de casa.
- Abre un socket UDP y lo ata a `0.0.0.0`, puerto **5005**.
- Cualquier datagrama que llegue, sea cual sea su contenido, invierte
  los dos relés (GP16 y GP17). No responde nada.
- No hay servidor web, ni DNS, ni mDNS, ni Bluetooth, ni página, ni
  actualización.

El móvil cronometra. La placa solo obedece cada paquete como un
interruptor: un paquete enciende la ampliadora (y apaga la seguridad),
el siguiente las deja al revés. Por eso la app actual manda un paquete
al empezar la exposición y otro al terminar.

### Qué hace la nueva, con el idioma viejo todavía vivo

La 2.0.0 entiende **a la vez** el idioma viejo y el nuevo.

Un paquete que no es una orden nueva se llama «clásico». La placa
intercambia los dos relés y **no responde**. Un paquete vacío también.
Un paquete que no es UTF-8 también. Así siguen funcionando las apps ya
publicadas, que hablan con `192.168.4.1` puerto 5005.

Ese intercambio clásico **solo se acepta** si el origen está en la red
del temporizador (la misma subred que la IP del punto de acceso) o si
llega por Bluetooth. Un paquete clásico que llegue por la Wi-Fi de casa
se ignora: no invierte los relés y no responde. Así un aviso cualquiera
de la red de casa no enciende la ampliadora.

Las órdenes nuevas (`VERSION`, `EXPONER`, `PARAR`, `ESTADO`, `FOCUS`)
valen en las dos redes y por Bluetooth.

Si llega un clásico en medio de un `EXPONER`, se cancela la cuenta (no
habrá `FIN`) y además se intercambian los relés. La ampliadora, que
estaba encendida, queda apagada.

### Cómo detectar cuál es

La app abre **un solo** socket UDP y lo deja abierto toda la sesión.
Las respuestas, incluido `FIN`, vuelven a ese mismo socket y a ese mismo
puerto de origen. Si cada orden sale por un socket nuevo, el `FIN` se
pierde, porque la placa lo manda a la tupla `(ip, puerto)` de quien
pidió el `EXPONER`.

Pasos, tal como los escribe `docs/PROTOCOLO.md` sección 1. El código no
tiene un temporizador de 500 ms: ese tiempo es el que el documento pide
a la app.

1. Enviar el paquete cuyos bytes son `VERSION`, sin salto de línea.
   Hexadecimal: `56 45 52 53 49 4F 4E`.
2. Esperar unos 500 ms.
3. Si llega `OK VERSION …`, la placa es nueva. Usar el idioma nuevo.
   No enviar un segundo paquete: `VERSION` en la placa nueva no toca
   los relés, y un segundo paquete que no sea una orden sí los invertiría.
4. Si no llega nada, es una placa antigua. Esa placa ya invirtió los
   relés al recibir `VERSION`. Hay que enviar **un segundo paquete
   cualquiera** (basta un byte, por ejemplo `00`) para dejar otra vez
   la ampliadora apagada, y seguir en el modo clásico: la app cronometra
   y manda un paquete al empezar y otro al terminar.

No intentar `EXPONER` si no hubo respuesta a `VERSION`. En una placa
antigua esa palabra solo intercambia los relés.

Una app que entienda el protocolo 1 puede seguir usando estas órdenes
aunque el número de programa suba (`2.0.1`, `2.1.0`, …). El primer campo
después de `OK VERSION` es el programa. El segundo es el protocolo. Si
algún día el protocolo sube de 1, las órdenes de este documento siguen
valiendo; lo dice el propio protocolo.

### Compatibilidad con las dos

| | Placa antigua | Placa 2.0.0, idioma viejo | Placa 2.0.0, idioma nuevo |
| --- | --- | --- | --- |
| Quién cronometra | La app | La app | La placa |
| Qué se envía | Cualquier paquete al empezar y otro al terminar | Igual, pero solo desde la red `DT-` (o Bluetooth) | `EXPONER`, y nada más hasta `FIN` o `PARAR` |
| Respuesta | Ninguna | Ninguna | `OK …` y luego `FIN` |
| Dirección útil | La IP del punto de acceso `DISPARA` | `192.168.4.1` | `192.168.4.1` o `disparatimer.local` |
| Wi-Fi de casa | No existe | El clásico se ignora | Las órdenes nuevas sí valen |

Recomendación práctica: al conectar, probar siempre `VERSION`. Si hay
`OK VERSION`, no volver a mandar paquetes clásicos en esa sesión. Si no
hay respuesta, modo clásico, y no usar la Wi-Fi de casa para disparar:
en una placa nueva esos paquetes no harían nada, y en una antigua la
placa ni siquiera está en esa red.

---

## 3. Protocolo nuevo

### Transporte

- Un datagrama UDP por mensaje. Puerto de destino **5005**.
- La placa escucha en `0.0.0.0`. Contesta a la IP y al puerto de origen
  del datagrama (`udp.sendto` al `origen` de `recvfrom`).
- Texto UTF-8. Una orden por datagrama.
- El verbo se pasa a mayúsculas. `version` y `VERSION` son la misma orden.
- Las palabras de la orden van en ASCII, sin tilde. El verbo se separa
  del resto por espacios (cualquier blanco de Unicode que `split` corte).
- La respuesta no lleva salto de línea al final. No lleva `\0`.
- El mismo texto vale por Bluetooth. Ver la sección 5.
- Tamaño de lectura: la placa hace `recvfrom(1024)`. Un datagrama mayor
  se corta en lo que el sistema entregue; no está especificado un rechazo.
  Las órdenes de este protocolo caben holgadas en 1024 bytes.

No hay acuse de recibo de UDP por debajo del texto. Si el datagrama se
pierde, no llega ni `OK` ni `ERROR`. La placa no reintenta. **PENDIENTE**:
no hay una política de reintentos escrita en el firmware. La única espera
escrita es la de unos 500 ms tras `VERSION` (`docs/PROTOCOLO.md` sección 1).

Qué puede hacer la app sin inventar un protocolo nuevo:

- `VERSION`: un envío y 500 ms. Silencio = placa antigua.
- `EXPONER`: si no llega `OK` ni `ERROR` en un tiempo corto, no mandes un
  paquete clásico. Pregunta `ESTADO`. Si dice `exponiendo`, el primero sí
  llegó. Si dice `reposo`, se puede repetir el `EXPONER`. Si el primero
  llegó y repites `EXPONER`, la respuesta es `ERROR ocupado` y la
  exposición que ya corre sigue.
- `PARAR` y `ESTADO` se pueden repetir. `PARAR` con la ampliadora ya
  apagada no es un error: deja el estado seguro y responde `OK PARAR`.

### Quién cronometra

La placa. `firmware/dt_exposicion.py` programa `machine.Timer` con los
milisegundos ya calibrados. La luz se apaga en esa alarma aunque el
aviso `FIN` se pierda. El bucle principal solo envía `FIN` cuando ve que
la alarma ya cortó la luz. La app puede pintar una cuenta atrás, pero no
debe mover los relés hasta `FIN` o hasta `PARAR`.

El tiempo de luz real es el pedido más `ajuste_ms` (calibración guardada,
de fábrica 0, entre -2000 y +2000 ms). Un ajuste positivo alarga la luz.
Si la suma queda por debajo de 1 ms, la placa usa 1 ms. La calibración
no se enseña en la página: se conserva el valor guardado. `FIN` dice el
tiempo que pidió la app, no el ajustado.

### `VERSION`

No lleva más texto. No toca los relés.

```text
VERSION
```

```text
OK VERSION 2.0.0 1 rp2040
```

En una Pico 2 W el último campo es `rp2350`. Si no se reconoce el chip,
`desconocido`.

| Campo | Significado |
| --- | --- |
| `2.0.0` | Versión del programa (`firmware/dt_version.py`) |
| `1` | Versión del protocolo (`PROTOCOLO = 1`) |
| `rp2040` / `rp2350` / `desconocido` | Chip |

Si detrás del verbo hay cualquier cosa (`VERSION 1`), la respuesta es
`ERROR orden` y no se invierten los relés. No cae al modo clásico.

Hexadecimal del paquete de ida: `56 45 52 53 49 4F 4E`.

### `EXPONER`

```text
EXPONER 12.5
EXPONER 12,5
```

El número son segundos. Vale el punto o la coma. De 0,001 a 999,999
segundos incluidos. No vale un signo menos, ni letras, ni más de un
punto, ni un espacio dentro del número (`EXPONER 12 .5` es
`ERROR tiempo`).

Respuesta inmediata. El segundo número son los segundos pedidos, siempre
con 3 decimales. El tercero son los milisegundos reales de luz, ya con
la calibración, como entero:

```text
OK EXPONER 12.500 12500
```

Si `ajuste_ms` es 50, el tercero es `12550`. El aviso de fin sigue
diciendo el tiempo pedido:

```text
FIN 12.500
```

Ese `FIN` sale por el mismo socket UDP, al mismo `(ip, puerto)` que pidió
el `EXPONER`. Si en ese momento hay un teléfono unido por Bluetooth, el
mismo texto sale también por la característica TX. Si el `EXPONER` lo
pidió el Bluetooth, el `FIN` no sale por UDP: el destino guardado es el
Bluetooth, y el código no hace `sendto` en ese caso. Si el `EXPONER` lo
pidió la página HTTP, no hay destino UDP (`destino_fin` queda en `None`)
y el `FIN` solo sale por Bluetooth si hay un teléfono unido.

Errores. No tocan la luz si ya había una exposición en curso:

```text
ERROR tiempo
ERROR ocupado
ERROR reles
ERROR reloj
```

| Texto | Cuándo |
| --- | --- |
| `tiempo` | Vacío, mal escrito, o fuera de 0,001…999,999. No entra en el modo clásico. |
| `ocupado` | Ya hay una exposición. Hay que `PARAR` antes de pedir otra. |
| `reles` | No se pudieron mover los relés al encender. La placa intenta dejar la ampliadora apagada. |
| `reloj` | No se pudo programar el temporizador. La placa apaga la ampliadora. |

`ocupado` no apaga la exposición que ya iba.

### `PARAR`

Corta la exposición y apaga la ampliadora. También vale si no había
ninguna: deja el estado seguro (ampliadora apagada, seguridad encendida).
No llega un `FIN` después. Borra el destino del `FIN`.

```text
PARAR
```

```text
OK PARAR
```

`PARAR` con texto detrás (`PARAR ya`) responde `ERROR orden` y no corta.

### `ESTADO`

No toca los relés.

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
| `reposo` | Ampliadora apagada, sin cuenta. |
| `manual` | Ampliadora encendida sin cuenta. La dejó así un paquete clásico o un `FOCUS`. |
| `exponiendo 3.200` | Quedan 3,2 segundos de una orden `EXPONER`. Tres decimales. Es el tiempo que falta, no el pedido. |

`ESTADO` con texto detrás responde `ERROR orden`.

Si no llegó `FIN`, preguntar `ESTADO`. `reposo` significa que la luz ya
se apagó (o que nunca llegó a empezar).

### `FOCUS`

Enciende o apaga la ampliadora a mano, para enfocar, sin cuenta atrás.

```text
FOCUS
FOCUS ON
FOCUS OFF
```

También valen, en cualquier combinación de mayúsculas:

| Resto | Efecto |
| --- | --- |
| vacío, `ON`, `1`, `SI` | Encender |
| `OFF`, `0`, `NO` | Apagar |
| cualquier otra cosa | `ERROR orden` |

Respuesta:

```text
OK FOCUS on
OK FOCUS off
```

`on` y `off` van en minúscula en la respuesta, aunque la orden fuera `ON`.

Encender apaga la luz de seguridad. Apagar enciende la luz de seguridad.
Si había una exposición en marcha, se cancela **sin** `FIN` y luego se
aplica el foco.

No confundir con `FO` o `FO_OFF` del idioma viejo: no son verbos de esta
lista, así que son paquetes clásicos, no responden, y solo actúan desde
la red `DT-` o por Bluetooth.

### Estado de las luces

| Orden o suceso | Ampliadora | Luz de seguridad |
| --- | --- | --- |
| Arranque, y después de un error de relé o de reloj | apagada | encendida |
| `EXPONER` aceptado | encendida | apagada |
| Se cumple el tiempo, o `PARAR`, o `FOCUS OFF` | apagada | encendida |
| `FOCUS` / `FOCUS ON` | encendida | apagada |
| Paquete clásico | se invierten las dos | se invierten las dos |

### Ejemplo mínimo

```text
→ VERSION
← OK VERSION 2.0.0 1 rp2040

→ EXPONER 2.5
← OK EXPONER 2.500 2500

   … la ampliadora está encendida 2,5 s. La app no manda otro paquete …

← FIN 2.500

→ ESTADO
← OK ESTADO reposo

→ FOCUS
← OK FOCUS on

→ FOCUS OFF
← OK FOCUS off

→ PARAR
← OK PARAR
```

Paquete clásico, el de las apps actuales, desde la red `DT-`:

```text
→ (cualquier cosa que no sea una orden, incluso un byte)
← (silencio; los dos relés se invierten)
```

El mismo paquete, llegando desde la Wi-Fi de casa:

```text
→ (cualquier cosa que no sea una orden)
← (silencio; los relés no se mueven)
```

---

## 4. Descubrimiento

### En la red DT-

1. El móvil se une a la red `DT-…` con la clave (de fábrica,
   `DT-DISPARATIMER` / `DISPARAFILM`).
2. El DHCP del punto de acceso le da una dirección. La de la placa, la
   que hay que usar si no se resuelve el nombre, es la que devuelve
   `ifconfig` del punto de acceso. En el código, cuando esa lectura falla,
   se usa `192.168.4.1`.
3. UDP a esa IP, puerto 5005.
4. También vale el nombre `disparatimer.local`, que en esta red resuelve
   a la IP del punto de acceso.

El DNS de la placa (UDP 53) solo contesta a clientes de su propia subred
(`192.168.4.0/24` con la máscara por defecto):

| Pregunta | Respuesta |
| --- | --- |
| `A` de `disparatimer` o `disparatimer.local` | `192.168.4.1` (la IP del punto de acceso) |
| `AAAA` de esos mismos nombres | respuesta vacía, sin error (el nombre existe, no hay IPv6) |
| Cualquier otro nombre (`captive.apple.com`, `google.com`, …) | **no hay respuesta**. No es NXDOMAIN. El datagrama se tira. |

En el Mac y en el iPad, `.local` no se pregunta a ese DNS unicast. Se
pregunta por mDNS (multicast `224.0.0.251`, UDP 5353). Por eso el
firmware, además del DNS del puerto 53, anuncia el nombre por la antena
del punto de acceso. El anuncio es una trama Ethernet propia, porque el
filtro multicast del chip, en este controlador, apunta a la interfaz de
estación y no a la del punto de acceso. El socket Python de mDNS, si el
puerto 5353 está libre, escucha solo en la IP del punto de acceso, nunca
en `0.0.0.0`: un socket en `0.0.0.0` saldría por la ruta por defecto, que
con la Wi-Fi de casa conectada es esa otra red.

### En la Wi-Fi de casa

`disparatimer.local` tiene que resolver a la IP de casa (la de `ip_casa`
en `/api/estado`), no a `192.168.4.1`. Lo dice `docs/PROTOCOLO.md`
sección 6. El código elige la IP así (`ip_para` en `firmware/dt_mdns.py`):
si quien pregunta está en la subred del punto de acceso, anuncia la IP
del punto de acceso; si está en la subred de casa, anuncia la IP de casa.

El hostname es **siempre** `disparatimer`. No es el nombre escrito en la
página ni el SSID `DT-…`. Dos placas en la misma Wi-Fi de casa anuncian
el mismo nombre. **PENDIENTE**: no hay un nombre mDNS por aparato, ni un
registro TXT con el SSID, ni un nombre de instancia distinto. Para
distinguir varias placas hoy:

- Cada una tiene su SSID (`DT-CUARTOOSCURO`, `DT-TALLER`, …). El móvil se
  une a una red `DT-` y usa `192.168.4.1`. Ahí no hay ambigüedad: solo
  está esa placa.
- Por Bluetooth, el nombre anunciado es ese mismo SSID (sección 5).
- En la Wi-Fi de casa, `disparatimer.local` no dice cuál de las dos es.

### Servicios anunciados

Hay un servicio, y es el de la página web, no el del protocolo UDP.

En cada anuncio (`construir_anuncio`):

| Registro | Valor |
| --- | --- |
| A | `disparatimer.local` → la IP elegida según quién pregunta |
| PTR | `_http._tcp.local` → `DisparaTimer._http._tcp.local` |
| SRV | `DisparaTimer._http._tcp.local`, prioridad 0, peso 0, **puerto 80**, destino `disparatimer.local` |

No hay registro TXT. No hay servicio `_udp`. El puerto 5005 **no** sale
en mDNS. La app, después de resolver el nombre o de encontrar el servicio
HTTP, abre ella el UDP 5005 contra esa IP. El servicio HTTP sirve para
saber que ahí hay un DisparaTimer y para abrir la página; el disparo va
por UDP.

TTL de esos registros: 120 segundos. Al arrancar, la placa anuncia por
la antena del punto de acceso 15 veces, separadas 2 segundos, y después
cada 30 segundos. También contesta una pregunta mDNS de `disparatimer.local`
(tipo A o ANY) y una pregunta PTR de `_http._tcp.local`.

**PENDIENTE**: un tipo Bonjour propio (por ejemplo `_disparatimer._udp`)
con el puerto 5005 y el SSID en un TXT. No existe.

### Qué necesita iOS

La placa no pide ningún permiso. Los pide iOS la primera vez que la app
toca la red local.

- **Red local.** Hace falta `NSLocalNetworkUsageDescription` en
  `Info.plist`, con una frase que la persona entienda (por ejemplo, que
  la app habla con el temporizador de la ampliadora en la red Wi-Fi). Sin
  esa clave, la resolución de `disparatimer.local` y el UDP a una IP
  privada fallan en silencio o el sistema no enseña el diálogo.
- **Bonjour.** Si la app busca el servicio con `NWBrowser`, el tipo es
  `_http._tcp` (el único que la placa anuncia). Hay que listarlo en
  `NSBonjourServices`:

  ```xml
  <key>NSBonjourServices</key>
  <array>
    <string>_http._tcp</string>
  </array>
  ```

  No añadas un tipo que la placa no anuncia: el navegador se quedaría
  vacío.
- **Entitlement de multicast.** Hace falta
  `com.apple.developer.networking.multicast` solo si la app abre ella
  misma un socket multicast (paquetes mDNS a `224.0.0.251`, o
  `NWConnectionGroup`). No hace falta si la app se limita a lo que ya
  hace el sistema: `NWBrowser` para `_http._tcp`, y `NWConnection` (o
  `getaddrinfo`) hacia el nombre `disparatimer.local` o hacia
  `192.168.4.1`. La placa ya anuncia; la app no tiene que anunciar nada.
- **Network.framework.** Encaja con este firmware así:
  - En la red `DT-`, `NWConnection` UDP hacia `192.168.4.1` puerto 5005.
    Puedes saltarte el nombre.
  - En casa, primero resuelve `disparatimer.local` (el sistema usa mDNS)
    o busca `_http._tcp` con `NWBrowser`, quédate con la IP, y abre
    **una** `NWConnection` UDP al puerto 5005. No uses el puerto 80 del
    SRV para el disparo.
  - Deja esa conexión abierta. El `FIN` vuelve por ella. Cerrarla y abrir
    otra para la orden siguiente cambia el puerto de origen y el `FIN`
    se pierde.
  - `NWBrowser` puede dar varias instancias si hay varios aparatos que
    anuncian `_http._tcp` con el nombre `DisparaTimer`. Hoy todas se
    llaman igual. No hay un campo para elegir. **PENDIENTE** en el firmware.

El permiso de red local lo pide el sistema. La app no puede saltárselo.
Si la persona lo rechaza, `192.168.4.1` a veces sigue yendo (es una IP
literal de enlace local) y `disparatimer.local` no. Conviene probar los
dos caminos.

### La placa no da internet

No reenvía tráfico. No contesta a las pruebas de portal cautivo:

- Un DNS de `captive.apple.com`, `connectivitycheck.gstatic.com` y
  cualquier nombre que no sea `disparatimer` se ignora. No hay NXDOMAIN.
  El comentario en `firmware/dt_mdns.py` dice por qué: un NXDOMAIN hacía
  que el iPhone diera la red por rota y se fuera a datos móviles.
- No hay rutas HTTP especiales para `/hotspot-detect.html`,
  `/generate_204`, `/gen_204`, `/library/test/success.html`,
  `/connecttest.txt`, `/ncsi.txt` ni `/fwlink`. Esas peticiones, si
  llegan, caen en el 404 normal de la API:
  `{"ok": false, "error": "ruta"}`. No hay redirección a
  `http://192.168.4.1/`. El código de una redirección 302 sigue en
  `cabecera_respuesta`, pero ninguna ruta de la 2.0.0 devuelve 302.

Qué implica para la app: la persona no tiene que apagar los datos móviles
para quedarse en `DT-`. Ese era el fallo que se quitó en el camino a
2.0.0. La app no debe pedir «desactiva los datos». Tampoco debe abrir
`captive.apple.com` ni esperar un portal. La vía de la app es la IP o
`disparatimer.local`, puerto 5005.

El Mac no tiene datos móviles, así que este problema no se ve ahí. En el
iPhone, si una versión anterior de la placa redirigía la prueba de
internet, iOS marcaba la red como portal y el tráfico de la app se iba
por la red celular, y `192.168.4.1` dejaba de alcanzarse. Con 2.0.0 la
placa no da esa señal.

### Pocas conexiones a la vez

No hay un número máximo de «sesiones de app» escrito. Lo que sí hay:

- **Un solo bucle.** UDP, HTTP, mDNS, DNS y Bluetooth se atienden de uno
  en uno. Un datagrama que llegue mientras la placa atiende otra cosa
  puede perderse. El DNS lee como mucho cuatro datagramas por vuelta y el
  comentario dice que el búfer UDP es corto.
- **UDP.** Un solo socket. No hay conexión. Varios móviles pueden enviar,
  pero solo se guarda **un** destino para el `FIN`: el de quien hizo el
  `EXPONER` que está en curso. El segundo recibe `ERROR ocupado`.
- **HTTP.** `listen(8)` es la cola de aceptación, no ocho sesiones
  abiertas. Cada petición se contesta y el socket se cierra
  (`Connection: close`, HTTP/1.0). No dejes un `URLSession` con conexión
  persistente esperando eventos: no van a llegar por HTTP.
- **Bluetooth.** Un teléfono. Si llega un segundo, la placa lo
  desconecta y se queda con el primero. Al colgar, vuelve a anunciarse.

---

## 5. Bluetooth en el firmware 2.0.0

**Está implementado.** No está a medias. Arranca solo, en
`firmware/dt_programa.py`, con `dt_ble.crear(nombre_de_la_red)`. Si el
módulo `bluetooth` no existe o `arrancar` lanza, la radio queda inactiva
(`bluetooth: false` en `/api/estado`) y el Wi-Fi sigue. En un UF2 oficial
de MicroPython 1.29 el módulo `bluetooth` sí está; `aioble` no, y por eso
el firmware usa el módulo `bluetooth` con IRQ, no `aioble`.

El canal es el previsto: Nordic UART, el mismo texto que por UDP, sin
emparejar. Eso es lo que `docs/PROTOCOLO.md` sección 7 llama «canal
estándar compatible con Juan Carlos Viso». La diferencia con ese
documento es el **nombre** que se anuncia.

### Nombre que se ve al escanear

El nombre del anuncio es el SSID, el mismo de la Wi-Fi:

- De fábrica: `DT-DISPARATIMER`
- Si la persona lo cambió: `DT-` más el nombre (hasta 20 caracteres de
  letras, números y guiones)
- Placa vieja sin nombre guardado: `DT-` y cuatro hexadecimales de la MAC

No es `DisparaTimer-XXXX`. Esa cadena está en `docs/PROTOCOLO.md` y en
`docs/PRUEBAS.md` y **no** la genera `firmware/dt_ble.py`. La función
`nombre_anuncio` ignora la MAC y devuelve `DT-DISPARATIMER`; además, al
arrancar se le pasa `nombre_red`, así que el anuncio lleva el SSID real.

El anuncio principal (31 bytes como máximo) lleva las banderas LE
(`0x06`: descubrible general, sin BR/EDR) y el nombre completo (tipo
`0x09`). El UUID del servicio **no** va en ese anuncio: va en la
respuesta de exploración (scan response), tipo `0x07`, UUID de 128 bits
en little-endian. CoreBluetooth junta las dos al escanear. El intervalo
de anuncio es 500 ms (`500000` microsegundos).

Si se guarda un nombre nuevo en la página, `fijar_nombre` cambia el
anuncio. Si hay un teléfono unido, el nombre nuevo se aplica al
desconectarse.

### Servicio y características

| | UUID |
| --- | --- |
| Servicio Nordic UART | `6E400001-B5A3-F393-E0A9-E50E24DCCA9E` |
| RX, escribir (la app → la placa) | `6E400002-B5A3-F393-E0A9-E50E24DCCA9E` |
| TX, notificar (la placa → la app) | `6E400003-B5A3-F393-E0A9-E50E24DCCA9E` |

RX acepta escritura con respuesta y sin respuesta (`Write` y
`Write Without Response`). TX es solo notificaciones (`Notify`). No hay
indicaciones. No hay descriptores de fabricante extra.

La placa pide MTU 256 (`ble.config(mtu=256)`). Hasta que el central
negocia, trocea a 20 bytes (`MTU_DEFECTO`). Después del intercambio, el
tamaño de cada trozo es `MTU - 3`. El búfer de RX se intenta poner en
256 bytes.

### Formato, el mismo que UDP

Se escribe en RX la misma línea (`VERSION`, `EXPONER 2.5`, …). Con salto
de línea o sin él: si el escrito no termina en `\n` ni `\r`, el firmware
toma todo el búfer como una orden y lo vacía. Si mandas varias órdenes en
un escrito, sepáralas con `\n` o `\r`.

Las respuestas (`OK …`, `ERROR …`, `FIN …`) salen por TX **sin** salto de
línea, igual que por UDP. Llegan en uno o varios trozos. Juntos son el
texto. No hay un terminador. No esperes `\n` para dar la frase por
cerrada: no va a llegar, salvo en el aviso de más abajo. Hay que juntar
los trozos y reconocer el mensaje por su forma (`OK VERSION`, `OK EXPONER`,
`FIN`, `ERROR`, `OK PARAR`, `OK ESTADO`, `OK FOCUS`).

Un caso distinto: cuando la placa va a hablar con GitHub, apaga el
Bluetooth para dejar memoria al TLS. Si hay un teléfono unido, antes de
cortar escribe por TX este texto, y este sí lleva salto de línea:

```text
AVISO bluetooth\n
```

Luego desconecta y apaga la radio. Al terminar (bien o mal) la vuelve a
encender y a anunciar. La app tiene que aguantar ese corte si la persona
busca una actualización con el teléfono unido por Bluetooth. El Wi-Fi no
se apaga por esto.

El idioma clásico también vale por Bluetooth: un escrito que no sea una
orden invierte los relés y no hay respuesta por TX. No hace falta estar
en la red `DT-` para eso.

`FIN`: si hay un central conectado, el texto del fin se notifica por TX
aunque la exposición se hubiera pedido por UDP. Si se pidió por
Bluetooth, no sale por UDP.

### Emparejamiento

No hay. No pide clave, ni PIN, ni bonding. Cualquier central que escriba
en RX es aceptado, uno a la vez. El segundo `gap_disconnect`. Al
desconectarse, `_buffer` se tira y vuelve el anuncio.

### Permisos y CoreBluetooth, paso a paso

En `Info.plist`:

- `NSBluetoothAlwaysUsageDescription`. En iOS 13 y posteriores es la clave
  que el sistema enseña al usar `CBCentralManager`. Texto claro: la app
  se conecta al temporizador por Bluetooth.
- `NSBluetoothPeripheralUsageDescription` es la clave anterior a iOS 13.
  Si la app aún se publica para un iOS que la pida, pon la misma frase.
  No sustituye a la clave `Always` en los iOS nuevos.

No hace falta el permiso de Bluetooth para el camino Wi-Fi. Son
independientes. El firmware mantiene los dos a la vez, salvo el corte
`AVISO bluetooth` durante la búsqueda en GitHub.

Pasos con CoreBluetooth:

1. Crear `CBCentralManager`. Cuando el estado sea `.poweredOn`, escanear.
2. Escanear con el servicio
   `CBUUID(string: "6E400001-B5A3-F393-E0A9-E50E24DCCA9E")`.
   El nombre local del periférico (`advertisementData` clave
   `CBAdvertisementDataLocalNameKey`, o `peripheral.name`) es el SSID:
   `DT-DISPARATIMER` u otro `DT-…`. Úsalo para que la persona elija la
   placa si hay varias. El UUID del servicio llega en la scan response;
   filtrar el escaneo por ese UUID es más seguro que fiarse solo del nombre.
3. `connect`. No hay diálogo de emparejamiento. Si otro teléfono ya está
   dentro, este connect se cae: la placa desconecta al segundo.
4. En `didConnect`, `discoverServices` de ese UUID.
5. `discoverCharacteristics` de RX `6E400002-…` y TX `6E400003-…`.
6. En TX, `setNotifyValue(true)`. Sin esto no llega `OK`, ni `FIN`, ni
   `ERROR`.
7. Escribir la orden en RX como UTF-8. `writeValue(..., type: .withResponse)`
   o `.withoutResponse` valen los dos. `VERSION` puede ir sin `\n`.
8. En `didUpdateValueFor`, ir concatenando `characteristic.value`. Cada
   callback puede ser un trozo de 20 bytes o del tamaño negociado. Cuando
   el búfer concatenado sea una de las frases de la sección 3, consumirlo.
   No cortes por `\n`: las respuestas normales no lo traen. La única línea
   con `\n` es `AVISO bluetooth\n`.
9. Un `EXPONER` y esperar. Primero un `OK EXPONER 2.500 2500` (los números
   dependen de lo pedido y de `ajuste_ms`). Al acabar, `FIN 2.500`,
   partido o no en trozos.
10. En `didDisconnect`, se puede volver a conectar. La placa ya se está
    anunciando otra vez. Si el corte llegó justo después de `AVISO bluetooth`,
    era la búsqueda de actualización, no un fallo del disparo. La
    exposición, si estaba en curso, sigue en la placa: al reconectar,
    `ESTADO`.

El estado también se puede leer por HTTP, campos `bluetooth` (bool),
`bluetooth_nombre` (el SSID si la radio arrancó, cadena vacía si no),
`bluetooth_conectado` y `bluetooth_pausa` (true mientras está apagada
por el TLS).

---

## 6. API HTTP

Base: `http://192.168.4.1` o `http://disparatimer.local`. Puerto 80.
HTTP/1.0. `Connection: close`. CORS: `Access-Control-Allow-Origin: *`,
métodos `GET`, `POST`, `OPTIONS`, cabeceras `Content-Type`, `X-Archivo`,
`X-Sha256`, `X-Tamano`. `OPTIONS` de cualquier ruta responde 204 vacío.

El cuerpo JSON de una petición no puede pasar de 200000 bytes
(`MAX_CUERPO`); si no, 413.

Mientras la placa está instalando, cualquier ruta que no sea
`GET /api/actualizacion/instalar` responde 409:

```json
{"ok": false, "error": "ocupado"}
```

El disparo con tiempo, para la app, es el UDP (o el Bluetooth).
`POST /api/exponer` existe, enciende la luz y **no** tiene a quién mandar
`FIN` por HTTP. No lo uses como canal de la exposición.

### `GET /api/estado`

No lleva cuerpo. Ejemplo real de campos (los valores dependen de la placa):

```json
{
  "version": "2.0.0",
  "version_vista": "2.0.0",
  "protocolo": 1,
  "chip": "rp2040",
  "estado": "reposo",
  "aviso_red": "",
  "motivo_red": "",
  "ip_propia": "192.168.4.1",
  "ip_casa": "",
  "wifi_casa_conectada": false,
  "bluetooth": true,
  "bluetooth_nombre": "DT-DISPARATIMER",
  "bluetooth_conectado": false,
  "bluetooth_pausa": false,
  "nombre_red": "DT-DISPARATIMER",
  "nombre": "",
  "wifi_casa_nombre": "",
  "clave_red": "DISPARAFILM",
  "wifi_casa_clave": "",
  "clave_red_puesta": true,
  "wifi_casa_clave_puesta": false,
  "mdns": "disparatimer.local",
  "sufijo": "1A2B",
  "versiones_prueba": false
}
```

`estado` es el mismo texto que tras `OK ESTADO`, sin el prefijo: `reposo`,
`manual`, o `exponiendo 3.200`.

`version_vista` es el número para enseñar. Si la versión fuera de prueba
(`2.0.5-beta`, o el flag de prueba), aquí diría `2.0.5 beta`. En la 2.0.0
estable no lleva la palabra beta.

`mdns` es siempre la cadena `disparatimer.local`. No cambia con el nombre.

`nombre` es el sufijo que la persona escribió, sin `DT-`. Vacío en fábrica.
`nombre_red` es el SSID completo.

La página enseña las claves en claro. Por eso `clave_red` y
`wifi_casa_clave` vienen en este JSON. Un campo de clave vacío al guardar
conserva la anterior. Si la app no va a guardar ajustes, no hace falta
mostrar la clave.

Si acaba de instalar y la persona aún no ha pulsado Aceptar en la página,
puede venir `"actualizado": "2.0.0"`. Si la última instalación falló:
`instalacion_error`, `instalacion_archivo`, `instalacion_detalle`.

`aviso_red` es una frase en español cuando la Wi-Fi de casa falló.
`motivo_red` es el código corto (`clave`, red no encontrada, tiempo).

### `GET /api/redes`

Lista de nombres de redes de 2,4 GHz que ve la placa. Puede tardar,
porque el escaneo bloquea el mismo bucle.

```json
{"redes": ["MiWifi", "Otra"]}
```

### `GET /api/actualizacion` y `POST /api/actualizacion`

`GET` no fuerza una búsqueda nueva: si ya hay un resultado guardado, lo
devuelve. `POST` con cuerpo vacío, o `POST` con `{"forzar": true}`, pide
otra búsqueda.

Si la placa está en la Wi-Fi de casa, **no** espera a GitHub dentro de
esta petición. Responde enseguida y mira cuando el bucle está libre:

```json
{
  "internet": true,
  "pendiente": true,
  "version_local": "2.0.0",
  "version_remota": "",
  "hay_nueva": false,
  "archivos": [],
  "error": "",
  "codigo": 0,
  "detalle": "",
  "notas_es": "",
  "notas_en": "",
  "prueba": false,
  "versiones_prueba": false
}
```

Hay que volver a pedir `GET /api/actualizacion` hasta que `pendiente` sea
falso. Mientras tanto la placa puede apagar el Bluetooth (sección 5).

Sin Wi-Fi de casa, la respuesta no se queda en «mirando». Sale enseguida,
por ejemplo:

```json
{
  "internet": false,
  "pendiente": false,
  "version_local": "2.0.0",
  "version_vista": "2.0.0",
  "version_remota": "",
  "remota_vista": "",
  "hay_nueva": false,
  "archivos": [],
  "error": "sin_internet",
  "codigo": 0,
  "detalle": "",
  "notas_es": "",
  "notas_en": "",
  "prueba": false,
  "versiones_prueba": false
}
```

Cuando la búsqueda termina bien y no hay nada más nuevo:

`hay_nueva` es `false`, `error` es `""`, `version_remota` es la que vio
(puede ser la misma `2.0.0`). La página, en ese caso, dice que ya tienes
la última, con el número instalado.

Cuando hay una más nueva, `hay_nueva` es `true`, `version_remota` es el
número (por ejemplo `2.0.1`), `remota_vista` es el texto para enseñar,
`prueba` es `true` si esa publicación es del canal de prueba, y
`notas_es` / `notas_en` son el trozo de las notas de GitHub bajo
`## Español` o `## English`. `archivos` es la lista que luego haría
falta para instalar (nombre, url, sha256). La placa no baja el JSON
grande de la API de GitHub: lee un `MANIFIESTO.txt` pequeño.

Errores posibles en `error`, si la comprobación falla. En ese caso la
placa **no** dice que ya estás al día:

`red`, `dns`, `tls`, `tiempo`, `json`, `memoria`, `no_publicacion`,
`http`, `sin_internet`.

`tls` es un fallo al abrir la conexión segura. `tiempo` es que el
servidor tardó. `detalle` lleva el tipo de la excepción y sus argumentos
cuando los hay. `codigo` es el HTTP remoto si lo hubo. `no_publicacion`
sale con HTTP 401, 403 o 404 del remoto.

De dónde lee:

- Estable: `https://github.com/disparafilmblog/disparatimer/releases/latest/download/MANIFIESTO.txt`
- Canal de prueba, solo si `versiones_prueba` está guardado a verdadero
  y no hay un `manifiesto.url` de laboratorio: primero
  `https://github.com/disparafilmblog/disparatimer/releases/download/prueba/MANIFIESTO.txt`
  y después la estable. Se queda con la más nueva. Una beta del mismo
  número no cuenta como más nueva que la estable de ese número.
- El archivo del manifiesto, línea 1: el número (`2.0.0`). Línea 2: `0`
  si es estable, `1` si el número lleva `beta` o un guion. El empaquetador
  (`herramientas/empaquetar.py`) pone ese `0` o `1` al preparar la
  publicación. La 2.0.0 lleva `0`. El interruptor «versión de prueba» de
  la acción de GitHub es otra cosa: marca la release como prerelease y,
  si está encendido, también publica el tag `prueba`. No cambia la línea 2;
  la línea 2 sale del número.

`versiones_prueba` se guarda con `POST /api/ajustes` y el campo
`"versiones_prueba": true` o `false`.

### `POST /api/actualizacion/instalar`

Solo con la placa en casa, y sin una exposición en curso (si la hay, 409
`ocupado`). En 2.0.0 el camino normal no baja dentro de esta petición:
guarda el encargo y responde reinicio. El cuerpo puede ser el plan que
devolvió la búsqueda. Si no se manda lista, usa la última publicación
guardada.

Respuesta cuando acepta el encargo:

```json
{"ok": true, "pendiente": true, "reinicio": true}
```

La placa apaga la ampliadora, espera unos 2 segundos y se reinicia. Al
volver, baja los archivos, comprueba el SHA-256 y cambia el programa.
`boot.py` no va en esa lista.

Otras respuestas: `{"ok": false, "error": "sin_nueva"}` si no hay nada
más nuevo o si pides instalar el mismo número que ya corre;
`{"ok": false, "error": "vacio"}` (HTTP 400) si el plan no sirve.

`GET /api/actualizacion/instalar` mientras baja:

```json
{
  "ok": true,
  "pendiente": true,
  "hecho": 1,
  "total": 12,
  "estado": "bajando",
  "version": "2.0.0"
}
```

`estado` también puede ser `descargada` o `error`. Esos campos salen de
`_respuesta_instalacion`.

### `GET /api/diagnostico`

El último resultado de la búsqueda, más `version`, `version_vista`,
`chip`, `wifi_casa_conectada`, `versiones_prueba` y `mem_libre` (bytes
libres tras un `gc.collect()`). Los `archivos` quedan reducidos a la
lista de nombres.

### `POST /api/ajustes`

JSON con los campos que se quieren cambiar. Los que no vienen se quedan.
Clave vacía = conservar la anterior.

Ejemplo para guardar el nombre y la red de casa, sin tocar la clave de
la red propia:

```json
{
  "nombre": "CUARTO",
  "wifi_casa_nombre": "MiWifi",
  "wifi_casa_clave": "clave-de-casa"
}
```

Respuesta:

```json
{"ok": true, "reinicio": true, "nombre": "CUARTO", "nombre_red": "DT-CUARTO"}
```

`reinicio` es verdadero si cambió el SSID, la clave propia, el nombre de
casa, la clave de casa o el flag de casa. Entonces la placa reinicia a
los 2 segundos. Errores HTTP 400: `json`, `nombre`, `nombre_red`,
`clave_red`, `wifi_casa_nombre`, `wifi_casa_clave`.

El nombre `CUARTO` pasa el filtro (letras, números, guiones, máximo 20).
El SSID queda `DT-CUARTO`. `disparatimer.local` no cambia.

### `POST /api/reles`

No vale durante una exposición (409 `ocupado`).

```json
{"accion": "ampliadora_on"}
```

`accion` puede ser `ampliadora_on`, `ampliadora_off` o `intercambiar`.
Otra cosa: 400 `accion`. JSON malo: 400 `json`.

```json
{"ok": true, "estado": "manual"}
```

### `POST /api/exponer` y `POST /api/parar`

```json
{"segundos": 2.5}
```

De 0,001 a 999,999. Si no, 400 `tiempo`. Si ya hay una exposición, 409
con `error` `ocupado` (u otro motivo de `iniciar`, como `reles` o
`reloj`).

```json
{"ok": true, "milisegundos": 2500}
```

No hay `FIN` por este canal. `POST /api/parar` no lleva cuerpo útil.
Responde `{"ok": true, "estado": "reposo"}` y corta la cuenta.

### `POST /api/reiniciar` y `POST /api/fabrica`

`/api/reiniciar` apaga la ampliadora y responde
`{"ok": true, "reinicio": true}`, y reinicia.

`/api/fabrica` borra `config.json` (nombre, claves, Wi-Fi de casa,
calibración, canal de prueba) y reinicia. No lo llames sin una
confirmación muy clara: la persona se queda con `DT-DISPARATIMER` /
`DISPARAFILM` y sin la red de casa. El cable en GP22, explicado en
`README.md` y `docs/PRUEBAS.md`, hace lo mismo al arrancar. No es una
orden de la app.

### `POST /api/actualizacion/aceptar`

Borra el aviso de «acabas de actualizar». `{"ok": true}`.

### Página

`GET /` devuelve el HTML comprimido con gzip (`Content-Encoding: gzip`,
`Cache-Control: no-cache`). `GET /app.js` y `GET /estilos.css` igual.
`GET /favicon.ico` es 404 vacío. Cualquier otra ruta:

```json
{"ok": false, "error": "ruta"}
```

HTTP 404.

---

## 7. Cambios recomendados en la app iOS, por prioridad

1. **Dejar un solo socket UDP abierto** toda la sesión con esa placa.
   El `FIN` vuelve a ese origen. Un socket nuevo por orden pierde el fin.
2. **Detectar la placa con `VERSION`** y 500 ms, como la sección 2. Si
   hay `OK VERSION`, no mandar nunca un paquete clásico en esa sesión.
   Si no hay respuesta, un segundo paquete de un byte para apagar la
   ampliadora, y seguir cronometrando en la app como hasta ahora.
3. **En la placa nueva, la app no cronometra la luz.** Manda
   `EXPONER <segundos>`, espera `OK EXPONER`, y no toca los relés hasta
   `FIN` o hasta que la persona pulse parar (`PARAR`). La cuenta atrás de
   la pantalla puede ser local, pero la luz la corta la placa aunque el
   `FIN` se pierda. Si pasa un margen y no llegó `FIN`, `ESTADO`.
4. **No disparar en clásico desde la Wi-Fi de casa.** En la 2.0.0 esos
   paquetes se ignoran. El camino de casa es el idioma nuevo, a la IP de
   `disparatimer.local`, puerto 5005.
5. **Dos caminos de descubrimiento, y no mezclarlos.**
   - Unido a `DT-…`: UDP a `192.168.4.1` puerto 5005. No hace falta el nombre.
   - Unido a la Wi-Fi de casa: resolver `disparatimer.local` o buscar
     `_http._tcp`, y abrir UDP 5005 contra esa IP. El puerto del SRV es
     80; no disparar por ahí.
   - Varias placas en casa: el nombre mDNS no las distingue. **PENDIENTE**
     en el firmware. Hoy se distinguen por el SSID `DT-…` (uniéndose a esa
     red) o por el nombre Bluetooth, que es el mismo SSID.
6. **Info.plist.** `NSLocalNetworkUsageDescription`. `NSBonjourServices`
   con `_http._tcp` si usas `NWBrowser`. La entitlement de multicast solo
   si abres tú el multicast; con `NWBrowser` y `NWConnection` no hace falta.
   No pidas a la persona que apague los datos móviles.
7. **Bluetooth como segundo camino, no como sustituto a medias.** Mismas
   frases que por UDP. Notificaciones de TX activadas. Juntar trozos sin
   esperar `\n`. Un teléfono a la vez. Aguantar `AVISO bluetooth` y la
   desconexión mientras la placa mira GitHub; al volver, `ESTADO`.
   `NSBluetoothAlwaysUsageDescription`. El nombre a enseñar es `DT-…`, no
   `DisparaTimer-XXXX`.
8. **HTTP para leer, no para exponer.** `GET /api/estado` da versión,
   chip, `estado`, IPs y el nombre de la red. La exposición con `FIN` va
   por UDP o Bluetooth. `POST /api/exponer` no avisa el fin.
9. **Enseñar `version` y el protocolo** que vinieron en `OK VERSION`
   (`2.0.0` y `1`). Si el protocolo fuera mayor que 1, las órdenes de
   esta guía siguen siendo válidas; no bloquees la app solo porque el
   programa sea más nuevo.
10. **PENDIENTE, no lo construyas todavía encima de un protocolo que no
    existe:** órdenes de la sonda de luz (GP4/GP5), un servicio Bonjour
    `_udp` con el puerto 5005, un nombre mDNS distinto por placa, y una
    pantalla de ajustes por Bluetooth. Los ajustes siguen en la página.
    `docs/PENDIENTES.md` pide esa pantalla para la app Android; no está
    hecha en el firmware como un protocolo aparte. La API de la sección 6
    ya permite leer y guardar ajustes por HTTP si más adelante se quiere.

---

## 8. Cómo probar

### Tener la 2.0.0 en la placa

Por OTA, desde una placa que ya tenga un firmware de este repositorio
(el idioma nuevo y la página):

1. En la página, une la placa a la Wi-Fi de casa.
2. Abre la tarjeta del programa. Sin la Wi-Fi de casa dirá que hay que
   conectarla. No se queda en «Mirando…».
3. La estable se lee de
   `releases/latest/download/MANIFIESTO.txt`. Para la 2.0.0 la línea 1 es
   `2.0.0` y la línea 2 es `0`.
4. El canal de prueba es el interruptor «Recibir versiones de prueba».
   Lee el tag `prueba`
   (`releases/download/prueba/MANIFIESTO.txt`) y se queda con la más nueva
   entre esa y la estable. Una publicación de prueba no sustituye a Latest
   si el interruptor está apagado. Para probar la oficial no hace falta
   encenderlo.
5. Si ofrece una versión más nueva, Instalar. La ampliadora se apaga, la
   placa reinicia y baja los archivos. No quites la alimentación.
   `boot.py` no se toca.

Por cable, sin depender de la red de casa: el instalador de ordenador.
`docs/instalador-compartido/LEEME-PRIMERA-VEZ.md` describe los archivos
`Instalar-DisparaTimer-macOS.zip`, `Instalar-DisparaTimer-Windows.exe` e
`Instalar-DisparaTimer-Linux`. En la release que genera
`herramientas/empaquetar.py` el zip de Mac se llama
`Instalar-DisparaTimer-mac.zip` (junto a `firmware.zip`, `MANIFIESTO.txt`
y `SHA256SUMS.txt`). Cómo se publica: `docs/PUBLICAR.md`. Esta guía no
publica nada.

Comprobar el número: `GET http://192.168.4.1/api/estado` y mirar
`"version": "2.0.0"`, o el paquete UDP `VERSION` y la respuesta
`OK VERSION 2.0.0 1 rp2040` (o `rp2350`).

### Herramientas

Desde un ordenador unido a la red `DT-`:

```text
nc -u 192.168.4.1 5005
```

Escribe `VERSION` y pulsa intro. `nc` manda el salto de línea. La placa
lo recorta con `strip`, así que vale. Tiene que volver
`OK VERSION 2.0.0 1 …` sin invertir los relés. Luego `ESTADO`, `FOCUS`,
`FOCUS OFF`, `EXPONER 2`, y a los dos segundos `FIN 2.000`. No cierres
`nc` entre el `EXPONER` y el `FIN`: es el mismo socket.

`dns-sd`, en el Mac, unido a `DT-`:

```text
dns-sd -G v4 disparatimer.local
dns-sd -B _http._tcp local
dns-sd -L DisparaTimer _http._tcp local
```

La dirección tiene que ser `192.168.4.1`. El puerto del servicio tiene
que ser 80. Unido a la Wi-Fi de casa, la misma orden `-G` tiene que dar
la IP de casa, no `192.168.4.1`.

LightBlue (App Store, «LightBlue»), en el iPhone o en el Mac, para el
Bluetooth. Los pasos de `docs/PRUEBAS.md` sección 12 sirven, con estos
cambios respecto a ese texto:

- El nombre en la lista es `DT-DISPARATIMER` (o el SSID configurado), no
  `DisparaTimer-` y cuatro cifras.
- La respuesta a `VERSION` es `OK VERSION 2.0.0 1` y el chip, no `1.0.4`.
- El resto (servicio que acaba en `CCA9E`, RX `…0002`, TX `…0003`,
  suscribirse al TX, escribir `VERSION` y `EXPONER 5` en UTF-8, un solo
  teléfono) es el del firmware actual.

No hace falta una app para ver la página: Safari, `http://192.168.4.1`
y `http://disparatimer.local`, con los datos móviles encendidos.

### Lista de comprobaciones

1. Placa antigua, si aún tienes una con el `main.py` de Viso: un paquete
   cualquiera a su puerto 5005 invierte los relés y no responde. `VERSION`
   también los invierte. El segundo paquete los deja apagados. La app
   cronometra.
2. Placa 2.0.0 en `DT-`: `VERSION` responde `OK VERSION 2.0.0 1` y el
   chip, y la ampliadora no se mueve.
3. `EXPONER 2.5` responde `OK EXPONER 2.500 2500` (el último número sube
   si hay calibración). A los 2,5 s llega `FIN 2.500` con el socket
   todavía abierto. La luz se apaga aunque tapes el Wi-Fi a mitad: la
   placa no espera a la app.
4. Un segundo `EXPONER` mientras el primero corre responde
   `ERROR ocupado` y el primero sigue.
5. `PARAR` a mitad responde `OK PARAR`, apaga, y no llega `FIN`.
6. `ESTADO` en reposo, en foco (`manual`) y a mitad de una exposición
   (`exponiendo` y tres decimales).
7. Un paquete `HOLA` desde `DT-` invierte los relés y no responde. El
   mismo `HOLA` desde la Wi-Fi de casa no hace nada.
8. `disparatimer.local` en `DT-` es `192.168.4.1`. En casa, es la IP de
   casa. El SSID puede ser otro; el nombre `.local` no cambia.
9. Con los datos del iPhone encendidos, unido a `DT-`, Safari abre
   `http://192.168.4.1`. La placa no abre un portal ni contesta a
   `captive.apple.com`.
10. Bluetooth: LightBlue ve `DT-…`, conecta sin clave, TX suscrito, RX
    recibe `VERSION` y contesta. Un segundo teléfono no se queda conectado.
11. `GET /api/estado` muestra `"version": "2.0.0"` y `"mdns": "disparatimer.local"`.
12. Dos placas en la misma Wi-Fi de casa: las dos responden al mismo
    nombre. No es un fallo de la app. Está **PENDIENTE** en el firmware.

---

## 9. Ficheros que conviene leer

Todos en el tag `v2.0.0`
(`90a0441707a8f101f4e507836809e64a3851c609`), repositorio
`disparafilmblog/disparatimer`.

| Para qué | Ruta |
| --- | --- |
| Protocolo de texto. Ojo: el número de firmware y el nombre Bluetooth de ese archivo están viejos | `docs/PROTOCOLO.md` |
| Esta guía | `docs/GUIA-APP-IOS.md` |
| Prueba manual de Bluetooth. Mismo aviso de nombre y versión | `docs/PRUEBAS.md` |
| Cómo se publica, y que `boot.py` no va por la red | `docs/PUBLICAR.md` |
| Instalador de ordenador | `docs/instalador-compartido/LEEME-PRIMERA-VEZ.md` |
| Lo que aún no está hecho (sonda, ajustes en la app Android) | `docs/PENDIENTES.md` |
| Número `2.0.0` y protocolo `1`, y el chip | `firmware/dt_version.py` |
| Gramática de las órdenes y el texto de cada respuesta | `firmware/dt_protocolo.py` |
| Qué hace cada orden, el clásico solo en la red propia, y a quién va el `FIN` | `firmware/dt_ordenes.py` |
| Quién cuenta el tiempo y cuándo se apaga la luz | `firmware/dt_exposicion.py` |
| Pines de los relés | `firmware/dt_reles.py` |
| UDP 5005, HTTP 80, el bucle, el `FIN` también por Bluetooth | `firmware/dt_programa.py` |
| SSID `DT-`, clave de fábrica, qué se guarda | `firmware/dt_config.py` |
| Punto de acceso, Wi-Fi de casa, hostname `disparatimer` | `firmware/dt_red.py` |
| mDNS, DNS del puerto 53, y por qué no se contesta a `captive.apple.com` | `firmware/dt_mdns.py` |
| Nordic UART, UUIDs, troceo, un solo teléfono | `firmware/dt_ble.py` |
| Rutas HTTP y el JSON de estado | `firmware/dt_rutas.py` |
| HTTP/1.0, CORS, cierre de cada conexión | `firmware/dt_http.py` |
| De dónde sale el manifiesto y el flag `0`/`1` | `firmware/dt_actualizacion.py` y `herramientas/empaquetar.py` |
| El `main.py` antiguo, en el otro repositorio | <https://github.com/visogonzalez/DisparaTimer/blob/master/Raspberry/main.py> |

Enlaces directos al tag:

- <https://github.com/disparafilmblog/disparatimer/blob/v2.0.0/docs/PROTOCOLO.md>
- <https://github.com/disparafilmblog/disparatimer/blob/v2.0.0/firmware/dt_protocolo.py>
- <https://github.com/disparafilmblog/disparatimer/blob/v2.0.0/firmware/dt_ordenes.py>
- <https://github.com/disparafilmblog/disparatimer/blob/v2.0.0/firmware/dt_ble.py>
- <https://github.com/disparafilmblog/disparatimer/blob/v2.0.0/firmware/dt_mdns.py>
- <https://github.com/disparafilmblog/disparatimer/blob/v2.0.0/firmware/dt_rutas.py>
