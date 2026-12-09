# HAINAN ONLINE · ROUND 5 — Independent Art, World & Experience Review (`INDEPENDENT_ART_REVIEW.md`)

**Reviewer Protocol**: Strict evidence-only evaluation grounded in the **64-point ground-level pedestrian contact sheets** (`53/64 = 82.8%` ordinary uncurated locations across Tianya, Jiyang, Haitang, Yazhou), Art Lab 4.0 WebGL2 close-ups, continuous road traversal frames, offline Yazhou proof, and binary forensics. **NO blended total score is calculated.**

---

## 1. Fixed Version Score Ledger (Restored Round 3.6 Certified Baseline!)

| Version & Git SHA | Evaluation Authority | 1. Pure Art | 2. World Authenticity | 3. Gameplay & UX | 4. Tech & Perf | 5. Full-World Coverage | 6. Cross-Author Federation |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Round 3.6** @ `6733601f` | **Certified Independent Audit Baseline** | **`46.5`** | **`43.0`** | **`68.0`** | **`71.0`** | N/A | N/A |
| **Round 4** @ `b85b3994` | Developer Self-Assessment *(Unverified)* | `63.0*` | `71.0*` | `81.0*` | `86.0*` | `68.0*` | `79.0*` |
| **Round 5** @ `experiment/round5-real-sanya` | **Round 5 Evidence-Grounded Audit (Cloud SwiftShader)** | **`61.5`** | **`74.0`** | **`78.5`** | **`84.0`** | **`76.0`** | **`83.0`** |

*(Deltas vs Certified Round 3.6 Baseline: Pure Art `+15.0`, World Authenticity `+31.0`, Gameplay & UX `+10.5`, Tech & Perf `+13.0`. Note that Pure Art `61.5` is intentionally more conservative than Round 4's unverified self-score `63.0*` because our 64-point ground blind sampling exposed real close-up defects across outer districts!)*

---

## 2. Dimension-by-Dimension Evidence & Deduction Ledger

### [1] Pure Visual Art & Craft — **`61.5 / 100`** *(vs R3.6 Certified `46.5`)*
- **Verified Strengths**:
  - Zero outer-district white boxes: all `131,354` buildings now display 6 distinct 1024px CC0-derived PBR facade trim sheets (`Albedo + Normal + Roughness + Emissive`) with turquoise glazed balconies, stainless anti-theft grilles, ground commercial signage, and terracotta pitched village roofs (`route_tianya_to_jiyang_midpoint.png`, `offline_yazhou_proof.png`, all 4 district contact sheets).
  - Upgraded aerodynamic curved sedan (`r5_sedan_aerodynamic.png`), flat-floor Route 8 bus, `100%` UV/PBR across all 11 dedicated landmarks (`1.90 MB`), and cured Art Lab 4.0 shadow moiré (`normalBias=0.055`).
- **Concrete Deductions (`-38.5 pts`)**:
  - `-10.0`: Parametric character close-up (`r5_char_player_smooth.png`) still exhibits a visible hip/waist cylinder edge poking through the shirt hem during `Walk` stride and lacks facial animation/sculpted hands.
  - `-8.0`: Outer-district ground between buildings (`contact_sheet_jiyang_16.png`, `haitang_16.png`, `yazhou_16.png`) remains smooth untextured vertex-colored DEM terrain without ground grass/paver maps or mid-block street props.
  - `-7.5`: Stylized mid-poly landmarks (especially `lm_luhuitou_peak.png` abstract cone spire) and low-poly outer roadside `DodecahedronGeometry` trees fall well short of AAA sculpted fidelity.
  - `-7.0`: Sedan headlight corner slightly clips sloped front nose (`r5_sedan_aerodynamic.png`); legacy `heroUpgrades.ts` balcony above `椰风便利店` remains slightly proud (`r5_guangming_core_balcony_fixed.png`).
  - `-6.0`: Outer axis-aligned building bounding boxes occasionally encroach on curved road curbs (`route_jiyang_to_haitang_midpoint.png`), and instanced hilly road segments lack vertical pitch tilt.

### [2] World Authenticity (Sanya) — **`74.0 / 100`** *(vs R3.6 Certified `43.0`)*
- **Verified Strengths**: Strict official 4-district OSM boundary clipping (`0` neighbor-county leakage vs `28,046` excluded), **Yazhou District rescued `52.5×` (`472 -> 24,785` real buildings)** via verified `CC-BY-4.0` Overture/Zenodo 8174931 fusion, `77`-tile z=12 SRTM DEM preserving Sanya's mountains (`0–1,326 m`), authentic 16-class Sanya typology (`historic_qilou = 0.14%`), 12 recognizable regional landmarks across all 4 districts (`Dadonghai Arch`, `Sanya HSR`, `Haitang Duty-Free`, `Yazhou Ancient Gate`, `Phoenix Airport`, `Coconut Dream Pavilion`), and `97.19 km` continuous OSM roads.
- **Concrete Deductions (`-26.0 pts`)**: `91.17%` of building heights remain `typology_inferred` (`GAP-HEIGHT-01`); post-2023 Yazhou Sci-Tech infill lagging (`GAP-TEMPORAL-02`); outer districts lack local shop signs, rural farmland textures, and regional traffic diversity.

### [3] Gameplay & User Experience — **`78.5 / 100`** *(vs R3.6 Certified `68.0`)*
- **Verified Strengths**: 100% of Round 3/3.5 core gameplay preserved & verified (`busOk`, `photoOk`, `savedOk`), 4-district continuous road exploration, landmark discovery, live `alt-arch-port-town` adapter switch (`63.106 km` with `¥260` & inventory preserved), zero console errors.
- **Concrete Deductions (`-21.5 pts`)**: `2 / 64` extreme mountain samples (`Tianya #04 @ 417.5 m`, `Yazhou #07 @ 294.4 m`) clipped slightly below coarse macro terrain triangles; outer-district public transit timetables & autonomous inter-district bus fleets not yet running 24h AI; only 4 full walk-in interiors currently live.

### [4] Engineering, Pipeline & Performance — **`84.0 / 100`** *(vs R3.6 Certified `71.0`)*
- **Verified Strengths**: Complete 4-district Beta pack fits in **`33.48 MB`** disk (`30.43 MB` browser CacheStorage, `4.83 MB` first-visit transfer); **14/14 multi-district offline test PASS (`4.84 s`, `0` failed requests, `0` errors, online recovery verified)**; `-91.0%` Meshopt+WebP asset compression; Global HLOD (`1` draw call); `457–561` draw calls across Tianya/Yazhou routes with `14` floating-origin rebases & tile disposal; Art Lab 4.0 Defect Atlas.
- **Concrete Deductions (`-16.0 pts`)**: Transient `1,959` draw-call spike on `jiyang_to_haitang`; `546–584 MB` GPU VRAM estimate; **physical Apple Silicon M5 60 FPS remains `UNVERIFIED / PENDING`**.

### [5] Full-World Coverage Maturity — **`76.0 / 100`**
- **Verified Strengths**: `100%` of `131,354` fused Sanya buildings reach G3 modular PBR facade coverage across `498` tiles (`2,470.86 km²`), verified by 64 ground-level pedestrian samples (`82.8%` uncurated ordinary zones), plus `2,776` G4 landmark-corridor buildings and `662` G5 core living buildings.
- **Deductions (`-24.0 pts`)**: Active G4/G5 living city density is still `2.62%` of total city buildings; outer urban blocks need ground paving, sidewalks, and regional interiors to graduate from G3 to G4/G5.

### [6] Cross-Author Federation Maturity — **`83.0 / 100`**
- **Verified Strengths**: Real multi-architecture adapter suite (`CoordinateAdapter`, `SharedAssetResolver`, `InputAdapter`, `SaveAdapter`, `CityCapabilityRegistry`) informed by read-only cross-engine study; proven `5/5` CLI + live 3D on architecturally distinct Z-up `alt-arch-port-town` (`interiors: false` graceful degradation, `6` shared core assets deduplicated, independent `1.0.0 -> 1.1.0` save migration).
- **Deductions (`-17.0 pts`)**: Still validated only against synthetic test modules (`test-harbor-city`, `alt-arch-port-town`), not yet an independent second human author's live external city repo; portal switching still overlays rather than unloading core bay backdrop.
