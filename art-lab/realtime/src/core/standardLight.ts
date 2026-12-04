import * as THREE from "three";
import { Sky } from "three/examples/jsm/objects/Sky.js";
import lightingStandardData from "../../../cameras/lighting_standard.json";

export type StandardLightCondition = "noon" | "dusk" | "overcast" | "post_rain";

interface StandardLightConditionConfig {
  label: string;
  description: string;
  sun_elevation_deg: number;
  sun_azimuth_deg: number;
  sun_angular_diameter_deg: number;
  has_direct_sun: boolean;
  sun_color_linear: [number, number, number];
  blender: Record<string, unknown>;
  three: {
    sky_mode?: "preetham" | "cie_overcast" | string;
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

interface LightingStandardDoc {
  version: string;
  location: string;
  conditions: Record<StandardLightCondition, StandardLightConditionConfig>;
}

const LIGHTING_STANDARD = lightingStandardData as unknown as LightingStandardDoc;

export interface StandardLightHandle {
  condition: StandardLightCondition;
  sun: THREE.DirectionalLight | null;
  sky: THREE.Object3D;
  fog: THREE.FogExp2;
  envRT: THREE.WebGLRenderTarget;
  sunDirection: THREE.Vector3;
  dispose: () => void;
}

/**
 * Convert solar elevation & azimuth (clockwise from North: 0°=North, 90°=East, 180°=South, 270°=West)
 * into a unit vector pointing toward the sun in Three.js coordinates (East=+X, Up=+Y, North=-Z).
 * Geometrically identical to Blender (East=+X, North=+Y, Up=+Z) via three_to_blender(x, y, z) = (x, -z, y).
 */
export function sunDirectionFromAngles(elevationDeg: number, azimuthDeg: number): THREE.Vector3 {
  const elev = THREE.MathUtils.degToRad(elevationDeg);
  const az = THREE.MathUtils.degToRad(azimuthDeg);
  const cosE = Math.cos(elev);
  return new THREE.Vector3(
    cosE * Math.sin(az),   // +X = East
    Math.sin(elev),        // +Y = Up
    -cosE * Math.cos(az),  // -Z = North (+Z = South)
  ).normalize();
}

export function normalizeStandardCondition(cond: string): StandardLightCondition {
  const key = cond.endsWith("_std") ? cond.slice(0, -4) : cond;
  if (key in LIGHTING_STANDARD.conditions) {
    return key as StandardLightCondition;
  }
  throw new Error(
    `Unknown standard lighting condition '${cond}'. Expected one of: ${Object.keys(LIGHTING_STANDARD.conditions).join(", ")}`
  );
}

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
        // CIE Standard Overcast Sky: L(alpha) = Lz * (1 + 2 * sin(alpha)) / 3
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

function fitDirectionalShadowToBounds(
  sun: THREE.DirectionalLight,
  sunDir: THREE.Vector3,
  bounds: THREE.Box3
): void {
  const safeBounds = bounds.isEmpty()
    ? new THREE.Box3(new THREE.Vector3(-12, 0, -12), new THREE.Vector3(12, 10, 12))
    : bounds;

  const center = safeBounds.getCenter(new THREE.Vector3());
  const size = safeBounds.getSize(new THREE.Vector3());
  const radius = Math.max(2.0, size.length() * 0.5);
  const dist = Math.max(radius * 3.0, 25.0);

  sun.target.position.copy(center);
  sun.position.copy(center).addScaledVector(sunDir, dist);
  sun.updateMatrixWorld();
  sun.target.updateMatrixWorld();

  const cam = sun.shadow.camera;
  cam.up.set(0, 1, 0);
  if (Math.abs(sunDir.y) > 0.99) {
    cam.up.set(0, 0, 1);
  }
  cam.position.copy(sun.position);
  cam.lookAt(sun.target.position);
  cam.updateMatrixWorld(true);

  const invLight = cam.matrixWorldInverse;
  const corners = [
    new THREE.Vector3(safeBounds.min.x, safeBounds.min.y, safeBounds.min.z),
    new THREE.Vector3(safeBounds.min.x, safeBounds.min.y, safeBounds.max.z),
    new THREE.Vector3(safeBounds.min.x, safeBounds.max.y, safeBounds.min.z),
    new THREE.Vector3(safeBounds.min.x, safeBounds.max.y, safeBounds.max.z),
    new THREE.Vector3(safeBounds.max.x, safeBounds.min.y, safeBounds.min.z),
    new THREE.Vector3(safeBounds.max.x, safeBounds.min.y, safeBounds.max.z),
    new THREE.Vector3(safeBounds.max.x, safeBounds.max.y, safeBounds.min.z),
    new THREE.Vector3(safeBounds.max.x, safeBounds.max.y, safeBounds.max.z),
  ];

  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;

  for (const c of corners) {
    c.applyMatrix4(invLight);
    if (c.x < minX) minX = c.x;
    if (c.x > maxX) maxX = c.x;
    if (c.y < minY) minY = c.y;
    if (c.y > maxY) maxY = c.y;
    if (c.z < minZ) minZ = c.z;
    if (c.z > maxZ) maxZ = c.z;
  }

  const pad = Math.max(1.0, radius * 0.08);
  cam.left = minX - pad;
  cam.right = maxX + pad;
  cam.bottom = minY - pad;
  cam.top = maxY + pad;
  // Camera looks along -Z, so depth = -z
  cam.near = Math.max(0.5, -maxZ - pad * 2.0);
  cam.far = Math.max(cam.near + 2.0, -minZ + pad * 2.0);
  cam.updateProjectionMatrix();
}

/**
 * Apply one of the 4 Sanya standard lighting conditions (noon, dusk, overcast, post_rain)
 * from art-lab/cameras/lighting_standard.json to a Three.js scene.
 */
export function applyStandardLight(
  scene: THREE.Scene,
  renderer: THREE.WebGLRenderer,
  cond: StandardLightCondition | string,
  bounds?: THREE.Box3
): StandardLightHandle {
  // Dispose previous standard light rig on this scene if present
  const prev = scene.userData.__standardLightHandle as StandardLightHandle | undefined;
  if (prev) {
    prev.dispose();
    delete scene.userData.__standardLightHandle;
  }

  const key = normalizeStandardCondition(cond);
  const cfg = LIGHTING_STANDARD.conditions[key];
  const th = cfg.three;
  const sunDir = sunDirectionFromAngles(cfg.sun_elevation_deg, cfg.sun_azimuth_deg);

  const disposables: Array<{ dispose: () => void }> = [];
  const addedObjects: THREE.Object3D[] = [];

  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();

  const envScene = new THREE.Scene();
  let skyObj: THREE.Object3D;

  if (th.sky_mode === "cie_overcast" || !cfg.has_direct_sun) {
    const zenith = th.cie_zenith_linear ?? [0.78, 0.82, 0.86];
    const ground = th.cie_ground_linear ?? [0.15, 0.16, 0.17];
    const strength = th.sky_strength ?? 1.15;

    const skyGeo = new THREE.SphereGeometry(1500, 32, 20);
    const skyMat = makeCieOvercastMaterial(zenith, ground, strength, true);
    const skyMesh = new THREE.Mesh(skyGeo, skyMat);
    skyMesh.name = `StandardSky_${key}`;
    scene.add(skyMesh);
    addedObjects.push(skyMesh);
    disposables.push(skyGeo, skyMat);
    skyObj = skyMesh;

    const envGeo = new THREE.SphereGeometry(40, 32, 20);
    const envMat = makeCieOvercastMaterial(zenith, ground, strength, false);
    const envMesh = new THREE.Mesh(envGeo, envMat);
    envScene.add(envMesh);
    disposables.push(envGeo, envMat);
  } else {
    const sunPosForSky = sunDir.clone().multiplyScalar(400000);

    const sky = new Sky();
    sky.name = `StandardSky_${key}`;
    sky.scale.setScalar(1800);
    const u = sky.material.uniforms;
    u["turbidity"].value = th.sky_turbidity ?? 3.2;
    u["rayleigh"].value = th.sky_rayleigh ?? 1.35;
    u["mieCoefficient"].value = th.sky_mie_coefficient ?? 0.0055;
    u["mieDirectionalG"].value = th.sky_mie_directional_g ?? 0.78;
    u["sunPosition"].value.copy(sunPosForSky);
    scene.add(sky);
    addedObjects.push(sky);
    disposables.push(sky.geometry, sky.material);
    skyObj = sky;

    // Build PMREM environment scene from the same Sky parameters + lower ground hemisphere
    const envSky = new Sky();
    envSky.scale.setScalar(50);
    const eu = envSky.material.uniforms;
    eu["turbidity"].value = th.sky_turbidity ?? 3.2;
    eu["rayleigh"].value = th.sky_rayleigh ?? 1.35;
    eu["mieCoefficient"].value = th.sky_mie_coefficient ?? 0.0055;
    eu["mieDirectionalG"].value = th.sky_mie_directional_g ?? 0.78;
    eu["sunPosition"].value.copy(sunPosForSky);
    envScene.add(envSky);
    disposables.push(envSky.geometry, envSky.material);

    const gRgb = th.ground_env_color_linear ?? [0.16, 0.17, 0.16];
    const groundHemiGeo = new THREE.SphereGeometry(20, 24, 12, 0, Math.PI * 2, Math.PI * 0.5, Math.PI * 0.5);
    const groundHemiMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color().setRGB(gRgb[0], gRgb[1], gRgb[2], THREE.LinearSRGBColorSpace),
      side: THREE.BackSide,
    });
    const groundHemi = new THREE.Mesh(groundHemiGeo, groundHemiMat);
    envScene.add(groundHemi);
    disposables.push(groundHemiGeo, groundHemiMat);
  }

  const envRT = pmrem.fromScene(envScene, 0.04);
  pmrem.dispose();
  scene.environment = envRT.texture;
  scene.environmentIntensity = th.env_intensity;

  let sun: THREE.DirectionalLight | null = null;
  if (cfg.has_direct_sun && th.sun_intensity > 0) {
    sun = new THREE.DirectionalLight(0xffffff, th.sun_intensity);
    sun.name = `StandardSun_${key}`;
    sun.color.setRGB(
      cfg.sun_color_linear[0],
      cfg.sun_color_linear[1],
      cfg.sun_color_linear[2],
      THREE.LinearSRGBColorSpace
    );
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.bias = -0.0002;
    sun.shadow.normalBias = 0.008;

    const targetBounds =
      bounds ?? new THREE.Box3(new THREE.Vector3(-12, 0, -12), new THREE.Vector3(12, 10, 12));
    fitDirectionalShadowToBounds(sun, sunDir, targetBounds);

    scene.add(sun, sun.target);
    addedObjects.push(sun, sun.target);
  }

  const fog = new THREE.FogExp2(th.fog_color_srgb, th.fog_density);
  scene.fog = fog;

  let disposed = false;
  const handle: StandardLightHandle = {
    condition: key,
    sun,
    sky: skyObj,
    fog,
    envRT,
    sunDirection: sunDir,
    dispose() {
      if (disposed) return;
      disposed = true;
      for (const obj of addedObjects) {
        scene.remove(obj);
      }
      if (sun) {
        sun.dispose();
      }
      if (scene.environment === envRT.texture) {
        scene.environment = null;
      }
      if (scene.fog === fog) {
        scene.fog = null;
      }
      envRT.dispose();
      for (const d of disposables) {
        d.dispose();
      }
      if (scene.userData.__standardLightHandle === handle) {
        delete scene.userData.__standardLightHandle;
      }
    },
  };

  scene.userData.__standardLightHandle = handle;
  return handle;
}
