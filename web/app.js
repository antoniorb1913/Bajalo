// Bájalo — pantalla principal.
// Todo se construye con nodos del DOM, nunca con innerHTML: los títulos de los
// vídeos son texto de terceros y no deben poder inyectar HTML.

const entrada = document.getElementById("url");
const form = document.getElementById("form");
const pista = document.getElementById("pista");
const vista = document.getElementById("vista");
const acciones = document.getElementById("acciones");
const calidad = document.getElementById("calidad");
const bajarVideo = document.getElementById("bajar-video");
const bajarAudio = document.getElementById("bajar-audio");
const cajaProgreso = document.getElementById("caja-progreso");
const relleno = document.getElementById("relleno");
const barra = document.getElementById("barra");
const estado = document.getElementById("estado");

// Sin botón "Analizar": al dejar de escribir se lee el enlace solo. El retardo
// evita lanzar una petición por cada letra pegada.
const ESPERA_ANALISIS = 700;

let enlace = "";
let listo = false;
let ocupado = false;
let espera = null;
let peticion = null;

function nota(texto, esError = false) {
  pista.textContent = texto;
  pista.className = esError ? "pista error" : "pista";
  pista.hidden = !texto;
}

function parrafo(texto, clase) {
  const p = document.createElement("p");
  p.textContent = texto;
  if (clase) p.className = clase;
  return p;
}

function limpiar() {
  enlace = "";
  listo = false;
  vista.replaceChildren();
  vista.hidden = true;
  acciones.hidden = true;
  cajaProgreso.hidden = true;
  nota("");
}

function pintar(datos) {
  vista.replaceChildren();

  if (datos.thumbnail) {
    const imagen = document.createElement("img");
    imagen.src = datos.thumbnail;
    imagen.alt = "Miniatura del vídeo";
    imagen.loading = "lazy";
    imagen.className = "miniatura";
    vista.append(imagen);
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

  acciones.hidden = false;
  cajaProgreso.hidden = true;
  nota("");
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
    // Aviso bien visible: el usuario tiene que saber que ha terminado sin dudar.
    const enTelefono = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
    estado.className = "estado-texto exito";
    estado.textContent = enTelefono
      ? `✓ Descarga finalizada\n${datos.filename}\nGuardado en tu teléfono`
      : `✓ Descarga finalizada\n${datos.filename}`;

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
      headers: { "Content-Type": "application/json" },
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

  const libre = datos.libre / 1024 ** 3;
  espacio.textContent =
    libre < 2
      ? `Quedan ${libre.toFixed(1)} GB libres. Ve borrando archivos.`
      : `Quedan ${libre.toFixed(0)} GB libres en el disco.`;
  historial.hidden = false;
}

async function cargarHistorial() {
  try {
    const respuesta = await fetch("/api/historial");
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

// --- Motor de descarga -----------------------------------------------------

const botonMotor = document.getElementById("motor");

async function cargarMotor() {
  try {
    const respuesta = await fetch("/api/motor");
    if (!respuesta.ok) return;
    const datos = await respuesta.json();
    botonMotor.textContent = `Motor ${datos.en_uso}`;
    botonMotor.title = "Actualizar el motor de descarga";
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

    botonMotor.textContent = `Motor ${datos.version}`;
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
    const respuesta = await fetch("/api/historial", { method: "DELETE" });
    if (!respuesta.ok) throw new Error("respuesta no válida");
    historialLista.replaceChildren();
    historial.hidden = true;
  } catch {
    espacio.textContent = "No se ha podido limpiar el historial.";
  }
});
