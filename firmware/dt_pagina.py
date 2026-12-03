# DisparaTimer — página de ajustes que sirve la propia Pico.
# © 2026 Disparafilm
# Basado en el trabajo original de visogonzalez (GPL-3.0)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer
# Modificado en diciembre de 2026.

PAGINA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ajustes de DisparaTimer</title>
<style>
:root {
  --fondo: #0F0F0F;
  --tarjeta: #181816;
  --texto: #F4F4EF;
  --rosa: #FBE4E0;
  --acento: #993333;
  --linea: #3a2a2a;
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
input:focus, select:focus, button:focus, .pastilla:focus {
  outline: 0.125rem solid var(--rosa);
  outline-offset: 0.1rem;
}
.fila { display: flex; flex-wrap: wrap; gap: 0.65rem; margin-top: 0.7rem; }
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
          <h1>Ajustes de DisparaTimer</h1>
        </div>
      </div>
      <a class="pastilla" href="#actualizaciones" id="pastilla_version">Versión …</a>
    </div>
  </header>

  <section class="tarjeta">
    <h2>Nombre de tu DisparaTimer</h2>
    <p>El nombre que aparecerá cuando lo busques por Bluetooth o Wi-Fi.</p>
    <input id="nombre" type="text" maxlength="20" autocomplete="off" spellcheck="false">
    <div class="fila">
      <button id="guardar_nombre" type="button">Guardar</button>
    </div>
    <p id="nota_nombre"></p>
  </section>

  <section class="tarjeta">
    <h2>Bluetooth</h2>
    <p>Puedes conectar tu dispositivo por Bluetooth para controlarlo. Si tienes problemas, la conexión más estable es por la Wi-Fi propia.</p>
    <p id="estado_ble"></p>
  </section>

  <section class="tarjeta">
    <h2>Conecta DisparaTimer a tu red Wi-Fi</h2>
    <p>Opcional, pero necesario para actualizar tu DisparaTimer.</p>
    <label for="elegir_red">Red Wi-Fi</label>
    <select id="elegir_red">
      <option value="">Elige una red</option>
      <option value="__otra__">Otra red</option>
    </select>
    <label for="casa_nombre" id="etiqueta_casa" class="oculto">Nombre de la red</label>
    <input id="casa_nombre" class="oculto" type="text" maxlength="32" autocomplete="off">
    <label for="casa_clave">Contraseña</label>
    <input id="casa_clave" type="text" maxlength="63" autocomplete="off" spellcheck="false">
    <div class="fila">
      <button id="guardar_casa" type="button">Guardar</button>
    </div>
    <p id="nota_casa"></p>
  </section>

  <section class="tarjeta">
    <h2>Wi-Fi propio</h2>
    <p>Cambia la contraseña para acceder al Wi-Fi generado por tu DisparaTimer.</p>
    <label for="clave">Contraseña</label>
    <input id="clave" type="text" maxlength="63" autocomplete="off" spellcheck="false">
    <div class="fila">
      <button id="guardar_propia" type="button">Guardar</button>
    </div>
    <p id="nota_propia"></p>
  </section>

  <section class="tarjeta" id="actualizaciones">
    <h2>Buscar actualizaciones</h2>
    <p id="nota_version"></p>
    <div class="fila">
      <button id="instalar" type="button" class="oculto">Actualizar</button>
    </div>
  </section>

  <section class="tarjeta">
    <h2>Test</h2>
    <p>Prueba tu DisparaTimer desde aquí.</p>
    <div class="fila">
      <button type="button" id="test_rele">Test</button>
      <button type="button" class="secundario" id="probar">5 segundos</button>
    </div>
    <p id="nota_reles"></p>
  </section>

  <p class="pie">DisparaTimer. © 2026 Disparafilm. Basado en el trabajo original de <a href="https://github.com/visogonzalez/DisparaTimer">visogonzalez</a> (GPL-3.0).<br><a href="https://apps.apple.com/es/app/disparatimer/id6744536272">App iOS</a> · <a href="https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer">App Android</a><br><a href="https://disparafilm.com" target="_blank" rel="noopener">disparafilm.com</a> · <a href="https://instagram.disparafilm.com" target="_blank" rel="noopener">Instagram</a></p>
</main>
<script>
function texto(id, valor, clase) {
  var n = document.getElementById(id);
  if (!n) return;
  n.textContent = valor || "";
  n.className = clase || "";
}
function filtrarNombre(valor) {
  var salida = "";
  var i, c;
  valor = valor || "";
  for (i = 0; i < valor.length; i++) {
    c = valor.charAt(i);
    if (c === " " || c === "_") c = "-";
    if ((c >= "A" && c <= "Z") || (c >= "a" && c <= "z") || (c >= "0" && c <= "9") || c === "-") {
      salida += c;
    }
    if (salida.length >= 20) break;
  }
  return salida;
}
function fraseAmpliadora(d) {
  if (d && (d.estado === "manual" || (d.estado && d.estado.indexOf("exponiendo") === 0))) {
    return "Ampliadora encendida";
  }
  return "Ampliadora apagada";
}
var plan = null;
var miradaAcabada = false;
var mirandoPrograma = false;
var relojMirada = 0;
var ampliadoraOn = false;
var buscandoRedes = false;
function leerEstado(tambienPrograma) {
  fetch("/api/estado").then(function (r) { return r.json(); }).then(function (d) {
    var ver = "Versión " + (d.version || "");
    document.getElementById("pastilla_version").textContent = ver;
    document.getElementById("nombre").value = filtrarNombre(d.nombre || d.bluetooth_nombre || "");
    document.getElementById("clave").value = d.clave_red || "";
    document.getElementById("casa_clave").value = d.wifi_casa_clave || "";
    llenarRedes([], d.wifi_casa_nombre || "");
    if (d.wifi_casa_conectada && d.wifi_casa_nombre) {
      texto("nota_casa", "Conectado a " + d.wifi_casa_nombre, "ok");
    } else if (d.aviso_red) {
      texto("nota_casa", d.aviso_red, "aviso");
    } else {
      texto("nota_casa", "", "");
    }
    if (d.bluetooth_conectado) texto("estado_ble", "Conectado", "ok");
    else if (d.bluetooth) texto("estado_ble", "Activo", "ok");
    else texto("estado_ble", "No disponible", "aviso");
    texto("nota_reles", fraseAmpliadora(d), "ok");
    ampliadoraOn = fraseAmpliadora(d) === "Ampliadora encendida";
    if (tambienPrograma) mirarPrograma(!d.wifi_casa_conectada, d.version);
  }).catch(function () {
    document.getElementById("pastilla_version").textContent = "Versión";
  });
}
function terminarMirada(mensaje, clase, hayBoton) {
  if (miradaAcabada) return;
  miradaAcabada = true;
  mirandoPrograma = false;
  clearTimeout(relojMirada);
  texto("nota_version", mensaje, clase);
  document.getElementById("instalar").className = hayBoton ? "" : "oculto";
}
function ultimaVersion(d, local) {
  var ver = (d && d.version_local) || local || "";
  return "Tienes la última versión (" + ver + ")";
}
function mirarPrograma(sinInternet, local) {
  if (mirandoPrograma || miradaAcabada) return;
  texto("nota_version", "Mirando…", "");
  miradaAcabada = false;
  mirandoPrograma = true;
  relojMirada = setTimeout(function () {
    terminarMirada(sinInternet ? "Conecta DisparaTimer a tu red Wi-Fi para buscar actualizaciones." : ultimaVersion(null, local), "ok", false);
  }, 15000);
  if (sinInternet) {
    terminarMirada("Conecta DisparaTimer a tu red Wi-Fi para buscar actualizaciones.", "aviso", false);
    return;
  }
  fetch("/api/actualizacion").then(function (r) { return r.json(); }).then(function (d) {
    if (d && d.hay_nueva && d.version_remota) {
      plan = d;
      plan.modo = "pico";
      terminarMirada("Hay una versión nueva: " + d.version_remota, "aviso", true);
      return;
    }
    plan = null;
    if (!d || !d.internet || d.error === "sin_internet") {
      terminarMirada("Conecta DisparaTimer a tu red Wi-Fi para buscar actualizaciones.", "aviso", false);
      return;
    }
    terminarMirada(ultimaVersion(d, local), "ok", false);
  }).catch(function () {
    terminarMirada(ultimaVersion(null, local), "ok", false);
  });
}
function guardar(cuerpo, notaId) {
  fetch("/api/ajustes", {method: "POST", body: JSON.stringify(cuerpo)}).then(function (r) {
    return r.json();
  }).then(function (d) {
    if (!d.ok) {
      texto(notaId, "No se guardó: " + d.error, "aviso");
      return;
    }
    if (d.reinicio) {
      texto(notaId, "Guardado. El temporizador se reinicia. Vuelve a conectarte a su red.", "ok");
    } else {
      texto(notaId, "Guardado.", "ok");
      leerEstado(false);
    }
  }).catch(function () {
    texto(notaId, "No pude guardar. Prueba a recargar la página.", "aviso");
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
    texto("nota_nombre", "El nombre solo puede tener letras, números y guiones.", "aviso");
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
document.getElementById("test_rele").onclick = function () {
  var accion = ampliadoraOn ? "ampliadora_off" : "ampliadora_on";
  if (ampliadoraOn) {
    fetch("/api/parar", {method: "POST", body: "{}"}).catch(function () {});
  }
  fetch("/api/reles", {method: "POST", body: JSON.stringify({accion: accion})}).then(function (r) {
    return r.json();
  }).then(function (d) {
    if (d.ok) {
      texto("nota_reles", fraseAmpliadora(d), "ok");
      ampliadoraOn = fraseAmpliadora(d) === "Ampliadora encendida";
    } else texto("nota_reles", d.error, "aviso");
  }).catch(function () {
    texto("nota_reles", "No pude hablar con el temporizador. Prueba a recargar la página.", "aviso");
  });
};
document.getElementById("probar").onclick = function () {
  fetch("/api/exponer", {method: "POST", body: JSON.stringify({segundos: 5})}).then(function (r) {
    return r.json();
  }).then(function (d) {
    if (d.ok) {
      texto("nota_reles", "Ampliadora encendida", "ok");
      ampliadoraOn = true;
      setTimeout(function () { leerEstado(false); }, 5200);
    } else texto("nota_reles", d.error, "aviso");
  }).catch(function () {
    texto("nota_reles", "No pude hablar con el temporizador. Prueba a recargar la página.", "aviso");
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
  vacia.textContent = "Elige una red";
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
  otra.textContent = "Otra red";
  lista.appendChild(otra);
  if (actual) ponerRedElegida(actual);
}
function buscarRedes() {
  if (buscandoRedes) return;
  buscandoRedes = true;
  var previa = nombreDeCasa();
  fetch("/api/redes").then(function (r) { return r.json(); }).then(function (d) {
    llenarRedes(d.redes || [], previa);
    buscandoRedes = false;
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
    texto("nota_version", d.ok ? "Instalado. La placa se reinicia." : ("No se instaló: " + d.error), d.ok ? "ok" : "aviso");
  });
};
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
