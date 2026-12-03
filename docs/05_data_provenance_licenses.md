# 05 · 数据来源、授权审计与实测/推断分级说明

> **核心承诺**：本项目严格遵守开源与地理数据授权条款，**绝不上传任何密钥或未经授权的第三方资产，绝不将推测数据标注为实测数据**。

## 1. 地理与高程数据源清单及授权审计

| 数据源 | 覆盖内容 | 获取脚本 | 授权协议 | 公开发布与商用条件 | 本项目采用状态 |
|---|---|---|---|---|---|
| **OpenStreetMap** (`api.openstreetmap.org/api/0.6/map`) | 三亚核心区 616 栋建筑轮廓、91 条道路、凤凰岛海岸线 (`way/89355728`)、凤凰岛大桥 (`way/145743176`)、三亚河、公园与 POI | `gis/fetch_sanya_gis.py` | **ODbL 1.0** | 可公开与商用，需署名 `© OpenStreetMap contributors` 且衍生数据库遵循 Share-Alike | **已采用（核心底座）** |
| **Overture Maps** (`overturemaps` CLI / S3 Parquet) | 824 栋建筑轮廓（补齐 OSM 缺失的 **208 栋建筑，覆盖率 +33.8%**）、198 条交通段、46 个宏观水体面、土地覆盖/利用、基础设施 | `gis/fetch_sanya_gis.py` | **CDLA-Permissive-2.0 / ODbL 1.0**（按要素 `sources[].license` 保留） | 可公开与商用，保留各上游要素来源署名 | **已采用（多源融合）** |
| **Copernicus DEM GLO-30** (`copernicus-dem-30m` AWS Open Data S3) | `N18_00_E109_00` 30m 真实数字高程模型（覆盖三亚湾、市区、鹿回头山体 `212.1m` 及大东海） | `gis/fetch_sanya_gis.py` | **ESA Copernicus Free License** (`DOI: 10.5270/ESA-c5d3d65`) | 免费公开及商用，需按 ESA 规范署名 | **已采用（真实高程与远景山体）** |
| **GlobalBuildingAtlas** (`zhu-xlab/GlobalBuildingAtlas`, TUM) | 确认存在覆盖三亚瓦片 `asiawest/e105_n20_e110_n15`（3m 分辨率 PlanetScope 高度推断） | `gis/fetch_sanya_gis.py`（仅审计索引） | `GBA.ODbLPolygon` 为 **ODbL**；`GBA.Height` / `GBA.LoD1` / `GBA.Polygon` 为 **CC BY-NC 4.0（非商业）** | **存在非商用限制且与 ODbL 存在许可冲突** | **仅作可用性与合规审计，未混入公开发布的游戏运行时资产** |

## 2. PBR 材质与天空 HDRI 资产授权（100% CC0 1.0）

所有运行时与 Blender 源工程使用的真实扫描贴图均通过 [`gis/fetch_pbr_textures.py`](file:///home/antigravity/manyIwant/hainan-online/gis/fetch_pbr_textures.py) 自动拉取，完整记录在 [`assets/textures/PROVENANCE.json`](file:///home/antigravity/manyIwant/hainan-online/assets/textures/PROVENANCE.json)：

- **Poly Haven（CC0 1.0 Universal）**：
  - PBR 贴图（Albedo + OpenGL Normal + Roughness）：`asphalt_02`（滨海沥青道路）、`aerial_sand`（三亚湾沙滩）、`plastered_wall`（热带建筑灰泥）、`concrete_wall_004`（建筑混凝土/人行道）、`aerial_rocks_02`（海岸礁石）、`bark_brown_02`（椰树/榕树树皮）、`wood_planks`（椰梦长廊木栈道/观海亭）、`aerial_grass_rock`（滨海草地与山体植被）
  - 天空 HDRI：`aristea_wreck_puresky`（热带晴天滨海 IBL）、`belfast_sunset_puresky`（傍晚凤凰岛金色落日 IBL）
- **ambientCG（CC0 1.0 Universal）**：
  - PBR 贴图：`Tiles141`（三亚老城区外墙瓷砖与陶瓦）

## 3. 建筑高度：实测数据 vs 推断数据严格分级账本

在 [`data/processed/sanya_fused.json`](file:///home/antigravity/manyIwant/hainan-online/data/processed/sanya_fused.json) 与资产注册表中，**每一栋建筑都显式携带 `height_provenance` 字段**，绝不把估算数据冒充实测数据：

| `height_provenance` 标签 | 含义 | 当前三亚核心区数量 | 备注 |
|---|---|---|---|
| `verified_architectural_spec` | 公开建筑设计与工程资料核实的实测参数 | **5 栋**（凤凰岛五栋 MAD 异形塔楼，`99.8m / 28F`） | 结合官方设计参数独立精细建模 |
| `measured_osm` | OpenStreetMap 显式标注的 `height` 标签 | **1 栋** | 实测保留 |
| `measured_osm_levels` | OpenStreetMap 显式标注的 `building:levels` 层数换算 | **17 栋** | 保留原始层数 |
| `inferred_footprint_typology` | **显式标注为推断值**：基于真实占地轮廓面积与街区建筑类型（海景公寓/老城居民楼/骑楼商业）估算 | **803 栋** | **诚实标记数据缺口**，后续可通过实地街景拍照、无人机正射或合规测绘数据逐栋替换为实测值 |

## 4. 已知数据缺口与后续补全计划

1. **三亚老城区建筑高度实测覆盖率低**：OSM 与 Overture 在三亚中心城区仅有 ~2.2% 建筑带有实测高度/层数标签（这是中国多数二三线城市开放地图的普遍现状）。已建立逐栋 `height_provenance` 账本，方便后续接入本地实拍照片（可结合 `city3d-skill` 的 `TO_SHOOT.md` 采集清单思路）持续校正。
2. **Copernicus DEM GLO-30 为 DSM（含地表建筑顶面）**：在市区平坦区域若直接使用原始 DSM 会导致路面出现建筑残影凸起；本项目在 [`terrain_builder.py`](file:///home/antigravity/manyIwant/hainan-online/city_forge/terrain/terrain_builder.py) 中对沿海城区平原进行了高程平滑滤波，同时在鹿回头与大东海山体区域保留了 100% 原始 30m 真实山体高程（最高 `212.1m`）。
3. **跨城融合声明**：本项目未包含、未逆向、也未复制任何外部海口开发团队的代码或三维资产。
