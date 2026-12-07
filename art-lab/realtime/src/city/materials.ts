import * as THREE from "three";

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

export interface MasterMaterialLibrary {
  textures: THREE.Texture[];
  allLitMaterials: THREE.MeshStandardMaterial[];
  wettableMaterials: Array<{
    material: THREE.MeshStandardMaterial;
    porousDarken: number;
    puddleCapable: boolean;
    wetRoughness: number;
  }>;
  emissiveMaterials: Array<{
    material: THREE.MeshStandardMaterial;
    dayIntensity: number;
    nightIntensity: number;
  }>;
  wetnessUniforms: WetnessUniforms;
  heightFogUniforms: HeightFogUniforms;
  wallMats: Record<string, THREE.MeshStandardMaterial>;
  roadMat: THREE.MeshStandardMaterial;
  sidewalkMat: THREE.MeshStandardMaterial;
  boardwalkMat: THREE.MeshStandardMaterial;
  sandMat: THREE.MeshStandardMaterial;
  grassMat: THREE.MeshStandardMaterial;
  signMat: THREE.MeshStandardMaterial;
  shopfrontMat: THREE.MeshStandardMaterial;
  lod1Mat: THREE.MeshStandardMaterial;
  bldGlassMat: THREE.MeshStandardMaterial;
  barkMat: THREE.MeshStandardMaterial;
  banyanLeafMat: THREE.MeshStandardMaterial;
  terminaliaLeafMat: THREE.MeshStandardMaterial;
  shrubMat: THREE.MeshStandardMaterial;
  palmTrunkMat: THREE.MeshStandardMaterial;
  palmFrondMat: THREE.MeshStandardMaterial;
  decalMarkMat: THREE.MeshStandardMaterial;
  decalPatchMat: THREE.MeshStandardMaterial;
  decalManholeMat: THREE.MeshStandardMaterial;
  decalSandMat: THREE.MeshStandardMaterial;
  setNightFactor: (nf: number) => void;
  dispose: () => void;
}

function makeDummyTex(r = 0, g = 0, b = 0, a = 255): THREE.DataTexture {
  const tex = new THREE.DataTexture(new Uint8Array([r, g, b, a]), 1, 1, THREE.RGBAFormat);
  tex.needsUpdate = true;
  return tex;
}

function loadTex(
  loader: THREE.TextureLoader,
  url: string,
  tracked: THREE.Texture[],
  opts: { srgb?: boolean; repeat?: [number, number]; flipY?: boolean; clamp?: boolean } = {}
): THREE.Texture {
  const t = loader.load(url);
  t.colorSpace = opts.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  if (opts.flipY === false) t.flipY = false;
  if (opts.clamp) {
    t.wrapS = THREE.ClampToEdgeWrapping;
    t.wrapT = THREE.ClampToEdgeWrapping;
  } else {
    t.wrapS = THREE.RepeatWrapping;
    t.wrapT = THREE.RepeatWrapping;
  }
  if (opts.repeat) {
    t.repeat.set(opts.repeat[0], opts.repeat[1]);
  }
  t.anisotropy = 4;
  tracked.push(t);
  return t;
}

/**
 * Chain world-space weathering, E1 RainShelter wetness + planar puddle reflections,
 * and E1 physical HeightFog w/ solar Mie in-scattering cleanly onto MeshStandardMaterial.
 */
export function enhanceCityMaterial(
  mat: THREE.MeshStandardMaterial,
  opts: {
    cacheTag: string;
    wettable?: boolean;
    porousDarken?: number;
    puddleCapable?: boolean;
    wetRoughness?: number;
    worldWeathering?: boolean;
    wetnessUniforms: WetnessUniforms;
    heightFogUniforms: HeightFogUniforms;
    palmWindTime?: { value: number };
    isPalmFrond?: boolean;
  }
): void {
  if (mat.userData.__cityEnhanced) return;
  mat.userData.__cityEnhanced = true;
  const prevOnBefore = mat.onBeforeCompile;
  const prevKey = mat.customProgramCacheKey ? mat.customProgramCacheKey() : "";

  mat.onBeforeCompile = (shader, renderer) => {
    if (prevOnBefore) prevOnBefore(shader, renderer);

    Object.assign(shader.uniforms, {
      uWetness: opts.wetnessUniforms.uWetness,
      uShelterMap: opts.wetnessUniforms.uShelterMap,
      uShelterMin: opts.wetnessUniforms.uShelterMin,
      uShelterSize: opts.wetnessUniforms.uShelterSize,
      uShelterMaxY: opts.wetnessUniforms.uShelterMaxY,
      uUseShelterMap: opts.wetnessUniforms.uUseShelterMap,
      uPlanarTex: opts.wetnessUniforms.uPlanarTex,
      uPlanarStrength: opts.wetnessUniforms.uPlanarStrength,
      uViewportSize: opts.wetnessUniforms.uViewportSize,
      uPorousDarken: { value: opts.porousDarken ?? 0.65 },
      uWetRoughness: { value: opts.wetRoughness ?? 0.14 },
      uPuddleCapable: { value: opts.puddleCapable ? 1.0 : 0.0 },
      uWorldWeather: { value: opts.worldWeathering ? 1.0 : 0.0 },
      uHeightFogEnabled: opts.heightFogUniforms.uHeightFogEnabled,
      uFogColor: opts.heightFogUniforms.uFogColor,
      uSunInscatterColor: opts.heightFogUniforms.uSunInscatterColor,
      uSunDir: opts.heightFogUniforms.uSunDir,
      uFogDensity: opts.heightFogUniforms.uFogDensity,
      uFogHeightFalloff: opts.heightFogUniforms.uFogHeightFalloff,
      uFogBaseHeight: opts.heightFogUniforms.uFogBaseHeight,
      uInscatterPower: opts.heightFogUniforms.uInscatterPower,
      uInscatterStrength: opts.heightFogUniforms.uInscatterStrength,
    });
    if (opts.palmWindTime) {
      shader.uniforms.uWindTime = opts.palmWindTime;
    }

    shader.vertexShader = shader.vertexShader
      .replace(
        "#include <common>",
        `#include <common>
        varying vec3 vCityWorldPos;
        ${opts.palmWindTime ? "uniform float uWindTime;\nattribute float aPhase;" : ""}`
      );

    if (opts.palmWindTime) {
      shader.vertexShader = shader.vertexShader.replace(
        "#include <begin_vertex>",
        `#include <begin_vertex>
        {
          #ifdef USE_INSTANCING
            vec3 instPos = vec3(instanceMatrix[3][0], instanceMatrix[3][1], instanceMatrix[3][2]);
          #else
            vec3 instPos = vec3(0.0);
          #endif
          float h = max(0.0, position.y);
          float hNorm = clamp(h / 12.0, 0.0, 1.35);
          float gust = sin(uWindTime * 1.15 + instPos.z * 0.055 - instPos.x * 0.03)
                     + 0.4 * sin(uWindTime * 2.05 + instPos.z * 0.09);
          float sway = (0.12 + 0.11 * gust) * hNorm * hNorm;
          transformed.x += sway * 0.85;
          transformed.z += sway * 0.35 * cos(uWindTime * 0.8 + instPos.x * 0.1);
          ${
            opts.isPalmFrond
              ? `
          float tip = (1.0 - uv.y) * (1.0 - uv.y);
          float flutter = sin(uWindTime * 3.5 + position.x * 1.8 + position.z * 1.6);
          transformed.y -= (0.06 + 0.08 * abs(gust) + 0.04 * flutter) * tip;
          `
              : ""
          }
        }`
      );
    }

    shader.vertexShader = shader.vertexShader.replace(
      "#include <worldpos_vertex>",
      `#include <worldpos_vertex>
      vec4 cityWp = vec4(transformed, 1.0);
      #ifdef USE_INSTANCING
        cityWp = instanceMatrix * cityWp;
      #endif
      cityWp = modelMatrix * cityWp;
      vCityWorldPos = cityWp.xyz;`
    );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        "#include <common>",
        `#include <common>
        varying vec3 vCityWorldPos;
        uniform float uWetness;
        uniform sampler2D uShelterMap;
        uniform vec2 uShelterMin;
        uniform vec2 uShelterSize;
        uniform float uShelterMaxY;
        uniform float uUseShelterMap;
        uniform sampler2D uPlanarTex;
        uniform float uPlanarStrength;
        uniform vec2 uViewportSize;
        uniform float uPorousDarken;
        uniform float uWetRoughness;
        uniform float uPuddleCapable;
        uniform float uWorldWeather;
        uniform float uHeightFogEnabled;
        uniform vec3 uFogColor;
        uniform vec3 uSunInscatterColor;
        uniform vec3 uSunDir;
        uniform float uFogDensity;
        uniform float uFogHeightFalloff;
        uniform float uFogBaseHeight;
        uniform float uInscatterPower;
        uniform float uInscatterStrength;

        float cityHash21(vec2 p) {
          p = fract(p * vec2(123.34, 456.21));
          p += dot(p, p + 45.32);
          return fract(p.x * p.y);
        }
        float cityNoise2(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          f = f * f * (3.0 - 2.0 * f);
          float a = cityHash21(i);
          float b = cityHash21(i + vec2(1.0, 0.0));
          float c = cityHash21(i + vec2(0.0, 1.0));
          float d = cityHash21(i + vec2(1.0, 1.0));
          return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
        }
        `
      )
      .replace(
        "#include <color_fragment>",
        `#include <color_fragment>
        // World-space tropical rain streaks & salt grime to eliminate tiling repetition
        if (uWorldWeather > 0.5) {
          float nMacro = cityNoise2(vCityWorldPos.xz * 0.08 + vCityWorldPos.y * 0.04);
          float streak = cityNoise2(vec2(vCityWorldPos.x * 1.1 + vCityWorldPos.z * 0.7, vCityWorldPos.y * 0.16));
          float baseDamp = 1.0 - smoothstep(2.0, 6.2, vCityWorldPos.y);
          float grime = clamp(streak * 0.14 + baseDamp * 0.12 + (nMacro - 0.5) * 0.08, 0.0, 0.28);
          diffuseColor.rgb *= mix(1.0, 0.80, grime);
        }
        float cityWetFactor = 0.0;
        float cityPuddleMask = 0.0;
        ${
          opts.wettable
            ? `
        if (uWetness > 0.001) {
          float exposed = 1.0;
          if (uUseShelterMap > 0.5) {
            vec2 sUv = (vCityWorldPos.xz - uShelterMin) / uShelterSize;
            if (sUv.x >= 0.0 && sUv.x <= 1.0 && sUv.y >= 0.0 && sUv.y <= 1.0) {
              vec2 sUvFlip = vec2(sUv.x, 1.0 - sUv.y);
              float roofY = texture2D(uShelterMap, sUvFlip).r * uShelterMaxY;
              if (roofY > vCityWorldPos.y + 0.55) {
                float edge = clamp((roofY - vCityWorldPos.y - 0.55) * 2.0, 0.0, 1.0);
                exposed = 1.0 - edge;
              }
            }
          }
          cityWetFactor = uWetness * exposed;
          diffuseColor.rgb *= mix(1.0, uPorousDarken, cityWetFactor);
          if (uPuddleCapable > 0.5 && cityWetFactor > 0.05) {
            float pN = cityNoise2(vCityWorldPos.xz * 0.17) * 0.65 + cityNoise2(vCityWorldPos.xz * 0.48) * 0.35;
            float gutter = smoothstep(0.50, 0.68, pN);
            cityPuddleMask = clamp(gutter * cityWetFactor, 0.0, 1.0);
            diffuseColor.rgb *= mix(1.0, 0.72, cityPuddleMask);
          }
        }
        `
            : ""
        }`
      )
      .replace(
        "#include <roughnessmap_fragment>",
        `#include <roughnessmap_fragment>
        ${
          opts.wettable
            ? `
        if (cityWetFactor > 0.001) {
          roughnessFactor = mix(roughnessFactor, uWetRoughness, cityWetFactor * 0.86);
          roughnessFactor = mix(roughnessFactor, 0.025, cityPuddleMask);
        }
        `
            : ""
        }`
      )
      .replace(
        "#include <dithering_fragment>",
        `
        ${
          opts.wettable
            ? `
        if (cityPuddleMask > 0.02 && uPlanarStrength > 0.01) {
          vec2 screenUv = gl_FragCoord.xy / max(uViewportSize, vec2(1.0));
          float ripple = (cityNoise2(vCityWorldPos.xz * 3.8) - 0.5) * 0.004;
          vec2 reflUv = clamp(vec2(screenUv.x + ripple, 1.0 - screenUv.y + ripple * 0.6), 0.002, 0.998);
          vec3 reflCol = texture2D(uPlanarTex, reflUv).rgb;
          vec3 viewVec = normalize(cameraPosition - vCityWorldPos);
          float ndv = clamp(abs(viewVec.y), 0.05, 1.0);
          float fres = mix(0.18, 0.92, pow(1.0 - ndv, 3.0));
          gl_FragColor.rgb = mix(gl_FragColor.rgb, reflCol, cityPuddleMask * fres * uPlanarStrength);
        }
        `
            : ""
        }
        if (uHeightFogEnabled > 0.5) {
          vec3 camToFrag = vCityWorldPos - cameraPosition;
          float dist = length(camToFrag);
          vec3 rayDir = camToFrag / max(dist, 0.0001);
          float h0 = max(0.0, cameraPosition.y - uFogBaseHeight);
          float hfFactor = exp(-h0 * uFogHeightFalloff);
          float fogAmount = (1.0 - exp(-dist * uFogDensity * hfFactor)) * clamp(exp(-max(0.0, vCityWorldPos.y - uFogBaseHeight) * uFogHeightFalloff * 0.42), 0.16, 1.0);
          float sunAlign = max(dot(rayDir, normalize(uSunDir)), 0.0);
          vec3 fogCol = mix(uFogColor, uSunInscatterColor, pow(sunAlign, uInscatterPower) * uInscatterStrength);
          gl_FragColor.rgb = mix(gl_FragColor.rgb, fogCol, clamp(fogAmount, 0.0, 0.94));
        }
        #include <dithering_fragment>
        `
      );
  };
  mat.customProgramCacheKey = () => `${prevKey}_${opts.cacheTag}`;
}

export function createMasterMaterialLibrary(palmWindTime: { value: number }): MasterMaterialLibrary {
  const loader = new THREE.TextureLoader();
  const textures: THREE.Texture[] = [];
  const allLitMaterials: THREE.MeshStandardMaterial[] = [];
  const wettableMaterials: MasterMaterialLibrary["wettableMaterials"] = [];
  const emissiveMaterials: MasterMaterialLibrary["emissiveMaterials"] = [];

  const dummyWhite = makeDummyTex(255, 255, 255, 255);
  textures.push(dummyWhite);

  const wetnessUniforms: WetnessUniforms = {
    uWetness: { value: 0.0 },
    uShelterMap: { value: dummyWhite },
    uShelterMin: { value: new THREE.Vector2(-90, -520) },
    uShelterSize: { value: new THREE.Vector2(420, 340) },
    uShelterMaxY: { value: 28.0 },
    uUseShelterMap: { value: 0.0 },
    uPlanarTex: { value: dummyWhite },
    uPlanarStrength: { value: 0.0 },
    uViewportSize: { value: new THREE.Vector2(1600, 900) },
  };

  const heightFogUniforms: HeightFogUniforms = {
    uHeightFogEnabled: { value: 1.0 },
    uFogColor: { value: new THREE.Color("#b8d4e8") },
    uSunInscatterColor: { value: new THREE.Color("#fff4dc") },
    uSunDir: { value: new THREE.Vector3(0.3, 0.9, 0.2).normalize() },
    uFogDensity: { value: 0.00048 },
    uFogHeightFalloff: { value: 0.012 },
    uFogBaseHeight: { value: 0.0 },
    uInscatterPower: { value: 6.0 },
    uInscatterStrength: { value: 0.35 },
  };

  // Load shared CC0 PBR textures (read-only from /assets/textures/)
  const cc0 = (folder: string, rep: [number, number]) => ({
    map: loadTex(loader, `/assets/textures/${folder}/albedo.jpg`, textures, { srgb: true, repeat: rep }),
    normalMap: loadTex(loader, `/assets/textures/${folder}/normal.jpg`, textures, { repeat: rep }),
    roughnessMap: loadTex(loader, `/assets/textures/${folder}/roughness.jpg`, textures, { repeat: rep }),
  });

  const tPlaster = cc0("tropical_plaster", [2, 2]);
  const tTile = cc0("oldtown_tile", [2, 2]);
  const tConc = cc0("weathered_concrete", [2, 2]);
  const tAsphalt = cc0("asphalt_road", [1, 1]);
  const tSand = cc0("coastal_sand", [24, 24]);
  const tGrass = cc0("tropical_grass", [28, 28]);
  const tWood = cc0("boardwalk_wood", [1, 1]);

  // Round 2 bespoke atlases & botanical textures (WebP-optimized for <=25 MB transfer budget)
  const tSignAlb = loadTex(loader, "/art-lab/round2/assets/textures/signage_atlas_albedo.webp", textures, { srgb: true, clamp: true });
  const tSignEm = loadTex(loader, "/art-lab/round2/assets/textures/signage_atlas_emissive.webp", textures, { srgb: true, clamp: true });
  const tShopAlb = loadTex(loader, "/art-lab/round2/assets/textures/storefront_atlas_albedo.webp", textures, { srgb: true, clamp: true });
  const tShopEm = loadTex(loader, "/art-lab/round2/assets/textures/storefront_atlas_emissive.webp", textures, { srgb: true, clamp: true });
  const tLod1Alb = loadTex(loader, "/art-lab/round2/assets/textures/lod1_facade_atlas_albedo.webp", textures, { srgb: true, clamp: true });
  const tLod1Em = loadTex(loader, "/art-lab/round2/assets/textures/lod1_facade_atlas_emissive.webp", textures, { srgb: true, clamp: true });

  const tBarkAlb = loadTex(loader, "/art-lab/round2/assets/textures/banyan_bark_albedo.webp", textures, { srgb: true, flipY: false });
  const tBarkNrm = loadTex(loader, "/art-lab/round2/assets/textures/banyan_bark_normal.webp", textures, { flipY: false });
  const tBanyanLeaf = loadTex(loader, "/art-lab/round2/assets/textures/banyan_leaf_cluster_albedo.webp", textures, { srgb: true, flipY: false, clamp: true });
  const tBanyanNrm = loadTex(loader, "/art-lab/round2/assets/textures/banyan_leaf_cluster_normal.webp", textures, { flipY: false, clamp: true });
  const tTermLeaf = loadTex(loader, "/art-lab/round2/assets/textures/terminalia_leaf_cluster_albedo.webp", textures, { srgb: true, flipY: false, clamp: true });
  const tTermNrm = loadTex(loader, "/art-lab/round2/assets/textures/terminalia_leaf_cluster_normal.webp", textures, { flipY: false, clamp: true });
  const tShrubAlb = loadTex(loader, "/art-lab/round2/assets/textures/shrub_fern_bougainvillea_albedo.webp", textures, { srgb: true, flipY: false, clamp: true });
  const tShrubNrm = loadTex(loader, "/art-lab/round2/assets/textures/shrub_fern_bougainvillea_normal.webp", textures, { flipY: false, clamp: true });

  // Reuse B1 palm & road decal textures (WebP copies under round2/assets/textures/shared_webp)
  const tPalmTrunkAlb = loadTex(loader, "/art-lab/round2/assets/textures/shared_webp/palm_trunk_albedo.webp", textures, { srgb: true, flipY: false });
  const tPalmTrunkNrm = loadTex(loader, "/art-lab/round2/assets/textures/shared_webp/palm_trunk_normal.webp", textures, { flipY: false });
  const tPalmFrondAlb = loadTex(loader, "/art-lab/round2/assets/textures/shared_webp/palm_frond_albedo.webp", textures, { srgb: true, flipY: false, clamp: true });
  const tPalmFrondNrm = loadTex(loader, "/art-lab/round2/assets/textures/shared_webp/palm_frond_normal.webp", textures, { flipY: false, clamp: true });
  const tSidewalkAlb = loadTex(loader, "/art-lab/round2/assets/textures/shared_webp/sidewalk_paver_albedo.webp", textures, { srgb: true });
  const tSidewalkNrm = loadTex(loader, "/art-lab/round2/assets/textures/shared_webp/sidewalk_paver_normal.webp", textures, {});
  const tDecalMark = loadTex(loader, "/art-lab/round2/assets/textures/shared_webp/road_decal_markings.webp", textures, { srgb: true, clamp: true });
  const tDecalPatch = loadTex(loader, "/art-lab/round2/assets/textures/shared_webp/road_decal_patch.webp", textures, { srgb: true, clamp: true });
  const tDecalManhole = loadTex(loader, "/art-lab/round2/assets/textures/shared_webp/road_decal_manhole.webp", textures, { srgb: true, clamp: true });
  const tDecalSand = loadTex(loader, "/art-lab/round2/assets/textures/shared_webp/road_decal_sand_drift.webp", textures, { srgb: true, clamp: true });

  const nightUniform = { value: 0.0 };

  function reg(
    mat: THREE.MeshStandardMaterial,
    cfg: {
      tag: string;
      wettable?: boolean;
      porousDarken?: number;
      puddle?: boolean;
      wetRgh?: number;
      weather?: boolean;
      wind?: boolean;
      frond?: boolean;
      emissiveNight?: number;
      nightStreetPool?: boolean;
      stochasticWindows?: boolean;
    }
  ): THREE.MeshStandardMaterial {
    enhanceCityMaterial(mat, {
      cacheTag: cfg.tag,
      wettable: cfg.wettable,
      porousDarken: cfg.porousDarken,
      puddleCapable: cfg.puddle,
      wetRoughness: cfg.wetRgh,
      worldWeathering: cfg.weather,
      wetnessUniforms,
      heightFogUniforms,
      palmWindTime: cfg.wind ? palmWindTime : undefined,
      isPalmFrond: cfg.frond,
    });
    if (cfg.nightStreetPool || cfg.stochasticWindows) {
      const prev = mat.onBeforeCompile;
      const prevKey = mat.customProgramCacheKey ? mat.customProgramCacheKey() : "";
      mat.onBeforeCompile = (shader, renderer) => {
        if (prev) prev.call(mat, shader, renderer);
        shader.uniforms.uCityNight = nightUniform;
        shader.fragmentShader = shader.fragmentShader.replace(
          "#include <common>",
          `#include <common>
          uniform float uCityNight;`
        );
        if (cfg.nightStreetPool) {
          // Warm sodium/LED streetlamp light pools every ~24m along streets + subtle storefront spill at night!
          shader.fragmentShader = shader.fragmentShader.replace(
            "#include <emissivemap_fragment>",
            `#include <emissivemap_fragment>
            if (uCityNight > 0.02) {
              vec2 cell = fract(vCityWorldPos.xz / 22.0) - 0.5;
              float pool = exp(-dot(cell, cell) * 10.5);
              float curbSpill = 0.22 + 0.78 * pool;
              totalEmissiveRadiance += vec3(0.36, 0.24, 0.12) * curbSpill * uCityNight * 0.42;
            }`
          );
        }
        if (cfg.stochasticWindows) {
          // Multi-Kelvin realistic apartment window lighting (~45% dark, ~30% warm 2700K, ~15% cream 4000K, ~10% cool 5500K)
          shader.fragmentShader = shader.fragmentShader.replace(
            "#include <emissivemap_fragment>",
            `#include <emissivemap_fragment>
            if (uCityNight > 0.02) {
              vec3 wCell = floor(vec3(vCityWorldPos.x / 3.2, vCityWorldPos.y / 3.0, vCityWorldPos.z / 3.2));
              float h = cityHash21(wCell.xy + wCell.z * 19.37);
              float litMask = smoothstep(0.46, 0.54, h);
              vec3 wCol = h > 0.88 ? vec3(0.75, 0.88, 1.0) : (h > 0.72 ? vec3(1.0, 0.88, 0.68) : vec3(1.0, 0.68, 0.34));
              float curtainGrad = 0.65 + 0.35 * fract(vCityWorldPos.y / 3.0);
              totalEmissiveRadiance = wCol * litMask * curtainGrad * uCityNight * 1.15;
            }`
          );
        }
      };
      mat.customProgramCacheKey = () => `${prevKey}_${cfg.nightStreetPool ? "NPOOL" : "NWIN"}`;
    }
    allLitMaterials.push(mat);
    if (cfg.wettable) {
      wettableMaterials.push({
        material: mat,
        porousDarken: cfg.porousDarken ?? 0.65,
        puddleCapable: Boolean(cfg.puddle),
        wetRoughness: cfg.wetRgh ?? 0.14,
      });
    }
    if (cfg.emissiveNight && cfg.emissiveNight > 0) {
      emissiveMaterials.push({ material: mat, dayIntensity: 0.0, nightIntensity: cfg.emissiveNight });
    }
    return mat;
  }

  const wallMats: Record<string, THREE.MeshStandardMaterial> = {
    cream_stucco: reg(
      new THREE.MeshStandardMaterial({ ...tPlaster, color: new THREE.Color("#f6efe0"), roughness: 0.85 }),
      { tag: "WALL_CREAM", wettable: true, porousDarken: 0.72, wetRgh: 0.25, weather: true }
    ),
    warm_coral_plaster: reg(
      new THREE.MeshStandardMaterial({ ...tPlaster, color: new THREE.Color("#f0d3bc"), roughness: 0.83 }),
      { tag: "WALL_CORAL", wettable: true, porousDarken: 0.72, wetRgh: 0.25, weather: true }
    ),
    ochre_oldtown: reg(
      new THREE.MeshStandardMaterial({ ...tTile, color: new THREE.Color("#efdec4"), roughness: 0.80 }),
      { tag: "WALL_OCHRE", wettable: true, porousDarken: 0.70, wetRgh: 0.22, weather: true }
    ),
    weathered_tile: reg(
      new THREE.MeshStandardMaterial({ ...tTile, color: new THREE.Color("#e4dfd6"), roughness: 0.78 }),
      { tag: "WALL_TILE", wettable: true, porousDarken: 0.70, wetRgh: 0.20, weather: true }
    ),
    coastal_offwhite: reg(
      new THREE.MeshStandardMaterial({ ...tConc, color: new THREE.Color("#f6f4ef"), roughness: 0.76 }),
      { tag: "WALL_WHITE", wettable: true, porousDarken: 0.74, wetRgh: 0.22, weather: true }
    ),
  };

  const roadMat = reg(
    new THREE.MeshStandardMaterial({
      ...tAsphalt,
      color: new THREE.Color("#8a8e94"),
      roughness: 0.88,
      polygonOffset: true,
      polygonOffsetFactor: 1,
    }),
    { tag: "ROAD_WET", wettable: true, porousDarken: 0.54, puddle: true, wetRgh: 0.12, weather: true, nightStreetPool: true }
  );

  const sidewalkMat = reg(
    new THREE.MeshStandardMaterial({
      map: tSidewalkAlb,
      normalMap: tSidewalkNrm,
      color: new THREE.Color("#ebe5d8"),
      roughness: 0.82,
    }),
    { tag: "SIDEWALK_WET", wettable: true, porousDarken: 0.66, puddle: true, wetRgh: 0.16, weather: true, nightStreetPool: true }
  );

  const boardwalkMat = reg(
    new THREE.MeshStandardMaterial({ ...tWood, color: new THREE.Color("#c9aa88"), roughness: 0.84 }),
    { tag: "BOARDWALK_WET", wettable: true, porousDarken: 0.56, wetRgh: 0.20 }
  );

  const sandMat = reg(
    new THREE.MeshStandardMaterial({ ...tSand, color: new THREE.Color("#dfd0b4"), roughness: 0.92 }),
    { tag: "SAND_WET", wettable: true, porousDarken: 0.58, wetRgh: 0.18 }
  );

  const grassMat = reg(
    new THREE.MeshStandardMaterial({ ...tGrass, color: new THREE.Color("#b4bf94"), roughness: 0.92 }),
    { tag: "GRASS_WET", wettable: true, porousDarken: 0.72, wetRgh: 0.35 }
  );

  const signMat = reg(
    new THREE.MeshStandardMaterial({
      map: tSignAlb,
      emissiveMap: tSignEm,
      emissive: new THREE.Color("#ffffff"),
      emissiveIntensity: 0.0,
      roughness: 0.35,
      metalness: 0.15,
    }),
    { tag: "SIGN_LIT", emissiveNight: 2.0 }
  );

  const shopfrontMat = reg(
    new THREE.MeshStandardMaterial({
      map: tShopAlb,
      emissiveMap: tShopEm,
      emissive: new THREE.Color("#ffd9a6"),
      emissiveIntensity: 0.0,
      roughness: 0.42,
    }),
    { tag: "SHOP_LIT", emissiveNight: 1.4 }
  );

  const lod1Mat = reg(
    new THREE.MeshStandardMaterial({
      map: tLod1Alb,
      emissiveMap: tLod1Em,
      color: new THREE.Color("#ded6c8"),
      emissive: new THREE.Color("#ffd89b"),
      emissiveIntensity: 0.0,
      roughness: 0.80,
    }),
    { tag: "LOD1_LIT", weather: true, emissiveNight: 1.4 }
  );

  const bldGlassMat = reg(
    new THREE.MeshStandardMaterial({
      color: new THREE.Color("#1d3648"),
      roughness: 0.06,
      metalness: 0.48,
      envMapIntensity: 1.7,
      emissive: new THREE.Color("#ffcf87"),
      emissiveIntensity: 0.0,
    }),
    { tag: "BLD_GLASS", stochasticWindows: true }
  );

  const barkMat = reg(
    new THREE.MeshStandardMaterial({ map: tBarkAlb, normalMap: tBarkNrm, roughness: 0.90 }),
    { tag: "BARK_STD" }
  );

  const banyanLeafMat = reg(
    new THREE.MeshStandardMaterial({
      map: tBanyanLeaf,
      normalMap: tBanyanNrm,
      alphaTest: 0.36,
      side: THREE.DoubleSide,
      roughness: 0.66,
    }),
    { tag: "BANYAN_LEAF" }
  );

  const terminaliaLeafMat = reg(
    new THREE.MeshStandardMaterial({
      map: tTermLeaf,
      normalMap: tTermNrm,
      alphaTest: 0.34,
      side: THREE.DoubleSide,
      roughness: 0.64,
    }),
    { tag: "TERM_LEAF" }
  );

  const shrubMat = reg(
    new THREE.MeshStandardMaterial({
      map: tShrubAlb,
      normalMap: tShrubNrm,
      alphaTest: 0.34,
      side: THREE.DoubleSide,
      roughness: 0.64,
    }),
    { tag: "SHRUB_LEAF" }
  );

  const palmTrunkMat = reg(
    new THREE.MeshStandardMaterial({ map: tPalmTrunkAlb, normalMap: tPalmTrunkNrm, roughness: 0.82 }),
    { tag: "PALM_TRUNK_WIND", wind: true, frond: false }
  );

  const palmFrondMat = reg(
    new THREE.MeshStandardMaterial({
      map: tPalmFrondAlb,
      normalMap: tPalmFrondNrm,
      alphaTest: 0.32,
      side: THREE.DoubleSide,
      roughness: 0.48,
    }),
    { tag: "PALM_FROND_WIND", wind: true, frond: true }
  );

  const makeDecalMat = (map: THREE.Texture, tag: string) =>
    reg(
      new THREE.MeshStandardMaterial({
        map,
        transparent: true,
        depthWrite: false,
        roughness: 0.84,
        polygonOffset: true,
        polygonOffsetFactor: -3,
      }),
      { tag, wettable: true, porousDarken: 0.62, wetRgh: 0.16 }
    );

  const decalMarkMat = makeDecalMat(tDecalMark, "DECAL_MARK");
  const decalPatchMat = makeDecalMat(tDecalPatch, "DECAL_PATCH");
  const decalManholeMat = makeDecalMat(tDecalManhole, "DECAL_MAN");
  const decalSandMat = makeDecalMat(tDecalSand, "DECAL_SAND");

  function setNightFactor(nf: number) {
    nightUniform.value = nf;
    for (const item of emissiveMaterials) {
      item.material.emissiveIntensity = THREE.MathUtils.lerp(item.dayIntensity, item.nightIntensity, nf);
    }
  }

  return {
    textures,
    allLitMaterials,
    wettableMaterials,
    emissiveMaterials,
    wetnessUniforms,
    heightFogUniforms,
    wallMats,
    roadMat,
    sidewalkMat,
    boardwalkMat,
    sandMat,
    grassMat,
    signMat,
    shopfrontMat,
    lod1Mat,
    bldGlassMat,
    barkMat,
    banyanLeafMat,
    terminaliaLeafMat,
    shrubMat,
    palmTrunkMat,
    palmFrondMat,
    decalMarkMat,
    decalPatchMat,
    decalManholeMat,
    decalSandMat,
    setNightFactor,
    dispose() {
      for (const m of allLitMaterials) m.dispose();
      for (const t of textures) t.dispose();
    },
  };
}
