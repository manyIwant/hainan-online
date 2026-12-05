# MacBook Air M5 / Apple Silicon Live WebGPU & WebGL2 Verification Guide

> **Engineering Honesty Notice**: Cloud VM headless browser verification runs on CPU SwiftShader (no hardware GPU), so real 60 FPS frame-time benchmarks MUST be verified on native hardware such as MacBook Air M5 (Apple Silicon unified memory GPU).

## Quick Launch (1 Command)

```bash
git clone -b experiment/city-forge-v3-modeling https://github.com/manyIwant/hainan-online.git
cd hainan-online/runtime
npm install
npm run dev
```

## Two Live Verification Endpoints

1. **MODEL INSPECTOR (3D Asset QA Room)**:
   - Open `http://localhost:4173/inspector.html`
   - Inspect all **92+ registered real project GLBs** directly:
     - **Landmarks**: Phoenix Island V3 Ensemble + 5 independent spline-lofted towers (`phoenix_tower_01`..`05`) with live **V3 vs V2 Baseline** toggle & Wikimedia CC0 **Ref Photo** overlay!
     - **Showcases**: Showcase A (`showcase_a_coconut_corridor`) & Showcase B (`showcase_b_jiefang_oldtown`)!
     - **Archetypes (24)**: All 12 authentic Sanya / Southern China typologies + structural Variant B + `LOD0/LOD1/LOD2` + `Collision` hull!
     - **Modular Kit (25)**: Every door, window, security grille 防盗网, breeze-block balcony 花格砖, AC condenser, roof stainless tank, solar water heater, signboard & Qilou pediment!
     - **Flora V3 (10)**: 3 organic coconut stages, Banyan v3, 小叶榄仁 (*Terminalia mantaly*), 大王椰子 (Royal Palm), 旅人蕉 (Traveler's Palm), 散尾葵 (Areca), 三角梅 (Bougainvillea), coastal shrub & reef rocks!
     - **Street Kit (18)**: CN traffic light, blue road sign, bus shelter, granite curb+drain, tree pit, utility cabinet, red fire hydrant, dual bin, bike rack, smart parking barrier, boardwalk railing & more!
   - Test hotkeys: `1` PBR · `2` Pure White Clay · `3` Wireframe · `4` World Normals · `5` UV Checker.
   - Click **Export PNG** to save instant verification captures.

2. **Full Sanya Open-World Runtime**:
   - Open `http://localhost:4173/index.html`
   - Verify WASD + mouse-look free roaming, 6 landmark camera presets, 3 lighting moods, draw calls (`< 120`), and steady 60 FPS on Apple Silicon Metal/WebGL2.
