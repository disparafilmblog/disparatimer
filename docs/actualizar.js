/* DisparaTimer — copiar el programa por el cable USB.
   © 2026 Jesús Rodríguez de Medina (Disparafilm)
   Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
   Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
   Licencia: GNU GPL v3.0 únicamente. Ver LICENSE.
   La misma idea de trozos está en instalador/copiar.py. */

const REPOSITORIO = "disparafilmblog/disparatimer";
const TAM_TROZO = 192;
const MINIMA = { picow: [1, 23, 0], pico2w: [1, 24, 0] };

const estado = document.getElementById("estado");
const bitacora = document.getElementById("bitacora");
const botonConectar = document.getElementById("conectar");
const botonOtra = document.getElementById("conectar-otra");
const botonTraer = document.getElementById("traer");
const botonCopiar = document.getElementById("copiar");
const botonComprobar = document.getElementById("comprobar");
const entrada = document.getElementById("archivos");

let puerto = null;
let enlace = null;
let archivos = null;
let sonda = null;

function anotar(linea) {
  bitacora.textContent += linea + "\n";
  bitacora.scrollTop = bitacora.scrollHeight;
}

function ponerEstado(texto, clase) {
  estado.textContent = texto;
  estado.className = clase || "";
}

function dormir(ms) {
  return new Promise((resolver) => setTimeout(resolver, ms));
}

function compararVersion(tiene, minima) {
  for (let i = 0; i < 3; i += 1) {
    const a = tiene[i] || 0;
    const b = minima[i] || 0;
    if (a > b) return true;
    if (a < b) return false;
  }
  return true;
}

function placaDe(maquina) {
  const texto = (maquina || "").toUpperCase();
  if (texto.includes("RP2350") || texto.includes("PICO 2")) return "pico2w";
  if (texto.includes("RP2040") || texto.includes("PICO")) return "picow";
  return null;
}

class Enlace {
  constructor(port) {
    this.port = port;
    this.lector = port.readable.getReader();
    this.escritor = port.writable.getWriter();
    this.buf = new Uint8Array(0);
    this.vivo = true;
    this._bomba = this._leer();
  }

  async _leer() {
    try {
      while (this.vivo) {
        const { value, done } = await this.lector.read();
        if (done) break;
        if (value && value.length) this._juntar(value);
      }
    } catch (error) {
      this.fallo = error;
    }
  }

  _juntar(value) {
    const nuevo = new Uint8Array(this.buf.length + value.length);
    nuevo.set(this.buf);
    nuevo.set(value, this.buf.length);
    this.buf = nuevo;
  }

  async escribir(datos) {
    if (typeof datos === "string") datos = new TextEncoder().encode(datos);
    await this.escritor.write(datos);
  }

  tomar() {
    const copia = this.buf;
    this.buf = new Uint8Array(0);
    return copia;
  }

  async esperar(predicado, ms) {
    const limite = Date.now() + ms;
    while (Date.now() < limite) {
      if (predicado(this.buf)) return this.buf;
      if (this.fallo) break;
      await dormir(30);
    }
    return this.buf;
  }

  async entrar() {
    await this.escribir(new Uint8Array([0x03]));
    await dormir(150);
    await this.escribir(new Uint8Array([0x03]));
    await dormir(300);
    this.tomar();
    await this.escribir(new Uint8Array([0x01]));
    const visto = await this.esperar((buf) => textoDe(buf).includes("raw REPL"), 3000);
    if (!textoDe(visto).includes("raw REPL")) {
      throw new Error("La placa no dejó paso. Desenchúfala, enchúfala y pulsa Conectar enseguida.");
    }
  }

  async ejecutar(codigo, ms) {
    this.tomar();
    if (!codigo.endsWith("\n")) codigo += "\n";
    await this.escribir(codigo);
    await this.escribir(new Uint8Array([0x04]));
    const visto = await this.esperar((buf) => respuestaCompleta(buf), ms || 5000);
    if (!respuestaCompleta(visto)) {
      throw new Error("La placa no contestó entero.");
    }
    const leido = interpretarRaw(visto);
    if (leido.salida.includes("Traceback") || leido.error.includes("Traceback")) {
      throw new Error(leido.error || leido.salida);
    }
    return leido.salida;
  }

  async cerrar() {
    this.vivo = false;
    try { this.lector.releaseLock(); } catch (e) { /* ya cerrado */ }
    try { this.escritor.releaseLock(); } catch (e) { /* ya cerrado */ }
    try { await this.port.close(); } catch (e) { /* el reinicio ya lo cerró */ }
  }
}

function textoDe(bytes) {
  return new TextDecoder().decode(bytes);
}

function respuestaCompleta(bytes) {
  let vistos = 0;
  let segundo = -1;
  for (let i = 0; i < bytes.length; i += 1) {
    if (bytes[i] === 0x04) {
      vistos += 1;
      if (vistos === 2) segundo = i;
    }
  }
  if (vistos < 2) return false;
  for (let i = segundo + 1; i < bytes.length; i += 1) {
    if (bytes[i] === 0x3e) return true;
  }
  return false;
}

/* La Pico contesta: OK + salida + 0x04 + error + 0x04 + '>'.
   Una orden sin salida es exactamente OK 0x04 0x04 '>'.
   La misma lectura está en instalador/copiar.py. */
function interpretarRaw(bytes) {
  const partes = [];
  let inicio = 0;
  for (let i = 0; i < bytes.length; i += 1) {
    if (bytes[i] === 0x04) {
      partes.push(bytes.subarray(inicio, i));
      inicio = i + 1;
    }
  }
  if (inicio <= bytes.length) partes.push(bytes.subarray(inicio));
  let cabeza = partes[0] || new Uint8Array(0);
  if (cabeza.length >= 2 && cabeza[0] === 0x4f && cabeza[1] === 0x4b) {
    cabeza = cabeza.subarray(2);
  }
  const error = partes.length > 1 ? partes[1] : new Uint8Array(0);
  return { salida: textoDe(cabeza), error: textoDe(error) };
}

function ordenTrozo(nombre, bytes, desde, primero) {
  const parte = bytes.subarray(desde, desde + TAM_TROZO);
  let crudo = "";
  for (let i = 0; i < parte.length; i += 1) crudo += String.fromCharCode(parte[i]);
  const modo = primero ? "wb" : "ab";
  return "import ubinascii\nf=open(" + JSON.stringify(nombre) + ",'" + modo + "')\n"
    + "f.write(ubinascii.a2b_base64('" + btoa(crudo) + "'))\nf.close()\n";
}

async function enviarArchivo(nombre, bytes) {
  let primero = true;
  for (let desde = 0; desde < bytes.length; desde += TAM_TROZO) {
    await enlace.ejecutar(ordenTrozo(nombre, bytes, desde, primero), 5000);
    primero = false;
  }
  const salida = await enlace.ejecutar(
    "import os\nprint('TAM|' + str(os.stat(" + JSON.stringify(nombre) + ")[6]))\n",
    4000
  );
  if (!salida.includes("TAM|" + bytes.length)) {
    throw new Error(nombre + " no llegó entero.");
  }
  anotar("Copiado " + nombre);
}

function leerSonda(salida) {
  const datos = {};
  salida.split("\n").forEach((linea) => {
    const corte = linea.indexOf("|");
    if (corte > 0) datos[linea.slice(0, corte).trim()] = linea.slice(corte + 1).trim();
  });
  return datos;
}

async function abrir(filtros) {
  if (!navigator.serial) {
    ponerEstado("Este navegador no puede hablar con la placa. Usa Chrome o Edge.", "mal");
    return;
  }
  if (!window.isSecureContext) {
    ponerEstado("Abre esta página por https (GitHub Pages). Desde un archivo del disco, Chrome no conecta.", "mal");
    return;
  }
  try {
    puerto = await navigator.serial.requestPort(filtros ? { filters: filtros } : undefined);
    await puerto.open({ baudRate: 115200 });
    enlace = new Enlace(puerto);
    await enlace.entrar();
    const salida = await enlace.ejecutar(
      "import sys, os\nu=os.uname()\nv=sys.implementation.version\n"
      + "print('MP|' + str(v[0]) + '.' + str(v[1]) + '.' + str(v[2]))\n"
      + "print('MAQUINA|' + u.machine)\nprint('RELEASE|' + u.release)\n"
    );
    sonda = leerSonda(salida);
    anotar(salida.trim());
    const numeros = (sonda.MP || "0.0.0").split(".").map((n) => parseInt(n, 10));
    const placa = placaDe(sonda.MAQUINA);
    if (!sonda.MP || numeros.some((n) => Number.isNaN(n))) {
      ponerEstado("No parece MicroPython. Instálalo con el instalador del Mac o copiando el UF2.", "mal");
      return;
    }
    if (!placa) {
      ponerEstado("Hay MicroPython, pero no reconozco la placa: " + (sonda.MAQUINA || ""), "aviso");
      return;
    }
    if (!compararVersion(numeros, MINIMA[placa])) {
      const minima = MINIMA[placa].join(".");
      ponerEstado(
        "MicroPython " + sonda.MP + " es antiguo para esta placa. Hace falta " + minima + " o más nuevo. Usa el instalador del Mac.",
        "mal"
      );
      return;
    }
    ponerEstado("Placa lista. MicroPython " + sonda.MP + ". " + sonda.MAQUINA, "ok");
    botonCopiar.disabled = !archivos;
    botonComprobar.disabled = false;
  } catch (error) {
    if (error && error.name === "NotFoundError") return;
    ponerEstado(error.message || String(error), "mal");
    anotar(error.message || String(error));
  }
}

async function traerPublicacion() {
  ponerEstado("Buscando la versión publicada…", "");
  const respuesta = await fetch("https://api.github.com/repos/" + REPOSITORIO + "/releases/latest");
  if (!respuesta.ok) {
    ponerEstado("No hay una versión publicada todavía. Elige los archivos de la carpeta firmware.", "aviso");
    return;
  }
  const datos = await respuesta.json();
  const siguientes = {};
  for (const asset of datos.assets || []) {
    if (!asset.name.endsWith(".py")) continue;
    const binario = await fetch(asset.browser_download_url);
    if (!binario.ok) throw new Error("No pude bajar " + asset.name);
    siguientes[asset.name] = new Uint8Array(await binario.arrayBuffer());
  }
  if (!siguientes["main.py"]) {
    ponerEstado("La publicación no trae main.py.", "mal");
    return;
  }
  archivos = siguientes;
  anotar("Versión publicada " + datos.tag_name + ", " + Object.keys(archivos).length + " archivos.");
  ponerEstado("Archivos listos. Conecta la placa y pulsa Copiar.", "ok");
  botonCopiar.disabled = !enlace;
}

async function leerLocales() {
  const lista = entrada.files;
  if (!lista.length) return;
  const siguientes = {};
  for (let i = 0; i < lista.length; i += 1) {
    const archivo = lista[i];
    const nombre = archivo.name.split("/").pop().split("\\").pop();
    siguientes[nombre] = new Uint8Array(await archivo.arrayBuffer());
  }
  if (!siguientes["main.py"]) {
    ponerEstado("Falta main.py entre los archivos elegidos.", "mal");
    return;
  }
  archivos = siguientes;
  anotar("Archivos elegidos: " + Object.keys(archivos).join(", "));
  ponerEstado("Archivos listos.", "ok");
  botonCopiar.disabled = !enlace;
}

async function copiar() {
  if (!enlace || !archivos) return;
  botonCopiar.disabled = true;
  try {
    const directos = Object.keys(archivos).filter((nombre) => nombre !== "main.py").sort();
    for (const nombre of directos) {
      anotar("Enviando " + nombre + "…");
      await enlace.ejecutar(
        "import os\n"
        + "try:\n    os.remove(" + JSON.stringify(nombre + ".copia") + ")\n"
        + "except OSError:\n    pass\n"
        + "try:\n    os.rename(" + JSON.stringify(nombre) + ", " + JSON.stringify(nombre + ".copia") + ")\n"
        + "except OSError:\n    pass\n"
      );
      await enviarArchivo(nombre, archivos[nombre]);
    }
    anotar("Enviando el programa nuevo…");
    await enviarArchivo("main.py.nuevo", archivos["main.py"]);
    anotar("Cambio el programa y la placa se reinicia.");
    const salto = String.fromCharCode(10);
    const nota = directos.concat(["main.py"]).join(salto) + salto;
    try {
      await enlace.ejecutar(
        "import os\n"
        + "def ren(a,b):\n"
        + "    try:\n        os.remove(b)\n    except OSError:\n        pass\n"
        + "    os.rename(a,b)\n"
        + "try:\n    ren('main.py','main.py.copia')\nexcept OSError:\n    pass\n"
        + "ren('main.py.nuevo','main.py')\n"
        + "f=open('actualizacion.pendiente','w')\n"
        + "f.write(" + JSON.stringify(nota) + ")\n"
        + "f.close()\n"
        + "import machine\nmachine.reset()\n",
        2000
      );
    } catch (error) {
      const aviso = error.message || String(error);
      if (aviso.includes("Traceback")) throw error;
      anotar("La placa se reinició (el cable se corta: es normal).");
    }
    ponerEstado("Programa copiado. Desenchufa el USB y enchufa la fuente de 5 V. La ampliadora debe seguir apagada.", "ok");
  } catch (error) {
    ponerEstado(error.message || String(error), "mal");
    anotar(error.message || String(error));
  } finally {
    botonCopiar.disabled = false;
  }
}

async function comprobarPrograma() {
  if (!enlace) {
    ponerEstado("Primero pulsa Conectar.", "aviso");
    return;
  }
  try {
    await enlace.entrar();
    const salida = await enlace.ejecutar("import dt_version\nprint('FW|' + dt_version.VERSION)\n");
    const datos = leerSonda(salida);
    if (!datos.FW) {
      ponerEstado("No veo el programa nuevo. Si la placa es antigua, repite la copia.", "mal");
      return;
    }
    ponerEstado("El programa responde: versión " + datos.FW, "ok");
    anotar("FW|" + datos.FW);
  } catch (error) {
    ponerEstado("No pude leer la versión. Desenchufa, enchufa el USB y pulsa Conectar otra vez.", "aviso");
  }
}

if (!navigator.serial) {
  ponerEstado("Safari no sirve. Abre esta página con Chrome o Edge.", "mal");
  botonConectar.disabled = true;
  botonOtra.disabled = true;
} else if (!window.isSecureContext) {
  ponerEstado("Esta página tiene que abrirse por https. Un archivo suelto del disco no puede hablar con la placa.", "mal");
}

botonConectar.onclick = () => abrir([{ usbVendorId: 0x2e8a, usbProductId: 0x0005 }]);
botonOtra.onclick = () => abrir(null);
botonTraer.onclick = () => traerPublicacion().catch((error) => ponerEstado(error.message, "mal"));
entrada.onchange = () => leerLocales().catch((error) => ponerEstado(error.message, "mal"));
botonCopiar.onclick = () => copiar();
botonComprobar.onclick = () => comprobarPrograma();
