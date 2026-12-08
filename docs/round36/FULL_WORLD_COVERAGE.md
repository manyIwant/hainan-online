# HAINAN ONLINE · ROUND 3.6 — 全城 24 点空间网格覆盖审计报告（FULL WORLD COVERAGE）

- **审计对象**：`experiment/round35-substance` @ `6733601f5597c439e3a828380184794ad4364ba3`（1.11 km² 连续地图，715 栋 GIS 建筑）
- **独立采样脚本**：[`audit_r36_world_and_ux.py`](../../asset-pipeline/validation/audit_r36_world_and_ux.py) + [`audit_r36_finish_metrics.py`](../../asset-pipeline/validation/audit_r36_finish_metrics.py)
- **原始证据**：[`world_and_ux_report.json`](../../art-lab/review/round36/random-world-sampling/world_and_ux_report.json) · [`city_quality_heatmap.png`](../../art-lab/review/round36/random-world-sampling/city_quality_heatmap.png) · 全部 24 张人眼高度原始截图 [`sample_s01.png` .. `sample_s24.png`](../../art-lab/review/round36/random-world-sampling/)
- **核心发现（`AUTH-WORLD-001` — P0 级展示盆景幻觉）**：**全城 715 栋建筑中，仅有 4 栋（`0.56%`）挂载了 Round 3.5 的新建模块化骑楼资产，集中于面积仅约 `0.009 km²`（占全城 `0.8%`）的光明街短走廊；其余 `711 / 715 栋（99.44%）` 仍维持 Round 2 重复贴图拉伸方盒；全城 24 点空间采样中，17/24 点（`70.8%`）落入旧白模盒子或荒凉平地！**

---

## 一、覆盖率硬数据对照（戳穿“全城升级”幻觉）

| 空间范围 / 统计维度 | 面积或数量 | 占全城比例 | 实测视觉状态 |
| :--- | :---: | :---: | :--- |
| **Round 3.5 真正升级的英雄街区**（4 栋 G4 骑楼店面） | `4` 栋 / `~0.009 km²` | **建筑 `0.56%` / 面积 `0.8%`** | 白墙绿百叶模块化骑楼 + 4 间可进室内（但有阴影条纹、粗模拱券与紧邻空地） |
| **海岸椰梦长廊升级带**（沙滩/海景/游艇码头） | `3` 采样点 | `12.5%` 采样点 | 海水与凤凰岛远景轮廓佳，但存在新旧椰树双生穿模、悬空桥台与无路缘石 |
| **Round 2 遗留拉伸方盒城区**（未升级主城 + 扩张区） | **`711` 栋 / `13` 采样点** | **建筑 `99.44%` / 采样 `54.2%`** | 平顶无阳台、重复黑方块窗户壁纸、无街角生活细节 |
| **边缘荒凉空地 / 城市尽头**（`S13, S19, S23, S24`） | `4` 采样点 | `16.7%` 采样点 | 大片灰色水泥/荒地、稀落盒体、断头视野与塌陷树球 |
| **非既有展示路线采样占比**（`S09–S24`） | **`16 / 24` 点** | **`66.7%`** | 严格满足 ≥60% 非展示路线盲抽要求，彻底排除挑角度偏差 |

---

## 二、全城 24 个空间采样点逐点实测表

| 编号 | 位置名称 | 位于原展示区？ | 世界坐标 `(x, z)` | 距最近 R3.5 英雄店 (m) | 视觉分层评级 | DrawCalls | 三角面数 | 原始截图 |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **S01** | 光明街核心 · 椰风便利店 | 是 | `(166, -448)` | 13.6 m | `T1_R35_HERO` | 403 | 916,491 | [`sample_s01.png`](../../art-lab/review/round36/random-world-sampling/sample_s01.png) |
| **S02** | 光明街 · 海景公寓与公交道 | 是 | `(186, -448)` | 17.1 m | `T1_R35_HERO` | 539 | 958,205 | [`sample_s02.png`](../../art-lab/review/round36/random-world-sampling/sample_s02.png) |
| **S03** | 光明街南侧 · 阿婆清补凉 | 是 | `(162, -438)` | 14.0 m | `T1_R35_HERO` | 506 | 1,245,093 | [`sample_s03.png`](../../art-lab/review/round36/random-world-sampling/sample_s03.png) |
| **S04** | 滨海入口 · 海风咖啡馆 | 是 | `(56, -435)` | 10.0 m | `T1_R35_HERO` | 399 | 818,201 | [`sample_s04.png`](../../art-lab/review/round36/random-world-sampling/sample_s04.png) |
| **S05** | 三亚湾椰梦长廊 | 是 | `(-12, -415)` | 74.3 m | `T2_COAST_UPGRADED` | 438 | 807,465 | [`sample_s05.png`](../../art-lab/review/round36/random-world-sampling/sample_s05.png) |
| **S06** | 观光游艇码头与沙滩 | 是 | `(-28, -392)` | 99.3 m | `T2_COAST_UPGRADED` | 143 | 690,444 | [`sample_s06.png`](../../art-lab/review/round36/random-world-sampling/sample_s06.png) |
| **S07** | 光明街 × 胜利路交叉口 | 是 | `(248, -446)` | 70.3 m | `T3_LEGACY_R2_BOX` | **1,318** | 1,247,130 | [`sample_s07.png`](../../art-lab/review/round36/random-world-sampling/sample_s07.png) |
| **S08** | 三亚湾路中段走廊 | 是 | `(15, -330)` | 122.1 m | `T2_COAST_UPGRADED` | **1,190** | 1,481,371 | [`sample_s08.png`](../../art-lab/review/round36/random-world-sampling/sample_s08.png) |
| **S09** | 核心区北侧背街小巷 | **否** | `(120, -485)` | 48.4 m | `T3_LEGACY_R2_BOX` | 641 | 1,017,453 | [`sample_s09.png`](../../art-lab/review/round36/random-world-sampling/sample_s09.png) |
| **S10** | 核心区中层住宅网格 | **否** | `(210, -355)` | 84.1 m | `T3_LEGACY_R2_BOX` | 308 | 1,221,822 | [`sample_s10.png`](../../art-lab/review/round36/random-world-sampling/sample_s10.png) |
| **S11** | 核心区东南高层楼群 | **否** | `(285, -265)` | 201.0 m | `T3_LEGACY_R2_BOX` | **1,418** | 1,545,752 | [`sample_s11.png`](../../art-lab/review/round36/random-world-sampling/sample_s11.png) |
| **S12** | 核心区东北胜利北段 | **否** | `(275, -490)` | 98.5 m | `T3_LEGACY_R2_BOX` | 135 | 653,957 | [`sample_s12.png`](../../art-lab/review/round36/random-world-sampling/sample_s12.png) |
| **S13** | 极北三亚湾海滩边缘 | **否** | `(-40, -560)` | 149.8 m | `T4_SPARSE_EDGE` | **1,237** | 1,490,596 | [`sample_s13.png`](../../art-lab/review/round36/random-world-sampling/sample_s13.png) |
| **S14** | 北部扩张住宅区 | **否** | `(150, -605)` | 144.2 m | `T3_LEGACY_R2_BOX` | 161 | 887,171 | [`sample_s14.png`](../../art-lab/review/round36/random-world-sampling/sample_s14.png) |
| **S15** | 东北解放路上段 | **否** | `(410, -585)` | 259.9 m | `T3_LEGACY_R2_BOX` | 43 | 152,585 | [`sample_s15.png`](../../art-lab/review/round36/random-world-sampling/sample_s15.png) |
| **S16** | 解放路中段商业区 | **否** | `(395, -455)` | 215.2 m | `T3_LEGACY_R2_BOX` | 97 | 197,003 | [`sample_s16.png`](../../art-lab/review/round36/random-world-sampling/sample_s16.png) |
| **S17** | 解放路中南干道 | **否** | `(440, -295)` | 306.5 m | `T3_LEGACY_R2_BOX` | 57 | 200,397 | [`sample_s17.png`](../../art-lab/review/round36/random-world-sampling/sample_s17.png) |
| **S18** | 东部高密度楼群区 | **否** | `(565, -460)` | 385.0 m | `T3_LEGACY_R2_BOX` | 57 | 173,721 | [`sample_s18.png`](../../art-lab/review/round36/random-world-sampling/sample_s18.png) |
| **S19** | 极东城市边缘带 | **否** | `(695, -420)` | 516.9 m | `T4_SPARSE_EDGE` | **1,513** | **1,639,584** | [`sample_s19.png`](../../art-lab/review/round36/random-world-sampling/sample_s19.png) |
| **S20** | 中南滨海道路 | **否** | `(110, -120)` | 308.4 m | `T3_LEGACY_R2_BOX` | 242 | 960,068 | [`sample_s20.png`](../../art-lab/review/round36/random-world-sampling/sample_s20.png) |
| **S21** | 东南住宅扩张区 | **否** | `(345, -95)` | 376.5 m | `T3_LEGACY_R2_BOX` | 45 | 184,701 | [`sample_s21.png`](../../art-lab/review/round36/random-world-sampling/sample_s21.png) |
| **S22** | 极南扩张街区 | **否** | `(240, 75)` | 505.1 m | `T3_LEGACY_R2_BOX` | 110 | 793,822 | [`sample_s22.png`](../../art-lab/review/round36/random-world-sampling/sample_s22.png) |
| **S23** | 东南角城市边缘 | **否** | `(560, 60)` | 626.6 m | `T4_SPARSE_EDGE` | **1,486** | 1,275,472 | [`sample_s23.png`](../../art-lab/review/round36/random-world-sampling/sample_s23.png) |
| **S24** | 极南滨海边缘 | **否** | `(45, 145)` | 580.9 m | `T4_SPARSE_EDGE` | 152 | 586,552 | [`sample_s24.png`](../../art-lab/review/round36/random-world-sampling/sample_s24.png) |

---

## 三、全城覆盖审计关键洞察

1. **视觉断崖发生在英雄店面外仅 2 米处**：见 [`architecture/arch_hero_vs_legacy_contrast.png`](../../art-lab/review/round36/architecture/arch_hero_vs_legacy_contrast.png) 与 [`lighting/09_long_view_clear_noon.png`](../../art-lab/review/round36/lighting/09_long_view_clear_noon.png)——刚跨过椰风便利店右侧山墙，立刻跌入无道路无建筑的灰色平地与成片老旧重复窗格盒子。
2. **外围 0.99 km² 是“无人灰色水泥荒漠”**：`S15–S24` 的扩张区域仅有 `43–161` DrawCalls（面朝远处方向时）或突然飙升至 `1,486–1,513` DrawCalls（面朝核心方向回望全城时），既没有铺设完整街道家具与人行道，也没有商店招牌、路人生态或建筑入口，实际处于**“撑大地图面积数字但毫无可玩与观赏价值”**的状态。
3. **结论**：地图面积从 0.12 km² 扩到 1.11 km² 并没有同步扩展美术与内容品质，反而严重放大了视觉撕裂感。下一轮必须先解决**“全可视核心区 100% 资产统一”**，绝不再追求空壳大面积。
