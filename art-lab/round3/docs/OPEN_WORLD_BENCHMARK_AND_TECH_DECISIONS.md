# HAINAN ONLINE · ROUND 3 开放世界标杆研究与技术架构决策（R3.0）

> **定位**：为 Round 3「Project Living Island」确立可落地、经许可证核验、与既有 Round 2 Three.js/GIS 底座无缝衔接的游戏机制与工程选型。本文档直接输出**机制拆解 → 架构决策 → 实现优先级**，不空谈概念。

---

## 一、开放世界标杆作品机制拆解（转化至海南原创体验）

| 标杆作品 | 提取的核心设计原则 | 转化为 Hainan Online 原创机制 | 实现优先级 |
|---|---|---|---|
| **GTA V / GTA VI** | **城市空间纵深与「街区生态密度」**：同一条街区同时存在建筑骑楼过渡、店铺招牌、路侧生活小品、自主车流与各具目的的市民；玩家不接任务时城市仍自我运转；智能手机承载地图/拍照/资讯避免界面污染。 | 1. 升级光明街/三亚湾路为 **G4 真 3D 深凹骑楼 + 4 座无缝可进室内**（便利店/咖啡馆/清补凉食肆/海景公寓大堂）；<br>2. 引入 **「椰岛通」游戏内智能手机**（地图/拍照/公交实时 ETA/委托/图鉴/存档）；<br>3. 全天候驱动交通与市民（突降热带阵雨时 NPC 自主跑入骑楼与咖啡馆避雨）。 | **P0（R3.1–R3.5）** |
| **Red Dead Redemption 2** | **日常日程与真实生活节律**：NPC 拥有身份、居住与工作锚点、昼夜作息、天气反应与短期玩家交互记忆；慢节奏观察与互动本身即是乐趣（坐下休息、喝咖啡、观海）。 | 1. **36+ 名持久化虚构海南市民**，具备姓名、职业、住所/工作锚点、24h 分段日程与短期互动记忆；<br>2. **4 级世界模拟 LOD（S0–S3）**：离屏市民继续按日程推进，绝不凭空消失或重置；<br>3. 真实环境交互：可坐长椅/咖啡座、可开店门、店内购买饮品与餐食恢复精力/心情。 | **P0（R3.2–R3.3）** |
| **Watch Dogs 2** | **轻盈阳光都市探索与摄影驱动**：鼓励玩家通过步行/骑行/拍照/地标观察发现城市文化，探索不靠满屏感叹号而是靠视觉地标与好奇心。 | 1. **完整游戏内摄影系统（`P` 键）**：焦距（24–85mm）、景深虚化、曝光 EV、三分构图线、真实画布抓拍入相册并按主体/时段/天气评分；<br>2. **10+ 隐藏观景点与三亚城市图鉴**（骑楼建筑、榕树/榄仁/椰树生态、凤凰岛地标）。 | **P0（R3.4）** |
| **Test Drive Unlimited / Forza Horizon** | **多载具差异化驾驶质感与滨海巡航**：不同载具（轿车/SUV/电动车/自行车）在转向、加速、悬架俯仰、镜头跟随与声浪上具有明确手感区分；海滨公路巡航本身具备极高愉悦感。 | 1. **4 类可亲自驾驶载具**（轿车/SUV/电动车/自行车）+ **2 类可乘坐公共交通/观光载具**（8 路滨海公交车 + 三亚湾观光游艇），均配独立底盘/车轮/灯光/物理参数与 1P/3P 镜头；<br>2. 专注真实城市巡航与交通礼让，不以危险违章破坏为玩法。 | **P0（R3.2–R3.3）** |
| **Shenmue** | **真实营业时间、店铺人情味与生活闭环**：店铺有早晚开门/打烊节律，店员有问候对话，玩家可以按自己节奏规划「清晨出门 → 买早餐 → 乘公交 → 办事/闲逛 → 晚上回家休息存档」的完整一天。 | 1. **店铺营业状态联动 24h 时钟**（早间开门、午后咖啡高峰、夜间亮灯/打烊提示）；<br>2. **生活闭环 B**：住所出发 → 椰风便利店早餐 → 8 路公交/骑行至三亚湾 → 海风咖啡馆避雨/清补凉用餐 → 滨海事件 → 返回住所休息与持久化存档。 | **P0（R3.4）** |
| **Euro Truck Simulator 2** | **同源路网与可信交通信号/路线规则**：车辆严格遵循车道拓扑、路口信号灯与跟车车距，职业委托与真实路网、天气、时间窗口耦合。 | 1. **GIS 同源 Lane Graph**：从 `city_manifest.json` 道路中心线自动生成双向车道、路口信号灯状态机（与 3D 信号灯同步）及公交停靠站；<br>2. **4 类原创非机械职业委托**：城市摄影师、三亚湾旅游向导、骑楼鲜果热食配送、海滨生态与建筑田野调查。 | **P0（R3.3–R3.4）** |

---

## 二、开源技术栈评估与许可证核验决策

| 系统领域 | 候选开源方案评估 | 最终技术决策 | 许可证与合规说明 |
|---|---|---|---|
| **渲染引擎** | 保留 Three.js `r170`（已安装） vs 迁移 Babylon/PlayCanvas | **继续保留 Three.js `r170` + Round 2 统一母材质/CSM/PMREM/海天底座**（零推翻重来成本，100% 兼容 Round 2 资产与 `AgX @ 0.90`） | MIT License（已内置于 `art-lab/realtime/package.json`） |
| **架构与固定步长模拟** | 引入外部 ECS 库（bitecs） vs 轻量化 TypeScript 模块化 World + EventBus + 固定步长仿真器 | **自研模块化 TS 架构（`src/game/`）**：世界状态、事件总线、固定 `1/30s` 模拟步长与渲染帧率解耦，零新增第三方运行时依赖，严格类型检查 | 100% 原创自研（项目自有代码） |
| **物理与碰撞** | 引入 Rapier WASM（+2.5MB 首载） vs 基于真实 GIS AABB + 室内墙体分段 + 射线弹簧臂的轻量化角色/载具控制器 | **采用轻量自研 3D 胶囊-AABB 滑动碰撞 + 台阶坡度检测 + 第三人称弹簧臂防穿墙遮挡**（0 额外 WASM 包体开销，守住 `≤ 25MB` 首载红线；保留未来接入 Rapier 的接口边界） | 100% 原创自研 |
| **导航与交通** | Recast/Detour WASM vs GIS 同源 Lane Graph + 人行道步行网络（Sidewalk Waypoint Graph） | **采用 GIS 同源 Lane Graph + 步行人行道图**：与视觉道路 100% 共用坐标源，彻底消除车辆偏离路面或穿模问题，且极易扩展至 `1km²` 连续街区 | 100% 原创自研（输入 GIS 为 OSM ODbL-1.0 / Overture CDLA-Permissive-2.0） |
| **角色与动画** | 外部 Mixamo/商业模型（存在再分发限制） vs Blender 4.0.2 原创低模关节人形资产 + 程序化骨骼层级 Animation State Machine & Blend Tree | **采用原创模块化多段关节角色系统（`src/game/player/characterRig.ts`）+ 8 状态混合树**（`idle/walk/jog/sit/interact/drive/photo/umbrella`），支持多套海南气候着装配色变体，100% 版权清白、零外部风险 | 100% 原创自研 |
| **空间音频** | 第三方 CC-BY 音频包（易增包体且需逐条溯源） vs 原创 **Web Audio API 物理程序化空间声景合成引擎** | **自研 `AudioSystem`（Web Audio API）**：基于海岸 SDF 实时衰减海浪声、滤波粉红噪声椰风与雨声、鸟鸣、车流与引擎基频、不同材质脚步声（沥青/石板/海沙/木栈道/室内瓷砖）及室内外低通滤波声学隔离；0 KB 外部音频包体，100% 原创无版权风险 | 100% 原创自研（浏览器原生 Web Audio API） |
| **3D 载具与道具资产** | 外部 Sketchfab 模型（许可复杂） vs Blender 4.0.2 脚本生成 Meshopt 压缩 GLB | **扩展 `art-lab/blender/r3_living_kit.py`** 生成 `r3_suv.glb`、`r3_city_bus.glb`、`r3_bicycle.glb`、`r3_yacht.glb`、`r3_coconut_stall.glb`（全部 Meshopt 压缩 + `--palette false` 保留语义材质） | 100% 原创自研，登记于 `ASSET_REGISTRY.json` |

---

## 三、架构分层边界（禁止堆积单一 `cityMain.ts`）

```text
art-lab/realtime/
├── city.html                    # Round 2 城市切片只读保留（不破坏）
├── living.html                  # Round 3 Living Island 正式开放世界游戏主入口
├── review.html                  # 总评审平台（含 Round 1 / Round 2 / Round 3 页签）
├── review_r3.html               # Round 3 独立开放世界专项评审门户
└── src/
    ├── city/                    # Round 2 已验证世界渲染底座（复用，向后兼容）
    └── game/                    # Round 3 Living Island 模块化开放世界运行时
        ├── core/                # eventBus.ts, worldState.ts, types.ts
        ├── world/               # heroUpgrades.ts (G0-G4 骑楼/微细节), worldExpansion.ts (~1km² 流式扩张)
        ├── interiors/           # interiorSystem.ts (4 座无缝可进室内 + 门/光照/声学/Portal 剔除)
        ├── player/              # characterRig.ts (关节动画混合树), characterController.ts (1P/3P + 防穿墙), interactionSystem.ts
        ├── traffic/             # laneGraph.ts (GIS 同源车道/信号灯), vehicleSystem.ts (6 类载具含公交/游艇), trafficSystem.ts
        ├── npc/                 # npcSystem.ts (36+ 持久市民 + S0-S3 分层模拟 LOD + 避雨/日程/记忆)
        ├── gameplay/            # photoMode.ts, questSystem.ts (4 职业委托), dynamicEvents.ts, codexAndPoi.ts
        ├── audio/               # audioSystem.ts (程序化空间声景 + 室内外声学切换)
        ├── save/                # saveSystem.ts (localStorage + JSON 导出/恢复)
        ├── ui/                  # gameUi.ts (主菜单 + 克制 HUD + 「椰岛通」智能手机 + 世界地图)
        └── livingMain.ts        # 轻薄装配入口（仅负责编排各子系统与 window.__GAME__ 自动化测试契约）
```
