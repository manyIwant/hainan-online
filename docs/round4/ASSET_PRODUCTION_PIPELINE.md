# Hainan Online · Round 4 — Professional Asset Production Pipeline (`ASSET_PRODUCTION_PIPELINE.md`)

**Branch**: `experiment/round4-project-sanya`  
**Audit Baseline Replaced**: Round 3.6 `ASSET_FORENSICS.md` (`0%` UV coverage, `0%` PBR textures, `0/7` SkinnedMesh characters)  
**Round 4 Verified Output**: `28` LOD0 + `28` LOD1 Meshopt-compressed GLBs (`56` runtime GLBs total), **`100.0%` UV coverage (`261/261` primitives)**, **`100.0%` PBR textured materials (`140/140`)**, **`10/10` real `SkinnedMesh` characters with 8 baked animations each**.

---

## 1. End-to-End 6-Stage Production Pipeline

```
[1. CC0 PBR Acquisition]     Poly Haven API (CC0 1.0) -> 14 material sets (42 maps)
        │                    shared-assets/materials/<id>/{albedo,normal,roughness}.{png,webp}
        ▼
[2. Blender Master Authoring] 4 reproducible Blender 4.0.2 headless pipelines:
        │                     - asset-pipeline/generation/r4_character_pipeline.py
        │                     - asset-pipeline/generation/r4_vehicle_pipeline.py
        │                     - asset-pipeline/generation/r4_arch_and_nature_pipeline.py
        │                     Outputs editable .blend masters in art-source/{characters,vehicles,architecture,nature}/
        ▼
[3. UV + Texture + Skinning]  Every mesh primitive receives explicit UV unwrap + real Image Texture nodes
        │                     (Albedo sRGB, Normal Non-Color, Roughness Non-Color).
        │                     All 10 characters receive 21-bone Blender Armatures + vertex weights + 8 NLA actions.
        ▼
[4. LOD0 / LOD1 Export]       glTF 2.0 binary (.glb) export with KHR_materials_clearcoat / specular / ior /
        │                     emissive_strength preserved; LOD1 decimated cleanly for mid/far draw tiers.
        ▼
[5. Meshopt + WebP Optimize]  asset-pipeline/compression/optimize_r4_glbs.mjs (@gltf-transform/core + meshoptimizer)
        │                     Quantize + EXT_meshopt_compression + EXT_texture_webp (512px) + dedup + prune
        │                     Total 56 GLBs compressed: 15.29 MB -> 10.56 MB (-31.0%)
        ▼
[6. Binary Forensics Gate]    art-lab/review/round4/hero-gate/r4_assets_forensics.json
                              Enforces: UV = 100%, PBR Textures = 100%, Characters Skins = 10/10, Clips = 8/char
```

---

## 2. Asset Inventory & Compression Summary

| Category | Count (LOD0 + LOD1) | Editable `.blend` Master | Runtime Directory | Avg LOD0 Size | UV % | Textured Material % |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: |
| **Characters (`SkinnedMesh`)** | 10 + 10 = 20 | `art-source/characters/r4_characters_master.blend` | `shared-assets/characters/{lod0,lod1}/` | 268.1 KB | 100.0% | 100.0% |
| **Vehicles (Wheel-Arch Industrial)** | 7 + 7 = 14 | `art-source/vehicles/r4_vehicles_master.blend` | `shared-assets/vehicles/{lod0,lod1}/` | 77.3 KB | 100.0% | 100.0% |
| **Sanya Modular Architecture** | 7 + 7 = 14 | `art-source/architecture/r4_architecture_master.blend` | `shared-assets/architecture/{lod0,lod1}/` | 213.7 KB | 100.0% | 100.0% |
| **Tropical Nature (Palm/Banyan/etc.)** | 4 + 4 = 8 | `art-source/nature/r4_nature_master.blend` | `shared-assets/nature/{lod0,lod1}/` | 174.7 KB | 100.0% | 100.0% |
| **Total Round 4 Core Library** | **28 + 28 = 56** | **4 Master `.blend` Files** | **`shared-assets/`** | **10.56 MB total** | **100.0%** | **100.0%** |

---

## 3. Binary Forensics Comparison: Round 3.5 vs Round 4

| Forensic Check | Round 3.5 (`ASSET_FORENSICS.md`) | Round 4 (`r4_assets_forensics.json`) | Delta |
| :--- | :---: | :---: | :--- |
| Primitives with `TEXCOORD_0` (UV) | `0.0%` (`0 / 285`) | **`100.0%`** (`261 / 261`) | **+100.0 pp** |
| Materials with Image Textures | `0.0%` (`0 / 169`) | **`100.0%`** (`140 / 140`) | **+100.0 pp** |
| Characters with `skins[]` + `JOINTS_0` | `0 / 7` (`0%`) | **`10 / 10`** (`100%`) | **Real SkinnedMesh** |
| Baked glTF `AnimationClip`s per Character | `0` | **`8`** (`Idle, Walk, Jog, Sit, Talk, Phone, Driving, Umbrella`) | **Real AnimationMixer** |
| Runtime Mesh/Texture Compression | Uncompressed raw GLB | **`EXT_meshopt_compression` + `EXT_texture_webp` + `KHR_mesh_quantization`** | **-31.0% payload** |
| Material License Provenance | Undocumented procedural | **CC0 1.0 Poly Haven (`PROVENANCE.json`)** | **100% auditable** |

---

## 4. Runtime Loading & Cross-City Deduplication

- **`art-lab/realtime/src/r35AssetLibrary.ts`** registers `meshoptDecoder` (`three/examples/jsm/libs/meshopt_decoder.module.js`) on `GLTFLoader` and maps all character, vehicle, building-kit, and vegetation requests to the Round 4 `/shared-assets/` catalog.
- Characters are instantiated via `SkeletonUtils.clone(gltf.scene)` so every pedestrian and the player receives an independent `THREE.Skeleton` and `THREE.AnimationMixer` while sharing GPU vertex buffers and WebP textures.
- **Tooling Note**: Blender 4.0.2's built-in glTF importer cannot re-import `EXT_meshopt_compression` binaries; therefore, editable authoring always starts from the uncompressed `.blend` masters in `art-source/`, and post-compression visual verification runs in WebGL2 Three.js (`artlab3.html`).

---

## 5. Honest Pipeline Boundaries

- All 28 Round 4 assets are generated via reproducible Blender Python scripts using real CC0 PBR textures, real armatures, and real boolean/bevel/subdivision topology. While this eliminates the Round 3.5 primitive-placeholder and 0%-texture failures completely, scripted parametric geometry still exhibits minor close-up topology seams (e.g., character shoulder-sleeve and hip-pelvis crease during extreme walk stride, and flatter automotive side panels compared to hand-sculpted ZBrush/Alias NURBS hero models). Future rounds can drop hand-sculpted `.glb` replacements directly into `shared-assets/` without changing runtime code or `city-manifest.json` IDs.
