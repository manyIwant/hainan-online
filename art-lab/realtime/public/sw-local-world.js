/**
 * HAINAN ONLINE · Project Local World Service Worker (v35)
 * Enables 100% offline world exploration after initial World Pack download & verification.
 * Serves cached runtime assets (GLBs, WebP textures, GIS JSONs, HTML/JS/CSS) directly from
 * Cache Storage without network dependency, cleanly handling offline reload & navigation.
 */
const SW_CACHE_PREFIX = "hainan-local-world-";
const SHELL_CACHE = "hainan-app-shell-v35";

self.addEventListener("install", (event) => {
  self.skipWaiting();
  event.waitUntil(caches.open(SHELL_CACHE));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

async function matchAnyLocalCache(request) {
  const keys = await caches.keys();
  for (const k of keys) {
    if (k.startsWith(SW_CACHE_PREFIX) || k === SHELL_CACHE) {
      const c = await caches.open(k);
      const hit = await c.match(request, { ignoreSearch: false });
      if (hit) return hit;
      // Fallback ignoreSearch for navigation URLs like /living.html?autostart=1
      if (request.mode === "navigate") {
        const navHit = await c.match(new URL(request.url).pathname);
        if (navHit) return navHit;
      }
    }
  }
  return null;
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Transparently serve optimized WebP mirror for legacy /assets/textures/*.jpg when cached!
  const isLegacyJpg = url.pathname.startsWith("/assets/textures/") && url.pathname.endsWith(".jpg");
  const effectivePath = isLegacyJpg
    ? url.pathname.replace("/assets/textures/", "/world-pack/runtime-assets/textures/").replace(/\.jpg$/i, ".webp")
    : url.pathname;

  event.respondWith(
    (async () => {
      // 1. Check Local World Cache first (zero-network offline play!)
      const cached = await matchAnyLocalCache(isLegacyJpg ? new Request(effectivePath) : req);
      if (cached) return cached;

      // 2. Network fetch + cache app shell / runtime files for offline resilience
      try {
        const netResp = await fetch(isLegacyJpg ? effectivePath : req);
        if (netResp && netResp.ok) {
          const isCacheable =
            url.pathname.startsWith("/world-pack/") ||
            url.pathname.startsWith("/art-lab/") ||
            url.pathname.startsWith("/src/") ||
            url.pathname.startsWith("/assets/") ||
            url.pathname.startsWith("/node_modules/") ||
            url.pathname.endsWith(".html") ||
            url.pathname.endsWith(".js") ||
            url.pathname.endsWith(".ts") ||
            url.pathname.endsWith(".css");
          if (isCacheable) {
            const shell = await caches.open(SHELL_CACHE);
            shell.put(isLegacyJpg ? effectivePath : req, netResp.clone()).catch(() => {});
          }
        }
        return netResp;
      } catch (err) {
        // Offline fallback: retry pathname match without query string
        const fallback = await matchAnyLocalCache(new Request(url.pathname));
        if (fallback) return fallback;
        throw err;
      }
    })()
  );
});
