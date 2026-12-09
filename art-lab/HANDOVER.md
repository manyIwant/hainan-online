# HAINAN ONLINE · Art Direction Lab 持久化项目交接文档（HANDOVER）

> **当前阶段**：`Round 5（PROJECT REAL SANYA — 全域城市生产 · 真实地理重建 · 开放世界 Beta · 跨作者联合）云端建设与 64 点盲抽独立审计完成 · 独立 6 维分项评分（已恢复 R3.6 真值基线 46.5/43.0/68.0/71.0，严禁混算总分）：Pure Art 61.5 · World Authenticity 74.0 · Gameplay UX 78.5 · Tech/Perf 84.0 · Full-World Coverage 76.0 · Cross-Author Federation 83.0；物理 Apple Silicon M5 实机签字 UNVERIFIED / PENDING`  
> **Git 分支 / 远端**：`experiment/round5-real-sanya`（基于 `experiment/round4-project-sanya` @ `b85b3994`）→ `https://github.com/manyIwant/hainan-online.git`（`main` 及受保护目录 `runtime/`、`city_forge/`、`assets/`、`data/` 零改动；Draft PR 不自动合并）  
> **最后更新**：2026-12-08  
> **原则**：本文档为单一权威交接源。任何云端或本地新会话接管时，请直接读取本文档、[`ROUND_LOG.md`](docs/ROUND_LOG.md)、[`docs/round5/FINAL_REPORT.md`](../docs/round5/FINAL_REPORT.md)、[`docs/round5/INDEPENDENT_ART_REVIEW.md`](../docs/round5/INDEPENDENT_ART_REVIEW.md)、[`docs/round5/DEFECT_REGISTER.md`](../docs/round5/DEFECT_REGISTER.md)、[`docs/round5/LOCAL_WORLD_V3.md`](../docs/round5/LOCAL_WORLD_V3.md) 与 [`docs/round5/FEDERATION_ADAPTERS.md`](../docs/round5/FEDERATION_ADAPTERS.md)。

---

## 1. 当前进度与状态总览

| 阶段 / 模块 | 状态 | 产物与说明 |
|---|---|---|
| **Round 0–3** | **DONE** | Parity 校准 + 15 方案实验 + `400m×300m` 三亚湾切片 + `1.11 km²` 活城开放世界（完整保留，零缩减） |
| **Round 3.5（PR #2 Draft）** | **DONE** | 初版 38 套 GLB + Local World v1 + Art Lab 2.0 |
| **Round 3.6（PR #3 Draft）** | **DONE（已认证历史基线）** | 独立终审定级（恢复为固定基线）：**Pure Art `46.5` · World Authenticity `43.0` · Gameplay `68.0` · Tech `71.0`** |
| **Round 4（PR #4 Draft）** | **DONE（开发方自评待复核）** | 初版 28 套 R4 资产、OSM 27,970 栋、Local World 2.0、HAIWORLD SDK；自评 `63/71/81/86` 标注为未获独立认证的开发方自评 |
| **Round 5 · PROJECT REAL SANYA（全域三亚 Beta + 跨作者适配）** | **DONE（Draft PR #5 · 64 点盲抽与 14 步全域离线实测完成）** | **5A 真实地理补全**：官方 OSM 四区多边形严格裁切（`2,470.86 km²`，剔除邻县 `28,046` 栋建筑与 `2,116` 条道路）；多源融合 `OSM ODbL-1.0` + `Overture 2026-11-18.0 / Zenodo 8174931 (CC-BY-4.0)` = **`131,354` 栋真实建筑**（崖州区由 `472` 跃升至 **`24,785` 栋，52.5×**）；下载 **77 块 AWS Terrarium z=12 (`SRTM 30m`)** 建成 `512×384` 宏观 + 4 城市走廊高精度 DEM + 斜坡地基裙边（均值 `2.17 m`）；建成 `66,768` 节点 OSM 连通拓扑路网（主连通分量 **`96.19%`**）。**5B 全域建筑工厂**：16 类三亚建筑类型学 + **6 套 1024px PBR 立面图集（`0.46 MB` WebP，`Albedo+Normal+Rough+Emissive`）** + 坡屋顶/女儿墙/阳台构件 + 全局 HLOD（`1` DrawCall），彻底消除外围四区白模。**5C/5F 地标与工艺精修**：新建 **11 座三亚专属地标 GLB**（`1.90 MB`，`100%` UV/PBR）+ 凤凰岛 = 12 地标覆盖四区；平滑人物髋肩权重 + 14 站流线轿车曲面 + 修复 Art Lab 阴影条纹。**5D/5E 连续三亚**：实证 3 条跨区 OSM 连续路线（`97.19 km`，14 次浮点原点重定位）。**Local World 3.0**：实测完整四区 Beta 包 **`33.48 MB`**（远低于 50 MB 上限；首访网络传输 `4.83 MB`；浏览器缓存 `30.43 MB`），**14/14 步全域四区离线探索 + 恢复在线全部 PASS（`4.84 s` 启动、`0` 失败请求）**。**5G 多作者适配与 Art Lab 4.0**：`packages/haiworld-sdk/adapters.ts` + 异构 Z-up `alt-arch-port-town`（显式标注 `synthetic_independent_adapter_test`，`5/5` 测试 + 实时 3D `63.106 km` 切换通过）；**Art Lab 4.0**（8 生产工作室含 Defect Atlas）；**64 点地面盲抽（`82.8%` 普通非展示区）** + `docs/round5/` 全部 21 份文档 |
| **物理 Apple Silicon M5 实机性能签字** | **UNVERIFIED / PENDING** | 云端仅为 SwiftShader，严禁伪造 M5 帧率；实机执行 `node asset-pipeline/validation/benchmark_apple_silicon_r5.mjs` 完成 10 场景硬件签字 |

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
