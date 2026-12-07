# ROUND LOG · 美术实验轮次日志

## Round 0 · 基础设施搭建、参考资料收集与 V1 真实 GPU 基线采集

- **状态**：已完成（PASS）
- **分支**：`art-direction-lab`
- **实测 GPU 字符串**：
  - Three.js WebGL2 (Playwright Chromium Metal): `ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version)`
  - Blender Cycles Metal: `Apple M5 (GPU - 10 cores)`（Blender 5.2.3 LTS, 128 samples, adaptive threshold 0.02, OIDN, AgX / Look=None / Exposure=0.0）
- **核心校准结论**：
  - 在统一 `THREE.AgXToneMapping` 下，将 `art-lab/realtime/src/core/renderer.ts` 全变体统一曝光校准为 `toneMappingExposure = 0.9`，用以补偿 Three.js `AgXToneMapping` 多项式近似与 Blender 5.2 OCIO `AgX (look="None")` 之间约 +13% 线性中灰提升。

### 1. Parity 跨引擎校准结果（`art-lab/out/round0/parity/parity_report.json`）

- 对比文件：
  - Blender Cycles：`art-lab/out/round0/parity/blender_eye.png` / `art-lab/out/round0/parity/blender_angle.png`
  - Three.js r170：`art-lab/out/round0/parity/three_eye.png` / `art-lab/out/round0/parity/three_angle.png`
  - 对比评审板：`art-lab/review/round0/parity_board.png`
- 实测偏差：
  - 地平线 Y 偏差：`0.000%`（Blender `439.5px / 48.833%` vs Three.js `439.5px / 48.833%`）
  - 人体代理包围盒中心 Y 偏差：`0.056%`（`447.0px / 49.667%` vs `446.5px / 49.611%`）
  - 人体代理高度占比偏差：`0.111%`（`264px / 29.333%` vs `265px / 29.444%`）
  - 最大构图偏差：**`0.111%`（< 2.0%，PASS）**
  - 18% 灰球中心采样亮度偏差：sRGB 亮度 `+1.544%`（`0.43904` vs `0.44582`）、线性亮度 **`+3.289%`**（`0.16234` vs `0.16768`，`<= ±8.0%`，PASS）
- Three.js Parity 实时性能：`13 calls`, `26,462 tris`, `p50 = 16.7 ms`, `p95 = 17.5 ms` (eye) / `17.4 ms` (angle), `60.0 fps`（注：1600×900 vsync 60Hz 刷新抖动窗口下 p95 为 17.4–17.5ms）。

### 2. V1 真实 GPU 基线采集结果（`art-lab/review/round0/v1_baseline_board.png`）

采样条件：`1600×900, DPR=1`，每预设采样 `5s`，严格拒绝 SwiftShader。

| 预设 | FPS | p50 (ms) | p95 (ms) | Draw Calls | Triangles | Textures | Geoms |
|---|---|---|---|---:|---:|---:|---:|
| `aerial_overview` | 60.1 | 16.7 | 17.4 | 109 | 580,944 | 115 | 130 |
| `phoenix_sunset` | 60.1 | 16.7 | 17.3 | 66 | 564,416 | 85 | 113 |
| `coastal_road_sunny` | 60.1 | 16.7 | 17.0 | 85 | 605,663 | 115 | 125 |
| `coconut_boardwalk` | 60.2 | 16.7 | 17.2 | 67 | 576,311 | 87 | 119 |
| `jiefang_old_town` | 60.2 | 16.7 | 17.2 | 64 | 643,820 | 90 | 134 |
| `skyline_luhuitou` | 60.1 | 16.7 | 17.1 | 112 | 567,538 | 113 | 134 |

### 3. 参考图集与工程环境备注

- 已通过 Wikimedia Commons API (`iiurlwidth=2000`, `>= 2.2s` 间隔) 下载 18/18 张参考图并完整登记于 `art-lab/refs/photos/PROVENANCE.json`（其中 3 张海口骑楼参考已明确标注「海口骑楼类型参考，非三亚实景」）。
- 已知环境限制：系统未全局安装 `gltf-transform` CLI（`common.py` 中 `export_glb()` 已实现优雅降级并在缺失时输出提示）；宿主机器端口 `4173` 与 `4174` 已被外部进程占用，采集 V1 时通过 `--port 4185` 临时拉起并于结束后关闭。

---

## Round 1 · 五组实验（A–E × 15 方案）交付、独立评审与统一美术方向

- **状态**：已完成（AD Gate H1 定稿，准备进入 Round 2 统一海岸垂直切片）
- **分支**：`art-direction-lab`
- **全量产物盘点（`art-lab/out/round1/INVENTORY.json`）**：
  - `art-lab/out/round1/`：**135 PNG**（Blender Cycles + Three.js r170 + 照片匹配叠加）、**36 MP4**（A–D 各 20s `walk`/`drive` + E 各 10s 四气候 `walk`）、**83 JSON**（80 份实机 GPU 遥测 + 3 份 D 轮廓误差报告），总计 `0` 损坏文件；
  - `art-lab/experiments/`：15 份完整 `README.md`（A1–E3）、29 个 meshopt GLB、36 张资产纹理/图集。
- **正式评审板（`art-lab/review/round1/`）**：
  - 9 张高分辨率评审板：`board_A_facades.png`、`board_B_corridor.png`、`board_C_coast.png`、`board_D_phoenix.png`、`board_D_photomatch.png`、`board_E_lighting.png`、`board_parity_cross_engine.png`、`board_master_15_overview.png`、`board_perf_cost_matrix.png`；
  - 本地浏览器评审入口：`http://127.0.0.1:5190/review.html`（`art-lab/realtime/review.html` + `src/review.ts` + `art-lab/review/round1/manifest.json`），经 Playwright 核验 `0` console errors / `0` broken requests；
  - 评审与方向文档：`art-lab/review/round1/AD_REVIEW_REPORT.md`、`art-lab/review/round1/UNIFIED_ART_DIRECTION.md`、`art-lab/HANDOVER.md`。
- **AD (H1) 核心裁定**：
  - **采纳主干**：**A1**（LOD0 建筑，需改中文招牌/花箱/贴图去重）、**B1**（3D 英雄椰树与路面 Decal，需清零低模方块灌木并加树池）、**C1**（物理吸收海岸，融入视高门控 C2 焦散）、**D1**（凤凰岛实测重建 0.58%W 轮廓精度）、**E1**（物理天空 + 3 级 CSM + RainShelter + 高度自适应水洼反射）；
  - **局部融合**：**A2**（转 KTX2 后作 `55–1100m` LOD1）、**D2**（仅作 `>1.1km` L2–3 天际线 Impostor）、**D3**（仅作 `dusk`/`night` LED UV 槽）、**E3**（仅移植 3 采样程序热带积云穹顶进 E1）、**B3 概念**（保留多树种树荫思路，重写写实植物几何）；
  - **淘汰**：**A3**、**B2**（近景 Overdraw 46.36ms）、**B3 现有几何**（光面卡通绿坨）、**C3**（卡通分带水）、**E2**（离散 HDRI 运行时管线）。
