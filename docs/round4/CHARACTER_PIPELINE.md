# Hainan Online · Round 4 — Character & Rigging Pipeline (`CHARACTER_PIPELINE.md`)

**Authoring Script**: `asset-pipeline/generation/r4_character_pipeline.py`  
**Master Source**: `art-source/characters/r4_characters_master.blend`  
**Runtime Assets**: `shared-assets/characters/{lod0,lod1}/r4_char_*.glb` (10 archetypes × 2 LODs = 20 GLBs)  
**Runtime Driver**: `art-lab/realtime/src/characterRig.ts` (`THREE.AnimationMixer` + `SkeletonUtils.clone`)

---

## 1. Resolution of Round 3.6 Character Defects

Round 3.6 (`DEFECT_REGISTER.md`) logged two blocker/major character failures:
- **`AUTH-CHAR-001` (Blocker)**: `0/7` characters contained glTF `skins[]`, `JOINTS_0`, or `WEIGHTS_0`; runtime animation merely oscillated disconnected rigid limbs.
- **`AUTH-CHAR-002` (Major)**: `0%` UV coordinates and flat untextured skin/clothing blobs with floating limbs.

Round 4 replaces the entire character stack from scratch:
1. **100% Real `SkinnedMesh` (`10 / 10` archetypes)** with `JOINTS_0`, `WEIGHTS_0`, and `skins[0]` verified in `r4_assets_forensics.json`.
2. **21-Bone Standard Humanoid Armature**:
   - Spine chain: `Hips`, `Spine`, `Spine1`, `Chest`, `Neck`, `Head`
   - Left Arm: `Shoulder.L`, `UpperArm.L`, `ForeArm.L`, `Hand.L`
   - Right Arm: `Shoulder.R`, `UpperArm.R`, `ForeArm.R`, `Hand.R`
   - Left Leg: `UpLeg.L`, `Leg.L`, `Foot.L`
   - Right Leg: `UpLeg.R`, `Leg.R`, `Foot.R`
   - Accessories/Root: `Root` (+ anchored prop weights for hats, satchels, backpacks, sun-umbrellas)
3. **8 Baked glTF `AnimationClip`s on Every Archetype**:
   `Idle`, `Walk`, `Jog`, `Sit`, `Talk`, `Phone`, `Driving`, `Umbrella`.
4. **100% UV & Real PBR Materials**:
   - Clothing uses CC0 1.0 Poly Haven `char_fabric_cotton` (`cotton_jersey`) and `char_fabric_denim` (`denim_fabric`) Albedo + Normal + Roughness maps.
   - Head/skin uses dedicated painted UV face atlas (eyes, brows, nose shading, lips, subtle tropical sun tone) with `KHR_materials_specular` and `KHR_materials_ior`.

---

## 2. Ten Sanya Character Archetypes

| Asset ID | Role in Sanya Online | LOD0 Size | Primitives (Skinned) | Materials (Textured) | Clips |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `r4_char_player` | Protagonist (casual coastal shirt, denim, crossbody bag) | 267.3 KB | 6 / 6 | 6 / 6 | 8 |
| `r4_char_resident_m` | Male Sanya local resident | 265.2 KB | 5 / 5 | 5 / 5 | 8 |
| `r4_char_resident_f` | Female Sanya local resident | 263.6 KB | 5 / 5 | 5 / 5 | 8 |
| `r4_char_tourist` | Coastal beach tourist (sun hat + bright tropical attire) | 279.2 KB | 6 / 6 | 6 / 6 | 8 |
| `r4_char_vendor` | Night market / coconut stall vendor (apron) | 268.7 KB | 6 / 6 | 6 / 6 | 8 |
| `r4_char_courier` | Sanya e-scooter delivery rider (helmet/vest) | 270.7 KB | 6 / 6 | 6 / 6 | 8 |
| `r4_char_bus_driver` | Route 8 coastal bus driver (uniform shirt) | 264.2 KB | 5 / 5 | 5 / 5 | 8 |
| `r4_char_hotel_staff` | Sanya Bay / Haitang resort concierge | 263.9 KB | 5 / 5 | 5 / 5 | 8 |
| `r4_char_student` | Local university / high school student (backpack) | 270.9 KB | 6 / 6 | 6 / 6 | 8 |
| `r4_char_elder` | Local Hainanese elder (relaxed linen summer wear) | 267.6 KB | 6 / 6 | 6 / 6 | 8 |

---

## 3. Runtime Animation State Machine (`characterRig.ts`)

- When `loadR35Asset('r4_char_*')` completes, `characterRig.ts` clones the hierarchy with `SkeletonUtils.clone()`, locates all `THREE.SkinnedMesh` nodes, instantiates `THREE.AnimationMixer`, and binds all 8 `THREE.AnimationAction` clips.
- Cross-fade transitions (`0.18s – 0.25s`) smoothly blend between `Idle`, `Walk`, `Jog`, `Sit`, `Talk`, `Phone`, `Driving`, and `Umbrella` (triggered automatically during rain weather or NPC behavior states).
- Walk/Jog playback speed scales dynamically with ground velocity (`timeScale = clamp(speed / refSpeed, 0.5, 1.8)`) to minimize foot sliding.
- Live runtime diagnostics (`window.__sanyaDebug.getCharacterRigInfo()`) report exact `skinnedMeshCount`, `boneCount`, `clipCount`, and active animation clip in real time.

---

## 4. Honest Remaining Craft Limitations

Direct visual inspection in Art Lab 3.0 (`art-lab/review/round4/artlab3/01_hero_char_player_front.png` & `02_hero_char_player_skeleton.png`) confirms genuine skeleton deformation and real denim/cotton PBR weave, while also exposing clear gaps versus AAA studio characters:
1. **Close-up Joint Creasing**: Because the humanoid body is constructed via parametric Blender loft rings rather than manually retopologized anatomical edge loops, a visible crease appears at the hip/pelvis junction during peak `Walk` leg swing and along the sleeve cap seam.
2. **Facial Fidelity**: Faces are painted on a low-poly head mesh with static expression (no blendshapes/morph targets for blinking or lip-sync).
3. **Cloth Simulation**: Shirts and hems are rigid-skinned to spine/hip bones without secondary cloth physics.
