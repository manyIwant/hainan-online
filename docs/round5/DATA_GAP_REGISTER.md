# HAINAN ONLINE · ROUND 5 — Geographic Data Gap Register (`DATA_GAP_REGISTER.md`)

**Visual Map**: `art-lab/review/round5/maps/r5_data_gap_and_maturity_map.png`  
**Audit JSON**: `cities/sanya/buildings/r5/r5_gis_fusion_audit.json`

---

## 1. Root Cause Investigation: Why Round 4 Yazhou Had Only `597` Buildings

Round 5 executed a full forensic trace on `cities/sanya/gis/raw/sanya_full.geojsonseq`:
1. **Not a parser bug**: Direct OSM extraction strictly inside `osm_r5401301` (Yazhou District) contains only **`472`** building polygons (`597` in Round 4 only because `125` neighboring Ledong County buildings leaked into Yazhou via nearest-centroid bbox fallback!).
2. **True Cause — Volunteer OSM Mapping Deficit**: OpenStreetMap contributors heavily mapped Jiyang (`14,388`) and Tianya (`7,906`) tourist cores, leaving rural/suburban Yazhou massively under-mapped (`472` buildings across `479.46 km²`).
3. **Round 5 Cure**: Fusing Overture Maps `2026-11-18.0` (`doi:10.5281/zenodo.8174931`, verified **`CC-BY-4.0`**) increased Yazhou's strictly-clipped real building coverage from **`472` to `24,785` (`52.5×` gain)** and raised full-municipality Sanya coverage from **`26,042` OSM-only to `131,354` fused real buildings**!

---

## 2. Explicit Remaining Geographic Data Gaps (Honest Register)

| Gap ID | Affected Scope | Quantitative Impact | Root Cause | Mitigation & Future Path |
| :--- | :--- | :---: | :--- | :--- |
| **`GAP-HEIGHT-01`** | All 4 districts (`119,750 / 131,354` buildings) | **`91.17%`** unmeasured height (`8.83%` = `11,604` buildings have measured OSM height/levels) | Zenodo `8174931` provides high-quality 2D vector footprints without height attributes; `GBA.Height` is `CC BY-NC 4.0` (excluded) | Typology-driven authentic Sanya floor defaults tagged explicitly as `typology_inferred` |
| **`GAP-TEMPORAL-02`** | Yazhou Bay Science & Technology City (`18.34°N, 109.16°E`) & Haitang infill | Post-2023 construction clusters partially missing | Zenodo `8174931` publication date is `2023-07-22`; OSM updates lag rapid new-town construction | Track newer Overture Maps quarterly releases (2027+) with `CC-BY-4.0`/`ODbL` provenance |
| **`GAP-MSML-03`** | Mainland China / Hainan | `0` polygons from Microsoft Global ML Buildings | Confirmed `0` Sanya quadkeys (`132211212/213/302`) in `dataset-links.csv` | Replaced cleanly by Overture Maps `2026-11-18.0` / Zenodo `8174931` |
| **`GAP-ROAD-04`** | Remote mountain tracks & disconnected island hamlets | `3.81%` of drivable road graph nodes (`2,545 / 66,768` nodes) sit outside the main `96.19%` connected component | Isolated island roads (Xidao/Wuzhizhou) and unlinked mountain farm tracks in OSM | Documented honestly in `ROAD_CONTINUITY.md`; ferries/trails planned for Round 6 |
| **`GAP-DEM-05`** | Meter-scale road embankments, underpasses, and sea walls | Native `SRTM 30m` z=12 posting (`~35–80 m` in corridors, `~150 m` macro) | Open global DEMs (`SRTM`/`Copernicus 30m`) cannot resolve 1 m curbs or overpass decks | Per-building `foundation_skirt_m` (avg `2.17 m`, max `18.0 m`) + road ribbons conform smoothly to DEM |
| **`GAP-INTERIOR-06`** | Walk-in building interiors | `4` core G4 interiors + `2` regional scalable archetypes vs `131,354` city buildings | Handcrafting 131K interiors is infeasible in browser budgets | Scalable archetype-driven interiors documented in `CITY_LIFE_REPORT.md` |
