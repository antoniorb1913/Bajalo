// Bájalo — pantalla principal.
// Todo se construye con nodos del DOM, nunca con innerHTML: los títulos de los
// vídeos son texto de terceros y no deben poder inyectar HTML.

import { avisar, nota, ocultarPista } from "./js/avisos.js";

const entrada = document.getElementById("url");
const form = document.getElementById("form");
const vista = document.getElementById("vista");
const acciones = document.getElementById("acciones");
const calidad = document.getElementById("calidad");
const bajarVideo = document.getElementById("bajar-video");
const bajarAudio = document.getElementById("bajar-audio");
const cajaProgreso = document.getElementById("caja-progreso");
const relleno = document.getElementById("relleno");
const barra = document.getElementById("barra");
const estado = document.getElementById("estado");

// Identificador de este navegador. Sirve para que cada uno vea solo su
// historial: lo genera el navegador y se queda guardado en él.
const dispositivo = (() => {
  const clave = "bajalo-dispositivo";
  let valor = localStorage.getItem(clave);
  if (!valor) {
    valor = crypto.randomUUID();
    localStorage.setItem(clave, valor);
  }
  return valor;
})();

// Sin botón "Analizar": al dejar de escribir se lee el enlace solo. El retardo
// evita lanzar una petición por cada letra pegada.
const ESPERA_ANALISIS = 700;

let enlace = "";
let listo = false;
let ocupado = false;
let espera = null;
let peticion = null;

function parrafo(texto, clase) {
  const p = document.createElement("p");
  p.textContent = texto;
  if (clase) p.className = clase;
  return p;
}

function limpiar() {
  enlace = "";
  listo = false;

  // Si hay un análisis en marcha se cancela: si no, podría terminar después de
  // haber borrado el enlace y aparecer una vista previa que ya no toca.
  clearTimeout(espera);
  peticion?.abort();

  vista.replaceChildren();
  vista.hidden = true;
  acciones.hidden = true;
  cajaProgreso.hidden = true;
  nota("");
}

function miniaturaVacia() {
  const caja = document.createElement("div");
  caja.className = "miniatura-vacia";
  caja.textContent = "Sin miniatura";
  return caja;
}

function pintar(datos) {
  vista.replaceChildren();

  if (datos.thumbnail) {
    const imagen = document.createElement("img");
    imagen.src = datos.thumbnail;
    imagen.alt = "Miniatura del vídeo";
    imagen.loading = "lazy";
    imagen.className = "miniatura";
    // Si la plataforma bloquea la imagen al pedirla desde otra web (pasa en
    // Instagram), se cambia por el hueco vacío en vez de dejar un icono roto.
    imagen.addEventListener("error", () => imagen.replaceWith(miniaturaVacia()));
    vista.append(imagen);
  } else {
    vista.append(miniaturaVacia());
  }

  const titulo = document.createElement("h2");
  titulo.textContent = datos.title;
  vista.append(titulo);

  const detalles = [datos.uploader, datos.duration_text].filter(Boolean).join(" · ");
  if (detalles) vista.append(parrafo(detalles, "meta"));

  vista.hidden = false;

  calidad.replaceChildren();
  const mejor = document.createElement("option");
  mejor.value = "";
  mejor.textContent = "La mejor";
  calidad.append(mejor);

  for (const alto of datos.video_heights) {
    const opcion = document.createElement("option");
    opcion.value = String(alto);
    opcion.textContent = `${alto}p`;
    calidad.append(opcion);
  }

  calidad.value = "";

  acciones.hidden = false;
  cajaProgreso.hidden = true;
  nota("");
  ocultarPista();

  // Se vacía el campo en cuanto hay algo que descargar: para pegar otro enlace
  // no hay que borrar el anterior. El enlace ya está guardado aparte, así que
  // los botones siguen funcionando.
  entrada.value = "";

  listo = true;
}

function fallo(mensaje) {
  limpiar();
  nota(mensaje, true);
}

async function analizar() {
  const valor = entrada.value.trim();
  if (!valor) {
    limpiar();
    return;
  }

  peticion?.abort();
  peticion = new AbortController();
  nota("Leyendo el enlace…");

  try {
    const respuesta = await fetch("/api/info", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: valor }),
      signal: peticion.signal,
    });
    const datos = await respuesta.json();

    if (!respuesta.ok) {
      fallo(datos.error ?? "Ese enlace no se puede usar.");
      return;
    }
    enlace = valor;
    pintar(datos);
  } catch (error) {
    if (error.name === "AbortError") return;
    fallo("No se ha podido conectar con el servidor.");
  }
}

function pintarProgreso(datos) {
  const porcentaje = Math.max(0, Math.min(100, datos.percent ?? 0));
  relleno.style.width = `${porcentaje}%`;
  barra.setAttribute("aria-valuenow", String(Math.round(porcentaje)));

  if (datos.status === "error") {
    estado.textContent = datos.error ?? "No se ha podido descargar.";
    estado.className = "estado-texto error";
    return;
  }

  if (datos.status === "done") {
    const enTelefono = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);

    // El aviso salta sobre la pantalla y se va solo. Dejarlo en el hueco del
    // progreso lo convertía en un cartel permanente que ya no aportaba nada.
    cajaProgreso.hidden = true;

    // En el móvil, quien guarda el archivo es el navegador, y la app no puede
    // saber cuándo acaba: decir "descarga finalizada" ahí sería mentira. En el PC
    // el archivo ya está en la carpeta de Descargas, así que ahí sí ha terminado.
    if (enTelefono) {
      avisar(
        "Listo para guardar",
        datos.filename ?? "",
        "Acepta la descarga en el aviso del navegador",
      );
    } else {
      avisar("Descarga finalizada", datos.filename ?? "", "Guardado en tu PC");
    }

    // En el PC el archivo ya está en la carpeta de Descargas. En el móvil está
    // en el servidor, así que se trae solo: el usuario no debe buscar un enlace.
    if (enTelefono) {
      const descarga = document.createElement("a");
      descarga.href = `/api/jobs/${datos.id}/file`;
      descarga.download = datos.filename ?? "";
      descarga.click();
    }
    return;
  }

  const partes = [datos.stage ?? "Descargando…"];
  if (datos.speed) partes.push(datos.speed);
  if (typeof datos.eta === "number") partes.push(`quedan ${datos.eta} s`);
  estado.textContent = `${partes.join(" · ")} (${Math.round(porcentaje)}%)`;
  estado.className = "estado-texto";
}

async function seguir(jobId) {
  try {
    const respuesta = await fetch(`/api/jobs/${jobId}`);
    const datos = await respuesta.json();

    if (!respuesta.ok) {
      ocupado = false;
      habilitar(true);
      pintarProgreso({ status: "error", error: datos.error });
      return;
    }

    pintarProgreso(datos);
    if (!datos.finished) {
      setTimeout(() => seguir(jobId), 600);
      return;
    }
    ocupado = false;
    habilitar(true);
    cargarHistorial();
  } catch {
    ocupado = false;
    habilitar(true);
    pintarProgreso({ status: "error", error: "No se ha podido conectar con el servidor." });
  }
}

function habilitar(si) {
  bajarVideo.disabled = !si;
  bajarAudio.disabled = !si;
}

async function descargar(modo) {
  if (ocupado || !listo || !enlace) return;

  ocupado = true;
  habilitar(false);
  cajaProgreso.hidden = false;
  relleno.style.width = "0%";
  estado.className = "estado-texto";
  estado.textContent = "Empezando…";

  const altura = modo === "video" && calidad.value ? Number(calidad.value) : null;

  try {
    const respuesta = await fetch("/api/download", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Dispositivo": dispositivo,
      },
      body: JSON.stringify({ url: enlace, mode: modo, quality: altura }),
    });
    const datos = await respuesta.json();

    if (!respuesta.ok) {
      ocupado = false;
      habilitar(true);
      pintarProgreso({ status: "error", error: datos.error ?? "No se ha podido empezar." });
      return;
    }
    seguir(datos.job_id);
  } catch {
    ocupado = false;
    habilitar(true);
    pintarProgreso({ status: "error", error: "No se ha podido conectar con el servidor." });
  }
}

entrada.addEventListener("input", () => {
  limpiar();
  clearTimeout(espera);
  const valor = entrada.value.trim();
  if (valor.length < 10) return;
  espera = setTimeout(analizar, ESPERA_ANALISIS);
});

// Pegar con el ratón o el menú contextual no siempre dispara "input" antes que
// "paste"; se fuerza una lectura justo después.
entrada.addEventListener("paste", () => {
  setTimeout(() => {
    limpiar();
    analizar();
  }, 0);
});

form.addEventListener("submit", (evento) => {
  evento.preventDefault();
  if (listo) descargar("video");
  else analizar();
});

bajarVideo.addEventListener("click", () => descargar("video"));
bajarAudio.addEventListener("click", () => descargar("audio"));

// --- Historial -------------------------------------------------------------

const historial = document.getElementById("historial");
const historialLista = document.getElementById("historial-lista");
const abrirCarpeta = document.getElementById("abrir-carpeta");
const espacio = document.getElementById("espacio");

// "Abrir carpeta" solo tiene sentido si el servidor y el usuario son el mismo
// ordenador; desde el móvil no habría nada que abrir.
const esLocal = ["127.0.0.1", "localhost", "::1"].includes(location.hostname);
if (esLocal) {
  abrirCarpeta.hidden = false;
  document.getElementById("enlace-ajustes").hidden = false;
}

function tamano(bytes) {
  if (!bytes) return "tamaño desconocido";
  const mb = bytes / (1024 * 1024);
  return mb >= 1024 ? `${(mb / 1024).toFixed(1)} GB` : `${mb.toFixed(1)} MB`;
}

function fechaCorta(iso) {
  const fecha = new Date(iso);
  return fecha.toLocaleDateString("es-ES", { day: "2-digit", month: "short" });
}

function pintarHistorial(datos) {
  historialLista.replaceChildren();

  if (!datos.descargas.length) {
    historial.hidden = true;
    return;
  }

  for (const item of datos.descargas) {
    const fila = document.createElement("li");

    const nombre = document.createElement("span");
    nombre.className = "historial-nombre";
    nombre.textContent = item.filename;

    const meta = document.createElement("span");
    meta.className = "historial-meta";
    const tipo = item.mode === "audio" ? "Audio" : "Vídeo";
    meta.textContent = `${fechaCorta(item.date)} · ${tamano(item.size)} · ${tipo}`;

    fila.append(nombre, meta);
    historialLista.append(fila);
  }

  historial.hidden = false;
}

async function cargarHistorial() {
  try {
    const respuesta = await fetch("/api/historial", {
      headers: { "X-Dispositivo": dispositivo },
    });
    if (!respuesta.ok) return;
    pintarHistorial(await respuesta.json());
  } catch (error) {
    console.warn("No se ha podido cargar el historial", error);
  }
}

abrirCarpeta.addEventListener("click", async () => {
  try {
    const respuesta = await fetch("/api/abrir-carpeta", { method: "POST" });
    if (respuesta.ok) return;
    const datos = await respuesta.json();
    espacio.textContent = datos.error ?? "No se ha podido abrir la carpeta.";
  } catch {
    espacio.textContent = "No se ha podido abrir la carpeta.";
  }
});

cargarHistorial();

// --- Instalable (PWA) ------------------------------------------------------

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch((error) => {
      console.warn("No se ha podido registrar el service worker", error);
    });
  });
}

// --- Tema claro / oscuro ----------------------------------------------------

const botonTema = document.getElementById("tema");
const raiz = document.documentElement;

function aplicarTema(tema) {
  raiz.dataset.tema = tema;
  botonTema.textContent = tema === "oscuro" ? "Modo claro" : "Modo oscuro";
  // El navegador colorea la barra del sistema con esto.
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.content = tema === "oscuro" ? "#0b1220" : "#2f5bea";
  try {
    localStorage.setItem("bajalo-tema", tema);
  } catch {
    /* Sin almacenamiento: se queda solo para esta visita. */
  }
}

// Sin elección guardada, se respeta lo que tenga puesto el móvil o el PC.
let temaGuardado = null;
try {
  temaGuardado = localStorage.getItem("bajalo-tema");
} catch {
  /* Sin almacenamiento: se usa la preferencia del sistema. */
}

const prefiereOscuro = window.matchMedia("(prefers-color-scheme: dark)").matches;
aplicarTema(temaGuardado || (prefiereOscuro ? "oscuro" : "claro"));

botonTema.addEventListener("click", () => {
  aplicarTema(raiz.dataset.tema === "oscuro" ? "claro" : "oscuro");
});

// --- Motor de descarga -----------------------------------------------------

const botonMotor = document.getElementById("motor");

async function cargarMotor() {
  try {
    const respuesta = await fetch("/api/motor");
    if (!respuesta.ok) return;
    const datos = await respuesta.json();
    botonMotor.textContent = "Actualizar";
    botonMotor.title = `Actualizar la app. Motor ${datos.en_uso}`;
  } catch (error) {
    console.warn("No se ha podido leer la versión del motor", error);
  }
}

botonMotor.addEventListener("click", async () => {
  botonMotor.disabled = true;
  const antes = botonMotor.textContent;
  botonMotor.textContent = "Actualizando…";

  try {
    const respuesta = await fetch("/api/motor/actualizar", { method: "POST" });
    const datos = await respuesta.json();

    if (!respuesta.ok) {
      botonMotor.textContent = antes;
      nota(datos.error ?? "No se ha podido actualizar el motor.", true);
      return;
    }

    botonMotor.textContent = "Actualizar";
    if (datos.reiniciar) {
      nota(
        `Motor actualizado a ${datos.version}. Reinicia Bájalo (o el PC) para que surta efecto.`,
      );
    } else {
      nota(`El motor ya estaba al día (${datos.version}).`);
    }
  } catch {
    botonMotor.textContent = antes;
    nota("No se ha podido conectar con el servidor.", true);
  } finally {
    botonMotor.disabled = false;
  }
});

cargarMotor();

// --- Vaciar el historial ---------------------------------------------------

const limpiarHistorial = document.getElementById("limpiar-historial");

limpiarHistorial.addEventListener("click", async () => {
  const seguro = confirm(
    "¿Vaciar la lista de últimas descargas?\n\nLos archivos ya descargados NO se borran.",
  );
  if (!seguro) return;

  try {
    const respuesta = await fetch("/api/historial", {
      method: "DELETE",
      headers: { "X-Dispositivo": dispositivo },
    });
    if (!respuesta.ok) throw new Error("respuesta no válida");
    historialLista.replaceChildren();
    historial.hidden = true;
  } catch {
    espacio.textContent = "No se ha podido limpiar el historial.";
  }
});

// --- Enlace compartido desde otra app --------------------------------------

// Cuando alguien comparte un enlace desde YouTube (o cualquier otra app) y elige
// Bájalo, Android abre la app con el enlace en la dirección. Se toma, se pone en
// el campo y se analiza solo: se acaba el copiar y pegar.
const parametros = new URLSearchParams(location.search);
const compartido = parametros.get("url") || parametros.get("text") || "";
const encontrado = compartido.match(/https?:\/\/[^\s]+/);

if (encontrado) {
  entrada.value = encontrado[0];
  analizar();
  // Se limpia la barra de direcciones para que el enlace no se quede ahí.
  history.replaceState(null, "", "/");
}

// --- Borrar el enlace escrito ----------------------------------------------

document.getElementById("borrar").addEventListener("click", () => {
  entrada.value = "";
  limpiar();
  entrada.focus();
});

// --- Pegar desde el portapapeles -------------------------------------------

// Un toque en vez de mantener pulsado y buscar "Pegar". Para quien no hace esto
// a diario, ese gesto es justo donde se atasca.
const botonPegar = document.getElementById("pegar");
const TEXTO_PEGAR = botonPegar.textContent;

botonPegar.addEventListener("click", async () => {
  if (botonPegar.disabled) return;

  // El botón avisa de que está trabajando: así se distingue "no hace nada"
  // de "está esperando", que es justo lo que no se veía.
  botonPegar.disabled = true;
  botonPegar.textContent = "Leyendo…";

  try {
    // Hay móviles que dejan la lectura colgada esperando un permiso que nunca
    // llegan a pedir. Con este límite, siempre hay respuesta visible.
    const texto = await Promise.race([
      navigator.clipboard.readText(),
      new Promise((_, rechazar) =>
        setTimeout(() => rechazar(new Error("sin respuesta")), 2500),
      ),
    ]);

    const hallado = (texto || "").match(/https?:\/\/[^\s]+/);
    if (!hallado) {
      entrada.focus();
      nota("No hay ningún enlace copiado. Copia uno y vuelve a intentarlo.", true);
      return;
    }

    entrada.value = hallado[0];
    analizar();
  } catch {
    // Algunos navegadores no dejan leer el portapapeles sin un permiso que
    // nunca llegan a pedir. En vez de dejar al usuario sin salida, se le lleva
    // al campo y se le dice el gesto exacto que tiene que hacer.
    entrada.focus();
    nota(
      "Tu móvil no ha dejado leer el portapapeles. Mantén pulsado el campo y elige Pegar.",
      true,
    );
  } finally {
    botonPegar.disabled = false;
    botonPegar.textContent = TEXTO_PEGAR;
  }
});
