# HAINAN ONLINE · ROUND 5 — Multi-Source Building Fusion Report (`BUILDING_FUSION_REPORT.md`)

**Pipeline**: `city-forge/r5_phase1_gis_fusion_and_dem.py`  
**Visual Side-by-Side Comparison**: `art-lab/review/round5/maps/r5_building_fusion_comparison_map.png`  
**Audit Output**: `cities/sanya/buildings/r5/r5_gis_fusion_audit.json`

---

## 1. Fusion Architecture & Conflict Resolution Rules

To prevent naive concatenation or double-counting, our DuckDB + Python fusion pipeline enforces a strict 5-stage conflation workflow:
1. **Strict Administrative Boundary Filter (`ST_Within`)**: Every candidate building centroid is tested against the 4 official OSM district polygons (`osm_r5401287`, `osm_r5401297`, `osm_r5401262`, `osm_r5401301`). **`28,046`** neighboring-county buildings are cleanly rejected.
2. **Source Authority Precedence**: `OpenStreetMap (ODbL-1.0, confidence = 0.95)` > `Overture Maps 2026-11-18.0 / Zenodo 8174931 (CC-BY-4.0, confidence = 0.78)`.
3. **Spatial Grid-Indexed Deduplication (`0.001° ≈ 110 m` cells)**: Every Zenodo 8174931 footprint is tested against overlapping OSM footprints. Whenever bounding-box `IoU >= 0.20` OR containment ratio `>= 0.45`, the Zenodo duplicate is dropped in favor of the higher-authority OSM record (preserving OSM `name`, `num_floors`, `height`, `building`, `amenity`, `tourism` tags). **`1,371`** residual overlaps were removed cleanly on top of Overture's upstream conflation.
4. **Terrain Elevation & Slope Foundation Skirt**: Every surviving building samples the `77`-tile z=12 SRTM DEM at its center and all 4 footprint corners, recording `ground_y` (highest corner so no uphill wall is buried) and `foundation_skirt_m = min(18.0, max(0.6, max_corner - min_corner + 0.8))` (average **`2.17 m`**) so downhill corners never float!
5. **Compact Runtime Tile Packing**: All **`131,354`** fused buildings are packed into **`498`** 2 km × 2 km tiles (`cities/sanya/gis/r5/tiles/*.json`) totaling just **`8.17 MB`** (`~65 bytes/building` including road ribbons!).

---

## 2. District-by-District Fusion Ledger

| District | OSM Only (`ODbL-1.0`) | Zenodo 8174931 Added (`CC-BY-4.0`) | Round 5 Total Fused | Gain vs OSM-Only |
| :--- | :---: | :---: | :---: | :---: |
| **天涯区 (Tianya)** | `7,906` | `+36,300` | **`44,206`** | `5.6×` |
| **吉阳区 (Jiyang)** | `14,388` | `+27,652` | **`42,040`** | `2.9×` |
| **崖州区 (Yazhou)** | `472` | **`+24,313`** | **`24,785`** | **`52.5×`** |
| **海棠区 (Haitang)** | `3,276` | `+17,047` | **`20,323`** | `6.2×` |
| **Total Sanya Municipality** | **`26,042`** | **`+105,312`** | **`131,354`** | **`5.04×`** |

*Excluded neighbor-county buildings: `28,046` | Spatial overlap duplicates dropped: `1,371`.*

---

## 3. Provenance & Reproducibility

Every building tuple inside `cities/sanya/gis/r5/tiles/*.json` carries an explicit source code (`1 = OpenStreetMap`, `2 = Zenodo 8174931 CC-BY-4.0`) and confidence percentage (`95` vs `78`), enabling Art Lab 4.0 and future Round 6 updates to audit, replace, or refine individual footprints deterministically.
