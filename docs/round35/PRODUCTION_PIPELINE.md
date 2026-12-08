# HAINAN ONLINE · ROUND 3.5 — Asset Production & Packaging Pipeline

## 1. End-to-End Architecture

Round 3.5 replaces prototype inline Three.js primitive assembly with a repeatable, source-controlled **Blender 4.0.2 -> gltf-transform Meshopt LOD -> Project Local World SHA-256 Pack -> Runtime / Art Lab 2.0** production pipeline:

```text
asset-pipeline/generation/*.py (Blender 4.0.2 Python + bmesh + Subsurf/Bevel)
   ├──> art-source/<category>/*.blend          (Editable master Blender scene files)
   └──> art-source/<category>/raw_glb/*.glb    (Uncompressed inspection GLBs)
            │
            ▼
asset-pipeline/packaging/build_world_pack.py   (gltf-transform 4.5.1 + Pillow WebP)
   ├──> world-pack/runtime-assets/glb/lod0/*.glb   (Meshopt compressed, pivots preserved)
   ├──> world-pack/runtime-assets/glb/lod1/*.glb   (Simplified + Meshopt compressed)
   ├──> world-pack/runtime-assets/textures/*.webp  (1024px WebP mirror of legacy CC0 JPGs)
   └──> world-pack/manifest/
          ├── world-pack-manifest.json             (Versioned SHA-256 catalog, 149 files, 10.38 MB)
          ├── asset_registry_r35.json              (38-asset tri/byte/compression ledger)
          └── compression_benchmark.json           (Raw vs Meshopt vs Draco real comparison)
            │
            ▼
art-lab/realtime/
   ├── public/sw-local-world.js                    (Offline Cache-First Service Worker + JPG→WebP route)
   ├── src/game/localWorld/localWorldCache.ts      (Pre-entry pack sync + Cache Storage + IndexedDB)
   ├── src/game/assets/r35AssetLibrary.ts          (Unified cached Meshopt GLB template loader)
   ├── living.html                                 (Full open-world runtime consuming exact packed GLBs)
   └── artlab2.html                                (12-lab real-time inspector consuming exact same GLBs)
```

---

## 2. Reproducible Commands

### Step A — Rebuild Editable Blender Masters & Raw GLBs
```bash
blender --background --python asset-pipeline/generation/build_characters_r35.py
blender --background --python asset-pipeline/generation/build_vehicles_r35.py
blender --background --python asset-pipeline/generation/build_arch_and_interiors_r35.py
blender --background --python asset-pipeline/generation/build_nature_and_street_r35.py
```

### Step B — Optimize LOD0/LOD1 (Meshopt), Convert Legacy JPGs to WebP, Benchmark & Package
```bash
python3 -u asset-pipeline/packaging/build_world_pack.py
```

### Step C — Build Realtime App & Art Lab 2.0
```bash
cd art-lab/realtime
npx tsc --noEmit && npm run build
```

### Step D — Run 14-Scenario Verification, Real Offline Disconnect Test & 4K Review Boards
```bash
python3 -u asset-pipeline/validation/verify_r35.py
python3 -u asset-pipeline/validation/build_r35_4k_boards.py
```

---

## 3. Critical Pipeline Rules Enforced

1. **Pivot & Semantic Material Preservation**: `gltf-transform optimize` is invoked with `--join false --flatten false --palette false` on characters, vehicles, and traffic signals so runtime animation pivots (`Hips`, `Spine`, `Chest`, `Neck`, `Head`, `UpperArm_L/R`, `Forearm_L/R`, `Thigh_L/R`, `Shin_L/R`, `Foot_L/R`, `Wheel_FL/FR/RL/RR`) and semantic recolorable materials (`Shirt`, `Pants`, `Skin`, `Hair`, `Body_Paint`, `Glass_Cabin`, `Sig_Red/Yellow/Green`) remain 100% intact.
2. **Coordinate Convention**: All Blender assets are authored with `+Y` forward and `+Z` up (`1 unit = 1 meter`, feet/wheels resting on `Z = 0`), exported with `export_yup=True` (`-Z` forward in glTF), and mounted with `rotation.y = Math.PI` in Three.js (`+Z` forward, `Y = 0` grounded).
3. **Compression Selection**: Real benchmark (`compression_benchmark.json`) compared Raw vs Meshopt vs Draco across hero assets (`r35_char_player`, `r35_city_bus`, `r35_store_gondola`). **Meshopt** achieved **64.7%–71.2% reduction** (beating Draco on both `r35_city_bus` `-68.9% vs -63.3%` and `r35_store_gondola` `-71.2% vs -52.1%`) with faster WASM decode, vertex-cache optimization, and zero normal seam drift.
4. **Read-Only Protection**: Protected directories (`runtime/`, `city_forge/`, `assets/`, `data/`) remain completely untouched. Legacy `/assets/textures/*.jpg` requests are transparently redirected at runtime via `THREE.DefaultLoadingManager.setURLModifier` and `sw-local-world.js` to `/world-pack/runtime-assets/textures/*.webp`.
