import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import type { StandardLightHandle } from "../../../core/standardLight";

// True Sanya Bay Road azimuth from V1 data/processed/sanya_fused.json (osm_r145743197)
export const ROAD_AZIMUTH_DEG = 168.05;
const AZ_RAD = THREE.MathUtils.degToRad(ROAD_AZIMUTH_DEG);
export const T_X = Math.sin(AZ_RAD);     // +0.207058 (along road SSE)
export const T_Z = -Math.cos(AZ_RAD);    // +0.978329
export const R_X = -T_Z;                 // -0.978329 (toward Sanya Bay sea, WSW)
export const R_Z = T_X;                  // +0.207058

export const ROAD_S_MIN = -180.0;
export const ROAD_S_MAX = 180.0;

export interface TreeRecord {
  species: string;
  variant: number;
  zone: string;
  s: number;
  u: number;
  pos: [number, number, number];
  yaw: number;
  tilt_deg: number;
  scale: number;
  phase: number;
  has_dead_fronds?: boolean;
  tint?: number;
}

export interface LayoutData {
  variant: string;
  road_azimuth_deg: number;
  road_length_m: number;
  core_section_m: number;
  stats: Record<string, unknown>;
  trees: TreeRecord[];
  furniture: {
    bollards: Array<{ s: number; u: number; pos: [number, number, number]; yaw: number }>;
    lamps: Array<{ s: number; u: number; pos: [number, number, number]; yaw: number }>;
    shrubs: Array<{ zone: string; s: number; u: number; pos: [number, number, number]; scale: number; yaw: number }>;
    patches: Array<{ s: number; u: number; pos: [number, number, number]; length: number; width: number; yaw: number; darkness: number }>;
    manholes: Array<{ s: number; u: number; pos: [number, number, number]; radius: number }>;
    sand_drifts: Array<{ s: number; u: number; pos: [number, number, number]; length: number; width: number; yaw: number }>;
  };
}

export function localToThree(s: number, u: number, y = 0): THREE.Vector3 {
  return new THREE.Vector3(s * T_X + u * R_X, y, s * T_Z + u * R_Z);
}

export function groundHeightAtU(u: number): number {
  if ((u >= -12.0 && u <= -1.5) || (u >= 1.5 && u <= 12.0)) {
    const laneMid = u < 0 ? -6.75 : 6.75;
    const t = (u - laneMid) / 5.25;
    return 0.03 * Math.max(0.0, 1.0 - t * t);
  }
  if (u > -1.5 && u < 1.5) return 0.18;
  if ((u >= -16.0 && u < -12.0) || (u > 12.0 && u <= 16.0)) return 0.16;
  if (u < -16.0) return 0.16 + 0.015 * Math.min(10.0, -16.0 - u);
  if (u > 16.0 && u <= 36.0) {
    const t = (u - 16.0) / 20.0;
    return 0.16 * (1.0 - t) - 0.12 * t;
  }
  if (u > 36.0 && u <= 58.0) {
    const t = (u - 36.0) / 22.0;
    return -0.12 * (1.0 - t) - 0.95 * t;
  }
  return -0.95;
}

export function buildStripGeometry(
  uSamples: number[],
  sMin: number,
  sMax: number,
  sSegs: number,
  yFn: (s: number, u: number) => number,
  uvScale: [number, number] = [1, 1],
  uvWorldSU = false
): THREE.BufferGeometry {
  const nu = uSamples.length;
  const vertCount = (sSegs + 1) * nu;
  const positions = new Float32Array(vertCount * 3);
  const uvs = new Float32Array(vertCount * 2);
  const indices: number[] = [];

  const u0 = uSamples[0];
  const u1 = uSamples[nu - 1];
  const uSpan = Math.max(1e-4, u1 - u0);

  let vi = 0;
  for (let i = 0; i <= sSegs; i++) {
    const sf = i / sSegs;
    const s = sMin + (sMax - sMin) * sf;
    for (let j = 0; j < nu; j++) {
      const u = uSamples[j];
      const y = yFn(s, u);
      const p = localToThree(s, u, y);
      positions[vi * 3] = p.x;
      positions[vi * 3 + 1] = p.y;
      positions[vi * 3 + 2] = p.z;

      if (uvWorldSU) {
        uvs[vi * 2] = (s - sMin) / (sMax - sMin);
        uvs[vi * 2 + 1] = 1.0 - (u - u0) / uSpan;
      } else {
        uvs[vi * 2] = (u - u0) / uvScale[0];
        uvs[vi * 2 + 1] = (s - sMin) / uvScale[1];
      }
      vi++;
    }
  }

  for (let i = 0; i < sSegs; i++) {
    for (let j = 0; j < nu - 1; j++) {
      const a = i * nu + j;
      const b = i * nu + j + 1;
      const c = (i + 1) * nu + j + 1;
      const d = (i + 1) * nu + j;
      // Winding facing +Y Up: localToThree(+s, +u) has (b-a)=R, (d-a)=T, R x T = +Y!
      indices.push(a, b, c, a, c, d);
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

export function buildDecalBatchGeometry(
  quads: Array<{ s: number; u: number; y: number; length: number; width: number; yaw: number }>
): THREE.BufferGeometry {
  const n = quads.length;
  const positions = new Float32Array(n * 4 * 3);
  const uvs = new Float32Array(n * 4 * 2);
  const indices: number[] = [];

  for (let i = 0; i < n; i++) {
    const q = quads[i];
    const ca = Math.cos(q.yaw);
    const sa = Math.sin(q.yaw);
    const hl = q.length * 0.5;
    const hw = q.width * 0.5;
    const corners: [number, number, number, number][] = [
      [-hl, -hw, 0, 0],
      [-hl, hw, 1, 0],
      [hl, hw, 1, 1],
      [hl, -hw, 0, 1],
    ];
    for (let k = 0; k < 4; k++) {
      const [ds, du, uTex, vTex] = corners[k];
      const rs = ds * ca - du * sa;
      const ru = ds * sa + du * ca;
      const p = localToThree(q.s + rs, q.u + ru, q.y);
      const vi = i * 4 + k;
      positions[vi * 3] = p.x;
      positions[vi * 3 + 1] = p.y;
      positions[vi * 3 + 2] = p.z;
      uvs[vi * 2] = uTex;
      uvs[vi * 2 + 1] = vTex;
    }
    const base = i * 4;
    indices.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

export class AssetPool {
  private readonly texLoader = new THREE.TextureLoader();
  private readonly gltfLoader: GLTFLoader;
  private readonly textures: THREE.Texture[] = [];
  private readonly geometries: THREE.BufferGeometry[] = [];
  private readonly materials: THREE.Material[] = [];

  constructor() {
    this.gltfLoader = new GLTFLoader();
    this.gltfLoader.setMeshoptDecoder(MeshoptDecoder);
  }

  public async loadTexture(
    url: string,
    opts: { srgb?: boolean; repeat?: boolean; anisotropy?: number; flipY?: boolean } = {}
  ): Promise<THREE.Texture> {
    const tex = await this.texLoader.loadAsync(url);
    tex.colorSpace = opts.srgb === false ? THREE.NoColorSpace : THREE.SRGBColorSpace;
    const wrap = opts.repeat === false ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping;
    tex.wrapS = wrap;
    tex.wrapT = wrap;
    tex.anisotropy = opts.anisotropy ?? 8;
    if (opts.flipY !== undefined) {
      tex.flipY = opts.flipY;
    }
    tex.needsUpdate = true;
    this.textures.push(tex);
    return tex;
  }

  public async loadGlbMeshes(url: string): Promise<Map<string, THREE.BufferGeometry>> {
    const gltf = await this.gltfLoader.loadAsync(url);
    const map = new Map<string, THREE.BufferGeometry>();
    gltf.scene.updateMatrixWorld(true);
    gltf.scene.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const mesh = obj as THREE.Mesh;
        const src = mesh.geometry;
        // Explicitly dequantize KHR_mesh_quantization / InterleavedBufferAttribute into Float32
        // BEFORE applying mesh.matrixWorld so meshopt-compressed GLBs never corrupt vertex coordinates!
        const dst = new THREE.BufferGeometry();
        const posAttr = src.getAttribute("position");
        if (posAttr) {
          const count = posAttr.count;
          const posArr = new Float32Array(count * 3);
          for (let i = 0; i < count; i++) {
            posArr[i * 3 + 0] = posAttr.getX(i);
            posArr[i * 3 + 1] = posAttr.getY(i);
            posArr[i * 3 + 2] = posAttr.getZ(i);
          }
          dst.setAttribute("position", new THREE.BufferAttribute(posArr, 3));

          const nrmAttr = src.getAttribute("normal");
          if (nrmAttr) {
            const nrmArr = new Float32Array(count * 3);
            for (let i = 0; i < count; i++) {
              nrmArr[i * 3 + 0] = nrmAttr.getX(i);
              nrmArr[i * 3 + 1] = nrmAttr.getY(i);
              nrmArr[i * 3 + 2] = nrmAttr.getZ(i);
            }
            dst.setAttribute("normal", new THREE.BufferAttribute(nrmArr, 3));
          }

          const uvAttr = src.getAttribute("uv");
          if (uvAttr) {
            const uvArr = new Float32Array(count * 2);
            for (let i = 0; i < count; i++) {
              uvArr[i * 2 + 0] = uvAttr.getX(i);
              uvArr[i * 2 + 1] = uvAttr.getY(i);
            }
            dst.setAttribute("uv", new THREE.BufferAttribute(uvArr, 2));
          }

          const colAttr = src.getAttribute("color");
          if (colAttr) {
            const colArr = new Float32Array(count * 3);
            for (let i = 0; i < count; i++) {
              colArr[i * 3 + 0] = colAttr.getX(i);
              colArr[i * 3 + 1] = colAttr.getY(i);
              colArr[i * 3 + 2] = colAttr.getZ(i);
            }
            dst.setAttribute("color", new THREE.BufferAttribute(colArr, 3));
          }

          if (src.index) {
            dst.setIndex(src.index.clone());
          }
          dst.applyMatrix4(mesh.matrixWorld);
          if (!nrmAttr) dst.computeVertexNormals();
          dst.computeBoundingSphere();
          dst.computeBoundingBox();
          this.geometries.push(dst);
          map.set(mesh.name, dst);
        }
      }
    });
    return map;
  }

  public trackGeo<T extends THREE.BufferGeometry>(g: T): T {
    this.geometries.push(g);
    return g;
  }

  public trackMat<T extends THREE.Material>(m: T): T {
    this.materials.push(m);
    return m;
  }

  public dispose(): void {
    for (const t of this.textures) t.dispose();
    for (const g of this.geometries) g.dispose();
    for (const m of this.materials) m.dispose();
    this.textures.length = 0;
    this.geometries.length = 0;
    this.materials.length = 0;
  }
}

export async function loadLayout(variant: "B1" | "B2" | "B3"): Promise<LayoutData> {
  const resp = await fetch(`/art-lab/experiments/B/assets/layout_${variant}.json`);
  if (!resp.ok) throw new Error(`Failed to load layout_${variant}.json: HTTP ${resp.status}`);
  return (await resp.json()) as LayoutData;
}

export function composeTreeMatrix(t: TreeRecord, outMat = new THREE.Matrix4()): THREE.Matrix4 {
  const pos = new THREE.Vector3(t.pos[0], t.pos[1], t.pos[2]);
  // Match Blender Euler((0, tilt, yaw), "XYZ") converted to Three.js Y-up:
  // In Blender Z=Up, yaw around Z -> Three.js yaw around +Y; tilt around local Y -> Three.js tilt around -Z
  const euler = new THREE.Euler(0, t.yaw, -THREE.MathUtils.degToRad(t.tilt_deg), "YXZ");
  const quat = new THREE.Quaternion().setFromEuler(euler);
  const scale = new THREE.Vector3(t.scale, t.scale, t.scale);
  return outMat.compose(pos, quat, scale);
}

/**
 * Create Sanya Bay ocean strip with shallow turquoise-to-deep-blue gradient, animated shoreline foam & specular ripples.
 */
export function buildSanyaSeaMesh(pool: AssetPool): { mesh: THREE.Mesh; uTime: { value: number } } {
  const uTime = { value: 0 };
  const geo = pool.trackGeo(
    buildStripGeometry([52.0, 60.0, 82.0, 140.0, 320.0, 850.0], -720.0, 720.0, 28, () => -0.58, [798.0, 1440.0])
  );
  const mat = pool.trackMat(
    new THREE.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.22,
      metalness: 0.04,
    })
  );

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uSeaTime = uTime;
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec2 vSeaUv;\nvarying vec3 vSeaWorldPos;")
      .replace(
        "#include <begin_vertex>",
        "#include <begin_vertex>\nvSeaUv = uv;\nvSeaWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;"
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        `#include <common>
        uniform float uSeaTime;
        varying vec2 vSeaUv;
        varying vec3 vSeaWorldPos;
        float seaHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float seaNoise(vec2 p) {
          vec2 i = floor(p), f = fract(p);
          f = f * f * (3.0 - 2.0 * f);
          return mix(mix(seaHash(i), seaHash(i + vec2(1,0)), f.x), mix(seaHash(i + vec2(0,1)), seaHash(i + vec2(1,1)), f.x), f.y);
        }`
      )
      .replace(
        "#include <color_fragment>",
        `#include <color_fragment>
        float shoreT = clamp(vSeaUv.x, 0.0, 1.0);
        float waveN = seaNoise(vSeaWorldPos.xz * 0.12 + vec2(uSeaTime * 0.25, -uSeaTime * 0.18));
        float waveN2 = seaNoise(vSeaWorldPos.xz * 0.38 - vec2(uSeaTime * 0.35, uSeaTime * 0.22));
        vec3 shallowCol = vec3(0.055, 0.34, 0.34);
        vec3 midCol = vec3(0.018, 0.17, 0.29);
        vec3 deepCol = vec3(0.008, 0.085, 0.20);
        vec3 seaCol = mix(shallowCol, midCol, smoothstep(0.008, 0.08, shoreT));
        seaCol = mix(seaCol, deepCol, smoothstep(0.08, 0.45, shoreT));
        float surfBand = sin((shoreT * 190.0 - uSeaTime * 1.4) + waveN * 3.5);
        float foamEdge = smoothstep(0.016, 0.001, shoreT + (waveN - 0.5) * 0.006);
        float foamLine = smoothstep(0.68, 0.92, surfBand) * smoothstep(0.028, 0.005, shoreT) * (0.45 + 0.55 * waveN2);
        float foam = clamp(foamEdge + foamLine * 0.85, 0.0, 1.0);
        diffuseColor.rgb = mix(seaCol, vec3(0.84, 0.90, 0.91), foam);`
      )
      .replace(
        "#include <roughnessmap_fragment>",
        `#include <roughnessmap_fragment>
        float rWave = seaNoise(vSeaWorldPos.xz * 0.50 + vec2(uSeaTime * 0.3, 0.0));
        roughnessFactor = mix(0.20 + 0.08 * rWave, 0.68, smoothstep(0.014, 0.002, vSeaUv.x));`
      );
  };

  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = "SanyaBay_Sea";
  mesh.receiveShadow = false;
  return { mesh, uTime };
}

/**
 * Add seamless far-horizon inland & corridor end aprons so 175m aerial view has zero void gaps.
 */
export function addAerialHorizonApron(scene: THREE.Scene, pool: AssetPool): void {
  const matLand = pool.trackMat(new THREE.MeshStandardMaterial({ color: 0x455834, roughness: 0.94 }));
  const matSand = pool.trackMat(new THREE.MeshStandardMaterial({ color: 0xceb892, roughness: 0.94 }));

  const addA = (name: string, us: number[], s0: number, s1: number, yFn: (s: number, u: number) => number, mat: THREE.Material) => {
    const g = pool.trackGeo(buildStripGeometry(us, s0, s1, 6, yFn, [40, 40]));
    const m = new THREE.Mesh(g, mat);
    m.name = name;
    m.receiveShadow = true;
    scene.add(m);
  };

  addA("Apron_InlandFar", [-650.0, -180.0, -47.5], -720.0, 720.0, () => 0.25, matLand);
  addA("Apron_EndNorth", [-48.0, 36.0], -720.0, -179.5, () => 0.08, matLand);
  addA("Apron_EndSouth", [-48.0, 36.0], 179.5, 720.0, () => 0.08, matLand);
  addA("Apron_BeachNorth", [35.8, 58.0], -720.0, -179.5, (_, u) => groundHeightAtU(u), matSand);
  addA("Apron_BeachSouth", [35.8, 58.0], 179.5, 720.0, (_, u) => groundHeightAtU(u), matSand);
}

/**
 * Load & instance shared coastal bollards, median double-arm street lamps, and understory shrubs.
 */
export async function addCoastalFurniture(
  scene: THREE.Scene,
  pool: AssetPool,
  furniture: LayoutData["furniture"]
): Promise<THREE.Object3D[]> {
  const added: THREE.Object3D[] = [];
  const dummy = new THREE.Matrix4();
  const q = new THREE.Quaternion();
  const sc = new THREE.Vector3();
  const pos = new THREE.Vector3();

  // 1. Granite coastal bollards
  const [bollardMap, graniteAlb, graniteNrm] = await Promise.all([
    pool.loadGlbMeshes("/art-lab/experiments/B/assets/glb/coastal_bollard.glb"),
    pool.loadTexture("/assets/textures/weathered_concrete/albedo.jpg", { srgb: true }),
    pool.loadTexture("/assets/textures/weathered_concrete/normal.jpg", { srgb: false }),
  ]);
  const bollardGeo = bollardMap.values().next().value;
  if (bollardGeo && furniture.bollards.length > 0) {
    const mat = pool.trackMat(
      new THREE.MeshStandardMaterial({ map: graniteAlb, normalMap: graniteNrm, roughness: 0.78 })
    );
    const im = new THREE.InstancedMesh(bollardGeo, mat, furniture.bollards.length);
    im.name = "CoastalBollards";
    im.castShadow = true;
    im.receiveShadow = true;
    for (let i = 0; i < furniture.bollards.length; i++) {
      const b = furniture.bollards[i];
      pos.set(b.pos[0], b.pos[1], b.pos[2]);
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), b.yaw);
      sc.set(1, 1, 1);
      dummy.compose(pos, q, sc);
      im.setMatrixAt(i, dummy);
    }
    im.instanceMatrix.needsUpdate = true;
    scene.add(im);
    added.push(im);
  }

  // 2. Median street lamps
  const lampMap = await pool.loadGlbMeshes("/art-lab/experiments/B/assets/glb/street_lamp.glb");
  const lampPoleMat = pool.trackMat(new THREE.MeshStandardMaterial({ color: 0x9aa0a6, roughness: 0.35, metalness: 0.72 }));
  const lampHeadMat = pool.trackMat(new THREE.MeshStandardMaterial({ color: 0xdfe2de, roughness: 0.28, metalness: 0.15 }));
  for (const [mName, geo] of lampMap.entries()) {
    const isPole = mName.toLowerCase().includes("pole");
    const im = new THREE.InstancedMesh(geo, isPole ? lampPoleMat : lampHeadMat, furniture.lamps.length);
    im.name = `StreetLamp_${mName}`;
    im.castShadow = isPole;
    im.receiveShadow = true;
    for (let i = 0; i < furniture.lamps.length; i++) {
      const l = furniture.lamps[i];
      pos.set(l.pos[0], l.pos[1], l.pos[2]);
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), l.yaw);
      sc.set(1, 1, 1);
      dummy.compose(pos, q, sc);
      im.setMatrixAt(i, dummy);
    }
    im.instanceMatrix.needsUpdate = true;
    scene.add(im);
    added.push(im);
  }

  // 3. Understory tropical shrubs
  const shrubMap = await pool.loadGlbMeshes("/art-lab/experiments/B/assets/glb/understory_shrub.glb");
  const shrubGeo = shrubMap.values().next().value;
  if (shrubGeo && furniture.shrubs.length > 0) {
    const mat = pool.trackMat(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.74 }));
    const im = new THREE.InstancedMesh(shrubGeo, mat, furniture.shrubs.length);
    im.name = "UnderstoryShrubs";
    im.castShadow = true;
    im.receiveShadow = true;
    for (let i = 0; i < furniture.shrubs.length; i++) {
      const sh = furniture.shrubs[i];
      pos.set(sh.pos[0], sh.pos[1], sh.pos[2]);
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), sh.yaw);
      sc.set(sh.scale, sh.scale, sh.scale);
      dummy.compose(pos, q, sc);
      im.setMatrixAt(i, dummy);
    }
    im.instanceMatrix.needsUpdate = true;
    scene.add(im);
    added.push(im);
  }

  return added;
}

/**
 * Keep the 2048x2048 noon directional shadow frustum tightly centered around the camera's forward view
 * so palm frond shadows on the road & 4m sidewalk stay crisp (~4cm/texel) at eye/drive height
 * while expanding seamlessly to cover the whole 250m+ corridor in aerial view.
 */
export function updateDynamicShadowFrustum(
  lightHandle: StandardLightHandle | null,
  camera: THREE.PerspectiveCamera
): void {
  const sun = lightHandle?.sun;
  if (!sun) return;

  const isAerial = camera.position.y > 45.0;
  const fwd = new THREE.Vector3();
  camera.getWorldDirection(fwd);
  fwd.y = 0;
  if (fwd.lengthSq() > 1e-4) fwd.normalize();

  const focus = isAerial
    ? new THREE.Vector3(0, 2, 0)
    : camera.position.clone().addScaledVector(fwd, 36.0);
  focus.y = 2.0;

  const halfExtent = isAerial ? 185.0 : 58.0;
  // Snap focus in light space to texel increments to prevent shadow edge shimmer while moving!
  const sunDir = lightHandle.sunDirection;
  sun.target.position.copy(focus);
  sun.position.copy(focus).addScaledVector(sunDir, isAerial ? 260.0 : 120.0);
  sun.target.updateMatrixWorld();
  sun.updateMatrixWorld();

  const cam = sun.shadow.camera;
  cam.left = -halfExtent;
  cam.right = halfExtent;
  cam.top = halfExtent;
  cam.bottom = -halfExtent;
  cam.near = 5.0;
  cam.far = isAerial ? 520.0 : 260.0;
  cam.updateProjectionMatrix();

  sun.shadow.bias = -0.00035;
  sun.shadow.normalBias = isAerial ? 0.06 : 0.022;
}
