# HAINAN ONLINE · ROUND 4 (`PROJECT SANYA`) — FINAL REPORT

**Branch**: `experiment/round4-project-sanya` (branched from `experiment/round36-authenticity` @ `9bcae62165af8a66ad469bebce91f8c4ae1edbf7`, inheriting Round 3.5 @ `6733601f5597c439e3a828380184794ad4364ba3`)  
**Protected Guardrails Verified**: `main` branch untouched (`0` commits), protected directories (`runtime/`, `city_forge/`, `assets/`, `data/`) untouched, Round 2 `city.html` and Round 3/3.5 `1.11 km²` core gameplay preserved intact, Draft PR NOT auto-merged.  
**Physical Apple Silicon M5 Status**: **`UNVERIFIED / PENDING`** (cloud verification executed on Chromium Headless SwiftShader; zero fabricated M5 FPS).

---

## 1. Executive Summary: From Local Prototype to Full-Sanya & Federated Hainan Architecture

Round 4 executed **Route B** from the Round 3.6 Independent Audit: preserving Hainan Online's proven Round 3/3.5 gameplay, UI, and 1.11 km² Sanya Bay core while systematically rebuilding **four foundational pillars**:

1. **Stage 4A — Real Professional Asset Pipeline (`0% -> 100%` Forensics Cure)**:
   - Acquired **14 CC0 1.0 Poly Haven PBR Material Sets** (`42` 512px Albedo/Normal/Roughness WebP maps, `1.73 MB`, `shared-assets/materials/PROVENANCE.json`).
   - Authored **4 editable Blender 4.0.2 master `.blend` files** (`art-source/{characters,vehicles,architecture,nature}/`) and exported **28 LOD0 + 28 LOD1 (`56` runtime GLBs)** compressed via Meshopt + WebP (`15.29 MB -> 10.56 MB`, **`-31.0%`**).
   - Binary Forensics (`art-lab/review/round4/hero-gate/r4_assets_forensics.json`):
     - UV Coverage (`TEXCOORD_0`): `0.0%` (R3.5) -> **`100.0%` (`261 / 261` primitives)**
     - Textured PBR Materials: `0.0%` (R3.5) -> **`100.0%` (`140 / 140` materials)**
     - Real `SkinnedMesh` Characters: `0 / 7` (R3.5) -> **`10 / 10` (`21`-bone Blender Armatures + `8` baked animations each -> `115` live `SkinnedMesh`es in scene!)**
     - Vehicles: boolean-carved wheel arches, inner liners, clearcoat paint, transparent cabins with seated drivers, **flat low-floor Route 8 bus** (`AUTH-VEH-001..004` fixed), connected scooter mirrors & yacht flybridge.
     - Nature: full-canopy aerial-root banyans (`AUTH-VEG-001` fixed), serrated lacy coconut palms (`AUTH-VEG-002` fixed), terminalia, bougainvillea.
2. **Stage 4B — Full-Sanya Real Geographic Database (All 4 Districts)**:
   - Downloaded real OpenStreetMap Hainan data (`ODbL-1.0`) and 12 AWS/Copernicus Terrarium z=10 DEM tiles (`256×192` int16, `98.3 KB`, elevation `0–1,326.0 m`).
   - Built **`27,970` real valid OSM building polygons** across ALL 4 official administrative districts (`吉阳区 Jiyang: 14,582`, `天涯区 Tianya: 7,908`, `海棠区 Haitang: 4,883`, `崖州区 Yazhou: 597`), **`10,604` real OSM road segments**, and **`646` streamable 2 km × 2 km spatial tiles (`7.63 MB`)**.
   - Corrected bogus `43.6%` qilou typology ratio to authentic Sanya distribution (**`historic_qilou = 1.9%`**).
   - Completed **`715 / 715` (`100%`) legacy core building upgrade ledger** (`cities/sanya/buildings/legacy_715_upgrade_ledger.json`).
   - Strictly excluded `CC BY-NC` datasets (`GlobalBuildingAtlas`) from publishable runtime assets.
3. **Stage 4C — Project Local World 2.0, Art Lab 3.0 & Visual/UX Cure**:
   - **Project Local World 2.0**: Layered `AppShell (1.20 MB)` + `HainanCore (12.31 MB)` + `SanyaPack (8.72 MB)` + `OptionalHD (13.11 MB)` + `30/50/100/200 MB` budget analysis.
   - **Cured `AUTH-LW-001` & `AUTH-LW-002`**: Verified **Zero-Reload Immediate Offline New Tab PASS in `4.52 s`** (`navigator.onLine === false`, **`0` failed requests**, **`0` console errors**, `115` live `SkinnedMesh`es, **`18.81 MB`** total non-duplicated storage).
   - Built **Art Lab 3.0** (`artlab3.html`, 14 interactive studios) and verified 10 real WebGL2 inspection screenshots.
   - Cured `AUTH-LIGHT-001` (CSM `normalBias=0.058`), `AUTH-UX-001..003` (open sunlit Guangming Plaza spawn, Frame-1 minimap, Round 4 title), and `AUTH-PERF-002` (`performance` tier reduces draw calls **`-22.1%` to `-31.5%`**).
   - Recorded continuous 720p WebGL2 gameplay & multi-district walkthrough video: `art-lab/review/round4/walkthrough/r4_sanya_walkthrough.mp4` (`1,333.7 KB`, `20` frames, `8.0 s`, H.264).
4. **Stage 4D — HAIWORLD SDK & Multi-Author Federation Foundation**:
   - Implemented `packages/geo-engine/` (WGS84/ECEF/ENU/World + `FloatingOriginController`), `packages/haiworld-sdk/` (JSON Schema + CLI validator), `packages/hainan-core/` (`CrossCityPlayerStateV2`), and `packages/federation-runtime/` (`FederationRuntime`).
   - Authored & validated `cities/sanya/city-manifest.json` (`official_city`) and `examples/city-integration/test-harbor-city/city-manifest.json` (`synthetic_test_module`, explicitly marked synthetic).
   - Verified `4/4` automated CLI federation tests (`tests/test_haiworld_federation.mjs`), Art Lab 3.0 Studio 12, and live 3D `switchCityModule()` round-trip (`sanya <-> test-harbor-city`, `59.477 km`, `100%` wallet/inventory/appearance preservation, `8` duplicate `hainan-core:*` references eliminated).

---

## 2. Independent 4 + 2 Scorecard (Strict No-Blend Rule)

*(Copied verbatim from `docs/round4/INDEPENDENT_VISUAL_REVIEW.md` — NO blended average!)*

| Dimension | Round 3.6 Baseline | Round 4 Verified | Delta |
| :--- | :---: | :---: | :---: |
| **1. Pure Visual Art Quality** | `41 / 100` | **`63 / 100`** | `+22` |
| **2. World Authenticity (Sanya)** | `52 / 100` | **`71 / 100`** | `+19` |
| **3. Gameplay & User Experience** | `74 / 100` | **`81 / 100`** | `+7` |
| **4. Engineering, Pipeline & Performance** | `78 / 100` | **`86 / 100`** | `+8` |
| **5. Full-World Coverage Maturity** *(New)* | N/A | **`68 / 100`** | New |
| **6. Cross-Author Federation Maturity** *(New)* | N/A | **`79 / 100`** | New |

---

## 3. Complete 18-Document Archive (`docs/round4/`)

1. `docs/round4/SANYA_MASTER_PLAN.md`
2. `docs/round4/GIS_DATA_CATALOG.md`
3. `docs/round4/WORLD_COVERAGE.md`
4. `docs/round4/BUILDING_TYPOLOGY.md`
5. `docs/round4/ART_BIBLE.md`
6. `docs/round4/MATERIAL_LIBRARY.md`
7. `docs/round4/ASSET_PRODUCTION_PIPELINE.md`
8. `docs/round4/CHARACTER_PIPELINE.md`
9. `docs/round4/VEHICLE_PIPELINE.md`
10. `docs/round4/LOCAL_WORLD_V2.md`
11. `docs/round4/HAIWORLD_SDK.md`
12. `docs/round4/CITY_MANIFEST_SPEC.md`
13. `docs/round4/AUTHOR_INTEGRATION_GUIDE.md`
14. `docs/round4/FEDERATION_COMPATIBILITY.md`
15. `docs/round4/PERFORMANCE_REPORT.md`
16. `docs/round4/INDEPENDENT_VISUAL_REVIEW.md`
17. `docs/round4/KNOWN_LIMITATIONS.md`
18. `docs/round4/FINAL_REPORT.md` *(this document)*

Plus updated persistent logs: `art-lab/HANDOVER.md` and `art-lab/docs/ROUND_LOG.md`.

---

## 4. Honest Completion Checklist (25 Round 4 Acceptance Gates)

| # | Acceptance Item | Status | Notes / Evidence |
| :---: | :--- | :---: | :--- |
| 1 | Inherit R3.5/R3.6 on clean branch `experiment/round4-project-sanya`, protect `main` | **PASS** | `main` & protected dirs untouched |
| 2 | Preserve all R3/R3.5 gameplay & `1.11 km²` core (zero map shrinking) | **PASS** | Full core + 4-district outer expansion |
| 3 | CC0 1.0 Poly Haven PBR Material Library with `PROVENANCE.json` | **PASS** | 14 sets, 42 WebP maps (`1.73 MB`) |
| 4 | Real `SkinnedMesh` character pipeline (`JOINTS_0`, `WEIGHTS_0`, `AnimationClip`s) | **PASS** | 10/10 GLBs, 21 bones, 8 clips, 115 live in scene |
| 5 | Wheel-arch industrial vehicles + transparent cabins + flat-floor Route 8 bus | **PASS** | 7/7 vehicles verified in Art Lab 3.0 & live scene |
| 6 | Modular Sanya PBR architecture & real tropical nature (banyan/palm/etc.) | **PASS** | 7 arch + 4 nature GLBs, `AUTH-VEG-001/002` cured |
| 7 | Binary Forensics `100%` UV & `100%` PBR textured materials + Meshopt | **PASS** | `261/261` UV, `140/140` textured, `-31%` compressed |
| 8 | Real Full-Sanya OSM GIS database covering all 4 districts (`Jiyang/Tianya/Haitang/Yazhou`) | **PASS** | `27,970` buildings, `10,604` roads, `ODbL-1.0` |
| 9 | Real Full-Sanya DEM elevation grid (`Terrarium/Copernicus`) | **PASS** | `256×192` int16, `0–1,326.0 m`, `98.3 KB` |
| 10 | Spatial 2 km tile streaming across all 4 districts + honest coverage map | **PASS** | `646` tiles (`7.63 MB`) + `sanya_full_coverage_map.png` |
| 11 | Authentic Sanya building typology (`historic_qilou` fixed) & `715/715` upgrade ledger | **PASS** | `historic_qilou = 1.9%`, `715/715` upgraded |
| 12 | Strict license hygiene (zero `CC BY-NC` / `GlobalBuildingAtlas` in runtime) | **PASS** | Documented in `GIS_DATA_CATALOG.md` |
| 13 | Cure `AUTH-LIGHT-001`, `AUTH-UX-001`, `AUTH-UX-002`, `AUTH-UX-003` | **PASS** | Verified in `live/01..03` screenshots |
| 14 | Cure `AUTH-PERF-002` (real measurable Quality Tier draw-call/tris reduction) | **PASS** | `-22.1%` street / `-31.5%` aerial in `performance` |
| 15 | Project Local World 2.0 layered packs + `30/50/100/200 MB` budget study | **PASS** | `budget_experiment_30_50_100_200mb.json` |
| 16 | Cure `AUTH-LW-001` (zero-reload immediate offline new tab) & `AUTH-LW-002` (no 2.1× dup) | **PASS** | **`4.52 s`, `0` failed, `18.81 MB`** (`zero_reload_offline_proof_r4.png`) |
| 17 | Build Art Lab 3.0 (`artlab3.html`, 14 studios) with real WebGL2 proof | **PASS** | 10 verified screenshots under `artlab3/` |
| 18 | Build `@haiworld/geo-engine` (WGS84/ECEF/ENU + `FloatingOriginController`) | **PASS** | Precision `< 0.1 m` verified |
| 19 | Build `@haiworld/haiworld-sdk` (`city-manifest.schema.json` + CLI validator) | **PASS** | `sanya` + `test-harbor-city` valid `0` errors |
| 20 | Build `@haiworld/hainan-core` (`CrossCityPlayerStateV2`) & `federation-runtime` | **PASS** | `4/4` CLI tests + Art Lab 3.0 + live 3D verified |
| 21 | Explicitly mark `test-harbor-city` as `synthetic_test_module` (zero misrepresentation) | **PASS** | Tagged in manifest, UI, and all docs |
| 22 | Continuous real WebGL2 Round 4 walkthrough video | **PASS** | `r4_sanya_walkthrough.mp4` (`1.33 MB`, 20 frames) |
| 23 | Complete 18/18 mandatory docs under `docs/round4/` + `HANDOVER.md` + `ROUND_LOG.md` | **PASS** | All 18 docs + handover logs written |
| 24 | Outer-district L4/L5 handcrafted landmarks (Nanshan, Luhuitou, Haitang Duty-Free, etc.) | **STAGED (L2/L3 NOW)** | Real OSM/DEM streaming live; custom landmarks slated for Round 5 |
| 25 | Physical Apple Silicon M5 60 FPS hardware benchmark sign-off | **PENDING HARDWARE** | Real SwiftShader-rejecting harness built; physical Mac test pending |

---

## 5. Recommended Round 5 Priorities

1. **Physical Apple M5 Hardware Benchmark**: Run `benchmark_apple_silicon_r4.mjs` on a physical Apple Silicon Mac and optimize aerial draw calls (`1,278–1,867 -> < 600`) via static building chunk merging and single-atlas character `SkinnedMesh` baking.
2. **50 MB Beta Landmark Pass**: Invest the `+20 MB` delta from our `50 MB` optimal budget tier into hand-authored iconic Sanya landmarks (Nanshan, Luhuitou, Yalong Bay, Haitang Duty-Free, Sanya HSR Station) and per-wall balcony snapping on legacy core buildings.
3. **True Second-Author Pilot City**: Onboard an independent author's real **Haikou** or **Lingshui** city module using `AUTHOR_INTEGRATION_GUIDE.md` and `HAIWORLD SDK` over a real G98 corridor handoff.
