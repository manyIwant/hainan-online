# HAINAN ONLINE · CITY FORGE V4 — V3 运行时白模问题与 `reading 'image'` 报错根因审计

> **审计对象**：`experiment/city-forge-v3-modeling` 运行时预览（`runtime/index.html`、`runtime/src/core/ChunkManager.ts`、`runtime/src/environment/TropicalSky.ts`、`runtime/vite.config.ts` 及 27 个城市分块 GLB）
> **实机复现环境**：Chromium WebGL2（Playwright 实时抓帧 + 场景图遥测）+ glTF 2.0 二进制深度解析

---

## 一、为什么用户在预览中看到“大片白模建筑”？（四大叠加根因）

通过实机抓取默认视角（`renders/v4/v3_bug_audit_aerial.png`）与解放路人眼视角（`renders/v4/v3_bug_audit_jiefang.png`）并解析 27 个分块 GLB 内部材质结构，定位出 **4 个确凿的叠加根因**：

### 根因 1（最致命）：默认视角下 96.3% 的城市被强行降级为“无纹理白模 LOD1 / LOD2”
- `runtime/src/core/ChunkManager.ts` 第 227–230 行将 `LOD0` 阈值硬编码为仅 **`260m`**（`LOD1 < 720m`，`LOD2 < 2300m`）。
- 而 `runtime/src/main.ts` 默认开机视角 `aerial_overview` 位于 `[-160, 290, -780]`（相机本身离地就高达 290m！）。
- **实机 Chromium 遥测结果**：
  - 默认航拍视角：`chunksLoaded = 27` → **`LOD0 = 1 块（3.7%）`、`LOD1 = 6 块（22.2%）`、`LOD2 = 20 块（74.1%）`**！
  - 即使切到街景视角（`jiefang_old_town` / `coastal_road`），仍有 **23/27 块（85.2%）** 处于 LOD1/LOD2！

### 根因 2：V1/V2 分块生成器在 LOD1 / LOD2 中主动剥离了全部立面贴图与建筑构造
- 对 `assets/glb/chunks/sanya_c_p0_m2_lod1.glb` 与 `_lod2.glb` 的二进制拆包验证：
  - `LOD1` 仅剩 2 个纯色面板材质 `PaletteMaterial001/002`，嵌入式调色板 `PaletteBaseColor (64×4)` 平均 RGB 高达 **`(180, 183, 181)`**（浅灰白纯色块！），没有任何窗户/阳台/店招。
  - `LOD2` 仅剩 1 张 `(145, 144, 141)` 纯灰白调色板，整栋楼退化为彻底空白的纯白长方体！

### 根因 3：即使在 LOD0 近景，Blender `ShaderNodeMix` 染色节点被 glTF 导出器丢弃 + 过曝光照
- 解析 `sanya_c_p0_m2_lod0.glb` 发现：`M_Facade_seaview_apartment_0` 等立面材质的 `baseColorFactor` 为 `None`（即 `[1, 1, 1, 1]`），其 `albedo_512.jpg` 原始平均 RGB 高达 **`(211, 202, 195)`**（近乎纯白水泥）。
- 原因在于 `city_forge/materials.py` 将 `TexImage` 通过 `ShaderNodeMix(MULTIPLY)` 混合 `base_color` 后再连入 `Principled BSDF`，而 **Blender 4.2 glTF 导出器不会正确烘焙 `ShaderNodeMix` 的乘法染色因子**，导致所有本应呈暖米黄/赭石/陶红的立面在 Three.js 中全部退回原始近白色！
- 再叠加 `TropicalSky.ts` 偏高的太阳光强度（`sun=3.8` + `hemi=1.05` + `env=0.72` + `exposure=1.08`），在实机截图 `renders/v4/v3_bug_audit_jiefang.png` 中直接过曝为“白盒子 + 蓝色水平色带”。

### 根因 4：V3 新建资产未替换主运行时分块
- V3 阶段将 12 类建筑原型和 2 个样板段导出至独立的 `assets/glb/archetypes/` 与 `assets/glb/showcase_v3/`，而用户打开的默认预览 `index.html` 仍然在流式加载 V1 遗留的 `assets/glb/chunks/sanya_c_*.glb`。

---

## 二、运行时报错 `Cannot read properties of undefined (reading 'image')` 精准定位与修复

### 精确代码位置
`runtime/node_modules/three/build/three.module.js` 第 **45395–45412 行**（`DataTextureLoader.prototype.load`，`RGBELoader` 继承自该类）：

```js
let texData;
try {
    texData = scope.parse( buffer );
} catch ( error ) {
    if ( onError !== undefined ) {
        onError( error );   // <-- Three.js r170 缺陷：缺少 return; 语句！
    } else {
        console.error( error );
        return;
    }
}
if ( texData.image !== undefined ) {  // <-- 第 45412 行：texData 为 undefined，同步抛出 TypeError!
```

### 触发链条（100% 闭环复现）
1. `runtime/vite.config.ts` 中 `serveRepoStatic()` 插件仅挂载了 `configureServer`（仅 `npm run dev` 生效），**未挂载 `configurePreviewServer`（`npm run preview` 时完全失效）**；此外 `.gitattributes` 将 `*.hdr` 纳入 Git LFS，若用户未执行 `git lfs pull`，`tropical_sunny.hdr` 仅为 130 字节文本指针。
2. `TropicalSky.ts` 第 148 行调用 `this.rgbeLoader.loadAsync("/assets/textures/hdri/tropical_sunny.hdr")` 时，若返回了 HTML 回退页（`vite preview`）或 LFS 文本指针，`RGBELoader.parse(buffer)` 抛出 `Bad File Format`。
3. 由于 Three.js r170 在 `if (onError !== undefined) onError(error)` 后漏写 `return;`，执行流落入第 45412 行访问 `texData.image`，在 XHR `onload` 回调内同步抛出 **无法被外层 `try/catch` 捕获的未处理异常**：
   `TypeError: Cannot read properties of undefined (reading 'image')`。

### V4 彻底修复方案（已合入本分支）
1. **[`runtime/vite.config.ts`](runtime/vite.config.ts)**：将 `serveRepoStatic()` 中间件同时绑定到 `configureServer` 与 `configurePreviewServer`，确保 `npm run dev` 与 `npm run preview` 行为 100% 一致。
2. **[`runtime/src/environment/TropicalSky.ts`](runtime/src/environment/TropicalSky.ts)**：改用 `fetch()` 先读取字节并严格校验 `#?RADIANCE` / `#?RGBE` 魔数头，再调用 `this.rgbeLoader.parse(buf)` 构造 `THREE.DataTexture`；若文件缺失或为 LFS 指针则平滑降级，彻底根除 Three.js r170 `DataTextureLoader` 崩溃路径。
3. **[`city_forge/v4/materials_v4.py`](city_forge/v4/materials_v4.py)**：彻底废除 `ShaderNodeMix` 运行时染色，所有 PBR 反照率/法线/ORM 粗糙度贴图在预处理阶段即完成色彩标定并直连 `Principled BSDF`，同时强制要求 **LOD1 与 LOD2 保留完整 PBR 纹理贴图**（参照《城市：天际线2》LOD 规范），从架构上杜绝“远景退化为白模”现象。
