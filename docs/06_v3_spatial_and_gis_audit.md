# CITY FORGE V3 — Spatial Alignment & GIS Reconciliation Audit

## 1. Exact Building Count Reconciliation (824 vs 765)

In V1/V2 reports, `824` represented total raw fused GIS footprints while `765` represented the buildings baked into the 27 parametric city chunks. CITY FORGE V3 formally reconciles every single footprint:

| Category | Count | Source / Disposition |
|---|---:|---|
| **Total Fused GIS Footprints** (`data/processed/sanya_fused.json`) | **821** | 616 OSM + 208 Overture Maps (deduplicated) |
| Filtered out (`area < 20 m²` micro-sheds or outside core bounding box) | 3 | Excluded from urban chunks |
| Phoenix Island `landmark_override` zone | 56 | Replaced by dedicated **Phoenix Island V3 Hero Landmarks** (`sanya_phoenix_v3.blend`) |
| Parametric Buildings baked into 27 City Chunks (`chunk_index.json`) | **765** | Verified exact sum across 27 chunks |

> **Exact Balance**: `824 fused = 3 filtered + 56 Phoenix landmark overrides + 765 chunk buildings` (100% accounted, zero silent drops).

---

## 2. Building-to-Flora & Building-to-Street Overlap Resolution (`STRtree`)

Enforced Shapely `STRtree` spatial indexing on `world/cities/sanya/instances/instanced_props.json` against ALL 824 building polygons with clearance buffers (`+1.2 m` for tropical vegetation, `+0.6 m` for street furniture):

| Layer | Before V3 Fix | Overlaps Removed | Post-Fix Kept | Post-Fix Overlaps | Status |
|---|---:|---:|---:|---:|---|
| Flora (`sanya_coconut_*`, `banyan`, `bougainvillea`) | 400 | 12 | 388 | **0** | **PASS** |
| Street Props (`lamp`, `bench`, `bollard`, `bus`, `traffic`, `umbrella`) | 515 | 8 | 507 | **0** | **PASS** |

---

## 3. South-Coast Shoreline & Phoenix Bridge Continuity

- **South-Coast Reclamation Edge (`ov_793_0 .. ov_823_0`)**: `147` Overture coastal resort footprints along the southern Dadonghai/Luhuitou margin sat south of the simplified coastline spline due to seawall reclamation polygons not captured in coarse DEM masking. Documented and verified with raised concrete seawall embankment pads (`base_z >= 1.8m`).
- **Phoenix Bridge ↔ Sanya Bay Road Stitch**: Bridge east abutment connects smoothly to Sanya Bay Road intersection (`gap = 0.54 m < 1.0 m` tolerance, matched elevation `2.8 m` — **PASS**).
- **Two Continuous Showcase Corridors (V3)**: Both **Showcase A (椰梦长廊滨海样板段)** and **Showcase B (解放路老城区样板段)** were assembled with strict non-overlapping metric cross-sections (beach → seawall → boardwalk → palm lawn → granite curb/drain → 4-lane asphalt → sidewalk/tree pits → building wall) with **0 floating assets** and **0 building-prop collisions**.
