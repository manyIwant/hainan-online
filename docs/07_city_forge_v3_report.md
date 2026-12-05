# HAINAN ONLINE · CITY FORGE V3 — 城市资产重建与建模生产专项验收报告

> **Branch**: `experiment/city-forge-v3-modeling` (branched cleanly from V2 baseline `3c7342d`; preserving both `main` V1 and `experiment/sanya-reality-reconstruction` V2)
> **Core Principle**: Pure White Clay + Wireframe must look architecturally convincing on geometry alone — zero texture/lighting crutches, zero Western building templates, zero cross-card billboard trees.

---

## 1. Automated Deep GLB & Registry QA Summary (`audit_assets.py --strict`)

| Metric | V2 Baseline (`3c7342d`) | **CITY FORGE V3** | Status |
|---|---:|---:|---|
| Total Audited GLBs | 142 | **315** | PASS |
| Total GLB Footprint (Meshopt Compressed) | 41.72 MB | **74.37 MB** | PASS |
| Total Triangles Across Full Asset Catalog | 1,758,786 | **2,289,207** | PASS |
| Self-Contained Binary GLBs (0 external URIs) | 100.0% | **100.0% (315/315)** | PASS |
| Meshopt Compressed (`EXT_meshopt_compression`) | 142/142 | **315/315** | PASS |
| Registered V3 Inspector Catalog Assets | 16 | **85** (6 categories) | PASS |
| Editable Blender 4.2 `.blend` Source Files (Git LFS) | 4 | **10** (+6 new V3 `.blend` libraries) | PASS |
| Hard Geometry / Normal / Material Failures | 0 | **0** | **PASS** |
| Textured UV Channel Warnings | 5 | **0** | **PASS** |
| Registry Path & LOD Monotonicity Issues | 0 | **0** | **PASS** |
| Building-to-Flora & Street Spatial Overlaps (`STRtree`) | 10 (5+5) | **0** | **PASS** |

---

## 2. All 12 Deliverables Verification Ledger

### Deliverable 1: Runnable 3D MODEL INSPECTOR (`runtime/inspector.html` + `runtime/src/inspector/InspectorApp.ts`)
- Directly loads all **85 registered real project GLBs** from `world/cities/sanya/registry/asset_registry.json` with `GLTFLoader` + `MeshoptDecoder`.
- Full CAD inspection controls: Category tabs & live search, `OrbitControls` (orbit/pan/zoom), camera presets (`Persp / Front / Side / Back / Top / Eye 1.7m`), 5 shading modes (`1: PBR`, `2: Pure White Clay`, `3: Wireframe`, `4: World Normals`, `5: UV Checker`), live `LOD0/LOD1/LOD2` switcher, `V3 vs V2 Baseline` comparison toggle, Bounding Box + metric `W × D × H` dimensions, live verts/tris/meshes/materials/maps/UV/normals/KB telemetry, translucent Collision Hull overlay, Wikimedia CC0 Reference Photo overlay, and instant PNG export.
- Verified TypeScript & production multi-page build (`npx tsc --noEmit && npm run build` — 0 errors, builds `dist/index.html` + `dist/inspector.html`).
- *Note on automated Cloud browser capture*: Live headless browser subagent hit platform quota exhaustion (`generic::resource_exhausted: Individual quota reached`) during the final verification turn; local Vite dev server (`http://localhost:4173/inspector.html`) is live and ready, and MacBook Air M5 verification steps are documented in `runtime/BENCHMARK_M5.md`.

### Deliverable 2: Reconstructed Phoenix Island 5 Towers (`city_forge/buildings/phoenix_v3.py`, `assets/blend/sanya_phoenix_v3.blend`)
- Ground-up 8-station Catmull-Rom spline lofting (ZERO uniform ellipse scaling!): 5 genuinely distinct asymmetric towers (`sanya_phoenix_tower_01_oceandream` 99.8m through `05_oceansky` 89.2m) with distinct belly bulges, waist pinches, rotations, twin sweeping white crescent side-wings, open meridian-ribbed lattice sky-crown domes (no pointy V1 cones!), bullnose cantilevered balcony ribbons, International Cruise Terminal with gangway pier, Yacht Club & Marina with 8 pontoons/moored yachts, and bridgehead roundabout plaza.
- Ensemble LOD0: `123,570 tris`, LOD1: `24,658 tris`, LOD2: `7,798 tris`, Collision: `620 tris`.
- Visually verified across 6 angles + Pure White Clay (`renders/v3_phoenix_6view_qa.png`) and side-by-side Wikimedia CC0 comparison (`renders/v3_phoenix_vs_real.png`).

### Deliverable 3: 25-Component Modular Architectural Factory (`city_forge/modular/kit_factory.py`, `assets/blend/sanya_modular_kit_v3.blend`)
- **9 Doors & Windows**: sliding, casement, 3-bay aluminum, floor-to-ceiling ocean glass, stainless boxed security grille (防盗网), tropical louvers, commercial shop glass door, 22-slat corrugated roller shutter (卷帘门), residential unit lobby entry portal.
- **6 Balconies**: cantilevered bullnose, metal picket rail, spigot ocean glass rail, enclosed aluminum sun-room, L-corner wraparound, 1990s Hainan breeze-block (花格砖) residential balcony with laundry rails.
- **10 Facade & Roof Attachments**: AC condenser + steel L-brackets, PVC rainwater downpipe + clamps, striped retractable shop awning, tie-rod glass rain canopy, 304 stainless rooftop water tank, 18-tube vacuum solar water heater, rooftop stair/elevator penthouse, twin-fan commercial HVAC plenum, 3D raised-glyph illuminated shop signboard, Hainan Qilou Nanyang pediment & dentil cornice trim.
- Marked as Blender Assets (`asset_mark()`), visually verified in PBR & Pure White Clay (`renders/v3_modular_kit_qa.png`), with coplanar corner/door normals patched and verified clean.

### Deliverable 4: 12 Authentic Sanya 3D Building Archetypes + Variant B (`city_forge/buildings/archetypes_v3.py`, `assets/blend/sanya_archetypes_v3.blend`)
- 100% Southern China / Hainan grammar (NO Western templates): (01) 老旧多层住宅, (02) 城中村自建房, (03) 热带骑楼商业, (04) 老城区临街商铺, (05) 现代海景公寓, (06) 热带度假酒店, (07) 高层住宅, (08) 商业综合体, (09) 玻璃幕墙办公楼, (10) 公共建筑及校园, (11) 热带低层别墅, (12) 滨海特色建筑.
- Every archetype ships with Standard Variant A (`LOD0/LOD1/LOD2/Collision`) + Structural Variant B (`LOD0`).
- Verified in 4×3 PBR (`renders/v3_12_archetypes_pbr.png`) and Pure White Clay (`renders/v3_12_archetypes_clay.png`) portraits — caught and fixed coplanar side-wall z-fighting on `arch_06_tropical_resort` via Clay inspection!

### Deliverable 5: Upgraded 10-Species Tropical Vegetation Library (`city_forge/nature/flora_v3.py`, `assets/blend/sanya_flora_v3.blend`)
- ZERO cross-card/billboard trees! All 10 species built as true 3D botanical geometry (`LOD0/LOD1/LOD2/Collision`): 3 organic curved coconut palm stages (`tall/medium/young`), dense multi-stem aerial-root `banyan_v3`, tiered horizontal-whorl **小叶榄仁** (`terminalia_mantaly`), swollen bottle-trunk + green-crownshaft **大王椰子** (`royal_palm`), planar-fan **旅人蕉** (`travelers_palm`), clumping **散尾葵** (`areca_palm`), woody **三角梅** (`bougainvillea_v3`), and volcanic coastal reef boulders + salt-tolerant shrubs (`coastal_shrub_rock`).
- Visually verified in 5×4 PBR + Pure White Clay sheet (`renders/v3_flora_10species_qa.png`).

### Deliverable 6: Complete 18-Asset Sanya Street Furniture Kit (`city_forge/street/street_v3.py`, `assets/blend/sanya_street_v3.blend`)
- Upgraded all 6 V1/V2 props + added 12 authentic Chinese/Sanya street assets: CN blue directional road sign, granite curb + cast-iron storm drain, granite tree pit + root grate, green municipal utility cabinet, CN red SS100/65 ground fire hydrant, dual sorting trash bin, shared bike/e-scooter parking rack, vendor folding canopy tent, stone street planter box, coastal boardwalk timber-cable railing, smart parking boom barrier + LPR post, and Sanya Old Town bus stop pole.
- Visually verified in PBR + Pure White Clay (`renders/v3_street_kit_18_qa.png`).

### Deliverables 7 & 8: Spatial Alignment Fixes + Two Continuous Showcase Corridors (`docs/06_v3_spatial_and_gis_audit.md`, `assets/blend/sanya_showcase_v3.blend`)
- Reconciled `824 fused = 3 filtered + 56 Phoenix landmark overrides + 765 chunk buildings` with 100% accuracy.
- Enforced Shapely `STRtree` spatial clearance (`+1.2m` flora / `+0.6m` street props) on `instanced_props.json`: removed 12 overlapping flora + 8 overlapping street props → **0 building overlaps**.
- Assembled & verified two continuous lived-in eye-level Sanya environments:
  - **Showcase A: 椰梦长廊滨海样板段** (`coconut_corridor_v3.glb`, 182 objects, `renders/v3_showcase_a_coconut.png`)
  - **Showcase B: 解放路老城区样板段** (`jiefang_oldtown_v3.glb`, 120 objects, `renders/v3_showcase_b_jiefang.png`)
