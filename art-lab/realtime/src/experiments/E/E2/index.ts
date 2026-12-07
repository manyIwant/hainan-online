import * as THREE from "three";
import { RGBELoader } from "three/examples/jsm/loaders/RGBELoader.js";
import { LightProbeGenerator } from "three/examples/jsm/lights/LightProbeGenerator.js";
import { sunDirectionFromAngles } from "../../../core/standardLight";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";
import {
  buildCompositeScene,
  createStaticAoTexture,
  enhanceStandardMaterial,
  normalizeConditionE,
  type LightingConditionE,
} from "../sharedScene";

interface HdriConditionSpec {
  url: string;
  rotationYRad: number;
  backgroundIntensity: number;
  envIntensity: number;
  probeTargetDcLum: number;
  hasDirectSun: boolean;
  sunElevationDeg: number;
  sunAzimuthDeg: number;
  sunColorLinear: [number, number, number];
  sunIntensity: number;
  fogColorSrgb: string;
  fogDensity: number;
  waterSkyHorizon: string;
  waterSkyZenith: string;
  aoBoost: number;
}

/**
 * 4 Poly Haven CC0 1k HDRI presets:
 * - noon: V1 read-only tropical_sunny.hdr (1.45 MB)
 * - dusk: V1 read-only phoenix_sunset.hdr (1.19 MB, real sun ~2.1 deg above horizon)
 * - overcast: Poly Haven overcast_soil_puresky (1.20 MB, diffuse low-contrast overcast)
 * - post_rain: Poly Haven kloofendal_48d_partly_cloudy_puresky (1.44 MB, crisp partly-cloudy sky after shower)
 *
 * HDRI backgroundRotation.y aligns each real-photo HDRI sun peak with our matched DirectionalLight azimuth.
 * LightProbe SH DC term is normalized per HDRI to compensate for differing source EV calibration while
 * strictly preserving renderer AgX tone mapping (exposure=0.90) with zero LUTs.
 */
const E2_HDRI_SPECS: Record<LightingConditionE, HdriConditionSpec> = {
  noon: {
    url: "/assets/textures/hdri/tropical_sunny.hdr",
    rotationYRad: -0.95,
    backgroundIntensity: 0.72,
    envIntensity: 0.55,
    probeTargetDcLum: 0.42,
    hasDirectSun: true,
    sunElevationDeg: 70.0,
    sunAzimuthDeg: 120.0,
    sunColorLinear: [1.0, 0.96, 0.90],
    sunIntensity: 3.6,
    fogColorSrgb: "#b6d2e4",
    fogDensity: 0.00075,
    waterSkyHorizon: "#9bc4de",
    waterSkyZenith: "#1e59ab",
    aoBoost: 0.72,
  },
  dusk: {
    url: "/assets/textures/hdri/phoenix_sunset.hdr",
    rotationYRad: 1.85,
    backgroundIntensity: 0.85,
    envIntensity: 0.48,
    probeTargetDcLum: 0.24,
    hasDirectSun: true,
    sunElevationDeg: 3.0,
    sunAzimuthDeg: 295.0,
    sunColorLinear: [1.0, 0.45, 0.16],
    sunIntensity: 3.3,
    fogColorSrgb: "#c98b68",
    fogDensity: 0.00125,
    waterSkyHorizon: "#df8652",
    waterSkyZenith: "#22386c",
    aoBoost: 0.82,
  },
  overcast: {
    url: "/art-lab/experiments/E/E2/hdri/overcast_puresky_1k.hdr",
    rotationYRad: 0.4,
    backgroundIntensity: 0.78,
    envIntensity: 0.62,
    probeTargetDcLum: 0.78,
    hasDirectSun: false,
    sunElevationDeg: 55.0,
    sunAzimuthDeg: 180.0,
    sunColorLinear: [0.95, 0.97, 1.0],
    sunIntensity: 0.0,
    fogColorSrgb: "#aeb6be",
    fogDensity: 0.00145,
    waterSkyHorizon: "#a2abb4",
    waterSkyZenith: "#79838e",
    aoBoost: 1.15,
  },
  post_rain: {
    url: "/art-lab/experiments/E/E2/hdri/post_rain_puresky_1k.hdr",
    rotationYRad: 1.15,
    backgroundIntensity: 0.58,
    envIntensity: 0.48,
    probeTargetDcLum: 0.38,
    hasDirectSun: true,
    sunElevationDeg: 35.0,
    sunAzimuthDeg: 250.0,
    sunColorLinear: [1.0, 0.92, 0.82],
    sunIntensity: 3.5,
    fogColorSrgb: "#9ec4dd",
    fogDensity: 0.00045,
    waterSkyHorizon: "#96bfd9",
    waterSkyZenith: "#1c4d96",
    aoBoost: 0.75,
  },
};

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

  // Baked Static AO Maps for hero Qilou buildings, arcade floor & road curb gutters (core F2 mechanism)
  const wallAoTex = createStaticAoTexture("wall");
  const arcadeAoTex = createStaticAoTexture("arcade_floor");
  const roadAoTex = createStaticAoTexture("road_curb");

  (comp.sidewalkMesh.material as THREE.MeshStandardMaterial).aoMap = arcadeAoTex;
  (comp.sidewalkMesh.material as THREE.MeshStandardMaterial).aoMapIntensity = 0.85;
  (comp.roadMesh.material as THREE.MeshStandardMaterial).aoMap = roadAoTex;
  (comp.roadMesh.material as THREE.MeshStandardMaterial).aoMapIntensity = 0.75;
  for (const hm of comp.heroStaticMaterials) {
    if (hm !== comp.sidewalkMesh.material && hm !== comp.roadMesh.material) {
      hm.aoMap = wallAoTex;
      hm.aoMapIntensity = 0.72;
    }
  }

  // Wetness shader (analytic arcade shelter + HDRI IBL puddle reflections — no planar RT pass in E2)
  comp.wetnessUniforms.uUseShelterMap.value = 0.0;
  comp.wetnessUniforms.uPlanarStrength.value = 0.0;
  for (const w of comp.wettableMaterials) {
    enhanceStandardMaterial(w.material, {
      cacheTag: "E2_HDRI_IBL_WET",
      wettable: true,
      porousDarken: w.porousDarken,
      puddleCapable: w.puddleCapable,
      wetRoughness: w.wetRoughness,
      wetnessUniforms: comp.wetnessUniforms,
      enableHeightFog: false,
    });
  }

  // Matched directional sun (single 2048 shadow map tightly fitted to street/palms/beach focus)
  const sun = new THREE.DirectionalLight(0xffffff, 3.6);
  sun.name = "E2_MatchedSun";
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.00035;
  sun.shadow.normalBias = 0.008;
  scene.add(sun, sun.target);

  const shadowFocusBounds = new THREE.Box3(
    new THREE.Vector3(-24, -1, -24),
    new THREE.Vector3(20, 17, 22)
  );

  // Real Spherical Harmonics LightProbe (updated from each loaded HDRI cubemap)
  const lightProbe = new THREE.LightProbe();
  lightProbe.name = "E2_HdriLightProbe";
  scene.add(lightProbe);

  // Cache loaded HDRIs + PMREMs + SH probes so switching conditions is instant
  const rgbeLoader = new RGBELoader();
  rgbeLoader.setDataType(THREE.HalfFloatType);
  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();

  interface CachedHdri {
    hdrTex: THREE.DataTexture;
    envRT: THREE.WebGLRenderTarget;
    sh: THREE.SphericalHarmonics3;
    dcLum: number;
  }
  const cache = new Map<LightingConditionE, CachedHdri>();

  async function loadHdriBundle(cond: LightingConditionE): Promise<CachedHdri> {
    const existing = cache.get(cond);
    if (existing) return existing;

    const spec = E2_HDRI_SPECS[cond];
    const hdrTex = await rgbeLoader.loadAsync(spec.url);
    hdrTex.mapping = THREE.EquirectangularReflectionMapping;
    hdrTex.needsUpdate = true;

    const envRT = pmrem.fromEquirectangular(hdrTex);

    // Project equirectangular HDRI to a 64x64 HalfFloat CubeRenderTarget and extract SH via LightProbeGenerator
    const cubeRT = new THREE.WebGLCubeRenderTarget(64, {
      type: THREE.HalfFloatType,
      generateMipmaps: false,
    });
    cubeRT.fromEquirectangularTexture(renderer, hdrTex);
    const generatedProbe = await LightProbeGenerator.fromCubeRenderTarget(renderer, cubeRT);
    const sh = generatedProbe.sh.clone();
    cubeRT.dispose();

    // Measure DC (band 0) luminance to normalize uncalibrated HDRI sun spikes (e.g., 60k lum in post_rain HDRI)
    const c0 = sh.coefficients[0];
    const dcLum = Math.max(0.01, 0.2126 * c0.x + 0.7152 * c0.y + 0.0722 * c0.z);

    // Clamp extreme higher-order directional SH energy when source HDRI has unclipped sun disc
    // (since direct sun is provided cleanly by the matched DirectionalLight with real shadows)
    if (dcLum > 1.8) {
      const clampScale = 1.8 / dcLum;
      for (let i = 0; i < 9; i++) {
        sh.coefficients[i].multiplyScalar(clampScale);
      }
    }
    const normDc = Math.max(0.01, 0.2126 * sh.coefficients[0].x + 0.7152 * sh.coefficients[0].y + 0.0722 * sh.coefficients[0].z);

    const bundle: CachedHdri = { hdrTex, envRT, sh, dcLum: normDc };
    cache.set(cond, bundle);
    return bundle;
  }

  async function setLight(rawLight: LightPresetName): Promise<void> {
    const cond = normalizeConditionE(rawLight);
    const spec = E2_HDRI_SPECS[cond];
    const bundle = await loadHdriBundle(cond);

    // 1. Apply photographic HDRI sky & PMREM environment
    scene.background = bundle.hdrTex;
    scene.backgroundIntensity = spec.backgroundIntensity;
    scene.backgroundRotation.set(0, spec.rotationYRad, 0);
    scene.environment = bundle.envRT.texture;
    scene.environmentIntensity = spec.envIntensity;
    scene.environmentRotation.set(0, spec.rotationYRad, 0);

    // 2. Apply SH LightProbe calibrated to target diffuse bounce
    lightProbe.sh.copy(bundle.sh);
    lightProbe.intensity = spec.probeTargetDcLum / Math.max(0.05, bundle.dcLum);

    // 3. Matched directional sun
    const sunDir = sunDirectionFromAngles(spec.sunElevationDeg, spec.sunAzimuthDeg);
    const sunColor = new THREE.Color().setRGB(
      spec.sunColorLinear[0],
      spec.sunColorLinear[1],
      spec.sunColorLinear[2],
      THREE.LinearSRGBColorSpace
    );
    sun.color.copy(sunColor);
    sun.intensity = spec.hasDirectSun ? spec.sunIntensity : 0.0;
    sun.castShadow = spec.hasDirectSun;
    if (spec.hasDirectSun) {
      fitSingleShadowCamera(sun, sunDir, shadowFocusBounds);
    }

    // 4. Static baked AO weighting (prominent in overcast when direct sun = 0)
    (comp.sidewalkMesh.material as THREE.MeshStandardMaterial).aoMapIntensity = 0.82 * spec.aoBoost;
    (comp.roadMesh.material as THREE.MeshStandardMaterial).aoMapIntensity = 0.70 * spec.aoBoost;
    for (const hm of comp.heroStaticMaterials) {
      if (hm !== comp.sidewalkMesh.material && hm !== comp.roadMesh.material) {
        hm.aoMapIntensity = 0.68 * spec.aoBoost;
      }
    }

    // 5. FogExp2 matched to HDRI horizon
    scene.fog = new THREE.FogExp2(spec.fogColorSrgb, spec.fogDensity);

    // 6. Post-rain wetness & HDRI puddle specular reflections
    const isRain = cond === "post_rain";
    comp.wetnessUniforms.uWetness.value = isRain ? 1.0 : 0.0;
    comp.wetnessUniforms.uPuddleBoost.value = isRain ? 0.02 : 0.0;

    // 7. Update tropical sea water uniforms
    const wu = comp.waterUniforms;
    wu.uSunDir.value.copy(sunDir);
    wu.uSunColor.value.copy(sunColor);
    wu.uOvercast.value = cond === "overcast" ? 1.0 : 0.0;
    wu.uSkyHorizon.value.set(spec.waterSkyHorizon);
    wu.uSkyZenith.value.set(spec.waterSkyZenith);
    wu.uFogColor.value.set(spec.fogColorSrgb);
    wu.uFogDensity.value = spec.fogDensity;
  }

  await setLight(ctx.light);

  return {
    setLight,
    update(_dtSec: number, elapsedSec: number) {
      comp.waterUniforms.uTime.value = elapsedSec;
    },
    dispose() {
      scene.background = null;
      scene.environment = null;
      scene.fog = null;
      scene.remove(sun, sun.target, lightProbe);
      sun.dispose();
      pmrem.dispose();
      for (const b of cache.values()) {
        b.hdrTex.dispose();
        b.envRT.dispose();
      }
      cache.clear();
      wallAoTex.dispose();
      arcadeAoTex.dispose();
      roadAoTex.dispose();
      comp.dispose();
    },
  };
}
