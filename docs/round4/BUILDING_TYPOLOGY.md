# HAINAN ONLINE · ROUND 4 — 三亚原生建筑类型学与模块化立面规范（BUILDING TYPOLOGY）

- **制定背景**：针对 Round 3.6 审计暴露的 `AUTH-ARCH-001`（将三亚湾 43.6% 现代建筑错误归类为海口骑楼）与 `AUTH-WORLD-001`（99.4% 建筑为无阳台平顶旧盒），本轮依据三亚真实城市肌理建立 **10 类三亚原生建筑谱系** 与 **Blender 4.0.2 模块化构件库**。

---

## 一、全三亚 27,970 栋实测建筑原生类型分布（固定分类规则产出）

| 三亚建筑类型 ID | 中文类别 | 全三亚实测栋数 | 占比 | 典型层数与构造特征 | 配套 PBR 材质与模块化构件 |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `walkup_tiled_residential` | 1990–2000s 瓷砖步梯住宅 | 7,566 | 27.1% | 4–7 层、外墙小块米白/浅灰瓷砖、外飘防盗窗、底层卷闸商铺 | `building_ceramic_tile` + `r4_arch_antitheft_grille` + `r4_arch_ac_cage` |
| `urban_village` | 城中村自建握手楼 | 6,954 | 24.9% | 3–6 层、紧凑高密度、外露空调外机与不锈钢水箱 | `building_plaster_salt` + `r4_arch_window_louver` + `r4_arch_rooftop_kit` |
| `rural_village_house` | 海南热带乡村民居 | 5,595 | 20.0% | 1–3 层、坡屋顶/平顶露台、院落入口 | `building_stucco_warm` + 乡村庭院绿化 |
| `modern_residential` | 普通现代中高层住宅 | 3,339 | 11.9% | 7–14 层、通廊式凹阳台、铝合金推拉窗 | `building_stucco_warm` + `r4_arch_balcony_recessed` |
| `modern_seaview_highrise` | 滨海高层度假公寓 | 2,748 | 9.8% | 12–30 层、1.5m 深凹观海阳台、钢化玻璃护栏、浅米白立面 | **`r4_hero_sanya_residential.glb`** + `r4_arch_balcony_recessed` + `r4_arch_rooftop_kit` |
| `hotel_resort` | 热带滨海酒店与度假村 | 798 | 2.9% | 大跨度裙楼、宽挑檐、热带木纹饰面与玻璃幕墙 | `building_stucco_warm` + `interior_wood_warm` |
| `historic_qilou` | 局部老城骑楼（仅限解放路/胜利路/崖城老街） | 533 | **1.9%** | 2–4 层、首层内退廊道与百叶窗（**从误植的 43.6% 精准收敛至 1.9%！**） | 核心 4 处 G4 店面 + 保留老城街段 |
| `industrial_warehouse` | 工业与仓储厂房 | 273 | 1.0% | 1–2 层大跨度彩钢/混凝土立面 | `urban_metal_shutter` + `building_concrete_raw` |
| `public_civic` | 公共/教育/医疗/交通枢纽建筑 | 137 | 0.5% | 规整柱网、大面积采光窗与雨棚 | `building_concrete_raw` + 幕墙玻璃 |
| `commercial_podium` | 商业综合体与沿街底商裙楼 | 27 | 0.1% | 首层 4.2m 层高、宽门头灯箱与玻璃橱窗 | `r4_arch_shopfront_bay` |

---

## 二、模块化建筑构件库与英雄样板（100% UV + CC0 Poly Haven PBR）

全部资产建于可编辑母工程 [`art-source/architecture/r4_sanya_architecture_master.blend`](../../art-source/architecture/r4_sanya_architecture_master.blend) 并经 Meshopt 压缩输出至 `shared-assets/architecture/{lod0,lod1}/`：
1. **`r4_hero_sanya_residential.glb`**（Hero Asset #3）：5 层现代海景住宅 + 首层 4 开间商业底商、每层 3 组 1.6m 深凹观海阳台、玻璃栏杆、侧装空调机位与屋顶电梯间/水箱（4,128 三角面，100% UV，16 张嵌入 PBR 贴图）。
2. **`r4_arch_balcony_recessed.glb`**：带真实楼板厚度、瓷砖分户墙、钢化玻璃栏板与金属扶手的深凹阳台模块。
3. **`r4_arch_window_louver.glb`**：带外凸混凝土滴水窗台、金属窗框与中梃的推拉窗组件。
4. **`r4_arch_ac_cage.glb`**：空调外机与双角铁支架组件。
5. **`r4_arch_antitheft_grille.glb`**：海南 90–2000s 步梯房标志性外飘不锈钢防盗窗笼。
6. **`r4_arch_shopfront_bay.glb`**：底层临街商铺（瓷砖柱、木纹门头招牌、金属卷闸门箱与落地玻璃）。
7. **`r4_arch_rooftop_kit.glb`**：电梯机房、不锈钢水箱与倾斜太阳能热水器屋顶套件。
