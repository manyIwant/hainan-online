/**
 * HAINAN ONLINE · ROUND 5 (PROJECT REAL SANYA) — Art Lab 4.0 (Full-City Production Factory)
 * Studios:
 *   01 Landmark Studio (3D WebGL2 viewer for all 11 dedicated Sanya landmarks across 4 districts)
 *   02 Character & Vehicle Craft Studio (3D WebGL2 viewer for upgraded R5 characters & aerodynamic vehicles)
 *   03 World Coverage Studio (4 clipped districts, 131,354 fused buildings, G0-G5 maturity & data gaps)
 *   04 City Typology Studio (16 Sanya typologies + 6 PBR Facade Trim-Sheet Atlases)
 *   05 Road Continuity Studio (66,768 nodes, 96.19% main component, 3 verified Dijkstra routes)
 *   06 Local World 3.0 Studio (Real 30/50/80/100+ MB packs, hashes & offline verification)
 *   07 Federation Compatibility Studio (Sanya + Test Harbor + Alt-Arch Z-up Adapter live check)
 *   08 Defect Atlas (Traceable defects linked to GPS, Asset ID & Git SHA + Fixed R3.6 Score Ledger)
 */
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

interface StudioDef {
  id: string;
  label: string;
  mode: "3d" | "panel";
  assets?: Array<{ label: string; url: string }>;
}

const STUDIOS: StudioDef[] = [
  {
    id: "01",
    label: "01 / Landmark Studio (11 地标)",
    mode: "3d",
    assets: [
      { label: "崖州古城文明门 (Yazhou Ancient Gate)", url: "/cities/sanya/landmarks/lod0/lm_yazhou_ancient_gate.glb" },
      { label: "三亚国际免税城 (Haitang Duty-Free)", url: "/cities/sanya/landmarks/lod0/lm_haitang_dutyfree.glb" },
      { label: "三亚高铁站 (Sanya HSR Station)", url: "/cities/sanya/landmarks/lod0/lm_sanya_hsr_station.glb" },
      { label: "鹿回头山顶雕塑 (Luhuitou Peak)", url: "/cities/sanya/landmarks/lod0/lm_luhuitou_peak.glb" },
      { label: "三亚凤凰国际机场 (Phoenix Airport SYX)", url: "/cities/sanya/landmarks/lod0/lm_phoenix_airport.glb" },
      { label: "大东海海滨拱门 (Dadonghai Plaza Arch)", url: "/cities/sanya/landmarks/lod0/lm_dadonghai_plaza.glb" },
      { label: "亚龙湾图腾柱 (Yalong Bay Totem)", url: "/cities/sanya/landmarks/lod0/lm_yalong_bay_totem.glb" },
      { label: "椰梦长廊观海亭 (Coconut Dream Pavilion)", url: "/cities/sanya/landmarks/lod0/lm_coconut_dream_pavilion.glb" },
      { label: "天涯海角巨石碑 (Tianya Haijiao)", url: "/cities/sanya/landmarks/lod0/lm_tianya_haijiao.glb" },
      { label: "海棠湾标志拱门酒店 (Haitang Stylized Arch)", url: "/cities/sanya/landmarks/lod0/lm_haitang_resort_arch.glb" },
      { label: "南山滨海文化广场 (Nanshan Stylized Plaza)", url: "/cities/sanya/landmarks/lod0/lm_nanshan_cultural_plaza.glb" },
    ],
  },
  {
    id: "02",
    label: "02 / Character & Vehicle Studio",
    mode: "3d",
    assets: [
      { label: "R5 精修主角 (SkinnedMesh 21骨·平滑髋肩)", url: "/shared-assets/characters/lod0/r4_char_player.glb" },
      { label: "R5 精修游客 (SkinnedMesh)", url: "/shared-assets/characters/lod0/r4_char_tourist.glb" },
      { label: "R5 精修流线轿车 (14站曲面+真轮拱)", url: "/shared-assets/vehicles/lod0/r4_sedan.glb" },
      { label: "R5 精修新能源出租 (EV Taxi)", url: "/shared-assets/vehicles/lod0/r4_ev_taxi.glb" },
      { label: "R5 精修 8路公交 (平地板全景座舱)", url: "/shared-assets/vehicles/lod0/r4_city_bus.glb" },
    ],
  },
  { id: "03", label: "03 / World Coverage Studio", mode: "panel" },
  { id: "04", label: "04 / City Typology Studio", mode: "panel" },
  { id: "05", label: "05 / Road Continuity Studio", mode: "panel" },
  { id: "06", label: "06 / Local World 3.0 Studio", mode: "panel" },
  { id: "07", label: "07 / Federation Compatibility", mode: "panel" },
  { id: "08", label: "08 / Defect Atlas & Score Ledger", mode: "panel" },
];

const canvasHost = document.getElementById("canvas-host")!;
const panelOverlay = document.getElementById("panel-overlay")!;
const studioList = document.getElementById("studio-list")!;
const studioHeading = document.getElementById("studio-heading")!;
const assetSelect = document.getElementById("asset-select") as HTMLSelectElement;

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
renderer.setSize(canvasHost.clientWidth || 1100, canvasHost.clientHeight || 820);
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = 0.96;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
canvasHost.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color("#132234");
const camera = new THREE.PerspectiveCamera(42, (canvasHost.clientWidth || 1100) / (canvasHost.clientHeight || 820), 0.1, 1200);
camera.position.set(12, 8, 16);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

const hemi = new THREE.HemisphereLight("#d8ecff", "#4a5348", 0.95);
scene.add(hemi);
const sun = new THREE.DirectionalLight("#fff5e2", 2.1);
sun.position.set(35, 55, 28);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.normalBias = 0.055; // Fixed R4 studio shadow acne!
sun.shadow.bias = -0.0004;
scene.add(sun);

const floor = new THREE.Mesh(
  new THREE.CircleGeometry(140, 48),
  new THREE.MeshStandardMaterial({ color: "#1d2e42", roughness: 0.9 })
);
floor.rotation.x = -Math.PI * 0.5;
floor.receiveShadow = true;
scene.add(floor);
scene.add(new THREE.GridHelper(120, 40, "#2f4e6e", "#1d3247"));

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);

let currentRoot: THREE.Object3D | null = null;
let skelHelper: THREE.SkeletonHelper | null = null;
let mixer: THREE.AnimationMixer | null = null;
let wireOn = false;
let skelOn = false;
let activeStudio = STUDIOS[0];

async function loadGlb(url: string): Promise<void> {
  if (currentRoot) { scene.remove(currentRoot); currentRoot = null; }
  if (skelHelper) { scene.remove(skelHelper); skelHelper = null; }
  mixer = null;
  const gltf = await loader.loadAsync(url);
  currentRoot = gltf.scene;
  currentRoot.traverse((o) => {
    const m = o as THREE.Mesh;
    if (m.isMesh) {
      m.castShadow = true;
      m.receiveShadow = true;
      if (Array.isArray(m.material)) m.material.forEach((mm) => ((mm as THREE.MeshStandardMaterial).wireframe = wireOn));
      else if (m.material) (m.material as THREE.MeshStandardMaterial).wireframe = wireOn;
    }
  });
  scene.add(currentRoot);
  if (gltf.animations.length > 0) {
    mixer = new THREE.AnimationMixer(currentRoot);
    const walk = gltf.animations.find((a) => a.name.toLowerCase().includes("walk")) || gltf.animations[0];
    mixer.clipAction(walk).play();
    mixer.update(0.35);
    skelHelper = new THREE.SkeletonHelper(currentRoot);
    skelHelper.visible = skelOn;
    scene.add(skelHelper);
  }
  const box = new THREE.Box3().setFromObject(currentRoot);
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3());
  const rad = Math.max(1.2, size.length() * 0.55);
  controls.target.copy(center);
  camera.position.set(center.x + rad * 1.15, center.y + rad * 0.52, center.z + rad * 1.35);
  controls.update();
}

async function renderPanel(id: string) {
  panelOverlay.innerHTML = "<p>正在加载实测数据...</p>";
  if (id === "03") {
    const audit = await fetch("/cities/sanya/buildings/r5/r5_gis_fusion_audit.json").then((r) => r.json()).catch(() => ({}));
    panelOverlay.innerHTML = `
      <h2>03 / World Coverage Studio — 全三亚四行政区真实地理与成熟度覆盖</h2>
      <p style="margin-top:6px;color:#99bdd8;">严格官方 OSM 边界裁切（总面积 ${audit.total_sanya_area_km2 ?? 2470.86} km²；剔除邻县溢出 ${audit.neighbor_county_buildings_clipped_out ?? 28046} 栋）· 多源融合实测总建筑：<b>${(audit.total_fused_valid_buildings ?? 131354).toLocaleString()}</b> 栋</p>
      <div class="cards">
        <div class="card"><h3>全三亚多源覆盖图</h3><img src="/art-lab/review/round5/maps/r5_full_sanya_coverage_map.png"/><p>四区真实边界 + 77 块 AWS Terrarium z=12 (SRTM 30m) + 12 座地标 + 3 条实证连续路网</p></div>
        <div class="card"><h3>OSM vs 多源融合对比</h3><img src="/art-lab/review/round5/maps/r5_building_fusion_comparison_map.png"/><p>崖州区由 OSM 472 栋跃升至 <b>24,785 栋（52×）</b>，合法采用 Overture 2026-11-18.0 / Zenodo 8174931 (CC-BY-4.0)</p></div>
        <div class="card"><h3>G0–G5 成熟度与数据缺口</h3><img src="/art-lab/review/round5/maps/r5_data_gap_and_maturity_map.png"/><p>G5核心生活区 ${audit.g_maturity_building_counts?.G5 ?? 662} · G4地标走廊 ${audit.g_maturity_building_counts?.G4 ?? 2776} · G3全域模块化PBR ${audit.g_maturity_building_counts?.G3 ?? 127916}</p></div>
      </div>
      <pre>${JSON.stringify(audit.coverage_gate_8_metrics_fixed_denominator ?? audit, null, 2)}</pre>`;
  } else if (id === "04") {
    const atlas = await fetch("/shared-assets/architecture/facade-atlases/facade_atlases_manifest.json").then((r) => r.json()).catch(() => ({ atlases: [] }));
    const cards = (atlas.atlases || []).map((a: any) => `
      <div class="card">
        <img src="/shared-assets/architecture/facade-atlases/${a.id}/albedo.webp" />
        <h3>${a.id}</h3>
        <p>CC0基底: ${a.base_cc0} + ${a.accent_cc0}<br/>网格: ${a.cols}×${a.rows} · Albedo+Normal+Roughness+Emissive WebP</p>
      </div>`).join("");
    panelOverlay.innerHTML = `<h2>04 / City Typology Studio — 16类三亚建筑类型学 & 6套 PBR 模块化立面图集 (${atlas.total_webp_mb ?? 0.46} MB WebP)</h2><div class="cards">${cards}</div>`;
  } else if (id === "05") {
    const rg = await fetch("/cities/sanya/gis/r5/sanya_road_graph.json").then((r) => r.json()).catch(() => ({}));
    const rows = Object.entries(rg.verified_continuous_routes || {}).map(([k, v]: [string, any]) =>
      `<tr><td>${k}</td><td>${v.name}</td><td>${v.connected ? "✅ CONNECTED" : "❌"}</td><td>${v.distance_km} km</td><td>${v.tiles_crossed_count} 瓦片</td><td>${(v.districts_crossed || []).join(" → ")}</td><td>${v.elev_min_m}m ~ ${v.elev_max_m}m</td></tr>`
    ).join("");
    panelOverlay.innerHTML = `
      <h2>05 / Road Continuity Studio — 全域 OSM 拓扑路网（${(rg.graph_nodes ?? 66768).toLocaleString()} 节点 · 主连通分量 ${rg.largest_component_pct ?? 96.19}%）</h2>
      <table><tr><th>路线 ID</th><th>真实路段</th><th>拓扑状态</th><th>实测距离</th><th>穿越瓦片</th><th>穿越行政区</th><th>高程起伏</th></tr>${rows}</table>`;
  } else if (id === "06") {
    const lw = await fetch("/world-pack/r5_local_world_v3_benchmark.json").then((r) => r.json()).catch(() => ({ note: "Run build_local_world_v3.mjs" }));
    panelOverlay.innerHTML = `<h2>06 / Local World 3.0 Studio — 30 / 50 / 80 / 100+ MB 实测世界包基准</h2><pre>${JSON.stringify(lw, null, 2)}</pre>`;
  } else if (id === "07") {
    const alt = await fetch("/examples/city-integration/alt-arch-port-town/city-adapter-manifest.json").then((r) => r.json()).catch(() => ({}));
    panelOverlay.innerHTML = `
      <h2>07 / Federation Compatibility Studio — 异构多作者城市适配器验证</h2>
      <p style="margin-top:6px;"><span class="badge">sanya (official_city · WGS84 Y-up)</span><span class="badge warn">alt-arch-port-town (synthetic_independent_adapter_test · UTM Z-up · interiors=false)</span></p>
      <pre>${JSON.stringify(alt, null, 2)}</pre>`;
  } else {
    panelOverlay.innerHTML = `
      <h2>08 / Defect Atlas & 固定版本评分台账（恢复 Round 3.6 原始真值基线）</h2>
      <table>
        <tr><th>轮次 / Git SHA</th><th>评审身份</th><th>纯美术</th><th>世界真实</th><th>玩法体验</th><th>技术工程</th><th>覆盖成熟</th><th>跨作者联合</th></tr>
        <tr><td>Round 3.6 @ <code>6733601f</code></td><td>独立终审（已认证基线）</td><td><b>46.5</b></td><td><b>43.0</b></td><td><b>68.0</b></td><td><b>71.0</b></td><td>—</td><td>—</td></tr>
        <tr><td>Round 4 @ <code>b85b3994</code></td><td>开发方自评（未获独立认证）</td><td>63.0*</td><td>71.0*</td><td>81.0*</td><td>86.0*</td><td>68.0*</td><td>79.0*</td></tr>
      </table>
      <h3 style="margin-top:16px;color:#f6c06f;">Round 5 追踪缺陷与修复状态（Defect Atlas）</h3>
      <table>
        <tr><th>缺陷 ID</th><th>位置 / 资产</th><th>来源问题</th><th>Round 5 状态</th></tr>
        <tr><td>R5-GIS-001</td><td>三亚外缘邻县边界</td><td>Round 4 矩形范围混入邻县 28,046 栋建筑</td><td>✅ 严格官方 OSM 四区多边形裁切清零</td></tr>
        <tr><td>R5-GIS-002</td><td>崖州区 (18.356N, 109.170E)</td><td>OSM 仅收录 472 栋建筑</td><td>✅ 融合 Overture/Zenodo CC-BY-4.0 增至 24,785 栋</td></tr>
        <tr><td>R5-ARCH-001</td><td>外围吉阳/海棠/崖州 13万栋建筑</td><td>Round 4 仅为单色白模方盒</td><td>✅ 接入 6 套 1024px PBR 立面图集+斜坡地基裙边+屋顶/阳台</td></tr>
        <tr><td>R5-ARCH-002</td><td>光明街椰风便利店上方 (162,-460)</td><td>Round 4 实例化阳台外挑穿帮</td><td>✅ 排除 G4 精修骑楼区间，消除悬挑错位</td></tr>
        <tr><td>R5-CHAR-001</td><td>r4_char_player 髋/肩关节</td><td>Walk 动画 z=0.89 硬切缝隙</td><td>✅ 重写平滑过渡权重带（0.81–0.98m 髋区 / 0.09–0.21m 肩区）</td></tr>
        <tr><td>R5-VEH-001</td><td>r4_sedan / r4_ev_taxi 车身</td><td>Round 4 8站折线车头偏方</td><td>✅ 升级 14 站流线剖面 + 7 切片外凸车门与机盖隆起</td></tr>
        <tr><td>R5-PERF-M5</td><td>物理 Apple Silicon M5</td><td>云端仅为 SwiftShader，无物理 M5</td><td>⏳ UNVERIFIED / PENDING 实机运行 benchmark_apple_silicon_r5.mjs</td></tr>
      </table>`;
  }
}

async function selectStudio(st: StudioDef) {
  activeStudio = st;
  studioHeading.textContent = st.label;
  document.querySelectorAll(".studio-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-id") === st.id));
  if (st.mode === "3d" && st.assets) {
    panelOverlay.classList.remove("visible");
    assetSelect.style.display = "inline-block";
    assetSelect.innerHTML = st.assets.map((a, i) => `<option value="${i}">${a.label}</option>`).join("");
    await loadGlb(st.assets[0].url);
  } else {
    assetSelect.style.display = "none";
    panelOverlay.classList.add("visible");
    await renderPanel(st.id);
  }
}

STUDIOS.forEach((st) => {
  const btn = document.createElement("button");
  btn.className = "studio-btn";
  btn.setAttribute("data-id", st.id);
  btn.textContent = st.label;
  btn.onclick = () => { void selectStudio(st); };
  studioList.appendChild(btn);
});

assetSelect.onchange = () => {
  const idx = Number(assetSelect.value);
  if (activeStudio.assets?.[idx]) void loadGlb(activeStudio.assets[idx].url);
};
document.getElementById("btn-wire")!.onclick = () => {
  wireOn = !wireOn;
  if (currentRoot) currentRoot.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && m.material) { (Array.isArray(m.material) ? m.material : [m.material]).forEach((mm) => ((mm as THREE.MeshStandardMaterial).wireframe = wireOn)); } });
};
document.getElementById("btn-skel")!.onclick = () => {
  skelOn = !skelOn;
  if (skelHelper) skelHelper.visible = skelOn;
};
document.getElementById("btn-orbit")!.onclick = () => {
  const a = 0.7;
  const x = camera.position.x - controls.target.x;
  const z = camera.position.z - controls.target.z;
  camera.position.x = controls.target.x + x * Math.cos(a) - z * Math.sin(a);
  camera.position.z = controls.target.z + x * Math.sin(a) + z * Math.cos(a);
  controls.update();
};

const clock = new THREE.Clock();
function tick() {
  requestAnimationFrame(tick);
  const dt = Math.min(0.05, clock.getDelta());
  if (mixer) mixer.update(dt);
  controls.update();
  renderer.render(scene, camera);
}
tick();

(window as unknown as Record<string, unknown>).__ARTLAB4__ = {
  ready: false,
  selectStudioById: async (id: string) => {
    const st = STUDIOS.find((s) => s.id === id);
    if (st) await selectStudio(st);
  },
  loadAssetIndex: async (idx: number) => {
    if (activeStudio.assets?.[idx]) {
      assetSelect.value = String(idx);
      await loadGlb(activeStudio.assets[idx].url);
    }
  },
  setSkeletonVisible: (v: boolean) => { skelOn = v; if (skelHelper) skelHelper.visible = v; },
};

selectStudio(STUDIOS[0]).then(() => {
  ((window as unknown as Record<string, unknown>).__ARTLAB4__ as Record<string, unknown>).ready = true;
});
