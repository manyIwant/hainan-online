# HAINAN ONLINE · SANYA（海南 Online · 三亚）

> **We are not designing a fictional city. We are reconstructing a living one.**

《海南 Online》是一个基于真实地理数据构建的写实开放世界城市工程。本仓库交付首个完整城市模块——**三亚（Sanya）**，涵盖多源真实地理重建、可重复运行的 Blender 4.2 城市资产工厂 **CITY FORGE**、独立精建地标、真三维热带植被库、街道模块化套件、Meshopt 优化的游戏运行时 GLB 资产、Three.js 实时漫游引擎，以及面向未来无痛合并**海口**及全海南岛的统一多城世界架构。

---

## CITY FORGE V3 · 城市资产重建与建模生产专项（`experiment/city-forge-v3-modeling`）

> 完整 V3 验收报告见 [docs/07_city_forge_v3_report.md](docs/07_city_forge_v3_report.md)，空间对齐与 824 vs 765 账本见 [docs/06_v3_spatial_and_gis_audit.md](docs/06_v3_spatial_and_gis_audit.md)。
> 严格自动化质检（`python3 city_forge/pipeline/audit_assets.py --strict`）：**315/315 GLB 100% 自包含、315/315 Meshopt（74.39 MB / 2,289,860 tris）、0 硬错误、0 UV 告警、0 注册表异常、85 项 V3 资产已同步至 MODEL INSPECTOR（`runtime/inspector.html`）**。

| 凤凰岛 V3 曲线放样五塔（实景对照 + 纯白模） | 12 类三亚写实建筑原型（PBR / 纯白模） |
|---|---|
| ![凤凰岛 V3 对照](renders/v3_phoenix_vs_real.png) | ![12 类建筑纯白模](renders/v3_12_archetypes_clay.png) |

| 样板段 A · 椰梦长廊滨海连续样板段（PBR + 白模） | 样板段 B · 解放路老城区连续样板段（PBR + 白模） |
|---|---|
| ![椰梦长廊样板段](renders/v3_showcase_a_coconut.png) | ![解放路老城样板段](renders/v3_showcase_b_jiefang.png) |

| 25 套模块化建筑构件库（防盗网/花格砖/水箱/太阳能/骑楼山花） | 10 类海南真三维热带植被库（小叶榄仁/大王椰子/旅人蕉/榕树/椰林） |
|---|---|
| ![25 套模块化构件](renders/v3_modular_kit_qa.png) | ![10 类热带植被库](renders/v3_flora_10species_qa.png) |

---

## V1/V2 基线实机与 Cycles 渲染成果展示

### 1. 椰梦长廊人眼视角（1.75m）· 真三维椰林、观海木亭、三角梅、凤凰岛大桥与五栋地标塔楼
![椰梦长廊人眼视角](renders/qa_06_coconut_boardwalk_eyelevel.png)

### 2. 三亚中心城区航拍全景 · 凤凰岛 × 三亚湾 × 解放路老城 × 远方鹿回头真实山体（Copernicus DEM）
![三亚航拍全景](renders/qa_05_city_aerial_overview.png)

### 3. 真实照片对照 · 凤凰岛（Wikimedia CC0 实景 vs CITY FORGE 3D 精建）
![凤凰岛真实照片与三维重建对照](renders/real_vs_3d_phoenix_island.png)

### 4. 同街区 4 路线开源工具实测对照（三亚湾路 × 桥头公园 × 解放路南段）
![同街区四路线对比](renders/benchmark_4way_sanya_block.png)

### 5. 真三维热带自然资产库 & 街道模块化资产 & 解放路骑楼近景
| 热带自然植被库（真三维羽叶椰树、气生根榕树、三角梅、礁石） | 街道模块化套件（路灯、公交站、信号灯、观海亭、长椅、护栏） |
|---|---|
| ![热带自然植被库](renders/qa_01_flora_showcase.png) | ![街道模块化资产](renders/qa_02_street_kit.png) |

![解放路骑楼商业建筑近景](renders/qa_04_jiefang_qilou_closeup.png)

---

## 核心工程指标（实测数据）

| 维度 | 实测成果 |
|---|---|
| **真实地理数据融合** | OpenStreetMap（616 栋建筑、91 条道路、凤凰岛海岸线与大桥）+ Overture Maps（824 栋建筑，**补齐 +208 栋缺失建筑，核心基准街区覆盖率 +56.2%**）+ Copernicus DEM GLO-30（真实 30m 高程，鹿回头山体最高 `212.1m`） |
| **实测 vs 推断严格区分** | 每栋建筑携带 `height_provenance`：`verified_architectural_spec`（5 栋凤凰岛 MAD 99.8m 塔楼）、`measured_osm`（1）、`measured_osm_levels`（17）、`inferred_footprint_typology`（803，显式标注推断，绝不冒充实测） |
| **CITY FORGE 资产规模** | 27 个 250m×250m 空间建筑分块（每块独立导出 `LOD0 / LOD1 / LOD2` + 独立碰撞体 `_col.glb`）+ 4 套英雄地标 + 6 类真三维热带自然资产（多级 LOD）+ 6 类三亚街道模块化资产 |
| **GLB Meshopt 压缩** | 139 个运行时 GLB 经 `@gltf-transform/cli` + `EXT_meshopt_compression` 压缩：**`124.44 MB → 39.96 MB`（体积减少 67.9%）** |
| **Three.js 实时性能（6 视角实测）** | 同屏 Draw Calls **`56 – 112`**，27/27 分块动态 LOD 流式调度，**915 个植被/街道对象合批为 41 个 `THREE.InstancedMesh`**（含热带海风 GPU 顶点摆动 Shader），0 报错 / 0 丢失请求；面向 MacBook Air M5（24GB 内存）与主流浏览器设计锁定 60 FPS |
| **可编辑 Blender 源工程** | 4 个压缩保留结构的 Blender 4.2 `.blend` 源工程（`assets/blend/`，通过 Git LFS 管理） |

---

## 仓库目录结构

```text
hainan-online/
├── world/
│   ├── hainan_world.json                     # 海南全岛多城市总索引（统一 WGS84/UTM49N 基准 + 海口合并契约）
│   └── cities/sanya/
│       ├── city.config.json                  # 三亚城市模块配置、CRS 原点、跨城高速入口、验收机位
│       ├── chunks/chunk_index.json           # 250m × 250m 空间分块与 LOD0/1/2/碰撞体索引
│       ├── registry/asset_registry.json      # 资产唯一 ID、分类、坐标、来源、授权、三角面账本
│       └── instances/instanced_props.json    # 915 个 GPU 实例化植被与街道设施真实地理坐标
├── gis/
│   ├── fetch_sanya_gis.py                    # 可复现多源 GIS 拉取（OSM API v0.6 + Overture + Copernicus DEM + GBA 授权审计）
│   ├── fuse_sanya_gis.py                     # 多源融合、IoU 去重、UTM49N->ENU 投影、建筑分类与分块
│   ├── fetch_pbr_textures.py                 # Poly Haven & ambientCG CC0 1.0 PBR 贴图与天空 HDRI 拉取
│   └── benchmark_tools.py                    # 同街区 4 路线工具实测与 Cycles 对比出图脚本
├── city_forge/                               # CITY FORGE：可批量复用的 Blender 4.2 城市资产工厂
│   ├── config.py                             # 尺度标准与三亚写实建筑色彩体系
│   ├── materials.py                          # CC0 PBR 材质库（512px 运行时缓存 + glTF 2.0 规范）
│   ├── buildings/
│   │   ├── generator.py                      # 8 类三亚参数化建筑生成器（3D 阳台/窗眉/商铺/招牌/空调外机/屋顶 + 多级 LOD/碰撞）
│   │   └── landmarks.py                      # 英雄地标独立精建（凤凰岛 5 栋 MAD 塔楼、凤凰岛大桥、三亚河拱桥、解放路骑楼）
│   ├── nature/vegetation.py                  # 真三维热带植被生成器（三阶段椰子树、气生根榕树、三角梅、海岸礁石）
│   ├── street/furniture.py                   # 三亚街道套件与 GIS 道路/路缘石/人行道/斑马线网格生成器
│   ├── terrain/terrain_builder.py            # Copernicus DEM + 海岸线 + 沙滩 + 凤凰岛护岸 + 鹿回头山体底座
│   └── pipeline/
│       ├── build_all.py                      # 一键全量生成 .blend、GLB、LOD、碰撞体与注册表
│       ├── optimize_glb.mjs                  # gltf-transform + Meshopt 批量优化脚本
│       └── render_qa.py                      # Blender Cycles 自动化多视角美术质检渲染
├── runtime/                                  # 轻量 Three.js WebGL2/WebGPU 开放世界漫游运行时
│   └── src/
│       ├── core/                             # CoordinateSystem / WorldRegistry（多城加载接口）/ ChunkManager（分块流式 + GPU 实例化）
│       ├── environment/                      # TropicalSky（CC0 HDRI IBL + 3 时段预设）/ TropicalWater（热带浅海渐变水体 Shader）
│       ├── controls/RoamController.ts        # 自由飞览 & 1.75m 人眼漫步（WASD + 鼠标拖拽 + 1~6 验收机位）
│       └── perf/PerfMonitor.ts               # 实时 FPS / Draw Calls / Tris / 分块 LOD / WGS84 遥测
├── assets/
│   ├── blend/                                # 可编辑 Blender 4.2 源工程（Git LFS）
│   ├── glb/                                  # Meshopt 优化后的运行时 GLB（分块/地标/植被/街道/地形/碰撞体）
│   └── textures/                             # CC0 1.0 PBR 贴图与天空 HDRI（含 PROVENANCE.json）
├── renders/                                  # Cycles 视觉验收图、4 路线对比图、真实照片对照图与实时截图
└── docs/                                     # 完整研究、基准、架构与合规文档
    ├── 01_nanning_online_research.md         # Nanning Online 实机访问与架构借鉴分析
    ├── 02_tools_benchmark.md                 # 同街区 4 路线工具实测对照与全工具评估
    ├── 03_hainan_world_spec.md               # 海南全岛多城市坐标架构与海口合并契约
    ├── 04_art_and_asset_spec.md              # 美术品质标准、PBR 规范、LOD 预算与 M5 性能目标
    └── 05_data_provenance_licenses.md        # 全量数据来源、授权审计（含 GBA CC BY-NC 边界）与实测/推断账本
```

---

## 快速复现与运行预览

### 1. 运行 Three.js 三亚开放世界实时漫游（无需构建资产，开箱即跑）

```bash
cd runtime
npm install
npm run dev
# 浏览器打开 http://localhost:4173
# 快捷键 1~6 切换 6 个三亚核心验收视角，WASD + 鼠标拖拽自由漫游，点击按钮切换晴天/傍晚凤凰岛/老城午后光照
```

### 2. 完整复现 GIS 获取、融合与 CITY FORGE 资产生产

```bash
# 1. 拉取真实三亚多源 GIS 数据（OSM + Overture Maps + Copernicus DEM）与 CC0 PBR 贴图
python3 gis/fetch_sanya_gis.py
python3 gis/fuse_sanya_gis.py
python3 gis/fetch_pbr_textures.py

# 2. 调用 Blender 4.2 LTS 运行 CITY FORGE 资产工厂，生成 .blend 与多级 LOD GLB
blender --background --python city_forge/pipeline/build_all.py

# 3. 执行 Meshopt 几何压缩与优化
node city_forge/pipeline/optimize_glb.mjs

# 4. 运行同街区 4 路线工具对比与 Cycles 美术质检出图
python3 gis/benchmark_tools.py
blender --background --python city_forge/pipeline/render_qa.py
```

---

## 版权与开源许可

- 本项目代码与自研程序化建模资产采用 **MIT License**（见 [LICENSE](LICENSE)）。
- **OpenStreetMap**：`© OpenStreetMap contributors`，ODbL 1.0。
- **Overture Maps**：`© Overture Maps Foundation`，CDLA-Permissive-2.0 / ODbL 1.0。
- **Copernicus DEM GLO-30**：ESA Copernicus Free License（`DOI: 10.5270/ESA-c5d3d65`）。
- **Poly Haven & ambientCG 材质/HDRI** 及 **Wikimedia Commons 凤凰岛对照照片**：**CC0 1.0 Universal（公有领域）**。
- **GlobalBuildingAtlas**：已审计其 `GBA.Height` / `GBA.LoD1` 的 CC BY-NC 4.0 非商用限制，**未混入**公开发布的运行时资产。详情见 [docs/05_data_provenance_licenses.md](docs/05_data_provenance_licenses.md)。
