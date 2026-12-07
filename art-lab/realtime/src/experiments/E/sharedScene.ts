import * as THREE from "three";
import { createCalibrationRig } from "../../core/calibration";

export type LightingConditionE = "noon" | "dusk" | "overcast" | "post_rain";

export function normalizeConditionE(raw: string): LightingConditionE {
  const k = raw.toLowerCase().trim();
  if (k === "noon" || k === "dusk" || k === "overcast" || k === "post_rain") return k;
  if (k === "post-rain" || k === "postrain" || k === "rain") return "post_rain";
  if (k === "golden" || k === "sunset") return "dusk";
  return "noon";
}

export interface WetnessUniforms {
  uWetness: { value: number };
  uShelterMap: { value: THREE.Texture };
  uShelterMin: { value: THREE.Vector2 };
  uShelterSize: { value: THREE.Vector2 };
  uShelterMaxY: { value: number };
  uUseShelterMap: { value: number };
  uPlanarTex: { value: THREE.Texture };
  uPlanarStrength: { value: number };
  uViewportSize: { value: THREE.Vector2 };
  uPuddleBoost: { value: number };
}

export interface HeightFogUniforms {
  uHeightFogEnabled: { value: number };
  uFogColor: { value: THREE.Color };
  uSunInscatterColor: { value: THREE.Color };
  uSunDir: { value: THREE.Vector3 };
  uFogDensity: { value: number };
  uFogHeightFalloff: { value: number };
  uFogBaseHeight: { value: number };
  uInscatterPower: { value: number };
  uInscatterStrength: { value: number };
}

export interface WaterShaderUniforms {
  uTime: { value: number };
  uSunDir: { value: THREE.Vector3 };
  uSunColor: { value: THREE.Color };
  uSkyHorizon: { value: THREE.Color };
  uSkyZenith: { value: THREE.Color };
  uFogColor: { value: THREE.Color };
  uFogDensity: { value: number };
  uOvercast: { value: number };
}

export interface CompositeSceneHandle {
  root: THREE.Group;
  shelterCasters: THREE.Object3D[];
  allLitMaterials: THREE.MeshStandardMaterial[];
  wettableMaterials: Array<{
    material: THREE.MeshStandardMaterial;
    porousDarken: number;
    puddleCapable: boolean;
    wetRoughness: number;
  }>;
  heroStaticMaterials: THREE.MeshStandardMaterial[];
  wetnessUniforms: WetnessUniforms;
  heightFogUniforms: HeightFogUniforms;
  waterUniforms: WaterShaderUniforms;
  waterMesh: THREE.Mesh;
  roadMesh: THREE.Mesh;
  sidewalkMesh: THREE.Mesh;
  sceneBounds: THREE.Box3;
  estimatedTextureMb: number;
  dispose: () => void;
}

// Deterministic PRNG (Mulberry32) so E1/E2/E3 and Blender share exact layout
function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function makeDummyTexture(r = 0, g = 0, b = 0, a = 255): THREE.DataTexture {
  const data = new Uint8Array([r, g, b, a]);
  const tex = new THREE.DataTexture(data, 1, 1, THREE.RGBAFormat);
  tex.needsUpdate = true;
  return tex;
}

function createAsphaltTextures(): {
  map: THREE.CanvasTexture;
  roughnessMap: THREE.CanvasTexture;
  bumpMap: THREE.CanvasTexture;
} {
  const size = 1024;
  const colCanvas = document.createElement("canvas");
  colCanvas.width = size;
  colCanvas.height = size;
  const c = colCanvas.getContext("2d")!;

  const rCanvas = document.createElement("canvas");
  rCanvas.width = size;
  rCanvas.height = size;
  const rc = rCanvas.getContext("2d")!;

  const bCanvas = document.createElement("canvas");
  bCanvas.width = size;
  bCanvas.height = size;
  const bc = bCanvas.getContext("2d")!;

  // Base weathered tropical asphalt
  c.fillStyle = "#54575b";
  c.fillRect(0, 0, size, size);
  rc.fillStyle = "rgb(218,218,218)";
  rc.fillRect(0, 0, size, size);
  bc.fillStyle = "rgb(128,128,128)";
  bc.fillRect(0, 0, size, size);

  const rand = mulberry32(101);
  // Subtle wheel wear bands (2 lanes)
  for (const wx of [0.22, 0.36, 0.64, 0.78]) {
    const gx = wx * size;
    const grad = c.createLinearGradient(gx - 55, 0, gx + 55, 0);
    grad.addColorStop(0, "rgba(35,37,40,0)");
    grad.addColorStop(0.5, "rgba(32,34,37,0.22)");
    grad.addColorStop(1, "rgba(35,37,40,0)");
    c.fillStyle = grad;
    c.fillRect(gx - 55, 0, 110, size);

    const rgrad = rc.createLinearGradient(gx - 50, 0, gx + 50, 0);
    rgrad.addColorStop(0, "rgba(175,175,175,0)");
    rgrad.addColorStop(0.5, "rgba(170,170,170,0.45)");
    rgrad.addColorStop(1, "rgba(175,175,175,0)");
    rc.fillStyle = rgrad;
    rc.fillRect(gx - 50, 0, 100, size);
  }

  // Asphalt aggregate speckle
  for (let i = 0; i < 36000; i++) {
    const x = rand() * size;
    const y = rand() * size;
    const v = Math.floor(62 + rand() * 48);
    const sz = 1 + rand() * 2.2;
    c.fillStyle = `rgba(${v},${v + 1},${v + 3},0.34)`;
    c.fillRect(x, y, sz, sz);
    const bv = Math.floor(95 + rand() * 68);
    bc.fillStyle = `rgb(${bv},${bv},${bv})`;
    bc.fillRect(x, y, sz, sz);
  }

  // Subtle gutter darkening near road edges
  for (const [x0, x1] of [[0, 72], [size - 72, size]]) {
    const g = c.createLinearGradient(x0, 0, x1, 0);
    g.addColorStop(0, x0 === 0 ? "rgba(26,28,30,0.45)" : "rgba(26,28,30,0)");
    g.addColorStop(1, x0 === 0 ? "rgba(26,28,30,0)" : "rgba(26,28,30,0.45)");
    c.fillStyle = g;
    c.fillRect(x0, 0, 72, size);
  }

  // White edge shoulder lines
  c.fillStyle = "rgba(222,220,214,0.82)";
  c.fillRect(36, 0, 14, size);
  c.fillRect(size - 50, 0, 14, size);

  // Dashed tropical yellow center line
  c.fillStyle = "rgba(224,178,66,0.86)";
  for (let y = 24; y < size; y += 256) {
    c.fillRect(size * 0.5 - 8, y, 16, 136);
  }

  const map = new THREE.CanvasTexture(colCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = THREE.ClampToEdgeWrapping;
  map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(1, 14);
  map.anisotropy = 8;

  const roughnessMap = new THREE.CanvasTexture(rCanvas);
  roughnessMap.wrapS = THREE.ClampToEdgeWrapping;
  roughnessMap.wrapT = THREE.RepeatWrapping;
  roughnessMap.repeat.set(1, 14);

  const bumpMap = new THREE.CanvasTexture(bCanvas);
  bumpMap.wrapS = THREE.ClampToEdgeWrapping;
  bumpMap.wrapT = THREE.RepeatWrapping;
  bumpMap.repeat.set(1, 14);

  return { map, roughnessMap, bumpMap };
}

function createSidewalkPaverTextures(): {
  map: THREE.CanvasTexture;
  roughnessMap: THREE.CanvasTexture;
  bumpMap: THREE.CanvasTexture;
} {
  const size = 1024;
  const col = document.createElement("canvas");
  col.width = size;
  col.height = size;
  const c = col.getContext("2d")!;

  const r = document.createElement("canvas");
  r.width = size;
  r.height = size;
  const rc = r.getContext("2d")!;

  const b = document.createElement("canvas");
  b.width = size;
  b.height = size;
  const bc = b.getContext("2d")!;

  c.fillStyle = "#b5afa3";
  c.fillRect(0, 0, size, size);
  rc.fillStyle = "rgb(225,225,225)";
  rc.fillRect(0, 0, size, size);
  bc.fillStyle = "rgb(140,140,140)";
  bc.fillRect(0, 0, size, size);

  const rand = mulberry32(202);
  const cols = 8;
  const rows = 8;
  const tw = size / cols;
  const th = size / rows;

  for (let iy = 0; iy < rows; iy++) {
    for (let ix = 0; ix < cols; ix++) {
      const shade = Math.floor(-10 + rand() * 20);
      const R = Math.min(255, Math.max(0, 178 + shade));
      const G = Math.min(255, Math.max(0, 172 + shade));
      const B = Math.min(255, Math.max(0, 161 + shade));
      c.fillStyle = `rgb(${R},${G},${B})`;
      c.fillRect(ix * tw + 2, iy * th + 2, tw - 4, th - 4);

      const rv = Math.floor(205 + rand() * 34);
      rc.fillStyle = `rgb(${rv},${rv},${rv})`;
      rc.fillRect(ix * tw + 2, iy * th + 2, tw - 4, th - 4);
    }
  }

  // Mortar joints
  c.strokeStyle = "rgba(74,70,64,0.65)";
  c.lineWidth = 4;
  bc.strokeStyle = "rgb(55,55,55)";
  bc.lineWidth = 5;
  for (let i = 0; i <= cols; i++) {
    c.beginPath();
    c.moveTo(i * tw, 0);
    c.lineTo(i * tw, size);
    c.stroke();
    bc.beginPath();
    bc.moveTo(i * tw, 0);
    bc.lineTo(i * tw, size);
    bc.stroke();
  }
  for (let j = 0; j <= rows; j++) {
    c.beginPath();
    c.moveTo(0, j * th);
    c.lineTo(size, j * th);
    c.stroke();
    bc.beginPath();
    bc.moveTo(0, j * th);
    bc.lineTo(size, j * th);
    bc.stroke();
  }

  // Subtle speckle wear
  for (let i = 0; i < 16000; i++) {
    const x = rand() * size;
    const y = rand() * size;
    const v = Math.floor(130 + rand() * 75);
    c.fillStyle = `rgba(${v},${v - 2},${v - 6},0.18)`;
    c.fillRect(x, y, 2, 2);
  }

  const map = new THREE.CanvasTexture(col);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(2, 24);
  map.anisotropy = 8;

  const roughnessMap = new THREE.CanvasTexture(r);
  roughnessMap.wrapS = THREE.RepeatWrapping;
  roughnessMap.wrapT = THREE.RepeatWrapping;
  roughnessMap.repeat.set(2, 24);

  const bumpMap = new THREE.CanvasTexture(b);
  bumpMap.wrapS = THREE.RepeatWrapping;
  bumpMap.wrapT = THREE.RepeatWrapping;
  bumpMap.repeat.set(2, 24);

  return { map, roughnessMap, bumpMap };
}

function createPlasterTexture(baseHex: string, streakHex: string, seed: number): {
  map: THREE.CanvasTexture;
  bumpMap: THREE.CanvasTexture;
} {
  const size = 512;
  const col = document.createElement("canvas");
  col.width = size;
  col.height = size;
  const c = col.getContext("2d")!;

  const b = document.createElement("canvas");
  b.width = size;
  b.height = size;
  const bc = b.getContext("2d")!;

  c.fillStyle = baseHex;
  c.fillRect(0, 0, size, size);
  bc.fillStyle = "rgb(128,128,128)";
  bc.fillRect(0, 0, size, size);

  const rand = mulberry32(seed);
  // Subtle tropical humidity & salt-air vertical weathering streaks
  for (let i = 0; i < 160; i++) {
    const x = rand() * size;
    const y = rand() * size;
    const w = 3 + rand() * 14;
    const h = 35 + rand() * 150;
    c.fillStyle = streakHex;
    c.globalAlpha = 0.04 + rand() * 0.08;
    c.fillRect(x, y, w, h);
  }
  c.globalAlpha = 1.0;

  // Fine stucco grain
  for (let i = 0; i < 14000; i++) {
    const x = rand() * size;
    const y = rand() * size;
    const bv = Math.floor(105 + rand() * 48);
    bc.fillStyle = `rgb(${bv},${bv},${bv})`;
    bc.fillRect(x, y, 2, 2);
  }

  const map = new THREE.CanvasTexture(col);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(3, 3);
  map.anisotropy = 4;

  const bumpMap = new THREE.CanvasTexture(b);
  bumpMap.wrapS = THREE.RepeatWrapping;
  bumpMap.wrapT = THREE.RepeatWrapping;
  bumpMap.repeat.set(3, 3);

  return { map, bumpMap };
}

function createSandTexture(): THREE.CanvasTexture {
  const size = 512;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const c = canvas.getContext("2d")!;
  c.fillStyle = "#d4be96";
  c.fillRect(0, 0, size, size);
  const rand = mulberry32(404);
  for (let i = 0; i < 24000; i++) {
    const x = rand() * size;
    const y = rand() * size;
    const d = Math.floor(-22 + rand() * 44);
    c.fillStyle = `rgba(${206 + d},${184 + d},${144 + d},0.35)`;
    c.fillRect(x, y, 2, 2);
  }
  // Subtle wind ripple bands
  for (let i = 0; i < 42; i++) {
    const x = (i / 42) * size;
    c.fillStyle = "rgba(170,145,105,0.08)";
    c.fillRect(x, 0, 5, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(8, 22);
  tex.anisotropy = 4;
  return tex;
}

/**
 * Procedural baked contact AO texture for hero static buildings & arcade surfaces (used prominently in E2).
 */
export function createStaticAoTexture(kind: "wall" | "arcade_floor" | "road_curb"): THREE.CanvasTexture {
  const size = 512;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const c = canvas.getContext("2d")!;
  c.fillStyle = "#ffffff";
  c.fillRect(0, 0, size, size);

  if (kind === "wall") {
    // Ground contact AO at bottom + eave/slab AO at top
    const bot = c.createLinearGradient(0, size, 0, size * 0.72);
    bot.addColorStop(0, "rgb(78,78,78)");
    bot.addColorStop(0.35, "rgb(170,170,170)");
    bot.addColorStop(1, "rgb(255,255,255)");
    c.fillStyle = bot;
    c.fillRect(0, size * 0.72, size, size * 0.28);

    const top = c.createLinearGradient(0, 0, 0, size * 0.22);
    top.addColorStop(0, "rgb(88,88,88)");
    top.addColorStop(0.5, "rgb(195,195,195)");
    top.addColorStop(1, "rgb(255,255,255)");
    c.fillStyle = top;
    c.fillRect(0, 0, size, size * 0.22);
  } else if (kind === "arcade_floor") {
    // Arcade interior is deeper on +X (right UV), open sidewalk on -X (left UV)
    const g = c.createLinearGradient(0, 0, size, 0);
    g.addColorStop(0.0, "rgb(195,195,195)"); // curb edge contact
    g.addColorStop(0.08, "rgb(255,255,255)"); // open sidewalk
    g.addColorStop(0.34, "rgb(248,248,248)"); // drip line x=6.2
    g.addColorStop(0.45, "rgb(180,180,180)"); // under colonnade
    g.addColorStop(0.85, "rgb(122,122,122)"); // deep arcade
    g.addColorStop(1.0, "rgb(72,72,72)");     // shopfront wall base
    c.fillStyle = g;
    c.fillRect(0, 0, size, size);
  } else {
    // Curb gutter contact AO along left and right edges of road
    const l = c.createLinearGradient(0, 0, size * 0.14, 0);
    l.addColorStop(0, "rgb(108,108,108)");
    l.addColorStop(1, "rgb(255,255,255)");
    c.fillStyle = l;
    c.fillRect(0, 0, size * 0.14, size);

    const r = c.createLinearGradient(size, 0, size * 0.86, 0);
    r.addColorStop(0, "rgb(108,108,108)");
    r.addColorStop(1, "rgb(255,255,255)");
    c.fillStyle = r;
    c.fillRect(size * 0.86, 0, size * 0.14, size);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  return tex;
}

/**
 * Ensure geometry has uv2 attribute mirroring uv for aoMap support.
 */
function ensureUv2(geo: THREE.BufferGeometry): THREE.BufferGeometry {
  if (!geo.attributes.uv2 && geo.attributes.uv) {
    geo.setAttribute("uv2", geo.attributes.uv.clone());
  }
  return geo;
}

/**
 * Inject world-space wetness, Rain Shelter heightmap masking, puddles + optional planar reflection,
 * and optional height fog with solar Mie in-scattering into a MeshStandardMaterial.
 * Chained safely after any existing onBeforeCompile (e.g. CSM.setupMaterial).
 */
export function enhanceStandardMaterial(
  mat: THREE.MeshStandardMaterial,
  opts: {
    cacheTag: string;
    wettable?: boolean;
    porousDarken?: number;
    puddleCapable?: boolean;
    wetRoughness?: number;
    wetnessUniforms?: WetnessUniforms;
    heightFogUniforms?: HeightFogUniforms;
    enableHeightFog?: boolean;
  }
): void {
  const prevCompile = mat.onBeforeCompile;
  const prevKey = mat.customProgramCacheKey?.bind(mat);

  mat.customProgramCacheKey = () => {
    const base = prevKey ? prevKey() : "";
    return `${base}|${opts.cacheTag}|w${opts.wettable ? 1 : 0}|p${opts.puddleCapable ? 1 : 0}|hf${opts.enableHeightFog ? 1 : 0}`;
  };

  mat.onBeforeCompile = (shader, renderer) => {
    if (prevCompile) {
      prevCompile(shader, renderer);
    }

    if (opts.wetnessUniforms && opts.wettable) {
      shader.uniforms.uWetness = opts.wetnessUniforms.uWetness;
      shader.uniforms.uShelterMap = opts.wetnessUniforms.uShelterMap;
      shader.uniforms.uShelterMin = opts.wetnessUniforms.uShelterMin;
      shader.uniforms.uShelterSize = opts.wetnessUniforms.uShelterSize;
      shader.uniforms.uShelterMaxY = opts.wetnessUniforms.uShelterMaxY;
      shader.uniforms.uUseShelterMap = opts.wetnessUniforms.uUseShelterMap;
      shader.uniforms.uPlanarTex = opts.wetnessUniforms.uPlanarTex;
      shader.uniforms.uPlanarStrength = opts.wetnessUniforms.uPlanarStrength;
      shader.uniforms.uViewportSize = opts.wetnessUniforms.uViewportSize;
      shader.uniforms.uPuddleBoost = opts.wetnessUniforms.uPuddleBoost;
      shader.uniforms.uPorousDarken = { value: opts.porousDarken ?? 0.66 };
      shader.uniforms.uWetRoughness = { value: opts.wetRoughness ?? 0.14 };
      shader.uniforms.uPuddleCapable = { value: opts.puddleCapable ? 1.0 : 0.0 };
    }

    if (opts.heightFogUniforms && opts.enableHeightFog) {
      shader.uniforms.uHeightFogEnabled = opts.heightFogUniforms.uHeightFogEnabled;
      shader.uniforms.uHFogColor = opts.heightFogUniforms.uFogColor;
      shader.uniforms.uSunInscatterColor = opts.heightFogUniforms.uSunInscatterColor;
      shader.uniforms.uHFogSunDir = opts.heightFogUniforms.uSunDir;
      shader.uniforms.uHFogDensity = opts.heightFogUniforms.uFogDensity;
      shader.uniforms.uHFogHeightFalloff = opts.heightFogUniforms.uFogHeightFalloff;
      shader.uniforms.uHFogBaseHeight = opts.heightFogUniforms.uFogBaseHeight;
      shader.uniforms.uInscatterPower = opts.heightFogUniforms.uInscatterPower;
      shader.uniforms.uInscatterStrength = opts.heightFogUniforms.uInscatterStrength;
    }

    // Vertex: pass world position and world normal
    shader.vertexShader = shader.vertexShader
      .replace(
        "#include <common>",
        /* glsl */ `
        #include <common>
        varying vec3 vLabWorldPos;
        varying vec3 vLabWorldNormal;
        `
      )
      .replace(
        "#include <worldpos_vertex>",
        /* glsl */ `
        #include <worldpos_vertex>
        vec4 labWp = vec4( transformed, 1.0 );
        #ifdef USE_INSTANCING
          labWp = instanceMatrix * labWp;
        #endif
        labWp = modelMatrix * labWp;
        vLabWorldPos = labWp.xyz;
        vec3 labWn = objectNormal;
        #ifdef USE_INSTANCING
          labWn = mat3( instanceMatrix ) * labWn;
        #endif
        vLabWorldNormal = normalize( mat3( modelMatrix ) * labWn );
        `
      );

    // Fragment declarations
    let fragHeader = /* glsl */ `
      #include <common>
      varying vec3 vLabWorldPos;
      varying vec3 vLabWorldNormal;
    `;

    if (opts.wetnessUniforms && opts.wettable) {
      fragHeader += /* glsl */ `
        uniform float uWetness;
        uniform sampler2D uShelterMap;
        uniform vec2 uShelterMin;
        uniform vec2 uShelterSize;
        uniform float uShelterMaxY;
        uniform float uUseShelterMap;
        uniform sampler2D uPlanarTex;
        uniform float uPlanarStrength;
        uniform vec2 uViewportSize;
        uniform float uPuddleBoost;
        uniform float uPorousDarken;
        uniform float uWetRoughness;
        uniform float uPuddleCapable;

        float labHash21(vec2 p) {
          p = fract(p * vec2(123.34, 456.21));
          p += dot(p, p + 45.32);
          return fract(p.x * p.y);
        }
        float labNoise2(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          f = f * f * (3.0 - 2.0 * f);
          float a = labHash21(i);
          float b = labHash21(i + vec2(1.0, 0.0));
          float c = labHash21(i + vec2(0.0, 1.0));
          float d = labHash21(i + vec2(1.0, 1.0));
          return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
        }
        float labFbm(vec2 p) {
          float v = 0.0;
          float amp = 0.5;
          for (int i = 0; i < 4; i++) {
            v += amp * labNoise2(p);
            p = p * 2.04 + vec2(13.7, 7.3);
            amp *= 0.5;
          }
          return v;
        }
      `;
    }

    if (opts.heightFogUniforms && opts.enableHeightFog) {
      fragHeader += /* glsl */ `
        uniform float uHeightFogEnabled;
        uniform vec3 uHFogColor;
        uniform vec3 uSunInscatterColor;
        uniform vec3 uHFogSunDir;
        uniform float uHFogDensity;
        uniform float uHFogHeightFalloff;
        uniform float uHFogBaseHeight;
        uniform float uInscatterPower;
        uniform float uInscatterStrength;
      `;
    }

    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", fragHeader);

    if (opts.wetnessUniforms && opts.wettable) {
      // Compute shelter mask, local wetness & puddle mask right after color_fragment
      shader.fragmentShader = shader.fragmentShader
        .replace(
          "#include <color_fragment>",
          /* glsl */ `
          #include <color_fragment>
          float labLocalWet = 0.0;
          float labPuddle = 0.0;
          if (uWetness > 0.001) {
            float shelterMask = 0.0;
            if (uUseShelterMap > 0.5) {
              vec2 suv = (vLabWorldPos.xz - uShelterMin) / uShelterSize;
              suv.y = 1.0 - suv.y;
              if (suv.x >= 0.0 && suv.x <= 1.0 && suv.y >= 0.0 && suv.y <= 1.0) {
                // 3x3 soft PCF tap on shelter heightmap for natural drip-line transition (~0.25m)
                vec2 texel = 1.0 / vec2(256.0);
                float occ = 0.0;
                for (int ox = -1; ox <= 1; ox++) {
                  for (int oy = -1; oy <= 1; oy++) {
                    vec4 s = texture2D(uShelterMap, clamp(suv + vec2(float(ox), float(oy)) * texel * 1.15, 0.0, 1.0));
                    float roofY = s.r * uShelterMaxY;
                    occ += smoothstep(vLabWorldPos.y + 0.35, vLabWorldPos.y + 1.0, roofY);
                  }
                }
                shelterMask = occ / 9.0;
              }
            } else {
              // Analytic fallback shelter for Qilou arcade [x: 6.2..16.5, z: -16.2..14.8] below soffit y=4.15
              float inX = smoothstep(6.05, 6.42, vLabWorldPos.x) * (1.0 - smoothstep(16.2, 16.6, vLabWorldPos.x));
              float inZ = smoothstep(-16.2, -15.8, vLabWorldPos.z) * (1.0 - smoothstep(14.5, 14.9, vLabWorldPos.z));
              float underRoof = 1.0 - smoothstep(3.8, 4.3, vLabWorldPos.y);
              shelterMask = inX * inZ * underRoof;
            }
            float upness = clamp(vLabWorldNormal.y, 0.0, 1.0);
            // Vertical walls only dampen near splash zone or exposed faces; horizontal surfaces take full rain
            float faceRain = mix(0.45 * (1.0 - smoothstep(0.0, 3.2, vLabWorldPos.y)) + 0.32, 1.0, upness);
            labLocalWet = uWetness * (1.0 - shelterMask) * faceRain;

            // Porous darkening (0.60 - 0.80x)
            float darkMul = mix(1.0, uPorousDarken, labLocalWet);
            diffuseColor.rgb *= darkMul;

            // Flat puddle mask using multi-octave world-space FBM + gutter pooling near curbs
            // Tuned so ~40% forms crisp mirror puddles while ~60% showcases darkened wet porous asphalt/pavers
            if (uPuddleCapable > 0.5 && upness > 0.92 && labLocalWet > 0.05) {
              float nLarge = labFbm(vLabWorldPos.xz * 0.28 + vec2(1.4, -2.3));
              float nFine = labNoise2(vLabWorldPos.xz * 1.35 + vec2(-3.7, 5.2));
              // Natural pooling along road gutter (x~3.4), foreground road depression (x~1.0), and open sidewalk (x~5.1)
              float curbPool = exp(-pow((vLabWorldPos.x - 3.35) * 0.95, 2.0)) * 0.16
                             + exp(-pow((vLabWorldPos.x - 1.15) * 0.70, 2.0)) * 0.12
                             + exp(-pow((vLabWorldPos.x - 5.15) * 1.45, 2.0)) * 0.14;
              float puddleField = nLarge * 0.76 + nFine * 0.24 + curbPool + uPuddleBoost;
              labPuddle = smoothstep(0.57, 0.71, puddleField) * labLocalWet;
              // Standing water darkens underlying porous material slightly further
              diffuseColor.rgb *= mix(1.0, 0.72, labPuddle);
            }
          }
          `
        )
        .replace(
          "#include <roughnessmap_fragment>",
          /* glsl */ `
          #include <roughnessmap_fragment>
          if (labLocalWet > 0.001) {
            float dampRough = mix(roughnessFactor, uWetRoughness, labLocalWet);
            roughnessFactor = mix(dampRough, 0.025, labPuddle);
          }
          `
        )
        .replace(
          "#include <normal_fragment_maps>",
          /* glsl */ `
          #include <normal_fragment_maps>
          if (labPuddle > 0.01) {
            // Standing puddles flatten micro-bump into mirror-calm water level
            vec3 flatViewN = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
            normal = normalize(mix(normal, flatViewN, labPuddle * 0.94));
          }
          `
        )
        .replace(
          "#include <tonemapping_fragment>",
          /* glsl */ `
          if (labPuddle > 0.02 && uPlanarStrength > 0.001) {
            vec2 screenUv = gl_FragCoord.xy / max(uViewportSize, vec2(1.0));
            vec2 reflUv = vec2(screenUv.x, 1.0 - screenUv.y);
            // Subtle ripple perturbation on puddle reflection
            vec2 rOff = vec2(
              labNoise2(vLabWorldPos.xz * 4.5) - 0.5,
              labNoise2(vLabWorldPos.xz * 4.5 + vec2(7.1, 3.4)) - 0.5
            ) * 0.004 * (1.0 - labPuddle * 0.4);
            vec3 reflCol = texture2D(uPlanarTex, clamp(reflUv + rOff, 0.002, 0.998)).rgb;
            vec3 viewDirW = normalize(cameraPosition - vLabWorldPos);
            float ndv = clamp(viewDirW.y, 0.0, 1.0);
            // Schlick Fresnel for water (enhanced slightly at grazing pedestrian angles)
            float fresnel = 0.04 + 0.96 * pow(1.0 - ndv, 4.2);
            float reflWeight = clamp(labPuddle * uPlanarStrength * mix(0.42, 0.90, fresnel), 0.0, 0.90);
            gl_FragColor.rgb = mix(gl_FragColor.rgb, reflCol, reflWeight);
          }
          #include <tonemapping_fragment>
          `
        );
    }

    if (opts.heightFogUniforms && opts.enableHeightFog) {
      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <tonemapping_fragment>",
        /* glsl */ `
        if (uHeightFogEnabled > 0.5) {
          vec3 camToFrag = vLabWorldPos - cameraPosition;
          float dist = length(camToFrag);
          vec3 rayDir = camToFrag / max(dist, 0.0001);
          // Analytical exponential height fog integral (in linear HDR space before AgX!)
          float h0 = max(cameraPosition.y - uHFogBaseHeight, 0.0);
          float h1 = max(vLabWorldPos.y - uHFogBaseHeight, 0.0);
          float avgExp = 0.5 * (exp(-h0 * uHFogHeightFalloff) + exp(-h1 * uHFogHeightFalloff));
          float opticalDepth = uHFogDensity * dist * avgExp;
          float fogAmt = 1.0 - exp(-opticalDepth);
          // Mie solar in-scattering along sun direction
          float sunDot = max(dot(rayDir, normalize(uHFogSunDir)), 0.0);
          float inscatter = pow(sunDot, uInscatterPower) * uInscatterStrength;
          vec3 finalFogColor = mix(uHFogColor, uSunInscatterColor, clamp(inscatter, 0.0, 0.85));
          gl_FragColor.rgb = mix(gl_FragColor.rgb, finalFogColor, clamp(fogAmt, 0.0, 0.92));
        }
        #include <tonemapping_fragment>
        `
      );
    }
  };
  mat.needsUpdate = true;
}

/**
 * Build 8 varied procedural 3D coconut palms (curved ringed trunks + arched pinnate fronds + coconuts).
 * Exact deterministic coordinates mirrored in Blender exp_E1.py.
 */
export const COCONUT_PALM_SPECS: Array<{
  x: number;
  z: number;
  height: number;
  leanX: number;
  leanZ: number;
  yaw: number;
  seed: number;
}> = [
  { x: -6.2, z: 11.2, height: 9.6, leanX: -1.45, leanZ: 0.35, yaw: 0.3, seed: 11 },
  { x: -8.6, z: 7.4, height: 10.8, leanX: -1.85, leanZ: -0.25, yaw: 1.4, seed: 22 },
  { x: -5.8, z: 3.1, height: 8.2, leanX: -1.05, leanZ: 0.45, yaw: 2.5, seed: 33 },
  { x: -9.8, z: -0.8, height: 11.4, leanX: -2.15, leanZ: -0.40, yaw: 3.7, seed: 44 },
  { x: -6.4, z: -4.9, height: 9.2, leanX: -1.35, leanZ: 0.20, yaw: 4.8, seed: 55 },
  { x: -10.4, z: -8.6, height: 10.4, leanX: -1.95, leanZ: -0.55, yaw: 5.4, seed: 66 },
  { x: -6.1, z: -12.2, height: 8.8, leanX: -1.25, leanZ: 0.30, yaw: 0.9, seed: 77 },
  { x: -9.2, z: -15.6, height: 11.0, leanX: -1.75, leanZ: -0.35, yaw: 2.1, seed: 88 },
];

function mergeIndexedGeometries(geos: THREE.BufferGeometry[]): THREE.BufferGeometry {
  let totalVerts = 0;
  let totalIdx = 0;
  for (const g of geos) {
    totalVerts += g.attributes.position.count;
    totalIdx += g.index ? g.index.count : g.attributes.position.count;
  }
  const positions = new Float32Array(totalVerts * 3);
  const normals = new Float32Array(totalVerts * 3);
  const uvs = new Float32Array(totalVerts * 2);
  const indices = new Uint32Array(totalIdx);

  let vOffset = 0;
  let iOffset = 0;
  for (const g of geos) {
    const pos = g.attributes.position;
    const norm = g.attributes.normal;
    const uv = g.attributes.uv;
    positions.set(pos.array as Float32Array, vOffset * 3);
    if (norm) normals.set(norm.array as Float32Array, vOffset * 3);
    if (uv) uvs.set(uv.array as Float32Array, vOffset * 2);
    if (g.index) {
      const arr = g.index.array;
      for (let i = 0; i < arr.length; i++) {
        indices[iOffset + i] = arr[i] + vOffset;
      }
      iOffset += arr.length;
    } else {
      for (let i = 0; i < pos.count; i++) {
        indices[iOffset + i] = i + vOffset;
      }
      iOffset += pos.count;
    }
    vOffset += pos.count;
    g.dispose();
  }

  const merged = new THREE.BufferGeometry();
  merged.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  merged.setAttribute("normal", new THREE.BufferAttribute(normals, 3));
  merged.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  merged.setAttribute("uv2", new THREE.BufferAttribute(uvs.slice(), 2));
  merged.setIndex(new THREE.BufferAttribute(indices, 1));
  return merged;
}

function buildCoconutPalms(
  trunkMat: THREE.MeshStandardMaterial,
  frondMat: THREE.MeshStandardMaterial,
  coconutMat: THREE.MeshStandardMaterial
): THREE.Group {
  const group = new THREE.Group();
  group.name = "CoconutPalms_8";

  const trunkGeos: THREE.BufferGeometry[] = [];
  const frondGeos: THREE.BufferGeometry[] = [];
  const coconutGeos: THREE.BufferGeometry[] = [];

  for (const spec of COCONUT_PALM_SPECS) {
    const rand = mulberry32(spec.seed);
    const baseY = spec.x < -7.4 ? 0.06 : 0.12;
    const p0 = new THREE.Vector3(spec.x, baseY, spec.z);
    const p1 = new THREE.Vector3(
      spec.x + spec.leanX * 0.25,
      baseY + spec.height * 0.36,
      spec.z + spec.leanZ * 0.25
    );
    const p2 = new THREE.Vector3(
      spec.x + spec.leanX * 0.72,
      baseY + spec.height * 0.72,
      spec.z + spec.leanZ * 0.72
    );
    const p3 = new THREE.Vector3(
      spec.x + spec.leanX,
      baseY + spec.height,
      spec.z + spec.leanZ
    );
    const curve = new THREE.CatmullRomCurve3([p0, p1, p2, p3]);

    // Ringed tapered trunk tube
    const segs = 18;
    const radSegs = 9;
    const verts: number[] = [];
    const norms: number[] = [];
    const uvs: number[] = [];
    const idxs: number[] = [];
    const frames = curve.computeFrenetFrames(segs, false);

    for (let i = 0; i <= segs; i++) {
      const t = i / segs;
      const pt = curve.getPointAt(t);
      const N = frames.normals[i];
      const B = frames.binormals[i];
      const ringBump = 1.0 + 0.06 * Math.sin(t * Math.PI * 26.0);
      const radius = THREE.MathUtils.lerp(0.24, 0.125, Math.pow(t, 0.72)) * ringBump;
      for (let j = 0; j <= radSegs; j++) {
        const phi = (j / radSegs) * Math.PI * 2;
        const cosP = Math.cos(phi);
        const sinP = Math.sin(phi);
        const nx = N.x * cosP + B.x * sinP;
        const ny = N.y * cosP + B.y * sinP;
        const nz = N.z * cosP + B.z * sinP;
        verts.push(pt.x + nx * radius, pt.y + ny * radius, pt.z + nz * radius);
        norms.push(nx, ny, nz);
        uvs.push(j / radSegs, t * 6.0);
      }
    }
    const stride = radSegs + 1;
    for (let i = 0; i < segs; i++) {
      for (let j = 0; j < radSegs; j++) {
        const a = i * stride + j;
        const b = (i + 1) * stride + j;
        const c = (i + 1) * stride + j + 1;
        const d = i * stride + j + 1;
        idxs.push(a, b, d, b, c, d);
      }
    }
    const tGeo = new THREE.BufferGeometry();
    tGeo.setAttribute("position", new THREE.Float32BufferAttribute(verts, 3));
    tGeo.setAttribute("normal", new THREE.Float32BufferAttribute(norms, 3));
    tGeo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
    tGeo.setIndex(idxs);
    trunkGeos.push(tGeo);

    // Coconut cluster under crown
    const crown = p3.clone();
    for (let k = 0; k < 5; k++) {
      const ang = spec.yaw + (k / 5) * Math.PI * 2;
      const cg = new THREE.SphereGeometry(0.145, 8, 6);
      cg.scale(0.88, 1.15, 0.88);
      cg.translate(crown.x + Math.cos(ang) * 0.22, crown.y - 0.22, crown.z + Math.sin(ang) * 0.22);
      coconutGeos.push(cg);
    }

    // 15 arched pinnate fronds with individual V-angled leaflet ribbons
    const frondCount = 15;
    for (let f = 0; f < frondCount; f++) {
      const tier = f < 5 ? 0 : f < 11 ? 1 : 2; // upper, mid, drooping lower
      const az = spec.yaw + (f / frondCount) * Math.PI * 2 + (rand() - 0.5) * 0.25;
      const frondLen = (tier === 0 ? 2.55 : tier === 1 ? 3.25 : 2.95) * (0.92 + rand() * 0.16);
      const lift = tier === 0 ? 1.35 : tier === 1 ? 0.65 : -0.15;
      const droop = tier === 0 ? 0.85 : tier === 1 ? 1.65 : 2.25;

      const dirX = Math.cos(az);
      const dirZ = Math.sin(az);
      const sideX = -dirZ;
      const sideZ = dirX;

      // Central rachis strip + 13 pairs of pinnate leaflets
      const fVerts: number[] = [];
      const fNorms: number[] = [];
      const fUvs: number[] = [];
      const fIdxs: number[] = [];

      const leafPairs = 13;
      const archPoint = (u: number): THREE.Vector3 => {
        const horiz = u * frondLen;
        const dy = lift * Math.sin(u * Math.PI * 0.65) - droop * u * u;
        return new THREE.Vector3(crown.x + dirX * horiz, crown.y + dy, crown.z + dirZ * horiz);
      };

      // Thin rachis ribbon
      const rachisSegs = 8;
      for (let s = 0; s <= rachisSegs; s++) {
        const u = s / rachisSegs;
        const p = archPoint(u);
        const hw = THREE.MathUtils.lerp(0.055, 0.012, u);
        fVerts.push(p.x - sideX * hw, p.y, p.z - sideZ * hw);
        fVerts.push(p.x + sideX * hw, p.y, p.z + sideZ * hw);
        fNorms.push(0, 1, 0, 0, 1, 0);
        fUvs.push(0, u, 1, u);
      }
      for (let s = 0; s < rachisSegs; s++) {
        const i0 = s * 2;
        fIdxs.push(i0, i0 + 1, i0 + 2, i0 + 1, i0 + 3, i0 + 2);
      }

      // Pinnate leaflets on both sides
      for (let lp = 1; lp <= leafPairs; lp++) {
        const u = 0.14 + (lp / (leafPairs + 0.5)) * 0.84;
        const base = archPoint(u);
        const envelope = Math.sin(u * Math.PI);
        const leafLen = (0.52 + 0.58 * envelope) * (tier === 0 ? 0.88 : 1.0);
        const leafW = 0.068 * (0.65 + 0.35 * envelope);

        for (const side of [-1, 1]) {
          const sx = sideX * side;
          const sz = sideZ * side;
          // Sweep leaflet slightly forward along frond & droop downward at tip
          const mid = new THREE.Vector3(
            base.x + sx * leafLen * 0.52 + dirX * leafLen * 0.18,
            base.y + 0.04 - leafLen * 0.14,
            base.z + sz * leafLen * 0.52 + dirZ * leafLen * 0.18
          );
          const tip = new THREE.Vector3(
            base.x + sx * leafLen * 0.94 + dirX * leafLen * 0.34,
            base.y - leafLen * 0.46,
            base.z + sz * leafLen * 0.94 + dirZ * leafLen * 0.34
          );
          const baseIdx = fVerts.length / 3;
          fVerts.push(
            base.x - dirX * leafW * 0.5, base.y, base.z - dirZ * leafW * 0.5,
            base.x + dirX * leafW * 0.5, base.y, base.z + dirZ * leafW * 0.5,
            mid.x - dirX * leafW * 0.42, mid.y, mid.z - dirZ * leafW * 0.42,
            mid.x + dirX * leafW * 0.42, mid.y, mid.z + dirZ * leafW * 0.42,
            tip.x, tip.y, tip.z
          );
          const n = new THREE.Vector3(sx * 0.25, 0.94, sz * 0.25).normalize();
          for (let q = 0; q < 5; q++) {
            fNorms.push(n.x, n.y, n.z);
          }
          fUvs.push(0, 0, 1, 0, 0, 0.5, 1, 0.5, 0.5, 1);
          fIdxs.push(
            baseIdx, baseIdx + 1, baseIdx + 2,
            baseIdx + 1, baseIdx + 3, baseIdx + 2,
            baseIdx + 2, baseIdx + 3, baseIdx + 4
          );
        }
      }

      const fGeo = new THREE.BufferGeometry();
      fGeo.setAttribute("position", new THREE.Float32BufferAttribute(fVerts, 3));
      fGeo.setAttribute("normal", new THREE.Float32BufferAttribute(fNorms, 3));
      fGeo.setAttribute("uv", new THREE.Float32BufferAttribute(fUvs, 2));
      fGeo.setIndex(fIdxs);
      frondGeos.push(fGeo);
    }
  }

  const trunksMesh = new THREE.Mesh(mergeIndexedGeometries(trunkGeos), trunkMat);
  trunksMesh.name = "PalmTrunks_Merged";
  trunksMesh.castShadow = true;
  trunksMesh.receiveShadow = true;
  group.add(trunksMesh);

  const frondsMesh = new THREE.Mesh(mergeIndexedGeometries(frondGeos), frondMat);
  frondsMesh.name = "PalmFronds_Merged";
  frondsMesh.castShadow = true;
  frondsMesh.receiveShadow = true;
  group.add(frondsMesh);

  const coconutsMesh = new THREE.Mesh(mergeIndexedGeometries(coconutGeos), coconutMat);
  coconutsMesh.name = "PalmCoconuts_Merged";
  coconutsMesh.castShadow = true;
  coconutsMesh.receiveShadow = true;
  group.add(coconutsMesh);

  return group;
}

/**
 * Shallow-to-deep South China Sea water material (responds to sun direction, sky color, wind ripples & shoreline foam).
 */
function createTropicalWaterMaterial(): {
  material: THREE.ShaderMaterial;
  uniforms: WaterShaderUniforms;
} {
  const uniforms: WaterShaderUniforms = {
    uTime: { value: 0 },
    uSunDir: { value: new THREE.Vector3(0.3, 0.9, 0.2).normalize() },
    uSunColor: { value: new THREE.Color(1.0, 0.97, 0.92) },
    uSkyHorizon: { value: new THREE.Color(0.68, 0.80, 0.90) },
    uSkyZenith: { value: new THREE.Color(0.14, 0.36, 0.74) },
    uFogColor: { value: new THREE.Color(0.68, 0.80, 0.88) },
    uFogDensity: { value: 0.00055 },
    uOvercast: { value: 0.0 },
  };

  const material = new THREE.ShaderMaterial({
    uniforms: uniforms as unknown as Record<string, THREE.IUniform>,
    transparent: false,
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
      uniform vec3 uFogColor;
      uniform float uFogDensity;
      uniform float uOvercast;
      varying vec3 vWorldPos;

      float waveH(vec2 p, float t) {
        float w = 0.0;
        w += sin(p.x * 0.55 + p.y * 0.14 + t * 1.1) * 0.05;
        w += sin(p.x * 1.15 - p.y * 0.35 + t * 1.6) * 0.025;
        w += sin(p.x * 2.45 + p.y * 1.85 - t * 2.1) * 0.012;
        w += sin(p.x * 4.8 - p.y * 3.2 + t * 2.7) * 0.006;
        return w;
      }

      void main() {
        // Distance offshore from shoreline x = -22.5 (West is negative X)
        float distOffshore = max(-22.5 - vWorldPos.x, 0.0);
        vec2 p = vWorldPos.xz;
        float eps = 0.14;
        float hC = waveH(p, uTime);
        float hX = waveH(p + vec2(eps, 0.0), uTime);
        float hZ = waveH(p + vec2(0.0, eps), uTime);
        vec3 N = normalize(vec3((hC - hX) / eps, 1.0, (hC - hZ) / eps));

        vec3 V = normalize(cameraPosition - vWorldPos);
        vec3 L = normalize(uSunDir);
        vec3 R = reflect(-V, N);

        float ndv = clamp(dot(N, V), 0.0, 1.0);
        float fresnel = 0.02 + 0.98 * pow(1.0 - ndv, 4.8);

        // South China Sea turquoise shallow -> cobalt-teal deep absorption
        vec3 shallowCol = vec3(0.08, 0.32, 0.31);
        vec3 deepCol = vec3(0.015, 0.085, 0.145);
        float depthFactor = 1.0 - exp(-distOffshore * 0.032);
        vec3 waterBody = mix(shallowCol, deepCol, depthFactor);
        // Scale water absorption by sky/sun luminance
        float ambientLit = mix(0.45 + 0.55 * max(L.y, 0.08), 0.58, uOvercast);
        waterBody *= ambientLit;

        // Sky reflection
        float skyT = clamp(pow(max(R.y, 0.0), 0.55), 0.0, 1.0);
        vec3 skyRefl = mix(uSkyHorizon, uSkyZenith, skyT);

        vec3 col = mix(waterBody, skyRefl, clamp(fresnel * 0.92, 0.0, 0.92));

        // Crisp sun specular glitter path on sea
        if (uOvercast < 0.5) {
          vec3 H = normalize(L + V);
          float specBroad = pow(max(dot(N, H), 0.0), 48.0) * 0.45;
          float specTight = pow(max(dot(N, H), 0.0), 320.0) * 3.8;
          col += uSunColor * (specBroad + specTight) * max(L.y * 1.4, 0.18);
        }

        // Shoreline breaking foam bands near x = -22.5..-28
        float foamWave1 = sin(distOffshore * 1.65 - uTime * 1.35 + sin(vWorldPos.z * 0.18) * 1.4);
        float shoreMask = exp(-distOffshore * 0.24);
        float foam = smoothstep(0.35, 0.85, shoreMask + foamWave1 * 0.22 * shoreMask);
        vec3 foamCol = mix(vec3(0.68, 0.72, 0.74), vec3(0.82, 0.84, 0.85), max(L.y, 0.2));
        col = mix(col, foamCol * (0.45 + 0.55 * ambientLit), clamp(foam * 0.78, 0.0, 0.85));

        // Exponential distance fog matching scene atmosphere
        float camDist = length(vWorldPos - cameraPosition);
        float fogAmt = 1.0 - exp(-pow(camDist * uFogDensity * 1.35, 1.45));
        col = mix(col, uFogColor, clamp(fogAmt, 0.0, 0.92));

        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });

  return { material, uniforms };
}

/**
 * Helper to add a box mesh to a parent group with shadows and UV2 enabled.
 */
function addBox(
  parent: THREE.Object3D,
  name: string,
  pos: [number, number, number],
  size: [number, number, number],
  mat: THREE.Material,
  castShadow = true,
  receiveShadow = true
): THREE.Mesh {
  const geo = ensureUv2(new THREE.BoxGeometry(size[0], size[1], size[2]));
  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = name;
  mesh.position.set(pos[0], pos[1], pos[2]);
  mesh.castShadow = castShadow;
  mesh.receiveShadow = receiveShadow;
  parent.add(mesh);
  return mesh;
}

/**
 * Build the shared Round 1 composite stand-in scene for Experiment E (identical geometry across E1/E2/E3 and Blender E1):
 * - 30m+ coastal street with asphalt markings & curbs
 * - 2 multi-story Sanya Qilou buildings with real 3.4m deep colonnade arcade, recessed windows, balconies, AC units & signage
 * - 8 varied procedural 3D coconut palms
 * - Sandy beach slope + turquoise shallow-to-deep South China Sea
 * - Distant coastal horizon context blocks for aerial 92m view
 * - 4 standard calibration spheres + 1.75m human proxy (createCalibrationRig)
 */
export function buildCompositeScene(): CompositeSceneHandle {
  const root = new THREE.Group();
  root.name = "ExpE_CompositeStandInScene";

  const disposables: Array<{ dispose: () => void }> = [];
  const shelterCasters: THREE.Object3D[] = [];
  const allLitMaterials: THREE.MeshStandardMaterial[] = [];
  const wettableMaterials: CompositeSceneHandle["wettableMaterials"] = [];
  const heroStaticMaterials: THREE.MeshStandardMaterial[] = [];

  const dummyBlack = makeDummyTexture(0, 0, 0, 255);
  const dummyPlanar = makeDummyTexture(110, 145, 175, 255);
  disposables.push(dummyBlack, dummyPlanar);

  const wetnessUniforms: WetnessUniforms = {
    uWetness: { value: 0.0 },
    uShelterMap: { value: dummyBlack },
    uShelterMin: { value: new THREE.Vector2(-32, -32) },
    uShelterSize: { value: new THREE.Vector2(64, 64) },
    uShelterMaxY: { value: 24.0 },
    uUseShelterMap: { value: 0.0 },
    uPlanarTex: { value: dummyPlanar },
    uPlanarStrength: { value: 0.0 },
    uViewportSize: { value: new THREE.Vector2(1600, 900) },
    uPuddleBoost: { value: 0.0 },
  };

  const heightFogUniforms: HeightFogUniforms = {
    uHeightFogEnabled: { value: 0.0 },
    uFogColor: { value: new THREE.Color("#b9d4e6") },
    uSunInscatterColor: { value: new THREE.Color("#fff3dd") },
    uSunDir: { value: new THREE.Vector3(0.3, 0.9, 0.2).normalize() },
    uFogDensity: { value: 0.0012 },
    uFogHeightFalloff: { value: 0.035 },
    uFogBaseHeight: { value: 0.0 },
    uInscatterPower: { value: 6.0 },
    uInscatterStrength: { value: 0.35 },
  };

  // --- Textures ---
  const asphaltTex = createAsphaltTextures();
  const paverTex = createSidewalkPaverTextures();
  const creamPlasterTex = createPlasterTexture("#d6ccb8", "#7d7261", 301);
  const ochrePlasterTex = createPlasterTexture("#c4a889", "#6e553e", 302);
  const sandTex = createSandTexture();
  disposables.push(
    asphaltTex.map, asphaltTex.roughnessMap, asphaltTex.bumpMap,
    paverTex.map, paverTex.roughnessMap, paverTex.bumpMap,
    creamPlasterTex.map, creamPlasterTex.bumpMap,
    ochrePlasterTex.map, ochrePlasterTex.bumpMap,
    sandTex
  );

  // --- Shared PBR Materials (calibrated linear albedos for AgX) ---
  const registerMat = (
    mat: THREE.MeshStandardMaterial,
    opts?: { wettable?: boolean; porousDarken?: number; puddleCapable?: boolean; wetRoughness?: number; heroStatic?: boolean }
  ) => {
    allLitMaterials.push(mat);
    disposables.push(mat);
    if (opts?.wettable) {
      wettableMaterials.push({
        material: mat,
        porousDarken: opts.porousDarken ?? 0.68,
        puddleCapable: opts.puddleCapable ?? false,
        wetRoughness: opts.wetRoughness ?? 0.14,
      });
    }
    if (opts?.heroStatic) {
      heroStaticMaterials.push(mat);
    }
    return mat;
  };

  const roadMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_RoadAsphalt",
      map: asphaltTex.map,
      roughnessMap: asphaltTex.roughnessMap,
      bumpMap: asphaltTex.bumpMap,
      bumpScale: 0.015,
      roughness: 0.92,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.62, puddleCapable: true, wetRoughness: 0.13, heroStatic: true }
  );

  const sidewalkMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_SidewalkArcadePaver",
      map: paverTex.map,
      roughnessMap: paverTex.roughnessMap,
      bumpMap: paverTex.bumpMap,
      bumpScale: 0.012,
      roughness: 0.88,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.66, puddleCapable: true, wetRoughness: 0.15, heroStatic: true }
  );

  const curbMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_CurbGranite",
      color: new THREE.Color().setRGB(0.36, 0.35, 0.33, THREE.LinearSRGBColorSpace),
      roughness: 0.85,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.66, puddleCapable: false, wetRoughness: 0.16, heroStatic: true }
  );

  const plasterCreamMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_QilouPlasterCream",
      map: creamPlasterTex.map,
      bumpMap: creamPlasterTex.bumpMap,
      bumpScale: 0.015,
      roughness: 0.88,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.72, puddleCapable: false, wetRoughness: 0.24, heroStatic: true }
  );

  const plasterOchreMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_QilouPlasterOchre",
      map: ochrePlasterTex.map,
      bumpMap: ochrePlasterTex.bumpMap,
      bumpScale: 0.015,
      roughness: 0.88,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.72, puddleCapable: false, wetRoughness: 0.24, heroStatic: true }
  );

  const trimStoneMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_QilouTrimStone",
      color: new THREE.Color().setRGB(0.64, 0.60, 0.53, THREE.LinearSRGBColorSpace),
      roughness: 0.82,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.74, puddleCapable: false, wetRoughness: 0.22, heroStatic: true }
  );

  const arcadeCeilingMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_ArcadeCeiling",
      color: new THREE.Color().setRGB(0.42, 0.40, 0.36, THREE.LinearSRGBColorSpace),
      roughness: 0.90,
      metalness: 0.0,
    }),
    { heroStatic: true }
  );

  const shutterWoodMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_ShutterWood",
      color: new THREE.Color().setRGB(0.14, 0.08, 0.05, THREE.LinearSRGBColorSpace),
      roughness: 0.74,
      metalness: 0.0,
    }),
    { heroStatic: true }
  );

  const windowGlassMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_WindowGlass",
      color: new THREE.Color().setRGB(0.03, 0.05, 0.07, THREE.LinearSRGBColorSpace),
      roughness: 0.08,
      metalness: 0.15,
    })
  );

  const shopWarmInteriorMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_ShopInteriorWarm",
      color: new THREE.Color().setRGB(0.24, 0.19, 0.14, THREE.LinearSRGBColorSpace),
      emissive: new THREE.Color().setRGB(0.22, 0.14, 0.06, THREE.LinearSRGBColorSpace),
      emissiveIntensity: 0.45,
      roughness: 0.85,
      metalness: 0.0,
    })
  );

  const darkMetalMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_DarkMetalRailing",
      color: new THREE.Color().setRGB(0.07, 0.08, 0.09, THREE.LinearSRGBColorSpace),
      roughness: 0.42,
      metalness: 0.72,
    })
  );

  const acBodyMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_ACUnitBody",
      color: new THREE.Color().setRGB(0.58, 0.57, 0.54, THREE.LinearSRGBColorSpace),
      roughness: 0.52,
      metalness: 0.25,
    })
  );

  const signRedMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_ShopSignRed",
      color: new THREE.Color().setRGB(0.42, 0.08, 0.06, THREE.LinearSRGBColorSpace),
      roughness: 0.48,
      metalness: 0.05,
    })
  );

  const signTealMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_ShopSignTeal",
      color: new THREE.Color().setRGB(0.06, 0.24, 0.26, THREE.LinearSRGBColorSpace),
      roughness: 0.48,
      metalness: 0.05,
    })
  );

  const tactileYellowMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_TactilePaving",
      color: new THREE.Color().setRGB(0.52, 0.40, 0.10, THREE.LinearSRGBColorSpace),
      roughness: 0.84,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.72, puddleCapable: true, wetRoughness: 0.18 }
  );

  const sandMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_BeachSand",
      map: sandTex,
      roughness: 0.94,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.65, puddleCapable: false, wetRoughness: 0.26 }
  );

  const vergeGrassMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_CoastalGrass",
      color: new THREE.Color().setRGB(0.11, 0.19, 0.07, THREE.LinearSRGBColorSpace),
      roughness: 0.92,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.74, puddleCapable: false, wetRoughness: 0.35 }
  );

  const palmTrunkMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_PalmTrunk",
      color: new THREE.Color().setRGB(0.24, 0.19, 0.15, THREE.LinearSRGBColorSpace),
      roughness: 0.90,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.72, puddleCapable: false, wetRoughness: 0.34 }
  );

  const palmFrondMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_PalmFrond",
      color: new THREE.Color().setRGB(0.10, 0.24, 0.06, THREE.LinearSRGBColorSpace),
      roughness: 0.56,
      metalness: 0.0,
      side: THREE.DoubleSide,
    }),
    { wettable: true, porousDarken: 0.84, puddleCapable: false, wetRoughness: 0.22 }
  );

  const coconutMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_CoconutFruit",
      color: new THREE.Color().setRGB(0.17, 0.21, 0.06, THREE.LinearSRGBColorSpace),
      roughness: 0.65,
      metalness: 0.0,
    })
  );

  const contextBlockMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_ContextBuildings",
      color: new THREE.Color().setRGB(0.50, 0.48, 0.44, THREE.LinearSRGBColorSpace),
      roughness: 0.88,
      metalness: 0.0,
    })
  );

  // =========================================================================
  // 1. ROADWAY, CROSSWALK, CURBS & EAST SIDEWALK / QILOU ARCADE FLOOR
  // =========================================================================
  const roadGeo = ensureUv2(new THREE.PlaneGeometry(8.4, 240, 16, 48));
  roadGeo.rotateX(-Math.PI / 2);
  const roadMesh = new THREE.Mesh(roadGeo, roadMat);
  roadMesh.name = "CoastalRoad_Asphalt";
  roadMesh.position.set(0, 0, 0);
  roadMesh.receiveShadow = true;
  root.add(roadMesh);
  disposables.push(roadGeo);

  // Zebra crosswalk stripes near z = 1.6m
  const stripeMat = registerMat(
    new THREE.MeshStandardMaterial({
      name: "Mat_CrosswalkPaint",
      color: new THREE.Color().setRGB(0.68, 0.67, 0.64, THREE.LinearSRGBColorSpace),
      roughness: 0.84,
      metalness: 0.0,
    }),
    { wettable: true, porousDarken: 0.72, puddleCapable: true, wetRoughness: 0.14 }
  );
  for (let i = 0; i < 6; i++) {
    const sx = -3.1 + i * 1.24;
    addBox(root, `Crosswalk_${i}`, [sx, 0.004, 1.6], [0.55, 0.008, 2.8], stripeMat, false, true);
  }

  // East sidewalk (x: 4.2 -> 6.2 open) + Qilou Arcade floor (x: 6.2 -> 9.8 sheltered!)
  // Continuous single surface from x=4.2 to x=9.8 (width 5.6m, center x=7.0m) at y=0.14m
  const eastWalkGeo = ensureUv2(new THREE.BoxGeometry(5.6, 0.14, 240));
  const sidewalkMesh = new THREE.Mesh(eastWalkGeo, sidewalkMat);
  sidewalkMesh.name = "EastSidewalk_And_QilouArcadeFloor";
  sidewalkMesh.position.set(7.0, 0.07, 0);
  sidewalkMesh.receiveShadow = true;
  root.add(sidewalkMesh);
  disposables.push(eastWalkGeo);

  // East curb granite edge at x = 4.28m
  addBox(root, "EastCurb", [4.28, 0.075, 0], [0.22, 0.15, 240], curbMat, true, true);
  // Tactile paving strip (盲道) along open sidewalk at x = 5.25m
  addBox(root, "TactilePavingStrip", [5.25, 0.144, 0], [0.34, 0.008, 48], tactileYellowMat, false, true);

  // West promenade sidewalk (x: -7.2 -> -4.2) at y=0.12m
  addBox(root, "WestPromenade", [-5.7, 0.06, 0], [3.0, 0.12, 240], sidewalkMat, false, true);
  addBox(root, "WestCurb", [-4.28, 0.065, 0], [0.22, 0.13, 240], curbMat, true, true);

  // Coastal grassy sandy verge (x: -10.5 -> -7.2)
  addBox(root, "WestVerge", [-8.85, 0.04, 0], [3.3, 0.08, 240], vergeGrassMat, false, true);

  // Distant east backing ground under urban context blocks (x: 9.8 -> 180)
  addBox(root, "EastUrbanGround", [94.9, 0.06, 0], [170.2, 0.12, 260], sidewalkMat, false, true);

  // =========================================================================
  // 2. SANDY BEACH SLOPE & SHALLOW SOUTH CHINA SEA (x < -10.5)
  // =========================================================================
  const beachGeo = ensureUv2(new THREE.PlaneGeometry(52, 460, 26, 20));
  beachGeo.rotateX(-Math.PI / 2);
  const bPos = beachGeo.attributes.position;
  for (let i = 0; i < bPos.count; i++) {
    const lx = bPos.getX(i); // -26 .. +26 -> world x = -36.5 + lx (-62.5 .. -10.5)
    const wx = -36.5 + lx;
    const wz = bPos.getZ(i);
    // Gentle slope from y = +0.10 at x = -10.5 down through y = -0.22 at x = -22.5 to seabed y = -3.8 at x = -62.5
    const t = THREE.MathUtils.clamp((-10.5 - wx) / 52.0, 0, 1);
    const dune = Math.sin(wz * 0.09) * 0.04 * (1 - t);
    const wy = 0.10 - 0.32 * Math.min(1, t * 4.3) - 3.6 * Math.max(0, t - 0.23) + dune;
    bPos.setY(i, wy);
  }
  beachGeo.computeVertexNormals();
  const beachMesh = new THREE.Mesh(beachGeo, sandMat);
  beachMesh.name = "SanyaBay_BeachSlope";
  beachMesh.position.set(-36.5, 0, 0);
  beachMesh.receiveShadow = true;
  root.add(beachMesh);
  disposables.push(beachGeo);

  // Shallow-to-deep sea plane at y = -0.22m
  const { material: waterMat, uniforms: waterUniforms } = createTropicalWaterMaterial();
  const waterGeo = new THREE.PlaneGeometry(580, 700, 1, 1);
  waterGeo.rotateX(-Math.PI / 2);
  const waterMesh = new THREE.Mesh(waterGeo, waterMat);
  waterMesh.name = "SouthChinaSea_Water";
  waterMesh.position.set(-311.5, -0.22, 0);
  root.add(waterMesh);
  disposables.push(waterGeo, waterMat);

  // =========================================================================
  // 3. TWO DETAILED QILOU BUILDINGS WITH REAL 3.4m DEEP ARCADE (x: 6.2..16.5)
  // =========================================================================
  function buildQilouBuilding(cfg: {
    name: string;
    zMin: number;
    zMax: number;
    floors: number;
    wallMat: THREE.MeshStandardMaterial;
    signMat: THREE.MeshStandardMaterial;
    pillarCount: number;
    hasShutters: boolean;
  }) {
    const bGroup = new THREE.Group();
    bGroup.name = cfg.name;
    const lenZ = cfg.zMax - cfg.zMin;
    const midZ = (cfg.zMin + cfg.zMax) * 0.5;
    const arcadeH = 4.15;
    const floorH = 3.25;
    const upperFloors = cfg.floors - 1;
    const upperH = upperFloors * floorH;
    const totalH = arcadeH + upperH;

    // 3a. Ground-floor recessed shopfront volume (x: 9.6 -> 16.5, y: 0.14 -> 4.15)
    // Leaves x: 6.2 -> 9.6 completely open as a real 3.4m-deep pedestrian Qilou arcade!
    addBox(bGroup, `${cfg.name}_GroundCore`, [13.05, 0.14 + (arcadeH - 0.14) * 0.5, midZ], [6.9, arcadeH - 0.14, lenZ], cfg.wallMat);

    // Recessed shop doors & illuminated windows along x = 9.6m
    const bayCount = cfg.pillarCount - 1;
    const baySpan = lenZ / bayCount;
    for (let bi = 0; bi < bayCount; bi++) {
      const bz = cfg.zMin + (bi + 0.5) * baySpan;
      // Shop frame + warm recessed interior glass
      addBox(bGroup, `${cfg.name}_ShopFrame_${bi}`, [9.56, 1.85, bz], [0.16, 3.1, baySpan * 0.68], shutterWoodMat);
      addBox(bGroup, `${cfg.name}_ShopGlass_${bi}`, [9.62, 1.85, bz], [0.06, 2.75, baySpan * 0.58], shopWarmInteriorMat, false, false);
      // Horizontal transom bar
      addBox(bGroup, `${cfg.name}_ShopTransom_${bi}`, [9.52, 2.72, bz], [0.14, 0.10, baySpan * 0.64], trimStoneMat);
      // Hanging Qilou signboard under the arcade ceiling (x = 7.45m, y = 3.42m)
      if (bi % 2 === 0) {
        addBox(bGroup, `${cfg.name}_Sign_${bi}`, [7.55, 3.38, bz], [1.15, 0.42, 0.10], cfg.signMat);
      }
    }

    // 3b. Qilou Colonnade Pillars along x = 6.45m (standing on sidewalk y = 0.14m -> 4.15m)
    for (let pi = 0; pi < cfg.pillarCount; pi++) {
      const pz = cfg.zMin + 0.45 + (pi / (cfg.pillarCount - 1)) * (lenZ - 0.9);
      // Plinth base
      addBox(bGroup, `${cfg.name}_Plinth_${pi}`, [6.45, 0.46, pz], [0.62, 0.64, 0.62], trimStoneMat);
      // Column shaft
      addBox(bGroup, `${cfg.name}_Pillar_${pi}`, [6.45, 2.28, pz], [0.48, 3.05, 0.48], cfg.wallMat);
      // Capital
      addBox(bGroup, `${cfg.name}_Capital_${pi}`, [6.45, 3.92, pz], [0.64, 0.24, 0.64], trimStoneMat);
    }

    // Arcade spandrel beam + overhang ceiling soffit (x: 6.12 -> 9.65, y: 4.08 -> 4.35)
    // THIS OVERHANGING SLAB SHELTERS THE ARCADE FLOOR FROM RAIN!
    const soffit = addBox(
      bGroup,
      `${cfg.name}_ArcadeSoffitSlab`,
      [7.88, 4.18, midZ],
      [3.56, 0.26, lenZ + 0.16],
      arcadeCeilingMat
    );
    shelterCasters.push(soffit);

    // Front lintel molding beam along x = 6.18m
    addBox(bGroup, `${cfg.name}_FrontLintel`, [6.18, 4.24, midZ], [0.22, 0.36, lenZ + 0.14], trimStoneMat);

    // 3c. Upper floors overhanging the arcade (x: 6.2 -> 16.5, y: 4.30 -> totalH)
    const upperCore = addBox(
      bGroup,
      `${cfg.name}_UpperMass`,
      [11.35, arcadeH + upperH * 0.5, midZ],
      [10.3, upperH, lenZ],
      cfg.wallMat
    );
    shelterCasters.push(upperCore);

    // Horizontal cornice bands & parapet roofline
    for (let fl = 1; fl <= upperFloors; fl++) {
      const fy = arcadeH + fl * floorH;
      const band = addBox(bGroup, `${cfg.name}_Cornice_${fl}`, [6.08, fy, midZ], [0.36, 0.18, lenZ + 0.18], trimStoneMat);
      shelterCasters.push(band);
    }
    // Parapet wall on roof
    const parapet = addBox(bGroup, `${cfg.name}_Parapet`, [6.32, totalH + 0.58, midZ], [0.34, 1.16, lenZ], trimStoneMat);
    shelterCasters.push(parapet);
    addBox(bGroup, `${cfg.name}_RoofSlab`, [11.35, totalH + 0.12, midZ], [10.3, 0.24, lenZ], arcadeCeilingMat);
    // Rooftop water tank / stair penthouse silhouette
    addBox(bGroup, `${cfg.name}_Penthouse`, [13.2, totalH + 1.35, midZ + 1.5], [3.6, 2.5, 4.2], cfg.wallMat);

    // 3d. Upper floor recessed windows, cantilevered balconies, shutters & AC outdoor units!
    for (let fl = 0; fl < upperFloors; fl++) {
      const baseFloorY = arcadeH + fl * floorH;
      for (let bi = 0; bi < bayCount; bi++) {
        const bz = cfg.zMin + (bi + 0.5) * baySpan;
        const isBalconyBay = (bi + fl) % 2 === 0;

        // Window surround molding protruding cleanly at x = 6.15m
        addBox(bGroup, `${cfg.name}_WinHead_${fl}_${bi}`, [6.14, baseFloorY + 2.58, bz], [0.22, 0.14, 1.62], trimStoneMat);
        addBox(bGroup, `${cfg.name}_WinSill_${fl}_${bi}`, [6.12, baseFloorY + 0.88, bz], [0.24, 0.12, 1.62], trimStoneMat);
        // Side jambs creating real shadow reveal
        addBox(bGroup, `${cfg.name}_WinJambL_${fl}_${bi}`, [6.15, baseFloorY + 1.73, bz - 0.74], [0.20, 1.62, 0.14], trimStoneMat);
        addBox(bGroup, `${cfg.name}_WinJambR_${fl}_${bi}`, [6.15, baseFloorY + 1.73, bz + 0.74], [0.20, 1.62, 0.14], trimStoneMat);
        // Dark reflective window glass recessed slightly into wall
        addBox(bGroup, `${cfg.name}_WinGlass_${fl}_${bi}`, [6.19, baseFloorY + 1.73, bz], [0.06, 1.54, 1.32], windowGlassMat, false, false);
        // Central vertical & horizontal mullions
        addBox(bGroup, `${cfg.name}_MullionV_${fl}_${bi}`, [6.15, baseFloorY + 1.73, bz], [0.08, 1.54, 0.06], shutterWoodMat);
        addBox(bGroup, `${cfg.name}_MullionH_${fl}_${bi}`, [6.15, baseFloorY + 2.15, bz], [0.08, 0.06, 1.32], shutterWoodMat);

        // Louvered wooden shutters on Building 2
        if (cfg.hasShutters) {
          addBox(bGroup, `${cfg.name}_ShutterL_${fl}_${bi}`, [6.10, baseFloorY + 1.73, bz - 0.96], [0.08, 1.58, 0.34], shutterWoodMat);
          addBox(bGroup, `${cfg.name}_ShutterR_${fl}_${bi}`, [6.10, baseFloorY + 1.73, bz + 0.96], [0.08, 1.58, 0.34], shutterWoodMat);
        }

        // Cantilevered tropical balcony with railing
        if (isBalconyBay) {
          const balcSlab = addBox(
            bGroup,
            `${cfg.name}_BalcSlab_${fl}_${bi}`,
            [5.72, baseFloorY + 0.12, bz],
            [0.98, 0.16, 2.35],
            trimStoneMat
          );
          shelterCasters.push(balcSlab);
          // Front railing top bar & posts
          addBox(bGroup, `${cfg.name}_RailTop_${fl}_${bi}`, [5.28, baseFloorY + 1.05, bz], [0.06, 0.06, 2.32], darkMetalMat);
          addBox(bGroup, `${cfg.name}_RailMid_${fl}_${bi}`, [5.28, baseFloorY + 0.62, bz], [0.04, 0.04, 2.32], darkMetalMat);
          for (const rz of [-1.12, -0.56, 0.0, 0.56, 1.12]) {
            addBox(bGroup, `${cfg.name}_RailPost_${fl}_${bi}_${rz}`, [5.28, baseFloorY + 0.60, bz + rz], [0.04, 0.92, 0.04], darkMetalMat);
          }
          // Side railing bars
          addBox(bGroup, `${cfg.name}_RailSideL_${fl}_${bi}`, [5.72, baseFloorY + 1.05, bz - 1.14], [0.92, 0.06, 0.06], darkMetalMat);
          addBox(bGroup, `${cfg.name}_RailSideR_${fl}_${bi}`, [5.72, baseFloorY + 1.05, bz + 1.14], [0.92, 0.06, 0.06], darkMetalMat);
        }

        // Wall-mounted AC outdoor unit on L-brackets next to window/balcony
        if ((bi + fl) % 2 === 1) {
          const acZ = bz + baySpan * 0.36;
          const acY = baseFloorY + 0.92;
          addBox(bGroup, `${cfg.name}_AC_${fl}_${bi}`, [5.95, acY, acZ], [0.44, 0.58, 0.80], acBodyMat);
          // Dark fan grille recess
          addBox(bGroup, `${cfg.name}_ACFan_${fl}_${bi}`, [5.72, acY, acZ - 0.12], [0.04, 0.38, 0.38], darkMetalMat);
          // Mounting brackets
          addBox(bGroup, `${cfg.name}_ACBrk1_${fl}_${bi}`, [5.98, acY - 0.32, acZ - 0.28], [0.46, 0.04, 0.04], darkMetalMat);
          addBox(bGroup, `${cfg.name}_ACBrk2_${fl}_${bi}`, [5.98, acY - 0.32, acZ + 0.28], [0.46, 0.04, 0.04], darkMetalMat);
        }
      }
    }

    root.add(bGroup);
  }

  // Building 1 (South): 4-story warm cream Qilou shophouse/apartment
  buildQilouBuilding({
    name: "Qilou_South_4F",
    zMin: -0.8,
    zMax: 14.8,
    floors: 4,
    wallMat: plasterCreamMat,
    signMat: signRedMat,
    pillarCount: 5,
    hasShutters: false,
  });

  // Building 2 (North): 3-story weathered ochre Qilou shophouse with shutters
  buildQilouBuilding({
    name: "Qilou_North_3F",
    zMin: -16.2,
    zMax: -1.6,
    floors: 3,
    wallMat: plasterOchreMat,
    signMat: signTealMat,
    pillarCount: 5,
    hasShutters: true,
  });

  // =========================================================================
  // 4. DISTANT URBAN CONTEXT BLOCKS (for cohesive 92m aerial & horizon haze)
  // =========================================================================
  const ctxGroup = new THREE.Group();
  ctxGroup.name = "DistantUrbanContext";
  const ctxSpecs: Array<[number, number, number, number, number, number]> = [
    [13.5, 9.0, 29.0, 12.0, 18.0, 20.0],
    [14.5, 11.5, 56.0, 13.0, 23.0, 24.0],
    [14.0, 7.5, -31.0, 12.0, 15.0, 22.0],
    [16.0, 13.0, -60.0, 14.0, 26.0, 26.0],
    [34.0, 14.0, 8.0, 16.0, 28.0, 22.0],
    [36.0, 10.5, -24.0, 16.0, 21.0, 24.0],
    [38.0, 16.5, 42.0, 18.0, 33.0, 28.0],
    [62.0, 19.0, -10.0, 20.0, 38.0, 32.0],
    [65.0, 15.0, 34.0, 20.0, 30.0, 28.0],
    [64.0, 22.0, -52.0, 20.0, 44.0, 30.0],
  ];
  for (let i = 0; i < ctxSpecs.length; i++) {
    const [cx, cy, cz, sx, sy, sz] = ctxSpecs[i];
    addBox(ctxGroup, `ContextBlock_${i}`, [cx, cy, cz], [sx, sy, sz], contextBlockMat, true, true);
  }
  root.add(ctxGroup);

  // =========================================================================
  // 5. 8 PROCEDURAL 3D COCONUT PALMS
  // =========================================================================
  const palms = buildCoconutPalms(palmTrunkMat, palmFrondMat, coconutMat);
  root.add(palms);

  // =========================================================================
  // 6. CALIBRATION RIG (4 STANDARD SPHERES + 1.75m HUMAN PROXY)
  // =========================================================================
  // Spheres sit at z = 6.5, x in [-0.375, +2.775], y = 0.35 -> crystal clear in eye & drive!
  // Human proxy stands at x = 4.8, y = 0.14, z = 5.2 on open sidewalk right outside Qilou arcade!
  const calRig = createCalibrationRig({
    sphereRadius: 0.35,
    sphereSpacing: 1.05,
    sphereCenterY: 0.35,
    includeHuman: true,
    humanPosition: [3.6, 0.14, -1.3],
    includeVehicle: false,
  });
  calRig.position.set(1.2, 0.0, 6.5);
  root.add(calRig);

  // Register calibration & human materials in allLitMaterials ONLY for CSM shadow receiving (NOT wettable!)
  calRig.traverse((obj) => {
    if (obj instanceof THREE.Mesh && obj.material instanceof THREE.MeshStandardMaterial) {
      if (!allLitMaterials.includes(obj.material)) {
        allLitMaterials.push(obj.material);
      }
    }
  });

  const sceneBounds = new THREE.Box3(
    new THREE.Vector3(-42, -2, -40),
    new THREE.Vector3(36, 20, 40)
  );

  // Batch static architectural boxes by material to slash draw calls (~270 -> ~28 calls)
  // while preserving roadMesh, sidewalkMesh, waterMesh, palms, and calibration rig intact.
  const keepSeparate = new Set<THREE.Object3D>([roadMesh, sidewalkMesh, waterMesh, beachMesh, palms, calRig]);
  const shelterSet = new Set<THREE.Object3D>(shelterCasters);
  const buckets = new Map<
    string,
    {
      mat: THREE.Material;
      castShadow: boolean;
      receiveShadow: boolean;
      isShelter: boolean;
      geos: THREE.BufferGeometry[];
    }
  >();
  const toRemove: THREE.Mesh[] = [];

  root.updateMatrixWorld(true);
  root.traverse((obj) => {
    if (!(obj instanceof THREE.Mesh)) return;
    // Skip objects that belong to keepSeparate subtrees
    let cur: THREE.Object3D | null = obj;
    while (cur) {
      if (keepSeparate.has(cur)) return;
      cur = cur.parent;
    }
    const mat = obj.material as THREE.Material;
    const isShelter = shelterSet.has(obj);
    const key = `${mat.uuid}|${obj.castShadow ? 1 : 0}|${obj.receiveShadow ? 1 : 0}|${isShelter ? 1 : 0}`;
    let b = buckets.get(key);
    if (!b) {
      b = { mat, castShadow: obj.castShadow, receiveShadow: obj.receiveShadow, isShelter, geos: [] };
      buckets.set(key, b);
    }
    const cloned = obj.geometry.clone();
    cloned.applyMatrix4(obj.matrixWorld);
    b.geos.push(cloned);
    toRemove.push(obj);
  });

  for (const m of toRemove) {
    m.parent?.remove(m);
    m.geometry.dispose();
  }
  shelterCasters.length = 0;

  let batchIdx = 0;
  for (const b of buckets.values()) {
    const mergedGeo = mergeIndexedGeometries(b.geos);
    const mesh = new THREE.Mesh(mergedGeo, b.mat);
    mesh.name = `StaticBatch_${batchIdx++}`;
    mesh.castShadow = b.castShadow;
    mesh.receiveShadow = b.receiveShadow;
    root.add(mesh);
    if (b.isShelter) {
      shelterCasters.push(mesh);
    }
  }

  // Estimate procedural texture VRAM (RGBA8 + mipmaps ~1.33x):
  // 6x 1024^2 (~24MB * 1.33 = 32MB) + 5x 512^2 (~5MB * 1.33 = 6.7MB) ~= 38.7 MB
  const estimatedTextureMb = 38.7;

  return {
    root,
    shelterCasters,
    allLitMaterials,
    wettableMaterials,
    heroStaticMaterials,
    wetnessUniforms,
    heightFogUniforms,
    waterUniforms,
    waterMesh,
    roadMesh,
    sidewalkMesh,
    sceneBounds,
    estimatedTextureMb,
    dispose() {
      root.traverse((obj) => {
        if (obj instanceof THREE.Mesh) {
          obj.geometry?.dispose();
        }
      });
      for (const d of disposables) {
        d.dispose();
      }
    },
  };
}
