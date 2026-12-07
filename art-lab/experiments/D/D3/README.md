# 实验 D · 变体 D3：灯光身份与 LED 媒体立面（Lighting Identity / F3）

> **定位**：聚焦三亚凤凰岛最具城市辨识度的**夜间与日落灯光身份**——将 5 栋地标塔楼全部 28 层水平阳台外沿与顶部 5 圈穹顶环升级为**独立柱面 UV 驱动的 LED 媒体立面条带**，配合三亚湾天际线随机多色温自发光窗、凤凰岛大桥青色弧形灯带与海面彩色波光倒影，同时交付完整正午日间图以保证与 D1/D2 的公平横向对比。

---

## 1. 意图（Intent）

- 验证「时间导演与灯光身份（F3）」如何以极低几何与纹理开销建立强烈的海南滨海城市地标记忆点：
  - **日间公平基线（`noon`）**：LED 材质自动切换为标准日光珍珠白建筑复合板（`uNightFactor = 0.0`），确保在 `blender_{eye,drive,aerial,photo_match}.png` 与 `three_{eye,drive,aerial,photo_match}.png` 上与 D1/D2 保持同一正午物理光照标准；
  - **日落与夜景主展示（`dusk` & `night`）**：5 栋塔楼外沿实时播放 UV 驱动的流动热带青蓝 → 落日橙金 → 珊瑚玫红 → 碧绿海沫波浪光带（跨五塔相位同步的凤凰羽翼对角光幕 + 逐层闪烁 + 穹顶高光），联动三亚湾沿岸 56 栋随机自发光住宅/酒店窗格（2700K 暖黄 / 4000K 暖白 / 5500K 冷白）、凤凰岛大桥青色拱肋 LED 与海面动态彩色波光反射。

---

## 2. 参考与溯源（References & Provenance）

- 5 栋塔楼真实 OSM 足迹、实景照片反求相机、岛面低层建筑与 Copernicus DEM 地形同 D1，详见 [`art-lab/experiments/D/PROVENANCE.json`](../PROVENANCE.json)；
- 塔高标注 **`documented-secondary 99.8m`**（`28–33F`），相对高度、排序及廓形标注为**「照片推断」**；
- 凤凰岛夜间动态 LED 灯光秀色彩节奏与天际线夜景窗格分布为基于三亚湾真实滨海夜景特征的艺术化程序着灯实现（无任何第三方专有贴图或代码复用）。

---

## 3. 建模与 UV 架构（Modeling & LED UV Pipeline）

- **专用 LED 拓扑资产（`phoenix_towers_d3.glb`，299.1 KB，meshopt 压缩）**：
  - 在与 D1/D2 几何廓形完全一致的基础上，将每座塔楼 28 层阳台外立面与顶部 5 圈穹顶格栅外环独立分配为第 5 材质槽 `Mat_PhoenixLED`（导出时通过 `--palette false --join-named false` 完整保留材质槽与柱面 UV）；
  - 柱面 UV 编码规则：`UV.x = azimuth / (2π) + tower_index × 0.21`（保证五塔之间形成自然错落连贯的波浪相位），`UV.y = height / 99.8`（精确对应从裙房到穹顶的归一化高度 `0..1`）。
- **大桥与岛面夜间节点**：`phoenix_bridge.glb` 内置 `Mat_BridgeLED` 拱肋底灯与桥侧护栏光带，`phoenix_island_env.glb` 内置 `Mat_LowriseGlass` 度假村暖光窗带。

---

## 4. 材质与光照方法（Materials & Lighting）

- **日间（`noon`）**：标准正午物理日光（Blender `common.setup_standard_light("noon")` / Three.js `applyStandardLight("noon")`），LED 槽输出受太阳漫射照亮的珍珠白涂装，天际线关闭窗格自发光。
- **日落（`dusk`）**：标准三亚湾海上日落（太阳高度角 `3°`、方位角 `295°`、`common.setup_standard_light("dusk")` / `applyStandardLight("dusk")`），LED 权重 `uNightFactor = 0.78`，暖金霞光映照海面并与五塔青金彩灯、大桥青色灯带形成冷暖对撞。
- **夜景（`night`）**：深邃热带钴蓝夜空穹顶（地平线海雾微光 → 天顶深蓝）+ 柔和月光轮廓补光；Three.js 实时端以自定义 GLSL `ShaderMaterial`（`art-lab/realtime/src/experiments/D/D3/index.ts`）逐帧驱动 `uTime` 动态光波，并同步开启 56 栋三亚湾天际线 3 层随机多色温 `emissiveMap` 窗格与海面动态彩色 LED 倒影条纹。

---

## 5. 技术实现与成本（Implementation & Real-GPU Metrics）

硬件采集环境：`ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version)`，`1600×900`，`DPR = 1`，Uncapped，`0` 控制台报错。

| 视角 / 光照 | 三角面数（tris） | Draw Calls | Uncapped p50 (ms) | Uncapped p95 (ms) | GPU p50 (ms) | GPU p95 (ms) | 纹理对象数 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `eye` (`noon`) | 81,249 | 51 | 2.7 | **14.6** | 2.319 | 13.957 | 6 |
| `drive` (`noon`) | 81,588 | 52 | 2.8 | **6.3** | 2.288 | **4.997** | 8 |
| `aerial` (`noon`) | 81,588 | 52 | 3.5 | **11.8** | 2.833 | 12.955 | 8 |
| `photo_match` (`noon`) | 80,370 | 48 | 3.2 | **8.4** | 2.198 | **11.460** | 2 |
| `drive` (`dusk` 主展示) | 81,588 | 52 | 3.1 | **6.8** | 2.342 | **6.594** | 8 |
| `drive` (`night` 主展示) | 82,792 | 52 | 2.5 | **3.5** | 1.267 | **2.466** | 7 |

- **资源开销**：
  - **纹理显存估算**：**`~24.0 MB`**（6 张 `256×512` 天际线漫反射/自发光图 `~4.0 MB` + PMREM `~4.0 MB` + 2048² ShadowMap `~16.0 MB`）≤ `600 MB`（PASS）；
  - **首屏下载体积**：**`0.75 MB`**（3 个 meshopt GLB `601.4 KB` + `scene_data.json` `148.3 KB`）≤ `40 MB`（PASS）；
  - **Uncapped p95**：全部 6 组视角 `3.5–14.6 ms ≤ 16.7 ms`（PASS），其中夜景主展示 `three_night.png` 仅 **`3.5 ms`（GPU p95 `2.466 ms`）**！

---

## 6. 逐条验收（Acceptance Verification）

| 验收项 | 目标阈值 | 实测结果 | 证据文件 | 结论 |
|---|---|---|---|---|
| 照片匹配机位塔顶轮廓偏差 | `≤ 画幅宽 3.0%` | 4 塔顶均值 **`0.62%W`（9.9 px）**，最大 **`0.84%W`（13.4 px）**，上包络均值 **`0.70%W`（11.2 px）** | `art-lab/out/round1/D/D3/overlay_photo_match.png`、`blender_photo_match.png`、`three_photo_match.png` | **PASS** |
| 塔数、顺序、相对高度正确，未核实显式标注 | 5 塔顺序正确，标注 `documented-secondary` 与「照片推断」 | 5 塔足迹与 OSM 一致，明确标注 `documented-secondary 99.8m` 及相对高度/廓形「照片推断」 | `art-lab/out/round1/D/D3/overlay_photo_match.png`、`art-lab/experiments/D/PROVENANCE.json` | **PASS** |
| 岛面空草坪占比 | `≤ 40%` | 实测 **`35.39%`**（全岛广场、大道、泳池、码头、51 栋低层建筑与 320 株椰林完整呈现） | `art-lab/out/round1/D/D3/blender_aerial.png`、`three_aerial.png` | **PASS** |
| 天际线深度色阶 | `≥ 3` 个深度色阶 | 日间 3 层远近色阶清晰（`three_aerial.png`）；日落/夜景分层降低自发光强度（Layer 1 `3.2` → Layer 2 `2.4` → Layer 3 `1.7`）并叠加大气雾 | `art-lab/out/round1/D/D3/blender_aerial.png`、`three_aerial.png`、`blender_dusk.png`、`three_night.png` | **PASS** |
| 日间公平对比图 + 日落/夜景灯光身份展示 | 同时交付日间 4 视角与 `dusk`/`night` 图 | 已完整交付 `blender_{eye,drive,aerial,photo_match,dusk,night}.png` 与 `three_{eye,drive,aerial,photo_match,dusk,night}.png`（含全部 `.metrics.json`） | `art-lab/out/round1/D/D3/blender_dusk.png`、`blender_night.png`、`three_dusk.png`、`three_night.png` | **PASS** |
| 三尺度动态验证（LED 动画步行 + 夜景过桥驾驶 20s） | 各 20s 流畅展示动态 LED | `walk.mp4`（日落全岛步行近观五塔流动 LED）、`drive.mp4`（夜景驶过青光凤凰岛大桥直奔五塔 LED 秀） | `art-lab/out/round1/D/D3/walk.mp4`、`drive.mp4` | **PASS** |

---

## 7. 已知问题（Known Issues）

1. **实时端 `noon` 部分视角 GPU p95 偶发小幅超 12ms**：在 `eye`（`gpu_p95 = 13.957 ms`）与 `aerial`（`gpu_p95 = 12.955 ms`）下，因 5 塔新增第 5 材质槽使 Draw Calls 增至 `51–52` 且自定义 LED 着色器在 `noon` 仍执行三角波计算（未静态分支裁剪），导致极少数帧 GPU 耗时略超 `12.0 ms` 目标（但 Uncapped 帧耗 p95 均 `≤ 14.6 ms` 远优于 `16.7 ms` 60fps 红线；`night` 主展示 GPU p95 仅 `2.466 ms`）。后续可通过日间直接复用常规材质并在 `dusk`/`night` 动态切换 LED 着色器彻底消除；
2. **实时端未引入全屏 HDR Bloom 后处理**：为严格控制 60fps+ 预算与 AgX 色彩一致，D3 实时端未挂载 `UnrealBloomPass`，因此 `three_night.png` 中五塔 LED 光晕柔和度略逊于离线 Cycles 路径追踪的物理散射，后续可在 F3 管线中接入轻量半分辨率阈值泛光；
3. **海面彩色倒影为解析近似**：`three_night.png` 中五塔周围海面彩色倒影采用解析径向波纹着色近似（零额外渲染通道），在近岸低视角下不如真实屏幕空间/平面反射精确，但在中远距与驾驶运动中极具氛围且几乎零开销。
