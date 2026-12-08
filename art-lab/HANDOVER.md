# HAINAN ONLINE · Art Direction Lab 持久化项目交接文档（HANDOVER）

> **当前阶段**：`Round 3（PROJECT LIVING ISLAND）全面建设完成 · 独立 7 角色 Playtest & AD 云端 Gate H3 PASS（4.15/5.0 · AD H3 3.95/5.0），待本地 Apple M5 实机性能签字`  
> **Git 分支 / 远端**：`experiment/round3-living-island`（基于 `art-direction-lab` @ `d479d50`）→ `https://github.com/manyIwant/hainan-online.git`（`main` 保持未改动；正式目录 `runtime/`、`city_forge/`、`assets/`、`data/` 保持未改动；Round 2 `city.html` 保持完好）  
> **最后更新**：2026-12-08  
> **原则**：本文档为单一权威交接源。任何云端或本地新会话接管时，请直接读取本文档、[`ROUND_LOG.md`](docs/ROUND_LOG.md)、[`R3_AD_AND_PLAYTEST_REPORT.md`](review/round3/R3_AD_AND_PLAYTEST_REPORT.md)、[`R3_PERF_REPORT.md`](review/round3/R3_PERF_REPORT.md) 与 [`GDD_LIVING_ISLAND.md`](round3/docs/GDD_LIVING_ISLAND.md)。

---

## 1. 当前进度与状态总览

| 阶段 / 模块 | 状态 | 产物与说明 |
|---|---|---|
| **Round 0**（基建、参考图、Parity、V1 基线） | **DONE** | `art-lab/review/round0/{parity_board,parity_std_board,v1_baseline_board}.png`，18 张 Wikimedia 参考照（`refs/photos/PROVENANCE.json`），统一校准 `THREE.AgXToneMapping @ exposure=0.90` |
| **Round 1 · 实验 A–E（15 套方案）** | **DONE** | 135 PNG、36 MP4、83 JSON、15 份 `README.md`、29 个 GLB、36 张纹理/图集、9 张正式评审板、`AD_REVIEW_REPORT.md`、`UNIFIED_ART_DIRECTION.md` |
| **Round 2 · 统一城市切片（`city.html`）** | **DONE（云端 PASS）** | `400m × 300m` 三亚湾真实 GIS 城市切片；独立 AD H2 `4.05/5.0`、9/9 稳定性通过、Transfer `18.33 MB`、4 张评审板 + 3 段 HD 录像；Round 3 期间零回归保持完好 |
| **Round 3 · R3.0 标杆研究、GDD 与资产台账** | **DONE** | `art-lab/round3/docs/OPEN_WORLD_BENCHMARK_AND_TECH_DECISIONS.md`、`GDD_LIVING_ISLAND.md`、`art-lab/round3/ASSET_REGISTRY.json`、`PROVENANCE.json` |
| **Round 3 · R3.1 真实城市建模 2.0 + 4 座 G4 室内 + 5 新 GLB** | **DONE** | `art-lab/blender/r3_living_kit.py` 导出 5 个原创 Meshopt 多材质 GLB（`r3_suv`/`r3_city_bus`/`r3_bicycle`/`r3_yacht`/`r3_coconut_stall`，共 `114.8 KB`）；4 座无缝零加载 G4 骑楼可进室内（椰风便利店、海风咖啡馆、阿婆清补凉、三亚湾海景公寓大堂），含可开合玻璃门、`StaticBoxBatcher` 合批减耗、质感地面、中文菜牌/灯箱与夜间亮窗；配套实景长椅、斑马线、3D 实时红绿灯与 4 座 8 路公交站牌 |
| **Round 3 · R3.2–R3.5 活城生态、载具、三闭环、音频与 UI** | **DONE** | `art-lab/realtime/living.html` + `src/game/`（18 个模块）：可动角色骨架与 1P/3P/自由/摄影视角、`E` 统一交互、GIS 车道图与 2 处 3D 红绿灯、6 类载具/公交/游艇（含 LED 路牌 8 路滨海公交与凤凰岛观光游艇）、38 名全可对话持久化命名市民（小时日程、雨季进店收伞避雨、日落音乐聚集、S0–S3 分层 LOD）、3 条原创玩法闭环（A 探索摄影评分 / B 商铺住所存档续玩 / C 4 项原创职业委托 + 雨季配送加成）、12 POI 图鉴、5 类动态世界事件、100% 原创 Web Audio 空间声景（含室内低通隔音）与「椰岛通 · HAINAN OS」游戏内手机 |
| **Round 3 · R3.6 `~1.11 km²` 连续城区流式扩展** | **DONE** | `art-lab/pipeline/expand_sanya_r3.py` → `art-lab/round3/data/sanya_expansion_chunks.json`（17 个流式分区、22 条真实 GIS 扩展道路、377 个 G1 碰撞体、101 棵扩展热带树、55 根路灯、总可探索范围 `1.11 km²`） |
| **Round 3 · R3.7 10 项全自动 Playtest、3 轮视觉闭环、独立 Gate H3 与评审门户** | **DONE（云端 PASS）** | 经 Iter 1 → 2 → 3 整改闭环，独立 7 角色 Playtester & AD 子 Agent 复审 **Cloud Gate H3: PASS（总评 `4.15/5.0` · AD H3 `3.95/5.0`）**；10/10 自动化 Playtest 全通过（30 分钟模拟昼夜 Soak：`geoms 429→429` 零泄漏、`tex 75→75` 零泄漏、`heap 78.1→81.1 MB`、`0` 错误、`19.22 MB` 传输）；Draw Calls 全线低于预算（夜街 `510 ≤ 650`、扩展航拍 `617 ≤ 850`、VRAM `318.4 MB ≤ 350 MB`）；产出 4 张 Round 3 高清评审板（`review/round3/board_r3_*.png`）、连续实机录像（`out/round3/videos/r3_living_day_walkthrough.mp4`）与专属评审平台 `art-lab/realtime/review_r3.html` |
| **本地 Apple M5 实机 Gate H2 / H3 最终性能签字** | **PENDING（待本地实机执行）** | 云端为 SwiftShader CPU WebGL2，诚实未伪造硬件帧率；待本地 Apple M5 实机执行 `node art-lab/tools/verify_r3_local_m5.mjs` 确认 `uncapped p95 ≤ 16.7ms` & `GPU p95 ≤ 12.0ms` |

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
