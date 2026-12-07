import * as THREE from "three";
import { applyStandardLight, type StandardLightHandle } from "../../core/standardLight";
import type { LightPresetName } from "../../core/types";

// ============================================================================
// 1. Exact Smooth Vector Coastline (Cubic Bezier + C1 Asymptotic Extension)
//    Matches art-lab/blender/exp_C_common.py 1:1
//    Three.js coords: East=+X (land), West=-X (open ocean), Up=+Y, North=-Z
// ============================================================================

const P0_X = -20.0;
const P1_X = 10.0;
const P2_X = 12.0;
const P3_X = -12.0;

export function coastX(z: number): number {
  if (z >= -160.0 && z <= 160.0) {
    const t = (z + 160.0) / 320.0;
    const omt = 1.0 - t;
    return (
      omt * omt * omt * P0_X +
      3.0 * omt * omt * t * P1_X +
      3.0 * omt * t * t * P2_X +
      t * t * t * P3_X
    );
  }
  if (z > 160.0) {
    const d = z - 160.0;
    return P3_X - 0.225 * 140.0 * (1.0 - Math.exp(-d / 140.0));
  }
  const d = -160.0 - z;
  return P0_X - 0.28125 * 140.0 * (1.0 - Math.exp(-d / 140.0));
}

export function coastSlope(z: number): number {
  if (z >= -160.0 && z <= 160.0) {
    const t = (z + 160.0) / 320.0;
    const omt = 1.0 - t;
    const dxdt =
      3.0 * omt * omt * (P1_X - P0_X) +
      6.0 * omt * t * (P2_X - P1_X) +
      3.0 * t * t * (P3_X - P2_X);
    return dxdt / 320.0;
  }
  if (z > 160.0) {
    return -0.225 * Math.exp(-(z - 160.0) / 140.0);
  }
  return 0.28125 * Math.exp(-(-160.0 - z) / 140.0);
}

function smin(a: number, b: number, k: number): number {
  const h = Math.max(k - Math.abs(a - b), 0.0) / k;
  return Math.min(a, b) - h * h * k * 0.25;
}

function sdEllipseApprox(x: number, z: number, cx: number, cz: number, rx: number, rz: number): number {
  const dx = (x - cx) / rx;
  const dz = (z - cz) / rz;
  const k0 = Math.hypot(dx, dz);
  if (k0 < 1e-6) return -Math.min(rx, rz);
  const k1 = Math.hypot(dx / rx, dz / rz);
  return (k0 * (k0 - 1.0)) / Math.max(1e-6, k1);
}

function sdCapsule2D(
  px: number,
  pz: number,
  ax: number,
  az: number,
  bx: number,
  bz: number,
  r: number
): number {
  const pax = px - ax;
  const paz = pz - az;
  const bax = bx - ax;
  const baz = bz - az;
  const h = Math.max(0.0, Math.min(1.0, (pax * bax + paz * baz) / (bax * bax + baz * baz)));
  return Math.hypot(pax - bax * h, paz - baz * h) - r;
}

/**
 * Signed distance to the rocky headland promontory (negative inside rocks, positive in water).
 */
export function headlandSdf(x: number, z: number): number {
  const dSpine = sdCapsule2D(x, z, -4.0, -70.0, -40.0, -64.0, 10.5);
  const dTip = sdEllipseApprox(x, z, -44.0, -63.0, 11.0, 8.8);
  const dNorth = sdEllipseApprox(x, z, -24.0, -79.0, 15.0, 10.5);
  const dSouthShelf = sdEllipseApprox(x, z, -19.0, -54.0, 9.5, 6.8);
  const dStack1 = Math.hypot(x - -56.0, z - -71.0) - 4.4;
  const dStack2 = Math.hypot(x - -50.5, z - -53.5) - 3.1;

  let d = smin(dSpine, dTip, 4.0);
  d = smin(d, dNorth, 4.5);
  d = smin(d, dSouthShelf, 3.5);
  d = Math.min(d, dStack1);
  d = Math.min(d, dStack2);
  return d;
}

/**
 * Signed distance from smooth sandy beach curve:
 * > 0 seaward (toward -X), < 0 landward (toward +X).
 */
export function beachSignedDist(x: number, z: number): number {
  const cx = coastX(z);
  const slope = coastSlope(z);
  return (cx - x) / Math.hypot(1.0, slope);
}

/**
 * Combined coastal SDF (beach + rocky headland):
 * > 0 in open water, <= 0 on land/rocks.
 */
export function coastSdf(x: number, z: number): number {
  const sb = beachSignedDist(x, z);
  const sh = headlandSdf(x, z);
  return smin(sb, sh, 4.2);
}

/**
 * Continuous analytical bathymetry:
 * 0m -> 8.0m smoothly over 150m offshore, asymptotically deepening to ~26m.
 */
export function waterDepthFromSdf(s: number): number {
  if (s <= 0.0) return 0.0;
  if (s <= 150.0) {
    return 0.045 * s + 0.000056 * s * s;
  }
  return 8.01 + 18.0 * (1.0 - Math.exp((-0.0618 * (s - 150.0)) / 18.0));
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0.0, Math.min(1.0, (x - edge0) / (edge1 - edge0)));
  return t * t * (3.0 - 2.0 * t);
}

/**
 * Terrain + seabed height y(x, z) in meters (mean sea level y = 0.0).
 */
export function terrainHeight(x: number, z: number): number {
  const sb = beachSignedDist(x, z);
  const sh = headlandSdf(x, z);
  const sCombined = smin(sb, sh, 4.2);

  let y: number;
  if (sCombined > 0.0) {
    const depth = waterDepthFromSdf(sCombined);
    y = -depth;
  } else {
    const u = Math.max(0.0, -sb);
    if (u <= 19.0) {
      const r = u / 19.0;
      const p = 0.85 * r + 1.3 * r * r - 1.15 * r * r * r;
      y = 1.25 * p;
      // Subtle organic wind-blown dry sand micro-undulation above swash zone
      const dryMask = smoothstep(4.6, 8.5, u) * (1.0 - smoothstep(16.0, 19.0, u));
      y += dryMask * 0.045 * Math.sin(z * 0.24 + x * 0.45) * Math.cos(z * 0.11 - x * 0.22);
    } else if (u <= 38.0) {
      y = 1.25;
    } else {
      const hillRise = smoothstep(38.0, 210.0, u);
      const ridge =
        0.55 +
        0.3 * Math.sin(z * 0.014 + 0.7) +
        0.15 * Math.cos(z * 0.031 - u * 0.018);
      y = 1.25 + 16.0 * hillRise * ridge;
    }
  }

  // Lift terrain base under the rocky headland footprint so boulders sit solidly
  if (sh < 2.0) {
    const rockFoot = smoothstep(2.0, -6.5, sh);
    const rockNoise =
      0.35 * Math.sin(x * 0.31 + z * 0.27) + 0.22 * Math.cos(x * 0.57 - z * 0.43);
    const rockY = rockFoot * (3.6 + 1.2 * smoothstep(-4.0, -11.0, sh)) + rockFoot * rockNoise;
    y = Math.max(y, rockY - 0.18);
  }
  return y;
}

// ============================================================================
// 2. Coastal Distance-Field Texture Baker (512x512 RGBA Float/HalfFloat)
//    R = signed coastal distance (m), G = depth (m), B = rock proximity [0..1],
//    A = beach u_land (m, positive inland)
// ============================================================================

export const SDF_BOUNDS = {
  minX: -190.0,
  maxX: 66.0,
  minZ: -220.0,
  maxZ: 220.0,
};

export function createCoastalSdfTexture(size = 512): THREE.DataTexture {
  const data = new Float32Array(size * size * 4);
  const dx = (SDF_BOUNDS.maxX - SDF_BOUNDS.minX) / (size - 1);
  const dz = (SDF_BOUNDS.maxZ - SDF_BOUNDS.minZ) / (size - 1);

  for (let iy = 0; iy < size; iy++) {
    const z = SDF_BOUNDS.minZ + iy * dz;
    for (let ix = 0; ix < size; ix++) {
      const x = SDF_BOUNDS.minX + ix * dx;
      const sb = beachSignedDist(x, z);
      const sh = headlandSdf(x, z);
      const sc = smin(sb, sh, 4.2);
      const depth = waterDepthFromSdf(sc);
      const rockProx = 1.0 - smoothstep(-1.0, 14.0, sh);
      const idx = (iy * size + ix) * 4;
      data[idx + 0] = sc;
      data[idx + 1] = depth;
      data[idx + 2] = rockProx;
      data[idx + 3] = -sb;
    }
  }

  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat, THREE.FloatType);
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  return tex;
}

// ============================================================================
// 3. Procedural Tileable Water Normal Maps (Zero external download, 512x512)
// ============================================================================

export function createTileableWaveNormalTexture(size = 512, seed = 1, octaves = 5): THREE.DataTexture {
  const heights = new Float32Array(size * size);

  // Deterministic pseudo-random wave components with exact integer frequencies -> 100% seamless tile
  let s = seed * 1664525 + 1013904223;
  const rand = () => {
    s = (s * 1664525 + 1013904223) >>> 0;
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
    const numDirs = 5;
    for (let d = 0; d < numDirs; d++) {
      const ang = (d / numDirs) * Math.PI + rand() * 0.55;
      const f = baseFreq * (0.85 + rand() * 0.45);
      const kx = Math.round(Math.cos(ang) * f);
      const ky = Math.round(Math.sin(ang) * f);
      if (kx === 0 && ky === 0) continue;
      comps.push({
        kx,
        ky,
        phase: rand() * Math.PI * 2,
        amp: 1.0 / Math.pow(Math.hypot(kx, ky), 1.35),
      });
    }
  }

  const invSize = (Math.PI * 2) / size;
  for (let y = 0; y < size; y++) {
    const vy = y * invSize;
    for (let x = 0; x < size; x++) {
      const vx = x * invSize;
      let h = 0.0;
      for (let i = 0; i < comps.length; i++) {
        const c = comps[i];
        h += Math.sin(c.kx * vx + c.ky * vy + c.phase) * c.amp;
      }
      heights[y * size + x] = h;
    }
  }

  const rgba = new Uint8Array(size * size * 4);
  const strength = 2.6;
  for (let y = 0; y < size; y++) {
    const ym = (y - 1 + size) & (size - 1);
    const yp = (y + 1) & (size - 1);
    for (let x = 0; x < size; x++) {
      const xm = (x - 1 + size) & (size - 1);
      const xp = (x + 1) & (size - 1);
      const dhdx = (heights[y * size + xp] - heights[y * size + xm]) * strength;
      const dhdy = (heights[yp * size + x] - heights[ym * size + x]) * strength;
      let nx = -dhdx;
      let ny = -dhdy;
      let nz = 1.0;
      const len = Math.hypot(nx, ny, nz);
      nx /= len;
      ny /= len;
      nz /= len;
      const idx = (y * size + x) * 4;
      rgba[idx + 0] = Math.round((nx * 0.5 + 0.5) * 255);
      rgba[idx + 1] = Math.round((ny * 0.5 + 0.5) * 255);
      rgba[idx + 2] = Math.round((nz * 0.5 + 0.5) * 255);
      rgba[idx + 3] = 255;
    }
  }

  const tex = new THREE.DataTexture(rgba, size, size, THREE.RGBAFormat, THREE.UnsignedByteType);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = true;
  tex.needsUpdate = true;
  return tex;
}

// ============================================================================
// 4. CC0 Texture Set Loader (from V1 read-only /assets/textures/)
// ============================================================================

export interface CoastalTextures {
  sandAlbedo: THREE.Texture;
  sandNormal: THREE.Texture;
  sandRoughness: THREE.Texture;
  rockAlbedo: THREE.Texture;
  rockNormal: THREE.Texture;
  rockRoughness: THREE.Texture;
  asphaltAlbedo: THREE.Texture;
  asphaltNormal: THREE.Texture;
  asphaltRoughness: THREE.Texture;
  concreteAlbedo: THREE.Texture;
  grassAlbedo: THREE.Texture;
  barkAlbedo: THREE.Texture;
  dispose: () => void;
}

export async function loadCoastalTextures(renderer: THREE.WebGLRenderer): Promise<CoastalTextures> {
  const loader = new THREE.TextureLoader();
  const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const loaded: THREE.Texture[] = [];

  const loadTex = (url: string, isSRGB: boolean, repeatX = 1, repeatY = 1) =>
    new Promise<THREE.Texture>((resolve, reject) => {
      loader.load(
        url,
        (tex) => {
          tex.colorSpace = isSRGB ? THREE.SRGBColorSpace : THREE.NoColorSpace;
          tex.wrapS = THREE.RepeatWrapping;
          tex.wrapT = THREE.RepeatWrapping;
          tex.repeat.set(repeatX, repeatY);
          tex.anisotropy = maxAniso;
          tex.needsUpdate = true;
          loaded.push(tex);
          resolve(tex);
        },
        undefined,
        reject
      );
    });

  const [
    sandAlbedo,
    sandNormal,
    sandRoughness,
    rockAlbedo,
    rockNormal,
    rockRoughness,
    asphaltAlbedo,
    asphaltNormal,
    asphaltRoughness,
    concreteAlbedo,
    grassAlbedo,
    barkAlbedo,
  ] = await Promise.all([
    loadTex("/assets/textures/coastal_sand/albedo.jpg", true, 1, 1),
    loadTex("/assets/textures/coastal_sand/normal.jpg", false, 1, 1),
    loadTex("/assets/textures/coastal_sand/roughness.jpg", false, 1, 1),
    loadTex("/assets/textures/coastal_rock/albedo.jpg", true, 3, 3),
    loadTex("/assets/textures/coastal_rock/normal.jpg", false, 3, 3),
    loadTex("/assets/textures/coastal_rock/roughness.jpg", false, 3, 3),
    loadTex("/assets/textures/asphalt_road/albedo.jpg", true, 2, 48),
    loadTex("/assets/textures/asphalt_road/normal.jpg", false, 2, 48),
    loadTex("/assets/textures/asphalt_road/roughness.jpg", false, 2, 48),
    loadTex("/assets/textures/weathered_concrete/albedo.jpg", true, 2, 40),
    loadTex("/assets/textures/tropical_grass/albedo.jpg", true, 1, 1),
    loadTex("/assets/textures/palm_bark/albedo.jpg", true, 1, 4),
  ]);

  return {
    sandAlbedo,
    sandNormal,
    sandRoughness,
    rockAlbedo,
    rockNormal,
    rockRoughness,
    asphaltAlbedo,
    asphaltNormal,
    asphaltRoughness,
    concreteAlbedo,
    grassAlbedo,
    barkAlbedo,
    dispose() {
      for (const t of loaded) t.dispose();
    },
  };
}

// ============================================================================
// 5. Adaptive High-Density Coastal Terrain + Seabed Mesh
//    Extra dense near waterline (0.6m spacing) so shoreline & wet sand are silky smooth!
// ============================================================================

export function buildAdaptiveAxis(points: Array<[number, number]>): number[] {
  const vals: number[] = [];
  for (let i = 0; i < points.length - 1; i++) {
    const [a, stepA] = points[i];
    const [b] = points[i + 1];
    const dist = Math.abs(b - a);
    const n = Math.max(1, Math.round(dist / stepA));
    for (let k = 0; k < n; k++) {
      vals.push(a + ((b - a) * k) / n);
    }
  }
  vals.push(points[points.length - 1][0]);
  return vals;
}

export function createCoastalTerrainGeometry(): THREE.BufferGeometry {
  // Non-uniform X grid: ultra-dense across surf/swash/beach [-55..+35], expanding cleanly to [-840..+520]
  const xs = buildAdaptiveAxis([
    [-840, 45],
    [-340, 16],
    [-160, 5.0],
    [-70, 1.8],
    [-25, 0.8],
    [22, 0.7],
    [45, 2.5],
    [120, 8.0],
    [520, 35.0],
  ]);
  // Non-uniform Z grid: dense across 320m main bay [-180..+180], expanding cleanly to [-840..+840]
  const zs = buildAdaptiveAxis([
    [-840, 45],
    [-320, 14],
    [-180, 2.6],
    [180, 2.6],
    [320, 14],
    [840, 45],
  ]);

  const nx = xs.length;
  const nz = zs.length;
  const count = nx * nz;
  const positions = new Float32Array(count * 3);
  const uvs = new Float32Array(count * 2);
  // Custom vertex attribute aCoast: (s_beach, s_combined, depth, u_land)
  const coastAttr = new Float32Array(count * 4);

  for (let iz = 0; iz < nz; iz++) {
    const z = zs[iz];
    for (let ix = 0; ix < nx; ix++) {
      const x = xs[ix];
      const y = terrainHeight(x, z);
      const sb = beachSignedDist(x, z);
      const sh = headlandSdf(x, z);
      const sc = smin(sb, sh, 4.2);
      const depth = waterDepthFromSdf(sc);
      const i = iz * nx + ix;
      positions[i * 3 + 0] = x;
      positions[i * 3 + 1] = y;
      positions[i * 3 + 2] = z;
      uvs[i * 2 + 0] = x * 0.14;
      uvs[i * 2 + 1] = z * 0.14;
      coastAttr[i * 4 + 0] = sb;
      coastAttr[i * 4 + 1] = sc;
      coastAttr[i * 4 + 2] = depth;
      coastAttr[i * 4 + 3] = Math.max(0.0, -sb);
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
      // Upward-facing (+Y) winding in Three.js (+X right, +Z towards viewer)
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
  geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  geo.setAttribute("aCoast", new THREE.BufferAttribute(coastAttr, 4));
  geo.setIndex(new THREE.BufferAttribute(indices, 1));
  geo.computeVertexNormals();
  return geo;
}

// ============================================================================
// 6. Custom Terrain Shader Material (Dry Sand -> Glossy 4.2m Wet Swash Band
//    -> Underwater Seabed Sand + Optional Projected Caustics for C2 + Grass Hills)
// ============================================================================

export interface TerrainUniforms {
  uTime: { value: number };
  uSunDir: { value: THREE.Vector3 };
  uSunColor: { value: THREE.Color };
  uSkyHorizon: { value: THREE.Color };
  uSkyZenith: { value: THREE.Color };
  uFogColor: { value: THREE.Color };
  uFogDensity: { value: number };
  uIsDusk: { value: number };
  uCausticsStrength: { value: number };
  uStylized: { value: number };
  uSwashAmp: { value: number };
  uSandAlbedo: { value: THREE.Texture };
  uSandNormal: { value: THREE.Texture };
  uGrassAlbedo: { value: THREE.Texture };
  uRockAlbedo: { value: THREE.Texture };
}

export function createCoastalTerrainMaterial(
  textures: CoastalTextures,
  options: { causticsStrength?: number; stylized?: number } = {}
): { material: THREE.ShaderMaterial; uniforms: TerrainUniforms } {
  const uniforms: TerrainUniforms = {
    uTime: { value: 0 },
    uSunDir: { value: new THREE.Vector3(0.3, 0.94, 0.17).normalize() },
    uSunColor: { value: new THREE.Color(1.0, 0.97, 0.92) },
    uSkyHorizon: { value: new THREE.Color(0.58, 0.78, 0.92) },
    uSkyZenith: { value: new THREE.Color(0.14, 0.36, 0.78) },
    uFogColor: { value: new THREE.Color("#b9d4e6") },
    uFogDensity: { value: 0.00055 },
    uIsDusk: { value: 0.0 },
    uCausticsStrength: { value: options.causticsStrength ?? 0.0 },
    uStylized: { value: options.stylized ?? 0.0 },
    uSwashAmp: { value: 0.65 },
    uSandAlbedo: { value: textures.sandAlbedo },
    uSandNormal: { value: textures.sandNormal },
    uGrassAlbedo: { value: textures.grassAlbedo },
    uRockAlbedo: { value: textures.rockAlbedo },
  };

  const material = new THREE.ShaderMaterial({
    uniforms: uniforms as unknown as Record<string, THREE.IUniform>,
    vertexShader: /* glsl */ `
      attribute vec4 aCoast;
      varying vec3 vWorldPos;
      varying vec3 vWorldNormal;
      varying vec4 vCoast;
      varying vec2 vUv;

      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        vWorldNormal = normalize(mat3(modelMatrix) * normal);
        vCoast = aCoast;
        vUv = uv;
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
      uniform float uIsDusk;
      uniform float uCausticsStrength;
      uniform float uStylized;
      uniform float uSwashAmp;
      uniform sampler2D uSandAlbedo;
      uniform sampler2D uSandNormal;
      uniform sampler2D uGrassAlbedo;
      uniform sampler2D uRockAlbedo;

      varying vec3 vWorldPos;
      varying vec3 vWorldNormal;
      varying vec4 vCoast;
      varying vec2 vUv;

      float hash21(vec2 p) {
        p = fract(p * vec2(234.34, 435.345));
        p += dot(p, p + 34.23);
        return fract(p.x * p.y);
      }

      float noise2D(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        float a = hash21(i);
        float b = hash21(i + vec2(1.0, 0.0));
        float c = hash21(i + vec2(0.0, 1.0));
        float d = hash21(i + vec2(1.0, 1.0));
        return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
      }

      // Dual-layer Voronoi/sine seabed caustics pattern projected along sun rays
      float causticsPattern(vec2 p, float t) {
        vec2 uv1 = p * 0.58 + vec2(t * 0.35, t * 0.22);
        vec2 uv2 = p * 0.74 + vec2(-t * 0.28, t * 0.31);
        float c1 = abs(sin(uv1.x + sin(uv1.y * 1.4 + t * 0.6)) * cos(uv1.y + cos(uv1.x * 1.3 - t * 0.5)));
        float c2 = abs(sin(uv2.x * 1.2 - cos(uv2.y * 1.5 - t * 0.7)) * cos(uv2.y * 1.1 + sin(uv2.x * 1.4 + t * 0.4)));
        float ridge = 1.0 - min(c1, c2);
        return pow(clamp(ridge, 0.0, 1.0), 4.5);
      }

      void main() {
        vec3 N = normalize(vWorldNormal);
        vec3 V = normalize(cameraPosition - vWorldPos);
        vec3 L = normalize(uSunDir);

        float sb = vCoast.x;       // beach signed dist (>0 sea, <0 land)
        float sc = vCoast.y;       // combined SDF (beach + headland)
        float depth = vCoast.z;    // water depth >0
        float uLand = max(0.0, -sb);

        // Multi-scale CC0 sand texture (break UV tiling with macro modulation)
        vec2 uvFine = vWorldPos.xz * 0.26;
        vec2 uvMacro = vWorldPos.xz * 0.045;
        vec3 sandTexFine = texture2D(uSandAlbedo, uvFine).rgb;
        vec3 sandTexMacro = texture2D(uSandAlbedo, uvMacro).rgb;
        // Bright warm Sanya cream-gold coral sand tint (matches sanya_bay_01.jpg)
        vec3 drySand = mix(sandTexFine, sandTexMacro, 0.38) * vec3(1.22, 1.06, 0.84);
        if (uStylized > 0.5) {
          drySand = mix(drySand, vec3(0.78, 0.65, 0.45), 0.36);
        }

        // Sand micro-normal perturbation
        vec3 nMap = texture2D(uSandNormal, uvFine * 1.3).xyz * 2.0 - 1.0;
        vec3 microN = normalize(vec3(N.x + nMap.x * 0.24, N.y, N.z + nMap.y * 0.24));

        // ------------------------------------------------------------------
        // Wet Sand Swash Zone: 2-6m wide (nominal ~4.2m + animated swash runup)
        // ------------------------------------------------------------------
        float scallop = 0.48 * sin(vWorldPos.z * 0.14 + 0.6) + 0.26 * noise2D(vWorldPos.xz * 0.18);
        float swashWave = sin(uTime * 0.85 - vWorldPos.z * 0.045) * 0.5 + 0.5;
        float wetOuterEdge = 4.25 + scallop + uSwashAmp * 0.35 * swashWave;
        // Smooth yet clearly readable transition from wet (1.0) to dry (0.0) around uLand = 4.2m
        float wetness = 1.0 - smoothstep(wetOuterEdge - 0.85, wetOuterEdge + 0.55, uLand);
        // Active freshly washed film (glossiest inner 2.8m oscillating with swash)
        float swashEdge = 1.65 + 1.4 * pow(swashWave, 1.5) + scallop * 0.6;
        float swashFilm = (1.0 - smoothstep(swashEdge - 0.5, swashEdge + 0.32, uLand)) * smoothstep(-0.3, 0.1, uLand);

        // Darken wet sand (realistic internal reflection darkening -> rich amber-ochre wet sand)
        vec3 wetSand = drySand * vec3(0.41, 0.36, 0.31);
        vec3 albedo = mix(drySand, wetSand, wetness * 0.94);

        // Backshore tropical grass & hillside past coastal road (uLand > 36m) — dual-scale anti-tiling!
        float grassMask = smoothstep(35.0, 40.5, uLand);
        if (grassMask > 0.001) {
          vec2 gUv1 = vWorldPos.xz * 0.042;
          vec2 gUv2 = (mat2(0.8, 0.6, -0.6, 0.8) * vWorldPos.xz) * 0.017;
          vec3 g1 = texture2D(uGrassAlbedo, gUv1).rgb;
          vec3 g2 = texture2D(uGrassAlbedo, gUv2).rgb;
          float macroVar = noise2D(vWorldPos.xz * 0.014) * 0.6 + noise2D(vWorldPos.xz * 0.038) * 0.4;
          vec3 grassTex = mix(g1, g2, 0.52) * mix(vec3(0.32, 0.56, 0.24), vec3(0.54, 0.70, 0.34), macroVar);
          albedo = mix(albedo, grassTex, grassMask);
        }

        // Rocky headland footing transition
        float rockMask = smoothstep(1.35, 2.35, vWorldPos.y) * (1.0 - smoothstep(35.0, 48.0, uLand));
        if (rockMask > 0.001 && vWorldPos.z < -38.0 && vWorldPos.z > -105.0) {
          vec3 rockTex = texture2D(uRockAlbedo, vWorldPos.xz * 0.14).rgb * vec3(0.75, 0.72, 0.68);
          albedo = mix(albedo, rockTex, rockMask * 0.88);
        }

        // Underwater seabed ripples & warm sunlit sand floor
        float underwater = smoothstep(-0.08, 0.18, sc);
        vec3 seabedSand = drySand * vec3(0.84, 0.86, 0.78);
        albedo = mix(albedo, seabedSand, underwater);

        // Wet sand flattens micro-roughness into mirror-like water film
        vec3 surfN = normalize(mix(microN, N, clamp(wetness * 0.75 + swashFilm * 0.25, 0.0, 0.95)));
        float roughness = mix(0.88, 0.14, wetness);
        roughness = mix(roughness, 0.055, swashFilm);
        if (grassMask > 0.5) roughness = 0.92;

        // Direct + Hemisphere Sky Diffuse Lighting
        float NdotL = max(dot(surfN, L), 0.0);
        vec3 hemiSky = mix(uSkyHorizon, uSkyZenith, 0.45) * (0.42 + 0.58 * clamp(surfN.y, 0.0, 1.0));
        vec3 sunLight = uSunColor * (uIsDusk > 0.5 ? 2.4 : 3.2);
        vec3 color = albedo * (hemiSky * 0.82 + sunLight * NdotL * 0.78);

        // Projected Underwater Seabed Caustics (Active in C2!)
        if (uCausticsStrength > 0.01 && depth > 0.03 && depth < 7.5) {
          vec2 refractShift = L.xz / max(0.25, L.y) * depth * 0.45;
          float caust = causticsPattern(vWorldPos.xz - refractShift, uTime);
          float depthFade = smoothstep(0.03, 0.25, depth) * (1.0 - smoothstep(2.2, 6.8, depth));
          vec3 caustTint = mix(vec3(0.75, 1.0, 0.95), vec3(1.0, 0.75, 0.42), uIsDusk);
          color += caustTint * caust * depthFade * uCausticsStrength * (0.55 + 0.45 * NdotL);
        }

        // Wet Sand Glossy Sky & Sun Specular Reflection (gives realistic wet swash sheen + sunset reflection!)
        if (wetness > 0.02 && underwater < 0.85) {
          vec3 H = normalize(L + V);
          float NdotV = max(dot(surfN, V), 0.001);
          float NdotH = max(dot(surfN, H), 0.0);
          float F0 = 0.025;
          float fresnel = F0 + (1.0 - F0) * pow(1.0 - NdotV, 5.0);
          vec3 R = reflect(-V, surfN);
          vec3 envRefl = mix(uSkyHorizon, uSkyZenith, pow(clamp(R.y, 0.0, 1.0), 0.55));
          float alpha = max(0.035, roughness * roughness);
          float a2 = alpha * alpha;
          float denom = NdotH * NdotH * (a2 - 1.0) + 1.0;
          float D = a2 / (3.14159265 * denom * denom + 1e-5);
          vec3 sunSpec = uSunColor * D * fresnel * (uIsDusk > 0.5 ? 1.45 : 0.42) * NdotL;
          float wetFactor = wetness * (1.0 - underwater);
          color = mix(color, envRefl * 0.95, clamp(fresnel * wetFactor * (0.62 + 0.32 * swashFilm), 0.0, 0.82));
          color += sunSpec * wetFactor;
        }

        // Exponential Atmospheric Fog + Seamless Distant Horizon Mist (matches water & Preetham sky!)
        float dist = length(cameraPosition - vWorldPos);
        vec3 viewHoriz = normalize(vec3(-V.x, 0.015, -V.z));
        float horizSun = max(dot(viewHoriz, normalize(vec3(L.x, 0.015, L.z))), 0.0);
        vec3 skyMist = uIsDusk > 0.5
          ? mix(vec3(0.72, 0.62, 0.60), vec3(1.0, 0.80, 0.62), pow(horizSun, 3.0))
          : vec3(0.76, 0.83, 0.88);
        float fogFactor = 1.0 - exp(-(uFogDensity * dist * 0.85) * (uFogDensity * dist * 0.85));
        float horizonFade = smoothstep(380.0, 780.0, dist);
        color = mix(color, skyMist, clamp(max(fogFactor, horizonFade), 0.0, 1.0));

        // Keep deep underwater seabed dark blue-navy so it never reads as tan from aerial
        if (depth > 6.0) {
          color = mix(color, vec3(0.01, 0.05, 0.14), smoothstep(6.0, 12.0, depth));
        }

        gl_FragColor = vec4(color, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });

  return { material, uniforms };
}

// ============================================================================
// 7. Rocky Headland (礁石岬角) — Stratified Faceted Coastal Boulders & Sea Stacks
// ============================================================================

function seededRand(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function createSculptedBoulderGeometry(
  rx: number,
  ry: number,
  rz: number,
  seed: number,
  detail = 3
): THREE.BufferGeometry {
  const geo = new THREE.IcosahedronGeometry(1.0, detail);
  const pos = geo.attributes.position as THREE.BufferAttribute;
  const rand = seededRand(seed);
  const ph1 = rand() * 6.28;
  const ph2 = rand() * 6.28;
  const ph3 = rand() * 6.28;

  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    // Stratified granite coastal rock ledges + angular facets
    const n1 = Math.sin(v.x * 3.1 + ph1) * Math.cos(v.z * 2.8 + ph2);
    const n2 = Math.sin(v.y * 5.2 + v.x * 2.3 + ph3) * 0.45;
    const strata = Math.sin(v.y * 9.0 + ph1) * 0.08;
    const scale = 1.0 + 0.19 * n1 + 0.11 * n2 + strata;
    let x = v.x * rx * scale;
    let y = v.y * ry * scale;
    let z = v.z * rz * scale;
    // Slightly flatten bottom & create natural rocky ledges
    if (y < -ry * 0.45) y = -ry * 0.45 + (y + ry * 0.45) * 0.35;
    pos.setXYZ(i, x, y, z);
  }
  geo.computeVertexNormals();
  return geo;
}

export function buildRockyHeadland(
  textures: CoastalTextures,
  stylized = false
): { group: THREE.Group; disposables: Array<{ dispose: () => void }> } {
  const group = new THREE.Group();
  group.name = "RockyHeadland";
  const disposables: Array<{ dispose: () => void }> = [];

  // Two materials: dry upper granite + dark wet tidal-zone rock
  const rockMat = new THREE.MeshStandardMaterial({
    map: textures.rockAlbedo,
    normalMap: textures.rockNormal,
    normalScale: new THREE.Vector2(1.2, 1.2),
    roughnessMap: textures.rockRoughness,
    roughness: stylized ? 0.82 : 0.88,
    metalness: 0.02,
    color: stylized ? new THREE.Color("#888278") : new THREE.Color("#7c766d"),
  });

  // Inject world-space tidal wetness band (dark glossy lower 0.95m splashed by surf!)
  rockMat.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vRockWorldPos;")
      .replace(
        "#include <worldpos_vertex>",
        "#include <worldpos_vertex>\nvRockWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;"
      );
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vRockWorldPos;")
      .replace(
        "#include <color_fragment>",
        `#include <color_fragment>
        float tidalWet = 1.0 - smoothstep(0.25, 1.35, vRockWorldPos.y);
        float algaeBand = smoothstep(-0.3, 0.15, vRockWorldPos.y) * (1.0 - smoothstep(0.35, 0.85, vRockWorldPos.y));
        diffuseColor.rgb *= mix(vec3(1.0), vec3(0.38, 0.39, 0.36), tidalWet);
        diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.55, 0.72, 0.45), algaeBand * 0.45);`
      )
      .replace(
        "#include <roughnessmap_fragment>",
        `#include <roughnessmap_fragment>
        float tidalWetR = 1.0 - smoothstep(0.25, 1.35, vRockWorldPos.y);
        roughnessFactor = mix(roughnessFactor, 0.14, tidalWetR * 0.85);`
      );
  };
  disposables.push(rockMat);

  // Hand-crafted headland composition matching headlandSdf()
  const specs: Array<[number, number, number, number, number, number, number]> = [
    // [x, y, z, rx, ry, rz, rotY]
    // Main spine outcrops
    [-16.0, 2.2, -72.0, 12.5, 4.8, 10.0, 0.3],
    [-26.0, 2.8, -68.0, 11.0, 5.6, 9.2, -0.4],
    [-35.0, 2.4, -65.0, 9.8, 4.9, 8.2, 0.7],
    // Dramatic seaward promontory
    [-44.0, 1.8, -63.0, 9.2, 4.2, 7.6, -0.25],
    [-49.5, 0.8, -61.5, 5.8, 2.5, 5.0, 0.9],
    // North shoulder boulders
    [-22.0, 2.1, -80.0, 11.5, 4.4, 8.8, 0.55],
    [-33.0, 1.4, -81.0, 8.5, 3.2, 7.2, -0.7],
    [-10.0, 1.6, -79.0, 9.0, 3.3, 8.0, 0.15],
    // South cove rock shelf (visible up close from eye & walk)
    [-18.0, 1.2, -55.0, 7.8, 2.6, 6.0, -0.5],
    [-27.0, 0.9, -56.0, 6.2, 2.2, 5.2, 0.8],
    [-11.5, 0.8, -58.0, 5.5, 1.8, 4.8, 0.2],
    // Dramatic offshore sea stacks surrounded by surf foam
    [-56.0, 1.2, -71.0, 4.4, 3.4, 3.8, 0.4],
    [-50.5, 0.6, -53.5, 3.1, 2.1, 2.8, -0.6],
    // Scattered tidal shore boulders for natural scale cues
    [-38.5, 0.4, -55.0, 3.4, 1.5, 2.8, 1.1],
    [-44.0, 0.4, -74.5, 4.2, 1.7, 3.6, -0.9],
    [-22.0, 0.5, -49.0, 2.9, 1.2, 2.4, 0.6],
  ];

  specs.forEach(([x, y, z, rx, ry, rz, rotY], idx) => {
    const geo = createSculptedBoulderGeometry(rx, ry, rz, 100 + idx * 37, 3);
    disposables.push(geo);
    const mesh = new THREE.Mesh(geo, rockMat);
    mesh.position.set(x, y, z);
    mesh.rotation.y = rotY;
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    group.add(mesh);
  });

  // Add scrubby tropical green cap patches on upper headland rocks
  const capMat = new THREE.MeshStandardMaterial({
    map: textures.grassAlbedo,
    color: new THREE.Color("#4f6f3b"),
    roughness: 0.92,
  });
  disposables.push(capMat);
  const capSpecs: Array<[number, number, number, number, number, number]> = [
    [-17.0, 5.6, -73.0, 8.0, 1.4, 6.5],
    [-26.5, 6.8, -68.5, 7.0, 1.5, 5.8],
    [-23.0, 5.2, -80.0, 7.5, 1.2, 5.5],
  ];
  capSpecs.forEach(([x, y, z, rx, ry, rz], idx) => {
    const geo = createSculptedBoulderGeometry(rx, ry, rz, 500 + idx * 29, 2);
    disposables.push(geo);
    const mesh = new THREE.Mesh(geo, capMat);
    mesh.position.set(x, y, z);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    group.add(mesh);
  });

  return { group, disposables };
}

// ============================================================================
// 8. Coastal Promenade, Seawall, Bollards, 2-Lane Coastal Road & Palm Grove
//    Follows exact smooth Bezier coastX(z) — authentic Sanya Bay look (sanya_bay_02.jpg)
// ============================================================================

function buildCurvedRibbonGeometry(
  zMin: number,
  zMax: number,
  segments: number,
  offsetInner: number,
  offsetOuter: number,
  yTop: number,
  thickness = 0.0
): THREE.BufferGeometry {
  const positions: number[] = [];
  const uvs: number[] = [];
  const indices: number[] = [];
  const rowVerts = thickness > 0 ? 4 : 2;

  for (let i = 0; i <= segments; i++) {
    const f = i / segments;
    const z = zMin + (zMax - zMin) * f;
    const cx = coastX(z);
    const slope = coastSlope(z);
    // Outward inland normal (+X direction)
    const invLen = 1.0 / Math.hypot(1.0, slope);
    const nx = invLen;
    const nz = -slope * invLen;

    const x0 = cx + nx * offsetInner;
    const z0 = z + nz * offsetInner;
    const x1 = cx + nx * offsetOuter;
    const z1 = z + nz * offsetOuter;

    if (thickness > 0) {
      // Seaward vertical drop + top deck
      positions.push(x0, yTop - thickness, z0);
      uvs.push(0, f * 20);
      positions.push(x0, yTop, z0);
      uvs.push(0.2, f * 20);
      positions.push(x1, yTop, z1);
      uvs.push(1.0, f * 20);
      positions.push(x1, yTop - thickness, z1);
      uvs.push(1.2, f * 20);
    } else {
      positions.push(x0, yTop, z0);
      uvs.push(0, f);
      positions.push(x1, yTop, z1);
      uvs.push(1, f);
    }

    if (i < segments) {
      const base = i * rowVerts;
      const next = (i + 1) * rowVerts;
      for (let k = 0; k < rowVerts - 1; k++) {
        const a = base + k;
        const b = base + k + 1;
        const c = next + k;
        const d = next + k + 1;
        indices.push(a, c, b, b, c, d);
      }
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

export function buildCoastalPromenadeAndRoad(
  textures: CoastalTextures
): { group: THREE.Group; disposables: Array<{ dispose: () => void }> } {
  const group = new THREE.Group();
  group.name = "CoastalPromenadeAndRoad";
  const disposables: Array<{ dispose: () => void }> = [];

  // 1. Low Seawall Curb & Promenade Walk (offsets 18.6m .. 24.0m inland, y = 1.32m)
  const promGeo = buildCurvedRibbonGeometry(-480, 480, 210, 18.6, 24.0, 1.32, 0.45);
  const promMat = new THREE.MeshStandardMaterial({
    map: textures.concreteAlbedo,
    color: new THREE.Color("#c9bea9"),
    roughness: 0.85,
  });
  disposables.push(promGeo, promMat);
  const promMesh = new THREE.Mesh(promGeo, promMat);
  promMesh.receiveShadow = true;
  promMesh.castShadow = true;
  group.add(promMesh);

  // 2. Two-Lane Coastal Asphalt Road (offsets 26.2m .. 35.2m inland, y = 1.27m)
  const roadGeo = buildCurvedRibbonGeometry(-520, 520, 220, 26.2, 35.2, 1.27, 0.0);
  const roadMat = new THREE.MeshStandardMaterial({
    map: textures.asphaltAlbedo,
    normalMap: textures.asphaltNormal,
    roughnessMap: textures.asphaltRoughness,
    color: new THREE.Color("#767a80"),
    roughness: 0.86,
  });
  disposables.push(roadGeo, roadMat);
  const roadMesh = new THREE.Mesh(roadGeo, roadMat);
  roadMesh.receiveShadow = true;
  group.add(roadMesh);

  // Road edge & dashed center markings (crisp subtle worn white/yellow lines)
  const lineEdgeL = buildCurvedRibbonGeometry(-510, 510, 200, 26.55, 26.72, 1.285, 0.0);
  const lineEdgeR = buildCurvedRibbonGeometry(-510, 510, 200, 34.68, 34.85, 1.285, 0.0);
  const lineCenter = buildCurvedRibbonGeometry(-510, 510, 200, 30.62, 30.78, 1.285, 0.0);
  const lineWhiteMat = new THREE.MeshStandardMaterial({ color: "#dad4c6", roughness: 0.82 });
  const lineYellowMat = new THREE.MeshStandardMaterial({ color: "#cfa13a", roughness: 0.82 });
  disposables.push(lineEdgeL, lineEdgeR, lineCenter, lineWhiteMat, lineYellowMat);
  group.add(new THREE.Mesh(lineEdgeL, lineWhiteMat));
  group.add(new THREE.Mesh(lineEdgeR, lineWhiteMat));
  group.add(new THREE.Mesh(lineCenter, lineYellowMat));

  // 3. Granite Promenade Bollards (matching sanya_bay_02.jpg!) via InstancedMesh
  const bollardGeo = new THREE.BoxGeometry(0.28, 0.72, 0.28);
  const bollardMat = new THREE.MeshStandardMaterial({
    map: textures.concreteAlbedo,
    color: new THREE.Color("#b4ada0"),
    roughness: 0.78,
  });
  disposables.push(bollardGeo, bollardMat);
  const bollardCount = 160;
  const bollards = new THREE.InstancedMesh(bollardGeo, bollardMat, bollardCount);
  bollards.castShadow = true;
  bollards.receiveShadow = true;
  const dummy = new THREE.Object3D();
  for (let i = 0; i < bollardCount; i++) {
    const z = -440 + (880 * i) / (bollardCount - 1);
    const cx = coastX(z);
    const slope = coastSlope(z);
    const invLen = 1.0 / Math.hypot(1.0, slope);
    const x = cx + invLen * 19.0;
    const zb = z - slope * invLen * 19.0;
    dummy.position.set(x, 1.68, zb);
    dummy.rotation.set(0, Math.atan2(slope, 1.0), 0);
    dummy.scale.set(1, 1, 1);
    dummy.updateMatrix();
    bollards.setMatrixAt(i, dummy.matrix);
  }
  bollards.instanceMatrix.needsUpdate = true;
  group.add(bollards);

  // 4. Instanced Sanya Coconut Palms along Promenade & Backshore (2 Draw Calls total!)
  const { trunks, crowns, palmDisposables } = buildInstancedPalmGrove(textures);
  group.add(trunks, crowns);
  disposables.push(...palmDisposables);

  return { group, disposables };
}

function createCurvedPalmTrunkGeometry(): THREE.BufferGeometry {
  const segsY = 12;
  const radSegs = 8;
  const positions: number[] = [];
  const uvs: number[] = [];
  const indices: number[] = [];

  for (let iy = 0; iy <= segsY; iy++) {
    const t = iy / segsY;
    const h = t * 9.5;
    const leanX = -Math.sin(t * Math.PI * 0.55) * 1.45; // natural gentle lean toward ocean
    const radius = 0.26 * (1.0 - 0.48 * t) + 0.04 * Math.exp(-t * 8.0);
    for (let ix = 0; ix <= radSegs; ix++) {
      const ang = (ix / radSegs) * Math.PI * 2.0;
      positions.push(leanX + Math.cos(ang) * radius, h, Math.sin(ang) * radius);
      uvs.push(ix / radSegs, t * 4.0);
    }
  }
  const stride = radSegs + 1;
  for (let iy = 0; iy < segsY; iy++) {
    for (let ix = 0; ix < radSegs; ix++) {
      const a = iy * stride + ix;
      const b = a + 1;
      const c = a + stride;
      const d = c + 1;
      indices.push(a, b, c, b, d, c);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function createPalmCrownGeometry(): THREE.BufferGeometry {
  // 14 graceful arching pinnate fronds (2 tiers) merged into a single clean crown geometry
  const positions: number[] = [];
  const normals: number[] = [];
  const indices: number[] = [];
  let vOffset = 0;

  const crownBaseX = -Math.sin(Math.PI * 0.55) * 1.45;
  const crownBaseY = 9.4;

  const frondCount = 14;
  for (let f = 0; f < frondCount; f++) {
    const tier = f < 8 ? 0 : 1;
    const az = (f / (tier === 0 ? 8 : 6)) * Math.PI * 2.0 + (tier === 1 ? 0.42 : 0.0);
    const len = tier === 0 ? 3.9 : 3.1;
    const pitchUp = tier === 0 ? 0.32 : 0.72;
    const droop = tier === 0 ? 2.15 : 1.15;
    const segs = 7;

    const dirX = Math.cos(az);
    const dirZ = Math.sin(az);
    const sideX = -dirZ;
    const sideZ = dirX;

    for (let s = 0; s <= segs; s++) {
      const t = s / segs;
      const dist = t * len;
      const yOff = dist * pitchUp - t * t * droop;
      const width = Math.sin(Math.pow(t, 0.75) * Math.PI) * 0.72;
      const cx = crownBaseX + dirX * dist;
      const cy = crownBaseY + yOff;
      const cz = dirZ * dist;
      // V-shaped folded palm leaflet cross-section (3 verts per spine step)
      positions.push(cx - sideX * width, cy - width * 0.26, cz - sideZ * width);
      normals.push(-sideX * 0.3, 0.9, -sideZ * 0.3);
      positions.push(cx, cy + 0.05, cz);
      normals.push(0, 1, 0);
      positions.push(cx + sideX * width, cy - width * 0.26, cz + sideZ * width);
      normals.push(sideX * 0.3, 0.9, sideZ * 0.3);
    }

    for (let s = 0; s < segs; s++) {
      const r0 = vOffset + s * 3;
      const r1 = vOffset + (s + 1) * 3;
      indices.push(r0, r1, r0 + 1, r0 + 1, r1, r1 + 1);
      indices.push(r0 + 1, r1 + 1, r0 + 2, r0 + 2, r1 + 1, r1 + 2);
    }
    vOffset += (segs + 1) * 3;
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function buildInstancedPalmGrove(textures: CoastalTextures) {
  const trunkGeo = createCurvedPalmTrunkGeometry();
  const crownGeo = createPalmCrownGeometry();

  const trunkMat = new THREE.MeshStandardMaterial({
    map: textures.barkAlbedo,
    color: new THREE.Color("#8a735e"),
    roughness: 0.9,
  });
  const crownMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color("#3b642c"),
    roughness: 0.72,
    side: THREE.DoubleSide,
  });

  const rand = seededRand(2026);
  const placements: Array<{ x: number; y: number; z: number; scale: number; rotY: number; tilt: number }> = [];

  // Row 1: Coconut palms along promenade edge (natural varied spacing, NOT robotic uniform grid!)
  for (let z = -420; z <= 420; z += 13.5) {
    const zp = z + (rand() - 0.5) * 4.5;
    const cx = coastX(zp);
    const slope = coastSlope(zp);
    const invLen = 1.0 / Math.hypot(1.0, slope);
    const offset = 24.4 + (rand() - 0.5) * 1.4;
    const x = cx + invLen * offset;
    const zFinal = zp - slope * invLen * offset;
    placements.push({
      x,
      y: 1.24,
      z: zFinal,
      scale: 0.82 + rand() * 0.42,
      rotY: (rand() - 0.5) * 1.4, // gentle varied seaward lean
      tilt: (rand() - 0.5) * 0.14,
    });
  }

  // Row 2: Lush backshore coconut grove across coastal road (offsets 38m .. 92m)
  for (let z = -420; z <= 420; z += 9.5) {
    const zp = z + (rand() - 0.5) * 5.0;
    const cx = coastX(zp);
    const slope = coastSlope(zp);
    const invLen = 1.0 / Math.hypot(1.0, slope);
    const offset = 38.0 + rand() * 54.0;
    const x = cx + invLen * offset;
    const zFinal = zp - slope * invLen * offset;
    placements.push({
      x,
      y: terrainHeight(x, zFinal) - 0.1,
      z: zFinal,
      scale: 0.78 + rand() * 0.55,
      rotY: rand() * Math.PI * 2,
      tilt: (rand() - 0.5) * 0.18,
    });
  }

  const trunks = new THREE.InstancedMesh(trunkGeo, trunkMat, placements.length);
  const crowns = new THREE.InstancedMesh(crownGeo, crownMat, placements.length);
  trunks.castShadow = true;
  trunks.receiveShadow = true;
  crowns.castShadow = true;
  crowns.receiveShadow = true;

  const dummy = new THREE.Object3D();
  placements.forEach((p, idx) => {
    dummy.position.set(p.x, p.y, p.z);
    dummy.rotation.set(p.tilt, p.rotY, p.tilt * 0.5);
    dummy.scale.setScalar(p.scale);
    dummy.updateMatrix();
    trunks.setMatrixAt(idx, dummy.matrix);
    crowns.setMatrixAt(idx, dummy.matrix);
  });
  trunks.instanceMatrix.needsUpdate = true;
  crowns.instanceMatrix.needsUpdate = true;

  return {
    trunks,
    crowns,
    palmDisposables: [trunkGeo, crownGeo, trunkMat, crownMat],
  };
}

// ============================================================================
// 9. Standard Lighting Helper & Uniform Synchronization
// ============================================================================

export interface CoastalLightState {
  handle: StandardLightHandle;
  sunDir: THREE.Vector3;
  sunColor: THREE.Color;
  skyHorizon: THREE.Color;
  skyZenith: THREE.Color;
  fogColor: THREE.Color;
  fogDensity: number;
  isDusk: number;
}

export function mapLightPreset(light: LightPresetName): "noon" | "dusk" | "overcast" | "post_rain" {
  const k = String(light || "noon").toLowerCase();
  if (k === "dusk" || k === "golden" || k === "sunset") return "dusk";
  if (k === "overcast") return "overcast";
  if (k === "post_rain") return "post_rain";
  return "noon";
}

export function applyCoastalStandardLight(
  scene: THREE.Scene,
  renderer: THREE.WebGLRenderer,
  light: LightPresetName
): CoastalLightState {
  const cond = mapLightPreset(light);
  // Fit directional shadow box around the active beach + headland + promenade hero area
  const bounds = new THREE.Box3(
    new THREE.Vector3(-80, -8, -140),
    new THREE.Vector3(65, 22, 140)
  );
  const handle = applyStandardLight(scene, renderer, cond, bounds);

  // Calibrated atmospheric sky horizon & zenith colors matching standardLight Preetham/CIE
  let skyHorizon = new THREE.Color("#b9d4e6");
  let skyZenith = new THREE.Color("#225cb8");
  let sunColor = new THREE.Color(1.0, 0.97, 0.92);
  let isDusk = 0.0;

  if (cond === "dusk") {
    skyHorizon = new THREE.Color("#df9b6c");
    skyZenith = new THREE.Color("#263d6e");
    sunColor = new THREE.Color(1.0, 0.44, 0.16);
    isDusk = 1.0;
  } else if (cond === "overcast") {
    skyHorizon = new THREE.Color("#aeb8c2");
    skyZenith = new THREE.Color("#8d99a6");
    sunColor = new THREE.Color(0.95, 0.97, 1.0);
  } else if (cond === "post_rain") {
    skyHorizon = new THREE.Color("#a9cde4");
    skyZenith = new THREE.Color("#1a52b0");
    sunColor = new THREE.Color(1.0, 0.91, 0.8);
  }

  return {
    handle,
    sunDir: handle.sunDirection.clone(),
    sunColor,
    skyHorizon,
    skyZenith,
    fogColor: handle.fog.color.clone(),
    fogDensity: handle.fog.density,
    isDusk,
  };
}
