// Página de pruebas de T02 a T04: analiza un enlace y lo descarga (vídeo o audio).
// Todo se construye con nodos del DOM, nunca con innerHTML: los títulos de los
// vídeos son texto de terceros y no deben poder inyectar HTML.

const form = document.getElementById("form");
const input = document.getElementById("url");
const box = document.getElementById("resultado");
const bloqueDescarga = document.getElementById("descarga");
const bloqueCalidad = document.getElementById("bloque-calidad");
const selector = document.getElementById("calidad");
const botonBajar = document.getElementById("bajar");
const botonesModo = document.querySelectorAll(".modo");
const progreso = document.getElementById("progreso");
const relleno = document.getElementById("relleno");
const barra = document.getElementById("barra");
const estado = document.getElementById("estado");

let enlaceActual = "";
let modo = "video";

function textoBoton() {
  return modo === "audio" ? "Descargar audio" : "Descargar vídeo";
}

function aplicarModo(nuevo) {
  modo = nuevo;
  for (const boton of botonesModo) {
    boton.classList.toggle("modo-activo", boton.dataset.modo === modo);
  }
  bloqueCalidad.hidden = modo !== "video";
  botonBajar.textContent = textoBoton();
}

for (const boton of botonesModo) {
  boton.addEventListener("click", () => aplicarModo(boton.dataset.modo));
}

function parrafo(texto, clase) {
  const p = document.createElement("p");
  p.textContent = texto;
  if (clase) p.className = clase;
  return p;
}

function mostrarInfo(datos, enlace) {
  enlaceActual = enlace;
  box.replaceChildren();
  box.hidden = false;

  if (datos.thumbnail) {
    const imagen = document.createElement("img");
    imagen.src = datos.thumbnail;
    imagen.alt = "Miniatura del vídeo";
    imagen.loading = "lazy";
    box.append(imagen);
  }

  const titulo = document.createElement("h2");
  titulo.textContent = datos.title;
  box.append(titulo);

  const detalles = [datos.uploader, datos.duration_text].filter(Boolean).join(" · ");
  if (detalles) box.append(parrafo(detalles));

  box.append(
    parrafo(
      datos.video_heights.length
        ? `Calidades: ${datos.video_heights.map((alto) => `${alto}p`).join(", ")}`
        : "Sin varias calidades de vídeo",
    ),
  );
  box.append(parrafo(datos.has_audio ? "Tiene audio" : "Sin audio"));
  box.append(parrafo(`Plataforma: ${datos.platform}`));

  selector.replaceChildren();
  const mejor = document.createElement("option");
  mejor.value = "";
  mejor.textContent = "La mejor disponible";
  selector.append(mejor);
  for (const alto of datos.video_heights) {
    const opcion = document.createElement("option");
    opcion.value = String(alto);
    opcion.textContent = `${alto}p`;
    selector.append(opcion);
  }

  bloqueDescarga.hidden = false;
  progreso.hidden = true;
  botonBajar.disabled = false;
  aplicarModo(modo);
}

function mostrarError(mensaje) {
  box.replaceChildren();
  box.hidden = false;
  box.append(parrafo(mensaje, "error"));
}

function pintarProgreso(datos) {
  const porcentaje = Math.max(0, Math.min(100, datos.percent ?? 0));
  relleno.style.width = `${porcentaje}%`;
  barra.setAttribute("aria-valuenow", String(Math.round(porcentaje)));

  if (datos.status === "error") {
    estado.textContent = datos.error ?? "No se ha podido descargar.";
    estado.className = "estado-texto error";
    botonBajar.disabled = false;
    botonBajar.textContent = textoBoton();
    return;
  }

  if (datos.status === "done") {
    estado.className = "estado-texto";
    botonBajar.disabled = false;
    botonBajar.textContent = "Descargar otra vez";

    // En el PC el archivo ya está en la carpeta de descargas y no hace falta
    // nada más. En el móvil el archivo está en el servidor, no en el teléfono,
    // así que se trae solo: el usuario no debe tener que buscar un enlace.
    if (/Android|iPhone|iPad|iPod/i.test(navigator.userAgent)) {
      const enlace = document.createElement("a");
      enlace.href = `/api/jobs/${datos.id}/file`;
      enlace.download = datos.filename ?? "";
      enlace.click();
      estado.textContent = `Guardado en el teléfono: ${datos.filename}`;
    } else {
      estado.textContent = `Guardado: ${datos.filename}`;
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
      estado.textContent = datos.error ?? "Se ha perdido la descarga.";
      estado.className = "estado-texto error";
      return;
    }

    pintarProgreso(datos);
    if (!datos.finished) {
      setTimeout(() => seguir(jobId), 600);
    }
  } catch {
    estado.textContent = "No se ha podido conectar con el servidor.";
    estado.className = "estado-texto error";
  }
}

form.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  box.hidden = false;
  box.replaceChildren(parrafo("Leyendo el enlace…"));
  bloqueDescarga.hidden = true;

  try {
    const respuesta = await fetch("/api/info", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: input.value }),
    });
    const datos = await respuesta.json();

    if (!respuesta.ok) {
      mostrarError(datos.error ?? "No se ha podido analizar el enlace.");
      return;
    }
    mostrarInfo(datos, input.value);
  } catch {
    mostrarError("No se ha podido conectar con el servidor.");
  }
});

botonBajar.addEventListener("click", async () => {
  botonBajar.disabled = true;
  botonBajar.textContent = "Descargando…";
  progreso.hidden = false;
  relleno.style.width = "0%";
  estado.textContent = "Empezando…";
  estado.className = "estado-texto";

  const calidad = modo === "video" && selector.value ? Number(selector.value) : null;

  try {
    const respuesta = await fetch("/api/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: enlaceActual, mode: modo, quality: calidad }),
    });
    const datos = await respuesta.json();

    if (!respuesta.ok) {
      estado.textContent = datos.error ?? "No se ha podido empezar la descarga.";
      estado.className = "estado-texto error";
      botonBajar.disabled = false;
      botonBajar.textContent = textoBoton();
      return;
    }
    seguir(datos.job_id);
  } catch {
    estado.textContent = "No se ha podido conectar con el servidor.";
    estado.className = "estado-texto error";
    botonBajar.disabled = false;
    botonBajar.textContent = textoBoton();
  }
});
