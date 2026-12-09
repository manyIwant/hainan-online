# HAINAN ONLINE · ROUND 5 — Traceable Defect Register (`DEFECT_REGISTER.md`)

All defects are pinned to concrete geographic coordinates / asset IDs, visual evidence paths, and current branch `experiment/round5-real-sanya` (synced live in Art Lab 4.0 Studio 08 Defect Atlas).

---

## 1. Defects Resolved in Round 5

| Defect ID | Target / GPS / Asset | Original Problem | Round 5 Fix & Proof | Status |
| :--- | :--- | :--- | :--- | :---: |
| **`R5-GIS-001`** | Sanya border (`108.90..109.85°E`) | Round 4 bbox leaked `28,046` neighbor-county buildings & `2,116` roads | Strict `ST_Within` clipping against 4 official OSM district polygons (`GIS_DATA_AUDIT.md`) | **FIXED** |
| **`R5-GIS-002`** | Yazhou District (`18.356N, 109.170E`) | OSM only contained `472` buildings in Yazhou | Fused verified `CC-BY-4.0` Overture `2026-11-18.0` / Zenodo `8174931` -> **`24,785`** buildings (`52.5×` gain; `r5_building_fusion_comparison_map.png`) | **FIXED** |
| **`R5-ARCH-001`** | Outer 4 districts (`131,354` bldgs) | Round 4 outer tiles rendered flat untextured white boxes | Built 6 × 1024px CC0-derived PBR facade trim-sheet atlases + terracotta roofs + parapet/balcony trim (`contact_sheet_*_16.png`, `offline_yazhou_proof.png`) | **FIXED** |
| **`R5-DEM-001`** | Full-Sanya terrain | Round 4 `256×192` z=10 DEM (`~370 m`) caused coarse hills | Upgraded to 77-tile z=12 (`SRTM 30m`) macro `512×384` + 4 urban corridor DEMs + per-building slope foundation skirts (`avg 2.17 m`) | **FIXED** |
| **`R5-LIGHT-LAB`** | Art Lab 3.0 studio light | Shadow acne moiré on character shirts & car hoods | Raised `sun.shadow.normalBias = 0.055`, `bias = -0.0004` in `artlab4.ts` (`r5_sedan_aerodynamic.png`) | **FIXED** |
| **`R5-FED-001`** | `packages/haiworld-sdk/` | Round 4 only tested homogeneous Sanya-like `test-harbor-city` | Implemented `adapters.ts` (`CoordinateAdapter`, `SaveAdapter`, `CityCapabilityRegistry`) + Z-up `alt-arch-port-town` (`5/5` CLI + live 3D `63.106 km` switch) | **FIXED** |

---

## 2. Open Defects Discovered in Round 5 (Honest Carry-Forward to Round 6)

| Defect ID | Severity | Location / Asset | Visual Evidence | Root Cause & Round 6 Remediation |
| :--- | :---: | :--- | :--- | :--- |
| **`R5-OPEN-CHAR-01`** | Major | `r4_char_player.glb` hip/waist | `assets/r5_char_player_smooth.png` | Separate trousers cylinder top rim pokes slightly through shirt hem at peak `Walk` leg raise; weld torso-to-pelvis into one continuous cloth manifold or import CC0 sculpted humanoid base |
| **`R5-OPEN-VEH-01`** | Minor | `r4_sedan.glb` front headlight | `assets/r5_sedan_aerodynamic.png` | Recessed headlight mesh clips sloped nose corner after 14-station aerodynamic curve upgrade; offset headlight `Y` by `-0.04 m` to follow curved nose |
| **`R5-OPEN-ARCH-02`** | Minor | Guangming St `[162, -460]` (`椰风便利店`) | `buildings/r5_guangming_core_balcony_fixed.png` | Legacy `heroUpgrades.ts` `r35_qilou_balcony` sits slightly proud of shopfront parapet; adjust `heroUpgrades.ts` Z-offset by `-0.45 m` |
| **`R5-OPEN-ROAD-01`** | Major | Curved outer intersections (`Jiyang -> Haitang`) | `roads/route_jiyang_to_haitang_midpoint.png` | Axis-aligned building bounding boxes (`bw × bd`) can overhang adjacent curved road shoulders, and road segments sit flat (`rotX=0`) on hills; store true oriented OBB yaw + pitch road boxes along slope normal |
| **`R5-OPEN-DEM-02`** | Major | Steep mountain peaks (`Tianya #04 @ 417.5 m`, `Yazhou #07 @ 294.4 m`) & coastal slope (`Yazhou #11`) | `samples64/contact_sheet_{tianya,yazhou}_16.png` | Tier-2 corridor DEM bilinear lookup can differ by `1–3 m` from coarser Tier-1 macro terrain mesh triangles on steep slopes; render Tier-2 corridor terrain meshes directly or snap camera/building heights to rendered mesh raycast |
| **`R5-OPEN-GROUND-01`** | Major | Ordinary uncurated outer tiles (G3) | `samples64/contact_sheet_{jiyang,haitang,yazhou}_16.png` | Ground between outer buildings is smooth vertex-colored DEM lacking tiled grass/earth/paver PBR textures, and outer roadside trees use simplified `DodecahedronGeometry` crowns |
| **`R5-OPEN-PERF-01`** | Major | Jiyang urban transition (`jiyang_to_haitang`) | `roads/r5_continuous_route_audit.json` | Transient `1,959` draw-call spike & `546–584 MB` GPU VRAM estimate; merge instanced pools & move facade atlases to KTX2 |
| **`R5-OPEN-HW-M5`** | Pending | Physical Apple Silicon M5 | `PERFORMANCE_REPORT.md` | Physical desktop 60 FPS & real-time 30 FPS 5-min gameplay capture remain **`UNVERIFIED / PENDING`** due to cloud SwiftShader VM |
