# HAINAN ONLINE · Art Direction Lab 持久化项目交接文档（HANDOVER）

> **当前阶段**：`Round 2 全面建设完成 · 云端视觉/功能/稳定性验收通过（Cloud Gate H2: PASS · 4.05/5.0），待本地 Apple M5 实机性能签字`  
> **Git 分支 / 远端**：`art-direction-lab` → `https://github.com/manyIwant/hainan-online.git`（`main` 保持在 `155a9ad` 未改动；正式目录 `runtime/`、`city_forge/`、`assets/`、`data/` 保持未改动）  
> **最后更新**：2026-12-07  
> **原则**：本文档为单一权威交接源。任何云端或本地新会话接管时，请直接读取本文档、[`ROUND_LOG.md`](docs/ROUND_LOG.md)、[`R2_AD_REVIEW_REPORT.md`](review/round2/R2_AD_REVIEW_REPORT.md)、[`R2_PERF_REPORT.md`](review/round2/R2_PERF_REPORT.md) 与 [`EXPANSION_PLAN_SANYA.md`](review/round2/EXPANSION_PLAN_SANYA.md)。

---

## 1. 当前进度与状态总览

| 阶段 / 模块 | 状态 | 产物与说明 |
|---|---|---|
| **Round 0**（基建、参考图、Parity、V1 基线） | **DONE** | `art-lab/review/round0/{parity_board,parity_std_board,v1_baseline_board}.png`，18 张 Wikimedia 参考照（`refs/photos/PROVENANCE.json`），统一校准 `THREE.AgXToneMapping @ exposure=0.90` |
| **Round 1 · 实验 A–E（15 套方案）** | **DONE** | 135 PNG、36 MP4、83 JSON、15 份 `README.md`、29 个 GLB、36 张纹理/图集、9 张正式评审板、`AD_REVIEW_REPORT.md`、`UNIFIED_ART_DIRECTION.md` |
| **Round 2 · R2.1 GIS 管线与空间分块** | **DONE** | `art-lab/pipeline/city_pipeline.py`、`art-lab/round2/data/city_manifest.json`（47 核心建筑、668 外围建筑、18 道路、10 人行道、436 植被、281 街道家具、97 路面贴花）、`terrain_and_sdf.json`、`chunks/chunk_0..7.json`、`art-lab/cameras/R2.json` |
| **Round 2 · R2.2 资产体系与 WebP 瘦身** | **DONE** | 修复 10 个植被 GLB 树干/树叶分离材质；重制 7 材质三厢流线轿车 `r2_sedan.glb`；将 23 张运行期 PNG 转为 WebP（`7.58 MB → 1.45 MB`，首载由 `24.44 MB` 降至 **`18.33 MB`**，原 PNG 完整保留），完整登记于 `art-lab/round2/PROVENANCE.json` |
| **Round 2 · R2.3 & R2.4 统一实时城市引擎** | **DONE** | `art-lab/realtime/city.html` 及 `src/city/{types,materials,atmosphere,terrain,ocean,buildings,floraAndStreet,chunkManager,controls}.ts` + `src/cityMain.ts`；支持步行/驾驶/自由/航拍 4 模式、建筑 AABB 与海岸线碰撞、6 机位书签、3 连续路线、24h 太阳轨迹与 5 天气实时切换；已修复 CSM 链式注入、Meshopt 反量化、5 桶 O(1) PMREM 缓存、`overcast` 着色器重编译与 `post_rain` 平面水洼 WebGL2 反馈环；`npx tsc --noEmit` & `npm run build` 均 0 错误通过 |
| **Round 2 · R2.5 采图、录像、功能压测与独立 AD Gate H2** | **DONE（云端 PASS）** | 经 Iter 1 → 2 → 3 闭环，独立 AD 子 Agent 复审 **Cloud Visual Gate H2: PASS (`4.05 / 5.0`)**；20 视角全天候遥测满足 Draw Calls `101–176 ≤ 220/320`、Tris `637k–1.17M ≤ 1.5M`、VRAM `266 MB ≤ 350 MB`、Transfer `18.33 MB ≤ 25 MB`、`0` 错误；9/9 功能/碰撞/连续性/LOD/60s Soak 稳定性全通过；4 张高清评审板（`review/round2/board_r2_*.png`）、3 段连续 HD 录像（`out/round2/videos/*.mp4`）、`R2_AD_REVIEW_REPORT.md` 与 `R2_PERF_REPORT.md` 均已落盘 |
| **Round 2 · R2.6 泛化验证、全域扩张规划与评审门户** | **DONE** | `art-lab/pipeline/validate_slice_generalization.py` 在不重叠街区 Slice 02 验证通过（`75` 建筑、`8` 道路、`4` Chunk，`slice02_generalization_check.json`）；撰写 `EXPANSION_PLAN_SANYA.md`；`art-lab/realtime/review.html` 增设「Round 2 · 统一城市切片」主推页签 |
| **本地 Apple M5 实机 Gate H2 最终性能签字** | **PENDING（待本地实机执行）** | 云端采用 SwiftShader CPU 软渲染，诚实未伪造 M5 帧率；待本地 Apple M5 运行 `node art-lab/tools/verify_r2_local_m5.mjs` 确认 `frame p95 ≤ 16.7ms` & `GPU p95 ≤ 12.0ms` 后再解锁向正式工程目录迁移 |

---

## 2. 本地 Apple M5 实机验收与 Round 3 续接清单

**严禁在本地 Apple M5 实机 Gate H2 签字通过前修改 `main` 或覆盖正式目录 `runtime/`、`city_forge/`、`assets/`、`data/`。**

### 2.1 本地 Apple M5 一键实机签字步骤
```bash
# 1. 拉取最新云端成果与 LFS 二进制资产
git fetch origin art-direction-lab
git checkout art-direction-lab
git pull origin art-direction-lab
git lfs pull

# 2. 安装依赖并校验 TypeScript + 生产构建
cd art-lab/realtime
npm install
npx tsc --noEmit
npm run build

# 3. 启动本地服务预览实时城市与评审门户
npx vite --host 127.0.0.1 --port 5190 --strictPort
# 浏览器打开：
#   实时城市：http://127.0.0.1:5190/city.html
#   评审平台：http://127.0.0.1:5190/review.html

# 4. 另开终端执行 Apple M5 实机 Gate H2 性能签字（1600x900 DPR=1 Uncapped）
cd /path/to/hainan-online
node art-lab/tools/verify_r2_local_m5.mjs
```

### 2.2 Round 3 / 三亚全域扩张已登记 P1/P2 优化项
1. **P1**：夜间逐杆路灯光锥衰减池与商铺橱窗室内纵深；真 3D 3.45m 深凹骑楼连廊与高密度立面/屋顶生活构件（AC 外机、遮雨栅、太阳能热水器、不锈钢水箱）；远岸三亚湾天际线剪影与桥墩水线白沫；共享 CC0 JPG 纹理转 KTX2（BasisU）以压降全域 VRAM。
2. **P2**：斑马线/路口导流标线与树池微细节；外围 Slice 02/03 真实街区替换当前外围远景平顶体块。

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
