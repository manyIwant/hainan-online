# HAINAN ONLINE · ROUND 5 — GIS Data & Administrative Boundary Audit (`GIS_DATA_AUDIT.md`)

**Generator**: `city-forge/r5_phase1_gis_fusion_and_dem.py`  
**Audit Telemetry**: `cities/sanya/buildings/r5/r5_gis_fusion_audit.json`  
**Visual Evidence**: `art-lab/review/round5/maps/r5_full_sanya_coverage_map.png`

---

## 1. Official Four-District Administrative Boundary Audit (Fixing Round 4 BBox Leakage)

In Round 4, features were extracted using a rectangular bounding box `(108.90°E..109.85°E, 18.12°N..18.65°N)` and unassigned border polygons fell back to nearest-district assignment. Round 5 replaced that with **strict Shapely / DuckDB `ST_Within` clipping** against the 4 official OpenStreetMap administrative relation polygons (`cities/sanya/gis/sanya_districts_wgs84.json`):

| District | Official OSM Relation | Verified Area (km²) | WGS84 Bounding Box (`minLon, minLat, maxLon, maxLat`) | OSM Buildings (Inside) | Fused Buildings (Inside) | Real OSM Roads (Inside) |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| **吉阳区 (Jiyang)** | `osm_r5401287` | `553.66` | `109.4420, 18.1438, 109.7572, 18.4026` | `14,388` | **`42,040`** | `2,958` |
| **天涯区 (Tianya)** | `osm_r5401297` | `1,110.68` | `109.1802, 18.1936, 109.5350, 18.6251` | `7,906` | **`44,206`** | `3,550` |
| **海棠区 (Haitang)** | `osm_r5401262` | `327.06` | `109.6462, 18.2405, 109.8069, 18.5292` | `3,276` | **`20,323`** | `1,252` |
| **崖州区 (Yazhou)** | `osm_r5401301` | `479.46` | `108.9282, 18.2616, 109.2696, 18.4676` | `472` | **`24,785`** | `728` |
| **Official Sanya Union** | **4 Official Polygons** | **`2,470.86`** *(incl. territorial coastal waters)* | **`108.9282, 18.1438, 109.8069, 18.6251`** | **`26,042`** | **`131,354`** | **`8,488`** |

### Neighbor-County Contamination Strictly Removed
- **Overture / OSM buildings outside official Sanya polygons (Ledong, Baoting, Lingshui)**: **`28,046` buildings clipped out** (`0` neighbor leakage in Round 5 runtime!).
- **OSM roads outside official Sanya polygons**: **`2,116` road segments clipped out** (`10,604` bbox -> `8,488` strictly inside Sanya!).

---

## 2. Candidate Building Data Source Verification & License Matrix

Every candidate source listed in Section 3.2 was live-queried and license-audited on `2026-12-08`:

| Candidate Dataset | Live Verification Endpoint | Verified License | Sanya Coverage Found | Runtime Status |
| :--- | :--- | :--- | :---: | :---: |
| **OpenStreetMap Hainan Extract** | `download.openstreetmap.fr/.../hainan-latest.osm.pbf` | `ODbL-1.0` | `26,042` buildings, `8,488` roads, `11,604` with measured levels/height | **ACTIVE (Primary Authority)** |
| **Overture Maps `2026-11-18.0` / East Asia Buildings (`doi:10.5281/zenodo.8174931`, Shi et al. 2023)** | `s3://overturemaps-us-west-2/release/2026-11-18.0/theme=buildings/type=building/*` + `zenodo.org/api/records/8174931` | **`CC-BY-4.0`** (`access_right: open`, Overture `ODbL`/`CDLA` compatible) | `106,683` inside Sanya (`105,312` added after IoU dedup) | **ACTIVE (Verified Permissive)** |
| **Microsoft Global ML Building Footprints** | `minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv` (Sanya z=9 quadkeys `132211212, 132211213, 132211302`) | `ODbL-1.0` | **`0` tiles** (Mainland China excluded) | **VERIFIED ZERO COVERAGE** |
| **GlobalBuildingAtlas (`GBA.Height` / `GBA.LoD1`)** | Published metadata audit | **`CC BY-NC 4.0`** (Non-Commercial) | Research-only | **STRICTLY EXCLUDED FROM RUNTIME** |
| **AWS/Mapzen Terrarium z=12 (`SRTM 30m` + `GMTED`)** | `s3.amazonaws.com/elevation-tiles-prod/terrarium/12/{x}/{y}.png` (`77` tiles) | Open Data (`SRTM Public Domain`) | `100%` of Sanya (`1792×2816` native z=12 mosaic) | **ACTIVE (Tier 1 & Tier 2 DEM)** |
