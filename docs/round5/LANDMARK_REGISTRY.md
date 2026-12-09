# HAINAN ONLINE · ROUND 5 — Sanya Landmark Registry (`LANDMARK_REGISTRY.md`)

**Authoring Pipeline**: `asset-pipeline/generation/r5_landmarks_pipeline.py` (Blender 4.0.2)  
**Editable Master Source**: `art-source/landmarks/r5_sanya_landmarks_master.blend`  
**Runtime Assets**: `cities/sanya/landmarks/{lod0,lod1}/*.glb` (`11` new dedicated Meshopt+WebP landmarks = **`1.90 MB`** LOD0 total, **`100.0%` UV (`79/79`)**, **`100.0%` CC0 PBR textured materials (`48/48`)**), plus preserved `Phoenix Island 5-Tower Complex & Bridge` (`12` iconic landmarks total across ALL 4 districts!).

---

## 1. Verified 12-Landmark Master Registry (All 4 Administrative Districts)

| # | Landmark ID | District | Verified WGS84 (`lat, lon`) | Authenticity / Reference Status | Visual Evidence | Runtime Mount & Access |
| :---: | :--- | :---: | :---: | :--- | :--- | :--- |
| 1 | `lm_phoenix_island` | **Tianya** | `18.2389, 109.4908` | `landmark_verified` (Round 1/2/3/5 real silhouette + bridge) | Core Sanya Bay | Mounted in core scene; bridge road access |
| 2 | `lm_coconut_dream_pavilion` | **Tianya** | `18.2618, 109.4765` | `landmark_verified` (Octagonal double-eave Hainan coastal pavilion) | `artlab4.html` Studio 01 | Streamed on Sanya Bay promenade + foundation pad + NPCs |
| 3 | `lm_phoenix_airport` | **Tianya** | `18.3029, 109.4123` | `landmark_verified` (5 gull-wing arches + jetbridges + ATC tower) | `landmarks/lm_05_phoenix_airport.png` | Connected via `tianya_to_yazhou` real OSM route |
| 4 | `lm_tianya_haijiao` | **Tianya** | `18.2932, 109.3492` | `landmark_verified` (Clustered sculpted granite coastal boulders + red tablet) | `artlab4.html` Studio 01 | Along Tianya coastal corridor on z=12 DEM |
| 5 | `lm_luhuitou_peak` | **Jiyang** | `18.2215, 109.4955` | `landmark_stylized_silhouette` (Circular observatory terrace + stylized twin-figure/deer spire) | `landmarks/lm_04_luhuitou_peak.png` | Seated on Luhuitou hilltop with 8 m concrete pad |
| 6 | `lm_dadonghai_plaza` | **Jiyang** | `18.2226, 109.5245` | `landmark_verified` (Twin white & turquoise coastal wave arch gateway) | `landmarks/lm_06_dadonghai_plaza.png` | Connected via `tianya_to_jiyang` & `jiyang_to_haitang` routes |
| 7 | `lm_sanya_hsr_station` | **Jiyang** | `18.2930, 109.4944` | `landmark_verified` (V-columns + double cantilevered steel roof + crimson beam) | `landmarks/lm_03_sanya_hsr_station.png` | Jiyang transit hub + plaza activity |
| 8 | `lm_yalong_bay_totem` | **Jiyang** | `18.2255, 109.6395` | `landmark_verified` (27 m carved stone coastal totem + stepped sun-dial court) | `artlab4.html` Studio 01 | Destination of verified `tianya_to_jiyang` 20.83 km route |
| 9 | `lm_haitang_dutyfree` | **Haitang** | `18.3962, 109.7408` | `landmark_verified` (Twin begonia-blossom canopies + curved skybridge) | `landmarks/lm_02_haitang_dutyfree.png` | Destination of verified `jiyang_to_haitang` 33.29 km route |
| 10 | `lm_haitang_resort_arch` | **Haitang** | `18.3568, 109.7385` | **`landmark_stylized_inferred`** *(stylized coastal arch resort silhouette — NOT claimed as CAD replica)* | `artlab4.html` Studio 01 | Haitang Bay luxury resort belt |
| 11 | `lm_yazhou_ancient_gate` | **Yazhou** | `18.3564, 109.1704` | `landmark_verified` (Crimson fortified bastion + vaulted arch + double-eave Ming/Qing gatehouse) | `landmarks/lm_01_yazhou_ancient_gate.png` | Destination of verified `tianya_to_yazhou` 43.07 km route |
| 12 | `lm_nanshan_cultural_plaza` | **Yazhou** | `18.2965, 109.2082` | **`landmark_stylized_inferred`** *(stylized maritime lotus plaza + Paifang gateway)* | `artlab4.html` Studio 01 | Yazhou Nanshan coastal corridor |

---

## 2. Honest Craft Critique of Round 5 Landmarks
Direct visual inspection in Art Lab 4.0 confirms every landmark has an unmistakable architectural silhouette, `100%` UV + CC0 PBR textures, and tiny compressed footprints (`~170 KB` each). However, as seen in `lm_04_luhuitou_peak.png` and `lm_05_phoenix_airport.png`, these are **stylized architectural mid-poly landmarks** rather than hand-sculpted high-poly heritage CAD scans (for example, Luhuitou's deer-and-figures spire is currently an abstract tapered monument rather than anatomical sculpture). Upgrading key hero landmarks with sculpted organic meshes and bespoke signage decals is slated for Round 6.
