import * as THREE from "three";
import { Reflector } from "three/examples/jsm/objects/Reflector.js";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";
import {
  SDF_BOUNDS,
  applyCoastalStandardLight,
  buildAdaptiveAxis,
  buildCoastalPromenadeAndRoad,
  buildRockyHeadland,
  coastSdf,
  createCoastalSdfTexture,
  createCoastalTerrainGeometry,
  createCoastalTerrainMaterial,
  createTileableWaveNormalTexture,
  loadCoastalTextures,
  waterDepthFromSdf,
} from "../shared";

/**
 * Builds the C2 water mesh in Reflector local space (+Z is world +Y after rotation.x = -PI/2).
 * Ultra-dense nearshore Gerstner hero tile [-135..+18] x [-180..+180] seamlessly stitched
 * to an outer ocean skirt extending to ±850m (zero crack, zero separate draw call seam).
 */
function createC2GerstnerWaterGeometry(): THREE.BufferGeometry {
  const xs = buildAdaptiveAxis([
    [-850, 46],
    [-340, 18],
    [-140, 6.0],
    [-130, 1.15], // High-density Gerstner wave hero tile (~1.15m spacing!)
    [-40, 0.9],
    [18, 0.85],
  ]);
  const zs = buildAdaptiveAxis([
    [-850, 46],
    [-300, 18],
    [-180, 1.85], // High-density along entire 300m+ bay arc!
    [180, 1.85],
    [300, 18],
    [850, 46],
  ]);

  const nx = xs.length;
  const nz = zs.length;
  const count = nx * nz;
  const positions = new Float32Array(count * 3);
  const waterData = new Float32Array(count * 4); // (sdf, depth, heroTileWeight, distFromOrigin)

  const smoothstep = (e0: number, e1: number, x: number) => {
    const t = Math.max(0, Math.min(1, (x - e0) / (e1 - e0)));
    return t * t * (3 - 2 * t);
  };

  for (let iz = 0; iz < nz; iz++) {
    const wz = zs[iz];
    for (let ix = 0; ix < nx; ix++) {
      const wx = xs[ix];
      const sc = coastSdf(wx, wz);
      const depth = waterDepthFromSdf(sc);

      // Smooth mask = 1 inside nearshore Gerstner hero tile [-125..+16] x [-170..+170], 0 outside
      const wxMask = smoothstep(-138, -112, wx);
      const wzMask = 1.0 - smoothstep(155, 185, Math.abs(wz));
      const heroWeight = wxMask * wzMask;

      const i = iz * nx + ix;
      // Reflector local plane: local (x, y, z) = (wx, -wz, 0) -> world (wx, 0, wz) with rotation.x = -PI/2
      positions[i * 3 + 0] = wx;
      positions[i * 3 + 1] = -wz;
      positions[i * 3 + 2] = 0.0;

      waterData[i * 4 + 0] = sc;
      waterData[i * 4 + 1] = depth;
      waterData[i * 4 + 2] = heroWeight;
      waterData[i * 4 + 3] = Math.hypot(wx, wz);
    }
  }

  const indices = new Uint32Array((nx - 1) * (nz - 1) * 6);
  let ptr = 0;
  for (let iz = 0; iz < nz - 1; iz++) {
    for (let ix = 0; ix < nx - 1; ix++) {
      const a = iz * nx + ix;
      const b = a + 1;
      const c = a + nx;
      const d = c + 1;
      // Local +Z facing winding! Note: local y = -wz decreases with iz,
      // so (c - a) = (0, -1, 0) and (b - a) = (+1, 0, 0) -> (c - a) x (b - a) = (0, 0, +1) = world +Y!
      indices[ptr++] = a;
      indices[ptr++] = c;
      indices[ptr++] = b;
      indices[ptr++] = b;
      indices[ptr++] = c;
      indices[ptr++] = d;
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  geo.setAttribute("aWater", new THREE.BufferAttribute(waterData, 4));
  geo.setIndex(new THREE.BufferAttribute(indices, 1));
  return geo;
}

const C2_WATER_SHADER = {
  name: "C2GerstnerRefractionReflectorShader",
  uniforms: {
    color: { value: null },
    tDiffuse: { value: null },
    textureMatrix: { value: null },
    tRefraction: { value: null },
    tDepth: { value: null },
    uTime: { value: 0 },
    uCameraNear: { value: 0.15 },
    uCameraFar: { value: 2600.0 },
    uReflectorWeight: { value: 1.0 },
    uSunDir: { value: new THREE.Vector3(0.3, 0.94, 0.17).normalize() },
    uSunColor: { value: new THREE.Color(1.0, 0.97, 0.92) },
    uSkyHorizon: { value: new THREE.Color("#b9d4e6") },
    uSkyZenith: { value: new THREE.Color("#225cb8") },
    uFogColor: { value: new THREE.Color("#b9d4e6") },
    uFogDensity: { value: 0.00055 },
    uIsDusk: { value: 0.0 },
    uSdfMap: { value: null },
    uSdfBounds: {
      value: new THREE.Vector4(
        SDF_BOUNDS.minX,
        SDF_BOUNDS.minZ,
        1.0 / (SDF_BOUNDS.maxX - SDF_BOUNDS.minX),
        1.0 / (SDF_BOUNDS.maxZ - SDF_BOUNDS.minZ)
      ),
    },
    uNormalDetail: { value: null },
  },
  vertexShader: /* glsl */ `
    attribute vec4 aWater;
    uniform mat4 textureMatrix;
    uniform float uTime;

    varying vec3 vWorldPos;
    varying vec3 vGerstnerNormal;
    varying float vWaveCrest;
    varying vec4 vWater;
    varying vec4 vReflectUv;
    varying vec4 vClipPos;

    // 4-Wave Directional Gerstner Formulation (exact 3D displacement + analytical T/B/N)
    void addGerstnerWave(
      vec2 dir,
      float steepness,
      float wavelength,
      float speedScale,
      vec2 xz,
      float ampMask,
      inout vec3 disp,
      inout vec3 tangent,
      inout vec3 binormal
    ) {
      vec2 d = normalize(dir);
      float k = 6.2831853 / wavelength;
      float c = sqrt(9.81 / k) * speedScale;
      float f = k * (dot(d, xz) - c * uTime);
      float a = (steepness / k) * ampMask;
      float Q = steepness * ampMask;

      float cosF = cos(f);
      float sinF = sin(f);

      disp.x += d.x * (a * cosF);
      disp.y += a * sinF;
      disp.z += d.y * (a * cosF);

      tangent += vec3(
        -d.x * d.x * (Q * sinF),
         d.x * (Q * cosF),
        -d.x * d.y * (Q * sinF)
      );
      binormal += vec3(
        -d.x * d.y * (Q * sinF),
         d.y * (Q * cosF),
        -d.y * d.y * (Q * sinF)
      );
    }

    void main() {
      // Base world position before displacement (local (x, y, 0) -> world (x, 0, -y))
      vec2 wxz = vec2(position.x, -position.y);
      float sdf = aWater.x;
      float depth = aWater.y;
      float heroWeight = aWater.z;

      // Shoaling amplitude envelope: gentle near shoreline (0..5m) so sand+caustics read clearly,
      // building into crisp sculpted 3D Gerstner swells across the nearshore hero tile!
      float shoreDamp = smoothstep(0.6, 8.5, sdf);
      float ampMask = heroWeight * shoreDamp;

      vec3 disp = vec3(0.0);
      vec3 T = vec3(1.0, 0.0, 0.0);
      vec3 B = vec3(0.0, 0.0, 1.0);

      // 4 distinct tropical swell + cross-chop Gerstner waves rolling shoreward (+X)
      addGerstnerWave(vec2( 0.98,  0.18), 0.11, 16.5, 0.85, wxz, ampMask, disp, T, B);
      addGerstnerWave(vec2( 0.91, -0.41), 0.085, 10.6, 0.92, wxz, ampMask, disp, T, B);
      addGerstnerWave(vec2( 0.84,  0.54), 0.068,  6.2, 1.00, wxz, ampMask, disp, T, B);
      addGerstnerWave(vec2( 0.72, -0.69), 0.052,  3.8, 1.08, wxz, ampMask, disp, T, B);

      // Convert world displacement (dx, dy, dz) into Reflector local space (dx, -dz, dy)
      vec3 localDisplaced = vec3(position.x + disp.x, position.y - disp.z, position.z + disp.y);

      vec4 wp = modelMatrix * vec4(localDisplaced, 1.0);
      vWorldPos = wp.xyz;
      vGerstnerNormal = normalize(cross(B, T));
      vWaveCrest = clamp(disp.y * 2.2 + (1.0 - vGerstnerNormal.y) * 2.4, 0.0, 1.0);
      vWater = aWater;

      // Planar reflection projection from base plane + subtle wave height parallax
      vReflectUv = textureMatrix * vec4(position.x, position.y, position.z, 1.0);

      vec4 clip = projectionMatrix * viewMatrix * wp;
      vClipPos = clip;
      gl_Position = clip;
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform sampler2D tRefraction;
    uniform sampler2D tDepth;
    uniform float uTime;
    uniform float uCameraNear;
    uniform float uCameraFar;
    uniform float uReflectorWeight;
    uniform vec3 uSunDir;
    uniform vec3 uSunColor;
    uniform vec3 uSkyHorizon;
    uniform vec3 uSkyZenith;
    uniform vec3 uFogColor;
    uniform float uFogDensity;
    uniform float uIsDusk;
    uniform sampler2D uSdfMap;
    uniform vec4 uSdfBounds;
    uniform sampler2D uNormalDetail;

    varying vec3 vWorldPos;
    varying vec3 vGerstnerNormal;
    varying float vWaveCrest;
    varying vec4 vWater;
    varying vec4 vReflectUv;
    varying vec4 vClipPos;

    float linearizeDepth(float d) {
      float z = d * 2.0 - 1.0;
      return (2.0 * uCameraNear * uCameraFar) / (uCameraFar + uCameraNear - z * (uCameraFar - uCameraNear));
    }

    float hash21(vec2 p) {
      p = fract(p * vec2(127.1, 311.7));
      p += dot(p, p + 34.5);
      return fract(p.x * p.y);
    }

    float noise2D(vec2 p) {
      vec2 i = floor(p);
      vec2 f = fract(p);
      f = f * f * (3.0 - 2.0 * f);
      return mix(
        mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
        mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
        f.y
      );
    }

    float fbm(vec2 p) {
      float v = 0.0;
      float a = 0.5;
      mat2 m = mat2(0.8, 0.6, -0.6, 0.8);
      for (int i = 0; i < 4; i++) {
        v += a * noise2D(p);
        p = m * p * 2.02;
        a *= 0.5;
      }
      return v;
    }

    void main() {
      vec2 sdfUv = (vWorldPos.xz - uSdfBounds.xy) * uSdfBounds.zw;
      float inSdfBox =
        step(0.01, sdfUv.x) * step(sdfUv.x, 0.99) *
        step(0.01, sdfUv.y) * step(sdfUv.y, 0.99);
      vec4 sdfSample = texture2D(uSdfMap, clamp(sdfUv, 0.002, 0.998));

      float sdf = mix(vWater.x, sdfSample.r, inSdfBox);
      float depth = mix(vWater.y, sdfSample.g, inSdfBox);
      float rockProx = mix(0.0, sdfSample.b, inSdfBox);

      float swashOffset = 0.48 * sin(uTime * 0.85 - vWorldPos.z * 0.045) + 0.16 * sin(vWorldPos.z * 0.15);
      float effSdf = sdf + swashOffset;
      if (effSdf < -0.5) discard;
      float effDepth = max(0.0, depth + max(0.0, swashOffset) * 0.045);

      vec3 toCam = cameraPosition - vWorldPos;
      float camDist = length(toCam);
      vec3 V = toCam / max(camDist, 1e-4);
      vec3 L = normalize(uSunDir);

      // Combine analytical 4-wave Gerstner geometric normal with fine capillary detail normal
      vec2 uvD1 = vWorldPos.xz * 0.14 + vec2(uTime * 0.04, -uTime * 0.02);
      vec2 uvD2 = vWorldPos.xz * 0.31 + vec2(-uTime * 0.025, uTime * 0.042);
      vec3 nD1 = texture2D(uNormalDetail, uvD1).xyz * 2.0 - 1.0;
      vec3 nD2 = texture2D(uNormalDetail, uvD2).xyz * 2.0 - 1.0;
      float distAtten = 1.0 - smoothstep(140.0, 650.0, camDist);
      vec2 microGrad = (nD1.xy * 0.55 + nD2.xy * 0.45) * mix(0.14, 0.30, distAtten);

      vec3 N = normalize(vGerstnerNormal + vec3(microGrad.x, 0.0, microGrad.y));

      // ------------------------------------------------------------------
      // 1. TRUE SCREEN-SPACE REFRACTION (Offscreen Refraction RT + DepthTexture)
      //    Shows refracted underwater seabed sand, rocks, AND projected seabed caustics!
      // ------------------------------------------------------------------
      vec2 screenUv = (vClipPos.xy / vClipPos.w) * 0.5 + 0.5;
      float rawSceneDepth = linearizeDepth(texture2D(tDepth, clamp(screenUv, 0.001, 0.999)).r);
      float waterLinDepth = linearizeDepth(gl_FragCoord.z);
      float viewThickness = max(0.0, rawSceneDepth - waterLinDepth);

      // Compute Snell-like screen-space refraction offset driven by Gerstner + capillary normal
      float refractScale = clamp(viewThickness * 0.022, 0.002, 0.042) * smoothstep(0.0, 0.6, effDepth) * (1.0 - smoothstep(50.0, 220.0, camDist));
      vec2 refrUv = clamp(screenUv + N.xz * refractScale, 0.002, 0.998);
      float refrDepth = linearizeDepth(texture2D(tDepth, refrUv).r);
      // Reject refracted samples that hit foreground above-water geometry (e.g. headland rocks)
      if (refrDepth < waterLinDepth + 0.01) {
        refrUv = clamp(screenUv, 0.002, 0.998);
        refrDepth = rawSceneDepth;
      }
      vec3 refractedScene = texture2D(tRefraction, refrUv).rgb;

      // Chromatic depth attenuation over refracted seabed (clear turquoise shallows -> deep cobalt)
      float thickness = mix(effDepth, min(effDepth * 1.45, max(0.0, refrDepth - waterLinDepth)), 0.50);
      vec3 sigma = vec3(0.55, 0.16, 0.080);
      vec3 transmittance = exp(-thickness * sigma);
      float sunElev = max(L.y, 0.06);
      vec3 shallowCol = uIsDusk > 0.5 ? vec3(0.022, 0.15, 0.18) : vec3(0.015, 0.34, 0.35);
      vec3 deepCol = uIsDusk > 0.5 ? vec3(0.007, 0.026, 0.070) : vec3(0.004, 0.045, 0.140);
      vec3 bodyScatter = mix(shallowCol, deepCol, smoothstep(1.0, 7.8, effDepth)) * (0.52 + 0.72 * sunElev + 0.22 * uIsDusk);

      // Subsurface wave-crest forward sunlight scattering (iconic translucent Gerstner wave glow!)
      float sss = pow(max(dot(V, -L + N * 0.45), 0.0), 4.0) * vWaveCrest * smoothstep(0.5, 4.0, effDepth);
      vec3 sssGlow = vec3(0.04, 0.46, 0.42) * sss * (uIsDusk > 0.5 ? 0.55 : 0.95);

      vec3 waterBody = refractedScene * transmittance + bodyScatter * (1.0 - transmittance) + sssGlow;

      // ------------------------------------------------------------------
      // 2. TRUE PLANAR REFLECTION (Three.js Reflector RT + Height-Adaptive Sky Fallback)
      //    Reflects rocky headland, coconut palms, promenade & sunset sky with wave distortion!
      // ------------------------------------------------------------------
      vec4 reflProj = vReflectUv;
      float reflDistort = mix(0.025, 0.055, distAtten) * reflProj.w;
      reflProj.x += N.x * reflDistort;
      reflProj.y += N.z * reflDistort * 0.85;
      vec2 reflUv = clamp(reflProj.xy / max(reflProj.w, 1e-4), 0.002, 0.998);
      vec3 planarRefl = texture2D(tDiffuse, reflUv).rgb;

      vec3 R = reflect(-V, N);
      vec3 skyRefl = uIsDusk > 0.5
        ? mix(vec3(0.28, 0.26, 0.36), vec3(0.06, 0.12, 0.28), pow(clamp(R.y, 0.0, 1.0), 0.45))
        : mix(uSkyHorizon, uSkyZenith, pow(clamp(R.y, 0.0, 1.0), 0.45));
      float sunAlign = max(dot(normalize(R), L), 0.0);
      skyRefl += uSunColor * pow(sunAlign, uIsDusk > 0.5 ? 12.0 : 28.0) * (uIsDusk > 0.5 ? 2.4 : 0.45);

      vec3 envReflection = mix(skyRefl, planarRefl, clamp(uReflectorWeight, 0.0, 1.0));

      float NdotV = max(dot(N, V), 0.001);
      float fresnel = 0.02 + 0.98 * pow(1.0 - NdotV, 5.0);
      float nearClear = smoothstep(0.0, 1.8, effDepth);
      float reflWeight = clamp(fresnel * mix(0.36, 0.78, nearClear), 0.02, 0.82);

      vec3 color = mix(waterBody, envReflection, reflWeight);

      // Crisp Gerstner Facet Sun Specular Glint Path (dramatic golden wave-facet shimmer at dusk!)
      vec3 H = normalize(L + V);
      float NdotH = max(dot(N, H), 0.0);
      float aS = uIsDusk > 0.5 ? 0.032 : 0.046;
      float aB = uIsDusk > 0.5 ? 0.145 : 0.13;
      float dS = (aS * aS) / (3.14159 * pow(NdotH * NdotH * (aS * aS - 1.0) + 1.0, 2.0) + 1e-5);
      float dB = (aB * aB) / (3.14159 * pow(NdotH * NdotH * (aB * aB - 1.0) + 1.0, 2.0) + 1e-5);
      color += uSunColor * (dS * 0.55 + dB * 1.25) * fresnel * (uIsDusk > 0.5 ? 0.92 : 0.28);

      // ------------------------------------------------------------------
      // 3. Continuous Shoreline Surf Foam + Gerstner Crest Whitecaps + Headland Splash
      // ------------------------------------------------------------------
      float foamN = fbm(vWorldPos.xz * 0.52 + vec2(uTime * 0.2, -uTime * 0.08));
      float fineN = fbm(vWorldPos.xz * 1.75 - vec2(uTime * 0.28, uTime * 0.14));

      float edgeD = abs(effSdf - (0.32 + (foamN - 0.5) * 0.35));
      float swashFoam = smoothstep(0.70, 0.10, edgeD) * smoothstep(0.24, 0.62, fineN + 0.22);
      float waveBreak = pow(max(0.0, sin(effSdf * 0.58 - uTime * 1.32 + foamN * 1.2)), 6.0)
                      * smoothstep(0.6, 2.5, effSdf) * (1.0 - smoothstep(8.5, 18.0, effSdf))
                      * smoothstep(0.30, 0.68, foamN * 0.6 + fineN * 0.55);
      // Gerstner geometric wave crest whitecaps (broken organically with fine foam noise!)
      float crestFoam = smoothstep(0.56, 0.90, vWaveCrest + foamN * 0.22) * smoothstep(0.32, 0.72, fineN) * smoothstep(4.5, 16.0, effSdf) * 0.34;
      float rockFoam = smoothstep(0.15, 0.85, rockProx) * exp(-max(0.0, sdf) * 0.40)
                     * (0.68 + 0.42 * sin(sdf * 1.4 - uTime * 2.1 + foamN * 3.0))
                     * smoothstep(0.22, 0.62, fineN + 0.22);

      float totalFoam = clamp(swashFoam * 0.94 + waveBreak * 0.84 + crestFoam + rockFoam * 0.95, 0.0, 1.0);
      vec3 foamCol = mix(vec3(0.96, 0.98, 1.0), vec3(1.0, 0.84, 0.68), uIsDusk * 0.65);
      foamCol *= (0.65 + 0.35 * clamp(L.y * 1.5 + 0.25, 0.0, 1.0));
      color = mix(color, foamCol, totalFoam * 0.90);

      // ------------------------------------------------------------------
      // 4. Seamless Atmospheric Horizon Blend (Zero hard line, ZERO beige seabed peek!)
      // ------------------------------------------------------------------
      vec3 viewHoriz = normalize(vec3(-V.x, 0.015, -V.z));
      float horizSun = max(dot(viewHoriz, normalize(vec3(L.x, 0.015, L.z))), 0.0);
      vec3 skyMistBase = uIsDusk > 0.5
        ? mix(vec3(0.72, 0.62, 0.60), vec3(1.0, 0.80, 0.62), pow(horizSun, 3.0))
        : vec3(0.76, 0.83, 0.88);
      float fogFactor = 1.0 - exp(-(uFogDensity * camDist * 0.68) * (uFogDensity * camDist * 0.68));
      float horizonMist = smoothstep(340.0, 790.0, camDist);
      color = mix(color, skyMistBase, clamp(max(fogFactor * 0.62, horizonMist), 0.0, 1.0));

      float shoreAlpha = smoothstep(-0.32, 0.16, effSdf);
      float finalAlpha = clamp(max(shoreAlpha, totalFoam * 0.88), 0.0, 1.0);

      gl_FragColor = vec4(color, finalAlpha);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }
  `,
};

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, camera, renderer, light } = ctx;
  const disposables: Array<{ dispose: () => void }> = [];

  const textures = await loadCoastalTextures(renderer);
  disposables.push(textures);

  const sdfTex = createCoastalSdfTexture(512);
  const waveDetailNorm = createTileableWaveNormalTexture(512, 73, 5);
  disposables.push(sdfTex, waveDetailNorm);

  // 1. Coastal Terrain with PROJECTED SEABED CAUSTICS enabled (uCausticsStrength = 0.85)!
  const terrainGeo = createCoastalTerrainGeometry();
  const { material: terrainMat, uniforms: terrainUniforms } = createCoastalTerrainMaterial(textures, {
    causticsStrength: 0.85,
    stylized: 0.0,
  });
  disposables.push(terrainGeo, terrainMat);
  const terrainMesh = new THREE.Mesh(terrainGeo, terrainMat);
  terrainMesh.name = "C2_CoastalTerrainWithCaustics";
  terrainMesh.receiveShadow = true;
  scene.add(terrainMesh);

  // 2. Rocky Headland & Coastal Promenade/Road/Palms
  const headland = buildRockyHeadland(textures, false);
  scene.add(headland.group);
  disposables.push(...headland.disposables);

  const coastalInfra = buildCoastalPromenadeAndRoad(textures);
  scene.add(coastalInfra.group);
  disposables.push(...coastalInfra.disposables);

  // 3. Offscreen Screen-Space Refraction RenderTarget + DepthTexture
  const refrWidth = 1024;
  const refrHeight = 576;
  const depthTex = new THREE.DepthTexture(refrWidth, refrHeight, THREE.UnsignedIntType);
  const refractionRT = new THREE.WebGLRenderTarget(refrWidth, refrHeight, {
    type: THREE.HalfFloatType,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    depthBuffer: true,
    depthTexture: depthTex,
  });
  disposables.push(refractionRT, depthTex);

  // 4. Three.js Reflector Planar Reflection + 4-Wave Gerstner + Screen-Space Refraction Water Mesh
  const waterGeo = createC2GerstnerWaterGeometry();
  disposables.push(waterGeo);

  const reflector = new Reflector(waterGeo, {
    textureWidth: 640,
    textureHeight: 360,
    clipBias: 0.003,
    multisample: 0,
    shader: C2_WATER_SHADER,
  });
  reflector.name = "C2_GerstnerReflectorWater";
  reflector.rotation.x = -Math.PI / 2;
  reflector.position.y = 0.0;
  reflector.renderOrder = 2;

  const waterMat = reflector.material as THREE.ShaderMaterial;
  waterMat.transparent = true;
  // depthWrite=true prevents Gerstner wave crests from self-overlapping troughs behind them!
  // Safe because C2 renders after opaque geometry and samples underwater scene via tRefraction!
  waterMat.depthWrite = true;
  const waterUniforms = waterMat.uniforms;
  waterUniforms.tRefraction.value = refractionRT.texture;
  waterUniforms.tDepth.value = depthTex;
  waterUniforms.uSdfMap.value = sdfTex;
  waterUniforms.uNormalDetail.value = waveDetailNorm;

  // Height-adaptive planar reflection policy (per nanning_learnings.md §2.2):
  // Full planar reflection at eye/drive/dusk/walk; smoothly fade & skip pass above 125m aerial!
  const origBeforeRender = reflector.onBeforeRender.bind(reflector);
  reflector.onBeforeRender = (r, s, cam, geo, mat, grp) => {
    const camY = cam.position.y;
    const w = 1.0 - THREE.MathUtils.smoothstep(camY, 45.0, 120.0);
    waterUniforms.uReflectorWeight.value = w;
    if (w > 0.02) {
      origBeforeRender(r, s, cam, geo, mat, grp);
    }
  };

  scene.add(reflector);
  disposables.push({ dispose: () => reflector.dispose() });

  let activeLightDispose: (() => void) | null = null;

  function applyLight(lightName: LightPresetName) {
    const state = applyCoastalStandardLight(scene, renderer, lightName);
    activeLightDispose = state.handle.dispose;

    terrainUniforms.uSunDir.value.copy(state.sunDir);
    terrainUniforms.uSunColor.value.copy(state.sunColor);
    terrainUniforms.uSkyHorizon.value.copy(state.skyHorizon);
    terrainUniforms.uSkyZenith.value.copy(state.skyZenith);
    terrainUniforms.uFogColor.value.copy(state.fogColor);
    terrainUniforms.uFogDensity.value = state.fogDensity;
    terrainUniforms.uIsDusk.value = state.isDusk;

    waterUniforms.uSunDir.value.copy(state.sunDir);
    waterUniforms.uSunColor.value.copy(state.sunColor);
    waterUniforms.uSkyHorizon.value.copy(state.skyHorizon);
    waterUniforms.uSkyZenith.value.copy(state.skyZenith);
    waterUniforms.uFogColor.value.copy(state.fogColor);
    waterUniforms.uFogDensity.value = state.fogDensity;
    waterUniforms.uIsDusk.value = state.isDusk;
  }

  applyLight(light);

  let frameCounter = 0;
  const lastCamPos = new THREE.Vector3(1e9, 1e9, 1e9);

  // Render an initial refraction capture right away so the very first warm-up frame is valid
  function captureRefractionPass(force = false) {
    // Height-adaptive refraction cadence (per nanning_learnings.md §2.2):
    // Always update at low altitude or whenever camera moves; throttle to 1/4 rate at static high aerial!
    const moved = lastCamPos.distanceToSquared(camera.position) > 1e-4;
    if (!force && !moved && camera.position.y > 110.0 && frameCounter % 4 !== 0) {
      return;
    }
    lastCamPos.copy(camera.position);

    waterUniforms.uCameraNear.value = camera.near;
    waterUniforms.uCameraFar.value = camera.far;

    const prevRT = renderer.getRenderTarget();
    const prevShadowAuto = renderer.shadowMap.autoUpdate;
    reflector.visible = false;
    renderer.shadowMap.autoUpdate = false;
    renderer.setRenderTarget(refractionRT);
    renderer.clear();
    renderer.render(scene, camera);
    renderer.setRenderTarget(prevRT);
    renderer.shadowMap.autoUpdate = prevShadowAuto;
    reflector.visible = true;
  }

  captureRefractionPass(true);

  return {
    setLight(l: LightPresetName) {
      applyLight(l);
      captureRefractionPass(true);
    },
    update(_dtSec: number, elapsedSec: number) {
      frameCounter++;
      terrainUniforms.uTime.value = elapsedSec;
      waterUniforms.uTime.value = elapsedSec;
      captureRefractionPass(false);
    },
    dispose() {
      if (activeLightDispose) activeLightDispose();
      for (const d of disposables) d.dispose();
    },
  };
}

export default mount;
