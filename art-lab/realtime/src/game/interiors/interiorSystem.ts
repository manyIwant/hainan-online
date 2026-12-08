import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import type { CityAabb } from "../../city/types";
import type { MasterMaterialLibrary as MatLib } from "../../city/materials";
import type { InteriorDef } from "../core/types";
import { cloneR35Asset, type R35AssetId } from "../assets/r35AssetLibrary";
import { createContactShadowMesh, createMultiRoomWindowTexture } from "../rendering/substanceLighting";

export interface InteriorRuntime {
  def: InteriorDef;
  root: THREE.Group;
  interiorDetailGroup: THREE.Group;
  doorMesh: THREE.Mesh;
  doorClosedPos: THREE.Vector3;
  doorOpenPos: THREE.Vector3;
  doorOpen: boolean;
  doorAnim: number; // 0 = closed, 1 = open
  interiorLight: THREE.PointLight;
  signEmissiveMat: THREE.MeshStandardMaterial;
  wallAabbs: CityAabb[];
  insideBounds: { minX: number; maxX: number; minZ: number; maxZ: number };
}

export interface InteriorSystem {
  group: THREE.Group;
  interiors: InteriorRuntime[];
  allWallAabbs: CityAabb[];
  toggleDoor: (id: InteriorDef["id"], forceOpen?: boolean) => boolean;
  getInteriorAtPos: (x: number, z: number) => InteriorRuntime | null;
  getById: (id: InteriorDef["id"]) => InteriorRuntime | undefined;
  isOpenAtHour: (def: InteriorDef, hour: number) => boolean;
  update: (dtSec: number, playerPos: THREE.Vector3, nightFactor: number, hour: number) => void;
  dispose: () => void;
}

function makeChineseSignTexture(title: string, subtitle: string, bgHex: string, fgHex: string, accentHex: string): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 160;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = bgHex;
  ctx.fillRect(0, 0, c.width, c.height);
  ctx.strokeStyle = accentHex;
  ctx.lineWidth = 8;
  ctx.strokeRect(8, 8, c.width - 16, c.height - 16);

  ctx.fillStyle = fgHex;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.font = "bold 56px 'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif";
  ctx.fillText(title, c.width / 2, 66);

  ctx.fillStyle = accentHex;
  ctx.font = "600 24px 'Noto Sans SC', 'PingFang SC', sans-serif";
  ctx.fillText(subtitle, c.width / 2, 122);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function makeStuccoTexture(baseHex: string, streakHex: string): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, 256, 256);
  // Subtle coastal plaster mottling & horizontal stucco courses
  for (let i = 0; i < 480; i++) {
    const x = (i * 73) % 256;
    const y = (i * 41) % 256;
    ctx.fillStyle = i % 2 === 0 ? "rgba(255,255,255,0.06)" : "rgba(70,58,44,0.045)";
    ctx.fillRect(x, y, 6 + (i % 9), 4 + (i % 7));
  }
  ctx.fillStyle = streakHex;
  for (let y = 32; y < 256; y += 64) {
    ctx.fillRect(0, y, 256, 2);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 3);
  return tex;
}

function makeFloorTexture(style: "tile" | "wood" | "terrazzo" | "marble"): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d")!;
  if (style === "wood") {
    ctx.fillStyle = "#8a5f3b";
    ctx.fillRect(0, 0, 256, 256);
    for (let y = 0; y < 256; y += 32) {
      ctx.fillStyle = y % 64 === 0 ? "#956841" : "#7f5534";
      ctx.fillRect(0, y, 256, 30);
      ctx.fillStyle = "rgba(40,22,10,0.28)";
      ctx.fillRect(0, y + 30, 256, 2);
      ctx.fillRect((y * 3 + 64) % 256, y, 2, 32);
    }
  } else if (style === "terrazzo") {
    ctx.fillStyle = "#dfd2bc";
    ctx.fillRect(0, 0, 256, 256);
    ctx.strokeStyle = "rgba(120,104,84,0.28)";
    ctx.lineWidth = 2;
    for (let p = 0; p < 256; p += 64) {
      ctx.strokeRect(p, 0, 64, 256);
      ctx.strokeRect(0, p, 256, 64);
    }
    const flecks = ["#b3593a", "#5f8c7a", "#8d7b64", "#fff8ec"];
    for (let i = 0; i < 160; i++) {
      ctx.fillStyle = flecks[i % flecks.length];
      ctx.fillRect((i * 53) % 250, (i * 97) % 250, 4, 4);
    }
  } else if (style === "marble") {
    ctx.fillStyle = "#dcd6ca";
    ctx.fillRect(0, 0, 256, 256);
    ctx.strokeStyle = "rgba(140,132,118,0.32)";
    ctx.lineWidth = 2;
    for (let p = 0; p < 256; p += 128) {
      ctx.strokeRect(p, 0, 128, 256);
      ctx.strokeRect(0, p, 256, 128);
    }
    ctx.strokeStyle = "rgba(165,152,130,0.24)";
    ctx.beginPath();
    ctx.moveTo(10, 40); ctx.bezierCurveTo(90, 80, 160, 20, 245, 95);
    ctx.moveTo(0, 180); ctx.bezierCurveTo(80, 140, 175, 220, 256, 170);
    ctx.stroke();
  } else {
    ctx.fillStyle = "#e6e9e5";
    ctx.fillRect(0, 0, 256, 256);
    ctx.strokeStyle = "rgba(130,145,140,0.35)";
    ctx.lineWidth = 2;
    for (let p = 0; p < 256; p += 64) {
      ctx.strokeRect(p, 0, 64, 256);
      ctx.strokeRect(0, p, 256, 64);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(5, 5);
  return tex;
}

function makeMenuBoardTexture(
  header: string,
  lines: string[],
  bgHex: string,
  borderHex: string,
  titleHex: string,
  textHex: string
): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 320;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = bgHex;
  ctx.fillRect(0, 0, 512, 320);
  ctx.strokeStyle = borderHex;
  ctx.lineWidth = 10;
  ctx.strokeRect(10, 10, 492, 300);

  ctx.fillStyle = titleHex;
  ctx.textAlign = "center";
  ctx.font = "bold 36px 'Noto Sans SC', 'PingFang SC', sans-serif";
  ctx.fillText(header, 256, 64);

  ctx.strokeStyle = borderHex;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(46, 88);
  ctx.lineTo(466, 88);
  ctx.stroke();

  ctx.fillStyle = textHex;
  ctx.textAlign = "left";
  ctx.font = "600 25px 'Noto Sans SC', 'PingFang SC', sans-serif";
  lines.forEach((line, idx) => {
    ctx.fillText(line, 48, 134 + idx * 44);
  });
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function makeCoastalArtTexture(): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 384;
  c.height = 224;
  const ctx = c.getContext("2d")!;
  const sky = ctx.createLinearGradient(0, 0, 0, 135);
  sky.addColorStop(0, "#35648c");
  sky.addColorStop(0.55, "#e09a64");
  sky.addColorStop(1, "#f7d08a");
  ctx.fillStyle = sky;
  ctx.fillRect(0, 0, 384, 135);
  // Setting sun & Phoenix Island silhouette
  ctx.fillStyle = "#fff1c2";
  ctx.beginPath();
  ctx.arc(258, 102, 22, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#2b6f86";
  ctx.fillRect(0, 135, 384, 89);
  ctx.fillStyle = "rgba(255,215,135,0.45)";
  ctx.fillRect(218, 138, 82, 12);
  ctx.fillRect(232, 158, 56, 8);
  // Palm silhouette on left
  ctx.strokeStyle = "#1d2922";
  ctx.lineWidth = 8;
  ctx.beginPath();
  ctx.moveTo(48, 224);
  ctx.quadraticCurveTo(64, 130, 88, 62);
  ctx.stroke();
  ctx.lineWidth = 4;
  for (const ang of [-2.4, -1.8, -0.8, -0.2, 0.5, 1.1]) {
    ctx.beginPath();
    ctx.moveTo(88, 62);
    ctx.quadraticCurveTo(88 + Math.cos(ang) * 32, 62 + Math.sin(ang) * 18 - 10, 88 + Math.cos(ang) * 58, 62 + Math.sin(ang) * 44);
    ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeInteriorDefs(): InteriorDef[] {
  return [
    {
      id: "yefeng_convenience",
      name: "椰风便利店",
      subtitle: "YEFENG 24H · 冷饮·海南早餐·日用",
      fidelityTier: "G4",
      center: [162.0, 2.04, -461.5],
      yaw: 0, // entrance faces +Z (Guangming St North sidewalk)
      width: 11.0,
      depth: 8.6,
      height: 3.6,
      openHour: 6.5,
      closeHour: 23.5,
      doorPos: [162.0, 2.04, -457.2],
      insideAnchor: [162.0, 2.08, -460.0],
      counterPos: [165.4, 2.08, -463.4],
      seatPositions: [
        { pos: [158.0, 2.08, -458.5], yaw: 0 },
      ],
      clerkName: "林阿妹",
      clerkRole: "椰风便利店店长",
      clerkGreeting: "阿哥/阿姐早呀！冰镇青椰水和现蒸椰丝包刚上架，出门逛海边记得带防晒喔！",
      themeColor: "#e6f2ec",
      accentColor: "#148f6c",
      items: [
        { id: "iced_coconut_water", name: "冰镇海南青椰水", price: 12, energyGain: 18, moodGain: 10, category: "drink", desc: "三亚本地鲜榨椰青，解暑提神。" },
        { id: "hainan_breakfast_bun", name: "热椰丝包 + 豆浆早餐", price: 16, energyGain: 32, moodGain: 12, category: "food", desc: "清晨限定，补充一天探索体力。" },
        { id: "mango_dried", name: "三亚贵妃芒干", price: 24, energyGain: 15, moodGain: 14, category: "souvenir", desc: "适合沿途补充体力或送给市民朋友。" },
        { id: "tropical_sunscreen", name: "北纬18°防晒喷雾", price: 38, energyGain: 5, moodGain: 16, category: "supply", desc: "正午海滩漫步必备防晒装备。" },
      ],
    },
    {
      id: "residence_lobby",
      name: "三亚湾海景公寓",
      subtitle: "SEAVIEW RESIDENCE · 玩家住所大堂",
      fidelityTier: "G4",
      center: [180.0, 2.04, -464.5],
      yaw: 0, // entrance faces +Z (Guangming St)
      width: 12.0,
      depth: 9.0,
      height: 3.8,
      openHour: 0.0,
      closeHour: 24.0,
      doorPos: [180.0, 2.04, -460.0],
      insideAnchor: [180.0, 2.08, -463.0],
      counterPos: [183.6, 2.08, -466.8],
      seatPositions: [
        { pos: [176.2, 2.08, -464.2], yaw: Math.PI * 0.5 },
        { pos: [176.2, 2.08, -466.0], yaw: Math.PI * 0.5 },
      ],
      clerkName: "周叔",
      clerkRole: "海景公寓物业管家",
      clerkGreeting: "欢迎回家！前台可以随时休息恢复精力、睡到次日清晨，还能保存您的海南旅居进度。",
      themeColor: "#efe9dd",
      accentColor: "#b88746",
      items: [],
    },
    {
      id: "qingbuliang_eatery",
      name: "阿婆清补凉 · 海南食肆",
      subtitle: "老字号椰奶清补凉 · 文昌鸡饭 · 抱罗粉",
      fidelityTier: "G4",
      center: [162.0, 2.04, -424.5],
      yaw: Math.PI, // entrance faces -Z (Guangming St South sidewalk)
      width: 11.0,
      depth: 8.6,
      height: 3.6,
      openHour: 7.5,
      closeHour: 22.5,
      doorPos: [162.0, 2.04, -428.8],
      insideAnchor: [162.0, 2.08, -426.0],
      counterPos: [158.6, 2.08, -422.2],
      seatPositions: [
        { pos: [165.0, 2.08, -425.6], yaw: Math.PI },
        { pos: [165.0, 2.08, -423.0], yaw: Math.PI },
        { pos: [161.4, 2.08, -425.2], yaw: -Math.PI * 0.5 },
      ],
      clerkName: "吴兰阿婆",
      clerkRole: "清补凉老店掌勺",
      clerkGreeting: "快进来吹吹风扇！鲜磨椰奶冰沙配红豆绿豆薏米西瓜，海南人最爱这一碗咯！",
      themeColor: "#f7ebda",
      accentColor: "#c43a2b",
      items: [
        { id: "coconut_qingbuliang", name: "招牌鲜椰奶清补凉", price: 18, energyGain: 26, moodGain: 24, category: "food", desc: "鲜榨老椰奶打底，十二味热带冰爽配料。" },
        { id: "wenchang_chicken_rice", name: "正宗文昌鸡油饭", price: 36, energyGain: 48, moodGain: 22, category: "food", desc: "金黄鸡油米饭配小青桔蒜蓉酱。" },
        { id: "baoluo_noodle", name: "三亚海鲜抱罗粉", price: 24, energyGain: 38, moodGain: 18, category: "food", desc: "爽滑米粉搭配酸笋与鲜虾干。" },
      ],
    },
    {
      id: "haifeng_cafe",
      name: "海风咖啡馆",
      subtitle: "HAIFENG COASTAL CAFE · 兴隆手冲 · 避雨观海",
      fidelityTier: "G4",
      center: [56.0, 2.04, -445.5],
      yaw: 0, // entrance faces +Z (Sanya Bay Rd / Guangming St coastal gateway)
      width: 11.0,
      depth: 8.6,
      height: 3.6,
      openHour: 8.0,
      closeHour: 22.0,
      doorPos: [56.0, 2.04, -441.2],
      insideAnchor: [56.0, 2.08, -444.0],
      counterPos: [59.4, 2.08, -447.6],
      seatPositions: [
        { pos: [52.6, 2.08, -443.2], yaw: 0 },
        { pos: [52.6, 2.08, -446.0], yaw: Math.PI * 0.5 },
        { pos: [56.0, 2.08, -447.2], yaw: 0 },
      ],
      clerkName: "陈海涛",
      clerkRole: "海风咖啡主理人",
      clerkGreeting: "外面太阳晒或下雨时最适合躲进来喝杯海南兴隆手冲。靠窗座位正好能望见三亚湾椰林！",
      themeColor: "#efe4d4",
      accentColor: "#2a6f82",
      items: [
        { id: "xinglong_pour_over", name: "海南兴隆庄园手冲咖啡", price: 28, energyGain: 24, moodGain: 26, category: "drink", desc: "炭焙焦糖坚果香，海南经典咖啡风味。" },
        { id: "coconut_latte", name: "生椰冰拿铁", price: 26, energyGain: 22, moodGain: 24, category: "drink", desc: "本地厚椰乳融合意式浓缩。" },
        { id: "pandan_cake", name: "斑斓椰香千层蛋糕", price: 30, energyGain: 28, moodGain: 22, category: "food", desc: "清香斑斓叶手作甜点。" },
      ],
    },
  ];
}

export function createInteriorSystem(
  mats: MatLib,
  csmSetup: (m: THREE.Material) => void
): InteriorSystem {
  const group = new THREE.Group();
  group.name = "R3_G4_HeroInteriors";
  const disposables: Array<{ dispose: () => void }> = [];
  const interiors: InteriorRuntime[] = [];
  const allWallAabbs: CityAabb[] = [];

  const makeMat = (
    color: string,
    roughness = 0.72,
    metalness = 0.05,
    opts: { emissive?: string; emissiveIntensity?: number; transparent?: boolean; opacity?: number; map?: THREE.Texture } = {}
  ) => {
    const m = new THREE.MeshStandardMaterial({
      color: new THREE.Color(color),
      roughness,
      metalness,
      map: opts.map ?? null,
      emissive: opts.emissive ? new THREE.Color(opts.emissive) : new THREE.Color("#000000"),
      emissiveIntensity: opts.emissiveIntensity ?? 0,
      transparent: opts.transparent ?? false,
      opacity: opts.opacity ?? 1,
    });
    csmSetup(m);
    disposables.push(m);
    return m;
  };

  const stuccoWarmTex = makeStuccoTexture("#efe2ca", "rgba(130,108,82,0.18)");
  const stuccoCoralTex = makeStuccoTexture("#e7c8ad", "rgba(130,86,62,0.18)");
  const stuccoWhiteTex = makeStuccoTexture("#eeebe4", "rgba(110,115,120,0.16)");
  const floorTileTex = makeFloorTexture("tile");
  const floorWoodTex = makeFloorTexture("wood");
  const floorTerrazzoTex = makeFloorTexture("terrazzo");
  const floorMarbleTex = makeFloorTexture("marble");
  const coastalArtTex = makeCoastalArtTexture();
  disposables.push(stuccoWarmTex, stuccoCoralTex, stuccoWhiteTex, floorTileTex, floorWoodTex, floorTerrazzoTex, floorMarbleTex, coastalArtTex);

  const stuccoWarm = makeMat("#ffffff", 0.84, 0.0, { map: stuccoWarmTex });
  const stuccoCoral = makeMat("#ffffff", 0.84, 0.0, { map: stuccoCoralTex });
  const stuccoWhite = makeMat("#ffffff", 0.78, 0.0, { map: stuccoWhiteTex });
  const corniceTrim = makeMat("#d8ceb9", 0.76, 0.0);
  const darkFrame = makeMat("#263038", 0.42, 0.55);
  const warmWood = makeMat("#8a5c34", 0.62, 0.05);
  const lightWood = makeMat("#c69b6d", 0.58, 0.05);
  const marbleTop = makeMat("#ece8e0", 0.25, 0.08);
  const glassDoorMat = makeMat("#a8d6e8", 0.08, 0.14, { transparent: true, opacity: 0.24, emissive: "#ffe4b5", emissiveIntensity: 0.0 });
  const glassWindowMat = makeMat("#203a4c", 0.08, 0.45);
  const multiRoomWinTex = createMultiRoomWindowTexture();
  disposables.push(multiRoomWinTex);
  const glassWindowLitMat = new THREE.MeshStandardMaterial({
    map: multiRoomWinTex,
    emissiveMap: multiRoomWinTex,
    color: new THREE.Color("#b4c0ca"),
    emissive: new THREE.Color("#ffe3b8"),
    emissiveIntensity: 0.0,
    roughness: 0.14,
    metalness: 0.25,
  });
  csmSetup(glassWindowLitMat);
  disposables.push(glassWindowLitMat);
  const metalGrilleMat = makeMat("#566068", 0.45, 0.75);
  const ceilingLightMat = makeMat("#fff6e3", 0.2, 0.0, { emissive: "#ffe4b5", emissiveIntensity: 1.5 });
  const coastalArtMat = makeMat("#ffffff", 0.35, 0.05, { map: coastalArtTex });
  const plinthMat = makeMat("#9c9589", 0.72, 0.0);

  const defs = makeInteriorDefs();

  for (const def of defs) {
    const root = new THREE.Group();
    root.name = `G4_${def.id}`;
    root.position.set(def.center[0], def.center[1], def.center[2]);
    root.rotation.y = def.yaw;
    group.add(root);

    const W = def.width;
    const D = def.depth;
    const H = def.height;
    const wallT = 0.26;
    const doorW = 2.6;
    const arcadeD = 2.6; // True 3D Hainan Qilou recessed arcade in front of the ground-floor shop!

    const exteriorMat =
      def.id === "qingbuliang_eatery"
        ? stuccoCoral
        : def.id === "residence_lobby"
          ? stuccoWhite
          : stuccoWarm;

    const detail = new THREE.Group();
    detail.name = `InteriorDetail_${def.id}`;
    root.add(detail);

    // Static box batcher: merges boxes per (parent, material, cast, receive) -> slashes ~400 G4 draw calls to ~55!
    type BatchKey = string;
    const batches = new Map<BatchKey, { parent: THREE.Object3D; mat: THREE.Material; cast: boolean; receive: boolean; geos: THREE.BufferGeometry[] }>();
    const addBox = (
      parent: THREE.Object3D,
      x: number,
      y: number,
      z: number,
      sx: number,
      sy: number,
      sz: number,
      mat: THREE.Material,
      cast = true,
      receiveOverride?: boolean
    ) => {
      const isInterior = parent === detail;
      const receive = receiveOverride !== undefined ? receiveOverride : !isInterior;
      if (parent === root || parent === detail) {
        const g = new THREE.BoxGeometry(sx, sy, sz);
        g.translate(x, y, z);
        const key = `${parent.uuid}|${mat.uuid}|${cast ? 1 : 0}|${receive ? 1 : 0}`;
        let b = batches.get(key);
        if (!b) {
          b = { parent, mat, cast, receive, geos: [] };
          batches.set(key, b);
        }
        b.geos.push(g);
        return null;
      }
      const g = new THREE.BoxGeometry(sx, sy, sz);
      disposables.push(g);
      const m = new THREE.Mesh(g, mat);
      m.position.set(x, y, z);
      m.castShadow = cast;
      m.receiveShadow = receive;
      parent.add(m);
      return m;
    };
    const flushBatches = () => {
      for (const b of batches.values()) {
        const merged = mergeGeometries(b.geos, false);
        for (const g of b.geos) g.dispose();
        if (!merged) continue;
        disposables.push(merged);
        const mesh = new THREE.Mesh(merged, b.mat);
        mesh.castShadow = b.cast;
        mesh.receiveShadow = b.receive;
        b.parent.add(mesh);
      }
      batches.clear();
    };

    // 1. Ground Floor Slab (textured ceramic / oak / terrazzo / travertine marble!)
    const floorTex =
      def.id === "haifeng_cafe"
        ? floorWoodTex
        : def.id === "qingbuliang_eatery"
          ? floorTerrazzoTex
          : def.id === "residence_lobby"
            ? floorMarbleTex
            : floorTileTex;
    const floorMat = makeMat("#ffffff", def.id === "residence_lobby" ? 0.24 : 0.48, 0.04, { map: floorTex });
    addBox(root, 0, 0.04, arcadeD * 0.5, W + 0.4, 0.08, D + arcadeD + 0.4, floorMat, false, false);

    // 2. Interior Ground-Floor Walls (back, left, right, split front with wide walk-in doorway + showcase windows)
    const innerWallMat = makeMat(def.themeColor, 0.82, 0.0);
    // Back wall
    addBox(root, 0, H * 0.5, -D * 0.5, W, H, wallT, exteriorMat);
    addBox(root, 0, H * 0.5, -D * 0.5 + 0.14, W - 0.3, H - 0.1, 0.04, innerWallMat, false, false);
    // Left & right walls
    addBox(root, -W * 0.5, H * 0.5, 0, wallT, H, D, exteriorMat);
    addBox(root, W * 0.5, H * 0.5, 0, wallT, H, D, exteriorMat);
    addBox(root, -W * 0.5 + 0.14, H * 0.5, 0, 0.04, H - 0.1, D - 0.3, innerWallMat, false, false);
    addBox(root, W * 0.5 - 0.14, H * 0.5, 0, 0.04, H - 0.1, D - 0.3, innerWallMat, false, false);

    // Front wall split around doorway: low knee walls + large transparent display glass windows!
    const sideSegW = (W - doorW) * 0.5;
    for (const side of [-1, 1]) {
      const sx = side * (doorW * 0.5 + sideSegW * 0.5);
      // Low knee wall (0..0.95m)
      addBox(root, sx, 0.48, D * 0.5, sideSegW, 0.96, wallT, exteriorMat);
      // Top transom header (2.65..H)
      addBox(root, sx, 2.65 + (H - 2.65) * 0.5, D * 0.5, sideSegW, H - 2.65, wallT, exteriorMat);
      // Clear storefront glazing so players see real furnished interior from the street!
      addBox(root, sx, 1.80, D * 0.5, sideSegW - 0.16, 1.66, 0.06, glassDoorMat, false, false);
      // Dark window frame mullions
      addBox(root, sx, 0.98, D * 0.5, sideSegW, 0.07, 0.14, darkFrame, false);
      addBox(root, sx, 2.64, D * 0.5, sideSegW, 0.07, 0.14, darkFrame, false);
    }
    // Door header beam (2.55..H)
    addBox(root, 0, 2.55 + (H - 2.55) * 0.5, D * 0.5, doorW + 0.12, H - 2.55, wallT, exteriorMat);
    // Door jamb posts
    addBox(root, -doorW * 0.5, 1.28, D * 0.5, 0.10, 2.56, 0.28, darkFrame);
    addBox(root, doorW * 0.5, 1.28, D * 0.5, 0.10, 2.56, 0.28, darkFrame);

    // Operable animated sliding glass door
    const doorGeo = new THREE.BoxGeometry(doorW - 0.16, 2.46, 0.07);
    disposables.push(doorGeo);
    const doorMesh = new THREE.Mesh(doorGeo, glassDoorMat);
    const doorClosedPos = new THREE.Vector3(0, 1.27, D * 0.5);
    const doorOpenPos = new THREE.Vector3(doorW * 0.88, 1.27, D * 0.5 + 0.09);
    doorMesh.position.copy(doorClosedPos);
    // Handle bar on door
    const handle = addBox(doorMesh, -0.75, -0.08, 0.06, 0.05, 0.58, 0.05, darkFrame, false, false);
    if (handle) handle.castShadow = false;
    root.add(doorMesh);

    // Interior ceiling slab (receiveShadow=false eliminates all diagonal CSM shadow acne inside interiors!)
    addBox(root, 0, H, arcadeD * 0.5, W + 0.2, 0.22, D + arcadeD + 0.2, exteriorMat, true, false);
    // Clean matte interior ceiling soffit panel
    addBox(detail, 0, H - 0.12, 0, W - 0.34, 0.04, D - 0.34, innerWallMat, false, false);

    // Helper to mount preloaded sculpted Blender R3.5 GLB assets cleanly!
    const mountGlb = (
      parent: THREE.Object3D,
      id: R35AssetId,
      x: number,
      y: number,
      z: number,
      yaw = 0,
      sx = 1,
      sy = 1,
      sz = 1,
      shadowFootprint?: [number, number]
    ): THREE.Group | null => {
      const m = cloneR35Asset(id, "lod0");
      if (!m) return null;
      m.position.set(x, y, z);
      m.rotation.y = yaw;
      m.scale.set(sx, sy, sz);
      parent.add(m);
      if (shadowFootprint) {
        const ao = createContactShadowMesh(shadowFootprint[0], shadowFootprint[1], 0.44, 0.018);
        ao.position.set(x, y + 0.085, z);
        ao.rotation.y = yaw;
        parent.add(ao);
      }
      return m;
    };

    // 3. True 3D Recessed Hainan Nanyang Qilou Colonnade (3 semicircular fluted Blender arch bays + scalloped awnings!)
    const pierZ = D * 0.5 + arcadeD;
    const baySpan = W / 3;
    for (let bi = -1; bi <= 1; bi++) {
      const bx = bi * baySpan;
      const arch = mountGlb(root, "r35_qilou_arch_bay", bx, 0, pierZ, Math.PI, baySpan / 3.6, H / 3.6, 1.0);
      if (!arch) {
        addBox(root, bx - baySpan * 0.48, 0.35, pierZ, 0.54, 0.70, 0.54, plinthMat);
        addBox(root, bx - baySpan * 0.48, H * 0.5 + 0.2, pierZ, 0.44, H - 0.5, 0.44, exteriorMat);
      }
    }
    // Scalloped Hainan storefront fabric awnings above left & right display windows!
    mountGlb(root, "r35_shop_awning", -W * 0.29, 2.72, D * 0.5 + 0.12, Math.PI, (sideSegW * 0.94) / 3.2, 1.0, 1.0);
    mountGlb(root, "r35_shop_awning", W * 0.29, 2.72, D * 0.5 + 0.12, Math.PI, (sideSegW * 0.94) / 3.2, 1.0, 1.0);
    // Qilou arcade front fascia beam & decorative cornice
    addBox(root, 0, H + 0.15, pierZ, W + 0.34, 0.52, 0.46, corniceTrim);
    // Warm recessed under-arcade downlights (makes Qilou inviting at night & rain!)
    for (const lx of [-3.2, 0, 3.2]) {
      addBox(root, lx, H - 0.14, D * 0.5 + arcadeD * 0.5, 0.65, 0.06, 0.28, ceilingLightMat, false, false);
    }

    // 4. Upper Nanyang Qilou Stories (louvered shutters, sculpted balconies w/ bougainvillea, HD AC units & rooftop solar kit!)
    const upperFloors = def.id === "residence_lobby" ? 3 : 2;
    const upperH = upperFloors * 3.1;
    const upperDepth = D + arcadeD;
    const upperZ = arcadeD * 0.5;
    addBox(root, 0, H + upperH * 0.5 + 0.1, upperZ, W, upperH, upperDepth, exteriorMat);
    for (let fl = 0; fl <= upperFloors; fl++) {
      const bandY = H + 0.18 + fl * 3.1;
      addBox(root, 0, bandY, upperZ, W + 0.28, 0.18, upperDepth + 0.28, corniceTrim, false);
    }
    const roofY = H + upperH + 0.1;
    addBox(root, 0, roofY + 0.45, upperZ - upperDepth * 0.48, W, 0.9, 0.26, exteriorMat);
    addBox(root, 0, roofY + 0.45, upperZ + upperDepth * 0.48, W, 0.9, 0.26, exteriorMat);
    addBox(root, -W * 0.48, roofY + 0.45, upperZ, 0.26, 0.9, upperDepth, exteriorMat);
    addBox(root, W * 0.48, roofY + 0.45, upperZ, 0.26, 0.9, upperDepth, exteriorMat);
    // Sculpted Blender rooftop solar water heater + stainless water tank + AC cluster!
    mountGlb(root, "r35_rooftop_kit", -1.4, roofY + 0.05, upperZ - 1.2, Math.PI, 1.0, 1.0, 1.0);

    // Upper-story front & side Nanyang louvered windows, sculpted balconies, multi-room night glass & HD AC units
    for (let fl = 0; fl < upperFloors; fl++) {
      const fy = H + 1.65 + fl * 3.1;
      for (let wi = -1; wi <= 1; wi++) {
        const wx = wi * 3.2;
        const winMat = (fl + wi + 3) % 2 === 0 ? glassWindowLitMat : glassWindowMat;
        // Frame night/day glass strictly INSIDE the sculpted louvered shutter aperture (zero dark bar peeking above!)
        addBox(root, wx, fy - 0.36, pierZ + 0.08, 1.04, 0.92, 0.06, winMat, false, false);
        mountGlb(root, "r35_window_louver", wx, fy - 0.95, pierZ + 0.11, Math.PI, 1.0, 1.0, 1.0);
        // Place sculpted balconies on upper floors (fl >= 1) so the ground-floor Chinese signboard is 100% unobstructed!
        if (fl >= 1 && (wi === 0 || (def.id === "residence_lobby" && wi === -1))) {
          mountGlb(root, "r35_balcony_unit", wx, fy - 1.04, pierZ + 0.10, Math.PI, 0.96, 1.0, 1.0);
        }
        if (wi === 1) {
          mountGlb(root, "r35_ac_unit_hd", wx + 1.48, fy - 0.62, pierZ + 0.18, Math.PI, 1.0, 1.0, 1.0);
        }
      }
      // Side-wall Qilou windows & louvered frames on both +X and -X walls
      for (const side of [-1, 1]) {
        const sx = side * (W * 0.5 + 0.06);
        for (let zi = 0; zi < 2; zi++) {
          const wz = zi === 0 ? -2.2 : 1.4;
          const sWinMat = (fl + zi + (side > 0 ? 1 : 0)) % 2 === 0 ? glassWindowLitMat : glassWindowMat;
          addBox(root, sx, fy - 0.36, upperZ + wz, 0.06, 0.92, 1.04, sWinMat, false, false);
          mountGlb(root, "r35_window_louver", sx + side * 0.05, fy - 0.95, upperZ + wz, side > 0 ? -Math.PI * 0.5 : Math.PI * 0.5, 0.96, 0.96, 0.96);
        }
      }
    }
    // Ground-floor side-wall windows & rain downspouts
    for (const side of [-1, 1]) {
      const sx = side * (W * 0.5 + 0.06);
      addBox(root, sx, 1.95, -0.8, 0.10, 1.35, 2.2, glassWindowLitMat, false, false);
      addBox(root, sx + side * 0.06, 1.95, -0.8, 0.08, 1.46, 2.34, darkFrame, false);
      addBox(root, sx + side * 0.04, H * 0.5 + upperH * 0.45, -D * 0.46, 0.10, H + upperH * 0.9, 0.10, metalGrilleMat, false);
    }

    // 5. High-Legibility Chinese Signboard mounted cleanly forward & above Qilou arch cornice (zero z-clipping!)
    const signTex = makeChineseSignTexture(
      def.name,
      def.subtitle,
      def.id === "qingbuliang_eatery" ? "#8c1d18" : def.id === "haifeng_cafe" ? "#193a47" : def.id === "residence_lobby" ? "#26323f" : "#0e5e46",
      "#fffaf0",
      def.id === "qingbuliang_eatery" ? "#ffd875" : "#a8f0da"
    );
    disposables.push(signTex);
    const signEmissiveMat = new THREE.MeshStandardMaterial({
      map: signTex,
      emissiveMap: signTex,
      emissive: new THREE.Color("#ffffff"),
      emissiveIntensity: 0.35,
      roughness: 0.32,
      metalness: 0.12,
    });
    disposables.push(signEmissiveMat);
    addBox(root, 0, H + 0.52, pierZ + 0.46, 5.8, 1.24, 0.16, signEmissiveMat, false, false);

    // 6. Portal-Culled High-Craft Interior Furnishing Group (100% Sculpted Blender R3.5 Hero Props!)
    for (const lx of [-2.8, 2.8]) {
      addBox(detail, lx, H - 0.16, -0.5, 1.4, 0.05, 0.35, ceilingLightMat, false, false);
    }
    const wainscotMat = def.id === "yefeng_convenience" ? makeMat("#cfe3da", 0.65) : warmWood;
    addBox(detail, 0, 0.46, -D * 0.5 + 0.18, W - 0.36, 0.88, 0.05, wainscotMat, false, false);
    addBox(detail, -W * 0.5 + 0.18, 0.46, 0, 0.05, 0.88, D - 0.36, wainscotMat, false, false);
    addBox(detail, W * 0.5 - 0.18, 0.46, 0, 0.05, 0.88, D - 0.36, wainscotMat, false, false);

    // Warm primary interior PointLight + subtle warm indirect bounce fill so interiors feel cozy & grounded!
    const interiorLight = new THREE.PointLight(
      def.id === "yefeng_convenience" ? "#fff4e4" : "#ffdba8",
      2.2,
      16,
      1.35
    );
    interiorLight.position.set(0, H - 0.65, -0.4);
    detail.add(interiorLight);

    const floorY = 0.08;

    if (def.id === "yefeng_convenience") {
      // Sculpted fluted POS counter + 3 glass-door drink coolers stocked with bottles + 2 stocked snack gondolas + monstera!
      mountGlb(detail, "r35_pos_counter", 3.15, floorY, -1.95, Math.PI, 1.0, 1.0, 1.0, [2.6, 1.1]);
      const convMenuTex = makeMenuBoardTexture(
        "椰风 24H · 海南鲜饮特惠",
        ["冰镇青椰水 ............ ¥12", "热椰丝包 + 豆浆 ........ ¥16", "三亚贵妃芒干 ............ ¥24", "北纬18°防晒喷雾 ........ ¥38"],
        "#0f4c3a",
        "#a8f0da",
        "#fffaf0",
        "#e6fff5"
      );
      disposables.push(convMenuTex);
      const convMenuMat = makeMat("#ffffff", 0.35, 0.05, { map: convMenuTex, emissive: "#b8ffe5", emissiveIntensity: 0.18 });
      addBox(detail, 3.2, 2.28, -D * 0.5 + 0.22, 3.1, 1.55, 0.08, convMenuMat, false);

      // 3 Sculpted glass-door drink coolers with colorful rows of cold drinks!
      for (let ci = 0; ci < 3; ci++) {
        mountGlb(detail, "r35_drink_cooler", -3.4 + ci * 2.05, floorY, -D * 0.5 + 0.55, Math.PI, 1.0, 1.0, 1.0, [1.8, 0.9]);
      }
      // 2 Sculpted double-sided stocked snack gondolas
      for (const gx of [-3.1, -0.7]) {
        mountGlb(detail, "r35_store_gondola", gx, floorY, 0.55, Math.PI * 0.5, 1.0, 1.0, 1.0, [1.1, 2.7]);
      }
      // Window cafe table + potted monstera near entrance
      mountGlb(detail, "r35_cafe_table_set", -3.8, floorY, 2.6, 0.3, 0.88, 0.88, 0.88, [1.6, 1.6]);
      mountGlb(detail, "r35_potted_monstera", 4.4, floorY, 2.6, 0.4, 0.95, 0.95, 0.95, [0.8, 0.8]);
    } else if (def.id === "haifeng_cafe") {
      // Sculpted fluted espresso bar + commercial dual-group espresso machine & pastry vitrine + 3 bentwood cafe sets + rattan pendants + monsteras!
      mountGlb(detail, "r35_pos_counter", 3.15, floorY, -2.0, Math.PI, 1.18, 1.0, 1.05, [3.1, 1.2]);
      mountGlb(detail, "r35_espresso_station", 3.2, floorY + 1.04, -2.0, Math.PI, 1.0, 1.0, 1.0);
      const cafeMenuTex = makeMenuBoardTexture(
        "海风咖啡馆 · HAIFENG CAFE",
        ["兴隆庄园手冲咖啡 ........ ¥28", "三亚厚椰乳生椰拿铁 ...... ¥26", "斑斓椰香千层蛋糕 ........ ¥30", "雨季靠窗观海 · 免费续水"],
        "#1b2830",
        "#c99d62",
        "#ffdf9e",
        "#f4f1ea"
      );
      disposables.push(cafeMenuTex);
      const cafeMenuMat = makeMat("#ffffff", 0.55, 0.05, { map: cafeMenuTex, emissive: "#ffe8bc", emissiveIntensity: 0.14 });
      addBox(detail, 3.1, 2.18, -D * 0.5 + 0.24, 3.6, 1.72, 0.10, cafeMenuMat, false);
      addBox(detail, -2.0, 2.05, -D * 0.5 + 0.22, 2.6, 1.48, 0.08, darkFrame, false);
      addBox(detail, -2.0, 2.05, -D * 0.5 + 0.27, 2.42, 1.32, 0.04, coastalArtMat, false);

      // 3 Sculpted bentwood cafe table & chair sets with coffee cups + woven rattan pendant lamps overhead!
      const tables: Array<[number, number, number]> = [[-3.3, 1.8, 0.15], [-3.3, -0.9, -0.2], [0.1, -1.5, 0.4]];
      for (const [tx, tz, tyaw] of tables) {
        mountGlb(detail, "r35_cafe_table_set", tx, floorY, tz, tyaw, 1.0, 1.0, 1.0, [1.85, 1.85]);
        mountGlb(detail, "r35_pendant_lamp", tx, H - 1.15, tz, 0, 1.0, 1.0, 1.0);
      }
      mountGlb(detail, "r35_potted_monstera", -4.5, floorY, -3.1, 0.6, 1.05, 1.05, 1.05, [0.9, 0.9]);
      mountGlb(detail, "r35_potted_monstera", 4.4, floorY, 2.5, -0.4, 0.95, 0.95, 0.95, [0.85, 0.85]);
      addBox(detail, -W * 0.5 + 0.22, 1.95, -0.5, 0.06, 1.25, 2.15, darkFrame, false);
      addBox(detail, -W * 0.5 + 0.26, 1.95, -0.5, 0.04, 1.12, 2.0, coastalArtMat, false);
    } else if (def.id === "qingbuliang_eatery") {
      // Sculpted serving counter + traditional red-gold menu plaque + ribbed Hainan silk lanterns + 3 marble Qingbuliang dining table sets!
      mountGlb(detail, "r35_pos_counter", 3.1, floorY, -2.2, Math.PI, 1.25, 1.0, 1.05, [3.3, 1.2]);
      const qblMenuTex = makeMenuBoardTexture(
        "阿婆清补凉 · 三亚老字号",
        ["招牌鲜椰奶清补凉 ........ ¥18", "正宗文昌鸡油饭 .......... ¥36", "三亚海鲜抱罗粉 .......... ¥24", "鲜榨老椰奶 · 现熬红豆绿豆"],
        "#7d1713",
        "#f0c158",
        "#ffe394",
        "#fff6e6"
      );
      disposables.push(qblMenuTex);
      const qblMenuMat = makeMat("#ffffff", 0.4, 0.08, { map: qblMenuTex, emissive: "#ffd580", emissiveIntensity: 0.16 });
      addBox(detail, 0.4, 2.18, -D * 0.5 + 0.23, 3.8, 1.72, 0.09, qblMenuMat, false);

      // 3 Sculpted ribbed red-gold Hainan lanterns lifted high & forward so the menu plaque behind them is 100% unobstructed!
      for (const lx of [-2.8, 0, 2.8]) {
        mountGlb(detail, "r35_hainan_lantern", lx, H - 0.84, 1.35, 0, 0.94, 0.94, 0.94);
      }
      // 3 Sculpted marble Qingbuliang dining sets (marble tables, wooden stools, topped coconut bowls & spoons!)
      const dTables: Array<[number, number, number]> = [[-3.1, 1.2, 0], [-3.1, -1.6, 0.1], [0.4, 0.8, -0.1]];
      for (const [tx, tz, tyaw] of dTables) {
        mountGlb(detail, "r35_dining_table_set", tx, floorY, tz, tyaw, 1.0, 1.0, 1.0, [2.0, 1.7]);
      }
      mountGlb(detail, "r35_potted_monstera", -4.4, floorY, 2.8, 0.2, 1.0, 1.0, 1.0, [0.9, 0.9]);
    } else {
      // Residence Lobby: sculpted concierge desk + tufted linen lounge sofa set + cozy reading nook + woven pendants + lush monsteras!
      mountGlb(detail, "r35_pos_counter", 3.3, floorY, -2.1, Math.PI, 1.15, 1.04, 1.0, [3.0, 1.15]);
      const resMenuTex = makeMenuBoardTexture(
        "三亚湾海景公寓 · 业主前台",
        ["24H 管家服务 · 旅居登记", "休息恢复精力 · 次日晨光", "本地云端存档 · 随时续玩", "光明街 180 号 · 步行 3 分钟至海滩"],
        "#22303c",
        "#d8b06a",
        "#f7dfad",
        "#e8eef2"
      );
      disposables.push(resMenuTex);
      const resMenuMat = makeMat("#ffffff", 0.35, 0.1, { map: resMenuTex, emissive: "#ffdf9e", emissiveIntensity: 0.12 });
      addBox(detail, 3.4, 2.25, -D * 0.5 + 0.22, 3.4, 1.55, 0.08, resMenuMat, false);

      // Sculpted tufted lobby sofa & walnut coffee table set + resident coastal reading table nook!
      mountGlb(detail, "r35_lobby_sofa_set", -2.9, floorY, 0.5, Math.PI * 0.5, 1.08, 1.08, 1.08, [3.2, 2.4]);
      mountGlb(detail, "r35_cafe_table_set", 1.8, floorY, 1.4, -0.35, 0.96, 0.96, 0.96, [1.8, 1.8]);
      mountGlb(detail, "r35_pendant_lamp", -2.6, H - 1.15, 0.5, 0, 1.15, 1.15, 1.15);
      mountGlb(detail, "r35_pendant_lamp", 1.8, H - 1.15, 1.4, 0, 1.0, 1.0, 1.0);
      mountGlb(detail, "r35_pendant_lamp", 3.2, H - 1.15, -2.0, 0, 1.0, 1.0, 1.0);
      addBox(detail, -W * 0.5 + 0.22, 2.1, 0.5, 0.06, 1.35, 2.35, darkFrame, false);
      addBox(detail, -W * 0.5 + 0.26, 2.1, 0.5, 0.04, 1.22, 2.2, coastalArtMat, false);
      addBox(detail, W * 0.5 - 0.22, 2.05, 0.6, 0.06, 1.25, 2.1, darkFrame, false);
      addBox(detail, W * 0.5 - 0.26, 2.05, 0.6, 0.04, 1.12, 1.96, coastalArtMat, false);
      addBox(detail, -1.2, 1.35, -D * 0.5 + 0.22, 2.2, 2.55, 0.10, makeMat("#aeb6bc", 0.28, 0.82), false);
      mountGlb(detail, "r35_potted_monstera", -4.4, floorY, 3.0, 0.3, 1.25, 1.25, 1.25, [1.0, 1.0]);
      mountGlb(detail, "r35_potted_monstera", 4.5, floorY, 2.8, -0.3, 1.05, 1.05, 1.05, [0.9, 0.9]);
      mountGlb(detail, "r35_potted_monstera", 0.5, floorY, -3.2, -0.5, 1.05, 1.05, 1.05, [0.9, 0.9]);
    }

    // Flush merged static exterior & interior geometry batches (slashes draw calls!)
    flushBatches();

    // 7. Compute world-space collision AABBs (3 outer walls + split front wall leaving 2.6m doorway walkable!)
    const rotCos = Math.cos(def.yaw);
    const rotSin = Math.sin(def.yaw);
    const localBoxToWorldAabb = (idSuffix: string, lx: number, lz: number, sx: number, sz: number): CityAabb => {
      const wx = def.center[0] + lx * rotCos + lz * rotSin;
      const wz = def.center[2] - lx * rotSin + lz * rotCos;
      const hw = (Math.abs(sx * rotCos) + Math.abs(sz * rotSin)) * 0.5;
      const hd = (Math.abs(sx * rotSin) + Math.abs(sz * rotCos)) * 0.5;
      return {
        id: `int_${def.id}_${idSuffix}`,
        min_x: wx - hw,
        max_x: wx + hw,
        min_z: wz - hd,
        max_z: wz + hd,
        max_y: def.center[1] + H + upperH,
      };
    };

    const wallAabbs: CityAabb[] = [
      localBoxToWorldAabb("back", 0, -D * 0.5, W, 0.42),
      localBoxToWorldAabb("left", -W * 0.5, 0, 0.42, D),
      localBoxToWorldAabb("right", W * 0.5, 0, 0.42, D),
      localBoxToWorldAabb("front_l", -(doorW * 0.5 + sideSegW * 0.5), D * 0.5, sideSegW - 0.1, 0.42),
      localBoxToWorldAabb("front_r", doorW * 0.5 + sideSegW * 0.5, D * 0.5, sideSegW - 0.1, 0.42),
    ];
    allWallAabbs.push(...wallAabbs);

    const insideBounds = {
      minX: def.center[0] - W * 0.46,
      maxX: def.center[0] + W * 0.46,
      minZ: def.center[2] - D * 0.46,
      maxZ: def.center[2] + D * 0.46,
    };

    interiors.push({
      def,
      root,
      interiorDetailGroup: detail,
      doorMesh,
      doorClosedPos,
      doorOpenPos,
      doorOpen: false,
      doorAnim: 0,
      interiorLight,
      signEmissiveMat,
      wallAabbs,
      insideBounds,
    });
  }

  const isOpenAtHour = (def: InteriorDef, hour: number): boolean => {
    const h = ((hour % 24) + 24) % 24;
    if (def.openHour === 0 && def.closeHour >= 24) return true;
    return h >= def.openHour && h <= def.closeHour;
  };

  const toggleDoor = (id: InteriorDef["id"], forceOpen?: boolean): boolean => {
    const it = interiors.find((x) => x.def.id === id);
    if (!it) return false;
    it.doorOpen = forceOpen !== undefined ? forceOpen : !it.doorOpen;
    return it.doorOpen;
  };

  const getInteriorAtPos = (x: number, z: number): InteriorRuntime | null => {
    for (const it of interiors) {
      const b = it.insideBounds;
      if (x >= b.minX && x <= b.maxX && z >= b.minZ && z <= b.maxZ) {
        return it;
      }
    }
    return null;
  };

  const getById = (id: InteriorDef["id"]) => interiors.find((x) => x.def.id === id);

  // Reference mats to avoid unused-param warning while keeping future hook clean
  void mats;

  return {
    group,
    interiors,
    allWallAabbs,
    toggleDoor,
    getInteriorAtPos,
    getById,
    isOpenAtHour,
    update(dtSec: number, playerPos: THREE.Vector3, nightFactor: number, hour: number) {
      glassWindowLitMat.emissiveIntensity = nightFactor * 1.45;
      glassDoorMat.emissiveIntensity = nightFactor * 0.24;
      for (const it of interiors) {
        const dx = playerPos.x - it.def.center[0];
        const dz = playerPos.z - it.def.center[2];
        const distSq = dx * dx + dz * dz;

        // Portal/distance culling: keep nearby storefront interiors visible up to 46m (glowing shops on Guangming St without inflating distant draw calls!)
        const near = distSq < 46 * 46;
        it.interiorDetailGroup.visible = near;

        // Auto-open glass door smoothly when player walks within 2.6m of an open venue!
        const doorDx = playerPos.x - it.def.doorPos[0];
        const doorDz = playerPos.z - it.def.doorPos[2];
        const nearDoor = doorDx * doorDx + doorDz * doorDz < 2.6 * 2.6;
        const venueOpen = isOpenAtHour(it.def, hour);
        if (nearDoor && venueOpen) {
          it.doorOpen = true;
        } else if (!nearDoor && distSq > 14 * 14) {
          it.doorOpen = false;
        }

        const targetAnim = it.doorOpen ? 1 : 0;
        it.doorAnim += (targetAnim - it.doorAnim) * Math.min(1, dtSec * 6.5);
        it.doorMesh.position.lerpVectors(it.doorClosedPos, it.doorOpenPos, it.doorAnim);

        // Evening/night luminous Chinese signboards & warm interior point lights
        it.signEmissiveMat.emissiveIntensity = venueOpen ? 0.35 + nightFactor * 1.45 : 0.08;
        it.interiorLight.visible = near && venueOpen;
        it.interiorLight.intensity = 2.0 + nightFactor * 3.6;
      }
    },
    dispose() {
      for (const d of disposables) d.dispose();
    },
  };
}
