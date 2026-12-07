import * as THREE from "three";
import type { ExperimentHandle, LabContext, LightPresetName } from "../../../core/types";
import {
  applyExperimentDLight,
  createDemHills,
  createSanyaWater,
  createSkylineFull3D,
  loadMeshoptGlb,
  loadSceneData,
  type DLightRig,
} from "../shared";

/**
 * D3 — Phoenix Island Lighting Identity (F3 · Directed Photorealism & Media Facade)
 *
 * Key architectural divergence:
 *  - Hero towers use dedicated cylindrical-UV LED outer balcony strips (`phoenix_towers_d3.glb`)
 *    driven by a real-time GLSL ShaderMaterial animating flowing cyan/gold/coral wave ribbons
 *    across all 5 towers in dusk & night, while rendering crisp pearl-white in noon for fair parity!
 *  - 56-building Sanya Bay skyline features randomized multi-Kelvin emissive windows (2700K/4000K/5500K)
 *  - Illuminated Phoenix Bridge arches, glowing resort low-rise windows & colorful water reflections
 */
function createPhoenixLedShaderMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0.0 },
      uNightFactor: { value: 0.0 }, // 0.0 = noon daylight white, 0.78 = dusk glow, 1.0 = full night media show
      uSunDir: { value: new THREE.Vector3(0.3, 0.93, 0.17).normalize() },
      uFogColor: { value: new THREE.Color("#b9d4e6") },
      uFogDensity: { value: 0.00028 },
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
      uniform float uTime;
      uniform float uNightFactor;
      uniform vec3 uSunDir;
      uniform vec3 uFogColor;
      uniform float uFogDensity;
      varying vec2 vUv;
      varying vec3 vNormal;
      varying vec3 vWorldPos;

      vec3 palette(float t) {
        // Sanya Phoenix Island signature LED palette: tropical cyan -> sunset gold -> coral magenta -> turquoise
        float f = fract(t);
        vec3 c0 = vec3(0.05, 0.78, 1.00);
        vec3 c1 = vec3(1.00, 0.56, 0.16);
        vec3 c2 = vec3(0.95, 0.18, 0.54);
        vec3 c3 = vec3(0.10, 0.94, 0.80);
        if (f < 0.33) return mix(c0, c1, f / 0.33);
        if (f < 0.66) return mix(c1, c2, (f - 0.33) / 0.33);
        return mix(c2, c3, (f - 0.66) / 0.34);
      }

      void main() {
        // Daytime crisp architectural pearl-white composite shading
        float ndl = max(dot(normalize(vNormal), normalize(uSunDir)), 0.0);
        vec3 dayWhite = vec3(0.86, 0.87, 0.89) * (0.48 + 0.72 * ndl);

        // UV-driven animated LED media facade pattern:
        // Sweeping diagonal phoenix-wing waves + horizontal marquee shimmer + rising floor pulse
        float wave = sin(vUv.x * 12.566 - uTime * 1.45 + vUv.y * 6.5) * 0.28;
        float wing = cos(vUv.x * 6.283 + uTime * 0.85 - vUv.y * 9.0) * 0.16;
        float tCol = vUv.y * 0.95 + wave + wing - uTime * 0.14;
        vec3 ledColor = palette(tCol);

        // Subtle animated floor-by-floor sparkle & bright crown accent
        float floorPulse = 0.78 + 0.28 * sin(vUv.y * 88.0 - uTime * 3.2 + vUv.x * 6.28);
        float crownBoost = smoothstep(0.82, 0.98, vUv.y) * 0.55;
        vec3 ledEmissive = ledColor * (floorPulse + crownBoost) * mix(1.4, 2.35, uNightFactor);

        vec3 col = mix(dayWhite, ledEmissive, uNightFactor);

        float dist = length(cameraPosition - vWorldPos);
        float fogFactor = 1.0 - exp(-uFogDensity * uFogDensity * dist * dist);
        col = mix(col, uFogColor, clamp(fogFactor * (1.0 - 0.55 * uNightFactor), 0.0, 0.92));

        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `,
  });
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer } = ctx;
  const sdata = await loadSceneData();

  const [towersGrp, bridgeGrp, envGrp] = await Promise.all([
    loadMeshoptGlb("/art-lab/experiments/D/assets/phoenix_towers_d3.glb"),
    loadMeshoptGlb("/art-lab/experiments/D/assets/phoenix_bridge.glb"),
    loadMeshoptGlb("/art-lab/experiments/D/assets/phoenix_island_env.glb"),
  ]);

  // Bind custom GLSL UV-driven LED shader to all 5 towers' Mat_PhoenixLED outer strips!
  const ledMat = createPhoenixLedShaderMaterial();
  towersGrp.traverse((obj) => {
    if (!(obj as THREE.Mesh).isMesh) return;
    const mesh = obj as THREE.Mesh;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    const nextMats = mats.map((m) => {
      if (m.name.includes("PhoenixLED")) {
        return ledMat;
      }
      if (m instanceof THREE.MeshStandardMaterial && m.name.includes("PhoenixGlass")) {
        m.color.setRGB(0.035, 0.095, 0.145);
        m.roughness = 0.07;
        m.metalness = 0.25;
        m.envMapIntensity = 1.5;
        m.needsUpdate = true;
      }
      return m;
    });
    mesh.material = Array.isArray(mesh.material) ? nextMats : nextMats[0];
  });

  // Collect bridge LED & island low-rise glass materials so they glow warmly at dusk/night!
  const bridgeLedMats: THREE.MeshStandardMaterial[] = [];
  const lowriseGlassMats: THREE.MeshStandardMaterial[] = [];
  bridgeGrp.traverse((obj) => {
    if (!(obj as THREE.Mesh).isMesh) return;
    const mats = Array.isArray((obj as THREE.Mesh).material)
      ? ((obj as THREE.Mesh).material as THREE.Material[])
      : [(obj as THREE.Mesh).material as THREE.Material];
    for (const m of mats) {
      if (m instanceof THREE.MeshStandardMaterial && m.name.includes("BridgeLED")) {
        bridgeLedMats.push(m);
      }
    }
  });
  envGrp.traverse((obj) => {
    if (!(obj as THREE.Mesh).isMesh) return;
    const mats = Array.isArray((obj as THREE.Mesh).material)
      ? ((obj as THREE.Mesh).material as THREE.Material[])
      : [(obj as THREE.Mesh).material as THREE.Material];
    for (const m of mats) {
      if (m instanceof THREE.MeshStandardMaterial && m.name.includes("LowriseGlass")) {
        lowriseGlassMats.push(m);
      }
    }
  });

  scene.add(towersGrp, bridgeGrp, envGrp);

  const water = createSanyaWater(scene);
  const hills = createDemHills(scene, sdata.dem_hills);
  const skyline = createSkylineFull3D(scene, sdata.skyline_buildings, true);

  let lightRig: DLightRig | null = null;
  const applyLight = (light: LightPresetName) => {
    lightRig = applyExperimentDLight(scene, renderer, light);
    const mode = lightRig.mode;
    const isNight = mode === "night";
    const isDusk = mode === "dusk";

    ledMat.uniforms.uNightFactor.value = isNight ? 1.0 : isDusk ? 0.78 : 0.0;
    ledMat.uniforms.uSunDir.value.copy(lightRig.sunDirection);
    ledMat.uniforms.uFogColor.value.copy(lightRig.fogColor);
    ledMat.uniforms.uFogDensity.value = isNight ? 0.00032 : isDusk ? 0.00042 : 0.00028;

    for (const bm of bridgeLedMats) {
      bm.emissive.setRGB(0.12, 0.84, 1.0);
      bm.emissiveIntensity = isNight ? 3.8 : isDusk ? 2.0 : 0.0;
      bm.needsUpdate = true;
    }
    for (const lm of lowriseGlassMats) {
      lm.emissive.setRGB(1.0, 0.74, 0.40);
      lm.emissiveIntensity = isNight ? 2.2 : isDusk ? 1.1 : 0.0;
      lm.needsUpdate = true;
    }

    water.syncLight(mode, lightRig.sunDirection, lightRig.fogColor, true);
    skyline.syncLight(mode);
  };

  applyLight(ctx.light);

  return {
    setLight(light) {
      applyLight(light);
    },
    update(_dtSec, elapsedSec) {
      ledMat.uniforms.uTime.value = elapsedSec;
      water.update(elapsedSec);
    },
    dispose() {
      lightRig?.dispose();
      water.dispose();
      hills.dispose();
      skyline.dispose();
      ledMat.dispose();
      scene.remove(towersGrp, bridgeGrp, envGrp);
    },
  };
}

export default mount;
