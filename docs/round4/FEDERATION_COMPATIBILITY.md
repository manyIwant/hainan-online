# Hainan Online · Round 4 — Federation Compatibility & Multi-City Test Report (`FEDERATION_COMPATIBILITY.md`)

**Test Suite**: `tests/test_haiworld_federation.mjs` + Art Lab 3.0 Studio 12 + Live Sanya Online `switchCityModule()`  
**Registered Modules Tested**:
1. `sanya` (`cities/sanya/city-manifest.json`, `moduleKind: "official_city"`) — Real 4-district Sanya OpenStreetMap + Terrarium DEM world.
2. `test-harbor-city` (`examples/city-integration/test-harbor-city/city-manifest.json`, `moduleKind: "synthetic_test_module"`) — **Explicitly marked synthetic integration test module** located 59.477 km east along the G98 corridor. It is **NOT** claimed to be a real city built by a second human author.

---

## 1. Compatibility Matrix & Verified Test Results

| Verification Check | Automated CLI (`test_haiworld_federation.mjs`) | Art Lab 3.0 Studio 12 (WebGL2) | Live Sanya Online Runtime | Status |
| :--- | :---: | :---: | :---: | :---: |
| WGS84 <-> ECEF <-> ENU <-> World precision | Max error `< 1e-6°` (`< 0.1 m`) | Verified | Verified | **PASS** |
| Floating Origin rebasing (`> 2,000 m`) | Verified (`FloatingOriginController`) | N/A | Active across 4 districts | **PASS** |
| Schema validation (`sanya` + `test-harbor-city`) | `valid: true, errors: []` (both) | Verified | Verified | **PASS** |
| Invalid manifest rejection (bad coords / collision) | Properly rejected | N/A | N/A | **PASS** |
| Shared `hainan-core:*` asset deduplication | `30 refs -> 22 unique` (`8` deduped) | `8` deduped verified (`10_studio12_federation_live.png`) | Active | **PASS** |
| Namespace collision check (`sanya:*` vs `test-harbor-city:*`) | `0` collisions | `0` collisions | `0` collisions | **PASS** |
| Live transition `sanya -> test-harbor-city` (`59.477 km`) | Passed | Passed | Verified live in 3D | **PASS** |
| Live return `test-harbor-city -> sanya` | Passed | Passed | Verified live in 3D | **PASS** |
| Player state persistence (`moneyCny: ¥488`, `3` items, character) | `100%` preserved | `100%` preserved | `100%` preserved | **PASS** |

---

## 2. Shared-Asset Deduplication Breakdown

Across the two registered modules (`sanya` referencing `22` shared assets; `test-harbor-city` referencing `8` shared assets):
- **Total raw references**: `30`
- **Unique `hainan-core:*` assets loaded**: `22`
- **Eliminated duplicate downloads/GPU buffers**: `8` (`r4_char_player`, `r4_char_resident_m`, `r4_char_resident_f`, `r4_sedan`, `r4_city_bus`, `r4_scooter`, `r4_hero_coconut_palm`, `r4_hero_banyan`).
- **Storage Implication**: When a second full city (e.g., Haikou) joins Hainan Online, it reuses the entire `12.31 MB` `Hainan Core` pack with zero re-download and only adds its own GIS tiles + city-exclusive landmarks.

---

## 3. Honest Federation Maturity Boundaries (What Is NOT Yet Built)

To keep federation claims 100% grounded:
1. **No Second Independent Author Yet**: `test-harbor-city` proves the technical contract works end-to-end inside this repository, but real cross-organization onboarding (external Git PRs, CI manifest bot, CDN hosting of third-party city packs) has not yet been tested with a second human author.
2. **Portal Transition vs Continuous Highway Driving**: Current `transitionToCity()` performs an instant validated connection-node handoff (updating WGS84 anchor, swapping local tile streamer, and preserving `CrossCityPlayerStateV2`), rather than continuous uninterrupted driving across 60 km of G98 countryside between Sanya and Lingshui.
3. **Cross-City Multiplayer Sync**: Federation currently runs purely client-side / local-first; multi-player state federation is out of scope for Round 4.
