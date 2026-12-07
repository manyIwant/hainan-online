# 实验 B1 · 英雄网格椰树 + Decal 道路（探索家族 F1 · 实测写实）

> **路段基准**：三亚湾路（`osm_r145743197`，源自只读参考 V1 `data/processed/sanya_fused.json`）真实直线段走向 `168.05°`（NNW → SSE），250 m 核心考据段（双向 6 车道 + 3 m 中央绿带 + 两侧 4 m 人行道 + 20 m 海侧椰林 + 沙滩与三亚湾近海），前后各平顺延展 55 m 形成 360 m 连续廊道以支持 60 km/h 20 s 完整驾驶不折返。

---

## 1. 设计意图

验证 **F1 · 实测写实**路线在滨海大道与椰林场景下的画质上限与工程性价比：
1. 彻底根治 V1 的椰树形态失真（蕨状叶、实时端 6 片“星形卡片”、沿路等距排列与单一倾角），以 8 个独立 3D 英雄椰树变体 + 高精羽状复叶 Alpha 卡重建真实 *Cocos nucifera* 冠层剪影与细碎锯齿树影；
2. 贯彻「日光写实 · 生活痕迹」核心美术假设，在无动态人群 NPC 条件下，通过独立 Decal 图层（磨损车道标线、沥青修补补丁、市政铸铁检查井盖、海风吹沙漫上 4 m 人行道）与市政涂白环纹树干，构建“真实运作中的三亚湾路”烟火气；
3. 在 Three.js r170 实时端实装带动态阴影同步的 GPU 顶点风动，验证全精度几何实例化在 Apple M5 Metal GPU 上的真实帧率余裕。

---

## 2. 视觉参考与数据溯源（区分实测与推断）

- **实测/一手地理数据**：
  - 道路走向：`168.05°` 顺时针自正北（V1 `data/processed/sanya_fused.json` 中 `osm_r145743197`，原段长 `229.25 m`，弦长 `229.24 m`，ODbL-1.0）。
- **视觉照片参考**（`art-lab/refs/photos/`）：
  - `sanya_bay_02.jpg`：4 m 浅米黄花岗岩大板人行道、0.6 m 浅黄条纹盲道、椰树干底部 ~1.2 m 白色石灰涂白与清晰水平叶痕环纹、海侧切角方柱花岗岩矮墩；
  - `coconut_dream_corridor.jpg`：椰梦长廊向海弯曲倾斜的多龄椰树群落与林下草地过渡；
  - `sanya_bay_01.jpg`：三亚湾浅金米色海沙、青碧浅滩与白色碎浪。
- **合理艺术推断**：
  - 双向 6 车道断面宽度（单侧 3 × 3.5 m = 10.5 m + 3.0 m 中央绿带 + 两侧 4.0 m 人行道 + 20 m 椰林带）按三亚湾路城市主干道标准断面与任务规格建构；
  - 沥青修补补丁位置、检查井盖间距（~22 m 沿路缘交错）及人行道漫沙斑块采用种子化程序布局模拟热带海滨市政养护痕迹。
- **版权合规**：全部外部 PBR 基础贴图只读引用 V1 `assets/textures/` 下 Poly Haven CC0 1.0 资产，所有羽叶、环纹涂白树干、盲道铺装与 Decal 贴图均为本实验原创程序生成，完整登记于 `art-lab/experiments/B/PROVENANCE.json`。

---

## 3. 建模方法

- **8 个高辨识度英雄椰树变体**（`art-lab/experiments/B/assets/glb/palm_hero_01..08.glb`，meshopt 压缩，单文件 `12.4–20.9 KB`）：
  1. `palm_hero_01`（高大向海大弯，13.0 m，前倾 2.4 m，22 绿叶 + 1 枯叶，2 串椰果，1,404 tris）
  2. `palm_hero_02`（中年挺拔饱满，10.6 m，24 宽冠羽叶，2 串椰果，1,432 tris）
  3. `palm_hero_03`（老龄枯叶裙，12.0 m，19 绿叶 + 6 下垂枯叶，1,460 tris）
  4. `palm_hero_04`（青年低矮紧凑，7.5 m，20 上扬羽叶，1,120 tris）
  5. `palm_hero_05`（双干并生斜倚，11.4 m + 8.2 m 共根双冠，2,384 tris）
  6. `palm_hero_06`（迎风偏冠，11.0 m，海风侧吹不对称冠层，1,204 tris）
  7. `palm_hero_07`（低冠丰产多果，8.8 m，21 绿叶 + 3 枯叶 + 3 串大椰果，1,632 tris）
  8. `palm_hero_08`（细长 S 弯高耸，13.6 m，优雅 S 形曲干，1,120 tris）
- **真 3D 羽状复叶结构**：每片羽叶为 7 段拱形下垂 × 3 列横向 V 字折翼曲面（28 tris/叶），每棵树 19–34 片羽叶分上扬嫩叶/水平主叶/下垂老叶与枯叶三层排布；树干底部下扎地下 `-0.45 m` 防止斜坡露底，顶部挂立体椭球椰果串。
- **非等距有机布置（共 156 棵椰树，33.3% 带明显枯叶，高于 ≥10% 要求）**：
  - 沿海侧 4 m 人行道树池、中央 3 m 绿带与内陆侧人行道采用非均匀微簇行距（含视野缺口）；
  - 20 m 海侧椰林采用密度调制 Poisson-disk 采样（5 个密团 + 观海草坪开阔空隙）。

---

## 4. 材质方法

- **羽状复叶 PBR**（`palm_frond_{albedo,normal,roughness}.png`, 1024×1024）：左半 58 对细长尖垂健康小叶（带锐利透光狭缝与中脉法线），右半破损卷曲枯黄枯叶；Blender Cycles 启用锐利 Alpha 裁剪（`>0.28`）+ 0.16 次表面散射，Three.js 启用 `alphaTest: 0.36` + `DoubleSide` + `flipY: false` 精确对齐 glTF UV。
- **环纹涂白树干 PBR**（`palm_trunk_{albedo,normal,roughness}.png`, 512×1024）：46 道波浪形水平叶痕环沟 + 纵向纤维裂纹 + 底部 14.5%（~1.2 m）带剥落与泥溅痕迹的石灰涂白。
- **道路与独立 Decal 层**：基础路面采用 CC0 `asphalt_road` PBR，上方叠加 4 组独立 Decal 网格（`polygonOffset` 防闪烁）：磨损标线与轮胎暗痕（`road_decal_markings.png`）、28 块带焦油封缝的沥青修补补丁（`road_decal_patch.png`）、25 处铸铁防滑格子井盖（含金属度 0.65 与法线贴图）、36 处海风吹上人行道的流沙堆积（`road_decal_sand_drift.png`）。
- **4 m 人行道与盲道**（`sidewalk_paver_{albedo,normal,roughness}.png`, 1024×512）：0.5 m 花岗岩大板拼缝 + 0.6 m 暖沙黄 5 肋条凸起盲道带。

---

## 5. 光照与环境细节

- **标准光照**：严格使用共享三亚标准正午光照 `noon`（太阳高度角 `70.0°`，方位角 `120.0°` 东南偏东，AgX/None）：Blender 调用 `common.setup_standard_light("noon")`（Cycles Metal GPU, `samples=64` + OIDN, 1600×900）；Three.js 调用 `applyStandardLight(scene, renderer, "noon", bounds)`。
- **动态阴影视锥追踪**：Three.js 端将 2048×2048 正午太阳阴影盒平滑锁定在相机前方 58 m 半径内（~4 cm/texel，鸟瞰自动放宽至 185 m），确保羽叶锯齿树影清晰锐利地落在路面与人行道上。
- **环境细节**：三亚湾标志切角花岗岩海滨矮墩（沿 `u=35.6 m` 每 4.5 m 一座）、中央绿带双臂弧形路灯（每 28 m）、110 丛锯齿叶簇林下灌木、内陆度假区退界矮墙与远景延伸大地、南海青碧渐变碎浪海面。

---

## 6. 技术实现

- **零重复纹理 GLB + 实例化合批**：8 个英雄椰树变体导出时剥离重复贴图、以 4×4 占位槽位保留完整 `TEXCOORD_0` 并由运行时共享同一套树干/羽叶 PBR 纹理，按变体合并为 16 个 `InstancedMesh`（8 Trunk + 8 Frond），整场街景仅 **43 Draw Calls**。
- **GPU 顶点风动 + 动态风影同步**：通过 `onBeforeCompile` 同时注入渲染材质与 `customDepthMaterial`，树干按高度二次方随海风传播波（traveling gust）摆动，羽叶按叶柄→叶尖 `1 - uv.y` 二次方叠加高频颤动与垂尖下压，路面与人行道上的正午树影同步随风摇曳。
- **反量化安全加载**：针对 `EXT_meshopt_compression + KHR_mesh_quantization` 导出资产，显式解包量化顶点属性为 `Float32BufferAttribute` 后再烘焙节点矩阵。

---

## 7. 实测性能与资源成本（Apple M5 Metal GPU, 1600×900, DPR=1, Uncapped）

| 视角 | Triangles | Draw Calls | Uncapped p50 | Uncapped p95 (预算 ≤16.7ms) | GPU p50 | GPU p95 (预算 ≤12.0ms) | 纹理 VRAM (预算 ≤600MB) | 首载下载 (预算 ≤40MB) | 结论 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `eye` (`1.7m`) | 325,102 | 43 | 2.6 ms | **2.9 ms** | 2.33 ms | **3.19 ms** | 137.3 MB | 13.99 MB | **PASS** |
| `drive` (`1.3m`) | 325,102 | 43 | 2.6 ms | **2.9 ms** | 2.70 ms | **3.50 ms** | 137.3 MB | 13.99 MB | **PASS** |
| `aerial` (`175m`) | 325,126 | 45 | 2.4 ms | **2.9 ms** | 1.64 ms | **2.66 ms** | 137.3 MB | 13.99 MB | **PASS** |

- 所有指标远优于 `00_AD_BRIEF.md` 预算红线（Uncapped FPS 实测 `469–534 fps`，Console Error = `0`）。

---

## 8. 逐条验收自检

| # | 验收项 | 结论 | 实测数据与交付物引用 |
|---|---|---|---|
| 1 | `drive` 路径 60 km/h 下看不到 LOD 跳变 | **PASS** | B1 全部 156 棵椰树均全程采用全精度英雄网格（无 LOD 切换），20 s @ 16.7 m/s（334 m）全程流畅无任何网格或阴影跳变；详见 `art-lab/out/round1/B/B1/drive.mp4`、`art-lab/out/round1/B/B1/walk.mp4`。 |
| 2 | ≥8 种可辨识的树影轮廓 | **PASS** | 实装 8 个差异显著的独立英雄椰树 3D 变体（含高大斜弯、挺拔饱满、6 枯叶裙老龄树、紧凑青年树、双干并生双冠、迎风偏冠、多果低冠、S 形曲干），在 `art-lab/out/round1/B/B1/blender_drive.png`、`three_drive.png` 与 `three_aerial.png` 中清晰呈现 ≥8 种独立羽状/双冠树影轮廓。 |
| 3 | 间距变异系数在 `0.25–0.50` | **PASS** | 全场 156 棵椰树实测最近邻间距 **NND CV = `0.4590`**（mean `7.49 m`, std `3.44 m`）；20 m 海侧椰林带 **NND CV = `0.3539`**（mean `5.52 m`）；海侧人行道行距 **Row CV = `0.3542`**；三项口径全部稳定落入 `[0.25, 0.50]`（见 `art-lab/experiments/B/assets/layout_B1.json` 及 `three_aerial.png`）。 |
| 4 | 正午树影落在路面和人行道上 | **PASS** | 沿真实方位角 `168.05°` 配合正午太阳（`elev=70°`, `az=120°`），内陆与中央绿带椰树影直接投落于双向 6 车道沥青路面，海侧人行道树池椰树影清晰覆盖 4 m 石材人行道与黄色盲道；见 `art-lab/out/round1/B/B1/blender_eye.png`、`three_eye.png`、`blender_drive.png`、`three_drive.png`。 |
| 5 | 记录 Draw Calls | **PASS** | 实测 `eye = 43`、`drive = 43`、`aerial = 45`（详见 `art-lab/out/round1/B/B1/three_{eye,drive,aerial}.metrics.json`），远低于街景 ≤300 / 航拍 ≤400 预算。 |

---

## 9. 已知问题

1. **航拍远景背景过渡较简化**：175 m 鸟瞰视角（`blender_aerial.png`、`three_aerial.png`）中，250 m 精建段外围采用纯色延伸垫板避免边缘黑空，尚未接入三亚湾沿线城市建筑群与凤凰岛远景（留待后续跨实验集成阶段与实验 A/C 拼装）。
2. **Blender 离线海面高光略偏亮**：Cycles 正午 70° 太阳下海面镜面反射能量偏高，导致 `blender_aerial.png` 中近海浅蓝对比度弱于实时端 `three_aerial.png`。
3. **极近景椰树干涂白纹理精度**：`palm_trunk_albedo.png` 为 512×1024，人眼 1 m 内紧贴观察时环纹略显柔和，下一轮可升至 1024×2048 并叠加世界空间微观苔藓/盐渍细节。
