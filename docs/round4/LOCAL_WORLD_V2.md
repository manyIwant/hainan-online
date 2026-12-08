# Hainan Online · Round 4 — Project Local World 2.0 (`LOCAL_WORLD_V2.md`)

**Packager**: `asset-pipeline/packaging/build_local_world_v2.mjs`  
**Service Worker**: `art-lab/realtime/public/sw-local-world.js`  
**Client Interceptor**: `art-lab/realtime/src/game/localWorld/localWorldCache.ts`  
**Verification Evidence**: `art-lab/review/round4/r4_e2e_verification_report.json` + `art-lab/review/round4/local-world/zero_reload_offline_proof_r4.png`

---

## 1. Resolution of Round 3.6 Local World Defects

Round 3.6 (`LOCAL_WORLD_VERIFICATION.md` / `DEFECT_REGISTER.md`) exposed two major offline engineering defects:
- **`AUTH-LW-001` (Major — Zero-Reload Immediate Offline Failure)**: Opening `living.html` on a first online visit, going immediately offline **without reloading**, and opening a new tab failed to load hashed Vite JS chunks (`living-*.js`) because the SW did not precache the built bundle inside `install`.
- **`AUTH-LW-002` (Major — `2.1×` CacheStorage Duplication)**: `sw-local-world.js` copied `/world-pack/runtime-assets/` into a second cache bucket (`hainan-app-shell-v35`), bloating `10.01 MB` into `21+ MB` of duplicate storage.

### Round 4 Architectural Fix
1. **Build-Time App Shell Precache Manifest (`world-pack/app-shell-precache.json`)**: `build_local_world_v2.mjs` enumerates all `40` hashed Vite `dist/assets/*.js`, HTML shells (`living.html`, `artlab3.html`), and core manifests (`1.204 MB`). `sw-local-world.js` precaches them inside its `install` lifecycle event alongside essential Sanya DEM/manifest/landmark assets.
2. **Strict Cache Bucket Separation (`hainan-app-shell-v4` vs `hainan-local-world-*`)**: Legacy `hainan-app-shell-v35` is deleted on `activate`; `sw-local-world.js` never duplicates managed `/world-pack/runtime-assets/`, `/art-lab/round2/`, or `/art-lab/round3/` payloads across buckets.
3. **Cross-Bucket `window.fetch` Matching**: `localWorldCache.ts` uses `caches.match()` across all local-world buckets and records first-visit R4 shared-asset/GIS fetches before `clients.claim()` finishes, guaranteeing zero race conditions on Visit #1.

---

## 2. Live Zero-Reload Immediate Offline Test Results (Verified!)

Test protocol (`asset-pipeline/validation/verify_r4_zero_reload_offline_only.py`):
1. Launch fresh Chromium profile (`0` prior cache, `0` IndexedDB).
2. Open `living.html?autostart=1&clean=1` once (**NO reload**).
3. Verify SW active, close Tab 1, toggle `context.set_offline(true)` (`navigator.onLine === false`).
4. Open a **brand-new tab** to `living.html?autostart=1&clean=1` completely offline.

| Metric | Round 3.6 Result | Round 4 Verified Result | Verdict |
| :--- | :--- | :--- | :---: |
| First-visit cold boot (SwiftShader) | ~5–8 s | **`7.53 s`** | **PASS** |
| Zero-reload immediate offline new tab | **FAIL (`ERR_INTERNET_DISCONNECTED` on JS)** | **PASS in `4.52 s`** | **CURED (`AUTH-LW-001`)** |
| Offline `navigator.onLine` | `false` | **`false`** | **VERIFIED** |
| Offline failed network requests | Multiple fatal | **`0`** | **100% ZERO NETWORK** |
| Offline console errors | Fatal boot abort | **`0`** | **CLEAN** |
| Offline live `SkinnedMesh`es rendered | `0` (failed to boot) | **`115`** (`21` bones max) | **VERIFIED** |
| Total `CacheStorage` + IDB footprint | `2.1×` duplicated | **`18.81 MB`** (`237` entries, ~`1.0×`) | **CURED (`AUTH-LW-002`)** |
| Visual screenshot proof | Broken | `art-lab/review/round4/local-world/zero_reload_offline_proof_r4.png` | **PIXEL-VERIFIED** |

---

## 3. Layered Multi-City World Pack Architecture

| Pack Layer | Manifest Path | Measured Size | File Count | Shared Across Cities? |
| :--- | :--- | :---: | :---: | :---: |
| **1. App Shell Precache** | `world-pack/app-shell-precache.json` | `1.20 MB` | `40` | Yes (all cities) |
| **2. Hainan Core Pack (R4)** | `shared-assets/` (`r4_*` chars, vehicles, flora, 14 CC0 PBR sets) | `12.31 MB` | `99` | **Yes (`hainan-core:*` deduplicated)** |
| **3. Sanya World Pack** | `cities/sanya/world-pack/sanya-world-pack-manifest.json` (4-district OSM tiles, DEM, ledger) | `8.72 MB` | `653` | City-specific (`sanya:*`) |
| **4. Legacy Sanya Bay Core Pack** | `world-pack/manifest/world-pack-manifest.json` (R2/R3 core interiors & bay props) | `10.01 MB` | `149` | City-specific (`sanya:*`) |
| **5. Optional HD Pack** | `cities/sanya/world-pack/sanya-hd-pack-manifest.json` (lossless PNGs & high-res maps) | `13.11 MB` | Optional | Opt-in only |

> Note: On initial core Sanya Bay boot, only visited spatial tiles and active runtime assets enter `CacheStorage` (`18.81 MB` measured actual usage), while the full `646` outer-district 2 km tiles (`7.63 MB`) stream lazily on demand as the player explores Jiyang, Haitang, and Yazhou!

---

## 4. Storage Budget Experiment: 30 MB / 50 MB / 100 MB / 200 MB (`budget_experiment_30_50_100_200mb.json`)

| Budget Tier | 100 Mbps Download | Feasible World Scope | Engineering Recommendation |
| :---: | :---: | :--- | :--- |
| **30 MB** | `~2.5 s` | Hainan Core (`12.3 MB`) + Sanya Bay 1.11 km² Core (`10.0 MB`) + Full-Sanya Macro DEM & 646 Tile Index (`~7.6 MB`) | **CURRENT ROUND 4 BASELINE (`~32.2 MB` full / `18.8 MB` initial boot)** — proves full 4-district coverage + real SkinnedMesh/PBR fits in ~30 MB. |
| **50 MB** | `~4.2 s` | 30 MB baseline + `20 MB` dedicated sculpted Sanya landmarks (Nanshan, Luhuitou, Yalong Bay, Haitang Duty-Free, Sanya HSR) + 1K KTX2 trim sheets | **OPTIMAL SWEET SPOT FOR FULL SANYA BETA** — best balance of fast cold start and 4-district landmark authenticity. |
| **100 MB** | `~8.5 s` | 50 MB + 20+ walk-in interiors across all 4 districts + 25 sculpted character variants + rich urban village & resort prop kits | **TARGET FOR SANYA 1.0** — split into `35 MB` mandatory boot + `65 MB` background district packs. |
| **200 MB** | `~17.0 s` | 100 MB + 2K/4K Optional HD Pack + 5 m regional DEM + 3–4 federated partner Hainan cities sharing `Hainan Core` | **OPTIONAL HD + MULTI-CITY CAP** — never force `200 MB` on initial single-city boot. |
