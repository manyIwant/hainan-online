# HAINAN ONLINE · ROUND 3 — PROJECT LIVING ISLAND
## Independent Multi-Persona Playtest & Art Director Review Report (Gate H3)

- **Branch:** `experiment/round3-living-island`
- **Baseline Inherited:** Round 2 `art-direction-lab` @ `d479d50e1245340aabdf2599e47589f2ebcdf0ca`
- **Review Method:** Independent 7-Persona Playtester & Art Director Subagent Audit (Iteration 1/2 Audit → Full P0/P1 Remediation Pass → Iteration 3 Independent Re-Verification)
- **Cloud Gate H3 Verdict:** **`PASS` (`4.15 / 5.0` Overall · `3.95 / 5.0` AD H3)**
- **Apple M5 Local Hardware Sign-Off:** **`PENDING LOCAL M5 RUN`** (Cloud VM runs headless Chrome SwiftShader CPU WebGL2; run `node art-lab/tools/verify_r3_local_m5.mjs` on Apple M5 Metal hardware for final `1600×900 DPR=1 Uncapped` FPS/GPU p95 sign-off.)

---

## 1. Visual & Interactive Evidence Boards

| Review Board | Coverage |
|---|---|
| `art-lab/review/round3/board_r3_living_hero.png` | 3P Hero Qilou street (`r3_01`), Autonomous Route 8 Bus + LED route display & GIS traffic (`r3_05`), Sanya Bay Sunset Palms + Yacht Pier + Phoenix Island (`r3_06`), Night Qilou lit upper windows & discrete streetlamp pools (`r3_07`). |
| `art-lab/review/round3/board_r3_interiors.png` | All **4 zero-loading walk-in G4 interiors**: Yefeng Convenience Store (`r3_02`), Haifeng Coastal Cafe in tropical rain (`r3_03`), Apo Qingbuliang Eatery (`r3_04`), and Seaview Residence Lobby (`r3_10`). |
| `art-lab/review/round3/board_r3_before_after_r2_vs_r3.png` | Direct Round 2 (static `400m×300m` slice) vs Round 3 (living `~1.11 km²` open world) streetscape & aerial comparison. |
| `art-lab/review/round3/board_r3_gameplay_and_expansion.png` | Live DOM HUD + circular minimap + 「椰岛通 · HAINAN OS」 smartphone (`r3_09`), coastal dusk exploration (`r3_06`), Route 8 transit/traffic (`r3_05`), and 17-sector expansion aerial (`r3_08`). |

---

## 2. Independent 7-Persona Evaluation Scores (Iter 2 → Iter 3 Remediation)

| # | Persona | Iter 2 Initial Audit | Iter 3 Post-Remediation | Delta | Key Verified Strengths & Remaining P2 Notes |
|---|---|---:|---:|---:|---|
| 1 | **New Player** | `3.7 / 5.0` | **`4.3 / 5.0`** | `+0.6` | Clean Main Menu with conditional Continue, restrained HUD, legible 「椰岛通」 smartphone, menu/modal input gating fixed, zero DOM thrash on Map/Bus tabs, full 12-POI scrollable list. |
| 2 | **Free Explorer** | `3.3 / 5.0` | **`4.1 / 5.0`** | `+0.8` | 4 seamless zero-loading walk-in G4 venues, auto-opening sliding glass doors, indoor acoustic isolation, real 3D park benches at all 3 sit points, 12 POIs/Codex, 17 streamable expansion sectors (`1.11 km²`) with rounded banyan canopies. |
| 3 | **Driver & Transit Rider** | `3.3 / 5.0` | **`4.0 / 5.0`** | `+0.7` | All 6 playable/transit modes verified (Sedan, SUV, E-Scooter, Bicycle, autonomous Route 8 Coastal Bus w/ LED route board & live ETAs, Sightseeing Yacht), live 3D Red/Yellow/Green traffic signal poles, AABB-safe vehicle exit placement. |
| 4 | **In-Game Photographer** | `3.4 / 5.0` | **`4.1 / 5.0`** | `+0.7` | Dedicated `P` Photography Mode with 4 focal lengths (`24–85mm`), exposure EV slider, rule-of-thirds grid, real `480×270` JPEG snapshots, realistic multi-landmark + horizon scoring (`48–99` range), framing walk enabled, standout Sanya Bay dusk view (`4.2/5.0`). |
| 5 | **Life Sim Player** | `3.7 / 5.0` | **`4.3 / 5.0`** | `+0.6` | Full Loop B economy + Residence sleep/save/reload persistence verified; 4 multi-step original careers (Delivery w/ `+¥40` rain bonus); 38 persistent named citizens (all 38 talkable); 27 citizens sheltering in rain with closed indoor umbrellas; Backpack `享用` consumable action; `travelLog` saved. |
| 6 | **Art Director (AD H3)** | `3.35 / 5.0` | **`3.95 / 5.0`** | `+0.60` | Clean shadow-acne-free G4 interiors with ceramic/oak/terrazzo/marble floors, Chinese menu boards, coastal artwork, transparent stocked drink coolers, textured Qilou stucco/cornices/side windows, warm night apartment glow. Capped shy of 4.2+ by stylized/low-poly avatar & prop silhouettes (Round 4 upgrade target). |
| 7 | **Performance & Stability QA** | `3.1 / 5.0` | **`4.3 / 5.0`** | `+1.2` | **10/10 automated playtest PASS**, **0 geom delta (`429..429`)** and **0 texture delta (`75..75`)** over 30-min simulated soak, `-26%` to `-34%` draw-call reduction cleanly below all M5 caps (`510 <= 650`, `617 <= 850`), honest `318.4 MB` VRAM (`<= 350 MB`), `19.22 MB` transfer (`<= 25 MB`), `0` errors. |
| — | **Overall Round 3** | **`3.45 / 5.0`** | **`4.15 / 5.0`** | **`+0.70`** | **Cloud Gate H3: `PASS`** |

---

## 3. Iteration 1 → Iteration 2 → Iteration 3 Defect Remediation Log

| Defect ID | Orig Sev | Summary | Resolution Implemented & Verified | Status |
|---|---|---|---|---|
| **I1-01** | P1 | Round 2 street trees piercing Yefeng & Seaview Residence Qilou arcades | Post-load `InstancedMesh` clearance pass in `livingMain.ts` around all 4 G4 footprints (Round 2 code untouched). | **FIXED** |
| **I1-02** | P1 | Blank G4 exterior side walls & untextured interior floors/menus | Added procedural Qilou stucco, stringcourse cornices, side windows, ceramic/oak/terrazzo/marble floors, Chinese menus, coastal artwork, cylindrical lanterns, and heritage plaque textures. | **FIXED** |
| **I1-03** | P0 | `r3_09` DOM screenshot timed out in SwiftShader (HUD/Phone missing) | Frozen-canvas `<img>` backdrop + disabled `backdrop-filter` capture helper in `verify_r3.py`; full 3D + HUD + Smartphone captured cleanly. | **FIXED** |
| **D-01** | **P0** | Soak report failed & per-NPC `CylinderGeometry` sleeve allocation in `characterRig.ts` | Moved `sleeve` & `pack` into `sharedGeos`; re-ran full 10-suite playtest → **`10/10 ALL_PASSED=True`**, `geoms=429..429`, `tex=75..75`. | **FIXED** |
| **D-02** | **P0** | Draw calls breached M5 Gate H3 caps (`r3_07 = 715 > 650`, `r3_08 = 937 > 850`) | Implemented `StaticBoxBatcher` (`mergeGeometries`) per material/parent in `interiorSystem.ts` → `r3_07 = 510 <= 650`, `r3_08 = 617 <= 850`, `r3_01 = 222`, `r3_05 = 401`. | **FIXED** |
| **D-03** | P1 | Sheltering NPCs kept low-poly umbrellas open indoors (`r3_03`) | `npcSystem.ts` closes umbrellas when `underShelter` (`dist < 5.5m`); verified clean in `r3_03`. | **FIXED** |
| **D-04** | P1 | Diagonal CSM shadow-acne striping across interior ceilings & walls | Disabled `receiveShadow` on interior slabs/walls/furnishings; verified clean across all 4 interiors in `board_r3_interiors.png`. | **FIXED** |
| **D-05** | P1 | Yefeng cooler glass was opaque, hiding stocked drink rows | Made `coolerGlowMat` transparent (`opacity: 0.22`) over backlit rear + stocked rows; visible both inside (`r3_02`) and from street (`r3_09`). | **FIXED** |
| **D-06** | P1 | Phantom `[E]` bench trigger on bare asphalt in `r3_09` | Shifted `bench_guangming_1` onto sidewalk & added real 3D wooden+iron bench meshes at all 3 `benchSeats`. | **FIXED** |
| **D-07** | P1 | Traffic signals (`sig_shengli`, `sig_sanyabay`) had no visible 3D lamps | Mounted 3D signal poles with Red/Yellow/Green emissive lamp heads synced live every tick in `heroUpgrades.ts` + `livingMain.ts`. | **FIXED** |
| **D-08** | P1 | WASD/driving leaked behind Menus/Modals; vehicle exit lacked AABB check | Gated input via `document.body.dataset.uiBlocked` and implemented AABB/SDF-checked `pickSafeExit()`. | **FIXED** |
| **D-09** | P1 | Phone Map/Bus tabs rebuilt `innerHTML` every 9 frames | Switched to in-place `<canvas>` redraw & ETA text updates; full 12 POIs visible; added Backpack `享用` button. | **FIXED** |
| **D-10** | P1 | Photo scoring floor `86/100` & movement locked in Photo Mode | Rebuilt multi-landmark + horizon alignment scoring (`48–99` range) and enabled slow `1.8 m/s` framing walk. | **FIXED** |
| **D-11** | P1 | Night G4 Qilou upper windows pitch-black + overlapping `11.5m` lamp wash | Added warm night-lit `glassWindowLitMat` on alternating upper G4 windows and tightened lamp pools to `7.2m` (`opacity * 0.34`). | **FIXED** |
| **D-12** | P1 | 7-sided cone expansion trees in aerial view | Replaced with organic flattened `IcosahedronGeometry` tropical banyan canopies in `heroUpgrades.ts`. | **FIXED** |
| **D-13** | P1 | VRAM estimator omitted CanvasTextures/RTs; Apple M5 run pending | Updated `estimateTextureVramMb()` to traverse all scene maps + `42 MB` CSM/planar RTs (`318.4 MB` honest report). Local M5 script ready. | **FIXED (Cloud)** |
| **D-14** | P2 | Only 17/38 NPCs talkable; `travelLog` unsaved; Residence Lobby unshot | Enabled all 38 talkable citizens, persisted `travelLog` in `SaveDataV1`, captured & added `r3_10_interior_residence.png` to `board_r3_interiors.png`. | **FIXED** |

---

## 4. Non-Blocking Round 4 Backlog (P2 Polish)

1. Execute `node art-lab/tools/verify_r3_local_m5.mjs` on local Apple M5 Metal hardware to close real-GPU p95 sign-off.
2. Upgrade procedural character rigs and interior small props (cups, bowls, chairs) from stylized primitives to skinned/Blender Meshopt hero meshes.
3. Align `sig_shengli` visual signal pole x-coordinate (`125m` → `203m`) to match the exact `laneGraph.ts` Victory Rd stop-bar coordinate.
4. Convert remaining legacy Round 1/2 `.jpg` textures (`12.99 MB`) to WebP/KTX2 to bring total transfer below `10 MB`.
5. Add soft horizon water/terrain fade and distant skyline backdrop beyond the `~1.11 km²` expansion boundary.
