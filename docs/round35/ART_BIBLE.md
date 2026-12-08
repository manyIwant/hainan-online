# HAINAN ONLINE · ROUND 3.5 — ART BIBLE (PROJECT SUBSTANCE)

> **Core Aesthetic Pillar:** 「北纬 18° 日光写实 · 热带盐雾生活痕迹」(*18°N Tropical Coastal Realism with Authentic Lived-In Patina*)  
> **Branch:** `experiment/round35-substance`  
> **Color Management:** `THREE.AgXToneMapping @ exposure = 0.90` (sRGB albedo, linear data maps)

---

## 1. Visual Substance Rules (Non-Negotiable)

| Domain | Round 3 Prototype Flaw (Banned) | Round 3.5 Project Substance Standard |
|---|---|---|
| **Characters** | Box torso + capsule arms + featureless sphere head | Blender 4.0.2 lofted & subdivided anatomical body, contoured face (brow, nose, eyes, lips, ears), 7 sculpted hairstyles, layered tropical garments (collars, hems, aprons, vests, footwear), hierarchical 15-node articulated animation rig with smooth yaw turning & knee/elbow flex. |
| **Vehicles & Bus** | Blocky prisms, flat black window strips, disc wheels | Lofted 14-station curved automotive shells, recessed grilles/headlights/taillights, 5-spoke alloy wheels + rounded rubber tires that physically spin & steer, transparent tinted greenhouse glass (`opacity 0.36`) revealing modeled dashboards/seats/steering wheels; Route 8 Bus with full walk-through cabin seats & handrails + bi-fold doors + LED route board + grounded contact shadow. |
| **Architecture** | Flat white-box side walls, repeated stamped rectangles | True 3D sculpted Nanyang Qilou arch bays, louvered wooden shutters, cantilevered balconies with balusters, wall AC units on brackets, scalloped shop awnings, weathered coastal plaster + subtle salt-mist base patina, zero white-model uniformity. |
| **Interiors** | Box counters, cube topping bowls, flat color bars | Sculpted Blender cafe chairs/pedestal tables, espresso machine + pastry vitrine, stocked convenience-store gondolas & glass-door coolers with curved bottles, marble Qingbuliang dining sets with bowls/spoons, tufted lobby sofa, ribbed rattan pendants & sculpted lanterns, soft indirect hemisphere + floor contact grounding, zero CSM shadow acne. |
| **Tropical Nature** | Low-poly cones / spheres in expansion sectors | Multi-species sculpted Blender GLBs (curved ringed coconut palms w/ coconuts & arching pinnate fronds, buttressed banyans w/ aerial roots, pagoda-tiered terminalias) instanced across both core and `1.11 km²` expansion with natural height/lean/crown variation. |
| **Day & Night Lighting** | Overly saturated blue night wash + flat yellow rectangle windows | Natural 18°N high-sun tropical daylight, warm-golden dusk, wet rain-sheltered asphalt contrast; **Night**: deep neutral-warm twilight charcoal ambient, multi-room parallax/curtain-varied warm window interiors (2700K–4300K, varied occupancy), discrete warm streetlamp cones, zero neon-blue tint. |

---

## 2. PBR Material Calibration Matrix

| Material Class | Albedo sRGB Value Range | Roughness | Metalness | Visual Signature |
|---|---|---:|---:|---|
| Automotive Clearcoat Paint | Mid-high saturation, `L = 0.18–0.78` | `0.14–0.20` | `0.25–0.45` | Crisp curved sky/sun highlight, distinct from matte trim |
| Automotive Glass (Cabin) | `#1e313d` tinted | `0.06` | `0.12` | `opacity 0.34–0.40`, interior visible from street |
| Tire Rubber | `#1c1e22` | `0.86–0.92` | `0.00` | Deep matte charcoal, never shiny |
| Brushed Alloy / Stainless | `#c6cdd4` | `0.24–0.34` | `0.85–0.92` | Wheel rims, espresso machine, bus handrails, water tanks |
| Hainan Coral Plaster / Stucco | `#dfd3be` – `#e8ccb0` | `0.82–0.90` | `0.00` | Subtle warm weathering, vertical rain-streak variation |
| Coastal Asphalt (Dry / Wet) | `#2f343b` | `0.84` / `0.16` | `0.00` | Aggregate grain dry; planar puddle reflections wet |
| Tropical Timber / Teak | `#7b5230` – `#b68452` | `0.56–0.68` | `0.00` | Visible woodgrain directionality, satin oiled finish |
| Human Skin (Warm Coastal) | `#c8946e` – `#e5ba96` | `0.56–0.62` | `0.00` | Soft diffuse rolloff, zero plastic specular |
| Cotton / Linen Clothing | Diverse tropical palette | `0.82–0.90` | `0.00` | Matte woven fabric response |
| Tropical Foliage | `#2c5b2c` – `#4e8438` | `0.58–0.72` | `0.00` | Subtle waxy tropical cuticle sheen |

---

## 3. Asset Tiering & Distance Allocation

| Tier | Role | Target Triangles (LOD0) | Examples |
|---|---|---:|---|
| **S** | Hero Close-Up Assets | `2,500 – 12,000` | Player avatar, 6 Hainan NPC archetypes, Sedan, SUV, EV Taxi, Route 8 Bus, Sightseeing Yacht |
| **A** | Interactive Props & Storefronts | `400 – 3,500` | Qilou arch bays, cafe tables/espresso station, stocked gondolas, drink coolers, sofas, street benches, signal gantries |
| **B** | High-Craft Environment | `300 – 2,200` | Coconut palms, banyans, terminalias, louvered windows, balcony units, AC units, awnings, lamps |
| **C** | Distant Horizon & HLOD | `50 – 400` | Outer-ring city blocks, far LOD1 proxies (`gltf-transform simplify`), Phoenix Island distant skyline |
