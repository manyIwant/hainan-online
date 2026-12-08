# HAINAN ONLINE · ROUND 3.5 — Asset Provenance & License Registry

**Branch**: `experiment/round35-substance`  
**Audit Date**: 2026-12-08  
**Policy**: 100% original project assets + verified CC0 / Open-Data sources only. Zero copyrighted third-party game models, textures, characters, UI, or proprietary code copied.

---

## 1. Original Round 3.5 Blender 4.0.2 Master Assets (38 Runtime Assets / 5 Editable `.blend` Masters)

All 38 Round 3.5 high-craft 3D assets were authored directly in Blender 4.0.2 via reproducible Python `bmesh` + Subdivision/Bevel scripts inside `asset-pipeline/generation/`, stored as editable `.blend` masters in `art-source/`, and exported to Meshopt LOD0/LOD1 GLBs in `world-pack/runtime-assets/glb/`.

| Category | Editable `.blend` Master | Asset Count | Author / Provenance | License |
|---|---|---:|---|---|
| **Characters (15-Pivot Articulated)** | `art-source/characters/r35_characters_master.blend` | 7 | Original Hainan Online (`build_characters_r35.py`) | Project Original (MIT / Repo License) |
| **Vehicles & Route 8 Bus** | `art-source/vehicles/r35_vehicles_master.blend` | 7 | Original Hainan Online (`build_vehicles_r35.py`) | Project Original (MIT / Repo License) |
| **Nanyang Qilou Architecture Kit** | `art-source/architecture/r35_arch_kit_master.blend` | 6 | Original Hainan Online (`build_arch_and_interiors_r35.py`) | Project Original (MIT / Repo License) |
| **Walk-In G4 Interior Hero Props** | `art-source/interiors/r35_interiors_master.blend` | 10 | Original Hainan Online (`build_arch_and_interiors_r35.py`) | Project Original (MIT / Repo License) |
| **Tropical Nature & Street Furniture** | `art-source/vegetation/r35_nature_street_master.blend` | 8 | Original Hainan Online (`build_nature_and_street_r35.py`) | Project Original (MIT / Repo License) |

---

## 2. Inherited PBR Texture Packs (Converted to 1024px WebP in `world-pack/`)

Legacy read-only PBR JPGs in `assets/textures/` were NOT modified; instead, `asset-pipeline/packaging/build_world_pack.py` converted them read-only into `world-pack/runtime-assets/textures/*.webp` (saving **11.75 MB**, `-68.5%`).

| Material Pack | Source | License | Original JPG Size | Packed WebP Size |
|---|---|---|---:|---:|
| `asphalt_road`, `boardwalk_wood`, `coastal_rock`, `coastal_sand`, `oldtown_tile`, `palm_bark`, `tropical_grass`, `tropical_plaster`, `weathered_concrete` (9 sets × 3 maps = 27 files) | AmbientCG / Poly Haven (inherited from Round 1/2 `PROVENANCE.json`) | **CC0 1.0 Public Domain** | 17.15 MB | 5.41 MB |
| Shared Round 2 Atlases (`shared_webp/`, signage, storefronts, foliage alpha cards — 25 WebP files) | Original Hainan Online Round 2 generators | Project Original | — | 1.98 MB |

---

## 3. Geographic & Environmental Open Data (Inherited Read-Only)

| Dataset | Source | License | Usage |
|---|---|---|---|
| Sanya Bay / Guangming St / Jiefang Rd Building Footprints & Road Network | OpenStreetMap Contributors / Overture Maps | **ODbL 1.0 / CDLA-Permissive-2.0** | Real city layout, lanes, 1.11 km² expansion chunks |
| Sanya Coastal Elevation Model | Copernicus DEM (ESA) | **Copernicus Open License** | Real terrain heightfield & coast SDF |

---

## 4. Reference Study Boundary (`Nanning-Online-Study-Complete.zip`)

- `hainan-online-research/Nanning-Online-Study-Complete.zip` was inspected strictly as a **read-only architectural engineering study** (packing strategy, WebP texture discipline, Meshopt + LOD pairing, Cache API + IndexedDB LRU patterns).
- **Zero code, zero 3D models, zero textures, zero JSON city tiles, and zero audio files** from that archive were copied into `hainan-online`.

---

## 5. Runtime Dependencies & Tooling

- **Three.js 0.170.0** (MIT), **meshoptimizer / MeshoptDecoder** (MIT), **gltf-transform 4.5.1** (MIT), **Vite 5.4** (MIT), **Blender 4.0.2** (GPL-2.0+ tool — outputs are original project assets).
