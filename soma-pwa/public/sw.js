/**
 * SomaFoodTracking field PWA service worker (SFT-38): offline-capable shell
 * through runtime caching only — nothing beyond the build output is cached.
 *
 * Strategy per request class:
 *  - Navigations: network-first with the cached index (shell) as fallback, so
 *    the app opens without a connection but never serves stale app code when
 *    the network is up.
 *  - Hashed build assets (JS/CSS/fonts/images under /assets/ or from the Vite
 *    build): cache-first — content-hashed names are immutable.
 *  - API calls (/api/…): network-only — data must never be served stale and is
 *    never cached here (domain data belongs to the application layer).
 *  - Everything else (same-origin GET static files): cache-first with a
 *    network fill (icons, manifest).
 */

const SHELL_CACHE = "soma-pwa-shell-v1";
const ASSET_CACHE = "soma-pwa-assets-v1";
const API_PREFIX = "/api/";

/** Files that make up the installable shell (precache on install). */
const SHELL_URLS = ["/", "/manifest.webmanifest", "/icon.svg", "/icon-maskable.svg"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(SHELL_CACHE)
      .then((cache) => cache.addAll(SHELL_URLS))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key !== SHELL_CACHE && key !== ASSET_CACHE)
            .map((key) => caches.delete(key)),
        ),
      )
      .then(() => self.clients.claim()),
  );
});

/** Network-first for page navigations, falling back to the cached shell. */
async function handleNavigation(request) {
  try {
    const response = await fetch(request);
    if (response.ok) {
      const cache = await caches.open(SHELL_CACHE);
      await cache.put("/", response.clone());
    }
    return response;
  } catch {
    const cached = (await caches.match("/")) ?? (await caches.match(request));
    if (cached) return cached;
    return new Response("Offline", { status: 503, statusText: "Offline" });
  }
}

/** Cache-first for immutable build assets and other same-origin GET files. */
async function handleAsset(request) {
  const cached = await caches.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  if (response.ok) {
    const cache = await caches.open(ASSET_CACHE);
    await cache.put(request, response.clone());
  }
  return response;
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return; // writes always hit the network
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return; // cross-origin: network
  if (url.pathname.startsWith(API_PREFIX)) return; // API data: network-only

  if (request.mode === "navigate") {
    event.respondWith(handleNavigation(request));
    return;
  }
  event.respondWith(handleAsset(request));
});