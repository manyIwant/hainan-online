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

const LOD_FADE_START = 24.0; // 100% LOD0 below 24m
const LOD_FADE_END = 38.0;   // 100% Impostor above 38m (30m nominal midpoint)
const IMPOSTOR_SIZE_M = 17.5; // Exact match to exp_B_assets.py ORTHO_SCALE = 17.5m

const BAYER_GLSL = /* glsl */ `
float bayer4x4(vec2 p) {
  vec2 c = mod(floor(p), 4.0);
  int idx = int(c.x) + int(c.y) * 4;
  if (idx == 0)  return 0.0 / 16.0;
  if (idx == 1)  return 8.0 / 16.0;
  if (idx == 2)  return 2.0 / 16.0;
  if (idx == 3)  return 10.0 / 16.0;
  if (idx == 4)  return 12.0 / 16.0;
  if (idx == 5)  return 4.0 / 16.0;
  if (idx == 6)  return 14.0 / 16.0;
  if (idx == 7)  return 6.0 / 16.0;
  if (idx == 8)  return 3.0 / 16.0;
  if (idx == 9)  return 11.0 / 16.0;
  if (idx == 10) return 1.0 / 16.0;
  if (idx == 11) return 9.0 / 16.0;
  if (idx == 12) return 15.0 / 16.0;
  if (idx == 13) return 7.0 / 16.0;
  if (idx == 14) return 13.0 / 16.0;
  return 5.0 / 16.0;
}
`;

/**
 * Attach GPU wind + 30m Bayer dither fade-out to B2 LOD0 hero palm materials.
 */
function attachLod0WindAndDither(
  mat: THREE.Material,
  uTime: { value: number },
  uCamPos: { value: THREE.Vector3 },
  isFrond: boolean
): void {
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uWindTime = uTime;
    shader.uniforms.uLodCamPos = uCamPos;
    shader.vertexShader = shader.vertexShader
      .replace(
        "#include <common>",
        `#include <common>
        uniform float uWindTime;
        uniform vec3 uLodCamPos;
        attribute float aPhase;
        varying float vLodFade;`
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
          float camDist = length(instPos.xz - uLodCamPos.xz);
          // Also fade cleanly when camera is high aerial
          float aerialFade = smoothstep(42.0, 68.0, uLodCamPos.y);
          vLodFade = max(aerialFade, clamp((camDist - ${LOD_FADE_START.toFixed(1)}) / ${(LOD_FADE_END - LOD_FADE_START).toFixed(1)}, 0.0, 1.0));

          float h = max(0.0, position.y);
          float hNorm = clamp(h / 12.0, 0.0, 1.35);
          float gust = sin(uWindTime * 1.15 + aPhase + instPos.z * 0.055)
                     + 0.35 * sin(uWindTime * 2.0 + aPhase * 1.6);
          float sway = (0.14 + 0.12 * gust) * hNorm * hNorm;
          transformed.x += sway * 0.85;
          transformed.z += sway * 0.32 * cos(uWindTime * 0.8 + aPhase);
          ${
            isFrond
              ? `
          float tip = (1.0 - uv.y) * (1.0 - uv.y);
          float flutter = sin(uWindTime * 3.6 + aPhase * 2.2 + position.x * 1.6);
          transformed.y -= (0.07 + 0.08 * abs(gust) + 0.04 * flutter) * tip;
          transformed.x += (0.10 * gust + 0.06 * flutter) * tip;
          `
              : ""
          }
        }`
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        `#include <common>
        varying float vLodFade;
        ${BAYER_GLSL}`
      )
      .replace(
        "#include <alphatest_fragment>",
        `#include <alphatest_fragment>
        if (vLodFade > 0.001 && vLodFade >= bayer4x4(gl_FragCoord.xy) + 0.001) discard;`
      );
  };
  mat.customProgramCacheKey = () => (isFrond ? "b2_lod0_frond_dither" : "b2_lod0_trunk_dither");
}

/**
 * Create B2 4-channel Height-Blended Splat Material for the 20m grove + sandy beach transition:
 *   R = Coastal Sand (Poly Haven CC0)
 *   G = Patchy Coastal Grass (Poly Haven CC0)
 *   B = Fallen Palm Leaf Litter (procedural)
 *   A = Exposed Fibrous Roots & Shaded Soil (procedural)
 */
function createSplatGroundMaterial(
  pool: AssetPool,
  splatWeights: THREE.Texture,
  sandAlb: THREE.Texture,
  grassAlb: THREE.Texture,
  litterAlb: THREE.Texture,
  rootsAlb: THREE.Texture,
  litterNrm: THREE.Texture
): THREE.MeshStandardMaterial {
  const mat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      color: 0xffffff,
      normalMap: litterNrm,
      normalScale: new THREE.Vector2(0.55, 0.55),
      roughness: 0.9,
      metalness: 0.0,
    })
  );

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uSplatWeights = { value: splatWeights };
    shader.uniforms.uTexSand = { value: sandAlb };
    shader.uniforms.uTexGrass = { value: grassAlb };
    shader.uniforms.uTexLitter = { value: litterAlb };
    shader.uniforms.uTexRoots = { value: rootsAlb };

    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec2 vSplatUv;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvSplatUv = uv;");

    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        `#include <common>
        uniform sampler2D uSplatWeights;
        uniform sampler2D uTexSand;
        uniform sampler2D uTexGrass;
        uniform sampler2D uTexLitter;
        uniform sampler2D uTexRoots;
        varying vec2 vSplatUv;`
      )
      .replace(
        "#include <color_fragment>",
        `#include <color_fragment>
        vec4 wRaw = texture2D(uSplatWeights, vSplatUv);
        // World-tiled detail UVs (~5m per tile across 360m x 42m)
        vec2 detUv = vSplatUv * vec2(72.0, 8.4);
        vec3 cSand = texture2D(uTexSand, detUv * 0.9).rgb * vec3(1.04, 0.97, 0.85);
        vec3 cGrass = texture2D(uTexGrass, detUv * 1.1).rgb * vec3(0.84, 0.95, 0.72);
        vec3 cLitter = texture2D(uTexLitter, detUv * 1.6).rgb;
        vec3 cRoots = texture2D(uTexRoots, detUv * 1.8).rgb;

        // Height-based splat sharpening so grass blades poke through sand & litter sits crisply over grass
        float hSand = dot(cSand, vec3(0.3, 0.5, 0.2)) * 0.35 + wRaw.r;
        float hGrass = dot(cGrass, vec3(0.2, 0.7, 0.1)) * 0.45 + wRaw.g;
        float hLitter = dot(cLitter, vec3(0.4, 0.4, 0.2)) * 0.42 + wRaw.b;
        float hRoots = dot(cRoots, vec3(0.4, 0.4, 0.2)) * 0.38 + wRaw.a;
        float hMax = max(max(hSand, hGrass), max(hLitter, hRoots)) - 0.18;

        vec4 wSharp = max(vec4(hSand, hGrass, hLitter, hRoots) - vec4(hMax), vec4(0.0));
        wSharp = pow(wSharp, vec4(1.35));
        wSharp /= max(0.0001, wSharp.r + wSharp.g + wSharp.b + wSharp.a);

        diffuseColor.rgb = cSand * wSharp.r + cGrass * wSharp.g + cLitter * wSharp.b + cRoots * wSharp.a;`
      );
  };
  mat.customProgramCacheKey = () => "b2_4ch_height_splat_v1";
  return mat;
}

/**
 * Create single-draw-call Instanced 8-Azimuth Billboard Impostor Mesh for all 468 palms!
 * - Smoothly blends adjacent 45-deg azimuth cells from Blender-baked 2048x2048 atlas.
 * - Real-time relighting using baked normal atlas + noon sun direction + tropical sky IBL.
 * - Complementary 4x4 Bayer dither fade-in over [24m, 38m] for zero-pop 60km/h LOD transition.
 * - Includes customDepthMaterial so distant impostors cast full noon palm shadows on roads & ground!
 */
function createImpostorSystem(
  pool: AssetPool,
  trees: TreeRecord[],
  atlasAlb: THREE.Texture,
  atlasNrm: THREE.Texture,
  atlasTop: THREE.Texture,
  sunDir: THREE.Vector3,
  uTime: { value: number }
): { sideMesh: THREE.InstancedMesh; topMesh: THREE.InstancedMesh } {
  const count = trees.length;
  // Shared per-instance attributes
  const aPosScale = new Float32Array(count * 4); // xyz = world pos, w = uniform scale
  const aMeta = new Float32Array(count * 4);     // x = variantIdx (0..7), y = yaw, z = phase, w = tint

  for (let i = 0; i < count; i++) {
    const t = trees[i];
    aPosScale[i * 4 + 0] = t.pos[0];
    aPosScale[i * 4 + 1] = t.pos[1];
    aPosScale[i * 4 + 2] = t.pos[2];
    aPosScale[i * 4 + 3] = t.scale;
    aMeta[i * 4 + 0] = t.variant - 1;
    aMeta[i * 4 + 1] = t.yaw;
    aMeta[i * 4 + 2] = t.phase;
    aMeta[i * 4 + 3] = t.tint ?? 1.0;
  }

  // 1. Cylindrical Upright 8-Azimuth Billboard Quad (bottom at y=0, width=height=17.5m)
  const quadGeo = pool.trackGeo(new THREE.PlaneGeometry(IMPOSTOR_SIZE_M, IMPOSTOR_SIZE_M));
  quadGeo.translate(0, IMPOSTOR_SIZE_M * 0.5, 0);
  quadGeo.setAttribute("aPosScale", new THREE.InstancedBufferAttribute(aPosScale, 4));
  quadGeo.setAttribute("aMeta", new THREE.InstancedBufferAttribute(aMeta, 4));

  const impMat = pool.trackMat(
    new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      uniforms: {
        uAtlasAlb: { value: atlasAlb },
        uAtlasNrm: { value: atlasNrm },
        uSunDir: { value: sunDir.clone() },
        uWindTime: uTime,
        uFogColor: { value: new THREE.Color("#b9d4e6") },
        uFogDensity: { value: 0.00055 },
      },
      vertexShader: /* glsl */ `
        attribute vec4 aPosScale;
        attribute vec4 aMeta;
        uniform float uWindTime;
        varying vec2 vQuadUv;
        varying float vVarIdx;
        varying float vAzF;
        varying float vFadeIn;
        varying float vTint;
        varying float vFogDepth;
        varying vec3 vRightW;
        varying vec3 vUpW;
        varying vec3 vFwdW;

        void main() {
          vec3 treePos = aPosScale.xyz;
          float sc = aPosScale.w;
          vVarIdx = aMeta.x;
          float yaw = aMeta.y;
          float phase = aMeta.z;
          vTint = aMeta.w;
          vQuadUv = uv;

          // Distance from camera for complementary [24m, 38m] dither fade-in
          vec2 toCamXZ = cameraPosition.xz - treePos.xz;
          float distXZ = max(0.001, length(toCamXZ));
          vec2 toCamDir = toCamXZ / distXZ;
          float aerialBoost = smoothstep(42.0, 68.0, cameraPosition.y);
          vFadeIn = max(aerialBoost, clamp((distXZ - ${LOD_FADE_START.toFixed(1)}) / ${(LOD_FADE_END - LOD_FADE_START).toFixed(1)}, 0.0, 1.0));
          // Hardware vertex cull when fully inside LOD0 radius (zero fragment overdraw!)
          if (vFadeIn <= 0.001) {
            gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
            return;
          }

          // Compute continuous azimuth index [0..8) in tree local space matching Blender bake
          vec2 axisX = vec2(cos(yaw), -sin(yaw));
          vec2 axisYBl = vec2(-sin(yaw), -cos(yaw));
          float lx = dot(toCamDir, axisX);
          float ly = dot(toCamDir, axisYBl);
          float az = atan(ly, lx);
          if (az < 0.0) az += 6.2831853;
          vAzF = (az / 6.2831853) * 8.0;

          // Cylindrical billboard basis facing camera horizontally (stays upright!)
          vec3 fwd = vec3(toCamDir.x, 0.0, toCamDir.y);
          vec3 up = vec3(0.0, 1.0, 0.0);
          vec3 right = normalize(cross(up, fwd));
          vRightW = right;
          vUpW = up;
          vFwdW = fwd;

          // Subtle GPU wind sway at top of impostor quad
          float hT = uv.y * uv.y;
          float sway = 0.22 * sin(uWindTime * 1.15 + phase + treePos.z * 0.055) * hT;

          vec3 worldPos = treePos + right * (position.x * sc + sway) + up * (position.y * sc);
          vec4 mvPos = viewMatrix * vec4(worldPos, 1.0);
          vFogDepth = -mvPos.z;
          gl_Position = projectionMatrix * mvPos;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform sampler2D uAtlasAlb;
        uniform sampler2D uAtlasNrm;
        uniform vec3 uSunDir;
        uniform vec3 uFogColor;
        uniform float uFogDensity;
        varying vec2 vQuadUv;
        varying float vVarIdx;
        varying float vAzF;
        varying float vFadeIn;
        varying float vTint;
        varying float vFogDepth;
        varying vec3 vRightW;
        varying vec3 vUpW;
        varying vec3 vFwdW;
        ${BAYER_GLSL}

        vec2 cellUv(float colIdx, float rowIdx, vec2 localUv) {
          // Pad 1.5px inside 256px tile to avoid atlas neighbor bleeding
          vec2 safeUv = clamp(localUv, vec2(0.006), vec2(0.994));
          float u = (colIdx + safeUv.x) / 8.0;
          // Row 0 is top of PNG -> UV.y in [7/8, 1.0]
          float v = 1.0 - (rowIdx + 1.0 - safeUv.y) / 8.0;
          return vec2(u, v);
        }

        void main() {
          // Strict complementary Bayer dither to LOD0!
          if (vFadeIn <= 0.001) discard;
          if (vFadeIn < 0.999 && vFadeIn < bayer4x4(gl_FragCoord.xy) + 0.001) discard;

          float col0 = mod(floor(vAzF), 8.0);
          float col1 = mod(col0 + 1.0, 8.0);
          float blend = smoothstep(0.25, 0.75, fract(vAzF));

          vec2 uv0 = cellUv(col0, vVarIdx, vQuadUv);
          vec2 uv1 = cellUv(col1, vVarIdx, vQuadUv);

          vec4 a0 = texture2D(uAtlasAlb, uv0);
          vec4 a1 = texture2D(uAtlasAlb, uv1);
          float alpha = mix(a0.a, a1.a, blend);
          if (alpha < 0.36) discard;

          vec3 alb = mix(a0.rgb, a1.rgb, blend) * vTint;
          vec3 n0 = texture2D(uAtlasNrm, uv0).rgb * 2.0 - 1.0;
          vec3 n1 = texture2D(uAtlasNrm, uv1).rgb * 2.0 - 1.0;
          vec3 nCam = normalize(mix(n0, n1, blend));
          // Reconstruct approximate world normal from camera-aligned impostor basis
          vec3 nWorld = normalize(vRightW * nCam.x + vUpW * nCam.y + vFwdW * nCam.z);

          // Calibrated Sanya Standard Noon relighting matching PBR LOD0 under AgX
          float ndl = max(0.0, dot(nWorld, uSunDir));
          float wrapNdl = clamp((dot(nWorld, uSunDir) + 0.45) / 1.45, 0.0, 1.0);
          float backLit = pow(clamp(dot(-vFwdW, uSunDir), 0.0, 1.0), 2.5) * 0.18;
          float skyHemi = 0.55 + 0.45 * nWorld.y;

          vec3 directLight = vec3(1.0, 0.97, 0.92) * (0.95 * ndl + 0.48 * wrapNdl + backLit);
          vec3 ambientLight = mix(vec3(0.22, 0.24, 0.22), vec3(0.42, 0.54, 0.68), skyHemi) * 0.82;
          vec3 lit = alb * (directLight + ambientLight);

          // Match scene FogExp2
          float fogFactor = 1.0 - exp(-uFogDensity * uFogDensity * vFogDepth * vFogDepth);
          lit = mix(lit, uFogColor, clamp(fogFactor, 0.0, 1.0));

          gl_FragColor = vec4(lit, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }
      `,
    })
  );

  // Depth material for impostors so distant >30m palms still cast crisp noon palm shadows!
  const impDepthMat = pool.trackMat(
    new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      uniforms: {
        uAtlasAlb: { value: atlasAlb },
        uSunDir: { value: sunDir.clone() },
      },
      vertexShader: /* glsl */ `
        attribute vec4 aPosScale;
        attribute vec4 aMeta;
        uniform vec3 uSunDir;
        varying vec2 vQuadUv;
        varying float vVarIdx;
        void main() {
          vec3 treePos = aPosScale.xyz;
          float sc = aPosScale.w;
          vVarIdx = aMeta.x;
          vQuadUv = uv;
          // Orient shadow card perpendicular to sun direction so shadow has full width!
          vec3 fwd = normalize(vec3(uSunDir.x, 0.0, uSunDir.z));
          vec3 up = vec3(0.0, 1.0, 0.0);
          vec3 right = normalize(cross(up, fwd));
          vec3 worldPos = treePos + right * (position.x * sc) + up * (position.y * sc);
          gl_Position = projectionMatrix * viewMatrix * vec4(worldPos, 1.0);
        }
      `,
      fragmentShader: /* glsl */ `
        #include <packing>
        uniform sampler2D uAtlasAlb;
        varying vec2 vQuadUv;
        varying float vVarIdx;
        void main() {
          vec2 safeUv = clamp(vQuadUv, vec2(0.008), vec2(0.992));
          // Use azimuth cell 0 for shadow silhouette
          vec2 uvA = vec2(safeUv.x / 8.0, 1.0 - (vVarIdx + 1.0 - safeUv.y) / 8.0);
          float a = texture2D(uAtlasAlb, uvA).a;
          if (a < 0.40) discard;
          gl_FragColor = packDepthToRGBA(gl_FragCoord.z);
        }
      `,
    })
  );

  const sideMesh = new THREE.InstancedMesh(quadGeo, impMat, count);
  sideMesh.name = "B2_Impostor8Azimuth_468Palms";
  sideMesh.frustumCulled = false;
  sideMesh.castShadow = true;
  sideMesh.customDepthMaterial = impDepthMat;
  const idMat = new THREE.Matrix4();
  for (let i = 0; i < count; i++) sideMesh.setMatrixAt(i, idMat);
  sideMesh.instanceMatrix.needsUpdate = true;

  // 2. Top-Down Crown Canopy Card (fades in smoothly as camera rises for aerial view!)
  const topGeo = pool.trackGeo(new THREE.PlaneGeometry(11.5, 11.5));
  topGeo.rotateX(-Math.PI * 0.5);
  // Per-variant approximate crown offset (lean_x, crown_h)
  const crownHeights = [12.5, 10.2, 11.5, 7.2, 10.8, 10.6, 8.5, 13.0];
  const crownLeans = [2.4, 0.9, 1.8, 0.7, 1.5, 1.5, 1.1, 1.6];
  const aTopMeta = new Float32Array(count * 4);
  const topMatM = new THREE.Matrix4();
  const topPos = new THREE.Vector3();
  const topQuat = new THREE.Quaternion();
  const topSc = new THREE.Vector3();

  const topMat = pool.trackMat(
    new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      uniforms: {
        uAtlasTop: { value: atlasTop },
        uSunDir: { value: sunDir.clone() },
        uFogColor: { value: new THREE.Color("#b9d4e6") },
        uFogDensity: { value: 0.00055 },
      },
      vertexShader: /* glsl */ `
        attribute vec4 aTopMeta;
        varying vec2 vUv;
        varying float vVarIdx;
        varying float vAerialVis;
        varying float vFogDepth;
        void main() {
          vUv = uv;
          vVarIdx = aTopMeta.x;
          vec4 worldPos = modelMatrix * instanceMatrix * vec4(position, 1.0);
          vec3 toCam = normalize(cameraPosition - worldPos.xyz);
          // Only fade in when viewed from elevated / aerial pitch (>22 deg); cull at eye/drive height!
          vAerialVis = smoothstep(0.28, 0.58, toCam.y);
          if (vAerialVis <= 0.01) {
            gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
            return;
          }
          vec4 mvPos = viewMatrix * worldPos;
          vFogDepth = -mvPos.z;
          gl_Position = projectionMatrix * mvPos;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform sampler2D uAtlasTop;
        uniform vec3 uFogColor;
        uniform float uFogDensity;
        varying vec2 vUv;
        varying float vVarIdx;
        varying float vAerialVis;
        varying float vFogDepth;
        ${BAYER_GLSL}
        void main() {
          if (vAerialVis <= 0.01) discard;
          if (vAerialVis < 0.99 && vAerialVis < bayer4x4(gl_FragCoord.xy) + 0.001) discard;
          vec2 uvT = vec2((vVarIdx + clamp(vUv.x, 0.008, 0.992)) / 8.0, clamp(vUv.y, 0.008, 0.992));
          vec4 s = texture2D(uAtlasTop, uvT);
          if (s.a < 0.36) discard;
          vec3 lit = s.rgb * vec3(1.52, 1.54, 1.46);
          float fogFactor = 1.0 - exp(-uFogDensity * uFogDensity * vFogDepth * vFogDepth);
          lit = mix(lit, uFogColor, clamp(fogFactor, 0.0, 1.0));
          gl_FragColor = vec4(lit, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }
      `,
    })
  );

  topGeo.setAttribute("aTopMeta", new THREE.InstancedBufferAttribute(aTopMeta, 4));
  const topMesh = new THREE.InstancedMesh(topGeo, topMat, count);
  topMesh.name = "B2_ImpostorTopCanopy_468Palms";
  topMesh.frustumCulled = false;

  for (let i = 0; i < count; i++) {
    const t = trees[i];
    const vi = t.variant - 1;
    const lean = crownLeans[vi] * t.scale;
    const ch = crownHeights[vi] * t.scale;
    // Offset crown horizontally along tree lean (+X rotated by yaw)
    topPos.set(
      t.pos[0] + Math.cos(t.yaw) * lean,
      t.pos[1] + ch,
      t.pos[2] - Math.sin(t.yaw) * lean
    );
    topQuat.setFromAxisAngle(new THREE.Vector3(0, 1, 0), t.yaw);
    topSc.set(t.scale, t.scale, t.scale);
    topMatM.compose(topPos, topQuat, topSc);
    topMesh.setMatrixAt(i, topMatM);
    aTopMeta[i * 4 + 0] = vi;
    aTopMeta[i * 4 + 1] = t.tint ?? 1.0;
  }
  topMesh.instanceMatrix.needsUpdate = true;

  return { sideMesh, topMesh };
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer, camera } = ctx;
  const pool = new AssetPool();
  const uTime = { value: 0 };
  const uCamPos = { value: camera.position.clone() };

  const layout = await loadLayout("B2");

  const sceneBounds = new THREE.Box3(new THREE.Vector3(-120, -2, -200), new THREE.Vector3(120, 22, 200));
  let lightHandle: StandardLightHandle | null = applyStandardLight(scene, renderer, "noon", sceneBounds);
  updateDynamicShadowFrustum(lightHandle, camera);

  // Load B2 textures (baked road, 4-channel splat maps, shared palm PBR, Blender-baked 8-azimuth impostor atlas)
  const [
    bakedRoadAlb, bakedRoadRgh, asphaltNrm,
    grassAlb, grassNrm, grassRgh,
    sandAlb,
    concreteAlb, concreteNrm, concreteRgh,
    plasterAlb, plasterNrm,
    swAlb, swNrm, swRgh,
    litterAlb, litterNrm, rootsAlb, splatWeights,
    trunkAlb, trunkNrm, trunkRgh,
    frondAlb, frondNrm, frondRgh,
    impAlb, impNrm, impTop,
  ] = await Promise.all([
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b2_road_baked_albedo.png", { srgb: true }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b2_road_baked_roughness.png", { srgb: false }),
    pool.loadTexture("/assets/textures/asphalt_road/normal.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/tropical_grass/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/tropical_grass/normal.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/tropical_grass/roughness.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/coastal_sand/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/weathered_concrete/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/weathered_concrete/normal.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/weathered_concrete/roughness.jpg", { srgb: false }),
    pool.loadTexture("/assets/textures/tropical_plaster/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/tropical_plaster/normal.jpg", { srgb: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/sidewalk_paver_albedo.png", { srgb: true }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/sidewalk_paver_normal.png", { srgb: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/sidewalk_paver_roughness.png", { srgb: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b2_litter_albedo.png", { srgb: true }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b2_litter_normal.png", { srgb: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b2_roots_albedo.png", { srgb: true }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b2_splat_weights.png", { srgb: false, repeat: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_trunk_albedo.png", { srgb: true, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_trunk_normal.png", { srgb: false, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_trunk_roughness.png", { srgb: false, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_frond_albedo.png", { srgb: true, repeat: false, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_frond_normal.png", { srgb: false, repeat: false, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/palm_frond_roughness.png", { srgb: false, repeat: false, flipY: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b2_impostor_albedo.png", { srgb: true, repeat: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b2_impostor_normal.png", { srgb: false, repeat: false }),
    pool.loadTexture("/art-lab/experiments/B/assets/textures/b2_impostor_top_albedo.png", { srgb: true, repeat: false }),
  ]);

  const addStrip = (
    name: string,
    uSamples: number[],
    sSegs: number,
    yFn: (s: number, u: number) => number,
    uvScale: [number, number],
    mat: THREE.Material,
    uvWorldSU = false,
    castShadow = false
  ) => {
    const geo = pool.trackGeo(buildStripGeometry(uSamples, ROAD_S_MIN, ROAD_S_MAX, sSegs, yFn, uvScale, uvWorldSU));
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = name;
    mesh.castShadow = castShadow;
    mesh.receiveShadow = true;
    scene.add(mesh);
    return mesh;
  };

  // 1. B2 Baked Markings Road (single PBR texture per carriageway, zero decal draw calls!)
  const roadMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      map: bakedRoadAlb,
      normalMap: asphaltNrm,
      normalScale: new THREE.Vector2(0.55, 0.55),
      roughnessMap: bakedRoadRgh,
      roughness: 1.0,
    })
  );
  addStrip("B2_Road_Sea3Lanes", [1.5, 4.125, 6.75, 9.375, 12.0], 40, (_, u) => groundHeightAtU(u), [10.5, 24.0], roadMat);
  addStrip("B2_Road_Inland3Lanes", [-12.0, -9.375, -6.75, -4.125, -1.5], 40, (_, u) => groundHeightAtU(u), [10.5, 24.0], roadMat);

  // 2. Granite Curbs & Median & Sidewalks
  const curbMat = pool.trackMat(
    new THREE.MeshStandardMaterial({ color: 0xf0ece4, map: concreteAlb, normalMap: concreteNrm, roughnessMap: concreteRgh, roughness: 0.9 })
  );
  for (const [cname, uc, h] of [
    ["Curb_MedL", -1.5, 0.18],
    ["Curb_MedR", 1.5, 0.18],
    ["Curb_Sea", 12.0, 0.16],
    ["Curb_Inland", -12.0, 0.16],
  ] as const) {
    addStrip(cname, [uc - 0.11, uc - 0.08, uc + 0.08, uc + 0.11], 18, (_, u) => (Math.abs(u - uc) < 0.095 ? h : 0.0), [0.5, 2.0], curbMat, false, true);
  }

  const grassMat = pool.trackMat(
    new THREE.MeshStandardMaterial({ color: 0xcce4b4, map: grassAlb, normalMap: grassNrm, roughnessMap: grassRgh, roughness: 0.92 })
  );
  addStrip("Median_Green", [-1.42, 0.0, 1.42], 24, () => 0.185, [4.0, 4.0], grassMat);
  addStrip("Inland_ParkEdge", [-48.0, -32.0, -22.0, -16.0], 18, (_, u) => groundHeightAtU(u), [6.0, 6.0], grassMat);

  const wallMat = pool.trackMat(
    new THREE.MeshStandardMaterial({ color: 0xf0ebe0, map: plasterAlb, normalMap: plasterNrm, roughness: 0.86 })
  );
  addStrip("Inland_LowWall", [-25.5, -25.1], 12, (_, u) => (Math.abs(u + 25.3) < 0.18 ? 1.65 : 0.18), [2.0, 6.0], wallMat, false, true);

  const swMat = pool.trackMat(
    new THREE.MeshStandardMaterial({ map: swAlb, normalMap: swNrm, roughnessMap: swRgh, roughness: 0.9 })
  );
  addStrip("Sidewalk_Sea4m", [12.0, 13.0, 14.0, 15.0, 16.0], 40, () => 0.16, [4.0, 4.0], swMat);
  addStrip("Sidewalk_Inland4m", [-16.0, -15.0, -14.0, -13.0, -12.0], 30, () => 0.16, [4.0, 4.0], swMat);

  // 3. B2 Signature 4-Channel Height-Blended Splat Ground (20m grove + beach transition)
  const splatMat = createSplatGroundMaterial(pool, splatWeights, sandAlb, grassAlb, litterAlb, rootsAlb, litterNrm);
  const splatUs = Array.from({ length: 29 }, (_, i) => 16.0 + (i * 42.0) / 28.0);
  addStrip("B2_SplatGroveAndBeach", splatUs, 64, (_, u) => groundHeightAtU(u), [1, 1], splatMat, true);

  const sea = buildSanyaSeaMesh(pool);
  scene.add(sea.mesh);
  addAerialHorizonApron(scene, pool);

  // 4. B2 LOD0 Hero Meshes (strictly culled & updated to active palms within 40m!) + 8-Azimuth Impostors (468 palms!)
  const trunkMat = pool.trackMat(
    new THREE.MeshStandardMaterial({ map: trunkAlb, normalMap: trunkNrm, roughnessMap: trunkRgh, roughness: 0.92 })
  );
  attachLod0WindAndDither(trunkMat, uTime, uCamPos, false);

  const frondMat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      map: frondAlb,
      normalMap: frondNrm,
      roughnessMap: frondRgh,
      roughness: 0.54,
      alphaTest: 0.36,
      side: THREE.DoubleSide,
    })
  );
  attachLod0WindAndDither(frondMat, uTime, uCamPos, true);

  const frondDepthMat = pool.trackMat(
    new THREE.MeshDepthMaterial({
      depthPacking: THREE.RGBADepthPacking,
      map: frondAlb,
      alphaTest: 0.36,
      side: THREE.DoubleSide,
    })
  );

  // Bucket 468 trees by variant 1..8
  const glbMaps = await Promise.all(
    Array.from({ length: 8 }, (_, i) => pool.loadGlbMeshes(`/art-lab/experiments/B/assets/glb/palm_hero_0${i + 1}.glb`))
  );

  interface Lod0Bucket {
    trees: TreeRecord[];
    matrices: THREE.Matrix4[];
    imTrunk: THREE.InstancedMesh | null;
    imFrond: THREE.InstancedMesh | null;
    phaseAttrT: THREE.InstancedBufferAttribute | null;
    phaseAttrF: THREE.InstancedBufferAttribute | null;
  }

  const lod0Buckets: Lod0Bucket[] = [];
  for (let v = 1; v <= 8; v++) {
    const items = layout.trees.filter((t) => t.variant === v);
    const matrices = items.map((t) => composeTreeMatrix(t, new THREE.Matrix4()));
    const meshMap = glbMaps[v - 1];
    let trunkGeo: THREE.BufferGeometry | null = null;
    let frondGeo: THREE.BufferGeometry | null = null;
    for (const [k, g] of meshMap.entries()) {
      if (k.toLowerCase().includes("trunk")) trunkGeo = g;
      else if (k.toLowerCase().includes("frond")) frondGeo = g;
    }

    let imTrunk: THREE.InstancedMesh | null = null;
    let imFrond: THREE.InstancedMesh | null = null;
    let phaseAttrT: THREE.InstancedBufferAttribute | null = null;
    let phaseAttrF: THREE.InstancedBufferAttribute | null = null;

    if (trunkGeo && items.length > 0) {
      phaseAttrT = new THREE.InstancedBufferAttribute(new Float32Array(items.length), 1);
      trunkGeo.setAttribute("aPhase", phaseAttrT);
      imTrunk = new THREE.InstancedMesh(trunkGeo, trunkMat, items.length);
      imTrunk.name = `B2_LOD0_Var0${v}_Trunks`;
      imTrunk.castShadow = true;
      imTrunk.receiveShadow = true;
      imTrunk.frustumCulled = false;
      imTrunk.count = 0;
      scene.add(imTrunk);
    }

    if (frondGeo && items.length > 0) {
      phaseAttrF = new THREE.InstancedBufferAttribute(new Float32Array(items.length), 1);
      frondGeo.setAttribute("aPhase", phaseAttrF);
      imFrond = new THREE.InstancedMesh(frondGeo, frondMat, items.length);
      imFrond.name = `B2_LOD0_Var0${v}_Fronds`;
      imFrond.castShadow = true;
      imFrond.receiveShadow = true;
      imFrond.customDepthMaterial = frondDepthMat;
      imFrond.frustumCulled = false;
      imFrond.count = 0;
      scene.add(imFrond);
    }

    lod0Buckets.push({ trees: items, matrices, imTrunk, imFrond, phaseAttrT, phaseAttrF });
  }

  // Dynamic LOD0 distance culler: only uploads matrices for trees within 40m of camera!
  const updateLod0Active = () => {
    uCamPos.value.copy(camera.position);
    const isHighAerial = camera.position.y > 68.0;
    const cx = camera.position.x;
    const cz = camera.position.z;
    const rMaxSq = (LOD_FADE_END + 2.0) * (LOD_FADE_END + 2.0);

    for (const b of lod0Buckets) {
      if (isHighAerial) {
        if (b.imTrunk) b.imTrunk.count = 0;
        if (b.imFrond) b.imFrond.count = 0;
        continue;
      }
      let active = 0;
      for (let i = 0; i < b.trees.length; i++) {
        const tp = b.trees[i].pos;
        const dx = tp[0] - cx;
        const dz = tp[2] - cz;
        if (dx * dx + dz * dz <= rMaxSq) {
          if (b.imTrunk && b.phaseAttrT) {
            b.imTrunk.setMatrixAt(active, b.matrices[i]);
            b.phaseAttrT.setX(active, b.trees[i].phase);
          }
          if (b.imFrond && b.phaseAttrF) {
            b.imFrond.setMatrixAt(active, b.matrices[i]);
            b.phaseAttrF.setX(active, b.trees[i].phase);
          }
          active++;
        }
      }
      if (b.imTrunk && b.phaseAttrT) {
        b.imTrunk.count = active;
        b.imTrunk.instanceMatrix.needsUpdate = true;
        b.phaseAttrT.needsUpdate = true;
      }
      if (b.imFrond && b.phaseAttrF) {
        b.imFrond.count = active;
        b.imFrond.instanceMatrix.needsUpdate = true;
        b.phaseAttrF.needsUpdate = true;
      }
    }
  };

  // Add single-draw-call 8-Azimuth Impostor system (468 palms!)
  const sunDir = lightHandle?.sunDirection ?? new THREE.Vector3(0.296, 0.94, 0.171);
  const impostors = createImpostorSystem(pool, layout.trees, impAlb, impNrm, impTop, sunDir, uTime);
  scene.add(impostors.sideMesh);
  scene.add(impostors.topMesh);

  // Initial LOD0 selection before first frame
  updateLod0Active();

  // Coastal furniture
  await addCoastalFurniture(scene, pool, layout.furniture);

  return {
    setLight() {
      lightHandle = applyStandardLight(scene, renderer, "noon", sceneBounds);
      updateDynamicShadowFrustum(lightHandle, camera);
    },
    update(_dtSec: number, elapsedSec: number) {
      uTime.value = elapsedSec;
      sea.uTime.value = elapsedSec;
      updateLod0Active();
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
