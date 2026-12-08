# Hainan Online · Round 4 — Author Integration Guide (`AUTHOR_INTEGRATION_GUIDE.md`)

**Audience**: Independent city authors, GIS engineers, and 3D environment artists building additional Hainan cities (e.g., **Haikou**, **Wenchang**, **Wanning**, **Qionghai**, **Danzhou**, **Lingshui**) to plug into **Hainan Online**.

---

## 1. Quick-Start: Build & Plug In a New City Module in 7 Steps

### Step 1 — Create Your Isolated City Directory
Never modify `cities/sanya/` or `packages/` for city-specific content. Create:
```text
cities/<your-city-id>/
├── city-manifest.json       # Required HAIWORLD manifest (schema 1.0.0)
├── terrain/                 # Real DEM binary (int16) + metadata JSON
├── gis/                     # Districts, roads, coastline metadata
├── tiles/                   # 2 km × 2 km JSON spatial building/road tiles + tile_index.json
└── assets/                  # City-exclusive landmarks only (prefixed "<your-city-id>:")
```

### Step 2 — Reuse `@haiworld/geo-engine` Coordinate Anchoring
Choose a central WGS84 `originAnchor` (`lon, lat, altM`) inside your municipality and convert all OSM polygons / DEM grids using `packages/geo-engine/index.ts` (`wgs84ToLocalEnu` -> `enuToThreeWorld`).
- Do **not** invent arbitrary local coordinates; `FederationRuntime` aligns your borders to Sanya and neighboring municipalities strictly through WGS84.
- Cities wider than `4 km` automatically inherit `FloatingOriginController` (`rebaseThreshold = 2000 m`).

### Step 3 — Reference `hainan-core:*` Shared Assets (Zero Duplication)
Instead of re-packaging generic characters, cars, buses, coconut palms, or asphalt/stucco textures, declare them in `sharedAssetRefs`:
```json
"sharedAssetRefs": [
  "hainan-core:r4_char_player",
  "hainan-core:r4_char_resident_m",
  "hainan-core:r4_char_resident_f",
  "hainan-core:r4_sedan",
  "hainan-core:r4_city_bus",
  "hainan-core:r4_hero_coconut_palm",
  "hainan-core:r4_hero_banyan"
]
```
`FederationRuntime.deduplicateSharedAssets()` automatically mounts these once from the shared `Hainan Core` local world pack.

### Step 4 — Author Only City-Exclusive Landmarks Under `<cityId>:*`
Every local landmark GLB must:
1. Pass `EXT_meshopt_compression` + `EXT_texture_webp` optimization (`asset-pipeline/compression/optimize_r4_glbs.mjs`).
2. Maintain `100%` UV coverage (`TEXCOORD_0`) and `100%` textured PBR materials using CC0 / openly licensed maps (no `CC BY-NC` assets).
3. Use `<your-city-id>:` asset IDs (e.g., `haikou:qilou_clocktower`, `wenchang:launch_pad_deck`).

### Step 5 — Declare Real Inter-City Connection Nodes
Connect your municipality to Hainan's real corridors:
- **G98 Ring Expressway** (`highway_corridor`) — e.g., connect Lingshui West directly to `sanya_g98_east_haitang` (`109.7662°E, 18.4265°N`).
- **Hainan Ring High-Speed Rail** (`rail_station`) — connect to `sanya_hsr_station` or `yacheng_hsr_station`.
- **Coastal Ferry / Marina** (`marina_port`) — connect to `sanya_visun_marina`.

### Step 6 — Validate Your Manifest & Run Integration Tests
```bash
# 1. Validate schema, WGS84 bounds, namespaces & license fields
node packages/haiworld-sdk/validate-city-manifest.mjs cities/<your-city-id>/city-manifest.json

# 2. Verify live federation transition & player-state preservation
node tests/test_haiworld_federation.mjs
```

### Step 7 — Visual Inspection in Art Lab 3.0
Open `artlab3.html` -> **Studio 12 (Federation Studio)** to verify:
- Your city registers with `0` manifest or namespace errors.
- Shared asset deduplication count increments cleanly.
- Live round-trip transition `sanya -> <your-city-id> -> sanya` preserves player wallet (`moneyCny`), inventory, active character skin, and arrival spawn altitude.

---

## 2. Reference Template

Inspect `examples/city-integration/test-harbor-city/city-manifest.json` (`moduleKind: "synthetic_test_module"`) as a minimal, working integration template. Copy it to `cities/<your-city-id>/city-manifest.json`, change `moduleKind` to `"community_city"`, populate your real OSM/DEM data and `coverageTransparency`, and submit a Draft PR for federation QA.
