# 实验 C3 · 风格化深度分带、卡通浪线与噪声阈值闪光（F3 · Stylized Coastal Direction）

> **定位**：海南 Online（HAINAN ONLINE）Art Direction Lab 第 1 轮实验 C 的 **F3 风格化导演方向变体**，放弃连续物理吸收与多 Pass 反射，改用 4 档软边深度色带量化、动画卡通浪线与 Voronoi 噪声阈值闪光构建明快通透的热带海滨美术语言。

---

## 1. 美术意图与目标
- 探索高识别度、低渲染管线复杂度的风格化热带海水方向（兼顾清晰空间层次与艺术化笔触感）：
  - 在航拍与滨海车行视角下，4 档软边深浅色带清晰勾勒 300m 弧形浅滩与礁石岬角周围的水深等高线；
  - 在 2m 海岸漫步视角下，第一色带保持通透见沙，同时保留明快的连续动画卡通浪线；
  - 在 `dusk` 日落下，以高对比度噪声阈值闪光点阵替代连续光滑高光，营造新海诚 / 风格化开放世界式的璀璨落日海面。

## 2. 视觉参考
- [sanya_bay_01.jpg](../../../refs/photos/sanya_bay_01.jpg)、[sanya_bay_02.jpg](../../../refs/photos/sanya_bay_02.jpg)、[dadonghai_15.jpg](../../../refs/photos/dadonghai_15.jpg)、[beaches_sanya_12.jpg](../../../refs/photos/beaches_sanya_12.jpg)：提取三亚湾真实浅滩青绿→外海蔚蓝的色相跨度与海岸形态比例，将其转译为 4 阶柔边风格化色带。

## 3. 建模方法
- 复用 C 实验平滑三次 Bézier 海岸线、0→8.01m/150m 连续解析测深地形、16 块礁石岬角、滨海步道/道路与双排椰林。
- 水体网格采用轻量化自适应单层平面（无高密 Gerstner 几何波，三角面比 C2 减少 ~83k），仅在顶点着色器加入柔和的整体呼吸起伏 `0.06·sin(...)`。

## 4. 材质与着色器方法
- **Three.js r170 实时水体（[C3/index.ts](../../../realtime/src/experiments/C/C3/index.ts)）**：
  - **4 档量化深度色带（软边羽化）**：对水深叠加低频噪声扰动 `bandWarp`，使用 3 组 `smoothstep` 在 4 档热带色板间做柔边量化过渡：
    - Band 1（`0.0–0.7m`）：通透薄荷浅水青（混合底层日光沙面，保证近岸 5–10m 清晰见沙）；
    - Band 2（`0.7–2.2m`）：潟湖绿松石 `(0.032, 0.46, 0.50)`；
    - Band 3（`2.2–5.5m`）：南海蔚蓝青 `(0.015, 0.21, 0.42)`；
    - Band 4（`>5.5m`）：深海钴蓝 `(0.007, 0.072, 0.25)`。
  - **动画卡通浪线**：
    - 贴岸细白卡通浪带（沿 512² 连续 SDF 曲线，无锯齿）；
    - 2 道由海向岸循环行进的风格化白线；
    - 环绕礁石岬角与海蚀柱的同心卡通拍岸圈；
    - 外海单层快速 2×2 Voronoi 柔和细胞波纹线与漂移白色浪峰短弧。
  - **噪声阈值闪光（Noise-Thresholded Sparkles）**：采用经性能优化的 **2×2 快速 Voronoi** 叠加高频闪烁噪声，按太阳半程向量 `H = normalize(L+V)` 与落日方位廊道加权后通过硬阈值 `smoothstep(threshold, threshold + 0.065, sparkleScore)` 输出锐利星芒闪光点（`noon` 阈值 `0.72` 呈零星碎钻闪光，`dusk` 阈值 `0.54` 形成璀璨金色点阵光路）。
- **Blender 5.2.3 Cycles 离线渲染（[exp_C3.py](../../../blender/exp_C3.py)）**：
  - 使用 `ShaderNodeValToRGB`（EASE 柔边双停靠点）实现完全对应的 4 档软边深度分带、3 道连续 SDF 卡通白浪带、外海 Voronoi 细胞波纹线与基于 `ShaderNodeTexVoronoi(F1)` 阈值发射的风格化闪光点阵；第一色带按水深混合 `Transparent BSDF` 以清晰呈现近岸 5–10m 海底沙。

## 5. 光照与环境细节
- 统一采用 `lighting_standard.json` 正午 `noon`（70° / 120°）与落日 `dusk`（3° / 295°），色彩管理 AgX / None，1600×900，Blender `samples=64` + OIDN。

## 6. 技术实现与性能成本（Apple M5 Metal 实测）

| 视角（光照） | Triangles | Draw Calls | FPS | Uncapped p50 (ms) | Uncapped p95 (ms) | GPU p50 (ms) | GPU p95 (ms) | 纹理数 | 控制台错误 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `eye` (`noon`) | 235,584 | 20 | 159.8 | 6.10 | **12.10** | 7.22 | **12.21** | 14 | 0 |
| `drive` (`noon`) | 238,364 | 30 | 165.3 | 4.80 | **14.10** | 5.57 | **15.25** | 14 | 0 |
| `aerial` (`noon`) | 238,364 | 30 | 245.9 | 3.90 | **6.30** | 5.18 | **7.40** | 14 | 0 |
| `dusk` (`dusk`) | 234,944 | 18 | 307.5 | 3.30 | **5.60** | 3.29 | **6.32** | 14 | 0 |

- **性能优化实测记录**：初版 C3 片元着色器执行 3 次 3×3 Voronoi（27 次循环/像素），导致航拍 `uncapped p95 = 32.0ms / gpu p95 = 15.91ms`；重构为 2×2 快速 Voronoi 后，航拍性能大幅提升至 **`uncapped p95 = 6.30ms / gpu p95 = 7.40ms`**（提升 >5×）。
- **纹理显存估算**：`~70.0 MB`（12 张 CC0 纹理 64.0 MB + PMREM 2.0 MB + Float SDF 4.0 MB，无需水体法线贴图及离屏 RT，三变体中显存最低）。
- **首屏资源下载体积**：`7.71 MB`。
- **动态视频**：[walk.mp4](../../../out/round1/C/C3/walk.mp4)（20s）、[drive.mp4](../../../out/round1/C/C3/drive.mp4)（20s）。

## 7. 逐条验收自检

| # | 验收项 | 结论 | 证据路径与实测说明 |
|---|---|---|---|
| 1 | 浅到深的色彩过渡可见 | **PASS** | [three_aerial.png](../../../out/round1/C/C3/three_aerial.png)、[blender_aerial.png](../../../out/round1/C/C3/blender_aerial.png)、[three_eye.png](../../../out/round1/C/C3/three_eye.png) 呈现清晰可读的 4 档软边深度色带（薄荷浅滩 → 绿松石 → 蔚蓝 → 深钴蓝）环绕海湾与岬角。 |
| 2 | 浪花线连续，没有阶梯 | **PASS** | [three_eye.png](../../../out/round1/C/C3/three_eye.png)、[three_dusk.png](../../../out/round1/C/C3/three_dusk.png)、[blender_eye.png](../../../out/round1/C/C3/blender_eye.png)、[blender_aerial.png](../../../out/round1/C/C3/blender_aerial.png) 中多道卡通浪线沿 Bézier/SDF 连续平滑延展，无锯齿阶梯。 |
| 3 | 湿沙带宽 2–6m | **PASS** | [three_eye.png](../../../out/round1/C/C3/three_eye.png)、[three_dusk.png](../../../out/round1/C/C3/three_dusk.png)、[blender_eye.png](../../../out/round1/C/C3/blender_eye.png) 与 [walk.mp4](../../../out/round1/C/C3/walk.mp4) 清晰可见约 4.2m 宽暗色反光湿沙带。 |
| 4 | 海天交界没有硬线 | **PASS** | [three_eye.png](../../../out/round1/C/C3/three_eye.png)、[three_dusk.png](../../../out/round1/C/C3/three_dusk.png)、[blender_eye.png](../../../out/round1/C/C3/blender_eye.png) 与 [blender_dusk.png](../../../out/round1/C/C3/blender_dusk.png) 海天衔接柔和自然。 |
| 5 | 人眼 2m 高度时，近处 5–10m 内能透过水看到沙 | **PASS** | [three_eye.png](../../../out/round1/C/C3/three_eye.png) 与 [blender_eye.png](../../../out/round1/C/C3/blender_eye.png) 中近岸第一色带保持柔和半透明，5–10m 内清楚可见暖色沙底。 |
| 6 | dusk 时有日光闪耀路径（用 E 的 dusk 设置检查） | **PASS** | [three_dusk.png](../../../out/round1/C/C3/three_dusk.png) 展现密集璀璨的 Voronoi 阈值闪光金色廊道，[blender_dusk.png](../../../out/round1/C/C3/blender_dusk.png) 同时叠加太阳镜面反射与星芒闪光点，均沿 295° 直指滩面湿沙。 |

## 8. 已知问题
1. **写实场景与风格化水体的美学割裂感**：由于共用写实 PBR 柏油路、花岗岩岬角与写实沙纹理，[three_drive.png](../../../out/round1/C/C3/three_drive.png) 与 [blender_eye.png](../../../out/round1/C/C3/blender_eye.png) 中风格化卡通浪线与写实地面在近景存在轻度画风反差；若最终选中 F3 方向，建筑、植被与地形贴图也需同步轻度风格化。
2. **Blender 离线卡通浪线偏等宽**：[blender_eye.png](../../../out/round1/C/C3/blender_eye.png) 与 [blender_dusk.png](../../../out/round1/C/C3/blender_dusk.png) 的 3 条平行卡通浪带在低角度下显得略为规整，Three.js 实时版（[three_dusk.png](../../../out/round1/C/C3/three_dusk.png)）因噪声扰动线宽与动态漂移显得更灵动。
3. **`drive` 视角 GPU p95 短时波动**：[three_drive.png](../../../out/round1/C/C3/three_drive.png) 的 `gpu_p50` 仅 `5.57ms`，但 `gpu_p95` 录得 `15.25ms`（`eye` 为 `12.21ms`），可通过将远景 2×2 Voronoi 闪光替换为预烘焙 256² 噪声查找表进一步消除 GPU 尖峰。
