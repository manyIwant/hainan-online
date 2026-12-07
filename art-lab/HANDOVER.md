# HAINAN ONLINE · Art Direction Lab 持久化项目交接文档（HANDOVER）

> **当前阶段**：`云端迁移交接检查点（Round 0 & Round 1 已完成；Round 2 完成 R2.1 GIS/分块、R2.2 资产/纹理/Blender离线渲染及 R2.3 部分实时底座，其余实时城市集成待云端续接）`  
> **Git 分支 / 远端**：`art-direction-lab` → `https://github.com/manyIwant/hainan-online.git`（`main` 保持在 `155a9ad` 未改动）  
> **最后更新**：2026-12-07  
> **原则**：本文档为单一权威交接源。任何云端或本地新会话接管时，请直接读取本文档、[`ROUND_LOG.md`](docs/ROUND_LOG.md)、[`AD_REVIEW_REPORT.md`](review/round1/AD_REVIEW_REPORT.md) 与 [`UNIFIED_ART_DIRECTION.md`](review/round1/UNIFIED_ART_DIRECTION.md) 恢复工作，无需重复执行 Round 1 或 R2.1–R2.2。

---

## 1. 当前进度与状态总览

| 阶段 / 模块 | 状态 | 产物与说明 |
|---|---|---|
| **Round 0**（基建、参考图、Parity、V1 基线） | **DONE** | `art-lab/review/round0/{parity_board,parity_std_board,v1_baseline_board}.png`，18 张 Wikimedia 参考照（`refs/photos/PROVENANCE.json`），统一校准 `THREE.AgXToneMapping @ exposure=0.90` |
| **Round 1 · 实验 A–E（15 套方案）** | **DONE** | 135 PNG、36 MP4（A–D 各 6×20s + E 补齐 12×10s `walk_*.mp4`）、83 JSON（80 份实机性能 + 3 份照片匹配误差）、15 份 `README.md`、29 个 GLB、36 张纹理/图集 |
| **Round 1 · 正式总评审板与本地入口** | **DONE** | `art-lab/review/round1/board_*.png`（9 张高清评审板）、`art-lab/realtime/review.html`（`src/review.ts` + `review/round1/manifest.json`） |
| **Round 1 · 独立 AD (H1) 评审与统一方向** | **DONE** | `art-lab/review/round1/AD_REVIEW_REPORT.md`、`art-lab/review/round1/UNIFIED_ART_DIRECTION.md` |
| **Round 2 · R2.1 GIS 管线与空间分块** | **DONE** | `art-lab/pipeline/city_pipeline.py`、`art-lab/round2/data/city_manifest.json`（47 核心建筑、668 外围建筑、18 条道路、10 条人行道、436 植被实例、281 城市家具、97 路面贴花）、`terrain_and_sdf.json`、`chunks/chunk_0..7.json`、`art-lab/cameras/R2.json` |
| **Round 2 · R2.2 程序纹理、3D 资产套件与 Blender 离线切片** | **DONE** | `art-lab/tools/gen_r2_textures.mjs` 生成 14 张原研程序化纹理（中文招牌/商铺图集、LOD1 立面 WebP 图集、榕树/榄仁/蕨类与三角梅叶簇、纯树皮与法线）；`art-lab/blender/r2_{flora_kit,urban_kit,city_scene}.py` 生成 10 个植被 meshopt GLB（`round2/assets/glb/flora/`）、11 个城市设施 meshopt GLB（`round2/assets/glb/urban/`）、3 份 `.blend` 源文件（`r2_flora_kit.blend`, `r2_urban_kit.blend`, `sanya_r2_slice.blend`）、`round2/PROVENANCE.json` 及 5 张离线 Cycles 验证渲染（`out/round2/`） |
| **Round 2 · R2.3 实时城市模块（部分）** | **IN PROGRESS (3/8)** | 已完成并通过 `npx tsc --noEmit` 校验：`art-lab/realtime/src/city/{types.ts,materials.ts,atmosphere.ts}` |
| **Round 2 · 尚未完成的实时城市集成（已按指令暂停于此）** | **PENDING (NEXT)** | 见下方第 2 节清单（R2.3 剩余场景模块、R2.4 交互模式与碰撞、R2.5 采图录像与 AD Gate H2 验收、R2.6 三亚全域扩张规划与评审页集成） |

---

## 2. 尚未完成的实时城市集成任务（云端续接清单）

接管后直接按以下顺序继续 Round 2（**不要修改 `main` / 正式目录 `runtime/` / `city_forge/` / `assets/` / `data/`**，直至 Gate H2 通过）：

1. **R2.3 剩余实时场景构建模块**：
   - `art-lab/realtime/src/city/ocean.ts`（C1 主体水体 + `y < 25m` 视高门控 C2 近岸焦散波浪 + 海天高度雾连续过渡）
   - `art-lab/realtime/src/city/buildings.ts`（LOD0 核心骑楼/自建房/商业住宅实几何 + 中文招牌/商铺图集 + LOD1 WebP 建筑合批 + 外围剪影/天际线）
   - `art-lab/realtime/src/city/floraAndStreet.ts`（椰树/榕树/榄仁/灌木实例化渲染、花岗岩树池、道路与人行道连续网格、路面贴花与 11 类城市家具实例化）
   - `art-lab/realtime/src/city/chunkManager.ts`（基于 `chunks/chunk_0..7.json` 的空间分块加载、可见性管理与 LOD 平滑切换）
   - `art-lab/realtime/src/city/controls.ts`（多模式控制器：步行 / 驾驶 / 自由 / 航拍）
   - `art-lab/realtime/src/cityMain.ts`、`art-lab/realtime/city.html` 并在 `art-lab/realtime/vite.config.ts` 注册 `city` 多页入口
2. **R2.4 可进入城市与连续状态系统**：
   - 第一人称自由步行（`WASD`）、自由驾驶、第三人称/自由摄影机、航拍预设；
   - 昼夜 24h 连续变化与 5 种天气状态（`sunny` / `overcast` / `dusk` / `post_rain` / `night`）；
   - 建筑轮廓与地形高度碰撞，从街道穿过商铺、滨海大道直达海边并远眺凤凰岛的连续体验（无场景切换）。
3. **R2.5 实机采图、录像、稳定性压测与 AD Gate H2**：
   - 4 相机（`walk_street` / `walk_coast` / `drive_boulevard` / `aerial_slice`）× 5 时段天气 = 20 张实时 PNG + `*.metrics.json`；
   - 3 段连续实机录像（`walk_street_to_beach.mp4`、`drive_boulevard.mp4`、`aerial_sunset.mp4`）；
   - 60 秒连续漫游内存/帧率稳定性压测（`art-lab/tools/soak_r2.mjs`）；
   - 生成 Round 2 高清评审板、`art-lab/review/round2/R2_PERF_REPORT.md` 与 `art-lab/review/round2/R2_AD_REVIEW_REPORT.md`。
4. **R2.6 规模化扩张方案与评审门户更新**：
   - 撰写 `art-lab/review/round2/EXPANSION_PLAN_SANYA.md`（从 400m×300m 向三亚全域扩张的 GIS/分块/LOD/内存管线路线）；
   - 在 `art-lab/realtime/review.html` / `src/review.ts` 增加 Round 2 评审页签。

---

## 3. Git 检查点、安全性、许可证与文件体量审计

- **仓库与分支**：`origin` = `https://github.com/manyIwant/hainan-online.git`，开发分支 `art-direction-lab`，`main` 保持在 `155a9ad` 未改动、未强推。
- **Git 提交链（`art-direction-lab`）**：
  1. `6a5e736`：`art-lab: round0 infrastructure + V1 baseline`
  2. `e500efc`：`art-lab: P0 uncapped perf, meshopt, standard lighting`
  3. `3a8faa2`：`art-lab: checkpoint recovered Round 1 A-E sources, assets, metrics, and inventory`
  4. `d03cf93`：`art-lab: complete Experiment E walk videos, READMEs, and refreshed Round 1 inventory`
  5. `3c0d521`：`art-lab: Round 1 review boards, browser portal, AD review report, unified direction, and handover`
  6. `3c130cd`：`art-lab(R2.1): build reusable GIS city pipeline, terrain/SDF, chunks, and R2 cameras`
  7. **Cloud Handover Checkpoint**（见最新 `git log -n 1`）：纳入 R2.1 更新脚本/清单、R2.2 全部源码/程序纹理/GLB/`.blend`、R2.3 首批 TS 模块、`round2/PROVENANCE.json`、`.gitignore` 强化与 `out/round{1,2}/INVENTORY.{json,md}`。
- **审计结论（交接前已核验）**：
  - **敏感信息 / 密钥**：文本正则与文件名扫描 `0` 命中（无 `.env`、`*.key`、`*.pem`、API Key 或 Token）。
  - **大文件**：Git 追踪文件最大为 `art-lab/experiments/A/A1/a1_shells.glb`（`10 MB`），Round 2 新增最大文件为 `art-lab/round2/blender/sanya_r2_slice.blend`（`3.4 MB`），均远低于 GitHub 50 MB / 100 MB 限制。
  - **缓存与临时文件**：`.gitignore` 已屏蔽 `node_modules/`、`**/node_modules/`、`runtime/dist/`、`art-lab/realtime/dist/`、`.vite/`、`__pycache__/`、`*.pyc`、`*.blend1`、`*.blend2`、`.DS_Store`、`*.log` 与 `art-lab/out/{round1,round2}/**/*.{mp4,webm,png}`。
  - **TypeScript 校验**：`cd art-lab/realtime && npx tsc --noEmit` 退出码 `0`。
  - **许可证与来源合规**：见 [`art-lab/round2/PROVENANCE.json`](round2/PROVENANCE.json)、[`art-lab/refs/photos/PROVENANCE.json`](refs/photos/PROVENANCE.json) 及 `art-lab/experiments/{B,C,D}/PROVENANCE.json`（Round 2 纹理与模型全部自研程序化生成；外部材质均为 Poly Haven CC0 1.0；GIS/DEM 为 OSM ODbL-1.0 / Overture CDLA-Permissive-2.0 / Copernicus ESA Free License）。

---

## 4. 被 Git 忽略的重型渲染产物、校验清单与云端迁移恢复指南

所有重型渲染输出均保留在本地原路径且**未经任何删改**，并通过 SHA-256 清单与可迁移离线包双重保护：

- **Round 1 清单**：[`art-lab/out/round1/INVENTORY.json`](out/round1/INVENTORY.json) / [`INVENTORY.md`](out/round1/INVENTORY.md) — `356` 个文件（`745.47 MB`，含 `out/round1/` 135 PNG + 36 MP4 + 83 JSON 及 `experiments/`），完整性校验 `failures=0`。
- **Round 2 清单**：[`art-lab/out/round2/INVENTORY.json`](out/round2/INVENTORY.json) / [`INVENTORY.md`](out/round2/INVENTORY.md) — `54` 个文件（`18.04 MB`，含 `out/round2/` 5 张 Cycles 渲染 PNG 及 `round2/` 资产/数据/`.blend`），完整性校验 `failures=0`。
- **可迁移渲染离线归档（本地仓库外保存）**：
  - 归档文件：`/Users/a11/manyiwant/hainan-online-art-lab-renders-backup-20261207.tar`（`682 MB`，含 `art-lab/out/round1` 与 `art-lab/out/round2` 共 `286` 条 tar 记录，覆盖全部 PNG/MP4/JSON/INVENTORY）
  - 校验文件：`/Users/a11/manyiwant/hainan-online-art-lab-renders-backup-20261207.tar.sha256`
  - SHA-256：`85eb8d9f136354a7a55045f448c882fc32f5da6ce231630d74a2b2c641ca418c`

### 云端环境恢复步骤
```bash
# 1. 克隆并检出开发分支
git clone https://github.com/manyIwant/hainan-online.git
cd hainan-online
git checkout art-direction-lab

# 2. 安装实时渲染前端依赖并验证 TypeScript
cd art-lab/realtime
npm install
npx tsc --noEmit

# 3. （可选）将离线渲染备份包上传至云端后解压回原位
shasum -a 256 -c hainan-online-art-lab-renders-backup-20261207.tar.sha256
tar -xf hainan-online-art-lab-renders-backup-20261207.tar -C /path/to/hainan-online

# 4. 启动本地 Vite 服务预览 Round 1 评审入口或实时实验
cd /path/to/hainan-online/art-lab/realtime
npx vite --host 127.0.0.1 --port 5190 --strictPort
# 若在云端运行 art-lab/tools/*.mjs（Playwright 脚本），请显式指定 PLAYWRIGHT_MODULE=/path/to/playwright
```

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
