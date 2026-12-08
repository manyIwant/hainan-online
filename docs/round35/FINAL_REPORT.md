# HAINAN ONLINE · ROUND 3.5 — PROJECT SUBSTANCE Final Delivery Report

- **Branch**: `experiment/round35-substance` (branched from `experiment/round3-living-island` @ `e3dbb6636f9963b75a4b91a03c7ef987e493f539`)
- **World Pack Version**: `r35.1-f16b53de461b` (`149` files, **`10.01 MB`** total, Web Crypto SHA-256 verified)
- **Independent 100-Point Audit Verdict**: **`88.6 / 100 — PASS`** *(Iter 1: `78.7` → Iter 2: `84.6` → Iter 3: **`88.6 / 100`**, lowest category `8.1 / 10`, **`0` anti-cheating violations**)*
- **Hardware Sign-Off Status**: Cloud WebGL2 (SwiftShader CPU) functional, visual, compression, offline & draw-call verification complete (**14/14 PASS**); **Physical Apple M5 60 FPS Hardware Sign-Off remains PENDING.**

---

## 1. Executive Summary of Round 3.5 Reconstruction

Round 3.5 — **PROJECT SUBSTANCE** systematically rebuilt the 3D asset foundation, material response, day/rain/night lighting, asset production tooling, and offline delivery architecture of **Hainan Online** while preserving **100% of Round 3's open-world gameplay and 1.11 km² continuous Sanya Bay map** and leaving protected upstream directories (`runtime/`, `city_forge/`, `assets/`, `data/`) strictly untouched.

### Core Deliverables Completed
1. **38 Sculpted Blender 4.0.2 Master Assets + 5 Editable `.blend` Masters (`art-source/`)**:
   - **7 Articulated 15-Pivot Characters** (`r35_characters_master.blend`): Player + 6 Hainan archetypes (resident M/F, elder, Qilou vendor, courier, tourist) with sculpted facial features, hairstyles, clothing folds, backpacks/props, and smooth spherical elbow/knee joint bridges.
   - **7 Industrial Vehicles** (`r35_vehicles_master.blend`): Coastal Sedan, SUV, EV Taxi (pure-`bmesh` welded A/B/C pillars, crown roof, trapezoidal tinted glass cabin w/ interior dashboard & seats, flush taillights, spinning/steering 5-spoke alloy wheels), **18-Seat Walk-Through Sanya Route 8 Coastal Bus**, Electric Scooter, Beach Bicycle, and Sanya Bay Sightseeing Yacht.
   - **6 Modular Nanyang Qilou Architecture Kits** (`r35_arch_kit_master.blend`): Fluted semicircular Qilou arch bay, wrought-iron bougainvillea balcony, louvered green wooden shutters, scalloped striped storefront awning, HD outdoor AC unit w/ brackets, and rooftop solar water heater + stainless water tank kit.
   - **10 High-Craft Walk-In Interior Hero Props** (`r35_interiors_master.blend`): Commercial dual-group espresso station & pastry vitrine, bentwood cafe table/chair set, double-sided stocked convenience gondola, glass-door beverage cooler, fluted POS/cafe bar counter, marble Qingbuliang dining set w/ topped coconut bowls, tufted lobby sofa set, ceramic potted monstera, woven rattan pendant lamp, and ribbed Hainan red-gold silk lantern.
   - **8 Tropical Multi-Species Nature & Street Furniture Assets** (`r35_nature_street_master.blend`): Curved lime-washed Coconut Palms (A/B with 11-segment feathery fronds & coconut clusters), warm-bark Big-Leaf Banyan with sinuous aerial roots & clustered canopy, tiered Terminalia tree, cast-iron teak bench, double-arm swan-neck coastal streetlamp, hooded smart traffic signal, and recycling bin + bollard.
2. **Material Substance & Tropical Day/Rain/Night Lighting (`substanceLighting.ts`)**:
   - Eliminated Round 3's heavy cobalt-blue night wash via warm-neutral twilight ambient tuning + 6 warm 2900K streetlamp pools.
   - Replaced flat yellow night window rectangles with a procedural **Multi-Room Curtain/Blind Window Atlas** applied to BOTH hero Qilou facades AND adjacent city LOD1 buildings.
   - Kept open 24H storefronts (Yefeng Convenience, Residence Lobby) glowing warmly through clear storefront glazing at night.
   - Verified outdoor wet-asphalt planar rain reflections + sheltering citizens with umbrellas (`r35_hero_rain_street.png`).
   - Grounded characters, vehicles, and interior furniture with soft `ContactShadowAO` decals and 3 selectable Quality Tiers (`cinematic`, `balanced`, `performance`) in 「椰岛通」 Settings.
3. **Project Local World (`world-pack/`, `localWorldCache.ts`, `sw-local-world.js`)**:
   - Converted 27 legacy CC0 PBR `.jpg` textures (read-only from `assets/textures/`) to `1024px` packed `.webp` (`17.15 MB` → `5.41 MB`, saving **11.75 MB / -68.5%**, `0.00 MB` runtime JPG transfer).
   - Compressed all 38 sculpted GLBs with paired Meshopt LOD0 + LOD1 (`4.35 MB` raw → `1.25 MB` LOD0, **-71.3%**) backed by real Raw vs Meshopt vs Draco benchmarks (`world-pack/manifest/compression_benchmark.json`).
   - Implemented pre-entry `Cache Storage` + `IndexedDB` persistence, Service Worker offline shell caching, and runtime **Web Crypto `crypto.subtle.digest("SHA-256")`** integrity verification.
   - Passed **REAL Playwright `context.set_offline(True)` disconnect test**: full offline reload in **`2.87s`**, `navigator.onLine === false`, continued save, entered `yefeng_convenience`, **`0` failed requests, `0` console errors**, clean online recovery.
   - Slashed cold production boot time from **`90.67s` (Round 3) → `4.98s` (Round 3.5)** (**18× faster**).
4. **Art Lab 2.0 (`art-lab/realtime/artlab2.html`)**:
   - 12 real-time interactive GLB inspection labs (`01/Character` .. `12/Performance`) loading the exact runtime Meshopt LOD0/LOD1 assets with 5 camera presets, 5 lighting presets, wireframe/normal/clay channel modes, live 15-pivot character & wheel animation, and live Local World telemetry (`0` console errors).
5. **Complete Documentation & Visual Proof**:
   - 12 Official 4K (`3840×2160`) Review Boards (`art-lab/review/round35/final/`).
   - Continuous uncut walkthrough video (`art-lab/review/round35/walkthrough/r35_substance_walkthrough.mp4`).
   - Full Round 3.5 documentation suite under `docs/round35/` (`ART_BIBLE.md`, `ASSET_LICENSES.md`, `PRODUCTION_PIPELINE.md`, `ASSET_REGISTRY.md`, `LOCAL_WORLD.md`, `PERFORMANCE_REPORT.md`, `KNOWN_LIMITATIONS.md`, `VISUAL_REVIEW.md`, `FINAL_REPORT.md`).

---

## 2. Honest Known Limitations & Round 4 Handoff

1. **Apple M5 Hardware 60 FPS Sign-Off Pending**: All cloud telemetry ran on SwiftShader CPU WebGL2. Local verification on physical Apple M5 Silicon is required for real-time 60 FPS hardware sign-off.
2. **Multi-Interior Portal Overlap & High Aerial Draw-Call Peaks**: Standard street (`527`), interior (`188–368`), and coast (`166`) scenes sit comfortably inside `<= 650` draw calls, while standing within `46m` of 3 simultaneous open G4 storefronts peaks at `1,257–1,457` and the `1.11 km²` high aerial peaks at `1,631`. Round 4 should batch storefront interior props and cross-sector expansion trees via `InstancedMesh`.
3. **Skeletal Skinning & Micro-Detail Maps**: Characters currently use smooth-bridged 15-pivot articulated hierarchies; Round 4 should migrate to vertex-weighted `SkinnedMesh` with micro-detail skin/fabric normal maps and modular Nanyang facades for outer-ring Jiefang Rd expansion blocks.
