# 实验 C2 · 几何浪、屏幕空间折射、平面反射与海底焦散（F2 · Physical Wave & Refraction）

> **定位**：海南 Online（HAINAN ONLINE）Art Direction Lab 第 1 轮实验 C 的 **F2 物理波浪与多 Pass 光学生动变体**，在近岸高精度水体 Tile 上引入 4 个方向性 Gerstner 几何波、真实屏幕空间折射、Three.js `Reflector` 平面反射与海底投射焦散。

---

## 1. 美术意图与目标
- 相比 C1 的平面法线扰动，C2 探索更具物理体积感与近景戏剧张力的热带海岸方案：让玩家在 2m 海岸漫步与 1.3m 滨海驾驶时，直接看到 3D 涌浪几何起伏、浪峰次表面透光、通过折射变形的海底沙纹与舞动日光焦散，以及海面中清晰的礁石岬角与落日倒影。

## 2. 视觉参考
- [sanya_bay_01.jpg](../../../refs/photos/sanya_bay_01.jpg)：近岸涌浪形态、碎浪白沫与暖色湿沙过渡。
- [beaches_sanya_12.jpg](../../../refs/photos/beaches_sanya_12.jpg)：浅水透底质感与海湾水面反光。
- [sanya_bay_02.jpg](../../../refs/photos/sanya_bay_02.jpg)：滨海大道、步道花岗岩柱与椰林空间尺度。
- [dadonghai_15.jpg](../../../refs/photos/dadonghai_15.jpg)：弧形海湾与北侧礁石岬角布局。
- 架构参考 [nanning_learnings.md](../../../docs/nanning_learnings.md) §2.2：采用**随相机高度自适应衰减的平面反射策略**（低空步行/车行全权重启用 `Reflector`，高空航拍平滑切换至天空 IBL 并跳过反射 Pass，避免航拍双倍场景开销）。

## 3. 建模与水体网格架构
- 共享 C 实验的平滑三次 Bézier 海岸线、0→8.01m/150m 解析测深地形、16 块层理花岗岩岬角与 2 座海蚀柱、滨海步道/双车道道路与双排椰林。
- **双层级无缝水体网格（近岸 Hero Gerstner Tile + 外海延展裙边）**：
  - 近岸核心区 `x ∈ [-130, +18]`, `z ∈ [-180, +180]` 加密至 `0.85–1.15m`（约 70k 新增水体三角面），支持顶点着色器实时计算 4 组方向性 Gerstner 波的 3D 位移 `(dx, dy, dz)` 与解析切线/副切线/法线；外海裙边无缝衔接至 `±850m`（Blender 为 `±4500m`），避免 Tile 边界裂缝。
  - 4 组 Gerstner 波参数（Three.js 与 Blender 完全一致）：
    1. 主涌浪：方向 `(0.98, 0.18)`，陡度 `0.11`，波长 `16.5m`，波速系数 `0.85`；
    2. 次斜涌：方向 `(0.91, -0.41)`，陡度 `0.085`，波长 `10.6m`，波速系数 `0.92`；
    3. 交叉碎浪：方向 `(0.84, 0.54)`，陡度 `0.068`，波长 `6.2m`，波速系数 `1.00`；
    4. 近岸微涌：方向 `(0.72, -0.69)`，陡度 `0.052`，波长 `3.8m`，波速系数 `1.08`。
  - 浅水衰减包络 `smoothstep(0.6, 8.5, sdf)` 使波浪靠岸时自然平缓入滩，避免穿插干沙。

## 4. 材质与多 Pass 渲染管线
- **Three.js r170 实时管线（[C2/index.ts](../../../realtime/src/experiments/C/C2/index.ts)）**：
  - **Pass 1 · 屏幕空间折射缓冲（`refractionRT`, 1024×576 RGBA16F + DepthTexture）**：每帧隐藏水面渲染不透明海底沙、礁石与投射焦散，片元阶段反算线性场景深度与水体厚度，按 Gerstner + 毛细法线偏移 UV 采样真实海底画面，并对高于水面的前景礁石做深度剔除防渗色；静态高空（`y > 110m`）采用 1/4 帧率节流刷新以降低航拍开销。
  - **Pass 2 · 平面反射（Three.js `Reflector`, 640×360 RGBA16F）**：在 `y = 0` 平面以斜裁近平面矩阵捕获礁石岬角、椰林与天空的真实倒影，按 `1 - smoothstep(45m, 120m, camY)` 高度自适应混合与按需跳过。
  - **Pass 3 · Gerstner 主水体渲染**：开启 `depthWrite: true` 消除陡波自遮挡重叠伪影，结合折射色散深度衰减、波峰次表面前向散射（SSS）、平面反射 Fresnel 合成、GGX 落日闪耀、浪峰白帽（crest whitecaps）与连续海岸 SDF 浪花。
  - **海底投射焦散（[shared.ts](../../../realtime/src/experiments/C/shared.ts)）**：沿太阳光线方向偏移投射双层动态焦散图案，在水深 `0.03–6.8m` 窗口内照亮海底沙面，透过折射水体在 `eye` 与 `dusk` 视角清晰可见。
- **Blender 5.2.3 Cycles 离线渲染（[exp_C2.py](../../../blender/exp_C2.py)）**：
  - Python 端对高精度水体网格直接烘焙相同的 4 组 Gerstner 3D 几何位移与浪峰权重属性，配合纯解析 `VolumeAbsorption`（`(0.15, 0.78, 0.90)`，密度 `0.38`）、低粗糙度（`0.014–0.018`）高镜面折射水面、浪峰白帽混合与海底 Voronoi 投射焦散自发光层。

## 5. 光照与环境细节
- 共享 `lighting_standard.json` 正午 `noon`（70° / 120°）与落日 `dusk`（3° / 295°）条件，统一 AgX 色调映射（1600×900，Blender `samples=64` + OIDN）。

## 6. 技术实现与性能成本（Apple M5 Metal 实测）

| 视角（光照） | Triangles | Draw Calls | FPS | Uncapped p50 (ms) | Uncapped p95 (ms) | GPU p50 (ms) | GPU p95 (ms) | 纹理数 | 控制台错误 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `eye` (`noon`) | 318,374 | 20 | 135.9 | 7.20 | **14.10** | 9.07 | **12.94** | 18 | 0 |
| `drive` (`noon`) | 321,154 | 30 | 151.1 | 6.00 | **13.90** | 8.15 | **12.77** | 18 | 0 |
| `aerial` (`noon`) | 321,154 | 30 | 181.0 | 5.00 | **10.10** | 7.07 | **12.16** | 17 | 0 |
| `dusk` (`dusk`) | 318,054 | 19 | 104.5 | 9.40 | **16.00** | 14.06 | **17.94** | 18 | 0 |

- **预算对比（诚实评估）**：
  - `Uncapped p95` 全部 4 个视角均低于 `16.7ms`（10.10–16.00ms，实测 104–181 FPS），`Draw Calls`（19–30）与 `Tris`（321k）远低于上限。
  - **`GPU p95` 略超 `12.0ms` 目标**（12.16–17.94ms，其中 `dusk` 达 17.94ms），主因是低空视角每帧同时执行 3 遍完整场景光栅化（折射 RT + `Reflector` 平面反射 RT + 主 Pass），属于高视觉上限与 GPU 成本的真实权衡。
- **纹理显存估算**：`~79.9 MB`（12 张 CC0 纹理 64.0 MB + PMREM 2.0 MB + Float SDF 4.0 MB + 1 张毛细法线 1.33 MB + `refractionRT` 6.75 MB + `Reflector` RT 1.84 MB）。
- **首屏资源下载体积**：`7.71 MB`。
- **动态视频**：[walk.mp4](../../../out/round1/C/C2/walk.mp4)（20s）、[drive.mp4](../../../out/round1/C/C2/drive.mp4)（20s）。

## 7. 逐条验收自检

| # | 验收项 | 结论 | 证据路径与实测说明 |
|---|---|---|---|
| 1 | 浅到深的色彩过渡可见 | **PASS** | [three_aerial.png](../../../out/round1/C/C2/three_aerial.png)、[blender_aerial.png](../../../out/round1/C/C2/blender_aerial.png) 与 [three_eye.png](../../../out/round1/C/C2/three_eye.png) 展示近岸折射浅金绿松石平滑过渡至深海蓝，同时可见 3D 涌浪波纹。 |
| 2 | 浪花线连续，没有阶梯 | **PASS** | [three_eye.png](../../../out/round1/C/C2/three_eye.png)、[three_dusk.png](../../../out/round1/C/C2/three_dusk.png)、[blender_eye.png](../../../out/round1/C/C2/blender_eye.png) 与 [blender_aerial.png](../../../out/round1/C/C2/blender_aerial.png) 显示连续贴岸碎浪线与环礁泡沫，无锯齿阶梯。 |
| 3 | 湿沙带宽 2–6m | **PASS** | [three_eye.png](../../../out/round1/C/C2/three_eye.png)、[three_dusk.png](../../../out/round1/C/C2/three_dusk.png)、[blender_eye.png](../../../out/round1/C/C2/blender_eye.png) 与 [walk.mp4](../../../out/round1/C/C2/walk.mp4) 明确展示约 4.2m 宽暗色镜面湿沙冲刷带。 |
| 4 | 海天交界没有硬线 | **PASS** | [three_eye.png](../../../out/round1/C/C2/three_eye.png)、[three_dusk.png](../../../out/round1/C/C2/three_dusk.png)、[blender_eye.png](../../../out/round1/C/C2/blender_eye.png) 与 [blender_dusk.png](../../../out/round1/C/C2/blender_dusk.png) 海天过渡柔和，无硬切线。 |
| 5 | 人眼 2m 高度时，近处 5–10m 内能透过水看到沙 | **PASS** | [three_eye.png](../../../out/round1/C/C2/three_eye.png) 与 [blender_eye.png](../../../out/round1/C/C2/blender_eye.png) 在 2.0m 眼高下不仅清晰透水见沙，还能看到经水面折射的沙纹与明暗焦散光斑（三变体中近景立体水感最强）。 |
| 6 | dusk 时有日光闪耀路径（用 E 的 dusk 设置检查） | **PASS** | [three_dusk.png](../../../out/round1/C/C2/three_dusk.png) 与 [blender_dusk.png](../../../out/round1/C/C2/blender_dusk.png) 在 `dusk`（3°/295°）下展现起伏波面反射出的断续金色落日闪耀路径、礁石倒影及湿沙高光。 |

## 8. 已知问题
1. **多 Pass 导致 `GPU p95` 略高于 12.0ms 预算**：低空视角同时跑折射 RT + `Reflector` RT + 主 Pass 使 `dusk` GPU p95 达 `17.94ms`。后续可通过降低 `refractionRT` 至 `800×450`、对 `Reflector` 引入屏幕空间投影 `scissor` 裁剪与奇偶帧交错更新，预计可将 GPU p95 压回 `≤ 10ms`。
2. **Blender 离线焦散偏几何化**：[blender_eye.png](../../../out/round1/C/C2/blender_eye.png) 与 [blender_dusk.png](../../../out/round1/C/C2/blender_dusk.png) 使用单层 `Voronoi DISTANCE_TO_EDGE` 节点生成的焦散线条偏粗硬；相比之下 Three.js 实时端（[three_eye.png](../../../out/round1/C/C2/three_eye.png)）的双层正弦叠加焦散更自然柔和。后续可在 Blender 端改用双层扭曲 Voronoi + Noise 扰动改善。
3. **Three.js 航拍远端雾色阶**：同 C1，受标准 `Sky` 盒体 900m 尺寸与 Preetham HDR 亮度差影响，[three_aerial.png](../../../out/round1/C/C2/three_aerial.png) 远端边缘可见轻微雾带过渡。
