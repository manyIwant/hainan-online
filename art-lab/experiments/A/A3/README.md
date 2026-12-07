# 实验 A3 · 风格化体量热带建筑（F3）

> **定位**：实验 A（解放路型热带街段 60×40m）的导演化风格化体量方案（Family F3）。彻底摒弃照片纹理（**0 张图像纹理、0 MB 纹理显存**），通过 **1.25× 夸张出挑与加厚阳台带**、全构件倒角体块、**受约束的三亚色彩系统**、以及离线烘焙至顶点的 **BVH 顶点 AO + 高度渐暗 + 几何曲率边缘磨损** 塑造高辨识度的热带滨海建筑语言。

---

## 1. 意图（Design Intent）

写实摄影纹理在 60m–300m 距离极易出现高频噪点与摩尔纹，同时拉高显存与下载包体。A3 探索一条完全不同的艺术与技术路线（非 A1 换色/滤镜，而是重建建筑比例、倒角拓扑与纯顶点着色管线）：
- **体量夸大（~1.25× 出挑 + 加厚阳台带）**：将骑楼檐口、挑檐线脚、遮阳雨棚、自建房挑阳台（由 1.05m 增至 **1.36m** 挑出、板厚由 0.16m 加厚至 **0.36m**）及 24F 住宅水平通长挑板带（厚 **0.38m**）全部夸大并施加 `0.03–0.07m` 倒角，令正午强光下的明暗剪影在 3m / 60m / 300m 三个尺度都具有强雕塑感；
- **零照片纹理架构**：零 `TextureLoader` 调用，全部表面材质与风化层次由导出在 GLB 内的两层顶点属性（`COLOR_1` 色板、`COLOR_2` 风格数据）+ 纯数学片元微颗粒驱动，实现 **0.694 MB** 极速首屏下载与 **9–11 Draw Calls**。

## 2. 参考与溯源（References & Provenance）

- **骑楼比例与构图参考（类型参考，非三亚实测）**：`art-lab/refs/photos/qilou_haikou_zhongshan_02.jpg`、`qilou_haikou_zhongshan_07.jpg`、`qilou_haikou_snack_street.jpg`（注：仅作海南南洋骑楼柱廊与阶梯山花类型参考，非三亚一手实测）。
- **三亚受约束色板提取源**：
  - `art-lab/refs/photos/sanya_bay_phoenix_2013.jpg`、`sanya_river_01.jpg` → 提炼出三亚滨海建筑核心暖色系：**石灰岩米黄（Qilou Cream）**、**三亚珊瑚陶土（Sanya Coral）**、**日光暖沙（Sanya Sand）**、**热带白垩挑板（Coastal Chalk）**，搭配高对比点缀色：**南洋木百叶青绿（Nanyang Teal）**、**港湾暗石板（Harbor Slate）** 与 **朱红遮阳棚（Vermilion）**。
- **外部贴图依赖**：**无（0 张外部纹理）**。

## 3. 建模方法（Exaggerated Stylized Massing & Beveled Topology）

所有建筑均在 `art-lab/blender/exp_A3.py` 中独立建模（与 A1/A2 同地块同轮廓，但体量与倒角完全重构）：
- **1.25× 夸张出挑与加厚构件**：
  - **4F 骑楼（`Bldg_Qilou_A3`，13,108 tris）**：柱墩加粗至 `0.80m` 并带倒角柱头；廊道檐口与楼层腰线外挑 `1.25×`；窗洞加深至 `0.30m` 并配加厚 `0.16m` 倒角遮阳窗眉；屋顶山花用珊瑚陶土与米白阶梯块强化天际线；
  - **6F 自建房（`Bldg_SelfBuilt_A3`，15,200 tris）**：阳台板加厚至 **`0.36m`** 且挑出 **`1.36m`**（为 A1 的 1.25×），阳台栏板改为厚实色块护墙（珊瑚陶土 / 暖米交替），底层朱红/青绿雨棚挑出 `1.72m`；
  - **24F 滨海住宅（`Bldg_Tower_A3`，17,324 tris）**：23 层全部采用 **`0.38m` 加厚通长水平挑板带**包裹双翼转角，每 4 层在转角阳台植入珊瑚陶土色块形成韵律节奏，顶部加厚挑檐与雕塑化太阳能热水器/水箱保证 300m 航拍可读性；
- **全倒角网格（`bmesh.ops.bevel`）**：所有墙体、挑板、窗眉与柱墩均经过倒角处理，为几何曲率边缘磨损提供清晰的高光转折面。

## 4. 材质与顶点着色方法（Zero Photo Textures + Vertex AO / Height / Curvature）

在 `exp_A3.py` 中对场景整体建立世界空间 `BVHTree`，为全部 25,772 个顶点逐点离线烘焙以下四通道数据并无损导出到 meshopt GLB：
1. **受约束三亚色板（`Col` → glTF `COLOR_1`）**：线性校准的 24 色受约束三亚建筑色板，并按开间交替微调明暗，避免大面积单调平涂；
2. **顶点 AO（`StyleAttr.R` → `COLOR_2.r`）**：每个顶点沿法线半球发射 20 条 Fibonacci 射线（半径 3.2m）与全场景 BVH 求交，精准烘焙出骑楼深廊道顶棚、0.30m 窗洞内凹与加厚挑阳台底面的环境光遮蔽；
3. **几何曲率边缘磨损（`StyleAttr.G` → `COLOR_2.g`）**：基于邻接顶点 Laplacian 与顶点法线点积计算尺度不变曲率——凸出倒角棱边（`curv > 0.65`）混入日光晒白粉化暖白垩（`warmChalk`），凹陷折缝（`curv < 0.44`）混入港湾暗石板折线压暗（`harborCrease`）；
4. **高度渐暗（`StyleAttr.B` → `COLOR_2.b`）**：结合近地 0–5m 热带潮湿墙脚压暗（`0.42`）与建筑高度归一化提亮（屋顶边缘升至 `1.0`），形成「脚重顶轻、底部潮湿、顶部暴晒」的滨海建筑体量感；
5. **粗糙度编码（`StyleAttr.A` → `COLOR_2.a`）**：区分哑光灰泥（`0.78–0.86`）、半光涂漆木/雨棚（`0.50–0.64`）、高光玻璃（`0.10`）与金属不锈钢（`0.24`）。
- **Three.js 端（`art-lab/realtime/src/experiments/A/A3/index.ts`）**：通过 `onBeforeCompile` 读取 `color_1` 与 `color_2` 还原与 Blender Cycles 一致的风格化着色，并叠加极轻量的纯数学 3D 噪声微颗粒（零图像纹理）。

## 5. 光照（Lighting）

- 统一使用共享三亚正午标准光照（`noon`：`elev=70°`, `az=120°`, AgX/None）：Blender `common.setup_standard_light("noon")`（64 samples + OIDN）与 Three.js `applyStandardLight(scene, renderer, "noon", sceneBounds)`。

## 6. 环境细节

- 在风格化体量语境下保留高度提炼的生活痕迹与地域构件：倒角化骑楼柱墩、朱红/青绿商铺雨棚、竖向/横向色块招牌、体块化空调外机与通风口、热带翡翠绿花箱盆栽、人行道防撞柱、盲道琥珀色带，以及三栋屋顶雕塑化的深蓝太阳能板与金属圆柱水箱。

## 7. 技术实现与资产清单

- Blender 脚本：[exp_A3.py](../../../blender/exp_A3.py)
- 实时源码：[A3/index.ts](../../../realtime/src/experiments/A/A3/index.ts)
- 留存资产（`art-lab/experiments/A/A3/`）：
  - `a3_stylized.glb`（**710 KB / 0.694 MB**，meshopt 压缩，含双层顶点颜色属性，**0 张贴图**）
  - `a3_stats.json`

## 8. 成本实测（Measured Cost · Apple M5 Metal WebGL2, 1600×900, DPR=1, Uncapped）

| 维度 | 实测数值 | 预算 / 备注 |
|---|---|---|
| 4 层骑楼 tris | `13,108` | 全倒角风格化体量 |
| 6 层自建房 tris | `15,200` | 含 1.25× 加厚阳台带与倒角窗眉 |
| 24 层住宅 tris | `17,324` | 含 23 层加厚通长水平挑板带 |
| 街道 + 防撞柱 tris | `924` | — |
| **场景总 tris** | **`46,556`**（Three.js 含天空球 `46,568`） | 远低于 `≤ 2,000,000` 预算 |
| **Draw Calls** | **`eye: 9` / `drive: 11` / `aerial: 11`** | 三个变体中**最低**（远低于 300/400） |
| **Uncapped p50 / p95** | **`eye: 9.0 / 14.4 ms` · `drive: 2.7 / 4.6 ms` · `aerial: 3.5 / 12.4 ms`** | 全部视角 p95 稳定 `≤ 14.4 ms`（**PASS**） |
| **GPU 时间 p50 / p95** | `eye: 12.88 / 15.56 ms` · `drive: 2.19 / 5.81 ms` · `aerial: 5.90 / 16.55 ms` | `drive` 仅 `5.81 ms`（极快） |
| **纹理显存估算** | **`0.0 MB`**（0 张照片纹理；Three.js `textures = 2` 仅为共享阴影图与 PMREM） | **零贴图显存** |
| **下载体积** | **`0.694 MB`**（单个 meshopt GLB，仅为 A1 的 2.6%、A2 的 1.6%） | 远低于 `≤ 40 MB` 预算 |
| Console Errors | `0`（三视角均为 `[]`） | PASS |

## 9. 逐条验收自检（Verification Checklist）

| 验收项 | 结论 | 实测证据与文件引用 |
|---|---|---|
| 1. 人眼距墙 3m 时，窗洞阴影可见 | **PASS** | [A3/blender_eye.png](../../../out/round1/A/A3/blender_eye.png) 与 [A3/three_eye.png](../../../out/round1/A/A3/three_eye.png) 中，0.30m 加深窗洞 + 1.25× 倒角窗眉 + BVH 顶点 AO 在 3m 近景投出极强对比的立体阴影，倒角边缘磨损高光清晰可见。 |
| 2. 20m 沿街 ≥ 5 类生活物件（A1/A2 专项，A3 风格化对照） | **PASS（N/A 专项外仍达标）** | 规格标注该项针对 A1/A2；A3 仍以风格化体量形式布置了 6 类沿街/立面物件（雨棚、招牌、花箱、空调块、防撞柱、盲道），见 [A3/three_eye.png](../../../out/round1/A/A3/three_eye.png) 与 [A3/walk.mp4](../../../out/round1/A/A3/walk.mp4)。 |
| 3. 相同开间连续重复 ≤ 3 | **PASS** | 沿用非重复开间表，并结合珊瑚陶土/暖沙/港湾灰蓝/米白阳台交替配色，[A3/blender_drive.png](../../../out/round1/A/A3/blender_drive.png) 与 [A3/three_drive.png](../../../out/round1/A/A3/three_drive.png) 中最大连续相同开间 ≤ 2。 |
| 4. 60m 距离能读出层次 | **PASS** | 受益于 1.25× 夸张出挑与 `0.36–0.38m` 加厚阳台带，[A3/three_drive.png](../../../out/round1/A/A3/three_drive.png) 与 [A3/drive.mp4](../../../out/round1/A/A3/drive.mp4) 在 56m 距离上的几何层次与体量读数最为明快、完全无高频贴图噪点。 |
| 5. 300m 航拍能看到屋顶热水器和水箱 | **PASS** | [A3/blender_aerial.png](../../../out/round1/A/A3/blender_aerial.png) 与 [A3/three_aerial.png](../../../out/round1/A/A3/three_aerial.png) 中，三栋屋顶的雕塑化深蓝太阳能集热板与亮金属圆柱水箱轮廓极其鲜明。 |
| 6. 记录每栋 tris、draw calls、纹理 MB | **PASS** | 每栋 `13,108 / 15,200 / 17,324 tris`，总计 `46,556 / 46,568 tris`，Draw Calls `9–11`，照片纹理 `0 MB`，下载 `0.694 MB`。 |

## 10. 已知问题（Known Issues）

1. **Blender glTF 导出产生了冗余的空白 `COLOR_0` 属性**：`export_vertex_color="ACTIVE"` 在默认空白属性槽上额外写入了全白 `COLOR_0`，使真实数据落在 `COLOR_1`（色板）与 `COLOR_2`（风格数据）；虽然 `A3/index.ts` 已自动侦测并精准绑定 `color_1`/`color_2` 且与 Blender 离线图像素级对齐，但清理掉冗余 `COLOR_0` 可进一步把 GLB 从 `710 KB` 缩至 `~540 KB`。
2. **与“日光写实”核心假设的美术路线权衡**：A3 的零贴图风格化体量在性能、下载体积与 60m/300m 远中景清晰度上全面领先，但在 1.7m 人眼步行贴墙检视时，相比 A1 缺少真实瓷砖接缝、雨痕污渍、细密防盗网铁丝与空调百叶的「烟火写实感」；更适合作为风格化分支方案，而非写实主线的直接替代。
3. **顶点数随倒角上升**：所有盒体倒角使 3 栋建筑合计 `46.5k tris`（仍仅占 2M 预算的 2.3%），但对纯低模风格化需求而言，远景 24F 高层可去掉 10 层以上微倒角进一步减面。
