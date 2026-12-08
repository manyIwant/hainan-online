# Hainan Online · Round 4 — Industrial Vehicle Pipeline (`VEHICLE_PIPELINE.md`)

**Authoring Script**: `asset-pipeline/generation/r4_vehicle_pipeline.py`  
**Master Source**: `art-source/vehicles/r4_vehicles_master.blend`  
**Runtime Assets**: `shared-assets/vehicles/{lod0,lod1}/r4_*.glb` (7 vehicles × 2 LODs = 14 GLBs)

---

## 1. Resolution of Round 3.6 Vehicle Defects

Round 3.6 (`DEFECT_REGISTER.md`) identified four severe vehicle defects:
- **`AUTH-VEH-001` (Blocker)**: Route 8 bus floor had an interior center bulge / aisle clipping artifact and opaque box proportions.
- **`AUTH-VEH-002` (Major)**: Sedan/Taxi/SUV wheels poked straight through solid rectangular fenders without carved wheel arches.
- **`AUTH-VEH-003` (Major)**: Floating detached scooter handlebars/mirrors and unanchored yacht flybridge geometry.
- **`AUTH-VEH-004` (Major)**: Opaque flat-colored windshields with zero visible cabin or driver.

Round 4 resolves all four in `r4_vehicle_pipeline.py`:
1. **Real Boolean-Carved Wheel Arches + Inner Wheel Well Liners**: Every 4-wheeled vehicle carves cylindrical wheel wells from the lower body shell and adds dark recessed inner arch liners so wheels rotate cleanly inside physical wells.
2. **Transparent Glazing + Visible Cabin + Anchored Driver**: Windshields and side windows use alpha-blended tinted automotive glass revealing dashboard, steering wheel, front/rear seats, and seated driver silhouette.
3. **Flat-Floor Sanya Route 8 Bus**: Full low-floor interior deck (`0` aisle protrusion), rows of side passenger seats, grab poles, panoramic side glazing, rooftop AC pod, and Sanya coastal blue-white livery.
4. **Structural Connectivity Audit**: Scooter stem, handlebars, mirrors, seat, and rear delivery rack are physically bolted to the chassis; yacht hull, cabin, flybridge pillars, and deck rails share verified attachment joints.
5. **Automotive PBR Materials**: `KHR_materials_clearcoat` car paint over subtle metallic micro-flake texture, `KHR_materials_emissive_strength` recessed headlights/taillights, treaded rubber tires, 5-spoke alloy rims, and Hainan license plates (`琼B`).

---

## 2. Seven Round 4 Vehicle Assets

| Asset ID | Category | LOD0 Size | Primitives | Textured Materials | Key Structural Upgrades |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `r4_sedan` | Civilian EV/Compact Sedan | 108.2 KB | 30 | 10 / 10 | Boolean wheel arches, clearcoat body, recessed headlights, transparent cabin + driver, 5-spoke alloys |
| `r4_ev_taxi` | Sanya Coastal EV Taxi | 109.3 KB | 30 | 10 / 10 | Turquoise/white Sanya taxi livery, illuminated roof taxi sign, carved wheel wells, visible cabin |
| `r4_suv` | Coastal Family SUV | 107.9 KB | 29 | 10 / 10 | Higher suspension stance, roof rails, rear tailgate glazing, deep wheel-well liners |
| `r4_city_bus` | Sanya Route 8 Electric Bus | 107.9 KB | 31 | 10 / 10 | **Flat low-floor cabin** (cures `AUTH-VEH-001`), passenger seat rows, panoramic windows, rooftop AC |
| `r4_scooter` | Tropical E-Scooter | 49.7 KB | 13 | 6 / 6 | Welded stem/mirrors/handlebar assembly (cures `AUTH-VEH-003`), rear basket/box, headlamp |
| `r4_bicycle` | Shared Coastal Bike | 33.5 KB | 11 | 4 / 4 | Diamond frame tubes, front basket, spoked rims, chain guard |
| `r4_yacht` | Sanya Marina Cruiser | 24.5 KB | 7 | 3 / 3 | Stepped hull, tinted bridge windshield, anchored flybridge supports (cures `AUTH-VEH-003`) |

---

## 3. Honest Visual Assessment (Art Lab 3.0 Close-Up Proof)

Visual inspection of `art-lab/review/round4/artlab3/03_hero_sedan_front34.png` and `04_hero_bus_front34.png` confirms:
- **Strong Wins**: The Route 8 bus (`04_hero_bus_front34.png`) is a major leap — clean blue-white coastal stripes, crystal-clear interior seat rows, flat floor, recessed wheels, and believable proportions. The sedan (`03_hero_sedan_front34.png`) cleanly shows carved wheel arches, 5-spoke rims, recessed grille, clearcoat sheen, side mirrors, steering wheel, and driver inside the glass cabin.
- **Honest Remaining Gaps**: The sedan's hood-to-bumper curvature and A-pillar geometry still read somewhat angular/retro-compact rather than sculpted Class-A automotive NURBS surfaces (like GTA VI / Forza). Doors, hood, and trunk seams are modeled visually rather than openable rigged sub-meshes. These are documented honestly in `INDEPENDENT_VISUAL_REVIEW.md` and `KNOWN_LIMITATIONS.md`.
