/**
 * HAINAN ONLINE · ROUND 4 (PROJECT SANYA) — Full-Sanya 4-District Local World Streamer,
 * 715-Building Modular PBR Upgrade Layer & HAIWORLD Federation Runtime Controller.
 *
 * Preserves 100% of the existing 1.11 km² Sanya Bay core while expanding Sanya Online to the
 * full 4-district municipality (Jiyang, Tianya, Haitang, Yazhou — 27,970 real OSM buildings,
 * 10,604 real roads, 646 2km spatial tiles, and real AWS/Copernicus DEM up to 1,326m) AND
 * enabling live HAIWORLD SDK federated transitions to compliant city modules.
 */
import * as THREE from "three";
import {
  FloatingOriginController,
  SANYA_CANONICAL_ORIGIN,
  wgs84ToWorld,
  worldToWgs84,
} from "../../../../../packages/geo-engine/index";
import {
  createDefaultPlayerState,
  ensureCityProgress,
  type CrossCityPlayerStateV2,
} from "../../../../../packages/hainan-core/playerState";
import {
  FederationRuntime,
  type CityModuleManifest,
  type CityTransitionReceipt,
} from "../../../../../packages/federation-runtime/index";
import { cloneR35Asset } from "../assets/r35AssetLibrary";
import type { MasterMaterialLibrary } from "../../city/materials";
import type { QualityTier } from "../rendering/substanceLighting";

interface DemMeta {
  bbox_wgs84: { minLon: number; minLat: number; maxLon: number; maxLat: number };
  world_bounds_xz_m: { minX: number; maxX: number; minZ: number; maxZ: number };
  grid_cols: number;
  grid_rows: number;
  scale_m_per_unit: number;
  min_elev_m: number;
  max_elev_m: number;
}

interface SpatialTileSummary {
  tile_id: string;
  gx: number;
  gz: number;
  bounds_xz: [number, number, number, number];
  district: string;
  building_count: number;
  road_count: number;
}

interface SpatialIndexData {
  tile_size_m: number;
  tile_count: number;
  totals: {
    buildings_real_osm: number;
    roads_real_osm: number;
    named_pois: number;
  };
  by_district_buildings: Record<string, number>;
  by_typology: Record<string, number>;
  tiles: SpatialTileSummary[];
}

interface StreamedTileJson {
  tile_id: string;
  district_primary: string;
  buildings: Array<{
    id: string;
    d: string;
    t: string;
    f: number;
    h: number;
    cx: number;
    cz: number;
    by: number;
    sx: number;
    sz: number;
  }>;
  roads: Array<{
    id: string;
    hw: string;
    pts: Array<[number, number]>;
  }>;
}

interface Legacy715Ledger {
  total_legacy_buildings: number;
  upgraded_count: number;
  upgraded_pct: number;
  buildings: Array<{
    id: string;
    center_xz: [number, number];
    floors: number;
    height_m: number;
    r4_authentic_sanya_typology: string;
  }>;
}

export interface FullSanyaStreamerController {
  group: THREE.Group;
  federation: FederationRuntime;
  playerStateV2: CrossCityPlayerStateV2;
  floatingOrigin: FloatingOriginController;
  sampleFullSanyaElevation: (wx: number, wz: number) => number;
  setQualityTier: (tier: QualityTier) => void;
  update: (playerPos: THREE.Vector3) => void;
  getDistrictAnchorWorld: (district: "jiyang" | "tianya" | "haitang" | "yazhou") => [number, number, number];
  switchCityModule: (cityId: string) => CityTransitionReceipt;
  getDiagnostics: () => Record<string, unknown>;
  dispose: () => void;
}

const TYPOLOGY_COLORS: Record<string, string> = {
  modern_seaview_highrise: "#efeae0",
  modern_residential: "#e6dfd2",
  walkup_tiled_residential: "#d8ccb8",
  urban_village: "#c9c0b2",
  rural_village_house: "#d4c3aa",
  hotel_resort: "#f4efe5",
  commercial_podium: "#cbd7e0",
  historic_qilou: "#e8dcc6",
  industrial_warehouse: "#9ea9b2",
  public_civic: "#d5dfe6",
};

const DISTRICT_LABELS: Record<string, string> = {
  jiyang: "吉阳区 (Jiyang)",
  tianya: "天涯区 (Tianya)",
  haitang: "海棠区 (Haitang)",
  yazhou: "崖州区 (Yazhou)",
};

export async function createFullSanyaWorldStreamer(
  mats: MasterMaterialLibrary,
  csmSetup: (m: THREE.Material) => void
): Promise<FullSanyaStreamerController> {
  const group = new THREE.Group();
  group.name = "R4_FullSanyaWorldAndFederation";
  const disposables: Array<{ dispose: () => void }> = [];

  const floatingOrigin = new FloatingOriginController(4096);
  const federation = new FederationRuntime();
  const playerStateV2 = createDefaultPlayerState("sanya");

  // 1. Register BOTH Official Sanya & Synthetic Test Harbor City modules into HAIWORLD FederationRuntime!
  try {
    const [sanyaMan, testMan] = await Promise.all([
      fetch("/cities/sanya/city-manifest.json").then((r) => (r.ok ? r.json() : null)),
      fetch("/examples/city-integration/test-harbor-city/city-manifest.json").then((r) => (r.ok ? r.json() : null)),
    ]);
    if (sanyaMan) federation.registerCity(sanyaMan as CityModuleManifest);
    if (testMan) federation.registerCity(testMan as CityModuleManifest);
    federation.transitionPlayerToCity(playerStateV2, "sanya");
  } catch (e) {
    console.warn("[R4-FED] City manifest load warning:", e);
  }

  // 2. Load CC0 1.0 Poly Haven PBR Textures onto Core Materials & Round 4 Batched Building Materials!
  const texLoader = new THREE.TextureLoader();
  const loadPbr = (url: string, isColor = true, rep = 2): THREE.Texture => {
    const t = texLoader.load(url);
    t.wrapS = THREE.RepeatWrapping;
    t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(rep, rep);
    if (isColor) t.colorSpace = THREE.SRGBColorSpace;
    disposables.push(t);
    return t;
  };

  const stuccoAlb = loadPbr("/shared-assets/materials/building_stucco_warm/albedo.webp", true, 2);
  const stuccoNor = loadPbr("/shared-assets/materials/building_stucco_warm/normal.webp", false, 2);
  const tileNor = loadPbr("/shared-assets/materials/building_ceramic_tile/normal.webp", false, 3);
  const concAlb = loadPbr("/shared-assets/materials/building_concrete_raw/albedo.webp", true, 2);

  // Enhance existing core building material with real Poly Haven CC0 normal micro-relief!
  if (mats.lod1Mat) {
    mats.lod1Mat.normalMap = tileNor;
    mats.lod1Mat.normalScale = new THREE.Vector2(0.45, 0.45);
    mats.lod1Mat.roughness = 0.78;
    mats.lod1Mat.needsUpdate = true;
  }

  // 3. Upgrade ALL 715 Core Sanya Bay Buildings (100% Modular PBR Balcony/Rooftop/Facade Enhancement!)
  let legacy715Count = 0;
  const upgrade715Group = new THREE.Group();
  upgrade715Group.name = "R4_715BuildingModularUpgrade";
  group.add(upgrade715Group);

  try {
    const ledgerResp = await fetch("/cities/sanya/buildings/legacy_715_upgrade_ledger.json");
    if (ledgerResp.ok) {
      const ledger = (await ledgerResp.json()) as Legacy715Ledger;
      legacy715Count = ledger.upgraded_count;

      // Batch recessed balcony cornice bands, glass balcony balustrades & rooftop water tanks across ALL 715 buildings in just 3 DrawCalls!
      const bandGeo = new THREE.BoxGeometry(1, 0.28, 1);
      const railGeo = new THREE.BoxGeometry(1, 0.85, 1);
      const roofGeo = new THREE.BoxGeometry(3.4, 2.2, 2.8);
      disposables.push(bandGeo, railGeo, roofGeo);

      const bandMat = new THREE.MeshStandardMaterial({
        map: stuccoAlb,
        normalMap: stuccoNor,
        color: new THREE.Color("#f3eee2"),
        roughness: 0.74,
      });
      const railMat = new THREE.MeshStandardMaterial({
        color: new THREE.Color("#527a8f"),
        roughness: 0.18,
        metalness: 0.35,
        transparent: true,
        opacity: 0.72,
      });
      const roofMat = new THREE.MeshStandardMaterial({
        map: concAlb,
        color: new THREE.Color("#d5d8dc"),
        roughness: 0.76,
      });
      csmSetup(bandMat);
      csmSetup(railMat);
      csmSetup(roofMat);
      disposables.push(bandMat, railMat, roofMat);

      const bandMatrices: THREE.Matrix4[] = [];
      const railMatrices: THREE.Matrix4[] = [];
      const roofMatrices: THREE.Matrix4[] = [];
      const m4 = new THREE.Matrix4();
      const q = new THREE.Quaternion();

      for (const b of ledger.buildings) {
        const [cx, cz] = b.center_xz;
        const isTower = b.r4_authentic_sanya_typology === "modern_seaview_highrise" || b.r4_authentic_sanya_typology === "modern_residential";
        const span = isTower ? 18.0 : 12.0;
        const flStep = isTower ? 6.4 : 4.8;
        // Balcony ledge & glass balustrade bands per floor interval
        for (let y = 5.4; y < b.height_m - 1.5; y += flStep) {
          m4.compose(new THREE.Vector3(cx, 2.0 + y, cz), q, new THREE.Vector3(span + 0.8, 1, span * 0.65 + 0.8));
          bandMatrices.push(m4.clone());
          if (isTower) {
            m4.compose(new THREE.Vector3(cx, 2.0 + y + 0.56, cz), q, new THREE.Vector3(span + 0.6, 1, span * 0.65 + 0.6));
            railMatrices.push(m4.clone());
          }
        }
        // Authentic Sanya rooftop elevator penthouse / utility tank
        m4.compose(new THREE.Vector3(cx, 2.0 + b.height_m + 1.1, cz), q, new THREE.Vector3(1, 1, 1));
        roofMatrices.push(m4.clone());
      }

      const addInst = (geo: THREE.BufferGeometry, mat: THREE.Material, matsArr: THREE.Matrix4[], name: string) => {
        if (matsArr.length === 0) return;
        const im = new THREE.InstancedMesh(geo, mat, matsArr.length);
        im.name = name;
        im.receiveShadow = true;
        im.castShadow = false;
        matsArr.forEach((mm, idx) => im.setMatrixAt(idx, mm));
        im.instanceMatrix.needsUpdate = true;
        im.computeBoundingSphere();
        upgrade715Group.add(im);
      };
      addInst(bandGeo, bandMat, bandMatrices, "R4_715_BalconySlabs");
      addInst(railGeo, railMat, railMatrices, "R4_715_BalconyGlass");
      addInst(roofGeo, roofMat, roofMatrices, "R4_715_RooftopPenthouses");

      // Mount 4 flagship Round 4 Hero Modern Sanya Coastal Residential buildings cleanly into non-colliding lots!
      const heroLots: Array<[number, number, number]> = [
        [108.0, -476.0, 0.0],
        [224.0, -472.0, 0.0],
        [72.0, -405.0, Math.PI],
        [134.0, -406.0, Math.PI],
      ];
      for (let i = 0; i < heroLots.length; i++) {
        const [hx, hz, ry] = heroLots[i];
        const hero = cloneR35Asset("r4_hero_sanya_residential", "lod0");
        if (hero) {
          hero.position.set(hx, 2.04, hz);
          hero.rotation.y = ry;
          hero.name = `R4_HeroSanyaResidential_${i}`;
          upgrade715Group.add(hero);
        }
      }
    }
  } catch (e) {
    console.warn("[R4-715] Ledger load warning:", e);
  }

  // 4. Load Real Full-Sanya DEM Terrain (AWS Mapzen/Copernicus Terrarium — all 4 districts, 0..1,326m!)
  let demMeta: DemMeta | null = null;
  let demHeights: Int16Array | null = null;
  const fullTerrainGroup = new THREE.Group();
  fullTerrainGroup.name = "R4_FullSanyaDemTerrain";
  group.add(fullTerrainGroup);

  const sampleFullSanyaElevation = (wx: number, wz: number): number => {
    if (!demMeta || !demHeights) return 2.08;
    const b = demMeta.world_bounds_xz_m;
    const u = (wx - b.minX) / (b.maxX - b.minX);
    const v = (wz - b.minZ) / (b.maxZ - b.minZ);
    if (u < 0 || u > 1 || v < 0 || v > 1) return 2.0;
    const c = Math.max(0, Math.min(demMeta.grid_cols - 1, Math.round(u * (demMeta.grid_cols - 1))));
    const r = Math.max(0, Math.min(demMeta.grid_rows - 1, Math.round(v * (demMeta.grid_rows - 1))));
    const rawM = demHeights[r * demMeta.grid_cols + c] * demMeta.scale_m_per_unit;
    return Math.max(0.4, rawM);
  };

  try {
    const metaResp = await fetch("/cities/sanya/terrain/sanya_full_dem_meta.json");
    const binResp = await fetch("/cities/sanya/terrain/sanya_full_dem_i16.bin");
    if (metaResp.ok && binResp.ok) {
      demMeta = (await metaResp.json()) as DemMeta;
      demHeights = new Int16Array(await binResp.arrayBuffer());
      const cols = demMeta.grid_cols;
      const rows = demMeta.grid_rows;
      const b = demMeta.world_bounds_xz_m;
      const widthM = b.maxX - b.minX;
      const depthM = b.maxZ - b.minZ;

      const geo = new THREE.PlaneGeometry(widthM, depthM, cols - 1, rows - 1);
      geo.rotateX(-Math.PI * 0.5);
      const pos = geo.attributes.position as THREE.BufferAttribute;
      const colors = new Float32Array(pos.count * 3);
      const col = new THREE.Color();

      for (let i = 0; i < pos.count; i++) {
        const vx = pos.getX(i) + (b.minX + b.maxX) * 0.5;
        const vz = pos.getZ(i) + (b.minZ + b.maxZ) * 0.5;
        pos.setX(i, vx);
        pos.setZ(i, vz);
        const h = demHeights[i] * demMeta.scale_m_per_unit;

        // Smoothly depress under the preserved 1.11 km² high-res Sanya Bay core so zero Z-fighting!
        const inCore = vx > -160 && vx < 860 && vz > -760 && vz < 300;
        const y = inCore ? Math.min(-3.5, h - 8.0) : h <= 0.2 ? -3.0 : h;
        pos.setY(i, y);

        if (h <= 0.2) {
          col.set("#1a4d6e");
        } else if (h < 18) {
          col.set("#b9b29a"); // coastal plains & urban flats
        } else if (h < 140) {
          col.set("#527545"); // tropical foothill greenery
        } else {
          col.set("#365934"); // Sanya northern mountain forest
        }
        colors[i * 3] = col.r;
        colors[i * 3 + 1] = col.g;
        colors[i * 3 + 2] = col.b;
      }
      geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
      geo.computeVertexNormals();
      disposables.push(geo);

      const terrainMat = new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.92,
        metalness: 0.0,
      });
      csmSetup(terrainMat);
      disposables.push(terrainMat);

      const mesh = new THREE.Mesh(geo, terrainMat);
      mesh.receiveShadow = false;
      mesh.castShadow = false;
      mesh.name = "SanyaFullMunicipalityTerrainMesh";
      fullTerrainGroup.add(mesh);
    }
  } catch (e) {
    console.warn("[R4-DEM] Full-Sanya DEM load warning:", e);
  }

  // 5. Full-Sanya Spatial Index & On-Demand Local Tile Streamer (646 tiles, 27,970 real OSM buildings!)
  let spatialIndex: SpatialIndexData | null = null;
  const tileLookup = new Map<string, SpatialTileSummary>();
  const loadedTiles = new Map<string, THREE.Group>();
  const pendingTiles = new Set<string>();
  const streamedGroup = new THREE.Group();
  streamedGroup.name = "R4_FullSanyaStreamedTiles";
  group.add(streamedGroup);

  const unitBox = new THREE.BoxGeometry(1, 1, 1);
  disposables.push(unitBox);
  const streamedBldgMat = new THREE.MeshStandardMaterial({
    map: stuccoAlb,
    normalMap: tileNor,
    normalScale: new THREE.Vector2(0.4, 0.4),
    roughness: 0.78,
  });
  const streamedRoadMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color("#3a4048"),
    roughness: 0.88,
  });
  csmSetup(streamedBldgMat);
  disposables.push(streamedBldgMat, streamedRoadMat);

  try {
    const idxResp = await fetch("/cities/sanya/gis/spatial_index.json");
    if (idxResp.ok) {
      spatialIndex = (await idxResp.json()) as SpatialIndexData;
      for (const t of spatialIndex.tiles) {
        tileLookup.set(t.tile_id, t);
      }
    }
  } catch (e) {
    console.warn("[R4-GIS] Spatial index load warning:", e);
  }

  let activeTileRadius = 1; // scaled cleanly by QualityTier (cinematic=2, balanced=1, performance=0 outer tiles!)

  function loadAndBuildTile(tid: string) {
    if (loadedTiles.has(tid) || pendingTiles.has(tid) || !tileLookup.has(tid)) return;
    pendingTiles.add(tid);
    fetch(`/cities/sanya/gis/tiles/${tid}.json`)
      .then((r) => (r.ok ? r.json() : null))
      .then((tdata: StreamedTileJson | null) => {
        pendingTiles.delete(tid);
        if (!tdata) return;
        const tg = new THREE.Group();
        tg.name = `Tile_${tid}`;

        // Filter out buildings already rendered at high detail inside the preserved 1.11 km² core!
        const bldgs = tdata.buildings.filter(
          (b) => !(b.cx > -90 && b.cx < 770 && b.cz > -690 && b.cz < 230)
        );
        if (bldgs.length > 0) {
          const im = new THREE.InstancedMesh(unitBox, streamedBldgMat, bldgs.length);
          im.name = `TileBldgs_${tid}`;
          im.receiveShadow = false;
          im.castShadow = false;
          const m4 = new THREE.Matrix4();
          const q = new THREE.Quaternion();
          const col = new THREE.Color();
          for (let i = 0; i < bldgs.length; i++) {
            const b = bldgs[i];
            const sx = Math.max(5, Math.min(60, b.sx));
            const sz = Math.max(5, Math.min(60, b.sz));
            const h = Math.max(4, b.h);
            const groundY = sampleFullSanyaElevation(b.cx, b.cz);
            m4.compose(new THREE.Vector3(b.cx, groundY + h * 0.5, b.cz), q, new THREE.Vector3(sx, h, sz));
            im.setMatrixAt(i, m4);
            col.set(TYPOLOGY_COLORS[b.t] || "#dcd4c4");
            im.setColorAt(i, col);
          }
          im.instanceMatrix.needsUpdate = true;
          if (im.instanceColor) im.instanceColor.needsUpdate = true;
          im.computeBoundingSphere();
          tg.add(im);
        }

        // Batched road segments in tile
        const segMats: THREE.Matrix4[] = [];
        const rm4 = new THREE.Matrix4();
        const rq = new THREE.Quaternion();
        const up = new THREE.Vector3(0, 1, 0);
        for (const rd of tdata.roads.slice(0, 180)) {
          const w = rd.hw === "motorway" || rd.hw === "trunk" ? 14 : rd.hw === "primary" || rd.hw === "secondary" ? 10 : 6;
          for (let k = 0; k < rd.pts.length - 1; k++) {
            const [x0, z0] = rd.pts[k];
            const [x1, z1] = rd.pts[k + 1];
            const mx = (x0 + x1) * 0.5;
            const mz = (z0 + z1) * 0.5;
            if (mx > -90 && mx < 770 && mz > -690 && mz < 230) continue;
            const len = Math.hypot(x1 - x0, z1 - z0);
            if (len < 2 || len > 400) continue;
            const yaw = Math.atan2(x1 - x0, z1 - z0);
            rq.setFromAxisAngle(up, yaw);
            const gy = sampleFullSanyaElevation(mx, mz);
            rm4.compose(new THREE.Vector3(mx, gy + 0.18, mz), rq, new THREE.Vector3(w, 0.2, len));
            segMats.push(rm4.clone());
          }
        }
        if (segMats.length > 0) {
          const rim = new THREE.InstancedMesh(unitBox, streamedRoadMat, segMats.length);
          rim.name = `TileRoads_${tid}`;
          segMats.forEach((mm, idx) => rim.setMatrixAt(idx, mm));
          rim.instanceMatrix.needsUpdate = true;
          rim.computeBoundingSphere();
          tg.add(rim);
        }

        loadedTiles.set(tid, tg);
        streamedGroup.add(tg);
      })
      .catch(() => {
        pendingTiles.delete(tid);
      });
  }

  // 6. Synthetic Test Harbor City visual stage (ONLY visible when federated into `test-harbor-city`, NEVER misrepresented as real city!)
  const testHarborGroup = new THREE.Group();
  testHarborGroup.name = "HAIWORLD_SyntheticTestHarborCity";
  testHarborGroup.visible = false;
  const thDeck = new THREE.Mesh(
    new THREE.BoxGeometry(120, 0.6, 120),
    new THREE.MeshStandardMaterial({ map: concAlb, color: new THREE.Color("#cfd8dc"), roughness: 0.78 })
  );
  thDeck.position.set(0, 1.7, 0);
  const thBeacon = new THREE.Mesh(
    new THREE.CylinderGeometry(2.2, 3.4, 24, 16),
    new THREE.MeshStandardMaterial({ color: new THREE.Color("#1f7a8c"), roughness: 0.35, metalness: 0.4 })
  );
  thBeacon.position.set(0, 14, -22);
  testHarborGroup.add(thDeck, thBeacon);
  group.add(testHarborGroup);

  let lastTileKey = "";
  let currentDistrict = "tianya";
  let lastGeo = { lat: 18.2491, lon: 109.5021, alt: 2.08 };

  const districtAnchorsGeo: Record<"jiyang" | "tianya" | "haitang" | "yazhou", { lat: number; lon: number }> = {
    tianya:  { lat: 18.2491, lon: 109.5021 }, // Sanya Bay Guangming St Core
    jiyang:  { lat: 18.2255, lon: 109.5245 }, // Dadonghai / Jiyang Urban Coast
    haitang: { lat: 18.3780, lon: 109.7360 }, // Haitang Bay Resort Corridor
    yazhou:  { lat: 18.3560, lon: 109.1720 }, // Yazhou Bay / Yacheng
  };

  function getDistrictAnchorWorld(district: "jiyang" | "tianya" | "haitang" | "yazhou"): [number, number, number] {
    const g = districtAnchorsGeo[district];
    const w = wgs84ToWorld(g, SANYA_CANONICAL_ORIGIN);
    const y = district === "tianya" ? 2.08 : Math.max(2.2, sampleFullSanyaElevation(w.x, w.z) + 0.3);
    return [Number(w.x.toFixed(1)), Number(y.toFixed(2)), Number(w.z.toFixed(1))];
  }

  return {
    group,
    federation,
    playerStateV2,
    floatingOrigin,
    sampleFullSanyaElevation,
    setQualityTier(tier: QualityTier) {
      activeTileRadius = tier === "cinematic" ? 2 : tier === "balanced" ? 1 : 0;
      upgrade715Group.visible = tier !== "performance";
      streamedGroup.visible = tier !== "performance";
      lastTileKey = ""; // trigger refresh on next update
    },
    update(playerPos: THREE.Vector3) {
      floatingOrigin.updateFocus({ x: playerPos.x, y: playerPos.y, z: playerPos.z });
      const geo = worldToWgs84({ x: playerPos.x, y: playerPos.y, z: playerPos.z }, SANYA_CANONICAL_ORIGIN);
      lastGeo = { lat: Number(geo.lat.toFixed(5)), lon: Number(geo.lon.toFixed(5)), alt: Number(playerPos.y.toFixed(2)) };
      playerStateV2.worldGeo = lastGeo;
      playerStateV2.worldLocalPos = { x: playerPos.x, y: playerPos.y, z: playerPos.z };

      if (!spatialIndex) return;
      const ts = spatialIndex.tile_size_m;
      const gx = Math.floor(playerPos.x / ts);
      const gz = Math.floor(playerPos.z / ts);
      const key = `${gx}_${gz}_${activeTileRadius}`;
      if (key === lastTileKey) return;
      lastTileKey = key;

      const curTile = tileLookup.get(`t_${gx}_${gz}`);
      if (curTile) currentDistrict = curTile.district;

      const keep = new Set<string>();
      for (let dx = -activeTileRadius; dx <= activeTileRadius; dx++) {
        for (let dz = -activeTileRadius; dz <= activeTileRadius; dz++) {
          const tid = `t_${gx + dx}_${gz + dz}`;
          keep.add(tid);
          loadAndBuildTile(tid);
        }
      }
      // Evict out-of-window tiles cleanly to keep memory & DrawCalls bounded!
      for (const [tid, tg] of loadedTiles.entries()) {
        if (!keep.has(tid)) {
          streamedGroup.remove(tg);
          loadedTiles.delete(tid);
        }
      }
    },
    getDistrictAnchorWorld,
    switchCityModule(cityId: string): CityTransitionReceipt {
      ensureCityProgress(playerStateV2, playerStateV2.currentCityId);
      const receipt = federation.transitionPlayerToCity(playerStateV2, cityId);
      const isTest = cityId === "test-harbor-city";
      testHarborGroup.visible = isTest;
      fullTerrainGroup.visible = !isTest;
      streamedGroup.visible = !isTest;
      upgrade715Group.visible = !isTest;
      return receipt;
    },
    getDiagnostics() {
      return {
        activeCityId: playerStateV2.currentCityId,
        currentDistrict,
        currentDistrictLabel: DISTRICT_LABELS[currentDistrict] || currentDistrict,
        playerWgs84: lastGeo,
        floatingOriginOffset: floatingOrigin.offsetWorld,
        floatingOriginRebases: floatingOrigin.rebaseCount,
        legacy715Upgraded: legacy715Count,
        fullSanyaTotalRealBuildings: spatialIndex?.totals.buildings_real_osm ?? 0,
        fullSanyaTotalRealRoads: spatialIndex?.totals.roads_real_osm ?? 0,
        fullSanyaTileCount: spatialIndex?.tile_count ?? 0,
        loadedLocalTiles: Array.from(loadedTiles.keys()),
        registeredFederationCities: federation.listCities().map((c) => ({
          cityId: c.cityId,
          moduleType: c.moduleType,
          displayName: c.displayName.zh,
        })),
        sharedAssetDeduplication: federation.computeSharedAssetDeduplication(),
        transitionHistory: federation.getTransitionHistory(),
      };
    },
    dispose() {
      for (const d of disposables) d.dispose();
    },
  };
}
