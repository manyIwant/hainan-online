# HAINAN ONLINE · ROUND 5 — HAIWORLD Multi-Author Adapter Architecture (`FEDERATION_ADAPTERS.md`)

**Core Implementation**: `packages/haiworld-sdk/adapters.ts`  
**Automated Test Suite**: `tests/test_haiworld_r5_adapters.mjs` (**`5 / 5 PASS`**)  
**Heterogeneous Test Module**: `examples/city-integration/alt-arch-port-town/` (explicitly tagged **`moduleKind: "synthetic_independent_adapter_test"`** — NOT a real external Haikou author!)

---

## 1. Architectural Lessons from Read-Only Cross-Engine Study

A read-only architectural review of an authorized independent Chinese open-world web city study (`hainan-online-research`, strictly non-redistributed) highlighted six real-world incompatibilities that any practical multi-author Hainan federation MUST bridge instead of forcing authors to rewrite their engines:
1. **Projection & Axis Diversity**: Independent cities may use spherical equirectangular local meters, UTM Zone 49N Z-up, GCJ-02/BD-09 offsets, or local tangent planes without floating-origin rebasing.
2. **Heterogeneous Asset & Procedural Pipelines**: One author may export Blender Meshopt GLBs while another synthesizes buildings/facades/vehicles procedurally via Web Workers and compressed `.bin.gz` / declarative JSON parcels.
3. **Divergent Input & Camera Stacks**: Some cities use `PointerLock` + custom gamepads + multimodal climbing/metro controls; others use free-orbit or third-person roaming.
4. **Incompatible Save Backends**: Offline-first local JSON/IndexedDB vs server-authoritative WebSocket/REST account profiles.
5. **Unequal Feature Sets**: One city may support 40 vehicles and multiplayer plazas while another has no walk-in interiors or no multiplayer.

---

## 2. Implemented HAIWORLD SDK Adapter Interfaces (`packages/haiworld-sdk/adapters.ts`)

| Adapter | Responsibility | Concrete Bridge Implemented in Round 5 |
| :--- | :--- | :--- |
| **`CoordinateAdapter`** | Bidirectional local <-> canonical WGS84/ENU conversion | Supports `wgs84_ecef_enu_yup`, `spherical_equirectangular_yup`, `utm_zone_49n_zup`, `local_offset_yup` |
| **`SharedAssetResolver`** | Cross-city `hainan-core:*` deduplication & `<cityId>:*` namespace hygiene | Rejects invalid prefixes; deduplicated `6` shared refs across `sanya` + `alt-arch-port-town` (`29 -> 23`) |
| **`InputAdapter`** | Semantic action mapping (`move`, `look`, `interact`, `boardVehicle`, `cameraCycle`, `toggleMap`) | Isolates per-city keybindings & focus handoff |
| **`SaveAdapter`** | Portable `CrossCityPlayerStateV2` + isolated `isolatedCityData[cityId]` + version migration | `createEnvelope()` & `migrateCityVersion()` verified across independent `1.0.0 -> 1.1.0` city update without disturbing Sanya save data |
| **`CityCapabilityRegistry`** | Declares optional capabilities (`interiors`, `publicTransit`, `multiplayerSync`, `customUiOverlay`, `rendererTier`, `authMode`) | `getRuntimeFeatureProfile()` gracefully disables unsupported HUD prompts instead of blocking city integration |

---

## 3. Verified Heterogeneous Module Experiment (`alt-arch-port-town`)

Unlike Round 4's `test-harbor-city` (which shared Sanya's coordinate system and manifest layout), `examples/city-integration/alt-arch-port-town/` intentionally differs in **four architectural axes**:
- **Coordinate System**: `utm_zone_49n_zup` (Z-up Easting/Northing/Altitude) — converted live in `fullSanyaWorldStreamer.ts` via `CoordinateAdapter.toWgs84()` -> `wgs84ToWorld()`.
- **Building Format**: `procedural_json_parcels` (`parcels_zup.json`) instead of Sanya's 2 km tile arrays.
- **Capabilities**: `interiors: false`, `multiplayerSync: false`, `publicTransit: true`, `customUiOverlay: true` (preserving exclusive `tidal_clock_board` feature).
- **Save Isolation**: Independent `1.0.0 -> 1.1.0` schema migration leaves Sanya's `visitedLandmarks` and player wallet (`¥320`) untouched.

All 5 automated tests in `tests/test_haiworld_r5_adapters.mjs` passed (`< 0.01 m` Z-up -> WGS84 -> Y-up round-trip error), AND live 3D switching `sanya -> alt-arch-port-town -> sanya` is verified in `living.html`.
