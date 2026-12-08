# HAINAN ONLINE · ROUND 4 — 共享 PBR 材质与纹理库（MATERIAL LIBRARY）

- **授权合规声明**：本库全部 14 套基础环境/建筑/植被/布料 PBR 贴图均通过自动化脚本 [`asset-pipeline/import/fetch_polyhaven_pbr_r4.py`](../../asset-pipeline/import/fetch_polyhaven_pbr_r4.py) 直接从 **Poly Haven API** 获取，全部为 **CC0 1.0 Universal（公有领域无限制商用与开源分发）**，逐张记录原始 URL 与 SHA-256 哈希于 [`shared-assets/materials/PROVENANCE.json`](../../shared-assets/materials/PROVENANCE.json)。
- **体量控制**：全部 14 套 × 3 通道（Albedo + OpenGL Normal + Roughness = **42 张 512² WebP 运行时 PBR 贴图**）总计仅 **`1.73 MB`**；同时保留无损 PNG 源图（`13.11 MB`）用于 Blender 母工程打包与 Optional HD Pack。

---

## 一、14 套共享 CC0 1.0 PBR 材质总表

| 材质 ID（`hainan-core:`） | Poly Haven 源 ID | 授权 | 通道 | 用途范围 |
| :--- | :--- | :---: | :---: | :--- |
| `building_stucco_warm` | `white_stucco` | CC0 1.0 | Albedo / Normal / Rough | 三亚现代住宅、海景公寓与热带灰泥立面 |
| `building_plaster_salt` | `blue_plaster_weathered` | CC0 1.0 | Albedo / Normal / Rough | 海风盐雾侵蚀老建筑与城中村墙面 |
| `building_concrete_raw` | `brushed_concrete_04` | CC0 1.0 | Albedo / Normal / Rough | 现浇阳台楼板、屋顶机房、桥梁与商业裙楼 |
| `building_ceramic_tile` | `anti_skid_tiles` | CC0 1.0 | Albedo / Normal / Rough | 三亚 1990–2020s 外墙瓷砖法线与粗糙度细节 |
| `interior_tile_clean` | `blue_floor_tiles_01` | CC0 1.0 | Albedo / Normal / Rough | 便利店、食肆、公寓大堂室内地砖 |
| `road_asphalt_tropical` | `asphalt_02` | CC0 1.0 | Albedo / Normal / Rough | 城市干道、支路与雨后湿润沥青路面 |
| `sidewalk_paver_sanya` | `brick_pavement` | CC0 1.0 | Albedo / Normal / Rough | 人行道、椰梦长廊铺装与骑楼地砖 |
| `nature_palm_bark` | `palm_tree_bark` | CC0 1.0 | Albedo / Normal / Rough | 椰子树环纹树干（彻底替代 R3.5 无贴图灰管） |
| `nature_banyan_bark` | `bark_brown_01` | CC0 1.0 | Albedo / Normal / Rough | 大叶榕主干、气生根与小叶榄仁枝干 |
| `nature_sanya_sand` | `aerial_beach_03` | CC0 1.0 | Albedo / Normal / Rough | 三亚湾海岸沙滩细沙 |
| `char_fabric_cotton` | `cotton_jersey` | CC0 1.0 | Albedo / Normal / Rough | 角色短袖 T 恤、衬衫、制服织物纹理 |
| `char_fabric_denim` | `denim_fabric` | CC0 1.0 | Albedo / Normal / Rough | 角色长裤、短裤丹宁斜纹布料 |
| `interior_wood_warm` | `american_walnut_veneer` | CC0 1.0 | Albedo / Normal / Rough | 室内木纹柜台、咖啡桌、招牌与长椅 |
| `urban_metal_shutter` | `corrugated_iron` | CC0 1.0 | Albedo / Normal / Rough | 临街商铺卷闸门、防盗窗、空调外机与水箱 |

---

## 二、专项自研纹理图集（100% 原创 MIT/CC0）

- **角色纹理（`shared-assets/characters/textures/`）**：面部与日光肤质图集（含虹膜/瞳孔/睫毛/眉/鼻翼/唇色）、发丝纹理、热带度假印花衬衫、鞋履纹理。
- **载具纹理（`shared-assets/vehicles/textures/`）**：珍珠白/海银金属清漆、海南绿电出租车涂装、三亚 8 路滨海公交蓝白涂装、轮胎胎纹、前格栅、琼 B 车牌、深色内饰织物。
- **热带叶片 Alpha 镂空贴图（`shared-assets/nature/textures/`）**：羽状椰叶（`r4_palm_frond_rgba.png`）、大叶榕/小叶榄仁热带阔叶簇（`r4_tropical_leaves_rgba.png`）、三角梅繁花叶簇（`r4_bougainvillea_rgba.png`）。

---

## 三、运行时二进制取证对比（Round 3.5 vs Round 4）

| 指标 | Round 3.5（38 套 LOD0） | Round 4（28 套 LOD0） |
| :--- | :---: | :---: |
| **运行时图元 UV 覆盖率（`TEXCOORD_0`）** | `0 / 449`（**`0.0%`**） | **`100.0%`（全部图元携带有效 UV）** |
| **绑定真实图像贴图材质占比** | `0 / 246`（**`0.0%`**） | **`100.0%`（全部材质绑定 PBR 贴图）** |
| **Meshopt 压缩保留纹理与 UV** | 误删全部 UV | `optimize_r4_glbs.mjs` 完整保留 UV、贴图、骨骼与动画 |
