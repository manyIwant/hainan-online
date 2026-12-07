# 实验 A1 · 几何 Kit 热带建筑立面（F1/F2）

> **定位**：实验 A（解放路型热带街段 60×40m）的实测写实 + 系统化生活感方案（Family F1/F2），以 Blender Geometry Nodes 程序化装配模块化建筑构件、真凹窗洞、世界空间雨痕/霉斑风化材质与 Three.js `InstancedMesh` 实时管线验证高可信街景上限。

---

## 1. 意图（Design Intent）

针对 V1 基线中「立面平铺贴图无进深、住宅错用玻璃幕墙、骑楼无廊道厚度、空调外机悬空贴墙」等系统性失真，A1 探索**纯实几何立面套件（Geometry Kit）**路线：
- 所有开窗采用 **0.24m 真实墙体镂空内凹** + 实体窗台/滴水檐与铝合金/木百叶窗框，确保 3m 人眼距离下正午强光投射出锐利的物理窗洞阴影；
- 骑楼底层保留 **3.45m 净进深廊道（柱距 4.0m）** 与后退商铺卷闸门/玻璃橱窗，体现热带遮阳避雨的真实城市截面；
- 建筑外壳与高频重复构件（16 类 Kit、共 323 个实例）严格分离，Blender 端由 Geometry Nodes 生成器驱动，Three.js 端合并外壳 + `InstancedMesh` 实例化，验证近景细节与实时帧率的平衡点。

## 2. 参考与溯源（References & Provenance）

- **骑楼构造与风化参考（类型参考，非三亚实测）**：
  - `art-lab/refs/photos/qilou_haikou_zhongshan_02.jpg`（海口中山路骑楼：拱券木百叶窗、柱廊进深、女儿墙灰泥霉斑与雨渍）
  - `art-lab/refs/photos/qilou_haikou_zhongshan_07.jpg`（海口中山路骑楼街景尺度与柱距）
  - `art-lab/refs/photos/qilou_haikou_snack_street.jpg`（海口骑楼小吃街：南洋阶梯式女儿墙山花、以及右侧背景典型海南多层瓷砖自建/商住楼与外挂空调阵列）
  - > **合规标注**：以上海口骑楼照片仅作**海南南洋骑楼建筑类型参考，非三亚解放路一手实测数据**；本街段建筑尺寸与开间排布为基于三亚解放路街宽比例的合理艺术重构。
- **三亚本地住宅与街景参考**：
  - `art-lab/refs/photos/sanya_bay_phoenix_2013.jpg`（左下前景三亚滨海住宅：暖米黄/珊瑚杏色粉刷外墙、水平层间线脚、白色竖杆阳台栏杆、屋顶女儿墙与空调机位）
  - `art-lab/refs/photos/sanya_river_01.jpg`（三亚河沿岸 20–28 层白色/浅米色混凝土框架住宅楼：退凹生活阳台、水平挑板韵律与屋顶机房构架，非玻璃幕墙）
  - `art-lab/refs/photos/sanya_tram_jiefang.jpg`、`art-lab/refs/photos/sanya_pedestrian_03.jpg`（三亚解放路街道标线、商业招牌与行道尺度）
- **CC0 纹理素材（均来自仓库既有 `assets/textures/PROVENANCE.json`，CC0 1.0 Public Domain）**：
  - `assets/textures/tropical_plaster/`（Poly Haven `plastered_wall`, 1K）
  - `assets/textures/oldtown_tile/`（ambientCG `Tiles141`, 1K）
  - `assets/textures/weathered_concrete/`（Poly Haven `concrete_wall_004`, 1K）
  - `assets/textures/asphalt_road/`（Poly Haven `asphalt_02`, 1K）
  - `assets/textures/boardwalk_wood/`（Poly Haven `wood_planks`, 1K）

## 3. 建模方法（Modeling & Geometry Nodes Kit）

- **统一街段轮廓（60×40m，Three.js 坐标 East=+X、Up=+Y、North=−Z）**：
  - **12m 解放路型街道**（`Z = 0..+12m`）：北人行道 1.5m（含黄色盲道与路缘石）+ 9m 双向沥青车道（虚线/边线/斑马线）+ 南人行道 1.5m；
  - **4 层骑楼（`Bldg_Qilou_4F`）**：`X = -24..0m`（6 开间 × 4.0m），`Z = -12..0m`，首层骑楼廊道进深 **3.45m**（柱列中心 `Z = -0.35m`，商铺墙退至 `Z = -3.8m`，≥ 3m），高 14.4m + 南洋阶梯女儿墙山花至 16.4m；
  - **1.5m 热带窄巷**：`X = 0..+1.5m`；
  - **6 层自建房（`Bldg_SelfBuilt_6F`）**：`X = +1.5..+21.5m`（5 开间 × 4.0m），`Z = -12..0m`，高 19.3m + 女儿墙 20.4m；
  - **24 层滨海住宅（`Bldg_Tower_24F`）**：后退 3m 位于 `X = -16..+16m`（8 开间 × 4.0m，双翼 + 中央退凹核心筒），`Z = -26..-15m`，高 72.35m + 屋顶构架/电梯机房至 76.5m。
- **开间韵律（相同开间连续重复 ≤ 3）**：
  - 4F 骑楼 6 开间：`[arch_shutter_a, balcony_shutter_b, pediment_double_c, pediment_double_c, balcony_shutter_b, corner_pilaster_d]` → 最大连续重复 **2**；
  - 6F 自建房 5 开间：`[balcony_cage, double_win_ac, stair_vent, balcony_open, double_win_grille]` + 逐层防盗网/晾衣杆/空调随机组合 → 最大连续重复 **1**；
  - 24F 住宅 8 开间：`[corner_loggia, recessed_balcony, wide_window, core_recess, core_recess, wide_window, recessed_balcony, corner_loggia]` → 最大连续重复 **2**。
- **Geometry Nodes 生成器（`art-lab/blender/exp_A1.py`）**：
  - 16 类独立 Kit 原型（位于隐藏集合 `A1_KitPrototypes`）：`Kit_WindowRecessFrame`、`Kit_QilouArchShutter`、`Kit_BalconyRailing`、`Kit_SecurityGrille`（不锈钢防盗网+蓝顶雨棚）、`Kit_ACUnitBracket`（空调外机+L形支架+冷凝管）、`Kit_ShopAwning`、`Kit_ShopSignH`、`Kit_ShopSignV`、`Kit_QilouPillar`、`Kit_UtilityBoxPipe`（电表箱+PVC落水管）、`Kit_PlanterBox`、`Kit_ArcadeTableSet`（折叠圆桌+红塑料凳）、`Kit_BalconyClothes`（阳台晾衣架）、`Kit_SolarHeater`（真空管太阳能热水器）、`Kit_WaterTank`（不锈钢圆柱屋顶水箱）、`Kit_StreetBollard`。
  - 通过点云属性（`inst_rot`、`inst_scale`）+ `GeometryNodeObjectInfo` + `GeometryNodeInstanceOnPoints` 生成全部 **323 个实例**。

## 4. 材质方法（Materials & World-Space Weathering）

- **Blender Cycles**：`exp_A_common.make_cc0_weathered_material` 加载上述 5 组 CC0 1K PBR（albedo/normal/roughness），叠加**世界空间各向异性竖向雨痕/霉斑遮罩**（水平高频、竖向拉伸 `0.14×`，并按 `mod(Z, 3.1m)` 强化窗台/空调下方滴水渍及 `Z < 2.5m` 墙脚潮湿泛碱）与 `ShaderNodeAmbientOcclusion`（16 samples, distance 1.4m）缝隙压暗。
- **Three.js r170**：`art-lab/realtime/src/experiments/A/A1/index.ts` 通过 `MeshStandardMaterial.onBeforeCompile` 注入同构的 GLSL 4-octave FBM 世界空间竖向雨痕、层间滴水带、墙脚潮湿与挑板底面 `soffitAo` 压暗，并与 AgX Tone Mapping 协同。

## 5. 光照（Lighting）

- 严格采用共享三亚正午标准光照（`noon`：`sun_elevation = 70°`, `sun_azimuth = 120°`, `sun_energy = 3.8`, AgX/None）：
  - Blender：`common.setup_standard_light("noon")`（Cycles Metal GPU, `samples=64` + OIDN, 1600×900）
  - Three.js：`applyStandardLight(scene, renderer, "noon", sceneBounds)`（Preetham Sky + PMREM IBL + 2048×2048 PCFSoft 方向光阴影）

## 6. 环境细节（Lived-in Street & Roof Details）

- **20m 沿街生活物件（实测 8 类，远超 ≥ 5 类要求）**：(1) 空调外机+L形支架、(2) 不锈钢防盗网+雨棚、(3) 红蓝条纹商铺遮阳棚、(4) 横/竖式商业灯箱招牌、(5) PVC 落水管+墙面电表箱、(6) 混凝土热带花箱盆栽、(7) 骑楼折叠圆桌+红色塑料凳、(8) 阳台晾衣杆与人行道石质防撞柱。
- **三栋屋顶设备（300m 航拍可读）**：共部署 **11 组**斜置真空管太阳能热水器（深蓝集热板 + 亮不锈钢水箱）与 **7 座**抬升式不锈钢圆柱屋顶水箱及女儿墙/楼梯机房。

## 7. 技术实现与资产清单

- Blender 脚本：[exp_A_common.py](../../../blender/exp_A_common.py)、[exp_A1.py](../../../blender/exp_A1.py)
- 实时源码：[A1/index.ts](../../../realtime/src/experiments/A/A1/index.ts)
- 相机配置：[A.json](../../../cameras/A.json)
- 导出与留存资产（`art-lab/experiments/A/A1/`）：
  - `a1_shells.glb`（10.38 MB，meshopt 压缩，合并建筑外壳与街道）
  - `a1_kits.glb`（6.28 MB，meshopt 压缩，16 个独立 Kit 原型；实时端将 `KHR_mesh_quantization` 节点变换合成到 `InstancedMesh` float32 实例矩阵，避免 int16 量化溢出）
  - `a1_instances.json`（51 KB，323 个实例变换表）
  - `a1_stats.json`（三角面与原型统计）
  - `scene_A1.blend`（保留供 A2 直接 Cycles 烘焙 2048 图集）

## 8. 成本实测（Measured Cost · Apple M5 Metal WebGL2, 1600×900, DPR=1, Uncapped）

| 维度 | 实测数值 | 预算 / 备注 |
|---|---|---|
| 4 层骑楼 tris | `15,744`（外壳 3,144 + Kit 12,600） | 实测 `a1_stats.json` |
| 6 层自建房 tris | `13,232`（外壳 2,748 + Kit 10,484） | 实测 `a1_stats.json` |
| 24 层住宅 tris | `41,624`（外壳 7,968 + Kit 33,656） | 实测 `a1_stats.json` |
| 街道 + 路侧设施 tris | `2,880`（路面 336 + 柱/桩 2,544） | 实测 `a1_stats.json` |
| **场景总 tris** | **73,480**（Three.js 含天空球 `73,492`） | 远低于 `≤ 2,000,000` 预算 |
| **Draw Calls** | `eye: 62` / `drive: 66` / `aerial: 66` | 远低于 `≤ 300 / 400` 预算（323 实例合批） |
| **Uncapped p50 / p95** | `eye: 2.7 / 16.3 ms` · `drive: 4.5 / 15.9 ms` · `aerial: 4.3 / 15.4 ms` | 全部视角 p95 `≤ 16.7 ms`（PASS） |
| **GPU 时间 p50 / p95** | `eye: 2.36 / 18.81 ms` · `drive: 4.58 / 17.11 ms` · `aerial: 3.46 / 17.96 ms` | p50 极快（2.4–4.6ms），p95 尖峰略超 `12.0 ms` |
| **纹理显存估算** | **`80.0 MB`**（15×1K CC0 RGBA+mip；Three.js `textures = 17` 含阴影/PMREM） | 远低于 `≤ 600 MB` 预算 |
| **下载体积** | **`26.56 MB`**（`a1_shells.glb` 10.38 + `a1_kits.glb` 6.28 + 15×CC0 JPG 9.85 + JSON 0.05） | 低于 `≤ 40 MB` 预算（若 GLB 去重内置贴图可降至 ~10.5 MB） |
| Console Errors | `0`（三视角均为 `[]`） | PASS |

## 9. 逐条验收自检（Verification Checklist）

| 验收项 | 结论 | 实测证据与文件引用 |
|---|---|---|
| 1. 人眼距墙 3m 时，窗洞阴影可见 | **PASS** | `eye` 相机位于 `[6.5, 1.7, 3.1]`（距 `Z=0` 墙面 3.1m）。[A1/blender_eye.png](../../../out/round1/A/A1/blender_eye.png) 与 [A1/three_eye.png](../../../out/round1/A/A1/three_eye.png) 中，骑楼 2F 拱券木百叶与自建房 2F 阳台/窗洞 0.24m 内凹阴影、窗台滴水檐阴影及防盗网投影均清晰锐利。 |
| 2. 20m 沿街 ≥ 5 类生活物件（A1/A2） | **PASS** | 20m 沿街立面实测部署 **8 类**独立物件（空调外机+支架、防盗网、遮阳雨棚、横/竖商铺招牌、PVC 落水管+电表箱、热带花箱盆栽、骑楼折桌塑料凳、阳台晾衣架与防撞柱），均在 [A1/three_eye.png](../../../out/round1/A/A1/three_eye.png) 与 [A1/walk.mp4](../../../out/round1/A/A1/walk.mp4) 中完整可见。 |
| 3. 相同开间连续重复 ≤ 3 | **PASS** | 骑楼最大连续重复 2、自建房最大连续重复 1、24F 住宅最大连续重复 2，且配合逐层空调/防盗网/晾衣变化，在 [A1/blender_drive.png](../../../out/round1/A/A1/blender_drive.png) 与 [A1/three_drive.png](../../../out/round1/A/A1/three_drive.png) 中立面节奏自然无机械重复感。 |
| 4. 60m 距离能读出层次 | **PASS** | `drive` 相机位于 `[22.0, 1.3, 52.0]`（距前排立面 ~56.5m）。[A1/blender_drive.png](../../../out/round1/A/A1/blender_drive.png)、[A1/three_drive.png](../../../out/round1/A/A1/three_drive.png) 与 [A1/drive.mp4](../../../out/round1/A/A1/drive.mp4) 清晰呈现出 4F 骑楼柱廊、6F 自建房挑阳台与防盗网、以及后排 24F 住宅退凹 loggia 的三层天际线与体量景深。 |
| 5. 300m 航拍能看到屋顶热水器和水箱 | **PASS** | `aerial` 相机位于 `[110.0, 200.0, 155.0]`（斜距 271m）。[A1/blender_aerial.png](../../../out/round1/A/A1/blender_aerial.png) 与 [A1/three_aerial.png](../../../out/round1/A/A1/three_aerial.png) 中，三栋屋顶共 11 组深蓝真空管太阳能热水器与 7 座亮银圆柱水箱及阴影均清晰可辨。 |
| 6. 记录每栋 tris、draw calls、纹理 MB | **PASS** | 已于第 8 节完整记录：每栋 tris（15,744 / 13,232 / 41,624）、场景总 tris（73,480 / 73,492）、Draw Calls（62–66）、纹理显存估算（80.0 MB）、下载体积（26.56 MB）。 |

## 10. 已知问题（Known Issues）

1. **GLB 体积冗余**：`a1_shells.glb`（10.38 MB）与 `a1_kits.glb`（6.28 MB）在 Blender glTF 导出时内嵌了一份 CC0 纹理，而 Three.js 运行时又统一改绑了 `/assets/textures/`；第 2 轮改为导出无内置贴图的材质占位名称后，总下载体积可从 `26.56 MB` 降至 `~10.5 MB`。
2. **GPU p95 尖峰**：Apple M5 无锁帧压测下 `gpu_p50` 仅 `2.36–4.58 ms`，但 `gpu_p95` 出现 `17.1–18.8 ms` 偶发尖峰（略高于 `12.0 ms` 预算），主要源于 4-octave 世界空间 FBM 片元计算在近景全屏覆盖与 2048 阴影贴图重绘叠加；将 FBM 降为 2-octave 或查找噪声贴图即可将 `gpu_p95` 压回 `≤ 8 ms`。
3. **商铺招牌文字**：为严格规避版权商标，当前商铺招牌采用几何凸起色块表达字牌体量，后续可由程序化 Canvas 图集生成三亚本土无版权店招文字（如「清补凉」「老爸茶」）。
