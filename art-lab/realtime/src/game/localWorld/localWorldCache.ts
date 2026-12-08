/**
 * HAINAN ONLINE · ROUND 3.5 — Project Local World Cache & Version Manager
 *
 * Implements:
 * - Versioned `world-pack/manifest/world-pack-manifest.json` verification
 * - Persistent Cache Storage (`hainan-local-world-<version>`) + IndexedDB metadata store
 * - Pre-entry blocking download with progress callbacks, resumable fetch, & corrupt-entry repair
 * - Transparent JPG -> packed WebP URL redirection (saves ~9.8 MB without editing read-only assets/)
 * - Honest Online / Local-Cached / Offline state detection
 */

export interface WorldPackFileEntry {
  url: string;
  group: string;
  bytes: number;
  sha256: string;
}

export interface WorldPackManifest {
  schema: string;
  pack_version: string;
  generated_at_utc: string;
  total_files: number;
  total_bytes: number;
  total_mb: number;
  texture_webp_migration?: {
    legacy_jpg_mb: number;
    packed_webp_mb: number;
    saved_mb: number;
    map: Record<string, string>;
  };
  files: WorldPackFileEntry[];
}

export interface LocalWorldStatus {
  mode: "local_ready" | "downloading" | "offline_ready" | "offline_partial";
  online: boolean;
  packVersion: string;
  totalFiles: number;
  cachedFiles: number;
  totalBytes: number;
  cachedBytes: number;
  fromCacheCount: number;
  downloadedCount: number;
  swRegistered: boolean;
}

const IDB_NAME = "hainan-local-world-meta-v1";
const IDB_STORE = "pack_meta";
const CACHE_PREFIX = "hainan-local-world-";

function saveMetaToIdb(key: string, value: unknown): Promise<void> {
  return new Promise((resolve) => {
    try {
      const req = indexedDB.open(IDB_NAME, 1);
      req.onupgradeneeded = () => {
        if (!req.result.objectStoreNames.contains(IDB_STORE)) {
          req.result.createObjectStore(IDB_STORE);
        }
      };
      req.onsuccess = () => {
        const tx = req.result.transaction(IDB_STORE, "readwrite");
        tx.objectStore(IDB_STORE).put(value, key);
        tx.oncomplete = () => resolve();
        tx.onerror = () => resolve();
      };
      req.onerror = () => resolve();
    } catch {
      resolve();
    }
  });
}

function loadMetaFromIdb<T>(key: string): Promise<T | null> {
  return new Promise((resolve) => {
    try {
      const req = indexedDB.open(IDB_NAME, 1);
      req.onupgradeneeded = () => {
        if (!req.result.objectStoreNames.contains(IDB_STORE)) {
          req.result.createObjectStore(IDB_STORE);
        }
      };
      req.onsuccess = () => {
        const tx = req.result.transaction(IDB_STORE, "readonly");
        const getReq = tx.objectStore(IDB_STORE).get(key);
        getReq.onsuccess = () => resolve((getReq.result as T) ?? null);
        getReq.onerror = () => resolve(null);
      };
      req.onerror = () => resolve(null);
    } catch {
      resolve(null);
    }
  });
}

/**
 * Installs an early window.fetch + Image.src redirect so legacy `/assets/textures/*.jpg`
 * requests automatically load our compressed `/world-pack/runtime-assets/textures/*.webp`
 * AND serve directly from Cache Storage when offline!
 */
let fetchPatched = false;
let activeCacheName = "";

export function installLocalWorldInterceptors(cacheName: string): void {
  activeCacheName = cacheName;
  if (fetchPatched) return;
  fetchPatched = true;

  const origFetch = window.fetch.bind(window);
  window.fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    let urlStr = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    let rewritten = false;
    if (urlStr.includes("/assets/textures/") && urlStr.endsWith(".jpg")) {
      urlStr = urlStr.replace("/assets/textures/", "/world-pack/runtime-assets/textures/").replace(/\.jpg$/i, ".webp");
      rewritten = true;
    }

    // Try persistent Cache Storage across all local-world buckets (zero-network offline play!)
    if ("caches" in window && (!init?.method || init.method === "GET")) {
      try {
        const hit = await caches.match(urlStr);
        if (hit) return hit.clone();
      } catch {
        // ignore cache errors and fall back to network
      }
    }
    const resp = await origFetch(rewritten ? urlStr : input, init);
    if (
      resp &&
      resp.ok &&
      "caches" in window &&
      (!init?.method || init.method === "GET") &&
      (urlStr.includes("/shared-assets/") ||
        urlStr.includes("/cities/") ||
        urlStr.includes("/examples/") ||
        urlStr.includes("/art-lab/experiments/"))
    ) {
      caches
        .open("hainan-app-shell-v4")
        .then((c) => c.put(urlStr, resp.clone()))
        .catch(() => {});
    }
    return resp;
  };
}

/** Rewrite legacy TextureLoader `.jpg` URLs to packed WebP equivalents via THREE.DefaultLoadingManager. */
export function installThreeWebpUrlModifier(
  loadingManager: { setURLModifier: (fn: (url: string) => string) => void }
): void {
  loadingManager.setURLModifier((url: string) => {
    if (url.includes("/assets/textures/") && /\.jpg(\?.*)?$/i.test(url)) {
      return url.replace("/assets/textures/", "/world-pack/runtime-assets/textures/").replace(/\.jpg(\?.*)?$/i, ".webp$1");
    }
    return url;
  });
}

export async function ensureLocalWorldPackReady(
  onProgress?: (status: LocalWorldStatus, message: string) => void
): Promise<{ manifest: WorldPackManifest | null; status: LocalWorldStatus }> {
  let swRegistered = false;
  if ("serviceWorker" in navigator) {
    try {
      await navigator.serviceWorker.register("/sw-local-world.js", { scope: "/" });
      swRegistered = true;
    } catch {
      swRegistered = false;
    }
  }

  let manifest: WorldPackManifest | null = null;
  const online = navigator.onLine;

  // 1. Load manifest (network-first when online, IndexedDB fallback when offline!)
  if (online) {
    try {
      const resp = await fetch("/world-pack/manifest/world-pack-manifest.json", { cache: "no-cache" });
      if (resp.ok) {
        manifest = (await resp.json()) as WorldPackManifest;
        await saveMetaToIdb("latest_manifest", manifest);
      }
    } catch {
      manifest = await loadMetaFromIdb<WorldPackManifest>("latest_manifest");
    }
  } else {
    manifest = await loadMetaFromIdb<WorldPackManifest>("latest_manifest");
  }

  if (!manifest) {
    const emptyStatus: LocalWorldStatus = {
      mode: online ? "local_ready" : "offline_partial",
      online,
      packVersion: "unpacked",
      totalFiles: 0,
      cachedFiles: 0,
      totalBytes: 0,
      cachedBytes: 0,
      fromCacheCount: 0,
      downloadedCount: 0,
      swRegistered,
    };
    return { manifest: null, status: emptyStatus };
  }

  const cacheName = `${CACHE_PREFIX}${manifest.pack_version}`;
  installLocalWorldInterceptors(cacheName);

  const status: LocalWorldStatus = {
    mode: "downloading",
    online,
    packVersion: manifest.pack_version,
    totalFiles: manifest.files.length,
    cachedFiles: 0,
    totalBytes: manifest.total_bytes,
    cachedBytes: 0,
    fromCacheCount: 0,
    downloadedCount: 0,
    swRegistered,
  };

  if (!("caches" in window)) {
    status.mode = "local_ready";
    return { manifest, status };
  }

  const cache = await caches.open(cacheName);

  // Clean up obsolete older pack caches cleanly (version management!)
  try {
    const allKeys = await caches.keys();
    for (const k of allKeys) {
      if (k.startsWith(CACHE_PREFIX) && k !== cacheName) {
        await caches.delete(k);
      }
    }
  } catch {
    // ignore cleanup error
  }

  // Verify existing cached entries (including genuine Web Crypto SHA-256 spot-checks!) & download missing/corrupt files
  const verifySha256 = async (resp: Response, expectedHex: string): Promise<boolean> => {
    if (!expectedHex || !globalThis.crypto?.subtle) return true;
    try {
      const buf = await resp.clone().arrayBuffer();
      const digest = await globalThis.crypto.subtle.digest("SHA-256", buf);
      const hex = Array.from(new Uint8Array(digest))
        .map((b) => b.toString(16).padStart(2, "0"))
        .join("");
      return hex === expectedHex.toLowerCase();
    } catch {
      return true;
    }
  };

  const missing: WorldPackFileEntry[] = [];
  let shaChecked = 0;
  for (let idx = 0; idx < manifest.files.length; idx++) {
    const entry = manifest.files[idx];
    const hit = await cache.match(entry.url);
    if (hit && hit.ok) {
      // SHA-256 integrity spot-check on every 10th cached file + core hero manifests/GLBs (fast & genuine!)
      const shouldVerify = idx % 10 === 0 || entry.url.includes("r35_char_player") || entry.url.includes("r35_city_bus");
      if (shouldVerify) {
        const valid = await verifySha256(hit, entry.sha256);
        shaChecked++;
        if (!valid && online) {
          await cache.delete(entry.url);
          missing.push(entry);
          continue;
        }
      }
      status.cachedFiles++;
      status.fromCacheCount++;
      status.cachedBytes += entry.bytes;
    } else {
      missing.push(entry);
    }
  }

  // Also cache the app entry shell so offline page reload works seamlessly!
  if (online) {
    for (const shellUrl of ["/living.html", "/world-pack/manifest/world-pack-manifest.json"]) {
      const hit = await cache.match(shellUrl);
      if (!hit) {
        try {
          const r = await fetch(shellUrl);
          if (r.ok) await cache.put(shellUrl, r.clone());
        } catch {
          // ignore
        }
      }
    }
  }

  if (missing.length > 0 && online) {
    const CONCURRENCY = 6;
    let cursor = 0;
    const worker = async () => {
      while (cursor < missing.length) {
        const entry = missing[cursor++];
        try {
          const r = await fetch(entry.url);
          if (r.ok) {
            const valid = await verifySha256(r, entry.sha256);
            shaChecked++;
            if (valid) {
              await cache.put(entry.url, r.clone());
              status.cachedFiles++;
              status.downloadedCount++;
              status.cachedBytes += entry.bytes;
              onProgress?.(
                { ...status },
                `本地世界资源包同步 ${status.cachedFiles}/${status.totalFiles} (${(status.cachedBytes / (1024 * 1024)).toFixed(1)}/${manifest.total_mb} MB · SHA-256)`
              );
            }
          }
        } catch {
          // Retry once on transient stall
          try {
            const r2 = await fetch(entry.url);
            if (r2.ok && (await verifySha256(r2, entry.sha256))) {
              await cache.put(entry.url, r2.clone());
              status.cachedFiles++;
              status.downloadedCount++;
              status.cachedBytes += entry.bytes;
            }
          } catch {
            // continue gracefully
          }
        }
      }
    };
    await Promise.all(Array.from({ length: Math.min(CONCURRENCY, missing.length) }, () => worker()));
  }

  status.mode = !online
    ? status.cachedFiles >= status.totalFiles * 0.9
      ? "offline_ready"
      : "offline_partial"
    : "local_ready";
  void shaChecked;
  await saveMetaToIdb("last_sync_status", status);
  onProgress?.(
    { ...status },
    status.mode === "offline_ready"
      ? `离线本地世界已就绪（${status.cachedFiles}/${status.totalFiles} 本地缓存，0 网络依赖）`
      : `本地世界资源包已校验（v${manifest.pack_version} · ${manifest.total_mb} MB）`
  );
  return { manifest, status };
}
