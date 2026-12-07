import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { applyStandardLight, type StandardLightHandle } from "../../../core/standardLight";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";

interface InstanceEntry {
  pos: [number, number, number];
  rotY: number;
  scale: [number, number, number];
}

type InstanceMap = Record<string, InstanceEntry[]>;

interface WeatherConfig {
  texSlot: string;
  tint: [number, number, number];
  uvScale: number;
  roughness: number;
  weatherStrength: number;
  mildewColor: [number, number, number];
}

const WEATHERED_SLOTS: Record<string, WeatherConfig> = {
  A1_QilouPlaster: {
    texSlot: "tropical_plaster",
    tint: [0.88, 0.83, 0.72],
    uvScale: 0.35,
    roughness: 0.88,
    weatherStrength: 0.46,
    mildewColor: [0.11, 0.12, 0.09],
  },
  A1_QilouTrim: {
    texSlot: "tropical_plaster",
    tint: [0.94, 0.90, 0.80],
    uvScale: 0.5,
    roughness: 0.84,
    weatherStrength: 0.32,
    mildewColor: [0.12, 0.13, 0.10],
  },
  A1_SelfBuiltTile: {
    texSlot: "oldtown_tile",
    tint: [0.86, 0.78, 0.69],
    uvScale: 0.65,
    roughness: 0.68,
    weatherStrength: 0.44,
    mildewColor: [0.11, 0.12, 0.09],
  },
  A1_SelfBuiltPlinth: {
    texSlot: "weathered_concrete",
    tint: [0.68, 0.66, 0.63],
    uvScale: 0.4,
    roughness: 0.88,
    weatherStrength: 0.52,
    mildewColor: [0.10, 0.11, 0.09],
  },
  A1_TowerStucco: {
    texSlot: "tropical_plaster",
    tint: [0.91, 0.84, 0.75],
    uvScale: 0.22,
    roughness: 0.85,
    weatherStrength: 0.30,
    mildewColor: [0.12, 0.13, 0.11],
  },
  A1_TowerBand: {
    texSlot: "weathered_concrete",
    tint: [0.95, 0.93, 0.89],
    uvScale: 0.3,
    roughness: 0.82,
    weatherStrength: 0.24,
    mildewColor: [0.13, 0.14, 0.12],
  },
  A1_ConcreteRoof: {
    texSlot: "weathered_concrete",
    tint: [0.56, 0.55, 0.52],
    uvScale: 0.25,
    roughness: 0.92,
    weatherStrength: 0.50,
    mildewColor: [0.10, 0.11, 0.09],
  },
  A1_RecessWall: {
    texSlot: "weathered_concrete",
    tint: [0.48, 0.46, 0.43],
    uvScale: 0.45,
    roughness: 0.90,
    weatherStrength: 0.55,
    mildewColor: [0.09, 0.10, 0.08],
  },
  A1_Asphalt: {
    texSlot: "asphalt_road",
    tint: [0.34, 0.35, 0.37],
    uvScale: 0.25,
    roughness: 0.88,
    weatherStrength: 0.18,
    mildewColor: [0.08, 0.08, 0.08],
  },
  A1_Sidewalk: {
    texSlot: "oldtown_tile",
    tint: [0.74, 0.71, 0.65],
    uvScale: 0.55,
    roughness: 0.84,
    weatherStrength: 0.35,
    mildewColor: [0.12, 0.12, 0.10],
  },
  A1_Curb: {
    texSlot: "weathered_concrete",
    tint: [0.64, 0.62, 0.59],
    uvScale: 0.5,
    roughness: 0.88,
    weatherStrength: 0.40,
    mildewColor: [0.11, 0.11, 0.10],
  },
  A1_ShutterWood: {
    texSlot: "boardwalk_wood",
    tint: [0.42, 0.21, 0.12],
    uvScale: 0.8,
    roughness: 0.78,
    weatherStrength: 0.26,
    mildewColor: [0.08, 0.06, 0.05],
  },
};

function createTexturePool(renderer: THREE.WebGLRenderer) {
  const loader = new THREE.TextureLoader();
  const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const cache = new Map<string, { map: THREE.Texture; normalMap: THREE.Texture; roughnessMap: THREE.Texture }>();
  const allTextures: THREE.Texture[] = [];

  function loadTex(url: string, srgb: boolean): THREE.Texture {
    const tex = loader.load(url);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.anisotropy = maxAniso;
    tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    allTextures.push(tex);
    return tex;
  }

  function getSlot(slot: string) {
    let entry = cache.get(slot);
    if (!entry) {
      entry = {
        map: loadTex(`/assets/textures/${slot}/albedo.jpg`, true),
        normalMap: loadTex(`/assets/textures/${slot}/normal.jpg`, false),
        roughnessMap: loadTex(`/assets/textures/${slot}/roughness.jpg`, false),
      };
      cache.set(slot, entry);
    }
    return entry;
  }

  return {
    getSlot,
    dispose() {
      for (const t of allTextures) t.dispose();
      cache.clear();
    },
  };
}

/**
 * Inject world-space anisotropic vertical rain streaks, sill drip staining,
 * ground humidity mildew, and soffit/crevice AO darkening into a CC0 PBR MeshStandardMaterial.
 */
function makeWeatheredMaterial(
  name: string,
  cfg: WeatherConfig,
  texPool: ReturnType<typeof createTexturePool>
): THREE.MeshStandardMaterial {
  const maps = texPool.getSlot(cfg.texSlot);
  const mat = new THREE.MeshStandardMaterial({
    name,
    color: new THREE.Color().setRGB(cfg.tint[0], cfg.tint[1], cfg.tint[2], THREE.LinearSRGBColorSpace),
    map: maps.map,
    normalMap: maps.normalMap,
    normalScale: new THREE.Vector2(0.75, 0.75),
    roughnessMap: maps.roughnessMap,
    roughness: cfg.roughness,
    metalness: 0.0,
  });

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uUvScale = { value: cfg.uvScale };
    shader.uniforms.uWeatherStrength = { value: cfg.weatherStrength };
    shader.uniforms.uMildewColor = { value: new THREE.Vector3(...cfg.mildewColor) };

    shader.vertexShader = shader.vertexShader
      .replace(
        "#include <common>",
        /* glsl */ `
        #include <common>
        varying vec3 vA1WorldPos;
        varying vec3 vA1WorldNormal;
        `
      )
      .replace(
        "#include <worldpos_vertex>",
        /* glsl */ `
        #include <worldpos_vertex>
        vec4 a1Wp = vec4(transformed, 1.0);
        #ifdef USE_INSTANCING
          a1Wp = instanceMatrix * a1Wp;
        #endif
        a1Wp = modelMatrix * a1Wp;
        vA1WorldPos = a1Wp.xyz;
        vec3 a1Wn = objectNormal;
        #ifdef USE_INSTANCING
          a1Wn = mat3(instanceMatrix) * a1Wn;
        #endif
        vA1WorldNormal = normalize(mat3(modelMatrix) * a1Wn);
        `
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        /* glsl */ `
        #include <common>
        uniform float uUvScale;
        uniform float uWeatherStrength;
        uniform vec3 uMildewColor;
        varying vec3 vA1WorldPos;
        varying vec3 vA1WorldNormal;

        float a1Hash(vec3 p) {
          p = fract(p * 0.3183099 + 0.1);
          p *= 17.0;
          return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
        }

        float a1Noise(vec3 x) {
          vec3 i = floor(x);
          vec3 f = fract(x);
          f = f * f * (3.0 - 2.0 * f);
          return mix(
            mix(mix(a1Hash(i + vec3(0,0,0)), a1Hash(i + vec3(1,0,0)), f.x),
                mix(a1Hash(i + vec3(0,1,0)), a1Hash(i + vec3(1,1,0)), f.x), f.y),
            mix(mix(a1Hash(i + vec3(0,0,1)), a1Hash(i + vec3(1,0,1)), f.x),
                mix(a1Hash(i + vec3(0,1,1)), a1Hash(i + vec3(1,1,1)), f.x), f.y), f.z
          );
        }

        float a1Fbm(vec3 p) {
          float v = 0.0;
          float a = 0.5;
          for (int i = 0; i < 4; i++) {
            v += a * a1Noise(p);
            p = p * 2.03 + vec3(11.3, 4.7, 7.1);
            a *= 0.5;
          }
          return v;
        }
        `
      )
      .replace(
        "#include <map_fragment>",
        /* glsl */ `
        #ifdef USE_MAP
          vec4 sampledDiffuseColor = texture2D( map, vMapUv * uUvScale );
          diffuseColor *= sampledDiffuseColor;
        #endif

        // World-space vertical rain streaks + sill drip bands + humid ground plinth mildew
        vec3 streakCoord = vec3(vA1WorldPos.x * 1.65, vA1WorldPos.y * 0.24, vA1WorldPos.z * 1.65);
        float streakN = a1Fbm(streakCoord);
        float streakMask = smoothstep(0.46, 0.78, streakN);

        // Periodic sill/balcony drip stain modulation every ~3.1m
        float floorMod = mod(max(0.0, vA1WorldPos.y), 3.1);
        float sillBand = mix(1.0, 0.35, clamp((floorMod - 0.3) / 1.7, 0.0, 1.0));

        // Base street-level splash dampness (Y = 0..2.5m)
        float baseDamp = (1.0 - clamp(vA1WorldPos.y / 2.5, 0.0, 1.0)) * 0.55;

        // Reduce rain streaks on flat roof/road upward faces, emphasize on vertical walls
        float wallWeight = 1.0 - smoothstep(0.55, 0.90, abs(vA1WorldNormal.y));
        float weatherAmt = max(streakMask * sillBand * wallWeight, baseDamp * wallWeight) * uWeatherStrength;

        // Subtle soffit/under-balcony crevice darkening
        float soffitAo = mix(1.0, 0.68, clamp(-vA1WorldNormal.y, 0.0, 1.0));

        diffuseColor.rgb = mix(diffuseColor.rgb, uMildewColor, weatherAmt) * soffitAo;
        `
      );
  };
  mat.customProgramCacheKey = () => `a1_weathered_${cfg.texSlot}_${cfg.uvScale}`;
  return mat;
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer } = ctx;

  const sceneBounds = new THREE.Box3(
    new THREE.Vector3(-30, 0, -28),
    new THREE.Vector3(30, 78, 16)
  );
  let stdHandle: StandardLightHandle | null = applyStandardLight(scene, renderer, "noon", sceneBounds);

  const texPool = createTexturePool(renderer);
  const createdMaterials: THREE.Material[] = [];
  const createdGeometries: THREE.BufferGeometry[] = [];
  const addedRoots: THREE.Object3D[] = [];

  const weatheredMatCache = new Map<string, THREE.MeshStandardMaterial>();
  function resolveMaterial(orig: THREE.Material): THREE.Material {
    const baseName = orig.name.replace(/\.\d+$/, "");
    const cfg = WEATHERED_SLOTS[baseName];
    if (cfg) {
      let m = weatheredMatCache.get(baseName);
      if (!m) {
        m = makeWeatheredMaterial(baseName, cfg, texPool);
        weatheredMatCache.set(baseName, m);
        createdMaterials.push(m);
      }
      return m;
    }
    if (orig instanceof THREE.MeshStandardMaterial) {
      if (baseName === "A1_WindowGlass") {
        orig.roughness = 0.07;
        orig.metalness = 0.14;
        orig.envMapIntensity = 1.35;
      }
      return orig;
    }
    return orig;
  }

  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);

  const [shellsGltf, kitsGltf, instancesResp] = await Promise.all([
    loader.loadAsync("/art-lab/experiments/A/A1/a1_shells.glb"),
    loader.loadAsync("/art-lab/experiments/A/A1/a1_kits.glb"),
    fetch("/art-lab/experiments/A/A1/a1_instances.json"),
  ]);
  const instanceMap = (await instancesResp.json()) as InstanceMap;

  // 1. Mount merged building shells + street
  const shellsRoot = shellsGltf.scene;
  shellsRoot.name = "A1_MergedShells";
  shellsRoot.traverse((obj) => {
    if (obj instanceof THREE.Mesh) {
      obj.castShadow = !obj.name.startsWith("Street_");
      obj.receiveShadow = true;
      if (Array.isArray(obj.material)) {
        obj.material = obj.material.map(resolveMaterial);
      } else if (obj.material) {
        obj.material = resolveMaterial(obj.material);
      }
    }
  });
  scene.add(shellsRoot);
  addedRoots.push(shellsRoot);

  // 2. Mount all Kit prototypes via THREE.InstancedMesh (1 InstancedMesh per prototype sub-material)
  const instGroup = new THREE.Group();
  instGroup.name = "A1_InstancedKits";

  // Index kit prototype sub-meshes by top-level node name (Kit_*)
  const protoMeshMap = new Map<string, THREE.Mesh[]>();
  kitsGltf.scene.updateMatrixWorld(true);
  for (const child of kitsGltf.scene.children) {
    const protoKey = child.name.replace(/\.\d+$/, "");
    const meshes: THREE.Mesh[] = [];
    child.traverse((n) => {
      if (n instanceof THREE.Mesh) meshes.push(n);
    });
    if (meshes.length > 0) {
      protoMeshMap.set(protoKey, meshes);
    }
  }

  const dummy = new THREE.Object3D();
  for (const [protoName, entries] of Object.entries(instanceMap)) {
    if (!entries || entries.length === 0) continue;
    const protoMeshes = protoMeshMap.get(protoName);
    if (!protoMeshes) {
      console.warn(`[A1] Missing kit prototype in a1_kits.glb: ${protoName}`);
      continue;
    }
    for (let mi = 0; mi < protoMeshes.length; mi++) {
      const srcMesh = protoMeshes[mi];
      // Do NOT call geo.applyMatrix4 on KHR_mesh_quantization Int16BufferAttribute (clamps to [-1..1])!
      // Instead compose srcMesh.matrixWorld directly into each InstancedMesh float32 transform matrix.
      const geo = srcMesh.geometry;
      const protoMatWorld = srcMesh.matrixWorld.clone();
      const mat = Array.isArray(srcMesh.material)
        ? resolveMaterial(srcMesh.material[0])
        : resolveMaterial(srcMesh.material);

      const im = new THREE.InstancedMesh(geo, mat, entries.length);
      im.name = `Inst_${protoName}_${mi}`;
      im.castShadow = true;
      im.receiveShadow = true;

      const finalMat = new THREE.Matrix4();
      for (let i = 0; i < entries.length; i++) {
        const e = entries[i];
        dummy.position.set(e.pos[0], e.pos[1], e.pos[2]);
        dummy.rotation.set(0, THREE.MathUtils.degToRad(e.rotY), 0);
        dummy.scale.set(e.scale[0], e.scale[1], e.scale[2]);
        dummy.updateMatrix();
        finalMat.multiplyMatrices(dummy.matrix, protoMatWorld);
        im.setMatrixAt(i, finalMat);
      }
      im.instanceMatrix.needsUpdate = true;
      im.computeBoundingSphere();
      instGroup.add(im);
    }
  }

  scene.add(instGroup);
  addedRoots.push(instGroup);

  return {
    setLight(_light: LightPresetName) {
      // Experiment A strictly locks standard noon lighting across A1/A2/A3 for fair facade comparison
      stdHandle = applyStandardLight(scene, renderer, "noon", sceneBounds);
    },
    dispose() {
      if (stdHandle) {
        stdHandle.dispose();
        stdHandle = null;
      }
      for (const r of addedRoots) scene.remove(r);
      for (const g of createdGeometries) g.dispose();
      for (const m of createdMaterials) m.dispose();
      texPool.dispose();
    },
  };
}
