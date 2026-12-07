import * as THREE from "three";
import { sunDirectionFromAngles } from "../../../core/standardLight";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";
import {
  buildCompositeScene,
  createStaticAoTexture,
  enhanceStandardMaterial,
  normalizeConditionE,
  type LightingConditionE,
} from "../sharedScene";

export interface TimeOfDayKeyframe {
  label: string;
  hasDirectSun: boolean;
  sunElevationDeg: number;
  sunAzimuthDeg: number;
  sunColorSrgb: string;
  sunIntensity: number;
  zenithColorSrgb: string;
  midSkyColorSrgb: string;
  horizonColorSrgb: string;
  groundColorSrgb: string;
  sunHaloColorSrgb: string;
  sunHaloPower: number;
  sunHaloStrength: number;
  cloudCoverage: number;
  cloudSharpness: number;
  cloudScale: number;
  cloudLitColorSrgb: string;
  cloudShadowColorSrgb: string;
  cloudDensity: number;
  fogColorSrgb: string;
  fogDensity: number;
  hemiSkyColorSrgb: string;
  hemiGroundColorSrgb: string;
  hemiIntensity: number;
  envIntensity: number;
}

/**
 * Artist-authored Time-of-Day Keyframe Table (F3 Directed Photorealism).
 * Drives analytical gradient sky + procedural tropical cumulus dome + keyframe fog + hemisphere bounce.
 * Strictly zero external HDRI files and zero post-processing LUTs (uses default renderer AgX @ 0.90).
 */
export const E3_KEYFRAME_TABLE: Record<LightingConditionE, TimeOfDayKeyframe> = {
  noon: {
    label: "11:00 Tropical Trade-Wind Noon",
    hasDirectSun: true,
    sunElevationDeg: 70.0,
    sunAzimuthDeg: 120.0,
    sunColorSrgb: "#fff6e6",
    sunIntensity: 3.9,
    zenithColorSrgb: "#1552a8",
    midSkyColorSrgb: "#4c95d9",
    horizonColorSrgb: "#c4dfef",
    groundColorSrgb: "#565a58",
    sunHaloColorSrgb: "#fff8e8",
    sunHaloPower: 36.0,
    sunHaloStrength: 0.45,
    cloudCoverage: 0.56,
    cloudSharpness: 0.22,
    cloudScale: 1.35,
    cloudLitColorSrgb: "#ffffff",
    cloudShadowColorSrgb: "#86a2be",
    cloudDensity: 0.92,
    fogColorSrgb: "#bdd8e8",
    fogDensity: 0.00068,
    hemiSkyColorSrgb: "#8ec0ee",
    hemiGroundColorSrgb: "#706658",
    hemiIntensity: 0.55,
    envIntensity: 0.72,
  },
  dusk: {
    label: "18:30 Sanya Bay Golden Sunset (3°)",
    hasDirectSun: true,
    sunElevationDeg: 3.0,
    sunAzimuthDeg: 295.0,
    sunColorSrgb: "#ff7e38",
    sunIntensity: 2.85,
    zenithColorSrgb: "#142759",
    midSkyColorSrgb: "#485d94",
    horizonColorSrgb: "#f09052",
    groundColorSrgb: "#3a322d",
    sunHaloColorSrgb: "#ffaa52",
    sunHaloPower: 14.0,
    sunHaloStrength: 1.25,
    cloudCoverage: 0.62,
    cloudSharpness: 0.22,
    cloudScale: 1.25,
    cloudLitColorSrgb: "#ffad64",
    cloudShadowColorSrgb: "#3a456e",
    cloudDensity: 0.94,
    fogColorSrgb: "#d4916a",
    fogDensity: 0.00115,
    hemiSkyColorSrgb: "#5579b8", // crisp cool blue sky fill into dusk shadow side
    hemiGroundColorSrgb: "#4d382b",
    hemiIntensity: 0.62,
    envIntensity: 0.68,
  },
  overcast: {
    label: "Tropical Monsoon Overcast Stratus",
    hasDirectSun: false,
    sunElevationDeg: 55.0,
    sunAzimuthDeg: 180.0,
    sunColorSrgb: "#eef2f6",
    sunIntensity: 0.0,
    zenithColorSrgb: "#94a0ad",
    midSkyColorSrgb: "#adb7c2",
    horizonColorSrgb: "#c4ccd4",
    groundColorSrgb: "#4e5256",
    sunHaloColorSrgb: "#d2dae0",
    sunHaloPower: 4.0,
    sunHaloStrength: 0.04,
    cloudCoverage: 0.88,
    cloudSharpness: 0.42,
    cloudScale: 1.15,
    cloudLitColorSrgb: "#d0d7de",
    cloudShadowColorSrgb: "#76818c",
    cloudDensity: 0.96,
    fogColorSrgb: "#b2bcc6",
    fogDensity: 0.00140,
    hemiSkyColorSrgb: "#c4ced8",
    hemiGroundColorSrgb: "#4f5256",
    hemiIntensity: 0.72,
    envIntensity: 0.85,
  },
  post_rain: {
    label: "Post-Rain Clearing Cumulus Break",
    hasDirectSun: true,
    sunElevationDeg: 35.0,
    sunAzimuthDeg: 250.0,
    sunColorSrgb: "#ffecd0",
    sunIntensity: 3.9,
    zenithColorSrgb: "#144594",
    midSkyColorSrgb: "#4284c9",
    horizonColorSrgb: "#b2d3e8",
    groundColorSrgb: "#454c50",
    sunHaloColorSrgb: "#fff1d4",
    sunHaloPower: 28.0,
    sunHaloStrength: 0.55,
    cloudCoverage: 0.66,
    cloudSharpness: 0.18,
    cloudScale: 1.45,
    cloudLitColorSrgb: "#f8fbff",
    cloudShadowColorSrgb: "#556a86",
    cloudDensity: 0.96,
    fogColorSrgb: "#a2c6de",
    fogDensity: 0.00038,
    hemiSkyColorSrgb: "#80b4e2",
    hemiGroundColorSrgb: "#4d5256",
    hemiIntensity: 0.52,
    envIntensity: 0.78,
  },
};

interface CloudSkyUniforms {
  uTime: { value: number };
  uNoiseTex: { value: THREE.DataTexture };
  uSunDir: { value: THREE.Vector3 };
  uZenith: { value: THREE.Color };
  uMidSky: { value: THREE.Color };
  uHorizon: { value: THREE.Color };
  uGround: { value: THREE.Color };
  uSunHaloColor: { value: THREE.Color };
  uSunHaloPower: { value: number };
  uSunHaloStrength: { value: number };
  uCloudCoverage: { value: number };
  uCloudSharpness: { value: number };
  uCloudScale: { value: number };
  uCloudLit: { value: THREE.Color };
  uCloudShadow: { value: THREE.Color };
  uCloudDensity: { value: number };
}

/**
 * Generate a 256x256 seamless periodic multi-octave FBM noise DataTexture on CPU once (~0.25 MB VRAM).
 * Allows the procedural cumulus sky shader to run in just 3 bilinear texture fetches (< 2 ms GPU).
 */
function createSeamlessCloudNoiseTexture(): THREE.DataTexture {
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
      // R: smooth low-mid FBM for cumulus puffs; G: higher-frequency wispy detail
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

function createProceduralCloudSkyMaterial(noiseTex: THREE.DataTexture, toneMapped: boolean): {
  material: THREE.ShaderMaterial;
  uniforms: CloudSkyUniforms;
} {
  const uniforms: CloudSkyUniforms = {
    uTime: { value: 0 },
    uNoiseTex: { value: noiseTex },
    uSunDir: { value: new THREE.Vector3(0.3, 0.9, 0.2).normalize() },
    uZenith: { value: new THREE.Color("#1552a8") },
    uMidSky: { value: new THREE.Color("#4c95d9") },
    uHorizon: { value: new THREE.Color("#c4dfef") },
    uGround: { value: new THREE.Color("#565a58") },
    uSunHaloColor: { value: new THREE.Color("#fff8e8") },
    uSunHaloPower: { value: 36.0 },
    uSunHaloStrength: { value: 0.45 },
    uCloudCoverage: { value: 0.45 },
    uCloudSharpness: { value: 0.24 },
    uCloudScale: { value: 1.55 },
    uCloudLit: { value: new THREE.Color("#ffffff") },
    uCloudShadow: { value: new THREE.Color("#8ba6bf") },
    uCloudDensity: { value: 0.85 },
  };

  const material = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    toneMapped,
    uniforms: uniforms as unknown as Record<string, THREE.IUniform>,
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

        // 1. 3-stop analytical vertical gradient (horizon -> mid -> zenith)
        float h = clamp(d.y, 0.0, 1.0);
        vec3 lowerGrad = mix(uHorizon, uMidSky, smoothstep(0.0, 0.32, h));
        vec3 skyCol = mix(lowerGrad, uZenith, smoothstep(0.22, 0.88, h));

        // 2. Solar Mie halo glow
        float sunCos = max(dot(d, sDir), 0.0);
        float halo = pow(sunCos, uSunHaloPower) * uSunHaloStrength;
        float horizonGlow = pow(1.0 - h, 4.5) * pow(max(dot(normalize(vec3(d.x, 0.0, d.z)), normalize(vec3(sDir.x, 0.0, sDir.z))), 0.0), 3.0) * uSunHaloStrength * 0.45;
        skyCol += uSunHaloColor * (halo + horizonGlow);

        // 3. Hardware-filtered Procedural Cumulus Cloud Dome (3 texture lookups total -> < 2 ms GPU)
        if (d.y > 0.012) {
          float shellY = d.y + 0.16;
          vec2 cloudUv = (d.xz / shellY) * (uCloudScale * 0.16) + vec2(uTime * 0.0025, -uTime * 0.0012);
          vec2 n0 = texture2D(uNoiseTex, cloudUv).rg;
          float nDetail = texture2D(uNoiseTex, cloudUv * 2.15 + vec2(0.37, 0.19)).g;
          float rawCloud = n0.r * 0.68 + n0.g * 0.18 + nDetail * 0.14;

          float thresh = 1.0 - uCloudCoverage;
          float cloudMask = smoothstep(thresh, thresh + uCloudSharpness, rawCloud) * uCloudDensity;

          // Directional sun self-shadow sample toward sun azimuth
          vec2 sunStep = normalize(sDir.xz + vec2(0.0001)) * 0.028;
          float litSample = texture2D(uNoiseTex, cloudUv + sunStep).r;
          float selfShadow = clamp(0.55 + (rawCloud - litSample) * 3.2, 0.0, 1.0);
          float silverLining = pow(sunCos, 6.0) * 0.45;
          vec3 cloudCol = mix(uCloudShadow, uCloudLit, clamp(selfShadow + silverLining, 0.0, 1.0));
          cloudCol += uSunHaloColor * pow(sunCos, 10.0) * 0.28 * (1.0 - cloudMask * 0.5);

          float horizonFade = smoothstep(0.015, 0.16, d.y);
          skyCol = mix(skyCol, cloudCol, cloudMask * horizonFade);
        }

        // Ground hemisphere below horizon
        float below = smoothstep(0.0, -0.18, d.y);
        vec3 col = mix(skyCol, uGround, below);

        gl_FragColor = vec4(col, 1.0);
        ${toneMapped ? "#include <tonemapping_fragment>\n        #include <colorspace_fragment>" : ""}
      }
    `,
  });

  return { material, uniforms };
}

function fitSingleShadowCamera(sun: THREE.DirectionalLight, sunDir: THREE.Vector3, bounds: THREE.Box3) {
  const center = bounds.getCenter(new THREE.Vector3());
  const size = bounds.getSize(new THREE.Vector3());
  const radius = Math.max(8.0, size.length() * 0.5);
  const dist = radius * 2.6;

  sun.target.position.copy(center);
  sun.position.copy(center).addScaledVector(sunDir, dist);
  sun.updateMatrixWorld();
  sun.target.updateMatrixWorld();

  const cam = sun.shadow.camera;
  cam.up.set(0, 1, 0);
  if (Math.abs(sunDir.y) > 0.99) cam.up.set(0, 0, 1);
  cam.position.copy(sun.position);
  cam.lookAt(sun.target.position);
  cam.updateMatrixWorld(true);

  const inv = cam.matrixWorldInverse;
  const corners = [
    new THREE.Vector3(bounds.min.x, bounds.min.y, bounds.min.z),
    new THREE.Vector3(bounds.min.x, bounds.min.y, bounds.max.z),
    new THREE.Vector3(bounds.min.x, bounds.max.y, bounds.min.z),
    new THREE.Vector3(bounds.min.x, bounds.max.y, bounds.max.z),
    new THREE.Vector3(bounds.max.x, bounds.min.y, bounds.min.z),
    new THREE.Vector3(bounds.max.x, bounds.min.y, bounds.max.z),
    new THREE.Vector3(bounds.max.x, bounds.max.y, bounds.min.z),
    new THREE.Vector3(bounds.max.x, bounds.max.y, bounds.max.z),
  ];

  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity, minZ = Infinity, maxZ = -Infinity;
  for (const c of corners) {
    c.applyMatrix4(inv);
    if (c.x < minX) minX = c.x;
    if (c.x > maxX) maxX = c.x;
    if (c.y < minY) minY = c.y;
    if (c.y > maxY) maxY = c.y;
    if (c.z < minZ) minZ = c.z;
    if (c.z > maxZ) maxZ = c.z;
  }
  const pad = 2.0;
  cam.left = minX - pad;
  cam.right = maxX + pad;
  cam.bottom = minY - pad;
  cam.top = maxY + pad;
  cam.near = Math.max(0.5, -maxZ - pad * 3);
  cam.far = Math.max(cam.near + 5, -minZ + pad * 3);
  cam.updateProjectionMatrix();
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer } = ctx;

  const comp = buildCompositeScene();
  scene.add(comp.root);

  // Subtle contact AO so overcast condition grounds pillars, curbs & spheres with zero direct sun
  const arcadeAoTex = createStaticAoTexture("arcade_floor");
  const roadAoTex = createStaticAoTexture("road_curb");
  const wallAoTex = createStaticAoTexture("wall");
  (comp.sidewalkMesh.material as THREE.MeshStandardMaterial).aoMap = arcadeAoTex;
  (comp.roadMesh.material as THREE.MeshStandardMaterial).aoMap = roadAoTex;
  for (const hm of comp.heroStaticMaterials) {
    if (hm !== comp.sidewalkMesh.material && hm !== comp.roadMesh.material) {
      hm.aoMap = wallAoTex;
    }
  }

  // Wetness + analytic shelter + procedural cloud IBL reflections (no planar RT, no HDRI files)
  comp.wetnessUniforms.uUseShelterMap.value = 0.0;
  comp.wetnessUniforms.uPlanarStrength.value = 0.0;
  for (const w of comp.wettableMaterials) {
    enhanceStandardMaterial(w.material, {
      cacheTag: "E3_KEYFRAME_CLOUD_WET",
      wettable: true,
      porousDarken: w.porousDarken,
      puddleCapable: w.puddleCapable,
      wetRoughness: w.wetRoughness,
      wetnessUniforms: comp.wetnessUniforms,
      enableHeightFog: false,
    });
  }

  // Analytical Gradient + Procedural Cumulus Sky Dome (radius 900 well inside far=2000 & centered on camera)
  const cloudNoiseTex = createSeamlessCloudNoiseTexture();
  const skyGeo = new THREE.SphereGeometry(900, 32, 20);
  const { material: skyMat, uniforms: skyUniforms } = createProceduralCloudSkyMaterial(cloudNoiseTex, true);
  const skyMesh = new THREE.Mesh(skyGeo, skyMat);
  skyMesh.name = "E3_ProceduralCumulusSkyDome";
  skyMesh.frustumCulled = false;
  skyMesh.renderOrder = 999; // draw after opaque geometry so Early-Z skips occluded sky pixels
  scene.add(skyMesh);

  const envScene = new THREE.Scene();
  const envGeo = new THREE.SphereGeometry(40, 32, 20);
  const { material: envMat, uniforms: envUniforms } = createProceduralCloudSkyMaterial(cloudNoiseTex, false);
  const envMesh = new THREE.Mesh(envGeo, envMat);
  envScene.add(envMesh);

  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  let activeEnvRT: THREE.WebGLRenderTarget | null = null;

  // Sun directional light + Keyframe-driven HemisphereLight
  const sun = new THREE.DirectionalLight(0xffffff, 3.8);
  sun.name = "E3_KeyframeSun";
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.00035;
  sun.shadow.normalBias = 0.008;
  scene.add(sun, sun.target);

  const shadowFocusBounds = new THREE.Box3(
    new THREE.Vector3(-24, -1, -24),
    new THREE.Vector3(20, 17, 22)
  );

  const hemi = new THREE.HemisphereLight(0x8ec0ee, 0x60584d, 0.55);
  hemi.name = "E3_KeyframeHemiFill";
  scene.add(hemi);

  function applyKeyframeToSkyUniforms(u: CloudSkyUniforms, kf: TimeOfDayKeyframe, sunDir: THREE.Vector3) {
    u.uSunDir.value.copy(sunDir);
    u.uZenith.value.set(kf.zenithColorSrgb);
    u.uMidSky.value.set(kf.midSkyColorSrgb);
    u.uHorizon.value.set(kf.horizonColorSrgb);
    u.uGround.value.set(kf.groundColorSrgb);
    u.uSunHaloColor.value.set(kf.sunHaloColorSrgb);
    u.uSunHaloPower.value = kf.sunHaloPower;
    u.uSunHaloStrength.value = kf.sunHaloStrength;
    u.uCloudCoverage.value = kf.cloudCoverage;
    u.uCloudSharpness.value = kf.cloudSharpness;
    u.uCloudScale.value = kf.cloudScale;
    u.uCloudLit.value.set(kf.cloudLitColorSrgb);
    u.uCloudShadow.value.set(kf.cloudShadowColorSrgb);
    u.uCloudDensity.value = kf.cloudDensity;
  }

  async function setLight(rawLight: LightPresetName): Promise<void> {
    const cond = normalizeConditionE(rawLight);
    const kf = E3_KEYFRAME_TABLE[cond];
    const sunDir = sunDirectionFromAngles(kf.sunElevationDeg, kf.sunAzimuthDeg);

    // 1. Update analytical sky + cumulus uniforms & bake fresh PMREM from procedural cloud dome
    applyKeyframeToSkyUniforms(skyUniforms, kf, sunDir);
    applyKeyframeToSkyUniforms(envUniforms, kf, sunDir);

    if (activeEnvRT) {
      if (scene.environment === activeEnvRT.texture) scene.environment = null;
      activeEnvRT.dispose();
    }
    activeEnvRT = pmrem.fromScene(envScene, 0.04);
    scene.environment = activeEnvRT.texture;
    scene.environmentIntensity = kf.envIntensity;

    // 2. Keyframe sun & hemisphere fill
    sun.color.set(kf.sunColorSrgb);
    sun.intensity = kf.hasDirectSun ? kf.sunIntensity : 0.0;
    sun.castShadow = kf.hasDirectSun;
    if (kf.hasDirectSun) {
      fitSingleShadowCamera(sun, sunDir, shadowFocusBounds);
    }

    hemi.color.set(kf.hemiSkyColorSrgb);
    hemi.groundColor.set(kf.hemiGroundColorSrgb);
    hemi.intensity = kf.hemiIntensity;

    // 3. Contact AO strength (strongest in overcast)
    const aoScale = cond === "overcast" ? 1.05 : 0.55;
    (comp.sidewalkMesh.material as THREE.MeshStandardMaterial).aoMapIntensity = 0.72 * aoScale;
    (comp.roadMesh.material as THREE.MeshStandardMaterial).aoMapIntensity = 0.62 * aoScale;
    for (const hm of comp.heroStaticMaterials) {
      if (hm !== comp.sidewalkMesh.material && hm !== comp.roadMesh.material) {
        hm.aoMapIntensity = 0.58 * aoScale;
      }
    }

    // 4. Keyframe fog
    scene.fog = new THREE.FogExp2(kf.fogColorSrgb, kf.fogDensity);

    // 5. Post-rain wetness & puddles reflecting procedural cumulus dome
    const isRain = cond === "post_rain";
    comp.wetnessUniforms.uWetness.value = isRain ? 1.0 : 0.0;
    comp.wetnessUniforms.uPuddleBoost.value = isRain ? 0.02 : 0.0;

    // 6. Sea water uniforms
    const wu = comp.waterUniforms;
    wu.uSunDir.value.copy(sunDir);
    wu.uSunColor.value.set(kf.sunColorSrgb);
    wu.uOvercast.value = cond === "overcast" ? 1.0 : 0.0;
    wu.uSkyHorizon.value.set(kf.horizonColorSrgb);
    wu.uSkyZenith.value.set(kf.zenithColorSrgb);
    wu.uFogColor.value.set(kf.fogColorSrgb);
    wu.uFogDensity.value = kf.fogDensity;
  }

  await setLight(ctx.light);

  return {
    setLight,
    update(_dtSec: number, elapsedSec: number) {
      comp.waterUniforms.uTime.value = elapsedSec;
      skyUniforms.uTime.value = elapsedSec;
      skyMesh.position.copy(ctx.camera.position);
    },
    dispose() {
      scene.remove(skyMesh, sun, sun.target, hemi);
      if (activeEnvRT) {
        if (scene.environment === activeEnvRT.texture) scene.environment = null;
        activeEnvRT.dispose();
        activeEnvRT = null;
      }
      scene.fog = null;
      skyGeo.dispose();
      skyMat.dispose();
      envGeo.dispose();
      envMat.dispose();
      cloudNoiseTex.dispose();
      sun.dispose();
      hemi.dispose();
      pmrem.dispose();
      arcadeAoTex.dispose();
      roadAoTex.dispose();
      wallAoTex.dispose();
      comp.dispose();
    },
  };
}
