# 实验 D · 变体 D2：英雄地标 + 三深度层 Impostor 天际线（Performance Validation / F2）

> **定位**：保留与 D1 完全同源的高精 5 栋凤凰岛英雄地标与全岛环境，将背景三亚湾 56 栋城市天际线替换为**三深度层烘焙 Impostor 十字卡片 + 显式空气透视着色器**，并去掉 5 个独立 CubeCamera 改用共享 PMREM，验证大规模滨海城市远景的显存、下载体积与帧率稳定性收益。

---

## 1. 意图（Intent）

- 面向全城开放世界（百栋至千栋远景建筑）验证 **Hero Landmark + Layered Impostor Skyline** 架构：
  - 英雄地标（凤凰岛 5 塔 + 三亚湾大桥 + 岛面景观）保持与 D1 同等轮廓精度（`≤ 0.72%W`）；
  - 背景天际线由 56 栋全 3D 挤出建筑降维为 **3 个显式深度层的烘焙 Impostor 卡片**（每栋仅 2 张正交交叉 Alpha 镂空卡片 = **4 个三角形**，整个 56 栋天际线仅 **224 tris / 3 Draw Calls**）；
  - 通过自定义三阶空气透视着色器（`uHazeFactor = 0.05 / 0.36 / 0.64`）与垂直基底薄雾强化 `≥ 3` 个天际线深度色阶；
  - 取消 D1 的 5× CC0 地面大图与 5× 塔楼 CubeCamera，仅保留 1 张 `1024×512` 烘焙立面图集（`36.4 KB`），量化真实显存与下载瘦身幅度。

---

## 2. 参考与溯源（References & Provenance）

- 塔楼几何、OSM 建筑坐标、照片匹配基准与 Copernicus DEM 地形同 D1，详见 [`art-lab/experiments/D/PROVENANCE.json`](../PROVENANCE.json)；
- 塔高按 `art-lab/docs/REFERENCES.md` 标注为 **`documented-secondary 99.8m`**（`28–33F`），各塔相对高度、顺序与轮廓均为**「照片推断」**；
- 天际线 Impostor 烘焙立面图集由 `art-lab/blender/exp_D.py` 中的 `bake_d2_impostor_atlas()` 程序化生成至 `art-lab/experiments/D/D2/skyline_impostor_atlas.png`（8 种三亚海景公寓/酒店立面原型，含阶梯屋顶、白色挑檐阳台带、深凹窗洞与底层架空廊道，纯自主生成，无版权风险）。

---

## 3. 建模与 LOD 架构差异（vs D1）

| 维度 | D1（全 3D + 独立 CubeMap） | D2（Hero + 3 层 Impostor） |
|---|---|---|
| 英雄 5 塔 + 岛面 + 大桥 | 同源高精 meshopt GLB | 同源高精 meshopt GLB（低层道具关闭阴影投射降开销） |
| 塔楼玻璃反射 | 每塔 1 个 `128²×6` `CubeCamera`（5 个） | 共享场景 PMREM 环境贴图（0 个 CubeCamera） |
| 56 栋三亚湾天际线几何 | 真实 OSM 多边形全 3D 挤出 + 屋顶女儿墙 | **3 个深度层十字 Impostor 卡片（224 tris total，降低背景几何面数 > 80%）** |
| 天际线纹理 | 3 张 `256×512` 重复立面贴图 | 1 张 `1024×512` RGBA 烘焙 8 原型轮廓图集（`skyline_impostor_atlas.png`，`36.4 KB`） |
| 远景大气层次 | 材质基色分层 + `FogExp2` | **自定义 GLSL 三阶空气透视着色器**（Near `5%` → Mid `36%` → Far `64%` 雾色混合 + 底部薄雾） |

---

## 4. 材质与光照方法（Materials & Lighting）

- **标准正午光照**：与 D1 完全一致的 `common.setup_standard_light("noon")`（Cycles Metal 64 samples + OIDN + AgX/None）及 `applyStandardLight(scene, renderer, "noon", bounds)`（Three.js r170 AgX），保证公平横向对比。
- **D2 空气透视 Impostor 着色器**（`art-lab/realtime/src/experiments/D/D2/index.ts`）：
  - Alpha 裁切（`tex.a < 0.45 discard`）保留阶梯顶、挑檐与天际线轮廓细节；
  - 双面漫反射受太阳方向 `uSunDir` 驱动，并按 `depth_layer` 分别叠加 `0.05 / 0.36 / 0.64` 的热带海雾散射色 `#8bb9dc` 与高度底部雾化，在 `three_aerial.png` 与 `blender_aerial.png` 中呈现鲜明的三段远近色阶。

---

## 5. 技术实现与成本（Implementation & Real-GPU Metrics）

硬件采集环境：`ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version)`，`1600×900`，`DPR = 1`，Uncapped，`0` 控制台报错。

| 视角（`noon`） | 三角面数（tris） | Draw Calls | Uncapped p50 (ms) | Uncapped p95 (ms) | GPU p50 (ms) | GPU p95 (ms) | 纹理对象数 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `eye` (`three_eye.png`) | 80,650 | 46 | 2.3 | **4.3** | 1.373 | **4.476** | **3** |
| `drive` (`three_drive.png`) | 80,730 | 47 | 2.3 | **4.5** | 1.352 | **4.021** | **3** |
| `aerial` (`three_aerial.png`) | 80,730 | 47 | 2.0 | **5.1** | 1.579 | **4.656** | **3** |
| `photo_match` (`three_photo_match.png`) | 80,386 | 43 | 2.2 | **4.9** | 1.504 | **4.278** | **2** |

- **性能对比收益（实测）**：
  - **Uncapped p95 全部稳定在 `4.3–5.1 ms`**（比 D1 最坏帧 `6.7 ms` 降低 **24%**，帧时抖动最窄）；
  - **纹理绑定对象数仅 `2–3` 个**（比 D1 的 `21` 个减少 **86%**）；
  - **纹理显存估算**：**`~22.7 MB`**（1 张 `1024×512` Impostor 图集 `~2.7 MB` + PMREM `~4.0 MB` + 2048² ShadowMap `~16.0 MB`），比 D1（`~53.9 MB`）节省 **58%**，远低于 `600 MB` 预算；
  - **首屏下载体积**：**`0.79 MB`**（3 个 meshopt GLB `608.5 KB` + `scene_data.json` `148.3 KB` + `skyline_impostor_atlas.png` `36.4 KB`），仅为 D1（`4.01 MB`）的 **19.7%**！

---

## 6. 逐条验收（Acceptance Verification）

| 验收项 | 目标阈值 | 实测结果 | 证据文件 | 结论 |
|---|---|---|---|---|
| 照片匹配机位塔顶轮廓偏差 | `≤ 画幅宽 3.0%` | 均值 **`0.58%W`（9.3 px）**，最大 **`0.72%W`（11.5 px）**，上包络均值 **`0.70%W`（11.1 px）** | `art-lab/out/round1/D/D2/overlay_photo_match.png`、`blender_photo_match.png`、`three_photo_match.png` | **PASS** |
| 塔数、顺序、相对高度正确，未核实显式标注 | 5 塔顺序正确，标注 `documented-secondary` 与「照片推断」 | 5 塔足迹同真实 OSM，标注 `documented-secondary 99.8m` 及相对高度/造型「照片推断」 | `art-lab/out/round1/D/D2/overlay_photo_match.png`、`art-lab/experiments/D/PROVENANCE.json` | **PASS** |
| 岛面空草坪占比 | `≤ 40%` | 实测 **`35.39%`**（同源凤凰岛完整低层建筑、广场、泳池、码头与 320 株椰林） | `art-lab/out/round1/D/D2/blender_aerial.png`、`three_aerial.png` | **PASS** |
| 天际线深度色阶 | `≥ 3` 个深度色阶 | 3 层烘焙 Impostor（Layer 1 暖棕米白 → Layer 2 冷淡蓝灰 → Layer 3 雾青蓝）+ 第 4 层鹿回头远山，在 `three_aerial.png` 与 `blender_aerial.png` 中色阶分界极清晰 | `art-lab/out/round1/D/D2/blender_aerial.png`、`three_aerial.png` | **PASS** |
| 三尺度动态验证（步行 + 车行 20s） | 流畅无卡顿与穿帮 | 已实机录制 20s 漫步与过桥驾驶视频 | `art-lab/out/round1/D/D2/walk.mp4`、`drive.mp4` | **PASS** |

---

## 7. 已知问题（Known Issues）

1. **航拍极俯视角卡片感**：在 `aerial`（285m 视高）近岸 Layer 1 个别高楼上，由于十字交叉平面缺少实心顶板，俯视时偶尔可察觉十字立面边缘（未来可在 Layer 1 保留轻盒子屋顶盖板，Layer 2/3 继续使用纯 Impostor 卡片）；
2. **塔楼玻璃近景反射精度弱于 D1**：共享 PMREM 无法在单座塔楼幕墙中精准反射邻近塔楼的弧形倒影；
3. **仅 56 栋天际线时绝对帧时差距有限**：由于 Apple M5 GPU 算力充裕且 D1 已合批至 47 Draw Calls，56 栋规模下 D2 帧时优势主要体现在更稳的 p95（`4.3–5.1 ms`）与显著的显存/下载瘦身（`-58% VRAM` / `-80% 下载`）；扩展至全城 800+ 建筑时该架构收益将成倍放大。
