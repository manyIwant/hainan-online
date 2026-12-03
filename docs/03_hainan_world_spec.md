# 03 · 海南全岛多城市开放世界架构规范（含海口合并契约）

> **设计原则**：三亚不是一个封闭的独立 Demo，而是《海南 Online》全岛开放世界的首个标准城市模块。在不假设取得海口项目源码、不未经授权复制任何外部资产的前提下，从第一天建立可独立演进、未来可无缝合并的跨城市工程规范。

## 1. 全岛统一地理坐标约定

整个海南岛位于东经 `108.6°E – 111.1°E`、北纬 `18.1°N – 20.2°N`，**完全落入单一投影分带 `EPSG:32649`（WGS 84 / UTM Zone 49N，中央经线 `111°E`）**内，全岛长度变形 `< 0.04%`。

| 层级 | 坐标系 | 轴向定义 | 用途 |
|---|---|---|---|
| **全岛权威基准** | `EPSG:4326` (WGS84) | `(lon°, lat°, elev_m)` | 所有原始 GIS、资产注册表、跨城高速/高铁连接节点 |
| **米制平面基准** | `EPSG:32649` (UTM 49N) | `(Easting_m, Northing_m)` | 无缝米制计算、多城市拼接偏移量计算 |
| **城市局部渲染原点（Local ENU）** | 各城市 `city.config.json` 声明 `local_origin_utm49n` | **Blender**: `+X 东, +Y 北, +Z 上`<br>**glTF/Three.js**: `+X 东, +Y 上, -Z 北` | 消除 32-bit 浮点顶点抖动（Float Jitter），确保每座城市内部精度达毫米级 |
| **高程基准** | EGM2008 / Copernicus DEM 平均海平面 | `0.0 m` = 海平面 | 海岸线、海面 Shader 与跨城地形拼接完全统一 |

### 三亚模块原点（实测转换值）

- **WGS84 原点**：`lon = 109.4970°E, lat = 18.2440°N`（凤凰岛桥头公园 × 三亚湾路交汇处）
- **UTM 49N 锚点**：`Easting = 341093.994 m, Northing = 2017833.701 m`
- **转换公式**：
  - `east_m = utm_easting - 341093.994`
  - `north_m = utm_northing - 2017833.701`
  - `gltf_x = east_m`, `gltf_y = elev_m`, `gltf_z = -north_m`

## 2. 城市资产包目录规范

每个城市作为独立自包含目录挂载在 `world/cities/<city_id>/` 下：

```text
world/
├── hainan_world.json                     # 全岛主索引（CRS、分块规范、跨城廊道、城市挂载表）
└── cities/
    ├── sanya/                            # [Active] 三亚城市模块
    │   ├── city.config.json              # 原点、边界、分区、跨城入口、验收机位
    │   ├── chunks/chunk_index.json       # 250m × 250m 空间分块与 LOD0/1/2/碰撞体路径
    │   ├── registry/asset_registry.json  # 资产唯一 ID、分类、坐标、来源、授权、面数
    │   └── instances/instanced_props.json# GPU 实例化摆放表（植被、路灯、公交站等）
    └── haikou/                           # [Reserved] 预留给海口开发团队独立接入
        └── city.config.json              # 只需提供同等 Schema，无需改动三亚任何资产
```

## 3. 空间分块与运行时城市加载接口

- **分块尺寸**：`250m × 250m`（每块独立导出 `_lod0.glb`、`_lod1.glb`、`_lod2.glb` 与 `_col.glb`）。
- **流式距离阈值**：
  - `0 – 420 m`：`LOD0`（完整 3D 阳台、门窗、遮阳板、底层商铺招牌、空调外机、512px PBR 贴图）
  - `420 – 950 m`：`LOD1`（简化阳台层板 + 连续玻璃带，无贴图轻量化材质）
  - `950 – 2400 m`：`LOD2`（纯净天际线体块）
  - `> 2400 m`：自动卸载并调用 `geometry.dispose()` / `material.dispose()` 释放显存。
- **多城加载接口**：见 [`WorldRegistry`](file:///home/antigravity/manyIwant/hainan-online/runtime/src/core/WorldRegistry.ts) 与 [`CityCoordinateSystem`](file:///home/antigravity/manyIwant/hainan-online/runtime/src/core/CoordinateSystem.ts)。未来加载海口时，只需在 `hainan_world.json` 将 `haikou.status` 切换为 `"active"`，运行时即可按玩家所在经纬度无缝切换局部原点或通过 `G98 环岛高速 / 环岛高铁` 跨城传送节点平滑过渡。

## 4. 跨城市交通连接预留

在 `world/hainan_world.json` 中已定义 3 条全岛主干廊道与三亚端入口坐标（`intercity_gateways`）：
1. **`g98-hainan-ring-east`**：G98 环岛高速东线（海口 ↔ 文昌 ↔ 琼海 ↔ 万宁 ↔ 三亚）
2. **`g98-hainan-ring-west`**：G98 环岛高速西线（海口 ↔ 儋州 ↔ 东方 ↔ 乐东 ↔ 三亚）
3. **`hainan-ring-hsr`**：海南环岛高铁
