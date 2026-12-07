import * as THREE from "three";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";
import {
  applyExperimentDLight,
  createDemHills,
  createSanyaWater,
  loadMeshoptGlb,
  loadSceneData,
  type DLightRig,
  type SkylineBuildingSpec,
} from "../shared";

/**
 * D2 — Hero Landmark + 3-Depth-Layer Baked Impostor Skyline (F2 Performance Validation)
 *
 * Key architectural divergence from D1:
 *  - Shared PMREM IBL on hero towers (zero per-tower CubeCamera render targets)
 *  - Entire 56-building Sanya Bay coastal skyline replaced by 3 explicit depth layers
 *    of crossed billboard impostor cards (4 tris/building = 224 tris total, 3 draw calls!)
 *    mapped to the baked 1024x512 RGBA atlas (`skyline_impostor_atlas.png`)
 *  - Custom 3-Tier Aerial Perspective Shader producing unmistakable >=3 skyline depth strata
 */
interface ImpostorLayerHandle {
  group: THREE.Group;
  syncLight: (mode: "noon" | "dusk" | "night", sunDir: THREE.Vector3, fogColor: THREE.Color) => void;
  dispose: () => void;
}

function createD2ImpostorSkyline(
  scene: THREE.Scene,
  buildings: SkylineBuildingSpec[],
  islandCenter: [number, number, number]
): ImpostorLayerHandle {
  const group = new THREE.Group();
  group.name = "SkylineImpostor_3Layer";

  const texLoader = new THREE.TextureLoader();
  const atlasTex = texLoader.load("/art-lab/experiments/D/D2/skyline_impostor_atlas.png");
  atlasTex.colorSpace = THREE.SRGBColorSpace;
  atlasTex.anisotropy = 4;

  const disposables: Array<{ dispose: () => void }> = [atlasTex];
  const layerMats = new Map<1 | 2 | 3, THREE.ShaderMaterial>();

  const piX = islandCenter[0];
  const piZ = islandCenter[2];

  // Explicit 3-tier aerial perspective haze factors: Near (0.05) -> Mid (0.36) -> Far (0.64)
  const layerHazeFactor: Record<1 | 2 | 3, number> = {
    1: 0.05,
    2: 0.36,
    3: 0.64,
  };

  for (const lid of [1, 2, 3] as const) {
    const positions: number[] = [];
    const normals: number[] = [];
    const uvs: number[] = [];

    const subset = buildings.filter((b) => b.depth_layer === lid);
    subset.forEach((b, idx) => {
      const [bx, , bz] = b.centroid_gltf;
      const bh = b.height_m;
      const bw = Math.max(18.0, b.major_m * 1.05);

      let dx = piX - bx;
      let dz = piZ - bz;
      const dl = Math.hypot(dx, dz) || 1.0;
      dx /= dl;
      dz /= dl;
      const tx = -dz;
      const tz = dx;

      const arch = idx % 8;
      const u0 = arch / 8.0 + 0.004;
      const u1 = (arch + 1) / 8.0 - 0.004;

      // 2 crossed billboard quads per building = 4 triangles!
      const axes: [number, number, number, number][] = [
        [tx, tz, dx, dz],
        [dx, dz, -tx, -tz],
      ];
      for (const [ax, az, nx, nz] of axes) {
        const hx = ax * (bw * 0.5);
        const hz = az * (bw * 0.5);
        positions.push(
          bx - hx, 0, bz - hz,   bx + hx, 0, bz + hz,   bx + hx, bh, bz + hz,
          bx - hx, 0, bz - hz,   bx + hx, bh, bz + hz,  bx - hx, bh, bz - hz
        );
        for (let k = 0; k < 6; k++) normals.push(nx, 0.12, nz);
        uvs.push(u0, 0, u1, 0, u1, 1, u0, 0, u1, 1, u0, 1);
      }
    });

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
    geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));

    const mat = new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      uniforms: {
        uAtlas: { value: atlasTex },
        uSunDir: { value: new THREE.Vector3(0.3, 0.93, 0.17).normalize() },
        uHazeColor: { value: new THREE.Color("#93bedd") },
        uHazeFactor: { value: layerHazeFactor[lid] },
        uTint: { value: new THREE.Color(lid === 1 ? "#fff7eb" : lid === 2 ? "#d4e6f2" : "#b2d1e8") },
      },
      vertexShader: /* glsl */ `
        varying vec2 vUv;
        varying vec3 vNormal;
        varying vec3 vWorldPos;
        void main() {
          vUv = uv;
          vNormal = normalize(mat3(modelMatrix) * normal);
          vec4 wp = modelMatrix * vec4(position, 1.0);
          vWorldPos = wp.xyz;
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform sampler2D uAtlas;
        uniform vec3 uSunDir;
        uniform vec3 uHazeColor;
        uniform float uHazeFactor;
        uniform vec3 uTint;
        varying vec2 vUv;
        varying vec3 vNormal;
        varying vec3 vWorldPos;
        void main() {
          vec4 tex = texture2D(uAtlas, vUv);
          if (tex.a < 0.45) discard;
          // Two-sided soft architectural diffuse + tropical sky fill
          float ndl = abs(dot(normalize(vNormal), normalize(uSunDir)));
          float lighting = 0.58 + 0.58 * ndl;
          vec3 lit = tex.rgb * uTint * lighting;
          // Explicit 3-tier aerial perspective depth stratification + subtle vertical base mist
          float baseMist = smoothstep(45.0, 0.0, vWorldPos.y) * 0.14;
          vec3 col = mix(lit, uHazeColor, clamp(uHazeFactor + baseMist, 0.0, 0.82));
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }
      `,
    });

    disposables.push(geo, mat);
    layerMats.set(lid, mat);

    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = `SkylineImpostor_Layer${lid}`;
    mesh.castShadow = false;
    mesh.receiveShadow = false;
    group.add(mesh);
  }

  scene.add(group);

  return {
    group,
    syncLight(mode, sunDir, fogColor) {
      for (const [lid, mat] of layerMats.entries()) {
        mat.uniforms.uSunDir.value.copy(sunDir);
        if (mode === "dusk") {
          mat.uniforms.uHazeColor.value.set("#cf8c68");
          mat.uniforms.uTint.value.set(lid === 1 ? "#f2c6a6" : lid === 2 ? "#c2a2a8" : "#9688a6");
        } else if (mode === "night") {
          mat.uniforms.uHazeColor.value.copy(fogColor);
          mat.uniforms.uTint.value.set(lid === 1 ? "#3e4c62" : lid === 2 ? "#2c3a52" : "#1f2b40");
        } else {
          mat.uniforms.uHazeColor.value.set("#8bb9dc");
          mat.uniforms.uTint.value.set(lid === 1 ? "#fff4e2" : lid === 2 ? "#cce0ee" : "#a8cae4");
        }
      }
    },
    dispose() {
      scene.remove(group);
      for (const d of disposables) d.dispose();
    },
  };
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer } = ctx;
  const sdata = await loadSceneData();

  const [towersGrp, bridgeGrp, envGrp] = await Promise.all([
    loadMeshoptGlb("/art-lab/experiments/D/assets/phoenix_towers_d1.glb"),
    loadMeshoptGlb("/art-lab/experiments/D/assets/phoenix_bridge.glb"),
    loadMeshoptGlb("/art-lab/experiments/D/assets/phoenix_island_env.glb"),
  ]);

  // Performance-tuned shadow flags: hero towers & bridge cast shadows; low-rise props skip shadow pass
  envGrp.traverse((obj) => {
    if ((obj as THREE.Mesh).isMesh) {
      obj.castShadow = false;
      obj.receiveShadow = true;
    }
  });

  // Tune hero tower glass to use fast shared PMREM environment (no per-tower CubeCamera overhead!)
  towersGrp.traverse((obj) => {
    if (!(obj as THREE.Mesh).isMesh) return;
    const mesh = obj as THREE.Mesh;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const m of mats) {
      if (m instanceof THREE.MeshStandardMaterial && m.name.includes("PhoenixGlass")) {
        m.color.setRGB(0.045, 0.12, 0.18);
        m.roughness = 0.08;
        m.metalness = 0.25;
        m.envMapIntensity = 1.45;
        m.needsUpdate = true;
      }
    }
  });

  scene.add(towersGrp, bridgeGrp, envGrp);

  const water = createSanyaWater(scene);
  const hills = createDemHills(scene, sdata.dem_hills);
  const impostors = createD2ImpostorSkyline(scene, sdata.skyline_buildings, sdata.phoenix_island.centroid_gltf);

  let lightRig: DLightRig | null = null;
  const applyLight = (light: LightPresetName) => {
    lightRig = applyExperimentDLight(scene, renderer, light);
    water.syncLight(lightRig.mode, lightRig.sunDirection, lightRig.fogColor, false);
    impostors.syncLight(lightRig.mode, lightRig.sunDirection, lightRig.fogColor);
  };

  applyLight(ctx.light);

  return {
    setLight(light) {
      applyLight(light);
    },
    update(_dtSec, elapsedSec) {
      water.update(elapsedSec);
    },
    dispose() {
      lightRig?.dispose();
      water.dispose();
      hills.dispose();
      impostors.dispose();
      scene.remove(towersGrp, bridgeGrp, envGrp);
    },
  };
}

export default mount;
