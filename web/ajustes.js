// Página de ajustes: cargar o borrar las cookies de sesión.

const estado = document.getElementById("estado-cookies");
const pista = document.getElementById("pista-cookies");
const entrada = document.getElementById("archivo");
const subir = document.getElementById("subir");
const borrar = document.getElementById("borrar");

function peso(bytes) {
  if (bytes >= 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function pintar(datos) {
  if (datos.existe) {
    const fecha = new Date(datos.fecha).toLocaleDateString("es-ES");
    estado.textContent = `Cookies cargadas (${peso(datos.tamano)}), del ${fecha}.`;
    borrar.hidden = false;
  } else {
    estado.textContent =
      "No hay cookies cargadas. Instagram solo dejará ver el contenido público.";
    borrar.hidden = true;
  }
}

async function cargar() {
  try {
    const respuesta = await fetch("/api/cookies");
    const datos = await respuesta.json();
    if (!respuesta.ok) {
      estado.textContent = datos.error ?? "No se ha podido leer el estado.";
      return;
    }
    pintar(datos);
  } catch {
    estado.textContent = "No se ha podido conectar con el servidor.";
  }
}

subir.addEventListener("click", async () => {
  const archivo = entrada.files[0];
  if (!archivo) {
    pista.textContent = "Elige primero el archivo cookies.txt.";
    return;
  }

  subir.disabled = true;
  pista.textContent = "Subiendo…";

  try {
    const datos = new FormData();
    datos.append("archivo", archivo);

    const respuesta = await fetch("/api/cookies", { method: "POST", body: datos });
    const resultado = await respuesta.json();

    if (!respuesta.ok) {
      pista.textContent = resultado.error ?? "No se han podido subir las cookies.";
      return;
    }

    pista.textContent = "Cookies guardadas. Ya se usan en las próximas descargas.";
    entrada.value = "";
    await cargar();
  } catch {
    pista.textContent = "No se ha podido conectar con el servidor.";
  } finally {
    subir.disabled = false;
  }
});

borrar.addEventListener("click", async () => {
  if (!confirm("¿Borrar las cookies guardadas?")) return;

  try {
    const respuesta = await fetch("/api/cookies", { method: "DELETE" });
    if (!respuesta.ok) {
      pista.textContent = "No se han podido borrar las cookies.";
      return;
    }
    pista.textContent = "Cookies borradas.";
    await cargar();
  } catch {
    pista.textContent = "No se ha podido conectar con el servidor.";
  }
});

cargar();
