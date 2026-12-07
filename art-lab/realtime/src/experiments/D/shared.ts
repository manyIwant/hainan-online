import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { applyStandardLight, type StandardLightHandle } from "../../core/standardLight";
import type { LightPresetName } from "../../core/types";

export interface TowerSpec {
  index: number;
  name: string;
  osm_id: string;
  center_enu: [number, number];
  center_gltf: [number, number, number];
  major_m: number;
  minor_m: number;
  rx_m: number;
  ry_m: number;
  angle_enu_rad: number;
  height_m: number;
  floors: number;
  phase_rad: number;
}

export interface SkylineBuildingSpec {
  id: string;
  depth_layer: 1 | 2 | 3;
  layer_name: string;
  dist_from_island_m: number;
  typology: string;
  height_m: number;
  floors: number;
  area_m2: number;
  centroid_gltf: [number, number, number];
  major_m: number;
  minor_m: number;
  angle_enu_rad: number;
  footprint_gltf: [number, number][];
}

export interface DemHillsSpec {
  rows: number;
  cols: number;
  xs_gltf: number[];
  zs_gltf: number[];
  heights_m: number[][];
}

export interface ExperimentDSceneData {
  phoenix_island: {
    osm_id: string;
    name: string;
    area_m2: number;
    ring_gltf: [number, number][];
    centroid_gltf: [number, number, number];
  };
  towers: TowerSpec[];
  skyline_buildings: SkylineBuildingSpec[];
  dem_hills: DemHillsSpec;
  surface_audit: {
    island_area_m2: number;
    empty_lawn_pct: number;
    breakdown_pct: Record<string, number>;
  };
}

let cachedSceneData: ExperimentDSceneData | null = null;

export async function loadSceneData(): Promise<ExperimentDSceneData> {
  if (cachedSceneData) return cachedSceneData;
  const resp = await fetch("/art-lab/experiments/D/scene_data.json");
  if (!resp.ok) throw new Error(`Failed to fetch scene_data.json: ${resp.status}`);
  cachedSceneData = (await resp.json()) as ExperimentDSceneData;
  return cachedSceneData;
}

export async function loadMeshoptGlb(url: string): Promise<THREE.Group> {
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const gltf = await loader.loadAsync(url);
  gltf.scene.traverse((obj) => {
    if ((obj as THREE.Mesh).isMesh) {
      const m = obj as THREE.Mesh;
      m.castShadow = true;
      m.receiveShadow = true;
    }
  });
  return gltf.scene;
}

export function normalizeDLightMode(light: LightPresetName): "noon" | "dusk" | "night" {
  const l = (light || "noon").toLowerCase();
  if (l === "night") return "night";
  if (l === "dusk" || l === "golden" || l === "sunset") return "dusk";
  return "noon";
}

export interface DLightRig {
  mode: "noon" | "dusk" | "night";
  sunDirection: THREE.Vector3;
  fogColor: THREE.Color;
  dispose: () => void;
}

export function applyExperimentDLight(
  scene: THREE.Scene,
  renderer: THREE.WebGLRenderer,
  light: LightPresetName
): DLightRig {
  // Clean up any prior custom night objects
  const prevNight = scene.userData.__dNightRig as { dispose: () => void } | undefined;
  if (prevNight) {
    prevNight.dispose();
    delete scene.userData.__dNightRig;
  }

  const mode = normalizeDLightMode(light);
  const shadowBounds = new THREE.Box3(
    new THREE.Vector3(-1350, -5, -450),
    new THREE.Vector3(250, 125, 720)
  );

  if (mode === "noon" || mode === "dusk") {
    const stdHandle: StandardLightHandle = applyStandardLight(scene, renderer, mode, shadowBounds);
    // Expand Sky dome beyond Phoenix Island / aerial camera radius (-1680m..+1300m) without modifying core/
    stdHandle.sky.scale.setScalar(12000);
    stdHandle.sky.position.set(-600, 0, 100);
    // Slightly tune fog density for large 2.5km coastal skyline legibility while keeping atmospheric depth
    if (scene.fog instanceof THREE.FogExp2) {
      scene.fog.density = mode === "noon" ? 0.00024 : 0.00038;
    }
    return {
      mode,
      sunDirection: stdHandle.sunDirection.clone(),
      fogColor: scene.fog instanceof THREE.FogExp2 ? scene.fog.color.clone() : new THREE.Color("#b9d4e6"),
      dispose: () => stdHandle.dispose(),
    };
  }

  // Dispose any standard light handle first
  const prevStd = scene.userData.__standardLightHandle as StandardLightHandle | undefined;
  if (prevStd) {
    prevStd.dispose();
    delete scene.userData.__standardLightHandle;
  }

  // Deep tropical Sanya coastal night sky dome + subtle moon rim light + PMREM
  const disposables: Array<{ dispose: () => void }> = [];
  const added: THREE.Object3D[] = [];

  const skyGeo = new THREE.SphereGeometry(3600, 32, 20);
  const skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {},
    vertexShader: /* glsl */ `
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      varying vec3 vDir;
      void main() {
        float h = clamp(vDir.y, 0.0, 1.0);
        vec3 horizon = vec3(0.062, 0.118, 0.225);
        vec3 zenith  = vec3(0.014, 0.032, 0.082);
        vec3 ground  = vec3(0.010, 0.018, 0.032);
        vec3 col = mix(horizon, zenith, pow(h, 0.45));
        float dn = clamp(-vDir.y * 5.0, 0.0, 1.0);
        col = mix(col, ground, dn);
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
  const skyMesh = new THREE.Mesh(skyGeo, skyMat);
  skyMesh.name = "SanyaNightSky";
  skyMesh.position.set(-600, 0, 100);
  scene.add(skyMesh);
  added.push(skyMesh);
  disposables.push(skyGeo, skyMat);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  const envGeo = new THREE.SphereGeometry(30, 24, 16);
  const envMat = skyMat.clone();
  envMat.toneMapped = false;
  envScene.add(new THREE.Mesh(envGeo, envMat));
  const envRT = pmrem.fromScene(envScene, 0.04);
  pmrem.dispose();
  envGeo.dispose();
  envMat.dispose();
  scene.environment = envRT.texture;
  scene.environmentIntensity = 0.55;
  disposables.push(envRT);

  const moonDir = new THREE.Vector3(-0.56, 0.47, 0.68).normalize();
  const moon = new THREE.DirectionalLight(0xaec8ff, 0.42);
  moon.position.copy(moonDir).multiplyScalar(800);
  moon.target.position.set(-800, 0, 180);
  scene.add(moon, moon.target);
  added.push(moon, moon.target);

  const hemi = new THREE.HemisphereLight(0x284878, 0x101824, 0.55);
  scene.add(hemi);
  added.push(hemi);

  const fogColor = new THREE.Color("#0e1c33");
  const fog = new THREE.FogExp2(fogColor, 0.00032);
  scene.fog = fog;

  const nightDispose = () => {
    for (const o of added) scene.remove(o);
    moon.dispose();
    hemi.dispose();
    if (scene.environment === envRT.texture) scene.environment = null;
    if (scene.fog === fog) scene.fog = null;
    for (const d of disposables) d.dispose();
  };
  scene.userData.__dNightRig = { dispose: nightDispose };

  return {
    mode: "night",
    sunDirection: moonDir,
    fogColor,
    dispose: nightDispose,
  };
}

// ---------------------------------------------------------------------------
// Sanya Bay Physical Coastal Water Shader (Gerstner normals + Fresnel + Shallow Turquoise + LED reflections)
// ---------------------------------------------------------------------------
export interface WaterHandle {
  mesh: THREE.Mesh;
  material: THREE.ShaderMaterial;
  syncLight: (mode: "noon" | "dusk" | "night", sunDir: THREE.Vector3, fogColor: THREE.Color, enableLedGlow: boolean) => void;
  update: (elapsedSec: number) => void;
  dispose: () => void;
}

export function createSanyaWater(scene: THREE.Scene): WaterHandle {
  const geo = new THREE.PlaneGeometry(36000, 36000, 1, 1);
  geo.rotateX(-Math.PI * 0.5);

  const mat = new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0.0 },
      uSunDir: { value: new THREE.Vector3(0.3, 0.93, 0.17).normalize() },
      uSunColor: { value: new THREE.Color(1.0, 0.97, 0.90) },
      uSkyHorizon: { value: new THREE.Color("#8ec5e8") },
      uSkyZenith: { value: new THREE.Color("#2a6eb8") },
      uDeepColor: { value: new THREE.Color("#08475c") },
      uShallowColor: { value: new THREE.Color("#198794") },
      uFogColor: { value: new THREE.Color("#b9d4e6") },
      uFogDensity: { value: 0.00028 },
      uLedGlow: { value: 0.0 },
    },
    vertexShader: /* glsl */ `
      varying vec3 vWorldPos;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform vec3 uSunDir;
      uniform vec3 uSunColor;
      uniform vec3 uSkyHorizon;
      uniform vec3 uSkyZenith;
      uniform vec3 uDeepColor;
      uniform vec3 uShallowColor;
      uniform vec3 uFogColor;
      uniform float uFogDensity;
      uniform float uLedGlow;
      varying vec3 vWorldPos;

      float waveHeight(vec2 p, float t) {
        float w = 0.0;
        w += sin(dot(p, vec2(0.08, 0.06)) + t * 1.15) * 0.42;
        w += sin(dot(p, vec2(-0.06, 0.13)) + t * 1.45) * 0.34;
        w += sin(dot(p, vec2(0.22, -0.17)) + t * 2.10) * 0.19;
        w += sin(dot(p, vec2(-0.41, -0.31)) + t * 2.75) * 0.11;
        w += sin(dot(p, vec2(0.75, 0.63)) - t * 3.40) * 0.06;
        return w;
      }

      void main() {
        vec2 p = vWorldPos.xz;
        float eps = 0.40;
        float h0 = waveHeight(p, uTime);
        float hx = waveHeight(p + vec2(eps, 0.0), uTime);
        float hz = waveHeight(p + vec2(0.0, eps), uTime);
        vec3 N = normalize(vec3((h0 - hx) * 0.45, 1.0, (h0 - hz) * 0.45));

        vec3 V = normalize(cameraPosition - vWorldPos);
        float NdotV = max(dot(N, V), 0.001);
        float fresnel = 0.04 + 0.88 * pow(1.0 - NdotV, 3.8);

        // Shallow turquoise water halo around Phoenix Island (-755, 231) and Sanya Bay beach
        float dIsland = length((p - vec2(-755.0, 231.0)) * vec2(0.65, 1.0));
        float shallowMask = smoothstep(780.0, 220.0, dIsland);
        vec3 waterBody = mix(uDeepColor, uShallowColor, shallowMask * 0.78);

        // Sky reflection
        vec3 R = reflect(-V, N);
        float skyT = clamp(R.y, 0.0, 1.0);
        vec3 skyRefl = mix(uSkyHorizon, uSkyZenith, pow(skyT, 0.55));

        // Sun specular glitter
        vec3 H = normalize(uSunDir + V);
        float spec = pow(max(dot(N, H), 0.0), 180.0) * 2.6 + pow(max(dot(N, H), 0.0), 28.0) * 0.25;
        vec3 col = mix(waterBody, skyRefl, fresnel * 0.62) + uSunColor * spec;

        // D3 colorful LED water reflection streaks directly around the 5 Phoenix Island towers!
        if (uLedGlow > 0.01) {
          vec2 tCenter = vec2(-1030.0, 310.0);
          vec2 d = p - tCenter;
          float radial = exp(-dot(d, d) / (460.0 * 460.0));
          float shimmer = 0.55 + 0.45 * sin(p.x * 0.09 + p.y * 0.13 + uTime * 2.4 + h0 * 3.0);
          vec3 ledC1 = vec3(0.05, 0.78, 1.0);
          vec3 ledC2 = vec3(1.0, 0.52, 0.18);
          vec3 ledC3 = vec3(0.92, 0.20, 0.56);
          float band = fract(p.x * 0.0032 - uTime * 0.08);
          vec3 ledCol = band < 0.5
            ? mix(ledC1, ledC2, band * 2.0)
            : mix(ledC2, ledC3, (band - 0.5) * 2.0);
          col += ledCol * radial * shimmer * uLedGlow * (0.35 + 0.65 * fresnel);
        }

        // Exponential distance fog matching Three.js FogExp2
        float dist = length(cameraPosition - vWorldPos);
        float fogFactor = 1.0 - exp(-uFogDensity * uFogDensity * dist * dist);
        col = mix(col, uFogColor, clamp(fogFactor, 0.0, 0.96));

        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });

  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = "SanyaBay_Ocean";
  mesh.position.set(-600, 0, -200);
  mesh.receiveShadow = true;
  scene.add(mesh);

  return {
    mesh,
    material: mat,
    syncLight(mode, sunDir, fogColor, enableLedGlow) {
      mat.uniforms.uSunDir.value.copy(sunDir);
      mat.uniforms.uFogColor.value.copy(fogColor);
      if (mode === "night") {
        mat.uniforms.uSunColor.value.setRGB(0.45, 0.58, 0.85);
        mat.uniforms.uSkyHorizon.value.set("#122440");
        mat.uniforms.uSkyZenith.value.set("#050c1d");
        mat.uniforms.uDeepColor.value.set("#041121");
        mat.uniforms.uShallowColor.value.set("#092438");
        mat.uniforms.uFogDensity.value = 0.00032;
        mat.uniforms.uLedGlow.value = enableLedGlow ? 1.15 : 0.0;
      } else if (mode === "dusk") {
        mat.uniforms.uSunColor.value.setRGB(1.0, 0.48, 0.18);
        mat.uniforms.uSkyHorizon.value.set("#e08b55");
        mat.uniforms.uSkyZenith.value.set("#283d6b");
        mat.uniforms.uDeepColor.value.set("#0b2c3e");
        mat.uniforms.uShallowColor.value.set("#195463");
        mat.uniforms.uFogDensity.value = 0.00042;
        mat.uniforms.uLedGlow.value = enableLedGlow ? 0.65 : 0.0;
      } else {
        mat.uniforms.uSunColor.value.setRGB(1.0, 0.97, 0.91);
        mat.uniforms.uSkyHorizon.value.set("#8ec5e8");
        mat.uniforms.uSkyZenith.value.set("#1f64b5");
        mat.uniforms.uDeepColor.value.set("#0a5670");
        mat.uniforms.uShallowColor.value.set("#1aa0ad");
        mat.uniforms.uFogDensity.value = 0.00024;
        mat.uniforms.uLedGlow.value = 0.0;
      }
    },
    update(elapsedSec) {
      mat.uniforms.uTime.value = elapsedSec;
    },
    dispose() {
      scene.remove(mesh);
      geo.dispose();
      mat.dispose();
    },
  };
}

// ---------------------------------------------------------------------------
// Copernicus DEM GLO-30 Smoothed Mainland & Luhuitou Mountain Backdrop
// ---------------------------------------------------------------------------
export function createDemHills(scene: THREE.Scene, dem: DemHillsSpec): { mesh: THREE.Mesh; dispose: () => void } {
  const { rows, cols, xs_gltf, zs_gltf, heights_m } = dem;
  const positions: number[] = [];
  const colors: number[] = [];
  const indices: number[] = [];

  const sandCol = new THREE.Color("#b4a27b");
  const hillLow = new THREE.Color("#294e2c");
  const hillHigh = new THREE.Color("#3b5d3f");
  const tmpCol = new THREE.Color();

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const x = xs_gltf[c];
      const y = heights_m[r][c];
      const z = zs_gltf[r];
      positions.push(x, y, z);
      if (y < 4.5) {
        tmpCol.copy(sandCol);
      } else {
        const t = THREE.MathUtils.clamp((y - 4.5) / 140.0, 0, 1);
        tmpCol.copy(hillLow).lerp(hillHigh, t);
      }
      colors.push(tmpCol.r, tmpCol.g, tmpCol.b);
    }
  }

  for (let r = 0; r < rows - 1; r++) {
    for (let c = 0; c < cols - 1; c++) {
      const h00 = heights_m[r][c];
      const h01 = heights_m[r][c + 1];
      const h10 = heights_m[r + 1][c];
      const h11 = heights_m[r + 1][c + 1];
      if ((h00 + h01 + h10 + h11) * 0.25 < -2.6) continue;
      const a = r * cols + c;
      const b = a + 1;
      const d = (r + 1) * cols + c;
      const e = d + 1;
      indices.push(a, d, e, a, e, b);
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  geo.setIndex(indices);
  geo.computeVertexNormals();

  const mat = new THREE.MeshStandardMaterial({
    vertexColors: true,
    roughness: 0.92,
    metalness: 0.0,
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = "SanyaBay_MainlandDEM";
  mesh.receiveShadow = true;
  scene.add(mesh);

  return {
    mesh,
    dispose() {
      scene.remove(mesh);
      geo.dispose();
      mat.dispose();
    },
  };
}

// ---------------------------------------------------------------------------
// Full 3D 56-Building Sanya Bay Urban Skyline (Used by D1 & D3)
// Merged into 3 depth-layer BufferGeometries (Layer 1 Near, Layer 2 Mid, Layer 3 Far)
// ---------------------------------------------------------------------------
function makeModularFacadeCanvas(layerId: 1 | 2 | 3, emissiveMode: boolean): THREE.CanvasTexture {
  const W = 256;
  const H = 512;
  const canvas = document.createElement("canvas");
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext("2d")!;

  if (emissiveMode) {
    ctx.fillStyle = "#000000";
    ctx.fillRect(0, 0, W, H);
    const cols = 8;
    const rows = 24;
    const cw = W / cols;
    const rh = H / rows;
    // Deterministic PRNG per layer
    let seed = layerId * 1337 + 42;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    const palette = ["#ffba66", "#ffe3b8", "#ffd08a", "#c8e4ff"];
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        if (rand() > 0.56) {
          ctx.fillStyle = palette[Math.floor(rand() * palette.length)];
          ctx.fillRect(c * cw + 4, r * rh + 5, cw - 8, rh - 10);
        }
      }
    }
  } else {
    // 3 explicit depth-stratified Sanya coastal hues!
    const wallColors = { 1: "#dccbb2", 2: "#9ab9cd", 3: "#749ec2" };
    const bandColors = { 1: "#f0e8db", 2: "#bed4e2", 3: "#94b8d6" };
    const winColors = { 1: "#1f3a4d", 2: "#3b617a", 3: "#537ca0" };

    ctx.fillStyle = wallColors[layerId];
    ctx.fillRect(0, 0, W, H);

    const cols = 8;
    const rows = 24;
    const cw = W / cols;
    const rh = H / rows;
    for (let r = 0; r < rows; r++) {
      const y = r * rh;
      // Crisp balcony slab horizontal band
      ctx.fillStyle = bandColors[layerId];
      ctx.fillRect(0, y, W, rh * 0.28);
      // Recessed shaded windows
      ctx.fillStyle = winColors[layerId];
      for (let c = 0; c < cols; c++) {
        ctx.fillRect(c * cw + 4, y + rh * 0.34, cw - 8, rh * 0.58);
      }
    }
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

export interface Skyline3DHandle {
  group: THREE.Group;
  syncLight: (mode: "noon" | "dusk" | "night") => void;
  dispose: () => void;
}

export function createSkylineFull3D(
  scene: THREE.Scene,
  buildings: SkylineBuildingSpec[],
  enableNightWindows: boolean
): Skyline3DHandle {
  const group = new THREE.Group();
  group.name = "SkylineFull3D";
  const disposables: Array<{ dispose: () => void }> = [];
  const layerMaterials = new Map<1 | 2 | 3, THREE.MeshStandardMaterial>();

  for (const lid of [1, 2, 3] as const) {
    const positions: number[] = [];
    const normals: number[] = [];
    const uvs: number[] = [];

    const subset = buildings.filter((b) => b.depth_layer === lid);
    for (const b of subset) {
      const fp = b.footprint_gltf;
      const n = fp.length;
      if (n < 3) continue;
      // Check winding in XZ (we want outward normals)
      let signed = 0;
      for (let i = 0; i < n; i++) {
        const [x1, z1] = fp[i];
        const [x2, z2] = fp[(i + 1) % n];
        signed += x1 * z2 - x2 * z1;
      }
      const pts = signed < 0 ? fp : [...fp].reverse();
      const bh = b.height_m;
      let uAcc = 0;

      // Side wall quads
      for (let i = 0; i < pts.length; i++) {
        const [x0, z0] = pts[i];
        const [x1, z1] = pts[(i + 1) % pts.length];
        const segL = Math.hypot(x1 - x0, z1 - z0);
        if (segL < 0.2) continue;
        const nx = (z1 - z0) / segL;
        const nz = -(x1 - x0) / segL;
        const u0 = uAcc * 0.032;
        const u1 = (uAcc + segL) * 0.032;
        const v1 = bh * 0.025;
        uAcc += segL;

        // Two triangles per wall quad
        positions.push(
          x0, 0, z0,   x1, 0, z1,   x1, bh, z1,
          x0, 0, z0,   x1, bh, z1,  x0, bh, z0
        );
        for (let k = 0; k < 6; k++) normals.push(nx, 0, nz);
        uvs.push(u0, 0, u1, 0, u1, v1, u0, 0, u1, v1, u0, v1);
      }

      // Simple fan roof cap
      const [cx, , cz] = b.centroid_gltf;
      for (let i = 0; i < pts.length; i++) {
        const [x0, z0] = pts[i];
        const [x1, z1] = pts[(i + 1) % pts.length];
        positions.push(cx, bh, cz, x0, bh, z0, x1, bh, z1);
        for (let k = 0; k < 3; k++) normals.push(0, 1, 0);
        uvs.push(0.02, 0.02, 0.02, 0.02, 0.02, 0.02);
      }
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
    geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));

    const mapTex = makeModularFacadeCanvas(lid, false);
    const emTex = enableNightWindows ? makeModularFacadeCanvas(lid, true) : null;
    disposables.push(geo, mapTex);
    if (emTex) disposables.push(emTex);

    const mat = new THREE.MeshStandardMaterial({
      map: mapTex,
      roughness: lid === 1 ? 0.62 : lid === 2 ? 0.76 : 0.88,
      metalness: 0.04,
      emissive: new THREE.Color("#ffffff"),
      emissiveMap: emTex,
      emissiveIntensity: 0.0,
    });
    disposables.push(mat);
    layerMaterials.set(lid, mat);

    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = `Skyline3D_Layer${lid}`;
    mesh.castShadow = lid === 1;
    mesh.receiveShadow = true;
    group.add(mesh);
  }

  scene.add(group);

  return {
    group,
    syncLight(mode) {
      for (const [lid, mat] of layerMaterials.entries()) {
        if (enableNightWindows && mode === "night") {
          mat.emissiveIntensity = lid === 1 ? 3.2 : lid === 2 ? 2.4 : 1.7;
          mat.color.setHex(lid === 1 ? 0x6b7485 : lid === 2 ? 0x4f5a6e : 0x3b475c);
        } else if (enableNightWindows && mode === "dusk") {
          mat.emissiveIntensity = lid === 1 ? 1.5 : lid === 2 ? 1.1 : 0.8;
          mat.color.setHex(lid === 1 ? 0xd8bca8 : lid === 2 ? 0xb4a4a8 : 0x8d8aa0);
        } else {
          mat.emissiveIntensity = 0.0;
          mat.color.setHex(0xffffff);
        }
      }
    },
    dispose() {
      scene.remove(group);
      for (const d of disposables) d.dispose();
    },
  };
}
