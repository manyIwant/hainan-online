# HAINAN ONLINE · Art Direction Lab 持久化项目交接文档（HANDOVER）

> **当前阶段**：`Round 1 全部完成 · AD (H1) 独立评审已定稿 · 统一美术方向已确立 · 准备进入 Round 2 统一海岸垂直切片验证`  
> **最后更新**：2026-12-07（分支 `art-direction-lab`）  
> **原则**：本文档为单一权威交接源。任何新会话接管时，请直接读取本文档与 [`ROUND_LOG.md`](docs/ROUND_LOG.md) 恢复工作，无需重复执行 Round 1 实验。

---

## 1. 当前进度与状态总览

| 阶段 / 模块 | 状态 | 产物与说明 |
|---|---|---|
| **Round 0**（基建、参考图、Parity、V1 基线） | **DONE** | `art-lab/review/round0/{parity_board,parity_std_board,v1_baseline_board}.png`，18 张 Wikimedia 参考照（`refs/photos/PROVENANCE.json`），统一校准 `THREE.AgXToneMapping @ exposure=0.90` |
| **Round 1 · 成果保护与清单校验** | **DONE** | `art-lab/out/round1/INVENTORY.{json,md}`（共扫描 `356` 个文件 / `745.47 MB`，**0 损坏**）；`.gitignore` 屏蔽 `out/round1/**/*.{mp4,webm,png}` 重型渲染产物 |
| **Round 1 · 实验 A（城市建筑立面 A1–A3）** | **DONE** | 18 PNG、6 MP4 (20s)、9 JSON、3 README、`scene_A1.blend` 与 GLB/贴图资产 |
| **Round 1 · 实验 B（热带植被与街道 B1–B3）** | **DONE** | 18 PNG、6 MP4 (20s)、9 JSON、3 README、22 个 meshopt GLB 与 23 张程序 PBR/Decal 纹理 |
| **Round 1 · 实验 C（热带海水与海岸 C1–C3）** | **DONE** | 24 PNG、6 MP4 (20s)、12 JSON、3 README |
| **Round 1 · 实验 D（凤凰岛与天际线 D1–D3）** | **DONE** | 31 PNG、6 MP4 (20s)、17 JSON（含 `overlay_photo_match`）、3 README、4 个 meshopt GLB 与 `D2/skyline_impostor_atlas.png` |
| **Round 1 · 实验 E（多时段天气光照 E1–E3）** | **DONE（本会话补齐）** | E1 8 Blender PNG；E1/E2/E3 各 12 Three PNG + 12 JSON + **补齐 12 段 10s `walk_*.mp4` 与 3 份 `README.md`** |
| **Round 1 · 正式总评审板（9 张高清 PNG）** | **DONE** | `art-lab/review/round1/board_*.png`（含 A–E 分类板、照片匹配板、跨引擎 Parity 板、15 方案总览板、性能矩阵板） |
| **Round 1 · 本地浏览器统一评审入口** | **DONE** | `http://127.0.0.1:5190/review.html`（总览、9 张评审板、同机位拉杆对比、15 方案图库/36 视频、80 行遥测排序、Live WebGL2、AD 报告阅读器） |
| **Round 1 · 独立 AD (H1) 评审与统一方向** | **DONE** | `art-lab/review/round1/AD_REVIEW_REPORT.md`、`art-lab/review/round1/UNIFIED_ART_DIRECTION.md` |
| **Round 2 · 统一海岸垂直切片（400m×300m）** | **NEXT（待启动）** | 按 `UNIFIED_ART_DIRECTION.md` §3 执行整改与集成，通过 Gate H2 后方可修改正式工程 |

---

## 2. 产物统计与目录映射

| 目录 | 用途 | 关键文件 / 数量 |
|---|---|---|
| `art-lab/out/round1/` | Round 1 全量渲染输出 | **135 PNG**（含 Blender + Three.js + Overlay）、**36 MP4**、**83 JSON**（80 份实机性能 + 3 份照片匹配误差）、`INVENTORY.{json,md}` |
| `art-lab/experiments/` | 实验资产、模型与说明文档 | 15 份 `README.md`（A1–E3 全齐）、29 个 GLB、36 张资产纹理/图集、`PROVENANCE.json` |
| `art-lab/realtime/` | 实时 WebGL2 实验与本地评审入口 | `lab.html`（实时实验）、`review.html`（Round 1 评审入口）、`src/experiments/{A..E}/`、`src/review.ts` |
| `art-lab/blender/` | Blender 5.2.3 Cycles 离线脚本 | `common.py`、`exp_parity.py`、`exp_A*.py`、`exp_B*.py`、`exp_C*.py`、`exp_D.py`、`exp_E1.py` |
| `art-lab/cameras/` | 统一相机与光照标准配置 | `A.json`–`E.json`、`parity.json`、`lighting_standard.json` |
| `art-lab/review/round1/` | Round 1 正式评审板与决策文档 | **9 张高清评审板 PNG**、`manifest.json`、`review_portal_preview.png`、`AD_REVIEW_REPORT.md`、`UNIFIED_ART_DIRECTION.md` |
| `art-lab/tools/` | 自动化采集、制板与清单工具 | `lock.sh`、`capture.mjs`、`record.mjs`、`board.mjs`、`gen_inventory.py`、`build_round1_boards.mjs`、`build_review_manifest.mjs` |

---

## 3. Git 检查点与大文件策略

- **分支**：`art-direction-lab`（绝不擅自修改 `main` / `runtime/` / `city_forge/` / `assets/` / `data/`）。
- **已建立检查点**：
  1. `e500efc`：Round 0 + P0 uncapped perf, meshopt, standard lighting（接管前基线）
  2. `3a8faa2`：`art-lab: checkpoint recovered Round 1 A-E sources, assets, metrics, and inventory`（保护 `.gitignore`、源码、相机、实验资产、遥测 JSON 与 SHA-256 清单）
  3. `d03cf93`：`art-lab: complete Experiment E walk videos, READMEs, and refreshed Round 1 inventory`（补齐实验 E 12 段录像、3 份 README 与全量清单）
  4. **Checkpoint #3**：本交接阶段提交全部 9 张高清评审板、`review.html` 本地评审入口、`AD_REVIEW_REPORT.md`、`UNIFIED_ART_DIRECTION.md`、`HANDOVER.md` 与 `ROUND_LOG.md`（提交哈希见最新 `git log`）。
- **大文件策略**：`art-lab/out/round1/**/*.mp4`、`*.webm`、`*.png` 已在根目录 `.gitignore` 忽略，并通过 `INVENTORY.json`（SHA-256 + `ffprobe`/PNG 校验）持久化追踪；所有 `*.metrics.json`、源码、GLB（除未追踪重型视频）、Blender 脚本与评审板均纳入 Git 版本控制。

---

## 4. Apple M5 实机性能汇总（`1600×900 DPR=1 Uncapped`）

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

---

## 5. 艺术评审核心结论与统一方向摘要

1. **建筑（A1 + A2 LOD1 + D2 L2-3）**：A1 为近景标准；A2 转 KTX2 并调亮反照率后仅作 `55–1100m` 中景；D2 仅作 `>1.1km` 远景天际线；A3 淘汰。
2. **植被（B1 + 重写多树种）**：B1 3D 英雄椰树 + 路面 Decal 为核心；彻底清除 B1 绿方块灌木与 B3 低模卡通树坨，吸收 B3 树荫 Cookie 概念并用真实树皮 + 叶卡重建榕树/榄仁，补花岗岩树池。
3. **海岸（C1 + 近岸 C2）**：C1 为主体；仅按视高门控（`y < 25m`）吸收 C2 近岸焦散波浪；接入 E1 统一高度雾；C3 淘汰。
4. **地标（D1 + D3 夜间层）**：D1 凤凰岛（0.58%W 轮廓精度）为主体；D3 LED 仅在 `dusk`/`night` 开启、日间静态屏蔽，并修复桥下过曝反光带。
5. **全天候光照（E1 核心 + E3 程序云）**：保留 E1 3 级 CSM + RainShelter + 平面水洼 + HeightFog + `AgX @ 0.90`，嵌入 E3 的 3 采样程序化热带积云穹顶（`<2ms`）解决晴阴无云缺陷；E2 离散 HDRI 淘汰。

---

## 6. 恢复运行与下一步行动

### 启动 / 验证本地评审与实时环境
```bash
# 确认 5190 Vite 服务是否在线；若未启动则运行：
cd /Users/a11/manyiwant/hainan-online/art-lab/realtime && npx vite --host 127.0.0.1 --port 5190 --strictPort

# 打开 Round 1 统一评审入口：
# http://127.0.0.1:5190/review.html

# 打开单个实时实验（示例 E1 雨后）：
# http://127.0.0.1:5190/lab.html?exp=E&v=E1&cam=eye&light=post_rain
```

### 下一步行动（Round 2 启动清单）
1. 在 `art-lab/experiments/R2_unified_slice/` 建立 400m×300m 统一海岸垂直切片（见 [`UNIFIED_ART_DIRECTION.md`](review/round1/UNIFIED_ART_DIRECTION.md) §3）；
2. 并行完成 Round 1 四项强制整改：A1 中文招牌图集与多面片花箱 + GLB 贴图去重、A2 KTX2 压缩与亮度对齐、B1 去除方块灌木 + 树池 + 写实榕树/榄仁、E1 集成 E3 程序积云 + D3 日间 LED 关闭与桥下海面修正；
3. 按三尺度（`walk` / `drive` / `aerial`）× 5 时段验证并过 **AD Gate H2** 后，再将成熟资产与着色管线迁移回正式城市工程 `runtime/` 与 `city_forge/`。
