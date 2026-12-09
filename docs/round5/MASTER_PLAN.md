# HAINAN ONLINE · ROUND 5 (`PROJECT REAL SANYA`) — MASTER PLAN (`MASTER_PLAN.md`)

**Branch**: `experiment/round5-real-sanya` (branched cleanly from `experiment/round4-project-sanya` @ `b85b3994233c72d0ee4e138d6be26571da1425da`)  
**Protected Guardrails**: `main` branch and protected directories (`runtime/`, `city_forge/`, `assets/`, `data/`) remain untouched; the `1.11 km²` Sanya Bay living core and all Round 2/3/3.5 gameplay systems are preserved without shrinking.

---

## 1. Historical Score Baseline Restoration (Fixed Score Ledger)

Per Round 5 Section 1 governance, we restore the exact original Round 3.6 certified independent audit baseline (`docs/round36/FINAL_VERDICT.md` @ `6733601f5597c439e3a828380184794ad4364ba3`) and classify Round 4's self-reported figures strictly as **unverified developer self-assessments**:

| Milestone & Git SHA | Evaluation Authority | Pure Art | World Authenticity | Gameplay & UX | Tech & Perf | Coverage Maturity | Federation Maturity |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Round 3.6** @ `6733601f` | **Independent Final Audit (Certified Baseline)** | **`46.5`** | **`43.0`** | **`68.0`** | **`71.0`** | N/A | N/A |
| **Round 4** @ `b85b3994` | Developer Self-Assessment *(Unverified / Pending Independent Audit)* | `63.0*` | `71.0*` | `81.0*` | `86.0*` | `68.0*` | `79.0*` |
| **Round 5** @ HEAD | Independent Round 5 Audit (see `INDEPENDENT_ART_REVIEW.md`) | See Review | See Review | See Review | See Review | See Review | See Review |

*Never blend these 6 independent scores into a single average.*

---

## 2. Eight-Phase Execution Architecture

| Phase | Scope | Concrete Round 5 Deliverables |
| :---: | :--- | :--- |
| **Phase 0** | Baseline Freeze & License Audit | Branched `experiment/round5-real-sanya`; verified 386 LFS assets; conducted read-only architectural study of private Nanning archive (`README.md` respected — zero redistribution) |
| **Phase 1 (5A)** | Geographic Data Completeness | Official 4-district OSM polygon clip (`2,470.86 km²`, `28,046` neighbor-county buildings clipped out); fused **131,354 real buildings** (`OSM ODbL-1.0` + `Overture 2026-11-18.0 / Zenodo 8174931 CC-BY-4.0`, Yazhou `472 -> 24,785`); 77-tile AWS Terrarium z=12 (`SRTM 30m`) multi-tier DEM; `66,768`-node connected OSM road graph (`96.19%` main component) |
| **Phase 2–3 (5B)** | Full-City Modular Architecture Factory | 16 authentic Sanya typologies + **6 × 1024px PBR Facade Trim-Sheet Atlases** (`Albedo + Normal + Roughness + Emissive`, `0.46 MB` WebP) + 3D pitched terracotta roofs, parapet caps, cantilevered balcony trim, and slope foundation skirts across ALL 131,354 buildings (zero outer white boxes!) + Global HLOD Skyline (1 draw call) |
| **Phase 4 (5C/5F)** | 12 Sanya Landmarks & Craft Upgrade | **11 new dedicated Blender 4.0.2 Meshopt+WebP landmarks** (`1.90 MB` total, `100%` UV/PBR) + Phoenix Island across all 4 districts; refined character hip/shoulder skinning weights (`10/10` SkinnedMesh) & sculpted 14-station aerodynamic sedan/taxi/SUV profiles; cured Guangming Store proud balcony & Art Lab shadow acne |
| **Phase 5 (5D/5E)** | Continuous Sanya World & Regional Life | Verified continuous Dijkstra traversal across **3 inter-district OSM routes (`97.19 km`)**; floating-origin rebasing & tile disposal; ecosystem-driven roadside tropical flora (coastal palms vs inland banyans) & landmark plaza living activity |
| **Phase 6 (LW 3.0)** | Local World 3.0 & Hardware Perf | Measured **`33.48 MB`** complete runnable Full Real Sanya Beta pack (well under 50 MB ceiling!) + `30 / 50 / 80 / 100+ MB` measured tier analysis; full 14-step multi-district offline + online recovery verification; Apple Silicon M5 10-scenario harness (`UNVERIFIED / PENDING`) |
| **Phase 7 (5G)** | Multi-Author Adapters & Art Lab 4.0 | `packages/haiworld-sdk/adapters.ts` (`CoordinateAdapter`, `SharedAssetResolver`, `InputAdapter`, `SaveAdapter`, `CityCapabilityRegistry`); genuinely heterogeneous Z-up `alt-arch-port-town` (`synthetic_independent_adapter_test`, `5/5` tests PASS); **Art Lab 4.0** (`artlab4.html`, 8 production studios incl. Defect Atlas) |
| **Phase 8** | Independent QA & 64-Point Audit | 64 ground-level pedestrian samples across all 4 districts (`>=62.5%` ordinary uncurated areas), continuous low-FPS cloud capture video (honestly labeled!), 21 docs under `docs/round5/`, and Draft PR #5 |
