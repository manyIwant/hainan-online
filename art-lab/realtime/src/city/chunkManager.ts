import * as THREE from "three";
import type { CityChunkData, CityManifest } from "./types";
import type { MasterMaterialLibrary } from "./materials";
import {
  buildCityBuildingChunk,
  createBuildingSharedMaterials,
  type BuildingChunkArtifacts,
  type PropTransform,
} from "./buildings";

export interface ChunkStatusSummary {
  totalChunks: number;
  loadedChunks: number;
  visibleChunks: number;
  lod0Active: number;
  lod1Active: number;
  totalBuildings: number;
  chunks: Array<{
    id: string;
    isCore: boolean;
    visible: boolean;
    lod: "LOD0" | "LOD1" | "CULLED";
    distanceM: number;
  }>;
}

export interface CityChunkManager {
  group: THREE.Group;
  shelterMeshes: THREE.Object3D[];
  acUnits: PropTransform[];
  solarHeaters: PropTransform[];
  waterTanks: PropTransform[];
  loadAll: () => Promise<void>;
  update: (camera: THREE.PerspectiveCamera) => void;
  getSummary: () => ChunkStatusSummary;
  dispose: () => void;
}

function pointToBoundsDist2D(x: number, z: number, bounds: [number, number, number, number]): number {
  const [minX, maxX, minZ, maxZ] = bounds;
  const dx = x < minX ? minX - x : x > maxX ? x - maxX : 0;
  const dz = z < minZ ? minZ - z : z > maxZ ? z - maxZ : 0;
  return Math.hypot(dx, dz);
}

export function createCityChunkManager(
  manifest: CityManifest,
  mats: MasterMaterialLibrary,
  csmSetup: (m: THREE.Material) => void
): CityChunkManager {
  const group = new THREE.Group();
  group.name = "R2_CityChunks";

  const sharedMats = createBuildingSharedMaterials(mats, csmSetup);
  const loadedChunks: BuildingChunkArtifacts[] = [];
  const activeLod = new Map<string, "LOD0" | "LOD1" | "CULLED">();
  const lastDist = new Map<string, number>();

  const shelterMeshes: THREE.Object3D[] = [];
  const acUnits: PropTransform[] = [];
  const solarHeaters: PropTransform[] = [];
  const waterTanks: PropTransform[] = [];
  let totalBuildings = 0;

  // Hysteresis thresholds to prevent LOD flickering when walking across chunk edges
  const CORE_TO_LOD1_DIST = 260.0;
  const CORE_TO_LOD0_DIST = 225.0;
  const OUTER_CULL_DIST = 1950.0;

  const frustum = new THREE.Frustum();
  const projScreenMatrix = new THREE.Matrix4();
  const tmpBox = new THREE.Box3();

  async function loadAll(): Promise<void> {
    const results = await Promise.all(
      manifest.chunks.map(async (entry) => {
        const resp = await fetch(`/art-lab/round2/data/${entry.file}`);
        if (!resp.ok) throw new Error(`Failed to fetch chunk ${entry.file}: ${resp.status}`);
        return (await resp.json()) as CityChunkData;
      })
    );

    for (const cdata of results) {
      totalBuildings += cdata.buildings.length;
      const art = buildCityBuildingChunk(cdata, mats, sharedMats);
      if (art.lod0Group) group.add(art.lod0Group);
      group.add(art.lod1Group);
      loadedChunks.push(art);
      activeLod.set(art.chunkId, art.isCore ? "LOD0" : "LOD1");
      lastDist.set(art.chunkId, 0);

      shelterMeshes.push(...art.shelterMeshes);
      acUnits.push(...art.acUnits);
      solarHeaters.push(...art.solarHeaters);
      waterTanks.push(...art.waterTanks);
    }
  }

  function update(camera: THREE.PerspectiveCamera): void {
    camera.updateMatrixWorld();
    projScreenMatrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    frustum.setFromProjectionMatrix(projScreenMatrix);

    const cx = camera.position.x;
    const cy = camera.position.y;
    const cz = camera.position.z;

    for (const ch of loadedChunks) {
      const dist2D = pointToBoundsDist2D(cx, cz, ch.boundsXz);
      const dist3D = Math.hypot(dist2D, Math.max(0, cy - 20.0) * 0.65);
      lastDist.set(ch.chunkId, Math.round(dist3D));

      const [minX, maxX, minZ, maxZ] = ch.boundsXz;
      tmpBox.min.set(minX - 8, -2, minZ - 8);
      tmpBox.max.set(maxX + 8, 95, maxZ + 8);
      const inFrustum = frustum.intersectsBox(tmpBox);

      if (ch.isCore && ch.lod0Group) {
        const prev = activeLod.get(ch.chunkId) || "LOD0";
        let next: "LOD0" | "LOD1" = prev === "LOD1" ? "LOD1" : "LOD0";
        if (prev === "LOD0" && dist3D > CORE_TO_LOD1_DIST) next = "LOD1";
        else if (prev !== "LOD0" && dist3D < CORE_TO_LOD0_DIST) next = "LOD0";

        if (!inFrustum && dist2D > 40) {
          ch.lod0Group.visible = false;
          ch.lod1Group.visible = false;
          activeLod.set(ch.chunkId, "CULLED");
        } else {
          ch.lod0Group.visible = next === "LOD0";
          ch.lod1Group.visible = next === "LOD1";
          activeLod.set(ch.chunkId, next);
        }
      } else {
        const visible = inFrustum && dist3D < OUTER_CULL_DIST;
        ch.lod1Group.visible = visible;
        activeLod.set(ch.chunkId, visible ? "LOD1" : "CULLED");
      }
    }
  }

  function getSummary(): ChunkStatusSummary {
    let lod0Active = 0;
    let lod1Active = 0;
    let visibleChunks = 0;
    const chunks = loadedChunks.map((ch) => {
      const lod = activeLod.get(ch.chunkId) || "CULLED";
      const visible = lod !== "CULLED";
      if (visible) visibleChunks++;
      if (lod === "LOD0") lod0Active++;
      if (lod === "LOD1") lod1Active++;
      return {
        id: ch.chunkId,
        isCore: ch.isCore,
        visible,
        lod,
        distanceM: lastDist.get(ch.chunkId) ?? 0,
      };
    });
    return {
      totalChunks: manifest.chunks.length,
      loadedChunks: loadedChunks.length,
      visibleChunks,
      lod0Active,
      lod1Active,
      totalBuildings,
      chunks,
    };
  }

  return {
    group,
    shelterMeshes,
    acUnits,
    solarHeaters,
    waterTanks,
    loadAll,
    update,
    getSummary,
    dispose() {
      for (const ch of loadedChunks) ch.dispose();
      sharedMats.dispose();
    },
  };
}
