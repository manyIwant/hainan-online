import * as THREE from "three";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";
import {
  SDF_BOUNDS,
  applyCoastalStandardLight,
  beachSignedDist,
  buildAdaptiveAxis,
  buildCoastalPromenadeAndRoad,
  buildRockyHeadland,
  coastSdf,
  createCoastalSdfTexture,
  createCoastalTerrainGeometry,
  createCoastalTerrainMaterial,
  createTileableWaveNormalTexture,
  loadCoastalTextures,
  waterDepthFromSdf,
} from "../shared";

function createC1WaterGeometry(): THREE.BufferGeometry {
  // Smooth flat adaptive coastal water plane (inside ±900m Sky box: extends to ±850m)
  const xs = buildAdaptiveAxis([
    [-850, 42],
    [-340, 16],
    [-160, 5.5],
    [-65, 2.2],
    [18, 1.4],
  ]);
  const zs = buildAdaptiveAxis([
    [-850, 42],
    [-300, 16],
    [-180, 3.2],
    [180, 3.2],
    [300, 16],
    [850, 42],
  ]);

  const nx = xs.length;
  const nz = zs.length;
  const count = nx * nz;
  const positions = new Float32Array(count * 3);
  const waterData = new Float32Array(count * 4); // (sdf, depth, sb, distFromOrigin)

  for (let iz = 0; iz < nz; iz++) {
    const z = zs[iz];
    for (let ix = 0; ix < nx; ix++) {
      const x = xs[ix];
      const sb = beachSignedDist(x, z);
      const sc = coastSdf(x, z);
      const depth = waterDepthFromSdf(sc);
      const i = iz * nx + ix;
      positions[i * 3 + 0] = x;
      positions[i * 3 + 1] = 0.0;
      positions[i * 3 + 2] = z;
      waterData[i * 4 + 0] = sc;
      waterData[i * 4 + 1] = depth;
      waterData[i * 4 + 2] = sb;
      waterData[i * 4 + 3] = Math.hypot(x, z);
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
  geo.setAttribute("aWater", new THREE.BufferAttribute(waterData, 4));
  geo.setIndex(new THREE.BufferAttribute(indices, 1));
  return geo;
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer, light } = ctx;
  const disposables: Array<{ dispose: () => void }> = [];

  const textures = await loadCoastalTextures(renderer);
  disposables.push(textures);

  // Baked 512x512 Coastal Distance-Field Texture (SDF + Bathymetry + Rock Proximity)
  const sdfTex = createCoastalSdfTexture(512);
  const waveNormA = createTileableWaveNormalTexture(512, 11, 5);
  const waveNormB = createTileableWaveNormalTexture(512, 29, 5);
  disposables.push(sdfTex, waveNormA, waveNormB);

  // 1. Coastal Terrain (dry sand + 4.2m glossy wet swash band + underwater seabed)
  const terrainGeo = createCoastalTerrainGeometry();
  const { material: terrainMat, uniforms: terrainUniforms } = createCoastalTerrainMaterial(textures, {
    causticsStrength: 0.0,
    stylized: 0.0,
  });
  disposables.push(terrainGeo, terrainMat);
  const terrainMesh = new THREE.Mesh(terrainGeo, terrainMat);
  terrainMesh.name = "C1_CoastalTerrain";
  terrainMesh.receiveShadow = true;
  scene.add(terrainMesh);

  // 2. Rocky Headland & Coastal Promenade/Road/Palms
  const headland = buildRockyHeadland(textures, false);
  scene.add(headland.group);
  disposables.push(...headland.disposables);

  const coastalInfra = buildCoastalPromenadeAndRoad(textures);
  scene.add(coastalInfra.group);
  disposables.push(...coastalInfra.disposables);

  // 3. C1 Water Surface: Beer-Lambert Per-Channel Depth Absorption + Dual Scrolling Normals
  //    + Fresnel Sky Reflection + GGX Sun Glint + Coastal Distance-Field Texture Foam Bands
  const waterGeo = createC1WaterGeometry();
  disposables.push(waterGeo);

  const waterUniforms = {
    uTime: { value: 0 },
    uSunDir: { value: new THREE.Vector3(0.3, 0.94, 0.17).normalize() },
    uSunColor: { value: new THREE.Color(1.0, 0.97, 0.92) },
    uSkyHorizon: { value: new THREE.Color("#b9d4e6") },
    uSkyZenith: { value: new THREE.Color("#225cb8") },
    uFogColor: { value: new THREE.Color("#b9d4e6") },
    uFogDensity: { value: 0.00055 },
    uIsDusk: { value: 0.0 },
    uSdfMap: { value: sdfTex },
    uSdfBounds: {
      value: new THREE.Vector4(
        SDF_BOUNDS.minX,
        SDF_BOUNDS.minZ,
        1.0 / (SDF_BOUNDS.maxX - SDF_BOUNDS.minX),
        1.0 / (SDF_BOUNDS.maxZ - SDF_BOUNDS.minZ)
      ),
    },
    uNormalA: { value: waveNormA },
    uNormalB: { value: waveNormB },
    uSandAlbedo: { value: textures.sandAlbedo },
  };

  const waterMat = new THREE.ShaderMaterial({
    uniforms: waterUniforms,
    transparent: true,
    depthWrite: false,
    vertexShader: /* glsl */ `
      attribute vec4 aWater;
      uniform float uTime;
      varying vec3 vWorldPos;
      varying vec4 vWater;

      void main() {
        vec3 pos = position;
        float sdf = aWater.x;
        // Very subtle organic swash ripple at the shallow water's edge (not geometric Gerstner waves)
        float swashMask = smoothstep(-0.6, 2.5, sdf) * (1.0 - smoothstep(10.0, 28.0, sdf));
        pos.y += swashMask * 0.032 * sin(sdf * 0.72 - uTime * 1.45 + pos.z * 0.04);
        vec4 wp = modelMatrix * vec4(pos, 1.0);
        vWorldPos = wp.xyz;
        vWater = aWater;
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
      uniform sampler2D uSdfMap;
      uniform vec4 uSdfBounds;
      uniform sampler2D uNormalA;
      uniform sampler2D uNormalB;
      uniform sampler2D uSandAlbedo;

      varying vec3 vWorldPos;
      varying vec4 vWater;

      float hash21(vec2 p) {
        p = fract(p * vec2(127.1, 311.7));
        p += dot(p, p + 34.5);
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

      float fbm(vec2 p) {
        float v = 0.0;
        float a = 0.5;
        mat2 m = mat2(0.8, 0.6, -0.6, 0.8);
        for (int i = 0; i < 4; i++) {
          v += a * noise2D(p);
          p = m * p * 2.03;
          a *= 0.5;
        }
        return v;
      }

      void main() {
        // Sample baked 512x512 coastal distance-field texture inside nearshore hero domain,
        // smoothly falling back to vertex analytical SDF/depth in far offshore ocean
        vec2 sdfUv = (vWorldPos.xz - uSdfBounds.xy) * uSdfBounds.zw;
        float inSdfBox =
          step(0.01, sdfUv.x) * step(sdfUv.x, 0.99) *
          step(0.01, sdfUv.y) * step(sdfUv.y, 0.99);
        vec4 sdfSample = texture2D(uSdfMap, clamp(sdfUv, 0.002, 0.998));

        float sdf = mix(vWater.x, sdfSample.r, inSdfBox);
        float depth = mix(vWater.y, sdfSample.g, inSdfBox);
        float rockProx = mix(0.0, sdfSample.b, inSdfBox);

        // Animated swash shoreline advance/retreat (continuous along coast)
        float swashOffset = 0.45 * sin(uTime * 0.85 - vWorldPos.z * 0.045) + 0.18 * sin(vWorldPos.z * 0.13);
        float effSdf = sdf + swashOffset;
        if (effSdf < -0.55) discard;
        float effDepth = max(0.0, depth + max(0.0, swashOffset) * 0.045);

        vec3 toCam = cameraPosition - vWorldPos;
        float camDist = length(toCam);
        vec3 V = toCam / max(camDist, 1e-4);
        vec3 L = normalize(uSunDir);

        // ------------------------------------------------------------------
        // Dual-layer scrolling wave normal maps (crisp liquid micro-ripples, anti-aliased at distance)
        // ------------------------------------------------------------------
        vec2 uvA = vWorldPos.xz * 0.11 + vec2(uTime * 0.036, -uTime * 0.020);
        vec2 uvB = vWorldPos.xz * 0.27 + vec2(-uTime * 0.028, uTime * 0.044);
        vec3 nA = texture2D(uNormalA, uvA).xyz * 2.0 - 1.0;
        vec3 nB = texture2D(uNormalB, uvB).xyz * 2.0 - 1.0;

        float nearAtten = smoothstep(0.0, 2.0, effSdf);
        float distAtten = 1.0 - smoothstep(140.0, 680.0, camDist);
        float normalStrength = mix(0.22, 0.56, nearAtten) * mix(0.28, 1.0, distAtten);
        vec2 grad = (nA.xy * 0.58 + nB.xy * 0.52) * normalStrength;
        vec3 N = normalize(vec3(grad.x, 1.0, grad.y));

        // ------------------------------------------------------------------
        // Physical Beer-Lambert Per-Channel Absorption (Shallow Turquoise -> Deep Cobalt)
        // Red absorbs rapidly (~1.8m), Green moderately (~6m), Blue penetrates deepest (~12m)
        // ------------------------------------------------------------------
        float viewPath = mix(1.0, 1.32, 1.0 - clamp(V.y, 0.0, 1.0));
        float opticalDepth = effDepth * viewPath;
        vec3 sigma = vec3(0.58, 0.165, 0.082);
        vec3 transmittance = exp(-opticalDepth * sigma);

        // Underlying sunlit seabed sand radiance (mild refraction UV offset by surface normal)
        vec2 bedUv = (vWorldPos.xz + N.xz * min(effDepth * 0.35, 0.55));
        vec3 sandFine = texture2D(uSandAlbedo, bedUv * 0.26).rgb;
        vec3 sandMacro = texture2D(uSandAlbedo, bedUv * 0.045).rgb;
        vec3 sandBase = mix(sandFine, sandMacro, 0.35) * vec3(1.18, 1.04, 0.84);
        // Close-range subtle sand ripple contrast only (faded out past 35m so aerial has zero striping!)
        float nearRippleFade = 1.0 - smoothstep(14.0, 38.0, camDist);
        float bedRipples = 1.0 + nearRippleFade * 0.05 * sin(effSdf * 2.1 + vWorldPos.z * 0.22);
        float sunElev = max(L.y, 0.06);
        vec3 bedIllum = mix(uSkyHorizon, uSkyZenith, 0.38) * 0.65 + uSunColor * (uIsDusk > 0.5 ? 1.55 : 2.95) * sunElev;
        vec3 seabedRadiance = sandBase * bedRipples * bedIllum;

        // Depth-integrated water volume in-scattering: vivid emerald-turquoise shallows -> deep sapphire blue
        float deepMix = smoothstep(0.9, 7.6, effDepth);
        vec3 shallowScatter = uIsDusk > 0.5 ? vec3(0.022, 0.15, 0.19) : vec3(0.012, 0.42, 0.43);
        vec3 deepScatter = uIsDusk > 0.5 ? vec3(0.008, 0.032, 0.088) : vec3(0.004, 0.068, 0.215);
        vec3 volumeScatter = mix(shallowScatter, deepScatter, deepMix) * (0.58 + 0.68 * sunElev + 0.18 * uIsDusk);

        // Combined Beer-Lambert underwater radiance
        vec3 waterBody = seabedRadiance * transmittance + volumeScatter * (1.0 - transmittance);

        // ------------------------------------------------------------------
        // Physical Schlick Fresnel (IOR 1.333 -> F0 = 0.02) + Sky Reflection + GGX Sun Glint
        // ------------------------------------------------------------------
        float NdotV = max(dot(N, V), 0.001);
        float fresnel = 0.02 + 0.98 * pow(1.0 - NdotV, 5.0);
        // Keep nearshore 5-10m translucent so sand stays vividly readable from 2m eye height!
        float nearClear = smoothstep(0.0, 2.2, effDepth);
        float reflWeight = clamp(fresnel * mix(0.32, 0.64, nearClear), 0.02, 0.66);

        vec3 R = reflect(-V, N);
        float rUp = clamp(R.y, 0.0, 1.0);
        vec3 skyRefl = mix(uSkyHorizon, uSkyZenith, pow(rUp, 0.36));
        if (uIsDusk > 0.5) {
          skyRefl = mix(vec3(0.22, 0.22, 0.34), vec3(0.05, 0.11, 0.28), pow(rUp, 0.42));
        }
        float sunAlign = max(dot(normalize(R), L), 0.0);
        skyRefl += uSunColor * pow(sunAlign, uIsDusk > 0.5 ? 12.0 : 28.0) * (uIsDusk > 0.5 ? 2.8 : 0.45);

        vec3 color = mix(waterBody, skyRefl, reflWeight);

        // Multi-lobe GGX Sun Specular Glint Path (blazing golden shimmer trail at dusk!)
        vec3 H = normalize(L + V);
        float NdotH = max(dot(N, H), 0.0);
        float alphaSharp = uIsDusk > 0.5 ? 0.036 : 0.052;
        float alphaBroad = uIsDusk > 0.5 ? 0.155 : 0.135;
        float aS2 = alphaSharp * alphaSharp;
        float aB2 = alphaBroad * alphaBroad;
        float dSharp = aS2 / (3.14159 * pow(NdotH * NdotH * (aS2 - 1.0) + 1.0, 2.0) + 1e-5);
        float dBroad = aB2 / (3.14159 * pow(NdotH * NdotH * (aB2 - 1.0) + 1.0, 2.0) + 1e-5);
        float glintBoost = uIsDusk > 0.5 ? 0.96 : 0.28;
        vec3 sunGlint = uSunColor * (dSharp * 0.55 + dBroad * 1.25) * fresnel * glintBoost;
        color += sunGlint * (0.45 + 0.55 * distAtten);

        // ------------------------------------------------------------------
        // Distance-Field Shoreline Foam Bands (Crisp continuous frothy surf + headland collar!)
        // ------------------------------------------------------------------
        float foamNoise = fbm(vWorldPos.xz * 0.55 + vec2(uTime * 0.20, -uTime * 0.09));
        float fineFoam = fbm(vWorldPos.xz * 1.85 - vec2(uTime * 0.28, uTime * 0.15));

        float edgeDist = abs(effSdf - (0.32 + (foamNoise - 0.5) * 0.35));
        float swashFoam = smoothstep(0.72, 0.10, edgeDist) * smoothstep(0.24, 0.62, fineFoam + 0.22);

        float wavePhase = effSdf * 0.58 - uTime * 1.28 + foamNoise * 1.25;
        float waveRidge = pow(max(0.0, sin(wavePhase)), 6.0);
        float surfZone = smoothstep(0.7, 2.5, effSdf) * (1.0 - smoothstep(8.0, 17.5, effSdf));
        float breakFoam = waveRidge * surfZone * smoothstep(0.32, 0.68, foamNoise * 0.6 + fineFoam * 0.55);

        float rockBand = smoothstep(0.15, 0.85, rockProx) * exp(-max(0.0, sdf) * 0.42);
        float rockFoam = rockBand * (0.68 + 0.45 * sin(sdf * 1.4 - uTime * 2.1 + foamNoise * 3.0)) * smoothstep(0.25, 0.62, fineFoam + 0.22);

        float totalFoam = clamp(swashFoam * 0.95 + breakFoam * 0.85 + rockFoam * 0.95, 0.0, 1.0);
        vec3 foamColor = mix(vec3(0.96, 0.98, 1.0), vec3(1.0, 0.84, 0.68), uIsDusk * 0.65);
        foamColor *= (0.65 + 0.35 * clamp(L.y * 1.5 + 0.25, 0.0, 1.0));
        color = mix(color, foamColor, totalFoam * 0.90);

        // ------------------------------------------------------------------
        // Seamless Sea-Sky Horizon Blend (Zero hard line, ZERO beige seabed peek!)
        // ------------------------------------------------------------------
        vec3 viewHoriz = normalize(vec3(-V.x, 0.015, -V.z));
        float horizSun = max(dot(viewHoriz, normalize(vec3(L.x, 0.015, L.z))), 0.0);
        vec3 skyMistBase = uIsDusk > 0.5
          ? mix(vec3(0.72, 0.62, 0.60), vec3(1.0, 0.80, 0.62), pow(horizSun, 3.0))
          : vec3(0.76, 0.83, 0.88);
        float fogFactor = 1.0 - exp(-(uFogDensity * camDist * 0.68) * (uFogDensity * camDist * 0.68));
        float horizonMist = smoothstep(340.0, 790.0, camDist);
        color = mix(color, skyMistBase, clamp(max(fogFactor * 0.62, horizonMist), 0.0, 1.0));

        // Keep opaque across entire sea so seabed never bleeds through at horizon!
        float shoreAlpha = smoothstep(-0.32, 0.16, effSdf);
        float finalAlpha = clamp(max(shoreAlpha, totalFoam * 0.88), 0.0, 1.0);

        gl_FragColor = vec4(color, finalAlpha);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
  disposables.push(waterMat);

  const waterMesh = new THREE.Mesh(waterGeo, waterMat);
  waterMesh.name = "C1_BeerLambertWater";
  waterMesh.renderOrder = 2;
  scene.add(waterMesh);

  let activeLightDispose: (() => void) | null = null;

  function applyLight(lightName: LightPresetName) {
    const state = applyCoastalStandardLight(scene, renderer, lightName);
    activeLightDispose = state.handle.dispose;

    for (const u of [terrainUniforms, waterUniforms]) {
      u.uSunDir.value.copy(state.sunDir);
      u.uSunColor.value.copy(state.sunColor);
      u.uSkyHorizon.value.copy(state.skyHorizon);
      u.uSkyZenith.value.copy(state.skyZenith);
      u.uFogColor.value.copy(state.fogColor);
      u.uFogDensity.value = state.fogDensity;
      u.uIsDusk.value = state.isDusk;
    }
  }

  applyLight(light);

  return {
    setLight(l: LightPresetName) {
      applyLight(l);
    },
    update(_dtSec: number, elapsedSec: number) {
      terrainUniforms.uTime.value = elapsedSec;
      waterUniforms.uTime.value = elapsedSec;
    },
    dispose() {
      if (activeLightDispose) activeLightDispose();
      for (const d of disposables) d.dispose();
    },
  };
}

export default mount;
