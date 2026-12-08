# Hainan Online · Round 4 — Known Limitations & Honest Remaining Gaps (`KNOWN_LIMITATIONS.md`)

**Integrity Commitment**: Every known technical, visual, geographic, performance, and multi-author limitation discovered during Round 4 (`PROJECT SANYA`) is disclosed transparently below so Round 5 and external contributors know the exact ground truth.

---

## 1. Visual & Asset Craft Limitations

1. **Parametric Blender Topology vs Hand-Sculpted AAA Characters**:
   - All 10 Round 4 characters now use real 21-bone `SkinnedMesh` skeletons, 8 baked animations, 100% UV maps, and CC0 Poly Haven denim/cotton PBR textures (`AUTH-CHAR-001/002` fixed).
   - However, because bodies are built via reproducible Blender Python loft scripts rather than manually retopologized ZBrush/Character Creator anatomy, close-up Art Lab 3.0 views (`01_hero_char_player_front.png`, `02_hero_char_player_skeleton.png`) show minor shoulder-sleeve and hip-pelvis crease artifacts during peak `Walk` stride, and faces are static low-poly painted textures without facial blendshapes or blinking.
2. **Sedan / SUV Surface Curvature**:
   - Boolean-carved wheel arches, inner liners, clearcoat paint, 5-spoke wheels, and transparent cabins with seated drivers eliminate the Round 3.5 solid-fender / opaque-box failures (`AUTH-VEH-001..004` fixed), and the Route 8 bus is a major highlight (`04_hero_bus_front34.png`).
   - Still, the sedan and SUV body shells remain somewhat angular/boxy relative to sculpted Class-A automotive NURBS surfaces, and vehicle doors/hoods are non-openable static meshes.
3. **Instanced Balcony Upgrade Offset on Legacy Core Facade**:
   - On `03_guangming_street_r4.png`, one instanced `r4_arch_balcony_recessed` upgrade above `椰风便利店` sits slightly proud of the legacy Round 2 building parapet. A per-building wall-normal snap pass should replace bounding-box midpoint offsets in Round 5.
4. **Art Lab 3.0 Studio Shadow Bias**:
   - While `living.html` cured facade shadow acne via CSM `normalBias = 0.058`, `artlab3.ts`'s isolated single directional light still shows mild shadow moiré on close-up character shirts and car hoods (`01`, `03`).
5. **Pre-Start Landing Backdrop Framing**:
   - On `01_landing_r4.png` (prior to clicking Start), a colonnade pillar occupies the far-right foreground edge; clicking Start immediately transitions into the completely unobstructed sunlit plaza spawn (`02_spawn_unobstructed_r4.png`).

---

## 2. Full-Sanya World Coverage Limitations

6. **Outer Districts Are Real-GIS L2/L3 Massing, NOT Handcrafted L4/L5**:
   - Round 4 delivers real 4-district OpenStreetMap geometry (`27,970` buildings, `10,604` roads), real Terrarium DEM (`0–1,326 m`), and `646` streamable 2 km spatial tiles covering `Jiyang`, `Tianya`, `Haitang`, and `Yazhou`.
   - However, as honestly visible in `05_district_jiyang_dadonghai.png`, `06_district_haitang_bay.png`, and `07_district_yazhou_bay.png`, outer districts beyond the `1.11 km²` Sanya Bay Core currently render as untextured L2/L3 OSM massing + road ribbons + DEM terrain without custom regional landmarks (Nanshan Guanyin, Luhuitou Park, Yalong Bay resorts, Haitang Duty-Free Mall, Sanya HSR Station), outer-district street trees, or outer-district pedestrian/traffic AI.
7. **OSM Completeness Variance Across Districts**:
   - OpenStreetMap coverage is dense in `Jiyang` (`14,582` buildings), `Tianya` (`7,908`), and `Haitang` (`4,883`), but sparse in rural/coastal `Yazhou` (`597` real OSM polygons). We intentionally refused to invent fake synthetic buildings or ingest non-commercial `CC BY-NC` datasets (`GlobalBuildingAtlas`) to pad Yazhou's count.
8. **DEM Spatial Resolution**:
   - Full-Sanya terrain uses AWS/Copernicus Terrarium z=10 tiles (`~90–150 m` effective posting resampled to `256×192` int16 = `98.3 KB`), which accurately captures Sanya's mountains (`max 1,326 m`) and coastal plain, but lacks meter-scale road embankment / curb elevation precision outside the core.

---

## 3. Performance & Hardware Limitations

9. **Physical Apple Silicon M5 Performance Remains `UNVERIFIED / PENDING`**:
   - All Round 4 cloud tests ran on headless Chromium SwiftShader (CPU software WebGL2). Although `asset-pipeline/validation/benchmark_apple_silicon_r4.mjs` is ready and refuses SwiftShader, no physical Apple M5 run has yet occurred.
10. **Elevated Draw Calls & VRAM Estimate**:
    - Adding `115` live multi-primitive `SkinnedMesh`es, `715` instanced building upgrades, and full-Sanya DEM/tile layers raised live draw calls to `694–891` at street level (`1,278–1,867` in wide aerial view) and estimated VRAM to `447.99 MB`. Merging static core building geometry and atlasing character primitives into single-mesh `SkinnedMesh`es is a high-priority Round 5 optimization.
11. **Gameplay Regression Detail**:
    - In automated headless testing, `busOk: true`, `photoOk: true`, and `savedOk: true` all pass, whereas `buyItem('yefeng_convenience', 'coconut_water')` returned `false` because the store catalog expects the exact shop counter proximity / item key inside the convenience store interior.

---

## 4. Multi-Author Federation Limitations

12. **Synthetic Second City Module Only (No Second External Human Author Yet)**:
    - `test-harbor-city` (`moduleKind: "synthetic_test_module"`) proves schema validation, WGS84/ENU math, shared-asset deduplication (`8` duplicates eliminated), and live state-preserving round-trip transitions (`59.477 km`). However, it is a synthetic integration module authored inside this repo — real multi-repo / external-author city onboarding has not yet been exercised.
13. **Non-Destructive Portal Overlay vs Continuous Highway Travel**:
    - Live `switchCityModule('test-harbor-city')` currently mounts the synthetic test harbor plaza without tearing down Sanya's distant skyline (`08_federation_test_harbor_city.png`) so switching back is instantaneous. Production multi-city transitions will cleanly unload the previous city scene group and stream an inter-city G98 corridor or HSR loading transition.
