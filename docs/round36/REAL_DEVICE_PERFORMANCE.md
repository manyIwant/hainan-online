# HAINAN ONLINE · ROUND 3.6 — 性能与真机硬件验收状态报告（REAL DEVICE PERFORMANCE）

- **独立维度评分（技术工程与性能）**：**`71.0 / 100`**（*四大维度完全独立计分，且因 Apple M5 真机实测缺失，本维度设有明确真机签字阻塞项*）
- **物理 Apple M5 硬件验证状态**：**`UNVERIFIED / PENDING`（未在真实 Apple Silicon GPU 上实测）**
- **云端执行环境声明**：本轮审计运行于无独立 GPU 的 Linux 云端虚拟机（Chromium + SwiftShader CPU 软件 WebGL2）。**本报告严守底线：绝不将 SwiftShader CPU 帧率冒充 Apple M5 GPU 性能，亦不臆造或推算任何真机 FPS 数字。**
- **可复现 Apple Silicon 实机压测脚本**：[`asset-pipeline/validation/benchmark_apple_silicon_r36.mjs`](../../asset-pipeline/validation/benchmark_apple_silicon_r36.mjs)（内置 WebGL Renderer 检测，若检测到 SwiftShader 会直接拒绝出具真机结论）。

---

## 一、云端结构性渲染负载审计（硬件无关的真实瓶颈）

虽然 SwiftShader 无法测量真实 GPU 帧率，但 **DrawCalls、三角面数、纹理显存（VRAM）、质量分级有效性、JS Heap 与内存稳定性**属于完全确定的引擎结构指标。独立实测暴露出**两项 Round 3.5 未充分披露的严重渲染结构问题**：

### 1. 严重缺陷 `AUTH-PERF-001`：多区域地面视角 DrawCalls 飙升至 `1,190–1,513`（超预算 2.3×）
Round 3.5 报告仅在精心挑选的少数核心视角测得 `400–550` DrawCalls 并宣称满足 `≤ 650` 预算；但本轮全城 24 点空间网格审计（[`world_and_ux_report.json`](../../art-lab/review/round36/random-world-sampling/world_and_ux_report.json)）揭示了剧烈的视角热点尖峰：

| 采样热点 | 位置描述 | DrawCalls | 三角面数 | 预估纹理 VRAM | 超出 650 DrawCall 预算幅度 |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **S19** | 极东边缘向西回望全城 | **1,513** | **1,639,584** | 322.47 MB | **+132.8%（2.33×）** |
| **S23** | 东南角边缘回望 | **1,486** | 1,275,472 | 322.47 MB | **+128.6%（2.29×）** |
| **S11** | 核心东南高层区 | **1,418** | 1,545,752 | 322.47 MB | **+118.2%（2.18×）** |
| **S07** | 光明街 × 胜利路交叉口 | **1,318** | 1,247,130 | 322.47 MB | **+102.8%（2.03×）** |
| **S13** | 极北海滩向内陆望 | **1,237** | 1,490,596 | 322.47 MB | **+90.3%（1.90×）** |
| **S08** | 三亚湾路中段 | **1,190** | 1,481,371 | 322.47 MB | **+83.1%（1.83×）** |
| **全城 24 点汇总** | 最小 / 中位数 / 最大 | **`43` / `399` / `1,513`** | `152,585` – `1,639,584` | 恒定 `322.47 MB` | **6/24 点（25%）突破 1,150 DC！** |

**根因分析**：
1. 缺乏视锥外大尺度分块遮挡剔除（Occlusion Culling）与合批实例化（InstancedMesh / BatchedMesh），当相机从外围或路口望向核心区时，所有核心区散装资产 + 建筑挂件 + 植被 + 多段街道一次性落入视锥，导致 DrawCalls 暴涨至 `1,500+`、三角面突破 `163 万`。
2. 4 个 G4 室内及其全部货架/家具网格在室外远望时未做有效剔除，持续占用渲染批次。

### 2. 严重缺陷 `AUTH-PERF-002`：三档画质分级（Cinematic / Balanced / Performance）几乎沦为“纸面开关”
在同一固定英雄视角（光明街椰风便利店前 `[178, 4.3, -445]`）逐一实测三档画质分级（[`quality_tiers_and_lighting_report.json`](../../art-lab/review/round36/performance/quality_tiers_and_lighting_report.json)）：

| 画质分级 | DrawCalls | 三角面数 | 预估纹理 VRAM | 相对 Cinematic 降幅 | 视觉截图证据 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Cinematic（高画质）** | `842` | `1,096,903` | `322.47 MB` | 基准 | [`tier_cinematic.png`](../../art-lab/review/round36/performance/tier_cinematic.png) |
| **Balanced（均衡默认）** | `841` | `1,096,835` | `322.47 MB` | DC `-0.1%` / Tris `-0.01%` / VRAM `0%` | [`tier_balanced.png`](../../art-lab/review/round36/performance/tier_balanced.png) |
| **Performance（性能流畅）** | **`840`** | **`1,096,395`** | **`322.47 MB`** | **DC `-0.2%` / Tris `-0.05%` / VRAM `0%`** | [`tier_performance.png`](../../art-lab/review/round36/performance/tier_performance.png) |

**审计结论**：切换到最低的 `Performance` 档位后，**DrawCalls 仅减少 2 次（842 → 840）、三角面仅减少 508 个、纹理显存 0 MB 下降**，视觉画面也几乎无差异。这意味着 `Performance` 档位并未真正触发 LOD 降级、远景裁剪或阴影/反射关闭，在低配核显或高分屏设备上无法起到实质保帧作用。

---

## 二、技术工程与性能独立评分明细（`71.0 / 100`）

| 子维度 | 满分 | 独立得分 | 依据 |
| :--- | :---: | :---: | :--- |
| **工程构建、零报错稳定性与资源管线** | 25 | **21.5** | Vite 生产构建干净；全流程盲审/24 点/离线/视频测试 `0` 条 JS/WebGL 控制台报错；Meshopt 压缩与 SHA-256 校验机制清晰。扣分：漏收 16 个 LOD1 至 Manifest、旧版 R1/R2/R3/R3.5 四代 99 个 GLB 混装未清理。 |
| **Project Local World 离线与缓存架构** | 25 | **17.0** | 10.91 MB 真实首载、0 外链请求、二次访问后断网 2.75s 启动并完整游玩均属实。扣分：`AUTH-LW-001`（首次访问零刷新立即断网 9 个 JS 404 崩溃）与 `AUTH-LW-002`（双缓存 21.22 MB = 2.1× 冗余）。 |
| **实时渲染结构效率（DC / Tris / 分级）** | 25 | **13.5** | 内存控制（JS Heap 77.6 MB）尚可。严重扣分：`AUTH-PERF-001`（25% 视角 DrawCalls 飙升至 1,190–1,513）与 `AUTH-PERF-002`（三档画质几乎无减负）。 |
| **真实硬件性能验证完备度（Apple M5）** | 25 | **19.0 / 待签字（实测项暂按流程工具完备度记分，硬件通过率 = 0%）** | 已具备自动化性能采样接口与本轮新增的实机脚本，但 **Apple M5 真实 60fps / 1% Low / 30 分钟长跑热稳态签字仍未完成**，不得在总评中宣告硬件验收通过。 |
| **合计（Technical & Performance 独立分）** | **100** | **71.0** | **工程底座优秀、稳定性高，但渲染批次管理、画质分级实效、首次离线预缓存与真机压测仍存在硬缺口。** |

---

## 三、Apple M5 真机实测执行清单（开箱即用命令）

请在真实 **Apple M5（macOS Chrome / Safari）** 设备上拉取本分支后执行以下命令，自动输出真实硬件 1% Low / P50 / P95 / P99、三档画质、路口/多室内/俯瞰热点及 5/15/30 分钟长跑报告（拒绝 SwiftShader）：

```bash
# 1. 启动生产静态预览
cd art-lab/realtime && npx vite preview --host 127.0.0.1 --port 5199 --strictPort &

# 2. 运行 Round 3.6 Apple Silicon 真机基准测试（默认含 5 分钟短跑；加 --soak-min=30 跑完整 30 分钟热稳态）
node asset-pipeline/validation/benchmark_apple_silicon_r36.mjs --url http://127.0.0.1:5199/living.html --soak-min=5
```

输出结果将自动保存至 `art-lab/review/round36/performance/apple_silicon_real_device_report.json`，待真机运行签字后方可解除 `UNVERIFIED / PENDING` 阻塞标记。
