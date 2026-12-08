# HAINAN ONLINE · ROUND 4 — 三亚全域地理信息数据目录（GIS DATA CATALOG）

- **地理范围**：完整三亚市四行政区（WGS84 `108.90°E–109.85°E`, `18.12°N–18.65°N`，约 `95 km × 58 km` 覆盖完整 `~1,921 km²` 陆域及近海岛屿）
- **统一坐标基准**：WGS84 (`EPSG:4326`) → ECEF → 局部切平面 ENU（权威原点 `18.2450°N, 109.5005°E`, `EGM96_MSL`，与 `packages/geo-engine/index.ts` 及 Round 2/3/3.5 三亚湾核心区 1:1 对齐，零漂移）
- **自动化构建脚本**：[`city-forge/build_full_sanya_gis.py`](../../city-forge/build_full_sanya_gis.py)

---

## 一、已核实并实际入库的地理数据集清单

| 数据集 ID | 来源与下载地址 | 数据日期 | 坐标系与精度 | 覆盖范围 | 原始 / 入库体积 | 授权协议 | 数据真实性分级 | 商业公开发行合规 | 加工方法与缺失说明 |
| :--- | :--- | :---: | :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| **`osm_hainan_pbf`** | OpenStreetMap 海南省完整提取（`https://download.openstreetmap.fr/extracts/asia/china/hainan-latest.osm.pbf`） | `2026-12-01` | WGS84 矢量米级 | 完整三亚四行政区（`85,066` 要素：`27,970` 有效建筑多边形、`10,604` 道路、`2,227` 水系海岸、`3,856` 土地/自然） | 原始全岛 `10.93 MB` / 三亚 PBF `2.7 MB` / 646 空间瓦片 `7.63 MB` | **ODbL-1.0** | 轮廓/道路 **`A`**；显式高程/层数 **`A/B`**；推断高度 **`C`** | **允许（需保留 OSM 署名）** | `osmium extract` + `osmium export` 切分至 2km×2km 空间瓦片；缺失：农村/崖州局部村落 OSM 建筑覆盖较稀疏（已如实记录，未伪造） |
| **`osm_sanya_admin_4`** | OpenStreetMap Nominatim 官方行政区多边形（吉阳 `osm_r5401287`、天涯 `osm_r5401297`、海棠 `osm_r5401262`、崖州 `osm_r5401301`） | `2026-12-08` | WGS84 多边形 | 完整三亚四行政区 100% | `sanya_districts_wgs84.json` | **ODbL-1.0** | **`A`** | **允许** | Shapely 空间点面包含判定，为 27,970 栋建筑逐栋归属行政区 |
| **`aws_terrarium_dem`** | AWS Mapzen/Copernicus Terrarium Global DEM z10（`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/10/{821..824}/{457..459}.png`，共 12 瓦片） | `2026-12-08` | Web Mercator -> WGS84 `256×192`（~340m 网格，高程量化 `0.1m`） | 完整三亚四区山脉、河谷、海湾与近海（实测最高海拔 `1,326.0m`） | `sanya_full_dem_i16.bin` (`98.3 KB`) | **AWS Open Data / ESA / SRTM Public** | **`A`** | **允许** | 融合至 `cities/sanya/terrain/`，在三亚湾 1.11 km² 核心区下方平滑避让以与高精 30m 地形无缝衔接 |
| **`copernicus_glo30_core`** | Copernicus DEM GLO-30（`data/processed/sanya_dem_macro.npz`） | `2024–2026` | WGS84 30m | 三亚湾核心区 | `68.6 KB` | **ESA Copernicus Free License** | **`A`** | **允许** | 保留原有高精海岸高程与 SDF |
| **`overture_sanya_core`** | Overture Maps（`data/processed/sanya_fused.json`） | `2025–2026` | WGS84 | 三亚湾核心 715 栋补充足迹 | `4.78 MB`（原融合档） | **CDLA-Permissive-2.0** | **`A/B`** | **允许** | 与 OSM 核心 715 栋建立稳定 ID 逐栋升级台账 |
| **`global_building_atlas`** | TUM `zhu-xlab/GBA.LoD1`（`DOI: 10.5194/essd-17-6647-2025`） | `2025` | 3m ML 高度 | 覆盖三亚（`asiawest/e105_n20_e110_n15`） | 仅审计，未入运行时包 | **CC BY-NC 4.0（非商用限制）** | **`B`**（仅参考） | **❌ 禁止入公开发行包** | 严守授权合规红线：仅作覆盖率研究参考，**绝不混入可发行游戏资产** |

---

## 二、数据真实性分级（A / B / C / D）实测占比

在全三亚 `27,970` 栋真实入库建筑中（统计源：[`cities/sanya/gis/spatial_index.json`](../../cities/sanya/gis/spatial_index.json)）：
- **建筑平面轮廓（Footprint）**：**`27,970 / 27,970`（100.0%）属于 Grade A（真实 OpenStreetMap 测绘轮廓）**。
- **建筑高度与层数属性**：明确记录 `by_height_authenticity_grade`——显式 `height`（Grade A）与显式 `building:levels`（Grade B）严格保留原值，其余未标注高度建筑标注为 **Grade C（基于三亚城市类型学与占地面积规则推断）**，绝不把推断高度伪装成实测测绘。
- **游戏玩法室内与任务对象**：统一标记为 **Grade D（原创游戏设计内容）**。
