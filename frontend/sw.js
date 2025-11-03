// --- Service Worker Sandalias Colima ---
// Sube este número cuando cambies el frontend para forzar actualización inmediata:
const CACHE_VERSION = 'sc-v3';
const CACHE_NAME = `app-cache-${CACHE_VERSION}`;

const CORE_ASSETS = [
  '/',           // index.html
  '/index.html',
  '/style.css',
  '/app.js',
  '/manifest.json',
  '/icon-192.png',
  '/icon-512.png'
];

self.addEventListener('install', (evt) => {
  evt.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(CORE_ASSETS))
      .then(() => self.skipWaiting()) // instala y pasa a "active" sin esperar
  );
});

self.addEventListener('activate', (evt) => {
  evt.waitUntil((async () => {
    // borrar caches viejos
    const names = await caches.keys();
    await Promise.all(names.map(n => (n !== CACHE_NAME ? caches.delete(n) : Promise.resolve())));
    await self.clients.claim(); // toma control inmediato
    // avisar a las pestañas que hay versión nueva
    const clients = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    for (const client of clients) client.postMessage({ type: 'RELOAD' });
  })());
});

// HTML -> network-first (para ver lo último siempre)
// Estáticos -> stale-while-revalidate (rápido y se actualiza en segundo plano)
self.addEventListener('fetch', (evt) => {
  const req = evt.request;

  if (req.mode === 'navigate') {
    evt.respondWith(
      fetch(req).then(r => {
        const copy = r.clone();
        caches.open(CACHE_NAME).then(c => c.put('/', copy));
        return r;
      }).catch(async () => {
        const cache = await caches.open(CACHE_NAME);
        return (await cache.match('/index.html')) || Response.error();
      })
    );
    return;
  }

  evt.respondWith(
    caches.match(req).then(cached => {
      const fetchPromise = fetch(req).then(networkResp => {
        if (networkResp && networkResp.status === 200 && networkResp.type === 'basic') {
          const copy = networkResp.clone();
          caches.open(CACHE_NAME).then(c => c.put(req, copy));
        }
        return networkResp;
      }).catch(() => cached || Response.error());
      return cached || fetchPromise;
    })
  );
});

// Permitir pedir skipWaiting desde el cliente
self.addEventListener('message', (evt) => {
  if (evt.data && evt.data.type === 'SKIP_WAITING') self.skipWaiting();
});