# HAINAN ONLINE · ROUND 3.6 — 纯美术与视觉品质独立评分报告（ART QUALITY SCORE）

- **纯美术独立总分**：**`46.5 / 100`**
- **客观等级定性（对照 0–100 标尺）**：**`40–59` 档 ——「具有完整视觉表现，但资产明显粗糙」**
- **严正声明**：本评分**完全拒绝继承 Round 3.5 的 `88.6/100`**（该分数将 Project Local World、Art Lab 2.0、性能与诚实度等 30 分工程指标强行混入美术总分，且对 99.4% 未升级建筑与 0% 纹理/0 骨骼视而不见）。本报告**100% 严格按 9 项纯视觉与艺术维度独立评分，不混入任何工程、压缩、离线或性能加分。**

---

## 一、9 项纯美术维度逐项独立打分表（满分 100）

| # | 独立美术维度 | 满分 | 独立得分 | 得分率 | 核心扣分铁证（原始截图与取证索引） |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **1** | **建筑与城市立面** | 15 | **6.0** | 40% | ① 全城 715 栋仅 **4 栋（0.56%）** 挂载 R3.5 骑楼，711 栋仍是无阳台重复黑方块窗格的 R2 旧盒子（`arch_hero_vs_legacy_contrast.png`、`lighting/09_long_view_clear_noon.png`）；② 4 栋骑楼拱券为粗糙多边形台阶块且墙面布满斜向阴影条纹（`ux_01_hud_exploration.png`、`lighting/07_rain.png`）；③ 凤凰岛跨海大桥桥台悬空未接道路（`veg_palm_closeup.png`）。 |
| **2** | **角色与动画可信度** | 15 | **5.5** | 37% | ① **取证确认 0 Armature / 0 SkinnedMesh / 0 烘焙动画**，全部 7 套角色属于 **B 类「平滑处理后的拼接玩偶」**（`JS Math.sin` 摆动）；② 肘部明显截断环缝、手腕肉眼可见空气断隙、膝盖球状拼缝、浮空背包、小贩围裙锯齿穿模（`char_player_front.png`、`char_vendor.png`、`ux_01_hud_exploration.png`）；③ 7 个原型几乎共用完全相同的身体比例，且 0 张皮肤/眼球/服装纹理。 |
| **3** | **车辆与交通资产** | 12 | **5.5** | 46% | ① 轿车呈“肥皂盒浮筒”造型，**无轮拱开孔**（轮胎直接穿插在完整车裙上）、突兀棉球状车灯、无车门缝（`veh_sedan_side.png`、`live_sedan_front34.png`）；② **电动车后视镜无支架悬空 + 坐垫悬空浮起**（`veh_scooter_hero.png`）；③ **游艇飞桥顶棚与栏杆悬空脱离**（`veh_yacht_hero.png`）；④ **8 路公交内饰车厢地板鼓包穿模座椅**（`live_bus_cabin_aisle.png`）且行车全为无司机幽灵车。 |
| **4** | **室内空间与陈设** | 10 | **5.5** | 55% | ① 4 间室内确实实现了无缝步入与基本中文招牌，但空间过空、墙壁与天花板为平坦单色块（`int_yefeng_back_to_street.png`、`int_qingbuliang_hero.png`）；② 货架商品为**无标签彩色立方体与光滑圆柱**（`ux_06_npc_dialogue_modal.png`）；③ 公寓前台“电梯门”是一块无门框无按钮的空白灰矩形，吊灯为粗模多边形面团（`int_residence_hero.png`）；④ 室内缺乏接触阴影与间接光层次，家具明显漂浮感。 |
| **5** | **植被与自然环境** | 10 | **4.5** | 45% | ① 海水、沙滩与凤凰岛远景轮廓表现良好（`veg_sand_water_boundary.png`，为本项主要得分来源）；② **致命 P0 缺陷 `AUTH-VEG-001`**：全城大量旧版大叶榕/小叶榄仁树冠矩阵坍缩到地面形成“薄荷绿多面体圆球 + 顶部裸露灰木棍”（出生第一帧 `02_spawn_first_impression.png`、`veg_banyan_roots_closeup.png`）；③ **新旧椰子树同坑双生重叠**，新版 R3.5 椰树为纯灰白无贴图光滑塑料管（`veg_palm_closeup.png`）；④ 广场地砖与草地无实体路缘石过渡（`veg_curb_grass_seam.png`）。 |
| **6** | **材质与纹理精细度** | 10 | **4.0** | 40% | ① **取证致命铁证**：全部 38 套 R3.5 LOD0 GLB 的 **246 个材质中 0 个含图像贴图（100% 纯标量 Principled BSDF）**，且 **449 个运行时图元中 0 个含 UV（0.0%）**；② 全城角色、车辆、建筑挂件与室内家具呈现统一的“无纹理橡皮泥/塑料模型质感”；③ 仅依赖旧版地面/海面/招牌 Canvas 纹理维持最低限度表面信息。 |
| **7** | **光影、大气与夜景表现** | 12 | **8.5** | 71% | **纯美术中相对最好的单项**。① 晴天正午色彩明快，黄昏长影有层次，雨后湿地面倒影效果直观（`lighting/04_dusk.png`、`07_rain.png`），夜景便利店暖光外溢较 Round 3 蓝雾有实质进步（`05_night.png`）；② 扣分：CSM 阴影在骑楼墙面产生全幅斜向阴影条纹（`AUTH-LIGHT-001`）；阴天消融测试（`lighting/10_long_view_overcast_flat_ablation.png`）暴露出失去直射阳光后全城瞬间退化为无 AO 的 2005 灰白模；夜景远处老盒子仍为复制粘贴统一黄窗格且无真实雷阵雨状态。 |
| **8** | **地域特色与视觉叙事** | 8 | **4.5** | 56% | 有椰树、凤凰岛、清补凉、8 路公交、热带阵雨打伞等海南元素；但存在**严重地域错位（把海口骑楼硬套在三亚湾 43.6% 现代楼宇上）**，且缺乏海南街头高密度烟火气（电动车阵、果摊、排档、真实彩色招牌、多样化建筑生活痕迹）。 |
| **9** | **全城统一性与完成度** | 8 | **2.5** | 31% | **全作最严重短板**。① 四代资产（R1/R2/R3/R3.5 共 99 GLB）生硬拼盘；② 0.56% 英雄街区与 99.44% 遗留灰盒子的割裂在 2 米距离内即肉眼穿帮（`lighting/09_long_view_clear_noon.png`）；③ 英雄店面旁 1 米就是大片空白灰平地，外围 16 个非展示采样点 71% 为荒凉老盒子或空地；④ 存在 NPC 站进汽车里、NPC 互相穿模、出生相机被柱子挡死等多处低级穿帮。 |
| — | **纯美术与视觉品质总分** | **100** | **46.5** | **46.5%** | **诚实定位：早期可运行垂直切片（Pre-Alpha），尚未跨入成熟独立/商业游戏美术门槛（≥70 分）。** |

---

## 二、为什么 Round 3.5 的「88.6/100」完全站不住脚？

| 偏差根源 | Round 3.5 自评做法 | Round 3.6 独立审计纠偏 |
| :--- | :--- | :--- |
| **1. 偷换评分子项** | 把 Project Local World、Art Lab 2.0、性能与诚实度塞入美术总分（占 30 分并给出 ~29/30 满分） | 全部剥离至独立技术维度，纯美术只看眼睛看到的画面与资产取证结果 |
| **2. 采样严重偏置** | 仅在光明街 140m 精装走廊挑好角度拍 12 张 4K 展示板，回避 99.4% 老盒子区域与破损点 | 24 点全城网格采样（66.7% 非展示区）+ 资产四视图/线框/泥模 + 阴天消融直曝真实底色 |
| **3. 以“有进步”当“达标”** | 把「比 Round 3 方块人圆润了一点」直接当成商业角色，打 8.5–9/10 高分 | 对标行业真实标准（GTA VI / 如龙 8 / Alba / 标准 `SkinnedMesh`）：无骨骼、无贴图、断腕缝的拼接玩偶只能给 `5.5/15` |
| **4. 忽略穿帮硬伤** | 未检出或淡化坍缩榕树球、摩托悬空镜、公交地板穿模、墙面阴影条纹、NPC 穿进轿车 | 全部固定为 P0/P1 原图铁证，列入 [`DEFECT_REGISTER.md`](DEFECT_REGISTER.md) |

---

## 三、本轮视觉证据总索引

- 标注缺陷证据板 01（角色与载具）：[`defects/defect_sheet_01_chars_vehicles.png`](../../art-lab/review/round36/defects/defect_sheet_01_chars_vehicles.png)
- 标注缺陷证据板 02（0.56% 覆盖与破损植被）：[`defects/defect_sheet_02_world_coverage_trees.png`](../../art-lab/review/round36/defects/defect_sheet_02_world_coverage_trees.png)
- 标注缺陷证据板 03（室内、阴影条纹、出生相机与夜景）：[`defects/defect_sheet_03_interiors_lighting_ux.png`](../../art-lab/review/round36/defects/defect_sheet_03_interiors_lighting_ux.png)
- 全城 715 栋建筑热力图：[`random-world-sampling/city_quality_heatmap.png`](../../art-lab/review/round36/random-world-sampling/city_quality_heatmap.png)
- 执行总览评审板：[`final/r36_authenticity_executive_board.png`](../../art-lab/review/round36/final/r36_authenticity_executive_board.png)
