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
#lista_redes { display: flex; flex-wrap: wrap; gap: var(--espacio-s); }
.oculto { display: none; }
summary { cursor: pointer; color: var(--color-texto); }
</style>
</head>
<body>
<main>
  <h1>Ajustes de DisparaTimer</h1>
  <p id="version">Versión …</p>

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
    <p>Si no entra en el Wi-Fi de casa, el temporizador vuelve solo a su red. Hace falta para mirar si hay un programa nuevo.</p>
    <label><input id="casa_activa" type="checkbox"> Usar también el Wi-Fi de casa</label>
    <div class="fila">
      <button id="buscar_redes" type="button" class="secundario">Buscar redes</button>
      <button id="red_a_mano" type="button" class="secundario">Escribir a mano</button>
    </div>
    <div id="lista_redes"></div>
    <p id="nota_redes"></p>
    <label for="casa_nombre" id="etiqueta_casa" class="oculto">Nombre del Wi-Fi de casa</label>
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
    <p id="nota_version">Mirando…</p>
    <div class="fila">
      <button id="instalar" type="button" class="oculto">Instalar</button>
    </div>
  </section>

  <div class="fila">
    <button id="fabrica" type="button" class="peligro">Volver a los ajustes de fábrica</button>
  </div>

  <details class="tarjeta">
    <summary>Avanzado</summary>
    <h2>Calibración</h2>
    <p>Déjalo en 0. La app manda el tiempo exacto y la placa lo cuenta. Este número solo compensa si el relé o la bombilla tardan un poco. Positivo alarga la luz. 1000 son un segundo.</p>
    <label for="ajuste">Ajuste en milisegundos (de -2000 a 2000)</label>
    <input id="ajuste" type="number" min="-2000" max="2000" step="1" value="0">
    <h2>Si olvidas la clave</h2>
    <p>Apaga el temporizador. Une el pin GP22 con el GND que está entre GP22 y GP21. Enchufa. El piloto parpadea. Quita el cable. Se borran los ajustes. El programa se queda. La red vuelve a ser DISPARATIMER y la clave DISPARAFILM.</p>
    <h2>Subir archivos a mano</h2>
    <p>Solo si la instalación normal no funciona. Elige main.py y los archivos dt_. No subas boot.py.</p>
    <input id="archivos" type="file" accept=".py" multiple>
    <div class="fila">
      <button id="subir" type="button" class="secundario">Subir archivos</button>
      <button id="aplicar" type="button" class="secundario">Instalar y reiniciar</button>
    </div>
    <p id="nota_firmware"></p>
  </details>

  <p class="pie">DisparaTimer. © 2026 Disparafilm. Basado en el trabajo original de <a href="https://github.com/visogonzalez/DisparaTimer">visogonzalez</a> (GPL-3.0). <a href="https://apps.apple.com/es/app/disparatimer/id6744536272">App iOS</a> - <a href="https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer">App Android</a>.</p>
</main>
<script>
var hashes = {};
function texto(id, valor, clase) {
  var n = document.getElementById(id);
  n.textContent = valor || "";
  n.className = clase || "";
}
var plan = null;
function leerEstado() {
  fetch("/api/estado").then(function (r) { return r.json(); }).then(function (d) {
    document.getElementById("version").textContent = "Versión " + d.version;
    document.getElementById("nombre").value = d.nombre_red || "";
    document.getElementById("casa_activa").checked = !!d.wifi_casa_activo;
    document.getElementById("casa_nombre").value = d.wifi_casa_nombre || "";
    if (d.wifi_casa_nombre) {
      document.getElementById("casa_nombre").className = "";
      document.getElementById("etiqueta_casa").className = "";
    }
    document.getElementById("ajuste").value = d.ajuste_ms;
    if (d.aviso_red) texto("nota_redes", d.aviso_red, "aviso");
    mirarPrograma(d.version);
  }).catch(function () {
    document.getElementById("version").textContent = "Versión";
  });
}
function pintarPrograma(hay, remota) {
  var boton = document.getElementById("instalar");
  if (hay) {
    texto("nota_version", "Hay un programa nuevo (versión " + remota + ")", "aviso");
    boton.className = "";
    return;
  }
  if (remota) {
    texto("nota_version", "Tienes la última versión", "ok");
    boton.className = "oculto";
    plan = null;
    return;
  }
  texto("nota_version", "No puedo mirar si hay un programa nuevo.", "aviso");
  boton.className = "oculto";
  plan = null;
}
function numeros(texto) {
  return String(texto || "").replace(/^v/i, "").split(".").map(function (n) { return parseInt(n, 10) || 0; });
}
function esMasNueva(remota, local) {
  var a = numeros(remota);
  var b = numeros(local);
  var i;
  for (i = 0; i < 3; i++) {
    if ((a[i] || 0) !== (b[i] || 0)) return (a[i] || 0) > (b[i] || 0);
  }
  return false;
}
function mirarPrograma(local) {
  texto("nota_version", "Mirando…", "");
  fetch("/api/actualizacion").then(function (r) { return r.json(); }).then(function (d) {
    if (d.internet && d.version_remota) {
      plan = d;
      plan.modo = "pico";
      pintarPrograma(!!d.hay_nueva, d.version_remota);
      return;
    }
    mirarDesdeAqui(local);
  }).catch(function () { mirarDesdeAqui(local); });
}
function mirarDesdeAqui(local) {
  fetch("https://api.github.com/repos/disparafilmblog/disparatimer/releases/latest").then(function (r) {
    if (!r.ok) throw new Error("no");
    return r.json();
  }).then(function (datos) {
    var remota = String(datos.tag_name || "").replace(/^v/i, "");
    var archivos = [];
    var i;
    for (i = 0; i < (datos.assets || []).length; i++) {
      var asset = datos.assets[i];
      if (asset.name === "SHA256SUMS.txt" || (asset.name.slice(-3) === ".py" && asset.name !== "boot.py")) {
        archivos.push({nombre: asset.name, url: asset.browser_download_url, sha256: ""});
      }
    }
    plan = {modo: "navegador", archivos: archivos, version_remota: remota};
    pintarPrograma(esMasNueva(remota, local), remota);
  }).catch(function () {
    pintarPrograma(false, "");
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
document.getElementById("buscar_redes").onclick = function () {
  texto("nota_redes", "Buscando redes…", "");
  fetch("/api/redes").then(function (r) { return r.json(); }).then(function (d) {
    var caja = document.getElementById("lista_redes");
    caja.innerHTML = "";
    var redes = d.redes || [];
    if (!redes.length) {
      texto("nota_redes", "No veo redes. Puedes escribir el nombre a mano.", "aviso");
      return;
    }
    texto("nota_redes", "Elige una red.", "ok");
    var i;
    for (i = 0; i < redes.length; i++) {
      var boton = document.createElement("button");
      boton.type = "button";
      boton.className = "secundario";
      boton.textContent = redes[i];
      boton.onclick = function () {
        document.getElementById("casa_nombre").value = this.textContent;
        document.getElementById("casa_nombre").className = "";
        document.getElementById("etiqueta_casa").className = "";
        document.getElementById("casa_activa").checked = true;
      };
      caja.appendChild(boton);
    }
  }).catch(function () {
    texto("nota_redes", "No pude buscar redes.", "aviso");
  });
};
document.getElementById("red_a_mano").onclick = function () {
  document.getElementById("casa_nombre").className = "";
  document.getElementById("etiqueta_casa").className = "";
};
document.getElementById("fabrica").onclick = function () {
  if (!window.confirm("Se borran el nombre de la red, la clave, el Wi-Fi de casa y la calibración. El programa se queda.")) return;
  fetch("/api/fabrica", {method: "POST", body: "{}"}).then(function (r) { return r.json(); }).then(function (d) {
    texto("nota_guardar", d.ok ? "Listo. La placa se reinicia con los ajustes de fábrica." : "No se pudo.", d.ok ? "ok" : "aviso");
  });
};
document.getElementById("instalar").onclick = function () {
  if (!plan) return;
  if (plan.modo === "pico") {
    fetch("/api/actualizacion/instalar", {method: "POST", body: JSON.stringify({archivos: plan.archivos})}).then(function (r) {
      return r.json();
    }).then(function (d) {
      texto("nota_version", d.ok ? "Instalado. La placa se reinicia." : ("No se instaló: " + d.error), d.ok ? "ok" : "aviso");
    });
    return;
  }
  instalarDesdeAqui();
};
function instalarDesdeAqui() {
  var sumasUrl = "";
  var pys = [];
  var i;
  for (i = 0; i < plan.archivos.length; i++) {
    if (plan.archivos[i].nombre === "SHA256SUMS.txt") sumasUrl = plan.archivos[i].url;
    else pys.push(plan.archivos[i]);
  }
  fetch(sumasUrl).then(function (r) { return r.text(); }).then(function (textoSumas) {
    var mapa = {};
    textoSumas.split("\\n").forEach(function (linea) {
      var trozos = linea.trim().split(/\\s+/);
      if (trozos.length >= 2) mapa[trozos[trozos.length - 1]] = trozos[0];
    });
    var indice = 0;
    hashes = {};
    function siguiente() {
      if (indice >= pys.length) {
        var nombres = [];
        var clave;
        for (clave in hashes) nombres.push(clave);
        fetch("/api/firmware/aplicar", {method: "POST", body: JSON.stringify({archivos: nombres, hashes: hashes})}).then(function (r) {
          return r.json();
        }).then(function (d) {
          texto("nota_version", d.ok ? "Instalado. La placa se reinicia." : ("No se instaló: " + d.error), d.ok ? "ok" : "aviso");
        });
        return;
      }
      var item = pys[indice];
      indice += 1;
      fetch(item.url).then(function (r) { return r.arrayBuffer(); }).then(function (buf) {
        fetch("/api/firmware", {
          method: "POST",
          headers: {"X-Archivo": item.nombre, "X-Sha256": mapa[item.nombre] || "", "X-Tamano": String(buf.byteLength)},
          body: buf
        }).then(function (r) { return r.json(); }).then(function (d) {
          if (!d.ok) {
            texto("nota_version", item.nombre + ": " + d.error, "aviso");
            return;
          }
          hashes[item.nombre] = d.sha256;
          siguiente();
        });
      });
    }
    siguiente();
  }).catch(function () {
    texto("nota_version", "No pude bajar el programa.", "aviso");
  });
}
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
