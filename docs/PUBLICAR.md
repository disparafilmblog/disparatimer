# Publicar una versión

Lo haces tú, desde tu cuenta de GitHub `disparafilmblog`.
Otra cuenta no puede crear la publicación: la acción automática la rechaza.

La publicación es el paquete que la app descarga para actualizar las placas
por su propia red. No hace falta el Wi-Fi de casa de quien usa el temporizador.

## Antes de pulsar

1. El número vive en el archivo `firmware/dt_version.py`, en la línea `VERSION`.
2. Tiene que ser el mismo que vas a escribir en GitHub. Ejemplo: `1.0.0`.
3. Si cambias el número, guarda el archivo en el repositorio (un commit en `main`) antes de publicar.

## Publicar

1. Entra en el repositorio `disparafilmblog/disparatimer`.
2. Arriba, abre la pestaña **Actions**.
3. A la izquierda, elige **Publicar version**.
4. Pulsa **Run workflow**.
5. Escribe el número, por ejemplo `1.0.0`, sin la letra v.
6. Pulsa el botón verde.
7. Espera a que la fila quede en verde. Si queda en rojo, no se ha publicado nada.
8. Abre la pestaña **Releases**. Tiene que aparecer `DisparaTimer 1.0.0` con los archivos del programa, un `firmware.zip` y un `SHA256SUMS.txt`.

No crees la release a mano. Si la creas tú y además lanzas la acción, pueden pisarse.

## La página web de actualización

Cuando el repositorio sea público:

1. En el repositorio, entra en **Settings** y luego **Pages**.
2. En **Build and deployment**, elige **Deploy from a branch**.
3. Rama `main`, carpeta `/docs`, y guarda.
4. Unos minutos después la página queda en `https://disparafilmblog.github.io/disparatimer/`.
5. Ábrela con Chrome o Edge. Desde un archivo guardado en el disco, Chrome no habla con la placa.

Mientras el repositorio sea privado, esa dirección no existe. En el Mac puedes actualizar igual con el instalador de doble clic.

## Si el número no coincide

La acción se para y lo dice. Cambia `VERSION`, guárdalo en `main` y vuelve a lanzarla con ese mismo número.

## Qué lleva la publicación

Los `.py` de la carpeta `firmware`, el zip con esos mismos archivos y las sumas SHA-256.
La app no debe subir `boot.py`. Ese archivo solo va por el cable, porque es el que deshace un programa que no arranca.
