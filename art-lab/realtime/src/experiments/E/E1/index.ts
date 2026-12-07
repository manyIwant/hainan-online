import * as THREE from "three";
import { Sky } from "three/examples/jsm/objects/Sky.js";
import { CSM } from "three/examples/jsm/csm/CSM.js";
import lightingStandardData from "../../../../../cameras/lighting_standard.json";
import { sunDirectionFromAngles } from "../../../core/standardLight";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";
import {
  buildCompositeScene,
  createStaticAoTexture,
  enhanceStandardMaterial,
  normalizeConditionE,
  type LightingConditionE,
} from "../sharedScene";

interface StandardCondCfg {
  sun_elevation_deg: number;
  sun_azimuth_deg: number;
  has_direct_sun: boolean;
  sun_color_linear: [number, number, number];
  three: {
    sky_mode?: string;
    sky_turbidity?: number;
    sky_rayleigh?: number;
    sky_mie_coefficient?: number;
    sky_mie_directional_g?: number;
    cie_zenith_linear?: [number, number, number];
    cie_ground_linear?: [number, number, number];
    sky_strength?: number;
    sun_intensity: number;
    env_intensity: number;
    fog_color_srgb: string;
    fog_density: number;
    ground_env_color_linear?: [number, number, number];
  };
}

const LIGHTING_STD = (lightingStandardData as unknown as { conditions: Record<LightingConditionE, StandardCondCfg> }).conditions;

// Save original Three.js shader chunks before CSM mutates them, so dispose() cleanly restores for E2/E3
const ORIG_LIGHTS_FRAGMENT_BEGIN = THREE.ShaderChunk.lights_fragment_begin;
const ORIG_LIGHTS_PARS_BEGIN = THREE.ShaderChunk.lights_pars_begin;

function makeCieOvercastMaterial(
  zenithLinear: [number, number, number],
  groundLinear: [number, number, number],
  strength: number,
  toneMapped: boolean
): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    toneMapped,
    uniforms: {
      uZenith: { value: new THREE.Vector3(...zenithLinear) },
      uGround: { value: new THREE.Vector3(...groundLinear) },
      uStrength: { value: strength },
    },
    vertexShader: /* glsl */ `
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uZenith;
      uniform vec3 uGround;
      uniform float uStrength;
      varying vec3 vDir;
      void main() {
        vec3 d = normalize(vDir);
        float sinAlpha = clamp(d.y, 0.0, 1.0);
        float cieFactor = (1.0 + 2.0 * sinAlpha) / 3.0;
        vec3 skyCol = uZenith * cieFactor;
        float dn = clamp(-d.y * 4.0, 0.0, 1.0);
        vec3 col = mix(skyCol, uGround, dn) * uStrength;
        gl_FragColor = vec4(col, 1.0);
        ${toneMapped ? "#include <tonemapping_fragment>\n        #include <colorspace_fragment>" : ""}
      }
    `,
  });
}

/**
 * Render a top-down orthographic Rain Shelter Heightmap (256x256 covering 64x64m)
 * encoding the highest roof / Qilou overhang slab world-Y in R channel (normalized by maxY=24m).
 * Inspired by nanning_learnings.md §2.3 RainShelter concept, implemented independently in WebGL2.
 */
function renderRainShelterHeightmap(
  renderer: THREE.WebGLRenderer,
  shelterCasters: THREE.Object3D[],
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

  // Clone lightweight proxy meshes using world matrices of all shelter-casting slabs/roofs
  for (const obj of shelterCasters) {
    if (obj instanceof THREE.Mesh) {
      obj.updateWorldMatrix(true, false);
      const clone = new THREE.Mesh(obj.geometry, heightMat);
      clone.matrixAutoUpdate = false;
      clone.matrix.copy(obj.matrixWorld);
      shelterScene.add(clone);
    }
  }

  const orthoCam = new THREE.OrthographicCamera(-32, 32, 32, -32, 0.5, 60);
  orthoCam.position.set(0, 30, 0);
  orthoCam.up.set(0, 0, -1); // +X -> +U, -Z -> +V (North up)
  orthoCam.lookAt(0, 0, 0);
  orthoCam.updateMatrixWorld(true);

  const rt = new THREE.WebGLRenderTarget(256, 256, {
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    format: THREE.RGBAFormat,
    type: THREE.UnsignedByteType,
    depthBuffer: true,
    generateMipmaps: false,
  });

  const prevTarget = renderer.getRenderTarget();
  const prevClearColor = renderer.getClearColor(new THREE.Color());
  const prevClearAlpha = renderer.getClearAlpha();
  const prevShadow = renderer.shadowMap.enabled;

  renderer.shadowMap.enabled = false;
  renderer.setRenderTarget(rt);
  renderer.setClearColor(0x000000, 1);
  renderer.clear(true, true, false);
  renderer.render(shelterScene, orthoCam);

  renderer.setRenderTarget(prevTarget);
  renderer.setClearColor(prevClearColor, prevClearAlpha);
  renderer.shadowMap.enabled = prevShadow;

  heightMat.dispose();
  return rt;
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, camera, renderer } = ctx;

  // Build shared composite stand-in scene
  const comp = buildCompositeScene();
  scene.add(comp.root);
  comp.root.updateMatrixWorld(true);

  // Attach subtle baked contact AO to arcade floor & road curb edges for overcast grounding
  const arcadeAoTex = createStaticAoTexture("arcade_floor");
  const roadAoTex = createStaticAoTexture("road_curb");
  const wallAoTex = createStaticAoTexture("wall");
  comp.sidewalkMesh.material = comp.sidewalkMesh.material as THREE.MeshStandardMaterial;
  (comp.sidewalkMesh.material as THREE.MeshStandardMaterial).aoMap = arcadeAoTex;
  (comp.sidewalkMesh.material as THREE.MeshStandardMaterial).aoMapIntensity = 0.55;
  (comp.roadMesh.material as THREE.MeshStandardMaterial).aoMap = roadAoTex;
  (comp.roadMesh.material as THREE.MeshStandardMaterial).aoMapIntensity = 0.45;
  for (const hm of comp.heroStaticMaterials) {
    if (hm !== comp.sidewalkMesh.material && hm !== comp.roadMesh.material) {
      hm.aoMap = wallAoTex;
      hm.aoMapIntensity = 0.40;
    }
  }

  // Render Top-Down Rain Shelter Heightmap (256x256 covering [-32..+32]x[-32..+32])
  const shelterRT = renderRainShelterHeightmap(renderer, comp.shelterCasters, 24.0);
  comp.wetnessUniforms.uShelterMap.value = shelterRT.texture;
  comp.wetnessUniforms.uShelterMin.value.set(-32, -32);
  comp.wetnessUniforms.uShelterSize.value.set(64, 64);
  comp.wetnessUniforms.uShelterMaxY.value = 24.0;
  comp.wetnessUniforms.uUseShelterMap.value = 1.0;

  // Height-adaptive Planar Puddle Reflection RenderTarget (half-res 800x450 linear HDR, active only in post_rain at low eye/drive altitude)
  const planarRT = new THREE.WebGLRenderTarget(800, 450, {
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    format: THREE.RGBAFormat,
    type: THREE.HalfFloatType,
    depthBuffer: true,
    generateMipmaps: false,
  });
  comp.wetnessUniforms.uPlanarTex.value = planarRT.texture;

  const reflCam = new THREE.PerspectiveCamera();

  // Initialize 3-cascade CSM (Cascaded Shadow Maps) for E1 physical lighting
  const initSunDir = sunDirectionFromAngles(70, 120);
  const csm = new CSM({
    maxFar: 175,
    cascades: 3,
    mode: "practical",
    parent: scene,
    shadowMapSize: 2048,
    lightDirection: initSunDir.clone().negate(),
    camera,
    lightIntensity: 3.8,
    shadowBias: -0.00022,
    lightMargin: 90,
  });
  csm.fade = true;
  for (const light of csm.lights) {
    light.shadow.normalBias = 0.015;
  }

  // Chain CSM + Wetness/RainShelter + HeightFog w/ Solar In-scattering on all PBR materials
  const wetMap = new Map(comp.wettableMaterials.map((w) => [w.material, w]));
  for (const mat of comp.allLitMaterials) {
    csm.setupMaterial(mat);
    const wInfo = wetMap.get(mat);
    enhanceStandardMaterial(mat, {
      cacheTag: "E1_CSM_HFOG_SHELTER",
      wettable: Boolean(wInfo),
      porousDarken: wInfo?.porousDarken ?? 0.68,
      puddleCapable: wInfo?.puddleCapable ?? false,
      wetRoughness: wInfo?.wetRoughness ?? 0.14,
      wetnessUniforms: comp.wetnessUniforms,
      heightFogUniforms: comp.heightFogUniforms,
      enableHeightFog: true,
    });
  }

  // Subtle hemisphere bounce light ONLY active in overcast/dusk if needed? No: rely on PMREM sky IBL cleanly!
  // Track current sky & envRT so we cleanly dispose on every light switch
  let activeSky: THREE.Object3D | null = null;
  let activeEnvRT: THREE.WebGLRenderTarget | null = null;
  let activeSkyDisposables: Array<{ dispose: () => void }> = [];
  let activeCondition: LightingConditionE = "noon";
  let lastCamFov = camera.fov;
  let lastCamNear = camera.near;
  let lastCamAspect = camera.aspect;

  function clearSkyAndEnv() {
    if (activeSky) {
      scene.remove(activeSky);
      activeSky = null;
    }
    if (activeEnvRT) {
      if (scene.environment === activeEnvRT.texture) scene.environment = null;
      activeEnvRT.dispose();
      activeEnvRT = null;
    }
    for (const d of activeSkyDisposables) d.dispose();
    activeSkyDisposables = [];
  }

  async function setLight(rawLight: LightPresetName): Promise<void> {
    const cond = normalizeConditionE(rawLight);
    activeCondition = cond;
    const cfg = LIGHTING_STD[cond];
    const th = cfg.three;
    const sunDir = sunDirectionFromAngles(cfg.sun_elevation_deg, cfg.sun_azimuth_deg);

    clearSkyAndEnv();

    // 1. Physical Sky (Three.js Sky Preetham or CIE Overcast) + Dynamic PMREM recomputation
    const pmrem = new THREE.PMREMGenerator(renderer);
    pmrem.compileEquirectangularShader();
    const envScene = new THREE.Scene();

    if (th.sky_mode === "cie_overcast" || !cfg.has_direct_sun) {
      const zenith = th.cie_zenith_linear ?? [0.78, 0.82, 0.86];
      const ground = th.cie_ground_linear ?? [0.15, 0.16, 0.17];
      const strength = th.sky_strength ?? 1.15;

      const skyGeo = new THREE.SphereGeometry(900, 32, 20);
      const skyMat = makeCieOvercastMaterial(zenith, ground, strength, true);
      const skyMesh = new THREE.Mesh(skyGeo, skyMat);
      skyMesh.name = `E1_CieSky_${cond}`;
      skyMesh.frustumCulled = false;
      scene.add(skyMesh);
      activeSky = skyMesh;
      activeSkyDisposables.push(skyGeo, skyMat);

      const envGeo = new THREE.SphereGeometry(40, 32, 20);
      const envMat = makeCieOvercastMaterial(zenith, ground, strength, false);
      envScene.add(new THREE.Mesh(envGeo, envMat));
      activeSkyDisposables.push(envGeo, envMat);
    } else {
      const sunPosSky = sunDir.clone().multiplyScalar(400000);
      const sky = new Sky();
      sky.name = `E1_PhysicalSky_${cond}`;
      sky.scale.setScalar(900);
      sky.frustumCulled = false;
      const u = sky.material.uniforms;
      u["turbidity"].value = th.sky_turbidity ?? 2.2;
      u["rayleigh"].value = th.sky_rayleigh ?? 1.1;
      u["mieCoefficient"].value = th.sky_mie_coefficient ?? 0.004;
      u["mieDirectionalG"].value = th.sky_mie_directional_g ?? 0.78;
      u["sunPosition"].value.copy(sunPosSky);
      scene.add(sky);
      activeSky = sky;
      activeSkyDisposables.push(sky.geometry, sky.material);

      const envSky = new Sky();
      envSky.scale.setScalar(50);
      const eu = envSky.material.uniforms;
      eu["turbidity"].value = th.sky_turbidity ?? 2.2;
      eu["rayleigh"].value = th.sky_rayleigh ?? 1.1;
      eu["mieCoefficient"].value = th.sky_mie_coefficient ?? 0.004;
      eu["mieDirectionalG"].value = th.sky_mie_directional_g ?? 0.78;
      eu["sunPosition"].value.copy(sunPosSky);
      envScene.add(envSky);
      activeSkyDisposables.push(envSky.geometry, envSky.material);

      const gRgb = th.ground_env_color_linear ?? [0.16, 0.17, 0.16];
      const groundHemiGeo = new THREE.SphereGeometry(20, 24, 12, 0, Math.PI * 2, Math.PI * 0.5, Math.PI * 0.5);
      const groundHemiMat = new THREE.MeshBasicMaterial({
        color: new THREE.Color().setRGB(gRgb[0], gRgb[1], gRgb[2], THREE.LinearSRGBColorSpace),
        side: THREE.BackSide,
      });
      envScene.add(new THREE.Mesh(groundHemiGeo, groundHemiMat));
      activeSkyDisposables.push(groundHemiGeo, groundHemiMat);
    }

    activeEnvRT = pmrem.fromScene(envScene, 0.04);
    pmrem.dispose();
    scene.environment = activeEnvRT.texture;
    scene.environmentIntensity = th.env_intensity;

    // 2. Update CSM directional cascades
    csm.lightDirection.copy(sunDir).negate().normalize();
    const sunColor = new THREE.Color().setRGB(
      cfg.sun_color_linear[0],
      cfg.sun_color_linear[1],
      cfg.sun_color_linear[2],
      THREE.LinearSRGBColorSpace
    );
    const hasSun = cfg.has_direct_sun && th.sun_intensity > 0;
    for (const light of csm.lights) {
      light.color.copy(sunColor);
      light.intensity = hasSun ? th.sun_intensity : 0.0;
      light.castShadow = hasSun;
    }
    csm.updateFrustums();
    csm.update();

    // Boost AO slightly in overcast so contact shadows ground every pillar, curb & sphere with zero sun
    const aoBoost = cond === "overcast" ? 1.0 : 0.50;
    (comp.sidewalkMesh.material as THREE.MeshStandardMaterial).aoMapIntensity = 0.65 * aoBoost;
    (comp.roadMesh.material as THREE.MeshStandardMaterial).aoMapIntensity = 0.55 * aoBoost;

    // 3. Physical Height Fog with Solar Mie In-Scattering (disable built-in scene.fog so no double fog)
    scene.fog = null;
    const hf = comp.heightFogUniforms;
    hf.uHeightFogEnabled.value = 1.0;
    hf.uSunDir.value.copy(sunDir);
    if (cond === "noon") {
      hf.uFogColor.value.set("#b9d4e6");
      hf.uSunInscatterColor.value.set("#fff5e2");
      hf.uFogDensity.value = 0.0014;
      hf.uFogHeightFalloff.value = 0.022;
      hf.uInscatterPower.value = 8.0;
      hf.uInscatterStrength.value = 0.28;
    } else if (cond === "dusk") {
      hf.uFogColor.value.set("#7c87a8"); // cool twilight blue-slate away from sun
      hf.uSunInscatterColor.value.set("#ff9a4a"); // strong warm golden Mie in-scattering toward setting sun
      hf.uFogDensity.value = 0.0024;
      hf.uFogHeightFalloff.value = 0.028;
      hf.uInscatterPower.value = 4.5;
      hf.uInscatterStrength.value = 0.82;
    } else if (cond === "overcast") {
      hf.uFogColor.value.set("#aeb8c2");
      hf.uSunInscatterColor.value.set("#c2cbd4");
      hf.uFogDensity.value = 0.0026;
      hf.uFogHeightFalloff.value = 0.015;
      hf.uInscatterPower.value = 2.0;
      hf.uInscatterStrength.value = 0.05;
    } else {
      // post_rain: crisp washed tropical air, low haze, clean cool-blue aerial perspective
      hf.uFogColor.value.set("#a2c9e2");
      hf.uSunInscatterColor.value.set("#ffe6c2");
      hf.uFogDensity.value = 0.00085;
      hf.uFogHeightFalloff.value = 0.026;
      hf.uInscatterPower.value = 7.0;
      hf.uInscatterStrength.value = 0.32;
    }

    // 4. Wetness + Rain Shelter + Planar Puddle Reflection
    const isRain = cond === "post_rain";
    comp.wetnessUniforms.uWetness.value = isRain ? 1.0 : 0.0;
    comp.wetnessUniforms.uPuddleBoost.value = 0.0;
    comp.wetnessUniforms.uPlanarStrength.value = isRain ? 0.88 : 0.0;

    // 5. Update tropical sea water shader uniforms
    const wu = comp.waterUniforms;
    wu.uSunDir.value.copy(sunDir);
    wu.uSunColor.value.copy(sunColor);
    wu.uOvercast.value = cond === "overcast" ? 1.0 : 0.0;
    wu.uFogColor.value.copy(hf.uFogColor.value);
    wu.uFogDensity.value = th.fog_density;
    if (cond === "noon") {
      wu.uSkyHorizon.value.set("#9ec6e0");
      wu.uSkyZenith.value.set("#1a52a8");
    } else if (cond === "dusk") {
      wu.uSkyHorizon.value.set("#eb8b4c");
      wu.uSkyZenith.value.set("#1d3368");
    } else if (cond === "overcast") {
      wu.uSkyHorizon.value.set("#9ea7b0");
      wu.uSkyZenith.value.set("#77808a");
    } else {
      wu.uSkyHorizon.value.set("#95c0de");
      wu.uSkyZenith.value.set("#164694");
    }
  }

  const _viewDir = new THREE.Vector3();
  const _reflTarget = new THREE.Vector3();
  const _viewportSize = new THREE.Vector2();

  function renderPlanarPuddleReflection() {
    if (activeCondition !== "post_rain") {
      comp.wetnessUniforms.uPlanarStrength.value = 0.0;
      return;
    }
    // Height-adaptive planar reflection fade (nanning_learnings.md §2.2):
    // Crisp reflections at eye (1.7m) & drive (1.3m), smoothly faded out above 16m for aerial!
    const heightFade = 1.0 - THREE.MathUtils.smoothstep(camera.position.y, 6.0, 18.0);
    comp.wetnessUniforms.uPlanarStrength.value = heightFade * 0.92;
    if (heightFade <= 0.01) return;

    const planeY = 0.04;
    camera.updateMatrixWorld();
    camera.getWorldDirection(_viewDir);

    reflCam.fov = camera.fov;
    reflCam.aspect = camera.aspect;
    reflCam.near = camera.near;
    reflCam.far = camera.far;
    reflCam.updateProjectionMatrix();

    reflCam.position.set(camera.position.x, 2 * planeY - camera.position.y, camera.position.z);
    _reflTarget.set(
      reflCam.position.x + _viewDir.x * 10,
      reflCam.position.y - _viewDir.y * 10,
      reflCam.position.z + _viewDir.z * 10
    );
    reflCam.up.set(0, 1, 0);
    reflCam.lookAt(_reflTarget);
    reflCam.updateMatrixWorld(true);

    // Temporarily hide road & sidewalk floor so reflection camera looks cleanly upward at Qilou, palms, spheres & sky
    const prevRoadVis = comp.roadMesh.visible;
    const prevSideVis = comp.sidewalkMesh.visible;
    const prevPlanarStrength = comp.wetnessUniforms.uPlanarStrength.value;
    comp.roadMesh.visible = false;
    comp.sidewalkMesh.visible = false;
    comp.wetnessUniforms.uPlanarStrength.value = 0.0;

    const prevTarget = renderer.getRenderTarget();
    const prevShadowAuto = renderer.shadowMap.autoUpdate;
    renderer.shadowMap.autoUpdate = false; // reuse current CSM shadow maps!
    renderer.setRenderTarget(planarRT);
    renderer.clear(true, true, false);
    renderer.render(scene, reflCam);
    renderer.setRenderTarget(prevTarget);
    renderer.shadowMap.autoUpdate = prevShadowAuto;

    comp.roadMesh.visible = prevRoadVis;
    comp.sidewalkMesh.visible = prevSideVis;
    comp.wetnessUniforms.uPlanarStrength.value = prevPlanarStrength;
  }

  await setLight(ctx.light);

  return {
    setLight,
    update(_dtSec: number, elapsedSec: number) {
      comp.waterUniforms.uTime.value = elapsedSec;
      if (activeSky) {
        activeSky.position.copy(camera.position);
      }
      renderer.getDrawingBufferSize(_viewportSize);
      comp.wetnessUniforms.uViewportSize.value.copy(_viewportSize);

      if (camera.fov !== lastCamFov || camera.near !== lastCamNear || camera.aspect !== lastCamAspect) {
        lastCamFov = camera.fov;
        lastCamNear = camera.near;
        lastCamAspect = camera.aspect;
        csm.updateFrustums();
      }
      csm.update();
      renderPlanarPuddleReflection();
    },
    dispose() {
      clearSkyAndEnv();
      csm.remove();
      csm.dispose();
      // Restore Three.js global ShaderChunks so other variants are untouched
      THREE.ShaderChunk.lights_fragment_begin = ORIG_LIGHTS_FRAGMENT_BEGIN;
      THREE.ShaderChunk.lights_pars_begin = ORIG_LIGHTS_PARS_BEGIN;
      shelterRT.dispose();
      planarRT.dispose();
      arcadeAoTex.dispose();
      roadAoTex.dispose();
      wallAoTex.dispose();
      comp.dispose();
    },
  };
}
