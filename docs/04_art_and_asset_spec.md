# 04 · 美术品质标准与游戏运行时资产规格

## 1. 写实热带滨海美术标准

- **风格定位**：写实开放世界热带城市生活风（非科幻蓝光数字孪生、非低模卡通）。
- **PBR 材质规范**：
  - 统一采用 **Metallic-Roughness PBR**（glTF 2.0 `Principled BSDF` 规范），开启 **ACES Filmic / AgX** 色调映射。
  - 所有地面、建筑、木材、礁石、树皮贴图均来自真实 **CC0 1.0** 扫描材质（Poly Haven & ambientCG），确保物理粗糙度（Roughness）与法线（OpenGL Normal Map）真实响应热带强日光。
  - 色彩克制真实：建筑以三亚真实的珍珠白、暖沙米色、滨海浅灰、老城淡蓝/暖黄瓷砖为主，局部以底层商铺招牌和三角梅（三亚市花）点缀生活烟火气。
- **光照与大气系统**：
  - 使用 Poly Haven 真实 CC0 天空 HDRI 提供物理 IBL 环境反射 + 方向太阳主光（2048×2048 PCFSoftShadowMap）+ 物理渐变大气散射天空穹顶。
  - 标配三种三亚典型气候/时段预设：`tropical_sunny`（热带晴天滨海）、`phoenix_sunset`（傍晚凤凰岛金色海面）、`old_town_afternoon`（老城区午后暖光）。

## 2. 资产几何、LOD 与优化规范

| 资产类别 | 源工程格式 | 运行时格式 | LOD 级数 | 碰撞模型 | 实例化策略 | 单体 LOD0 面数预算 |
|---|---|---|---|---|---|---|
| **英雄地标**（凤凰岛、大桥、骑楼） | Blender 4.2 `.blend`（压缩可编辑） | Meshopt `.glb` | LOD0 + LOD1 | 独立碰撞体 | 独立放置 | 1,600 – 90,000 tris（群组） |
| **250m 建筑分块**（8 类三亚建筑） | `.blend` + 参数化 Python 工厂 | Meshopt `.glb` | LOD0 / LOD1 / LOD2 | 独立 `_col.glb` | 块内按材质合批 | 10k – 35k tris / chunk |
| **热带自然植被**（椰树/榕树/三角梅） | `sanya_flora_library.blend` | Meshopt `.glb` | LOD0 / LOD1 / LOD2 | 简化树干柱 | `THREE.InstancedMesh` + GPU 风动 Shader | 800 – 3,100 tris（真三维叶片） |
| **街道模块化资产**（路灯/公交站/观海亭等） | `sanya_street_kit.blend` | Meshopt `.glb` | LOD0 | AABB | `THREE.InstancedMesh` | 120 – 492 tris |
| **地形与道路网** | `sanya_showcase_master.blend` | Meshopt `.glb` | Core + Macro | 地形采样 | 静态分块 | Core ~30k / Macro ~11k |

## 3. 性能目标（面向 MacBook Air M5 · 24GB 内存及主流浏览器）

- **目标帧率**：`60 FPS`（`< 16.6 ms/frame`）
- **同屏 Draw Calls 预算**：`< 180`（通过块级材质合批 + 915 个植被/街道实例合并为 41 个 `InstancedMesh` 批次实现）
- **同屏可见三角形预算**：`500k – 650k tris`（通过 250m 空间分块 + LOD0/1/2 距离切换 + 静态太阳阴影按需缓存严格控制）
- **GLB 网络传输优化**：全量应用 `@gltf-transform/cli` + `EXT_meshopt_compression`（139 个 GLB 从 `124.44 MB → 39.96 MB`，压缩率 **67.9%**），并预留 KTX2/BasisU 纹理超压缩扩展接口。

## 4. 实机浏览器性能采点记录（1280×720，无独显 CPU SwiftShader 环境压测）

在无硬件 GPU 的云端无头浏览器（纯 CPU SwiftShader 软件光栅化）下实测全部 6 个三亚核心机位均零报错（0 失败请求 / 0 Console Error）且流畅切换：

| 机位 | 名称 | Draw Calls | 同屏三角面 (Tris) | 活跃分块 (L0/L1/L2) | GPU 实例化批次 | WGS84 坐标 |
|---|---|---:|---:|---|---|---|
| 1 | 航拍全景 (`aerial_overview`) | `110` | `608.9k` | `27/27 (1 / 6 / 20)` | `915` (41 batches) | `18.25105°N, 109.49549°E (290m)` |
| 2 | 傍晚凤凰岛 (`phoenix_sunset`) | `64` | `571.2k` | `27/27 (2 / 10 / 15)` | `915` (41 batches) | `18.24707°N, 109.49662°E (26m)` |
| 3 | 晴天滨海路 (`coastal_road_sunny`) | `86` | `633.7k` | `27/27 (4 / 7 / 16)` | `915` (41 batches) | `18.24857°N, 109.49713°E (4.5m)` |
| 4 | 椰梦长廊步道 (`coconut_boardwalk`) | `68` | `604.3k` | `27/27 (4 / 7 / 16)` | `915` (41 batches) | `18.24816°N, 109.49664°E (3.8m)` |
| 5 | 解放路老城 (`jiefang_old_town`) | `56` | `502.4k` | `27/27 (0 / 13 / 14)` | `915` (41 batches) | `18.24853°N, 109.50128°E (4.8m)` |
| 6 | 天际线与鹿回头 (`skyline_luhuitou`) | `112` | `603.1k` | `27/27 (1 / 8 / 18)` | `915` (41 batches) | `18.24924°N, 109.49341°E (58m)` |

- **软件渲染基线**：纯 CPU 软渲染即维持 `10–13 FPS`（`77–100 ms/frame`），且 WASD 漫游可实时触发空间分块 LOD 动态切换（`L0:1 L1:8 L2:18 → L0:1 L1:6 L2:20`）。
- **MacBook Air M5（24GB 统一内存）余量评估**：由于同屏 Draw Calls 仅 **`56 – 112`**、静态阴影贴图按需缓存且全部几何经 Meshopt 压缩（总显存占用 `< 260 MB`），在 Apple M5 GPU 及主流硬件加速浏览器上可轻松跑满 **60 FPS**，为后续扩展至数平方公里及全三亚市区预留了充足性能余量。

