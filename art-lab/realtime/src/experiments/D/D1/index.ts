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

function loadTiledTex(url: string, repX: number, repY: number, isColor = true): THREE.Texture {
  const loader = new THREE.TextureLoader();
  const tex = loader.load(url);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repX, repY);
  tex.anisotropy = 4;
  if (isColor) tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export async function mount(ctx: LabContext): Promise<ExperimentHandle> {
  const { scene, renderer } = ctx;
  const sdata = await loadSceneData();

  const [towersGrp, bridgeGrp, envGrp] = await Promise.all([
    loadMeshoptGlb("/art-lab/experiments/D/assets/phoenix_towers_d1.glb"),
    loadMeshoptGlb("/art-lab/experiments/D/assets/phoenix_bridge.glb"),
    loadMeshoptGlb("/art-lab/experiments/D/assets/phoenix_island_env.glb"),
  ]);

  // Apply CC0 Poly Haven surface detail textures on Phoenix Island ground/seawall/road/rock
  const cc0Textures: THREE.Texture[] = [];
  const asphaltTex = loadTiledTex("/assets/textures/asphalt_road/albedo.jpg", 18, 18);
  const concreteTex = loadTiledTex("/assets/textures/weathered_concrete/albedo.jpg", 12, 12);
  const grassTex = loadTiledTex("/assets/textures/tropical_grass/albedo.jpg", 16, 16);
  const rockTex = loadTiledTex("/assets/textures/coastal_rock/albedo.jpg", 14, 14);
  const plasterTex = loadTiledTex("/assets/textures/tropical_plaster/albedo.jpg", 10, 10);
  cc0Textures.push(asphaltTex, concreteTex, grassTex, rockTex, plasterTex);

  envGrp.traverse((obj) => {
    if (!(obj as THREE.Mesh).isMesh) return;
    const mesh = obj as THREE.Mesh;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const m of mats) {
      if (!(m instanceof THREE.MeshStandardMaterial)) continue;
      if (m.name.includes("Asphalt")) {
        m.map = asphaltTex;
        m.roughness = 0.86;
      } else if (m.name.includes("Seawall") || m.name.includes("ConcreteApron")) {
        m.map = concreteTex;
        m.roughness = 0.80;
      } else if (m.name.includes("TropicalGrass")) {
        m.map = grassTex;
        m.roughness = 0.90;
      } else if (m.name.includes("CoastalRock")) {
        m.map = rockTex;
        m.roughness = 0.92;
      } else if (m.name.includes("PlazaTravertine") || m.name.includes("LowrisePlaster")) {
        m.map = plasterTex;
        m.roughness = 0.72;
      }
      m.needsUpdate = true;
    }
  });

  scene.add(towersGrp, bridgeGrp, envGrp);

  const water = createSanyaWater(scene);
  const hills = createDemHills(scene, sdata.dem_hills);
  const skyline = createSkylineFull3D(scene, sdata.skyline_buildings, false);

  // D1 Architectural Feature: Per-Landmark Reflection CubeMap (1 CubeCamera per Phoenix Tower!)
  interface TowerProbe {
    root: THREE.Object3D;
    pos: THREE.Vector3;
    rt: THREE.WebGLCubeRenderTarget;
    cam: THREE.CubeCamera;
    glassMats: THREE.MeshStandardMaterial[];
  }
  const probes: TowerProbe[] = [];

  for (const tspec of sdata.towers) {
    const towerNode = towersGrp.getObjectByName(`HeroTower_${tspec.name}`);
    if (!towerNode) continue;

    const rt = new THREE.WebGLCubeRenderTarget(128, {
      generateMipmaps: true,
      minFilter: THREE.LinearMipmapLinearFilter,
      type: THREE.HalfFloatType,
    });
    const cam = new THREE.CubeCamera(4.0, 3500.0, rt);
    const probePos = new THREE.Vector3(tspec.center_gltf[0], 54.0, tspec.center_gltf[2]);
    cam.position.copy(probePos);

    const glassMats: THREE.MeshStandardMaterial[] = [];
    towerNode.traverse((child) => {
      if (!(child as THREE.Mesh).isMesh) return;
      const mesh = child as THREE.Mesh;
      const matList = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      const nextMats = matList.map((m) => {
        if (m instanceof THREE.MeshStandardMaterial && m.name.includes("PhoenixGlass")) {
          const cloned = m.clone();
          cloned.color.setRGB(0.05, 0.13, 0.19);
          cloned.roughness = 0.06;
          cloned.metalness = 0.28;
          cloned.envMap = rt.texture;
          cloned.envMapIntensity = 1.75;
          cloned.needsUpdate = true;
          glassMats.push(cloned);
          return cloned;
        }
        return m;
      });
      mesh.material = Array.isArray(mesh.material) ? nextMats : nextMats[0];
    });

    probes.push({ root: towerNode, pos: probePos, rt, cam, glassMats });
  }

  function bakePerTowerCubeMaps() {
    for (const p of probes) {
      p.root.visible = false;
      p.cam.update(renderer, scene);
      p.root.visible = true;
    }
  }

  let lightRig: DLightRig | null = null;
  const applyLight = (light: LightPresetName) => {
    lightRig = applyExperimentDLight(scene, renderer, light);
    water.syncLight(lightRig.mode, lightRig.sunDirection, lightRig.fogColor, false);
    skyline.syncLight(lightRig.mode);
    // Re-capture each landmark's local reflection cubemap under the active light!
    bakePerTowerCubeMaps();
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
      skyline.dispose();
      for (const p of probes) {
        p.rt.dispose();
        for (const gm of p.glassMats) gm.dispose();
      }
      for (const t of cc0Textures) t.dispose();
      scene.remove(towersGrp, bridgeGrp, envGrp);
    },
  };
}

export default mount;
