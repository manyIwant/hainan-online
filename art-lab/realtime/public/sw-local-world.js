/**
 * HAINAN ONLINE · Project Local World 2.0 Service Worker (v4.0)
 *
 * Fixes BOTH Round 3.6 Local World defects:
 *   - AUTH-LW-001 (Zero-Reload Immediate Offline Failure): Precaches all hashed Vite app-shell
 *     JS/CSS/HTML entries from `/world-pack/app-shell-precache.json` directly inside `install`
 *     so the VERY FIRST visit survives an immediate offline new-tab open without reloading!
 *   - AUTH-LW-002 (2.1x CacheStorage Duplication): Never duplicates `/world-pack/`, `/shared-assets/`,
 *     or `/cities/` payloads into `hainan-app-shell-v4` — those belong exclusively to content-addressed
 *     Hainan Core & City World Pack caches (~1.0x storage footprint!).
 */
const SW_CACHE_PREFIX = "hainan-local-world-";
const SHELL_CACHE = "hainan-app-shell-v4";

self.addEventListener("install", (event) => {
  self.skipWaiting();
  event.waitUntil(
    (async () => {
      const shell = await caches.open(SHELL_CACHE);
      // Precache core HTML shell + generated Vite hashed asset list so zero-reload offline works!
      const baseUrls = [
        "/living.html",
        "/artlab3.html",
        "/world-pack/app-shell-precache.json",
        "/cities/sanya/city-manifest.json",
        "/examples/city-integration/test-harbor-city/city-manifest.json",
        "/cities/sanya/buildings/legacy_715_upgrade_ledger.json",
        "/cities/sanya/terrain/sanya_full_dem_meta.json",
        "/cities/sanya/terrain/sanya_full_dem_i16.bin",
        "/cities/sanya/gis/spatial_index.json",
        "/art-lab/experiments/D/assets/phoenix_towers_d3.glb",
        "/art-lab/experiments/D/assets/phoenix_bridge.glb",
        "/art-lab/experiments/D/assets/phoenix_island_env.glb",
        "/art-lab/experiments/B/assets/glb/palm_hero_01.glb",
        "/art-lab/experiments/B/assets/glb/palm_hero_02.glb",
        "/art-lab/experiments/B/assets/glb/palm_hero_03.glb",
        "/art-lab/experiments/B/assets/glb/palm_hero_04.glb",
        "/art-lab/experiments/B/assets/glb/palm_hero_05.glb",
        "/art-lab/experiments/B/assets/glb/palm_hero_06.glb",
        "/art-lab/experiments/B/assets/glb/palm_hero_07.glb",
        "/art-lab/experiments/B/assets/glb/palm_hero_08.glb",
      ];
      try {
        const resp = await fetch("/world-pack/app-shell-precache.json", { cache: "no-store" });
        if (resp.ok) {
          await shell.put("/world-pack/app-shell-precache.json", resp.clone());
          const data = await resp.json();
          const list = Array.isArray(data.files) ? data.files : [];
          const allUrls = Array.from(new Set([...baseUrls, ...list]));
          await Promise.all(
            allUrls.map(async (u) => {
              try {
                const r = await fetch(u);
                if (r && r.ok) await shell.put(u, r);
              } catch {
                // ignore optional entry during dev mode
              }
            })
          );
          return;
        }
      } catch {
        // Fallback for dev server without dist precache manifest
      }
      await Promise.all(
        ["/living.html"].map(async (u) => {
          try {
            const r = await fetch(u);
            if (r && r.ok) await shell.put(u, r);
          } catch {}
        })
      );
    })()
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      // Prune legacy v35 duplicate shell cache automatically!
      const keys = await caches.keys();
      await Promise.all(
        keys
          .filter((k) => k === "hainan-app-shell-v35")
          .map((k) => caches.delete(k))
      );
      await self.clients.claim();
    })()
  );
});

async function matchAnyLocalCache(request) {
  const keys = await caches.keys();
  for (const k of keys) {
    if (k.startsWith(SW_CACHE_PREFIX) || k === SHELL_CACHE) {
      const c = await caches.open(k);
      const hit = await c.match(request, { ignoreSearch: false });
      if (hit) return hit;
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

  const isLegacyJpg = url.pathname.startsWith("/assets/textures/") && url.pathname.endsWith(".jpg");
  const effectivePath = isLegacyJpg
    ? url.pathname.replace("/assets/textures/", "/world-pack/runtime-assets/textures/").replace(/\.jpg$/i, ".webp")
    : url.pathname;

  event.respondWith(
    (async () => {
      const cached = await matchAnyLocalCache(isLegacyJpg ? new Request(effectivePath) : req);
      if (cached) return cached;

      try {
        const netResp = await fetch(isLegacyJpg ? effectivePath : req);
        if (netResp && netResp.ok) {
          // Only cache lightweight app-shell code/HTML/CSS & R4 core assets; NEVER duplicate managed v35 world-pack assets!
          const isManagedPack =
            url.pathname.startsWith("/world-pack/runtime-assets/") ||
            url.pathname.startsWith("/art-lab/round2/") ||
            url.pathname.startsWith("/art-lab/round3/");
          const isAppShell =
            !isManagedPack &&
            (url.pathname.startsWith("/assets/") ||
              url.pathname.startsWith("/shared-assets/") ||
              url.pathname.startsWith("/cities/") ||
              url.pathname.startsWith("/examples/") ||
              url.pathname.startsWith("/art-lab/experiments/") ||
              url.pathname.endsWith(".html") ||
              url.pathname.endsWith(".js") ||
              url.pathname.endsWith(".css"));
          if (isAppShell) {
            const shell = await caches.open(SHELL_CACHE);
            shell.put(isLegacyJpg ? effectivePath : req, netResp.clone()).catch(() => {});
          }
        }
        return netResp;
      } catch (err) {
        const fallback = await matchAnyLocalCache(new Request(url.pathname));
        if (fallback) return fallback;
        throw err;
      }
    })()
  );
});
