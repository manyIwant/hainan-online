# HAINAN ONLINE · ROUND 2 性能、功能与稳定性验证报告（R2_PERF_REPORT）

> **验证目标**：首个 `400m × 300m` 三亚湾统一实时城市切片（`sanya_bay_guangming_slice_01`）
> **入口地址**：`art-lab/realtime/city.html`（Three.js `r170` WebGL2 · `AgX @ exposure=0.90` · `1600×900 DPR=1`）
> **验证日期**：2026-12-07
> **云端硬件与渲染后端披露（重要）**：
> - **实际测试后端**：`ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)`（云端无头 Linux CPU 软渲染）
> - **数据诚实声明**：本报告中的 **Draw Calls、Triangles、Geometries、Textures、Texture VRAM、首载网络传输（Transfer MB）、控制台错误、功能/碰撞/分块/内存稳定性** 为硬件无关的精确真实测量值；**Frame p95 (ms) 与 GPU p95 (ms)** 受 CPU SwiftShader 软渲染瓶颈限制，**绝不代表 Apple M5 Metal 实机帧率**。本地 Apple M5 实机签字请运行下文第 6 节的一键复测脚本 `art-lab/tools/verify_r2_local_m5.mjs`。

---

## 一、Gate H2 硬预算对照总览

| 指标项 | Gate H2 硬预算红线 | Round 2 实测结果（Iter 3） | 判定状态 |
|---|---:|---:|---|
| **Street Draw Calls**（`walk_street` / `walk_coast` / `drive_boulevard`） | `≤ 220` | **`101 – 176`** | **PASS**（余量 `44–119` calls） |
| **Aerial Draw Calls**（`aerial_slice` 165m） | `≤ 320` | **`152`** | **PASS**（余量 `168` calls） |
| **Active Triangles**（全 20 视角峰值） | `≤ 1,500,000` | **`637,098 – 1,169,005`** | **PASS**（余量 `331k` tris） |
| **Estimated Texture VRAM**（含 Mipmap 1.33×） | `≤ 350 MB` | **`266.0 MB`** | **PASS**（余量 `84 MB`） |
| **Core Network Transfer**（首屏全量加载） | `≤ 25.0 MB` | **`18.33 MB`** | **PASS**（余量 `6.67 MB`，经 WebP 瘦身由 `24.44 MB` 降低 `25.0%`） |
| **Runtime Console Errors / Failed Requests** | `0 / 0` | **`0 / 0`** | **PASS** |
| **功能/碰撞/连续性/LOD/Soak 稳定性（9/9 项）** | 全部通过 | **`9 / 9 PASS`** | **PASS** |
| **Uncapped Frame p95（Apple M5 1600×900 DPR=1）** | `≤ 16.7 ms`（目标 `≤ 12 ms`） | 云端为 SwiftShader CPU | **待本地 Apple M5 实机验收** |
| **GPU Frame p95（Apple M5 Metal）** | `≤ 12.0 ms` | 云端为 SwiftShader CPU | **待本地 Apple M5 实机验收** |

---

## 二、20 视角全天候实时矩阵遥测（4 相机 × 5 天气）

数据来源：[`art-lab/out/round2/matrix_summary.json`](../../out/round2/matrix_summary.json)（`1600×900 DPR=1`，`transfer=18.33 MB`，`errors=0`，`failed_requests=0`）。

| 相机视角 | 天气 / 时段 | Draw Calls | Triangles | VRAM (MB) | Geoms | Tex | Visible Chunks (`LOD0/LOD1`) | JS Heap (MB) |
|---|---|---:|---:|---:|---:|---:|---|---:|
| `walk_street` (1.7m 光明街) | `noon` | 176 | 1,162,749 | 266.0 | 200 | 52 | 6 (`4 / 2`) | 61.37 |
| `walk_street` (1.7m 光明街) | `overcast` | 176 | 1,162,749 | 266.0 | 200 | 52 | 6 (`4 / 2`) | 69.18 |
| `walk_street` (1.7m 光明街) | `dusk` | 176 | 1,162,749 | 266.0 | 200 | 52 | 6 (`4 / 2`) | 66.70 |
| `walk_street` (1.7m 光明街) | `post_rain` | 176 | 1,162,749 | 266.0 | 200 | 53 | 6 (`4 / 2`) | 68.68 |
| `walk_street` (1.7m 光明街) | `night` | 176 | 1,162,749 | 266.0 | 200 | 53 | 6 (`4 / 2`) | 68.24 |
| `walk_coast` (1.7m 三亚湾与凤凰岛) | `noon` | 101 | 637,098 | 266.0 | 200 | 53 | 1 (`1 / 0`) | 71.78 |
| `walk_coast` (1.7m 三亚湾与凤凰岛) | `overcast` | 101 | 637,098 | 266.0 | 200 | 53 | 1 (`1 / 0`) | 73.00 |
| `walk_coast` (1.7m 三亚湾与凤凰岛) | `dusk` | 101 | 637,098 | 266.0 | 200 | 53 | 1 (`1 / 0`) | 74.83 |
| `walk_coast` (1.7m 三亚湾与凤凰岛) | `post_rain` | 101 | 637,098 | 266.0 | 200 | 53 | 1 (`1 / 0`) | 77.71 |
| `walk_coast` (1.7m 三亚湾与凤凰岛) | `night` | 101 | 637,098 | 266.0 | 200 | 53 | 1 (`1 / 0`) | 80.22 |
| `drive_boulevard` (1.3m 滨海大道) | `noon` | 162 | 1,169,005 | 266.0 | 205 | 54 | 7 (`4 / 3`) | 81.75 |
| `drive_boulevard` (1.3m 滨海大道) | `overcast` | 162 | 1,169,005 | 266.0 | 205 | 54 | 7 (`4 / 3`) | 68.00 |
| `drive_boulevard` (1.3m 滨海大道) | `dusk` | 162 | 1,169,005 | 266.0 | 205 | 54 | 7 (`4 / 3`) | 71.54 |
| `drive_boulevard` (1.3m 滨海大道) | `post_rain` | 162 | 1,169,005 | 266.0 | 205 | 54 | 7 (`4 / 3`) | 75.02 |
| `drive_boulevard` (1.3m 滨海大道) | `night` | 162 | 1,169,005 | 266.0 | 205 | 54 | 7 (`4 / 3`) | 78.96 |
| `aerial_slice` (165m 400×300m 航拍) | `noon` | 152 | 1,055,199 | 266.0 | 207 | 54 | 8 (`3 / 5`) | 81.28 |
| `aerial_slice` (165m 400×300m 航拍) | `overcast` | 152 | 1,055,199 | 266.0 | 207 | 54 | 8 (`3 / 5`) | 67.85 |
| `aerial_slice` (165m 400×300m 航拍) | `dusk` | 152 | 1,055,199 | 266.0 | 207 | 54 | 8 (`3 / 5`) | 70.98 |
| `aerial_slice` (165m 400×300m 航拍) | `post_rain` | 152 | 1,055,199 | 266.0 | 207 | 54 | 8 (`3 / 5`) | 74.22 |
| `aerial_slice` (165m 400×300m 航拍) | `night` | 152 | 1,055,199 | 266.0 | 207 | 54 | 8 (`3 / 5`) | 77.50 |

> **关键渲染性能优化（在 Iter 3 压测中同步定位并修复）**：
> 1. **5 桶 O(1) PMREM 缓存**（[`atmosphere.ts`](../../realtime/src/city/atmosphere.ts)）：消除天气切换及 24h 时间滑块拖动时的同步 `PMREMGenerator.fromScene()` 卡顿，并将 PMREM IBL 球改为解析云层辐照度（保留可见天空穹顶 100% E3 积云细节）。
> 2. **消除 `overcast` 全场景着色器重编译**：保持 3 级 CSM 平行光 `castShadow = true` 恒定（通过 `intensity = 0` 归零直射光），彻底避免切换阴天时触发 Three.js 重编译 50+ 材质着色器。
> 3. **修复 `post_rain` 平面水洼 WebGL2 渲染目标反馈环**：在渲染 `planarRT` 倒影通道期间临时将 `uPlanarTex` 切换为 1×1 哑纹理，消除 WebGL2/Vulkan/Metal 读写同源纹理未定义行为。

---

## 三、首载网络传输构成与 WebP 瘦身成效

| 资源类型 | Iter 2 (MB) | Iter 3 (MB) | 变化说明 |
|---|---:|---:|---|
| `.jpg`（只读共享 Poly Haven CC0 PBR） | 12.994 | **12.994** | 只读引用 `assets/textures/`（未改动正式目录；Round 3 规划转 KTX2） |
| `.png`（R2 图集 + 复用 B/D2 纹理） | 7.582 | **0.000** | 全部 23 张运行期 PNG 转为高质量 WebP（原 PNG 完整保留供 Blender 使用） |
| `.webp`（R2 与共享 WebP 衍生纹理） | 0.072 | **1.521** | 单项直省 **`6.13 MB`** |
| `.js` / `.ts` / `.mjs` / `.html`（Vite 开发态模块） | 2.00 | **2.004** | 生产构建 `npm run build` 压缩后 `city` + `perf` + `meshopt` gzip 合计仅 `~202 KB` |
| `.glb`（21 个 R2 Meshopt + 椰树 + 凤凰岛 D1/D3） | 0.89 | **0.903** | 包含升级后的 7 材质三厢轿车 `r2_sedan.glb`（20.6 KB） |
| `.json`（Manifest + DEM/SDF + 8 Chunks + 相机） | 0.781 | **0.781** | 全部空间数据与碰撞体合计 `< 0.8 MB` |
| **合计首载传输** | `24.44 MB` | **`18.33 MB`** | **较 `25.0 MB` 红线具备 `6.67 MB` 余量（降幅 `25.0%`）** |

---

## 四、功能、碰撞、地形连续性、LOD 与 60 秒稳定性压测（9/9 PASS）

数据来源：[`art-lab/out/round2/functional_and_soak_report.json`](../../out/round2/functional_and_soak_report.json)。

| 测试项 | 结果 | 关键实测详情 |
|---|---:|---|
| `1. zero_console_errors` | **PASS** | `0` JS / WebGL 控制台错误 |
| `2. zero_failed_requests` | **PASS** | `0` HTTP 4xx/5xx 或网络加载失败 |
| `3. download_under_25mb` | **PASS** | `18.33 MB ≤ 25.0 MB` |
| `4. navigation_modes` | **PASS** | `walk` / `drive` / `free` / `aerial` 4 种交互模式切换与状态同步全部正常 |
| `5. building_collision` | **PASS** | 步行直撞核心建筑 `osm_w548374408`（`min_x=264.98`），触发碰撞并精准止步于 `x=264.43`（`0.55m` 胶囊半径，`penetrated=false`） |
| `6. ground_height_continuity` | **PASS** | 从光明街 `(200,-446)` → 三亚湾路 `(0,-418)` → 椰林带 `(-22,-412)` → 沙滩 `(-38,-408)` 海拔单调平滑递减 `2.00m → 1.98m → 1.24m`，海岸 SDF 连续变化 `251.3m → 15.3m` |
| `7. weather_and_24h_sweep` | **PASS** | 5 种天气与 `5.5h / 7.0h / 12.0h / 17.5h / 18.4h / 21.0h` 连续太阳轨迹切换零错误 |
| `8. chunk_lod_switching` | **PASS** | 街景近距 `visible=6 (LOD0:4, LOD1:2, CULLED:2)`；远距航拍自动切换 `LOD1 ≥ 4` |
| `9. soak_60s_stable` | **PASS** | 连续路径漫游 + 5 天气轮换实测持续 `154.0s`（覆盖 ≥60s 目标窗口）：`geometries = [212, 212]`（零几何泄漏）、`textures = [58, 58]`（零纹理泄漏）、JS Heap `62.12 → 67.02 MB` 稳定收敛、压测后 `console_errors = 0` |

---

## 五、管线泛化验证（Slice 02 异地一键重建）

使用 [`art-lab/pipeline/validate_slice_generalization.py`](../../pipeline/validate_slice_generalization.py) 对完全不重叠的相邻街区 **Slice 02（解放路 · 红旗街 · 跃进街 · 胜利路）** 执行同源 GIS 管线提取，输出 [`art-lab/review/round2/slice02_generalization_check.json`](slice02_generalization_check.json)：
- 提取核心建筑：`75` 栋，道路：`8` 条，空间分块：`4` 个 Chunk，`generalization_pass: true`。
- 完整三亚全域扩张规划见 [`art-lab/review/round2/EXPANSION_PLAN_SANYA.md`](EXPANSION_PLAN_SANYA.md)。

---

## 六、本地 Apple M5 实机 Gate H2 最终签字指令

待回到本地 Apple M5 机器后，执行以下命令即可复测全部 20 视角 Uncapped 帧率与真实 Metal GPU `p95`，并生成实机签字报告：

```bash
# 1. 拉取最新云端成果与 LFS 资产
git fetch origin art-direction-lab
git checkout art-direction-lab
git pull origin art-direction-lab
git lfs pull

# 2. 启动实时服务（或使用生产构建 preview）
cd art-lab/realtime
npm install
npx vite --host 127.0.0.1 --port 5190 --strictPort

# 3. 另开终端运行 Apple M5 实机自动验收脚本（1600x900 DPR=1 Uncapped）
node art-lab/tools/verify_r2_local_m5.mjs
# 预期输出：art-lab/out/round2/local_m5_signoff.json
# 签字红线：frame_ms_p95 <= 16.7ms，gpu_ms_p95 <= 12.0ms，draw_calls <= 220/320，tris <= 1.5M，vram <= 350MB，transfer <= 25MB
```
