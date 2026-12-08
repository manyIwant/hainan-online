# HAINAN ONLINE · Art Direction Lab 持久化项目交接文档（HANDOVER）

> **当前阶段**：`Round 4（PROJECT SANYA — 完整三亚世界重建 · 专业资产生产 · 多作者城市联合架构）云端建设完成 · 独立 4+2 分项评分（无混合总分）：Pure Art 63/100 · World Authenticity 71/100 · Gameplay UX 81/100 · Tech/Perf 86/100 · Full-World Coverage 68/100 · Cross-Author Federation 79/100；待物理 Apple M5 实机性能签字`  
> **Git 分支 / 远端**：`experiment/round4-project-sanya`（基于 `experiment/round36-authenticity` @ `9bcae62` ← `experiment/round35-substance` @ `6733601`）→ `https://github.com/manyIwant/hainan-online.git`（`main` 保持未改动；正式目录 `runtime/`、`city_forge/`、`assets/`、`data/` 保持零改动；Draft PR 不自动合并）  
> **最后更新**：2026-12-08  
> **原则**：本文档为单一权威交接源。任何云端或本地新会话接管时，请直接读取本文档、[`ROUND_LOG.md`](docs/ROUND_LOG.md)、[`docs/round4/FINAL_REPORT.md`](../docs/round4/FINAL_REPORT.md)、[`docs/round4/INDEPENDENT_VISUAL_REVIEW.md`](../docs/round4/INDEPENDENT_VISUAL_REVIEW.md)、[`docs/round4/LOCAL_WORLD_V2.md`](../docs/round4/LOCAL_WORLD_V2.md)、[`docs/round4/HAIWORLD_SDK.md`](../docs/round4/HAIWORLD_SDK.md) 与 [`docs/round4/KNOWN_LIMITATIONS.md`](../docs/round4/KNOWN_LIMITATIONS.md)。

---

## 1. 当前进度与状态总览

| 阶段 / 模块 | 状态 | 产物与说明 |
|---|---|---|
| **Round 0**（基建、参考图、Parity、V1 基线） | **DONE** | `art-lab/review/round0/{parity_board,parity_std_board,v1_baseline_board}.png`，18 张 Wikimedia 参考照（`refs/photos/PROVENANCE.json`），统一校准 `THREE.AgXToneMapping @ exposure=0.90` |
| **Round 1 · 实验 A–E（15 套方案）** | **DONE** | 135 PNG、36 MP4、83 JSON、15 份 `README.md`、29 个 GLB、36 张纹理/图集、9 张正式评审板、`AD_REVIEW_REPORT.md`、`UNIFIED_ART_DIRECTION.md` |
| **Round 2 · 统一城市切片（`city.html`）** | **DONE（云端 PASS）** | `400m × 300m` 三亚湾真实 GIS 城市切片；独立 AD H2 `4.05/5.0`、9/9 稳定性通过、Transfer `18.33 MB`、4 张评审板 + 3 段 HD 录像；后续轮次零回归保持完好 |
| **Round 3 · R3.0–R3.7 活城开放世界（`living.html`）** | **DONE（云端 PASS）** | `~1.11 km²` 连续三亚湾开放世界、4 座无缝 G4 室内、38 命名市民、8 路公交与游艇、三闭环与空间音频；独立 Cloud Gate H3 `4.15/5.0` PASS |
| **Round 3.5 · PROJECT SUBSTANCE** | **DONE（PR #2 Draft）** | 38 套初版 Blender GLB + Project Local World v1（`10.01 MB`）+ Art Lab 2.0；经 Round 3.6 独立取证指出 `0%` UV/纹理、`0/7` SkinnedMesh、零重载离线失败与 `2.1×` 缓存重复 |
| **Round 3.6 · PROJECT AUTHENTICITY** | **DONE（PR #3 Draft）** | 独立真机取证审计报告（`docs/round36/` 12 份文档）：剥离混合评分，诚实定级 Pure Art `41/100`、World Authenticity `52/100`、Gameplay `74/100`、Tech `78/100`，确立 Route B 专业资产重建路线 |
| **Round 4 · PROJECT SANYA（完整三亚 + 专业资产 + 联合架构）** | **DONE（Draft PR · 4+2 独立分项审验完成）** | **Stage 4A**：14 套 CC0 1.0 Poly Haven PBR 材质（`1.73 MB` WebP）+ **28 套 LOD0/LOD1（56 GLB，`10.56 MB` Meshopt `-31%`）**，二进制取证 **`100%` UV (`261/261`)、`100%` PBR 贴图 (`140/140`)、`10/10` 真 21 骨骼 `SkinnedMesh` 角色（每套 8 烘焙动画，`115` 运行时活跃蒙皮网）**、真挖空轮拱透明座舱载具（平地板 8 路公交）、气生根大叶榕与羽状椰树；**Stage 4B**：三亚四行政区全覆盖真实 OpenStreetMap（`27,970` 真实建筑、`10,604` 真实道路、`646` 块 2km 空间瓦片 `7.63 MB`）+ AWS/Copernicus Terrarium DEM（`0–1,326 m`）+ 真实建筑类型学（`historic_qilou` 由 `43.6%` 纠偏至 `1.9%`）+ `715/715` 核心建筑升级台账；**Stage 4C**：**Project Local World 2.0** 彻底修复 `AUTH-LW-001` 与 `AUTH-LW-002`（首访零重载直接断网新标签 **`4.52s` 启动、`0` 失败请求、`0` 报错、`18.81 MB` 零重复缓存**）+ `30/50/100/200 MB` 预算实验 + **Art Lab 3.0**（`artlab3.html` 14 实验室）+ 真画质分层（`performance` 砍 `-22.1%~-31.5%` Draw Calls）；**Stage 4D**：**HAIWORLD SDK**（`packages/{geo-engine,haiworld-sdk,hainan-core,federation-runtime}`、`cities/sanya/city-manifest.json`、`examples/city-integration/test-harbor-city/` 显式标注 `synthetic_test_module`），跨城切换 `sanya ↔ test-harbor-city`（`59.477 km`）与共享资产去重（消除 `8` 份重复）经 CLI + Art Lab 3.0 + 实时 3D 全部验证通过；完整交付 `docs/round4/` 18 份文档与连续实机录像 |
| **物理 Apple Silicon M5 实机性能签字** | **UNVERIFIED / PENDING** | 云端仅为 SwiftShader CPU WebGL2，**严禁伪造 M5 帧率**；待物理 Mac 执行 `node asset-pipeline/validation/benchmark_apple_silicon_r4.mjs`（脚本强制拒绝 SwiftShader） |

---

## 2. 本地 Apple M5 实机验收与运行指引

**严禁在本地 Apple M5 实机签字前修改 `main` 或覆盖正式目录 `runtime/`、`city_forge/`、`assets/`、`data/`。**

### 2.1 本地 Apple M5 一键预览与 Gate H3 实机签字步骤
```bash
# 1. 拉取 Round 3 分支与 LFS 二进制资产
git fetch origin experiment/round3-living-island
git checkout experiment/round3-living-island
git pull origin experiment/round3-living-island
git lfs pull

# 2. 安装依赖并校验 TypeScript + 生产构建
cd art-lab/realtime
npm install
npx tsc --noEmit
npm run build

# 3. 启动本地服务预览 Round 3 活城开放世界、Round 2 城市切片与评审门户
npx vite --host 127.0.0.1 --port 5190 --strictPort
# 浏览器打开：
#   Round 3 开放世界：http://127.0.0.1:5190/living.html
#   Round 3 专属评审：http://127.0.0.1:5190/review_r3.html
#   Round 2 城市切片：http://127.0.0.1:5190/city.html
#   统一评审门户：    http://127.0.0.1:5190/review.html

# 4. 另开终端执行 Apple M5 实机 Gate H3 性能签字（1600x900 DPR=1 Uncapped）
cd /path/to/hainan-online
node art-lab/tools/verify_r3_local_m5.mjs --url http://127.0.0.1:5190 --sample-sec 5 --soak-sec 60
```

### 2.2 Round 4 候选优化清单（非阻塞 P2）
1. 本地 Apple M5 执行 `verify_r3_local_m5.mjs` 与 `verify_r2_local_m5.mjs` 完成真机硬件签字。
2. 角色骨架与室内小道具由风格化几何升级为蒙皮/Blender 英雄资产；对齐 `sig_shengli` 视觉灯杆与停止线 X 坐标。
3. 共享 V1 CC0 `.jpg`（`12.99 MB`）转 WebP/KTX2，进一步压降首载至 `≤ 10 MB`。
4. 扩展 `1.11 km²` 边界以外增加柔化海天/远景天际线过渡。

---

## 3. Git 检查点、安全性、许可证与可移植性审计

- **仓库与分支**：`origin` = `https://github.com/manyIwant/hainan-online.git`，工作分支 `art-direction-lab`，`main` 保持 `155a9ad` 未改动、未强推。
- **跨平台可移植性**：所有工具脚本（`art-lab/tools/*.mjs`、`art-lab/tools/gen_inventory.py`、`art-lab/tools/capture_r2.py`、`art-lab/tools/build_round2_boards.py`、`art-lab/tools/verify_r2_local_m5.mjs`）已全部去除本地 macOS 绝对路径，兼容 Linux 云端与 macOS 本地运行。
- **安全性与资产完整性**：
  - 敏感信息 / 密钥扫描 `0` 命中；
  - Git LFS 全部 332 个资产均为真实二进制（`0` 指针残留）；
  - 单文件体积均远低于 GitHub 限制；
  - `.gitignore` 已屏蔽 `node_modules/`、`dist/`、`__pycache__/` 与 `art-lab/out/{round1,round2}/**/*.{mp4,webm,png}`（4 张高清评审板保留在 `art-lab/review/round2/` 并纳入 Git 追踪）。
- **许可证与来源合规**：见 [`art-lab/round2/PROVENANCE.json`](round2/PROVENANCE.json)（Round 2 全部 3D 资产、程序纹理与 WebP 衍生图均为自研原创；共享 PBR 为只读 Poly Haven CC0 1.0；GIS/DEM 为 OSM ODbL-1.0 / Overture CDLA-Permissive-2.0 / Copernicus ESA Free License）。

---

## 4. 清单与归档说明

- **Round 1 清单**：[`art-lab/out/round1/INVENTORY.json`](out/round1/INVENTORY.json) / [`INVENTORY.md`](out/round1/INVENTORY.md)（完整保留本地离线渲染盘点记录，云端未覆写）。
- **Round 2 清单**：[`art-lab/out/round2/INVENTORY.json`](out/round2/INVENTORY.json) / [`INVENTORY.md`](out/round2/INVENTORY.md)（通过 `python3 art-lab/tools/gen_inventory.py --round2-only` 生成，覆盖 `round2/`、`review/round2/` 与 `out/round2/`，含 SHA-256 与 PNG/WEBP/GLB/BLEND/JSON/MP4 完整性校验）。

---

## 5. Round 1 实机性能基线与统一美术方向备忘

### Apple M5 实机性能汇总（`1600×900 DPR=1 Uncapped`）
硬件：`ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version)`；硬预算红线：Uncapped p95 `≤ 16.7 ms`、GPU p95 `≤ 12.0 ms`、Calls `≤ 300/400`、Tris `≤ 2.0M`、VRAM `≤ 600 MB`、Download `≤ 40 MB`。

| 方案 | AD 结论 | FPS 区间 | 最坏 Uncapped p95 | 最坏 GPU p95 | Max Calls | Max Tris | VRAM (MB) | 首载 (MB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **A1** | **ADOPT**（附整改） | 168–240 | 16.3 ms | 18.81 ms | 66 | 73.5k | 80.0 | 26.56 |
| **A2** | PARTIAL / LOD1 | 148–241 | 19.5 ms | 20.61 ms | 30 | 1.4k | 224.0 | 44.16 |
| **A3** | REJECT | 115–401 | 14.4 ms | 16.55 ms | 11 | 46.6k | 0.0 | 0.69 |
| **B1** | **ADOPT**（附整改） | 470–534 | **2.9 ms** | **3.50 ms** | 45 | 325.1k | 137.3 | 13.99 |
| **B2** | REJECT | 97–366 | 29.3 ms | 46.36 ms | 39 | 267.6k | 168.0 | 17.85 |
| **B3** | REJECT 几何 | 116–363 | 15.6 ms | 30.76 ms | 44 | 530.0k | 73.3 | 6.69 |
| **C1** | **ADOPT** | 171–334 | 14.2 ms | **11.48 ms** | 30 | 250.4k | 72.7 | 7.71 |
| **C2** | PARTIAL (近岸) | 105–181 | 16.0 ms | 17.94 ms | 30 | 321.2k | 79.9 | 7.71 |
| **C3** | REJECT | 160–308 | 14.1 ms | 15.25 ms | 30 | 238.4k | 70.0 | 7.71 |
| **D1** | **ADOPT** | 382–536 | **6.7 ms** | **4.94 ms** | 47 | 81.6k | 53.9 | 4.01 |
| **D2** | HYBRID (L2–3) | 460–544 | **5.1 ms** | **4.66 ms** | 47 | 80.7k | 22.7 | 0.79 |
| **D3** | HYBRID (夜/昏) | 247–519 | 14.6 ms | 13.96 / **2.47 ms** | 52 | 82.8k | 24.0 | 0.75 |
| **E1** | **ADOPT CORE** | 124–345 | 16.2 ms | 14.30 ms | 40 | 50.9k | 58.7 | 0.50 |
| **E2** | REJECT | 143–336 | 16.6 ms | 28.06 ms | 40 | 49.7k | 68.2 | 5.78 |
| **E3** | HYBRID (云层) | 149–589 | 15.8 ms | 16.94 ms | 40 | 50.9k | 39.2 | 0.50 |

### 统一美术方向核心结论
1. **建筑（A1 + A2 LOD1 + D2 L2-3）**：A1 为近景标准；LOD1 WebP/KTX2 图集仅作中景；D2 作远景天际线；A3 淘汰。
2. **植被（B1 + R2 多树种套件）**：B1 3D 英雄椰树 + 路面 Decal 为核心；使用 R2 重建的 3 变体榕树、3 变体小叶榄仁、三角梅/蕨类、花岗岩树池与骑楼花箱替代方块灌木与低模树坨。
3. **海岸（C1 + 近岸 C2）**：C1 为主体；仅在视高 `y < 25m` 启用 C2 近岸焦散波浪；接入 E1 统一高度雾；C3 淘汰。
4. **地标（D1 + D3 夜间层）**：D1 凤凰岛为主体；D3 LED 仅在 `dusk`/`night` 开启并修复桥下过曝反光带。
5. **全天候光照（E1 核心 + E3 程序云）**：保留 E1 3 级 CSM + RainShelter + 平面水洼 + HeightFog + `AgX @ 0.90`，融合 E3 程序化热带积云穹顶；E2 离散 HDRI 淘汰。
