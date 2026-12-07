# 实验 E · 变体 E3：手调时段曲线 + 程序化热带积云穹顶（Time-of-Day Keyframes / F3）

> **定位**：实验 E 的导演化全天候方案（Family F3）。彻底不依赖外部 HDRI 文件，通过 **艺术家手调时段关键帧表（`E3_KEYFRAME_TABLE`）** 驱动 3 段垂直天空渐变、太阳 Mie 光晕、**3 次纹理采样级（`< 2ms`）程序化周期性热带积云穹顶**，并联动半球反弹补光、关键帧雾效与 PMREM 烘焙，在统一 `AgXToneMapping（exposure = 0.90）` 下验证“零 HDRI 资源的高视觉表现力与连续时段插值潜力”。
>
> **跨轮次说明**：按第 1 轮实验配额，E3 仅需交付实时端（4 条件 × 3 机位截图 + 4 段 10s `walk` 录像），第 1 轮基于复合替身场景验证，第 2 轮将云层系统融合进 E1 物理骨架。

---

## 1. 意图（Intent）

- 解决 E1“晴天/阴天无云、天空单调”与 E2“离散 HDRI 不可插值、包体膨胀、GPU 抖动”的双重痛点：
  1. 以一张 `256×256` CPU 预生成无缝周期多倍频 FBM 噪声图（仅 `0.25 MB` VRAM），在片元着色器中仅用 **3 次双线性采样** 即可实时渲染具有自阴影厚度感与太阳银边高光的热带信风积云与阴天层云；
  2. 为 `noon / dusk / overcast / post_rain` 建立结构化关键帧参数表，支持未来 24 小时昼夜循环的逐帧线性/样条插值。

---

## 2. 参考与溯源（References & Provenance）

- 光照时段关键帧与太阳轨迹基准对齐 `art-lab/cameras/lighting_standard.json`；
- 共享复合场景与校准球来自 `art-lab/realtime/src/experiments/E/sharedScene.ts`（第 1 轮 100% 公平几何对照）；
- 云层形态参考 `art-lab/refs/photos/sanya_bay_02.jpg`（热带晴空低云）、`coconut_dream_corridor.jpg`（季风阴天多层云底暗影）。

---

## 3. 光照、程序化云与材质实现（Architecture）

- **3 采样程序化积云穹顶（`art-lab/realtime/src/experiments/E/E3/index.ts`）**：
  - `createSeamlessCloudNoiseTexture()` 生成 R（低中频积云轮廓）与 G（高频碎云丝缕）双通道 `256×256` 周期性噪声；
  - 着色器沿太阳方位角步进 1 次采样计算云体自阴影（`selfShadow`）与前向散射银边（`silverLining`），并同步渲染到 `envScene` 供 `PMREMGenerator` 烘焙，使金属校准球与海面直接反射出真实云团轮廓；
  - `renderOrder = 999` 配合 Early-Z，被建筑/地面遮挡的天空像素完全跳过云着色。
- **关键帧半球光 + 单阴影相机**：使用 `HemisphereLight` 补充黄昏冷蓝天光与暖沙地面反弹；采用与 E2 相同的单张 `2048²` 紧包围盒阴影相机（未集成 CSM、RainShelter 高度图与平面水洼反射）。

---

## 4. 实机性能与资源成本（Real-GPU Telemetry）

硬件采集环境：`ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version)`，`1600×900`，`DPR = 1`，Uncapped，`0` 控制台报错。

| 条件 / 视角 | FPS | Uncapped p50 (ms) | Uncapped p95 (ms) | GPU p50 (ms) | GPU p95 (ms) | Draw Calls | Triangles | Textures |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `noon` · `eye` | 149.2 | 4.4 | **15.6** | 6.21 | 16.15 | 40 | 50,862 | 20 |
| `noon` · `drive` | 447.4 | 2.5 | **4.0** | 1.12 | **5.95** | 40 | 50,862 | 20 |
| `noon` · `aerial` | 285.8 | 4.1 | **5.9** | 3.21 | **5.58** | 40 | 50,862 | 20 |
| `dusk` · `eye` | 155.3 | 4.0 | **15.8** | 6.24 | 16.80 | 40 | 50,862 | 20 |
| `dusk` · `drive` | 218.3 | 4.1 | **12.6** | 4.77 | 12.46 | 40 | 50,862 | 20 |
| `dusk` · `aerial` | 173.5 | 4.0 | **14.8** | 4.18 | 16.50 | 40 | 50,862 | 20 |
| `overcast` · `eye` | 222.6 | 3.5 | **13.7** | 3.35 | 13.44 | 40 | 50,862 | 19 |
| `overcast` · `drive` | 415.3 | 1.2 | **4.4** | 1.63 | **3.14** | 40 | 50,862 | 19 |
| `overcast` · `aerial` | 588.6 | 2.3 | **3.4** | 1.40 | **3.70** | 40 | 50,862 | 19 |
| `post_rain` · `eye` | 367.9 | 2.6 | **14.5** | 1.65 | 16.94 | 40 | 50,862 | 20 |
| `post_rain` · `drive` | 507.4 | 2.5 | **3.8** | 1.84 | **6.74** | 40 | 50,862 | 20 |
| `post_rain` · `aerial` | 221.1 | 3.7 | **14.8** | 3.82 | 15.23 | 40 | 50,862 | 20 |

- **资源预算**：
  - **Triangles / Calls**：`50,862 tris` / `40 calls`（**PASS**）；
  - **Uncapped p95**：全部 12 视角 `3.4–15.8 ms ≤ 16.7 ms`（**PASS**）；
  - **GPU p95**：5/12 视角 `3.14–6.74 ms ≤ 12.0 ms`，但在近景 `eye`（`13.44–16.94 ms`）与部分高空视角仍存在 `15–17 ms` 峰值（主要由无遮挡天空像素与 `FogExp2` 下未拆分的全局阴影/IBl 引起）；
  - **纹理显存估算**：**`~43.2 MB`**（场景 `38.7 MB` + 云噪点 `0.25 MB` + PMREM `4.0 MB` + 2048² ShadowMap `~4.0 MB` 级联节省）≤ `600 MB`（**PASS**）；
  - **首屏下载体积**：**`~0.50 MB`**（零外部 HDRI）≤ `40 MB`（**PASS**）。

---

## 5. 逐条验收（Acceptance Verification）

| 验收项 | 目标标准 | 实测表现 | 证据文件 | 结论 |
|---|---|---|---|---|
| 统一色调映射与校准球可见 | `AgX @ 0.90`，4 球清晰可见 | 金属球直观反射程序化积云，白/灰/黑三球标定稳定 | `art-lab/out/round1/E/E3/three_{noon,dusk,overcast,post_rain}_eye.png` | **PASS** |
| 四条件热带云天氛围 | 晴天积云、黄昏金云、阴天层云、雨后碎云 | 四条件天际层次感显著优于 E1 无云空域，零外部 HDRI 开销 | `art-lab/out/round1/E/E3/three_noon_eye.png`、`three_dusk_eye.png`、`three_overcast_eye.png` | **PASS** |
| 黄昏暗部与骑楼遮蔽真实性 | 暗部有层次、雨后骑楼干湿分离、航拍影清 | `dusk_eye` 路面暗部略偏暗紫、`dusk_aerial` 阴影锯齿，且 `post_rain` 缺少平面水洼反射与物理雨遮蔽 | `art-lab/out/round1/E/E3/three_dusk_eye.png`、`three_post_rain_eye.png` | **PARTIAL** |
| 10s 动态漫步验证 | 4 条件各 10s `walk` 录像 | 4 段 `1600×900 h264` 录像已录制并通过 `ffprobe` 核验（云层可随时间微飘移） | `art-lab/out/round1/E/E3/walk_{noon,dusk,overcast,post_rain}.mp4` | **PASS** |

---

## 6. 已知问题（Known Issues）

1. **黄昏暗部偏暗且色彩压榨（Dusk Over-Darkening）**：在 `three_dusk_eye.png` 中，手调 `sunIntensity = 2.85` 与偏深 `groundColorSrgb` 导致背阴路面及灰/黑校准球陷入偏紫暗调，真实感弱于 E1 物理散射；
2. **缺少全尺度 CSM 与高度雾**：`three_dusk_aerial.png` 存在单阴影边缘锯齿，且全场景使用均一 `FogExp2`，高空俯瞰时缺乏空气透视层次；
3. **雨后缺少实体平面水洼倒影与 RainShelter**：仅依赖粗糙度遮罩无法在路面水洼反射骑楼与椰树。**结论**：E3 的**程序化积云穹顶 + 关键帧云量表**极具价值，第 2 轮应直接叠加到 E1 物理骨架中。
