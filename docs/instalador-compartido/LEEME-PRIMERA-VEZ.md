# Instalar DisparaTimer en una Raspberry Pi Pico nueva

Para **Raspberry Pi Pico W** y **Raspberry Pi Pico 2 W**. Funciona en macOS, Windows y Linux. No hace falta instalar nada más (ni Python, ni Thonny).

Descarga el archivo de tu ordenador:

| Ordenador | Archivo |
|---|---|
| Mac | `Instalar-DisparaTimer-macOS.zip` |
| Windows | `Instalar-DisparaTimer-Windows.exe` |
| Linux | `Instalar-DisparaTimer-Linux` |

## Cómo se usa

1. Abre **Instalar DisparaTimer**.
2. Mantén pulsado el botón blanco **BOOTSEL** de la Pico.
3. Sin soltarlo, conecta la Pico a este ordenador con un **cable micro-USB**.
4. Suelta el botón. El instalador hace todo lo demás solo.
5. Cuando diga **¡Listo!**, ya puedes desconectar el cable micro-USB.

Si tu Pico ya tiene el sistema (MicroPython), conéctala con el cable micro-USB sin pulsar el botón: el instalador se salta ese paso.

Este ordenador necesita conexión a internet.

## La primera vez, el ordenador puede avisarte

El instalador no está firmado con un certificado de pago, así que el sistema puede mostrar un aviso de seguridad. Es normal. Solo pasa la primera vez.

### Mac

Puede decir: *«No se puede abrir “Instalar DisparaTimer” porque Apple no puede comprobar si contiene software malicioso»* o *«proviene de un desarrollador no identificado»*.

1. Descomprime el zip (doble clic en `Instalar-DisparaTimer-macOS.zip`).
2. Haz **clic derecho** (o Control + clic) sobre **Instalar DisparaTimer** y elige **Abrir**.
3. En el aviso, pulsa **Abrir**.

Si no aparece la opción Abrir: abre **Ajustes del Sistema → Privacidad y seguridad**, baja hasta el aviso sobre «Instalar DisparaTimer» y pulsa **Abrir igualmente**. Luego confirma con **Abrir**.

### Windows

Puede aparecer una pantalla azul: *«Windows protegió su PC»*.

1. Pulsa **Más información**.
2. Pulsa **Ejecutar de todas formas**.

### Linux

Si al hacer doble clic no se abre: clic derecho → **Propiedades** → **Permisos** → marca **Permitir ejecutar el archivo como un programa**. Luego doble clic.

En algunos Linux, el sistema no deja usar el cable de la Pico sin permiso. Si el instalador dice que no puede usar el cable, prueba a reiniciar el ordenador y vuelve a intentarlo.

---

# Installing DisparaTimer on a new Raspberry Pi Pico

For **Raspberry Pi Pico W** and **Raspberry Pi Pico 2 W**. Works on macOS, Windows and Linux. Nothing else to install (no Python, no Thonny).

| Computer | File |
|---|---|
| Mac | `Instalar-DisparaTimer-macOS.zip` |
| Windows | `Instalar-DisparaTimer-Windows.exe` |
| Linux | `Instalar-DisparaTimer-Linux` |

## How to use it

1. Open **Instalar DisparaTimer**.
2. Hold down the white **BOOTSEL** button on the Pico.
3. While holding it, connect the Pico to this computer with a **micro-USB cable**.
4. Release the button. The installer does everything else by itself.
5. When it says **Done!**, you can unplug the micro-USB cable.

If your Pico already has the system (MicroPython), connect it with the micro-USB cable without pressing the button: the installer skips that step.

This computer needs an internet connection.

Use the **ES / EN** switch at the top right of the window to change the language.

## The first time, your computer may show a warning

The installer is not signed with a paid certificate, so the system may show a security warning. This is normal and only happens the first time.

### Mac

It may say: *“‘Instalar DisparaTimer’ cannot be opened because Apple cannot check it for malicious software”* or *“from an unidentified developer”*.

1. Unzip `Instalar-DisparaTimer-macOS.zip` (double click).
2. **Right-click** (or Control-click) **Instalar DisparaTimer** and choose **Open**.
3. In the warning, click **Open**.

If there is no Open option: open **System Settings → Privacy & Security**, scroll to the message about “Instalar DisparaTimer” and click **Open Anyway**. Then confirm with **Open**.

### Windows

A blue screen may appear: *“Windows protected your PC”*.

1. Click **More info**.
2. Click **Run anyway**.

### Linux

If double-clicking does not open it: right-click → **Properties** → **Permissions** → tick **Allow executing file as program**. Then double-click.

© 2026 Disparafilm · Basado en el trabajo original de visogonzalez (GPL-3.0)
