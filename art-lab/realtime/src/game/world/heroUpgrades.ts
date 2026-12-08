import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import type { CityAabb, CityManifest } from "../../city/types";
import type { TerrainSystem } from "../../city/terrain";
import type { MasterMaterialLibrary } from "../../city/materials";
import type { BusStopDef, ExpansionDataset, ExpansionSectorData } from "../core/types";
import { cloneR35Asset, getCachedR35Template, type R35AssetId } from "../assets/r35AssetLibrary";
import { createContactShadowMesh } from "../rendering/substanceLighting";

export interface HeroUpgradesSystem {
  group: THREE.Group;
  busStops: BusStopDef[];
  coconutStallPos: THREE.Vector3;
  yachtPierPos: THREE.Vector3;
  musicStagePos: THREE.Vector3;
  bikeRackPos: THREE.Vector3;
  benchSeats: Array<{ id: string; pos: [number, number, number]; yaw: number; label: string }>;
  plaques: Array<{ id: string; title: string; body: string; pos: [number, number, number] }>;
  expansion: ExpansionDataset | null;
  getActiveExpansionAabbs: () => CityAabb[];
  getExpansionStats: () => { totalSectors: number; activeSectors: number; explorableKm2: number };
  setWeekendMarketVisible: (visible: boolean) => void;
  setSunsetMusicActive: (active: boolean) => void;
  updateTrafficSignals: (phases: Record<string, string>) => void;
  update: (playerPos: THREE.Vector3, nightFactor: number, elapsedSec: number) => void;
  dispose: () => void;
}

function makeBusSignTexture(stopName: string): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 160;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = "#0e4d82";
  ctx.fillRect(0, 0, 256, 56);
  ctx.fillStyle = "#f4f7fb";
  ctx.fillRect(0, 56, 256, 104);
  ctx.strokeStyle = "#0e4d82";
  ctx.lineWidth = 6;
  ctx.strokeRect(3, 3, 250, 154);

  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 26px 'Noto Sans SC', sans-serif";
  ctx.textAlign = "center";
  ctx.fillText("三亚 8路 滨海线", 128, 36);

  ctx.fillStyle = "#10283c";
  ctx.font = "bold 28px 'Noto Sans SC', sans-serif";
  ctx.fillText(stopName, 128, 102);

  ctx.fillStyle = "#2b6b8f";
  ctx.font = "18px 'Noto Sans SC', sans-serif";
  ctx.fillText("按 E 查看实时到站", 128, 138);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeRadialLampPoolTexture(): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 128;
  const ctx = c.getContext("2d")!;
  const g = ctx.createRadialGradient(64, 64, 4, 64, 64, 62);
  g.addColorStop(0.0, "rgba(255, 210, 130, 0.95)");
  g.addColorStop(0.42, "rgba(255, 185, 95, 0.45)");
  g.addColorStop(1.0, "rgba(255, 165, 70, 0.0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export async function createHeroUpgradesSystem(
  manifest: CityManifest,
  terrain: TerrainSystem,
  mats: MasterMaterialLibrary,
  csmSetup: (m: THREE.Material) => void
): Promise<HeroUpgradesSystem> {
  const group = new THREE.Group();
  group.name = "R3_HeroCityUpgrades";
  const disposables: Array<{ dispose: () => void }> = [];

  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);

  const mkMat = (hex: string, rough = 0.72, metal = 0.05, emHex?: string, emInt = 0) => {
    const m = new THREE.MeshStandardMaterial({
      color: new THREE.Color(hex),
      roughness: rough,
      metalness: metal,
      emissive: emHex ? new THREE.Color(emHex) : new THREE.Color("#000000"),
      emissiveIntensity: emInt,
    });
    csmSetup(m);
    disposables.push(m);
    return m;
  };

  // 1. Zebra Crosswalks at Both Real Signalized Intersections!
  const stripeMat = mkMat("#ebeae4", 0.78, 0.0);
  const addCrosswalk = (cx: number, cz: number, yaw: number, widthM: number) => {
    const g = new THREE.Group();
    g.position.set(cx, 2.13, cz);
    g.rotation.y = yaw;
    const count = Math.max(4, Math.floor(widthM / 1.15));
    const stripeGeo = new THREE.PlaneGeometry(0.55, 3.2);
    stripeGeo.rotateX(-Math.PI * 0.5);
    disposables.push(stripeGeo);
    for (let i = 0; i < count; i++) {
      const m = new THREE.Mesh(stripeGeo, stripeMat);
      m.position.x = (i - (count - 1) * 0.5) * 1.12;
      m.receiveShadow = true;
      g.add(m);
    }
    group.add(g);
  };
  // Intersection 1: Guangming St x Shengli Rd (203.2, -448.0)
  addCrosswalk(193.5, -447.0, Math.PI * 0.5, 10.0);
  addCrosswalk(213.0, -449.5, Math.PI * 0.5, 10.0);
  addCrosswalk(203.0, -438.5, 0.0, 11.0);
  addCrosswalk(203.2, -458.0, 0.0, 11.0);
  // Intersection 2: Guangming St x Sanya Bay Rd (29.8, -426.1)
  addCrosswalk(40.5, -427.5, Math.PI * 0.5, 10.0);
  addCrosswalk(29.8, -416.5, 0.0, 11.5);
  addCrosswalk(29.5, -436.0, 0.0, 11.5);

  // 2. Signed Route 8 Bus Stops (4 real stops along Guangming St & Sanya Bay Rd)
  const busStops: BusStopDef[] = [
    { id: "stop_guangming_east", name: "光明街东·海景公寓站", pos: [215.5, 2.04, -452.5], yaw: 0.16, routeIndex: 0 },
    { id: "stop_guangming_qilou", name: "光明街骑楼商业站", pos: [148.0, 2.04, -440.5], yaw: 0.16, routeIndex: 1 },
    { id: "stop_sanyabay_gate", name: "三亚湾路口·海风站", pos: [44.5, 2.04, -429.5], yaw: 0.22, routeIndex: 2 },
    { id: "stop_coconut_promenade", name: "椰梦长廊观海站", pos: [42.0, 2.04, -396.0], yaw: 1.72, routeIndex: 3 },
  ];

  const poleMat = mkMat("#2a3b4c", 0.35, 0.72);
  for (const st of busStops) {
    const sg = new THREE.Group();
    sg.position.set(st.pos[0], st.pos[1], st.pos[2]);
    sg.rotation.y = st.yaw;
    const poleGeo = new THREE.CylinderGeometry(0.06, 0.06, 2.9, 10);
    disposables.push(poleGeo);
    const pole = new THREE.Mesh(poleGeo, poleMat);
    pole.position.y = 1.45;
    sg.add(pole);

    const signTex = makeBusSignTexture(st.name);
    disposables.push(signTex);
    const signMat = new THREE.MeshStandardMaterial({
      map: signTex,
      roughness: 0.35,
      emissiveMap: signTex,
      emissive: new THREE.Color("#ffffff"),
      emissiveIntensity: 0.18,
    });
    disposables.push(signMat);
    const boardGeo = new THREE.BoxGeometry(1.15, 0.72, 0.08);
    disposables.push(boardGeo);
    const board = new THREE.Mesh(boardGeo, signMat);
    board.position.set(0, 2.42, 0);
    sg.add(board);
    group.add(sg);
  }

  // 3. Hainan Coconut & Fruit Stall + Weekend Coastal Market Stalls
  const coconutStallPos = new THREE.Vector3(6.0, 2.04, -412.0);
  const marketGroup = new THREE.Group();
  marketGroup.name = "R3_WeekendMarket";
  group.add(marketGroup);

  try {
    const gltf = await loader.loadAsync("/art-lab/round3/assets/glb/r3_coconut_stall.glb");
    gltf.scene.position.copy(coconutStallPos);
    gltf.scene.rotation.y = -0.35;
    gltf.scene.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
      }
    });
    group.add(gltf.scene);

    // 2 additional weekend market pop-up stalls (toggled by DynamicEventSystem)
    for (const [mx, mz, myaw] of [
      [-12.0, -418.0, -0.45],
      [-2.0, -396.0, -0.25],
    ]) {
      const clone = gltf.scene.clone(true);
      clone.position.set(mx, Math.max(1.25, terrain.sampleGroundHeight(mx, mz)), mz);
      clone.rotation.y = myaw;
      marketGroup.add(clone);
    }
  } catch (err) {
    console.warn("[heroUpgrades] coconut stall load fallback:", err);
  }
  marketGroup.visible = false;

  // 4. Sanya Bay Sightseeing Yacht Timber Pier (-38,-402) -> (-58,-396)
  const yachtPierPos = new THREE.Vector3(-56.0, 1.18, -396.0);
  const woodMat = mkMat("#8f6239", 0.78, 0.0);
  const pierGroup = new THREE.Group();
  const deckGeo = new THREE.BoxGeometry(24.0, 0.22, 3.6);
  disposables.push(deckGeo);
  const deck = new THREE.Mesh(deckGeo, woodMat);
  deck.position.set(-47.5, 1.16, -399.0);
  deck.rotation.y = -0.24;
  deck.castShadow = true;
  deck.receiveShadow = true;
  pierGroup.add(deck);
  // Pier pilings into water
  const pilingGeo = new THREE.CylinderGeometry(0.14, 0.14, 3.6, 10);
  disposables.push(pilingGeo);
  for (let pi = 0; pi < 6; pi++) {
    const t = pi / 5;
    const px = -37.0 - t * 21.0;
    const pz = -401.5 + t * 5.0;
    for (const side of [-1.5, 1.5]) {
      const p = new THREE.Mesh(pilingGeo, poleMat);
      p.position.set(px, -0.45, pz + side);
      pierGroup.add(p);
    }
  }
  // Pier bollards & warm lantern posts
  const pierLanternMat = mkMat("#fff2d6", 0.2, 0.0, "#ffcf7c", 1.8);
  for (const [lx, lz] of [[-42, -399.5], [-55, -396.4]]) {
    const lp = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 2.2, 8), poleMat);
    lp.position.set(lx, 2.25, lz);
    pierGroup.add(lp);
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 8), pierLanternMat);
    bulb.position.set(lx, 3.4, lz);
    pierGroup.add(bulb);
  }
  group.add(pierGroup);

  // 5. Sunset Beach Acoustic Music Stage (near Sanya Bay boardwalk)
  const musicStagePos = new THREE.Vector3(-25.0, 1.24, -405.0);
  const musicGroup = new THREE.Group();
  musicGroup.position.copy(musicStagePos);
  const stageDeck = new THREE.Mesh(new THREE.BoxGeometry(5.2, 0.24, 3.6), woodMat);
  stageDeck.position.y = 0.12;
  stageDeck.receiveShadow = true;
  musicGroup.add(stageDeck);
  const stageLampMat = mkMat("#ffe2a8", 0.2, 0.0, "#ffaa44", 0.2);
  for (const sx of [-2.3, 2.3]) {
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 2.4, 8), poleMat);
    post.position.set(sx, 1.2, -1.5);
    musicGroup.add(post);
    const orb = new THREE.Mesh(new THREE.SphereGeometry(0.14, 10, 8), stageLampMat);
    orb.position.set(sx, 2.45, -1.5);
    musicGroup.add(orb);
  }
  group.add(musicGroup);

  // 6. Night Radial Streetlamp Light Pools (AD P1 remediation!)
  const poolTex = makeRadialLampPoolTexture();
  disposables.push(poolTex);
  const poolMat = new THREE.MeshBasicMaterial({
    map: poolTex,
    transparent: true,
    opacity: 0.0,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  disposables.push(poolMat);
  const poolGeo = new THREE.PlaneGeometry(7.2, 7.2);
  poolGeo.rotateX(-Math.PI * 0.5);
  disposables.push(poolGeo);
  const lamps = manifest.furniture.filter((f) => f.kind === "street_lamp");
  const poolInst = new THREE.InstancedMesh(poolGeo, poolMat, Math.min(80, lamps.length));
  const dummy = new THREE.Object3D();
  for (let i = 0; i < Math.min(80, lamps.length); i++) {
    const p = lamps[i].pos;
    dummy.position.set(p[0], Math.max(2.14, terrain.sampleGroundHeight(p[0], p[2]) + 0.12), p[2]);
    dummy.rotation.set(0, 0, 0);
    dummy.scale.set(1, 1, 1);
    dummy.updateMatrix();
    poolInst.setMatrixAt(i, dummy.matrix);
  }
  poolInst.instanceMatrix.needsUpdate = true;
  group.add(poolInst);

  // Helper: build an InstancedMesh group from a multi-mesh Blender R3.5 GLB template (zero draw-call explosion!)
  function buildInstancedGlbGroup(
    assetId: R35AssetId,
    matrices: THREE.Matrix4[],
    castShadow = true
  ): THREE.Group {
    const out = new THREE.Group();
    if (matrices.length === 0) return out;
    const tpl = getCachedR35Template(assetId, "lod0");
    if (!tpl) return out;
    tpl.updateMatrixWorld(true);
    const invRoot = new THREE.Matrix4().copy(tpl.matrixWorld).invert();
    const localMat = new THREE.Matrix4();
    const finalMat = new THREE.Matrix4();
    tpl.traverse((obj) => {
      if (!(obj as THREE.Mesh).isMesh) return;
      const m = obj as THREE.Mesh;
      localMat.multiplyMatrices(invRoot, m.matrixWorld);
      const inst = new THREE.InstancedMesh(m.geometry, m.material, matrices.length);
      inst.castShadow = castShadow;
      inst.receiveShadow = true;
      for (let i = 0; i < matrices.length; i++) {
        finalMat.multiplyMatrices(matrices[i], localMat);
        inst.setMatrixAt(i, finalMat);
      }
      inst.instanceMatrix.needsUpdate = true;
      out.add(inst);
    });
    return out;
  }

  // 7. Sittable Coastal & Street Benches (Sculpted Blender R3.5 cast-iron + teak benches!) + Live Hooded Traffic Signals + Hero Street Props
  const benchSeats = [
    { id: "bench_guangming_1", pos: [173.8, 2.08, -455.2] as [number, number, number], yaw: 0.0, label: "光明街榕树长椅" },
    { id: "bench_coast_1", pos: [-30.0, 1.25, -412.0] as [number, number, number], yaw: -1.35, label: "三亚湾观海木栈道长椅" },
    { id: "bench_coast_2", pos: [-22.0, 1.25, -390.0] as [number, number, number], yaw: -1.35, label: "椰梦长廊凤凰岛观景座" },
  ];
  for (const bs of benchSeats) {
    const bench = cloneR35Asset("r35_street_bench", "lod0");
    if (bench) {
      bench.position.set(bs.pos[0], bs.pos[1], bs.pos[2]);
      bench.rotation.y = bs.yaw + Math.PI;
      bench.add(createContactShadowMesh(1.9, 0.85, 0.52, 0.02));
      group.add(bench);
    }
  }

  // 7a. Sculpted Hainan Street Lamps, Sorting Bins & Bollards along Guangming St Qilou & Sanya Bay Promenade!
  const heroLampSpots: Array<[number, number, number]> = [
    [186.5, -455.5, 0], [164.0, -454.8, 0], [142.0, -448.2, 0], [116.0, -441.5, 0],
    [82.0, -436.0, 0], [50.0, -435.0, 0], [22.0, -420.5, -0.3], [-16.0, -411.0, -1.35],
    [-26.0, -396.0, -1.35], [-18.0, -372.0, -1.35],
  ];
  const lampMats: THREE.Matrix4[] = [];
  for (const [lx, lz, lyaw] of heroLampSpots) {
    const ly = Math.max(1.24, terrain.sampleGroundHeight(lx, lz));
    dummy.position.set(lx, ly, lz);
    dummy.rotation.set(0, lyaw, 0);
    dummy.scale.set(1, 1, 1);
    dummy.updateMatrix();
    lampMats.push(dummy.matrix.clone());
  }
  group.add(buildInstancedGlbGroup("r35_street_lamp_hd", lampMats, true));

  const binSpots: Array<[number, number, number]> = [
    [176.5, -456.2, 0.1], [150.5, -441.5, 0.16], [46.5, -430.5, 0.22],
    [14.5, -416.5, -0.25], [-24.0, -408.5, -1.3],
  ];
  const binMats: THREE.Matrix4[] = [];
  for (const [bx, bz, byaw] of binSpots) {
    const by = Math.max(1.24, terrain.sampleGroundHeight(bx, bz));
    dummy.position.set(bx, by, bz);
    dummy.rotation.set(0, byaw, 0);
    dummy.scale.set(1, 1, 1);
    dummy.updateMatrix();
    binMats.push(dummy.matrix.clone());
  }
  group.add(buildInstancedGlbGroup("r35_street_bin_bollard", binMats, true));

  // 7b. Visible 3D Hooded Blender Traffic Signals synced live with LaneGraph intersection phases (sig_shengli & sig_sanyabay)
  const signalHeads: Record<string, { red: THREE.MeshStandardMaterial; yellow: THREE.MeshStandardMaterial; green: THREE.MeshStandardMaterial }> = {};
  const sigDefs = [
    { id: "sig_shengli", pos: [125.0, 2.04, -455.2] as [number, number, number], yaw: 0 },
    { id: "sig_sanyabay", pos: [41.5, 2.04, -441.5] as [number, number, number], yaw: Math.PI },
  ];
  for (const sd of sigDefs) {
    const sig = cloneR35Asset("r35_traffic_signal_hd", "lod0");
    const redMat = mkMat("#5a1212", 0.25, 0.1, "#ff2a2a", 0.1);
    const yelMat = mkMat("#5a4410", 0.25, 0.1, "#ffbe22", 0.1);
    const grnMat = mkMat("#104a24", 0.25, 0.1, "#22e66a", 2.4);
    if (sig) {
      sig.position.set(sd.pos[0], sd.pos[1], sd.pos[2]);
      sig.rotation.y = sd.yaw;
      sig.traverse((o) => {
        if (!(o as THREE.Mesh).isMesh) return;
        const m = o as THREE.Mesh;
        const mn = (m.material as THREE.Material)?.name || m.name || "";
        if (/Sig_Red|Lens_Red/i.test(mn)) m.material = redMat;
        else if (/Sig_Yellow|Lens_Yellow/i.test(mn)) m.material = yelMat;
        else if (/Sig_Green|Lens_Green/i.test(mn)) m.material = grnMat;
      });
      group.add(sig);
    }
    signalHeads[sd.id] = { red: redMat, yellow: yelMat, green: grnMat };
  }

  // 7c. Sculpted Multi-Species Tropical Hero Groves (Curved Lime-Washed Coconut Palms, Aerial-Root Banyans & Tiered Terminalias!)
  const heroPalmAMats: THREE.Matrix4[] = [];
  const heroPalmBMats: THREE.Matrix4[] = [];
  const heroBanyanMats: THREE.Matrix4[] = [];
  const heroTermMats: THREE.Matrix4[] = [];
  const heroNatureSpecs: Array<{ kind: "pa" | "pb" | "ban" | "ter"; x: number; z: number; yaw: number; s: number }> = [
    // Sanya Bay Coconut Dream Promenade (organic curved silhouettes framing Phoenix Island!)
    { kind: "pa", x: -16.5, z: -421.0, yaw: 0.4, s: 1.08 },
    { kind: "pb", x: -21.5, z: -404.0, yaw: 1.2, s: 1.02 },
    { kind: "pa", x: -18.5, z: -386.0, yaw: 2.3, s: 1.14 },
    { kind: "pb", x: -14.0, z: -366.0, yaw: -0.7, s: 0.96 },
    { kind: "pa", x: 10.5, z: -424.0, yaw: 0.9, s: 1.05 },
    { kind: "pb", x: 24.5, z: -414.0, yaw: 2.8, s: 1.00 },
    { kind: "pa", x: -6.0, z: -426.0, yaw: -1.4, s: 1.12 },
    // Guangming St Tropical Banyan & Tiered Terminalia shade pockets (human-scale street canopy, clear of bus lane!)
    { kind: "ban", x: 185.0, z: -431.0, yaw: 0.5, s: 0.90 },
    { kind: "ter", x: 136.0, z: -454.5, yaw: 1.8, s: 0.95 },
    { kind: "ban", x: 96.0, z: -428.0, yaw: 2.4, s: 0.88 },
    { kind: "ter", x: 68.0, z: -446.5, yaw: -0.6, s: 0.96 },
    { kind: "pa", x: 46.0, z: -424.5, yaw: 1.1, s: 0.94 },
    { kind: "ter", x: 196.0, z: -460.0, yaw: 0.3, s: 0.90 },
  ];
  for (const sp of heroNatureSpecs) {
    const ty = Math.max(1.24, terrain.sampleGroundHeight(sp.x, sp.z));
    dummy.position.set(sp.x, ty, sp.z);
    dummy.rotation.set(0, sp.yaw, 0);
    dummy.scale.setScalar(sp.s);
    dummy.updateMatrix();
    const m = dummy.matrix.clone();
    if (sp.kind === "pa") heroPalmAMats.push(m);
    else if (sp.kind === "pb") heroPalmBMats.push(m);
    else if (sp.kind === "ban") heroBanyanMats.push(m);
    else heroTermMats.push(m);
  }
  group.add(
    buildInstancedGlbGroup("r35_coconut_palm_a", heroPalmAMats, true),
    buildInstancedGlbGroup("r35_coconut_palm_b", heroPalmBMats, true),
    buildInstancedGlbGroup("r35_banyan_tree", heroBanyanMats, true),
    buildInstancedGlbGroup("r35_terminalia_tree", heroTermMats, true)
  );

  const plaques = [
    {
      id: "plaque_qilou",
      title: "海南南洋骑楼建筑志",
      body: "骑楼起源于十九世纪末琼籍华侨返乡兴建的商住建筑。首层内退形成 3.45m 连续廊道，既可遮蔽北纬 18° 强烈日照，也为热带骤雨提供天然避雨走廊。",
      pos: [170.5, 2.05, -457.5] as [number, number, number],
    },
    {
      id: "plaque_flora",
      title: "三亚湾热带滨海植物群落",
      body: "沿线混植抗风耐盐的椰子树、独木成林的大叶榕（具垂挂气生根）与分层冠荫的小叶榄仁，辅以三角梅灌木带，构成典型的三亚滨海生态绿廊。",
      pos: [12.0, 2.05, -418.0] as [number, number, number],
    },
    {
      id: "plaque_phoenix",
      title: "凤凰岛与三亚湾地标说明",
      body: "凤凰岛通过跨海拱桥与三亚湾相连，岛上五座流线型塔楼成为三亚湾最具辨识度的海天剪影；日落后启动柔和色彩媒体立面灯带。",
      pos: [-32.0, 1.24, -404.0] as [number, number, number],
    },
  ];
  for (const pl of plaques) {
    const stand = new THREE.Mesh(new THREE.BoxGeometry(0.14, 1.15, 0.14), poleMat);
    stand.position.set(pl.pos[0], pl.pos[1] + 0.58, pl.pos[2]);
    group.add(stand);
    const pc = document.createElement("canvas");
    pc.width = 384;
    pc.height = 240;
    const pctx = pc.getContext("2d")!;
    pctx.fillStyle = "#123244";
    pctx.fillRect(0, 0, 384, 240);
    pctx.strokeStyle = "#76d4eb";
    pctx.lineWidth = 8;
    pctx.strokeRect(8, 8, 368, 224);
    pctx.fillStyle = "#ffdf96";
    pctx.font = "bold 26px 'Noto Sans SC', 'PingFang SC', sans-serif";
    pctx.fillText(pl.title.slice(0, 12), 24, 56);
    pctx.fillStyle = "#e6f6fb";
    pctx.font = "20px 'Noto Sans SC', 'PingFang SC', sans-serif";
    pctx.fillText("海南三亚湾 · 城市风貌导览", 24, 102);
    pctx.fillStyle = "#9fd8e8";
    pctx.font = "18px 'Noto Sans SC', 'PingFang SC', sans-serif";
    pctx.fillText("按 [E] 阅读完整历史与生态说明", 24, 178);
    const ptex = new THREE.CanvasTexture(pc);
    ptex.colorSpace = THREE.SRGBColorSpace;
    disposables.push(ptex);
    const pmat = new THREE.MeshStandardMaterial({
      map: ptex,
      roughness: 0.35,
      metalness: 0.15,
      emissive: new THREE.Color("#5bc0de"),
      emissiveMap: ptex,
      emissiveIntensity: 0.25,
    });
    csmSetup(pmat);
    disposables.push(pmat);
    const top = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.60, 0.07), pmat);
    top.position.set(pl.pos[0], pl.pos[1] + 1.25, pl.pos[2]);
    top.rotation.x = -0.35;
    group.add(top);
  }

  // 8. R3.6 Controlled ~1.1km² Continuous Expansion Streamer (upgraded to sculpted Blender multi-species trees + HD lamps!)
  let expansion: ExpansionDataset | null = null;
  const sectorGroups = new Map<string, { data: ExpansionSectorData; group: THREE.Group; active: boolean }>();
  const expansionRoot = new THREE.Group();
  expansionRoot.name = "R35_ExpansionStreamer";
  group.add(expansionRoot);

  try {
    const resp = await fetch("/art-lab/round3/data/sanya_expansion_chunks.json");
    if (resp.ok) {
      expansion = (await resp.json()) as ExpansionDataset;

      // Build lightweight merged road strips for expansion corridors (22 real GIS roads!)
      const expRoadPos: number[] = [];
      const expRoadNrm: number[] = [];
      const expRoadUv: number[] = [];
      const expRoadIdx: number[] = [];
      for (const r of expansion.roads) {
        const hw = r.width_m * 0.5;
        let dist = 0;
        for (let i = 0; i < r.points_xz.length - 1; i++) {
          const [ax, az] = r.points_xz[i];
          const [bx, bz] = r.points_xz[i + 1];
          const dx = bx - ax;
          const dz = bz - az;
          const seg = Math.hypot(dx, dz);
          if (seg < 0.5) continue;
          const rx = -dz / seg;
          const rz = dx / seg;
          const y0 = Math.max(2.05, terrain.sampleGroundHeight(ax, az) + 0.08);
          const y1 = Math.max(2.05, terrain.sampleGroundHeight(bx, bz) + 0.08);
          const base = expRoadPos.length / 3;
          expRoadPos.push(
            ax - rx * hw, y0, az - rz * hw,
            bx - rx * hw, y1, bz - rz * hw,
            bx + rx * hw, y1, bz + rz * hw,
            ax + rx * hw, y0, az + rz * hw
          );
          for (let k = 0; k < 4; k++) expRoadNrm.push(0, 1, 0);
          expRoadUv.push(0, dist * 0.08, 0, (dist + seg) * 0.08, 1, (dist + seg) * 0.08, 1, dist * 0.08);
          expRoadIdx.push(base, base + 2, base + 1, base, base + 3, base + 2);
          dist += seg;
        }
      }
      if (expRoadPos.length > 0) {
        const rg = new THREE.BufferGeometry();
        rg.setAttribute("position", new THREE.Float32BufferAttribute(expRoadPos, 3));
        rg.setAttribute("normal", new THREE.Float32BufferAttribute(expRoadNrm, 3));
        rg.setAttribute("uv", new THREE.Float32BufferAttribute(expRoadUv, 2));
        rg.setIndex(expRoadIdx);
        disposables.push(rg);
        const rm = new THREE.Mesh(rg, mats.roadMat);
        rm.receiveShadow = true;
        expansionRoot.add(rm);
      }

      // Build streamable sculpted Blender multi-species tropical trees + swan-neck lamps per expansion sector!
      for (const sec of expansion.sectors) {
        const sg = new THREE.Group();
        sg.name = sec.sector_id;
        if (sec.trees.length > 0) {
          const palmMats: THREE.Matrix4[] = [];
          const banyanMats: THREE.Matrix4[] = [];
          const termMats: THREE.Matrix4[] = [];
          sec.trees.forEach((tr, idx) => {
            const ty = Math.max(2.04, terrain.sampleGroundHeight(tr.pos[0], tr.pos[2]));
            dummy.position.set(tr.pos[0], ty, tr.pos[2]);
            dummy.rotation.set(0, tr.yaw + (idx % 5) * 0.4, 0);
            dummy.scale.setScalar(0.82 + (idx % 5) * 0.11);
            dummy.updateMatrix();
            const matCopy = dummy.matrix.clone();
            if (idx % 3 === 0) palmMats.push(matCopy);
            else if (idx % 3 === 1) banyanMats.push(matCopy);
            else termMats.push(matCopy);
          });
          sg.add(
            buildInstancedGlbGroup("r35_coconut_palm_a", palmMats, false),
            buildInstancedGlbGroup("r35_banyan_tree", banyanMats, false),
            buildInstancedGlbGroup("r35_terminalia_tree", termMats, false)
          );
        }
        if (sec.lamps.length > 0) {
          const secLampMats: THREE.Matrix4[] = [];
          sec.lamps.forEach((lp) => {
            const ly = Math.max(2.04, terrain.sampleGroundHeight(lp.pos[0], lp.pos[2]));
            dummy.position.set(lp.pos[0], ly, lp.pos[2]);
            dummy.rotation.set(0, lp.yaw, 0);
            dummy.scale.set(1, 1, 1);
            dummy.updateMatrix();
            secLampMats.push(dummy.matrix.clone());
          });
          sg.add(buildInstancedGlbGroup("r35_street_lamp_hd", secLampMats, false));
        }
        sg.visible = false;
        expansionRoot.add(sg);
        sectorGroups.set(sec.sector_id, { data: sec, group: sg, active: false });
      }
    }
  } catch (err) {
    console.warn("[heroUpgrades] expansion dataset load skipped:", err);
  }

  let activeExpansionAabbs: CityAabb[] = [];
  let activeSectorsCount = 0;

  return {
    group,
    busStops,
    coconutStallPos,
    yachtPierPos,
    musicStagePos,
    bikeRackPos: new THREE.Vector3(18.0, 2.04, -422.0),
    benchSeats,
    plaques,
    expansion,
    getActiveExpansionAabbs: () => activeExpansionAabbs,
    getExpansionStats: () => ({
      totalSectors: sectorGroups.size,
      activeSectors: activeSectorsCount,
      explorableKm2: expansion?.total_explorable_km2 ?? 0.12,
    }),
    setWeekendMarketVisible(v: boolean) {
      marketGroup.visible = v;
    },
    setSunsetMusicActive(active: boolean) {
      stageLampMat.emissiveIntensity = active ? 2.6 : 0.15;
    },
    updateTrafficSignals(phases: Record<string, string>) {
      for (const [id, head] of Object.entries(signalHeads)) {
        const ph = phases[id] || "EW_GREEN";
        const isGreen = ph === "EW_GREEN";
        const isYellow = ph === "EW_YELLOW" || ph === "NS_YELLOW";
        const isRed = ph === "NS_GREEN";
        head.green.emissiveIntensity = isGreen ? 2.6 : 0.08;
        head.yellow.emissiveIntensity = isYellow ? 2.6 : 0.08;
        head.red.emissiveIntensity = isRed ? 2.6 : 0.08;
      }
    },
    update(playerPos: THREE.Vector3, nightFactor: number, elapsedSec: number) {
      poolMat.opacity = nightFactor * 0.34;
      pierLanternMat.emissiveIntensity = 0.2 + nightFactor * 2.2;
      if (stageLampMat.emissiveIntensity > 0.5) {
        stageLampMat.emissiveIntensity = 2.0 + Math.sin(elapsedSec * 3.0) * 0.4;
      }

      // Stream expansion sectors dynamically within 420m of player!
      let cnt = 0;
      const nextAabbs: CityAabb[] = [];
      for (const entry of sectorGroups.values()) {
        const dx = playerPos.x - entry.data.center_xz[0];
        const dz = playerPos.z - entry.data.center_xz[1];
        const isActive = dx * dx + dz * dz < 420 * 420;
        entry.active = isActive;
        entry.group.visible = isActive;
        if (isActive) {
          cnt++;
          if (dx * dx + dz * dz < 260 * 260) {
            for (const b of entry.data.collision_aabbs) nextAabbs.push(b);
          }
        }
      }
      activeSectorsCount = cnt;
      activeExpansionAabbs = nextAabbs;
    },
    dispose() {
      for (const d of disposables) d.dispose();
    },
  };
}
