// Página de pruebas de T02: pide los metadatos de un enlace y los pinta.
// Todo se construye con nodos del DOM, nunca con innerHTML: los títulos de los
// vídeos son texto de terceros y no deben poder inyectar HTML.

const form = document.getElementById("form");
const input = document.getElementById("url");
const box = document.getElementById("resultado");

function parrafo(texto) {
  const p = document.createElement("p");
  p.textContent = texto;
  return p;
}

function mostrarInfo(datos) {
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
  if (detalles) {
    box.append(parrafo(detalles));
  }

  box.append(
    parrafo(
      datos.video_heights.length
        ? `Calidades: ${datos.video_heights.map((alto) => `${alto}p`).join(", ")}`
        : "Sin varias calidades de vídeo",
    ),
  );
  box.append(parrafo(datos.has_audio ? "Tiene audio" : "Sin audio"));
  box.append(parrafo(`Plataforma: ${datos.platform}`));
}

function mostrarError(mensaje) {
  box.replaceChildren();
  box.hidden = false;
  const p = parrafo(mensaje);
  p.className = "error";
  box.append(p);
}

form.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  box.hidden = false;
  box.replaceChildren(parrafo("Leyendo el enlace…"));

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
    mostrarInfo(datos);
  } catch {
    mostrarError("No se ha podido conectar con el servidor.");
  }
});
