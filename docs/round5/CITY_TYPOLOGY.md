# HAINAN ONLINE · ROUND 5 — Full-Sanya Building Typology (`CITY_TYPOLOGY.md`)

**Scope**: All **`131,354`** multi-source fused valid buildings strictly inside the 4 official Sanya administrative districts (`cities/sanya/buildings/r5/r5_gis_fusion_audit.json`).  
**Production Rule**: Classification is grounded in real OSM `building`/`amenity`/`tourism`/`name`/`levels` tags combined with Sanya's actual coastal, urban-core, resort-belt, and mountain-rural morphology — NEVER arbitrary label inflation.

---

## 1. Authentic 16-Class Sanya Building Distribution (Fixed Denominator = `131,354`)

| # | Typology ID | Sanya Regional Context | Count | Share (%) | Facade PBR Trim-Sheet Atlas | Roof & Silhouette Rule |
| :---: | :--- | :--- | :---: | :---: | :--- | :--- |
| 1 | `rural_house` | Tianya/Yazhou/Haitang village & foothill houses | `62,139` | `47.31%` | `facade_rural_industrial` | 1–2F terracotta pitched roof + slope skirt |
| 2 | `old_tiled_residential` | 1990s–2010s Sanya tiled walk-up residential | `22,792` | `17.35%` | `facade_old_sanya_tiled` | 4–7F flat parapet + anti-theft grilles + AC units |
| 3 | `urban_village` | Compact Jiyang/Tianya urban-village tenements | `15,388` | `11.71%` | `facade_urban_village` | 3–6F salt-weathered plaster + tight bays + AC |
| 4 | `modern_residential` | Contemporary Sanya urban residential compounds | `12,173` | `9.27%` | `facade_seaview_modern` | 8–15F stucco + glazed balconies + rooftop cap |
| 5 | `coastal_villa` | Yalong/Haitang/Sanya Bay low-rise resort villas | `8,860` | `6.75%` | `facade_resort_hotel` | 2–3F warm sandstone + pitched terracotta roof |
| 6 | `serviced_apartment` | Mid-high coastal holiday apartments | `3,835` | `2.92%` | `facade_seaview_modern` | 7–13F recessed balconies + turquoise balustrades |
| 7 | `seaview_highrise` | Sanya Bay / Dadonghai / Haitang high-rise towers | `2,055` | `1.56%` | `facade_seaview_modern` | 14–25F horizontal slab bands + glass rails |
| 8 | `industrial_warehouse` | Logistics, cold-storage, utility sheds | `1,537` | `1.17%` | `facade_rural_industrial` | 2F corrugated cladding + wide-span flat roof |
| 9 | `commercial_street` | Mixed ground-shopfront + upper residential blocks | `1,190` | `0.91%` | `facade_old_sanya_tiled` | 3–5F ground signage fascia + shutters |
| 10 | `resort_hotel` | Haitang Bay / Yalong Bay / Dadonghai hotels | `986` | `0.75%` | `facade_resort_hotel` | 6–12F wide resort terraces + warm amber night glow |
| 11 | `historic_qilou` | Strictly old-town core (Guangming/Jiefang corridor) | `186` | **`0.14%`** | `facade_old_sanya_tiled` | 3F colonnade + pitched tile roof *(R3.6 bogus `43.6%` permanently corrected!)* |
| 12 | `education` | Schools, campuses, colleges | `99` | `0.08%` | `facade_commercial_civic` | 4–5F horizontal classroom glazing + parapet |
| 13 | `public_civic` | Civic halls, cultural & municipal buildings | `33` | `0.03%` | `facade_commercial_civic` | 3–5F stone/curtain-wall facade |
| 14 | `medical` | Hospitals & district clinics | `29` | `0.02%` | `facade_commercial_civic` | 5–8F clean glazed clinical facade |
| 15 | `transport_hub` | Terminals, HSR stations, coach hubs | `26` | `0.02%` | `facade_commercial_civic` | Wide-span concourse + dedicated hero landmarks |
| 16 | `commercial_mall` | Shopping malls & duty-free podiums | `26` | `0.02%` | `facade_commercial_civic` | 3–5F curtain wall + dedicated Haitang Duty-Free |

---

## 2. Height Provenance Transparency
- **Measured OSM Height / Floor Levels**: **`11,604` buildings (`8.83%`)** (`11,589` `osm_levels_measured` + `15` `osm_height_measured`).
- **Typology-Inferred Height**: **`119,750` buildings (`91.17%`)** — explicitly tagged `typology_inferred` in `r5_gis_fusion_audit.json` so consumers always distinguish measured vs inferred heights.
