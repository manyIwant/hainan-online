# 实验 C1 · 深度吸收与距离场浪花（F1 · Measured Realism）

> **定位**：海南 Online（HAINAN ONLINE）Art Direction Lab 第 1 轮实验 C（热带海水、沙滩与海岸过渡）的 **F1 实测写实变体**，以物理光学 Beer–Lambert 分通道吸收、距离场贴图浪花与湿沙冲刷带构建三亚湾海岸过渡。

---

## 1. 美术意图与目标
- 解决 V1 中海面均一平涂、缺少浅滩透射渐变、30m DEM 海岸锯齿及海天硬切等失真问题。
- 还原北纬 18.2° 三亚湾的真实热带海滩光学层次：从干暖珊瑚沙 → ~4.2m 暗色镜面湿沙冲刷带 → 连续无锯齿的浪花水线 → 5–10m 近岸透水见沙 → 150m 浅滩绿松石到深海蓝宝石色渐变 → 雾化海天交界；落日（`dusk` 3° / 295°）时水面与湿沙形成清晰连续的金色日光闪耀路径。

## 2. 视觉参考
- [beaches_sanya_12.jpg](../../../refs/photos/beaches_sanya_12.jpg)：三亚湾平缓沙滩、湿沙倒影带与浅水透射参考。
- [sanya_bay_01.jpg](../../../refs/photos/sanya_bay_01.jpg)：三亚湾暖金干沙、~3–4m 深赭色湿沙带、连续碎浪白线与远海青绿渐变参考。
- [sanya_bay_02.jpg](../../../refs/photos/sanya_bay_02.jpg)：三亚湾滨海步道、花岗岩防撞柱与海边椰林比例参考。
- [dadonghai_15.jpg](../../../refs/photos/dadonghai_15.jpg)：大东海弧形海湾沙滩与一侧礁石岬角空间构图参考。
- 外部纹理溯源详见 [PROVENANCE.json](../PROVENANCE.json)（全部引用 V1 只读 CC0 1.0 Poly Haven 纹理，无第三方专有资产）。

## 3. 建模方法（无 DEM 30m 栅格）
- **平滑矢量海岸线**：采用解析三次 Bézier 样条（控制点 `(-20,-160)`, `(+10,-55)`, `(+12,+55)`, `(-12,+160)`）结合两端 C1 指数切线延展，形成 >300m 连续弧形海湾，朝向正西偏北（主视线与 `dusk` 295° 太阳方位正对）。
- **解析连续海底测深**：离岸距离 `s ∈ [0, 150m]` 按 `depth(s) = 0.045·s + 0.000056·s²` 平滑从 `0.0m` 过渡至 `8.01m`，外海 `s > 150m` 以 C1 指数渐近平滑延展至 `~26m`。
- **礁石岬角**：北侧 `z ∈ [-88, -46]` 处布置 16 块程序化层理位移花岗岩岬角岩体、2 座离岸海蚀柱与顶部热带灌丛，并通过平滑最小距离场 `smin(s_beach, headlandSdf, 4.2)` 与沙滩测深融为一体，使水深与浪花自然环绕礁石。
- **自适应网格密度**：海岸水线周边 `x ∈ [-25, +22]` 网格步长加密至 `0.7–0.8m`，消除几何折线与浪花阶梯；滨海步道、双车道柏油滨海路、160 根花岗岩柱与双排自然倾角椰林沿样条等距偏移生成（共 30 个 Draw Calls 以内）。

## 4. 材质与着色器方法
- **Three.js r170 实时水体（[C1/index.ts](../../../realtime/src/experiments/C/C1/index.ts)）**：
  - **512×512 浮点海岸距离场贴图（Coastal SDF DataTexture）**：在初始化时烘焙 `R=组合有向距离`, `G=解析水深`, `B=礁石邻近度`, `A=滩面距水线距离`，供片元着色器线性滤波采样。
  - **Beer–Lambert 分通道吸收**：`transmittance = exp(-opticalDepth * vec3(0.58, 0.165, 0.082))`（红光约 1.8m 内快速衰减、绿光约 6m、蓝光穿透最深），叠加浅水绿松石 `(0.012, 0.42, 0.43)` 到深海蓝宝石 `(0.004, 0.068, 0.215)` 的体积内散射。
  - **双层滚动法线贴图**：两张程序化无缝 512×512 多倍频波浪法线贴图交叉卷动，随距离平滑衰减防走样。
  - **物理 Schlick Fresnel + 双波瓣 GGX 日光闪耀**：`F0 = 0.02`（IOR 1.333）反射天空渐变与落日光晕，近岸浅水区适度收敛掠射反射以保持 5–10m 透水见沙清晰度；锐/宽双 GGX 高光波瓣在 `dusk` 3° 下形成连续闪烁的金色闪耀路径。
  - **距离场浪花带与湿沙冲刷带**：基于 SDF 贴图生成连续贴岸碎浪白边、近岸行进碎浪带与礁石拍岸白沫环；滩面着色器在 `u_land ∈ [0, ~4.25m]` 内结合波浪冲刷正弦相位与扇贝状噪声边缘，使湿沙反照率降至 `0.41×`、粗糙度降至 `0.055–0.14`，呈现镜面天空与落日倒影。
- **Blender 5.2.3 Cycles 离线渲染（[exp_C1.py](../../../blender/exp_C1.py)）**：
  - 采用闭合水体体积块（顶面 `Z=0.0`，底面 `Z=-30.0`，严格法线朝外 `+Z`），接入纯解析 **`ShaderNodeVolumeAbsorption`**（颜色 `(0.12, 0.72, 0.88)`，密度 `0.44`），表面使用 `Principled BSDF`（`IOR=1.333`, `Transmission=1.0`, `Roughness=0.025–0.032`）叠加双尺度程序化波浪凹凸、顶点属性驱动的连续 SDF 浪花混合与远景大气雾化过渡。

## 5. 光照与环境细节
- 严格采用共享标准光照配置 `art-lab/cameras/lighting_standard.json`：
  - 正午 `noon`：太阳高度 `70°`、方位 `120°`，`applyStandardLight(scene, renderer, "noon", bounds)` / `common.setup_standard_light("noon")`。
  - 落日 `dusk`：太阳高度 `3°`、方位 `295°`，朝海面正前方投射低角度暖金霞光与日光闪耀路径。
- 色彩管理统一：Blender Cycles 5.2.3 LTS（Metal GPU，`samples=64` + OIDN，1600×900，AgX / None）与 Three.js r170（`AgXToneMapping`, `exposure=0.9`, `1600×900`, `DPR=1`）。

## 6. 技术实现与性能成本（Apple M5 Metal 实测）

| 视角（光照） | Triangles | Draw Calls | FPS | Uncapped p50 (ms) | Uncapped p95 (ms) | GPU p50 (ms) | GPU p95 (ms) | 纹理数 | 控制台错误 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `eye` (`noon`) | 247,590 | 20 | 334.3 | 3.20 | **5.10** | 3.01 | **5.72** | 16 | 0 |
| `drive` (`noon`) | 250,370 | 30 | 170.5 | 5.10 | **14.20** | 5.12 | **11.48** | 16 | 0 |
| `aerial` (`noon`) | 250,370 | 30 | 260.9 | 3.60 | **6.00** | 4.89 | **6.97** | 16 | 0 |
| `dusk` (`dusk`) | 246,950 | 18 | 254.0 | 3.50 | **8.50** | 4.20 | **10.27** | 16 | 0 |

- **预算达标情况**：全部 4 个视角均严格满足 `Uncapped p95 ≤ 16.7ms`（最高 14.20ms）、`GPU p95 ≤ 12.0ms`（最高 11.48ms）、`Draw Calls ≤ 300/400`（18–30）、`Tris ≤ 2M`（250k）。
- **纹理显存估算**：`~72.7 MB`（12 张 1K CC0 贴图含 mipmaps 约 64.0 MB + PMREM 2.0 MB + 512² Float SDF 4.0 MB + 2 张 512² 波浪法线 2.67 MB），远低于 `600 MB` 上限。
- **首屏资源下载体积**：`7.71 MB`（外部 CC0 JPEG 合计 8,081,239 bytes，程序化纹理 0 MB），远低于 `40 MB` 上限。
- **动态视频**：[walk.mp4](../../../out/round1/C/C1/walk.mp4)（20s @ 1.4 m/s 沿沙滩水线漫步）、[drive.mp4](../../../out/round1/C/C1/drive.mp4)（20s @ 16.7 m/s 沿滨海大道车行）。

## 7. 逐条验收自检

| # | 验收项 | 结论 | 证据路径与实测说明 |
|---|---|---|---|
| 1 | 浅到深的色彩过渡可见 | **PASS** | [three_aerial.png](../../../out/round1/C/C1/three_aerial.png)、[blender_aerial.png](../../../out/round1/C/C1/blender_aerial.png) 与 [three_eye.png](../../../out/round1/C/C1/three_eye.png) 清晰展示 0→8m（150m）由浅滩透明暖沙、绿松石青绿平滑过渡至深海蓝宝石色。 |
| 2 | 浪花线连续，没有阶梯 | **PASS** | 基于三次 Bézier 样条与 512² 连续 SDF 贴图生成，[three_eye.png](../../../out/round1/C/C1/three_eye.png)、[three_aerial.png](../../../out/round1/C/C1/three_aerial.png)、[blender_eye.png](../../../out/round1/C/C1/blender_eye.png) 及 [blender_aerial.png](../../../out/round1/C/C1/blender_aerial.png) 均呈现平滑弧形浪线与环礁白沫，无 30m 栅格阶梯。 |
| 3 | 湿沙带宽 2–6m | **PASS** | 参数化设定 `wetOuterEdge ≈ 4.25m ± 0.5m`（含冲刷动画与扇贝边缘），在 [three_eye.png](../../../out/round1/C/C1/three_eye.png)、[three_dusk.png](../../../out/round1/C/C1/three_dusk.png)、[blender_eye.png](../../../out/round1/C/C1/blender_eye.png) 与 [walk.mp4](../../../out/round1/C/C1/walk.mp4) 中可见宽约 4m 的暗色反光湿沙带。 |
| 4 | 海天交界没有硬线 | **PASS** | [three_eye.png](../../../out/round1/C/C1/three_eye.png)、[three_dusk.png](../../../out/round1/C/C1/three_dusk.png)、[blender_eye.png](../../../out/round1/C/C1/blender_eye.png)、[blender_dusk.png](../../../out/round1/C/C1/blender_dusk.png) 与 [blender_aerial.png](../../../out/round1/C/C1/blender_aerial.png) 均通过远景大气雾化实现柔和海天过渡（仅 Three.js `aerial` 远端在 850m 边界处因线性雾色与 Preetham HDR 天空亮度略有色阶差，见已知问题）。 |
| 5 | 人眼 2m 高度时，近处 5–10m 内能透过水看到沙 | **PASS** | `eye` 相机位于 `y=2.0m`，[three_eye.png](../../../out/round1/C/C1/three_eye.png) 与 [blender_eye.png](../../../out/round1/C/C1/blender_eye.png) 中近岸 5–10m（水深 0.22–0.50m）清晰透过浅水看到水下珊瑚沙纹理与明暗起伏。 |
| 6 | dusk 时有日光闪耀路径（用 E 的 dusk 设置检查） | **PASS** | 使用 `lighting_standard.json` 的 `dusk`（高度 3°、方位 295°），[three_dusk.png](../../../out/round1/C/C1/three_dusk.png) 与 [blender_dusk.png](../../../out/round1/C/C1/blender_dusk.png) 均在 295° 落日正下方海面与前景湿沙上呈现清晰的金色闪耀路径。 |

## 8. 已知问题
1. **Three.js 航拍最远边界雾色差**：Three.js 标准 `Sky`（Preetham）盒体半径为 `±900m`，在 [three_aerial.png](../../../out/round1/C/C1/three_aerial.png) 高空向下俯瞰时，`850m` 水面边缘的雾色亮度（`vec3(0.76,0.83,0.88)`）略低于 Preetham HDR 地平线亮度，形成轻微灰白过渡界；后续若核心允许扩大 `Sky` 尺寸或同步采样 Preetham 地平线辐射度，可彻底消除高空边缘。
2. **静态海岸平面缺少真实 3D 波峰起伏**：C1 为保持极低几何与 GPU 开销采用平缓水面 + 双层法线扰动，近景浪涌立体感弱于 C2 的 4-Gerstner 几何波。
3. **Blender 离线草坡轻微方向性**：[blender_aerial.png](../../../out/round1/C/C1/blender_aerial.png) 右侧远山草坡在高空斜视下仍有轻微条纹感，后续可叠加旋转双尺度采样节点彻底消除。
