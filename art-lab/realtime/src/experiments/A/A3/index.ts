import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { applyStandardLight, type StandardLightHandle } from "../../../core/standardLight";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";

/**
 * Zero-texture stylized PBR material driven strictly by:
 *  - COLOR_0 (`color`): Constrained Sanya palette
 *  - COLOR_1 (`color_1` -> aStyleAttr):
 *      R = BVH-baked Vertex AO
 *      G = Geometric Curvature (convex beveled edge wear vs concave crease accent)
 *      B = Height Darkening gradient (humid darker street plinth -> sun-washed upper tiers)
 *      A = Per-face Roughness encoding
 *  - Plus subtle pure-math procedural triplanar grain (0 image textures, 0 MB VRAM!)
 */
function createStylizedMaterial(
  name: string,
  metalness: number,
  roughnessOverride: number,
  colAttrName: string,
  styleAttrName: string
): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({
    name,
    color: 0xffffff,
    vertexColors: false,
    roughness: roughnessOverride >= 0 ? roughnessOverride : 0.78,
    metalness,
  });

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uUseRoughOverride = { value: roughnessOverride >= 0 ? 1.0 : 0.0 };
    shader.uniforms.uRoughOverride = { value: Math.max(0.05, roughnessOverride) };
    shader.uniforms.uEdgeStrength = { value: metalness < 0.5 ? 0.30 : 0.14 };

    shader.vertexShader = shader.vertexShader
      .replace(
        "#include <common>",
        /* glsl */ `
        #include <common>
        ${colAttrName ? `attribute vec4 ${colAttrName};` : ""}
        ${styleAttrName ? `attribute vec4 ${styleAttrName};` : ""}
        varying vec3 vPaletteCol;
        varying vec4 vStyleAttr;
        varying vec3 vA3WorldPos;
        varying vec3 vA3WorldNormal;
        `
      )
      .replace(
        "#include <begin_vertex>",
        /* glsl */ `
        #include <begin_vertex>
        vPaletteCol = ${colAttrName ? `${colAttrName}.rgb` : "vec3(0.6, 0.5, 0.4)"};
        vStyleAttr = ${styleAttrName ? styleAttrName : "vec4(1.0, 0.5, 0.85, 0.78)"};
        `
      )
      .replace(
        "#include <worldpos_vertex>",
        /* glsl */ `
        #include <worldpos_vertex>
        vA3WorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
        vA3WorldNormal = normalize(mat3(modelMatrix) * objectNormal);
        `
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        /* glsl */ `
        #include <common>
        uniform float uUseRoughOverride;
        uniform float uRoughOverride;
        uniform float uEdgeStrength;
        varying vec3 vPaletteCol;
        varying vec4 vStyleAttr;
        varying vec3 vA3WorldPos;
        varying vec3 vA3WorldNormal;

        float a3Hash(vec3 p) {
          p = fract(p * 0.3183099 + 0.1);
          p *= 17.0;
          return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
        }

        float a3Grain(vec3 p) {
          vec3 i = floor(p);
          vec3 f = fract(p);
          f = f * f * (3.0 - 2.0 * f);
          return mix(
            mix(mix(a3Hash(i + vec3(0,0,0)), a3Hash(i + vec3(1,0,0)), f.x),
                mix(a3Hash(i + vec3(0,1,0)), a3Hash(i + vec3(1,1,0)), f.x), f.y),
            mix(mix(a3Hash(i + vec3(0,0,1)), a3Hash(i + vec3(1,0,1)), f.x),
                mix(a3Hash(i + vec3(0,1,1)), a3Hash(i + vec3(1,1,1)), f.x), f.y), f.z
          );
        }
        `
      )
      .replace(
        "#include <color_fragment>",
        /* glsl */ `
        #include <color_fragment>
        // Decode baked per-vertex attributes (R=Vertex AO, G=Curvature, B=HeightDarkening, A=Roughness)
        float vAo = clamp(vStyleAttr.r, 0.14, 1.0);
        float vCurv = clamp(vStyleAttr.g, 0.0, 1.0);
        float vHeight = clamp(vStyleAttr.b, 0.32, 1.0);

        // Apply Vertex AO + Height Darkening (darker humid plinth, lighter sun-washed upper tiers)
        float shadeMul = mix(1.0, vAo * vHeight, 0.92);
        vec3 styCol = vPaletteCol * shadeMul;

        // Convex curvature edge wear: warm sun-bleached chalk ONLY along sharp beveled architectural corners
        float edgeWear = smoothstep(0.65, 0.94, vCurv) * uEdgeStrength;
        vec3 warmChalk = vec3(0.94, 0.90, 0.82);
        styCol = mix(styCol, warmChalk, edgeWear);

        // Concave crease darkening: cool coastal harbor-slate crevice line
        float crease = smoothstep(0.44, 0.18, vCurv) * 0.35;
        vec3 harborCrease = vec3(0.10, 0.14, 0.18);
        styCol = mix(styCol, harborCrease, crease);

        // Pure-math micro painterly stucco grain (zero image textures!)
        float grain = a3Grain(vA3WorldPos * 3.8) * 0.055 - 0.0275;
        diffuseColor.rgb = max(vec3(0.01), styCol * (1.0 + grain));
        `
      )
      .replace(
        "#include <roughnessmap_fragment>",
        /* glsl */ `
        float roughnessFactor = mix(clamp(vStyleAttr.a, 0.10, 0.96), uRoughOverride, uUseRoughOverride);
        `
      );
  };
  mat.customProgramCacheKey = () => `a3_stylized_${metalness.toFixed(2)}_${roughnessOverride.toFixed(2)}_${colAttrName}_${styleAttrName}`;
  return mat;
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer } = ctx;

  const sceneBounds = new THREE.Box3(
    new THREE.Vector3(-30, 0, -28),
    new THREE.Vector3(30, 78, 16)
  );
  let stdHandle: StandardLightHandle | null = applyStandardLight(scene, renderer, "noon", sceneBounds);

  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const gltf = await loader.loadAsync("/art-lab/experiments/A/A3/a3_stylized.glb");

  const materials: THREE.Material[] = [];
  const matCache = new Map<string, THREE.MeshStandardMaterial>();

  function getStylizedMat(origName: string, colAttr: string, styleAttr: string): THREE.MeshStandardMaterial {
    const baseName = origName.replace(/\.\d+$/, "");
    const key = `${baseName}_${colAttr}_${styleAttr}`;
    let m = matCache.get(key);
    if (!m) {
      if (baseName.includes("Glass")) {
        m = createStylizedMaterial(baseName, 0.14, 0.10, colAttr, styleAttr);
        m.envMapIntensity = 1.4;
      } else if (baseName.includes("Metal")) {
        m = createStylizedMaterial(baseName, 0.88, 0.24, colAttr, styleAttr);
      } else {
        m = createStylizedMaterial(baseName, 0.0, -1.0, colAttr, styleAttr);
      }
      matCache.set(key, m);
      materials.push(m);
    }
    return m;
  }

  const root = gltf.scene;
  root.name = "A3_StylizedMassing";
  root.traverse((obj) => {
    if (obj instanceof THREE.Mesh) {
      obj.castShadow = !obj.name.startsWith("Street_");
      obj.receiveShadow = true;
      // Detect exact attribute slots exported by Blender glTF (COLOR_0/1/2 -> color / _color_1 / _color_2)
      const attrs = Object.keys(obj.geometry.attributes);
      const hasColor2 = attrs.includes("color_2") || attrs.includes("_color_2");
      const c2Name = attrs.includes("color_2") ? "color_2" : (attrs.includes("_color_2") ? "_color_2" : "");
      const c1Name = attrs.includes("color_1") ? "color_1" : (attrs.includes("_color_1") ? "_color_1" : "");
      const colAttr = hasColor2 ? c1Name : (attrs.includes("color") ? "color" : c1Name);
      const styleAttr = hasColor2 ? c2Name : c1Name;
      const origMat = Array.isArray(obj.material) ? obj.material[0] : obj.material;
      const matName = origMat?.name || "A3_Mat_StylizedMatte";
      obj.material = getStylizedMat(matName, colAttr, styleAttr);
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
    },
  };
}
