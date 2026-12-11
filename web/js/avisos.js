// Avisos de la interfaz.
//
// Van aparte porque se usan desde media aplicación y no dependen de nada más:
// cada uno busca su elemento y se administra solo.
//
//   - `nota()`   escribe al pie del campo. Los mensajes se van solos a los seis
//                segundos: uno que se queda para siempre acaba diciendo algo que
//                ya no es cierto.
//   - `avisar()` saca la tarjeta flotante de descarga terminada.

const pista = document.getElementById("pista");
const toast = document.getElementById("toast");

const PISTA_NORMAL = "Pega un enlace de YouTube, Instagram o Facebook.";
const DURACION = 6000;

let temporizadorNota = null;
let temporizadorToast = null;

export function nota(texto, esError = false) {
  clearTimeout(temporizadorNota);

  if (!texto) {
    pista.textContent = PISTA_NORMAL;
    pista.className = "pista";
    pista.hidden = false;
    return;
  }

  pista.textContent = texto;
  pista.className = esError ? "pista error" : "pista";
  pista.hidden = false;

  temporizadorNota = setTimeout(() => {
    pista.textContent = PISTA_NORMAL;
    pista.className = "pista";
  }, DURACION);
}

// Cuando ya hay un vídeo cargado, "pega un enlace" sobra.
export function ocultarPista() {
  pista.hidden = true;
}

export function avisar(titulo, detalle = "", extra = "") {
  toast.replaceChildren();

  const cabecera = document.createElement("strong");
  cabecera.textContent = `✓ ${titulo}`;
  toast.append(cabecera);

  if (detalle) {
    const linea = document.createElement("span");
    linea.className = "toast-detalle";
    linea.textContent = detalle;
    toast.append(linea);
  }

  if (extra) {
    const pie = document.createElement("span");
    pie.className = "toast-extra";
    pie.textContent = extra;
    toast.append(pie);
  }

  clearTimeout(temporizadorToast);
  toast.hidden = false;
  // En dos pasos para que la transición se vea: aparece deslizándose.
  requestAnimationFrame(() => toast.classList.add("visible"));

  temporizadorToast = setTimeout(() => {
    toast.classList.remove("visible");
    setTimeout(() => {
      toast.hidden = true;
    }, 350);
  }, DURACION);
}
