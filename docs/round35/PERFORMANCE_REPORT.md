# HAINAN ONLINE · ROUND 3.5 — Performance & Quality Tier Report

## 1. Hardware & Test Environment Disclosure (Mandatory Honesty Statement)

- **Cloud Verification Environment**: Headless Chromium WebGL2 running on **SwiftShader CPU software rasterizer** (Linux VM).
- **Apple M5 Hardware Sign-Off**: **PENDING (NOT YET EXECUTED ON PHYSICAL APPLE M5 SILICON).** Cloud telemetry verifies structural budgets (DrawCalls, Triangles, VRAM estimate, Asset Transfer MB, Boot Time, Memory Stability, and Zero Errors), but **does NOT substitute for physical Apple M5 60 FPS hardware sign-off**.

---

## 2. Round 3 vs Round 3.5 Structural Performance Comparison

| Metric | Round 3 Baseline | Round 3.5 Project Substance (Iter 2) | Delta / Status |
|---|---:|---:|---|
| **Cold Production Boot Time** | 90.67 s | **4.98 s** (offline reload: **2.87 s**) | **-94.5% (18× faster)** |
| **Total Local World Pack Size (149 files)** | 19.22 MB (uncached) | **10.01 MB (`v r35.1-f16b53de461b`)** | **-47.9% (Web Crypto SHA-256 verified)** |
| **Legacy `.jpg` Network Transfer** | 12.99 MB | **0.00 MB (100% WebP)** | **-100%** |
| **Sculpted 3D Asset Quality** | Box/Capsule Prototypes | **38 Blender Master GLBs (LOD0+LOD1)** | **135,884 LOD0 tris in 1.25 MB (-71.3%)** |
| **Core Street Draw Calls (`r35_01_hero_qilou_3p`)** | 222 | **527** | Within `<= 650` budget |
| **Walk-In Interior Draw Calls (`r35_02`, `r35_03`, `r35_04`, `r35_10`)** | 131–181 | **188–368** | Well below `<= 650` budget |
| **Hero Street Closeups (`character`, `qilou`, `nature`, `night_win`)** | — | **356–556** | Within `<= 650` budget |
| **Coast Dusk Draw Calls (`r35_06`)** | 150 | **166** | Well below `<= 650` budget |
| **Multi-Interior Portal Overlap Street Peak (`r35_05`, `r35_07`)** | 401–510 | **1,257–1,457** (when within 46m of 3 open G4 storefronts simultaneously) | Honest trade-off to keep 24H shops warmly lit from street; flagged for instanced prop batching in Round 4 |
| **1.11 km² High Aerial Draw Calls (`r35_08`)** | 617 | **1,631** | Flagged in `KNOWN_LIMITATIONS.md` (multi-species expansion sectors) |
| **Estimated GPU Texture + RT VRAM** | 318.4 MB | **321.0 MB** | Virtually flat (+2.6 MB despite 38 sculpted assets!) |
| **Console / Page / Network Errors** | 0 | **0** (online, Art Lab 2.0 & offline!) | **PASS** |

---

## 3. Draw-Call Optimization Engineering Summary

During Round 3.5 Iteration 1, unjoined Blender submeshes pushed street views to `~1,520` draw calls. Three real engineering optimizations slashed street draw calls by **>65%**:

1. **Static GLB Flattening & Joining (`build_world_pack.py`)**: All 24 static architecture, interior, and nature GLBs are optimized with `gltf-transform optimize --join true --flatten true`, collapsing `30–120` submeshes per asset down to `2–6` meshes (one per material).
2. **Per-Pivot Multi-Material Vehicle Joining (`build_vehicles_r35.py`)**: Every car, SUV, EV taxi, and the 18-seat Route 8 Bus joins static body/cabin submeshes into 1 multi-material body mesh and each alloy wheel into 1 multi-material wheel mesh — dropping each vehicle from **~68 draw calls to 5 draw calls** while keeping all 4 wheels spinning and steering live.
3. **Selective Interior Shadow Casting (`r35AssetLibrary.ts`)**: Small interior hero props (`r35_store_gondola`, `r35_drink_cooler`, `r35_espresso_station`, etc.) use grounded soft contact shadow cards (`ContactShadowAO`) instead of redundant 4-cascade CSM shadow passes.

---

## 4. Three Scalable Quality Tiers (「椰岛通」 Settings & `window.__GAME__.setQualityTier`)

| Quality Tier | Pixel Ratio Cap | CSM Shadow Cascades | Active Street Night PointLights | S0 Character Budget | Intended Target |
|---|---:|---:|---:|---:|---|
| **`cinematic`** | `<= 2.0×` | Full 3-Cascade | 6 warm 2900K lights | 22 | High-end Apple Silicon / Desktop GPU |
| **`balanced` (Default)** | `<= 1.5×` | Full 3-Cascade | 6 warm 2900K lights | 18 | Apple M5 / Mainstream Laptop Target |
| **`performance`** | `<= 1.0×` | Cascade 0 Only | 3 warm 2900K lights | 12 | Integrated / Battery-Saver / Low-Power |
