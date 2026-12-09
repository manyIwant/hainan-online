# HAINAN ONLINE · ROUND 5 — Asset & Data License Provenance (`ASSET_LICENSES.md`)

**Compliance Rule**: Every external dataset, texture, model, and runtime dependency shipped in `experiment/round5-real-sanya` carries a verified permissive or open-data license. Non-commercial (`CC BY-NC`) datasets and private study archives are **strictly excluded** from runtime packages.

---

## 1. Active Runtime Assets & Geographic Datasets

| Category | Asset / Dataset | Upstream Source | Verified License | Runtime Location |
| :--- | :--- | :--- | :--- | :--- |
| **GIS Buildings & Roads** | OpenStreetMap Hainan Extract | `download.openstreetmap.fr/extracts/asia/china/hainan-latest.osm.pbf` | **`ODbL-1.0`** (Attribution: © OpenStreetMap contributors) | `cities/sanya/gis/r5/` |
| **GIS Buildings (Multi-Source Supplement)** | Overture Maps `2026-11-18.0` / East Asia Vector Buildings (`doi:10.5281/zenodo.8174931`, Shi et al., 2023-07-22) | `s3://overturemaps-us-west-2/release/2026-11-18.0/theme=buildings/type=building/*` & `zenodo.org/api/records/8174931` | **`CC-BY-4.0`** (verified live via Zenodo API `license.id: "cc-by-4.0"`, open access) | `cities/sanya/gis/r5/tiles/` |
| **Terrain Elevation (DEM)** | AWS / Mapzen Terrarium z=12 (`77` tiles; `SRTM 30m` + `GMTED`) | `s3.amazonaws.com/elevation-tiles-prod/terrarium/12/{x}/{y}.png` | **Public Domain / AWS Open Data** | `cities/sanya/terrain/r5/` |
| **PBR Textures** | 14 Poly Haven PBR Material Sets (`42` maps) | Poly Haven Public API | **`CC0 1.0 Universal`** (`shared-assets/materials/PROVENANCE.json`) | `shared-assets/materials/` |
| **Facade PBR Trim Sheets** | 6 Round 5 Architectural Atlases (`24` WebP maps) | Original procedural composite over CC0 1.0 Poly Haven maps | **`CC0 1.0` / Original Project** | `shared-assets/architecture/facade-atlases/` |
| **3D Models (Characters, Vehicles, Arch, Nature, 11 Landmarks)** | Original Blender 4.0.2 scripts & `.blend` masters | Authored inside `asset-pipeline/generation/` | **Original Project (`MIT` / open)** | `shared-assets/`, `cities/sanya/landmarks/`, `art-source/` |
| **Runtime Libraries** | Three.js, Vite, `meshoptimizer`, `@gltf-transform/core`, DuckDB, Shapely | npm / PyPI | **`MIT` / `BSD-3-Clause`** | `art-lab/realtime/package.json` |

---

## 2. Explicitly Audited & EXCLUDED Sources (Zero Runtime Inclusion)

| Source | Reason for Exclusion | Verification Date |
| :--- | :--- | :---: |
| **GlobalBuildingAtlas (`GBA.Height` / `GBA.LoD1`)** | Licensed **`CC BY-NC 4.0`** (Non-Commercial restriction incompatible with open/commercial game distribution) | 2026-12-08 |
| **Microsoft Global ML Building Footprints (`ODbL-1.0`)** | Confirmed **`0`** tiles over Mainland China / Sanya quadkeys (`132211212, 132211213, 132211302`) | 2026-12-08 |
| **Private Nanning Study Archive (`hainan-online-research/Nanning-Online-Study-Complete.zip`)** | Private technical study archive (`README.md`: *"Do not publicly redistribute"*). Inspected strictly read-only in memory to inform generic HAIWORLD SDK adapter interfaces; **0 bytes of code or assets copied or redistributed**. | 2026-12-08 |
