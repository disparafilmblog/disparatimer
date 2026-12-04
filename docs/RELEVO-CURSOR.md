# Relevo de DisparaTimer

Estado al 4 de diciembre de 2026, en la rama `cursor/firmware-disparatimer-c6b3` (pull request n.º 1).

DisparaTimer es el temporizador de ampliadora de Chechu. La placa es una Raspberry Pi Pico W o Pico 2 W. El programa está en MicroPython. Hay una página de ajustes en la propia placa, un instalador para el ordenador y una app de Android que de momento solo está dibujada.

## Reglas que no se saltan

- No mezclar el pull request n.º 1 con `main`. No publicarlo. Hace falta el sí explícito de Chechu.
- No crear una publicación marcada como última (`latest`) sin el sí explícito de Chechu. La última estable publicada es **v1.0.2**. **v1.0.3-beta** es una prueba, solo para ensayar la actualización desde la página. El número del programa en la placa, en `firmware/dt_version.py`, es **1.0.4**. No publiques esa versión.
- Todo texto que vea una persona va en español y en inglés.
- Se dice «cable micro-USB». Nunca «USB a micro-USB».
- La app usa rojo puro `#FF0000` sobre negro puro. Nada más.
- La página de ajustes usa los colores de Disparafilm: `#993333`, `#0F0F0F`, `#F4F4EF` y `#FBE4E0`.
- Los iconos son Google Material Symbols. Nunca los de Apple (SF Symbols).
- La idea de la app: copiar primero la app de iOS y cambiar cosas después.
- No instalar librerías nuevas ni rehacer archivos que no pidan, sin preguntar.

## Qué hay ahora

### Programa de la placa

Al encender, la red propia y la página web contestan enseguida. Unirse al Wi-Fi de casa sigue por detrás. Si entra, la red propia pasa al canal de casa. Si falla, la página dice el motivo.

La red se llama `DT-` más el nombre. Si no hay nombre, es `DT-` y los 4 últimos caracteres de la placa (por ejemplo `DT-5A04`). La clave sigue siendo `DISPARAFILM`. Una unidad que todavía diga `DISPARATIMER` cambia sola al arrancar y guarda el nombre nuevo. `http://192.168.4.1` y `http://disparatimer.local` no cambian. Bluetooth anuncia el mismo nombre que la red.

La página ya no es un bloque de unos 32 KB. Va en tres archivos comprimidos (`dt_index.html.gz`, `dt_estilos.css.gz`, `dt_app.js.gz`) y la placa los manda de 512 bytes en 512. El navegador los abre. La consulta a GitHub no se hace dentro de la petición que pinta la página: la página enseña lo local y la placa mira actualizaciones cuando está libre.

Si «Buscar actualizaciones» falla, `GET /api/diagnostico` trae `detalle` (la excepción original), `errno`, `transcurrido_ms`, `reloj` y `mem_libre`. `tiempo` solo si la espera fue real. Un fallo al instante no se llama así.

`DT-` está fuera de la caja del nombre. La caja guarda solo lo que escribe la persona. Antes de cambiar la red, la página pide confirmación. El reinicio espera a que esa frase se vea. Un nombre guardado sigue ahí después de reiniciar.

Un paquete UDP que no es una orden sigue encendiendo o apagando los relés, igual que el `main.py` original de visogonzalez.

No se han compilado los `.py` a `.mpy`. El instalador baja el MicroPython más nuevo del momento, y un `.mpy` de otra versión no carga. Los tres archivos comprimidos ya sacan la página grande de la memoria.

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

## Memoria (medida el 4 dic 2026)

No había una Pico en este ordenador. Las cifras de abajo son del puerto unix de MicroPython 1.22, que tiene un montón grande: sirven para comparar, no son los bytes libres de la placa. En la placa, abre `http://192.168.4.1/api/diagnostico` y mira `mem_libre`.

- Tener la página junta (HTML + CSS + JS, 33496 caracteres) ocupó **67456 bytes**.
- Leer un trozo de 512 bytes del archivo comprimido ocupó **608 bytes**.
- Cargar el módulo nuevo de la página costó **3008 bytes**.
- En la flash van **9681 bytes** comprimidos: HTML 2148, CSS 1487, JS 6046. Antes el texto de la página eran unos 32000 bytes dentro del programa.

## Qué tiene que probar Chechu

1. Reinstala por el cable micro-USB y luego enchufa la fuente. La red tiene que salir como `DT-` y cuatro caracteres, no como `DISPARATIMER`. La clave es `DISPARAFILM`. La página `http://192.168.4.1` tiene que rellenar el contenido enseguida. `http://disparatimer.local` también. Un poco después, la placa debería entrar en el Wi-Fi de casa (Lowi8ED0).
2. Pulsa «Buscar actualizaciones» con el Wi-Fi de casa conectado. Si falla al momento, abre `http://192.168.4.1/api/diagnostico` y anota `detalle`, `errno`, `transcurrido_ms` y `reloj`.
3. En la caja del nombre, `DT-` está fuera. Escribe un nombre, confirma el aviso y vuelve a entrar en la red nueva. El nombre tiene que seguir en la caja.
4. Con una clave de casa mal puesta: la red propia sale igual de rápido y la página explica que la clave no vale.
5. El instalador, con internet: tiene que decir que busca el MicroPython estable más nuevo (hoy el 1.29.0) y saltarse ese paso si la placa ya lo tiene. Sin internet, usa el 1.29.0 guardado.
