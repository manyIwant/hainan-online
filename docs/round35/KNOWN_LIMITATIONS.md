# HAINAN ONLINE · ROUND 3.5 — Known Limitations & Honest Engineering Caveats

Transparency and anti-cheating discipline are core principles of Hainan Online. The following limitations are explicitly documented rather than hidden behind fixed camera angles:

1. **Apple M5 Physical Hardware Sign-Off Pending**:
   - All Round 3.5 automated testing ran in cloud headless Chromium using SwiftShader CPU WebGL2.
   - Structural budgets (`166–612` street/interior draw calls, `321 MB` VRAM estimate, `9.90 MB` Local World Pack, `5.30s` cold boot) are verified on cloud, **but real 60 FPS frame-time sign-off on physical Apple M5 hardware remains pending**.

2. **Outer-Ring Expansion Buildings (`1.11 km²` Jiefang Rd / North Sanya Bay)**:
   - Core Guangming St Qilou venues (4 walk-in G4 interiors + hero colonnades) feature full Blender sculpted semicircular arches, scalloped awnings, wrought-iron bougainvillea balconies, louvered wooden shutters, and HD AC units.
   - Outer expansion district blocks (`r35_hero_random_expansion.png`, `r35_08_expansion_aerial.png`) still inherit Round 2 procedural LOD1 facade strips to maintain the `9.90 MB` world pack size and `321 MB` VRAM budget. Upgrading distant expansion districts with modular facade instancing is planned for Round 4.

3. **High-Altitude Aerial Draw-Call Spike (`r35_08_expansion_aerial.png`)**:
   - Street-level and interior scenes stay comfortably within `166–612` draw calls (`<= 650` target).
   - At high aerial overview altitude (`y = 175m`), when 9 simultaneous expansion sectors with multi-species multi-material instanced trees (`r35_coconut_palm_a`, `r35_banyan_tree`, `r35_terminalia_tree`) and all 18 AI vehicles are simultaneously inside the view frustum, draw calls spike to `1,631`. Merging cross-sector expansion trees into a single city-wide `InstancedMesh` per species (with distance LOD1 swap) is recommended for Round 4.

4. **Articulated Pivot Rigging vs Skinned Mesh Deformation**:
   - Characters were upgraded from Round 3 boxes/capsules to sculpted Blender 4.0.2 anatomical meshes with 15 articulated hierarchical pivots (`Hips`, `Spine`, `Chest`, `Neck`, `Head`, `UpperArm/Forearm L+R`, `Thigh/Shin/Foot L+R`) and overlapping joint bridges.
   - Because joints are hierarchical rigid-segment pivots rather than vertex-weighted `SkinnedMesh` armatures, subtle seam creases can still appear under extreme close-up bend angles. Moving to full vertex-weighted `SkinnedMesh` + GLTF animation clips is the natural Round 4 character milestone.

5. **Procedural Character & Vehicle Surface Micro-Detail**:
   - Sculpted Blender characters and vehicles use calibrated PBR material values (matte fabric, skin roughness, brushed steel, metallic paint, translucent cabin glass) rather than dedicated 2K UV-baked normal/albedo maps per character/vehicle, keeping all 38 sculpted assets inside `1.20 MB` LOD0 Meshopt. Adding shared micro-detail fabric/stucco/clearcoat normal maps in Round 4 will further elevate close-up tactile realism.
