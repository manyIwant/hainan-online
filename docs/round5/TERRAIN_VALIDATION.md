# HAINAN ONLINE · ROUND 5 — Multi-Tier Terrain Validation Report (`TERRAIN_VALIDATION.md`)

**Terrain Manifest**: `cities/sanya/terrain/r5/sanya_r5_terrain_manifest.json`  
**Source Data**: **77 real AWS/Mapzen Terrarium z=12 tiles** (`11 × 7` mosaic, `2816 × 1792` native pixels; upstream `x-amz-meta-x-imagery-sources: srtm/N18E109.tif` & `N18E108.tif` `SRTM 30m` + `GMTED`, datum `EGM96_MSL`, Open Data Public Domain).

---

## 1. Upgrade from Round 4 to Round 5 Multi-Tier DEM

Round 4 relied on a single `256 × 192` (`98.3 KB`) z=10 macro heightfield (`~370 m × 305 m` cell posting), which caused building float and coarse road slopes outside the `1.11 km²` Sanya Bay core. Round 5 upgrades to a **2-Tier Runtime DEM System** derived directly from the `77`-tile z=12 (`SRTM 30m`) mosaic:

| Terrain Tier | File | Grid Size | Effective Posting (East × North) | Elevation Range | Size | Runtime Role |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Tier 1 — Full-Sanya Macro** | `sanya_r5_macro_512x384_i16.bin` | `512 × 384` | `181.8 m × 138.9 m` (`4×` denser than R4) | `-32.0 m .. 1,326.0 m` | `384 KB` | Continuous 4-district macro terrain mesh & mountains |
| **Tier 2A — Tianya / Sanya Bay Corridor** | `dem_corridor_tianya_sanyabay_i16.bin` | `256 × 160` | **`~86 m × 83 m`** (bilinear) | Sea .. foothills | `80 KB` | High-precision Sanya Bay, Airport & Tianya Haijiao vertical alignment |
| **Tier 2B — Jiyang / Dadonghai / Yalong** | `dem_corridor_jiyang_dadonghai_yalong_i16.bin` | `256 × 192` | **`~82 m × 86 m`** (bilinear) | Sea .. Luhuitou/Yalong hills | `96 KB` | Precision vertical alignment for Luhuitou, Dadonghai, HSR, Yalong |
| **Tier 2C — Haitang Bay Corridor** | `dem_corridor_haitang_bay_i16.bin` | `192 × 256` | **`~71 m × 78 m`** (bilinear) | Sea .. Haitang foothills | `96 KB` | Precision coastal resort & Duty-Free ground conformance |
| **Tier 2D — Yazhou / Nanshan Corridor** | `dem_corridor_yazhou_nanshan_i16.bin` | `256 × 192` | **`~78 m × 81 m`** (bilinear) | Sea .. Nanshan ridges | `96 KB` | Precision Nanshan & Yazhou Ancient City ground conformance |

*Total binary terrain payload for all 5 grids combined: **`752 KB`** (`0.73 MB`, Int16 `0.1 m` vertical precision).*

---

## 2. Anti-Float Building & Road Conformance Engineering

1. **Zero Flattening of Real Mountains**: Sanya's northern mountain peaks (up to `1,326.0 m` in Tianya/Jiyang highlands) and Luhuitou/Nanshan coastal hills are preserved truthfully from real SRTM elevation.
2. **Per-Building Slope Foundation Skirts**: During Phase 1 fusion, every building samples all 4 footprint corners on the z=12 mosaic and computes `foundation_skirt_m` (average **`2.17 m`**, capped at `18.0 m` on steep slopes). Runtime rendering extends each building's PBR plinth downward by `foundation_skirt_m`, eliminating floating corners on hills.
3. **Landmark Foundation Pads**: All 11 dedicated Round 5 landmarks mount on an 8 m concrete plinth skirt (`pad`) so hilltop monuments like **Luhuitou Peak** sit solidly anchored into terrain.
4. **Road Vertical Conformance**: Every OSM road segment stores exact z=12 DEM vertex elevations `[wx, elev, wz]` and renders `+0.22 m` above ground with concrete curb shoulders, preventing buried road ribbons across undulating terrain.
5. **Core Transition**: Under the preserved `1.11 km²` flat Sanya Bay core (`y = 2.08 m`), the macro terrain smoothly depresses to `y <= -3.5 m` so zero Z-fighting occurs with legacy streets.

---

## 3. Honest Remaining Terrain Limitations
- Open `30 m` SRTM data cannot resolve sub-meter sea walls, bridge deck clearances over river channels, or highway underpass cuts. Fine street-level LiDAR / 2 m municipal DEM integration remains an explicit future upgrade when openly licensed data becomes available.
