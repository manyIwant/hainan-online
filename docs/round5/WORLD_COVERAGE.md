# HAINAN ONLINE · ROUND 5 — Full-Sanya World Coverage & G0–G5 Maturity Report (`WORLD_COVERAGE.md`)

**Audit Telemetry**: `cities/sanya/buildings/r5/r5_gis_fusion_audit.json`  
**Audit Maps**: `art-lab/review/round5/maps/r5_full_sanya_coverage_map.png` & `r5_data_gap_and_maturity_map.png`  
**64-Point Ground Proof**: `art-lab/review/round5/samples64/contact_sheet_{tianya,jiyang,haitang,yazhou}_16.png`

---

## 1. Honest G0–G5 Regional Maturity Breakdown (Fixed Denominator = `131,354` Buildings)

Per Round 5 Section 14, we strictly separate geographic coverage from architectural and living-city maturity — NEVER claiming G2 or G3 areas are G5 handcrafted playable districts:

| Maturity Level | Definition | Verified Building Count | Share of `131,354` | Representative Area / Districts |
| :---: | :--- | :---: | :---: | :--- |
| **G5 (Full Living Experience)** | Interactive shops/interiors (`4` core G4), 38 named citizens, Route 8 bus & yacht, missions, photo & save loops | **`662`** | `0.50%` | `1.11 km²` Sanya Bay Guangming Core (Tianya) — 100% preserved, zero shrinking |
| **G4 (Mature Urban & Landmark Corridors)** | Dedicated Blender landmarks (`12` total), concrete pads, plaza NPC activity, high-res corridor DEM, connected OSM roads, full PBR facades | **`2,776`** | `2.11%` | 650 m corridors around Phoenix Island, Airport, Tianya Haijiao, Luhuitou, Dadonghai, Sanya HSR, Yalong Bay, Haitang Duty-Free, Yazhou Ancient Gate & Nanshan |
| **G3 (Full Modular Architecture Coverage)** | Real fused footprint (`OSM + Zenodo CC-BY-4.0`), 16-class typology, 6 × 1024px PBR facade trim-sheet atlases, 3D pitched/parapet roofs, balcony trim, slope foundation skirts, collision bounds | **`127,916`** | **`97.38%`** | All remaining populated tiles across Jiyang (`42,040`), Tianya (`44,206`), Yazhou (`24,785`), and Haitang (`20,323`) |
| **G2 (Basic Explorable Terrain & Sparse Rural)** | Real z=12 SRTM mountain & coastal terrain (`0–1,326 m`) with sparse rural tracks/hamlets | Mountain/uninhabited tiles (`~2,100+ km²` of `2,470.86 km²`) | — | Northern rainforest ranges & unbuilt mountain slopes |
| **G1 / G0 (Data Gaps)** | Unmeasured heights (`91.17%`), post-2023 Yazhou Sci-Tech infill, disconnected island tracks (`3.81%` road nodes) | Logged in `DATA_GAP_REGISTER.md` | — | Explicitly disclosed; zero fabricated footprints |

---

## 2. Four-District Coverage Table (Strict Official OSM Boundary Clip)

| District | Official Area (km²) | Real Fused Buildings | Real OSM Roads | Dedicated Landmarks | 64-Pt Audit Samples |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **天涯区 (Tianya)** | `1,110.68` | **`44,206`** (`7,906` OSM + `36,300` Zenodo) | `3,550` | `4` (Phoenix Island, Coconut Pavilion, Airport, Tianya Haijiao) | `16` (`13` ordinary) |
| **吉阳区 (Jiyang)** | `553.66` | **`42,040`** (`14,388` OSM + `27,652` Zenodo) | `2,958` | `4` (Luhuitou, Dadonghai Arch, Sanya HSR, Yalong Totem) | `16` (`13` ordinary) |
| **崖州区 (Yazhou)** | `479.46` | **`24,785`** (`472` OSM + `24,313` Zenodo) | `728` | `2` (Yazhou Ancient Gate, Nanshan Plaza) | `16` (`14` ordinary) |
| **海棠区 (Haitang)** | `327.06` | **`20,323`** (`3,276` OSM + `17,047` Zenodo) | `1,252` | `2` (Sanya Intl Duty-Free, Haitang Coastal Arch) | `16` (`13` ordinary) |
| **Total Sanya** | **`2,470.86`** | **`131,354`** (`0` neighbor leakage) | **`8,488`** | **`12`** | **`64` (`53` = `82.8%` ordinary!)** |
