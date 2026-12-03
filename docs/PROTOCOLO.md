# Protocolo DisparaTimer

Documento para quien programa la app del móvil. El temporizador es una
Raspberry Pi Pico W o Pico 2 W con MicroPython. La app no tiene que
distinguir el chip: la placa lo dice en la respuesta de versión.

- Puerto UDP: **5005**
- Dirección: la IP de la placa. En su propia red es `192.168.4.1`
- Texto UTF-8, una orden por paquete
- Las palabras de la orden van en ASCII, sin tilde
- La respuesta no lleva salto de línea al final
- Versión de este protocolo: **1**
- Firmware de esta entrega: **1.0.0**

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
`PARAR`, `ESTADO`). La consulta de presentación es `VERSION`. Si hay
respuesta `OK VERSION …`, la app usa el idioma nuevo. Si no hay
respuesta en unos 500 ms, la placa es antigua: la app usa el idioma
viejo, manda un segundo paquete para dejar la ampliadora apagada, y
puede decir a la persona que hay un programa nuevo. Cómo actualizar:
entrar en la red del temporizador y abrir `http://192.168.4.1`.

Las órdenes son siempre **una línea de texto UTF-8**. Más adelante el
mismo texto podrá ir por Bluetooth. El Wi-Fi se queda como plan B.
Esta versión no tiene Bluetooth.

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
OK VERSION 1.0.0 1 rp2040
```

Los tres datos, separados por un espacio, son:

| Campo | Significado |
| --- | --- |
| `1.0.0` | Versión del programa |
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
OK VERSION 1.0.0 1 rp2350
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

## 4. Modo clásico

Cualquier paquete que no empiece por `VERSION`, `EXPONER`, `PARAR` o
`ESTADO` intercambia los dos relés y **no responde**. Un paquete vacío
también. Es el comportamiento del `main.py` original: las apps que ya
están en los móviles siguen igual, sin actualización.

Si llega un paquete clásico en medio de un `EXPONER`, se cancela la
cuenta y además se intercambian los relés (el paquete clásico siempre
los intercambia). La ampliadora, que estaba encendida, queda apagada.

## 5. Actualizar el programa por la red de la placa

La app baja los archivos **mientras el móvil todavía tiene internet**.
Después se une a la red del temporizador y los sube. Un móvil casi
nunca puede usar internet y la red de la placa a la vez.

La publicación está en:

```text
GET https://api.github.com/repos/disparafilmblog/disparatimer/releases/latest
```

De los archivos adjuntos, subir cada `.py` **menos `boot.py`**.
`boot.py` solo se instala por USB. Si se cambiara por la red y fallara,
la placa no podría volver atrás.

Para cada archivo, a `http://192.168.4.1`:

```text
POST /api/firmware
X-Archivo: main.py
X-Sha256: <64 hex en minúsculas, SHA-256 del archivo tal cual>
X-Tamano: <bytes>
```

El cuerpo es el archivo, sin formulario y sin JSON. La placa lo guarda
con otro nombre, vuelve a calcular el SHA-256 y el tamaño, y solo
entonces lo acepta.

Respuesta:

```json
{"ok": true, "archivo": "main.py", "sha256": "…", "tamano": 12345}
```

Si no cuadra: `{"ok": false, "error": "hash"}` o `"tamano"` o `"nombre"`.
Nombres admitidos: `main.py` y `dt_*.py` en minúsculas. Nada de rutas.

Cuando todos están subidos:

```text
POST /api/firmware/aplicar
Content-Type: application/json

{"archivos": ["dt_version.py", "main.py"], "hashes": {"main.py": "…"}}
```

La placa apaga la ampliadora, cambia los archivos, anota que el
arranque está pendiente y se reinicia. Respuesta
`{"ok": true, "reinicio": true}` y el enlace se corta.

Esperar unos 8 segundos. Enviar `VERSION`. El primer número tiene que
ser el de la publicación. Si el programa nuevo no llega a arrancar,
la placa lo intenta dos veces y a la tercera recupera la copia
anterior. En ese caso `VERSION` vuelve a decir la versión vieja, o
no responde si la copia era el programa original.

Durante una exposición la subida responde 409 y `error: ocupado`.

La comprobación es de integridad (tamaño y SHA-256), no una firma.
Quien esté en la red de la placa puede subir un programa. La clave
Wi-Fi es la cerradura.

## 6. Página de la placa

`http://192.168.4.1` deja cambiar el nombre y la clave de su red, el
Wi-Fi de casa, la calibración en milisegundos, probar los relés y
subir el programa. Sirve para una persona; la app no tiene que
usarla.

La calibración se suma a los milisegundos de `EXPONER`. Un valor
positivo alarga la luz. `FIN` no cambia: sigue siendo el tiempo pedido.

Si el Wi-Fi de casa está activado y no responde, la placa vuelve sola
a su red. Cuando los dos funcionan, su red usa el mismo canal que el
router de casa: el chip no puede emitir en dos canales a la vez.

## 7. Qué no entra en este protocolo

Los pines GP4 (datos) y GP5 (reloj) quedan libres para una sonda de
luz en una fase posterior. No hay órdenes de medida. No hay que
reservar nada en la app todavía.

## 8. Ejemplo mínimo

```text
→ VERSION
← OK VERSION 1.0.0 1 rp2040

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
