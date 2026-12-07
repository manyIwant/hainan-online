import * as THREE from "three";
import { CSM } from "three/examples/jsm/csm/CSM.js";
import { sunDirectionFromAngles } from "../core/standardLight";
import type { MasterMaterialLibrary } from "./materials";
import type { WeatherPreset } from "./types";

interface CloudKeyframe {
  zenith: THREE.Color;
  mid: THREE.Color;
  horizon: THREE.Color;
  ground: THREE.Color;
  sunHalo: THREE.Color;
  haloPower: number;
  haloStrength: number;
  cloudCov: number;
  cloudSharp: number;
  cloudScale: number;
  cloudLit: THREE.Color;
  cloudShadow: THREE.Color;
  cloudDensity: number;
  sunColor: THREE.Color;
  sunIntensity: number;
  envIntensity: number;
  hemiSky: THREE.Color;
  hemiGround: THREE.Color;
  hemiIntensity: number;
  fogColor: THREE.Color;
  fogInscatter: THREE.Color;
  fogDensity: number;
  inscatterStrength: number;
}

function kf(
  zenith: string,
  mid: string,
  horizon: string,
  ground: string,
  sunHalo: string,
  haloPower: number,
  haloStrength: number,
  cloudCov: number,
  cloudSharp: number,
  cloudScale: number,
  cloudLit: string,
  cloudShadow: string,
  cloudDensity: number,
  sunColor: string,
  sunIntensity: number,
  envIntensity: number,
  hemiSky: string,
  hemiGround: string,
  hemiIntensity: number,
  fogColor: string,
  fogInscatter: string,
  fogDensity: number,
  inscatterStrength: number
): CloudKeyframe {
  return {
    zenith: new THREE.Color(zenith),
    mid: new THREE.Color(mid),
    horizon: new THREE.Color(horizon),
    ground: new THREE.Color(ground),
    sunHalo: new THREE.Color(sunHalo),
    haloPower,
    haloStrength,
    cloudCov,
    cloudSharp,
    cloudScale,
    cloudLit: new THREE.Color(cloudLit),
    cloudShadow: new THREE.Color(cloudShadow),
    cloudDensity,
    sunColor: new THREE.Color(sunColor),
    sunIntensity,
    envIntensity,
    hemiSky: new THREE.Color(hemiSky),
    hemiGround: new THREE.Color(hemiGround),
    hemiIntensity,
    fogColor: new THREE.Color(fogColor),
    fogInscatter: new THREE.Color(fogInscatter),
    fogDensity,
    inscatterStrength,
  };
}

const KEYFRAMES = {
  night: kf(
    "#0b1a3d", "#183062", "#2c4a82", "#1e2a3c", "#8ab2ed", 10.0, 0.28,
    0.42, 0.28, 1.35, "#3e5c8e", "#192646", 0.58,
    "#b8d2fa", 1.05, 0.64, "#3f629c", "#32303c", 0.92,
    "#1c3258", "#3d6096", 0.00050, 0.24
  ),
  dawn: kf(
    "#1d3c78", "#5c7cb8", "#f0a068", "#3a3532", "#ffb878", 14.0, 0.95,
    0.52, 0.22, 1.32, "#ffd1a4", "#556892", 0.85,
    "#ff9f5e", 2.4, 0.65, "#789cd4", "#5a463a", 0.55,
    "#c99d88", "#ffae75", 0.00072, 0.65
  ),
  noon: kf(
    "#1656ad", "#4e97db", "#c2deee", "#525856", "#fff8e8", 38.0, 0.42,
    0.48, 0.22, 1.38, "#ffffff", "#8aa4be", 0.88,
    "#fff7eb", 3.85, 0.92, "#9ecdf2", "#8e7e68", 0.58,
    "#b8d4e8", "#fff5e2", 0.00046, 0.30
  ),
  post_rain: kf(
    "#144898", "#4286cc", "#b0d3e8", "#444c50", "#fff0d2", 28.0, 0.52,
    0.62, 0.18, 1.45, "#f9fcff", "#5c7391", 0.94,
    "#ffedd4", 3.85, 0.86, "#94c4ec", "#6c6860", 0.56,
    "#a4cbe2", "#ffe8c6", 0.00034, 0.34
  ),
  dusk: kf(
    "#14295c", "#4b649c", "#f29456", "#38302c", "#ffaa54", 14.0, 1.15,
    0.58, 0.22, 1.28, "#ffb36c", "#485582", 0.90,
    "#ff843d", 2.95, 0.70, "#6689c4", "#523d30", 0.58,
    "#8e95b5", "#ff9e52", 0.00080, 0.78
  ),
  overcast: kf(
    "#8d9aa6", "#a7b1bc", "#c0c8d0", "#4a4f54", "#d2dae0", 4.0, 0.03,
    0.90, 0.40, 1.15, "#cfd6dd", "#75808b", 0.96,
    "#eef2f6", 0.0, 0.96, "#bcc6d0", "#4d5256", 0.72,
    "#adb7c1", "#c0c9d2", 0.00105, 0.04
  ),
};

function createCloudNoiseTexture(): THREE.DataTexture {
  const N = 256;
  const data = new Uint8Array(N * N * 4);
  const hash = (ix: number, iy: number, period: number, seed: number) => {
    const x = ((ix % period) + period) % period;
    const y = ((iy % period) + period) % period;
    let h = (x * 374761393 + y * 668265263 + seed * 1442695041) | 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  };
  const vnoise = (x: number, y: number, period: number, seed: number) => {
    const fx = x * period;
    const fy = y * period;
    const ix = Math.floor(fx);
    const iy = Math.floor(fy);
    const tx = fx - ix;
    const ty = fy - iy;
    const ux = tx * tx * (3 - 2 * tx);
    const uy = ty * ty * (3 - 2 * ty);
    const a = hash(ix, iy, period, seed);
    const b = hash(ix + 1, iy, period, seed);
    const c = hash(ix, iy + 1, period, seed);
    const d = hash(ix + 1, iy + 1, period, seed);
    return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy;
  };
  for (let py = 0; py < N; py++) {
    const v = py / N;
    for (let px = 0; px < N; px++) {
      const u = px / N;
      const fbmLo =
        0.52 * vnoise(u, v, 4, 1) +
        0.28 * vnoise(u, v, 8, 2) +
        0.13 * vnoise(u, v, 16, 3) +
        0.07 * vnoise(u, v, 32, 4);
      const fbmHi =
        0.55 * vnoise(u, v, 12, 7) +
        0.30 * vnoise(u, v, 24, 8) +
        0.15 * vnoise(u, v, 48, 9);
      const idx = (py * N + px) * 4;
      data[idx] = Math.round(fbmLo * 255);
      data[idx + 1] = Math.round(fbmHi * 255);
      data[idx + 2] = Math.round(fbmLo * 255);
      data[idx + 3] = 255;
    }
  }
  const tex = new THREE.DataTexture(data, N, N, THREE.RGBAFormat);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

function createCumulusSkyMaterial(noiseTex: THREE.DataTexture, toneMapped: boolean) {
  const uniforms = {
    uTime: { value: 0 },
    uNoiseTex: { value: noiseTex },
    uSunDir: { value: new THREE.Vector3(0.3, 0.9, 0.2).normalize() },
    uZenith: { value: new THREE.Color("#1656ad") },
    uMidSky: { value: new THREE.Color("#4e97db") },
    uHorizon: { value: new THREE.Color("#c2deee") },
    uGround: { value: new THREE.Color("#525856") },
    uSunHaloColor: { value: new THREE.Color("#fff8e8") },
    uSunHaloPower: { value: 38.0 },
    uSunHaloStrength: { value: 0.42 },
    uCloudCoverage: { value: 0.48 },
    uCloudSharpness: { value: 0.22 },
    uCloudScale: { value: 1.38 },
    uCloudLit: { value: new THREE.Color("#ffffff") },
    uCloudShadow: { value: new THREE.Color("#8aa4be") },
    uCloudDensity: { value: 0.88 },
  };
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    toneMapped,
    uniforms,
    vertexShader: /* glsl */ `
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform sampler2D uNoiseTex;
      uniform vec3 uSunDir;
      uniform vec3 uZenith;
      uniform vec3 uMidSky;
      uniform vec3 uHorizon;
      uniform vec3 uGround;
      uniform vec3 uSunHaloColor;
      uniform float uSunHaloPower;
      uniform float uSunHaloStrength;
      uniform float uCloudCoverage;
      uniform float uCloudSharpness;
      uniform float uCloudScale;
      uniform vec3 uCloudLit;
      uniform vec3 uCloudShadow;
      uniform float uCloudDensity;
      varying vec3 vDir;
      void main() {
        vec3 d = normalize(vDir);
        vec3 sDir = normalize(uSunDir);
        float h = clamp(d.y, 0.0, 1.0);
        vec3 lowerGrad = mix(uHorizon, uMidSky, smoothstep(0.0, 0.30, h));
        vec3 skyCol = mix(lowerGrad, uZenith, smoothstep(0.20, 0.88, h));

        float sunCos = max(dot(d, sDir), 0.0);
        float halo = pow(sunCos, uSunHaloPower) * uSunHaloStrength;
        float hGlow = pow(1.0 - h, 4.2) * pow(max(dot(normalize(vec3(d.x, 0.0, d.z) + vec3(1e-4)), normalize(vec3(sDir.x, 0.0, sDir.z) + vec3(1e-4))), 0.0), 3.0) * uSunHaloStrength * 0.42;
        skyCol += uSunHaloColor * (halo + hGlow);

        ${toneMapped ? `
        if (d.y > 0.01) {
          float shellY = d.y + 0.16;
          vec2 cloudUv = (d.xz / shellY) * (uCloudScale * 0.16) + vec2(uTime * 0.0018, -uTime * 0.0009);
          vec2 n0 = texture2D(uNoiseTex, cloudUv).rg;
          float nDetail = texture2D(uNoiseTex, cloudUv * 2.15 + vec2(0.37, 0.19)).g;
          float rawCloud = n0.r * 0.68 + n0.g * 0.18 + nDetail * 0.14;
          float thresh = 1.0 - uCloudCoverage;
          float cloudMask = smoothstep(thresh, thresh + uCloudSharpness, rawCloud) * uCloudDensity;

          vec2 sunStep = normalize(sDir.xz + vec2(0.0001)) * 0.028;
          float litSample = texture2D(uNoiseTex, cloudUv + sunStep).r;
          float selfShadow = clamp(0.55 + (rawCloud - litSample) * 3.2, 0.0, 1.0);
          float silver = pow(sunCos, 6.0) * 0.42;
          vec3 cloudCol = mix(uCloudShadow, uCloudLit, clamp(selfShadow + silver, 0.0, 1.0));
          cloudCol += uSunHaloColor * pow(sunCos, 10.0) * 0.25 * (1.0 - cloudMask * 0.5);

          float horizonFade = smoothstep(0.01, 0.15, d.y);
          skyCol = mix(skyCol, cloudCol, cloudMask * horizonFade);
        }` : `
        if (d.y > 0.01) {
          vec3 cloudAvg = mix(uCloudShadow, uCloudLit, clamp(0.55 + 0.35 * sunCos, 0.0, 1.0));
          skyCol = mix(skyCol, cloudAvg, clamp(uCloudCoverage * uCloudDensity * 0.45, 0.0, 0.85) * smoothstep(0.01, 0.18, d.y));
        }`}
        float below = smoothstep(-0.02, -0.35, d.y);
        vec3 col = mix(skyCol, mix(uHorizon, uGround, 0.35), below);
        gl_FragColor = vec4(col, 1.0);
        ${toneMapped ? "#include <tonemapping_fragment>\n        #include <colorspace_fragment>" : ""}
      }
    `,
  });
  return { mat, uniforms };
}

export function renderRainShelterHeightmap(
  renderer: THREE.WebGLRenderer,
  shelterMeshes: THREE.Object3D[],
  minX: number,
  maxX: number,
  minZ: number,
  maxZ: number,
  maxY: number
): THREE.WebGLRenderTarget {
  const shelterScene = new THREE.Scene();
  const heightMat = new THREE.ShaderMaterial({
    uniforms: { uMaxY: { value: maxY } },
    side: THREE.DoubleSide,
    vertexShader: /* glsl */ `
      varying float vWorldY;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldY = wp.y;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uMaxY;
      varying float vWorldY;
      void main() {
        float normY = clamp(vWorldY / uMaxY, 0.0, 1.0);
        gl_FragColor = vec4(normY, normY, normY, 1.0);
      }
    `,
  });

  for (const obj of shelterMeshes) {
    if (obj instanceof THREE.Mesh) {
      obj.updateWorldMatrix(true, false);
      const clone = new THREE.Mesh(obj.geometry, heightMat);
      clone.matrixAutoUpdate = false;
      clone.matrix.copy(obj.matrixWorld);
      shelterScene.add(clone);
    }
  }

  const cx = 0.5 * (minX + maxX);
  const cz = 0.5 * (minZ + maxZ);
  const hx = 0.5 * (maxX - minX);
  const hz = 0.5 * (maxZ - minZ);
  const orthoCam = new THREE.OrthographicCamera(-hx, hx, hz, -hz, 0.5, 120);
  orthoCam.position.set(cx, 60, cz);
  orthoCam.up.set(0, 0, -1);
  orthoCam.lookAt(cx, 0, cz);
  orthoCam.updateMatrixWorld(true);

  const rt = new THREE.WebGLRenderTarget(512, 512, {
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    format: THREE.RGBAFormat,
    type: THREE.UnsignedByteType,
    depthBuffer: true,
    generateMipmaps: false,
  });

  const prevTarget = renderer.getRenderTarget();
  const prevClear = renderer.getClearColor(new THREE.Color());
  const prevAlpha = renderer.getClearAlpha();
  const prevShadow = renderer.shadowMap.enabled;

  renderer.shadowMap.enabled = false;
  renderer.setRenderTarget(rt);
  renderer.setClearColor(0x000000, 1);
  renderer.clear(true, true, false);
  renderer.render(shelterScene, orthoCam);

  renderer.setRenderTarget(prevTarget);
  renderer.setClearColor(prevClear, prevAlpha);
  renderer.shadowMap.enabled = prevShadow;

  heightMat.dispose();
  return rt;
}

export interface AtmosphereController {
  csm: CSM;
  sunDir: THREE.Vector3;
  sunColor: THREE.Color;
  skyHorizon: THREE.Color;
  skyZenith: THREE.Color;
  fogColor: THREE.Color;
  fogDensity: number;
  overcastFactor: number;
  nightFactor: number;
  rainFactor: number;
  currentWeather: WeatherPreset;
  currentHour: number;
  applyWeather: (preset: WeatherPreset) => void;
  setHour: (hour: number, opts?: { overcast?: boolean; rain?: boolean }) => void;
  update: (dtSec: number, elapsedSec: number, hiddenForPlanar: THREE.Object3D[]) => void;
  bakeRainShelter: (shelterCasters: THREE.Object3D[]) => void;
  setupMaterial: (mat: THREE.Material) => void;
  dispose: () => void;
}

function setupCsmChained(csm: CSM, mat: THREE.Material): void {
  if (mat.userData.__csmChained) return;
  mat.userData.__csmChained = true;
  const prevOnBefore = mat.onBeforeCompile;
  const prevKeyFn = mat.customProgramCacheKey;
  const prevKey = prevKeyFn ? prevKeyFn.call(mat) : "";
  csm.setupMaterial(mat);
  const csmOnBefore = mat.onBeforeCompile;
  mat.onBeforeCompile = (shader, renderer) => {
    if (csmOnBefore) csmOnBefore.call(mat, shader, renderer);
    if (prevOnBefore) prevOnBefore.call(mat, shader, renderer);
  };
  mat.customProgramCacheKey = () => `${prevKey}_CSM`;
}

function lerpKeyframes(a: CloudKeyframe, b: CloudKeyframe, t: number): CloudKeyframe {
  const cl = (ca: THREE.Color, cb: THREE.Color) => ca.clone().lerp(cb, t);
  const ln = (va: number, vb: number) => THREE.MathUtils.lerp(va, vb, t);
  return {
    zenith: cl(a.zenith, b.zenith),
    mid: cl(a.mid, b.mid),
    horizon: cl(a.horizon, b.horizon),
    ground: cl(a.ground, b.ground),
    sunHalo: cl(a.sunHalo, b.sunHalo),
    haloPower: ln(a.haloPower, b.haloPower),
    haloStrength: ln(a.haloStrength, b.haloStrength),
    cloudCov: ln(a.cloudCov, b.cloudCov),
    cloudSharp: ln(a.cloudSharp, b.cloudSharp),
    cloudScale: ln(a.cloudScale, b.cloudScale),
    cloudLit: cl(a.cloudLit, b.cloudLit),
    cloudShadow: cl(a.cloudShadow, b.cloudShadow),
    cloudDensity: ln(a.cloudDensity, b.cloudDensity),
    sunColor: cl(a.sunColor, b.sunColor),
    sunIntensity: ln(a.sunIntensity, b.sunIntensity),
    envIntensity: ln(a.envIntensity, b.envIntensity),
    hemiSky: cl(a.hemiSky, b.hemiSky),
    hemiGround: cl(a.hemiGround, b.hemiGround),
    hemiIntensity: ln(a.hemiIntensity, b.hemiIntensity),
    fogColor: cl(a.fogColor, b.fogColor),
    fogInscatter: cl(a.fogInscatter, b.fogInscatter),
    fogDensity: ln(a.fogDensity, b.fogDensity),
    inscatterStrength: ln(a.inscatterStrength, b.inscatterStrength),
  };
}

export function createAtmosphereSystem(
  scene: THREE.Scene,
  camera: THREE.PerspectiveCamera,
  renderer: THREE.WebGLRenderer,
  mats: MasterMaterialLibrary
): AtmosphereController {
  // Restore standard Three shader chunks cleanly when disposed
  const origBegin = THREE.ShaderChunk.lights_fragment_begin;
  const origPars = THREE.ShaderChunk.lights_pars_begin;

  const csm = new CSM({
    maxFar: 220,
    cascades: 3,
    mode: "practical",
    parent: scene,
    shadowMapSize: 1536,
    lightDirection: sunDirectionFromAngles(70, 120).negate(),
    camera,
    lightIntensity: 3.85,
    shadowBias: -0.00025,
    lightMargin: 85,
  });
  csm.fade = true;
  for (const l of csm.lights) {
    l.shadow.normalBias = 0.018;
  }
  for (const m of mats.allLitMaterials) {
    setupCsmChained(csm, m);
  }

  const hemi = new THREE.HemisphereLight(0x92c4ee, 0x6d6558, 0.42);
  scene.add(hemi);

  const noiseTex = createCloudNoiseTexture();
  const skyGeo = new THREE.SphereGeometry(2800, 32, 20);
  const { mat: skyMat, uniforms: skyU } = createCumulusSkyMaterial(noiseTex, true);
  const skyMesh = new THREE.Mesh(skyGeo, skyMat);
  skyMesh.frustumCulled = false;
  skyMesh.renderOrder = 999;
  scene.add(skyMesh);

  const envScene = new THREE.Scene();
  const envGeo = new THREE.SphereGeometry(40, 24, 16);
  const { mat: envMat, uniforms: envU } = createCumulusSkyMaterial(noiseTex, false);
  envScene.add(new THREE.Mesh(envGeo, envMat));

  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  const pmremCache = new Map<string, THREE.WebGLRenderTarget>();
  let activePmremKey = "";

  // Height-adaptive half-res planar puddle RT (only rendered in post_rain when camera.y < 18m)
  const planarRT = new THREE.WebGLRenderTarget(800, 450, {
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    format: THREE.RGBAFormat,
    type: THREE.HalfFloatType,
    depthBuffer: true,
    generateMipmaps: false,
  });
  mats.wetnessUniforms.uPlanarTex.value = planarRT.texture;
  const reflCam = new THREE.PerspectiveCamera();

  const planarDummyTex = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1, THREE.RGBAFormat);
  planarDummyTex.needsUpdate = true;

  let shelterRT: THREE.WebGLRenderTarget | null = null;

  const ctrl: AtmosphereController = {
    csm,
    sunDir: sunDirectionFromAngles(70, 120),
    sunColor: new THREE.Color("#fff7eb"),
    skyHorizon: new THREE.Color("#c2deee"),
    skyZenith: new THREE.Color("#1656ad"),
    fogColor: new THREE.Color("#b8d4e8"),
    fogDensity: 0.00046,
    overcastFactor: 0.0,
    nightFactor: 0.0,
    rainFactor: 0.0,
    currentWeather: "noon",
    currentHour: 11.5,

    setupMaterial(mat: THREE.Material) {
      setupCsmChained(csm, mat);
    },

    bakeRainShelter(shelterCasters: THREE.Object3D[]) {
      if (shelterRT) shelterRT.dispose();
      shelterRT = renderRainShelterHeightmap(renderer, shelterCasters, -90, 330, -520, -180, 28.0);
      mats.wetnessUniforms.uShelterMap.value = shelterRT.texture;
      mats.wetnessUniforms.uShelterMin.value.set(-90, -520);
      mats.wetnessUniforms.uShelterSize.value.set(420, 340);
      mats.wetnessUniforms.uShelterMaxY.value = 28.0;
      mats.wetnessUniforms.uUseShelterMap.value = 1.0;
    },

    setHour(hour: number, opts = {}) {
      const h = ((hour % 24) + 24) % 24;
      ctrl.currentHour = h;
      const isOvercast = Boolean(opts.overcast);
      const isRain = Boolean(opts.rain);
      ctrl.overcastFactor = isOvercast ? 1.0 : 0.0;
      ctrl.rainFactor = isRain ? 1.0 : 0.0;

      // Compute smooth Sanya solar arc (sunrise ~6.2, solar noon ~12.3 @ 72deg, sunset ~18.6 @ 295deg)
      let elevDeg = 70.0;
      let azDeg = 120.0;
      if (h >= 6.0 && h <= 18.8) {
        const dayT = (h - 6.0) / 12.8;
        elevDeg = Math.max(1.5, Math.sin(dayT * Math.PI) * 73.0);
        azDeg = 85.0 + dayT * 212.0; // E (85°) -> S (180°) -> WNW (297°)
      } else {
        // Moonlight gentle oblique angle at night
        elevDeg = 32.0;
        azDeg = 225.0;
      }
      ctrl.sunDir.copy(sunDirectionFromAngles(elevDeg, azDeg));

      // Interpolate atmospheric keyframe
      let frame: CloudKeyframe;
      if (isOvercast) {
        frame = KEYFRAMES.overcast;
      } else if (isRain) {
        frame = KEYFRAMES.post_rain;
      } else if (h < 5.6 || h >= 19.4) {
        frame = KEYFRAMES.night;
      } else if (h < 7.2) {
        frame = lerpKeyframes(KEYFRAMES.night, KEYFRAMES.dawn, (h - 5.6) / 1.6);
      } else if (h < 10.0) {
        frame = lerpKeyframes(KEYFRAMES.dawn, KEYFRAMES.noon, (h - 7.2) / 2.8);
      } else if (h < 16.4) {
        frame = KEYFRAMES.noon;
      } else if (h < 18.5) {
        frame = lerpKeyframes(KEYFRAMES.noon, KEYFRAMES.dusk, (h - 16.4) / 2.1);
      } else {
        frame = lerpKeyframes(KEYFRAMES.dusk, KEYFRAMES.night, (h - 18.5) / 0.9);
      }

      // Smooth nightFactor for signs, storefronts, apartments, streetlamps, Phoenix LEDs
      if (isOvercast) {
        ctrl.nightFactor = 0.08;
      } else if (h >= 19.0 || h <= 5.5) {
        ctrl.nightFactor = 1.0;
      } else if (h > 17.6 && h < 19.0) {
        ctrl.nightFactor = THREE.MathUtils.smoothstep(h, 17.6, 19.0);
      } else if (h > 5.5 && h < 6.8) {
        ctrl.nightFactor = 1.0 - THREE.MathUtils.smoothstep(h, 5.5, 6.8);
      } else {
        ctrl.nightFactor = 0.0;
      }

      const applyToU = (u: typeof skyU) => {
        u.uSunDir.value.copy(ctrl.sunDir);
        u.uZenith.value.copy(frame.zenith);
        u.uMidSky.value.copy(frame.mid);
        u.uHorizon.value.copy(frame.horizon);
        u.uGround.value.copy(frame.ground);
        u.uSunHaloColor.value.copy(frame.sunHalo);
        u.uSunHaloPower.value = frame.haloPower;
        u.uSunHaloStrength.value = frame.haloStrength;
        u.uCloudCoverage.value = frame.cloudCov;
        u.uCloudSharpness.value = frame.cloudSharp;
        u.uCloudScale.value = frame.cloudScale;
        u.uCloudLit.value.copy(frame.cloudLit);
        u.uCloudShadow.value.copy(frame.cloudShadow);
        u.uCloudDensity.value = frame.cloudDensity;
      };
      applyToU(skyU);
      applyToU(envU);

      // O(1) cached PMREM lookup across 5 canonical sky buckets (zero synchronous re-bake stalls on weather/time switches)
      const pmremKey = isOvercast
        ? "overcast"
        : isRain
          ? "post_rain"
          : h < 5.8 || h >= 19.2
            ? "night"
            : h < 8.2 || h >= 16.8
              ? "dusk"
              : "noon";
      if (pmremKey !== activePmremKey) {
        activePmremKey = pmremKey;
        let cachedRT = pmremCache.get(pmremKey);
        if (!cachedRT) {
          cachedRT = pmrem.fromScene(envScene, 0.04);
          pmremCache.set(pmremKey, cachedRT);
        }
        scene.environment = cachedRT.texture;
      }
      scene.environmentIntensity = frame.envIntensity;

      // Update CSM (keep castShadow=true constant so Three.js never recompiles scene shaders when intensity hits 0 in overcast!)
      csm.lightDirection.copy(ctrl.sunDir).negate().normalize();
      for (const l of csm.lights) {
        l.color.copy(frame.sunColor);
        l.intensity = frame.sunIntensity;
        l.castShadow = true;
      }

      hemi.color.copy(frame.hemiSky);
      hemi.groundColor.copy(frame.hemiGround);
      hemi.intensity = frame.hemiIntensity;

      // Update HeightFog
      scene.fog = null;
      const hf = mats.heightFogUniforms;
      hf.uSunDir.value.copy(ctrl.sunDir);
      hf.uFogColor.value.copy(frame.fogColor);
      hf.uSunInscatterColor.value.copy(frame.fogInscatter);
      hf.uFogDensity.value = frame.fogDensity;
      hf.uInscatterStrength.value = frame.inscatterStrength;

      // Update wetness & emissives
      mats.wetnessUniforms.uWetness.value = ctrl.rainFactor;
      mats.setNightFactor(ctrl.nightFactor);

      ctrl.sunColor.copy(frame.sunColor);
      ctrl.skyHorizon.copy(frame.horizon);
      ctrl.skyZenith.copy(frame.zenith);
      ctrl.fogColor.copy(frame.fogColor);
      ctrl.fogDensity = frame.fogDensity;
    },

    applyWeather(preset: WeatherPreset) {
      ctrl.currentWeather = preset;
      if (preset === "noon") ctrl.setHour(11.5);
      else if (preset === "dusk") ctrl.setHour(18.35);
      else if (preset === "overcast") ctrl.setHour(13.5, { overcast: true });
      else if (preset === "post_rain") ctrl.setHour(15.5, { rain: true });
      else ctrl.setHour(21.0);
    },

    update(_dtSec: number, elapsedSec: number, hiddenForPlanar: THREE.Object3D[]) {
      skyU.uTime.value = elapsedSec;
      skyMesh.position.copy(camera.position);
      csm.update();

      // Height-adaptive planar puddle reflection (only in post_rain & y < 18m)
      if (ctrl.rainFactor > 0.05) {
        const fade = 1.0 - THREE.MathUtils.smoothstep(camera.position.y, 6.0, 18.0);
        mats.wetnessUniforms.uPlanarStrength.value = fade * 0.90;
        if (fade > 0.02) {
          const planeY = 2.02; // street grade Y
          camera.updateMatrixWorld();
          const dir = new THREE.Vector3();
          camera.getWorldDirection(dir);
          reflCam.fov = camera.fov;
          reflCam.aspect = camera.aspect;
          reflCam.near = camera.near;
          reflCam.far = camera.far;
          reflCam.updateProjectionMatrix();
          reflCam.position.set(camera.position.x, 2 * planeY - camera.position.y, camera.position.z);
          reflCam.up.set(0, 1, 0);
          reflCam.lookAt(
            reflCam.position.x + dir.x * 10,
            reflCam.position.y - dir.y * 10,
            reflCam.position.z + dir.z * 10
          );
          reflCam.updateMatrixWorld(true);

          const prevVis = hiddenForPlanar.map((o) => o.visible);
          hiddenForPlanar.forEach((o) => { o.visible = false; });
          const prevStr = mats.wetnessUniforms.uPlanarStrength.value;
          mats.wetnessUniforms.uPlanarStrength.value = 0.0;
          mats.wetnessUniforms.uPlanarTex.value = planarDummyTex;

          const prevTgt = renderer.getRenderTarget();
          const prevAuto = renderer.shadowMap.autoUpdate;
          renderer.shadowMap.autoUpdate = false;
          renderer.setRenderTarget(planarRT);
          renderer.clear(true, true, false);
          renderer.render(scene, reflCam);
          renderer.setRenderTarget(prevTgt);
          renderer.shadowMap.autoUpdate = prevAuto;

          hiddenForPlanar.forEach((o, i) => { o.visible = prevVis[i]; });
          mats.wetnessUniforms.uPlanarTex.value = planarRT.texture;
          mats.wetnessUniforms.uPlanarStrength.value = prevStr;
        }
      } else {
        mats.wetnessUniforms.uPlanarStrength.value = 0.0;
      }
    },

    dispose() {
      csm.remove();
      csm.dispose();
      THREE.ShaderChunk.lights_fragment_begin = origBegin;
      THREE.ShaderChunk.lights_pars_begin = origPars;
      scene.remove(skyMesh, hemi);
      skyGeo.dispose();
      skyMat.dispose();
      envGeo.dispose();
      envMat.dispose();
      noiseTex.dispose();
      pmrem.dispose();
      planarRT.dispose();
      planarDummyTex.dispose();
      if (shelterRT) shelterRT.dispose();
      for (const rt of pmremCache.values()) rt.dispose();
      pmremCache.clear();
    },
  };

  return ctrl;
}
