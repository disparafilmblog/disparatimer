# Relevo de DisparaTimer

Estado al 4 de diciembre de 2026, en la rama `cursor/firmware-disparatimer-c6b3` (pull request n.º 1).

DisparaTimer es el temporizador de ampliadora de Chechu. La placa es una Raspberry Pi Pico W o Pico 2 W. El programa está en MicroPython. Hay una página de ajustes en la propia placa, un instalador para el ordenador y una app de Android que de momento solo está dibujada.

## Reglas que no se saltan

- No mezclar el pull request n.º 1 con `main`. No publicarlo. Hace falta el sí explícito de Chechu.
- No crear una publicación marcada como última (`latest`) sin el sí explícito de Chechu. La última estable publicada es **v1.0.2**. **v1.0.3-beta** es una prueba, solo para ensayar la actualización desde la página. El número del programa sigue en `firmware/dt_version.py` como `1.0.3`. No lo cambies y no publiques.
- Todo texto que vea una persona va en español y en inglés.
- Se dice «cable micro-USB». Nunca «USB a micro-USB».
- La app usa rojo puro `#FF0000` sobre negro puro. Nada más.
- La página de ajustes usa los colores de Disparafilm: `#993333`, `#0F0F0F`, `#F4F4EF` y `#FBE4E0`.
- Los iconos son Google Material Symbols. Nunca los de Apple (SF Symbols).
- La idea de la app: copiar primero la app de iOS y cambiar cosas después.
- No instalar librerías nuevas ni rehacer archivos que no pidan, sin preguntar.

## Qué hay ahora

### Programa de la placa

Al encender, la red `DISPARATIMER` (clave `DISPARAFILM`) y la página web contestan enseguida. Unirse al Wi-Fi de casa sigue por detrás, sin hacer esperar a la red propia. Si entra, la red propia pasa al canal de casa. Si falla, la página dice el motivo.

La página de ajustes, Bluetooth (el mismo texto que el Wi-Fi), la actualización por la red y el arranque seguro (vuelve atrás si el programa nuevo no arranca) siguen como estaban.

### Instalador

Hay dos:

- El del Mac, doble clic: `instalador/Instalar DisparaTimer.command`.
- El de ventana, para Mac, Windows y Linux: `instalador/compartido/`. El aviso de la primera apertura está en `instalador/compartido/LEEME-PRIMERA-VEZ.md`.

Los dos buscan solos, al instalar, el MicroPython estable más nuevo de la placa que han detectado. Miran `https://micropython.org/download/RPI_PICO_W/` o `https://micropython.org/download/RPI_PICO2_W/`, cogen el `.uf2` más nuevo que no sea preview ni RISC-V, y comprueban que el archivo es de esa placa. El 1.29.0 solo se usa si esa página no responde. «Ya tiene MicroPython» compara con esa versión más nueva (o con 1.29.0 si no hay internet).

El flujo que construye los programas del instalador está en `.github/workflows/instalador-compartido.yml`. Solo se lanza a mano, en la pestaña Actions. No publica nada. Al terminar deja tres artefactos: `Instalador-DisparaTimer-macOS` (universal, Apple Silicon e Intel), `Instalador-DisparaTimer-Windows` y `Instalador-DisparaTimer-Linux`, con el archivo `LEEME-PRIMERA-VEZ.md` dentro. El borrador del mismo flujo está en `docs/instalador-compartido/`.

### Maquetas de la app

Están en `docs/maquetas-android/`. Las imágenes que se miran son los PNG. El HTML que las genera está en `html/`. Las referencias de iOS están en `ios-referencias/`.

Cambios ya hechos, con el visto bueno de Chechu:

- Pasos: la coma del número se apaga igual que el resto de la fila cuando ese tiempo no va a disparar. `03-pasos.png`.
- Conectar: ya no está el texto «Conectar por Wi-Fi / Conéctate a la red…». Las redes `DT-` cercanas salen como tarjetas, con el mismo aspecto que la de Bluetooth. `01-conectar.png`. La contraseña está en `01b-conectar-clave.png`.
- Opciones: «Buscar actualizaciones» es una fila propia, con el icono `system_update`, y ya no está dentro de Conectividad. `05-ajustes.png` y `05b-conectividad.png`.
- Tablet: se puede elegir el orden timer–nota–explorador o explorador–nota–timer. La nota es el formulario de la copia (película, papel, tiempos). El explorador es la lista de notas guardadas. Los dos órdenes están en `06-tablet-temporizador.png` y `06-tablet-explorador.png`. La fila del ajuste está en `06-tablet-orden.png`.
- Aviso al abrir, copiado de `ios-referencias/aviso-ios.png`: título «Precaución en el cuarto oscuro», el texto del modo No molestar y el filtro rojo, botón rojo «Entendido» y el enlace «No volver a mostrar». Móvil: `00-aviso.png`. Tablet: `00-aviso-tablet.png`.

## Pendiente

La lista corta de lo que falta, aparte de esto, está en `docs/PENDIENTES.md`. Ahí sigue, entre otras cosas:

- El enlace «App Android» de la página todavía lleva a la app antigua.
- Falta el asistente para actualizar MicroPython por cable desde la página.
- La app todavía no existe: faltan los ajustes dentro de la app (también por Bluetooth) y construirla de verdad con rojo puro sobre negro.

El nombre de la red **no** se ha cambiado. El plan, ya aprobado y anotado en `docs/PENDIENTES.md`, es este: la red pasará a llamarse `DT-` más el nombre, el de fábrica será `DT-XXXX`, y la página no dejará quitar el prefijo `DT-`, para que la app reconozca cualquier DisparaTimer. Hoy sigue siendo `DISPARATIMER`.

## Qué tiene que probar Chechu

1. Con la placa ya configurada para el Wi-Fi de casa: enchufar la fuente. La red `DISPARATIMER` tiene que aparecer enseguida, sin el minuto de espera. La página `http://192.168.4.1` tiene que abrir. Un poco después, la placa debería entrar también en el Wi-Fi de casa.
2. Con una clave de casa mal puesta: la red propia sale igual de rápido y la página explica que la clave no vale.
3. El instalador, con internet: tiene que decir que busca el MicroPython estable más nuevo (hoy el 1.29.0) y saltarse ese paso si la placa ya lo tiene. Sin internet, usa el 1.29.0 guardado.
4. No publicar. No marcar ninguna versión como última.
5. Mirar las maquetas de las rutas de arriba y decir si el aviso, las tarjetas Wi-Fi y el orden de la tablet quedan así.
