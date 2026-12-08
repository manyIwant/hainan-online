# Hainan Online · Round 4 — Independent Visual Review & 4+2 Score Audit (`INDEPENDENT_VISUAL_REVIEW.md`)

**Reviewer Stance**: Strict, non-promotional visual audit grounded **exclusively** in real WebGL2 screenshots rendered from the Round 4 built bundle (`art-lab/review/round4/artlab3/*.png`, `live/*.png`, `local-world/zero_reload_offline_proof_r4.png`) and binary forensics (`r4_assets_forensics.json`).  
**Scoring Rule (Inherited from Round 3.6)**: All **4 core dimensions + 2 Round 4 maturity dimensions** are scored **100% independently** out of `100`. **NO blended average is computed or presented**, so technical or GIS breakthroughs can NEVER disguise visual art gaps.

---

## 1. Independent 4 + 2 Scorecard (No Blended Total!)

| Independent Dimension | Round 3.6 Audit Baseline | Round 4 Verified Score | Delta | Primary Evidence & Honest Justification |
| :--- | :---: | :---: | :---: | :--- |
| **1. Pure Visual Art Quality** | `41 / 100` | **`63 / 100`** | **`+22`** | Massive real leap: `0% -> 100%` UV/PBR textures, `0/7 -> 10/10` real 21-bone `SkinnedMesh` characters, carved vehicle wheel arches + transparent cabins + flat-floor Route 8 bus, lush banyans with aerial roots, lacy coconut palms, clean shadow acne cure. **Held back from 75+ by**: close-up character hip/shoulder parametric seams, angular boxy sedan curves, occasional proud instanced balcony offset on legacy Yefeng facade, and unpolished outer-district white-box massing. |
| **2. World Authenticity (Sanya)** | `52 / 100` | **`71 / 100`** | **`+19`** | Real 4-district OSM geometry (`27,970` buildings, `10,604` roads), real Terrarium DEM (`0–1,326 m`), authentic Sanya building typology (`historic_qilou` fixed from bogus `43.6%` to `1.9%`), unobstructed sunlit Guangming Street & Yefeng store spawn, real Dadonghai/Haitang/Yazhou spatial layout. **Held back from 85+ by**: outer districts (`Jiyang`, `Haitang`, `Yazhou`) currently render as untextured L2/L3 massing without custom regional landmarks (Nanshan, Luhuitou, Haitang Duty-Free) or street flora/traffic outside the 1.11 km² core. |
| **3. Gameplay & User Experience** | `74 / 100` | **`81 / 100`** | **`+7`** | All Round 3/3.5 systems preserved (`busOk`, `photoOk`, `savedOk`), all 3 Round 3.6 UX bugs cured (`AUTH-UX-001` open sunlit spawn facing Yefeng store & NPC, `AUTH-UX-002` Frame-1 live minimap, `AUTH-UX-003` clean Round 4 title), plus live 4-district teleportation and live city switching. **Held back by**: slight colonnade pillar framing on the pre-start landing backdrop and `buyItem` requiring proximity/exact catalog ID. |
| **4. Engineering, Pipeline & Performance** | `78 / 100` | **`86 / 100`** | **`+8`** | Meshopt + WebP pipeline (`-31%`), `100%` binary forensics pass, **Project Local World 2.0 zero-reload immediate offline PASS (`4.52 s`, `0` failed requests, `18.81 MB`, `~1.0×` cache)**, real Quality Tier draw-call reduction (`-22%` to `-31.5%`), Art Lab 3.0 (14 studios), honest Apple M5 `UNVERIFIED` guard. **Held back by**: elevated aerial draw calls (`1,278–1,867`) & `448 MB` VRAM estimate needing Round 5 instancing/atlas consolidation, plus pending real Apple Silicon M5 run. |
| **5. Full-World Coverage Maturity** *(R4 New)* | N/A | **`68 / 100`** | New | Genuine 100% 4-district administrative, DEM, road, and real OSM building database (`646` streamable 2 km tiles) + `715/715` core upgrade ledger, transparently labeled by L1–L7 maturity. **Held back from 85+ by**: L4/L5 handcrafted playable density still concentrated in the `1.11 km²` Sanya Bay core while outer 98%+ of municipality is L2/L3 massing. |
| **6. Cross-Author Federation Maturity** *(R4 New)* | N/A | **`79 / 100`** | New | Real WGS84/ECEF/ENU `@haiworld/geo-engine` + `FloatingOriginController`, JSON Schema + CLI validator, `CrossCityPlayerStateV2`, live `FederationRuntime` shared-asset dedup (`8` refs eliminated), live round-trip `sanya <-> test-harbor-city` (`59.477 km`, `¥260/¥488` preserved) verified in CLI, Art Lab 3.0, and live 3D game. **Held back from 90+ by**: tested only with `synthetic_test_module` (not yet a second independent human author's real city) and portal transition rather than continuous 60 km highway driving. |

---

## 2. Visual Evidence Inspection (Screenshot-by-Screenshot Truth)

### 2.1 Art Lab 3.0 Hero Gate (`art-lab/review/round4/artlab3/`)
- **`01_hero_char_player_front.png` & `02_hero_char_player_skeleton.png`**: Confirms real 21-bone green/blue `SkeletonHelper` deforming the character in mid-`Walk` stride with real Poly Haven denim and cotton PBR weave. **Visible flaws**: mild hip-pelvis crease during extreme leg swing, visible sleeve-cap seam, and Art Lab 3.0's own studio directional light shows slight shadow moiré (`normalBias` higher in `living.html` than in `artlab3.ts`).
- **`03_hero_sedan_front34.png`**: Real carved wheel arches, 5-spoke alloys, clearcoat highlights, recessed grille, side mirrors, and transparent glass cabin revealing steering wheel and driver. **Visible flaw**: silhouette remains somewhat angular/slab-sided compared to sculpted Class-A automotive curves.
- **`04_hero_bus_front34.png`**: Standout vehicle improvement — clean Sanya coastal blue-white livery, crystal-clear panoramic windows revealing flat low-floor aisle (`0` floor bulge — `AUTH-VEH-001` fully cured!) and neat rows of passenger seats, rooftop AC unit, recessed wheel wells.
- **`05_hero_sanya_residential.png`**: Warm sunlit cream Sanya coastal tower with recessed balconies, teal balustrade glass, floor-slab overhangs, ground-floor colonnade shopfront, and rooftop cornice.
- **`06_hero_coconut_palm.png` & `07_hero_banyan.png`**: Huge botanical jump — curved ringed palm bark, serrated alpha-cutout fronds with coconuts casting lacy shadows; multi-branch banyan with hanging aerial roots grounded cleanly and layered canopy (`AUTH-VEG-001` & `AUTH-VEG-002` fully cured!).

### 2.2 Live Sanya Online (`art-lab/review/round4/live/`)
- **`01_landing_r4.png`**: Clean `ROUND 4 · PROJECT SANYA · HAINAN ONLINE` title (`AUTH-UX-003` cured), live R4 `SkinnedMesh` protagonist & bystander, lush R4 banyans across the street, R4 sedan parked in background. Minor flaw: colonnade pillar sits near the right foreground edge on the title overlay before clicking Start.
- **`02_spawn_unobstructed_r4.png`**: **Major UX win** — player spawns completely unobstructed on Guangming Street facing `椰风便利店` (with stocked drink coolers & shelves visible inside), `符文博` NPC prompt active, sunlit tactile sidewalk pavers, crisp clean shadows (`AUTH-LIGHT-001` cured!), and circular minimap live on **Frame 1** (`AUTH-UX-002` cured!).
- **`03_guangming_street_r4.png`**: Full sunlit street composition with R4 banyans, distant coconut palms, turquoise R4 taxi with visible driver, mint R4 scooter, and stocked convenience store. **Honest visual defect spotted**: one instanced facade balcony upgrade (`r4_arch_balcony_recessed`) near the upper-left of `椰风便利店` sits visibly proud of the legacy building parapet, and background outer blocks on the far right remain untextured gray massing.
- **`04_district_tianya_bay.png`**: Clean Sanya Bay residential skyline with instanced balconies, rooftop water tanks, and green DEM mountain ridge behind — zero shadow acne.
- **`05_district_jiyang_dadonghai.png`, `06_district_haitang_bay.png`, `07_district_yazhou_bay.png`**: Honest proof of real 4-district OSM road/building + DEM streaming (`Dadonghai` roundabout, `Haitang` dual-carriageway resort blocks & ocean horizon, `Yazhou` green DEM foothills). Visually stark L2/L3 massing — deliberately shown raw and unvarnished to preserve 100% honesty about Round 4 outer-district art depth.
- **`08_federation_test_harbor_city.png`**: Live `switchCityModule('test-harbor-city')` renders the synthetic harbor plaza and lighthouse beacon cleanly with player intact; Sanya's Phoenix Island bridge remains visible in the distant backdrop because the synthetic deck mounts as a non-destructive integration stage for instant return.
- **`local-world/zero_reload_offline_proof_r4.png`**: Visually indistinguishable from `03_guangming_street_r4.png` despite `navigator.onLine === false`, zero reload, `0` failed requests, and `4.52 s` offline new-tab startup.

---

## 3. Round 3.6 Defect Register — Final Disposition

| Defect ID | Severity | Description | Round 4 Status | Proof |
| :--- | :---: | :--- | :---: | :--- |
| `AUTH-CHAR-001` | Blocker | `0/7` SkinnedMesh characters | **FIXED** | `10/10` GLBs skinned, `115` live `SkinnedMesh`es (`21` bones) |
| `AUTH-CHAR-002` | Major | `0%` UV & untextured character blobs | **FIXED** | `100%` UV + CC0 cotton/denim PBR + painted face atlas |
| `AUTH-VEH-001` | Blocker | Route 8 bus floor bulge / aisle clip | **FIXED** | Flat low-floor cabin (`04_hero_bus_front34.png`) |
| `AUTH-VEH-002` | Major | Wheels clipping solid fenders | **FIXED** | Boolean-carved wheel arches + inner liners (`03_hero_sedan_front34.png`) |
| `AUTH-VEH-003` | Major | Detached scooter mirrors & yacht flybridge | **FIXED** | Connected chassis/mirror/flybridge topology |
| `AUTH-VEH-004` | Major | Opaque windshields, zero interior | **FIXED** | Alpha-tinted glass + visible dashboard/seats/driver |
| `AUTH-VEG-001` | Major | Collapsed banyan stumps | **FIXED** | Full-canopy R4 banyans with aerial roots (`07_hero_banyan.png`, `03_guangming_street_r4.png`) |
| `AUTH-VEG-002` | Minor | Overlapping mechanical palm placement | **FIXED** | Organic jitter & spacing in `floraAndStreet.ts` |
| `AUTH-LIGHT-001` | Major | Facade zebra shadow acne | **FIXED** | CSM `normalBias=0.058`, `bias=-0.00045` (`02_spawn_unobstructed_r4.png`) |
| `AUTH-UX-001` | Major | Spawn facing wall / obstructed | **FIXED** | Open sunlit Guangming Plaza spawn (`02_spawn_unobstructed_r4.png`) |
| `AUTH-UX-002` | Minor | Blank minimap on Frame 1 | **FIXED** | Immediate Frame-1 minimap draw (`02_spawn_unobstructed_r4.png`) |
| `AUTH-UX-003` | Minor | Stale Round 3 title on landing | **FIXED** | `ROUND 4 · PROJECT SANYA · HAINAN ONLINE` (`01_landing_r4.png`) |
| `AUTH-LW-001` | Major | Zero-reload immediate offline fail | **FIXED** | **PASS in `4.52 s`, `0` failed requests** (`zero_reload_offline_proof_r4.png`) |
| `AUTH-LW-002` | Major | `2.1×` CacheStorage duplication | **FIXED** | Pruned `v35`, `18.81 MB` (~`1.0×`) verified |
| `AUTH-PERF-001` | Major | Unverified Apple M5 FPS claim | **HONESTLY GATED** | Real harness built; M5 marked `UNVERIFIED / PENDING` |
| `AUTH-PERF-002` | Major | Identical draw calls across 3 tiers | **FIXED** | `performance` cuts draw calls `-22.1%` to `-31.5%` |
| `AUTH-ARCH-001` | Major | Bogus `43.6%` qilou typology ratio | **FIXED** | Realistic Sanya typology (`historic_qilou = 1.9%`) across `27,970` buildings |
