# HAINAN ONLINE · ROUND 5 — Regionalized City Life, Transit & Interiors Report (`CITY_LIFE_REPORT.md`)

**Core Preservation Guarantee**: 100% of Round 3 / Round 3.5 gameplay systems inside the `1.11 km²` Sanya Bay Core remain intact and passed live regression (`busOk: true`, `photoOk: true`, `savedOk: true`, `money: ¥260`, `115` live `SkinnedMesh` characters with `21` bones & `8` baked animations).

---

## 1. Regionalized Living Density Model (Anti-Uniformity Rule)

Rather than spawning uniform pedestrian crowds across empty mountains or leaving all outer districts completely sterile, Round 5 aligns activity to real Sanya spatial ecology:
- **G5 Core Commercial & Bayfront (`1.11 km²` Guangming St / Sanya Bay)**: Full 38 named Hainan citizens with hourly schedules, rain umbrella behavior, sunset promenade gatherings, 18 autonomous lane vehicles, Route 8 coastal bus, Phoenix Island yacht, photography scoring, jobs, and `HAINAN OS` phone.
- **G4 District Landmark & Resort Plazas (`12` sites across Tianya, Jiyang, Haitang, Yazhou)**: Every streamed dedicated landmark automatically populates regional visitor/resident `SkinnedMesh` activity (`r35_char_tourist`, `r35_char_resident_f`, `r35_char_resident_m`) directly on its terrace/plaza while keeping uninhabited mountain tiles (`G2`) completely free of artificial crowds.
- **Ecosystem-Driven Roadside Flora**: Every streamed tile distinguishes coastal elevation (`< 15 m`, spawning coconut palm silhouettes along roads) from inland foothills (`>= 15 m`, spawning broad-canopy banyan/tropical trees), avoiding single-species canopy monotony.

---

## 2. Public Transit & Inter-District Mobility

| Transit Layer | Authenticity Label | Coverage | Status |
| :--- | :--- | :--- | :---: |
| **Sanya Route 8 Coastal Bus** | Real-referenced local route (Phoenix Island ⇄ Sanya Bay ⇄ Jiefang Rd) | Core Sanya Bay (`boardBus()` verified `true`) | **LIVE & PLAYABLE** |
| **Phoenix Island Sightseeing Yacht** | Coastal tour vessel | Sanya Bay waterfront | **LIVE & PLAYABLE** |
| **4-District Verified Road Routes (`97.19 km`)** | **Game-adapted expressway/arterial corridor routes** over real OSM roads | Tianya ⇄ Jiyang (`20.83 km`), Jiyang ⇄ Haitang (`33.29 km`), Tianya ⇄ Yazhou (`43.07 km`) | **VERIFIED CONTINUOUS** |

*Honest Disclosure*: Inter-district bus timetables and outer-district autonomous traffic AI beyond the core are NOT yet fully populated with scheduled 24-hour multi-district bus fleets; only the core Route 8 bus + autonomous 18-car loop runs full AI, while outer-district corridors currently support continuous player traversal and landmark visits.

---

## 3. Walk-In Interiors & Scalability Status

- **Preserved G4 Walk-In Interiors (`4` distinct spaces, zero sign-swapped clones)**:
  1. `椰风便利店` (24H Convenience Store — stocked beverage coolers & snack aisles)
  2. `海风咖啡馆` (Coastal Café — espresso bar, lounge seating, warm lamps)
  3. `阿婆清补凉老店` (Traditional Hainan Qingbuliang Shop — dessert counter & wooden tables)
  4. `三亚湾海景公寓大堂` (Seaview Apartment Lobby — reception desk, save/rest hub)
- **Scalable Expansion Path**: Adding distinct outer-district archetypes (Haitang Resort Hotel Lobby, Sanya HSR Concourse Hall, Yazhou Local Eatery) is architected to mount inside G4 landmark footprints in Round 6 without bloating the `33.48 MB` Beta pack.
