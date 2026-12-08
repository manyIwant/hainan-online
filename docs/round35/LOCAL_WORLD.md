# HAINAN ONLINE · ROUND 3.5 — Project Local World (Local-First World Pack & True Offline Play)

## 1. Engineering Goal & Motivation

In Round 3, initial load transferred **19.22 MB** over the network (dominated by **12.99 MB** of legacy uncompressed JPG textures in read-only `assets/textures/`) and booted in **90.67s** under cloud SwiftShader, with zero offline cache persistence.

**Project Local World** transforms Hainan Online into a **local-first, versioned, offline-playable open world** where every runtime asset (38 sculpted Blender Meshopt GLBs + 27 packed WebP PBR maps + 25 shared atlases + 11 GIS city chunks + 26 legacy GLBs) is synchronized once into persistent browser storage (`Cache Storage` + `IndexedDB`) and verified with SHA-256 hashes before entering the city.

---

## 2. Read-Only Reference Study (`Nanning-Online-Study-Complete.zip`)

Prior to architecting Project Local World, `hainan-online-research/Nanning-Online-Study-Complete.zip` (16.2 MB) was studied strictly **read-only** by an isolated research subagent. **Zero code, models, textures, or city data were copied.** Five architectural principles informed our original implementation:

1. **WebP Texture Discipline**: Replace legacy multi-megabyte JPG/PNG textures with resolution-capped `1024px` WebP mirrors.
2. **Meshopt + LOD0/LOD1 Pairing**: Compress all runtime GLBs via `meshoptimizer` with paired LOD1 simplified variants.
3. **Versioned Manifest Packaging**: Emit a single deterministic content-addressed pack version (`r35.1-f16b53de461b`) with per-file SHA-256 hashes and byte sizes.
4. **Client-First Cache Storage + IndexedDB**: Persist all world assets locally and evict obsolete cache generations cleanly upon version upgrades.
5. **Thin Runtime + Transparent Routing**: Redirect legacy URLs transparently without breaking read-only upstream directories (`assets/`, `data/`).

---

## 3. World Pack Size & Compression Breakdown

| Component | Files | Raw / Legacy Size | Packed Runtime Size | Savings |
|---|---:|---:|---:|---:|
| **38 Sculpted Blender R3.5 GLBs (LOD0 Meshopt)** | 38 | 4.45 MB | **1.26 MB** | **-71.6%** |
| **38 Sculpted Blender R3.5 GLBs (LOD1 Simplified Meshopt)** | 38 | — | **1.00 MB** | — |
| **27 Legacy CC0 PBR Textures (`assets/textures/*.jpg` → 1024px WebP)** | 27 | 17.15 MB | **5.41 MB** | **-68.5% (-11.75 MB)** |
| **25 Round 2 Shared WebP Atlases (Signage, Storefronts, Foliage)** | 25 | — | **1.48 MB** | — |
| **11 Real GIS Manifests, DEM Terrain & Spatial Chunks** | 11 | — | **0.65 MB** | — |
| **26 Inherited Round 2/3 Support GLBs** | 26 | — | **0.18 MB** | — |
| **TOTAL LOCAL WORLD PACK (`v r35.1-f16b53de461b`)** | **149** | **> 23.0 MB** | **10.01 MB** | **Well inside 20–35 MB ideal target!** |

---

## 4. Real GLB Compression Benchmark (`Raw` vs `Meshopt` vs `Draco`)

Measured directly by `asset-pipeline/packaging/build_world_pack.py` (`world-pack/manifest/compression_benchmark.json`):

| Hero Asset | Raw GLB | **Meshopt (Selected)** | Draco | Selection Decision |
|---|---:|---:|---:|---|
| `r35_char_player` | 228 KB | **81 KB (-64.4%)** | 78 KB (-65.5%) | **Meshopt** — fast WASM decode, GPU vertex-cache optimization, zero normal seam drift |
| `r35_city_bus` | 401 KB | **89 KB (-77.6%)** | 69 KB (-82.7%) | **Meshopt** — preserves multi-material sharp crease normals & wheel pivots cleanly |
| `r35_store_gondola` | 258 KB | **58 KB (-77.6%)** | 123 KB (-52.1%) | **Meshopt** — beats Draco by >2x on dense multi-item interior geometry |

---

## 5. Offline Storage, Service Worker & Integrity Architecture

- **Service Worker (`art-lab/realtime/public/sw-local-world.js`)**:
  - Intercepts `GET` requests for `/world-pack/*`, `/art-lab/*`, `/assets/*`, and HTML/JS/CSS app shell.
  - Serves directly from persistent `Cache Storage` (`hainan-local-world-<version>` + `hainan-app-shell-v35`) with Cache-First offline resilience.
  - Transparently routes legacy `/assets/textures/*.jpg` -> `/world-pack/runtime-assets/textures/*.webp`.
- **Pre-Entry Pack Manager (`art-lab/realtime/src/game/localWorld/localWorldCache.ts`)**:
  - Installs `THREE.DefaultLoadingManager.setURLModifier` BEFORE any TextureLoader runs (`0.00 MB` JPG network requests!).
  - Persists manifest metadata & sync status in `IndexedDB` (`hainan-local-world-meta-v1`).
  - Verifies downloaded entries and spot-checks cached hero entries at runtime via Web Crypto `crypto.subtle.digest("SHA-256", ...)` against manifest hashes, automatically evicting and re-fetching any corrupt entry.
  - Downloads missing/corrupt pack entries in 6-way parallel batches with automatic retry and cleans up obsolete pack cache versions automatically.
  - Surfaces live Online / Local-Cached / Offline status inside 「椰岛通」 Settings (`r35_09_ui_phone_and_hud.png`).

---

## 6. Real Browser Network-Disconnect Verification (Section 11.7)

Executed via Playwright Chromium (`asset-pipeline/validation/recapture_iter2_r35.py`) against the real production `vite preview` build:

1. **Cold Online Boot & Sync**: Loaded `/living.html?autostart=1&clean=1` -> synchronized `149 / 149` pack files (`10.01 MB`, `v r35.1-f16b53de461b`) with Web Crypto SHA-256 verification + registered Service Worker + saved game state.
2. **Hard Network Disconnect**: Called Playwright `context.set_offline(True)` (`navigator.onLine === false`) and executed a full `page.reload()`.
3. **Offline Gameplay Verification**:
   - Page booted cleanly offline (`window.__GAME__.ready === true`) with **`0` failed network requests** and **`0` console errors**.
   - Continued local save (`continueGame()`), walked along Guangming St, entered `yefeng_convenience` (`activeInteriorId === "yefeng_convenience"`), and captured live proof screenshot [`r35_offline_proof.png`](file:///home/antigravity/manyIwant/hainan-online/art-lab/review/round35/shots/r35_offline_proof.png).
4. **Clean Recovery**: Re-enabled `context.set_offline(False)` -> `navigator.onLine === true` restored seamlessly.
