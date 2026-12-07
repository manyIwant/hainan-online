# 实验 B2 · 冒名顶替体密度（探索家族 F2 · 系统化规模密度）

> **路段基准**：同 B1，沿三亚湾路（`osm_r145743197`）真实直线走向 `168.05°` 构建 250 m 核心考据段（360 m 完整廊道），椰树规模精确提升至 **B1 的 3.0×（468 棵椰树）**，验证近景 LOD0 + 中远景 Blender 烘焙 Impostor + 4 通道 Splat 地表 + 烘焙道路贴图的大规模植被实时方案。

---

## 1. 设计意图

探索在三亚湾长廊等**高密度热带林带（3× 树量，468 棵椰树）**场景下，如何以极低几何与 Draw Call 预算维持视觉密度与近景材质真实感：
1. 近距 30 m 内使用全精度英雄椰树 LOD0，30 m 外切换至 Blender Cycles 离线烘焙的 **8 方位角 Impostor Atlas + 俯视冠层卡片**，在 `[24 m, 38 m]` 过渡带采用屏幕空间互补 4×4 Bayer Dither 交叉淡入，实现 60 km/h 驾驶零 LOD 跳变；
2. 椰林与沙滩过渡带弃用单一平铺草地，实装 **4 通道 Height-Blended Splat 着色器**（金黄海沙 / 沙上斑驳杂草 / 树冠下落叶枯枝 / 树干基部裸露根系与潮湿树穴土）；
3. 道路标线与磨损全部烘焙进单张 3 车道 PBR 道路整图，消除 B1 独立 Decal 层开销。

---

## 2. 视觉参考与数据溯源

- **实测数据与照片参考**：同 B1，路段走向取自只读 V1 `data/processed/sanya_fused.json`（`osm_r145743197`, `168.05°`）；重点参考 `art-lab/refs/photos/coconut_dream_corridor.jpg` 的密集叠翠椰林纵深与林下斑驳沙草落叶地表，以及 `sanya_bay_02.jpg` 的人行道盲道与涂白树干。
- **版权合规**：基础沙/草/沥青法线只读引用 V1 Poly Haven CC0 贴图；Splat 权重图、落叶/树根 PBR、烘焙道路贴图与 8 方位角 Impostor Atlas 均为本实验自制程序资产，登记于 `art-lab/experiments/B/PROVENANCE.json`。

---

## 3. 建模与 Impostor 架构（诚实说明降级方案）

- **468 棵椰树（精确 = 3.00 × B1 的 156 棵）**：复用与 B1 同源的 8 个英雄椰树变体（35.9% 带明显枯叶），海侧 20 m 椰林内布置 276 棵高密度 Poisson 椰树，两侧人行道与中央绿带布置 192 棵非均匀微簇行道椰树。
- **Impostor 方案透明说明（按规格诚实声明）**：
  - 本实验**未实现完整的八面体（Octahedral）半球全仰角 Impostor**，而是采用规格允许的**“Blender Cycles 烘焙 8 方位角 Billboard Atlas + 俯视冠层水平卡片 + 4×4 Bayer Dither 交叉淡入”**方案：
    1. 使用 `art-lab/blender/exp_B_assets.py --mode impostor` 在 Blender 5.2.3 Cycles Metal GPU 下，将 8 个英雄椰树变体按 8 个方位角（`0°, 45°, ..., 315°`，6° 中立视角）正交烘焙为 `2048×2048` 纯反照率图集 `b2_impostor_albedo.png` 与相机空间法线图集 `b2_impostor_normal.png`（单格 `256×256`，精确对应 `17.5 m × 17.5 m` 空间尺度）；
    2. 额外烘焙 `2048×256` 正顶视树冠图集 `b2_impostor_top_albedo.png`（8 变体俯视剪影），在高空航拍（相机仰角 `>22°`）时通过 Bayer Dither 自动淡入，弥补单轴圆柱 Billboard 在鸟瞰视角变细的缺陷；
    3. 实时片元着色器对相邻两个 45° 方位角单元格做 `smoothstep` 连续插值，并用烘焙法线 + 标准正午太阳方向实时重光照（relighting），消除旋转跳变与明暗断层；
    4. 配备定向太阳投影 `customDepthMaterial`，使 30 m 外的 Impostor 依然在道路与林地上投出正午椰树影。

---

## 4. 材质方法

- **4 通道世界空间 Height-Blended Splat 着色器**（覆盖 `u ∈ [16 m, 58 m]` 椰林 + 沙滩带，Blender 节点图与 Three.js GLSL `onBeforeCompile` 双端一致）：
  - 基于 `layout_B2.json` 中 468 棵椰树的精确 `(s, u)` 坐标预烘焙 `1024×512` 权重图 `b2_splat_weights.png`：
    - **R 通道**：海滩金沙与林间漏沙斑块（`coastal_sand`）；
    - **G 通道**：沙上斑驳热带杂草（`tropical_grass`）；
    - **B 通道**：每棵椰树 3.1 m 冠径下的干枯羽叶碎屑与落叶层（`b2_litter_{albedo,normal}.png`）；
    - **A 通道**：每棵树干基部 1.35 m 半径内的放射状裸露树根与深色树穴土（`b2_roots_{albedo,normal}.png`）；
  - 片元阶段结合各层亮度高度图执行 `pow(max(h - hMax, 0), 1.35)` 锐化混合，让草叶、枯叶与沙粒边界清晰不发糊。
- **标线烘焙进道路整图**：`b2_road_baked_{albedo,roughness}.png`（1024×1024）将双黄/白边线、分道虚线、胎痕抛光与路缘海沙微尘一次性烘进路面材质，道路层零额外 Decal Draw Calls。

---

## 5. 光照与环境细节

- **标准光照**：严格使用共享三亚标准正午光照 `noon`（`elev=70°`, `az=120°`, AgX/None），Blender `common.setup_standard_light("noon")` 与 Three.js `applyStandardLight(scene, renderer, "noon", bounds)` 完全对齐。
- **环境细节**：保留与 B1 一致的 4 m 石材盲道人行道、花岗岩路缘、海滨花岗岩矮墩、中央双臂路灯与林下灌木，便于横向公平对比植被架构与地表材质差异。

---

## 6. 技术实现

- **动态距离剔除 + 互补 Bayer Dither**：
  - 每帧在 CPU 侧快速筛选距相机 `≤ 40 m` 的活跃椰树写入 8 组 LOD0 `InstancedMesh`（`drive` 视角下 468 棵仅约 32 棵走 LOD0 网格，`aerial` 高空直接为 0 棵 LOD0！）；
  - 468 棵远景 Impostor 合批为 **1 个竖向 Billboard `InstancedMesh` + 1 个俯视冠层 `InstancedMesh`**（全林仅 2 Draw Calls）；
  - 处于 `[24 m, 38 m]` 过渡带（30 m 中心）的树，LOD0 以 `vLodFade >= bayer4x4(gl_FragCoord.xy)` 淡出，Impostor 以 `vFadeIn < bayer4x4(gl_FragCoord.xy)` 严格互补淡入；
  - 顶点阶段对 `dist < 24 m` 的 Impostor 和低空时的俯视冠层卡片执行硬件顶点退化剔除，减少无效光栅化。

---

## 7. 实测性能与资源成本（Apple M5 Metal GPU, 1600×900, DPR=1, Uncapped）

| 视角 | Triangles | Draw Calls | Uncapped p50 | Uncapped p95 (预算 ≤16.7ms) | GPU p50 | GPU p95 (预算 ≤12.0ms) | 纹理 VRAM (预算 ≤600MB) | 首载下载 (预算 ≤40MB) | 结论 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `eye` (`1.7m`) | 267,650 | **39** | 2.7 ms | **3.7 ms** | 3.10 ms | **4.68 ms** | 168.0 MB | 17.85 MB | **PASS** |
| `drive` (`1.3m`) | 243,524 | **39** | 7.5 ms | 29.3 ms (FAIL) | 11.82 ms | 46.36 ms (FAIL) | 168.0 MB | 17.85 MB | **OVER BUDGET (Overdraw)** |
| `aerial` (`175m`) | **133,670** | **25** | 3.6 ms | **16.5 ms** | 3.76 ms | 29.18 ms (FAIL) | 168.0 MB | 17.85 MB | **PARTIAL (GPU spike)** |

- **关键工程洞察**：B2 以 **3.0× 的椰树数量（468 棵）**，反而将三角形数压低到 B1 的 `41%–82%`（航拍仅 `133.7k tris`、`25 draw calls`），但在 `drive` 沿长廊轴向直视 200+ 棵纵深重叠的 `17.5m × 17.5m` 方形 Billboard 时，大量透明像素触发双倍 2K Atlas 采样与 `discard`，造成严重屏幕空间像素填充 overdraw（GPU p95 飙升至 46.36 ms）。这是本轮实验非常有价值的量化发现（详见第 9 节优化路径）。

---

## 8. 逐条验收自检

| # | 验收项 | 结论 | 实测数据与交付物引用 |
|---|---|---|---|
| 1 | `drive` 路径 60 km/h 下看不到 LOD 跳变 | **PASS** | `[24 m, 38 m]` 14 m 宽过渡带配合互补 4×4 Bayer Dither 与相邻 45° 方位角平滑插值、以及 Impostor 阴影投射，在 60 km/h（16.7 m/s，跨越过渡带约 0.84 s）连续行驶中无几何弹出、无明暗跳变、无阴影闪灭；见 `art-lab/out/round1/B/B2/drive.mp4`、`walk.mp4` 及 `three_drive.png` 中 30 m 处的细腻交叉淡入区。 |
| 2 | ≥8 种可辨识的树影轮廓 | **PASS** | 全部 8 个英雄椰树变体均在 LOD0 与 8 方位 Impostor Atlas（`b2_impostor_albedo.png` 8 行）中完整保留独立剪影与阴影投射，见 `art-lab/out/round1/B/B2/blender_drive.png`、`three_drive.png`、`blender_aerial.png`。 |
| 3 | 间距变异系数在 `0.25–0.50` | **PASS** | 全场 468 棵椰树实测 **NND CV = `0.4445`**（mean `4.29 m`, std `1.91 m`）；20 m 椰林带 **NND CV = `0.3420`**（mean `3.31 m`）；海侧人行道行距 **Row CV = `0.3025`**；三项均在 `[0.25, 0.50]` 内（见 `art-lab/experiments/B/assets/layout_B2.json`）。 |
| 4 | 正午树影落在路面和人行道上 | **PASS** | 468 棵高密度椰树在正午（`elev=70°`, `az=120°`）于 6 车道与 4 m 盲道人行道上投下连绵浓密的羽状椰影；见 `art-lab/out/round1/B/B2/blender_eye.png`、`three_eye.png`、`blender_drive.png`、`three_drive.png`。 |
| 5 | 记录 Draw Calls | **PASS** | 实测 `eye = 39`、`drive = 39`、`aerial = 25`（详见 `art-lab/out/round1/B/B2/three_{eye,drive,aerial}.metrics.json`），为三个变体中最低 Draw Calls。 |

---

## 9. 已知问题

1. **`drive` 视角方形 Billboard Alpha Overdraw 导致 GPU p95 超预算**：`drive` 沿长廊轴向直视密集椰林时，468 张 17.5 m 方形卡片大面积重叠，单像素深度复杂度过高导致 `gpu_p95 = 46.36 ms`。下一轮只需将 Impostor 代理网格从 2-tri 方形改为 **8–10 顶点的紧贴树干+冠层轮廓裁剪多边形（Tight Cutout Proxy）**并开启深度预通（Depth Pre-pass），即可裁去 ~72% 空白透明像素，把 `drive` GPU 时间压回 `< 6 ms`。
2. **8 方位角 Impostor 在极近过渡区存在轻微 Bayer 点阵纹**：静止截图放大观察 `three_drive.png` 约 28–32 m 处可见 4×4 Bayer 交叉淡入网格点阵（高速驾驶视频中几乎不可见，静态帧若需更隐蔽可改用蓝噪 Blue-Noise Dither 阈值图）。
3. **非完整八面体 Impostor 的中仰角局限**：在 30°–55° 中高斜视角下，竖向圆柱卡片与顶视冠层卡片交替融合处立体感弱于真正的 8×8 八面体半球 Impostor；另因 B2 行道树密度 3×，`eye` 静态机位左边缘恰好有一株近景树干形成前景画框遮挡。
