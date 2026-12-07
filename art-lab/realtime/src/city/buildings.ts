import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import type { BuildingArchetype, CityBuildingRecord, CityChunkData } from "./types";
import { enhanceCityMaterial, type MasterMaterialLibrary } from "./materials";

export interface PropTransform {
  pos: [number, number, number];
  yaw: number;
  scale: number;
}

export interface BuildingChunkArtifacts {
  chunkId: string;
  isCore: boolean;
  boundsXz: [number, number, number, number];
  center: THREE.Vector3;
  lod0Group: THREE.Group | null;
  lod1Group: THREE.Group;
  shelterMeshes: THREE.Object3D[];
  acUnits: PropTransform[];
  solarHeaters: PropTransform[];
  waterTanks: PropTransform[];
  dispose: () => void;
}

export interface BuildingSharedMaterials {
  trimMetalMat: THREE.MeshStandardMaterial;
  roofCapMat: THREE.MeshStandardMaterial;
  plinthMat: THREE.MeshStandardMaterial;
  awningMats: THREE.MeshStandardMaterial[];
  dispose: () => void;
}

function makeRng(seed: number): () => number {
  let s = (seed >>> 0) || 1;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

export function createBuildingSharedMaterials(
  mats: MasterMaterialLibrary,
  csmSetup: (m: THREE.Material) => void
): BuildingSharedMaterials {
  const regExtra = (m: THREE.MeshStandardMaterial, tag: string, wettable = true) => {
    enhanceCityMaterial(m, {
      cacheTag: tag,
      wettable,
      porousDarken: 0.72,
      wetRoughness: 0.24,
      worldWeathering: true,
      wetnessUniforms: mats.wetnessUniforms,
      heightFogUniforms: mats.heightFogUniforms,
    });
    csmSetup(m);
    return m;
  };

  const trimMetalMat = regExtra(
    new THREE.MeshStandardMaterial({ color: new THREE.Color("#2c3238"), roughness: 0.45, metalness: 0.55 }),
    "BLD_TRIM_METAL",
    false
  );
  const roofCapMat = regExtra(
    new THREE.MeshStandardMaterial({
      map: mats.wallMats.coastal_offwhite.map,
      normalMap: mats.wallMats.coastal_offwhite.normalMap,
      color: new THREE.Color("#beb7aa"),
      roughness: 0.88,
    }),
    "BLD_ROOF_CAP",
    true
  );
  const plinthMat = regExtra(
    new THREE.MeshStandardMaterial({ color: new THREE.Color("#7a756d"), roughness: 0.84, metalness: 0.05 }),
    "BLD_PLINTH",
    true
  );
  const awningColors = ["#9a382c", "#245b4a", "#265078", "#bd813e"];
  const awningMats = awningColors.map((hex, i) =>
    regExtra(
      new THREE.MeshStandardMaterial({ color: new THREE.Color(hex), roughness: 0.78, side: THREE.DoubleSide }),
      `BLD_AWNING_${i}`,
      true
    )
  );

  return {
    trimMetalMat,
    roofCapMat,
    plinthMat,
    awningMats,
    dispose() {
      trimMetalMat.dispose();
      roofCapMat.dispose();
      plinthMat.dispose();
      for (const m of awningMats) m.dispose();
    },
  };
}

interface MeshBuilderBucket {
  geos: THREE.BufferGeometry[];
}

function createLocalBox(
  sx: number,
  sy: number,
  sz: number,
  lx: number,
  ly: number,
  lz: number,
  worldMat: THREE.Matrix4,
  uvScale = 0.22
): THREE.BufferGeometry {
  const g = new THREE.BoxGeometry(sx, sy, sz);
  // Scale UVs cleanly by physical meters so plaster/tile texel density stays consistent across all parts
  const uvAttr = g.getAttribute("uv") as THREE.BufferAttribute;
  const nrmAttr = g.getAttribute("normal") as THREE.BufferAttribute;
  const posAttr = g.getAttribute("position") as THREE.BufferAttribute;
  for (let i = 0; i < posAttr.count; i++) {
    const nx = Math.abs(nrmAttr.getX(i));
    const ny = Math.abs(nrmAttr.getY(i));
    const px = posAttr.getX(i);
    const py = posAttr.getY(i);
    const pz = posAttr.getZ(i);
    if (ny > 0.5) {
      uvAttr.setXY(i, px * uvScale, pz * uvScale);
    } else if (nx > 0.5) {
      uvAttr.setXY(i, pz * uvScale, py * uvScale);
    } else {
      uvAttr.setXY(i, px * uvScale, py * uvScale);
    }
  }
  const m = new THREE.Matrix4().makeTranslation(lx, ly, lz);
  g.applyMatrix4(m);
  g.applyMatrix4(worldMat);
  return g;
}

function createTexturedQuad(
  p0: THREE.Vector3,
  p1: THREE.Vector3,
  p2: THREE.Vector3,
  p3: THREE.Vector3,
  u0: number,
  v0: number,
  u1: number,
  v1: number,
  worldMat: THREE.Matrix4
): THREE.BufferGeometry {
  const geo = new THREE.BufferGeometry();
  const v = [p0, p1, p2, p3].map((p) => p.clone().applyMatrix4(worldMat));
  const positions = new Float32Array([
    v[0].x, v[0].y, v[0].z,
    v[1].x, v[1].y, v[1].z,
    v[2].x, v[2].y, v[2].z,
    v[3].x, v[3].y, v[3].z,
  ]);
  const uvs = new Float32Array([u0, v0, u1, v0, u1, v1, u0, v1]);
  geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  geo.setIndex([0, 1, 2, 0, 2, 3]);
  geo.computeVertexNormals();
  return geo;
}

function archetypeToLod1Col(arch: BuildingArchetype): number {
  if (arch === "qilou_arcade") return 0;
  if (arch === "selfbuilt_shophouse") return 1;
  if (arch === "seaview_tower") return 3;
  return 2; // tropical_midrise_hotel, commercial_podium, public_civic
}

/**
 * Build LOD1 extruded GIS footprint geometry for a list of buildings (solid roof caps + calibrated facade atlas).
 */
function buildLod1Batch(
  buildings: CityBuildingRecord[],
  mats: MasterMaterialLibrary,
  shared: BuildingSharedMaterials,
  disposables: Array<{ dispose: () => void }>,
  chunkName: string
): THREE.Group {
  const grp = new THREE.Group();
  grp.name = `LOD1_${chunkName}`;

  const wallPos: number[] = [];
  const wallNrm: number[] = [];
  const wallUv: number[] = [];
  const wallIdx: number[] = [];

  const roofPos: number[] = [];
  const roofNrm: number[] = [];
  const roofUv: number[] = [];
  const roofIdx: number[] = [];

  for (const b of buildings) {
    const rawFp = b.footprint_xz;
    if (!rawFp || rawFp.length < 3) continue;
    // Strip duplicate closing vertex if present
    const fp =
      rawFp.length > 3 &&
      Math.hypot(rawFp[0][0] - rawFp[rawFp.length - 1][0], rawFp[0][1] - rawFp[rawFp.length - 1][1]) < 0.05
        ? rawFp.slice(0, -1)
        : rawFp;
    if (fp.length < 3) continue;

    // Ensure consistent CCW winding in (x, -z) -> outward wall normals in Three.js XZ!
    let signedArea = 0;
    for (let i = 0; i < fp.length; i++) {
      const [x0, z0] = fp[i];
      const [x1, z1] = fp[(i + 1) % fp.length];
      signedArea += x0 * (-z1) - x1 * (-z0);
    }
    const ring = signedArea >= 0 ? fp : [...fp].reverse();

    const baseY = b.base_y - 0.15;
    // Sanitize malformed outer GIS sliver footprints (e.g. narrow 8m wafer tagged 76m tall, or tiny 3m stray boxes)
    if (!b.is_core && (b.minor_m < 4.5 || (b.major_m < 7.0 && b.minor_m < 7.0))) continue;
    let h = Math.max(3.6, b.height_m);
    if (!b.is_core) {
      if (b.minor_m < 9.5) h = Math.min(h, 22.0);
      if (b.major_m > 110.0) h = Math.min(h, 15.0);
    }
    const topY = b.base_y + h;

    const col = archetypeToLod1Col(b.archetype);
    const uMin = col * 0.25 + 0.004;
    const uMax = (col + 1) * 0.25 - 0.004;
    const uSpan = uMax - uMin;
    const vTiles = Math.max(1.0, b.floors / (col === 0 ? 4 : col === 1 ? 6 : col === 2 ? 10 : 16));

    // Wall quads
    for (let i = 0; i < ring.length; i++) {
      const [x0, z0] = ring[i];
      const [x1, z1] = ring[(i + 1) % ring.length];
      const dx = x1 - x0;
      const dz = z1 - z0;
      const segLen = Math.hypot(dx, dz);
      if (segLen < 0.2) continue;

      // In Three.js right-handed coords, for CCW in (x, -z): outward normal is (-dz, 0, +dx)
      const nx = -dz / segLen;
      const nz = dx / segLen;

      // Subdivide long walls into ~14m facade bays so UV doesn't stretch across atlas columns!
      const nBays = Math.max(1, Math.round(segLen / 14.0));
      for (let bi = 0; bi < nBays; bi++) {
        const t0 = bi / nBays;
        const t1 = (bi + 1) / nBays;
        const ax = x0 + dx * t0;
        const az = z0 + dz * t0;
        const bx = x0 + dx * t1;
        const bz = z0 + dz * t1;

        const base = wallPos.length / 3;
        wallPos.push(
          ax, baseY, az,
          bx, baseY, bz,
          bx, topY, bz,
          ax, topY, az
        );
        for (let k = 0; k < 4; k++) wallNrm.push(nx, 0, nz);
        const vTop = Math.min(0.99, 0.02 + Math.min(1.0, vTiles) * 0.96);
        wallUv.push(uMin, 0.02, uMin + uSpan, 0.02, uMin + uSpan, vTop, uMin, vTop);
        wallIdx.push(base, base + 1, base + 2, base, base + 2, base + 3);
      }
    }

    // Solid roof cap via ShapeUtils.triangulateShape with explicit +Y upward winding verification!
    const contour = ring.map(([x, z]) => new THREE.Vector2(x, -z));
    const tris = THREE.ShapeUtils.triangulateShape(contour, []);
    const rBase = roofPos.length / 3;
    for (const [x, z] of ring) {
      roofPos.push(x, topY, z);
      roofNrm.push(0, 1, 0);
      roofUv.push(x * 0.12, z * 0.12);
    }
    for (const [ia, ib, ic] of tris) {
      const [ax, az] = ring[ia];
      const [bx, bz] = ring[ib];
      const [cx, cz] = ring[ic];
      // Y component of (b - a) x (c - a) in Three.js XZ
      const crossY = (bz - az) * (cx - ax) - (bx - ax) * (cz - az);
      if (crossY >= 0) {
        roofIdx.push(rBase + ia, rBase + ib, rBase + ic);
      } else {
        roofIdx.push(rBase + ia, rBase + ic, rBase + ib);
      }
    }
  }

  if (wallPos.length > 0) {
    const wGeo = new THREE.BufferGeometry();
    wGeo.setAttribute("position", new THREE.Float32BufferAttribute(wallPos, 3));
    wGeo.setAttribute("normal", new THREE.Float32BufferAttribute(wallNrm, 3));
    wGeo.setAttribute("uv", new THREE.Float32BufferAttribute(wallUv, 2));
    wGeo.setIndex(wallIdx);
    disposables.push(wGeo);
    const wMesh = new THREE.Mesh(wGeo, mats.lod1Mat);
    wMesh.name = `LOD1_Walls_${chunkName}`;
    wMesh.castShadow = true;
    wMesh.receiveShadow = true;
    grp.add(wMesh);
  }

  if (roofPos.length > 0) {
    const rGeo = new THREE.BufferGeometry();
    rGeo.setAttribute("position", new THREE.Float32BufferAttribute(roofPos, 3));
    rGeo.setAttribute("normal", new THREE.Float32BufferAttribute(roofNrm, 3));
    rGeo.setAttribute("uv", new THREE.Float32BufferAttribute(roofUv, 2));
    rGeo.setIndex(roofIdx);
    disposables.push(rGeo);
    const rMesh = new THREE.Mesh(rGeo, shared.roofCapMat);
    rMesh.name = `LOD1_Roofs_${chunkName}`;
    rMesh.castShadow = false;
    rMesh.receiveShadow = true;
    grp.add(rMesh);
  }

  return grp;
}

/**
 * Build detailed LOD0 architectural geometry for a core chunk (47 hero buildings total across 4 core chunks).
 * Batches geometry per material inside the chunk so each chunk stays <= 9 draw calls!
 */
function buildLod0CoreBatch(
  buildings: CityBuildingRecord[],
  mats: MasterMaterialLibrary,
  shared: BuildingSharedMaterials,
  disposables: Array<{ dispose: () => void }>,
  chunkName: string
): {
  group: THREE.Group;
  shelterMeshes: THREE.Object3D[];
  acUnits: PropTransform[];
  solarHeaters: PropTransform[];
  waterTanks: PropTransform[];
} {
  const group = new THREE.Group();
  group.name = `LOD0_${chunkName}`;

  const wallBuckets: Record<string, MeshBuilderBucket> = {};
  for (const k of Object.keys(mats.wallMats)) wallBuckets[k] = { geos: [] };
  const glassBucket: MeshBuilderBucket = { geos: [] };
  const trimBucket: MeshBuilderBucket = { geos: [] };
  const plinthBucket: MeshBuilderBucket = { geos: [] };
  const roofBucket: MeshBuilderBucket = { geos: [] };
  const signBucket: MeshBuilderBucket = { geos: [] };
  const shopBucket: MeshBuilderBucket = { geos: [] };
  const awningBuckets: MeshBuilderBucket[] = shared.awningMats.map(() => ({ geos: [] }));

  const acUnits: PropTransform[] = [];
  const solarHeaters: PropTransform[] = [];
  const waterTanks: PropTransform[] = [];

  for (const b of buildings) {
    const rng = makeRng(b.seed);
    const pal = wallBuckets[b.palette] ? b.palette : "cream_stucco";
    const wb = wallBuckets[pal].geos;

    const maj = Math.max(6.2, b.major_m);
    const minW = Math.max(5.2, b.minor_m);
    const h = Math.max(4.5, b.height_m);
    const floors = Math.max(2, b.floors);
    const fh = h / floors;
    const baseY = b.base_y;
    const [cx, cz] = b.center_xz;
    const ang = b.angle_rad;

    // Exact coordinate match with r2_city_scene.py: rotateY(+ang) at (cx, baseY, cz)
    const worldMat = new THREE.Matrix4()
      .makeTranslation(cx, baseY, cz)
      .multiply(new THREE.Matrix4().makeRotationY(ang));

    const toWorldPos = (lx: number, ly: number, lz: number): [number, number, number] => {
      const v = new THREE.Vector3(lx, ly, lz).applyMatrix4(worldMat);
      return [v.x, v.y, v.z];
    };

    const addBox = (
      bucket: THREE.BufferGeometry[],
      lx: number,
      ly: number,
      lz: number,
      sx: number,
      sy: number,
      sz: number
    ) => {
      bucket.push(createLocalBox(sx, sy, sz, lx, ly, lz, worldMat));
    };

    // 1. Ground stone plinth (embeds 0.25m into terrain so zero floating edges!)
    addBox(plinthBucket.geos, 0, 0.08, 0, maj + 0.16, 0.50, minW + 0.16);

    // 2. Ground floor massing: real walkable Qilou colonnade arcade OR full commercial/residential ground floor
    const arcadeD = b.has_qilou ? Math.min(3.15, minW * 0.30) : 0.0;
    if (b.has_qilou) {
      // Recessed ground floor core leaving a 3.1m covered sidewalk arcade along -Z face (Blender +Y)
      addBox(wb, 0, fh * 0.5, arcadeD * 0.5, maj, fh, minW - arcadeD);

      // Qilou perimeter colonnade piers with base plinths & capitals
      const nBays = Math.max(2, Math.round(maj / 4.2));
      for (let k = 0; k <= nBays; k++) {
        const px = -maj * 0.5 + 0.34 + (k / nBays) * (maj - 0.68);
        const pz = -minW * 0.5 + 0.32;
        addBox(wb, px, fh * 0.5, pz, 0.52, fh, 0.52);
        // Pier granite base shoe & top capital
        addBox(plinthBucket.geos, px, 0.36, pz, 0.62, 0.72, 0.62);
        addBox(wb, px, fh - 0.22, pz, 0.64, 0.36, 0.64);
      }
      // Colonnade header beam & arch spandrel lintel
      addBox(wb, 0, fh - 0.34, -minW * 0.5 + 0.32, maj, 0.68, 0.56);
      // Upper massing overhangs full depth over the Qilou arcade (casts real rain shelter!)
      addBox(wb, 0, fh + (h - fh) * 0.5, 0, maj, h - fh, minW);
    } else {
      addBox(wb, 0, h * 0.5, 0, maj, h, minW);
    }

    // 3. Roof slab, concrete parapet rim & rooftop stairwell penthouse
    addBox(roofBucket.geos, 0, h + 0.04, 0, maj - 0.24, 0.08, minW - 0.24);
    const paraH = 0.85;
    addBox(wb, 0, h + paraH * 0.5, -minW * 0.5 + 0.14, maj + 0.12, paraH, 0.28);
    addBox(wb, 0, h + paraH * 0.5, minW * 0.5 - 0.14, maj + 0.12, paraH, 0.28);
    addBox(wb, -maj * 0.5 + 0.14, h + paraH * 0.5, 0, 0.28, paraH, minW - 0.28);
    addBox(wb, maj * 0.5 - 0.14, h + paraH * 0.5, 0, 0.28, paraH, minW - 0.28);
    // Coping cap trim
    addBox(plinthBucket.geos, 0, h + paraH + 0.06, -minW * 0.5 + 0.14, maj + 0.22, 0.12, 0.36);
    addBox(plinthBucket.geos, 0, h + paraH + 0.06, minW * 0.5 - 0.14, maj + 0.22, 0.12, 0.36);

    // Rooftop elevator/stair bulkhead
    const phW = Math.min(5.2, maj * 0.34);
    const phD = Math.min(4.2, minW * 0.36);
    const phH = b.archetype === "seaview_tower" ? 3.2 : 2.3;
    const phX = (rng() - 0.5) * (maj - phW - 2.0) * 0.6;
    const phZ = (rng() - 0.5) * (minW - phD - 2.0) * 0.6;
    addBox(wb, phX, h + phH * 0.5, phZ, phW, phH, phD);
    addBox(roofBucket.geos, phX, h + phH + 0.08, phZ, phW + 0.24, 0.16, phD + 0.24);

    // 4. Upper-floor architectural articulation: stringcourses, individual framed windows, balconies & railings
    const nFrontBays = Math.max(2, Math.min(10, Math.round(maj / 3.4)));
    const frontBayW = (maj - 1.2) / nFrontBays;
    const nSideBays = Math.max(1, Math.min(6, Math.round(minW / 3.8)));
    const sideBayW = (minW - 1.2) / nSideBays;

    for (let fl = 1; fl < floors; fl++) {
      const fy = fl * fh;
      // Floor stringcourse slab band wrapping all 4 sides
      addBox(wb, 0, fy, 0, maj + 0.34, 0.22, minW + 0.34);

      const isBalconyFloor =
        b.archetype === "seaview_tower" ||
        b.archetype === "tropical_midrise_hotel" ||
        (fl % 2 === 1 && b.archetype !== "public_civic");

      // Long front (-Z) & back (+Z) facades: discrete framed windows + mullions + cantilevered balconies
      for (const faceSign of [-1, 1] as const) {
        const fz = faceSign * (minW * 0.5);
        for (let bi = 0; bi < nFrontBays; bi++) {
          const bx = -maj * 0.5 + 0.6 + (bi + 0.5) * frontBayW;
          const winW = Math.min(2.15, frontBayW * 0.68);
          const winH = Math.min(1.85, fh * 0.56);
          const wy = fy + fh * 0.54;

          // Dark anodized outer window frame + glazed pane
          addBox(trimBucket.geos, bx, wy, fz + faceSign * 0.03, winW + 0.14, winH + 0.14, 0.08);
          addBox(glassBucket.geos, bx, wy, fz + faceSign * 0.06, winW, winH, 0.04);
          // Central vertical mullion + window sill drip ledge
          addBox(trimBucket.geos, bx, wy, fz + faceSign * 0.08, 0.06, winH, 0.05);
          addBox(wb, bx, wy - winH * 0.5 - 0.08, fz + faceSign * 0.12, winW + 0.24, 0.10, 0.22);

          // Security grille horizontal bars on Hainan self-built / oldtown shophouses
          if ((b.archetype === "selfbuilt_shophouse" || b.archetype === "qilou_arcade") && fl <= 4 && bi % 2 === 0) {
            addBox(trimBucket.geos, bx, wy, fz + faceSign * 0.14, winW * 0.96, 0.035, 0.04);
            addBox(trimBucket.geos, bx, wy + winH * 0.22, fz + faceSign * 0.14, winW * 0.96, 0.035, 0.04);
            addBox(trimBucket.geos, bx, wy - winH * 0.22, fz + faceSign * 0.14, winW * 0.96, 0.035, 0.04);
          }

          // Collect AC outdoor units mounted beside selected windows on upper floors
          if (b.has_ac_units && fl >= 1 && fl <= 6 && (bi + fl + (b.seed % 3)) % 4 === 0 && acUnits.length < 180) {
            const acX = bx + winW * 0.5 + 0.34;
            if (Math.abs(acX) < maj * 0.5 - 0.5) {
              acUnits.push({
                pos: toWorldPos(acX, fy + 0.42, fz + faceSign * 0.18),
                yaw: ang + (faceSign > 0 ? 0 : Math.PI),
                scale: 1.0,
              });
            }
          }
        }

        // Cantilevered balcony deck + guardrail on front facade (and both faces on towers/hotels)
        if (isBalconyFloor && (faceSign === -1 || b.archetype === "seaview_tower" || b.archetype === "tropical_midrise_hotel")) {
          const balD = b.archetype === "seaview_tower" ? 1.15 : 0.88;
          const balW = maj * 0.78;
          const bz = fz + faceSign * (balD * 0.5);
          addBox(wb, 0, fy + 0.12, bz, balW, 0.16, balD);
          // Balcony low solid knee-wall or dark metal railing + top handrail
          const railZ = fz + faceSign * (balD - 0.06);
          if (b.archetype === "seaview_tower" || b.archetype === "tropical_midrise_hotel") {
            addBox(wb, 0, fy + 0.46, railZ, balW, 0.52, 0.10);
            addBox(trimBucket.geos, 0, fy + 1.02, railZ, balW, 0.06, 0.08);
            addBox(glassBucket.geos, 0, fy + 0.85, railZ, balW - 0.2, 0.32, 0.03);
          } else {
            addBox(trimBucket.geos, 0, fy + 1.04, railZ, balW, 0.06, 0.06);
            addBox(trimBucket.geos, 0, fy + 0.58, railZ, balW, 0.04, 0.04);
            const nPosts = Math.max(4, Math.round(balW / 1.4));
            for (let p = 0; p <= nPosts; p++) {
              const px = -balW * 0.5 + (p / nPosts) * balW;
              addBox(trimBucket.geos, px, fy + 0.60, railZ, 0.05, 0.88, 0.05);
            }
          }
        }
      }

      // Side facades (-X and +X): articulated side windows so corners & alleys look real!
      for (const sideSign of [-1, 1] as const) {
        const fx = sideSign * (maj * 0.5);
        for (let bi = 0; bi < nSideBays; bi++) {
          const bz = -minW * 0.5 + 0.6 + (bi + 0.5) * sideBayW;
          const winW = Math.min(1.8, sideBayW * 0.58);
          const winH = Math.min(1.65, fh * 0.50);
          const wy = fy + fh * 0.54;
          addBox(trimBucket.geos, fx + sideSign * 0.03, wy, bz, 0.08, winH + 0.12, winW + 0.12);
          addBox(glassBucket.geos, fx + sideSign * 0.06, wy, bz, 0.04, winH, winW);
        }
      }
    }

    // 5. Ground-floor Chinese Shopfronts, 3D Lightbox Signs, Vertical Blade Signs & Sloped Awnings
    // In real Sanya Guangming St / Sanya Bay Rd, ground floors of residential towers & hotels ALSO host lively retail podium shops!
    const enableGroundShops = b.has_shopfront || b.archetype !== "public_civic";
    if (enableGroundShops) {
      for (const faceSign of [-1, 1] as const) {
        const isArcadeFace = b.has_qilou && faceSign === -1;
        const szShop = isArcadeFace ? -minW * 0.5 + arcadeD - 0.05 : faceSign * (minW * 0.5 + 0.05);
        const szSign = faceSign * (minW * 0.5 + 0.22);
        const nShops = Math.max(1, Math.min(6, Math.floor(maj / 4.6)));
        const bayW = (maj - 0.8) / nShops;

        for (let si = 0; si < nShops; si++) {
          const sx = -maj * 0.5 + 0.4 + (si + 0.5) * bayW;

          // 5a. Recessed Chinese Shopfront (4 cols x 3 rows atlas)
          const sfIdx = Math.floor(rng() * 12);
          const sc = sfIdx % 4;
          const sr = Math.floor(sfIdx / 4);
          const u0 = sc * 0.25 + 0.003;
          const u1 = (sc + 1) * 0.25 - 0.003;
          const v0 = 1.0 - (sr + 1) / 3.0 + 0.004;
          const v1 = 1.0 - sr / 3.0 - 0.004;
          const sw = bayW * 0.88;
          const sh = Math.min(3.15, fh * 0.86);

          const pBL = new THREE.Vector3(sx - sw * 0.5, 0.14, szShop);
          const pBR = new THREE.Vector3(sx + sw * 0.5, 0.14, szShop);
          const pTR = new THREE.Vector3(sx + sw * 0.5, 0.14 + sh, szShop);
          const pTL = new THREE.Vector3(sx - sw * 0.5, 0.14 + sh, szShop);
          if (faceSign > 0) {
            shopBucket.geos.push(createTexturedQuad(pBL, pBR, pTR, pTL, u0, v0, u1, v1, worldMat));
          } else {
            shopBucket.geos.push(createTexturedQuad(pBR, pBL, pTL, pTR, u0, v0, u1, v1, worldMat));
          }

          // 5b. 3D Boxed Horizontal Chinese Lightbox Sign (top 16 of signage_atlas: 4x4)
          const sgIdx = Math.floor(rng() * 16);
          const gc = sgIdx % 4;
          const gr = Math.floor(sgIdx / 4);
          const su0 = gc * 0.25 + 0.003;
          const su1 = (gc + 1) * 0.25 - 0.003;
          const sv0 = 1.0 - (gr + 1) * 0.125 + 0.003;
          const sv1 = 1.0 - gr * 0.125 - 0.003;

          const sgnW = Math.min(3.85, bayW * 0.86);
          const sgnH = 1.02;
          const syBot = Math.max(3.0, fh - 0.25);

          addBox(trimBucket.geos, sx, syBot + sgnH * 0.5, szSign - faceSign * 0.11, sgnW + 0.08, sgnH + 0.08, 0.20);

          const qBL = new THREE.Vector3(sx - sgnW * 0.5, syBot, szSign);
          const qBR = new THREE.Vector3(sx + sgnW * 0.5, syBot, szSign);
          const qTR = new THREE.Vector3(sx + sgnW * 0.5, syBot + sgnH, szSign);
          const qTL = new THREE.Vector3(sx - sgnW * 0.5, syBot + sgnH, szSign);
          if (faceSign > 0) {
            signBucket.geos.push(createTexturedQuad(qBL, qBR, qTR, qTL, su0, sv0, su1, sv1, worldMat));
          } else {
            signBucket.geos.push(createTexturedQuad(qBR, qBL, qTL, qTR, su0, sv0, su1, sv1, worldMat));
          }

          // 5c. Sloped tropical canvas awning on commercial bays (adds depth & human street scale!)
          if (!isArcadeFace && rng() < 0.52) {
            const awnIdx = Math.floor(rng() * awningBuckets.length);
            const awnW = sgnW * 0.94;
            const awnD = 1.25;
            const ayTop = syBot - 0.06;
            const ayBot = ayTop - 0.44;
            const az0 = faceSign * (minW * 0.5 + 0.02);
            const az1 = faceSign * (minW * 0.5 + awnD);
            const a0 = new THREE.Vector3(sx - awnW * 0.5, ayBot, az1);
            const a1 = new THREE.Vector3(sx + awnW * 0.5, ayBot, az1);
            const a2 = new THREE.Vector3(sx + awnW * 0.5, ayTop, az0);
            const a3 = new THREE.Vector3(sx - awnW * 0.5, ayTop, az0);
            if (faceSign > 0) {
              awningBuckets[awnIdx].geos.push(createTexturedQuad(a0, a1, a2, a3, 0, 0, 1, 1, worldMat));
            } else {
              awningBuckets[awnIdx].geos.push(createTexturedQuad(a1, a0, a3, a2, 0, 0, 1, 1, worldMat));
            }
          }
        }

        // 5d. Projecting Vertical Chinese Blade Signs (bottom 8 of signage_atlas)
        if (floors >= 3) {
          const nVert = Math.min(2, Math.max(1, Math.floor(maj / 16)));
          for (let vi = 0; vi < nVert; vi++) {
            const vx = nVert === 1 ? (rng() - 0.5) * maj * 0.45 : (vi === 0 ? -maj * 0.34 : maj * 0.34);
            const vIdx = Math.floor(rng() * 8);
            const vu0 = vIdx * 0.125 + 0.003;
            const vu1 = (vIdx + 1) * 0.125 - 0.003;
            const vv0 = 0.004;
            const vv1 = 0.496;
            const vw = 0.86;
            const vh = Math.min(3.6, fh * 1.18);
            const vyBot = fh * 1.22;
            const vzIn = faceSign * (minW * 0.5 + 0.18);
            const vzOut = faceSign * (minW * 0.5 + 0.18 + vw);
            addBox(trimBucket.geos, vx, vyBot + vh * 0.2, (vzIn + vzOut) * 0.35, 0.08, 0.08, vw * 0.9);
            addBox(trimBucket.geos, vx, vyBot + vh * 0.8, (vzIn + vzOut) * 0.35, 0.08, 0.08, vw * 0.9);
            addBox(trimBucket.geos, vx, vyBot + vh * 0.5, (vzIn + vzOut) * 0.5, 0.14, vh + 0.06, vw + 0.06);

            const zA = Math.min(vzIn, vzOut);
            const zB = Math.max(vzIn, vzOut);
            signBucket.geos.push(
              createTexturedQuad(
                new THREE.Vector3(vx + 0.08, vyBot, zB),
                new THREE.Vector3(vx + 0.08, vyBot, zA),
                new THREE.Vector3(vx + 0.08, vyBot + vh, zA),
                new THREE.Vector3(vx + 0.08, vyBot + vh, zB),
                vu0, vv0, vu1, vv1, worldMat
              ),
              createTexturedQuad(
                new THREE.Vector3(vx - 0.08, vyBot, zA),
                new THREE.Vector3(vx - 0.08, vyBot, zB),
                new THREE.Vector3(vx - 0.08, vyBot + vh, zB),
                new THREE.Vector3(vx - 0.08, vyBot + vh, zA),
                vu0, vv0, vu1, vv1, worldMat
              )
            );
          }
        }
      }

      // 5e. Street-corner short-end shopfronts & horizontal signs on wide buildings (minor_m >= 8.5m)
      if (minW >= 8.5) {
        for (const sideSign of [-1, 1] as const) {
          const sxShop = sideSign * (maj * 0.5 + 0.05);
          const sxSign = sideSign * (maj * 0.5 + 0.22);
          const nSideShops = Math.max(1, Math.min(3, Math.floor(minW / 5.0)));
          const sBayW = (minW - 0.8) / nSideShops;
          for (let si = 0; si < nSideShops; si++) {
            const sz = -minW * 0.5 + 0.4 + (si + 0.5) * sBayW;
            const sfIdx = Math.floor(rng() * 12);
            const sc = sfIdx % 4, sr = Math.floor(sfIdx / 4);
            const u0 = sc * 0.25 + 0.003, u1 = (sc + 1) * 0.25 - 0.003;
            const v0 = 1.0 - (sr + 1) / 3.0 + 0.004, v1 = 1.0 - sr / 3.0 - 0.004;
            const sw = sBayW * 0.86;
            const sh = Math.min(3.15, fh * 0.86);
            const p0 = new THREE.Vector3(sxShop, 0.14, sz + sw * 0.5);
            const p1 = new THREE.Vector3(sxShop, 0.14, sz - sw * 0.5);
            const p2 = new THREE.Vector3(sxShop, 0.14 + sh, sz - sw * 0.5);
            const p3 = new THREE.Vector3(sxShop, 0.14 + sh, sz + sw * 0.5);
            shopBucket.geos.push(
              sideSign > 0
                ? createTexturedQuad(p0, p1, p2, p3, u0, v0, u1, v1, worldMat)
                : createTexturedQuad(p1, p0, p3, p2, u0, v0, u1, v1, worldMat)
            );

            const sgIdx = Math.floor(rng() * 16);
            const gc = sgIdx % 4, gr = Math.floor(sgIdx / 4);
            const su0 = gc * 0.25 + 0.003, su1 = (gc + 1) * 0.25 - 0.003;
            const sv0 = 1.0 - (gr + 1) * 0.125 + 0.003, sv1 = 1.0 - gr * 0.125 - 0.003;
            const sgnW = Math.min(3.6, sBayW * 0.84);
            const sgnH = 1.0;
            const syBot = Math.max(3.0, fh - 0.25);
            addBox(trimBucket.geos, sxSign - sideSign * 0.11, syBot + sgnH * 0.5, sz, 0.20, sgnH + 0.08, sgnW + 0.08);
            const q0 = new THREE.Vector3(sxSign, syBot, sz + sgnW * 0.5);
            const q1 = new THREE.Vector3(sxSign, syBot, sz - sgnW * 0.5);
            const q2 = new THREE.Vector3(sxSign, syBot + sgnH, sz - sgnW * 0.5);
            const q3 = new THREE.Vector3(sxSign, syBot + sgnH, sz + sgnW * 0.5);
            signBucket.geos.push(
              sideSign > 0
                ? createTexturedQuad(q0, q1, q2, q3, su0, sv0, su1, sv1, worldMat)
                : createTexturedQuad(q1, q0, q3, q2, su0, sv0, su1, sv1, worldMat)
            );
          }
        }
      }
    }

    // 6. Collect Rooftop Solar Water Heaters & Stainless Steel Water Tanks
    if (b.has_solar && floors <= 9) {
      const nSolar = Math.min(3, Math.max(1, Math.floor(maj / 12)));
      for (let k = 0; k < nSolar; k++) {
        const sx = -maj * 0.3 + (k / Math.max(1, nSolar - 1 || 1)) * maj * 0.6;
        const sz = (rng() - 0.5) * minW * 0.35;
        solarHeaters.push({
          pos: toWorldPos(sx, h + 0.08, sz),
          yaw: ang + (rng() < 0.5 ? 0 : Math.PI * 0.5),
          scale: 1.0,
        });
      }
      if (rng() < 0.75) {
        waterTanks.push({
          pos: toWorldPos(maj * 0.28, h + 0.08, -minW * 0.24),
          yaw: ang,
          scale: 1.0,
        });
      }
    }
  }

  const shelterMeshes: THREE.Object3D[] = [];
  const finalize = (geos: THREE.BufferGeometry[], mat: THREE.Material, name: string, castShadow: boolean, shelter = false) => {
    if (geos.length === 0) return;
    const merged = mergeGeometries(geos, false);
    for (const g of geos) g.dispose();
    if (!merged) return;
    disposables.push(merged);
    const mesh = new THREE.Mesh(merged, mat);
    mesh.name = name;
    mesh.castShadow = castShadow;
    mesh.receiveShadow = true;
    group.add(mesh);
    if (shelter) shelterMeshes.push(mesh);
  };

  for (const [pal, bkt] of Object.entries(wallBuckets)) {
    finalize(bkt.geos, mats.wallMats[pal], `LOD0_Wall_${pal}_${chunkName}`, true, true);
  }
  finalize(plinthBucket.geos, shared.plinthMat, `LOD0_Plinth_${chunkName}`, true, false);
  finalize(roofBucket.geos, shared.roofCapMat, `LOD0_Roof_${chunkName}`, false, true);
  finalize(trimBucket.geos, shared.trimMetalMat, `LOD0_Trim_${chunkName}`, true, false);
  finalize(glassBucket.geos, mats.bldGlassMat, `LOD0_Glass_${chunkName}`, false, false);
  finalize(signBucket.geos, mats.signMat, `LOD0_Signs_${chunkName}`, false, false);
  finalize(shopBucket.geos, mats.shopfrontMat, `LOD0_Shops_${chunkName}`, false, false);
  awningBuckets.forEach((bkt, i) => {
    finalize(bkt.geos, shared.awningMats[i], `LOD0_Awning${i}_${chunkName}`, true, true);
  });

  return { group, shelterMeshes, acUnits, solarHeaters, waterTanks };
}

export function buildCityBuildingChunk(
  chunk: CityChunkData,
  mats: MasterMaterialLibrary,
  shared: BuildingSharedMaterials
): BuildingChunkArtifacts {
  const disposables: Array<{ dispose: () => void }> = [];
  const [minX, maxX, minZ, maxZ] = chunk.bounds_xz;
  const center = new THREE.Vector3(0.5 * (minX + maxX), 10.0, 0.5 * (minZ + maxZ));

  const lod1Group = buildLod1Batch(chunk.buildings, mats, shared, disposables, chunk.chunk_id);
  let lod0Group: THREE.Group | null = null;
  let shelterMeshes: THREE.Object3D[] = [];
  let acUnits: PropTransform[] = [];
  let solarHeaters: PropTransform[] = [];
  let waterTanks: PropTransform[] = [];

  if (chunk.is_core) {
    const lod0Res = buildLod0CoreBatch(chunk.buildings, mats, shared, disposables, chunk.chunk_id);
    lod0Group = lod0Res.group;
    shelterMeshes = lod0Res.shelterMeshes;
    acUnits = lod0Res.acUnits;
    solarHeaters = lod0Res.solarHeaters;
    waterTanks = lod0Res.waterTanks;
    lod1Group.visible = false; // Core defaults to LOD0; chunkManager swaps dynamically at distance
  }

  return {
    chunkId: chunk.chunk_id,
    isCore: chunk.is_core,
    boundsXz: chunk.bounds_xz,
    center,
    lod0Group,
    lod1Group,
    shelterMeshes,
    acUnits,
    solarHeaters,
    waterTanks,
    dispose() {
      for (const d of disposables) d.dispose();
    },
  };
}
