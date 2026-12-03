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
  --blanco: #FFFFFF;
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
.marca {
  margin: 0 0 0.7rem;
  font-size: 0.75rem;
  font-weight: 650;
  letter-spacing: 0.22em;
  color: var(--texto);
}
h1 { font-size: 1.5rem; font-weight: 650; margin: 0 0 0.35rem; color: var(--texto); }
#version, #nota_ble { margin: 0; color: var(--rosa); font-size: 0.95rem; }
#nota_ble { margin-top: 0.25rem; }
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
input[type="text"], input[type="password"], select {
  width: 100%;
  padding: 0.7rem 0.8rem;
  border-radius: var(--radio);
  border: 0.0625rem solid var(--linea);
  background: var(--fondo);
  color: var(--texto);
  font: inherit;
}
input:focus, select:focus, button:focus {
  outline: 0.125rem solid var(--rosa);
  outline-offset: 0.1rem;
}
.fila { display: flex; flex-wrap: wrap; gap: 0.65rem; margin-top: 0.35rem; }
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
button.peligro {
  background: transparent;
  color: var(--rosa);
  border-color: var(--acento);
}
button.peligro:hover { background: var(--acento); color: var(--texto); }
.aviso, .ok { color: var(--rosa); }
.pie { margin-top: 2rem; font-size: 0.9rem; color: var(--rosa); }
a { color: var(--rosa); }
.oculto { display: none; }
</style>
</head>
<body>
<main>
  <header class="cabecera">
    <p class="marca">DISPARATIMER</p>
    <h1>Ajustes de DisparaTimer</h1>
    <p id="version">Versión …</p>
    <p id="nota_ble"></p>
  </header>

  <section class="tarjeta">
    <h2>Red del temporizador</h2>
    <p>El móvil se conecta a esta red. Si tienes varios aparatos en el mismo cuarto, ponle a cada uno un nombre distinto. En el navegador abre http://192.168.4.1 o http://disparatimer.local.</p>
    <label for="nombre">Nombre de la red</label>
    <input id="nombre" type="text" maxlength="32" autocomplete="off">
    <label for="clave">Clave nueva</label>
    <input id="clave" type="password" maxlength="63" autocomplete="new-password" placeholder="En blanco = dejar la de ahora">
    <p>La clave, si la cambias, tiene que tener entre 8 y 63 caracteres.</p>
  </section>

  <section class="tarjeta">
    <h2>Wi-Fi de casa (opcional)</h2>
    <p>Si no entra en el Wi-Fi de casa, el temporizador vuelve solo a su red. Hace falta para mirar si hay un programa nuevo.</p>
    <label><input id="casa_activa" type="checkbox"> Usar también el Wi-Fi de casa</label>
    <label for="elegir_red">Red de casa</label>
    <select id="elegir_red">
      <option value="">Elige una red</option>
      <option value="__otra__">Otra red (escribir a mano)</option>
    </select>
    <div class="fila">
      <button id="buscar_redes" type="button" class="secundario">Actualizar</button>
    </div>
    <p id="nota_redes"></p>
    <p id="ip_casa"></p>
    <label for="casa_nombre" id="etiqueta_casa" class="oculto">Otra red (escribir a mano)</label>
    <input id="casa_nombre" class="oculto" type="text" maxlength="32" autocomplete="off">
    <label for="casa_clave">Clave del Wi-Fi de casa</label>
    <input id="casa_clave" type="password" maxlength="63" autocomplete="new-password" placeholder="En blanco = no cambiar">
    <div class="fila">
      <button id="guardar" type="button">Guardar ajustes</button>
    </div>
    <p id="nota_guardar"></p>
  </section>

  <section class="tarjeta">
    <h2>Probar los relés</h2>
    <p>La ampliadora y la luz de seguridad se turnan: cuando una enciende, la otra se apaga.</p>
    <div class="fila">
      <button type="button" data-rele="ampliadora_on">Encender ampliadora</button>
      <button type="button" class="secundario" data-rele="ampliadora_off">Apagar ampliadora</button>
      <button type="button" class="secundario" data-rele="intercambiar">Intercambiar</button>
      <button type="button" id="probar">Probar 5 segundos</button>
      <button type="button" class="peligro" id="parar">Parar</button>
    </div>
    <p id="nota_reles"></p>
  </section>

  <section class="tarjeta">
    <h2>Programa</h2>
    <p id="programa_instalado">Programa de DisparaTimer — versión instalada …</p>
    <p id="nota_version"></p>
    <div class="fila">
      <button id="instalar" type="button" class="oculto">Instalar</button>
    </div>
  </section>

  <div class="fila">
    <button id="fabrica" type="button" class="peligro">Volver a los ajustes de fábrica</button>
  </div>

  <p class="pie">DisparaTimer. © 2026 Disparafilm. Basado en el trabajo original de <a href="https://github.com/visogonzalez/DisparaTimer">visogonzalez</a> (GPL-3.0). <a href="https://apps.apple.com/es/app/disparatimer/id6744536272">App iOS</a> - <a href="https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer">App Android</a>.</p>
</main>
<script>
function texto(id, valor, clase) {
  var n = document.getElementById(id);
  n.textContent = valor || "";
  n.className = clase || "";
}
var plan = null;
var miradaAcabada = false;
var mirandoPrograma = false;
var relojMirada = 0;
function leerEstado(tambienPrograma) {
  fetch("/api/estado").then(function (r) { return r.json(); }).then(function (d) {
    document.getElementById("version").textContent = "Versión " + d.version;
    document.getElementById("programa_instalado").textContent = "Programa de DisparaTimer — versión instalada " + d.version;
    document.getElementById("nombre").value = d.nombre_red || "";
    document.getElementById("casa_activa").checked = !!d.wifi_casa_activo;
    llenarRedes([], d.wifi_casa_nombre || "");
    if (d.ip_casa) {
      texto("ip_casa", "Dirección en casa: " + d.ip_casa + ". También http://disparatimer.local", "ok");
    } else {
      texto("ip_casa", "", "");
    }
    if (d.aviso_red) texto("nota_redes", d.aviso_red, "aviso");
    if (d.estado) texto("nota_reles", "Estado: " + d.estado, "ok");
    if (d.bluetooth) {
      var ble = "Bluetooth: activo · " + (d.bluetooth_nombre || "DisparaTimer");
      if (d.bluetooth_conectado) ble += " · conectado";
      texto("nota_ble", ble, "ok");
    } else {
      texto("nota_ble", "Bluetooth: no disponible", "aviso");
    }
    if (tambienPrograma) mirarPrograma(!d.wifi_casa_conectada, d.version);
  }).catch(function () {
    document.getElementById("version").textContent = "Versión";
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
  return "Tienes la última versión (" + ver + ").";
}
function mirarPrograma(sinInternet, local) {
  if (mirandoPrograma || miradaAcabada) return;
  texto("nota_version", "Mirando…", "");
  miradaAcabada = false;
  mirandoPrograma = true;
  relojMirada = setTimeout(function () {
    terminarMirada(sinInternet ? "Para buscar actualizaciones, conecta el temporizador al Wi-Fi de casa." : ultimaVersion(null, local), "ok", false);
  }, 15000);
  if (sinInternet) {
    terminarMirada("Para buscar actualizaciones, conecta el temporizador al Wi-Fi de casa.", "aviso", false);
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
      terminarMirada("Para buscar actualizaciones, conecta el temporizador al Wi-Fi de casa.", "aviso", false);
      return;
    }
    terminarMirada(ultimaVersion(d, local), "ok", false);
  }).catch(function () {
    terminarMirada(ultimaVersion(null, local), "ok", false);
  });
}
document.getElementById("guardar").onclick = function () {
  var cuerpo = {
    nombre_red: document.getElementById("nombre").value,
    clave_red: document.getElementById("clave").value,
    wifi_casa_activo: document.getElementById("casa_activa").checked,
    wifi_casa_nombre: nombreDeCasa(),
    wifi_casa_clave: document.getElementById("casa_clave").value
  };
  fetch("/api/ajustes", {method: "POST", body: JSON.stringify(cuerpo)}).then(function (r) {
    return r.json();
  }).then(function (d) {
    if (!d.ok) {
      texto("nota_guardar", "No se guardó: " + d.error, "aviso");
      return;
    }
    if (d.reinicio) {
      texto("nota_guardar", "Guardado. El temporizador se reinicia. Vuelve a conectarte a su red.", "ok");
    } else {
      texto("nota_guardar", "Guardado.", "ok");
      leerEstado(false);
    }
  });
};
function rele(accion) {
  texto("nota_reles", "Mandando…", "");
  fetch("/api/reles", {method: "POST", body: JSON.stringify({accion: accion})}).then(function (r) {
    return r.json();
  }).then(function (d) {
    texto("nota_reles", d.ok ? ("Estado: " + d.estado) : d.error, d.ok ? "ok" : "aviso");
  }).catch(function () {
    texto("nota_reles", "No pude hablar con el temporizador. Prueba a recargar la página.", "aviso");
  });
}
var botones = document.querySelectorAll("[data-rele]");
for (var i = 0; i < botones.length; i++) {
  botones[i].onclick = function () { rele(this.getAttribute("data-rele")); };
}
document.getElementById("probar").onclick = function () {
  texto("nota_reles", "Mandando…", "");
  fetch("/api/exponer", {method: "POST", body: JSON.stringify({segundos: 5})}).then(function (r) {
    return r.json();
  }).then(function (d) {
    texto("nota_reles", d.ok ? "Exponiendo 5 segundos." : d.error, d.ok ? "ok" : "aviso");
  }).catch(function () {
    texto("nota_reles", "No pude hablar con el temporizador. Prueba a recargar la página.", "aviso");
  });
};
document.getElementById("parar").onclick = function () {
  fetch("/api/parar", {method: "POST", body: "{}"}).then(function () {
    texto("nota_reles", "Parado. Ampliadora apagada.", "ok");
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
  var i;
  var existe = false;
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
  otra.textContent = "Otra red (escribir a mano)";
  lista.appendChild(otra);
  if (elegida) ponerRedElegida(elegida);
}
document.getElementById("elegir_red").onchange = function () {
  mostrarManual(this.value === "__otra__");
  if (this.value && this.value !== "__otra__") document.getElementById("casa_activa").checked = true;
};
document.getElementById("buscar_redes").onclick = function () {
  texto("nota_redes", "Buscando redes…", "");
  fetch("/api/redes").then(function (r) { return r.json(); }).then(function (d) {
    llenarRedes(d.redes || [], nombreDeCasa());
    texto("nota_redes", (d.redes || []).length ? "Elige una red." : "No veo redes. Elige «Otra red».", (d.redes || []).length ? "ok" : "aviso");
  }).catch(function () {
    texto("nota_redes", "No pude buscar redes.", "aviso");
  });
};
document.getElementById("fabrica").onclick = function () {
  if (!window.confirm("Se borran el nombre de la red, la clave, el Wi-Fi de casa y la calibración. El programa se queda.")) return;
  fetch("/api/fabrica", {method: "POST", body: "{}"}).then(function (r) { return r.json(); }).then(function (d) {
    texto("nota_guardar", d.ok ? "Listo. La placa se reinicia con los ajustes de fábrica." : "No se pudo.", d.ok ? "ok" : "aviso");
  });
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
