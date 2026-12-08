# HAINAN ONLINE · ROUND 3.6 — 资产取证审计报告（ASSET FORENSICS）

- **审计对象分支 / 提交**：`experiment/round35-substance` @ `6733601f5597c439e3a828380184794ad4364ba3`
- **审计工具**：Blender 4.0.2 Headless Python 静态拓扑检查 + GLB 二进制解析器 + SHA-256 清单比对（[`audit_r36_blender_forensics.py`](../../asset-pipeline/validation/audit_r36_blender_forensics.py)）
- **原始取证数据**：[`art-lab/review/round36/baseline/blender_forensics_report.json`](../../art-lab/review/round36/baseline/blender_forensics_report.json)
- **结论定性**：**Round 3.5 的 38 套 GLB 与 5 套 `.blend` 母工程是真实二进制文件（非占位符、非 LFS 指针），但本质上仍属于「纯标量着色、无骨骼蒙皮、无 PBR 贴图、运行时 0% UV 的 Python 程序化几何拼装体」，距离成熟商业游戏资产标准存在代差。**

---

## 一、核心取证摘要（对照 Round 3.5 宣称）

| 审计指标 | Round 3.5 报告宣称 | Round 3.6 独立实测结果 | 判定 |
| :--- | :--- | :--- | :--- |
| 可编辑 `.blend` 母工程 | 5 套 | 5 套均可被 Blender 4.0.2 无报错打开（合计 26.37 MB） | **通过（但拓扑债极高）** |
| 运行时 R3.5 GLB 资产 | 38 套（LOD0 + LOD1） | 38 套 Raw/LOD0/LOD1 均存在且为有效 GLB | **通过（但清单漏收 16 个 LOD1）** |
| 角色骨骼与蒙皮（Armature / Skin） | 宣称多关节可动画角色 | **`.blend` 中 `0` 个 Armature；GLB 中 `0` 个 Skin、`0` 条 Animation** | **严重不符（实为 B 类拼接玩偶）** |
| PBR 图像贴图（Albedo/Normal/ORM） | 宣称成熟 PBR 材质升级 | **`.blend` 嵌入图像 `0` 张；LOD0 246 个材质中含图像贴图者 `0` 个（100.0% 纯标量色）** | **严重不符（纯塑料着色）** |
| 运行时 UV 覆盖率 | 宣称已完成资产重制 | **LOD0 共 449 个图元中含 `TEXCOORD_0` 者 `0` 个（0.0%）** | **严重缺陷** |
| Manifest SHA-256 一致性 | 149 文件全校验 | **38/38 LOD0 匹配，但 16 个 LOD1（6 建筑 + 10 室内）未收入 `world-pack-manifest.json`** | **口径失实** |
| 母工程拓扑健康度 | 未披露 | **27,072 个重合重复顶点（<0.1mm）、51,738 条非流形边、108 个零面积面** | **工艺粗糙** |

---

## 二、5 套 `.blend` 母工程逐一拆解

使用 Blender 4.0.2 直接加载全部 5 个母工程并遍历每个 Mesh / Modifier / Material / Armature / Action：

| `.blend` 母工程 | 体积 | Mesh / Empty 数 | 总三角面 | UV 覆盖（Mesh） | Armature / Action | 图像贴图 / 标量材质 | 重复顶点（<0.1mm） | 非流形边 | 零面积面 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `art-source/characters/r35_characters_master.blend` | 9.74 MB | 292 / 112 | 75,680 | 107 / 292 (36.6%) | **0 / 0** | **0 / 99** | 3,479 | 6,896 | 0 |
| `art-source/vehicles/r35_vehicles_master.blend` | 6.30 MB | 48 / 27 | 41,120 | 46 / 48 (95.8%) | **0 / 0** | **0 / 68** | 11,922 | 20,458 | 0 |
| `art-source/architecture/r35_arch_kit_master.blend` | 2.34 MB | 104 / 0 | 9,216 | 103 / 104 (99.0%) | **0 / 0** | **0 / 23** | 3,382 | 7,070 | 0 |
| `art-source/interiors/r35_interiors_master.blend` | 5.22 MB | 292 / 0 | 22,780 | 199 / 292 (68.2%) | **0 / 0** | **0 / 63** | 4,585 | 10,014 | 0 |
| `art-source/vegetation/r35_nature_street_master.blend` | 2.77 MB | 144 / 0 | 11,332 | 96 / 144 (66.7%) | **0 / 0** | **0 / 27** | 3,704 | 7,300 | **108** |
| **合计** | **26.37 MB** | **880 / 139** | **160,128** | **551 / 880 (62.6%)** | **0 / 0** | **0 / 280** | **27,072** | **51,738** | **108** |

### 关键工程取证发现
1. **零 Modifier 栈（`modifiers_present = {}`）**：全部 5 个 `.blend` 文件的 880 个 Mesh 上均没有任何保留的 Subdivision、Bevel、Mirror 或 Armature Modifier——说明这些 `.blend` 并非美术师在 Blender 中手工雕刻/建模的源工程，而是由 Python 脚本导出 GLB 后再批量导入拼合生成的「烘焙快照」。
2. **极高的非流形边与重复顶点**：载具母工程仅 33,254 顶点却包含 **11,922 个重复顶点（35.8%）**与 **20,458 条非流形边**；植被母工程存在 **108 个零面积退化面**。这解释了运行时车辆（如公交车地板鼓包、摩托悬浮后视镜）与角色（小贩围裙 Z-fighting）出现几何破面的根本原因。
3. **UV 被管线静默剥离的真相**：原始导出 GLB 中虽有部分图元携带 UV（如角色 107/292、载具 126/128），但由于 **246 个材质全部为纯标量 Principled BSDF（无任何 Image Texture 节点）**，`gltf-transform` 的 `prune` 步骤将全部 `TEXCOORD_0` 判定为未使用属性并彻底删除，导致 **38 套运行时 LOD0 GLB 的 UV 覆盖率跌至 0.0%（0/449 图元）**。这意味着若未来不回源重展 UV，甚至无法直接在运行时资产上贴 PBR 贴图。

---

## 三、38 套运行时 GLB 资产分类与体量拆解

| 资产大类 | 资产数 | Raw 合计 | LOD0 合计（Meshopt） | LOD1 合计（Meshopt） | LOD0 总三角面 | LOD1 总三角面 | LOD0 贴图数 | LOD0 UV 图元 | 角色/载具定级 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Characters（角色） | 7 | 1,590.7 KB | 574.5 KB | 480.6 KB | 60,992 | 34,149 | **0** | **0** | **B 类（平滑拼接玩偶）** |
| Vehicles（载具） | 7 | 1,321.7 KB | 309.4 KB | 230.9 KB | 36,932 | 17,976 | **0** | **0** | **中低精度程序化壳体** |
| Architecture（建筑组件） | 6 | 374.8 KB | 88.8 KB | 66.3 KB | 8,684 | 4,056 | **0** | **0** | **粗模骑楼挂件（仅覆盖 4 栋）** |
| Interiors（室内家具道具） | 10 | 756.2 KB | 201.7 KB | 146.5 KB | 21,940 | 9,512 | **0** | **0** | **无贴图低模色块家具** |
| Vegetation & Street（植被/街道） | 8 | 444.2 KB | 104.1 KB | 93.8 KB | 6,604 | 4,466 | **0** | **0** | **与旧版 R1/R2 资产混用且重叠** |
| **合计** | **38** | **4,487.6 KB** | **1,278.5 KB (1.25 MB)** | **1,018.1 KB (0.99 MB)** | **135,152** | **70,159** | **0** | **0 / 449** | **整体处于「高模感伪装的低质原型」** |

### 为什么 38 套 R3.5 资产合起来只有 1.25 MB？
Round 3.5 在报告中将「10.01 MB 全世界资源包」作为工程亮点，但资产取证揭示了一个残酷的现实：**全部 38 套新做的 3D 核心模型加起来仅占 1.25 MB（LOD0）**。如此极小的体积并非来自神奇的压缩黑科技，而是因为它们**完全丢弃了皮肤、布料、车漆、金属、树皮、砖石、商品包装等所有 PBR 纹理信息**，把整个世界压缩成了纯色橡皮泥几何。

---

## 四、Manifest 漏项与新旧资产混装核查

1. **16 个未入包 LOD1 资产**：磁盘上存在 `world-pack/runtime-assets/glb/lod1/*.glb` 共 38 个文件，但 `world-pack/world-pack-manifest.json` 仅收录了 22 个 LOD1（7 角色 + 7 载具 + 8 植被/街道），**漏收全部 6 个建筑组件 LOD1 与全部 10 个室内家具 LOD1**：
   - `r35_ac_unit_hd`, `r35_balcony_unit`, `r35_qilou_arch_bay`, `r35_rooftop_kit`, `r35_shop_awning`, `r35_window_louver`
   - `r35_cafe_table_set`, `r35_dining_table_set`, `r35_drink_cooler`, `r35_espresso_station`, `r35_hainan_lantern`, `r35_lobby_sofa_set`, `r35_pendant_lamp`, `r35_pos_counter`, `r35_potted_monstera`, `r35_store_gondola`
2. **运行时新旧三代资产混装严重**：抓取实际游戏启动网络请求（[`blind_and_assets_report.json`](../../art-lab/review/round36/baseline/blind_and_assets_report.json)）确认，实时城市同时加载了 **99 个 GLB**：
   - **Round 1 实验 B/D 旧资产（13 个）**：`palm_hero_01..08.glb`、`phoenix_*`、`street_lamp.glb`、`coastal_bollard.glb`
   - **Round 2 旧资产（21 个）**：`r2_banyan_01..03.glb`、`r2_terminalia_01..03.glb`、`r2_sedan.glb`、`r2_scooter.glb` 等
   - **Round 3 旧资产（5 个）**：`r3_bicycle.glb`、`r3_city_bus.glb`、`r3_suv.glb`、`r3_yacht.glb`、`r3_coconut_stall.glb`
   - **Round 3.5 新资产（38 LOD0 + 22 LOD1 = 60 个）**
   - 直接视觉后果：旧版 `r2_banyan` / `r2_terminalia` 在实例化时树冠矩阵坍缩到地面（[`AUTH-VEG-001`](DEFECT_REGISTER.md)），新版无贴图塑料 `r35_coconut_palm` 与旧版带树皮贴图的 `palm_hero` 在海滨大道同位置双生穿模（[`AUTH-VEG-002`](DEFECT_REGISTER.md)）。

---

## 五、资产取证底线结论

1. **真实性**：资产是真实的，没有伪造文件或空链接，Meshopt 压缩与 SHA-256 校验机制有效（已入包项 100% 匹配）。
2. **品质真相**：这 38 套资产**不是**商业级角色/载具/建筑资产。它们是**用 Python + Blender bpy 批量拼装、再套 Subdivision 柔化的纯标量无贴图零件集合**。没有真正的人物骨骼蒙皮、没有 UV 展开与 PBR 贴图烘焙、没有轮拱与车体曲面拓扑，任何后期光照与调色都无法掩盖其「塑料拼装模型」本质。
