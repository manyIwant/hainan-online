# HAINAN ONLINE · ROUND 2 艺术总监独立评审报告（R2_AD_REVIEW_REPORT）

> **评审对象**：首个 `400m × 300m` 三亚湾滨海垂直城市切片（`sanya_bay_guangming_slice_01`：光明街 · 胜利路 · 三亚湾路 · 滨海步道 · 沙滩 · 海水 · 凤凰岛）
> **评审分支 / 入口**：`art-direction-lab` → `art-lab/realtime/city.html` & `art-lab/realtime/review.html`
> **评审日期**：2026-12-07
> **统一艺术纲领**：**「北纬 18° 日光写实 · 热带盐雾生活痕迹」**（继承 Round 1 `A1+A2+D2`、`B1+R2 套件`、`C1+近岸C2`、`D1+D3夜间`、`E1+E3积云`）
> **运行环境披露（诚实标注）**：本轮云端视觉与功能验证基于无头 Linux **SwiftShader CPU WebGL2**（`ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)`），**不代表 Apple M5 实机 GPU 帧率**。

---

## 一、Gate H2 评审总结论

| 维度 | 结论 | 说明 |
|---|---|---|
| **云端视觉与功能验收（Cloud Visual / Functional Gate H2）** | **PASS（4.05 / 5.0）** | 经 3 轮「渲染 → 视觉审片 → 定位缺陷 → 整改 → 复测」闭环及独立 AD 子 Agent 复审，全部 5 项 Iteration 2 P0 阻断缺陷均获实图与指标闭环验证，综合评分从 Iteration 2 的 `3.27 / 5.0` 提升至 **`4.05 / 5.0`**。 |
| **本地 Apple M5 实机性能签字（Hardware Perf Gate H2）** | **待本地实机验收** | 资产与绘制预算（Calls `101–176 ≤ 220/320`、Tris `637k–1.17M ≤ 1.50M`、VRAM `266 MB ≤ 350 MB`、Transfer `18.33 MB ≤ 25 MB`、`0` 错误）已满足硬预算；`frame p95 ≤ 16.7 ms` 与 `GPU p95 ≤ 12.0 ms` 待在 Apple M5 实机执行 `node art-lab/tools/verify_r2_local_m5.mjs` 完成最终签字。 |
| **正式目录迁移权限（`runtime/` / `city_forge/` / `assets/` / `data/`）** | **保持隔离（未改动）** | 严格遵守「未完成 Apple M5 实机 Gate H2 签字前不覆盖正式城市工程与 `main` 分支」的边界约束。 |

---

## 二、三轮视觉自检与整改闭环（Iteration 1 → 2 → 3）

### Iteration 1 诊断（首次全城运行）
- **暴露的核心视觉与几何缺陷**：
  1. `r2_banyan_01..03.glb`、`r2_terminalia_01..03.glb`、`r2_tree_pit.glb` 在 R2.2 导出阶段因 `gltf-transform optimize` 合并相同材质参数导致树干/树叶材质塌缩；
  2. `CSM.setupMaterial` 覆盖 `onBeforeCompile`，导致地形分段着色、HeightFog、RainShelter 湿润度与棕榈风摆失效；
  3. 道路与 LOD1 屋顶绕序朝下（`-Y`），导致航拍 LOD1 屋顶中空、街道发灰；
  4. Meshopt `Int16` 量化属性在 `applyMatrix4` 前未还原 `Float32`，导致实例化树木/车辆/路灯坐标被截断；
  5. 核心街区建筑商业首层缺乏完整沿街中文招牌与店面，滨海木栈道长椅与栏杆穿模，且海面网格在右上角出现截断缝。

### Iteration 2 整改与首次独立 AD 审计（`3.27 / 5.0 · CONDITIONAL PASS`）
- **已完成修复**：重建全部 10 个 R2 植被 GLB 保留分离树干/树叶材质；实现 `setupCsmChained` 链式注入与材质幂等守卫；修正道路/人行道与 LOD1 屋顶 `+Y` 法线；修复 Meshopt Float32 反量化；为全部核心街区临街建筑及端头立面铺装中文招牌灯箱、竖招、商铺卷帘门/玻璃橱窗与遮阳棚；清理木栈道低矮木枕与长椅间距；修复交通灯绿灯单亮与车辆深色反光玻璃。
- **独立 AD 子 Agent 提出的 5 项 P0 阻断问题**：
  - `P0-1`：`walk_street_night.png` 街道 95% 区域过暗不可辨识，且公寓夜景窗户呈单一桃色均匀亮灯；
  - `P0-2`：`r2_sedan.glb` 为两个直角方块堆叠，在 `drive_boulevard_post_rain.png` 近景出戏；
  - `P0-3`：`aerial_slice_noon.png` 右上角存在灰色切片断崖，外围存在约 18 层纸片状畸形狭长建筑，且 LOD0/LOD1 明度跳变明显；
  - `P0-4`：沿街商铺前方为裸露橄榄色泥土，缺乏城市人行广场硬质铺装；
  - `P0-5`：首屏资源传输 `24.44 MB` 距 `25 MB` 红线仅剩 `0.56 MB` 余量，且总矩阵评审板第 2 行左侧文字被裁切。

### Iteration 3 精准攻坚与独立 AD 复审（`4.05 / 5.0 · Cloud Gate H2 PASS`）

| P0 编号 | 整改工程措施 | 复审状态 | 实图与遥测验证证据 |
|---|---|---:|---|
| **P0-1 夜间街道可读性与多色温窗户** | 在 [`atmosphere.ts`](../../realtime/src/city/atmosphere.ts) 适度抬升 `night` 环境光/月光与地平线天光过渡；在 [`materials.ts`](../../realtime/src/city/materials.ts) 为沥青路面与人行道叠加夜间暖钠灯/商铺溢光池，为建筑玻璃引入随机占比（~45% 熄灯 / 2700K / 4000K / 5500K）多色温程序窗户；为轿车车灯接入夜间自发光。 | **PASS** | `walk_street_night.png` 街道、路缘、人行道盲道、花箱、榕树与红白车灯清晰可读，建筑立面呈现真实三亚居住区随机多色温夜景。 |
| **P0-2 轿车 3D 资产重制** | 在 [`r2_urban_kit.py`](../../blender/r2_urban_kit.py) 用多段侧面轮廓放样重建 `r2_sedan.glb`（斜引擎盖、32° 倾角前风挡、收窄车顶、后窗、尾箱、进气格栅、前后保险杠、后视镜、铝合金轮毂、独立前大灯/尾灯，关闭 `--palette` 合并保留全部 7 组语义材质），并在 [`floraAndStreet.ts`](../../realtime/src/city/floraAndStreet.ts) 接入车漆多色实例化与夜间灯效。 | **PASS** | `drive_boulevard_post_rain.png`、`walk_street_noon.png` 与 `walk_street_night.png` 中的酒红、炭灰、银灰轿车轮廓真实自然，彻底消除积木感。 |
| **P0-3 航拍边界连续性、畸形薄片清洗与 LOD 调色** | 在 [`terrain.ts`](../../realtime/src/city/terrain.ts) 扩展陆地远景基底至 `5200×6200m` 消除右上角断崖；在 [`buildings.ts`](../../realtime/src/city/buildings.ts) 过滤 `minor_m < 4.5m` 的 GIS 畸形薄片并限高异常狭长记录；在 [`materials.ts`](../../realtime/src/city/materials.ts) 统一 LOD1 暖石色温。 | **PASS** | `aerial_slice_noon.png` 海岸与陆地平滑融入海天雾带，纸片摩天楼清零，核心 LOD0 与外围 LOD1 色调连贯无突兀跳变。 |
| **P0-4 沿街商铺前区硬质广场铺装** | 在 [`terrain.ts`](../../realtime/src/city/terrain.ts) 为 `SDF > 34m` 的城市建成区加入线性 sRGB 校准（`0.23–0.31` 线性亮度）的暖灰花岗岩/混凝土板块铺装与伸缩缝肌理，同时保留 `SDF 14–34m` 的滨海椰林草坪带与沙滩湿沙过渡；在 [`floraAndStreet.ts`](../../realtime/src/city/floraAndStreet.ts) 抬高车行道离地净空至 `+0.09m` 防止航拍穿透。 | **PASS** | `walk_street_noon.png`、`drive_boulevard_post_rain.png` 与 `aerial_slice_noon.png` 商铺前方与街区内部均为自然暖灰城市铺装，彻底告别裸土感与发白过曝。 |
| **P0-5 WebP 压缩瘦身与评审板排版** | 将 12 张 R2 PNG 纹理及 11 张复用的 Round 1 B/D2 纹理批量转码为高质量 WebP（`q88/q90`，共由 `7.58 MB` 压缩至 `1.45 MB`，省下 `6.13 MB`），保留原 PNG 不破坏离线 Blender 场景；将 [`build_round2_boards.py`](../../tools/build_round2_boards.py) 行标题栏拓宽至 `310px` 并更新 Iter 3 说明。 | **PASS** | 核心首载从 `24.44 MB` 降至 **`18.33 MB`**（较 `25 MB` 预算留出 **`6.67 MB`** 安全余量，PNG 传输 `0 MB`），`board_r2_all_weather_matrix.png` 全部文字零裁切。 |

---

## 三、独立 AD 八维评分表（Iteration 3 终审）

| # | 评审维度 | 评分（1–5） | 核心评语 |
|---|---|---:|---|
| 1 | **三亚 / 海南地域识别度（北纬 18° 写实与生活感）** | **4.0** | 三亚湾椰林海岸、凤凰岛地标、榕树/榄仁/三角梅街景、中文沿街招牌（`三亚清补凉老店`、`海鲜大排档`）与夜间多色温生活灯火完整成立。 |
| 2 | **建筑尺度、街道层次与商业首层** | **3.7** | 沿街商铺橱窗、横竖中文灯箱、遮阳棚、花岗岩前区铺装与随机夜景窗已具真实街道密度；深凹骑楼连廊与高密度立面生活构件留作 Round 3 深化。 |
| 3 | **热带植被真实感与街道空间组织** | **4.2** | 零方块树/绿球占位：带气生根的大叶榕、分层小叶榄仁、3D 椰树、花箱三角梅与人行道盲道在 `1.7m` / `1.3m` 视角下自然可信。 |
| 4 | **海岸线、海水与凤凰岛地标融合** | **4.4** | 本切片视觉标杆：`walk_coast_dusk.png` 与 `walk_coast_night.png` 呈现精准的浅蓝绿→深蓝海色过渡、潮汐湿沙、木栈道及严格昼夜隔离的 D3 凤凰岛灯带。 |
| 5 | **5 态全天候光照与夜间表现** | **4.1** | `noon` / `overcast` / `dusk` / `post_rain` / `night` 在统一 `AgX @ 0.90` 下情绪区隔明确；雨后平面水洼倒影与程序积云极具感染力，夜景街道已清晰可漫游。 |
| 6 | **航拍视角、地平线连续性与 LOD0/LOD1 融合** | **3.8** | 切片断崖与纸片畸形楼已清除，海岸—公园—城市铺装—建筑组团空间逻辑清晰，LOD0/LOD1 暖石色温自然衔接。 |
| 7 | **车辆与街道接地细节** | **4.0** | 升级后的三厢流线轿车（含轮毂、深色车窗、夜间车灯）与城市硬质铺装大幅消除原型拼装感。 |
| 8 | **技术预算、资产管线与评审板呈现** | **4.2** | `18.33 MB` 首载（`0` PNG）、`101–176` Draw Calls、`637k–1.17M` Tris、`266 MB` VRAM、`0` 控制台错误、`0` 失败请求，4 张高清评审板排版整洁。 |
| — | **综合平均分** | **4.05 / 5.0** | **Cloud Visual Gate H2：PASS（待本地 Apple M5 实机性能签字）** |

---

## 四、高清评审板与可视化证据索引

- **20 视角全天候总矩阵板**：[`art-lab/review/round2/board_r2_all_weather_matrix.png`](board_r2_all_weather_matrix.png)
- **4 核心英雄视角板**：[`art-lab/review/round2/board_r2_hero_views.png`](board_r2_hero_views.png)
- **Iter 1 vs Iter 3 视觉整改对比板**：[`art-lab/review/round2/board_r2_before_after.png`](board_r2_before_after.png)
- **雨后与夜间特色验证板**：[`art-lab/review/round2/board_r2_night_and_rain.png`](board_r2_night_and_rain.png)
- **浏览器一体化评审平台**：`art-lab/realtime/review.html`（内置「Round 2 · 统一城市切片」专属页签）与 `art-lab/realtime/city.html`（可实时漫游入口）。

---

## 五、诚实遗留项（Round 3 / 三亚全域扩张追踪清单）

以下项目不阻断本轮 Cloud Visual Gate H2，但已登记为下一阶段（Round 3 及三亚湾全域扩张）明确优化项：

### P1（高价值质感与规模化升级）
1. **夜间路灯光锥衰减与商铺橱窗纵深**：将当前路面夜间暖光由带状溢光细化为逐杆圆形点光衰减池，并为夜间商铺橱窗增加室内纵深暗部层次，避免下方玻璃呈平整暖橘块。
2. **真 3D 深凹骑楼连廊与立面/屋顶生活构件密度**：在重点骑楼街区增加 `3.45m` 实几何柱廊净空，进一步加密空调外机、遮雨防盗网、屋顶不锈钢水箱与太阳能热水器可见度。
3. **远岸三亚湾对岸天际线与桥墩水线**：补齐三亚湾远处对岸海岸线剪影，并在凤凰岛大桥桥墩入水处增加潮汐湿痕与拍岸白沫环。
4. **共享 CC0 JPG 纹理 KTX2 (BasisU) 压缩**：当前 `12.99 MB` 传输与 `266 MB` VRAM 主要来自只读共享 CC0 JPG；全域扩张至多切片前应引入 KTX2 GPU 压缩，守住 `≤ 350 MB` VRAM 与 `≤ 25 MB` 传输预算。

### P2（微细节打磨与实机核验）
5. **街道微细节**：补充斑马线/路口导流标线、小叶榄仁树池边缘细化、优化远景电动踏板车轮廓并柔化雨后水洼路缘边界。
6. **外围航拍基底清理**：扩张相邻三亚湾分块（如已通过泛化验证的 Slice 02）后，用真实街区逐步替换右上角外围远景平顶体块。
7. **Apple M5 实机天气切换帧时剖析**：在本地 Apple M5 运行 `node art-lab/tools/verify_r2_local_m5.mjs`，重点验证 `overcast` 与 `post_rain` 实时切换及 60 秒漫游帧时 `p95 ≤ 16.7 ms`、`GPU p95 ≤ 12.0 ms`。
