const prefix = "stillroom-ipad-shell-";
const version = prefix + "3";
const resources = [
  "./",
  "./index.html",
  "./app.webmanifest",
  "./icon.png",
  "./app.js",
  "./parser.js",
  "./documents.js",
  "./voice.js",
  "./voices.json",
  "./style.css",
];
self.addEventListener("install", (e) =>
  e.waitUntil(
    (async () => {
      const shell = await caches.open(version);
      await shell.addAll(
        resources.map((path) => new Request(path, { cache: "reload" })),
      );
      await self.skipWaiting();
    })(),
  ),
);
self.addEventListener("activate", (e) =>
  e.waitUntil(
    (async () => {
      for (const name of await caches.keys())
        if (name.startsWith(prefix) && name !== version)
          await caches.delete(name);
      await self.clients.claim();
    })(),
  ),
);
self.addEventListener("fetch", (e) => {
  if (
    e.request.method !== "GET" ||
    !e.request.url.startsWith(self.registration.scope)
  )
    return;
  e.respondWith(
    (async () => {
      const cache = await caches.open(version);
      return (
        (await cache.match(e.request, { ignoreSearch: true })) ||
        fetch(e.request)
      );
    })(),
  );
});
