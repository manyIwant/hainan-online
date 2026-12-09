# HAINAN ONLINE · ROUND 5 — Performance & Hardware Verification Report (`PERFORMANCE_REPORT.md`)

**Cloud Test Environment**: Linux VM · Chromium Headless + ANGLE SwiftShader (CPU software WebGL2 rasterizer).  
**Physical Apple Silicon MacBook Air M5 / 24 GB Status**: **`UNVERIFIED / PENDING PHYSICAL HARDWARE BENCHMARK`** — per Anti-Cheat Rule #13, ZERO desktop FPS numbers are fabricated from cloud SwiftShader runs.

---

## 1. Round 5 Rendering Architecture & Scaling Optimizations

To prevent rendering cost from scaling linearly as Sanya expanded from `715` core buildings to **`131,354` real fused buildings across `2,470.86 km²`**:
1. **Global HLOD Skyline Batch (`sanya_hlod_clusters.json`)**: `5,827` far-range tall building clusters rendered in **1 single `InstancedMesh` draw call**.
2. **6-Atlas Per-Tile Instanced Architecture**: Every streamed 2 km tile batches `50–1,800` buildings into at most `6` PBR facade `InstancedMesh` calls + `3` roof/balcony calls + `5` road/curb/flora calls (`~14` draw calls per 2 km × 2 km tile!).
3. **Strict Tile Eviction & Geometry Disposal**: `fullSanyaWorldStreamer.ts` retains only the active tile radius (`cinematic = 2`, `balanced = 1`, `performance = 0`) and calls `disposeObjectTree()` whenever the player crosses tile boundaries across 43 km continuous drives.

---

## 2. Measured Cloud Scene Telemetry (`r5_complete_audit_report.json`)

### 2.1 Core Sanya Bay Street Camera (`1280×720`)
| Quality Tier | Draw Calls | Triangles | Est. GPU VRAM | Reduction vs `balanced` |
| :--- | :---: | :---: | :---: | :---: |
| **`cinematic`** (`2048px` shadow, DPR `2.0`, radius `2`) | `898` | `1,579,817` | `546.41 MB` | — |
| **`balanced`** (`1024px` shadow, DPR `1.5`, radius `1`) | `926` | `1,757,501` | `562.37 MB` | Baseline |
| **`performance`** (`512px` shadow, DPR `1.0`, radius `0`) | **`691`** | **`1,289,923`** | `583.65 MB` | **`-25.4%` draw calls, `-26.6%` triangles** |

### 2.2 Continuous Multi-District Road Traversal Complexity (97.19 km)
| Route | Distance | Unique Tiles Streamed | Floating-Origin Rebases | Max Draw Calls | Notes |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`tianya_to_jiyang`** | `20.83 km` | `27` | `3` | **`561`** | Very healthy desktop budget (`< 600` calls!) |
| **`tianya_to_yazhou`** | `43.07 km` | `22` | `14` | **`457`** | Excellent stability across 43 km & 14 rebases! |
| **`jiyang_to_haitang`** | `33.29 km` | `28` | `8` | **`1,959`** *(hotspot!)* | Transient draw-call spike where overlapping dense Jiyang tiles + multiple landmarks overlap simultaneously |

> **Honest Engineering Bottlenecks Logged for Round 6**:
> 1. Transient `1,959` draw-call spike along dense Jiyang urban transitions (merge tile instanced batches into a single persistent ring-buffer pool and cull landmarks beyond `2.5 km`).
> 2. Estimated GPU VRAM climbed from `448 MB` (R4) to `546–584 MB` (R5) due to keeping 6 × 1024px 4-channel facade atlases + core textures + landmarks simultaneously resident; moving facade atlases to KTX2/BasisU GPU-compressed textures will cut texture VRAM by ~`65%`.

---

## 3. Physical Apple Silicon M5 Verification Procedure (`UNVERIFIED / PENDING`)

Run on a physical Apple Silicon MacBook Air M5 / 24 GB (10 Section 11 scenarios; harness automatically refuses SwiftShader):
```bash
cd art-lab/realtime && npm run build
npx vite preview --host 127.0.0.1 --port 4173 &
node ../../asset-pipeline/validation/benchmark_apple_silicon_r5.mjs http://127.0.0.1:4173/living.html?autostart=1&clean=1
```
Output writes to `art-lab/review/round5/perf/apple_silicon_m5_benchmark.json`. Until physically executed, M5 60 FPS remains **`UNVERIFIED / PENDING`**.
