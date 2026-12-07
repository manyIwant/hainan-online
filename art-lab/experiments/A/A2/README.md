# 实验 A2 · 烘焙贴图卡 + Interior Mapping（F2）

> **定位**：实验 A（解放路型热带街段 60×40m）的超低模高密细节方案（Family F2）。建筑轮廓与 A1 完全一致，每栋外壳严格控制在 **≤ 300 tris**，由 A1 高模在 Blender Cycles 实际烘焙出每类型 **2048×2048 `albedo / normal / ORM`** 图集，配合 **8 步视差遮蔽映射（POM）** 与 **3D 射线盒 Interior Mapping** 着色器在极低面数下重建室内进深与浅表凹凸。

---

## 1. 意图（Design Intent）

在开放世界大规模城市场景（如全岛三亚城区）中，如果每栋建筑都采用 A1 级别的 1.3 万–4.1 万面实几何，远中景总面数会迅速逼近预算上限。A2 验证 *Marvel's Spider-Man* 同类思路在 WebGL2 下的工程可行性：
- **极限低模外壳**：每栋建筑（含屋顶太阳能与水箱代理体）压至 **156–236 tris**（总面数较 A1 减少 **52×**）；
- **真实高模烘焙图集**：绝不手绘假贴图——直接加载 A1 的高模场景 `scene_A1.blend`（实例化 Geometry Nodes 全部真实化为高模），在 Blender Cycles GPU 下执行 Selected-to-Active 烘焙，生成每建筑类型一套 2048×2048 `albedo / normal / ORM` 图集；
- **视差 + 室内映射着色器**：用烘焙高度图（打包在 `ORM.a`）驱动 8 步 POM 与日光自阴影表现窗框/空调/防盗网浅表进深；在窗玻璃区域（打包在 `albedo.a`）用 3D Ray-Box Interior Mapping 渲染虚拟房间深度、随机室内陈设/窗帘、暖色室内自发光与玻璃菲涅尔反射。

## 2. 参考与溯源（References & Provenance）

- **骑楼参考（类型参考，非三亚实测）**：`art-lab/refs/photos/qilou_haikou_zhongshan_02.jpg`、`qilou_haikou_zhongshan_07.jpg`、`qilou_haikou_snack_street.jpg`（注：仅作海南骑楼建筑类型参考，非三亚一手实测）。
- **三亚住宅参考**：`art-lab/refs/photos/sanya_bay_phoenix_2013.jpg`、`sanya_river_01.jpg`、`sanya_tram_jiefang.jpg`、`sanya_pedestrian_03.jpg`。
- **技术机理参考**：*Marvel's Spider-Man*（GDC 2019, Interior Mapping 视差室内贴图，参见 `art-lab/docs/REFERENCES.md`），自主实现 WebGL2/Three.js r170 GLSL 与 Blender Shader Node 双端版本。
- **底层高模与街道 CC0 纹理**：烘焙源为本实验自主建模的 `art-lab/experiments/A/A1/scene_A1.blend`；街道复用仓库 CC0 纹理 `assets/textures/asphalt_road/`、`oldtown_tile/`。

## 3. 建模方法（Ultra-Low-Poly Shells ≤ 300 tris / Building）

A2 与 A1 共用同一套坐标与建筑包络（`exp_A_common.py`），每栋建筑实际三角面数均严格 **≤ 300 tris**（实测来自 `art-lab/experiments/A/A2/a2_stats.json`）：
- **4 层骑楼（`Bldg_Qilou_A2`）**：**`200 tris`**（保留 3.45m 实几何骑楼底层柱廊与 7 根简模方柱，2F–4F + 女儿墙立面用 2 tris 贴图卡 + 屋顶低模太阳能/水箱代理）；
- **6 层自建房（`Bldg_SelfBuilt_A2`）**：**`156 tris`**（整幅 20m×20.4m 前立面为 2 tris 贴图卡 + 简模箱体 + 屋顶 3 组太阳能与 2 座八边形水箱代理）；
- **24 层住宅（`Bldg_Tower_A2`）**：**`236 tris`**（双翼 + 中央退凹核心筒三张立面卡纵向平铺 3.83× 映射 23 个标准层，配合世界/UV 房间哈希消除平铺感 + 屋顶 4 组太阳能与 3 座水箱代理）；
- **沿街轻量化生活物件（`Props_Street_A2`，`468 tris`）**：保留 5 类低模沿街实体物件（遮阳棚、横/竖店招、花箱盆栽、骑楼折桌塑料凳、防撞柱+电表箱），叠加立面烘焙出的空调外机、防盗网与落水管，满足 20m 沿街 ≥ 5 类生活物件。

## 4. 材质与烘焙管线（Real 2048 Cycles Bake + POM + Interior Mapping）

- **真实 Blender Cycles 2048×2048 烘焙（`art-lab/blender/exp_A2.py`）**：
  - 打开 `scene_A1.blend` → 插入 `GeometryNodeRealizeInstances` 实化 323 个高模构件 → 针对三类建筑立面分别执行 `DIFFUSE(Color)`、`NORMAL(Tangent)`、`AO(16 samples)`、`ROUGHNESS` 及自定义 `EMIT` 数据通道（Metallic + WindowGlassMask + 相对立面深度 Height）烘焙；
  - 通道打包为每类型 3 张 2048×2048 PNG（保存于 `art-lab/experiments/A/A2/atlases/`）：
    - `{qilou,selfbuilt,tower}_albedo.png`：RGB = 烘焙漫反射反照率，**A = 窗玻璃遮罩**（墙面编码为 `1.0` 不透明、窗玻璃编码为 `0.5`，彻底规避 Cycles 与浏览器 PNG 解码器的零 alpha 预乘发黑问题）；
    - `{qilou,selfbuilt,tower}_normal.png`：RGB = 切线空间高模法线；
    - `{qilou,selfbuilt,tower}_orm.png`：R = 烘焙 AO，G = 粗糙度，B = 金属度，**A = 高模相对深度/高度图**（供 POM 视差使用）。
- **Three.js 着色器（`art-lab/realtime/src/experiments/A/A2/index.ts`）**：
  - `MeshStandardMaterial.onBeforeCompile` 中使用屏幕导数余切标架（`dFdx/dFdy`）将视线与正午太阳光转入切线空间；
  - **8 步 Parallax Occlusion Mapping** 读取 `orm.a` 产生浅表立体位移，并沿太阳方向做 2-tap 高度场自阴影计算，增强 3m 近景下的窗洞凹陷阴影；
  - **3D Ray-Box Interior Mapping** 在 `albedo.a < 0.65` 的窗玻璃像素处向虚拟房间（深宽比 1.35）发射视线，求交背墙/侧墙/地板/天花板，按 `(roomCol, roomRow)` 哈希随机生成暖/冷色调室内墙面、装饰画/书架剪影、侧边窗帘、吸顶灯与约 35% 亮灯房间的暖色自发光，最外层叠加菲涅尔天空反射。
- **Blender 着色器**：`exp_A2.py` 同步构建同构的 Shader Node 视差 + Interior Mapping 节点网络，严格用低模外壳渲染离线对比图。

## 5. 光照（Lighting）

- 统一使用共享三亚正午标准光照（`noon`：`elev=70°`, `az=120°`, AgX/None）：Blender `common.setup_standard_light("noon")`（64 samples + OIDN）与 Three.js `applyStandardLight(scene, renderer, "noon", sceneBounds)`。

## 6. 环境细节

- 实几何沿街低模道具（5 类：遮阳棚、招牌、花箱、折桌塑料凳、防撞柱/电表箱）+ 烘焙立面卡上的高频生活细节（空调外机、不锈钢防盗网、阳台栏杆、晾晒衣物、PVC 落水管、南洋百叶窗）协同构建生活气息；
- 三栋屋顶均保留实几何低模太阳能热水器（蓝板+亮银桶）与不锈钢圆柱水箱，确保航拍轮廓与高光可读。

## 7. 技术实现与资产清单

- Blender 脚本：[exp_A2.py](../../../blender/exp_A2.py)
- 实时源码：[A2/index.ts](../../../realtime/src/experiments/A/A2/index.ts)
- 留存资产（`art-lab/experiments/A/A2/`）：
  - `a2_scene.glb`（**60.3 KB**，meshopt 压缩，含全部低模建筑、街道与道具）
  - `atlases/{qilou,selfbuilt,tower}_{albedo,normal,orm}.png`（9 张真实 Cycles 烘焙 2048×2048 PNG，共 39.39 MB）
  - `a2_stats.json`

## 8. 成本实测（Measured Cost · Apple M5 Metal WebGL2, 1600×900, DPR=1, Uncapped）

| 维度 | 实测数值 | 预算 / 备注 |
|---|---|---|
| 4 层骑楼 tris | **`200`** | 严格 `≤ 300 tris/栋`（PASS） |
| 6 层自建房 tris | **`156`** | 严格 `≤ 300 tris/栋`（PASS） |
| 24 层住宅 tris | **`236`** | 严格 `≤ 300 tris/栋`（PASS） |
| 街道 + 沿街轻量化道具 tris | `336 + 468 = 804` | — |
| **场景总 tris** | **`1,396`**（Three.js 含天空球 `1,408`） | 仅为 A1 面数的 **1.9%** |
| **Draw Calls** | `eye: 24` / `drive: 30` / `aerial: 30` | 远低于 `≤ 300 / 400` 预算 |
| **Uncapped p50 / p95** | `eye: 2.6 / 19.5 ms` · `drive: 3.4 / 12.0 ms` · `aerial: 2.8 / 8.7 ms` | `drive`/`aerial` p95 优秀；`eye` 尖峰略超 `16.7 ms` |
| **GPU 时间 p50 / p95** | `eye: 1.84 / 18.44 ms` · `drive: 3.02 / 11.51 ms` · `aerial: 3.43 / 20.61 ms` | `drive` 达标 `≤ 12.0 ms`；`eye`/`aerial` 存在偶发 p95 尖峰 |
| **纹理显存估算** | **`224.0 MB`**（9×2K RGBA+mip 192 MB + 6×1K 街道 32 MB；`textures = 17`） | 低于 `≤ 600 MB` 预算，但为 A1 的 2.8× |
| **下载体积** | **`44.16 MB`**（GLB 0.059 MB + 9×2K 无损 PNG 39.39 MB + 街道 CC0 4.71 MB） | **超出** `≤ 40 MB` 首载预算（见已知问题 #1） |
| Console Errors | `0`（三视角均为 `[]`） | PASS |

## 9. 逐条验收自检（Verification Checklist）

| 验收项 | 结论 | 实测证据与文件引用 |
|---|---|---|
| 1. 人眼距墙 3m 时，窗洞阴影可见 | **PASS（带近景边界条件）** | [A2/blender_eye.png](../../../out/round1/A/A2/blender_eye.png) 与 [A2/three_eye.png](../../../out/round1/A/A2/three_eye.png) 中，通过烘焙 AO + 切线法线 + 8 步 POM 高度自阴影 + Interior Mapping 虚拟房间深色侧壁，3m 距离下窗洞阴影与深浅层次清晰可读；但极斜掠视角（>65°）下，平卡剪影相比 A1 缺乏真实挑出阳台厚度（详见已知问题）。 |
| 2. 20m 沿街 ≥ 5 类生活物件（A1/A2） | **PASS** | 实几何保留 5 类沿街低模道具（遮阳棚、招牌、花箱、折桌塑料凳、防撞柱/电表箱）+ 烘焙图集呈现空调外机/防盗网/落水管/百叶，详见 [A2/three_eye.png](../../../out/round1/A/A2/three_eye.png) 与 [A2/walk.mp4](../../../out/round1/A/A2/walk.mp4)。 |
| 3. 相同开间连续重复 ≤ 3 | **PASS** | 烘焙自 A1 非重复开间阵列，且 24F 住宅虽纵向平铺 6 层图集，但 Interior Mapping 按 `floor(uv * grid)` 逐层逐间哈希随机室内颜色与亮灯状态，[A2/three_drive.png](../../../out/round1/A/A2/three_drive.png) 中 24 层无机械重复感。 |
| 4. 60m 距离能读出层次 | **PASS** | [A2/blender_drive.png](../../../out/round1/A/A2/blender_drive.png)、[A2/three_drive.png](../../../out/round1/A/A2/three_drive.png) 与 [A2/drive.mp4](../../../out/round1/A/A2/drive.mp4) 在 56m 车行尺度下几乎达到 A1 的视觉信息密度，三栋层次与室内进深甚至比纯反光玻璃更具生活感，而几何仅 1,408 tris。 |
| 5. 300m 航拍能看到屋顶热水器和水箱 | **PASS** | [A2/blender_aerial.png](../../../out/round1/A/A2/blender_aerial.png) 与 [A2/three_aerial.png](../../../out/round1/A/A2/three_aerial.png) 清晰可见三栋屋顶的低模蓝板太阳能热水器与亮银圆柱水箱（且单栋总面数仍全部 ≤ 300 tris）。 |
| 6. 记录每栋 tris、draw calls、纹理 MB | **PASS** | 每栋 `200 / 156 / 236 tris`（均 ≤ 300），总计 `1,396 / 1,408 tris`，Draw Calls `24–30`，纹理显存 `224.0 MB`，下载 `44.16 MB`。 |

## 10. 已知问题（Known Issues）

1. **原始 PNG 图集下载体积超 40 MB 预算**：9 张无损 2048×2048 PNG 合计 `39.39 MB`，叠加街道 CC0 贴图总下载达 `44.16 MB`（超 `≤ 40 MB` 预算 4.16 MB）。第 2 轮工程落地时应采用 **KTX2（BasisU UASTC/ETC1S）或 WebP** 压缩，可将下载降至 `~5–7 MB` 且 GPU 显存由 `224 MB` 降至 `~45 MB`。
2. **近景斜掠角剪影露馅**：在 `eye` 视角（3m 贴墙斜看，[A2/three_eye.png](../../../out/round1/A/A2/three_eye.png)）下，2F 挑阳台与防盗网因被压平到立面卡上，虽然正面有 POM 视差，但贴近墙面斜看时缺少真实 3D 挑板底面剪影；因此 A2 最适合作为**中远景 LOD1/LOD2 与大规模城区背景建筑方案**，而近景步行首排（LOD0）应与 A1 实几何混用。
3. **24F 住宅侧面无烘焙窗卡**：为严格守住 `≤ 300 tris/栋` 并聚焦主立面对比，山墙侧壁当前为纯色灰泥简模；后续可共用一张 512px 侧面窗条带图集补全。
