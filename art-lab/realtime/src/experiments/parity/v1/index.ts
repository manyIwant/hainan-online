import * as THREE from "three";
import { createCalibrationSpheres, createHumanProxy } from "../../../core/calibration";
import { applyStandardLight, type StandardLightHandle } from "../../../core/standardLight";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";

const STANDARD_LIGHTS = new Set(["noon_std", "dusk_std", "overcast_std", "post_rain_std"]);

interface ParityLightPreset {
  sunDir: [number, number, number];
  sunColor: [number, number, number];
  sunIntensity: number;
  skyTop: [number, number, number];
  skyHorizon: [number, number, number];
  skyGround: [number, number, number];
  skyStrength: number;
}

const LIGHT_PRESETS: Record<string, ParityLightPreset> = {
  noon: {
    sunDir: [-0.45, 0.78, 0.43],
    sunColor: [1.0, 0.96, 0.89],
    sunIntensity: 3.4,
    skyTop: [0.12, 0.34, 0.78],
    skyHorizon: [0.58, 0.74, 0.88],
    skyGround: [0.2, 0.19, 0.17],
    skyStrength: 0.65,
  },
  golden: {
    sunDir: [-0.82, 0.24, 0.52],
    sunColor: [1.0, 0.68, 0.38],
    sunIntensity: 3.6,
    skyTop: [0.1, 0.2, 0.48],
    skyHorizon: [0.85, 0.52, 0.3],
    skyGround: [0.14, 0.11, 0.09],
    skyStrength: 0.5,
  },
  overcast: {
    sunDir: [-0.3, 0.88, 0.36],
    sunColor: [0.94, 0.96, 1.0],
    sunIntensity: 1.2,
    skyTop: [0.36, 0.42, 0.49],
    skyHorizon: [0.54, 0.58, 0.62],
    skyGround: [0.18, 0.18, 0.18],
    skyStrength: 0.85,
  },
};

function makeSkyMaterial(preset: ParityLightPreset, toneMapped: boolean): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    toneMapped,
    uniforms: {
      uTop: { value: new THREE.Vector3(...preset.skyTop) },
      uHorizon: { value: new THREE.Vector3(...preset.skyHorizon) },
      uGround: { value: new THREE.Vector3(...preset.skyGround) },
      uStrength: { value: preset.skyStrength },
    },
    vertexShader: `
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform vec3 uTop;
      uniform vec3 uHorizon;
      uniform vec3 uGround;
      uniform float uStrength;
      varying vec3 vDir;
      void main() {
        vec3 d = normalize(vDir);
        vec3 sky = mix(uHorizon, uTop, pow(clamp(d.y, 0.0, 1.0), 0.55));
        float dn = clamp(-d.y * 4.0, 0.0, 1.0);
        vec3 col = mix(sky, uGround, dn) * uStrength;
        gl_FragColor = vec4(col, 1.0);
        ${toneMapped ? "#include <tonemapping_fragment>\n        #include <colorspace_fragment>" : ""}
      }
    `,
  });
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer } = ctx;

  // 20m x 20m neutral ground plane at y = 0
  const groundMat = new THREE.MeshStandardMaterial({
    name: "Mat_NeutralGround",
    color: new THREE.Color().setRGB(0.36, 0.36, 0.36, THREE.LinearSRGBColorSpace),
    roughness: 0.9,
    metalness: 0.0,
  });
  const groundGeo = new THREE.PlaneGeometry(20, 20);
  groundGeo.rotateX(-Math.PI / 2);
  const ground = new THREE.Mesh(groundGeo, groundMat);
  ground.name = "NeutralGround_20x20";
  ground.receiveShadow = true;
  scene.add(ground);

  // 4 calibration spheres + 1.75m human proxy matching exp_parity.py
  const spheres = createCalibrationSpheres({ sphereRadius: 0.35, sphereSpacing: 1.05, sphereCenterY: 0.35 });
  scene.add(spheres);

  const human = createHumanProxy();
  human.position.set(2.6, 0, 0);
  scene.add(human);

  // Physical directional sun light
  const sun = new THREE.DirectionalLight(0xffffff, 3.4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.near = 1;
  sun.shadow.camera.far = 45;
  sun.shadow.camera.left = -10;
  sun.shadow.camera.right = 10;
  sun.shadow.camera.top = 10;
  sun.shadow.camera.bottom = -10;
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.02;
  scene.add(sun, sun.target);

  // Sky dome + PMREM IBL
  const skyDomeMat = makeSkyMaterial(LIGHT_PRESETS.noon, true);
  const skyDome = new THREE.Mesh(new THREE.SphereGeometry(1200, 32, 20), skyDomeMat);
  skyDome.name = "ParitySkyDome";
  scene.add(skyDome);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  const envDomeMat = makeSkyMaterial(LIGHT_PRESETS.noon, false);
  const envDome = new THREE.Mesh(new THREE.SphereGeometry(50, 32, 20), envDomeMat);
  envScene.add(envDome);
  let envRT: THREE.WebGLRenderTarget | null = null;
  let stdHandle: StandardLightHandle | null = null;
  let activeLightName = "";

  const sceneBounds = new THREE.Box3(new THREE.Vector3(-10, 0, -10), new THREE.Vector3(10, 2.5, 10));

  function applyLight(lightName: LightPresetName) {
    if (lightName === activeLightName) return;
    activeLightName = lightName;

    if (STANDARD_LIGHTS.has(lightName)) {
      sun.visible = false;
      sun.intensity = 0;
      sun.castShadow = false;
      skyDome.visible = false;
      if (envRT) {
        envRT.dispose();
        envRT = null;
      }
      stdHandle = applyStandardLight(scene, renderer, lightName, sceneBounds);
      return;
    }

    if (stdHandle) {
      stdHandle.dispose();
      stdHandle = null;
    }
    sun.visible = true;
    sun.castShadow = true;
    skyDome.visible = true;
    scene.fog = null;

    const p = LIGHT_PRESETS[lightName] ?? LIGHT_PRESETS.noon;
    const dir = new THREE.Vector3(...p.sunDir).normalize();
    sun.position.copy(dir).multiplyScalar(20);
    sun.target.position.set(0, 0, 0);
    sun.target.updateMatrixWorld();
    sun.color.setRGB(p.sunColor[0], p.sunColor[1], p.sunColor[2], THREE.LinearSRGBColorSpace);
    sun.intensity = p.sunIntensity;

    for (const m of [skyDomeMat, envDomeMat]) {
      m.uniforms.uTop.value.set(...p.skyTop);
      m.uniforms.uHorizon.value.set(...p.skyHorizon);
      m.uniforms.uGround.value.set(...p.skyGround);
      m.uniforms.uStrength.value = p.skyStrength;
    }

    if (envRT) envRT.dispose();
    envRT = pmrem.fromScene(envScene, 0.0);
    scene.environment = envRT.texture;
    scene.environmentIntensity = 1.0;
  }

  applyLight(ctx.light);

  return {
    setLight(l: LightPresetName) {
      applyLight(l);
    },
    dispose() {
      if (stdHandle) {
        stdHandle.dispose();
        stdHandle = null;
      }
      if (envRT) envRT.dispose();
      pmrem.dispose();
      groundGeo.dispose();
      groundMat.dispose();
      skyDome.geometry.dispose();
      skyDomeMat.dispose();
      envDome.geometry.dispose();
      envDomeMat.dispose();
    },
  };
}
