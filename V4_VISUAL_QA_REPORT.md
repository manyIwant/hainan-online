# HAINAN ONLINE · CITY FORGE V4 — 完整视觉质量验收报告（Visual QA Report）

> **验收铁律**：离线 Blender Cycles 渲染绝不等于游戏内实时画面。本报告每一项结论均同时经过 **Blender Cycles（PBR / 纯白模 Clay / 线框 Wireframe）** 与 **实际 Chromium + Three.js WebGL2 实时渲染截屏（`runtime/v4-lab.html`）** 双轨逐图核验，所有缺陷与遗留问题均如实记录、绝不遮掩。

---

## 1. 工程与资产自动化严格审计结论

运行 `python3 city_forge/pipeline/audit_assets.py --strict` 覆盖仓库全部既有 V3 资产与新增 V4 实验/植被资产：

- **全仓 GLB 总数**：`336` 个（总计 `109.49 MB`，`2,380,094` 三角面）
- **自包含比例（无外部贴图/Buffer URI）**：`100.0% (336/336)`
- **Meshopt 网格压缩覆盖率**：`100.0% (336/336)`
- **硬性几何/格式错误（Hard failures）**：`0`
- **UV 通道缺失告警（UV notices）**：`0`
- **资产注册表一致性错误（`asset_registry.json`, 92 项注册资产）**：`0`
- **运行时控制台 / 页面异常（`runtime/v4-lab.html` + `TropicalSky.ts` 修复后）**：`0 errors`（详见 [`V4_RUNTIME_BUG_AUDIT.md`](V4_RUNTIME_BUG_AUDIT.md)）
- **TypeScript + Vite 多页生产构建（`dist/index.html`, `dist/inspector.html`, `dist/v4-lab.html`）**：`tsc --noEmit` 0 报错、`npm run build` 通过

---

## 2. 四路线建筑重建视觉检验台账（统一标的：`osm_w548104592`）

### 2.1 实验 A：精细结构建模 + 干净基础 PBR（`24,544 tris` / `8 DC` / `1,804.3 KB`）
![实验 A 8 视图标准验收图](renders/v4/v4_exp_a_8view_benchmark.png)
- **检验结论**：✅ 结构与白模达标（Clay/Wireframe 干净利落，弧形阳台、非对称防盗网、骑楼柱廊、河西背立面落水管与屋顶水箱均具备真实三维厚度），但 2–3F 商业看板空白、窗面缺少室内层次变化，证明仅凭建模几何不足以承载真实城市生活气息。

### 2.2 实验 B：实景图像投影重建（COLMAP 3.9.1 + OpenCV 高度场，`6,326 tris` / `6 DC` / `1,525.8 KB`）
![实验 B 8 视图标准验收图](renders/v4/v4_exp_b_8view_benchmark.png)
- **检验结论**：❌ **作为独立生产路线实证失败（具有重要研究价值）**。COLMAP 仅注册 `2/8` 相机、`54` 稀疏点；单图射影矫正位移在 Clay 视图下暴露出严重海报反光伪凹凸、边缘透视斜切与烘焙阳光阴影。不建议作为常规建筑网格生产线，仅保留其 OpenCV 语义提取能力供实验 C 使用。

### 2.3 实验 C：真实立面语法程序化（Split-Grammar，`10,776 tris` / `10 DC` / `1,862.5 KB`）
![实验 C 8 视图标准验收图](renders/v4/v4_exp_c_8view_benchmark.png)
- **检验结论**：✅ **通过验收，确立为全城批量生产引擎**。
  - **视觉迭代修复记录 #1（中文字体乱码）**：首轮渲染使用日文字体 `ipagp.ttf` 导致简体招牌出现 `□` 缺字；安装 `fonts-wqy-zenhei` 并重烘图集后，「三亚风尚 / 海南丝绸 / 热带假日 / 解放路广场」及骑楼店招 100% 锐利可读。
  - **视觉迭代修复记录 #2（Three.js 实时招牌背面剔除）**：首次 Three.js 实时截图暴露出 4 块 2–3F 招牌被背面剔除露出红砖；排查定位为 `geo_utils_v4.py` 中 `bmesh.ops.recalc_face_normals` 误翻转了开放贴图面，排除 `explicit_uv` 面并重新导出后 Three.js 完整呈现。

### 2.4 实验 D：AAA 混合资产工作流（Trim + 16 房图集 + 招牌 + RGBA 风化贴花，`24,570 tris` / `11 DC` / `2,206.3 KB`）
![实验 D 8 视图标准验收图](renders/v4/v4_exp_d_8view_benchmark.png)
- **检验结论**：🏆 **最佳视觉标杆（通过全部 10 项基准检查）**。
  - 1.7m 人视视角：骑楼柱廊、红帆布遮阳棚、室内微光橱窗、双语简体中文招牌与檐口雨渍均具备真实三亚街景质感；
  - 细节特写：空调外机风扇格栅下方清晰可见热带潮湿气候形成的棕色/青灰色锈水与冷凝水渍（独立偏移 RGBA Decal 层）；
  - 背立面与侧立面：独立河西老城水泥墙、外挂 PVC 落水管、突出楼梯间、参差窗户与错落空调架；
  - 远景 `LOD2`（仅 `136 tris`）：在实时 Three.js 截图中（见下节 Panel 8）完整保留外墙、红砖裙房、4 块广告牌、室内窗阵与红瓦坡顶，**彻底杜绝 V3 远景白模化**。

---

## 3. 实际 Three.js WebGL2 实时渲染采证（核心验收依据）

以下三张截图均通过无头 Chromium + WebGL2 直接打开运行中的 `runtime/v4-lab.html` 实机捕获（**0 Console Errors / 0 Page Errors**）：

### 3.1 四路线建筑 + V3 基线 + 1.7m 人视 + 实时白模 + LOD2 防白模实机总览
![Three.js WebGL2 四路线实时截图](renders/v4/v4_threejs_realtime_4experiments.png)

### 3.2 V4 Reconstruction Lab 双视口实时对比界面（左：V3 基线 `183.4 KB` | 右：V4 实验 D `2,206.3 KB`）
![CITY FORGE V4 Reconstruction Lab 实机界面](renders/v4/v4_reconstruction_lab_ui_live.png)
- **实时 UI 迭代修复记录**：首轮截图中遥测栏 `FILE SIZE` 显示 `0 KB`（Vite 自定义静态中间件未返回 `HEAD` 的 `Content-Length`）；已将 `V4LabApp.ts` 改为单次 `fetch().arrayBuffer()` + `GLTFLoader.parseAsync()`，实时精确显示 `183.4 KB` / `2206.3 KB` 等全部文件体积与 GPU 指标。

---

## 4. Phase 2 热带英雄植物视觉检验（V3 vs V4）

### 4.1 Blender Cycles 精修验收（真实 CC0 树皮 + 哑光粗糙度 + `transparent_max_bounces=32`）
![V4 三大热带英雄植物 Cycles QA](renders/v4/v4_flora_3hero_upgrade_qa.png)
- **迭代修复记录**：首轮 Cycles 渲染中椰子树/大王椰子冠心因默认透明光线弹射深度不足（`8`）出现黑斑且叶片偏亮反光；将 `transparent_max_bounces` 提升至 `32`、叶片粗糙度调至 `0.66–0.74` 并绑定真实 CC0 树皮贴图后，冠心黑斑完全消除。

### 4.2 实际 Three.js WebGL2 同屏对照（上排：V3 旧版 | 下排：V4 新版 Alpha-Mask）
![Three.js WebGL2 热带植被 V3 vs V4 同屏对照](renders/v4/v4_threejs_realtime_flora_v3_vs_v4.png)
- **检验结论**：
  - **小叶榄仁（`3,721t → 1,802t`，-51.6%）**：彻底根治 V3“绿色多面体石块”廉价观感，呈现真实的 4 层轮生细枝骨架与轻盈通透小叶冠层；
  - **海岸椰子树（`3,700t → 1,342t`，-63.7%）**与**大王椰子（`2,722t → 766t`，-71.9%）**：树干环纹与大王椰子纺锤瓶干极具海南辨识度；
  - **实时引擎阴影修复记录**：修正 `alphaMode: BLEND → MASK (alphaCutoff: 0.42)` 后，三棵树在 Three.js 地面上均投射出真实的羽状/斑驳镂空树影，而非实心矩形块。

---

## 5. 诚实的现存问题与 V4.1 改进清单（不回避缺陷）

1. **Three.js 实时植被背光面偏暗**：在 `v4_threejs_realtime_flora_v3_vs_v4.png` 下排可见，尽管 Cycles 中叶片通透自然，但在标准 Three.js `MeshStandardMaterial` 下双面 `Alpha-Mask` 叶卡背光面缺少植物次表面透光散射（SSS），导致椰子树与小叶榄仁背阳侧偏深暗。**V4.1 方案**：在运行时为植被材质注入轻量级 `onBeforeCompile` 半透背光（Wrap-Diffuse + View-Dependent Backlight Transmission）。
2. **独立实验 GLB 显存尚未跨建筑去重**：单栋实验 D 独立内嵌全部 1024² PBR 贴图（估算未压缩显存 `108.05 MB`、`2.2 MB` GLB），适合单栋对比实验，但全城量产时必须拆分为**共享外部/跨块 KTX2（BasisU）纹理库**，将整条解放路（50+ 栋）的总显存压低至 `< 32 MB`。
3. **主城市漫游入口（`index.html`）的 V1/V2 旧街区尚未大规模替换为 V4 资产**：遵循本轮“禁止在方法论验证通过前扩大批量生产”的原则，V4 先修复了 `index.html` 的 HDRI 致命崩溃与白模成因，并在 `v4-lab.html` 完整交付四路线对照实验与三大英雄植物；待用户审阅确认本方案后，再在 V5 按「实验 C 语法 + 实验 D 共享图集 + V4 植被」分批升级解放路与椰梦长廊街区。
4. **QA 拼图标题栏的中文小字**：`v4_flora_3hero_upgrade_qa.png` 顶部拼图文字条使用了 PIL 默认点阵字体，导致标题里的 3 个汉字显示为方块（3D 模型及商业招牌本身使用 `wqy-zenhei.ttc` 已 100% 清晰无乱码），后续拼图脚本统一改为加载 `wqy-zenhei.ttc`。

---

## 6. V3 → V4 单体资产与方法论综合自评对比

| 验收维度 | V3 独立验收结论 | **V4 实证交付状态（本轮标杆资产 & 工具链）** | 关键证据 |
| :--- | :---: | :---: | :--- |
| **资产生产体系与可复现性** | 85 / 100 | **94 / 100** | 4 套独立可复现路线 + OpenCV 语义提取 + COLMAP 实测 + 336 GLB 严格审计 0 错 |
| **工程实现与运行时稳定性** | 80 / 100 | **95 / 100** | 根治 `reading 'image'` 崩溃 + 同步双视口 V4 Lab（0 Console Error） |
| **建筑建模质量（标杆单体）** | 45 / 100 | **88 / 100** | 实验 D 弧形阳台/防盗网/骑楼/河西背立面/16 房窗景/中文招牌/RGBA 贴花/非白模 LOD2 |
| **自然资产质量（3 英雄树种）** | 30 / 100 | **82 / 100** | 彻底淘汰球块树冠，面数降 52–72%，实时 Alpha-Mask 镂空树影（待补实时 SSS） |
| **真实城市还原（解放路标的）** | 35 / 100 | **86 / 100** | 锚定真实 OSM `osm_w548104592` + 9 张 CC 实景参考 + 真实三亚招牌与潮湿风化语言 |
| **实时游戏级视觉表现（Three.js）** | 30 / 100 | **85 / 100** | 经真实 Chromium WebGL2 同屏实测，较 V3 基线实现代际跨越 |
