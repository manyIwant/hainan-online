# HAINAN ONLINE · ROUND 5 — Multi-Author Collaboration & Governance Proposal (`AUTHOR_COLLABORATION_PROPOSAL.md`)

> **Status**: **Open Collaboration Proposal (Draft for Discussion)**. This document represents a technical & licensing proposal for future Hainan city authors (e.g., Haikou, Wenchang, Wanning, Qionghai, Danzhou, Lingshui). It does **NOT** make binding commitments on behalf of any external author without their explicit written consent.

---

## 1. Core Respect Principle: Author Autonomy First

Joining **Hainan Online** should feel like plugging a sovereign city into an island-wide highway and rail network — **never** surrendering authorship, artistic direction, or technology choice:
- **No Engine Rewrite Mandate**: Authors keep their preferred rendering stack (Three.js WebGL2/WebGPU, procedural workers, Blender GLBs, or custom HUDs) and connect via the thin **HAIWORLD Adapter Layer** (`packages/haiworld-sdk/adapters.ts`).
- **Full City Ownership & Attribution**: Each city's `city-adapter-manifest.json` displays prominent author attribution, repository link, and copyright notice on entry, loading cards, and the island map.
- **Independent Release Cadence**: Each city manages its own semantic version (`1.0.0 -> 1.1.0`), CDN/world-pack bundle, and save-migration hook (`SaveAdapter.migrateCityVersion()`) without waiting for Sanya's release train.

---

## 2. Minimal Technical Onboarding Contract

To connect a city cleanly to Hainan Online, a partner module provides only:
1. **Valid `city-adapter-manifest.json`** (`schemaVersion: "1.1.0"`) declaring `cityId`, `coordinateSystem`, WGS84 `originAnchor`, `capabilities`, `sharedAssetRefs` (`hainan-core:*`), and `connectionNodes` (G98 Expressway / Hainan Ring HSR / Ferry / Airport).
2. **Namespace Hygiene**: All city-exclusive asset IDs and save keys stay scoped under `<cityId>:*` (`0` collisions with `sanya:*` or `hainan-core:*`).
3. **Clean License Provenance**: Every publicly distributed runtime asset or GIS layer in the federated pack declares its open/permitted license (strictly excluding unlicensed or `CC BY-NC` assets from commercial/public bundles unless explicitly agreed).
4. **Automated Compatibility Check**: Passes `node tests/test_haiworld_r5_adapters.mjs` (coordinate conversion, deduplication, capability degradation, save isolation, exit/re-entry lifecycle).

---

## 3. Shared Core Contributions, Joint Distribution & Clean Exit

| Governance Area | Proposed Mechanism |
| :--- | :--- |
| **Shared Asset Pool (`Hainan Core`)** | Completely optional. Authors may consume `hainan-core:*` characters/vehicles/flora to save download bandwidth, or contribute CC0/MIT assets back to `Hainan Core` with credit. Private/exclusive city landmarks stay 100% owned by their author. |
| **Capability Degradation** | Cities missing interiors, missions, or multiplayer simply set those capability flags to `false`; the host shell adapts cleanly without penalty. |
| **Maintenance Responsibility** | Each author maintains their own city module and manifest; the Hainan Online core maintainers maintain `geo-engine`, `haiworld-sdk`, `hainan-core`, and backward compatibility across minor protocol versions. |
| **Clean Exit & Migration Right** | Because every city's assets, code, and `isolatedCityData[cityId]` save namespace remain decoupled, any author may delist or fork their city module at any time with zero lock-in; player saves retain a clean portable backup. |
