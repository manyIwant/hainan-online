# HAINAN ONLINE · ROUND 5 — World Pack Storage Budget Benchmark (`WORLD_PACK_BENCHMARK.md`)

**Real Disk Benchmark Data**: `world-pack/r5_local_world_v3_benchmark.json` (every file enumerated & SHA-256 hashed by `build_local_world_v3.mjs`, NOT estimated!)

---

## 1. Real Measured Component Breakdown (`Full Real Sanya Beta = 33.48 MB`)

| Pack Layer | File Count | Measured Disk Size (MB) | Key Compression & Encoding Engineering |
| :--- | :---: | :---: | :--- |
| **App Shell (`dist/` Vite JS/HTML/SW)** | `43` | `1.26 MB` | Tree-shaken Vite chunks + SW install precache (`117` critical URLs) |
| **Hainan Core (`shared-assets/`)** | `118` | `9.53 MB` | Meshopt + 512px WebP (`-91%` from raw Blender); **10 SkinnedMesh chars (`2.52 MB`)**, **7 vehicles (`0.55 MB`)**, **14 CC0 PBR sets (`1.73 MB`)**, **6 × 1024px PBR facade atlases (`0.46 MB`)**, arch & nature kits |
| **Sanya World Pack v3 (`cities/sanya/`)** | `524` | **`11.45 MB`** | **498 compact 2km tiles (`8.17 MB` for `131,354` real fused buildings + `8,488` roads!)**, **77-tile z=12 SRTM macro + 4 corridor DEMs (`0.73 MB` Int16)**, **11 dedicated landmarks (`1.90 MB` Meshopt+WebP)**, **road graph + HLOD (`0.65 MB`)** |
| **Preserved 1.11 km² Core Pack** | `160` | `11.24 MB` | Preserved Round 2/3/3.5 G4 interiors, Phoenix Island, and core textures |
| **COMBINED FULL REAL SANYA BETA** | **`845`** | **`33.48 MB`** | **Well below the 50 MB Beta target (`16.52 MB` headroom remaining!)** |
| **Optional HD Pack (Opt-In Only)** | `53` | `13.65 MB` | Lossless archival PNG material maps + landmark LOD1 spares (`47.13 MB` combined with Beta) |

---

## 2. Measured Budget Tier Experiment (`30 / 50 / 80 / 100+ MB`)

| Budget Tier | Real Measured / Projected Size | Concrete Scope Verified | Verdict |
| :--- | :---: | :--- | :--- |
| **30 MB Ultra-Light** | **`22.24 MB`** *(measured: AppShell + HainanCore + SanyaPackV3 without Legacy 11.24 MB interiors)* | Proves an entire 4-district municipality (`131,354` buildings + z=12 DEM + 11 landmarks + 10 SkinnedMesh chars + 7 vehicles + 6 PBR facade atlases) runs completely offline in **`22.24 MB`**! | **VERIFIED FEASIBLE (`< 30 MB`)** |
| **50 MB Real Sanya Beta (CURRENT BUILD)** | **`33.48 MB`** *(measured on disk; `30.43 MB` in Browser CacheStorage!)* | Everything in Ultra-Light PLUS the entire preserved `1.11 km²` G5 living core & 4 walk-in interiors — leaving **`16.52 MB`** of unused headroom for Round 6 sculpted landmarks & extra interior archetypes! | **OPTIMAL VERIFIED PRODUCTION SWEET SPOT** |
| **80 MB High-Density Expansion** | **`61.48 MB`** *(33.48 MB measured + 28 MB projected delta)* | Beta + ~25 additional regional landmarks, 10 walk-in interior archetypes across all 4 districts, and 2K trim-sheet normal/roughness upgrades | **MEASURED BASE + PROJECTED DELTA** |
| **100+ MB HD & Multi-City Federation** | **`92.13 MB`** *(33.48 MB Beta + 13.65 MB measured HD + ~45 MB for 3 partner cities sharing 9.53 MB Hainan Core)* | Optional HD Pack + 3–4 independent federated Hainan cities (`Haikou`, `Wenchang`, `Lingshui`, etc.) deduplicating `Hainan Core` once | **MULTI-CITY ISLAND SCALE CAP** |
