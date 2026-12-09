# HAINAN ONLINE · ROUND 5 — Known Limitations & Environmental Boundaries (`KNOWN_LIMITATIONS.md`)

1. **Physical Apple Silicon M5 Performance (`UNVERIFIED / PENDING`)**:
   - All Round 5 cloud runs executed on headless Linux Chromium + ANGLE SwiftShader (CPU software rasterizer). Real Apple M5 60 FPS desktop verification requires running `asset-pipeline/validation/benchmark_apple_silicon_r5.mjs` on physical Apple Silicon hardware.
2. **Continuous Video Capture Framerate Boundary**:
   - Due to cloud SwiftShader CPU rendering (`419.81 s` for `40` frames), `art-lab/review/round5/walkthrough/r5_real_sanya_continuous_capture.mp4` (`978.9 KB`, `800×450`, `40` sequential frames @ `4.0 fps` = `10.0 s`) is explicitly classified and disclosed as a **`cloud_swiftshader_low_fps_technical_capture`** across all 4 districts & Alt-Arch adapter, NOT a real-time 30 FPS 5-minute Apple M5 desktop screen recording.
3. **Outer-District Ground Surface, Flora & Life Density (G3 vs G5)**:
   - While all `131,354` fused Sanya buildings now use real 6-class PBR architectural trim sheets, roofs, and skirts (eliminating white boxes), outer G3 districts outside the `1.11 km²` G5 core and `12` G4 landmark corridors still have untextured vertex-colored terrain ground between buildings, simplified instanced roadside tree geometry, and no 24-hour autonomous outer-district traffic/bus AI yet.
4. **Height & Temporal GIS Gaps**:
   - `91.17%` of fused buildings rely on `typology_inferred` floor counts (`8.83%` = `11,604` buildings have measured OSM height/levels). Post-2023 construction in Yazhou Bay Science & Technology City is partially absent from Zenodo `8174931` (`2023-07-22`). `GlobalBuildingAtlas` (`CC BY-NC 4.0`) remains strictly excluded.
5. **Axis-Aligned Building BBoxes & Macro vs Corridor DEM Delta**:
   - Compact outer-tile buildings currently extrude axis-aligned bounding boxes (causing occasional curb overhang near curved intersections) and sample Tier-2 corridor DEM while rendering the Tier-1 macro terrain mesh (causing 2/64 steep-peak camera clips and minor slope skirt gaps).
6. **Parametric Character & Stylized Landmark Fidelity**:
   - Characters still show a minor hip-waist hem crease at peak `Walk` stride; Luhuitou Peak sculpture and stylized landmarks (`lm_haitang_resort_arch`, `lm_nanshan_cultural_plaza`) are clean mid-poly architectural silhouettes rather than sculpted anatomical/CAD hero models.
7. **Synthetic Multi-Architecture Test Modules Only**:
   - Both `test-harbor-city` and `alt-arch-port-town` (`synthetic_independent_adapter_test`) are synthetic fixtures built inside this repo to test heterogeneous adaptation — no second external human author's live city repository has yet been onboarded.
