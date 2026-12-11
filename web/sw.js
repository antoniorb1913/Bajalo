// Service worker de Bájalo.
//
// Hace dos cosas y ninguna más:
//   1. Que Chrome considere la app instalable.
//   2. Que con el ordenador apagado salga un aviso claro en vez del error del
//      navegador.
//
// A propósito NO guarda nada más. La app necesita el servidor para todo, y
// cachear archivos solo sirvió para dos problemas reales: ver versiones viejas
// (botones que no hacían nada hasta recargar) y que el service worker
// interceptara las imágenes externas, bloqueándolas con la CSP de la página.
// Sin caché de archivos no hay nada que pueda quedar desfasado.

const CACHE = "bajalo-v14";
const AVISO = "/sin-conexion.html";
const LIMITE = 5000;

self.addEventListener("install", (evento) => {
  evento.waitUntil(
    caches
      .open(CACHE)
      .then((cache) => cache.add(AVISO))
      .catch(() => undefined)
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (evento) => {
  evento.waitUntil(
    caches
      .keys()
      .then((claves) =>
        Promise.all(
          claves.filter((clave) => clave !== CACHE).map((clave) => caches.delete(clave)),
        ),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (evento) => {
  // Solo se atienden las páginas. Todo lo demás (archivos, API, imágenes de
  // fuera) va directo a la red, sin pasar por aquí.
  if (evento.request.mode !== "navigate") {
    return;
  }

  evento.respondWith(
    Promise.race([
      fetch(evento.request),
      new Promise((_, rechazar) =>
        setTimeout(() => rechazar(new Error("demasiado lento")), LIMITE),
      ),
    ])
      .then((respuesta) =>
        // Con el PC apagado el túnel a veces contesta con un error suyo; si se
        // dejara pasar, saldría una página en inglés en vez de nuestro aviso.
        respuesta && respuesta.status >= 500 ? caches.match(AVISO) : respuesta,
      )
      .catch(() => caches.match(AVISO)),
  );
});