import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import type { CityManifest } from "./types";
import { enhanceCityMaterial, type MasterMaterialLibrary } from "./materials";
import type { TerrainSystem } from "./terrain";
import type { PropTransform } from "./buildings";

export interface FloraAndStreetSystem {
  group: THREE.Group;
  roadSurfaceMeshes: THREE.Object3D[];
  stats: {
    floraInstances: number;
    furnitureInstances: number;
    buildingPropInstances: number;
    instancedMeshes: number;
  };
  deployBuildingProps: (
    acUnits: PropTransform[],
    solarHeaters: PropTransform[],
    waterTanks: PropTransform[]
  ) => Promise<void>;
  dispose: () => void;
}

interface ProtoPart {
  geometry: THREE.BufferGeometry;
  material: THREE.Material;
  castShadow: boolean;
  receiveShadow: boolean;
  colorize?: "foliage" | "sedan" | "scooter";
}

function buildRoadAndSidewalkMeshes(
  manifest: CityManifest,
  terrain: TerrainSystem,
  mats: MasterMaterialLibrary,
  csmSetup: (m: THREE.Material) => void,
  disposables: Array<{ dispose: () => void }>
): { group: THREE.Group; roadSurfaceMeshes: THREE.Object3D[] } {
  const group = new THREE.Group();
  group.name = "R2_RoadsAndBoardwalk";
  const roadSurfaceMeshes: THREE.Object3D[] = [];

  const roadPos: number[] = [];
  const roadNrm: number[] = [];
  const roadUv: number[] = [];
  const roadIdx: number[] = [];

  const swPos: number[] = [];
  const swNrm: number[] = [];
  const swUv: number[] = [];
  const swIdx: number[] = [];

  const curbGeos: THREE.BufferGeometry[] = [];
  const markPos: number[] = [];
  const markNrm: number[] = [];
  const markUv: number[] = [];
  const markIdx: number[] = [];

  const pushQuad = (
    posArr: number[],
    nrmArr: number[],
    uvArr: number[],
    idxArr: number[],
    p0: [number, number, number],
    p1: [number, number, number],
    p2: [number, number, number],
    p3: [number, number, number],
    uvs: [number, number, number, number, number, number, number, number]
  ) => {
    const base = posArr.length / 3;
    posArr.push(...p0, ...p1, ...p2, ...p3);
    for (let k = 0; k < 4; k++) nrmArr.push(0, 1, 0);
    uvArr.push(...uvs);
    // Compute Y component of (p1 - p0) x (p2 - p0) to guarantee upward (+Y) CCW winding!
    const ax = p1[0] - p0[0], az = p1[2] - p0[2];
    const bx = p2[0] - p0[0], bz = p2[2] - p0[2];
    const crossY = az * bx - ax * bz;
    if (crossY >= 0) {
      idxArr.push(base, base + 1, base + 2, base, base + 2, base + 3);
    } else {
      idxArr.push(base, base + 2, base + 1, base, base + 3, base + 2);
    }
  };

  for (const r of manifest.roads) {
    const pts = r.points_xz;
    const hw = r.width_m * 0.5;
    const sw = r.sidewalk_m;
    let distAcc = 0;

    for (let i = 0; i < pts.length - 1; i++) {
      const [ax, az] = pts[i];
      const [bx, bz] = pts[i + 1];
      const dx = bx - ax;
      const dz = bz - az;
      const seg = Math.hypot(dx, dz);
      if (seg < 0.2) continue;
      // Right-hand perpendicular in XZ: (+dz, -dx) -> cross(dir, right) = +Y up!
      const rx = -dz / seg;
      const rz = dx / seg;

      // Subdivide long segments (~8m) so road conforms cleanly to coastal grade
      const nSub = Math.max(1, Math.ceil(seg / 8.0));
      for (let s = 0; s < nSub; s++) {
        const t0 = s / nSub;
        const t1 = (s + 1) / nSub;
        const x0 = ax + dx * t0;
        const z0 = az + dz * t0;
        const x1 = ax + dx * t1;
        const z1 = az + dz * t1;
        const sLen = seg / nSub;

        const y0 = Math.max(2.06, terrain.sampleGroundHeight(x0, z0) + 0.09);
        const y1 = Math.max(2.06, terrain.sampleGroundHeight(x1, z1) + 0.09);
        const u0 = distAcc * 0.16;
        const u1 = (distAcc + sLen) * 0.16;

        // Carriageway asphalt quad (+Y facing: [left0, left1, right1, right0])
        pushQuad(
          roadPos, roadNrm, roadUv, roadIdx,
          [x0 - rx * hw, y0, z0 - rz * hw],
          [x1 - rx * hw, y1, z1 - rz * hw],
          [x1 + rx * hw, y1, z1 + rz * hw],
          [x0 + rx * hw, y0, z0 + rz * hw],
          [0, u0, 0, u1, r.width_m * 0.16, u1, r.width_m * 0.16, u0]
        );

        // Road dashed centerline & shoulder markings on wide streets (>= 7.5m)
        if (r.width_m >= 7.5) {
          const mw = 0.24;
          const my0 = y0 + 0.015;
          const my1 = y1 + 0.015;
          pushQuad(
            markPos, markNrm, markUv, markIdx,
            [x0 - rx * mw, my0, z0 - rz * mw],
            [x1 - rx * mw, my1, z1 - rz * mw],
            [x1 + rx * mw, my1, z1 + rz * mw],
            [x0 + rx * mw, my0, z0 + rz * mw],
            [0.45, u0 * 0.85, 0.45, u1 * 0.85, 0.55, u1 * 0.85, 0.55, u0 * 0.85]
          );
        }

        // Raised granite sidewalks & 14cm curbs on both sides
        if (sw > 0.4) {
          for (const side of [-1, 1] as const) {
            const inner = hw + 0.14;
            const outer = hw + sw;
            const sy0 = y0 + 0.14;
            const sy1 = y1 + 0.14;
            const pA: [number, number, number] = [x0 + rx * side * inner, sy0, z0 + rz * side * inner];
            const pB: [number, number, number] = [x1 + rx * side * inner, sy1, z1 + rz * side * inner];
            const pC: [number, number, number] = [x1 + rx * side * outer, sy1, z1 + rz * side * outer];
            const pD: [number, number, number] = [x0 + rx * side * outer, sy0, z0 + rz * side * outer];
            if (side > 0) {
              pushQuad(swPos, swNrm, swUv, swIdx, pA, pB, pC, pD, [0, distAcc * 0.45, 0, (distAcc + sLen) * 0.45, sw * 0.45, (distAcc + sLen) * 0.45, sw * 0.45, distAcc * 0.45]);
            } else {
              pushQuad(swPos, swNrm, swUv, swIdx, pD, pC, pB, pA, [0, distAcc * 0.45, 0, (distAcc + sLen) * 0.45, sw * 0.45, (distAcc + sLen) * 0.45, sw * 0.45, distAcc * 0.45]);
            }

            // 15cm granite curb bar
            const cxM = 0.5 * (x0 + x1) + rx * side * (hw + 0.08);
            const czM = 0.5 * (z0 + z1) + rz * side * (hw + 0.08);
            const cyM = 0.5 * (y0 + y1) + 0.075;
            const curb = new THREE.BoxGeometry(0.16, 0.16, sLen + 0.06);
            const yaw = Math.atan2(dx, dz);
            curb.applyMatrix4(new THREE.Matrix4().makeRotationY(yaw));
            curb.applyMatrix4(new THREE.Matrix4().makeTranslation(cxM, cyM, czM));
            curbGeos.push(curb);
          }
        }

        distAcc += sLen;
      }
    }
  }

  // Footways (pedestrian coastal promenade & alley connectors)
  for (const fw of manifest.footways) {
    const pts = fw.points_xz;
    const hw = Math.max(1.1, fw.width_m * 0.5);
    let dAcc = 0;
    for (let i = 0; i < pts.length - 1; i++) {
      const [ax, az] = pts[i];
      const [bx, bz] = pts[i + 1];
      const dx = bx - ax;
      const dz = bz - az;
      const seg = Math.hypot(dx, dz);
      if (seg < 0.2) continue;
      const rx = -dz / seg;
      const rz = dx / seg;
      const y0 = Math.max(1.35, terrain.sampleGroundHeight(ax, az) + 0.07);
      const y1 = Math.max(1.35, terrain.sampleGroundHeight(bx, bz) + 0.07);
      pushQuad(
        swPos, swNrm, swUv, swIdx,
        [ax - rx * hw, y0, az - rz * hw],
        [bx - rx * hw, y1, bz - rz * hw],
        [bx + rx * hw, y1, bz + rz * hw],
        [ax + rx * hw, y0, az + rz * hw],
        [0, dAcc * 0.45, 0, (dAcc + seg) * 0.45, hw * 0.9, (dAcc + seg) * 0.45, hw * 0.9, dAcc * 0.45]
      );
      dAcc += seg;
    }
  }

  if (roadPos.length > 0) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(roadPos, 3));
    geo.setAttribute("normal", new THREE.Float32BufferAttribute(roadNrm, 3));
    geo.setAttribute("uv", new THREE.Float32BufferAttribute(roadUv, 2));
    geo.setIndex(roadIdx);
    disposables.push(geo);
    const mesh = new THREE.Mesh(geo, mats.roadMat);
    mesh.name = "R2_AsphaltRoads";
    mesh.receiveShadow = true;
    group.add(mesh);
    roadSurfaceMeshes.push(mesh);
  }

  if (swPos.length > 0) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(swPos, 3));
    geo.setAttribute("normal", new THREE.Float32BufferAttribute(swNrm, 3));
    geo.setAttribute("uv", new THREE.Float32BufferAttribute(swUv, 2));
    geo.setIndex(swIdx);
    disposables.push(geo);
    const mesh = new THREE.Mesh(geo, mats.sidewalkMat);
    mesh.name = "R2_GraniteSidewalks";
    mesh.receiveShadow = true;
    group.add(mesh);
    roadSurfaceMeshes.push(mesh);
  }

  if (curbGeos.length > 0) {
    const curbMat = new THREE.MeshStandardMaterial({ color: new THREE.Color("#cbc4b8"), roughness: 0.78 });
    enhanceCityMaterial(curbMat, {
      cacheTag: "CURB_GRANITE",
      wettable: true,
      porousDarken: 0.68,
      wetRoughness: 0.22,
      wetnessUniforms: mats.wetnessUniforms,
      heightFogUniforms: mats.heightFogUniforms,
    });
    csmSetup(curbMat);
    const merged = mergeGeometries(curbGeos, false);
    for (const g of curbGeos) g.dispose();
    if (merged) {
      disposables.push(merged, curbMat);
      const mesh = new THREE.Mesh(merged, curbMat);
      mesh.name = "R2_GraniteCurbs";
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      group.add(mesh);
    }
  }

  if (markPos.length > 0) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(markPos, 3));
    geo.setAttribute("normal", new THREE.Float32BufferAttribute(markNrm, 3));
    geo.setAttribute("uv", new THREE.Float32BufferAttribute(markUv, 2));
    geo.setIndex(markIdx);
    disposables.push(geo);
    const mesh = new THREE.Mesh(geo, mats.decalMarkMat);
    mesh.name = "R2_RoadMarkings";
    mesh.receiveShadow = true;
    group.add(mesh);
  }

  // Coastal Timber Boardwalk along Sanya Bay beach (deck + timber posts + sea-side rail!)
  const bpts = manifest.boardwalk_pts;
  if (bpts && bpts.length >= 2) {
    const bwPos: number[] = [];
    const bwNrm: number[] = [];
    const bwUv: number[] = [];
    const bwIdx: number[] = [];
    const postGeos: THREE.BufferGeometry[] = [];
    const hw = 1.75;
    let dAcc = 0;

    for (let i = 0; i < bpts.length - 1; i++) {
      const [ax, ay, az] = bpts[i];
      const [bx, by, bz] = bpts[i + 1];
      const dx = bx - ax;
      const dz = bz - az;
      const seg = Math.hypot(dx, dz);
      if (seg < 0.1) continue;
      const rx = -dz / seg;
      const rz = dx / seg;
      const deckY0 = Math.max(ay, terrain.sampleGroundHeight(ax, az) + 0.24);
      const deckY1 = Math.max(by, terrain.sampleGroundHeight(bx, bz) + 0.24);

      pushQuad(
        bwPos, bwNrm, bwUv, bwIdx,
        [ax - rx * hw, deckY0, az - rz * hw],
        [bx - rx * hw, deckY1, bz - rz * hw],
        [bx + rx * hw, deckY1, bz + rz * hw],
        [ax + rx * hw, deckY0, az + rz * hw],
        [0, dAcc * 0.5, 0, (dAcc + seg) * 0.5, hw, (dAcc + seg) * 0.5, hw, dAcc * 0.5]
      );

      // Low coastal timber edge curb sleepers (real Sanya Bay Coconut Dream Corridor style — never clips benches!)
      const railYaw = Math.atan2(dx, dz);
      for (const side of [-1, 1] as const) {
        const sleeper = new THREE.BoxGeometry(0.12, 0.14, seg + 0.06);
        sleeper.applyMatrix4(new THREE.Matrix4().makeRotationY(railYaw));
        sleeper.translate(0.5 * (ax + bx) + rx * side * (hw - 0.08), 0.5 * (deckY0 + deckY1) + 0.07, 0.5 * (az + bz) + rz * side * (hw - 0.08));
        postGeos.push(sleeper);
      }
      // Subtle low timber mooring/edge bollards every 6m along seaward edge only
      const nPosts = Math.max(1, Math.round(seg / 6.0));
      for (let p = 0; p < nPosts; p++) {
        const t = p / nPosts;
        const px = ax + dx * t;
        const pz = az + dz * t;
        const py = deckY0 + (deckY1 - deckY0) * t;
        const post = new THREE.BoxGeometry(0.11, 0.34, 0.11);
        post.translate(px - rx * (hw - 0.08), py + 0.17, pz - rz * (hw - 0.08));
        postGeos.push(post);
      }

      dAcc += seg;
    }

    const bwGeo = new THREE.BufferGeometry();
    bwGeo.setAttribute("position", new THREE.Float32BufferAttribute(bwPos, 3));
    bwGeo.setAttribute("normal", new THREE.Float32BufferAttribute(bwNrm, 3));
    bwGeo.setAttribute("uv", new THREE.Float32BufferAttribute(bwUv, 2));
    bwGeo.setIndex(bwIdx);
    disposables.push(bwGeo);
    const bwMesh = new THREE.Mesh(bwGeo, mats.boardwalkMat);
    bwMesh.name = "R2_CoastalBoardwalk";
    bwMesh.castShadow = true;
    bwMesh.receiveShadow = true;
    group.add(bwMesh);
    roadSurfaceMeshes.push(bwMesh);

    if (postGeos.length > 0) {
      const mergedPosts = mergeGeometries(postGeos, false);
      for (const g of postGeos) g.dispose();
      if (mergedPosts) {
        disposables.push(mergedPosts);
        const postMesh = new THREE.Mesh(mergedPosts, mats.boardwalkMat);
        postMesh.name = "R2_BoardwalkRailings";
        postMesh.castShadow = true;
        postMesh.receiveShadow = true;
        group.add(postMesh);
      }
    }
  }

  // Road Wear Decals (97 from manifest: manholes, asphalt patches, coastal sand drifts)
  const decalBatches: Record<string, { mat: THREE.Material; pos: number[]; nrm: number[]; uv: number[]; idx: number[] }> = {
    manhole: { mat: mats.decalManholeMat, pos: [], nrm: [], uv: [], idx: [] },
    patch: { mat: mats.decalPatchMat, pos: [], nrm: [], uv: [], idx: [] },
    sand_drift: { mat: mats.decalSandMat, pos: [], nrm: [], uv: [], idx: [] },
  };

  for (const d of manifest.decals) {
    const bkt = decalBatches[d.kind];
    if (!bkt) continue;
    const [x, , z] = d.pos;
    const y = Math.max(2.045, terrain.sampleGroundHeight(x, z) + 0.055);
    const w = (d.kind === "manhole" ? 0.78 : d.kind === "patch" ? 2.4 : 4.2) * (d.scale || 1.0);
    const l = (d.kind === "manhole" ? 0.78 : d.kind === "patch" ? 4.2 : 6.0) * (d.scale || 1.0);
    const c = Math.cos(d.yaw);
    const s = Math.sin(d.yaw);
    const rotPt = (lx: number, lz: number): [number, number, number] => [x + lx * c + lz * s, y, z - lx * s + lz * c];
    pushQuad(
      bkt.pos, bkt.nrm, bkt.uv, bkt.idx,
      rotPt(-w * 0.5, -l * 0.5),
      rotPt(-w * 0.5, l * 0.5),
      rotPt(w * 0.5, l * 0.5),
      rotPt(w * 0.5, -l * 0.5),
      [0, 0, 0, 1, 1, 1, 1, 0]
    );
  }

  for (const [kind, bkt] of Object.entries(decalBatches)) {
    if (bkt.pos.length === 0) continue;
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(bkt.pos, 3));
    g.setAttribute("normal", new THREE.Float32BufferAttribute(bkt.nrm, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(bkt.uv, 2));
    g.setIndex(bkt.idx);
    disposables.push(g);
    const m = new THREE.Mesh(g, bkt.mat);
    m.name = `R2_Decal_${kind}`;
    m.receiveShadow = true;
    group.add(m);
  }

  return { group, roadSurfaceMeshes };
}

export async function createFloraAndStreetSystem(
  manifest: CityManifest,
  terrain: TerrainSystem,
  mats: MasterMaterialLibrary,
  csmSetup: (m: THREE.Material) => void
): Promise<FloraAndStreetSystem> {
  const group = new THREE.Group();
  group.name = "R2_FloraAndStreet";
  const disposables: Array<{ dispose: () => void }> = [];

  // 1. Roads, Sidewalks, Curbs, Boardwalk, Decals
  const { group: roadGrp, roadSurfaceMeshes } = buildRoadAndSidewalkMeshes(
    manifest,
    terrain,
    mats,
    csmSetup,
    disposables
  );
  group.add(roadGrp);

  // 2. Shared GLTF + Meshopt loader
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);

  // Extra master materials for planter stone, granite tree pit, soil, lamp glow
  const makeStdMat = (hex: string, rough: number, metal: number, tag: string, nightEmissive?: { hex: string; intensity: number }) => {
    const m = new THREE.MeshStandardMaterial({
      color: new THREE.Color(hex),
      roughness: rough,
      metalness: metal,
      emissive: nightEmissive ? new THREE.Color(nightEmissive.hex) : new THREE.Color("#000000"),
      emissiveIntensity: 0.0,
    });
    enhanceCityMaterial(m, {
      cacheTag: tag,
      wettable: metal < 0.5,
      porousDarken: 0.72,
      wetRoughness: 0.25,
      wetnessUniforms: mats.wetnessUniforms,
      heightFogUniforms: mats.heightFogUniforms,
    });
    csmSetup(m);
    if (nightEmissive) {
      mats.emissiveMaterials.push({ material: m, dayIntensity: 0.0, nightIntensity: nightEmissive.intensity });
    }
    disposables.push(m);
    return m;
  };

  const planterStoneMat = makeStdMat("#9a8775", 0.82, 0.0, "R2_PLANTER_STONE");
  const treePitGraniteMat = makeStdMat("#a8a298", 0.74, 0.0, "R2_TREEPIT_GRANITE");
  const treePitSoilMat = makeStdMat("#2c231c", 0.95, 0.0, "R2_TREEPIT_SOIL");
  const lampHeadMat = makeStdMat("#f2ead8", 0.25, 0.1, "R2_LAMP_HEAD", { hex: "#ffd08a", intensity: 4.5 });

  let urbanMatSeq = 0;

  async function loadProtoParts(
    url: string,
    overrideFn?: (matName: string, origMat: THREE.Material) => { mat: THREE.Material; colorize?: ProtoPart["colorize"] } | null,
    castShadow = true
  ): Promise<ProtoPart[]> {
    const gltf = await loader.loadAsync(url);
    gltf.scene.updateMatrixWorld(true);
    const parts: ProtoPart[] = [];

    gltf.scene.traverse((obj) => {
      if (!(obj as THREE.Mesh).isMesh) return;
      const mesh = obj as THREE.Mesh;
      const bakedGeo = mesh.geometry.clone();
      // Critical: Meshopt/KHR_mesh_quantization stores Int16/Int8 attributes scaled by node matrixWorld.
      // Convert to Float32 BEFORE applyMatrix4 so floating-point meter coords are never truncated to Int16!
      for (const attrName of ["position", "normal", "uv"] as const) {
        const attr = bakedGeo.getAttribute(attrName);
        if (!attr) continue;
        const isPlainFloat = attr instanceof THREE.BufferAttribute && attr.array instanceof Float32Array && !attr.normalized;
        if (!isPlainFloat) {
          const arr = new Float32Array(attr.count * attr.itemSize);
          for (let i = 0; i < attr.count; i++) {
            arr[i * attr.itemSize + 0] = attr.getX(i);
            if (attr.itemSize >= 2) arr[i * attr.itemSize + 1] = attr.getY(i);
            if (attr.itemSize >= 3) arr[i * attr.itemSize + 2] = attr.getZ(i);
          }
          bakedGeo.setAttribute(attrName, new THREE.BufferAttribute(arr, attr.itemSize));
        }
      }
      bakedGeo.applyMatrix4(mesh.matrixWorld);
      bakedGeo.computeBoundingBox();
      bakedGeo.computeBoundingSphere();
      disposables.push(bakedGeo);

      const origMat = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material;
      const mName = origMat?.name || mesh.name || "";
      let mat: THREE.Material = origMat;
      let colorize: ProtoPart["colorize"] = undefined;

      const ov = overrideFn ? overrideFn(mName, origMat) : null;
      if (ov) {
        mat = ov.mat;
        colorize = ov.colorize;
      } else if (origMat instanceof THREE.MeshStandardMaterial) {
        const cloned = origMat.clone();
        const isLamp = /lamp|bulb|head|glow/i.test(mName) && !/pole|base|headlight|taillight/i.test(mName);
        if (isLamp) {
          mat = lampHeadMat;
        } else {
          if (/SignalGreen/i.test(mName)) {
            cloned.emissive.set("#22ee55");
            cloned.emissiveIntensity = 2.1;
          } else if (/SignalRed/i.test(mName)) {
            cloned.color.set("#3a1412");
            cloned.emissive.set("#55120e");
            cloned.emissiveIntensity = 0.15;
          } else if (/Headlight/i.test(mName)) {
            cloned.color.set("#f2efe6");
            cloned.roughness = 0.10;
            cloned.metalness = 0.15;
            cloned.emissive.set("#fff0cc");
            cloned.emissiveIntensity = 0.0;
            mats.emissiveMaterials.push({ material: cloned, dayIntensity: 0.0, nightIntensity: 2.0 });
          } else if (/Taillight/i.test(mName)) {
            cloned.color.set("#991814");
            cloned.roughness = 0.16;
            cloned.metalness = 0.10;
            cloned.emissive.set("#ff2418");
            cloned.emissiveIntensity = 0.0;
            mats.emissiveMaterials.push({ material: cloned, dayIntensity: 0.0, nightIntensity: 1.6 });
          } else if (/Windshield/i.test(mName)) {
            cloned.color.set("#0d1822");
            cloned.roughness = 0.06;
            cloned.metalness = 0.58;
            cloned.envMapIntensity = 1.75;
          } else if (/SedanPaint/i.test(mName)) {
            cloned.color.set("#ffffff");
            cloned.roughness = 0.20;
            cloned.metalness = 0.42;
            colorize = "sedan";
          } else if (/ScooterPaint/i.test(mName)) {
            colorize = "scooter";
          }
          enhanceCityMaterial(cloned, {
            cacheTag: `URB_${urbanMatSeq++}`,
            wettable: cloned.metalness < 0.5,
            porousDarken: 0.78,
            wetRoughness: 0.22,
            wetnessUniforms: mats.wetnessUniforms,
            heightFogUniforms: mats.heightFogUniforms,
          });
          csmSetup(cloned);
          disposables.push(cloned);
          mat = cloned;
        }
      }
      parts.push({ geometry: bakedGeo, material: mat, castShadow, receiveShadow: true, colorize });
    });
    return parts;
  }

  // Load all Flora & Furniture GLB prototypes concurrently!
  const protoPromises: Array<[string, Promise<ProtoPart[]>]> = [];

  for (let i = 1; i <= 8; i++) {
    protoPromises.push([
      `palm_${i}`,
      loadProtoParts(`/art-lab/experiments/B/assets/glb/palm_hero_0${i}.glb`, (mName) => {
        if (mName.includes("Frond")) return { mat: mats.palmFrondMat, colorize: "foliage" };
        if (mName.includes("Trunk") || mName.includes("Palm")) return { mat: mats.palmTrunkMat };
        return { mat: mats.barkMat };
      }),
    ]);
  }
  for (let i = 1; i <= 3; i++) {
    protoPromises.push([
      `banyan_${i}`,
      loadProtoParts(`/art-lab/round2/assets/glb/flora/r2_banyan_0${i}.glb`, (mName) => {
        if (mName.includes("Bark") || mName.includes("Trunk")) return { mat: mats.barkMat };
        return { mat: mats.banyanLeafMat, colorize: "foliage" };
      }),
    ]);
    protoPromises.push([
      `terminalia_${i}`,
      loadProtoParts(`/art-lab/round2/assets/glb/flora/r2_terminalia_0${i}.glb`, (mName) => {
        if (mName.includes("Bark") || mName.includes("Trunk")) return { mat: mats.barkMat };
        return { mat: mats.terminaliaLeafMat, colorize: "foliage" };
      }),
    ]);
  }
  protoPromises.push([
    "fern_1",
    loadProtoParts("/art-lab/round2/assets/glb/flora/r2_shrub_fern.glb", () => ({ mat: mats.shrubMat, colorize: "foliage" }), false),
  ]);
  protoPromises.push([
    "bougainvillea_1",
    loadProtoParts("/art-lab/round2/assets/glb/flora/r2_shrub_bougainvillea.glb", () => ({ mat: mats.shrubMat }), false),
  ]);
  protoPromises.push([
    "planter_1",
    loadProtoParts("/art-lab/round2/assets/glb/flora/r2_planter_qilou.glb", (mName) => {
      if (mName.includes("Stone") || mName.includes("Box")) return { mat: planterStoneMat };
      return { mat: mats.shrubMat };
    }),
  ]);
  protoPromises.push([
    "tree_pit",
    loadProtoParts("/art-lab/round2/assets/glb/flora/r2_tree_pit.glb", (mName) => {
      if (mName.includes("Soil")) return { mat: treePitSoilMat };
      return { mat: treePitGraniteMat };
    }, false),
  ]);

  const urbanUrls: Array<[string, string]> = [
    ["street_lamp", "/art-lab/experiments/B/assets/glb/street_lamp.glb"],
    ["bollard", "/art-lab/experiments/B/assets/glb/coastal_bollard.glb"],
    ["traffic_light", "/art-lab/round2/assets/glb/urban/r2_traffic_light.glb"],
    ["bus_shelter", "/art-lab/round2/assets/glb/urban/r2_bus_shelter.glb"],
    ["bench", "/art-lab/round2/assets/glb/urban/r2_bench.glb"],
    ["trash_bin", "/art-lab/round2/assets/glb/urban/r2_trash_bin.glb"],
    ["scooter", "/art-lab/round2/assets/glb/urban/r2_scooter.glb"],
    ["sedan", "/art-lab/round2/assets/glb/urban/r2_sedan.glb"],
    ["beach_umbrella", "/art-lab/round2/assets/glb/urban/r2_beach_umbrella.glb"],
    ["lifeguard_post", "/art-lab/round2/assets/glb/urban/r2_lifeguard_post.glb"],
  ];
  for (const [k, url] of urbanUrls) {
    protoPromises.push([k, loadProtoParts(url, undefined, k !== "bollard" && k !== "trash_bin")]);
  }

  const protos = new Map<string, ProtoPart[]>();
  const loaded = await Promise.all(protoPromises.map(async ([k, p]) => [k, await p] as const));
  for (const [k, parts] of loaded) protos.set(k, parts);

  const sedanColors = ["#eef0f2", "#c8ced4", "#363c44", "#1f344d", "#d8cfb8", "#6d2926", "#4b5a5e"].map((h) => new THREE.Color(h));
  const scooterColors = ["#2e6a99", "#d94e34", "#eae6dc", "#307358", "#e0a52c", "#424a54"].map((h) => new THREE.Color(h));

  let instancedMeshCount = 0;

  function buildInstancedGroup(
    name: string,
    key: string,
    placements: PropTransform[]
  ): number {
    const parts = protos.get(key);
    if (!parts || placements.length === 0) return 0;

    const dummy = new THREE.Object3D();
    const tmpCol = new THREE.Color();

    for (let pi = 0; pi < parts.length; pi++) {
      const part = parts[pi];
      const im = new THREE.InstancedMesh(part.geometry, part.material, placements.length);
      im.name = `Inst_${name}_${pi}`;
      im.castShadow = part.castShadow;
      im.receiveShadow = part.receiveShadow;

      for (let i = 0; i < placements.length; i++) {
        const pl = placements[i];
        dummy.position.set(pl.pos[0], pl.pos[1], pl.pos[2]);
        dummy.rotation.set(0, pl.yaw, 0);
        dummy.scale.setScalar(pl.scale);
        dummy.updateMatrix();
        im.setMatrixAt(i, dummy.matrix);

        if (part.colorize === "foliage") {
          const jitter = 0.88 + ((i * 73) % 25) * 0.01;
          tmpCol.setRGB(jitter * 0.98, jitter * 1.02, jitter * 0.94);
          im.setColorAt(i, tmpCol);
        } else if (part.colorize === "sedan") {
          im.setColorAt(i, sedanColors[i % sedanColors.length]);
        } else if (part.colorize === "scooter") {
          im.setColorAt(i, scooterColors[i % scooterColors.length]);
        }
      }
      im.instanceMatrix.needsUpdate = true;
      if (im.instanceColor) im.instanceColor.needsUpdate = true;
      group.add(im);
      instancedMeshCount++;
    }
    return placements.length;
  }

  // Group flora placements by prototype key, grounding each item accurately on terrain/sidewalk grade!
  const floraBuckets = new Map<string, PropTransform[]>();
  const treePits: PropTransform[] = [];
  const shadowCookies: Array<[number, number, number, number]> = [];

  for (const fl of manifest.flora) {
    const key = `${fl.kind}_${fl.variant}`;
    const [x, origY, z] = fl.pos;
    const gY = terrain.sampleGroundHeight(x, z);
    const y = Math.abs(origY - gY) > 0.65 ? gY : origY;
    const arr = floraBuckets.get(key) || [];
    arr.push({ pos: [x, y, z], yaw: fl.yaw, scale: fl.scale });
    floraBuckets.set(key, arr);

    if (fl.tree_pit) {
      treePits.push({ pos: [x, y + 0.01, z], yaw: fl.yaw, scale: 1.0 });
    }
    if (fl.kind === "banyan" || fl.kind === "terminalia") {
      shadowCookies.push([x, y + 0.04, z, fl.kind === "banyan" ? 4.8 * fl.scale : 3.6 * fl.scale]);
    }
  }

  let floraCount = 0;
  for (const [k, list] of floraBuckets.entries()) {
    floraCount += buildInstancedGroup(`Flora_${k}`, k, list);
  }
  buildInstancedGroup("Flora_TreePit", "tree_pit", treePits);

  // Soft dappled shade cookie decals under banyan & terminalia canopies (B3 concept integrated cleanly!)
  if (shadowCookies.length > 0) {
    const cCanvas = document.createElement("canvas");
    cCanvas.width = 128;
    cCanvas.height = 128;
    const ctx = cCanvas.getContext("2d")!;
    const grad = ctx.createRadialGradient(64, 64, 8, 64, 64, 60);
    grad.addColorStop(0, "rgba(18, 28, 16, 0.42)");
    grad.addColorStop(0.55, "rgba(22, 34, 18, 0.24)");
    grad.addColorStop(1, "rgba(22, 34, 18, 0.0)");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 128, 128);
    const cookieTex = new THREE.CanvasTexture(cCanvas);
    const cookieMat = new THREE.MeshBasicMaterial({
      map: cookieTex,
      transparent: true,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -2,
    });
    const quadGeo = new THREE.PlaneGeometry(2, 2);
    quadGeo.rotateX(-Math.PI * 0.5);
    disposables.push(cookieTex, cookieMat, quadGeo);

    const cookieIM = new THREE.InstancedMesh(quadGeo, cookieMat, shadowCookies.length);
    cookieIM.name = "R2_CanopyShadowCookies";
    const dummy = new THREE.Object3D();
    shadowCookies.forEach(([x, y, z, r], i) => {
      dummy.position.set(x, y, z);
      dummy.rotation.set(0, (i * 1.1) % Math.PI, 0);
      dummy.scale.set(r, 1, r);
      dummy.updateMatrix();
      cookieIM.setMatrixAt(i, dummy.matrix);
    });
    cookieIM.instanceMatrix.needsUpdate = true;
    group.add(cookieIM);
    instancedMeshCount++;
  }

  // Group street & coastal furniture placements
  const furnBuckets = new Map<string, PropTransform[]>();
  for (const fu of manifest.furniture) {
    const [x, origY, z] = fu.pos;
    const gY = terrain.sampleGroundHeight(x, z);
    const y = Math.abs(origY - gY) > 0.65 ? gY : origY;
    const arr = furnBuckets.get(fu.kind) || [];
    arr.push({ pos: [x, y, z], yaw: fu.yaw, scale: 1.0 });
    furnBuckets.set(fu.kind, arr);
  }

  let furnCount = 0;
  for (const [k, list] of furnBuckets.entries()) {
    furnCount += buildInstancedGroup(`Furn_${k}`, k, list);
  }

  const stats = {
    floraInstances: floraCount,
    furnitureInstances: furnCount,
    buildingPropInstances: 0,
    instancedMeshes: instancedMeshCount,
  };

  async function deployBuildingProps(
    acUnits: PropTransform[],
    solarHeaters: PropTransform[],
    waterTanks: PropTransform[]
  ) {
    const [acParts, solarParts, tankParts] = await Promise.all([
      loadProtoParts("/art-lab/round2/assets/glb/urban/r2_ac_unit.glb", undefined, false),
      loadProtoParts("/art-lab/round2/assets/glb/urban/r2_solar_heater.glb", undefined, true),
      loadProtoParts("/art-lab/round2/assets/glb/urban/r2_water_tank.glb", undefined, true),
    ]);
    protos.set("ac_unit", acParts);
    protos.set("solar_heater", solarParts);
    protos.set("water_tank", tankParts);

    let count = 0;
    count += buildInstancedGroup("Bld_AcUnit", "ac_unit", acUnits);
    count += buildInstancedGroup("Bld_SolarHeater", "solar_heater", solarHeaters);
    count += buildInstancedGroup("Bld_WaterTank", "water_tank", waterTanks);
    stats.buildingPropInstances = count;
    stats.instancedMeshes = instancedMeshCount;
  }

  return {
    group,
    roadSurfaceMeshes,
    stats,
    deployBuildingProps,
    dispose() {
      for (const d of disposables) d.dispose();
    },
  };
}
