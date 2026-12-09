// Service worker de Bájalo.
//
// Su papel no es que la app funcione sin internet (sin el servidor no hay nada
// que descargar), sino que Chrome la considere instalable y arranque al instante.
// Por eso la estrategia es "red primero, caché si falla": nunca sirve código
// viejo, que es la forma más rápida de volverse loco depurando.

const CACHE = "bajalo-v2";
const SHELL = [
  "/",
  "/app.js",
  "/styles.css",
  "/manifest.webmanifest",
  "/icons/icon-192.png",
];

self.addEventListener("install", (evento) => {
  // addAll es todo o nada: si UNA descarga falla, el service worker no se
  // instala y Chrome deja de considerar la app instalable. Con allSettled, una
  // caída puntual no tumba la instalación.
  evento.waitUntil(
    caches.open(CACHE).then((cache) =>
      Promise.allSettled(SHELL.map((url) => cache.add(url))).then(() =>
        self.skipWaiting(),
      ),
    ),
  );
});

self.addEventListener("activate", (evento) => {
  evento.waitUntil(
    caches
      .keys()
      .then((claves) =>
        Promise.all(claves.filter((clave) => clave !== CACHE).map((clave) => caches.delete(clave))),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (evento) => {
  const url = new URL(evento.request.url);

  // La API nunca se toca: son datos vivos y el servidor siempre está detrás.
  if (evento.request.method !== "GET" || url.pathname.startsWith("/api/")) {
    return;
  }

  evento.respondWith(
    fetch(evento.request)
      .then((respuesta) => {
        const copia = respuesta.clone();
        caches.open(CACHE).then((cache) => cache.put(evento.request, copia));
        return respuesta;
      })
      .catch(() => caches.match(evento.request)),
  );
});
