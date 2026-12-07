# 实验 E · 变体 E2：实拍 HDRI 天空 + SH LightProbe + 静态接触 AO（HDRI Sky / F2）

> **定位**：实验 E 的实拍全景光探针路线（Family F2）。在与 E1 完全同源的复合替身场景上，用 4 张 1K Poly Haven CC0 实拍全景 HDRI（含 `LightProbeGenerator` 球谐环境探针与 DC 亮度归一化）替代解析物理天空，搭配单张 `2048²` 紧包围盒定向阴影与静态烘焙接触 AO，验证写实云景对城市质感及实时帧率/显存的实际影响。
>
> **跨轮次说明**：按第 1 轮实验配额，E2 仅需交付实时端（4 条件 × 3 机位截图 + 4 段 10s `walk` 录像），第 1 轮基于复合替身场景验证，第 2 轮替换为胜出城市资产。

---

## 1. 意图（Intent）

- 检验“真实摄影全景 HDRI + 球谐 `LightProbe`”能否在实时 WebGL2 中直接提供媲美离线参考的自然云朵反射、天光色温与阴天氛围；
- 验证对不同 EV 标定的免费 CC0 HDRI 进行球谐 0 阶直流分量（DC Luminance）归一化后，在统一 `AgXToneMapping（exposure = 0.90）` 下是否仍可控。

---

## 2. 参考与溯源（References & Provenance）

详见 [`art-lab/experiments/E/E2/PROVENANCE.json`](./PROVENANCE.json)（全部为 Poly Haven CC0 1.0 Public Domain）：
- `noon`：只读复用 V1 `assets/textures/hdri/tropical_sunny.hdr`（`1.45 MB`）；
- `dusk`：只读复用 V1 `assets/textures/hdri/phoenix_sunset.hdr`（`1.19 MB`）；
- `overcast`：新下载 `art-lab/experiments/E/E2/hdri/overcast_puresky_1k.hdr`（`overcast_soil_puresky`, `1.20 MB`）；
- `post_rain`：新下载 `art-lab/experiments/E/E2/hdri/post_rain_puresky_1k.hdr`（`kloofendal_48d_partly_cloudy_puresky`, `1.44 MB`）。

---

## 3. 光照、阴影与雨后实现（Architecture）

- **HDRI + SH `LightProbe`（`art-lab/realtime/src/experiments/E/E2/index.ts`）**：
  - 使用 `RGBELoader` 载入 `HalfFloatType` Equirectangular HDRI，经 `PMREMGenerator` 生成高光反射贴图，并投影至 `64×64` CubeRT 提取 9 系数三阶球谐光探针（`LightProbeGenerator.fromCubeRenderTarget`），限制过高太阳直流分量避免过曝；
  - 旋转 `backgroundRotation.y` / `environmentRotation.y` 对齐 HDRI 亮峰与定向太阳方位角。
- **单阴影相机**：使用单张 `2048²` `DirectionalLight` 阴影，紧包主街区 `[-24..20] × [-24..22]`（未采用 CSM 级联）。
- **静态 AO 与简易雨湿**：为骑楼、人行道与路缘石绑定静态接触 AO；`post_rain` 仅启用基于解析坐标的湿润粗糙度变化与 HDRI 水洼高光，**未实现** E1 的俯视 RainShelter 高度图与实时平面水洼倒影 Pass。

---

## 4. 实机性能与资源成本（Real-GPU Telemetry）

硬件采集环境：`ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version)`，`1600×900`，`DPR = 1`，Uncapped，`0` 控制台报错。

| 条件 / 视角 | FPS | Uncapped p50 (ms) | Uncapped p95 (ms) | GPU p50 (ms) | GPU p95 (ms) | Draw Calls | Triangles | Textures |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `noon` · `eye` | 156.7 | 4.3 | **16.0** | 5.46 | 28.06 | 40 | 49,658 | 21 |
| `noon` · `drive` | 156.2 | 4.6 | **15.9** | 4.86 | 17.65 | 40 | 49,658 | 21 |
| `noon` · `aerial` | 193.7 | 4.0 | **14.9** | 4.64 | 16.02 | 40 | 49,658 | 21 |
| `dusk` · `eye` | 150.7 | 4.4 | **15.9** | 4.55 | 17.95 | 40 | 49,658 | 21 |
| `dusk` · `drive` | 336.1 | 3.0 | **4.9** | 2.57 | **5.75** | 40 | 49,658 | 21 |
| `dusk` · `aerial` | 149.9 | 3.8 | **15.6** | 3.94 | 17.07 | 40 | 49,658 | 21 |
| `overcast` · `eye` | 184.7 | 3.7 | **14.7** | 4.18 | 14.98 | 40 | 49,658 | 20 |
| `overcast` · `drive` | 330.5 | 2.9 | **8.3** | 2.21 | 12.24 | 40 | 49,658 | 20 |
| `overcast` · `aerial` | 184.0 | 2.8 | **14.7** | 2.91 | 14.58 | 40 | 49,658 | 20 |
| `post_rain` · `eye` | 145.3 | 4.5 | **16.2** | 5.67 | 18.55 | 40 | 49,658 | 21 |
| `post_rain` · `drive` | 143.0 | 4.3 | **16.6** | 7.07 | 17.87 | 40 | 49,658 | 21 |
| `post_rain` · `aerial` | 177.1 | 4.0 | **15.5** | 4.85 | 18.47 | 40 | 49,658 | 21 |

- **资源预算**：
  - **Triangles / Calls**：`49,658 tris` / `40 calls`（**PASS**）；
  - **Uncapped p95**：`4.9–16.6 ms ≤ 16.7 ms`（贴近红线，远不如 E1 余裕）；
  - **GPU p95**：**11/12 视角超过 `12.0 ms` 预算**（最高 `noon_eye` 达 **`28.06 ms`**，`post_rain` 全视角 `17.87–18.55 ms`，因每帧采样高分辨率 Equirectangular 背景 + 全场景未分层 PBR+SH 光探针开销）→ **FAIL**；
  - **纹理显存估算**：**`~68.2 MB`**（场景 `38.7 MB` + 4×1K HalfFloat HDRI 缓存/PMREM 约 `~25.5 MB` + `2048²` ShadowMap `4.0 MB`）≤ `600 MB`（**PASS**）；
  - **首屏/全条件下载体积**：**`~5.78 MB`**（4 张 1K HDRI `5.28 MB` + 轻量代码）≤ `40 MB`（**PASS**，但随全天候扩展线性膨胀）。

---

## 5. 逐条验收（Acceptance Verification）

| 验收项 | 目标标准 | 实测表现 | 证据文件 | 结论 |
|---|---|---|---|---|
| 统一色调映射与校准球可见 | `AgX @ 0.90`，4 球清晰可见 | 4 颗校准球反射出实拍云景（金属球反射直观），色调统一 | `art-lab/out/round1/E/E2/three_{noon,dusk,overcast,post_rain}_eye.png` | **PASS** |
| 四条件实拍天空辨识度 | `noon`/`dusk`/`overcast`/`post_rain` 差异明显 | `dusk` 与 `overcast` 实拍云层极富真实感；但 `noon` 受 `tropical_sunny.hdr` 偏灰低反差影响略显阴暗 | `art-lab/out/round1/E/E2/three_noon_eye.png`、`three_dusk_eye.png` | **PARTIAL** |
| 航拍阴影与雨后水洼还原 | 92m 阴影清晰 + 雨后水洼倒影 | 单阴影相机在 `three_dusk_aerial.png` 中于远端高楼外侧出现明显锯齿阶梯；`post_rain` 地面仅泛湿光而无建筑/椰树倒影 | `art-lab/out/round1/E/E2/three_dusk_aerial.png`、`three_post_rain_eye.png` | **FAIL** |
| Apple M5 GPU 预算 | `GPU p95 ≤ 12.0 ms` | 11/12 视角 GPU p95 `12.24–28.06 ms` 超标 | `art-lab/out/round1/E/E2/*.metrics.json` | **FAIL** |
| 10s 动态漫步验证 | 4 条件各 10s `walk` 录像 | 4 段 `1600×900 h264` 录像已录制并通过 `ffprobe` 核验 | `art-lab/out/round1/E/E2/walk_{noon,dusk,overcast,post_rain}.mp4` | **PASS** |

---

## 6. 已知问题（Known Issues）

1. **无法连续插值 24 小时时段变化**：4 张离散 HDRI 之间只能硬切或高成本重烘培 PMREM，难以支撑昼夜平滑演变；
2. **GPU p95 严重波动与超标**：11/12 视角 GPU p95 达 `14.58–28.06 ms`，超出 `12.0 ms` 预算上限；
3. **`noon` HDRI 氛围偏灰闷**：`tropical_sunny.hdr` 天色反差较低，未能体现北纬 18° 正午晴朗亮蓝海天的通透感；
4. **航拍单阴影阶梯与雨后缺乏平面倒影**：`three_dusk_aerial.png` 高楼投影边缘出现锯齿断层，`post_rain` 无法在路面水洼反射真实建筑与椰树轮廓。
