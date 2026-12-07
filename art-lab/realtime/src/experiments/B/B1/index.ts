import * as THREE from "three";
import { applyStandardLight, type StandardLightHandle } from "../../../core/standardLight";
import type { ExperimentHandle, LabContext } from "../../../core/types";
import {
  addAerialHorizonApron,
  addCoastalFurniture,
  AssetPool,
  buildDecalBatchGeometry,
  buildSanyaSeaMesh,
  buildStripGeometry,
  composeTreeMatrix,
  groundHeightAtU,
  loadLayout,
  ROAD_S_MAX,
  ROAD_S_MIN,
  updateDynamicShadowFrustum,
  type TreeRecord,
} from "../shared/corridor";

/**
 * Inject GPU coastal palm wind shader into both standard PBR material and shadow depth material.
 * - Trunk sways quadratically with height + traveling coastal gust wave.
 * - Pinnate fronds add high-frequency flutter & droop pulsing along uv.y (petiole -> tip).
 */
function attachPalmWindShader(
  mat: THREE.Material,
  uTime: { value: number },
  isFrond: boolean
): void {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uWindTime = uTime;
    shader.vertexShader = shader.vertexShader
      .replace(
        "#include <common>",
        `#include <common>
        uniform float uWindTime;
        attribute float aPhase;`
      )
      .replace(
        "#include <begin_vertex>",
        `#include <begin_vertex>
        {
          // World-anchored traveling sea-breeze wave
          #ifdef USE_INSTANCING
            vec3 instPos = vec3(instanceMatrix[3][0], instanceMatrix[3][1], instanceMatrix[3][2]);
          #else
            vec3 instPos = vec3(0.0);
          #endif
          float h = max(0.0, position.y);
          float hNorm = clamp(h / 12.0, 0.0, 1.35);
          float gust = sin(uWindTime * 1.15 + aPhase + instPos.z * 0.055 - instPos.x * 0.03)
                     + 0.42 * sin(uWindTime * 2.1 + aPhase * 1.7 + instPos.z * 0.09);
          // Primary trunk sway (leans mostly inland-along-breeze)
          float sway = (0.16 + 0.14 * gust) * hNorm * hNorm;
          transformed.x += sway * 0.85;
          transformed.z += sway * 0.35 * cos(uWindTime * 0.8 + aPhase);
          ${
            isFrond
              ? `
          // Frond flutter & tip droop along frond length (glTF flipY=false -> v=0 is tip, v=1 is petiole)
          float tip = (1.0 - uv.y) * (1.0 - uv.y);
          float flutter = sin(uWindTime * 3.8 + aPhase * 2.3 + position.x * 1.8 + position.z * 1.6);
          transformed.y -= (0.08 + 0.10 * abs(gust) + 0.05 * flutter) * tip;
          transformed.x += (0.12 * gust + 0.07 * flutter) * tip;
          transformed.z += (0.06 * flutter) * tip;
          `
              : ""
          }
        }`
      );
  };
  mat.customProgramCacheKey = () => (isFrond ? "b1_palm_wind_frond" : "b1_palm_wind_trunk");
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer, camera } = ctx;
  const pool = new AssetPool();
  const uTime = { value: 0 };

  const layout = await loadLayout("B1");

  // Shared Sanya Standard Noon Lighting
  const sceneBounds = new THREE.Box3(new THREE.Vector3(-120, -2, -200), new THREE.Vector3(120, 22, 200));
  let lightHandle: StandardLightHandle | null = applyStandardLight(scene, renderer, "noon", sceneBounds);
  updateDynamicShadowFrustum(lightHandle, camera);

  // Load shared PBR textures (read-only V1 CC0 + Experiment B procedural)
  const [
    asphaltAlb, asphaltNrm, asphaltRgh,
    grassAlb, grassNrm, grassRgh,
    sandAlb, sandNrm, sandRgh,
    concreteAlb, concreteNrm, concreteRgh,
    plasterAlb, plasterNrm,
    swAlb, swNrm, swRgh,
    trunkAlb, trunkNrm, trunkRgh,
    frondAlb, frondNrm, frondRgh,
    decalMark, decalPatch, decalManhole, decalManholeNrm, decalSand,
  ] = await Promise.all([
    pool.loadTexture("/assets/textures/asphalt_road/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/asphalt_road/normal.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/asphalt_road/roughness.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/tropical_grass/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/tropical_grass/normal.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/tropical_grass/roughness.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/coastal_sand/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/coastal_sand/normal.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/coastal_sand/roughness.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/weathered_concrete/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/weathered_concrete/normal.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/weathered_concrete/roughness.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/tropical_plaster/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/tropical_plaster/normal.jpg", { srgb: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/sidewalk_paver_albedo.png", { srgb: true }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/sidewalk_paver_normal.png", { srgb: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/sidewalk_paver_roughness.png", { srgb: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_trunk_albedo.png", { srgb: true, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_trunk_normal.png", { srgb: false, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_trunk_roughness.png", { srgb: false, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_frond_albedo.png", { srgb: true, repeat: false, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_frond_normal.png", { srgb: false, repeat: false, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_frond_roughness.png", { srgb: false, repeat: false, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/road_decal_markings.png", { srgb: true }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/road_decal_patch.png", { srgb: true, repeat: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/road_decal_manhole.png", { srgb: true, repeat: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/road_decal_manhole_normal.png", { srgb: false, repeat: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/road_decal_sand_drift.png", { srgb: true, repeat: false }),
  ]);

  const addStrip = (
    name: string,
    uSamples: number[],
    sSegs: number,
    yFn: (s: number, u: number) => number,
    uvScale: [number, number],
    mat: THREE.Material,
    castShadow = false
  ) => {
    const geo = pool.trackGeo(buildStripGeometry(uSamples, ROAD_S_MIN, ROAD_S_MAX, sSegs, yFn, uvScale));
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = name;
    mesh.castShadow = castShadow;
    mesh.receiveShadow = true;
    scene.add(mesh);
    return mesh;
  };

  // 1. Base Asphalt 6-Lane Carriageways
  const roadMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      color: new THREE.Color(0xc4c6ca),
      map: asphaltAlb,
      normalMap: asphaltNrm,
      normalScale: new THREE.Vector2(0.75, 0.75),
      roughnessMap: asphaltRgh,
      roughness: 1.0,
    })
  );
  addStrip("Road_Sea3Lanes", [1.5, 4.125, 6.75, 9.375, 12.0], 40, (_, u) => groundHeightAtU(u), [5.25, 5.25], roadMat);
  addStrip("Road_Inland3Lanes", [-12.0, -9.375, -6.75, -4.125, -1.5], 40, (_, u) => groundHeightAtU(u), [5.25, 5.25], roadMat);

  // 2. Granite Curbs
  const curbMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      color: new THREE.Color(0xf0ece4),
      map: concreteAlb,
      normalMap: concreteNrm,
      roughnessMap: concreteRgh,
      roughness: 0.9,
    })
  );
  for (const [cname, uc, h] of [
    ["Curb_MedL", -1.5, 0.18],
    ["Curb_MedR", 1.5, 0.18],
    ["Curb_Sea", 12.0, 0.16],
    ["Curb_Inland", -12.0, 0.16],
  ] as const) {
    addStrip(
      cname,
      [uc - 0.11, uc - 0.08, uc + 0.08, uc + 0.11],
      18,
      (_, u) => (Math.abs(u - uc) < 0.095 ? h : 0.0),
      [0.5, 2.0],
      curbMat,
      true
    );
  }

  // 3. Central 3m Median + 20m Coastal Grove Grass + Inland Park Edge
  const grassMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      color: new THREE.Color(0xcfe8b8),
      map: grassAlb,
      normalMap: grassNrm,
      roughnessMap: grassRgh,
      roughness: 0.92,
    })
  );
  addStrip("Median_Green", [-1.42, 0.0, 1.42], 24, () => 0.185, [4.0, 4.0], grassMat);
  addStrip("Grove_Lawn20m", [16.0, 20.0, 24.0, 28.0, 32.0, 36.0], 42, (_, u) => groundHeightAtU(u), [5.0, 5.0], grassMat);
  addStrip("Inland_ParkEdge", [-48.0, -32.0, -22.0, -16.0], 18, (_, u) => groundHeightAtU(u), [6.0, 6.0], grassMat);

  const wallMat = pool.trackMat(
    new THREE.MeshStandardMaterial({ color: 0xf0ebe0, map: plasterAlb, normalMap: plasterNrm, roughness: 0.86 })
  );
  addStrip("Inland_LowWall", [-25.5, -25.1], 12, (_, u) => (Math.abs(u + 25.3) < 0.18 ? 1.65 : 0.18), [2.0, 6.0], wallMat, true);

  // 4. 4m Granite Sidewalks with Tactile Blind Path
  const swMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      map: swAlb,
      normalMap: swNrm,
      normalScale: new THREE.Vector2(0.85, 0.85),
      roughnessMap: swRgh,
      roughness: 0.9,
    })
  );
  addStrip("Sidewalk_Sea4m", [12.0, 13.0, 14.0, 15.0, 16.0], 40, () => 0.16, [4.0, 4.0], swMat);
  addStrip("Sidewalk_Inland4m", [-16.0, -15.0, -14.0, -13.0, -12.0], 30, () => 0.16, [4.0, 4.0], swMat);

  // 5. Beach Sand & Sanya Bay Sea
  const sandMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      color: new THREE.Color(0xfff0d4),
      map: sandAlb,
      normalMap: sandNrm,
      roughnessMap: sandRgh,
      roughness: 0.92,
    })
  );
  addStrip("Beach_Sand", [35.8, 39.0, 43.0, 47.0, 52.0, 58.0], 42, (_, u) => groundHeightAtU(u), [6.0, 6.0], sandMat);

  const sea = buildSanyaSeaMesh(pool);
  scene.add(sea.mesh);
  addAerialHorizonApron(scene, pool);

  // 6. B1 Exclusive Lived-In Road Decals (separate decal layers with polygonOffset!)
  const makeDecalMat = (map: THREE.Texture, opts: { normalMap?: THREE.Texture; roughness?: number; metalness?: number; offset?: number } = {}) =>
    pool.trackMat(
      new THREE.MeshStandardMaterial({
        map,
        normalMap: opts.normalMap ?? null,
        transparent: true,
        depthWrite: false,
        roughness: opts.roughness ?? 0.78,
        metalness: opts.metalness ?? 0.0,
        polygonOffset: true,
        polygonOffsetFactor: opts.offset ?? -2,
        polygonOffsetUnits: opts.offset ?? -2,
      })
    );

  // 6a. Worn lane markings decal strips
  const markMat = makeDecalMat(decalMark, { roughness: 0.72, offset: -2 });
  addStrip("B1_Decal_MarkingsSea", [1.55, 6.75, 11.95], 30, (_, u) => groundHeightAtU(u) + 0.01, [10.4, 24.0], markMat);
  addStrip("B1_Decal_MarkingsInland", [-11.95, -6.75, -1.55], 30, (_, u) => groundHeightAtU(u) + 0.01, [10.4, 24.0], markMat);

  // 6b. Asphalt repair patches
  const patchGeo = pool.trackGeo(
    buildDecalBatchGeometry(
      layout.furniture.patches.map((p) => ({
        s: p.s,
        u: p.u,
        y: groundHeightAtU(p.u) + 0.015,
        length: p.length,
        width: p.width,
        yaw: p.yaw,
      }))
    )
  );
  const patchMesh = new THREE.Mesh(patchGeo, makeDecalMat(decalPatch, { roughness: 0.86, offset: -3 }));
  patchMesh.name = "B1_Decal_Patches";
  patchMesh.receiveShadow = true;
  scene.add(patchMesh);

  // 6c. Cast-iron municipal manholes
  const mhGeo = pool.trackGeo(
    buildDecalBatchGeometry(
      layout.furniture.manholes.map((m) => ({
        s: m.s,
        u: m.u,
        y: groundHeightAtU(m.u) + 0.018,
        length: m.radius * 2.0,
        width: m.radius * 2.0,
        yaw: 0,
      }))
    )
  );
  const mhMesh = new THREE.Mesh(
    mhGeo,
    makeDecalMat(decalManhole, { normalMap: decalManholeNrm, roughness: 0.52, metalness: 0.65, offset: -4 })
  );
  mhMesh.name = "B1_Decal_Manholes";
  mhMesh.receiveShadow = true;
  scene.add(mhMesh);

  // 6d. Wind-blown sand encroachment drifts onto sea-side 4m sidewalk
  const sdGeo = pool.trackGeo(
    buildDecalBatchGeometry(
      layout.furniture.sand_drifts.map((d) => ({
        s: d.s,
        u: d.u,
        y: 0.168,
        length: d.length,
        width: d.width,
        yaw: d.yaw,
      }))
    )
  );
  const sdMesh = new THREE.Mesh(sdGeo, makeDecalMat(decalSand, { roughness: 0.92, offset: -2 }));
  sdMesh.name = "B1_Decal_SandDrifts";
  sdMesh.receiveShadow = true;
  scene.add(sdMesh);

  // 7. Hero Coconut Palms (8 variants x 156 instances, Alpha Pinnate Fronds + GPU Wind + Dynamic Wind Shadows)
  const trunkMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      map: trunkAlb,
      normalMap: trunkNrm,
      normalScale: new THREE.Vector2(0.95, 0.95),
      roughnessMap: trunkRgh,
      roughness: 0.92,
    })
  );
  attachPalmWindShader(trunkMat, uTime, false);
  const trunkDepthMat = pool.trackMat(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }));
  attachPalmWindShader(trunkDepthMat, uTime, false);

  const frondMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      map: frondAlb,
      normalMap: frondNrm,
      normalScale: new THREE.Vector2(0.8, 0.8),
      roughnessMap: frondRgh,
      roughness: 0.55,
      alphaTest: 0.36,
      side: THREE.DoubleSide,
    })
  );
  attachPalmWindShader(frondMat, uTime, true);
  const frondDepthMat = pool.trackMat(
    new THREE.MeshDepthMaterial({
      depthPacking: THREE.RGBADepthPacking,
      map: frondAlb,
      alphaTest: 0.36,
      side: THREE.DoubleSide,
    })
  );
  attachPalmWindShader(frondDepthMat, uTime, true);

  // Bucket trees by variant 1..8
  const buckets = new Map<number, TreeRecord[]>();
  for (let v = 1; v <= 8; v++) buckets.set(v, []);
  for (const t of layout.trees) {
    buckets.get(t.variant)?.push(t);
  }

  const glbPromises = Array.from({ length: 8 }, (_, i) =>
    pool.loadGlbMeshes(`/art-lab/experiments/B/assets/glb/palm_hero_0${i + 1}.glb`)
  );
  const glbMaps = await Promise.all(glbPromises);

  const dummyMat = new THREE.Matrix4();
  const colorTmp = new THREE.Color();

  for (let v = 1; v <= 8; v++) {
    const items = buckets.get(v) || [];
    if (items.length === 0) continue;
    const meshMap = glbMaps[v - 1];
    let trunkGeo: THREE.BufferGeometry | null = null;
    let frondGeo: THREE.BufferGeometry | null = null;
    for (const [k, g] of meshMap.entries()) {
      if (k.toLowerCase().includes("trunk")) trunkGeo = g;
      else if (k.toLowerCase().includes("frond")) frondGeo = g;
    }

    const phases = new Float32Array(items.length);
    for (let i = 0; i < items.length; i++) phases[i] = items[i].phase;

    if (trunkGeo) {
      trunkGeo.setAttribute("aPhase", new THREE.InstancedBufferAttribute(phases, 1));
      const imT = new THREE.InstancedMesh(trunkGeo, trunkMat, items.length);
      imT.name = `B1_PalmVar0${v}_Trunks`;
      imT.castShadow = true;
      imT.receiveShadow = true;
      imT.customDepthMaterial = trunkDepthMat;
      for (let i = 0; i < items.length; i++) {
        imT.setMatrixAt(i, composeTreeMatrix(items[i], dummyMat));
      }
      imT.instanceMatrix.needsUpdate = true;
      scene.add(imT);
    }

    if (frondGeo) {
      frondGeo.setAttribute("aPhase", new THREE.InstancedBufferAttribute(phases, 1));
      const imF = new THREE.InstancedMesh(frondGeo, frondMat, items.length);
      imF.name = `B1_PalmVar0${v}_Fronds`;
      imF.castShadow = true;
      imF.receiveShadow = true;
      imF.customDepthMaterial = frondDepthMat;
      for (let i = 0; i < items.length; i++) {
        imF.setMatrixAt(i, composeTreeMatrix(items[i], dummyMat));
        const tint = items[i].tint ?? 1.0;
        colorTmp.setRGB(tint, tint * (items[i].has_dead_fronds ? 0.96 : 1.02), tint * 0.98);
        imF.setColorAt(i, colorTmp);
      }
      imF.instanceMatrix.needsUpdate = true;
      if (imF.instanceColor) imF.instanceColor.needsUpdate = true;
      scene.add(imF);
    }
  }

  // 8. Coastal Furniture (bollards, median street lamps, understory shrubs)
  await addCoastalFurniture(scene, pool, layout.furniture);

  return {
    setLight() {
      // Experiment B mandates standard Sanya noon lighting across all variants
      lightHandle = applyStandardLight(scene, renderer, "noon", sceneBounds);
      updateDynamicShadowFrustum(lightHandle, camera);
    },
    update(_dtSec: number, elapsedSec: number) {
      uTime.value = elapsedSec;
      sea.uTime.value = elapsedSec;
      updateDynamicShadowFrustum(lightHandle, camera);
    },
    dispose() {
      lightHandle?.dispose();
      lightHandle = null;
      pool.dispose();
    },
  };
}

export default mount;
