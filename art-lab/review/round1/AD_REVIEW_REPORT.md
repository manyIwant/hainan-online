# HAINAN ONLINE · Round 1 独立艺术评审报告（AD Gate H1）

> **评审主体**：Hainan Online Art Direction Lab 总负责人 / 艺术总监（AD）与技术验收负责人  
> **评审对象**：Round 1 五组实验（A–E）全部 15 套方案（A1–E3）、135 张对比图（Blender 5.2.3 Cycles Metal + Three.js r170 WebGL2）、36 段动态录像、83 份性能/匹配遥测 JSON  
> **硬件测试基准**：`ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version)`，`1600×900`，`DPR = 1`，Uncapped（严格拒绝 SwiftShader）；Blender 5.2.3 LTS Cycles Metal GPU + OIDN + AgX/None  
> **评审基线**：[`art-lab/docs/00_AD_BRIEF.md`](../../docs/00_AD_BRIEF.md) 核心美术假设「**日光写实 · 生活痕迹**」与 10 项 AD 评估维度

---

## 1. 总评与十五套方案评审矩阵

经逐张核查离线/实时渲染图、同机位跨引擎对比板、照片轮廓叠加图及实机 Apple M5 遥测数据，Round 1 已成功解决 V1 的结构性失真（如凤凰岛尖锥失真、海面平涂、单一星形椰树卡片），但**部分方案仍存在明显的视觉红线问题**——包括低模方块植物（B1 灌木、B3 光面绿坨树冠）、Lego 式纯色块招牌（A1）、廉价卡通海面（C3）、Alpha 抖动与 Overdraw 崩溃（B2）、以及过度饱和/过暗压榨的手动光效（E3 黄昏）。

因此，**H1 评审不采纳任何“全套照搬”方案，也拒绝机械拼接**，而是确立「**写实物理底座 + 严格分层 LOD + 强制修正项准入**」的淘汰与采纳结论：

| 方案 | 实验组 | 家族 | AD 结论 | 地域/写实度 | 性能 (最坏 GPU p95 / Uncapped p95) | 包体 / 显存 | 核心结论一句话 |
|---|---|---|---|---:|---:|---:|---|
| **A1** | 建筑立面 | F2 | **ADOPT（LOD0，附强制整改）** | ★★★★☆ | `18.81ms` / `16.3ms` | `26.56MB` / `80MB` | 骑楼廊道、防盗网、空调、屋顶太阳能最具海南烟火气；必须替换色块招牌与方块花箱并去重 GLB 贴图 |
| **A2** | 建筑立面 | F2/LOD | **PARTIAL / LOD1 ONLY** | ★★★☆☆ | `20.61ms` / `19.5ms` | `44.16MB` / `224MB` | 1,408 tris 极省面，仅可作 `55–350m` 中景 LOD1；近景扁平且高层烘焙偏黑、无损 PNG 超 40MB 预算 |
| **A3** | 建筑立面 | F3 | **REJECT** | ★☆☆☆☆ | `16.55ms` / `14.4ms` | `0.69MB` / `0MB` | 零贴图倒角黏土体块脱离写实方向，无法与写实椰树、海滩、凤凰岛共存 |
| **B1** | 植被街道 | F2 | **ADOPT（核心，附强制整改）** | ★★★★☆ | **`3.50ms` / `2.9ms`** | `13.99MB` / `137.3MB` | 8 变体 3D 椰树 + 涂白环干 + 路面磨损 Decal 与盲道堪称标杆；必须铲除低模多面体方块灌木并补树池 |
| **B2** | 植被街道 | F2/LOD | **REJECT（近景淘汰）** | ★★☆☆☆ | `46.36ms` / `29.3ms` | `17.85MB` / `168MB` | 近景 Alpha 抖动噪点明显，车行 Overdraw 致 GPU p95 飙至 `46.36ms` 崩溃；仅远景 `>90m` 借鉴纯净卡片思路 |
| **B3** | 植被街道 | F2/F3 | **REJECT 几何（仅吸收树荫概念）** | ★☆☆☆☆ | `30.76ms` / `15.6ms` | `6.69MB` / `73.3MB` | 概念好（多树种 + 树荫 Cookie），但实机为光面卡通绿坨与直杆假气根且 GPU 超标，必须用真实树皮+叶卡重建 |
| **C1** | 海水海岸 | F1 | **ADOPT（主力海岸系统）** | ★★★★☆ | **`11.48ms` / `14.2ms`** | `7.71MB` / `72.7MB` | 浅滩透射、湿沙渐暗与黄金夕阳反光最自然均衡；第 2 轮需消去航拍微弱条纹并替换灰墙式远雾 |
| **C2** | 海水海岸 | F1/F3 | **PARTIAL（仅近岸视高门控）** | ★★★★☆ | `17.94ms` / `16.0ms` | `7.71MB` / `79.9MB` | 近景波浪折射与焦散生动，但多 Pass GPU 超标且航拍现焦散方格；仅抽取近岸轻量焦散融入 C1 |
| **C3** | 海水海岸 | F3 | **REJECT** | ★☆☆☆☆ | `15.25ms` / `14.1ms` | `7.71MB` / `70MB` | 卡通阶梯色带与短划线浪花呈现强烈“风之杖式”动画感，与写实礁石海岸格格不入 |
| **D1** | 凤凰岛地标 | F1 | **ADOPT（英雄地标主力）** | ★★★★★ | **`4.94ms` / `6.7ms`** | `4.01MB` / `53.9MB` | 五塔轮廓误差仅 **`0.58%W`** 彻底根治尖锥失真，岛面草坪压至 `35.39%`，独立 CubeMap 反射极佳；需补强岸线背景城景 |
| **D2** | 凤凰岛地标 | F2 | **HYBRID ADOPT（仅 L2–3 远景）** | ★★★☆☆ | `4.66ms` / `5.1ms` | `0.79MB` / `22.7MB` | 224 tris 三段空气透视天际线省 80% 下载与 58% 显存，但去地面贴图令岛面沦为“白模岛”；仅复用其 `>1.1km` 天际线层 |
| **D3** | 凤凰岛地标 | F3 | **HYBRID ADOPT（黄昏/夜景层）** | ★★★★☆ | `13.96ms`(日) / **`2.47ms`(夜)** | `0.75MB` / `24MB` | 夜景 UV 波浪 LED 秀与青光大桥辨识度极高；第 2 轮必须日间静态关闭 LED 并修正桥下过曝海面反光带 |
| **E1** | 时段天气 | F1 | **ADOPT CORE（全天候核心）** | ★★★★☆ | `14.30ms` / `16.2ms` | `0.50MB` / `58.7MB` | 唯一实现真骑楼 RainShelter 干湿边界、高度自适应水洼反射与 3 级 CSM，Blender 还原度最高；需补充云层 |
| **E2** | 时段天气 | F2 | **REJECT（仅作 Look-Dev 参考）** | ★★★☆☆ | `28.06ms` / `16.6ms` | `5.78MB` / `68.2MB` | 离散 HDRI 无法连续昼夜插值、正午天色发灰、缺水洼倒影、航拍单阴影锯齿且 GPU p95 普遍 `15–28ms` 超标 |
| **E3** | 时段天气 | F3 | **HYBRID ADOPT（程序云层）** | ★★★☆☆ | `16.94ms` / `15.8ms` | `0.50MB` / `39.2MB` | 3 采样程序热带积云穹顶（`<2ms`）完美填补 E1 晴阴无云缺陷；因缺 CSM/水洼且黄昏暗部过紫不单独采用 |

---

## 2. 分实验深度视觉审片（基于真实图像与对比板）

对应评审板：[`board_A_facades.png`](./board_A_facades.png)、[`board_B_corridor.png`](./board_B_corridor.png)、[`board_C_coast.png`](./board_C_coast.png)、[`board_D_phoenix.png`](./board_D_phoenix.png)、[`board_D_photomatch.png`](./board_D_photomatch.png)、[`board_E_lighting.png`](./board_E_lighting.png)、[`board_parity_cross_engine.png`](./board_parity_cross_engine.png)、[`board_master_15_overview.png`](./board_master_15_overview.png)、[`board_perf_cost_matrix.png`](./board_perf_cost_matrix.png)。

### 2.1 实验 A：热带城市建筑立面（`board_A_facades.png`）

- **A1（真实几何 Kit）**：
  - *真实优点*：在 [`three_eye.png`](../../out/round1/A/A1/three_eye.png) 与 [`blender_eye.png`](../../out/round1/A/A1/blender_eye.png) 中，骑楼廊道 3.45m 进深、防盗网竖杆阴影、木质百叶窗、空调外机支架、PVC 落水管与电表箱清晰立现；在 [`three_drive.png`](../../out/round1/A/A1/three_drive.png) 和 [`three_aerial.png`](../../out/round1/A/A1/three_aerial.png) 中，三亚滨海 24F 住宅退凹阳台韵律及屋顶太阳能热水器/水箱完全摆脱了 V1“蓝绿玻璃幕墙假楼”问题。
  - *实审缺陷*：**① 商铺招牌极其虚假**——近景红底黄方块、绿底米块毫无真实汉字印刷、灯箱边框与亚克力/喷绘质感，像“乐高积木”；**② 人行道花箱植物严重低模**——底部由几个绿色立方体拼成，违背写实标准；**③ 底层商铺门面偏平**——卷闸门与玻璃橱窗缺少店内暗部纵深反光；**④ 性能与包体**：GLB 内嵌重复贴图使下载达 `26.56 MB`，且未合批/未剔除近景细节导致三视角 GPU p95 `17.11–18.81 ms`（高于 `12 ms` 预算）。
- **A2（烘焙图集 + Interior Mapping）**：
  - *实审发现*：在 56m 驾驶距离 [`three_drive.png`](../../out/round1/A/A2/three_drive.png) 下，`1,408 tris` 的体量竟能通过 Interior Mapping 读出室内纵深，作为中远景代理极有潜力。但切回 3.1m 近景 [`three_eye.png`](../../out/round1/A/A2/three_eye.png) 立即破功：防盗网与窗框拍扁在墙面上、骑楼柱面呈纯白无纹理贴片、招牌同样为纯色方板；同时 24F 塔楼烘焙纹理整体偏深灰（反照率明显暗于 A1 暖米白水泥墙），且 9 张无损 2K PNG 导致下载达 **`44.16 MB`** 超越 40 MB 红线。
- **A3（零贴图风格化体量）**：
  - *淘汰理由*：[`three_eye.png`](../../out/round1/A/A3/three_eye.png) 与 [`three_drive.png`](../../out/round1/A/A3/three_drive.png) 虽在体块节奏和 0.69 MB 体积上非常干净，但本质上是“建筑方案白模/泥塑玩具化”，缺失瓷砖肌理、雨渍霉斑和真实生活纹理，一旦与 B1 真实椰树和 C1 写实海面放在一起会立刻产生割裂。

### 2.2 实验 B：热带植被与街道（`board_B_corridor.png`）

- **B1（3D 英雄椰树 + 道路 Decal）**：
  - *真实优点*：8 套独立 3D 椰树变体彻底根除了 V1 的“等距复制星形卡片”，[`three_eye.png`](../../out/round1/B/B1/three_eye.png) 与 [`three_drive.png`](../../out/round1/B/B1/three_drive.png) 中倾斜弧度各异的涂白环纹树干、羽状复叶半透光与投射在沥青路面上的细碎锯齿椰影极具三亚湾实景感；盲道地砖、人行道吹沙过渡、道路裂缝与修补补丁让无人城市具备了“生活痕迹”。性能更是全场最优之一（`GPU p95 2.66–3.50 ms`、`470–534 fps`）。
  - *实审缺陷*：**① 绿地上的灌木丛是极其刺眼的“低多边形多面体绿石头”**（在 `three_eye.png` 和 `three_drive.png` 左侧十分扎眼），必须彻底删除并重制为交叉叶卡热带蕨类/三角梅丛；**② 树干直接生插在人行道地砖缝上**，缺少三亚海滨常见的下凹花岗岩树池与卵石/树篦子收口。
- **B2（3 倍密度 Impostor）**：
  - *淘汰理由*：[`three_eye.png`](../../out/round1/B/B2/three_eye.png) 左侧树干直接裁切镜头且冠层布满密集“棋盘点阵噪点”（dithered alpha noise）；[`three_drive.png`](../../out/round1/B/B2/three_drive.png) 树冠半透卡片叠压导致严重 Overdraw，**GPU p95 高达 `46.36 ms`**（超过 12 ms 预算近 4 倍），完全不可用于近中景。
- **B3（混种植物 + 树荫优先）**：
  - *淘汰几何理由*：虽然“椰树 + 榕树 + 小叶榄仁”的生态混植与地面 Shadow Cookie 投影思路对三亚街道遮阴非常正确，但请直接看 [`three_eye.png`](../../out/round1/B/B3/three_eye.png)：榕树与榄仁被做成了**无纹理的光面绿色“面团饼/多面体坨” + 光面棕色塑料圆柱 + 几根垂直悬空直棍充当气根**——这是典型的廉价低模卡通化失真，与右侧写实椰树混搭极为荒诞，且实测驾驶视角 GPU p95 仍高达 **`30.76 ms`**。

### 2.3 实验 C：热带海水与海岸过渡（`board_C_coast.png`）

- **C1（深度吸收 + SDF 浪花）**：
  - *真实优点*：在 [`three_eye.png`](../../out/round1/C/C1/three_eye.png) 中，干沙 → 湿沙压暗 → 浅滩沙底透射 → 远海蓝绿吸收渐变自然克制，完全没有廉价高饱和蓝绿塑料水感；[`three_dusk.png`](../../out/round1/C/C1/three_dusk.png) 夕阳水路反射温暖柔和；四视角 GPU p95 均控制在不超 `11.48 ms`（全部 PASS）。
  - *待改进项*：[`three_aerial.png`](../../out/round1/C/C1/three_aerial.png) 中可见远海轻微平行波纹重复感与海岸顶部较为生硬的灰色 `FogExp2` 雾带截止线，近岸碎浪边缘也偏柔糊，缺少蕾丝状泡沫质感。
- **C2（Gerstner + 折射焦散）**：
  - *真实优缺点*：[`three_eye.png`](../../out/round1/C/C2/three_eye.png) 浅滩水底焦散与水波起伏非常生动，但多遍折射/反射 RenderTarget 导致 GPU p95 普遍在 `12.16–17.94 ms` 超出预算；同时 [`three_aerial.png`](../../out/round1/C/C2/three_aerial.png) 高空俯瞰时浅海出现明显的规律网格状焦散马赛克，[`three_dusk.png`](../../out/round1/C/C2/three_dusk.png) 浅水部分也略显浑浊乳化。适合只提取其“近岸低视高轻量波浪+焦散”作为 C1 的高度门控近景增强。
- **C3（风格化深度分带）**：
  - *淘汰理由*：[`three_eye.png`](../../out/round1/C/C3/three_eye.png) 与 [`three_aerial.png`](../../out/round1/C/C3/three_aerial.png) 采用硬边阶梯色带和白色短线段高光，完全属于手绘卡通渲染风格，与右侧写实岩石、沙滩和城市建筑冲突。

### 2.4 实验 D：凤凰岛地标与天际线（`board_D_phoenix.png`、`board_D_photomatch.png`）

- **D1（实测重建 + 独立 CubeMap）**：
  - *亮点*：对比 `phoenix_island_01.jpg` 与 [`overlay_photo_match.png`](../../out/round1/D/D1/overlay_photo_match.png)，五座塔楼位置严格吻合 OSM 足迹，钝圆顶超椭圆廓形与顶部开放钢结构穹顶将 4 栋非遮挡塔顶均值偏差压至 **`0.58%W`（9.3 px）**（远优于 `3.0%` 红线），彻底纠正了 V1 的纺锤尖锥失真，且严格将高度标注为 `documented-secondary 99.8m`。岛面绿化压缩到 `35.39%`，补齐广场、航站楼、泳池、游艇泊位与 320 株椰林；独立 CubeMap 让每栋塔楼玻璃幕墙都能反射邻塔与海湾，且 M5 GPU p95 仅 **`3.56–4.94 ms`**。
  - *不足*：三亚湾沿岸 56 栋背景天际线（[`three_aerial.png`](../../out/round1/D/D1/three_aerial.png)）虽拉出了 3 层雾效色阶，但本身仍为简陋淡色方盒体块，后续须接入 A1/A2 真实建筑语言。
- **D2（Hero + 3 层 Impostor 天际线）**：
  - *定位*：将远景 56 栋天际线压缩至 `224 tris`，首屏下载锐减至 `0.79 MB`、VRAM 降至 `22.7 MB`，[`three_aerial.png`](../../out/round1/D/D2/three_aerial.png) 中三段空气透视色阶分明。**但决不能全盘采用 D2 岛面**：D2 为省贴图去掉了岛上 CC0 地面与材质纹理，导致航拍下凤凰岛地面呈“惨白素模块”，且近岸 Layer 1 十字交叉卡片在 285m 俯视角度下显露无顶盖纸片边缘。**正确做法**：仅将 D2 Impostor 用于 `> 1.1 km` 的 Layer 2–3 远景天际线，近岸 Layer 1（`600–1100m`）保留带顶盖的贴图简化体块（A2 路线）。
- **D3（LED 媒体立面灯光身份）**：
  - *亮点与问题*：[`three_night.png`](../../out/round1/D/D3/three_night.png) 以极低成本（`0.75 MB`，夜景 GPU p95 仅 **`2.47 ms`**）再现了凤凰岛夜晚五塔流动彩带与凤凰岛大桥青色弧光，辨识度极强。**两处必须修复**：① 日间 `noon` 模式下未动态关闭 LED 着色器分支，导致 `eye` 视角 GPU p95 莫名飙升至 `13.96 ms`；② `three_night.png` 凤凰岛大桥下方海面出现一块巨大扁平的高亮青白光斑带，破坏了夜间海面深邃质感，需改为与水面波纹匹配的窄幅垂直倒影衰减。

### 2.5 实验 E：多时段与天气光照（`board_E_lighting.png`）

- **E1（物理天空 + 3 级 CSM + RainShelter + 平面水洼）**：
  - *决定性优势*：在统一 `AgX @ 0.90` 下，E1 是唯一同时做到以下三点的方案：**① 雨后物理遮蔽真实**——对照 [`blender_post_rain_eye.png`](../../out/round1/E/E1/blender_post_rain_eye.png) 与 [`three_post_rain_eye.png`](../../out/round1/E/E1/three_post_rain_eye.png)，256×256 俯视 `shelterRT` 精确保护了骑楼廊道内部（`x > 6.2m`）保持干爽高粗糙度，而室外沥青变暗积水并清晰反射出校准球、骑楼立柱与椰树；**② 全尺度 3 级联阴影**——在 `92m` 航拍 [`three_dusk_aerial.png`](../../out/round1/E/E1/three_dusk_aerial.png) 中建筑投影依旧锐利无锯齿，高度雾的太阳 Mie 前向散射在背光与逆光间拉出柔和空气透视；**③ 性能最稳**——`post_rain_eye` GPU p95 仅 **`3.84 ms`**，`noon_eye` `5.33 ms`（仅 `dusk_aerial` 因 3×2048² 级联略高至 `14.30 ms`）。
  - *核心缺陷*：E1 晴天与阴天完全没有云朵，天空显得空洞无气象生命力。
- **E2（实拍 HDRI + LightProbe）**：
  - *淘汰原因*：实拍 HDRI 虽能呈现自然云层，但存在 4 个致命工程与视觉短板：① 4 张离线 HDRI 无法在连续 24 小时之间动态过渡；② `noon` 所用 `tropical_sunny.hdr` 偏灰低反差，削弱了热带强日光质感；③ 仅用单张阴影贴图，航拍 [`three_dusk_aerial.png`](../../out/round1/E/E2/three_dusk_aerial.png) 远楼投影严重锯齿阶梯，且雨后没有物理雨遮蔽与平面倒影；④ 11/12 视角 GPU p95 飙升至 **`14.58–28.06 ms`**。仅保留为 Look-Dev 视觉参照。
- **E3（关键帧表 + 程序积云穹顶）**：
  - *定位*：其 CPU 预烘焙周期噪声 + 3 次纹理采样（`< 2 ms`）的程序化热带积云穹顶极具工程价值，在 [`three_noon_eye.png`](../../out/round1/E/E3/three_noon_eye.png)、[`three_dusk_eye.png`](../../out/round1/E/E3/three_dusk_eye.png) 与 [`three_overcast_eye.png`](../../out/round1/E/E3/three_overcast_eye.png) 中零外部文件即可生成有厚度的信风积云与层云，并通过 PMREM 反映在金属校准球与海面上。但 E3 独立方案因手工关键帧压暗过度（黄昏路面发紫发闷）、缺失 CSM 与雨后水洼反射，不能替代 E1 底座，**应将 E3 的程序积云模块移植并合入 E1**。

---

## 3. Blender vs Three.js 跨引擎一致性审查（`board_parity_cross_engine.png`）

- Round 0 建立的 `THREE.AgXToneMapping` + `toneMappingExposure = 0.90` 在 Round 1 A–E 五组实验中经受住了跨场景检验：
  - **构图与曝光**：A1 骑楼、B1 椰林人行道、C1 海水湿沙、D1 凤凰岛及 E1 四种气候的 Blender Cycles 与 Three.js r170 成片在明暗分布、色温倾向与构图尺度上均高度吻合；
  - **主要可控落差**：① Three.js 缺少 Cycles 多重反弹全局光照，阴天与黄昏背光处略硬，需依赖接触 AO 与柔和天空/地面半球反弹补足；② Three.js 远景平面海水接缝处的高度雾融接比 Blender 无限平面边界更干净，反而避免了 Blender `aerial` 最远端出现的极细暗海平线。

---

## 4. H1 最终准入与淘汰清单

- **核心采用（ADOPT / ADOPT CORE）**：**A1**（LOD0 建筑，附整改）、**B1**（英雄椰林与路面，附整改）、**C1**（主力海岸海水）、**D1**（凤凰岛英雄地标与地面）、**E1**（物理光照、CSM、高度雾与 RainShelter 核心）。
- **混合抽取 / 局部采用（HYBRID / PARTIAL）**：**A2**（仅转 KTX2 后作 `55–350m` LOD1）、**B3**（仅吸收树荫 Cookie 与多树种生态思路，**重写写实几何**）、**C2**（仅视高门控近岸焦散/微波融入 C1）、**D2**（仅作 `> 1.1km` L2–3 远景天际线 Impostor）、**D3**（仅作 `dusk`/`night` LED UV 槽层）、**E3**（仅抽取 3 采样程序化热带积云层融入 E1）。
- **明确淘汰（REJECT）**：**A3**（零贴图黏土风）、**B2**（近景 Alpha 抖动与 Overdraw 崩溃）、**B3 现有几何**（光面低模卡通团块）、**C3**（卡通分带海水）、**E2**（离散 HDRI 运行时管线）。
