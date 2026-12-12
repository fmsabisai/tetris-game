// Keeps a copy of the game on the device, so the installed app opens offline.
const CACHE = "unam-tetris-v1";
const FILES = [
  "./", "index.html", "style.css", "tetris.py", "rules.py",
  "manifest.webmanifest", "assets/unam-logo-vertical.png",
  "assets/apple-touch-icon.png", "assets/icon-192.png", "assets/icon-512.png",
  "https://cdn.jsdelivr.net/npm/brython@3.15.1/brython.min.js",
  "https://cdn.jsdelivr.net/npm/brython@3.15.1/brython_stdlib.js",
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(FILES)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(caches.keys().then((keys) =>
    Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))));
  self.clients.claim();
});

// Network first, so updates arrive; the saved copy when offline.
self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  event.respondWith(
    fetch(event.request).then((response) => {
      if (response.ok) {
        const copy = response.clone();
        caches.open(CACHE).then((cache) => cache.put(event.request, copy));
      }
      return response;
    }).catch(() => caches.match(event.request, {ignoreSearch: true}))
  );
});
