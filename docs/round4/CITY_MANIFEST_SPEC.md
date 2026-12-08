# Hainan Online · Round 4 — City Manifest Specification (`CITY_MANIFEST_SPEC.md`)

**Schema File**: `packages/haiworld-sdk/city-manifest.schema.json`  
**Validator CLI**: `node packages/haiworld-sdk/validate-city-manifest.mjs <path-to-city-manifest.json>`  
**Reference Production Manifest**: `cities/sanya/city-manifest.json` (`official_city`)  
**Reference Test Manifest**: `examples/city-integration/test-harbor-city/city-manifest.json` (`synthetic_test_module`)

---

## 1. Purpose & Design Invariants

Every city joining **Hainan Online** declares its geographic footprint, shared-core dependencies, city-exclusive assets, road/rail/port connection nodes, spawn points, world pack URLs, and honest coverage transparency in a single machine-validated `city-manifest.json`.

**Five Non-Negotiable Rules**:
1. **Global WGS84 Grounding**: All origins, bounding boxes, spawns, and connection nodes use `EPSG:4326` longitude/latitude/altitude. Zero arbitrary local-only origins.
2. **Honest Module Classification**: `moduleKind` MUST be explicitly declared as `"official_city"`, `"community_city"`, or `"synthetic_test_module"`. Synthetic integration fixtures may NEVER masquerade as real cities or other authors' submissions.
3. **Strict Namespace Isolation**: Shared assets MUST start with `hainan-core:`; city-local assets MUST start with `<cityId>:` (e.g., `sanya:hero_guangming_plaza`). Cross-city asset ID collisions are rejected at registration time.
4. **Honest Coverage Transparency**: Every city manifest MUST publish its real data coverage counts (OSM buildings, roads, DEM resolution, core handcrafted areas vs procedural outer tiles) inside `coverageTransparency`.
5. **License Auditability**: Every manifest declares data, asset, and code licenses (e.g., `ODbL-1.0` for OpenStreetMap, `CC0-1.0` for Poly Haven textures, `MIT` for runtime code). Non-commercial (`CC BY-NC`) data is banned from runtime manifests.

---

## 2. Top-Level Schema Fields (`schemaVersion: "1.0.0"`)

| Field | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `schemaVersion` | `string` (`"1.0.0"`) | Yes | Semantic schema version enforced by validator |
| `cityId` | `string` (`^[a-z0-9-]+$`) | Yes | Globally unique lowercase slug (e.g., `sanya`, `haikou`, `test-harbor-city`) |
| `displayName` | `{ zh: string, en: string }` | Yes | Localized city display names |
| `moduleKind` | `enum` | Yes | `"official_city" \| "community_city" \| "synthetic_test_module"` |
| `author` | `{ name, org?, contact?, repository? }` | Yes | Author attribution and source repository |
| `version` | `string` (semver) | Yes | City module release version |
| `originAnchor` | `{ lon, lat, altM }` | Yes | WGS84 anchor for local ENU tangent plane (`geo-engine`) |
| `boundingBox` | `{ minLon, minLat, maxLon, maxLat }` | Yes | Full geographic envelope validated inside Hainan bounds (`108.0–111.5°E`, `18.0–20.3°N`) |
| `districts` | `Array<{ id, nameZh, nameEn, osmRelationId?, buildingCount }>` | Yes | Administrative subdivisions and real building counts |
| `spawnPoints` | `Array<{ id, name, lon, lat, altM, headingDeg, default? }>` | Yes | Validated player arrival points (must be unobstructed) |
| `connectionNodes` | `Array<{ id, type, corridor, lon, lat, targetCityId?, targetNodeId? }>` | Yes | G98 Ring Expressway, Hainan High-Speed Rail, ferry/marina, or airport links |
| `worldPacks` | `{ basePackUrl, hdPackUrl?, gisIndexUrl, demUrl? }` | Yes | Relative URLs for Local World 2.0 streaming and offline caching |
| `sharedAssetRefs` | `string[]` (`hainan-core:*`) | Yes | Shared characters, vehicles, nature, and PBR materials deduplicated across cities |
| `localAssets` | `Array<{ id, path, license }>` | Yes | City-exclusive landmarks (`<cityId>:*`), interiors, and regional props |
| `coverageTransparency` | `object` | Yes | Machine-readable 7-level real coverage metrics (buildings, roads, DEM, tiles, interiors) |
| `licenses` | `{ gisData, textures, models, code }` | Yes | Explicit open-license provenance |

---

## 3. Validation Command & Verified Results

```bash
node packages/haiworld-sdk/validate-city-manifest.mjs cities/sanya/city-manifest.json
# -> { "valid": true, "cityId": "sanya", "moduleKind": "official_city", "errors": [] }

node packages/haiworld-sdk/validate-city-manifest.mjs examples/city-integration/test-harbor-city/city-manifest.json
# -> { "valid": true, "cityId": "test-harbor-city", "moduleKind": "synthetic_test_module", "errors": [] }
```
