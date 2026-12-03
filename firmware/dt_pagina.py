# DisparaTimer — página de ajustes que sirve la propia Pico.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

PAGINA = """<!DOCTYPE html>
<html lang="es" data-version="1.0.3">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ajustes de DisparaTimer</title>
<script>
(function(){
  try {
    var g = localStorage.getItem("dt_idioma");
    var nav = (navigator.language || navigator.userLanguage || "en").toLowerCase();
    document.documentElement.lang = (g === "es" || g === "en") ? g : (nav.indexOf("es") === 0 ? "es" : "en");
  } catch (e) {}
})();
</script>
<style>
:root {
  --fondo: #0F0F0F;
  --tarjeta: #181816;
  --texto: #F4F4EF;
  --rosa: #FBE4E0;
  --acento: #993333;
  --linea: #3a2a2a;
  --verde: #6F9E6A;
  --naranja: #C4864A;
  --gris: #6B6B66;
  --radio: 0.85rem;
  --ancho: 40rem;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--fondo);
  color: var(--texto);
  font-family: system-ui, sans-serif;
  font-size: 1.125rem;
  line-height: 1.45;
}
main { max-width: var(--ancho); margin: 0 auto; padding: 1.5rem 1rem 2.25rem; }
.cabecera { padding-bottom: 1rem; margin-bottom: 0.25rem; border-bottom: 0.125rem solid var(--acento); }
.cabecera-fila { display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
.identidad { display: flex; align-items: center; gap: 0.75rem; min-width: 0; }
.logo { flex: none; width: 2.6rem; height: 2.6rem; display: block; }
.marca {
  margin: 0;
  font-size: 0.7rem;
  font-weight: 650;
  letter-spacing: 0.22em;
  color: var(--texto);
}
h1 { font-size: 1.35rem; font-weight: 650; margin: 0.15rem 0 0; color: var(--texto); }
.ayuda { margin: 0.4rem 0 0; font-size: 0.92rem; color: var(--rosa); }
.ayuda a { color: var(--rosa); }
.acciones-cabecera { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
.idiomas { display: inline-flex; border: 0.0625rem solid var(--acento); border-radius: 999px; overflow: hidden; }
.idioma {
  font: inherit;
  font-size: 0.85rem;
  letter-spacing: 0.04em;
  min-height: 2.4rem;
  padding: 0.35rem 0.75rem;
  margin: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
  color: var(--rosa);
}
.idioma[aria-pressed="true"] { background: var(--acento); color: var(--texto); }
.idioma:hover { background: #7a2828; color: var(--texto); }
.pastilla {
  display: inline-flex;
  align-items: center;
  border: 0.0625rem solid var(--acento);
  border-radius: 999px;
  padding: 0.4rem 0.9rem;
  color: var(--rosa);
  text-decoration: none;
  font-size: 0.95rem;
  min-height: 2.4rem;
  white-space: nowrap;
}
.pastilla:hover { background: var(--acento); color: var(--texto); }
h2 { font-size: 1.125rem; margin: 0 0 0.65rem; color: var(--texto); }
p, li, label { color: var(--rosa); }
.tarjeta {
  background: var(--tarjeta);
  border: 0.0625rem solid var(--linea);
  border-radius: var(--radio);
  padding: 1.1rem 1rem;
  margin-top: 1rem;
}
label { display: block; margin: 0.7rem 0 0.35rem; }
input[type="text"], select {
  width: 100%;
  padding: 0.7rem 0.8rem;
  border-radius: var(--radio);
  border: 0.0625rem solid var(--linea);
  background: var(--fondo);
  color: var(--texto);
  font: inherit;
}
select {
  appearance: none;
  -webkit-appearance: none;
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 8'><path fill='%23F4F4EF' d='M1.2 1.5L6 6.3 10.8 1.5'/></svg>");
  background-repeat: no-repeat;
  background-position: right 0.8rem center;
  background-size: 0.75rem 0.5rem;
  padding-right: 2.4rem;
}
input:focus, select:focus, button:focus, .pastilla:focus, .idioma:focus {
  outline: 0.125rem solid var(--rosa);
  outline-offset: 0.1rem;
}
.fila { display: flex; flex-wrap: wrap; gap: 0.65rem; margin-top: 0.7rem; align-items: center; }
.estado-linea { display: flex; align-items: center; gap: 0.5rem; margin: 0.35rem 0 0; color: var(--rosa); }
.punto {
  flex: none;
  width: 0.7rem;
  height: 0.7rem;
  border-radius: 50%;
  background: var(--gris);
}
.punto.verde { background: var(--verde); }
.punto.naranja { background: var(--naranja); }
.punto.rojo { background: var(--acento); }
.punto.gris { background: var(--gris); }
.interruptor {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  margin: 0.85rem 0 0.35rem;
  cursor: pointer;
}
.interruptor input { width: 1.15rem; height: 1.15rem; accent-color: var(--acento); flex: none; }
.notas { white-space: pre-wrap; margin: 0.7rem 0 0; color: var(--rosa); }
button, .boton {
  font: inherit;
  border: 0.0625rem solid var(--acento);
  border-radius: var(--radio);
  padding: 0.7rem 1rem;
  background: var(--acento);
  color: var(--texto);
  min-height: 3rem;
}
button:hover { background: #7a2828; }
button.secundario {
  background: transparent;
  color: var(--texto);
  border-color: var(--rosa);
}
button.secundario:hover { background: var(--rosa); color: var(--fondo); }
button.pulsado, button.pulsado:hover {
  background: var(--acento);
  color: var(--texto);
  border-color: var(--texto);
  box-shadow: inset 0 0 0 0.125rem var(--rosa);
}
.aviso, .ok { color: var(--rosa); }
.pie { margin-top: 2rem; font-size: 0.9rem; color: var(--rosa); text-align: center; }
.pie a { color: var(--rosa); }
.oculto { display: none; }
</style>
</head>
<body>
<main>
  <header class="cabecera">
    <div class="cabecera-fila">
      <div class="identidad">
        <svg class="logo" viewBox="0 0 40 40" aria-hidden="true">
          <circle cx="20" cy="20" r="20" fill="#993333"/>
          <g fill="#F4F4EF">
            <rect x="7.72" y="13.31" width="2.65" height="3.32"/>
            <rect x="11.69" y="10.06" width="15.11" height="10.22"/>
            <rect x="28.11" y="10.06" width="2.68" height="10.22"/>
            <path d="M11.69 21.6H22.11V25.2A4.38 4.38 0 0 0 17.73 29.58V30.6A1.44 1.44 0 0 1 16.28 32.05H13.13A1.44 1.44 0 0 1 11.69 30.6Z"/>
          </g>
        </svg>
        <div>
          <p class="marca">DISPARAFILM</p>
          <h1 data-i18n="titulo">Ajustes de DisparaTimer</h1>
          <p class="ayuda" id="ayuda_cabecera"></p>
        </div>
      </div>
      <div class="acciones-cabecera">
        <div class="idiomas" role="group" aria-label="Language">
          <button type="button" class="idioma" id="idioma_es" aria-pressed="true">ES</button>
          <button type="button" class="idioma" id="idioma_en" aria-pressed="false">EN</button>
        </div>
        <a class="pastilla" href="#actualizaciones" id="pastilla_version">Versión …</a>
      </div>
    </div>
  </header>

  <section class="tarjeta">
    <h2 data-i18n="nombre_tit">Nombre de tu DisparaTimer</h2>
    <p data-i18n="nombre_txt">El nombre que aparecerá cuando lo busques por Bluetooth o Wi-Fi.</p>
    <input id="nombre" type="text" maxlength="20" autocomplete="off" spellcheck="false">
    <div class="fila">
      <button id="guardar_nombre" type="button" data-i18n="guardar">Guardar</button>
    </div>
    <p id="nota_nombre"></p>
  </section>

  <section class="tarjeta">
    <h2>Bluetooth</h2>
    <p data-i18n="ble_txt">Puedes conectar tu dispositivo por Bluetooth para controlarlo. Si tienes problemas, la conexión más estable es por la Wi-Fi propia.</p>
    <p class="estado-linea"><span class="punto gris" id="punto_ble"></span><span id="estado_ble"></span></p>
  </section>

  <section class="tarjeta">
    <h2 data-i18n="casa_tit">Conecta DisparaTimer a tu red Wi-Fi</h2>
    <p data-i18n="casa_txt">Opcional, pero necesario para actualizar tu DisparaTimer.</p>
    <label for="elegir_red" data-i18n="red_wifi">Red Wi-Fi</label>
    <select id="elegir_red">
      <option value="" data-i18n="elige_red">Elige una red</option>
      <option value="__otra__" data-i18n="otra_red">Otra red</option>
    </select>
    <label for="casa_nombre" id="etiqueta_casa" class="oculto" data-i18n="nombre_red">Nombre de la red</label>
    <input id="casa_nombre" class="oculto" type="text" maxlength="32" autocomplete="off">
    <label for="casa_clave" data-i18n="contrasena">Contraseña</label>
    <input id="casa_clave" type="text" maxlength="63" autocomplete="off" spellcheck="false">
    <div class="fila">
      <button id="guardar_casa" type="button" data-i18n="guardar">Guardar</button>
    </div>
    <p class="estado-linea"><span class="punto gris" id="punto_casa"></span><span id="nota_casa"></span></p>
  </section>

  <section class="tarjeta">
    <h2 data-i18n="propia_tit">Wi-Fi propio</h2>
    <p data-i18n="propia_txt">Cambia la contraseña para acceder al Wi-Fi generado por tu DisparaTimer.</p>
    <label for="clave" data-i18n="contrasena">Contraseña</label>
    <input id="clave" type="text" maxlength="63" autocomplete="off" spellcheck="false">
    <div class="fila">
      <button id="guardar_propia" type="button" data-i18n="guardar">Guardar</button>
    </div>
    <p id="nota_propia"></p>
  </section>

  <section class="tarjeta" id="actualizaciones">
    <h2 data-i18n="act_tit">Buscar actualizaciones</h2>
    <p id="nota_version"></p>
    <div id="notas_version" class="notas oculto"></div>
    <label class="interruptor" for="versiones_prueba">
      <input id="versiones_prueba" type="checkbox">
      <span data-i18n="prueba_txt">Recibir versiones de prueba</span>
    </label>
    <div class="fila">
      <button id="instalar" type="button" class="oculto" data-i18n="actualizar">Actualizar</button>
      <button id="reintentar" type="button" class="secundario oculto" data-i18n="reintentar">Reintentar</button>
    </div>
  </section>

  <section class="tarjeta">
    <h2>Test</h2>
    <p data-i18n="test_txt">Prueba tu DisparaTimer desde aquí.</p>
    <div class="fila">
      <button type="button" id="test_rele">Test</button>
      <button type="button" class="secundario" id="probar">5 segundos</button>
    </div>
    <p class="estado-linea"><span class="punto gris" id="punto_ampliadora"></span><span id="nota_reles"></span></p>
  </section>

  <p class="pie"><span data-i18n="pie_credito">DisparaTimer. © 2026 Disparafilm. Basado en el trabajo original de</span> <a href="https://github.com/visogonzalez/DisparaTimer">visogonzalez</a> <span id="pie_licencia">(GPL-3.0).</span><br><a href="https://apps.apple.com/es/app/disparatimer/id6744536272" id="enlace_ios">App iOS</a> · <a href="https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer" id="enlace_android">App Android</a><br><a href="https://soportetimer.disparafilm.com" target="_blank" rel="noopener" data-i18n="soporte">Soporte</a> · <a href="https://disparatimer.disparafilm.com" target="_blank" rel="noopener">DisparaTimer</a> · <a href="https://disparafilm.com" target="_blank" rel="noopener">disparafilm.com</a> · <a href="https://instagram.disparafilm.com" target="_blank" rel="noopener">Instagram</a></p>
</main>
<script>
var T = {
  es: {
    titulo: "Ajustes de DisparaTimer",
    ayuda: "¿Necesitas ayuda? Visita la <a href=\\"https://soportetimer.disparafilm.com\\" target=\\"_blank\\" rel=\\"noopener\\">página de soporte</a>.",
    version: "Versión",
    nombre_tit: "Nombre de tu DisparaTimer",
    nombre_txt: "El nombre que aparecerá cuando lo busques por Bluetooth o Wi-Fi.",
    guardar: "Guardar",
    ble_txt: "Puedes conectar tu dispositivo por Bluetooth para controlarlo. Si tienes problemas, la conexión más estable es por la Wi-Fi propia.",
    ble_conectado: "Conectado",
    ble_activo: "Activo",
    ble_no: "No disponible",
    casa_tit: "Conecta DisparaTimer a tu red Wi-Fi",
    casa_txt: "Opcional, pero necesario para actualizar tu DisparaTimer.",
    red_wifi: "Red Wi-Fi",
    elige_red: "Elige una red",
    otra_red: "Otra red",
    nombre_red: "Nombre de la red",
    contrasena: "Contraseña",
    conectado_a: "Conectado a ",
    wifi_sin: "Sin red de casa",
    wifi_conectando: "Conectando…",
    motivo_clave: "La clave del Wi-Fi de casa no es correcta.",
    motivo_no_encontrada: "No encuentro esa red. Tiene que ser de 2,4 GHz.",
    motivo_tiempo: "Se agotó el tiempo al entrar en el Wi-Fi de casa. Sigo con la red del temporizador.",
    motivo_fallo: "No pude entrar en el Wi-Fi de casa. Sigo con la red del temporizador.",
    propia_tit: "Wi-Fi propio",
    propia_txt: "Cambia la contraseña para acceder al Wi-Fi generado por tu DisparaTimer.",
    act_tit: "Buscar actualizaciones",
    prueba_txt: "Recibir versiones de prueba",
    actualizar: "Actualizar",
    reintentar: "Reintentar",
    mirando: "Mirando…",
    ultima: "Tienes la última versión (",
    nueva: "Hay una versión nueva: ",
    nueva_prueba: "Hay una versión de prueba nueva: ",
    sin_red_act: "Conecta DisparaTimer a tu red Wi-Fi para buscar actualizaciones.",
    no_pude: "No he podido comprobar si hay actualizaciones.",
    err_red: "Error de red.",
    err_dns: "No pude resolver el nombre del servidor.",
    err_json: "La respuesta no se entendió.",
    err_memoria: "No hay memoria suficiente en el temporizador.",
    err_no_publicacion: "No encuentro la publicación.",
    err_http: "El servidor respondió con un error.",
    err_direccion: "La dirección de búsqueda no es válida.",
    instalado: "Instalado. La placa se reinicia.",
    no_instalo: "No se instaló: ",
    test_txt: "Prueba tu DisparaTimer desde aquí.",
    ampli_on: "Ampliadora encendida",
    ampli_off: "Ampliadora apagada",
    cinco: "5 segundos",
    nombre_invalido: "El nombre solo puede tener letras, números y guiones.",
    no_guardo: "No se guardó: ",
    guardado: "Guardado.",
    guardado_reinicio: "Guardado. El temporizador se reinicia. Vuelve a conectarte a su red.",
    no_pude_guardar: "No pude guardar. Prueba a recargar la página.",
    no_pude_hablar: "No pude hablar con el temporizador. Prueba a recargar la página.",
    pie_credito: "DisparaTimer. © 2026 Disparafilm. Basado en el trabajo original de",
    app_ios: "App iOS",
    app_android: "App Android",
    soporte: "Soporte"
  },
  en: {
    titulo: "DisparaTimer settings",
    ayuda: "Need help? Visit the <a href=\\"https://soportetimer.disparafilm.com\\" target=\\"_blank\\" rel=\\"noopener\\">support page</a>.",
    version: "Version",
    nombre_tit: "Your DisparaTimer name",
    nombre_txt: "The name that will appear when you look for it over Bluetooth or Wi-Fi.",
    guardar: "Save",
    ble_txt: "You can connect your device over Bluetooth to control it. If you have problems, the most stable connection is the timer's own Wi-Fi.",
    ble_conectado: "Connected",
    ble_activo: "Active",
    ble_no: "Not available",
    casa_tit: "Connect DisparaTimer to your Wi-Fi",
    casa_txt: "Optional, but needed to update your DisparaTimer.",
    red_wifi: "Wi-Fi network",
    elige_red: "Choose a network",
    otra_red: "Other network",
    nombre_red: "Network name",
    contrasena: "Password",
    conectado_a: "Connected to ",
    wifi_sin: "No home network",
    wifi_conectando: "Connecting…",
    motivo_clave: "The home Wi-Fi password is not correct.",
    motivo_no_encontrada: "I cannot find that network. It has to be 2.4 GHz.",
    motivo_tiempo: "It timed out while joining the home Wi-Fi. I am staying on the timer's own network.",
    motivo_fallo: "I could not join the home Wi-Fi. I am staying on the timer's own network.",
    propia_tit: "The timer's own Wi-Fi",
    propia_txt: "Change the password for the Wi-Fi network created by your DisparaTimer.",
    act_tit: "Check for updates",
    prueba_txt: "Receive test versions",
    actualizar: "Update",
    reintentar: "Try again",
    mirando: "Checking…",
    ultima: "You have the latest version (",
    nueva: "A new version is available: ",
    nueva_prueba: "A new test version is available: ",
    sin_red_act: "Connect DisparaTimer to your Wi-Fi to check for updates.",
    no_pude: "I could not check for updates.",
    err_red: "Network error.",
    err_dns: "I could not resolve the server name.",
    err_json: "The response could not be understood.",
    err_memoria: "The timer does not have enough memory.",
    err_no_publicacion: "I cannot find the release.",
    err_http: "The server responded with an error.",
    err_direccion: "The update address is not valid.",
    instalado: "Installed. The board is restarting.",
    no_instalo: "It was not installed: ",
    test_txt: "Test your DisparaTimer from here.",
    ampli_on: "Enlarger on",
    ampli_off: "Enlarger off",
    cinco: "5 seconds",
    nombre_invalido: "The name can only have letters, numbers and hyphens.",
    no_guardo: "Could not save: ",
    guardado: "Saved.",
    guardado_reinicio: "Saved. The timer is restarting. Reconnect to its network.",
    no_pude_guardar: "I could not save. Try reloading the page.",
    no_pude_hablar: "I could not talk to the timer. Try reloading the page.",
    pie_credito: "DisparaTimer. © 2026 Disparafilm. Based on the original work of",
    app_ios: "iOS app",
    app_android: "Android app",
    soporte: "Support"
  }
};
var idioma = "es";
var plan = null;
var miradaAcabada = false;
var mirandoPrograma = false;
var relojMirada = 0;
var ampliadoraOn = false;
var buscandoRedes = false;
var cuentaActiva = false;
var relojCuenta = 0;
var ultimoEstado = null;
var ultimaActualizacion = null;
function tr(clave) {
  return (T[idioma] && T[idioma][clave]) || (T.es && T.es[clave]) || clave;
}
function idiomaInicial() {
  try {
    var g = localStorage.getItem("dt_idioma");
    if (g === "es" || g === "en") return g;
  } catch (e) {}
  var nav = (navigator.language || navigator.userLanguage || "en").toLowerCase();
  return nav.indexOf("es") === 0 ? "es" : "en";
}
function aplicarIdioma(nuevo) {
  if (nuevo) idioma = nuevo;
  document.documentElement.lang = idioma;
  document.title = tr("titulo");
  var nodos = document.querySelectorAll("[data-i18n]");
  var i, clave;
  for (i = 0; i < nodos.length; i++) {
    clave = nodos[i].getAttribute("data-i18n");
    if (nodos[i].tagName === "OPTION" || nodos[i].tagName === "TITLE") {
      nodos[i].textContent = tr(clave);
    } else if (nodos[i].tagName === "INPUT") {
      nodos[i].value = tr(clave);
    } else {
      nodos[i].textContent = tr(clave);
    }
  }
  document.getElementById("ayuda_cabecera").innerHTML = tr("ayuda");
  document.getElementById("enlace_ios").textContent = tr("app_ios");
  document.getElementById("enlace_android").textContent = tr("app_android");
  document.getElementById("idioma_es").setAttribute("aria-pressed", idioma === "es" ? "true" : "false");
  document.getElementById("idioma_en").setAttribute("aria-pressed", idioma === "en" ? "true" : "false");
  if (ultimoEstado) pintarEstado(ultimoEstado);
  else {
    var pastilla = document.getElementById("pastilla_version");
    if (pastilla && pastilla.textContent.indexOf("…") !== -1) pastilla.textContent = tr("version") + " …";
  }
  if (!cuentaActiva) document.getElementById("probar").textContent = tr("cinco");
  if (ultimaActualizacion) pintarActualizacion(ultimaActualizacion);
  try { localStorage.setItem("dt_idioma", idioma); } catch (e) {}
}
function texto(id, valor, clase) {
  var n = document.getElementById(id);
  if (!n) return;
  n.textContent = valor || "";
  if (clase !== undefined) n.className = clase || "";
}
function ponerPunto(id, clase) {
  var n = document.getElementById(id);
  if (n) n.className = "punto " + (clase || "gris");
}
function filtrarNombre(valor) {
  var salida = "", i, c;
  valor = valor || "";
  for (i = 0; i < valor.length; i++) {
    c = valor.charAt(i);
    if (c === " " || c === "_") c = "-";
    if ((c >= "A" && c <= "Z") || (c >= "a" && c <= "z") || (c >= "0" && c <= "9") || c === "-") salida += c;
    if (salida.length >= 20) break;
  }
  return salida;
}
function ampliadoraEncendida(d) {
  return !!(d && (d.estado === "manual" || (d.estado && d.estado.indexOf("exponiendo") === 0)));
}
function segundosRestantes(d) {
  if (!d || !d.estado || d.estado.indexOf("exponiendo") !== 0) return 0;
  var n = parseFloat(d.estado.replace("exponiendo", ""));
  if (!(n > 0)) return 1;
  return Math.ceil(n);
}
function fraseAmpliadora(d) {
  return ampliadoraEncendida(d) ? tr("ampli_on") : tr("ampli_off");
}
function avisoWifi(d) {
  var motivo = (d && d.motivo_red) || "";
  if (motivo === "clave") return tr("motivo_clave");
  if (motivo === "no_encontrada") return tr("motivo_no_encontrada");
  if (motivo === "tiempo") return tr("motivo_tiempo");
  if (motivo && motivo !== "ok") return tr("motivo_fallo");
  return (d && d.aviso_red) || "";
}
function pintarEstado(d) {
  ultimoEstado = d;
  document.getElementById("pastilla_version").textContent = tr("version") + " " + (d.version || "");
  var cajaNombre = document.getElementById("nombre");
  if (document.activeElement !== cajaNombre) {
    cajaNombre.value = filtrarNombre(d.nombre || d.bluetooth_nombre || "");
  }
  if (document.activeElement !== document.getElementById("clave")) {
    document.getElementById("clave").value = d.clave_red || "";
  }
  if (document.activeElement !== document.getElementById("casa_clave")) {
    document.getElementById("casa_clave").value = d.wifi_casa_clave || "";
  }
  var prueba = document.getElementById("versiones_prueba");
  if (document.activeElement !== prueba) prueba.checked = !!d.versiones_prueba;
  llenarRedes([], d.wifi_casa_nombre || "");
  if (d.wifi_casa_conectada && d.wifi_casa_nombre) {
    texto("nota_casa", tr("conectado_a") + d.wifi_casa_nombre, "");
    ponerPunto("punto_casa", "verde");
  } else if (d.wifi_casa_nombre || d.wifi_casa_activo) {
    var aviso = avisoWifi(d);
    var motivo = d.motivo_red || "";
    var errorRed = (motivo === "clave" || motivo === "no_encontrada" || motivo === "fallo");
    texto("nota_casa", aviso || tr("wifi_conectando"), aviso ? "aviso" : "");
    ponerPunto("punto_casa", errorRed ? "rojo" : "naranja");
  } else if (buscandoRedes) {
    texto("nota_casa", tr("wifi_conectando"), "");
    ponerPunto("punto_casa", "naranja");
  } else {
    texto("nota_casa", tr("wifi_sin"), "");
    ponerPunto("punto_casa", "gris");
  }
  if (d.bluetooth_conectado) {
    texto("estado_ble", tr("ble_conectado"), "");
    ponerPunto("punto_ble", "verde");
  } else if (d.bluetooth) {
    texto("estado_ble", tr("ble_activo"), "");
    ponerPunto("punto_ble", "verde");
  } else {
    texto("estado_ble", tr("ble_no"), "aviso");
    ponerPunto("punto_ble", "rojo");
  }
  texto("nota_reles", fraseAmpliadora(d), "");
  ponerPunto("punto_ampliadora", ampliadoraEncendida(d) ? "verde" : "gris");
  ampliadoraOn = ampliadoraEncendida(d);
  actualizarCuenta(d);
}
function actualizarCuenta(d) {
  var queda = segundosRestantes(d);
  var boton = document.getElementById("probar");
  if (queda > 0) {
    cuentaActiva = true;
    boton.textContent = String(queda);
    boton.className = "pulsado";
    clearTimeout(relojCuenta);
    relojCuenta = setTimeout(function () { leerEstado(false); }, 400);
  } else {
    cuentaActiva = false;
    boton.textContent = tr("cinco");
    boton.className = "secundario";
    clearTimeout(relojCuenta);
  }
}
function leerEstado(tambienPrograma) {
  fetch("/api/estado").then(function (r) { return r.json(); }).then(function (d) {
    pintarEstado(d);
    if (tambienPrograma) mirarPrograma(!d.wifi_casa_conectada, d.version);
  }).catch(function () {
    document.getElementById("pastilla_version").textContent = tr("version");
  });
}
function mostrarNotas(d) {
  var caja = document.getElementById("notas_version");
  var notas = (idioma === "en" ? (d && d.notas_en) : (d && d.notas_es)) || (d && d.notas_es) || (d && d.notas_en) || "";
  if (notas) {
    caja.textContent = notas;
    caja.className = "notas";
  } else {
    caja.textContent = "";
    caja.className = "notas oculto";
  }
}
function pintarActualizacion(d) {
  ultimaActualizacion = d;
  var instalar = document.getElementById("instalar");
  var reintentar = document.getElementById("reintentar");
  instalar.className = "oculto";
  reintentar.className = "oculto";
  mostrarNotas({});
  if (!d) return;
  if (d && d.hay_nueva && d.version_remota) {
    plan = d;
    plan.modo = "pico";
    texto("nota_version", (d.prueba ? tr("nueva_prueba") : tr("nueva")) + d.version_remota, "aviso");
    mostrarNotas(d);
    instalar.className = "";
    return;
  }
  plan = null;
  if (!d || !d.internet || d.error === "sin_internet") {
    texto("nota_version", tr("sin_red_act"), "aviso");
    return;
  }
  if (d.error) {
    var motivo = tr("err_" + d.error) || d.error;
    var extra = (d.error === "http" && d.codigo) ? " (HTTP " + d.codigo + ")" : "";
    texto("nota_version", tr("no_pude") + " " + motivo + extra, "aviso");
    mostrarNotas({});
    reintentar.className = "secundario";
    return;
  }
  var ver = (d && d.version_local) || "";
  texto("nota_version", tr("ultima") + ver + ")", "ok");
}
function terminarMirada(d) {
  if (miradaAcabada) {
    if (d && !d.error && d.internet) pintarActualizacion(d);
    return;
  }
  miradaAcabada = true;
  mirandoPrograma = false;
  clearTimeout(relojMirada);
  pintarActualizacion(d);
}
function mirarPrograma(sinInternet, local) {
  if (mirandoPrograma) return;
  miradaAcabada = false;
  mirandoPrograma = true;
  plan = null;
  texto("nota_version", tr("mirando"), "");
  document.getElementById("instalar").className = "oculto";
  document.getElementById("reintentar").className = "oculto";
  document.getElementById("notas_version").className = "notas oculto";
  clearTimeout(relojMirada);
  relojMirada = setTimeout(function () {
    terminarMirada({internet: !sinInternet, error: sinInternet ? "sin_internet" : "red", version_local: local || ""});
  }, 20000);
  if (sinInternet) {
    terminarMirada({internet: false, error: "sin_internet", version_local: local || ""});
    return;
  }
  fetch("/api/actualizacion").then(function (r) { return r.json(); }).then(function (d) {
    terminarMirada(d || {internet: true, error: "json"});
  }).catch(function () {
    terminarMirada({internet: true, error: "red", version_local: local || ""});
  });
}
function reiniciarMirada() {
  miradaAcabada = false;
  mirandoPrograma = false;
  clearTimeout(relojMirada);
  var d = ultimoEstado || {};
  mirarPrograma(!d.wifi_casa_conectada, d.version);
}
function guardar(cuerpo, notaId) {
  fetch("/api/ajustes", {method: "POST", body: JSON.stringify(cuerpo)}).then(function (r) {
    return r.json();
  }).then(function (d) {
    if (!d.ok) {
      texto(notaId, tr("no_guardo") + d.error, "aviso");
      return;
    }
    if (d.reinicio) texto(notaId, tr("guardado_reinicio"), "ok");
    else {
      texto(notaId, tr("guardado"), "ok");
      leerEstado(false);
    }
  }).catch(function () {
    texto(notaId, tr("no_pude_guardar"), "aviso");
  });
}
document.getElementById("nombre").addEventListener("input", function () {
  var limpio = filtrarNombre(this.value);
  if (this.value !== limpio) this.value = limpio;
});
document.getElementById("guardar_nombre").onclick = function () {
  var nombre = filtrarNombre(document.getElementById("nombre").value);
  document.getElementById("nombre").value = nombre;
  if (!nombre) {
    texto("nota_nombre", tr("nombre_invalido"), "aviso");
    return;
  }
  guardar({nombre: nombre}, "nota_nombre");
};
document.getElementById("guardar_casa").onclick = function () {
  guardar({
    wifi_casa_nombre: nombreDeCasa(),
    wifi_casa_clave: document.getElementById("casa_clave").value
  }, "nota_casa");
};
document.getElementById("guardar_propia").onclick = function () {
  guardar({clave_red: document.getElementById("clave").value}, "nota_propia");
};
document.getElementById("versiones_prueba").onchange = function () {
  var valor = !!this.checked;
  fetch("/api/ajustes", {method: "POST", body: JSON.stringify({versiones_prueba: valor})}).then(function (r) {
    return r.json();
  }).then(function (d) {
    if (d.ok) {
      if (ultimoEstado) ultimoEstado.versiones_prueba = valor;
      reiniciarMirada();
    }
  }).catch(function () {
    texto("nota_version", tr("no_pude_guardar"), "aviso");
  });
};
document.getElementById("reintentar").onclick = function () { reiniciarMirada(); };
document.getElementById("test_rele").onclick = function () {
  var accion = ampliadoraOn ? "ampliadora_off" : "ampliadora_on";
  if (ampliadoraOn) fetch("/api/parar", {method: "POST", body: "{}"}).catch(function () {});
  fetch("/api/reles", {method: "POST", body: JSON.stringify({accion: accion})}).then(function (r) {
    return r.json();
  }).then(function (d) {
    if (d.ok) {
      if (ultimoEstado) ultimoEstado.estado = d.estado;
      pintarEstado(ultimoEstado || d);
    } else texto("nota_reles", d.error, "aviso");
  }).catch(function () {
    texto("nota_reles", tr("no_pude_hablar"), "aviso");
  });
};
document.getElementById("probar").onclick = function () {
  if (cuentaActiva) return;
  fetch("/api/exponer", {method: "POST", body: JSON.stringify({segundos: 5})}).then(function (r) {
    return r.json();
  }).then(function (d) {
    if (d.ok) {
      if (ultimoEstado) ultimoEstado.estado = d.estado || "exponiendo 5.000";
      else ultimoEstado = {estado: d.estado || "exponiendo 5.000"};
      pintarEstado(ultimoEstado);
    } else texto("nota_reles", d.error, "aviso");
  }).catch(function () {
    texto("nota_reles", tr("no_pude_hablar"), "aviso");
  });
};
function nombreDeCasa() {
  var lista = document.getElementById("elegir_red");
  if (!lista || lista.value === "__otra__") return document.getElementById("casa_nombre").value;
  return lista.value || "";
}
function mostrarManual(ver) {
  document.getElementById("casa_nombre").className = ver ? "" : "oculto";
  document.getElementById("etiqueta_casa").className = ver ? "" : "oculto";
}
function ponerRedElegida(nombre) {
  var lista = document.getElementById("elegir_red");
  var i, existe = false;
  for (i = 0; i < lista.options.length; i++) {
    if (lista.options[i].value === nombre) existe = true;
  }
  if (!existe && nombre) {
    var opcion = document.createElement("option");
    opcion.value = nombre;
    opcion.textContent = nombre;
    lista.insertBefore(opcion, lista.options[lista.options.length - 1] || null);
  }
  lista.value = nombre;
  mostrarManual(false);
}
function llenarRedes(redes, elegida) {
  var lista = document.getElementById("elegir_red");
  var actual = nombreDeCasa() || elegida || "";
  lista.innerHTML = "";
  var vacia = document.createElement("option");
  vacia.value = "";
  vacia.textContent = tr("elige_red");
  lista.appendChild(vacia);
  var i;
  for (i = 0; i < redes.length; i++) {
    var opcion = document.createElement("option");
    opcion.value = redes[i];
    opcion.textContent = redes[i];
    lista.appendChild(opcion);
  }
  var otra = document.createElement("option");
  otra.value = "__otra__";
  otra.textContent = tr("otra_red");
  lista.appendChild(otra);
  if (actual) ponerRedElegida(actual);
}
function buscarRedes() {
  if (buscandoRedes) return;
  buscandoRedes = true;
  if (ultimoEstado && !ultimoEstado.wifi_casa_conectada) {
    ponerPunto("punto_casa", "naranja");
  }
  var previa = nombreDeCasa();
  fetch("/api/redes").then(function (r) { return r.json(); }).then(function (d) {
    llenarRedes(d.redes || [], previa);
    buscandoRedes = false;
    if (ultimoEstado) pintarEstado(ultimoEstado);
  }).catch(function () {
    buscandoRedes = false;
  });
}
document.getElementById("elegir_red").addEventListener("focus", buscarRedes);
document.getElementById("elegir_red").addEventListener("mousedown", buscarRedes);
document.getElementById("elegir_red").onchange = function () {
  mostrarManual(this.value === "__otra__");
};
document.getElementById("instalar").onclick = function () {
  if (!plan || !plan.archivos) return;
  fetch("/api/actualizacion/instalar", {method: "POST", body: JSON.stringify({archivos: plan.archivos})}).then(function (r) {
    return r.json();
  }).then(function (d) {
    texto("nota_version", d.ok ? tr("instalado") : (tr("no_instalo") + d.error), d.ok ? "ok" : "aviso");
  });
};
document.getElementById("idioma_es").onclick = function () { aplicarIdioma("es"); };
document.getElementById("idioma_en").onclick = function () { aplicarIdioma("en"); };
idioma = idiomaInicial();
aplicarIdioma(idioma);
leerEstado(true);
</script>
</body>
</html>
"""


_PAGINA_BYTES = None


def html_pagina():
    global _PAGINA_BYTES
    if _PAGINA_BYTES is None:
        _PAGINA_BYTES = PAGINA.encode("utf-8")
    return _PAGINA_BYTES
