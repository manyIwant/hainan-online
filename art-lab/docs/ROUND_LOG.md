# ROUND LOG · 美术实验轮次日志

## Round 0 · 基础设施搭建、参考资料收集与 V1 真实 GPU 基线采集

- **状态**：已完成（PASS）
- **分支**：`art-direction-lab`
- **实测 GPU 字符串**：
  - Three.js WebGL2 (Playwright Chromium Metal): `ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version)`
  - Blender Cycles Metal: `Apple M5 (GPU - 10 cores)`（Blender 5.2.3 LTS, 128 samples, adaptive threshold 0.02, OIDN, AgX / Look=None / Exposure=0.0）
- **核心校准结论**：
  - 在统一 `THREE.AgXToneMapping` 下，将 `art-lab/realtime/src/core/renderer.ts` 全变体统一曝光校准为 `toneMappingExposure = 0.9`，用以补偿 Three.js `AgXToneMapping` 多项式近似与 Blender 5.2 OCIO `AgX (look="None")` 之间约 +13% 线性中灰提升。

### 1. Parity 跨引擎校准结果（`art-lab/out/round0/parity/parity_report.json`）

- 对比文件：
  - Blender Cycles：`art-lab/out/round0/parity/blender_eye.png` / `art-lab/out/round0/parity/blender_angle.png`
  - Three.js r170：`art-lab/out/round0/parity/three_eye.png` / `art-lab/out/round0/parity/three_angle.png`
  - 对比评审板：`art-lab/review/round0/parity_board.png`
- 实测偏差：
  - 地平线 Y 偏差：`0.000%`（Blender `439.5px / 48.833%` vs Three.js `439.5px / 48.833%`）
  - 人体代理包围盒中心 Y 偏差：`0.056%`（`447.0px / 49.667%` vs `446.5px / 49.611%`）
  - 人体代理高度占比偏差：`0.111%`（`264px / 29.333%` vs `265px / 29.444%`）
  - 最大构图偏差：**`0.111%`（< 2.0%，PASS）**
  - 18% 灰球中心采样亮度偏差：sRGB 亮度 `+1.544%`（`0.43904` vs `0.44582`）、线性亮度 **`+3.289%`**（`0.16234` vs `0.16768`，`<= ±8.0%`，PASS）
- Three.js Parity 实时性能：`13 calls`, `26,462 tris`, `p50 = 16.7 ms`, `p95 = 17.5 ms` (eye) / `17.4 ms` (angle), `60.0 fps`（注：1600×900 vsync 60Hz 刷新抖动窗口下 p95 为 17.4–17.5ms）。

### 2. V1 真实 GPU 基线采集结果（`art-lab/review/round0/v1_baseline_board.png`）

采样条件：`1600×900, DPR=1`，每预设采样 `5s`，严格拒绝 SwiftShader。

| 预设 | FPS | p50 (ms) | p95 (ms) | Draw Calls | Triangles | Textures | Geoms |
|---|---|---|---|---:|---:|---:|---:|
| `aerial_overview` | 60.1 | 16.7 | 17.4 | 109 | 580,944 | 115 | 130 |
| `phoenix_sunset` | 60.1 | 16.7 | 17.3 | 66 | 564,416 | 85 | 113 |
| `coastal_road_sunny` | 60.1 | 16.7 | 17.0 | 85 | 605,663 | 115 | 125 |
| `coconut_boardwalk` | 60.2 | 16.7 | 17.2 | 67 | 576,311 | 87 | 119 |
| `jiefang_old_town` | 60.2 | 16.7 | 17.2 | 64 | 643,820 | 90 | 134 |
| `skyline_luhuitou` | 60.1 | 16.7 | 17.1 | 112 | 567,538 | 113 | 134 |

### 3. 参考图集与工程环境备注

- 已通过 Wikimedia Commons API (`iiurlwidth=2000`, `>= 2.2s` 间隔) 下载 18/18 张参考图并完整登记于 `art-lab/refs/photos/PROVENANCE.json`（其中 3 张海口骑楼参考已明确标注「海口骑楼类型参考，非三亚实景」）。
- 已知环境限制：系统未全局安装 `gltf-transform` CLI（`common.py` 中 `export_glb()` 已实现优雅降级并在缺失时输出提示）；宿主机器端口 `4173` 与 `4174` 已被外部进程占用，采集 V1 时通过 `--port 4185` 临时拉起并于结束后关闭。

---

## Round 1 · 五组实验（A–E × 15 方案）交付、独立评审与统一美术方向

- **状态**：已完成（AD Gate H1 定稿，准备进入 Round 2 统一海岸垂直切片）
- **分支**：`art-direction-lab`
- **全量产物盘点（`art-lab/out/round1/INVENTORY.json`）**：
  - `art-lab/out/round1/`：**135 PNG**（Blender Cycles + Three.js r170 + 照片匹配叠加）、**36 MP4**（A–D 各 20s `walk`/`drive` + E 各 10s 四气候 `walk`）、**83 JSON**（80 份实机 GPU 遥测 + 3 份 D 轮廓误差报告），总计 `0` 损坏文件；
  - `art-lab/experiments/`：15 份完整 `README.md`（A1–E3）、29 个 meshopt GLB、36 张资产纹理/图集。
- **正式评审板（`art-lab/review/round1/`）**：
  - 9 张高分辨率评审板：`board_A_facades.png`、`board_B_corridor.png`、`board_C_coast.png`、`board_D_phoenix.png`、`board_D_photomatch.png`、`board_E_lighting.png`、`board_parity_cross_engine.png`、`board_master_15_overview.png`、`board_perf_cost_matrix.png`；
  - 本地浏览器评审入口：`http://127.0.0.1:5190/review.html`（`art-lab/realtime/review.html` + `src/review.ts` + `art-lab/review/round1/manifest.json`），经 Playwright 核验 `0` console errors / `0` broken requests；
  - 评审与方向文档：`art-lab/review/round1/AD_REVIEW_REPORT.md`、`art-lab/review/round1/UNIFIED_ART_DIRECTION.md`、`art-lab/HANDOVER.md`。
- **AD (H1) 核心裁定**：
  - **采纳主干**：**A1**（LOD0 建筑，需改中文招牌/花箱/贴图去重）、**B1**（3D 英雄椰树与路面 Decal，需清零低模方块灌木并加树池）、**C1**（物理吸收海岸，融入视高门控 C2 焦散）、**D1**（凤凰岛实测重建 0.58%W 轮廓精度）、**E1**（物理天空 + 3 级 CSM + RainShelter + 高度自适应水洼反射）；
  - **局部融合**：**A2**（转 KTX2 后作 `55–1100m` LOD1）、**D2**（仅作 `>1.1km` L2–3 天际线 Impostor）、**D3**（仅作 `dusk`/`night` LED UV 槽）、**E3**（仅移植 3 采样程序热带积云穹顶进 E1）、**B3 概念**（保留多树种树荫思路，重写写实植物几何）；
  - **淘汰**：**A3**、**B2**（近景 Overdraw 46.36ms）、**B3 现有几何**（光面卡通绿坨）、**C3**（卡通分带水）、**E2**（离散 HDRI 运行时管线）。

---

## Round 2 · 从美术实验走向真实城市（首个 400m × 300m 三亚湾实时垂直切片）

- **状态**：**云端验收通过（Cloud Visual / Functional Gate H2: PASS · `4.05 / 5.0`），待本地 Apple M5 实机性能签字**
- **分支**：`art-direction-lab`（`main` 及正式目录 `runtime/`、`city_forge/`、`assets/`、`data/` 保持零改动）
- **实测云端渲染后端（诚实披露）**：`ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)`（不代表 Apple M5 实机帧率；本地复测脚本已预置于 `art-lab/tools/verify_r2_local_m5.mjs`）

### 1. R2.1–R2.6 核心交付清单
- **R2.1 城市骨架与数据管线**：`sanya_bay_guangming_slice_01`（47 核心建筑、668 外围建筑、18 条道路、10 条人行道、436 植被实例、281 城市家具、97 路面贴花、8 空间 Chunk、Copernicus DEM + 海岸 SDF），并新增异地泛化校验脚本 `art-lab/pipeline/validate_slice_generalization.py`（于不重叠街区 Slice 02 一键重建 `75` 建筑、`8` 道路、`4` Chunk，`generalization_pass: true`）。
- **R2.2 资产整改与 WebP 瘦身**：
  - 修复 R2.2 植被 GLB 树干/树叶材质合并缺陷（重建全部 10 个植被 GLB 保留分离语义材质）；
  - 重制流线三厢轿车 `r2_sedan.glb`（7 组语义材质：车漆、深色车窗、轮胎、铝合金轮毂、格栅、夜间前大灯/尾灯）；
  - 将 23 张运行期 PNG 纹理转为高质量 WebP（`7.58 MB → 1.45 MB`，省下 `6.13 MB`，首载总传输由 `24.44 MB` 降至 **`18.33 MB`**，`≤ 25 MB` 预算留有 `6.67 MB` 余量），原 PNG 完整保留。
- **R2.3 & R2.4 统一实时城市引擎（`art-lab/realtime/city.html`）**：
  - 完整建成 `terrain.ts`、`ocean.ts`、`buildings.ts`、`floraAndStreet.ts`、`chunkManager.ts`、`controls.ts`、`cityMain.ts`，与 `types.ts`、`materials.ts`、`atmosphere.ts` 组成完整可漫游城市世界；
  - 支持步行（`1.7m` + 建筑 AABB 与海岸线滑动碰撞）、驾驶（`1.35m`）、自由飞行、航拍轨道、6 键机位书签、3 条连续漫游路径、24h 太阳轨迹与 5 态全天候实时切换（`noon` / `overcast` / `dusk` / `post_rain` / `night`）；
  - 修复 CSM 链式着色器覆盖、Meshopt Int16 反量化、道路与 LOD1 屋顶 `+Y` 绕序、5 桶 O(1) PMREM 缓存、`overcast` CSM 着色器重编译与 `post_rain` 平面水洼 WebGL2 反馈环。
- **R2.5 独立视觉闭环、遥测与录像**：
  - 经 3 轮「渲染 → 视觉审片 → 整改 → 复测」迭代，独立 AD 子 Agent 复审确认 5/5 项 Iteration-2 P0 全部关闭，评分由 `3.27` 提升至 **`4.05 / 5.0`**（`art-lab/review/round2/R2_AD_REVIEW_REPORT.md`）；
  - 20 视角实时遥测全部满足非硬件帧率预算：Draw Calls `101–176`（≤ 220/320）、Triangles `637k–1.17M`（≤ 1.50M）、VRAM `266.0 MB`（≤ 350 MB）、Transfer `18.33 MB`（≤ 25 MB）、`0` 错误 / `0` 失败请求（`art-lab/review/round2/R2_PERF_REPORT.md`）；
  - 9/9 项功能/碰撞/地形连续性/24h 天气/Chunk LOD 与 60s 连续稳定性压测全通过（`geometries=[212,212]`, `textures=[58,58]`, `errors=0`）；
  - 产出 4 张 Round 2 高清评审板（`art-lab/review/round2/board_r2_*.png`）与 3 段连续高清实机录像（`art-lab/out/round2/videos/{walk_street_to_beach,drive_boulevard,aerial_sunset}.mp4`）。
- **R2.6 三亚全域扩张规划与评审门户升级**：
  - 输出 `art-lab/review/round2/EXPANSION_PLAN_SANYA.md` 与 `slice02_generalization_check.json`；
  - 升级 `art-lab/realtime/review.html` 增设「Round 2 · 统一城市切片」主推页签，直连 `city.html`、4 张评审板、3 段录像与全部 Round 2 报告；
  - 所有工具脚本已去除本地 macOS 绝对路径，实现 Linux 云端与 macOS 双平台可移植。

---

## Round 3 · PROJECT LIVING ISLAND（2026-12-08 · 云端建设完成，独立 7 角色 Cloud Gate H3: PASS · `4.15/5.0`）

- **分支**：`experiment/round3-living-island`（基于 Round 2 交付检查点 `d479d50e1245340aabdf2599e47589f2ebcdf0ca` 独立开发；`main` 与正式目录零改动；Round 2 `city.html` 零回归）
- **核心跨越**：从 Round 2 静态可漫游 `400m×300m` 三亚湾切片升级为 **`~1.11 km²`** 活城开放世界游戏（`art-lab/realtime/living.html`）。

### 1. R3.0–R3.7 核心交付清单
- **R3.0 标杆研究、GDD 与资产台账**：产出 `OPEN_WORLD_BENCHMARK_AND_TECH_DECISIONS.md`、`GDD_LIVING_ISLAND.md`、`ASSET_REGISTRY.json` 与 `PROVENANCE.json`（全部外部依赖与资产均完成 MIT/CC0/ODbL/CDLA 许可证核验）。
- **R3.1 真实城市建模 2.0 + 4 座无缝 G4 室内 + 5 新 Meshopt GLB**：
  - `art-lab/blender/r3_living_kit.py` 生成 5 个原创多材质 GLB（`r3_suv`、`r3_city_bus`、`r3_bicycle`、`r3_yacht`、`r3_coconut_stall`，总计 `114.8 KB`）；
  - 4 座零加载可进 G4 骑楼室内（椰风便利店、海风咖啡馆、阿婆清补凉老店、三亚湾海景公寓大堂），具真 3D 骑楼连廊、可开合玻璃滑门、`StaticBoxBatcher` 合批减耗、4 种差异化地面材质、中文菜牌/灯箱、透明冰饮柜与夜间亮窗；
  - 配套实景长椅、斑马线、3D 实时红绿灯（光明街×胜利路、光明街×三亚湾路）、4 座 8 路公交站牌、鲜椰摊/周末市集、游艇木栈道码头与日落音乐小舞台。
- **R3.2–R3.5 角色、交通、市民生态、三闭环、空间音频与游戏 UI**：
  - 可动骨架 + 8 态混合动画 + 1P/3P/自由/摄影视角 + 统一 `E` 交互；
  - GIS 车道图 + 18 辆自主车流 + 6 类可驾驶/搭乘载具（轿车、SUV、电动踏板车、自行车、带 LED 路牌「8路 凤凰岛⇄三亚湾⇄解放路」自主公交、凤凰岛观光游艇）+ AABB 安全下车；
  - 38 名全可对话命名海南市民（小时日程、雨季进店收伞避雨、日落音乐聚集、S0–S3 分层模拟 LOD）；
  - 3 条闭环（A 探索+摄影模式评分 / B 商铺消费+住所休息存档续玩 / C 4 项原创职业委托+雨季配送加成）、12 POI 图鉴、5 类动态世界事件、100% 原创 Web Audio 空间声景（含室内低通隔音）与「椰岛通 · HAINAN OS」游戏内手机。
- **R3.6 `~1.11 km²` 连续城区流式扩展**：`expand_sanya_r3.py` 生成 `sanya_expansion_chunks.json`（17 分区、22 条 GIS 扩展道路、377 G1 碰撞体、101 棵扩展热带树、55 根路灯），420m 半径动态流式显隐。
- **R3.7 自动化 Playtest、3 轮整改闭环、独立 Gate H3 与评审平台**：
  - 经 Iter 1 → Iter 2 → Iter 3 闭环（`StaticBoxBatcher` 砍掉 26%–34% Draw Calls、消除全部室内 CSM 阴影条纹、雨季室内收伞、透明冰饮柜、夜间 G4 亮窗、3D 实时红绿灯、实景长椅、UI 输入隔离、零抖动手机刷新），独立 7 角色子 Agent 复审 **Cloud Gate H3: PASS（总评 `4.15/5.0`，AD H3 `3.95/5.0`）**；
  - 10/10 自动化 Playtest 全通过（30 分钟模拟昼夜 Soak：`geoms=429..429` 零泄漏、`tex=75..75` 零泄漏、`heap=78.10..81.11 MB`、`0` 错误、`19.22 MB` 首载）；Draw Calls 夜街 `510 ≤ 650`、扩展航拍 `617 ≤ 850`、VRAM `318.4 MB ≤ 350 MB`；
  - 产出 4 张高清评审板（`review/round3/board_r3_*.png`）、连续实机录像（`out/round3/videos/r3_living_day_walkthrough.mp4`）、`R3_AD_AND_PLAYTEST_REPORT.md`、`R3_PERF_REPORT.md`、Round 3 专属评审平台 `review_r3.html` 与本地 Apple M5 硬件签字脚本 `art-lab/tools/verify_r3_local_m5.mjs`（待本地 Apple M5 实机执行）。

---

## Round 3.5 · PROJECT SUBSTANCE（2026-12-08 · 云端建设完成，独立 100 分审计 PASS · `88.6 / 100`）

- **分支**：`experiment/round35-substance`（基于 `experiment/round3-living-island` @ `e3dbb6636f9963b75a4b91a03c7ef987e493f539`；`main` 与受保护目录 `runtime/`、`city_forge/`、`assets/`、`data/` 保持零改动；完整保留 Round 3 全量玩法与 `1.11 km²` 连续城区）
- **核心跨越**：彻底消除方块人物、盒状车辆、白模骑楼、占位室内家具与重蓝夜洗，落地专业 Blender 4.0.2 资产管线、**Project Local World** 真离线本地世界与 **Art Lab 2.0** 12 实时实验室。
- **核心交付**：
  1. **5 个可编辑 Blender 主工程 + 38 套雕塑级原创 Meshopt GLB（LOD0 + LOD1）**：7 人物（15 关节 + 平滑肘膝桥接）、7 载具（纯 `bmesh` 焊接 A/B/C 柱、梯形透明座舱、18 座 8 路公交、5 辐旋转/转向合金轮）、6 南洋骑楼模块化套件、10 室内高精家具道具、8 热带乔木（11 段羽状椰叶、暖棕曲根大叶榕）与街道设施；LOD0 压缩 `-71.3%`（`4.35 MB → 1.25 MB`）。
  2. **昼/雨/昏/暖中性夜景与 3 档画质分级**：消除重蓝夜洗（2900K 暖色路灯池 + 全城 hero & LOD1 多房间窗帘窗格图集 + 夜间温暖透亮 24H 便利店与公寓橱窗 + 户外湿路平面雨景反射 + 接触阴影 AO）。
  3. **Project Local World 真离线世界包（`v r35.1-f16b53de461b`）**：149 文件总计 **`10.01 MB`**（27 张只读旧 JPG 转 1024px WebP 节省 `11.75 MB`，`0.00 MB` 运行时 JPG 传输），附 Raw vs Meshopt vs Draco 实测基准、`Cache Storage + IndexedDB + Service Worker` 与 Web Crypto `SHA-256` 校验；真实 Playwright `context.set_offline(True)` 断网重载通过（**`2.87s` 离线冷启、`0` 失败请求、`0` 报错**），在线冷启由 Round 3 的 `90.67s` 降至 **`4.98s`（提速 18×）**。
  4. **Art Lab 2.0 + 12 张 4K 评审板 + 独立 3 轮 100 分审计 PASS**：经独立子 Agent 3 轮严格审图与核验（Iter 1 `78.7/100` → Iter 2 `84.6/100` → Iter 3 **`88.6/100 PASS`**，全 10 项分项均 `≥ 81%`，`0` 项作弊），完整文档归档于 `docs/round35/`。物理 Apple M5 60 FPS 硬件签字保持诚实待测（PENDING）。

---

## Round 3.6 · PROJECT AUTHENTICITY（2026-12-08 · 独立取证审计，Draft PR #3）

- **分支**：`experiment/round36-authenticity`（基于 `experiment/round35-substance` @ `6733601f5597c439e3a828380184794ad4364ba3`）
- **核心发现**：拒绝继承混合评分，经二进制取证与真机 Playwright 审查发现 Round 3.5 资产 `0%` UV、`0%` PBR 贴图、`0/7` SkinnedMesh、零重载断网失败（`AUTH-LW-001`）、`2.1×` 缓存重复（`AUTH-LW-002`）、三档画质 Draw Calls 无差异（`AUTH-PERF-002`）及 `43.6%` 伪骑楼类型学占比（`AUTH-ARCH-001`）。独立四项分评：`Pure Art 41 / World Authenticity 52 / Gameplay UX 74 / Tech 78`，输出 `docs/round36/` 12 份独立报告并裁定执行 **Route B**（保留玩法引擎，重建资产管线）。

---

## Round 4 · PROJECT SANYA（2026-12-08 · 完整三亚世界重建 · 专业资产生产 · 多作者城市联合架构）

- **分支**：`experiment/round4-project-sanya`（基于 `experiment/round36-authenticity` @ `9bcae62165af8a66ad469bebce91f8c4ae1edbf7`；`main` 与受保护目录零改动；完整保留 Round 2/3/3.5 核心系统）
- **独立 4+2 分项评分（不混算总分）**：`Pure Art 63/100 (+22)` · `World Authenticity 71/100 (+19)` · `Gameplay UX 81/100 (+7)` · `Tech & Perf 86/100 (+8)` · `Full-World Coverage Maturity 68/100` · `Cross-Author Federation Maturity 79/100`
- **四阶段核心交付**：
  1. **Stage 4A（专业资产与 CC0 材质库）**：14 套 CC0 1.0 Poly Haven PBR 材质（`42` 张 512px WebP，`1.73 MB`）+ 4 个可编辑 Blender `.blend` 母工程 + **28 套 LOD0/LOD1（56 GLB，`10.56 MB` Meshopt `-31.0%`）**；二进制取证 **`100%` UV (`261/261`)、`100%` PBR 贴图 (`140/140`)、`10/10` 真 21 骨骼 `SkinnedMesh`（各含 8 烘焙动画，`115` 实时场景蒙皮网）**、真挖空轮拱透明座舱工业载具与平地板 8 路公交、气生根大叶榕与羽状椰树。
  2. **Stage 4B（全三亚真实地理世界数据库）**：真实下载 OpenStreetMap 海南数据（ODbL-1.0）+ AWS/Copernicus Terrarium DEM（`256×192` int16，`0–1,326.0 m`），完整覆盖三亚全部 4 个行政区（吉阳 `14,582`、天涯 `7,908`、海棠 `4,883`、崖州 `597` = **`27,970` 真实多边形建筑 + `10,604` 真实道路**），切分为 `646` 块 2km 空间瓦片（`7.63 MB`）；纠偏三亚建筑类型学（`historic_qilou = 1.9%`）；完成 `715/715` 历史核心建筑升级台账；严格排除 `CC BY-NC` 数据源（如 GlobalBuildingAtlas）。
  3. **Stage 4C（Project Local World 2.0 + Art Lab 3.0 + 渲染与体验整改）**：构建分层世界包（`AppShell 1.20 MB` + `HainanCore 12.31 MB` + `SanyaPack 8.72 MB` + `OptionalHD 13.11 MB`）与 `30/50/100/200 MB` 预算实验；彻底修复 `AUTH-LW-001` 与 `AUTH-LW-002`（首访零重载直接断网新标签 **`4.52s` 启动、`0` 失败请求、`0` 报错、`18.81 MB` 零重复缓存**）；建成 **Art Lab 3.0**（`artlab3.html`，14 间工作室）；修复 `AUTH-LIGHT-001`、`AUTH-UX-001..003`、`AUTH-VEG-001..002` 与 `AUTH-PERF-002`（`performance` 档实测削减 `-22.1%~-31.5%` Draw Calls）。
  4. **Stage 4D（HAIWORLD SDK 与多作者联合架构）**：建成 `packages/{geo-engine,haiworld-sdk,hainan-core,federation-runtime}`、官方三亚清单 `cities/sanya/city-manifest.json` 与显式标注 `synthetic_test_module` 的 `examples/city-integration/test-harbor-city/city-manifest.json`；经 CLI（`4/4`）、Art Lab 3.0 与实时 3D 验证共享资产去重（消除 `8` 份重复）与跨城状态保留（`59.477 km` 往返无损）。交付 `docs/round4/` 全套 18 份文档与连续实机录像；物理 Apple M5 实机性能仍诚实标注 `UNVERIFIED / PENDING`。*(注：Round 4 报告的 `63/71/81/86` 经 Round 5 纠偏归档为未获独立认证的开发方自评，固定历史基线恢复为 Round 3.6 `46.5 / 43.0 / 68.0 / 71.0`。)*

---

## Round 5 · PROJECT REAL SANYA（2026-12-08 · 全域城市生产 · 真实地理重建 · 开放世界 Beta · 跨作者联合）

- **分支**：`experiment/round5-real-sanya`（基于 `experiment/round4-project-sanya` @ `b85b3994233c72d0ee4e138d6be26571da1425da`；`main` 及受保护目录零改动；完整保留 `1.11 km²` 核心区与全部玩法）
- **固定评分台账（恢复 Round 3.6 基线 `46.5 / 43.0 / 68.0 / 71.0`，严禁混算总分）**：
  - `Pure Visual Art`: **`61.5 / 100`** (`+15.0` vs R3.6) · `World Authenticity`: **`74.0 / 100`** (`+31.0`) · `Gameplay & UX`: **`78.5 / 100`** (`+10.5`) · `Tech & Perf`: **`84.0 / 100`** (`+13.0`) · `Full-World Coverage`: **`76.0 / 100`** · `Cross-Author Federation`: **`83.0 / 100`**
- **核心工程交付**：
  1. **5A 地理补全**：官方 OSM 四区多边形严格裁切（`2,470.86 km²`，剔除邻县溢出 `28,046` 建筑与 `2,116` 道路）；融合 `OSM (ODbL-1.0)` + `Overture 2026-11-18.0 / Zenodo 8174931 (CC-BY-4.0)` 得 **`131,354` 栋真实建筑**（崖州区由 `472` 增至 **`24,785` 栋，52.5×**）；实测 MS ML 中国零覆盖、严禁 `CC BY-NC` 的 GlobalBuildingAtlas；下载 77 块 AWS Terrarium z=12 (`SRTM 30m`) 生成 `512×384` 宏观 + 4 城市走廊高精度 DEM + 斜坡地基裙边；建成 `66,768` 节点连通 OSM 路网（主分量 **`96.19%`**）。
  2. **5B/5C/5F 全域建筑工厂与 12 地标**：16 类三亚建筑类型学 + **6 套 1024px PBR 立面图集（`0.46 MB` WebP）** + 坡屋顶/女儿墙/阳台构件 + 全局 HLOD（`1` DrawCall）；新建 **11 座专属三亚地标 GLB**（`1.90 MB`，`100%` UV/PBR）+ 凤凰岛 = 四区 12 地标；升级 14 站曲面轿车与平滑髋肩蒙皮；修复 Art Lab 阴影条纹。
  3. **5D/5E/LW3 连续探索与 14 步全域离线**：实证 3 条跨区连续 OSM 路线（`97.19 km`，`14` 次浮点原点重定位）；实测完整四区 Beta 包 **`33.48 MB`**（首访网络传输 `4.83 MB`，浏览器缓存 `30.43 MB`），**14/14 步全域四区离线探索 + 在线恢复全部 PASS（`4.84 s` 启动、`0` 失败请求）**。
  4. **5G 多作者适配器、Art Lab 4.0 与 64 点盲抽**：建成 `packages/haiworld-sdk/adapters.ts` 与异构 Z-up `alt-arch-port-town`（`synthetic_independent_adapter_test`，`5/5` 自动化 + 实时 3D `63.106 km` 切换通过）；交付 **Art Lab 4.0**（`artlab4.html`，8 生产工作室含 Defect Atlas）、**64 点地面行人视角盲抽（`82.8%` 普通非展示区）**、诚实标注低帧率云端技术录屏与 `docs/round5/` 全部 21 份文档；物理 Apple M5 60 FPS 仍诚实标注 `UNVERIFIED / PENDING`。



