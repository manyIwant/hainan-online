import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { applyStandardLight, type StandardLightHandle } from "../../../core/standardLight";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";

interface AtlasSpec {
  bname: "qilou" | "selfbuilt" | "tower";
  roomCols: number;
  roomRows: number;
  parallaxScale: number;
  tileRepeatY: number;
}

const ATLAS_SPECS: Record<string, AtlasSpec> = {
  A2_Mat_Qilou: { bname: "qilou", roomCols: 6.0, roomRows: 3.5, parallaxScale: 0.024, tileRepeatY: 1.0 },
  A2_Mat_SelfBuilt: { bname: "selfbuilt", roomCols: 5.0, roomRows: 6.0, parallaxScale: 0.028, tileRepeatY: 1.0 },
  A2_Mat_Tower: { bname: "tower", roomCols: 8.0, roomRows: 6.0, parallaxScale: 0.020, tileRepeatY: 1.0 },
};

const SIMPLE_COLORS: Record<string, { color: [number, number, number]; roughness: number; metalness: number }> = {
  A2_ConcreteRoof: { color: [0.50, 0.49, 0.46], roughness: 0.88, metalness: 0.0 },
  A2_SideQilou: { color: [0.76, 0.72, 0.62], roughness: 0.82, metalness: 0.0 },
  A2_SideSelf: { color: [0.74, 0.66, 0.58], roughness: 0.76, metalness: 0.0 },
  A2_SideTower: { color: [0.82, 0.76, 0.68], roughness: 0.78, metalness: 0.0 },
  A2_ArcadeWall: { color: [0.26, 0.25, 0.23], roughness: 0.86, metalness: 0.0 },
  A2_Stainless: { color: [0.84, 0.86, 0.88], roughness: 0.22, metalness: 0.92 },
  A2_SolarPanel: { color: [0.04, 0.07, 0.15], roughness: 0.14, metalness: 0.25 },
  A2_Curb: { color: [0.62, 0.60, 0.57], roughness: 0.84, metalness: 0.0 },
  A2_RoadWhite: { color: [0.78, 0.77, 0.73], roughness: 0.78, metalness: 0.0 },
  A2_TactileYellow: { color: [0.72, 0.54, 0.12], roughness: 0.72, metalness: 0.0 },
  A2_ContextGround: { color: [0.36, 0.35, 0.32], roughness: 0.92, metalness: 0.0 },
  A2_Awning: { color: [0.58, 0.15, 0.11], roughness: 0.68, metalness: 0.0 },
  A2_Sign: { color: [0.64, 0.12, 0.09], roughness: 0.40, metalness: 0.10 },
  A2_SignGreen: { color: [0.09, 0.32, 0.20], roughness: 0.42, metalness: 0.05 },
  A2_Foliage: { color: [0.14, 0.32, 0.11], roughness: 0.65, metalness: 0.0 },
  A2_Stool: { color: [0.68, 0.18, 0.14], roughness: 0.42, metalness: 0.0 },
};

/**
 * Custom MeshStandardMaterial with:
 *  - 8-step Parallax Occlusion Mapping (POM) driven by Blender-baked height map (orm.a)
 *  - Micro parallax self-shadowing toward noon sun direction for crisp 3m recessed window depth
 *  - 3D Ray-Box Interior Mapping inside window glass regions (albedo.a > 0.45):
 *    virtual room depth, randomized per-room interiors (curtains/furniture/ceiling lamps),
 *    warm emissive glow for lit rooms, and Fresnel glass reflection.
 */
function createInteriorMappingMaterial(
  name: string,
  spec: AtlasSpec,
  albedoTex: THREE.Texture,
  normalTex: THREE.Texture,
  ormTex: THREE.Texture,
  sunDir: THREE.Vector3
): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({
    name,
    map: albedoTex,
    normalMap: normalTex,
    normalScale: new THREE.Vector2(1.0, 1.0),
    roughness: 0.85,
    metalness: 0.0,
    transparent: false,
  });

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uOrmMap = { value: ormTex };
    shader.uniforms.uRoomGrid = { value: new THREE.Vector2(spec.roomCols, spec.roomRows) };
    shader.uniforms.uParallaxScale = { value: spec.parallaxScale };
    shader.uniforms.uSunDir = { value: sunDir.clone().normalize() };

    shader.vertexShader = shader.vertexShader
      .replace(
        "#include <common>",
        /* glsl */ `
        #include <common>
        varying vec3 vA2WorldPos;
        varying vec3 vA2WorldNormal;
        varying vec2 vA2RawUv;
        `
      )
      .replace(
        "#include <uv_vertex>",
        /* glsl */ `
        #include <uv_vertex>
        vA2RawUv = uv;
        `
      )
      .replace(
        "#include <worldpos_vertex>",
        /* glsl */ `
        #include <worldpos_vertex>
        vA2WorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
        vA2WorldNormal = normalize(mat3(modelMatrix) * objectNormal);
        `
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        /* glsl */ `
        #include <common>
        uniform sampler2D uOrmMap;
        uniform vec2 uRoomGrid;
        uniform float uParallaxScale;
        uniform vec3 uSunDir;
        varying vec3 vA2WorldPos;
        varying vec3 vA2WorldNormal;
        varying vec2 vA2RawUv;

        float a2Hash21(vec2 p) {
          p = fract(p * vec2(234.34, 435.345));
          p += dot(p, p + 34.23);
          return fract(p.x * p.y);
        }

        // Cotangent frame from screen-space derivatives (works cleanly on any wall orientation)
        mat3 a2CotangentFrame(vec3 N, vec3 p, vec2 uv) {
          vec3 dp1 = dFdx(p);
          vec3 dp2 = dFdy(p);
          vec2 duv1 = dFdx(uv);
          vec2 duv2 = dFdy(uv);
          vec3 dp2perp = cross(dp2, N);
          vec3 dp1perp = cross(N, dp1);
          vec3 T = dp2perp * duv1.x + dp1perp * duv2.x;
          vec3 B = dp2perp * duv1.y + dp1perp * duv2.y;
          float invmax = inversesqrt(max(dot(T, T), dot(B, B)) + 1e-6);
          return mat3(T * invmax, B * invmax, N);
        }

        // True 3D Ray-Box Interior Mapping inside a virtual room cell
        void a2InteriorMapping(
          vec2 uvRoom, vec2 roomId, vec3 viewDirTS,
          out vec3 outRoomAlbedo, out vec3 outRoomEmissive
        ) {
          // Local position on front glass plane [-1..+1] x [-1..+1], z = +1 (front) -> -1 (back)
          vec2 fuv = fract(uvRoom) * 2.0 - 1.0;
          // Ray goes INTO the room (-Z in tangent space)
          vec3 ray = normalize(vec3(-viewDirTS.x, -viewDirTS.y, -max(0.18, abs(viewDirTS.z))));
          // Scale room depth relative to width/height
          vec3 roomScale = vec3(1.0, 1.0, 1.35);
          vec3 ro = vec3(fuv.x, fuv.y, 1.0) * roomScale;
          vec3 rd = ray;

          // Intersect 3 pairs of box planes at +-roomScale
          vec3 invRd = 1.0 / (rd + sign(rd) * 1e-5);
          vec3 tPlane = (sign(rd) * roomScale - ro) * invRd;
          float tHit = min(min(tPlane.x, tPlane.y), tPlane.z);
          vec3 hitPos = (ro + rd * tHit) / roomScale; // normalized in [-1..+1]^3

          float rnd1 = a2Hash21(roomId);
          float rnd2 = a2Hash21(roomId + vec2(17.3, 9.1));
          float rnd3 = a2Hash21(roomId + vec2(43.7, 29.5));

          // Per-room randomized interior wall & floor palette
          vec3 wallTint = mix(
            vec3(0.24, 0.25, 0.27),
            mix(vec3(0.46, 0.40, 0.32), vec3(0.32, 0.36, 0.34), rnd2),
            rnd1
          );
          vec3 floorTint = mix(vec3(0.16, 0.13, 0.10), vec3(0.26, 0.24, 0.21), rnd3);
          vec3 ceilTint = vec3(0.42, 0.41, 0.38);

          vec3 surfCol = wallTint;
          float emitMask = 0.0;

          if (abs(hitPos.z + 1.0) < 0.03) {
            // Back wall: subtle furniture/painting/bookshelf bands
            float wainscot = smoothstep(-0.25, -0.20, hitPos.y);
            float artBox = step(abs(hitPos.x - (rnd2 - 0.5) * 0.6), 0.32) * step(abs(hitPos.y - 0.15), 0.28);
            surfCol = mix(wallTint * 0.65, wallTint * 0.92, wainscot);
            surfCol = mix(surfCol, mix(vec3(0.38, 0.22, 0.16), vec3(0.18, 0.30, 0.36), rnd3), artBox * 0.55);
          } else if (hitPos.y < -0.97) {
            // Floor with subtle tile grid
            float grid = smoothstep(0.04, 0.08, abs(fract(hitPos.x * 3.0) - 0.5));
            surfCol = floorTint * (0.85 + 0.15 * grid);
          } else if (hitPos.y > 0.97) {
            // Ceiling + bright ceiling lamp rectangle
            float lamp = step(abs(hitPos.x), 0.35) * step(abs(hitPos.z), 0.30);
            surfCol = ceilTint;
            emitMask = lamp * 1.4;
          } else {
            // Left/Right side walls (shaded by depth)
            float depthFade = clamp((hitPos.z + 1.0) * 0.5, 0.18, 1.0);
            surfCol = wallTint * (0.52 + 0.38 * depthFade);
          }

          // Optional vertical curtain/blinds edge along window sides
          float curtainW = 0.18 + 0.32 * rnd3;
          float inCurtain = step(1.0 - curtainW, abs(fuv.x)) * step(0.35, rnd2);
          vec3 curtainCol = mix(vec3(0.50, 0.46, 0.38), vec3(0.28, 0.36, 0.38), rnd1);
          surfCol = mix(surfCol, curtainCol * (0.75 + 0.25 * sin(fuv.x * 40.0)), inCurtain * 0.85);

          // Depth ambient occlusion inside room
          float roomDepthAo = clamp(0.35 + 0.65 * (hitPos.z * 0.5 + 0.5), 0.22, 1.0);
          float isLit = smoothstep(0.56, 0.72, rnd1);
          vec3 warmLamp = vec3(1.0, 0.76, 0.44);

          outRoomAlbedo = surfCol * roomDepthAo * mix(0.45, 0.92, isLit);
          outRoomEmissive = warmLamp * isLit * (0.14 + emitMask * 0.55) * (1.0 - inCurtain * 0.65);
        }
        `
      )
      .replace(
        "#include <map_fragment>",
        /* glsl */ `
        vec3 a2V = normalize(cameraPosition - vA2WorldPos);
        vec3 a2N = normalize(vA2WorldNormal);
        mat3 a2TBN = a2CotangentFrame(a2N, vA2WorldPos, vA2RawUv);
        vec3 a2ViewTS = normalize(transpose(a2TBN) * a2V);
        vec3 a2SunTS = normalize(transpose(a2TBN) * uSunDir);

        // 8-step Parallax Occlusion Mapping (POM) using baked height in orm.a
        vec2 a2Uv = vMapUv;
        float a2Layers = 8.0;
        float a2LayerDepth = 1.0 / a2Layers;
        vec2 a2P = (a2ViewTS.xy / max(0.25, abs(a2ViewTS.z))) * uParallaxScale;
        vec2 a2DeltaUv = a2P / a2Layers;

        vec2 a2CurrUv = a2Uv + a2P * 0.5;
        float a2CurrLayer = 1.0;
        float a2CurrH = texture2D(uOrmMap, a2CurrUv).a;
        for (int i = 0; i < 8; i++) {
          if (a2CurrH >= a2CurrLayer) break;
          a2CurrUv -= a2DeltaUv;
          a2CurrH = texture2D(uOrmMap, a2CurrUv).a;
          a2CurrLayer -= a2LayerDepth;
        }
        vec2 a2ParUv = a2CurrUv;

        // Micro parallax self-shadowing along noon sun vector (enhances 3m recessed window shadow!)
        float hCenter = texture2D(uOrmMap, a2ParUv).a;
        vec2 sunStepUv = (a2SunTS.xy / max(0.35, abs(a2SunTS.z))) * (uParallaxScale * 0.85);
        float hSun1 = texture2D(uOrmMap, a2ParUv + sunStepUv * 0.45).a;
        float hSun2 = texture2D(uOrmMap, a2ParUv + sunStepUv * 0.90).a;
        float parShadow = 1.0 - clamp((max(hSun1, hSun2) - hCenter) * 2.6, 0.0, 0.62);

        vec4 a2AlbSample = texture2D(map, a2ParUv);
        vec4 a2OrmSample = texture2D(uOrmMap, a2ParUv);
        // Albedo alpha encodes walls=1.0 (opaque), windows=0.5 -> invert cleanly
        float a2WinMask = smoothstep(0.74, 0.56, a2AlbSample.a);

        // Facade diffuse = baked albedo * baked AO * parallax self-shadow
        vec3 a2WallCol = a2AlbSample.rgb * mix(1.0, a2OrmSample.r, 0.72) * parShadow;

        // Interior Mapping inside window regions
        vec2 roomCoord = vA2RawUv * uRoomGrid;
        vec2 roomId = floor(roomCoord);
        vec3 roomAlb, roomEmit;
        a2InteriorMapping(roomCoord, roomId, a2ViewTS, roomAlb, roomEmit);

        // Fresnel glass tint over interior
        float ndv = clamp(dot(a2N, a2V), 0.0, 1.0);
        float fresnel = 0.04 + 0.96 * pow(1.0 - ndv, 4.0);
        vec3 skyReflTint = vec3(0.42, 0.56, 0.68);
        vec3 a2GlassCol = mix(roomAlb, skyReflTint, fresnel * 0.55);

        diffuseColor.rgb = mix(a2WallCol, a2GlassCol, a2WinMask);
        float a2OutRough = mix(clamp(a2OrmSample.g, 0.14, 0.96), 0.07, a2WinMask);
        float a2OutMetal = mix(a2OrmSample.b, 0.14, a2WinMask);
        vec3 a2OutEmissive = roomEmit * a2WinMask;
        `
      )
      .replace(
        "#include <roughnessmap_fragment>",
        /* glsl */ `
        float roughnessFactor = a2OutRough;
        `
      )
      .replace(
        "#include <metalnessmap_fragment>",
        /* glsl */ `
        float metalnessFactor = a2OutMetal;
        `
      )
      .replace(
        "#include <emissivemap_fragment>",
        /* glsl */ `
        #include <emissivemap_fragment>
        totalEmissiveRadiance += a2OutEmissive;
        `
      )
      .replace(
        "#include <normal_fragment_maps>",
        /* glsl */ `
        #ifdef USE_NORMALMAP_TANGENTSPACE
          vec3 a2MapN = texture2D( normalMap, a2ParUv ).xyz * 2.0 - 1.0;
          a2MapN.xy *= normalScale * (1.0 - a2WinMask * 0.92);
          normal = normalize( a2TBN * a2MapN );
        #endif
        `
      );
  };
  mat.customProgramCacheKey = () => `a2_interior_pom_${spec.bname}`;
  return mat;
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer } = ctx;

  const sceneBounds = new THREE.Box3(
    new THREE.Vector3(-30, 0, -28),
    new THREE.Vector3(30, 78, 16)
  );
  let stdHandle: StandardLightHandle | null = applyStandardLight(scene, renderer, "noon", sceneBounds);
  const sunDir = stdHandle.sunDirection.clone();

  const texLoader = new THREE.TextureLoader();
  const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const textures: THREE.Texture[] = [];
  const materials: THREE.Material[] = [];

  function loadTex(url: string, srgb: boolean, repeat = true): THREE.Texture {
    const t = texLoader.load(url);
    t.wrapS = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
    t.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
    t.anisotropy = maxAniso;
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.flipY = false; // glTF UV convention!
    textures.push(t);
    return t;
  }

  // Load 2048 baked atlases (albedo, normal, orm) per building type
  const atlasMats = new Map<string, THREE.MeshStandardMaterial>();
  for (const [matName, spec] of Object.entries(ATLAS_SPECS)) {
    const base = `/art-lab/experiments/A/A2/atlases/${spec.bname}`;
    const alb = loadTex(`${base}_albedo.png`, true, true);
    const nor = loadTex(`${base}_normal.png`, false, true);
    const orm = loadTex(`${base}_orm.png`, false, true);
    // glTF UV v=0 corresponds to top of PNG image -> flipY=false aligns floor 1F at bottom and roof at top!
    alb.flipY = false;
    nor.flipY = false;
    orm.flipY = false;
    const m = createInteriorMappingMaterial(matName, spec, alb, nor, orm, sunDir);
    atlasMats.set(matName, m);
    materials.push(m);
  }

  // Street CC0 asphalt & sidewalk textures for parity
  function makeStreetMat(slot: string, tint: [number, number, number], uvScale: number): THREE.MeshStandardMaterial {
    const alb = texLoader.load(`/assets/textures/${slot}/albedo.jpg`);
    const nor = texLoader.load(`/assets/textures/${slot}/normal.jpg`);
    const rgh = texLoader.load(`/assets/textures/${slot}/roughness.jpg`);
    for (const t of [alb, nor, rgh]) {
      t.wrapS = THREE.RepeatWrapping;
      t.wrapT = THREE.RepeatWrapping;
      t.repeat.set(uvScale, uvScale);
      t.anisotropy = maxAniso;
      textures.push(t);
    }
    alb.colorSpace = THREE.SRGBColorSpace;
    nor.colorSpace = THREE.NoColorSpace;
    rgh.colorSpace = THREE.NoColorSpace;
    const m = new THREE.MeshStandardMaterial({
      color: new THREE.Color().setRGB(tint[0], tint[1], tint[2], THREE.LinearSRGBColorSpace),
      map: alb,
      normalMap: nor,
      roughnessMap: rgh,
      roughness: 0.88,
      metalness: 0.0,
    });
    materials.push(m);
    return m;
  }

  const streetAsphaltMat = makeStreetMat("asphalt_road", [0.34, 0.35, 0.37], 0.25);
  const streetSidewalkMat = makeStreetMat("oldtown_tile", [0.74, 0.71, 0.65], 0.55);

  const simpleMatCache = new Map<string, THREE.MeshStandardMaterial>();
  function resolveMaterial(orig: THREE.Material): THREE.Material {
    const baseName = orig.name.replace(/\.\d+$/, "");
    const am = atlasMats.get(baseName);
    if (am) return am;
    if (baseName === "A2_Asphalt") return streetAsphaltMat;
    if (baseName === "A2_Sidewalk") return streetSidewalkMat;
    const sc = SIMPLE_COLORS[baseName];
    if (sc) {
      let m = simpleMatCache.get(baseName);
      if (!m) {
        m = new THREE.MeshStandardMaterial({
          name: baseName,
          color: new THREE.Color().setRGB(sc.color[0], sc.color[1], sc.color[2], THREE.LinearSRGBColorSpace),
          roughness: sc.roughness,
          metalness: sc.metalness,
        });
        simpleMatCache.set(baseName, m);
        materials.push(m);
      }
      return m;
    }
    return orig;
  }

  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const gltf = await loader.loadAsync("/art-lab/experiments/A/A2/a2_scene.glb");

  const root = gltf.scene;
  root.name = "A2_BakedCardScene";
  root.traverse((obj) => {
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
  scene.add(root);

  return {
    setLight(_light: LightPresetName) {
      stdHandle = applyStandardLight(scene, renderer, "noon", sceneBounds);
    },
    dispose() {
      if (stdHandle) {
        stdHandle.dispose();
        stdHandle = null;
      }
      scene.remove(root);
      for (const m of materials) m.dispose();
      for (const t of textures) t.dispose();
    },
  };
}
