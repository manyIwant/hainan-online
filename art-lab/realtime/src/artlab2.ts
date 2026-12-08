/**
 * HAINAN ONLINE · ROUND 3.5 — Art Lab 2.0 Real-Time Asset & Pipeline Inspector
 *
 * Loads the EXACT runtime Meshopt GLB production assets from `/world-pack/runtime-assets/glb/`
 * across 12 dedicated interactive labs (`01/Character` .. `12/Performance`) with orbit controls,
 * angle presets, 5 lighting presets, LOD0/LOD1 toggle, wireframe/normal/clay inspection,
 * live 15-pivot character & wheel animation, and live Project Local World compression telemetry.
 */
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { createContactShadowMesh, createMultiRoomWindowTexture } from "./game/rendering/substanceLighting";

interface AssetEntry {
  id: string;
  label: string;
  category: string;
  sourceBlend: string;
}

interface LabDef {
  id: string;
  title: string;
  subtitle: string;
  assets: AssetEntry[];
  mode?: "single" | "street_slice" | "day_night";
}

const LABS: LabDef[] = [
  {
    id: "01_Character",
    title: "01/Character",
    subtitle: "7 套雕塑级海南人物（15 关节骨骼 + 真实五官/服饰）",
    assets: [
      { id: "r35_char_player", label: "主角·海岛探索者", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
      { id: "r35_char_resident_m", label: "本地居民（男）", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
      { id: "r35_char_resident_f", label: "本地居民（女）", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
      { id: "r35_char_elder", label: "滨海晨练长者", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
      { id: "r35_char_vendor", label: "骑楼店主/清补凉阿婆", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
      { id: "r35_char_courier", label: "街区闪送骑手", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
      { id: "r35_char_tourist", label: "三亚湾旅拍游客", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
    ],
  },
  {
    id: "02_Vehicle",
    title: "02/Vehicle",
    subtitle: "7 套工业曲面载具（透明座舱 + 5辐轮毂 + 8路公交内舱）",
    assets: [
      { id: "r35_city_bus", label: "三亚 8 路滨海公交（含18座内舱）", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
      { id: "r35_sedan", label: "珍珠白滨海轿车", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
      { id: "r35_ev_taxi", label: "三亚新能源出租车", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
      { id: "r35_suv", label: "海蓝城市 SUV", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
      { id: "r35_scooter", label: "街区电动踏板车", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
      { id: "r35_bicycle", label: "椰梦长廊观海单车", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
      { id: "r35_yacht", label: "三亚湾观光游艇", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
    ],
  },
  {
    id: "03_Architecture",
    title: "03/Architecture",
    subtitle: "6 套南洋骑楼模块化建筑套件（半圆拱/百叶窗/花槽阳台/遮阳棚）",
    assets: [
      { id: "r35_qilou_arch_bay", label: "南洋骑楼半圆拱廊单元", category: "architecture", sourceBlend: "art-source/architecture/r35_arch_kit_master.blend" },
      { id: "r35_balcony_unit", label: "铁艺花槽三角梅阳台", category: "architecture", sourceBlend: "art-source/architecture/r35_arch_kit_master.blend" },
      { id: "r35_window_louver", label: "南洋绿木百叶窗组", category: "architecture", sourceBlend: "art-source/architecture/r35_arch_kit_master.blend" },
      { id: "r35_shop_awning", label: "骑楼波浪条纹遮阳棚", category: "architecture", sourceBlend: "art-source/architecture/r35_arch_kit_master.blend" },
      { id: "r35_ac_unit_hd", label: "高精度空调外机+支架", category: "architecture", sourceBlend: "art-source/architecture/r35_arch_kit_master.blend" },
      { id: "r35_rooftop_kit", label: "天台太阳能+不锈钢水塔", category: "architecture", sourceBlend: "art-source/architecture/r35_arch_kit_master.blend" },
    ],
  },
  {
    id: "04_Interior",
    title: "04/Interior",
    subtitle: "10 套高精室内家具与商业道具（消除占位方块感）",
    assets: [
      { id: "r35_cafe_table_set", label: "曲木咖啡桌椅与杯碟组", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_espresso_station", label: "双头商用咖啡机+甜点柜", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_store_gondola", label: "便利店双面满载货架", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_drink_cooler", label: "玻璃门冰镇冷饮展示柜", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_pos_counter", label: "竖条纹收银与咖啡吧台", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_dining_table_set", label: "大理石清补凉餐桌+满料碗", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_lobby_sofa_set", label: "公寓大堂软包沙发茶几组", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_potted_monstera", label: "热带龟背竹陶瓷盆栽", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_pendant_lamp", label: "编织藤艺暖光吊灯", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_hainan_lantern", label: "海南红金丝绸骨灯笼", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
    ],
  },
  {
    id: "05_Nature",
    title: "05/Nature",
    subtitle: "热带多物种乔木与街道设施（自然弯曲椰树/垂根榕树/榄仁树）",
    assets: [
      { id: "r35_coconut_palm_a", label: "三亚湾自然弯曲椰子树 A", category: "vegetation", sourceBlend: "art-source/vegetation/r35_nature_street_master.blend" },
      { id: "r35_coconut_palm_b", label: "三亚湾自然弯曲椰子树 B", category: "vegetation", sourceBlend: "art-source/vegetation/r35_nature_street_master.blend" },
      { id: "r35_banyan_tree", label: "大叶榕（带垂挂气生根）", category: "vegetation", sourceBlend: "art-source/vegetation/r35_nature_street_master.blend" },
      { id: "r35_terminalia_tree", label: "分层小叶榄仁树", category: "vegetation", sourceBlend: "art-source/vegetation/r35_nature_street_master.blend" },
      { id: "r35_street_bench", label: "铸铁卷花柚木长椅", category: "vegetation", sourceBlend: "art-source/vegetation/r35_nature_street_master.blend" },
      { id: "r35_street_lamp_hd", label: "双臂天鹅颈滨海路灯", category: "vegetation", sourceBlend: "art-source/vegetation/r35_nature_street_master.blend" },
      { id: "r35_traffic_signal_hd", label: "带遮阳罩智能红绿灯", category: "vegetation", sourceBlend: "art-source/vegetation/r35_nature_street_master.blend" },
      { id: "r35_street_bin_bollard", label: "分类垃圾桶与防撞柱", category: "vegetation", sourceBlend: "art-source/vegetation/r35_nature_street_master.blend" },
    ],
  },
  {
    id: "06_Material",
    title: "06/Material",
    subtitle: "PBR 材质通道检查（金属/漆面/玻璃/织物/木纹/风化）",
    assets: [
      { id: "r35_sedan", label: "车漆/镀铬/透明玻璃对比", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
      { id: "r35_espresso_station", label: "拉丝不锈钢/陶瓷/糕点", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_qilou_arch_bay", label: "暖灰泥/花岗岩柱础/线脚", category: "architecture", sourceBlend: "art-source/architecture/r35_arch_kit_master.blend" },
    ],
  },
  {
    id: "07_Lighting",
    title: "07/Lighting",
    subtitle: "北纬 18° 五时段真实光照校验（正午/多云/黄昏/暖中性夜/棚光）",
    assets: [
      { id: "r35_char_player", label: "人物皮肤与服装光照响应", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
      { id: "r35_city_bus", label: "大尺度载具材质光照响应", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
      { id: "r35_qilou_arch_bay", label: "骑楼拱廊阴影层次响应", category: "architecture", sourceBlend: "art-source/architecture/r35_arch_kit_master.blend" },
    ],
  },
  {
    id: "08_DayNight",
    title: "08/DayNight",
    subtitle: "昼夜交替与多房间渐进室内夜窗（彻底消除平贴发光黄块）",
    mode: "day_night",
    assets: [
      { id: "r35_qilou_arch_bay", label: "骑楼多房间窗格+暖色路灯夜景", category: "architecture", sourceBlend: "art-source/architecture/r35_arch_kit_master.blend" },
    ],
  },
  {
    id: "09_StreetSlice",
    title: "09/StreetSlice",
    subtitle: "综合街道微缩切片（人物+载具+骑楼+椰树+长椅+路灯同框比例校验）",
    mode: "street_slice",
    assets: [
      { id: "r35_street_slice_composite", label: "光明街骑楼综合实景切片", category: "composite", sourceBlend: "art-source/*/*.blend" },
    ],
  },
  {
    id: "10_Animation",
    title: "10/Animation",
    subtitle: "15 关节骨骼动作混合与车轮滚动/转向实时校验",
    assets: [
      { id: "r35_char_player", label: "主角 15 关节步态/慢跑/就坐", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
      { id: "r35_char_tourist", label: "旅拍游客关节动作", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
      { id: "r35_sedan", label: "轿车四轮滚动+前轮转向", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
    ],
  },
  {
    id: "11_LocalWorld",
    title: "11/LocalWorld",
    subtitle: "Project Local World 离线资源包、SHA-256 与 Meshopt/Draco 基准",
    assets: [
      { id: "r35_city_bus", label: "基准 #1: 8路公交 (Meshopt vs Draco)", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
      { id: "r35_store_gondola", label: "基准 #2: 满载货架 (Meshopt vs Draco)", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_char_player", label: "基准 #3: 主角模型 (Meshopt vs Draco)", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
    ],
  },
  {
    id: "12_Performance",
    title: "12/Performance",
    subtitle: "LOD0 vs LOD1 实时三角形、DrawCalls 与传输字节对比",
    assets: [
      { id: "r35_city_bus", label: "8路公交 — LOD0 vs LOD1 实时切换", category: "vehicles", sourceBlend: "art-source/vehicles/r35_vehicles_master.blend" },
      { id: "r35_char_tourist", label: "旅拍游客 — LOD0 vs LOD1 实时切换", category: "characters", sourceBlend: "art-source/characters/r35_characters_master.blend" },
      { id: "r35_store_gondola", label: "满载货架 — LOD0 vs LOD1 实时切换", category: "interiors", sourceBlend: "art-source/interiors/r35_interiors_master.blend" },
      { id: "r35_coconut_palm_a", label: "弯曲椰树 — LOD0 vs LOD1 实时切换", category: "vegetation", sourceBlend: "art-source/vegetation/r35_nature_street_master.blend" },
    ],
  },
];

async function bootArtLab2() {
  const viewport = document.getElementById("viewport")!;
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance", preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(viewport.clientWidth, viewport.clientHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.96;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  viewport.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#1a2b3a");

  const camera = new THREE.PerspectiveCamera(42, viewport.clientWidth / viewport.clientHeight, 0.08, 300);
  camera.position.set(3.2, 2.1, 4.4);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.target.set(0, 1.0, 0);

  // Studio + 18°N Tropical Lighting Rig
  const hemi = new THREE.HemisphereLight("#b8dcf5", "#6c5f50", 0.72);
  scene.add(hemi);

  const sun = new THREE.DirectionalLight("#fff6e8", 2.8);
  sun.position.set(8, 12, 7);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.near = 1;
  sun.shadow.camera.far = 45;
  const sc = 12;
  sun.shadow.camera.left = -sc;
  sun.shadow.camera.right = sc;
  sun.shadow.camera.top = sc;
  sun.shadow.camera.bottom = -sc;
  sun.shadow.bias = -0.0005;
  scene.add(sun);

  const rimLight = new THREE.DirectionalLight("#9ec4e8", 0.65);
  rimLight.position.set(-7, 6, -8);
  scene.add(rimLight);

  const warmPoint = new THREE.PointLight("#ffc478", 0, 18, 1.5);
  warmPoint.position.set(2.5, 4.5, 3.0);
  scene.add(warmPoint);

  // Clean architectural inspection turntable stage
  const stageGeo = new THREE.CylinderGeometry(9.5, 9.8, 0.2, 64);
  const stageMat = new THREE.MeshStandardMaterial({ color: "#323c46", roughness: 0.78, metalness: 0.08 });
  const stage = new THREE.Mesh(stageGeo, stageMat);
  stage.position.y = -0.1;
  stage.receiveShadow = true;
  scene.add(stage);

  const grid = new THREE.GridHelper(18, 18, 0x4f6d84, 0x2a3b49);
  grid.position.y = 0.004;
  scene.add(grid);

  const assetHolder = new THREE.Group();
  scene.add(assetHolder);

  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);

  // Load real asset registry, manifest & compression benchmark JSONs!
  let registryMap: Record<string, any> = {};
  try {
    const [regRes, manRes, benchRes] = await Promise.all([
      fetch("/world-pack/manifest/asset_registry_r35.json").then((r) => r.json()),
      fetch("/world-pack/manifest/world-pack-manifest.json").then((r) => r.json()),
      fetch("/world-pack/manifest/compression_benchmark.json").then((r) => r.json()),
    ]);
    for (const a of regRes.assets || []) registryMap[a.id] = a;
    document.getElementById("lw-ver")!.textContent = manRes.pack_version;
    document.getElementById("lw-size")!.textContent = `${manRes.total_files} 文件 / ${manRes.total_mb} MB`;
    if (manRes.texture_webp_migration) {
      const m = manRes.texture_webp_migration;
      document.getElementById("lw-webp")!.textContent = `${m.legacy_jpg_mb}→${m.packed_webp_mb} MB (-${m.saved_mb} MB)`;
    }
    const rows = (benchRes.comparisons || [])
      .map(
        (c: any) =>
          `<tr><td>${c.asset.replace("r35_", "")}</td><td>${Math.round(c.raw_bytes / 1024)}K</td><td><b>${Math.round(c.meshopt_bytes / 1024)}K</b> (-${c.meshopt_savings_pct}%)</td><td>${Math.round(c.draco_bytes / 1024)}K</td></tr>`
      )
      .join("");
    document.getElementById("bench-table")!.innerHTML = `
      <table class="table-mini" style="margin-top:6px;">
        <thead><tr><th>资产</th><th>Raw</th><th>Meshopt</th><th>Draco</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  } catch (e) {
    console.warn("[ArtLab2] telemetry json load note:", e);
  }

  let currentLab = LABS[0];
  let currentAsset = currentLab.assets[0];
  let currentLod: "lod0" | "lod1" = "lod0";
  let currentLight = "noon";
  let currentChannel: "pbr" | "normal" | "clay" = "pbr";
  let wireframe = false;
  let animState: "idle" | "walk" | "jog" | "sit" = "idle";
  let currentBounding = new THREE.Box3(new THREE.Vector3(-1, 0, -1), new THREE.Vector3(1, 2, 1));
  const originalMats = new Map<THREE.Mesh, THREE.Material | THREE.Material[]>();
  const normalMat = new THREE.MeshNormalMaterial();
  const clayMat = new THREE.MeshStandardMaterial({ color: "#c9c4bc", roughness: 0.72, metalness: 0.02 });
  const multiRoomTex = createMultiRoomWindowTexture();

  function applyLighting(preset: string) {
    currentLight = preset;
    document.querySelectorAll("#light-presets .ctrl-btn").forEach((b) => {
      b.classList.toggle("active", (b as HTMLElement).dataset.light === preset);
    });
    if (preset === "noon") {
      scene.background = new THREE.Color("#7cb8e4");
      sun.color.set("#fff7ea"); sun.intensity = 3.1; sun.position.set(7, 15, 6);
      hemi.color.set("#a8d4f5"); hemi.groundColor.set("#857560"); hemi.intensity = 0.68;
      rimLight.intensity = 0.45; warmPoint.intensity = 0;
    } else if (preset === "overcast") {
      scene.background = new THREE.Color("#9aa6b2");
      sun.color.set("#eef2f6"); sun.intensity = 0.65; sun.position.set(4, 14, 4);
      hemi.color.set("#cdd6de"); hemi.groundColor.set("#5c6166"); hemi.intensity = 1.15;
      rimLight.intensity = 0.35; warmPoint.intensity = 0;
    } else if (preset === "dusk") {
      scene.background = new THREE.Color("#564860");
      sun.color.set("#ff934a"); sun.intensity = 2.6; sun.position.set(-12, 4.5, 8);
      hemi.color.set("#7c84b5"); hemi.groundColor.set("#4d3a2c"); hemi.intensity = 0.56;
      rimLight.color.set("#ffd099"); rimLight.intensity = 0.55; warmPoint.intensity = 2.2;
    } else if (preset === "night") {
      // Warm-neutral tropical twilight (zero cobalt-blue wash!)
      scene.background = new THREE.Color("#141c28");
      sun.color.set("#c0cbd8"); sun.intensity = 0.52; sun.position.set(-8, 10, -7);
      hemi.color.set("#2b3647"); hemi.groundColor.set("#3d3026"); hemi.intensity = 0.54;
      rimLight.color.set("#8ea4be"); rimLight.intensity = 0.35; warmPoint.intensity = 8.5;
    } else {
      scene.background = new THREE.Color("#252d36");
      sun.color.set("#ffffff"); sun.intensity = 2.4; sun.position.set(8, 11, 9);
      hemi.color.set("#d8e0e8"); hemi.groundColor.set("#444a52"); hemi.intensity = 0.85;
      rimLight.color.set("#d0e4ff"); rimLight.intensity = 0.75; warmPoint.intensity = 0;
    }
  }

  function applyChannelAndWireframe() {
    assetHolder.traverse((o) => {
      if (!(o as THREE.Mesh).isMesh) return;
      const m = o as THREE.Mesh;
      if (m.name === "ContactShadowAO") return;
      const orig = originalMats.get(m);
      if (!orig) return;
      if (currentChannel === "normal") {
        m.material = normalMat;
      } else if (currentChannel === "clay") {
        m.material = clayMat;
      } else {
        m.material = orig;
      }
      const list = Array.isArray(m.material) ? m.material : [m.material];
      for (const mat of list) {
        if ("wireframe" in mat) (mat as THREE.MeshStandardMaterial).wireframe = wireframe;
      }
    });
  }

  function fitCamera(preset = "hero") {
    const size = new THREE.Vector3();
    const center = new THREE.Vector3();
    currentBounding.getSize(size);
    currentBounding.getCenter(center);
    const vFovRad = THREE.MathUtils.degToRad(camera.fov);
    const tanHalfV = Math.tan(vFovRad * 0.5);
    const tanHalfH = tanHalfV * Math.max(0.8, camera.aspect);
    const fitH = (size.y * 0.56) / tanHalfV;
    const fitW = (Math.max(size.x, size.z) * 0.56) / tanHalfH;
    const radius = Math.max(0.85, size.length() * 0.52);
    const dist = Math.max(fitH, fitW, radius * 1.35) * 1.32;

    document.querySelectorAll("#cam-presets .ctrl-btn").forEach((b) => {
      b.classList.toggle("active", (b as HTMLElement).dataset.cam === preset);
    });

    controls.target.set(center.x, center.y + size.y * 0.02, center.z);
    if (preset === "front") {
      camera.position.set(center.x, center.y + size.y * 0.08, center.z + dist);
    } else if (preset === "side") {
      camera.position.set(center.x + dist, center.y + size.y * 0.08, center.z);
    } else if (preset === "rear") {
      camera.position.set(center.x, center.y + size.y * 0.08, center.z - dist);
    } else if (preset === "close") {
      camera.position.set(center.x + dist * 0.34, center.y + size.y * 0.16, center.z + dist * 0.50);
    } else {
      camera.position.set(center.x + dist * 0.62, center.y + size.y * 0.16, center.z + dist * 0.80);
    }
    controls.update();
  }

  function clearStage() {
    while (assetHolder.children.length > 0) assetHolder.remove(assetHolder.children[0]);
    originalMats.clear();
  }

  async function loadGlbClean(id: string, lod: "lod0" | "lod1"): Promise<THREE.Group> {
    const gltf = await loader.loadAsync(`/world-pack/runtime-assets/glb/${lod}/${id}.glb`);
    const root = gltf.scene;
    root.rotation.y = Math.PI;
    root.traverse((o) => {
      if (!(o as THREE.Mesh).isMesh) return;
      const m = o as THREE.Mesh;
      m.castShadow = true;
      m.receiveShadow = true;
      if (m.material instanceof THREE.MeshStandardMaterial) {
        if (/Glass_Cabin/i.test(m.material.name)) {
          m.material.transparent = true;
          m.material.opacity = 0.45;
          m.material.roughness = 0.06;
          m.material.depthWrite = false;
        }
      }
      originalMats.set(m, m.material);
    });
    return root;
  }

  function updateMetricsPanel(id: string, sourceBlend: string) {
    let tris = 0;
    let meshes = 0;
    const matSet = new Set<string>();
    assetHolder.traverse((o) => {
      if (!(o as THREE.Mesh).isMesh || o.name === "ContactShadowAO") return;
      meshes++;
      const g = (o as THREE.Mesh).geometry;
      tris += g.index ? g.index.count / 3 : (g.attributes.position?.count || 0) / 3;
      const ms = Array.isArray((o as THREE.Mesh).material) ? ((o as THREE.Mesh).material as THREE.Material[]) : [(o as THREE.Mesh).material as THREE.Material];
      for (const mat of ms) if (mat) matSet.add(mat.uuid);
    });
    const sz = new THREE.Vector3();
    currentBounding.getSize(sz);
    const reg = registryMap[id];
    document.getElementById("m-id")!.textContent = id;
    document.getElementById("m-lod")!.textContent = currentLod.toUpperCase();
    document.getElementById("m-bytes")!.textContent = reg
      ? `${Math.round((currentLod === "lod0" ? reg.lod0_bytes : reg.lod1_bytes) / 1024)} KB (raw ${Math.round(reg.raw_bytes / 1024)} KB)`
      : "组合切片";
    const savPct = reg ? Math.round((1 - reg.lod0_bytes / Math.max(1, reg.raw_bytes)) * 1000) / 10 : 0;
    document.getElementById("m-save")!.textContent = reg ? `-${savPct}% (Meshopt)` : "--";
    document.getElementById("m-tris")!.textContent = Math.round(tris).toLocaleString();
    document.getElementById("m-nodes")!.textContent = `${meshes} 网格 / ${matSet.size} 材质`;
    document.getElementById("m-size")!.textContent = `${sz.x.toFixed(2)}×${sz.y.toFixed(2)}×${sz.z.toFixed(2)} m`;
    document.getElementById("m-src")!.textContent = sourceBlend.split("/").slice(-2).join("/");
  }

  async function displayCurrentSelection() {
    clearStage();
    document.getElementById("badge-title")!.textContent = currentLab.title;
    document.getElementById("badge-sub")!.textContent = `${currentAsset.label} (${currentLod.toUpperCase()})`;

    if (currentLab.mode === "street_slice") {
      // Integrated Street Slice: Qilou Bay + Awning + Balcony + Player + Vendor + Sedan + Bench + Lamp + Coconut Palm!
      const items: Array<{ id: string; pos: [number, number, number]; yaw?: number }> = [
        { id: "r35_qilou_arch_bay", pos: [-1.8, 0, -2.5], yaw: Math.PI },
        { id: "r35_qilou_arch_bay", pos: [1.8, 0, -2.5], yaw: Math.PI },
        { id: "r35_shop_awning", pos: [0, 2.75, -2.4], yaw: Math.PI },
        { id: "r35_balcony_unit", pos: [0, 4.1, -2.4], yaw: Math.PI },
        { id: "r35_window_louver", pos: [-1.8, 4.2, -2.4], yaw: Math.PI },
        { id: "r35_ac_unit_hd", pos: [2.6, 4.3, -2.35], yaw: Math.PI },
        { id: "r35_char_player", pos: [-1.4, 0, -0.4], yaw: Math.PI * 0.85 },
        { id: "r35_char_vendor", pos: [0.9, 0, -0.8], yaw: Math.PI * 1.15 },
        { id: "r35_sedan", pos: [1.2, 0, 2.5], yaw: Math.PI * 0.5 },
        { id: "r35_street_bench", pos: [-3.4, 0, -0.6], yaw: Math.PI },
        { id: "r35_street_lamp_hd", pos: [4.2, 0, 0.2], yaw: 0 },
        { id: "r35_coconut_palm_a", pos: [-5.2, 0, 1.4], yaw: 0.4 },
      ];
      const loaded = await Promise.all(items.map((it) => loadGlbClean(it.id, currentLod)));
      loaded.forEach((g, idx) => {
        g.position.set(...items[idx].pos);
        if (items[idx].yaw !== undefined) g.rotation.y = items[idx].yaw!;
        assetHolder.add(g);
      });
      assetHolder.add(createContactShadowMesh(2.2, 4.9, 0.62, 0.02).translateX(1.2).translateZ(2.5));
    } else if (currentLab.mode === "day_night") {
      // Multi-room night window wall + Qilou bay + street lamp + warm light!
      const [arch, balcony, lamp, car] = await Promise.all([
        loadGlbClean("r35_qilou_arch_bay", currentLod),
        loadGlbClean("r35_balcony_unit", currentLod),
        loadGlbClean("r35_street_lamp_hd", currentLod),
        loadGlbClean("r35_ev_taxi", currentLod),
      ]);
      arch.position.set(0, 0, -1.8);
      balcony.position.set(0, 4.1, -1.65);
      lamp.position.set(3.2, 0, 0.8);
      car.position.set(-0.6, 0, 2.2);
      car.rotation.y = Math.PI * 0.5;
      const wall = new THREE.Mesh(
        new THREE.BoxGeometry(5.6, 6.8, 0.4),
        new THREE.MeshStandardMaterial({ color: "#dfd6c7", roughness: 0.84 })
      );
      wall.position.set(0, 3.4, -2.1);
      const winPlane = new THREE.Mesh(
        new THREE.PlaneGeometry(4.4, 2.6),
        new THREE.MeshStandardMaterial({
          map: multiRoomTex,
          emissiveMap: multiRoomTex,
          emissive: new THREE.Color("#ffe3b8"),
          emissiveIntensity: 1.35,
          roughness: 0.14,
        })
      );
      winPlane.position.set(0, 5.1, -1.88);
      originalMats.set(wall, wall.material);
      originalMats.set(winPlane, winPlane.material);
      assetHolder.add(arch, balcony, lamp, car, wall, winPlane);
      applyLighting("night");
    } else {
      const g = await loadGlbClean(currentAsset.id, currentLod);
      assetHolder.add(g);
      const box = new THREE.Box3().setFromObject(g);
      const sz = new THREE.Vector3();
      box.getSize(sz);
      assetHolder.add(createContactShadowMesh(Math.max(0.8, sz.x * 1.15), Math.max(0.8, sz.z * 1.15), 0.55, 0.015));
    }

    currentBounding = new THREE.Box3().setFromObject(assetHolder);
    applyChannelAndWireframe();
    fitCamera("hero");
    updateMetricsPanel(currentAsset.id, currentAsset.sourceBlend);
  }

  // Render Lab & Asset Buttons
  const labContainer = document.getElementById("lab-buttons")!;
  const assetContainer = document.getElementById("asset-buttons")!;

  function renderAssetButtons() {
    assetContainer.innerHTML = "";
    for (const a of currentLab.assets) {
      const btn = document.createElement("button");
      btn.className = "asset-btn" + (a.id === currentAsset.id ? " active" : "");
      btn.textContent = a.label;
      btn.onclick = () => {
        currentAsset = a;
        renderAssetButtons();
        displayCurrentSelection();
      };
      assetContainer.appendChild(btn);
    }
  }

  function selectLab(labId: string) {
    const found = LABS.find((l) => l.id === labId) || LABS[0];
    currentLab = found;
    currentAsset = found.assets[0];
    labContainer.querySelectorAll(".lab-btn").forEach((b) => {
      b.classList.toggle("active", (b as HTMLElement).dataset.lab === found.id);
    });
    renderAssetButtons();
    displayCurrentSelection();
  }

  for (const lab of LABS) {
    const b = document.createElement("button");
    b.className = "lab-btn" + (lab.id === currentLab.id ? " active" : "");
    b.dataset.lab = lab.id;
    b.textContent = lab.title;
    b.onclick = () => selectLab(lab.id);
    labContainer.appendChild(b);
  }

  // Wire Inspector Controls
  document.querySelectorAll("#cam-presets .ctrl-btn").forEach((b) => {
    (b as HTMLButtonElement).onclick = () => fitCamera((b as HTMLElement).dataset.cam || "hero");
  });
  document.querySelectorAll("#light-presets .ctrl-btn").forEach((b) => {
    (b as HTMLButtonElement).onclick = () => applyLighting((b as HTMLElement).dataset.light || "noon");
  });
  document.getElementById("btn-lod0")!.onclick = () => {
    currentLod = "lod0";
    document.getElementById("btn-lod0")!.classList.add("active");
    document.getElementById("btn-lod1")!.classList.remove("active");
    displayCurrentSelection();
  };
  document.getElementById("btn-lod1")!.onclick = () => {
    currentLod = "lod1";
    document.getElementById("btn-lod1")!.classList.add("active");
    document.getElementById("btn-lod0")!.classList.remove("active");
    displayCurrentSelection();
  };
  document.getElementById("btn-wire")!.onclick = (e) => {
    wireframe = !wireframe;
    (e.target as HTMLElement).classList.toggle("active", wireframe);
    applyChannelAndWireframe();
  };
  document.querySelectorAll("#channel-presets .ctrl-btn").forEach((b) => {
    (b as HTMLButtonElement).onclick = () => {
      currentChannel = ((b as HTMLElement).dataset.ch as "pbr" | "normal" | "clay") || "pbr";
      document.querySelectorAll("#channel-presets .ctrl-btn").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      applyChannelAndWireframe();
    };
  });
  document.querySelectorAll("#anim-presets .ctrl-btn").forEach((b) => {
    (b as HTMLButtonElement).onclick = () => {
      animState = ((b as HTMLElement).dataset.anim as "idle" | "walk" | "jog" | "sit") || "idle";
      document.querySelectorAll("#anim-presets .ctrl-btn").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
    };
  });
  const hourSlider = document.getElementById("hour-slider") as HTMLInputElement;
  hourSlider.oninput = () => {
    const h = parseFloat(hourSlider.value);
    const hh = Math.floor(h);
    const mm = Math.round((h - hh) * 60);
    document.getElementById("hour-val")!.textContent = `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
    if (h < 6 || h >= 19.5) applyLighting("night");
    else if (h < 8 || h >= 17.2) applyLighting("dusk");
    else applyLighting("noon");
  };

  window.addEventListener("resize", () => {
    renderer.setSize(viewport.clientWidth, viewport.clientHeight);
    camera.aspect = viewport.clientWidth / viewport.clientHeight;
    camera.updateProjectionMatrix();
  });

  // Boot initial selection (supports ?lab=02_Vehicle&asset=r35_city_bus&light=noon&cam=hero URL params!)
  const params = new URLSearchParams(window.location.search);
  const initLabId = params.get("lab") || "01_Character";
  const initLight = params.get("light") || "noon";
  applyLighting(initLight);
  renderAssetButtons();
  selectLab(initLabId);
  if (params.get("asset")) {
    const foundA = currentLab.assets.find((a) => a.id === params.get("asset"));
    if (foundA) {
      currentAsset = foundA;
      renderAssetButtons();
      await displayCurrentSelection();
    }
  }

  // Live animation & FPS telemetry loop
  let prevMs = performance.now();
  let phase = 0;
  let fpsAccum = 0;
  let fpsFrames = 0;
  const perfEl = document.getElementById("vp-perf")!;

  function tick(now: number) {
    requestAnimationFrame(tick);
    const dt = Math.min(0.05, (now - prevMs) / 1000);
    prevMs = now;
    phase += dt * (animState === "jog" ? 9.5 : animState === "walk" ? 5.8 : 1.6);

    // Live 15-pivot character preview & wheel spin preview!
    assetHolder.traverse((o) => {
      if (o.name === "Thigh_L") o.rotation.x = animState === "sit" ? 1.4 : animState === "idle" ? 0 : Math.sin(phase) * (animState === "jog" ? 0.65 : 0.42);
      else if (o.name === "Thigh_R") o.rotation.x = animState === "sit" ? 1.4 : animState === "idle" ? 0 : -Math.sin(phase) * (animState === "jog" ? 0.65 : 0.42);
      else if (o.name === "Shin_L") o.rotation.x = animState === "sit" ? -1.35 : animState === "idle" ? 0 : -Math.max(0, -Math.cos(phase)) * 0.7;
      else if (o.name === "Shin_R") o.rotation.x = animState === "sit" ? -1.35 : animState === "idle" ? 0 : -Math.max(0, Math.cos(phase)) * 0.7;
      else if (o.name === "UpperArm_L") o.rotation.x = animState === "idle" ? Math.sin(phase) * 0.04 : -Math.sin(phase) * 0.45;
      else if (o.name === "UpperArm_R") o.rotation.x = animState === "idle" ? -Math.sin(phase) * 0.04 : Math.sin(phase) * 0.45;
      else if (o.name === "Wheel_FL" || o.name === "Wheel_FR" || o.name === "Wheel_RL" || o.name === "Wheel_RR") {
        if (animState === "walk" || animState === "jog") {
          o.rotation.x -= dt * (animState === "jog" ? 7.0 : 3.5);
          if (o.name === "Wheel_FL" || o.name === "Wheel_FR") o.rotation.y = Math.sin(phase * 0.35) * 0.32;
        }
      }
    });

    controls.update();
    renderer.render(scene, camera);

    fpsAccum += dt;
    fpsFrames++;
    if (fpsAccum >= 0.4) {
      const fps = Math.round(fpsFrames / fpsAccum);
      perfEl.textContent = `FPS ${fps} · DrawCalls ${renderer.info.render.calls} · Tris ${renderer.info.render.triangles.toLocaleString()}`;
      fpsAccum = 0;
      fpsFrames = 0;
    }
  }
  requestAnimationFrame(tick);

  // Automation handle for Playwright verification & 4K board screenshots
  (window as any).__ARTLAB2__ = {
    ready: true,
    labs: LABS.map((l) => l.id),
    async select(labId: string, assetId?: string, lod: "lod0" | "lod1" = "lod0", light = "noon", cam = "hero") {
      currentLod = lod;
      const found = LABS.find((l) => l.id === labId) || LABS[0];
      currentLab = found;
      currentAsset = assetId ? found.assets.find((a) => a.id === assetId) || found.assets[0] : found.assets[0];
      labContainer.querySelectorAll(".lab-btn").forEach((b) => b.classList.toggle("active", (b as HTMLElement).dataset.lab === found.id));
      renderAssetButtons();
      applyLighting(light);
      await displayCurrentSelection();
      fitCamera(cam);
      renderer.render(scene, camera);
      return { lab: currentLab.id, asset: currentAsset.id, lod: currentLod, calls: renderer.info.render.calls, tris: renderer.info.render.triangles };
    },
    setWireframe(v: boolean) {
      wireframe = v;
      applyChannelAndWireframe();
      renderer.render(scene, camera);
    },
    setChannel(ch: "pbr" | "normal" | "clay") {
      currentChannel = ch;
      applyChannelAndWireframe();
      renderer.render(scene, camera);
    },
    setAnim(a: "idle" | "walk" | "jog" | "sit") {
      animState = a;
    },
  };
}

bootArtLab2().catch((err) => console.error("[ArtLab2] boot failed:", err));
