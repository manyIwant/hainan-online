/**
 * HAINAN ONLINE · ROUND 3.5 — Substance Rendering, Multi-Room Night Windows & Quality Tiers
 *
 * Solves 4 major Round 3 visual defects WITHOUT breaking Round 2 `city.html`:
 * 1. Eliminates flat yellow night window rectangles with a procedural Multi-Room Interior Atlas
 *    (curtains, Venetian blinds, ceiling-lamp vertical gradients, varied 2700K-4300K room color temps).
 * 2. Eliminates heavy cobalt-blue night ambient wash -> warm-neutral tropical night twilight charcoal
 *    plus real warm 2900K streetlamp PointLights along Guangming St & Sanya Bay coast.
 * 3. Provides shared soft Grounded Contact Shadow Cards so zero characters/vehicles/furniture float.
 * 4. Exposes 3 scalable Quality Tiers (`cinematic` | `balanced` | `performance`).
 */
import * as THREE from "three";
import type { AtmosphereController } from "../../city/atmosphere";
import type { MasterMaterialLibrary } from "../../city/materials";

export type QualityTier = "cinematic" | "balanced" | "performance";

let sharedContactShadowTex: THREE.CanvasTexture | null = null;
let sharedContactShadowGeo: THREE.PlaneGeometry | null = null;

function getContactShadowTexture(): THREE.CanvasTexture {
  if (sharedContactShadowTex) return sharedContactShadowTex;
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 128;
  const ctx = c.getContext("2d")!;
  const g = ctx.createRadialGradient(64, 64, 8, 64, 64, 60);
  g.addColorStop(0.0, "rgba(10, 12, 16, 0.72)");
  g.addColorStop(0.48, "rgba(12, 14, 18, 0.42)");
  g.addColorStop(0.80, "rgba(14, 16, 20, 0.14)");
  g.addColorStop(1.0, "rgba(14, 16, 20, 0.0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  sharedContactShadowTex = tex;
  return tex;
}

/** Create a soft grounded contact AO shadow mesh under characters, vehicles, or hero street furniture. */
export function createContactShadowMesh(widthM: number, lengthM: number, opacity = 0.62, yOffset = 0.03): THREE.Mesh {
  if (!sharedContactShadowGeo) {
    sharedContactShadowGeo = new THREE.PlaneGeometry(1, 1);
    sharedContactShadowGeo.rotateX(-Math.PI * 0.5);
  }
  const mat = new THREE.MeshBasicMaterial({
    map: getContactShadowTexture(),
    transparent: true,
    opacity,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
  });
  const mesh = new THREE.Mesh(sharedContactShadowGeo, mat);
  mesh.scale.set(widthM, 1, lengthM);
  mesh.position.y = yOffset;
  mesh.renderOrder = 2;
  mesh.name = "ContactShadowAO";
  return mesh;
}

/**
 * Procedural 512x512 Multi-Room Tropical Night Window Texture Atlas.
 * Features realistic window mullions, sheer curtains, Venetian blinds, ceiling light falloff,
 * warm/neutral varied Kelvin rooms, and dark unlit rooms — completely eliminating flat yellow rectangles!
 */
export function createMultiRoomWindowTexture(): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext("2d")!;

  ctx.fillStyle = "#16202a";
  ctx.fillRect(0, 0, 512, 512);

  const cols = 4;
  const rows = 4;
  const cellW = 512 / cols;
  const cellH = 512 / rows;

  // Varied interior room color palettes (warm 2700K amber, neutral 3300K cream, cool-white 4200K study, dark unlit)
  const roomProfiles = [
    { lit: true, top: "#ffdc9e", mid: "#d89c5a", bot: "#4d3522", curtain: "rgba(255,244,225,0.42)", blinds: false },
    { lit: false, top: "#1e2e3d", mid: "#15212c", bot: "#0f1720", curtain: "rgba(90,115,135,0.18)", blinds: false },
    { lit: true, top: "#fff0d6", mid: "#c7a47e", bot: "#42372c", curtain: "rgba(240,235,225,0.52)", blinds: true },
    { lit: true, top: "#ffd18a", mid: "#bd7a40", bot: "#3d2616", curtain: "rgba(235,210,180,0.35)", blinds: false },
    { lit: true, top: "#e8eff5", mid: "#9eb4c4", bot: "#2f3d47", curtain: "rgba(220,232,240,0.40)", blinds: true },
    { lit: false, top: "#243442", mid: "#17222c", bot: "#10171f", curtain: "rgba(110,130,145,0.22)", blinds: true },
  ];

  for (let r = 0; r < rows; r++) {
    for (let col = 0; col < cols; col++) {
      const idx = (r * 5 + col * 3 + 1) % roomProfiles.length;
      const prof = roomProfiles[idx];
      const x = col * cellW;
      const y = r * cellH;
      const pad = 7;
      const rx = x + pad;
      const ry = y + pad;
      const rw = cellW - pad * 2;
      const rh = cellH - pad * 2;

      // Vertical ceiling-lamp gradient (bright near top ceiling fixture, warm bounce mid, dark shadow floor!)
      const grad = ctx.createLinearGradient(rx, ry, rx, ry + rh);
      grad.addColorStop(0.0, prof.top);
      grad.addColorStop(0.45, prof.mid);
      grad.addColorStop(1.0, prof.bot);
      ctx.fillStyle = grad;
      ctx.fillRect(rx, ry, rw, rh);

      if (prof.lit) {
        // Subtle interior ceiling lamp halo + distant wall depth shadow
        const lamp = ctx.createRadialGradient(rx + rw * 0.52, ry + rh * 0.16, 4, rx + rw * 0.52, ry + rh * 0.25, rw * 0.62);
        lamp.addColorStop(0, "rgba(255, 250, 232, 0.72)");
        lamp.addColorStop(0.5, "rgba(255, 224, 170, 0.22)");
        lamp.addColorStop(1, "rgba(0, 0, 0, 0.0)");
        ctx.fillStyle = lamp;
        ctx.fillRect(rx, ry, rw, rh);

        // Interior silhouette hint (bookshelf / armchair / plant at bottom of room)
        ctx.fillStyle = "rgba(28, 22, 18, 0.36)";
        ctx.fillRect(rx + rw * 0.12, ry + rh * 0.68, rw * 0.28, rh * 0.32);
        ctx.fillRect(rx + rw * 0.66, ry + rh * 0.74, rw * 0.22, rh * 0.26);
      }

      // Draped side curtains or horizontal Venetian blinds
      if (prof.blinds) {
        ctx.fillStyle = "rgba(22, 26, 30, 0.28)";
        for (let by = ry + 6; by < ry + rh * 0.65; by += 8) {
          ctx.fillRect(rx, by, rw, 3);
        }
      } else {
        ctx.fillStyle = prof.curtain;
        ctx.fillRect(rx, ry, rw * 0.22, rh);
        ctx.fillRect(rx + rw * 0.78, ry, rw * 0.22, rh);
        // Subtle curtain fold shadow lines
        ctx.fillStyle = "rgba(30, 24, 20, 0.18)";
        ctx.fillRect(rx + rw * 0.12, ry, 2, rh);
        ctx.fillRect(rx + rw * 0.86, ry, 2, rh);
      }

      // Crisp aluminum/teak window frame + center mullion + transom bar
      ctx.strokeStyle = "#222930";
      ctx.lineWidth = 6;
      ctx.strokeRect(rx, ry, rw, rh);
      ctx.fillStyle = "#252d35";
      ctx.fillRect(rx + rw * 0.5 - 2, ry, 4, rh);
      ctx.fillRect(rx, ry + rh * 0.30, rw, 3);
    }
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.anisotropy = 4;
  return tex;
}

export interface SubstanceLightingController {
  group: THREE.Group;
  multiRoomWindowTex: THREE.CanvasTexture;
  qualityTier: QualityTier;
  setQualityTier: (tier: QualityTier) => void;
  onTierChange: (cb: (tier: QualityTier) => void) => void;
  applyNightAndSubstanceBalance: (nightFactor: number, weather: string) => void;
  getBudgetOverrides: () => { maxS0Npcs: number; activeStreetLights: number };
  dispose: () => void;
}

export function createSubstanceLightingController(
  scene: THREE.Scene,
  renderer: THREE.WebGLRenderer,
  atmo: AtmosphereController,
  mats: MasterMaterialLibrary
): SubstanceLightingController {
  const group = new THREE.Group();
  group.name = "R35_SubstanceLighting";

  const multiRoomWindowTex = createMultiRoomWindowTexture();

  // Upgrade BOTH core building glass AND adjacent LOD1 building night windows to rich multi-room curtains/blinds!
  mats.bldGlassMat.emissiveMap = multiRoomWindowTex;
  mats.bldGlassMat.emissive.set("#ffdfa8");
  mats.bldGlassMat.needsUpdate = true;
  if (mats.lod1Mat) {
    const lodWinTex = multiRoomWindowTex.clone();
    lodWinTex.repeat.set(3, 3);
    lodWinTex.needsUpdate = true;
    mats.lod1Mat.emissiveMap = lodWinTex;
    mats.lod1Mat.emissive.set("#ffd99e");
    mats.lod1Mat.needsUpdate = true;
  }

  // Mount 6 real warm 2900K sodium/LED streetlamp PointLights along Guangming St Qilou & Sanya Bay coast
  // so night streets, sculpted characters, cars & arches receive authentic warm localized lighting!
  const streetLampAnchors: Array<[number, number, number]> = [
    [186.0, 6.2, -453.5], // Residence Qilou & Sedan hero bay
    [162.0, 6.2, -454.0], // Yefeng Qilou colonnade front
    [132.0, 6.2, -445.0], // Guangming St mid-block
    [92.0, 6.2, -438.0],  // Guangming St west
    [56.0, 6.2, -437.0],  // Haifeng Coastal Cafe front
    [18.0, 6.2, -419.0],  // Sanya Bay promenade palm gateway
  ];
  const streetLights: THREE.PointLight[] = [];
  for (const [lx, ly, lz] of streetLampAnchors) {
    const pl = new THREE.PointLight("#ffbd73", 0, 28, 1.55);
    pl.position.set(lx, ly, lz);
    pl.visible = false;
    group.add(pl);
    streetLights.push(pl);
  }

  // Locate scene's HemisphereLight once for clean non-invasive night tint neutralization
  const hemiLight = scene.children.find((o) => o instanceof THREE.HemisphereLight) as THREE.HemisphereLight | undefined;

  // Neutral refined coastal twilight colors (eliminates Round 3's saturated cobalt-blue night wash!)
  const warmNightSky = new THREE.Color("#2a3546");
  const warmNightGround = new THREE.Color("#3a2f26");
  const refinedMoonColor = new THREE.Color("#c4cedc");
  const refinedNightFog = new THREE.Color("#161f2c");
  const refinedNightInscatter = new THREE.Color("#3e4d63");

  // Round 4 AUTH-LIGHT-001 cure: eliminate diagonal CSM shadow-acne striping on Qilou/Sanya plaster walls!
  for (const l of atmo.csm.lights) {
    l.shadow.bias = -0.00045;
    l.shadow.normalBias = 0.058;
  }

  let qualityTier: QualityTier = "balanced";
  const tierListeners: Array<(tier: QualityTier) => void> = [];

  function applyQualityTier(tier: QualityTier): void {
    qualityTier = tier;
    const maxDpr = tier === "cinematic" ? 2.0 : tier === "balanced" ? 1.5 : 1.0;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, maxDpr));

    // Round 4 AUTH-PERF-002 cure: genuine GPU/DrawCall scaling across all 3 tiers!
    renderer.shadowMap.enabled = tier !== "performance";
    for (let i = 0; i < atmo.csm.lights.length; i++) {
      atmo.csm.lights[i].castShadow =
        tier === "cinematic" ? true : tier === "balanced" ? i < 2 : false;
    }
    for (const cb of tierListeners) cb(tier);
  }

  applyQualityTier("balanced");

  return {
    group,
    multiRoomWindowTex,
    get qualityTier() {
      return qualityTier;
    },
    setQualityTier: applyQualityTier,
    onTierChange(cb: (tier: QualityTier) => void) {
      tierListeners.push(cb);
      cb(qualityTier);
    },
    getBudgetOverrides() {
      return qualityTier === "cinematic"
        ? { maxS0Npcs: 24, activeStreetLights: 6 }
        : qualityTier === "balanced"
          ? { maxS0Npcs: 16, activeStreetLights: 5 }
          : { maxS0Npcs: 8, activeStreetLights: 2 };
    },
    applyNightAndSubstanceBalance(nightFactor: number, _weather: string) {
      // 1. Neutralize Round 2's cobalt-blue night wash into warm-neutral tropical night atmosphere!
      if (nightFactor > 0.02) {
        if (hemiLight) {
          hemiLight.color.lerp(warmNightSky, nightFactor * 0.85);
          hemiLight.groundColor.lerp(warmNightGround, nightFactor * 0.85);
          hemiLight.intensity = THREE.MathUtils.lerp(hemiLight.intensity, 0.56, nightFactor * 0.85);
        }
        for (const l of atmo.csm.lights) {
          l.color.lerp(refinedMoonColor, nightFactor * 0.85);
          l.intensity = THREE.MathUtils.lerp(l.intensity, 0.54, nightFactor * 0.80);
        }
        mats.heightFogUniforms.uFogColor.value.lerp(refinedNightFog, nightFactor * 0.82);
        mats.heightFogUniforms.uSunInscatterColor.value.lerp(refinedNightInscatter, nightFactor * 0.78);
        scene.environmentIntensity = THREE.MathUtils.lerp(scene.environmentIntensity, 0.42, nightFactor * 0.75);
      }

      // 2. Drive real warm 2900K streetlamp PointLights cleanly at dusk/night!
      const maxLights = qualityTier === "performance" ? 3 : streetLights.length;
      const lampInt = nightFactor > 0.08 ? nightFactor * 9.5 : 0;
      for (let i = 0; i < streetLights.length; i++) {
        const active = lampInt > 0.15 && i < maxLights;
        streetLights[i].visible = active;
        streetLights[i].intensity = active ? lampInt : 0;
      }
    },
    dispose() {
      multiRoomWindowTex.dispose();
    },
  };
}
