import * as THREE from "three";
import { applyStandardLight, type StandardLightHandle } from "../../../core/standardLight";
import type { ExperimentHandle, LabContext } from "../../../core/types";
import {
  addAerialHorizonApron,
  addCoastalFurniture,
  AssetPool,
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
 * Attach B3 stylized wave wind + canopy breathing pulse to solid vertex-colored foliage & trunks.
 */
function attachStylizedWind(mat: THREE.Material, uTime: { value: number }, isLeaf: boolean): void {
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
          #ifdef USE_INSTANCING
            vec3 instPos = vec3(instanceMatrix[3][0], instanceMatrix[3][1], instanceMatrix[3][2]);
          #else
            vec3 instPos = vec3(0.0);
          #endif
          float h = max(0.0, position.y);
          float hNorm = clamp(h / 11.0, 0.0, 1.3);
          // Smooth stylized sea-breeze wave sweeping along the avenue
          float wave = sin(uWindTime * 1.05 + instPos.z * 0.04 + instPos.x * 0.03 + aPhase * 0.6);
          transformed.x += 0.22 * wave * hNorm * hNorm;
          transformed.z += 0.12 * cos(uWindTime * 0.85 + aPhase + instPos.z * 0.03) * hNorm * hNorm;
          ${
            isLeaf
              ? `
          // Gentle stylized canopy breathing & rustle along surface normal
          float rustle = sin(uWindTime * 2.4 + aPhase + position.x * 1.1 + position.z * 1.1 + position.y * 0.7);
          transformed += normal * (0.045 * rustle);
          transformed.y += 0.04 * sin(uWindTime * 1.6 + aPhase + position.x * 0.6);
          `
              : ""
          }
        }`
      );
  };
  mat.customProgramCacheKey = () => (isLeaf ? "b3_stylized_wind_leaf" : "b3_stylized_wind_trunk");
}

/**
 * Inject world-space animated dappled canopy Shadow Cookie projection onto B3 ground surfaces
 * (road, 4m sidewalks, median, grove lawn, and beach edge).
 */
function attachShadowCookieShader(
  mat: THREE.MeshStandardMaterial,
  cookieTex: THREE.Texture,
  uTime: { value: number },
  strength: number
): void {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uCookieTex = { value: cookieTex };
    shader.uniforms.uCookieTime = uTime;
    shader.uniforms.uCookieStrength = { value: strength };
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vCookieWorldPos;")
      .replace(
        "#include <begin_vertex>",
        "#include <begin_vertex>\nvCookieWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;"
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        `#include <common>
        uniform sampler2D uCookieTex;
        uniform float uCookieTime;
        uniform float uCookieStrength;
        varying vec3 vCookieWorldPos;`
      )
      .replace(
        "#include <color_fragment>",
        `#include <color_fragment>
        {
          // Gently swaying world-space tropical canopy shadow cookie aligned with road & noon sun
          vec2 sway = vec2(
            sin(uCookieTime * 0.85 + vCookieWorldPos.z * 0.07) * 0.014,
            cos(uCookieTime * 0.72 + vCookieWorldPos.x * 0.06) * 0.012
          );
          vec2 cUv = vCookieWorldPos.xz / 24.0 + sway;
          float cVal = texture2D(uCookieTex, cUv).r;
          // Cool tropical sky-tinted shade in occluded dapples, warm sun in bright gaps
          vec3 shadeTint = mix(vec3(0.76, 0.84, 0.94), vec3(1.03, 1.01, 0.97), cVal);
          float factor = mix(1.0, cVal, uCookieStrength);
          diffuseColor.rgb *= factor * mix(vec3(1.0), shadeTint, uCookieStrength * 0.65);
        }`
      );
  };
  mat.customProgramCacheKey = () => `b3_shadow_cookie_${Math.round(strength * 100)}`;
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer, camera } = ctx;
  const pool = new AssetPool();
  const uTime = { value: 0 };

  const layout = await loadLayout("B3");

  const sceneBounds = new THREE.Box3(new THREE.Vector3(-120, -2, -200), new THREE.Vector3(120, 22, 200));
  let lightHandle: StandardLightHandle | null = applyStandardLight(scene, renderer, "noon", sceneBounds);
  updateDynamicShadowFrustum(lightHandle, camera);

  // Load clean B3 textures + animated dappled canopy Shadow Cookie
  const [
    bakedRoadAlb,
    grassAlb, grassNrm,
    sandAlb, sandNrm,
    concreteAlb,
    plasterAlb,
    swAlb, swNrm,
    cookieTex,
  ] = await Promise.all([
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b2_road_baked_albedo.png", { srgb: true }),
    pool.loadTexture("/assets/textures/tropical_grass/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/tropical_grass/normal.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/coastal_sand/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/coastal_sand/normal.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/weathered_concrete/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/tropical_plaster/albedo.jpg", { srgb: true }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/sidewalk_paver_albedo.png", { srgb: true }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/sidewalk_paver_normal.png", { srgb: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b3_shadow_cookie.png", { srgb: false }),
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

  // 1. Clean Color-Coded Coastal Road (crisp cool slate-blue asphalt + clean markings + Shadow Cookie!)
  const cleanRoadMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      color: new THREE.Color(0xcbd6e2),
      map: bakedRoadAlb,
      roughness: 0.72,
      metalness: 0.02,
    })
  );
  attachShadowCookieShader(cleanRoadMat, cookieTex, uTime, 0.62);
  addStrip("B3_CleanRoad_Sea3Lanes", [1.5, 4.125, 6.75, 9.375, 12.0], 40, (_, u) => groundHeightAtU(u), [10.5, 24.0], cleanRoadMat);
  addStrip("B3_CleanRoad_Inland3Lanes", [-12.0, -9.375, -6.75, -4.125, -1.5], 40, (_, u) => groundHeightAtU(u), [10.5, 24.0], cleanRoadMat);

  // 2. Clean Warm-Limestone Curbs
  const curbMat = pool.trackMat(
    new THREE.MeshStandardMaterial({ color: 0xf7f1e6, map: concreteAlb, roughness: 0.78 })
  );
  attachShadowCookieShader(curbMat, cookieTex, uTime, 0.48);
  for (const [cname, uc, h] of [
    ["Curb_MedL", -1.5, 0.18],
    ["Curb_MedR", 1.5, 0.18],
    ["Curb_Sea", 12.0, 0.16],
    ["Curb_Inland", -12.0, 0.16],
  ] as const) {
    addStrip(cname, [uc - 0.11, uc - 0.08, uc + 0.08, uc + 0.11], 18, (_, u) => (Math.abs(u - uc) < 0.095 ? h : 0.0), [0.5, 2.0], curbMat, true);
  }

  // 3. Vibrant Clean Tropical Grass (color-coded emerald green shade zones)
  const grassMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      color: new THREE.Color(0x9ee07a),
      map: grassAlb,
      normalMap: grassNrm,
      normalScale: new THREE.Vector2(0.4, 0.4),
      roughness: 0.86,
    })
  );
  attachShadowCookieShader(grassMat, cookieTex, uTime, 0.56);
  addStrip("Median_Green", [-1.42, 0.0, 1.42], 24, () => 0.185, [4.0, 4.0], grassMat);
  addStrip("Grove_Lawn20m", [16.0, 20.0, 24.0, 28.0, 32.0, 36.0], 42, (_, u) => groundHeightAtU(u), [5.0, 5.0], grassMat);
  addStrip("Inland_ParkEdge", [-48.0, -32.0, -22.0, -16.0], 18, (_, u) => groundHeightAtU(u), [6.0, 6.0], grassMat);

  const wallMat = pool.trackMat(
    new THREE.MeshStandardMaterial({ color: 0xfbf4e8, map: plasterAlb, roughness: 0.82 })
  );
  addStrip("Inland_LowWall", [-25.5, -25.1], 12, (_, u) => (Math.abs(u + 25.3) < 0.18 ? 1.65 : 0.18), [2.0, 6.0], wallMat, true);

  // 4. Warm Coral-Sandstone Clean Sidewalks with Tactile Blind Path + Dappled Shadow Cookie
  const swMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      color: new THREE.Color(0xffeed9),
      map: swAlb,
      normalMap: swNrm,
      normalScale: new THREE.Vector2(0.55, 0.55),
      roughness: 0.80,
    })
  );
  attachShadowCookieShader(swMat, cookieTex, uTime, 0.60);
  addStrip("Sidewalk_Sea4m", [12.0, 13.0, 14.0, 15.0, 16.0], 40, () => 0.16, [4.0, 4.0], swMat);
  addStrip("Sidewalk_Inland4m", [-16.0, -15.0, -14.0, -13.0, -12.0], 30, () => 0.16, [4.0, 4.0], swMat);

  // 5. Golden Clean Beach Sand + Sanya Bay Sea
  const sandMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      color: new THREE.Color(0xfff1cc),
      map: sandAlb,
      normalMap: sandNrm,
      normalScale: new THREE.Vector2(0.45, 0.45),
      roughness: 0.88,
    })
  );
  attachShadowCookieShader(sandMat, cookieTex, uTime, 0.30);
  addStrip("Beach_Sand", [35.8, 39.0, 43.0, 47.0, 52.0, 58.0], 42, (_, u) => groundHeightAtU(u), [6.0, 6.0], sandMat);

  const sea = buildSanyaSeaMesh(pool);
  scene.add(sea.mesh);
  addAerialHorizonApron(scene, pool);

  // 6. B3 Mixed Solid-Mesh Vertex-Colored Trees (10 distinct silhouettes: 4 Palms + 3 Banyans + 3 Terminalia)
  // ZERO alpha-cutout overdraw! Pure opaque sculpted geometry + baked COLOR_0 gradients!
  const trunkMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      vertexColors: true,
      roughness: 0.84,
      metalness: 0.0,
    })
  );
  attachStylizedWind(trunkMat, uTime, false);
  const trunkDepthMat = pool.trackMat(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }));
  attachStylizedWind(trunkDepthMat, uTime, false);

  const leafMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      vertexColors: true,
      roughness: 0.60,
      metalness: 0.0,
      side: THREE.DoubleSide,
    })
  );
  attachStylizedWind(leafMat, uTime, true);
  const leafDepthMat = pool.trackMat(
    new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide })
  );
  attachStylizedWind(leafDepthMat, uTime, true);

  const specs: Array<{ key: string; species: string; variant: number; url: string }> = [
    { key: "coconut_palm_1", species: "coconut_palm", variant: 1, url: "/art-lab/experiments/B/assets/glb/b3_palm_01.glb" },
    { key: "coconut_palm_2", species: "coconut_palm", variant: 2, url: "/art-lab/experiments/B/assets/glb/b3_palm_02.glb" },
    { key: "coconut_palm_3", species: "coconut_palm", variant: 3, url: "/art-lab/experiments/B/assets/glb/b3_palm_03.glb" },
    { key: "coconut_palm_4", species: "coconut_palm", variant: 4, url: "/art-lab/experiments/B/assets/glb/b3_palm_04.glb" },
    { key: "banyan_1", species: "banyan", variant: 1, url: "/art-lab/experiments/B/assets/glb/b3_banyan_01.glb" },
    { key: "banyan_2", species: "banyan", variant: 2, url: "/art-lab/experiments/B/assets/glb/b3_banyan_02.glb" },
    { key: "banyan_3", species: "banyan", variant: 3, url: "/art-lab/experiments/B/assets/glb/b3_banyan_03.glb" },
    { key: "terminalia_1", species: "terminalia", variant: 1, url: "/art-lab/experiments/B/assets/glb/b3_terminalia_01.glb" },
    { key: "terminalia_2", species: "terminalia", variant: 2, url: "/art-lab/experiments/B/assets/glb/b3_terminalia_02.glb" },
    { key: "terminalia_3", species: "terminalia", variant: 3, url: "/art-lab/experiments/B/assets/glb/b3_terminalia_03.glb" },
  ];

  const loadedMaps = await Promise.all(specs.map((s) => pool.loadGlbMeshes(s.url)));
  const dummyMat = new THREE.Matrix4();
  const colorTmp = new THREE.Color();

  for (let sIdx = 0; sIdx < specs.length; sIdx++) {
    const sp = specs[sIdx];
    const items: TreeRecord[] = layout.trees.filter((t) => t.species === sp.species && t.variant === sp.variant);
    if (items.length === 0) continue;

    const meshMap = loadedMaps[sIdx];
    let trunkGeo: THREE.BufferGeometry | null = null;
    let leafGeo: THREE.BufferGeometry | null = null;
    for (const [mName, g] of meshMap.entries()) {
      if (mName.toLowerCase().includes("trunk")) trunkGeo = g;
      else leafGeo = g;
    }

    const phases = new Float32Array(items.length);
    for (let i = 0; i < items.length; i++) phases[i] = items[i].phase;

    if (trunkGeo) {
      trunkGeo.setAttribute("aPhase", new THREE.InstancedBufferAttribute(phases, 1));
      const imT = new THREE.InstancedMesh(trunkGeo, trunkMat, items.length);
      imT.name = `B3_${sp.key}_Trunks`;
      imT.castShadow = true;
      imT.receiveShadow = true;
      imT.customDepthMaterial = trunkDepthMat;
      for (let i = 0; i < items.length; i++) {
        imT.setMatrixAt(i, composeTreeMatrix(items[i], dummyMat));
      }
      imT.instanceMatrix.needsUpdate = true;
      scene.add(imT);
    }

    if (leafGeo) {
      leafGeo.setAttribute("aPhase", new THREE.InstancedBufferAttribute(phases, 1));
      const imL = new THREE.InstancedMesh(leafGeo, leafMat, items.length);
      imL.name = `B3_${sp.key}_Leaves`;
      imL.castShadow = true;
      imL.receiveShadow = true;
      imL.customDepthMaterial = leafDepthMat;
      for (let i = 0; i < items.length; i++) {
        imL.setMatrixAt(i, composeTreeMatrix(items[i], dummyMat));
        const tint = items[i].tint ?? 1.0;
        colorTmp.setRGB(tint, tint * 1.03, tint * 0.98);
        imL.setColorAt(i, colorTmp);
      }
      imL.instanceMatrix.needsUpdate = true;
      if (imL.instanceColor) imL.instanceColor.needsUpdate = true;
      scene.add(imL);
    }
  }

  // 7. Coastal Furniture
  await addCoastalFurniture(scene, pool, layout.furniture);

  return {
    setLight() {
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
