# HAINAN ONLINE · ROUND 3.6 — 独立缺陷总台账（DEFECT REGISTER）

- **审计基准提交**：`experiment/round35-substance` @ `6733601f5597c439e3a828380184794ad4364ba3`
- **台账规模**：共登记 **24 项**经实测复现、具备原始截图或二进制取证铁证的真实缺陷（**P0 致命级 `6` 项 / P1 严重级 `14` 项 / P2 中等及口径级 `4` 项**）。
- **标注缺陷证据板**：
  - [`defects/defect_sheet_01_chars_vehicles.png`](../../art-lab/review/round36/defects/defect_sheet_01_chars_vehicles.png)
  - [`defects/defect_sheet_02_world_coverage_trees.png`](../../art-lab/review/round36/defects/defect_sheet_02_world_coverage_trees.png)
  - [`defects/defect_sheet_03_interiors_lighting_ux.png`](../../art-lab/review/round36/defects/defect_sheet_03_interiors_lighting_ux.png)

---

## 一、P0 致命阻断级缺陷（必须优先根治，否则严禁宣告美术达标）

| 缺陷编号 | 所属模块 | 缺陷标题与客观现象 | 实测根因定位 | 原始证据索引 |
| :---: | :---: | :--- | :--- | :--- |
| **`AUTH-WORLD-001`** | 全城覆盖 | **0.56% 展示走廊盆景幻觉**：全城 715 栋 GIS 建筑仅 4 栋（~0.009 km²）挂载 R3.5 模块化骑楼；711 栋（99.44%）仍为 R2 重复贴图旧方盒；24 点采样中 17/24（70.8%）为旧盒子或荒凉空地 | 仅手工摆了 4 个 G4 英雄店面，未建立覆盖全城的程序化模块化建筑立面系统 | [`city_quality_heatmap.png`](../../art-lab/review/round36/random-world-sampling/city_quality_heatmap.png) · [`arch_hero_vs_legacy_contrast.png`](../../art-lab/review/round36/architecture/arch_hero_vs_legacy_contrast.png) · [`sample_s18.png`](../../art-lab/review/round36/random-world-sampling/sample_s18.png) |
| **`AUTH-CHAR-001`** | 角色资产 | **零骨骼蒙皮与 B 类香肠拼接玩偶**：角色肘部可见水平截断环缝、手腕存在肉眼可见空气断隙、膝盖球节凸起、走路跑步为僵硬机械摆臂 | 取证确认 `.blend` 中 `0` Armature、GLB 中 `0` Skin / `0` Animation；纯刚体子网格挂载 Empty + JS `Math.sin` 旋转 | [`char_player_front.png`](../../art-lab/review/round36/characters/char_player_front.png) · [`ux_01_hud_exploration.png`](../../art-lab/review/round36/gameplay/ux_01_hud_exploration.png) · [`blender_forensics_report.json`](../../art-lab/review/round36/baseline/blender_forensics_report.json) |
| **`AUTH-CHAR-002`** | 角色资产 | **7 角色复制粘贴体型 + 小贩围裙锯齿穿模 + 背包浮空** | 全部 7 个角色共享同一基础拼接体型；小贩围裙网格与躯干共面引发 Z-fighting；主角背包贴背悬浮 | [`char_vendor.png`](../../art-lab/review/round36/characters/char_vendor.png) · [`char_player_side.png`](../../art-lab/review/round36/characters/char_player_side.png) · [`char_tourist.png`](../../art-lab/review/round36/characters/char_tourist.png) |
| **`AUTH-MAT-001`** | 材质纹理 | **38 套 R3.5 资产 0 张 PBR 贴图 & 0% 运行时 UV**：全城新建资产呈现统一塑料橡皮泥质感 | 246/246 LOD0 材质全为纯标量 Principled BSDF，0 张嵌入贴图，`gltf-transform prune` 将 449 个图元全部 `TEXCOORD_0` 清零 | [`blender_forensics_report.json`](../../art-lab/review/round36/baseline/blender_forensics_report.json) · [`char_player_clay.png`](../../art-lab/review/round36/characters/char_player_clay.png) |
| **`AUTH-VEG-001`** | 植被系统 | **全城旧版大叶榕/小叶榄仁树冠矩阵坍缩到地面**：树干顶部变成光秃灰木棍，树冠变成一颗薄荷绿多面体圆球躺在树根地面上（出生第一眼即可见！） | 旧版 `r2_banyan` / `r2_terminalia` 实例化渲染未正确继承子节点本地变换矩阵，树冠坠回 `(0,0,0)` | [`02_spawn_first_impression.png`](../../art-lab/review/round36/baseline/02_spawn_first_impression.png) · [`veg_banyan_roots_closeup.png`](../../art-lab/review/round36/vegetation/veg_banyan_roots_closeup.png) · [`sample_s19.png`](../../art-lab/review/round36/random-world-sampling/sample_s19.png) |
| **`AUTH-PERF-001`** | 渲染性能 | **多视角 DrawCalls 飙升至 `1,190–1,513`（超预算 2.3×）且 Apple M5 真机尚未验证**：25% 采样点（`S07/S08/S11/S13/S19/S23`）突破 1,150 DC、三角面高达 163.9 万 | 缺乏大尺度合批实例化与室外对室内的遮挡剔除；且未在真实 Apple M5 硬件完成跑分签字 | [`world_and_ux_report.json`](../../art-lab/review/round36/random-world-sampling/world_and_ux_report.json) · [`REAL_DEVICE_PERFORMANCE.md`](REAL_DEVICE_PERFORMANCE.md) |

---

## 二、P1 严重体验与视觉缺陷

| 缺陷编号 | 所属模块 | 缺陷标题与客观现象 | 实测根因定位 | 原始证据索引 |
| :---: | :---: | :--- | :--- | :--- |
| **`AUTH-VEH-001`** | 载具资产 | **肥皂盒轿车无轮拱开孔**：车身为光滑浮筒造型，轮胎直接穿入完整无开口车裙，无车门拼缝，车灯如凸起棉花糖 | 程序化拉伸壳体 + Subdivision，缺少轮拱布尔挖孔与车身冲压线拓扑 | [`veh_sedan_side.png`](../../art-lab/review/round36/vehicles/veh_sedan_side.png) · [`live_sedan_front34.png`](../../art-lab/review/round36/vehicles/live_sedan_front34.png) |
| **`AUTH-VEH-002`** | 载具资产 | **电动车后视镜无支架悬空 + 坐垫悬空浮起**；游艇飞桥顶棚与栏杆脱离船体悬空 | Python 脚本部件局部坐标偏移未锚定主车架/船体 | [`veh_scooter_hero.png`](../../art-lab/review/round36/vehicles/veh_scooter_hero.png) · [`veh_yacht_hero.png`](../../art-lab/review/round36/vehicles/veh_yacht_hero.png) |
| **`AUTH-VEH-003`** | 载具资产 | **8 路公交内饰地板鼓包穿模座椅 + 挡风玻璃悬浮缝隙** | 下车体 Subdivision 曲面向上膨胀穿透车厢地板与过道；前窗玻璃边缘未贴合车柱 | [`live_bus_cabin_aisle.png`](../../art-lab/review/round36/vehicles/live_bus_cabin_aisle.png) · [`veh_bus_front.png`](../../art-lab/review/round36/vehicles/veh_bus_front.png) |
| **`AUTH-VEH-004`** | 驾驶体验 | **幽灵无人驾驶车辆**：玩家驾驶轿车与乘坐 8 路公交时，驾驶座完全空无一人 | 未绑定坐姿驾驶员模型至载具驾驶座节点 | [`live_driving_sedan_3p.png`](../../art-lab/review/round36/vehicles/live_driving_sedan_3p.png) · [`live_bus_cabin_aisle.png`](../../art-lab/review/round36/vehicles/live_bus_cabin_aisle.png) |
| **`AUTH-ARCH-001`** | 地域建筑 | **三亚湾海口骑楼地域误植**：312/715 栋（43.6%）现代三亚湾建筑被错误归类为 `qilou_arcade`，且 4 栋英雄骑楼拱券呈粗糙台阶多边形 | 建筑分类脚本未区分三亚湾现代度假高层/步梯瓷砖楼与海口老街骑楼 | [`ux_01_hud_exploration.png`](../../art-lab/review/round36/gameplay/ux_01_hud_exploration.png) · [`WORLD_AUTHENTICITY.md`](WORLD_AUTHENTICITY.md) |
| **`AUTH-ARCH-003`** | 地标连接 | **凤凰岛跨海大桥岸边桥台悬空截断**：桥面未接入三亚湾道路，直接在空地半空结束 | Round 1 远景桥梁资产坐标与 Round 2/3 岸线道路未做几何衔接 | [`veg_palm_closeup.png`](../../art-lab/review/round36/vegetation/veg_palm_closeup.png) · [`veg_curb_grass_seam.png`](../../art-lab/review/round36/vegetation/veg_curb_grass_seam.png) |
| **`AUTH-WORLD-002`** | 道路结构 | **光明街三段分裂窄车道 + 英雄店旁 1 米即荒凉空地**：主路被两条凸起地砖带拆成三条窄沥青，公交亭卡在中分带上 | 道路带与人行道偏移参数重叠错位，且核心展示块外未补全邻街地块 | [`lighting/09_long_view_clear_noon.png`](../../art-lab/review/round36/lighting/09_long_view_clear_noon.png) · [`lighting/06_overcast.png`](../../art-lab/review/round36/lighting/06_overcast.png) |
| **`AUTH-INT-001`** | 室内空间 | **室内空旷无接触阴影 + 无标签彩色方块商品 + 空白矩形假电梯**：货架全为纯色块，公寓电梯是空白灰贴片，吊灯为粗模面团 | 无烘焙 AO/Lightmap、无商品包装贴图、陈设密度低 | [`int_residence_hero.png`](../../art-lab/review/round36/interiors/int_residence_hero.png) · [`int_qingbuliang_hero.png`](../../art-lab/review/round36/interiors/int_qingbuliang_hero.png) · [`ux_06_npc_dialogue_modal.png`](../../art-lab/review/round36/gameplay/ux_06_npc_dialogue_modal.png) |
| **`AUTH-VEG-002`** | 植被混装 | **新旧椰子树同坑双生穿模 + 草坪广场无实体路缘石**：无贴图灰白塑料 `r35_coconut_palm` 与带环纹贴图旧 `palm_hero` 并排穿插 | Round 3.5 新增椰树未替换移除旧版 Round 1/2 椰树实例 | [`veg_palm_closeup.png`](../../art-lab/review/round36/vegetation/veg_palm_closeup.png) · [`veg_curb_grass_seam.png`](../../art-lab/review/round36/vegetation/veg_curb_grass_seam.png) |
| **`AUTH-LIGHT-001`** | 光影阴影 | **骑楼墙面全幅斜向 CSM 阴影条纹（Shadow Acne）+ 阴天消融暴露平淡灰白模** | 级联阴影 `bias` / `normalBias` 调校失当 + 缺少表面法线与 AO 贴图支撑 | [`lighting/07_rain.png`](../../art-lab/review/round36/lighting/07_rain.png) · [`lighting/10_long_view_overcast_flat_ablation.png`](../../art-lab/review/round36/lighting/10_long_view_overcast_flat_ablation.png) |
| **`AUTH-LIGHT-002`** | 夜景天气 | **夜景远处建筑复制粘贴发光黄窗格 + 泥泞单色沥青 + 缺少真实降雨天气** | 远景盒体仍用统一重复自发光窗图；仅有 `post_rain` 晴空湿面，无真实阴雨/雨滴天气 | [`lighting/05_night.png`](../../art-lab/review/round36/lighting/05_night.png) · [`lighting/07_rain.png`](../../art-lab/review/round36/lighting/07_rain.png) |
| **`AUTH-NPC-001`** | AI 生态 | **NPC 站进汽车引擎盖内部、站在车行道发呆、多名 NPC 互相重合穿模** | 行人路径点未与停放车辆、机动车道及邻近 NPC 做动态避障分离 | [`lighting/07_rain.png`](../../art-lab/review/round36/lighting/07_rain.png) · [`veg_banyan_roots_closeup.png`](../../art-lab/review/round36/vegetation/veg_banyan_roots_closeup.png) |
| **`AUTH-UX-001`** | 出生引导 | **新游戏出生相机被巨大骑楼柱挡死 + 首帧小地图空白（`AUTH-UX-002`）** | 出生点 `[180, 2.08, -456.8]` 位于骑楼柱廊内，未做出生相机防遮挡；首帧未触发小地图首次绘制 | [`02_spawn_first_impression.png`](../../art-lab/review/round36/baseline/02_spawn_first_impression.png) · [`03_spawn_look_left.png`](../../art-lab/review/round36/baseline/03_spawn_look_left.png) |
| **`AUTH-LW-001`** | 本地世界 | **首次访问不刷新即断网新开标签页直接崩溃（9 个 Vite JS 404）** + 双缓存 `21.22 MB`（`2.1×` 冗余，`AUTH-LW-002`） | `sw.js` 安装阶段未预缓存 Vite 哈希 JS 分包；且把 `/world-pack/` 资源重复写入了 `app-shell` 缓存 | [`local_world_independent_audit.json`](../../art-lab/review/round36/local-world/local_world_independent_audit.json) |

---

## 三、P2 中等架构与文档口径缺陷

| 缺陷编号 | 所属模块 | 缺陷描述 | 证据索引 |
| :---: | :---: | :--- | :--- |
| **`AUTH-PERF-002`** | 画质分级 | 三档画质（Cinematic / Balanced / Performance）实测 DrawCalls 为 `842 / 841 / 840`、VRAM 均为 `322.47 MB`，低画质档几乎无实质减负 | [`quality_tiers_and_lighting_report.json`](../../art-lab/review/round36/performance/quality_tiers_and_lighting_report.json) |
| **`AUTH-META-001`** | 清单口径 | `world-pack-manifest.json` 漏收 16 个磁盘已生成的 LOD1 GLB（6 建筑 + 10 室内），与此前报告宣称全部 38 套 LOD1 均已入包不符 | [`blender_forensics_report.json`](../../art-lab/review/round36/baseline/blender_forensics_report.json) |
| **`AUTH-MESH-001`** | 源工程拓扑 | 5 套 `.blend` 源工程累计 27,072 个重合顶点、51,738 条非流形边、108 个零面积面、0 个非破坏性 Modifier | [`ASSET_FORENSICS.md`](ASSET_FORENSICS.md) |
| **`AUTH-UX-003`** | 界面文案 | 启动落地页主标题仍显示 `ROUND 3 · PROJECT LIVING ISLAND`；公寓前台误标「本地云端存档」（实为无远程后端的纯本地存储） | [`01_landing_first_impression.png`](../../art-lab/review/round36/baseline/01_landing_first_impression.png) · [`int_residence_hero.png`](../../art-lab/review/round36/interiors/int_residence_hero.png) |
