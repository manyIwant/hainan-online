# HAINAN ONLINE · ROUND 5 — Project Local World 3.0 Architecture & 14-Step Offline Proof (`LOCAL_WORLD_V3.md`)

**Packager**: `asset-pipeline/packaging/build_local_world_v3.mjs`  
**Service Worker**: `art-lab/realtime/public/sw-local-world.js`  
**Raw First-Visit Network Trace**: `art-lab/review/round5/network/r5_first_visit_network_trace.json`  
**14-Step Offline Proof**: `art-lab/review/round5/offline/r5_14step_offline_report.json` + `offline_yazhou_proof.png`

---

## 1. Strict Separation of Payload Metrics (Anti-Cheat Rule #14)

Round 5 strictly separates all four storage/transfer metrics so manifest size is NEVER conflated with first-visit transfer or runtime GPU memory:

| Metric | Measured Round 5 Value | What It Measures | Evidence File |
| :--- | :---: | :--- | :--- |
| **1. First-Visit Initial Network Transfer** | **`4.83 MB`** (`478` HTTP responses, `0` HTTP >= 400 errors) | Actual wire bytes transferred to boot `living.html` cold on Visit #1 (prior to background full-pack sync) | `network/r5_first_visit_network_trace.json` |
| **2. Complete Full-Sanya Beta World Pack (Disk)** | **`33.48 MB`** (`AppShell 1.26` + `HainanCore 9.53` + `SanyaPackV3 11.45` + `LegacyCore 11.24`) | Complete disk size of ALL 4 districts (`131,354` fused buildings, 77-tile z=12 DEM, 97 km roads, 11 landmarks, 10 SkinnedMesh chars, 7 vehicles, 6 PBR facade atlases, 4 interiors) | `world-pack/r5_local_world_v3_benchmark.json` |
| **3. Browser Persistent `CacheStorage` Footprint (All 524 Files Cached)** | **`30.43 MB`** (`524 / 524` Sanya v3 files + AppShell + Core, ~`0.91×` with browser compression — ZERO `2.1×` duplication!) | Real `navigator.storage.estimate().usage` measured after full pack preparation | `offline/r5_14step_offline_report.json` |
| **4. Runtime GPU Estimated VRAM** | **`546 – 584 MB`** | Uncompressed GPU textures, shadow maps, PMREM, and vertex/instance buffers in WebGL2 | `perf/r5_complete_audit_report.json` |

---

## 2. Full 14-Step Multi-District Offline Exploration Test (VERIFIED PASS!)

Executed cleanly in `asset-pipeline/validation/verify_r5_part3_altarch_and_offline.py` on a fresh Chromium profile:

| Step | Requirement | Verified Round 5 Outcome |
| :---: | :--- | :--- |
| 1–2 | Fresh browser profile + full first-visit network log | **PASS**: `4.83 MB` (`478` reqs, `0` errors) logged to `r5_first_visit_network_trace.json` |
| 3–4 | Download full `sanya-world-pack-v3-manifest.json` + verify integrity | **PASS**: **`524 / 524`** files cached (`11.45 MB` Sanya v3 pack, `30.43 MB` total browser storage, SW `activated`) |
| 5 | Enter live Sanya game | **PASS**: Ready, `115` SkinnedMeshes, `131,354` buildings indexed |
| 6–7 | Disconnect network (`ctx.set_offline(True)`) & close Tab 1 | **PASS**: `navigator.onLine === false` |
| 8 | Reopen brand-new tab completely offline | **PASS**: Booted in **`4.84 s`** offline (`0` network access) |
| 9–11 | Cross all 4 districts (`Tianya → Jiyang → Haitang → Yazhou`) + non-core tiles + landmarks offline | **PASS**: Streamed `7–9` local tiles/district + mounted `5` dedicated landmarks offline (`lm_coconut_dream_pavilion`, `lm_luhuitou_peak`, `lm_dadonghai_plaza`, `lm_haitang_dutyfree`, `lm_yazhou_ancient_gate`); visual proof saved in `offline_yazhou_proof.png`! |
| 12 | Test gameplay, photo & save offline | **PASS**: `offline_save_ok: true`, `offline_photo_ok: true` |
| 13 | Verify zero failed network requests & console errors | **PASS**: **`0` failed requests**, **`0` console errors** |
| 14 | Restore network & verify online recovery | **PASS**: `online_recovery_verified: true` |
