# HAINAN ONLINE · ROUND 3.6 — Project Local World 独立实测报告（LOCAL WORLD VERIFICATION）

- **审计对象**：`experiment/round35-substance` @ `6733601f5597c439e3a828380184794ad4364ba3`（Vite 生产构建 `npx vite preview`）
- **独立验证脚本**：[`asset-pipeline/validation/audit_r36_local_world.py`](../../asset-pipeline/validation/audit_r36_local_world.py)
- **原始证据**：[`local_world_independent_audit.json`](../../art-lab/review/round36/local-world/local_world_independent_audit.json) · [`cold_load.har`](../../art-lab/review/round36/local-world/cold_load.har) · [`offline_new_tab_proof.png`](../../art-lab/review/round36/local-world/offline_new_tab_proof.png)
- **总评结论**：**核心离线游玩链路（二次访问后断网新开标签页）真实可用，但 Round 3.5 的验收测试通过手工注入 Cache 掩盖了一个真实的「首次访问立即断网崩溃」缺陷（`AUTH-LW-001`），且浏览器双缓存导致磁盘实际占用膨胀至 `21.22 MB`（`2.1×` 冗余，`AUTH-LW-002`）。**

---

## 一、真实首载体积与资源结构（HAR + Storage API 独立核查）

| 计量口径 | Round 3.5 报告口径 | Round 3.6 独立实测 | 差异与成因说明 |
| :--- | :---: | :---: | :--- |
| Manifest 声明基础世界包 | `10.01 MB` / `149` 文件 | **`10.01 MB` / `149` 文件** | 属实（但遗漏了磁盘上的 16 个 LOD1 GLB，见 `ASSET_FORENSICS.md`） |
| Vite 应用外壳（HTML + JS + Decoder + SW + Manifest） | 未计入 10.01 MB | **`0.90 MB`（940,299 B，12 请求）** | 包含 HTML `16 KB`、JS 分包 `792.6 KB`、Meshopt Decoder `70.6 KB`、SW `3.1 KB`、Manifest `36.0 KB` |
| **首次进入真实总下载量** | 仅强调 `10.01 MB` | **`10.91 MB`** | **真实首载体积为 `10.91 MB`**（0 个第三方外链请求、0 个 CDN 依赖） |
| 探索过程额外网络请求 | 宣称零额外请求 | **`0` 个额外请求** | 属实：步行/进室内/坐公交/跨区移动期间零补充下载 |
| **浏览器实际磁盘占用（CacheStorage + IDB）** | 未披露 | **`21.22 MB`（22,255,729 B）** | **严重冗余（`2.1×`）**：`hainan-app-shell-v35`（165→174 条）与 `hainan-local-world-r35.1-f16b53de461b`（151 条）**重复缓存了整套 10 MB 世界资源**！ |
| 进程 JS Heap 内存 | 未单独列出 | **已用 `77.63 MB` / 总堆 `159.26 MB`** | 内存控制合理，无明显泄漏 |

---

## 二、5 阶段离线全生命周期独立测试（含严苛“零刷新立即断网”测试）

Round 3.5 此前验证脚本在断网前手动执行了 `caches.open('hainan-app-shell-v35')` 预写操作，回避了真实用户的首次断网路径。本轮独立审计采用**纯净无预写浏览器环境**执行全部 5 阶段：

| 阶段 | 测试场景与操作步骤 | 独立实测结果 | 耗时 / 证据 |
| :---: | :--- | :---: | :--- |
| **Stage 1** | **纯净无缓存首次冷启动**：打开 `living.html?autostart=1`，自动拉取 149 文件世界包 | **PASS** | 冷启动 `5.87s`（盲审 `5.13s`），0 控制台错误 |
| **Stage 2** | **在线热重载缓存命中**：刷新页面验证本地缓存读取 | **PASS** | 热启动 `3.09s`，`149/149` 全部命中本地缓存 |
| **Stage 3A** | **零刷新首次访问后立即断网新开标签页**（模拟真实用户首次玩完直接离线重开） | **FAIL（`AUTH-LW-001`）** | **9 个 Vite JS 模块全部加载失败并卡死超时（30s）**；原因：首次加载时 Service Worker 虽 `clients.claim()`，但初始 HTML 引用的 8 个 hashed JS 分包与 Meshopt 解码器在 SW 接管前已完成加载，未被 `fetch` 钩子拦截写入 `app-shell` 缓存！ |
| **Stage 3B** | **经历一次在线刷新后断网新开标签页**（`navigator.onLine === false`） | **PASS** | 离线冷开新标签页 **`2.75s` 进入可玩世界**，0 失败请求，0 控制台错误（见 [`offline_new_tab_proof.png`](../../art-lab/review/round36/local-world/offline_new_tab_proof.png)） |
| **Stage 4** | **纯离线完整游玩验证**：进入椰风便利店室内、乘坐 8 路滨海公交、跨区瞬移至解放路扩张区、手动存档并校验 `localStorage` | **PASS** | `inside = yefeng_convenience`、`busState = bus`、成功发现 4 POI、存档 JSON 完整写入 |
| **Stage 5** | **恢复联网回切验证**：恢复网络并重连状态检测 | **PASS** | `onlineNow` 自动恢复为 `true`，存档与世界无损 |

### Stage 3A 失败的 9 个真实请求（未缓存哈希 JS 清单）
```text
/assets/living-d2gxaAI3.js
/assets/modulepreload-polyfill-B5Qt9EMX.js
/assets/three.module-DNlEx_ns.js
/assets/perf-BOuk0dvW.js
/assets/CSM-B2rp0nBf.js
/assets/standardLight-DTYd7Ex5.js
/assets/meshopt_decoder.module-Dw-dY_M1.js
/assets/chunkManager-C3lNrDDJ.js
/assets/substanceLighting-BjBcIivl.js
```
**根因定位**：`sw.js` 在 `install` 阶段未通过 Vite 构建期生成的 asset manifest 预缓存上述 9 个带内容哈希的 JS 文件，仅依赖运行期 `fetch` 拦截被动缓存；因此用户在**第一次访问完不刷新就断网**的场景下必然离线失败。修复本身很简单（在构建脚本将 `dist/assets/*.js` 注入 `sw.js` precache 列表，同时避免 `sw.js` 将 `/world-pack/` 资源重复写入 `hainan-app-shell-v35`），但本轮遵循只读审计原则仅记录缺陷、不改游戏代码。

---

## 三、远程后端 / WorkBuddy 同步核查

- **核查结论**：**`NONE_DEPLOYED`（零远程后端）**。
- 当前应用是 100% 纯前端静态 Vite 站点，所有存档、相册、设置均仅存储在本地浏览器 `localStorage` / `IndexedDB` / `CacheStorage`。未发现任何部署中的 WorkBuddy API、云端存档服务或远程状态同步接口。对此，室内前台文字中写着「本地云端存档」（`int_residence_hero.png`）存在轻微表述过度，建议后续明确区分「本地浏览器存档」与「云端同步（未接入）」。

---

## 四、技术评价与与美术品质的边界澄清

1. **值得肯定的工程价值**：`10.91 MB` 的首载客户端即可承载 1.11 km² 地理骨架、99 个 GLB、可进室内、AI 交通与离线游玩（二次访问后 2.75s 启动），这在 Web 3D 工程交付层面是扎实的加分项。
2. **严正纠偏**：Round 3.5 将 Project Local World 纳入了「美术总分 88.6/100」的权重计算，这在评审方法论上是错误的。**压缩小、离线快，绝不等于画面好看。** 恰恰相反，正是因为过分执着于把全城压进 10 MB，导致全部 38 套核心资产被迫放弃了 PBR 贴图与骨骼蒙皮。下一阶段必须以「画质优先下的合理体量（25–35 MB 分层本地包）」替代「牺牲一切质感换取 10 MB 极致压缩」。
