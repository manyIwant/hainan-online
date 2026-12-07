import * as THREE from "three";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";
import {
  SDF_BOUNDS,
  applyCoastalStandardLight,
  buildAdaptiveAxis,
  buildCoastalPromenadeAndRoad,
  buildRockyHeadland,
  coastSdf,
  createCoastalSdfTexture,
  createCoastalTerrainGeometry,
  createCoastalTerrainMaterial,
  loadCoastalTextures,
  waterDepthFromSdf,
} from "../shared";

function createC3StylizedWaterGeometry(): THREE.BufferGeometry {
  // Lightweight stylized coastal water mesh (no Gerstner high-poly displacement needed)
  const xs = buildAdaptiveAxis([
    [-850, 50],
    [-340, 20],
    [-160, 7.0],
    [-60, 2.8],
    [18, 1.8],
  ]);
  const zs = buildAdaptiveAxis([
    [-850, 50],
    [-300, 20],
    [-180, 4.0],
    [180, 4.0],
    [300, 20],
    [850, 50],
  ]);

  const nx = xs.length;
  const nz = zs.length;
  const count = nx * nz;
  const positions = new Float32Array(count * 3);
  const waterData = new Float32Array(count * 4);

  for (let iz = 0; iz < nz; iz++) {
    const z = zs[iz];
    for (let ix = 0; ix < nx; ix++) {
      const x = xs[ix];
      const sc = coastSdf(x, z);
      const depth = waterDepthFromSdf(sc);
      const i = iz * nx + ix;
      positions[i * 3 + 0] = x;
      positions[i * 3 + 1] = 0.0;
      positions[i * 3 + 2] = z;
      waterData[i * 4 + 0] = sc;
      waterData[i * 4 + 1] = depth;
      waterData[i * 4 + 2] = 0.0;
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

  const sdfTex = createCoastalSdfTexture(512);
  disposables.push(sdfTex);

  // 1. Stylized Harmonized Coastal Terrain (warm painterly dry sand + 4.2m glossy wet swash band)
  const terrainGeo = createCoastalTerrainGeometry();
  const { material: terrainMat, uniforms: terrainUniforms } = createCoastalTerrainMaterial(textures, {
    causticsStrength: 0.0,
    stylized: 1.0,
  });
  disposables.push(terrainGeo, terrainMat);
  const terrainMesh = new THREE.Mesh(terrainGeo, terrainMat);
  terrainMesh.name = "C3_StylizedCoastalTerrain";
  terrainMesh.receiveShadow = true;
  scene.add(terrainMesh);

  // 2. Rocky Headland & Coastal Promenade/Road/Palms
  const headland = buildRockyHeadland(textures, true);
  scene.add(headland.group);
  disposables.push(...headland.disposables);

  const coastalInfra = buildCoastalPromenadeAndRoad(textures);
  scene.add(coastalInfra.group);
  disposables.push(...coastalInfra.disposables);

  // 3. C3 Stylized Water Shader:
  //    - 4 Quantized Depth Color Bands with Soft Feathered Edges
  //    - Animated Cartoon Wave Lines (continuous shore ribbons + stylized offshore strokes)
  //    - Noise-Thresholded Sparkle Glints (Voronoi cellular glints concentrated along sun path)
  const waterGeo = createC3StylizedWaterGeometry();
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
        // Gentle stylized breathing bob across the bay
        float swell = smoothstep(0.5, 8.0, sdf) * (1.0 - smoothstep(140.0, 260.0, sdf));
        pos.y += swell * 0.06 * sin(pos.x * 0.22 - uTime * 1.35 + pos.z * 0.07);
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
      uniform sampler2D uSandAlbedo;

      varying vec3 vWorldPos;
      varying vec4 vWater;

      vec2 hash22(vec2 p) {
        p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)));
        return fract(sin(p) * 43758.5453);
      }

      float hash21(vec2 p) {
        p = fract(p * vec2(123.34, 456.21));
        p += dot(p, p + 45.32);
        return fract(p.x * p.y);
      }

      float valueNoise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        return mix(
          mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
          mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
          f.y
        );
      }

      // Fast 2x2 cellular Voronoi (4 iterations instead of 9 -> 3x faster GPU time on aerial!)
      vec2 voronoiFast(vec2 x, float phase) {
        vec2 n = floor(x);
        vec2 f = fract(x);
        float md1 = 8.0;
        float md2 = 8.0;
        for (int j = 0; j <= 1; j++) {
          for (int i = 0; i <= 1; i++) {
            vec2 g = vec2(float(i), float(j));
            vec2 o = hash22(n + g);
            o = 0.5 + 0.38 * sin(phase + 6.2831 * o);
            vec2 r = g + o - f;
            float d = dot(r, r);
            if (d < md1) {
              md2 = md1;
              md1 = d;
            } else if (d < md2) {
              md2 = d;
            }
          }
        }
        return vec2(sqrt(md1), sqrt(md2) - sqrt(md1));
      }

      void main() {
        vec2 sdfUv = (vWorldPos.xz - uSdfBounds.xy) * uSdfBounds.zw;
        float inSdfBox =
          step(0.01, sdfUv.x) * step(sdfUv.x, 0.99) *
          step(0.01, sdfUv.y) * step(sdfUv.y, 0.99);
        vec4 sdfSample = texture2D(uSdfMap, clamp(sdfUv, 0.002, 0.998));

        float sdf = mix(vWater.x, sdfSample.r, inSdfBox);
        float depth = mix(vWater.y, sdfSample.g, inSdfBox);
        float rockProx = mix(0.0, sdfSample.b, inSdfBox);

        float swashOffset = 0.45 * sin(uTime * 0.95 - vWorldPos.z * 0.05) + 0.18 * sin(vWorldPos.z * 0.14);
        float effSdf = sdf + swashOffset;
        if (effSdf < -0.5) discard;
        float effDepth = max(0.0, depth + max(0.0, swashOffset) * 0.045);

        vec3 toCam = cameraPosition - vWorldPos;
        float camDist = length(toCam);
        vec3 V = toCam / max(camDist, 1e-4);
        vec3 L = normalize(uSunDir);

        // ------------------------------------------------------------------
        // 1. QUANTIZED 4-BAND DEPTH PALETTE WITH SOFT FEATHERED EDGES
        // ------------------------------------------------------------------
        float bandWarp = (valueNoise(vWorldPos.xz * 0.065 + vec2(uTime * 0.06, -uTime * 0.04)) - 0.5) * 0.36;
        float dBand = effDepth + bandWarp;

        vec3 band1Shallow = mix(vec3(0.18, 0.74, 0.67), vec3(0.30, 0.48, 0.46), uIsDusk * 0.55); // Crystal mint-aqua
        vec3 band2Lagoon  = mix(vec3(0.032, 0.46, 0.50), vec3(0.09, 0.27, 0.36), uIsDusk * 0.62); // Lagoon turquoise
        vec3 band3MidSea  = mix(vec3(0.015, 0.21, 0.42), vec3(0.045, 0.12, 0.27), uIsDusk * 0.62); // Cerulean-azure
        vec3 band4Deep    = mix(vec3(0.007, 0.072, 0.25), vec3(0.018, 0.048, 0.15), uIsDusk * 0.60); // Deep pelagic cobalt

        float t12 = smoothstep(0.55, 0.95, dBand);
        float t23 = smoothstep(1.95, 2.60, dBand);
        float t34 = smoothstep(5.05, 6.15, dBand);

        vec3 waterColor = mix(band1Shallow, band2Lagoon, t12);
        waterColor = mix(waterColor, band3MidSea, t23);
        waterColor = mix(waterColor, band4Deep, t34);

        // Stylized shallow translucency: let warm sunlit seabed sand read clearly within 5-10m nearshore!
        vec3 sandTex = texture2D(uSandAlbedo, vWorldPos.xz * 0.22).rgb * vec3(1.18, 1.05, 0.85);
        vec3 sandStylized = mix(sandTex, vec3(0.76, 0.65, 0.46), 0.30);
        float sunElev = max(L.y, 0.06);
        vec3 sandLit = sandStylized * (mix(uSkyHorizon, uSkyZenith, 0.38) * 0.70 + uSunColor * (uIsDusk > 0.5 ? 1.5 : 2.75) * sunElev);
        float seeSand = 1.0 - smoothstep(0.16, 0.95, effDepth);
        waterColor = mix(waterColor * (0.68 + 0.52 * sunElev + 0.28 * uIsDusk), mix(sandLit, waterColor * 1.15, 0.30), seeSand * 0.86);

        // Stylized soft Fresnel sky-tint & twilight sunset reflection wash
        float NdotV = max(V.y, 0.001);
        float fresnel = pow(1.0 - NdotV, 3.8);
        vec3 skyTint = uIsDusk > 0.5 ? vec3(0.20, 0.18, 0.30) : mix(uSkyHorizon, uSkyZenith, 0.28);
        vec3 horizDir = normalize(vec3(-V.x, 0.0, -V.z));
        vec3 sunHoriz = normalize(vec3(L.x, 0.0, L.z));
        float sunCorridor = max(dot(horizDir, sunHoriz), 0.0);
        if (uIsDusk > 0.5) {
          vec3 sunsetWash = mix(vec3(0.95, 0.42, 0.16), vec3(1.0, 0.72, 0.32), pow(sunCorridor, 6.0));
          waterColor = mix(waterColor, sunsetWash, pow(sunCorridor, 5.0) * fresnel * 0.58 * smoothstep(0.3, 2.0, effDepth));
        }
        waterColor = mix(waterColor, skyTint, fresnel * mix(0.12, 0.46, smoothstep(0.3, 3.0, effDepth)));

        // ------------------------------------------------------------------
        // 2. ANIMATED CARTOON WAVE LINES (Delicate Continuous Shore Ribbons + Offshore Strokes)
        // ------------------------------------------------------------------
        float nWarp = valueNoise(vWorldPos.xz * 0.28 + vec2(uTime * 0.22, -uTime * 0.10));
        float distFadeLines = 1.0 - smoothstep(160.0, 560.0, camDist);

        // (a) Crisp delicate continuous shoreline cartoon foam ribbon
        float r0Width = 0.20 + 0.12 * nWarp;
        float ribbon0 = 1.0 - smoothstep(r0Width * 0.5, r0Width, abs(effSdf - (0.34 + 0.26 * (nWarp - 0.5))));

        // (b) 2 continuous marching stylized cartoon surf lines moving shoreward
        float marchPhase = fract(effSdf * 0.165 - uTime * 0.24 + nWarp * 0.24);
        float marchLine = smoothstep(0.86, 0.91, marchPhase) * (1.0 - smoothstep(0.94, 0.985, marchPhase));
        float surfMask = smoothstep(0.9, 2.2, effSdf) * (1.0 - smoothstep(13.0, 22.0, effSdf));
        float ribbonMarch = marchLine * surfMask;

        // (c) Rocky headland cartoon surf contour rings wrapping boulders & sea stacks
        float rockPhase = fract(max(0.0, sdf) * 0.28 - uTime * 0.35 + nWarp * 0.18);
        float rockRing = smoothstep(0.78, 0.85, rockPhase) * (1.0 - smoothstep(0.91, 0.97, rockPhase));
        float rockCollar = smoothstep(0.12, 0.85, rockProx) * (1.0 - smoothstep(0.0, 7.5, sdf));
        float rockLine = (rockRing * 0.95 + exp(-max(0.0, sdf) * 1.5)) * rockCollar;

        // (d) Painterly offshore warped ripple lines & gliding cartoon wave dashes (single 2x2 Voronoi!)
        vec2 warpCoord = vWorldPos.xz * vec2(0.16, 0.10) + vec2(nWarp * 0.65 + uTime * 0.20, nWarp * 0.45);
        vec2 vor = voronoiFast(warpCoord, uTime * 1.15);
        float cellLine = (1.0 - smoothstep(0.015, 0.055, vor.y)) * smoothstep(2.0, 9.0, effSdf) * distFadeLines * 0.16;
        float dashWave = sin(vWorldPos.x * 0.45 - uTime * 1.6 + sin(vWorldPos.z * 0.18) * 1.8);
        float dashGate = valueNoise(vec2(vWorldPos.x * 0.12 - uTime * 0.35, vWorldPos.z * 0.22));
        float toonDash = smoothstep(0.93, 0.975, dashWave) * smoothstep(0.58, 0.68, dashGate) * smoothstep(4.0, 16.0, effSdf) * distFadeLines * 0.60;

        float cartoonLines = clamp(ribbon0 * 0.92 + ribbonMarch * 0.84 + rockLine * 0.94 + toonDash, 0.0, 1.0);
        vec3 lineCol = mix(vec3(0.96, 0.99, 1.0), vec3(1.0, 0.86, 0.72), uIsDusk * 0.68);
        vec3 paleCellCol = mix(vec3(0.58, 0.95, 0.94), vec3(1.0, 0.76, 0.56), uIsDusk * 0.7);
        waterColor = mix(waterColor, paleCellCol, cellLine);
        waterColor = mix(waterColor, lineCol, cartoonLines * 0.90);

        // ------------------------------------------------------------------
        // 3. FAST NOISE-THRESHOLDED SPARKLE GLINTS (Single 2x2 Voronoi + Hash Twinkle!)
        // ------------------------------------------------------------------
        float sparkleScale = mix(1.65, 0.48, smoothstep(15.0, 260.0, camDist));
        vec2 sp1 = voronoiFast(vWorldPos.xz * sparkleScale + vec2(uTime * 0.55, -uTime * 0.28), uTime * 2.4);
        float twinkle = valueNoise(vWorldPos.xz * (sparkleScale * 1.9) + vec2(-uTime * 0.7, uTime * 0.6));
        float noiseSparkle = (1.0 - smoothstep(0.0, 0.24, sp1.x)) * (0.45 + 0.65 * twinkle);

        vec3 H = normalize(L + V);
        float specAlign = pow(max(H.y, 0.0), uIsDusk > 0.5 ? 24.0 : 12.0);
        float duskCorridor = uIsDusk > 0.5
          ? pow(sunCorridor, 14.0) * (0.55 + 0.45 * smoothstep(2.0, 35.0, effSdf))
          : 0.0;
        float glintEnvelope = clamp(specAlign * (uIsDusk > 0.5 ? 3.2 : 1.65) + duskCorridor * 1.38, 0.0, 1.5);

        float sparkleScore = noiseSparkle * (0.28 + 1.18 * glintEnvelope);
        float threshold = uIsDusk > 0.5 ? 0.54 : 0.72;
        float sparkleMask = smoothstep(threshold, threshold + 0.065, sparkleScore) * smoothstep(0.3, 2.0, effSdf);

        vec3 sparkleColor = mix(vec3(1.0, 0.99, 0.94), vec3(1.0, 0.78, 0.34), uIsDusk * 0.88);
        waterColor += sparkleColor * sparkleMask * (uIsDusk > 0.5 ? 2.7 : 1.45);
        if (uIsDusk > 0.5) {
          float microSpark = smoothstep(0.48, 0.55, (1.0 - smoothstep(0.0, 0.28, sp1.x)) * pow(sunCorridor, 18.0) * 1.45);
          waterColor += vec3(1.0, 0.62, 0.22) * microSpark * 1.55 * smoothstep(0.5, 4.0, effSdf);
        }

        // ------------------------------------------------------------------
        // 4. SEAMLESS HORIZON MIST (Zero hard sea-sky line, ZERO beige seabed peek!)
        // ------------------------------------------------------------------
        vec3 viewHoriz = normalize(vec3(-V.x, 0.015, -V.z));
        float horizSun = max(dot(viewHoriz, normalize(vec3(L.x, 0.015, L.z))), 0.0);
        vec3 skyMistBase = uIsDusk > 0.5
          ? mix(vec3(0.72, 0.62, 0.60), vec3(1.0, 0.80, 0.62), pow(horizSun, 3.0))
          : vec3(0.76, 0.83, 0.88);
        float fogFactor = 1.0 - exp(-(uFogDensity * camDist * 0.68) * (uFogDensity * camDist * 0.68));
        float horizonMist = smoothstep(340.0, 790.0, camDist);
        waterColor = mix(waterColor, skyMistBase, clamp(max(fogFactor * 0.62, horizonMist), 0.0, 1.0));

        float shoreAlpha = smoothstep(-0.32, 0.16, effSdf);
        float finalAlpha = clamp(max(shoreAlpha, cartoonLines * 0.9), 0.0, 1.0);

        gl_FragColor = vec4(waterColor, finalAlpha);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
  disposables.push(waterMat);

  const waterMesh = new THREE.Mesh(waterGeo, waterMat);
  waterMesh.name = "C3_StylizedBandedWater";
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
