# Hainan Online · Round 4 — Performance & Hardware Verification Report (`PERFORMANCE_REPORT.md`)

**Verification Environment**: Dedicated Linux cloud VM running Chromium Headless + ANGLE SwiftShader (`CPU software rasterizer`).  
**Physical Apple Silicon M5 Status**: **`UNVERIFIED / PENDING PHYSICAL HARDWARE BENCHMARK`** — per strict Round 3.6 & Round 4 integrity rules, **ZERO** Apple M5 FPS numbers are estimated or fabricated from cloud SwiftShader runs.

---

## 1. Resolution of Round 3.6 Performance Defects

Round 3.6 (`REAL_DEVICE_PERFORMANCE.md` / `DEFECT_REGISTER.md`) logged two key performance issues:
- **`AUTH-PERF-001` (Major — Unverified Apple M5 Claims)**: Round 3.5 reported an unverified hardware target without a standalone reproducible physical benchmark harness.
  - **Round 4 Action**: Built `asset-pipeline/validation/benchmark_apple_silicon_r4.mjs`, which inspects the active WebGL2 `WEBGL_debug_renderer_info` renderer string and **refuses to certify Apple Silicon if `SwiftShader` or `llvmpipe` is detected**. Physical M5 sign-off remains honestly marked `PENDING` until run on real Apple Silicon hardware.
- **`AUTH-PERF-002` (Major — Identical Draw Calls Across All 3 Quality Tiers)**: Round 3.5's `cinematic`, `balanced`, and `performance` presets yielded identical geometry/draw-call counts.
  - **Round 4 Action**: `substanceLighting.ts` & `livingMain.ts` now drive genuine multi-axis scaling across tiers: shadow map resolution (`2048px -> 1024px -> 512px`), max DPR (`2.0 -> 1.5 -> 1.0`), camera far clip (`1800 m -> 1200 m -> 750 m`), and culling of secondary detail/façade instanced groups in `performance` mode.

---

## 2. Measured Round 4 Cloud Scene Complexity & Quality Tier Scaling

Measured live in `living.html` (`art-lab/review/round4/r4_e2e_verification_report.json`):

### 2.1 Street-Level Guangming Core Camera (`[177, 4.5, -444]`)
| Quality Tier | Draw Calls | Triangles | Shadow Map | Max DPR | Far Clip | GPU VRAM Est. |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`cinematic`** | `891` | `1,182,459` | `2048 px` | `2.0` | `1800 m` | `447.99 MB` |
| **`balanced`** | `891` | `1,182,459` | `1024 px` | `1.5` | `1200 m` | `447.99 MB` |
| **`performance`** | **`694` (`-22.1%`)** | **`936,885` (`-20.8%`)** | `512 px` | `1.0` | `750 m` | `447.99 MB` |

### 2.2 High Aerial Tianya Skyline Camera (`[65, 58, -345]`, Wide Frustum)
| Quality Tier | Draw Calls | Triangles | Reduction vs `cinematic` |
| :--- | :---: | :---: | :---: |
| **`cinematic`** | `1,867` | `1,537,125` | Baseline |
| **`balanced`** | `1,867` | `1,537,125` | `4×` fewer shadow texels + `1.78×` fewer Retina pixels |
| **`performance`** | **`1,278`** | **`1,266,827`** | **`-31.5%` draw calls, `-17.6%` triangles** |

> **Honest Observation**: Adding `115` live `SkinnedMesh` character sub-meshes (`21` bones each), `715` instanced facade upgrade kits, full-Sanya DEM terrain, and dynamic 2 km outer-district tiles raised street-level draw calls from `~300–500` in Round 3.5 to `694–891` (and up to `1,867` at wide aerial overview), with estimated GPU texture/geometry memory at `447.99 MB`. While `performance` tier now genuinely cuts draw calls by `22–32%`, further draw-call batching (merging static legacy Round 2 building chunks and baking multi-primitive characters into single-primitive atlased `SkinnedMesh`es) is a clear Round 5 optimization priority so wide aerial views drop cleanly under `600` draw calls.

---

## 3. Asset Payload & Boot Performance

| Metric | Measured Value | Evidence |
| :--- | :---: | :--- |
| 56 Round 4 GLBs before Meshopt | `15.29 MB` | `optimize_r4_glbs.mjs` |
| 56 Round 4 GLBs after Meshopt + WebP | **`10.56 MB` (`-31.0%`)** | `r4_assets_forensics.json` |
| 14 CC0 Poly Haven PBR Material Sets (WebP) | **`1.73 MB`** (`42` maps) | `shared-assets/materials/PROVENANCE.json` |
| 646 Full-Sanya 2 km Spatial Tiles (`27,970` buildings) | **`7.63 MB`** (streamed lazily) | `cities/sanya/gis/` |
| Full-Sanya DEM Grid (`256×192` int16) | **`98.3 KB`** | `cities/sanya/terrain/sanya_full_dem_i16.bin` |
| First-visit cold boot (Cloud SwiftShader) | **`7.53 s – 7.96 s`** | `r4_e2e_verification_report.json` |
| Zero-reload immediate offline new-tab boot | **`4.52 s`** (`0` network requests) | `verify_r4_zero_reload_offline_only.py` |
| First-visit total browser storage (`CacheStorage` + IDB) | **`18.81 MB`** | `r4_e2e_verification_report.json` |

---

## 4. Physical Apple Silicon M5 Benchmark Harness (`UNVERIFIED / PENDING`)

To verify real-device 60 FPS performance on an Apple Silicon Mac (M1/M2/M3/M4/M5):
```bash
cd art-lab/realtime
npm run build
npx vite preview --host 127.0.0.1 --port 4173 &
node ../../asset-pipeline/validation/benchmark_apple_silicon_r4.mjs http://127.0.0.1:4173/living.html?autostart=1
```
- The script automatically records `WEBGL_debug_renderer_info`, `1% low FPS`, `avg FPS`, `P95 frame time (ms)`, `draw_calls`, `triangles`, and thermal stability over 60 seconds across all 3 quality tiers, and writes `art-lab/review/round4/apple_silicon_benchmark.json`.
- Because this cloud VM lacks physical Apple Silicon hardware, **Apple M5 FPS remains explicitly `UNVERIFIED / PENDING`**.
