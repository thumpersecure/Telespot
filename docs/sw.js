/* telespot-ng service worker: cache-first for the app shell only. */
var CACHE = 'telespot-ng-v0.1.0';
var SHELL = [
  './',
  './index.html',
  './app.js',
  './style.css',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/apple-touch-icon.png'
];
var SHELL_URLS = SHELL.map(function (p) { return new URL(p, self.registration.scope).href; });

self.addEventListener('install', function (event) {
  event.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(SHELL); }));
  self.skipWaiting();
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) {
        return k.indexOf('telespot-ng-') === 0 && k !== CACHE;
      }).map(function (k) { return caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return; // never touch google.com or any other origin
  url.search = '';
  url.hash = '';
  if (SHELL_URLS.indexOf(url.href) === -1) return; // not part of the shell: network as usual
  event.respondWith(
    caches.match(url.href, { cacheName: CACHE }).then(function (hit) {
      return hit || fetch(req);
    })
  );
});
