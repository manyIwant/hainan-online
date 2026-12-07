# 实验 E · 变体 E1：物理天空 + 三级 CSM + RainShelter 与平面水洼反射（Physical Sky Reference / F1）

> **定位**：实验 E（三亚全天候多时段与天气光照）的物理参考基线（Family F1）。基于共享复合替身场景（骑楼街道 + 8 株 3D 椰树 + 沙滩海水 + 4 颗标准校准球 + 1.75m 人体代理），在统一 `AgXToneMapping`（`exposure = 0.90`、零后处理 LUT）下对比 **正午 `noon` / 黄昏 `dusk` / 阴天 `overcast` / 雨后 `post_rain`** 四种条件；实装 **3 级联阴影（CSM）**、**太阳 Mie 散射高度雾**、**俯视 RainShelter 屋檐干湿高度图** 与 **高度自适应半分辨率平面水洼反射**。
>
> **跨轮次说明**：第 1 轮采用独立复合替身场景（`art-lab/realtime/src/experiments/E/sharedScene.ts` 与 `art-lab/blender/exp_E1.py` 同源对齐）以实现 100% 公平光照横向对照；第 2 轮集成阶段将替换为第 1 轮胜出的城市建筑、植被与海岸资产。

---

## 1. 意图（Intent）

- 建立不受美术风格或外部 HDRI 曝光漂移影响的**物理可信全天候光照基准**：
  1. `noon`（70° 太阳高度角 / 120° 方位角）：北纬 18° 热带正午锐利阴影与高能直射日光，Blender `MULTIPLE_SCATTERING` vs Three.js `Preetham Sky` + PMREM；
  2. `dusk`（3° 低太阳高度角 / 295° 方位角）：西南海面落日斜射暖金霞光 + 冷蓝天光填充 + 前向 Mie 太阳散射海雾；
  3. `overcast`（无直射太阳）：严格按 CIE 标准阴天亮度分布 $L(\alpha) = L_z (1 + 2\sin\alpha)/3$ + 接触 AO 锚定地面，消除“漂浮无影感”；
  4. `post_rain`（35° 放晴斜阳 + 250° 方位角）：通过顶部正交渲染的 **RainShelter Heightmap（256×256 覆盖 64×64m）** 精确区分“骑楼廊道干燥（`x > 6.2`）”与“室外湿润多孔暗化沥青及路边水洼（`x < 6.2`）”，在低视高（步行/驾驶）下开启半分辨率 `800×450 HalfFloat` 平面水洼反射，高空航拍（`y > 18m`）平滑淡出为零开销。

---

## 2. 参考与溯源（References & Provenance）

- **光照基准配置**：`art-lab/cameras/lighting_standard.json`（定义 4 条件太阳角度、线性光色与 Blender/Three 参数对应关系）；
- **复合替身场景**：`art-lab/realtime/src/experiments/E/sharedScene.ts`（全程序化纹理约 `38.7 MB` VRAM，零外部网络请求）与 `art-lab/blender/exp_E1.py`（Blender 5.2.3 LTS Cycles Metal, 64 samples + OIDN + AgX/None）；
- **参考实景照**：`art-lab/refs/photos/coconut_dream_corridor.jpg`（阴天散射与海天低反差）、`sanya_bay_02.jpg`（正午椰林街道与盲道尺度）、`qilou_haikou_zhongshan_02.jpg`（骑楼遮雨廊道纵深）。

---

## 3. 光照、大气与雨后遮蔽实现（Architecture）

- **天空与环境光（`art-lab/realtime/src/experiments/E/E1/index.ts`）**：
  - `noon` / `dusk` / `post_rain` 使用 Three.js `Sky`（Preetham）+ 地面半球反射片实时烘培 `PMREMGenerator`；
  - `overcast` 使用自定义 CIE Overcast Shader 穹顶并同步烘培 PMREM，关闭全部直射太阳。
- **3 级联阴影（`CSM`）**：`cascades = 3`, `maxFar = 175m`, `shadowMapSize = 2048`, `mode = "practical"`，确保 `1.7m` 人眼近景柱脚与 `92m` 航拍高楼投影均无块状锯齿。
- **RainShelter 干湿遮蔽 + 平面水洼反射**：
  - 初始化渲染一次正交俯视 `shelterRT`（256×256），片元着色器比较世界高度与遮挡屋顶高度；
  - 骑楼廊道内部保持干爽高粗糙度，室外沥青多孔暗化并呈现积水凹坑，`post_rain_eye` 中可见清晰的 4 颗校准球与骑楼倒影，与 Blender Cycles 路径追踪参考图 `blender_post_rain_eye.png` 高度一致。
- **物理高度雾（`HeightFog`）**：指数高度衰减叠加前向 Mie 太阳散射，在 `dusk_aerial` 中自然拉开冷青背光与暖橙逆光雾效层次。

---

## 4. 实机性能与资源成本（Real-GPU Telemetry）

硬件采集环境：`ANGLE (Apple, ANGLE Metal Renderer: Apple M5, Unspecified Version)`，`1600×900`，`DPR = 1`，Uncapped（关闭 VSync），`0` 控制台报错。

| 条件 / 视角 | FPS | Uncapped p50 (ms) | Uncapped p95 (ms) | GPU p50 (ms) | GPU p95 (ms) | Draw Calls | Triangles | Textures |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `noon` · `eye` | 316.1 | 3.4 | **5.9** | 2.94 | **5.33** | 40 | 49,658 | 19 |
| `noon` · `drive` | 309.5 | 2.9 | **7.5** | 2.69 | **5.84** | 40 | 49,658 | 19 |
| `noon` · `aerial` | 309.2 | 2.6 | **8.3** | 2.21 | **8.12** | 40 | 49,658 | 19 |
| `dusk` · `eye` | 294.6 | 3.3 | **7.4** | 2.60 | **7.28** | 40 | 49,658 | 19 |
| `dusk` · `drive` | 170.2 | 5.4 | **13.4** | 6.84 | **10.18** | 40 | 49,658 | 19 |
| `dusk` · `aerial` | 124.2 | 7.3 | **16.2** | 9.85 | 14.30 | 40 | 49,658 | 19 |
| `overcast` · `eye` | 162.8 | 5.0 | **13.7** | 5.58 | **11.63** | 40 | 50,862 | 16 |
| `overcast` · `drive` | 165.3 | 5.3 | **14.2** | 5.59 | **11.68** | 40 | 50,862 | 16 |
| `overcast` · `aerial` | 309.7 | 2.9 | **7.8** | 2.02 | **5.11** | 40 | 50,862 | 16 |
| `post_rain` · `eye` | 263.8 | 3.7 | **5.2** | 2.10 | **3.84** | 40 | 49,658 | 20 |
| `post_rain` · `drive` | 195.6 | 3.9 | **10.4** | 2.99 | **11.59** | 40 | 49,658 | 20 |
| `post_rain` · `aerial` | 345.2 | 3.0 | **5.6** | 2.55 | **3.85** | 40 | 49,658 | 19 |

- **资源预算**：
  - **Triangles**：`49,658–50,862`（远低于 `2.0M` 上限，**PASS**）；
  - **Draw Calls**：恒定 `40`（远低于 `300/400` 上限，**PASS**）；
  - **Uncapped p95**：全部 12 视角 `5.2–16.2 ms ≤ 16.7 ms`（**PASS**）；
  - **GPU p95**：11/12 视角 `3.84–11.68 ms ≤ 12.0 ms`，仅 `dusk_aerial` 为 `14.30 ms`（3 级 CSM 全场景绘制 + 高度雾）；
  - **纹理显存估算**：**`~58.7 MB`**（程序化场景贴图 `38.7 MB` + PMREM `4.0 MB` + 3×2048² CSM 估算 `~12 MB` + `planarRT 800×450 HalfFloat` `~3.8 MB` + `shelterRT` `0.25 MB`）≤ `600 MB`（**PASS**）；
  - **首屏下载体积**：**`~0.50 MB`**（无外部 HDRI 与外部贴图，全部运行时程序化生成 + 轻量 JSON）≤ `40 MB`（**PASS**）。

---

## 5. 逐条验收（Acceptance Verification）

| 验收项 | 目标标准 | 实测表现 | 证据文件 | 结论 |
|---|---|---|---|---|
| 统一色调映射与曝光 | 全条件统一 `AgX @ 0.90`，零后处理 LUT | 12 张实时图与 8 张 Blender 图保持一致的 18% 灰球/85% 白球亮度标定 | `art-lab/out/round1/E/E1/three_{noon,dusk,overcast,post_rain}_eye.png`、`blender_*_eye.png` | **PASS** |
| 四条件核心氛围区分 | `noon` 强光锐影 / `dusk` 3° 暖金霞光 / `overcast` 无直射柔影 / `post_rain` 清透积水 | 4 种气候光学响应明确且自然，无高饱和滤镜失真 | `art-lab/out/round1/E/E1/three_*_eye.png`、`three_*_aerial.png` | **PASS** |
| 骑楼雨遮蔽干湿对比 | 廊道内干爽粗糙，室外湿润反光+水洼倒影 | `three_post_rain_eye.png` 与 `blender_post_rain_eye.png` 清晰呈现 `x=6.2m` 檐口干湿边界与真实倒影 | `art-lab/out/round1/E/E1/three_post_rain_eye.png`、`blender_post_rain_eye.png` | **PASS** |
| 校准球与多尺度阴影连续性 | `eye`/`drive` 清晰可见 4 球；`92m` 航拍无阴影锯齿 | 4 颗校准球及 1.75m 人体代理完整可见，CSM 3 级联覆盖 `92m` 航拍建筑阴影边缘锐利 | `art-lab/out/round1/E/E1/three_dusk_aerial.png`、`three_noon_drive.png` | **PASS** |
| 10s 动态漫步验证 | 4 条件各 10s `1600×900` 流畅 `walk` 录像 | 4 段 `h264 1600×900` 10s 视频已录制并经 `ffprobe` 校验通过 | `art-lab/out/round1/E/E1/walk_{noon,dusk,overcast,post_rain}.mp4` | **PASS** |

---

## 6. 已知问题（Known Issues）

1. **晴天与阴天天空缺乏云层层次**：E1 采用纯物理 Preetham 天空与单调灰白 CIE Overcast，在 `noon`、`post_rain` 与 `overcast` 中天空略显“无云真空感”，缺乏北纬 18° 热带信风积云与季风层积云的实景辨识度（第 2 轮需融合 E3 的低开销程序化热带积云层）；
2. **`dusk_aerial` GPU p95 略超 12ms 红线**：实测 `14.30 ms`（因 3 级联 2048² CSM 与远景建筑全覆盖），可通过第 2 轮将 Cascade 2/3 降为 `1024²` 并开启静态阴影剔除压回 `≤ 10 ms`；
3. **阴天骑楼深处略暗**：`overcast` 完全依赖静态接触 AO 与无太阳 PMREM，骑楼最内侧墙面缺少一层极柔和的暖色地面反弹光。
