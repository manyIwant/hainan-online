# 实验 D · 变体 D1：实测重建（Measured Realism / F1）

> **定位**：基于真实 OSM 足迹与实景照片反求校核，彻底修复 V1 凤凰岛尖锥形几何失真、塔位虚构与空草坪问题，构建 1:1 比例钝圆顶椭圆五塔、全岛低层建筑与邮轮码头景观、三亚湾大桥及三深度层真实天际线，并在实时端为每座地标塔楼配备独立反射 CubeMap。

---

## 1. 意图（Intent）

- 纠正 V1 `city_forge/buildings/landmarks.py` 中的三项核心失真：
  1. **塔楼廓形尖锥失真**（V1 过早收缩成纺锤尖锥）→ 依据实景照重建真实的**钝圆顶超椭圆卵形/子弹廓形**与顶部 12.5% **开放镂空穹顶格栅**；
  2. **塔位虚构与高度过度宣称**（V1 虚构了沿岛脊等距排布的 5 塔并错误标注为 `verified_architectural_spec`）→ 严格采用 `data/processed/sanya_fused.json` 中 5 栋真实 OSM 足迹位置、PCA 主副轴与朝向，塔高按 `art-lab/docs/REFERENCES.md` 降级标注为 **`documented-secondary 99.8m`**（28–33F 公开二手资料记录，非一手施工图），各塔相对高度、顺序与外轮廓显式标注为**「照片推断」**；
  3. **岛面空旷大草坪** → 补全岛上 51 栋真实 OSM/Overture 低层度假建筑、西南邮轮码头航站楼与混凝土港坪、游艇码头指形泊位、4 座度假泳池、环岛滨海木/石栈道、中轴景观大道与 320 株热带椰林，使岛面空草坪严格控制在 `≤ 40%`。
- 在实时端验证**每地标独立反射 CubeMap（Per-Landmark `THREE.CubeCamera`）**在玻璃幕墙上反射相邻塔楼、三亚湾海面与天空的写实效果与性能开销。

---

## 2. 参考与溯源（References & Provenance）

详见 [`art-lab/experiments/D/PROVENANCE.json`](../PROVENANCE.json)：

- **实景参考照**（CC0 / Wikimedia，登记于 `art-lab/refs/photos/PROVENANCE.json`）：
  - `art-lab/refs/photos/phoenix_island_01.jpg`：主 `photo_match` 相机反求与轮廓误差验收基准（16:9 中心裁切 `3435×1932 @ y=193..2125` → `1600×900`）；
  - `art-lab/refs/photos/phoenix_island_02.jpg`：近景核验 28 层水平白色阳台带、深后退蓝灰玻璃幕墙、两端弧形白色立面脊肋及顶部开放式钢构格栅；
  - `art-lab/refs/photos/phoenix_island_sanya.jpg`、`phoenix_island_03.jpg`、`sanya_bay_phoenix_2013.jpg`：验证北向（三亚湾沙滩侧）5 塔空间序列、南部 1 号楼南北向窄端朝向及三亚湾山海天际线层次。
- **地理与地形数据（只读复用）**：
  - `data/processed/sanya_fused.json`（ODbL / CDLA-Permissive-2.0）：凤凰岛岸线多边形 `way/89355728`（`385,079.2 m²`）、5 栋主塔足迹（`osm_w212109414/416/413/417/415`）、51 栋岛内低层建筑、三亚湾大桥 `osm_r145743176` 及三亚湾沿岸 56 栋天际线建筑；
  - `data/processed/sanya_dem_macro.npz`（Copernicus DEM GLO-30，ESA Free License）：平滑滤波后的三亚湾陆地与鹿回头背景山脊。
- **CC0 PBR 贴图（只读复用）**：Poly Haven CC0 1.0 `asphalt_road`、`weathered_concrete`、`tropical_grass`、`coastal_rock`、`tropical_plaster`（位于 `assets/textures/`）。

---

## 3. 建模方法（Modeling）

- **单源数据管线**：`art-lab/experiments/D/prepare_scene_data.py` 提取真实 OSM 几何并输出 `art-lab/experiments/D/scene_data.json` 与 `art-lab/cameras/D.json`；`art-lab/blender/exp_D.py` 在 Blender 5.2.3 LTS 中精建资产并经 `common.export_glb()` + `gltf-transform optimize --compress meshopt --palette false --join-named false` 导出，确保 Blender Cycles 与 Three.js r170 共享 100% 一致的几何与命名节点。
- **五栋地标塔楼（`phoenix_towers_d1.glb`，306.2 KB）**：
  - 坐标与朝向取自 OSM 真实 PCA 轴（主轴 `54.1–54.4m`、副轴 `33.7–33.9m`，其中 1 号南塔 `osm_w212109414` 朝向 `-88.3°` 近南北向，4/5 号塔朝向 `-13.0° / -11.2°` 近东西向）；
  - 塔高 `99.8m`（`documented-secondary`），28 层主楼（`documented-secondary 28–33F`），外廓曲线由 `phoenix_island_01.jpg` 逐像素量测拟合（**照片推断**）：`t ≤ 0.44` 从 `0.87` 柔和膨胀至 `1.00`，`t > 0.44` 按超椭圆 `(1 - u^2.35)^0.47` 收拢，至 `t = 0.70` 仍保持 `0.92` 饱满宽度，顶部 `t = 0.875..1.0` 为 5 圈开放式白色穹顶环 + 12 根弧形子午肋，彻底消除 V1 尖锥失真；
  - 每层构建实心悬挑白色阳台带（外沿 + 顶板 + 阴影底板）+ 后退 17% 的深海蓝灰玻璃幕墙核心 + 椭圆两端弧形白色竖向脊肋 + 6.2m 柱廊裙房。
- **全岛低层建筑、邮轮码头与景观（`phoenix_island_env.glb`，249.2 KB）**：
  - 阶梯混凝土护岸与抛石护脚、11m 宽环岛滨海步道、7 处严格内嵌于岸线内的洞石广场与邮轮港坪、18m 宽中轴景观大道、4 座泳池、3 座游艇码头及 12 艘停泊游艇、西南邮轮航站楼、51 栋 OSM 岛内低层度假建筑（高度 `7.8–15.5m`，照片推断）及 320 株 3D 弯曲树干 9 叶羽状椰树。
- **凤凰岛大桥（`phoenix_bridge.glb`，53.1 KB）**：沿 `osm_r145743176`（392m 跨度）以连续平滑扫掠截面构建通航拱桥面（净高 `3.2m → 12.2m`）、三跨双白色钢拱与竖向吊索，彻底避免分段台阶。
- **三亚湾天际线（56 栋 OSM 实景挤出）**：按距凤凰岛距离划分为 3 个深度层（Layer 1 近岸 `620–1080m` 18 栋、Layer 2 中湾 `1080–1360m` 18 栋、Layer 3 远城 `1360–2200m` 20 栋），合并为 3 个 `BufferGeometry` 网格以严控 Draw Call。

---

## 4. 材质与光照方法（Materials & Lighting）

- **标准正午光照**：Blender 调用 `common.setup_standard_light("noon")`（太阳高度角 `70°`、方位角 `120°`、`MULTIPLE_SCATTERING` 天空、AgX/None、64 samples + OIDN）；Three.js 调用 `applyStandardLight(scene, renderer, "noon", bounds)`（Preetham Sky + PMREM + 2048² 阴影贴图 + AgX Tone Mapping，并将 Sky 盒尺度扩展至 `12000m` 覆盖航拍及海上机位）。
- **地标独立反射 CubeMap（D1 专属）**：为 5 栋塔楼各创建一个 `128×128×6` `HalfFloatType` `WebGLCubeRenderTarget` + `THREE.CubeCamera`（位于各塔中心 `y = 54m`），在初始化与切光时隐藏当前塔楼各捕获一次并绑定到该塔克隆玻璃材质（`roughness = 0.06, metalness = 0.28, envMapIntensity = 1.75`），零逐帧开销即可在 `three_photo_match.png` 中呈现真实邻塔与海水倒影。
- **热带海水与大气深度**：自定义多频 Gerstner/正弦波法线 + Fresnel 天空反射 + 近岛浅滩青绿渐变海面着色器；三亚湾 3 层天际线叠加由近及远的暖米白 → 冷青灰 → 远景雾蓝三阶色阶与指数大气雾。

---

## 5. 技术实现与成本（Implementation & Real-GPU Metrics）

硬件采集环境：`ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version)`，`1600×900`，`DPR = 1`，Uncapped（关闭 VSync），`0` 控制台报错。

| 视角（`noon`） | 三角面数（tris） | Draw Calls | Uncapped p50 (ms) | Uncapped p95 (ms) | GPU p50 (ms) | GPU p95 (ms) | 纹理对象数 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `eye` (`three_eye.png`) | 81,265 | 46 | 2.3 | **4.7** | 1.444 | **4.240** | 21 |
| `drive` (`three_drive.png`) | 81,604 | 47 | 2.0 | **6.7** | 1.251 | **3.564** | 21 |
| `aerial` (`three_aerial.png`) | 81,604 | 47 | 2.3 | **5.0** | 1.442 | **4.357** | 21 |
| `photo_match` (`three_photo_match.png`) | 80,386 | 43 | 2.4 | **5.0** | 1.605 | **4.939** | 21 |

- **预算达标**：Tris `81.6k ≤ 2M`（PASS），Draw Calls `43–47 ≤ 300/400`（PASS），Uncapped p95 `4.7–6.7 ms ≤ 16.7 ms`（PASS），GPU p95 `3.56–4.94 ms ≤ 12.0 ms`（PASS）。
- **纹理显存估算**：`~53.9 MB`（5 张 1K CC0 贴图含 mipmap `~26.6 MB` + 5 个 `128²×6` HalfFloat CubeMap `~5.3 MB` + 3 张 `256×512` 立面图 `~2.0 MB` + PMREM `~4.0 MB` + 2048² ShadowMap `~16.0 MB`）≤ `600 MB`（PASS）。
- **首屏下载体积**：**`4.01 MB`**（3 个 meshopt GLB `608.5 KB` + `scene_data.json` `148.3 KB` + 5 张 CC0 JPG `3.26 MB`）≤ `40 MB`（PASS）。

---

## 6. 逐条验收（Acceptance Verification）

| 验收项 | 目标阈值 | 实测结果 | 证据文件 | 结论 |
|---|---|---|---|---|
| 照片匹配机位塔顶轮廓偏差 | `≤ 画幅宽 3.0%` | 4 栋非遮挡塔顶均值偏差 **`0.58%W`（9.3 px）**，最大偏差 **`0.72%W`（11.5 px）**；整体上包络均值偏差 **`0.70%W`（11.1 px）**（彻底消除 V1 尖锥失真） | `art-lab/out/round1/D/D1/overlay_photo_match.png`、`blender_photo_match.png`、`three_photo_match.png` | **PASS** |
| 塔数、顺序、相对高度正确，未核实显式标注 | 5 塔顺序与比例正确，标注 `documented-secondary` 与「照片推断」 | 5 栋塔楼按 OSM 真实足迹排布（左重叠双塔 `416+414` → 中窄端 `413` → 右双宽卵塔 `417+415`），均标明 `documented-secondary 99.8m` 及相对廓形「照片推断」 | `art-lab/out/round1/D/D1/overlay_photo_match.png`、`art-lab/experiments/D/PROVENANCE.json` | **PASS** |
| 岛面空草坪占比 | `≤ 40%` | 5m 网格全岛 15,404 采样格实测：**空草坪 `35.39%`**（广场/道路/环岛步道 `46.57%` + 椰林冠层 `7.39%` + 低层建筑与航站楼 `4.50%` + 主塔 `3.66%` + 泳池 `2.48%`） | `art-lab/out/round1/D/D1/blender_aerial.png`、`three_aerial.png`、`art-lab/experiments/D/scene_data.json` | **PASS** |
| 天际线深度色阶 | `≥ 3` 个深度色阶 | 56 栋 OSM 沿岸建筑按距岛距离分 3 层（Layer 1 暖米白 `620–1080m` → Layer 2 冷青灰 `1080–1360m` → Layer 3 远景雾蓝 `1360–2200m`）+ 第 4 层鹿回头山体远雾，航拍色阶清晰 | `art-lab/out/round1/D/D1/blender_aerial.png`、`three_aerial.png` | **PASS** |
| 三尺度动态验证（步行 1.4 m/s + 车行 16.7 m/s） | 各 20s 流畅无穿帮 | 已实机录制全岛滨海漫步与过凤凰岛大桥驾驶 20s 视频 | `art-lab/out/round1/D/D1/walk.mp4`、`drive.mp4` | **PASS** |

---

## 7. 已知问题（Known Issues）

1. `photo_match` 未放置实景照中临时停靠的丽星邮轮船体，以便完整露出 5 栋塔楼与裙房底部轮廓进行严格几何比对；
2. 岛内低层建筑与邮轮航站楼高度（`7.8–15.5m`）缺乏一手测绘标高，目前均按照片比例推断；
3. Blender Cycles `aerial` 视角受限于 36km 平面边界与高空大视距（`285m`），最远海天交界处仍存在一条极细暗边，需在后续轮次引入球面地球海面或世界着色器海平线融合。
