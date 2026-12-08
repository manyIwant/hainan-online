# HAINAN ONLINE · ROUND 3 — PROJECT LIVING ISLAND
## Performance, Streaming, Simulation LOD & Stability Report (Gate H3)

- **Branch:** `experiment/round3-living-island`
- **Entry Point:** `art-lab/realtime/living.html` (Round 2 `city.html` preserved untouched)
- **Cloud Verification Environment:** Headless Chromium + WebGL2 (`--use-angle=swiftshader`, CPU software rasterizer) @ `1600×900`, `DPR=1`
- **Hardware Disclosure (Honest Status):** Cloud VM lacks a physical Apple M5 Metal GPU. Static budgets (draw calls, triangles, VRAM, transfer size, zero-error boot, 10/10 gameplay & 30-min simulated soak stability) are **VERIFIED PASS** in cloud. Real-time hardware `uncapped_frame_ms_p95 <= 16.7ms` and `gpu_ms_p95 <= 12.0ms` are **`PENDING LOCAL M5 RUN`** via `art-lab/tools/verify_r3_local_m5.mjs`.

---

## 1. Gate H3 Budget Compliance Summary

| Metric | Gate H3 Budget | Round 3 Measured (Iter 3) | Status |
|---|---:|---:|---|
| Console Errors / Page Errors | `0` | **`0`** | **PASS** |
| Failed HTTP Requests (`>=400`) | `0` | **`0`** | **PASS** |
| Core Network Transfer (Dev/Runtime) | `<= 25.0 MB` | **`19.22 MB`** | **PASS** |
| Street / Interior Draw Calls | `<= 650` | **`131 – 510`** (peak `510` at Night Qilou) | **PASS** |
| `~1.11 km²` Expansion Aerial Draw Calls | `<= 850` | **`617`** | **PASS** |
| Triangles per Frame | `<= 1,500,000` | **`711k – 1,187k`** | **PASS** |
| GPU VRAM Est. (Textures + CanvasTextures + CSM/Planar RTs) | `<= 350 MB` | **`318.4 MB`** | **PASS** |
| 30-Min Simulated Soak Geometry Delta | `<= 8` steady-state | **`0`** (`429 → 429` across all 6 checkpoints) | **PASS** |
| 30-Min Simulated Soak Texture Delta | `<= 2` | **`0`** (`75 → 75` across all 6 checkpoints) | **PASS** |
| 30-Min Simulated Soak JS Heap Drift | `<= 25 MB` | **`+3.01 MB`** (`78.10 → 81.11 MB`) | **PASS** |
| Apple M5 Real-GPU `uncapped_frame_ms_p95` | `<= 16.7 ms` | *Pending local Apple M5 Metal run* | **PENDING M5** |
| Apple M5 Real-GPU `gpu_ms_p95` | `<= 12.0 ms` | *Pending local Apple M5 Metal run* | **PENDING M5** |

---

## 2. Per-View Telemetry (`r3_shots_summary.json` — Iteration 3)

| Shot / Scenario | Weather / Hour | Draw Calls | Triangles | VRAM Est. | Active Sectors | NPC LOD (`S0/S1/S2/S3`) | Budget Status |
|---|---|---:|---:|---:|---:|---|---|
| `r3_01_hero_qilou_3p.png` | Noon `10:30` | **222** | 848,825 | 318.4 MB | 7 / 17 | `15 / 4 / 12 / 7` | PASS (`<=650`) |
| `r3_02_interior_yefeng.png` | Noon `10:30` | **149** | 819,707 | 318.4 MB | 7 / 17 | `15 / 6 / 10 / 7` | PASS (`<=650`) |
| `r3_03_interior_cafe_rain.png` | Post-Rain `15:00` | **181** | 857,755 | 318.4 MB | 7 / 17 | `11 / 12 / 7 / 8` | PASS (`<=650`) |
| `r3_04_interior_qingbuliang.png` | Dusk `18:00` | **253** | 1,186,589 | 318.4 MB | 8 / 17 | `15 / 6 / 10 / 7` | PASS (`<=650`) |
| `r3_05_route8_bus_and_traffic.png` | Noon `11:12` | **401** | 903,131 | 318.4 MB | 8 / 17 | `16 / 5 / 10 / 7` | PASS (`<=650`) |
| `r3_06_coast_coconut_yacht_dusk.png` | Dusk `18:15` | **150** | 711,546 | 318.4 MB | 8 / 17 | `16 / 4 / 11 / 7` | PASS (`<=650`) |
| `r3_07_night_qilou_lamps.png` | Night `21:00` | **510** | 931,478 | 318.4 MB | 8 / 17 | `16 / 4 / 11 / 7` | PASS (`<=650`) |
| `r3_08_expansion_aerial.png` | Noon `11:30` | **617** | 1,095,877 | 318.4 MB | 9 / 17 | `6 / 3 / 11 / 18` | PASS (`<=850`) |
| `r3_10_interior_residence.png` | Noon `10:30` | **131** | 731,251 | 318.4 MB | 7 / 17 | `16 / 2 / 14 / 6` | PASS (`<=650`) |

### Optimization Impact (`StaticBoxBatcher` + `sharedGeos` — Iter 2 → Iter 3)
- Batching static G4 Qilou exterior & interior box primitives per `(parent, material, shadowFlags)` via `mergeGeometries` slashed draw calls by **26%–34%** (`r3_01: 336 → 222`, `r3_05: 541 → 401`, `r3_07: 715 → 510`, `r3_08: 937 → 617`) and eliminated **~350 redundant BufferGeometries**.
- Moving character sleeve & backpack geometries into `sharedGeos` in `characterRig.ts` eliminated per-NPC geometry allocations completely.

---

## 3. 10-Suite Automated Playtest & 30-Minute Simulated Soak (`r3_playtest_report.json`)

**Result:** **`10 / 10 PASS` (`all_passed: true`)**

1. `zero_errors_and_budget`: **PASS** (`0` console errors, `0` failed requests, `19.22 MB` transfer)
2. `camera_modes_and_collision`: **PASS** (`third_person → first_person → free → third_person`, wall sliding collision confirmed)
3. `four_walkin_interiors_and_acoustics`: **PASS** (all 4 G4 venues entered cleanly, indoor low-pass acoustic `muffle = 1.0`)
4. `loop_b_shop_save_reload`: **PASS** (`¥260 → ¥244` purchase, Residence rest to Day 2, browser reload & Continue restored exact `day=2, money=244, inv=3, pos`)
5. `loop_c_delivery_and_rain_reflex`: **PASS** (Qingbuliang delivery completed with rain bonus `¥244 → ¥361`, `27` citizens actively sheltering in rain)
6. `loop_a_explore_and_photography`: **PASS** (real `480×270` JPEG captured, `score = 96/100`, Photographer quest completed)
7. `six_vehicles_bus_and_yacht`: **PASS** (Sedan/SUV/Scooter/Bicycle drivable + Route 8 Bus `47.8m` + Sightseeing Yacht `50.5m` + `15` active AI traffic vehicles + 2 signalized intersections)
8. `expansion_1km2_streaming`: **PASS** (`1.11 km²`, `9/17` active sectors streamed dynamically, `poi_jiefang_expansion` discovered)
9. `npc_s0_s3_stratified_lod`: **PASS** (`38` named citizens stratified across `S0=16, S1=2, S2=14, S3=6`)
10. `playtest_30min_simulated_stable`: **PASS** (full 1800s simulated day-night + weather cycle across 6 waypoints):

| Simulated Time | Weather | Draw Calls | Triangles | Geometries | Textures | JS Heap |
|---:|---|---:|---:|---:|---:|---:|
| `5 min` | `noon` (08:30) | 214 | 848k | **429** | **75** | 78.10 MB |
| `10 min` | `noon` (11:30) | 218 | 850k | **429** | **75** | 78.36 MB |
| `15 min` | `post_rain` (14:30) | 263 | 767k | **429** | **75** | 78.48 MB |
| `20 min` | `dusk` (18:12) | 139 | 638k | **429** | **75** | 80.53 MB |
| `25 min` | `night` (21:00) | 325 | 879k | **429** | **75** | 80.89 MB |
| `30 min` | `noon` (09:00) | 56 | 438k | **429** | **75** | 81.11 MB |

---

## 4. Network Transfer Breakdown (`19.22 MB` Total)

| Asset Type | Transfer (MB) | Notes |
|---|---:|---|
| Legacy PBR `.jpg` (V1 shared) | `12.994` | Read-only shared Poly Haven CC0 maps (Round 4 WebP/KTX2 candidate) |
| WebP Atlases (`.webp`) | `1.521` | Round 2 signage, storefronts, foliage & LOD1 facade atlases |
| Runtime Modules (`.js` + `.ts`) | `2.627` | Vite dev unbundled; production `living-*.js` bundle is **`48.47 KB` gzip** |
| Meshopt 3D Models (`.glb`) | `1.043` | All 21 R2 GLBs + 5 new R3 GLBs (`114.8 KB` total for R3!) |
| GIS & Expansion Data (`.json`) | `0.886` | `city_manifest.json`, `terrain_and_sdf.json`, `sanya_expansion_chunks.json` |
| Other / HTML | `0.150` | `living.html` + misc |

---

## 5. Local Apple M5 Hardware Verification Command

To complete real-GPU Metal Gate H3 sign-off on an Apple M5 Mac:

```bash
# Terminal 1: Start realtime preview server
cd art-lab/realtime && npm run dev

# Terminal 2: Run Apple M5 Metal hardware Gate H3 verifier (rejects SwiftShader)
node art-lab/tools/verify_r3_local_m5.mjs --url http://127.0.0.1:5190 --sample-sec 5 --soak-sec 60
```

Output will be written to `art-lab/out/round3/m5_local/m5_r3_summary.json`.
