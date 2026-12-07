import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import type { AtmosphereController } from "./atmosphere";
import { enhanceCityMaterial, type MasterMaterialLibrary } from "./materials";
import type { TerrainSystem } from "./terrain";

export interface OceanAndLandmarkSystem {
  group: THREE.Group;
  oceanMesh: THREE.Mesh;
  phoenixGroup: THREE.Group;
  skylineGroup: THREE.Group;
  update: (elapsedSec: number, camera: THREE.PerspectiveCamera, atmo: AtmosphereController) => void;
  dispose: () => void;
}

function createTileableWaveNormalTexture(size = 256, seed = 11, octaves = 5): THREE.DataTexture {
  const heights = new Float32Array(size * size);
  let s = (seed * 1664525 + 1013904223) >>> 0;
  const rand = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };

  interface WaveComp {
    kx: number;
    ky: number;
    phase: number;
    amp: number;
  }
  const comps: WaveComp[] = [];
  for (let o = 0; o < octaves; o++) {
    const baseFreq = 2 * (1 << o);
    for (let d = 0; d < 5; d++) {
      const ang = (d / 5) * Math.PI * 2 + rand() * 0.55;
      const kx = Math.round(Math.cos(ang) * baseFreq);
      const ky = Math.round(Math.sin(ang) * baseFreq);
      if (kx === 0 && ky === 0) continue;
      comps.push({
        kx,
        ky,
        phase: rand() * Math.PI * 2,
        amp: (0.45 / Math.pow(1.65, o)) * (0.7 + 0.6 * rand()),
      });
    }
  }

  for (let y = 0; y < size; y++) {
    const v = (y / size) * Math.PI * 2;
    for (let x = 0; x < size; x++) {
      const u = (x / size) * Math.PI * 2;
      let h = 0;
      for (let i = 0; i < comps.length; i++) {
        const c = comps[i];
        h += Math.sin(c.kx * u + c.ky * v + c.phase) * c.amp;
      }
      heights[y * size + x] = h;
    }
  }

  const data = new Uint8Array(size * size * 4);
  const strength = 2.4;
  for (let y = 0; y < size; y++) {
    const ym = (y - 1 + size) % size;
    const yp = (y + 1) % size;
    for (let x = 0; x < size; x++) {
      const xm = (x - 1 + size) % size;
      const xp = (x + 1) % size;
      const dx = (heights[y * size + xp] - heights[y * size + xm]) * strength;
      const dy = (heights[yp * size + x] - heights[ym * size + x]) * strength;
      const len = Math.hypot(dx, dy, 1.0);
      const nx = -dx / len;
      const ny = -dy / len;
      const nz = 1.0 / len;
      const idx = (y * size + x) * 4;
      data[idx + 0] = Math.round((nx * 0.5 + 0.5) * 255);
      data[idx + 1] = Math.round((ny * 0.5 + 0.5) * 255);
      data[idx + 2] = Math.round((nz * 0.5 + 0.5) * 255);
      data[idx + 3] = 255;
    }
  }

  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = true;
  tex.needsUpdate = true;
  return tex;
}

function buildAdaptiveAxis(segments: Array<[number, number]>): number[] {
  const vals: number[] = [];
  for (let s = 0; s < segments.length - 1; s++) {
    const [a, stepA] = segments[s];
    const [b, stepB] = segments[s + 1];
    const avgStep = 0.5 * (stepA + stepB);
    const n = Math.max(1, Math.round(Math.abs(b - a) / avgStep));
    for (let i = 0; i < n; i++) {
      vals.push(a + ((b - a) * i) / n);
    }
  }
  vals.push(segments[segments.length - 1][0]);
  return vals;
}

function createSanyaOceanGeometry(terrain: TerrainSystem): THREE.BufferGeometry {
  // Dense along Sanya Bay 400m core shoreline (x in [-180..30], z in [-580..-120]),
  // smoothly expanding to 7km+ so high-altitude aerial views never see an ocean edge!
  const xs = buildAdaptiveAxis([
    [-4200, 180],
    [-1600, 65],
    [-420, 18],
    [-160, 4.5],
    [-65, 2.2],
    [30, 2.4],
    [600, 75],
    [2400, 240],
  ]);
  const zs = buildAdaptiveAxis([
    [-3800, 180],
    [-1200, 55],
    [-580, 5.5],
    [-140, 5.5],
    [450, 40],
    [2600, 180],
  ]);

  const nx = xs.length;
  const nz = zs.length;
  const count = nx * nz;
  const positions = new Float32Array(count * 3);
  const aWater = new Float32Array(count * 4); // (seawardDist, depth, isNearCore, 0)

  for (let iz = 0; iz < nz; iz++) {
    const z = zs[iz];
    for (let ix = 0; ix < nx; ix++) {
      const x = xs[ix];
      const landSdf = terrain.sampleCoastSdf(x, z);
      const seaDist = -landSdf;
      const h = terrain.sampleGroundHeight(x, z);
      const depth = seaDist > 0 ? Math.max(0.0, -h, seaDist * 0.045) : 0.0;
      const i = iz * nx + ix;
      positions[i * 3 + 0] = x;
      positions[i * 3 + 1] = 0.0;
      positions[i * 3 + 2] = z;
      aWater[i * 4 + 0] = seaDist;
      aWater[i * 4 + 1] = Math.min(28.0, depth);
      aWater[i * 4 + 2] = x > -150 && x < 20 && z > -550 && z < -150 ? 1.0 : 0.0;
      aWater[i * 4 + 3] = 0.0;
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
  geo.setAttribute("aWater", new THREE.BufferAttribute(aWater, 4));
  geo.setIndex(new THREE.BufferAttribute(indices, 1));
  return geo;
}

function createPhoenixLedShader(mats: MasterMaterialLibrary): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0.0 },
      uNightFactor: { value: 0.0 },
      uSunDir: mats.heightFogUniforms.uSunDir,
      uFogColor: mats.heightFogUniforms.uFogColor,
      uSunInscatterColor: mats.heightFogUniforms.uSunInscatterColor,
      uFogDensity: mats.heightFogUniforms.uFogDensity,
      uFogHeightFalloff: mats.heightFogUniforms.uFogHeightFalloff,
      uFogBaseHeight: mats.heightFogUniforms.uFogBaseHeight,
      uInscatterPower: mats.heightFogUniforms.uInscatterPower,
      uInscatterStrength: mats.heightFogUniforms.uInscatterStrength,
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vWorldPos;
      void main() {
        vUv = uv;
        vNormal = normalize(mat3(modelMatrix) * normal);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform float uNightFactor;
      uniform vec3 uSunDir;
      uniform vec3 uFogColor;
      uniform vec3 uSunInscatterColor;
      uniform float uFogDensity;
      uniform float uFogHeightFalloff;
      uniform float uFogBaseHeight;
      uniform float uInscatterPower;
      uniform float uInscatterStrength;
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vWorldPos;

      vec3 palette(float t) {
        // Deep saturated hues tuned for AgX tone mapping so ribbons stay vibrant cyan/gold/coral at night!
        float f = fract(t);
        vec3 c0 = vec3(0.02, 0.56, 0.98);
        vec3 c1 = vec3(0.98, 0.38, 0.04);
        vec3 c2 = vec3(0.88, 0.08, 0.42);
        vec3 c3 = vec3(0.04, 0.78, 0.62);
        if (f < 0.33) return mix(c0, c1, f / 0.33);
        if (f < 0.66) return mix(c1, c2, (f - 0.33) / 0.33);
        return mix(c2, c3, (f - 0.66) / 0.34);
      }

      void main() {
        float ndl = max(dot(normalize(vNormal), normalize(uSunDir)), 0.0);
        vec3 dayWhite = vec3(0.86, 0.87, 0.89) * (0.48 + 0.72 * ndl);

        float wave = sin(vUv.x * 12.566 - uTime * 1.4 + vUv.y * 6.5) * 0.28;
        float wing = cos(vUv.x * 6.283 + uTime * 0.82 - vUv.y * 9.0) * 0.16;
        float towerPhase = vWorldPos.x * 0.0045 + vWorldPos.z * 0.0028;
        vec3 ledCol = palette(vUv.y * 1.55 + towerPhase + wave + wing - uTime * 0.14);
        float floorPulse = 0.78 + 0.24 * sin(vUv.y * 84.0 - uTime * 3.0 + vUv.x * 6.28);
        float crown = smoothstep(0.82, 0.98, vUv.y) * 0.35;
        vec3 ledEm = ledCol * (floorPulse + crown) * mix(1.05, 1.65, uNightFactor);

        vec3 col = mix(dayWhite, ledEm, uNightFactor);

        // Unified E1 HeightFog
        vec3 camToFrag = vWorldPos - cameraPosition;
        float dist = length(camToFrag);
        vec3 rayDir = camToFrag / max(dist, 0.0001);
        float h0 = max(0.0, cameraPosition.y - uFogBaseHeight);
        float hf = exp(-h0 * uFogHeightFalloff);
        float fogAmt = (1.0 - exp(-dist * uFogDensity * hf)) * clamp(exp(-max(0.0, vWorldPos.y - uFogBaseHeight) * uFogHeightFalloff * 0.42), 0.16, 1.0);
        float sunAlign = max(dot(rayDir, normalize(uSunDir)), 0.0);
        vec3 fogCol = mix(uFogColor, uSunInscatterColor, pow(sunAlign, uInscatterPower) * uInscatterStrength);
        col = mix(col, fogCol, clamp(fogAmt * (1.0 - 0.45 * uNightFactor), 0.0, 0.88));

        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
}

export async function createOceanAndLandmarkSystem(
  terrain: TerrainSystem,
  mats: MasterMaterialLibrary
): Promise<OceanAndLandmarkSystem> {
  const group = new THREE.Group();
  group.name = "R2_OceanAndLandmarks";
  const disposables: Array<{ dispose: () => void }> = [];

  // 1. Unified C1 Physical Beer-Lambert Ocean + Height-Gated C2 Nearshore Caustics + E1 HeightFog
  const waveNormA = createTileableWaveNormalTexture(256, 11, 5);
  const waveNormB = createTileableWaveNormalTexture(256, 29, 5);
  disposables.push(waveNormA, waveNormB);

  const oceanGeo = createSanyaOceanGeometry(terrain);
  disposables.push(oceanGeo);

  const oceanUniforms = {
    uTime: { value: 0.0 },
    uSunDir: mats.heightFogUniforms.uSunDir,
    uSunColor: { value: new THREE.Color("#fff7eb") },
    uSkyHorizon: { value: new THREE.Color("#c2deee") },
    uSkyZenith: { value: new THREE.Color("#1656ad") },
    uFogColor: mats.heightFogUniforms.uFogColor,
    uSunInscatterColor: mats.heightFogUniforms.uSunInscatterColor,
    uFogDensity: mats.heightFogUniforms.uFogDensity,
    uFogHeightFalloff: mats.heightFogUniforms.uFogHeightFalloff,
    uFogBaseHeight: mats.heightFogUniforms.uFogBaseHeight,
    uInscatterPower: mats.heightFogUniforms.uInscatterPower,
    uInscatterStrength: mats.heightFogUniforms.uInscatterStrength,
    uNightFactor: { value: 0.0 },
    uOvercastFactor: { value: 0.0 },
    uCausticsWeight: { value: 1.0 },
    uSdfMap: { value: terrain.sdfTex },
    uSdfBounds: { value: terrain.sdfBounds },
    uNormalA: { value: waveNormA },
    uNormalB: { value: waveNormB },
    uSandAlbedo: { value: mats.sandMat.map },
  };

  const oceanMat = new THREE.ShaderMaterial({
    uniforms: oceanUniforms,
    transparent: true,
    depthWrite: false,
    vertexShader: /* glsl */ `
      attribute vec4 aWater;
      uniform float uTime;
      uniform float uCausticsWeight;
      varying vec3 vWorldPos;
      varying vec4 vWater;

      void main() {
        vec3 pos = position;
        float seaDist = aWater.x;
        // Subtle nearshore swash ripple & gentle wave height when camera is near eye level
        float swashMask = smoothstep(-0.8, 3.0, seaDist) * (1.0 - smoothstep(14.0, 42.0, seaDist));
        float nearWave = sin(seaDist * 0.62 - uTime * 1.45 + pos.z * 0.035) * 0.036
                       + sin(seaDist * 0.28 - uTime * 1.05 - pos.z * 0.022) * 0.045 * uCausticsWeight;
        pos.y += swashMask * nearWave;
        vec4 wp = modelMatrix * vec4(pos, 1.0);
        vWorldPos = wp.xyz;
        vWater = aWater;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform vec3 uSunDir;
      uniform vec3 uSunColor;
      uniform vec3 uSkyHorizon;
      uniform vec3 uSkyZenith;
      uniform vec3 uFogColor;
      uniform vec3 uSunInscatterColor;
      uniform float uFogDensity;
      uniform float uFogHeightFalloff;
      uniform float uFogBaseHeight;
      uniform float uInscatterPower;
      uniform float uInscatterStrength;
      uniform float uNightFactor;
      uniform float uOvercastFactor;
      uniform float uCausticsWeight;
      uniform sampler2D uSdfMap;
      uniform vec4 uSdfBounds;
      uniform sampler2D uNormalA;
      uniform sampler2D uNormalB;
      uniform sampler2D uSandAlbedo;

      varying vec3 vWorldPos;
      varying vec4 vWater;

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
          p = m * p * 2.03;
          a *= 0.5;
        }
        return v;
      }

      float shallowCaustic(vec2 p, float t) {
        vec2 q1 = p * 0.92 + vec2(t * 0.25, -t * 0.16);
        vec2 q2 = p * 1.38 + vec2(-t * 0.18, t * 0.24);
        float a = abs(sin(q1.x + sin(q1.y * 1.15 + t * 0.45)) * cos(q1.y + cos(q1.x * 1.1)));
        float b = abs(sin(q2.x * 1.08 - sin(q2.y + t * 0.38)) * cos(q2.y * 0.92 + sin(q2.x)));
        return pow(1.0 - min(a, b), 4.0);
      }

      void main() {
        // Sample baked Sanya Bay core SDF texture inside core coastal domain, fallback to vertex SDF offshore
        vec2 sdfUv = (vWorldPos.xz - uSdfBounds.xy) * uSdfBounds.zw;
        float inBox = step(0.01, sdfUv.x) * step(sdfUv.x, 0.99) * step(0.01, sdfUv.y) * step(sdfUv.y, 0.99);
        vec4 sTex = texture2D(uSdfMap, clamp(sdfUv, 0.002, 0.998));

        float seaDist = mix(vWater.x, sTex.r, inBox);
        float depth = mix(vWater.y, sTex.g, inBox);

        float swashOff = 0.45 * sin(uTime * 0.85 - vWorldPos.z * 0.045) + 0.18 * sin(vWorldPos.z * 0.13);
        float effSdf = seaDist + swashOff;
        if (effSdf < -0.55) discard;
        float effDepth = max(0.0, depth + max(0.0, swashOff) * 0.045);

        vec3 toCam = cameraPosition - vWorldPos;
        float camDist = length(toCam);
        vec3 V = toCam / max(camDist, 1e-4);
        vec3 L = normalize(uSunDir);

        // Dual scrolling wave normals + distant anti-banding micro-rotation
        vec2 uvA = vWorldPos.xz * 0.095 + vec2(uTime * 0.032, -uTime * 0.018);
        vec2 uvB = vWorldPos.xz * 0.235 + vec2(-uTime * 0.025, uTime * 0.038);
        vec3 nA = texture2D(uNormalA, uvA).xyz * 2.0 - 1.0;
        vec3 nB = texture2D(uNormalB, uvB).xyz * 2.0 - 1.0;

        float nearAtten = smoothstep(0.0, 2.2, effSdf);
        float distAtten = 1.0 - smoothstep(180.0, 950.0, camDist);
        float normalStr = mix(0.20, 0.52, nearAtten) * mix(0.25, 1.0, distAtten);
        vec2 grad = (nA.xy * 0.56 + nB.xy * 0.48) * normalStr;
        vec3 N = normalize(vec3(grad.x, 1.0, grad.y));

        // Physical Beer-Lambert per-channel absorption (shallow Sanya turquoise -> South China Sea sapphire)
        float viewPath = mix(1.0, 1.32, 1.0 - clamp(V.y, 0.0, 1.0));
        float opticalDepth = effDepth * viewPath;
        vec3 sigma = vec3(0.56, 0.165, 0.082);
        vec3 transmittance = exp(-opticalDepth * sigma);

        // Refracted coral seabed sand + height-gated C2 nearshore caustics
        vec2 bedUv = vWorldPos.xz + N.xz * min(effDepth * 0.35, 0.55);
        vec3 sandBase = mix(
          texture2D(uSandAlbedo, bedUv * 0.24).rgb,
          texture2D(uSandAlbedo, bedUv * 0.045).rgb,
          0.35
        ) * vec3(1.12, 1.00, 0.82);

        float sunElev = max(L.y, 0.04);
        float dayScale = mix(1.0, 0.14, uNightFactor) * mix(1.0, 0.65, uOvercastFactor);
        vec3 bedIllum = mix(uSkyHorizon, uSkyZenith, 0.4) * 0.52 + uSunColor * (2.5 * sunElev * dayScale);
        vec3 seabedRad = sandBase * bedIllum;

        if (uCausticsWeight > 0.01 && effDepth > 0.04 && effDepth < 3.6) {
          float cFade = smoothstep(0.04, 0.35, effDepth) * (1.0 - smoothstep(1.6, 3.6, effDepth));
          float cVal = shallowCaustic(bedUv, uTime) * cFade * uCausticsWeight * dayScale * (1.0 - uOvercastFactor);
          seabedRad += uSunColor * vec3(0.45, 0.62, 0.58) * cVal * 0.95;
        }

        // Shallow turquoise halo near beach & around Phoenix Island (-755, 231)
        float dPhoenix = length((vWorldPos.xz - vec2(-755.0, 231.0)) * vec2(0.68, 1.0));
        float phoenixShallow = smoothstep(680.0, 200.0, dPhoenix) * 0.55;
        float deepMix = clamp(smoothstep(0.9, 7.8, effDepth) - phoenixShallow, 0.0, 1.0);

        vec3 shallowScat = mix(vec3(0.018, 0.38, 0.40), vec3(0.008, 0.036, 0.062), uNightFactor);
        vec3 deepScat = mix(vec3(0.006, 0.072, 0.205), vec3(0.003, 0.012, 0.036), uNightFactor);
        shallowScat = mix(shallowScat, vec3(0.07, 0.17, 0.20), uOvercastFactor * 0.55);
        deepScat = mix(deepScat, vec3(0.04, 0.09, 0.13), uOvercastFactor * 0.55);

        vec3 volScat = mix(shallowScat, deepScat, deepMix) * (0.48 + 0.72 * sunElev * (1.0 - uNightFactor * 0.7));
        vec3 waterBody = seabedRad * transmittance + volScat * (1.0 - transmittance);

        // Schlick Fresnel + Sky reflection
        float NdotV = max(dot(N, V), 0.001);
        float fresnel = 0.02 + 0.98 * pow(1.0 - NdotV, 5.0);
        float nearClear = smoothstep(0.0, 2.0, effDepth);
        float reflWeight = clamp(fresnel * mix(0.30, 0.68, nearClear), 0.02, 0.70);

        vec3 R = reflect(-V, N);
        vec3 skyRefl = mix(uSkyHorizon, uSkyZenith, pow(clamp(R.y, 0.0, 1.0), 0.38));
        float sunAlignR = max(dot(normalize(R), L), 0.0);
        skyRefl += uSunColor * pow(sunAlignR, 20.0) * (1.0 - uOvercastFactor) * mix(0.65, 0.15, uNightFactor);

        vec3 color = mix(waterBody, skyRefl, reflWeight);

        // Multi-lobe GGX sun/moon specular glint
        vec3 H = normalize(L + V);
        float NdotH = max(dot(N, H), 0.0);
        float aS = 0.048;
        float aB = 0.145;
        float dS = (aS * aS) / (3.14159 * pow(NdotH * NdotH * (aS * aS - 1.0) + 1.0, 2.0) + 1e-5);
        float dB = (aB * aB) / (3.14159 * pow(NdotH * NdotH * (aB * aB - 1.0) + 1.0, 2.0) + 1e-5);
        float glintStr = (1.0 - uOvercastFactor) * mix(0.32, 0.18, uNightFactor);
        // Stronger golden sunset shimmer when sun is low
        float duskBoost = smoothstep(0.45, 0.08, L.y) * (1.0 - uNightFactor) * (1.0 - uOvercastFactor);
        color += uSunColor * (dS * 0.55 + dB * 1.15) * fresnel * (glintStr + duskBoost * 0.65) * (0.45 + 0.55 * distAtten);

        // Refined Phoenix Island night LED vertical wave-broken water reflection (fixes D3 overexposed flat cyan glare!)
        if (uNightFactor > 0.05) {
          vec2 tCenter = vec2(-1010.0, 295.0);
          vec2 dT = vWorldPos.xz - tCenter;
          // Elongate gently along view-ray direction toward camera, broken strictly by wave normal shimmer!
          float distDecay = exp(-dot(dT, dT) / (340.0 * 340.0));
          float waveBreak = smoothstep(0.05, 0.85, abs(grad.x * 4.5 + grad.y * 3.5) + 0.25 * sin(vWorldPos.z * 0.18 + uTime * 2.2));
          float band = fract(vWorldPos.x * 0.0038 - uTime * 0.07);
          vec3 lc = band < 0.5
            ? mix(vec3(0.06, 0.72, 0.96), vec3(0.98, 0.52, 0.18), band * 2.0)
            : mix(vec3(0.98, 0.52, 0.18), vec3(0.90, 0.22, 0.52), (band - 0.5) * 2.0);
          color += lc * distDecay * waveBreak * uNightFactor * fresnel * 0.52;
        }

        // Shoreline frothy swash & breaking wave lace foam
        float foamN = fbm(vWorldPos.xz * 0.52 + vec2(uTime * 0.18, -uTime * 0.08));
        float fineN = fbm(vWorldPos.xz * 1.85 - vec2(uTime * 0.26, uTime * 0.14));
        float edgeDist = abs(effSdf - (0.35 + (foamN - 0.5) * 0.35));
        float swashFoam = smoothstep(0.75, 0.10, edgeDist) * smoothstep(0.24, 0.62, fineN + 0.22);

        float wavePhase = effSdf * 0.55 - uTime * 1.25 + foamN * 1.2;
        float surfZone = smoothstep(0.8, 2.8, effSdf) * (1.0 - smoothstep(8.0, 17.0, effSdf));
        float breakFoam = pow(max(0.0, sin(wavePhase)), 6.0) * surfZone * smoothstep(0.30, 0.68, foamN * 0.6 + fineN * 0.55);

        float totalFoam = clamp(swashFoam * 0.92 + breakFoam * 0.82, 0.0, 1.0);
        vec3 foamCol = mix(vec3(0.95, 0.97, 0.99), uSunColor * 0.95, duskBoost * 0.55);
        foamCol *= mix(0.65 + 0.35 * clamp(L.y * 1.4 + 0.2, 0.0, 1.0), 0.18, uNightFactor);
        color = mix(color, foamCol, totalFoam * 0.88);

        // Unified E1 Physical HeightFog + Solar Mie in-scattering (seamless sea-sky horizon!)
        vec3 rayDir = -V;
        float h0 = max(0.0, cameraPosition.y - uFogBaseHeight);
        float hfFactor = exp(-h0 * uFogHeightFalloff);
        float fogAmount = 1.0 - exp(-camDist * uFogDensity * hfFactor);
        float horizonBlend = smoothstep(1400.0, 2650.0, camDist);
        float sunAlign = max(dot(rayDir, L), 0.0);
        vec3 fogCol = mix(uFogColor, uSunInscatterColor, pow(sunAlign, uInscatterPower) * uInscatterStrength);
        color = mix(color, fogCol, clamp(max(fogAmount, horizonBlend), 0.0, 0.98));

        float shoreAlpha = smoothstep(-0.35, 0.22, effSdf);
        float finalAlpha = clamp(max(shoreAlpha, totalFoam * 0.86), 0.0, 1.0);

        gl_FragColor = vec4(color, finalAlpha);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
  disposables.push(oceanMat);

  const oceanMesh = new THREE.Mesh(oceanGeo, oceanMat);
  oceanMesh.name = "R2_SanyaBayOcean";
  oceanMesh.renderOrder = 2;
  group.add(oceanMesh);

  // 2. Phoenix Island Hero Landmark (D1 geometry + D3 dusk/night LED isolation)
  const phoenixGroup = new THREE.Group();
  phoenixGroup.name = "R2_PhoenixIsland";
  group.add(phoenixGroup);

  const gltfLoader = new GLTFLoader();
  gltfLoader.setMeshoptDecoder(MeshoptDecoder);

  const ledShaderMat = createPhoenixLedShader(mats);
  const ledDayWhiteMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color("#eceef0"),
    roughness: 0.42,
    metalness: 0.12,
  });
  enhanceCityMaterial(ledDayWhiteMat, {
    cacheTag: "PHOENIX_DAY_WHITE",
    wetnessUniforms: mats.wetnessUniforms,
    heightFogUniforms: mats.heightFogUniforms,
  });
  disposables.push(ledShaderMat, ledDayWhiteMat);

  const ledSwapMeshes: Array<{ mesh: THREE.Mesh; slotIdx: number }> = [];
  const bridgeLedMats: THREE.MeshStandardMaterial[] = [];
  const lowriseGlassMats: THREE.MeshStandardMaterial[] = [];

  const [towersGltf, bridgeGltf, envGltf] = await Promise.all([
    gltfLoader.loadAsync("/art-lab/experiments/D/assets/phoenix_towers_d3.glb"),
    gltfLoader.loadAsync("/art-lab/experiments/D/assets/phoenix_bridge.glb"),
    gltfLoader.loadAsync("/art-lab/experiments/D/assets/phoenix_island_env.glb"),
  ]);

  let matIdx = 0;
  const enhanceLandmarkScene = (root: THREE.Object3D, castShadow: boolean, isTower: boolean) => {
    root.traverse((obj) => {
      if (!(obj as THREE.Mesh).isMesh) return;
      const mesh = obj as THREE.Mesh;
      mesh.castShadow = castShadow;
      mesh.receiveShadow = true;
      const matsArr = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      const replaced = matsArr.map((m, slotIdx) => {
        if (isTower && m.name.includes("PhoenixLED")) {
          ledSwapMeshes.push({ mesh, slotIdx });
          return ledDayWhiteMat;
        }
        if (m instanceof THREE.MeshStandardMaterial) {
          if (m.name.includes("PhoenixGlass")) {
            m.color.setRGB(0.04, 0.11, 0.16);
            m.roughness = 0.08;
            m.metalness = 0.25;
            m.envMapIntensity = 1.45;
          } else if (m.name.includes("BridgeLED")) {
            bridgeLedMats.push(m);
          } else if (m.name.includes("LowriseGlass")) {
            lowriseGlassMats.push(m);
          }
          enhanceCityMaterial(m, {
            cacheTag: `PHX_${matIdx++}`,
            wetnessUniforms: mats.wetnessUniforms,
            heightFogUniforms: mats.heightFogUniforms,
          });
          disposables.push(m);
        }
        return m;
      });
      mesh.material = Array.isArray(mesh.material) ? replaced : replaced[0];
      disposables.push(mesh.geometry);
    });
  };

  enhanceLandmarkScene(towersGltf.scene, true, true);
  enhanceLandmarkScene(bridgeGltf.scene, true, false);
  enhanceLandmarkScene(envGltf.scene, false, false);
  phoenixGroup.add(towersGltf.scene, bridgeGltf.scene, envGltf.scene);

  // 3. Far Sanya Bay Skyline (D2 Layer 2–3 Impostors beyond our R2 outer chunks!)
  const skylineGroup = new THREE.Group();
  skylineGroup.name = "R2_FarSkylineD2";
  group.add(skylineGroup);

  const skylineUniforms: Array<Record<string, THREE.IUniform>> = [];
  try {
    const resp = await fetch("/art-lab/experiments/D/scene_data.json");
    if (resp.ok) {
      const sdata = (await resp.json()) as {
        phoenix_island: { centroid_gltf: [number, number, number] };
        skyline_buildings: Array<{
          depth_layer: 1 | 2 | 3;
          height_m: number;
          major_m: number;
          centroid_gltf: [number, number, number];
        }>;
      };
      const atlasTex = new THREE.TextureLoader().load("/art-lab/round2/assets/textures/shared_webp/skyline_impostor_atlas.webp");
      atlasTex.colorSpace = THREE.SRGBColorSpace;
      atlasTex.anisotropy = 4;
      disposables.push(atlasTex);

      const [piX, , piZ] = sdata.phoenix_island.centroid_gltf;
      const positions: number[] = [];
      const normals: number[] = [];
      const uvs: number[] = [];

      // Keep only distant Layer 2 & 3 buildings outside our detailed R2 outer chunks
      const farBlds = sdata.skyline_buildings.filter((b) => {
        if (b.depth_layer === 1) return false;
        const [bx, , bz] = b.centroid_gltf;
        if (bx > -50 && bx < 860 && bz > -880 && bz < 680) return false;
        return true;
      });

      farBlds.forEach((b, idx) => {
        const [bx, , bz] = b.centroid_gltf;
        const bh = b.height_m;
        const bw = Math.max(18.0, b.major_m * 1.05);
        let dx = piX - bx;
        let dz = piZ - bz;
        const dl = Math.hypot(dx, dz) || 1.0;
        dx /= dl;
        dz /= dl;
        const tx = -dz;
        const tz = dx;
        const arch = idx % 8;
        const u0 = arch / 8.0 + 0.004;
        const u1 = (arch + 1) / 8.0 - 0.004;
        const axes: [number, number, number, number][] = [
          [tx, tz, dx, dz],
          [dx, dz, -tx, -tz],
        ];
        for (const [ax, az, nx, nz] of axes) {
          const hx = ax * bw * 0.5;
          const hz = az * bw * 0.5;
          positions.push(
            bx - hx, 1.5, bz - hz,  bx + hx, 1.5, bz + hz,  bx + hx, 1.5 + bh, bz + hz,
            bx - hx, 1.5, bz - hz,  bx + hx, 1.5 + bh, bz + hz,  bx - hx, 1.5 + bh, bz - hz
          );
          for (let k = 0; k < 6; k++) normals.push(nx, 0.12, nz);
          uvs.push(u0, 0, u1, 0, u1, 1, u0, 0, u1, 1, u0, 1);
        }
      });

      if (positions.length > 0) {
        const geo = new THREE.BufferGeometry();
        geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
        geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
        geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
        const mat = new THREE.ShaderMaterial({
          side: THREE.DoubleSide,
          uniforms: {
            uAtlas: { value: atlasTex },
            uSunDir: mats.heightFogUniforms.uSunDir,
            uFogColor: mats.heightFogUniforms.uFogColor,
            uFogDensity: mats.heightFogUniforms.uFogDensity,
            uNightFactor: { value: 0.0 },
          },
          vertexShader: /* glsl */ `
            varying vec2 vUv;
            varying vec3 vNormal;
            varying vec3 vWorldPos;
            void main() {
              vUv = uv;
              vNormal = normalize(mat3(modelMatrix) * normal);
              vec4 wp = modelMatrix * vec4(position, 1.0);
              vWorldPos = wp.xyz;
              gl_Position = projectionMatrix * viewMatrix * wp;
            }
          `,
          fragmentShader: /* glsl */ `
            uniform sampler2D uAtlas;
            uniform vec3 uSunDir;
            uniform vec3 uFogColor;
            uniform float uFogDensity;
            uniform float uNightFactor;
            varying vec2 vUv;
            varying vec3 vNormal;
            varying vec3 vWorldPos;
            void main() {
              vec4 tex = texture2D(uAtlas, vUv);
              if (tex.a < 0.45) discard;
              float ndl = abs(dot(normalize(vNormal), normalize(uSunDir)));
              vec3 lit = tex.rgb * (0.55 + 0.50 * ndl) * mix(1.0, 0.28, uNightFactor);
              float dist = length(cameraPosition - vWorldPos);
              float fogAmt = 1.0 - exp(-dist * uFogDensity * 1.15);
              vec3 col = mix(lit, uFogColor, clamp(fogAmt, 0.18, 0.88));
              gl_FragColor = vec4(col, 1.0);
              #include <tonemapping_fragment>
              #include <colorspace_fragment>
            }
          `,
        });
        skylineUniforms.push(mat.uniforms);
        disposables.push(geo, mat);
        const mesh = new THREE.Mesh(geo, mat);
        mesh.name = "R2_SkylineImpostor_L23";
        skylineGroup.add(mesh);
      }
    }
  } catch {
    // Non-fatal if scene_data.json unavailable
  }

  let activeLedMode = false;

  return {
    group,
    oceanMesh,
    phoenixGroup,
    skylineGroup,
    update(elapsedSec: number, camera: THREE.PerspectiveCamera, atmo: AtmosphereController) {
      oceanUniforms.uTime.value = elapsedSec;
      oceanUniforms.uSunColor.value.copy(atmo.sunColor);
      oceanUniforms.uSkyHorizon.value.copy(atmo.skyHorizon);
      oceanUniforms.uSkyZenith.value.copy(atmo.skyZenith);
      oceanUniforms.uNightFactor.value = atmo.nightFactor;
      oceanUniforms.uOvercastFactor.value = atmo.overcastFactor;
      oceanUniforms.uCausticsWeight.value = 1.0 - THREE.MathUtils.smoothstep(camera.position.y, 14.0, 25.0);

      // Day/Night LED shader isolation: ZERO daytime shader cost on Phoenix Island towers!
      const wantLed = atmo.nightFactor > 0.05;
      if (wantLed !== activeLedMode) {
        activeLedMode = wantLed;
        const targetMat = wantLed ? ledShaderMat : ledDayWhiteMat;
        for (const item of ledSwapMeshes) {
          if (Array.isArray(item.mesh.material)) {
            item.mesh.material[item.slotIdx] = targetMat;
          } else {
            item.mesh.material = targetMat;
          }
        }
      }
      if (wantLed) {
        ledShaderMat.uniforms.uTime.value = elapsedSec;
        ledShaderMat.uniforms.uNightFactor.value = atmo.nightFactor;
      }

      for (const bm of bridgeLedMats) {
        bm.emissive.setRGB(0.12, 0.84, 1.0);
        bm.emissiveIntensity = wantLed ? 2.8 * atmo.nightFactor : 0.0;
      }
      for (const lm of lowriseGlassMats) {
        lm.emissive.setRGB(1.0, 0.74, 0.40);
        lm.emissiveIntensity = wantLed ? 1.8 * atmo.nightFactor : 0.0;
      }
      for (const u of skylineUniforms) {
        u.uNightFactor.value = atmo.nightFactor;
      }
    },
    dispose() {
      for (const d of disposables) d.dispose();
    },
  };
}
