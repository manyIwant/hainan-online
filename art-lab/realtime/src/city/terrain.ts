import * as THREE from "three";
import type { TerrainAndSdfData } from "./types";
import type { MasterMaterialLibrary } from "./materials";

export interface TerrainSystem {
  group: THREE.Group;
  coreMesh: THREE.Mesh;
  macroMesh: THREE.Mesh;
  sdfTex: THREE.DataTexture;
  sdfBounds: THREE.Vector4; // (minX, minZ, invSpanX, invSpanZ)
  sampleGroundHeight: (x: number, z: number) => number;
  sampleCoastSdf: (x: number, z: number) => number; // >0 inland, <0 seaward
  update: (elapsedSec: number, cameraY: number, sunDir: THREE.Vector3, sunIntensity: number) => void;
  dispose: () => void;
}

function bilinearSample(
  xs: number[],
  zs: number[],
  grid: number[][],
  x: number,
  z: number
): number | null {
  const nx = xs.length;
  const nz = zs.length;
  if (nx < 2 || nz < 2) return null;
  const x0 = xs[0];
  const x1 = xs[nx - 1];
  const z0 = zs[0];
  const z1 = zs[nz - 1];
  if (x < x0 || x > x1 || z < z0 || z > z1) return null;

  const fx = ((x - x0) / (x1 - x0)) * (nx - 1);
  const fz = ((z - z0) / (z1 - z0)) * (nz - 1);
  const ix = Math.min(nx - 2, Math.max(0, Math.floor(fx)));
  const iz = Math.min(nz - 2, Math.max(0, Math.floor(fz)));
  const tx = fx - ix;
  const tz = fz - iz;

  const v00 = grid[iz][ix];
  const v10 = grid[iz][ix + 1];
  const v01 = grid[iz + 1][ix];
  const v11 = grid[iz + 1][ix + 1];

  const a = v00 * (1 - tx) + v10 * tx;
  const b = v01 * (1 - tx) + v11 * tx;
  return a * (1 - tz) + b * tz;
}

function buildGridGeometry(
  xs: number[],
  zs: number[],
  heights: number[][],
  sdfs: number[][],
  depressCoreRect: boolean
): THREE.BufferGeometry {
  const nx = xs.length;
  const nz = zs.length;
  const count = nx * nz;

  const positions = new Float32Array(count * 3);
  const uvs = new Float32Array(count * 2);
  const aSdf = new Float32Array(count);

  for (let j = 0; j < nz; j++) {
    const z = zs[j];
    for (let i = 0; i < nx; i++) {
      const x = xs[i];
      let h = heights[j][i];
      if (depressCoreRect && x >= -135 && x <= 375 && z >= -555 && z <= -145) {
        h = Math.min(h, -1.2);
      }
      const idx = j * nx + i;
      positions[idx * 3 + 0] = x;
      positions[idx * 3 + 1] = h;
      positions[idx * 3 + 2] = z;
      uvs[idx * 2 + 0] = x * 0.14;
      uvs[idx * 2 + 1] = z * 0.14;
      aSdf[idx] = sdfs[j][i];
    }
  }

  const indices = new Uint32Array((nx - 1) * (nz - 1) * 6);
  let ptr = 0;
  for (let j = 0; j < nz - 1; j++) {
    for (let i = 0; i < nx - 1; i++) {
      const a = j * nx + i;
      const b = a + 1;
      const c = a + nx;
      const d = c + 1;
      // +X right, +Z south -> (c - a) = +Z, (b - a) = +X -> (c - a) x (b - a) = +Y up!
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
  geo.setAttribute("aCoastSdf", new THREE.BufferAttribute(aSdf, 1));
  geo.setIndex(new THREE.BufferAttribute(indices, 1));
  geo.computeVertexNormals();
  return geo;
}

function createCoreSdfTexture(
  data: TerrainAndSdfData,
  sampleHeight: (x: number, z: number) => number,
  sampleSdf: (x: number, z: number) => number
): { tex: THREE.DataTexture; bounds: THREE.Vector4 } {
  const core = data.grids.core;
  const minX = core.xs[0];
  const maxX = core.xs[core.xs.length - 1];
  const minZ = core.zs[0];
  const maxZ = core.zs[core.zs.length - 1];

  const size = 512;
  const buf = new Float32Array(size * size * 4);
  for (let iy = 0; iy < size; iy++) {
    const z = minZ + (iy / (size - 1)) * (maxZ - minZ);
    for (let ix = 0; ix < size; ix++) {
      const x = minX + (ix / (size - 1)) * (maxX - minX);
      const landSdf = sampleSdf(x, z); // >0 inland, <0 seaward
      const h = sampleHeight(x, z);
      const seawardDist = -landSdf; // >0 in sea, <=0 on land
      const depth = seawardDist > 0 ? Math.max(0.0, -h, seawardDist * 0.045) : 0.0;
      const idx = (iy * size + ix) * 4;
      buf[idx + 0] = seawardDist;
      buf[idx + 1] = depth;
      buf[idx + 2] = h;
      buf[idx + 3] = 1.0;
    }
  }

  const tex = new THREE.DataTexture(buf, size, size, THREE.RGBAFormat, THREE.FloatType);
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;

  const bounds = new THREE.Vector4(minX, minZ, 1.0 / (maxX - minX), 1.0 / (maxZ - minZ));
  return { tex, bounds };
}

export function createTerrainSystem(
  data: TerrainAndSdfData,
  mats: MasterMaterialLibrary,
  csmSetup: (m: THREE.Material) => void
): TerrainSystem {
  const group = new THREE.Group();
  group.name = "R2_TerrainSystem";

  const core = data.grids.core;
  const macro = data.grids.macro;

  const sampleGroundHeight = (x: number, z: number): number => {
    const hc = bilinearSample(core.xs, core.zs, core.heights, x, z);
    if (hc !== null) return hc;
    const hm = bilinearSample(macro.xs, macro.zs, macro.heights, x, z);
    if (hm !== null) return hm;
    return -4.0;
  };

  const sampleCoastSdf = (x: number, z: number): number => {
    const sc = bilinearSample(core.xs, core.zs, core.sdf, x, z);
    if (sc !== null) return sc;
    const sm = bilinearSample(macro.xs, macro.zs, macro.sdf, x, z);
    if (sm !== null) return sm;
    return x < 0 ? x : x;
  };

  const { tex: sdfTex, bounds: sdfBounds } = createCoreSdfTexture(
    data,
    sampleGroundHeight,
    sampleCoastSdf
  );

  // Smooth multi-zone coastal terrain material:
  // underwater seabed (with height-gated C2 caustics) -> glossy wet tidal swash sand
  // -> dry warm coral beach sand -> coastal park grass & urban ground -> E1 HeightFog
  const terrainUniforms = {
    uTime: { value: 0 },
    uCausticsWeight: { value: 1.0 },
    uSunIntensity: { value: 3.85 },
    uGrassTex: { value: mats.grassMat.map },
    uGrassNrm: { value: mats.grassMat.normalMap },
    uSandTex: { value: mats.sandMat.map },
    uSandNrm: { value: mats.sandMat.normalMap },
    uWetness: mats.wetnessUniforms.uWetness,
    uHeightFogEnabled: mats.heightFogUniforms.uHeightFogEnabled,
    uFogColor: mats.heightFogUniforms.uFogColor,
    uSunInscatterColor: mats.heightFogUniforms.uSunInscatterColor,
    uSunDir: mats.heightFogUniforms.uSunDir,
    uFogDensity: mats.heightFogUniforms.uFogDensity,
    uFogHeightFalloff: mats.heightFogUniforms.uFogHeightFalloff,
    uFogBaseHeight: mats.heightFogUniforms.uFogBaseHeight,
    uInscatterPower: mats.heightFogUniforms.uInscatterPower,
    uInscatterStrength: mats.heightFogUniforms.uInscatterStrength,
  };

  const coreMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color("#ffffff"),
    roughness: 0.90,
    metalness: 0.0,
  });

  coreMat.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, terrainUniforms);

    shader.vertexShader = shader.vertexShader
      .replace(
        "#include <common>",
        `#include <common>
        attribute float aCoastSdf;
        varying float vCoastSdf;
        varying vec3 vTerrWorldPos;`
      )
      .replace(
        "#include <worldpos_vertex>",
        `#include <worldpos_vertex>
        vCoastSdf = aCoastSdf;
        vTerrWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        `#include <common>
        varying float vCoastSdf;
        varying vec3 vTerrWorldPos;
        uniform float uTime;
        uniform float uCausticsWeight;
        uniform float uSunIntensity;
        uniform sampler2D uGrassTex;
        uniform sampler2D uSandTex;
        uniform float uWetness;
        uniform float uHeightFogEnabled;
        uniform vec3 uFogColor;
        uniform vec3 uSunInscatterColor;
        uniform vec3 uSunDir;
        uniform float uFogDensity;
        uniform float uFogHeightFalloff;
        uniform float uFogBaseHeight;
        uniform float uInscatterPower;
        uniform float uInscatterStrength;

        float terrHash(vec2 p) {
          p = fract(p * vec2(127.1, 311.7));
          p += dot(p, p + 34.5);
          return fract(p.x * p.y);
        }
        float terrNoise(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          f = f * f * (3.0 - 2.0 * f);
          return mix(
            mix(terrHash(i), terrHash(i + vec2(1.0, 0.0)), f.x),
            mix(terrHash(i + vec2(0.0, 1.0)), terrHash(i + vec2(1.0, 1.0)), f.x),
            f.y
          );
        }
        float terrCaustic(vec2 p, float t) {
          vec2 q1 = p * 0.95 + vec2(t * 0.24, -t * 0.16);
          vec2 q2 = p * 1.35 + vec2(-t * 0.19, t * 0.22);
          float a = abs(sin(q1.x + sin(q1.y * 1.2 + t * 0.5)) * cos(q1.y + cos(q1.x * 1.1)));
          float b = abs(sin(q2.x * 1.1 - sin(q2.y + t * 0.4)) * cos(q2.y * 0.9 + sin(q2.x)));
          return pow(1.0 - min(a, b), 4.0);
        }`
      )
      .replace(
        "#include <map_fragment>",
        `#include <map_fragment>
        vec2 wp = vTerrWorldPos.xz;
        float nMacro = terrNoise(wp * 0.055);
        float nFine = terrNoise(wp * 0.35);

        // Multi-scale anti-tiling coral sand & coastal park grass
        vec3 sandA = texture2D(uSandTex, wp * 0.19).rgb;
        vec3 sandB = texture2D(uSandTex, wp * 0.042 + vec2(0.31, 0.17)).rgb;
        vec3 sandCol = mix(sandA, sandB, 0.36) * vec3(1.04, 0.96, 0.82);

        vec3 grassA = texture2D(uGrassTex, wp * 0.16).rgb;
        vec3 grassB = texture2D(uGrassTex, wp * 0.036 + vec2(0.19, 0.43)).rgb;
        vec3 grassCol = mix(grassA, grassB, 0.40) * vec3(0.76, 0.84, 0.62);
        // Subtle coastal park dry sandy patches & dappled variation
        grassCol = mix(grassCol, sandCol * 0.82, smoothstep(0.68, 0.92, nMacro) * 0.22);

        // Smooth organic coastal transition: sand (sdf < 16m) -> coastal palm park grass (16..38m) -> urban concrete/paving inland (>38m)
        float edgeJitter = (nMacro - 0.5) * 3.8 + (nFine - 0.5) * 1.1;
        float landMask = smoothstep(14.5, 22.0, vCoastSdf + edgeJitter);
        float urbanMask = smoothstep(34.0, 44.0, vCoastSdf + edgeJitter * 0.6) * (1.0 - smoothstep(4.5, 10.0, vTerrWorldPos.y));
        // Warm urban concrete/granite plaza apron around city blocks & shopfronts (calibrated in linear-sRGB!)
        vec2 paverUv = fract(wp * 0.55);
        float paverJoint = smoothstep(0.0, 0.045, paverUv.x) * smoothstep(0.0, 0.045, paverUv.y);
        vec3 urbanCol = mix(vec3(0.23, 0.22, 0.20), vec3(0.31, 0.29, 0.26), nFine * 0.5 + 0.5);
        urbanCol = mix(urbanCol, sandA * vec3(0.76, 0.74, 0.70), 0.30) * mix(0.84, 1.0, paverJoint);
        // Subtle tropical green pocket / courtyard tree-belt variation
        urbanCol = mix(urbanCol, grassCol * 0.92, smoothstep(0.58, 0.86, nMacro) * 0.28);

        // High hillside elevation (Luhuitou / background ridges > 6m) -> lush tropical forest green
        float hillMask = smoothstep(4.5, 18.0, vTerrWorldPos.y);
        vec3 hillCol = mix(vec3(0.16, 0.27, 0.15), vec3(0.24, 0.34, 0.20), nMacro);

        vec3 baseAlbedo = mix(sandCol, grassCol, landMask);
        baseAlbedo = mix(baseAlbedo, urbanCol, urbanMask);
        baseAlbedo = mix(baseAlbedo, hillCol, hillMask);

        // Tidal wet swash sand darkening band (sdf in [-1.5 .. +4.8m])
        float swashAnim = 0.45 * sin(uTime * 0.85 - wp.y * 0.045);
        float wetSwash = 1.0 - smoothstep(0.5, 4.6, vCoastSdf - swashAnim + (nFine - 0.5) * 0.8);
        wetSwash *= smoothstep(-4.0, -0.5, vCoastSdf);
        baseAlbedo *= mix(1.0, 0.54, wetSwash);

        // Post-rain global wetness darkening
        baseAlbedo *= mix(1.0, 0.68, uWetness * (1.0 - wetSwash * 0.5));

        // Height-gated C2 nearshore underwater caustics on shallow submerged seabed
        if (uCausticsWeight > 0.01 && vTerrWorldPos.y < 0.05 && vTerrWorldPos.y > -4.2) {
          float subMask = smoothstep(0.05, -0.25, vTerrWorldPos.y) * smoothstep(-4.2, -0.8, vTerrWorldPos.y);
          float cVal = terrCaustic(wp, uTime) * subMask * uCausticsWeight * clamp(uSunIntensity / 3.8, 0.0, 1.0);
          baseAlbedo += vec3(0.32, 0.46, 0.42) * cVal * 0.55;
        }

        diffuseColor.rgb *= baseAlbedo;
        `
      )
      .replace(
        "#include <roughnessmap_fragment>",
        `#include <roughnessmap_fragment>
        float swashRough = 1.0 - smoothstep(0.4, 4.2, vCoastSdf);
        roughnessFactor = mix(0.92, 0.16, swashRough * smoothstep(-3.0, -0.2, vCoastSdf));
        if (uWetness > 0.01) {
          roughnessFactor = mix(roughnessFactor, 0.22, uWetness * 0.75);
        }`
      )
      .replace(
        "#include <dithering_fragment>",
        `
        if (uHeightFogEnabled > 0.5) {
          vec3 camToFrag = vTerrWorldPos - cameraPosition;
          float dist = length(camToFrag);
          vec3 rayDir = camToFrag / max(dist, 0.0001);
          float h0 = max(0.0, cameraPosition.y - uFogBaseHeight);
          float hfFactor = exp(-h0 * uFogHeightFalloff);
          float fogAmount = (1.0 - exp(-dist * uFogDensity * hfFactor)) * clamp(exp(-max(0.0, vTerrWorldPos.y - uFogBaseHeight) * uFogHeightFalloff * 0.42), 0.16, 1.0);
          float sunAlign = max(dot(rayDir, normalize(uSunDir)), 0.0);
          vec3 fogCol = mix(uFogColor, uSunInscatterColor, pow(sunAlign, uInscatterPower) * uInscatterStrength);
          gl_FragColor.rgb = mix(gl_FragColor.rgb, fogCol, clamp(fogAmount, 0.0, 0.94));
        }
        #include <dithering_fragment>`
      );
  };
  coreMat.customProgramCacheKey = () => "r2_coastal_terrain_blend";
  csmSetup(coreMat);

  const coreGeo = buildGridGeometry(core.xs, core.zs, core.heights, core.sdf, false);
  const coreMesh = new THREE.Mesh(coreGeo, coreMat);
  coreMesh.name = "R2_CoreTerrain";
  coreMesh.receiveShadow = true;
  group.add(coreMesh);

  const macroGeo = buildGridGeometry(macro.xs, macro.zs, macro.heights, macro.sdf, true);
  const macroMesh = new THREE.Mesh(macroGeo, coreMat);
  macroMesh.name = "R2_MacroTerrain";
  macroMesh.receiveShadow = true;
  group.add(macroMesh);

  // Seamless distant mainland coastal horizon apron extending far inland & north-east
  // so high-altitude aerial views never expose a dark void triangle!
  const apronGeo = new THREE.PlaneGeometry(5200, 6200, 1, 1);
  apronGeo.rotateX(-Math.PI * 0.5);
  const apronSdf = new Float32Array(apronGeo.attributes.position.count).fill(60.0);
  apronGeo.setAttribute("aCoastSdf", new THREE.BufferAttribute(apronSdf, 1));
  const apronMesh = new THREE.Mesh(apronGeo, coreMat);
  apronMesh.name = "R2_DistantMainlandApron";
  apronMesh.position.set(2700, 1.35, -1800);
  apronMesh.receiveShadow = false;
  group.add(apronMesh);

  return {
    group,
    coreMesh,
    macroMesh,
    sdfTex,
    sdfBounds,
    sampleGroundHeight,
    sampleCoastSdf,
    update(elapsedSec: number, cameraY: number, _sunDir: THREE.Vector3, sunIntensity: number) {
      terrainUniforms.uTime.value = elapsedSec;
      // Height-gated C2 caustics: active below y = 25m, zero in high aerial views!
      terrainUniforms.uCausticsWeight.value = 1.0 - THREE.MathUtils.smoothstep(cameraY, 14.0, 25.0);
      terrainUniforms.uSunIntensity.value = sunIntensity;
    },
    dispose() {
      coreGeo.dispose();
      macroGeo.dispose();
      apronGeo.dispose();
      coreMat.dispose();
      sdfTex.dispose();
    },
  };
}
