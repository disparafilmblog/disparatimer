# DisparaTimer — página de ajustes que sirve la propia Pico.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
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
  --color-fondo: #141311;
  --color-superficie: #221f1b;
  --color-texto: #f3efe4;
  --color-texto-suave: #c9c0b0;
  --color-linea: #3c362e;
  --color-acento: #e6c36a;
  --color-acento-texto: #1c160c;
  --color-peligro: #e07a5f;
  --color-ok: #8fbfa2;
  --espacio-xs: 0.5rem;
  --espacio-s: 0.75rem;
  --espacio-m: 1rem;
  --espacio-l: 1.5rem;
  --espacio-xl: 2rem;
  --radio: 0.75rem;
  --texto-base: 1.125rem;
  --texto-grande: 1.5rem;
  --texto-pequeno: 0.9rem;
  --ancho: 40rem;
  --linea: 0.0625rem;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--color-fondo);
  color: var(--color-texto);
  font-family: system-ui, sans-serif;
  font-size: var(--texto-base);
  line-height: 1.45;
}
main {
  max-width: var(--ancho);
  margin: 0 auto;
  padding: var(--espacio-l) var(--espacio-m) var(--espacio-xl);
}
h1 { font-size: var(--texto-grande); margin: 0 0 var(--espacio-s); }
h2 { font-size: var(--texto-base); margin: var(--espacio-l) 0 var(--espacio-s); }
p, li { color: var(--color-texto-suave); }
.tarjeta {
  background: var(--color-superficie);
  border: var(--linea) solid var(--color-linea);
  border-radius: var(--radio);
  padding: var(--espacio-m);
  margin-top: var(--espacio-m);
}
label { display: block; margin: var(--espacio-s) 0 var(--espacio-xs); }
input[type="text"], input[type="password"], input[type="number"] {
  width: 100%;
  padding: var(--espacio-s);
  border-radius: var(--radio);
  border: var(--linea) solid var(--color-linea);
  background: var(--color-fondo);
  color: var(--color-texto);
  font: inherit;
}
.fila { display: flex; flex-wrap: wrap; gap: var(--espacio-s); }
button, .boton {
  font: inherit;
  border: 0;
  border-radius: var(--radio);
  padding: var(--espacio-s) var(--espacio-m);
  background: var(--color-acento);
  color: var(--color-acento-texto);
  min-height: 3rem;
}
button.secundario { background: var(--color-linea); color: var(--color-texto); }
button.peligro { background: var(--color-peligro); color: var(--color-fondo); }
.aviso { color: var(--color-acento); }
.ok { color: var(--color-ok); }
.pie { margin-top: var(--espacio-xl); font-size: var(--texto-pequeno); }
a { color: var(--color-acento); }
</style>
</head>
<body>
<main>
  <h1>Ajustes de DisparaTimer</h1>
  <p id="resumen">Cargando…</p>
  <p id="aviso" class="aviso"></p>

  <section class="tarjeta">
    <h2>Red del temporizador</h2>
    <p>El móvil se conecta a esta red. Si tienes varios aparatos en el mismo cuarto, ponle a cada uno un nombre distinto.</p>
    <label for="nombre">Nombre de la red</label>
    <input id="nombre" type="text" maxlength="32" autocomplete="off">
    <label for="clave">Clave nueva</label>
    <input id="clave" type="password" maxlength="63" autocomplete="new-password" placeholder="En blanco = dejar la de ahora">
    <p>La clave, si la cambias, tiene que tener entre 8 y 63 caracteres.</p>
  </section>

  <section class="tarjeta">
    <h2>Wi-Fi de casa (opcional)</h2>
    <p>Si no entra en el Wi-Fi de casa, el temporizador vuelve solo a su red.</p>
    <label><input id="casa_activa" type="checkbox"> Usar también el Wi-Fi de casa</label>
    <label for="casa_nombre">Nombre del Wi-Fi de casa</label>
    <input id="casa_nombre" type="text" maxlength="32" autocomplete="off">
    <label for="casa_clave">Clave del Wi-Fi de casa</label>
    <input id="casa_clave" type="password" maxlength="63" autocomplete="new-password" placeholder="En blanco = no cambiar">
  </section>

  <section class="tarjeta">
    <h2>Calibración</h2>
    <p>Si la ampliadora se queda encendida un poco menos de lo que pides, pon un número positivo. Si se queda más, pon un número negativo. 1000 son un segundo. De fábrica está en 0.</p>
    <label for="ajuste">Ajuste en milisegundos (de -2000 a 2000)</label>
    <input id="ajuste" type="number" min="-2000" max="2000" step="1" value="0">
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
    <h2>Instalar un programa nuevo</h2>
    <p>Elige los archivos <strong>main.py</strong> y los que empiezan por <strong>dt_</strong>. No subas boot.py por aquí.</p>
    <input id="archivos" type="file" accept=".py" multiple>
    <div class="fila">
      <button id="subir" type="button">Subir archivos</button>
      <button id="aplicar" type="button" class="peligro">Instalar y reiniciar</button>
    </div>
    <p id="nota_firmware"></p>
  </section>

  <section class="tarjeta">
    <h2>Volver a los ajustes de fábrica</h2>
    <p>Apaga el temporizador. Une con un cable el pin <strong>GP22</strong> y el pin <strong>GND</strong> que está entre GP22 y GP21. Enchufa. El piloto parpadea. Quita el cable y vuelve a enchufar. Se borran el nombre de la red y la calibración. El programa no se borra.</p>
    <p>De fábrica la red vuelve a llamarse DISPARATIMER y la clave es DISPARAFILM.</p>
  </section>

  <p class="pie">DisparaTimer. Programa libre GPL-3.0, sin garantía.
  © 2026 Jesús Rodríguez de Medina (Disparafilm).
  Basado en el trabajo original de Juan Carlos Viso (visogonzalez).
  <a href="https://github.com/visogonzalez/DisparaTimer">Repositorio original</a>.
  <a href="https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer">App Android</a>.</p>
</main>
<script>
var hashes = {};
function texto(id, valor, clase) {
  var n = document.getElementById(id);
  n.textContent = valor || "";
  n.className = clase || "";
}
function leerEstado() {
  fetch("/api/estado").then(function (r) { return r.json(); }).then(function (d) {
    var linea = "Versión " + d.version + " · " + d.chip + " · " + d.estado;
    linea += " · red " + d.nombre_red + " · " + d.ip_propia;
    if (d.ip_casa) linea += " · casa " + d.ip_casa;
    texto("resumen", linea, "ok");
    texto("aviso", d.aviso_red || "", "aviso");
    document.getElementById("nombre").value = d.nombre_red || "";
    document.getElementById("casa_activa").checked = !!d.wifi_casa_activo;
    document.getElementById("casa_nombre").value = d.wifi_casa_nombre || "";
    document.getElementById("ajuste").value = d.ajuste_ms;
  }).catch(function () {
    texto("resumen", "No pude leer el estado. Recarga la página.", "aviso");
  });
}
document.getElementById("guardar").onclick = function () {
  var cuerpo = {
    nombre_red: document.getElementById("nombre").value,
    clave_red: document.getElementById("clave").value,
    wifi_casa_activo: document.getElementById("casa_activa").checked,
    wifi_casa_nombre: document.getElementById("casa_nombre").value,
    wifi_casa_clave: document.getElementById("casa_clave").value,
    ajuste_ms: document.getElementById("ajuste").value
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
      leerEstado();
    }
  });
};
function rele(accion) {
  fetch("/api/reles", {method: "POST", body: JSON.stringify({accion: accion})}).then(function (r) {
    return r.json();
  }).then(function (d) {
    texto("nota_reles", d.ok ? ("Estado: " + d.estado) : d.error, d.ok ? "ok" : "aviso");
    leerEstado();
  });
}
var botones = document.querySelectorAll("[data-rele]");
for (var i = 0; i < botones.length; i++) {
  botones[i].onclick = function () { rele(this.getAttribute("data-rele")); };
}
document.getElementById("probar").onclick = function () {
  fetch("/api/exponer", {method: "POST", body: JSON.stringify({segundos: 5})}).then(function (r) {
    return r.json();
  }).then(function (d) {
    texto("nota_reles", d.ok ? "Exponiendo 5 segundos." : d.error, d.ok ? "ok" : "aviso");
  });
};
document.getElementById("parar").onclick = function () {
  fetch("/api/parar", {method: "POST", body: "{}"}).then(function () {
    texto("nota_reles", "Parado. Ampliadora apagada.", "ok");
    leerEstado();
  });
};
document.getElementById("subir").onclick = function () {
  var entrada = document.getElementById("archivos");
  var lista = entrada.files;
  hashes = {};
  if (!lista.length) {
    texto("nota_firmware", "Primero elige los archivos.", "aviso");
    return;
  }
  var indice = 0;
  function siguiente() {
    if (indice >= lista.length) {
      texto("nota_firmware", "Subidos. Revisa y pulsa Instalar y reiniciar.", "ok");
      return;
    }
    var archivo = lista[indice];
    var nombre = archivo.name.split("/").pop().split("\\\\").pop();
    indice += 1;
    var lector = new FileReader();
    lector.onload = function () {
      fetch("/api/firmware", {
        method: "POST",
        headers: {"X-Archivo": nombre, "X-Tamano": String(lector.result.byteLength)},
        body: lector.result
      }).then(function (r) { return r.json(); }).then(function (d) {
        if (!d.ok) {
          texto("nota_firmware", nombre + ": " + d.error, "aviso");
          return;
        }
        hashes[nombre] = d.sha256;
        texto("nota_firmware", "Recibido " + nombre, "ok");
        siguiente();
      });
    };
    lector.readAsArrayBuffer(archivo);
  }
  siguiente();
};
document.getElementById("aplicar").onclick = function () {
  var nombres = [];
  for (var clave in hashes) nombres.push(clave);
  fetch("/api/firmware/aplicar", {
    method: "POST",
    body: JSON.stringify({archivos: nombres, hashes: hashes})
  }).then(function (r) { return r.json(); }).then(function (d) {
    if (!d.ok) {
      texto("nota_firmware", "No se instaló: " + d.error, "aviso");
      return;
    }
    texto("nota_firmware", "Instalado. La placa se reinicia. Espera unos segundos y recarga.", "ok");
  });
};
leerEstado();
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
