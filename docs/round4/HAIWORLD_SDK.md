# Hainan Online · Round 4 — HAIWORLD SDK & Multi-Author Architecture (`HAIWORLD_SDK.md`)

**Goal**: Make Sanya Online the first real, plug-and-play city module inside a unified **Hainan Online Federation**, enabling future authors to build Haikou, Wenchang, Wanning, Qionghai, Danzhou, or Lingshui independently and merge them cleanly without rewriting core engine code.

---

## 1. Monorepo Package Architecture

```
hainan-online/
├── packages/
│   ├── geo-engine/              # Unified WGS84 <-> ECEF <-> ENU <-> World + FloatingOriginController
│   ├── haiworld-sdk/            # JSON Schema + CLI validator (validate-city-manifest.mjs)
│   ├── hainan-core/             # Shared CrossCityPlayerStateV2 + core asset namespace contract
│   └── federation-runtime/      # Multi-city loader, shared-asset deduplicator, live transition engine
├── shared-assets/               # Canonical cross-city CC0 PBR materials, SkinnedMesh chars, vehicles, flora
├── cities/
│   └── sanya/                   # Official City Module #1 (city-manifest.json, real OSM/DEM data, 646 tiles)
└── examples/
    └── city-integration/
        └── test-harbor-city/    # Synthetic test module (explicitly tagged moduleKind: "synthetic_test_module")
```

---

## 2. Core Packages & APIs

### 2.1 `@haiworld/geo-engine` (`packages/geo-engine/index.ts`)
Eliminates local coordinate conflicts across all Hainan cities by anchoring every module to **WGS84 (`EPSG:4326`)**:
- `wgs84ToEcef(lon, lat, alt)` & `ecefToWgs84(x, y, z)` — exact WGS84 ellipsoid (`a = 6378137.0 m`, `f = 1/298.257223563`).
- `wgs84ToLocalEnu(lon, lat, alt, anchor)` & `localEnuToWgs84(east, north, up, anchor)` — local tangent plane in meters.
- `enuToThreeWorld(east, north, up)` & `threeWorldToEnu(x, y, z)` — canonical right-handed Y-up mapping (`X = East`, `Y = Up`, `Z = -North`).
- `haversineDistanceKm(a, b)` — exact great-circle distance between city connection nodes (verified `59.477 km` between Sanya Haitang G98 East and Test Harbor City G98 West).
- `FloatingOriginController` — rebases render-space origin whenever camera distance exceeds `2,000 m` to prevent 32-bit float jitter across Hainan Island (`~300 km` span).

### 2.2 `@haiworld/haiworld-sdk` (`packages/haiworld-sdk/`)
- `city-manifest.schema.json`: Formal JSON Schema (Draft 2020-12) governing `cityId`, `moduleKind` (`official_city | community_city | synthetic_test_module`), WGS84 `originAnchor` & `boundingBox`, `connectionNodes`, `spawnPoints`, `worldPacks`, `sharedAssetRefs`, `localAssets`, `coverageTransparency`, and `license`.
- `validate-city-manifest.mjs`: Zero-dependency Node.js CLI validator (`node packages/haiworld-sdk/validate-city-manifest.mjs <manifest.json>`) that checks schema conformance, Hainan WGS84 bounds (`108.0–111.5°E`, `18.0–20.3°N`), ID namespace hygiene, and connection node integrity.

### 2.3 `@haiworld/hainan-core` (`packages/hainan-core/playerState.ts`)
- Defines `CrossCityPlayerStateV2` (`schemaVersion: 2`): `activeCityId`, `wgs84Position`, `moneyCny`, `inventory[]`, `activeCharacterAssetId`, `activeVehicleAssetId`, `weatherPreference`, `visitedCities[]`, `completedTasks[]`.
- `serializeCrossCityState()` / `deserializeCrossCityState()` guarantee zero loss of player wallet, inventory, appearance, or quest history across city borders.

### 2.4 `@haiworld/federation-runtime` (`packages/federation-runtime/index.ts`)
- `registerCity(manifest)` — registers validated city modules and indexes their `sharedAssetRefs` and `connectionNodes`.
- `deduplicateSharedAssets()` — computes global reference counts for `hainan-core:*` assets so shared characters, vehicles, and materials are downloaded and cached **once** across all installed cities (`30` total references across Sanya + Test Harbor City -> `22` unique assets, `8` duplicates eliminated).
- `transitionToCity(targetCityId, connectionNodeId, playerState)` — executes live cross-city handoff, validates target spawn & local asset readiness, logs great-circle travel distance, and preserves `CrossCityPlayerStateV2`.

---

## 3. Automated Verification (`tests/test_haiworld_federation.mjs`)

Running `node tests/test_haiworld_federation.mjs` executes 4 automated contract suites (all **4/4 PASS**):
1. **Geo-Engine Round-Trip Precision**: WGS84 -> ECEF -> ENU -> Three.js World -> WGS84 round-trip error `< 1e-6` degrees (`< 0.1 m`) across Sanya Bay, Haitang Bay, and Haikou.
2. **City Manifest Validation**: Both `cities/sanya/city-manifest.json` (`official_city`) and `examples/city-integration/test-harbor-city/city-manifest.json` (`synthetic_test_module`) pass with `0` errors; malformed manifests are cleanly rejected.
3. **Shared-Core Asset Deduplication**: Verifies `8` duplicate `hainan-core:*` references between Sanya and Test Harbor City collapse into single shared pointers.
4. **Live Round-Trip State Preservation**: Transitions player (`¥488`, `3` inventory items, `hainan-core:r4_char_player`) from `sanya` -> `test-harbor-city` (`59.477 km`) -> `sanya` with `100%` state preservation and `0` namespace collisions.
