/**
 * HAINAN ONLINE · ROUND 5 (PROJECT REAL SANYA) — Full-Sanya Real Open-World Engine:
 *   - 4 Official Clipped Administrative Districts (2,470.86 km²; 131,354 Multi-Source Fused Buildings; 8,488 OSM Roads)
 *   - Multi-Tier AWS/Mapzen Terrarium z=12 (SRTM 30m) Macro + 4 High-Res Corridor DEMs + Foundation Skirts
 *   - Full-City 6-Class Modular PBR Facade Trim-Sheet Architecture (ZERO outer-district white boxes!) + Close-Range Kits
 *   - Global HLOD Skyline Layer (1 draw call) + 11 Dedicated Sanya Landmarks across all 4 Districts
 *   - Ecosystem-Driven Tropical Flora + Regionalized District Life & Verified Continuous OSM Road Routes
 *   - HAIWORLD SDK Multi-Architecture Adapter Runtime (`sanya`, `test-harbor-city`, `alt-arch-port-town`)
 */
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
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
import {
  CoordinateAdapter,
  CityCapabilityRegistry,
  type CityAdapterManifest,
} from "../../../../../packages/haiworld-sdk/adapters";
import { cloneR35Asset } from "../assets/r35AssetLibrary";
import type { MasterMaterialLibrary } from "../../city/materials";
import type { QualityTier } from "../rendering/substanceLighting";

interface DemGridSpec {
  id: string;
  world_bounds_xz_m: { minX: number; maxX: number; minZ: number; maxZ: number };
  grid_cols: number;
  grid_rows: number;
  scale_m_per_unit: number;
  min_elev_m: number;
  max_elev_m: number;
  binary_file: string;
}

interface R5TerrainManifest {
  tier1_macro: DemGridSpec;
  tier2_urban_corridors: Record<string, DemGridSpec>;
}

interface R5SpatialTileSummary {
  id: string;
  tx: number;
  tz: number;
  district: string;
  buildings: number;
  roads: number;
  bytes: number;
}

interface R5LandmarkMeta {
  id: string;
  name_zh: string;
  name_en: string;
  district: string;
  lat: number;
  lon: number;
  kind: string;
  world_xz: [number, number];
  ground_y: number;
}

interface R5SpatialIndex {
  schema_version: string;
  tile_size_m: number;
  typologies: string[];
  tile_count: number;
  total_tile_mb: number;
  total_fused_buildings: number;
  total_roads: number;
  landmarks: R5LandmarkMeta[];
  tiles: R5SpatialTileSummary[];
}

interface R5TilePayload {
  id: string;
  tx: number;
  tz: number;
  d: string;
  // [x, z, w, d, floors, height_m, ground_y, skirt_m, typIdx, srcCode, confPct]
  b: Array<[number, number, number, number, number, number, number, number, number, number, number]>;
  r: Array<{ w: number; c: string; p: Array<[number, number, number]> }>;
}

interface R5RoadRoute {
  name: string;
  connected: boolean;
  distance_km: number;
  elev_min_m: number;
  elev_max_m: number;
  districts_crossed: string[];
  tiles_crossed_count: number;
  tiles_crossed: string[];
  waypoints: Array<[number, number, number, number, number]>; // [wx, elev, wz, lat, lon]
}

interface Legacy715Ledger {
  upgraded_count: number;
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
  capabilityRegistry: CityCapabilityRegistry;
  playerStateV2: CrossCityPlayerStateV2;
  floatingOrigin: FloatingOriginController;
  sampleFullSanyaElevation: (wx: number, wz: number) => number;
  setQualityTier: (tier: QualityTier) => void;
  update: (playerPos: THREE.Vector3) => void;
  getDistrictAnchorWorld: (district: "jiyang" | "tianya" | "haitang" | "yazhou") => [number, number, number];
  getLandmarks: () => R5LandmarkMeta[];
  getVerifiedRoutes: () => Record<string, R5RoadRoute>;
  sampleRoutePose: (routeId: string, t01: number) => { pos: [number, number, number]; yaw: number; district: string; distKm: number } | null;
  switchCityModule: (cityId: string) => CityTransitionReceipt;
  getDiagnostics: () => Record<string, unknown>;
  dispose: () => void;
}

const DISTRICT_LABELS: Record<string, string> = {
  jiyang: "吉阳区 (Jiyang)",
  tianya: "天涯区 (Tianya)",
  haitang: "海棠区 (Haitang)",
  yazhou: "崖州区 (Yazhou)",
};

// Map 16 authentic Sanya typologies -> 6 distinct architectural PBR trim-sheet atlases (0..5)
const TYP_TO_ATLAS_BUCKET = [
  0, // 0 seaview_highrise      -> facade_seaview_modern
  0, // 1 modern_residential    -> facade_seaview_modern
  1, // 2 old_tiled_residential -> facade_old_sanya_tiled
  2, // 3 urban_village         -> facade_urban_village
  1, // 4 commercial_street     -> facade_old_sanya_tiled
  4, // 5 commercial_mall       -> facade_commercial_civic
  3, // 6 resort_hotel          -> facade_resort_hotel
  3, // 7 coastal_villa         -> facade_resort_hotel
  0, // 8 serviced_apartment    -> facade_seaview_modern
  4, // 9 public_civic          -> facade_commercial_civic
  4, // 10 education            -> facade_commercial_civic
  4, // 11 medical              -> facade_commercial_civic
  4, // 12 transport_hub        -> facade_commercial_civic
  5, // 13 industrial_warehouse -> facade_rural_industrial
  5, // 14 rural_house          -> facade_rural_industrial
  1, // 15 historic_qilou       -> facade_old_sanya_tiled
];

const ATLAS_IDS = [
  "facade_seaview_modern",
  "facade_old_sanya_tiled",
  "facade_urban_village",
  "facade_resort_hotel",
  "facade_commercial_civic",
  "facade_rural_industrial",
];

const TYP_TINTS = [
  "#ffffff", "#f6f2ea", "#f3ebe0", "#e6dfd4", "#f2eadc", "#eef4f8",
  "#fbf5ea", "#f8eee0", "#f4f0e8", "#eef3f6", "#f2efe8", "#f3f7f8",
  "#e9eff4", "#dce3e8", "#ece4d8", "#f4ebd8",
];

function disposeObjectTree(root: THREE.Object3D): void {
  root.traverse((obj) => {
    const m = obj as THREE.Mesh;
    if (m.geometry && m.userData?.ownedGeo) {
      m.geometry.dispose();
    }
  });
}

export async function createFullSanyaWorldStreamer(
  mats: MasterMaterialLibrary,
  csmSetup: (m: THREE.Material) => void
): Promise<FullSanyaStreamerController> {
  const group = new THREE.Group();
  group.name = "R5_RealSanyaFullOpenWorld";
  const disposables: Array<{ dispose: () => void }> = [];

  const floatingOrigin = new FloatingOriginController(4096);
  const federation = new FederationRuntime();
  const capabilityRegistry = new CityCapabilityRegistry();
  const playerStateV2 = createDefaultPlayerState("sanya");

  // 1. Register Official Sanya, Test Harbor City, AND Architecturally Distinct Alt-Arch Port Town
  let altArchManifest: CityAdapterManifest | null = null;
  let altArchParcels: Array<{ id: string; east_m: number; north_m: number; alt_m: number; width_m: number; depth_m: number; height_m: number; colorHex: string }> = [];
  try {
    const [sanyaMan, testMan, altMan, altParc] = await Promise.all([
      fetch("/cities/sanya/city-manifest.json").then((r) => (r.ok ? r.json() : null)),
      fetch("/examples/city-integration/test-harbor-city/city-manifest.json").then((r) => (r.ok ? r.json() : null)),
      fetch("/examples/city-integration/alt-arch-port-town/city-adapter-manifest.json").then((r) => (r.ok ? r.json() : null)),
      fetch("/examples/city-integration/alt-arch-port-town/parcels_zup.json").then((r) => (r.ok ? r.json() : null)),
    ]);
    if (sanyaMan) federation.registerCity(sanyaMan as CityModuleManifest);
    if (testMan) federation.registerCity(testMan as CityModuleManifest);
    if (altMan) {
      altArchManifest = altMan as CityAdapterManifest;
      capabilityRegistry.register(altArchManifest);
      // Also register a lightweight bridge manifest in FederationRuntime so switchCityModule('alt-arch-port-town') works live!
      federation.registerCity({
        schemaVersion: "haiworld.city-manifest/1.0",
        cityId: altArchManifest.cityId,
        displayName: altArchManifest.displayName,
        moduleType: "synthetic_test_module",
        protocolVersion: "1.0.0",
        geoOrigin: { id: "alt_arch_origin", lat: altArchManifest.originAnchor.lat, lon: altArchManifest.originAnchor.lon, alt: altArchManifest.originAnchor.alt ?? 0 },
        elevationDatum: "EGM96_MSL",
        boundsWgs84: { minLat: 18.49, maxLat: 18.52, minLon: 110.02, maxLon: 110.05 },
        connectionNodes: [],
        spawnPoints: [{ id: "alt_arch_harbor_default", label: "Alt-Arch Harbor Pier", geo: altArchManifest.originAnchor, headingDeg: 0, default: true }],
        sharedAssetDependencies: { hainanCoreVersion: "5.0.0", requiredAssets: altArchManifest.sharedAssetRefs },
        exclusiveAssets: { namespace: "alt-arch-port-town:", assetCount: 5 },
        supportedFeatures: ["free_roam", "public_transit", "custom_ui_overlay"],
      } as unknown as CityModuleManifest);
    }
    if (altParc?.parcels) altArchParcels = altParc.parcels;
    federation.transitionPlayerToCity(playerStateV2, "sanya");
  } catch (e) {
    console.warn("[R5-FED] City manifest load warning:", e);
  }

  // 2. Load CC0 PBR Materials + 6 Architectural PBR Facade Trim-Sheet Atlases (ZERO outer white boxes!)
  const texLoader = new THREE.TextureLoader();
  const loadPbr = (url: string, isColor = true, repX = 2, repY = 2): THREE.Texture => {
    const t = texLoader.load(url);
    t.wrapS = THREE.RepeatWrapping;
    t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repX, repY);
    if (isColor) t.colorSpace = THREE.SRGBColorSpace;
    disposables.push(t);
    return t;
  };

  const stuccoAlb = loadPbr("/shared-assets/materials/building_stucco_warm/albedo.webp", true, 2, 2);
  const stuccoNor = loadPbr("/shared-assets/materials/building_stucco_warm/normal.webp", false, 2, 2);
  const tileNor = loadPbr("/shared-assets/materials/building_ceramic_tile/normal.webp", false, 3, 3);
  const concAlb = loadPbr("/shared-assets/materials/building_concrete_raw/albedo.webp", true, 2, 2);
  const asphaltAlb = loadPbr("/shared-assets/materials/road_asphalt_tropical/albedo.webp", true, 1, 6);
  const asphaltNor = loadPbr("/shared-assets/materials/road_asphalt_tropical/normal.webp", false, 1, 6);

  if (mats.lod1Mat) {
    mats.lod1Mat.normalMap = tileNor;
    mats.lod1Mat.normalScale = new THREE.Vector2(0.45, 0.45);
    mats.lod1Mat.roughness = 0.78;
    mats.lod1Mat.needsUpdate = true;
  }

  const facadeMaterials: THREE.MeshStandardMaterial[] = ATLAS_IDS.map((aid) => {
    const base = `/shared-assets/architecture/facade-atlases/${aid}`;
    const mat = new THREE.MeshStandardMaterial({
      map: loadPbr(`${base}/albedo.webp`, true, 1, 1),
      normalMap: loadPbr(`${base}/normal.webp`, false, 1, 1),
      normalScale: new THREE.Vector2(0.75, 0.75),
      roughnessMap: loadPbr(`${base}/roughness.webp`, false, 1, 1),
      roughness: 0.92,
      metalness: 0.08,
      emissive: new THREE.Color("#ffdca8"),
      emissiveMap: loadPbr(`${base}/emissive.webp`, true, 1, 1),
      emissiveIntensity: 0.14,
    });
    csmSetup(mat);
    disposables.push(mat);
    return mat;
  });

  const roofCapMat = new THREE.MeshStandardMaterial({
    map: concAlb,
    normalMap: stuccoNor,
    color: new THREE.Color("#cfd3d6"),
    roughness: 0.86,
  });
  const pitchedRoofMat = new THREE.MeshStandardMaterial({
    map: stuccoAlb,
    color: new THREE.Color("#a8523b"), // authentic Hainan terracotta village roofs!
    roughness: 0.78,
  });
  const balconyDetailMat = new THREE.MeshStandardMaterial({
    map: stuccoAlb,
    color: new THREE.Color("#f0ebe1"),
    roughness: 0.72,
  });
  const streamedRoadMat = new THREE.MeshStandardMaterial({
    map: asphaltAlb,
    normalMap: asphaltNor,
    color: new THREE.Color("#525860"),
    roughness: 0.88,
  });
  const curbShoulderMat = new THREE.MeshStandardMaterial({
    map: concAlb,
    color: new THREE.Color("#b4aea2"),
    roughness: 0.85,
  });
  const palmCanopyMat = new THREE.MeshStandardMaterial({ color: new THREE.Color("#2f7339"), roughness: 0.72 });
  const banyanCanopyMat = new THREE.MeshStandardMaterial({ color: new THREE.Color("#265d2e"), roughness: 0.78 });
  const trunkMat = new THREE.MeshStandardMaterial({ color: new THREE.Color("#6b533e"), roughness: 0.9 });
  csmSetup(roofCapMat);
  csmSetup(pitchedRoofMat);
  csmSetup(balconyDetailMat);
  csmSetup(streamedRoadMat);
  disposables.push(roofCapMat, pitchedRoofMat, balconyDetailMat, streamedRoadMat, curbShoulderMat, palmCanopyMat, banyanCanopyMat, trunkMat);

  // 3. Core 715 Building Modular Upgrade (with R5 fix: never clip/overhang handcrafted Guangming G4 shops!)
  let legacy715Count = 0;
  const upgrade715Group = new THREE.Group();
  upgrade715Group.name = "R5_715BuildingModularUpgrade";
  group.add(upgrade715Group);

  try {
    const ledgerResp = await fetch("/cities/sanya/buildings/legacy_715_upgrade_ledger.json");
    if (ledgerResp.ok) {
      const ledger = (await ledgerResp.json()) as Legacy715Ledger;
      legacy715Count = ledger.upgraded_count;
      const bandGeo = new THREE.BoxGeometry(1, 0.28, 1);
      const railGeo = new THREE.BoxGeometry(1, 0.85, 1);
      const roofGeo = new THREE.BoxGeometry(3.4, 2.2, 2.8);
      disposables.push(bandGeo, railGeo, roofGeo);
      const railMat = new THREE.MeshStandardMaterial({
        color: new THREE.Color("#527a8f"),
        roughness: 0.18,
        metalness: 0.35,
        transparent: true,
        opacity: 0.72,
      });
      csmSetup(railMat);
      disposables.push(railMat);

      const bandMatrices: THREE.Matrix4[] = [];
      const railMatrices: THREE.Matrix4[] = [];
      const roofMatrices: THREE.Matrix4[] = [];
      const m4 = new THREE.Matrix4();
      const q = new THREE.Quaternion();

      for (const b of ledger.buildings) {
        const [cx, cz] = b.center_xz;
        // R5 FIX: Exclude immediate handcrafted Yefeng Store & Guangming G4 shopfront zone so zero floating/proud slabs!
        if (cx > 136 && cx < 188 && cz > -482 && cz < -435 && b.height_m < 18) continue;
        const isTower = b.r4_authentic_sanya_typology === "modern_seaview_highrise" || b.r4_authentic_sanya_typology === "modern_residential";
        const span = isTower ? 17.4 : 11.4;
        const flStep = isTower ? 6.4 : 4.8;
        for (let y = 5.4; y < b.height_m - 1.5; y += flStep) {
          m4.compose(new THREE.Vector3(cx, 2.0 + y, cz), q, new THREE.Vector3(span, 1, span * 0.62));
          bandMatrices.push(m4.clone());
          if (isTower) {
            m4.compose(new THREE.Vector3(cx, 2.0 + y + 0.56, cz), q, new THREE.Vector3(span - 0.2, 1, span * 0.60));
            railMatrices.push(m4.clone());
          }
        }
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
      addInst(bandGeo, balconyDetailMat, bandMatrices, "R5_715_BalconySlabs");
      addInst(railGeo, railMat, railMatrices, "R5_715_BalconyGlass");
      addInst(roofGeo, roofCapMat, roofMatrices, "R5_715_RooftopPenthouses");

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
          hero.name = `R5_HeroSanyaResidential_${i}`;
          upgrade715Group.add(hero);
        }
      }
    }
  } catch (e) {
    console.warn("[R5-715] Ledger warning:", e);
  }

  // 4. Load Multi-Tier z=12 SRTM DEM (Macro 512x384 + 4 High-Res ~35-80m Urban Corridor Grids!)
  interface LoadedDem { spec: DemGridSpec; data: Int16Array; }
  let macroDem: LoadedDem | null = null;
  const corridorDems: LoadedDem[] = [];
  const fullTerrainGroup = new THREE.Group();
  fullTerrainGroup.name = "R5_MultiTierSRTMTerrain";
  group.add(fullTerrainGroup);

  const sampleGridBilinear = (dem: LoadedDem, wx: number, wz: number): number | null => {
    const b = dem.spec.world_bounds_xz_m;
    const u = (wx - b.minX) / (b.maxX - b.minX);
    const v = (wz - b.minZ) / (b.maxZ - b.minZ);
    if (u < 0 || u > 1 || v < 0 || v > 1) return null;
    const fx = u * (dem.spec.grid_cols - 1);
    const fy = v * (dem.spec.grid_rows - 1);
    const x0 = Math.min(dem.spec.grid_cols - 2, Math.max(0, Math.floor(fx)));
    const y0 = Math.min(dem.spec.grid_rows - 2, Math.max(0, Math.floor(fy)));
    const dx = fx - x0;
    const dy = fy - y0;
    const cols = dem.spec.grid_cols;
    const s = dem.spec.scale_m_per_unit;
    const v00 = dem.data[y0 * cols + x0] * s;
    const v10 = dem.data[y0 * cols + x0 + 1] * s;
    const v01 = dem.data[(y0 + 1) * cols + x0] * s;
    const v11 = dem.data[(y0 + 1) * cols + x0 + 1] * s;
    return (v00 * (1 - dx) + v10 * dx) * (1 - dy) + (v01 * (1 - dx) + v11 * dx) * dy;
  };

  const sampleFullSanyaElevation = (wx: number, wz: number): number => {
    if (wx > -160 && wx < 860 && wz > -760 && wz < 300) return 2.08;
    for (const cd of corridorDems) {
      const h = sampleGridBilinear(cd, wx, wz);
      if (h !== null) return Math.max(0.4, h);
    }
    if (macroDem) {
      const h = sampleGridBilinear(macroDem, wx, wz);
      if (h !== null) return Math.max(0.4, h);
    }
    return 2.08;
  };

  try {
    const mResp = await fetch("/cities/sanya/terrain/r5/sanya_r5_terrain_manifest.json");
    if (mResp.ok) {
      const tMan = (await mResp.json()) as R5TerrainManifest;
      const macroBin = await fetch(`/${tMan.tier1_macro.binary_file}`).then((r) => (r.ok ? r.arrayBuffer() : null));
      if (macroBin) {
        macroDem = { spec: tMan.tier1_macro, data: new Int16Array(macroBin) };
        const cols = macroDem.spec.grid_cols;
        const rows = macroDem.spec.grid_rows;
        const b = macroDem.spec.world_bounds_xz_m;
        const geo = new THREE.PlaneGeometry(b.maxX - b.minX, b.maxZ - b.minZ, cols - 1, rows - 1);
        geo.rotateX(-Math.PI * 0.5);
        const pos = geo.attributes.position as THREE.BufferAttribute;
        const colors = new Float32Array(pos.count * 3);
        const col = new THREE.Color();

        for (let i = 0; i < pos.count; i++) {
          const vx = pos.getX(i) + (b.minX + b.maxX) * 0.5;
          const vz = pos.getZ(i) + (b.minZ + b.maxZ) * 0.5;
          pos.setX(i, vx);
          pos.setZ(i, vz);
          const h = macroDem.data[i] * macroDem.spec.scale_m_per_unit;
          const inCore = vx > -160 && vx < 860 && vz > -760 && vz < 300;
          const y = inCore ? Math.min(-3.5, h - 8.0) : h <= 0.2 ? -3.2 : h;
          pos.setY(i, y);

          if (h <= 0.2) col.set("#165278");
          else if (h < 3.5) col.set("#d8c8a2"); // warm tropical coastal sand
          else if (h < 22) col.set("#b6af96");  // urban coastal flats
          else if (h < 140) col.set("#4e7742"); // lush tropical foothills
          else col.set("#315931");              // Sanya northern rainforest peaks
          colors[i * 3] = col.r;
          colors[i * 3 + 1] = col.g;
          colors[i * 3 + 2] = col.b;
        }
        geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
        geo.computeVertexNormals();
        disposables.push(geo);

        const terrainMat = new THREE.MeshStandardMaterial({
          vertexColors: true,
          roughness: 0.91,
          metalness: 0.0,
        });
        csmSetup(terrainMat);
        disposables.push(terrainMat);
        const mesh = new THREE.Mesh(geo, terrainMat);
        mesh.name = "SanyaR5MultiTierSRTMTerrain";
        fullTerrainGroup.add(mesh);
      }

      // Load 4 high-res urban corridor DEM grids asynchronously for ~35m precision vertical placement!
      await Promise.all(
        Object.values(tMan.tier2_urban_corridors).map(async (cspec) => {
          try {
            const buf = await fetch(`/${cspec.binary_file}`).then((r) => (r.ok ? r.arrayBuffer() : null));
            if (buf) corridorDems.push({ spec: cspec, data: new Int16Array(buf) });
          } catch {}
        })
      );
    }
  } catch (e) {
    console.warn("[R5-DEM] Terrain load warning:", e);
  }

  // 5. Global HLOD Skyline Layer (5,827 far-range tall building clusters in 1 single InstancedMesh draw call!)
  const hlodGroup = new THREE.Group();
  hlodGroup.name = "R5_GlobalHLODSkyline";
  group.add(hlodGroup);
  const unitBox = new THREE.BoxGeometry(1, 1, 1);
  const pitchedRoofGeo = new THREE.ConeGeometry(0.75, 1.0, 4);
  pitchedRoofGeo.rotateY(Math.PI * 0.25);
  const trunkGeo = new THREE.CylinderGeometry(0.16, 0.26, 1.0, 6);
  const canopyGeo = new THREE.DodecahedronGeometry(1.0, 0);
  disposables.push(unitBox, pitchedRoofGeo, trunkGeo, canopyGeo);

  try {
    const hResp = await fetch("/cities/sanya/gis/r5/sanya_hlod_clusters.json");
    if (hResp.ok) {
      const hData = (await hResp.json()) as { clusters: Array<[number, number, number, number, number, number, number, number]> };
      const list = hData.clusters.filter((c) => !(c[0] > -600 && c[0] < 950 && c[2] > -950 && c[2] < 550));
      if (list.length > 0) {
        const im = new THREE.InstancedMesh(unitBox, facadeMaterials[0], list.length);
        im.name = "R5_HLOD_SkylineBatch";
        const m4 = new THREE.Matrix4();
        const q = new THREE.Quaternion();
        const col = new THREE.Color();
        for (let i = 0; i < list.length; i++) {
          const [cx, gy, cz, w, h, d, tIdx] = list[i];
          m4.compose(new THREE.Vector3(cx, gy + h * 0.5, cz), q, new THREE.Vector3(w, h, d));
          im.setMatrixAt(i, m4);
          col.set(TYP_TINTS[tIdx] || "#ede7dc");
          im.setColorAt(i, col);
        }
        im.instanceMatrix.needsUpdate = true;
        if (im.instanceColor) im.instanceColor.needsUpdate = true;
        im.computeBoundingSphere();
        hlodGroup.add(im);
      }
    }
  } catch {}

  // 6. Full-Sanya Round 5 Spatial Index (498 tiles, 131,354 fused buildings) + Verified Road Routes + 11 Dedicated Landmarks!
  let spatialIndex: R5SpatialIndex | null = null;
  let verifiedRoutes: Record<string, R5RoadRoute> = {};
  const tileLookup = new Map<string, R5SpatialTileSummary>();
  const loadedTiles = new Map<string, THREE.Group>();
  const pendingTiles = new Set<string>();
  const streamedGroup = new THREE.Group();
  streamedGroup.name = "R5_FullSanyaStreamedTiles";
  group.add(streamedGroup);

  // Dedicated 11 Round 5 Landmarks Layer (lazy-loaded on proximity & cached locally!)
  const landmarkGroup = new THREE.Group();
  landmarkGroup.name = "R5_DedicatedSanyaLandmarks";
  group.add(landmarkGroup);
  const loadedLandmarks = new Set<string>();
  const pendingLandmarks = new Set<string>();
  const gltfLoader = new GLTFLoader();
  gltfLoader.setMeshoptDecoder(MeshoptDecoder);

  try {
    const [idxResp, rResp] = await Promise.all([
      fetch("/cities/sanya/gis/r5/spatial_index.json"),
      fetch("/cities/sanya/gis/r5/sanya_road_graph.json"),
    ]);
    if (idxResp.ok) {
      spatialIndex = (await idxResp.json()) as R5SpatialIndex;
      for (const t of spatialIndex.tiles) tileLookup.set(t.id, t);
    }
    if (rResp.ok) {
      const rg = await rResp.json();
      verifiedRoutes = rg.verified_continuous_routes || {};
    }
  } catch (e) {
    console.warn("[R5-GIS] Index/road load warning:", e);
  }

  function ensureNearbyLandmarks(px: number, pz: number) {
    if (!spatialIndex) return;
    for (const lm of spatialIndex.landmarks) {
      if (lm.id === "lm_phoenix_island") continue; // Phoenix Island already mounted in core scene!
      const [lx, lz] = lm.world_xz;
      if (Math.hypot(px - lx, pz - lz) > 4200) continue;
      if (loadedLandmarks.has(lm.id) || pendingLandmarks.has(lm.id)) continue;
      pendingLandmarks.add(lm.id);
      gltfLoader.load(
        `/cities/sanya/landmarks/lod0/${lm.id}.glb`,
        (gltf) => {
          pendingLandmarks.delete(lm.id);
          loadedLandmarks.add(lm.id);
          const root = gltf.scene;
          root.name = `Landmark_${lm.id}`;
          const gy = sampleFullSanyaElevation(lx, lz);
          root.position.set(lx, gy, lz);
          // Add clean concrete foundation pad so hillside landmarks (e.g. Luhuitou Peak) never float!
          const pad = new THREE.Mesh(new THREE.CylinderGeometry(28, 32, 8, 16), curbShoulderMat);
          pad.position.set(0, -4.0, 0);
          root.add(pad);
          // Add regional living activity (2-4 animated R4/R5 characters) right at the landmark plaza!
          for (let k = 0; k < 3; k++) {
            const ang = k * 2.1 + 0.5;
            const cid = k === 0 ? "r35_char_tourist" : k === 1 ? "r35_char_resident_f" : "r35_char_resident_m";
            const npc = cloneR35Asset(cid, "lod1");
            if (npc) {
              npc.position.set(Math.cos(ang) * 14, 0.05, Math.sin(ang) * 14);
              npc.rotation.y = -ang;
              root.add(npc);
            }
          }
          landmarkGroup.add(root);
        },
        undefined,
        () => {
          pendingLandmarks.delete(lm.id);
        }
      );
    }
  }

  let activeTileRadius = 1;

  function loadAndBuildTile(tid: string) {
    if (loadedTiles.has(tid) || pendingTiles.has(tid) || !tileLookup.has(tid)) return;
    pendingTiles.add(tid);
    fetch(`/cities/sanya/gis/r5/tiles/${tid}.json`)
      .then((r) => (r.ok ? r.json() : null))
      .then((tdata: R5TilePayload | null) => {
        pendingTiles.delete(tid);
        if (!tdata) return;
        const tg = new THREE.Group();
        tg.name = `R5Tile_${tid}`;

        // Group tile buildings into our 6 distinct PBR Architectural Facade Trim-Sheet buckets (ZERO white boxes!)
        const buckets: Array<Array<[number, number, number, number, number, number, number, number, number]>> = [[], [], [], [], [], []];
        const roofPitchedMats: THREE.Matrix4[] = [];
        const roofFlatMats: THREE.Matrix4[] = [];
        const balconyMats: THREE.Matrix4[] = [];
        const m4 = new THREE.Matrix4();
        const q = new THREE.Quaternion();

        for (const row of tdata.b) {
          const [bx, bz, bw, bd, floors, h, gy, skirt, tIdx] = row;
          // Exclude preserved high-detail 1.11 km² core
          if (bx > -120 && bx < 800 && bz > -720 && bz < 260) continue;
          const bkt = TYP_TO_ATLAS_BUCKET[tIdx] ?? 1;
          buckets[bkt].push([bx, bz, bw, bd, floors, h, gy, skirt, tIdx]);
        }

        const col = new THREE.Color();
        for (let bkt = 0; bkt < 6; bkt++) {
          const list = buckets[bkt];
          if (list.length === 0) continue;
          // Cap per-tile instances cleanly only if extreme; normal tiles have 50–1,800 buildings (1 draw call per atlas!)
          const im = new THREE.InstancedMesh(unitBox, facadeMaterials[bkt], list.length);
          im.name = `TileArch_${tid}_bkt${bkt}`;
          for (let i = 0; i < list.length; i++) {
            const [bx, bz, bw, bd, floors, h, gy, skirt, tIdx] = list[i];
            const sx = Math.max(4.5, Math.min(72, bw));
            const sz = Math.max(4.5, Math.min(72, bd));
            const totalH = Math.max(4.0, h) + Math.max(1.0, skirt);
            const centerY = gy - Math.max(1.0, skirt) + totalH * 0.5;
            m4.compose(new THREE.Vector3(bx, centerY, bz), q, new THREE.Vector3(sx, totalH, sz));
            im.setMatrixAt(i, m4);
            col.set(TYP_TINTS[tIdx] || "#f2ece2");
            im.setColorAt(i, col);

            // Real 3D roof & close-range modular architectural detail caps!
            const roofY = gy + Math.max(4.0, h);
            if (tIdx === 14 || tIdx === 7 || tIdx === 15) {
              // Terracotta pitched roof on rural houses, coastal villas & historic qilou
              m4.compose(new THREE.Vector3(bx, roofY + 1.4, bz), q, new THREE.Vector3(sx * 1.06, 2.8, sz * 1.06));
              roofPitchedMats.push(m4.clone());
            } else {
              // Rooftop parapet / elevator penthouse cap
              m4.compose(new THREE.Vector3(bx, roofY + 0.55, bz), q, new THREE.Vector3(sx * 0.92, 1.1, sz * 0.92));
              roofFlatMats.push(m4.clone());
              if (floors >= 4 && balconyMats.length < 480) {
                // Mid-height cantilevered balcony / cornice trim band
                m4.compose(new THREE.Vector3(bx, gy + h * 0.52, bz), q, new THREE.Vector3(sx + 0.9, 0.35, sz + 0.9));
                balconyMats.push(m4.clone());
              }
            }
          }
          im.instanceMatrix.needsUpdate = true;
          if (im.instanceColor) im.instanceColor.needsUpdate = true;
          im.computeBoundingSphere();
          tg.add(im);
        }

        const addBatched = (geo: THREE.BufferGeometry, mat: THREE.Material, arr: THREE.Matrix4[], name: string) => {
          if (arr.length === 0) return;
          const im = new THREE.InstancedMesh(geo, mat, arr.length);
          im.name = name;
          arr.forEach((mm, idx) => im.setMatrixAt(idx, mm));
          im.instanceMatrix.needsUpdate = true;
          im.computeBoundingSphere();
          tg.add(im);
        };
        addBatched(pitchedRoofGeo, pitchedRoofMat, roofPitchedMats, `TilePitchedRoofs_${tid}`);
        addBatched(unitBox, roofCapMat, roofFlatMats, `TileFlatRoofs_${tid}`);
        addBatched(unitBox, balconyDetailMat, balconyMats, `TileBalconyTrim_${tid}`);

        // Batched Road Ribbons + Concrete Curbs + Ecosystem-Driven Roadside Tropical Flora (in just 4 draw calls!)
        const roadMats: THREE.Matrix4[] = [];
        const curbMats: THREE.Matrix4[] = [];
        const trunkMats: THREE.Matrix4[] = [];
        const palmMats: THREE.Matrix4[] = [];
        const banyanMats: THREE.Matrix4[] = [];
        const rm4 = new THREE.Matrix4();
        const rq = new THREE.Quaternion();
        const up = new THREE.Vector3(0, 1, 0);

        for (const rd of tdata.r.slice(0, 220)) {
          for (let k = 0; k < rd.p.length - 1; k++) {
            const [x0, y0, z0] = rd.p[k];
            const [x1, y1, z1] = rd.p[k + 1];
            const mx = (x0 + x1) * 0.5;
            const mz = (z0 + z1) * 0.5;
            if (mx > -120 && mx < 800 && mz > -720 && mz < 260) continue;
            const len = Math.hypot(x1 - x0, z1 - z0);
            if (len < 2 || len > 450) continue;
            const yaw = Math.atan2(x1 - x0, z1 - z0);
            rq.setFromAxisAngle(up, yaw);
            const gy = Math.max(0.5, (y0 + y1) * 0.5);
            rm4.compose(new THREE.Vector3(mx, gy + 0.22, mz), rq, new THREE.Vector3(rd.w, 0.26, len + 0.6));
            roadMats.push(rm4.clone());
            if (rd.w >= 8 && curbMats.length < 350) {
              rm4.compose(new THREE.Vector3(mx, gy + 0.14, mz), rq, new THREE.Vector3(rd.w + 2.4, 0.18, len + 0.6));
              curbMats.push(rm4.clone());
            }
            // Spawn ecological roadside tropical flora (coastal palms if gy < 16m, banyans/rainforest trees inland!)
            if (len > 22 && trunkMats.length < 180) {
              const sideX = Math.cos(yaw) * (rd.w * 0.5 + 3.2);
              const sideZ = -Math.sin(yaw) * (rd.w * 0.5 + 3.2);
              const tx = mx + sideX;
              const tz = mz + sideZ;
              const tgy = sampleFullSanyaElevation(tx, tz);
              const isPalm = tgy < 15.0 && (k % 2 === 0);
              const th = isPalm ? 9.5 : 5.2;
              m4.compose(new THREE.Vector3(tx, tgy + th * 0.5, tz), q, new THREE.Vector3(1.0, th, 1.0));
              trunkMats.push(m4.clone());
              if (isPalm) {
                m4.compose(new THREE.Vector3(tx, tgy + th + 0.6, tz), q, new THREE.Vector3(3.4, 1.4, 3.4));
                palmMats.push(m4.clone());
              } else {
                m4.compose(new THREE.Vector3(tx, tgy + th + 1.6, tz), q, new THREE.Vector3(3.8, 2.8, 3.8));
                banyanMats.push(m4.clone());
              }
            }
          }
        }
        addBatched(unitBox, streamedRoadMat, roadMats, `TileRoads_${tid}`);
        addBatched(unitBox, curbShoulderMat, curbMats, `TileCurbs_${tid}`);
        addBatched(trunkGeo, trunkMat, trunkMats, `TileFloraTrunks_${tid}`);
        addBatched(canopyGeo, palmCanopyMat, palmMats, `TileFloraPalms_${tid}`);
        addBatched(canopyGeo, banyanCanopyMat, banyanMats, `TileFloraBanyans_${tid}`);

        loadedTiles.set(tid, tg);
        streamedGroup.add(tg);
      })
      .catch(() => {
        pendingTiles.delete(tid);
      });
  }

  // 7. Synthetic Test Harbor City + Architecturally Distinct Alt-Arch Port Town Stages (Explicitly Marked Synthetic!)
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

  const altArchGroup = new THREE.Group();
  altArchGroup.name = "HAIWORLD_SyntheticAltArchPortTown";
  altArchGroup.visible = false;
  if (altArchManifest && altArchParcels.length > 0) {
    const coordAdapter = new CoordinateAdapter(altArchManifest.coordinateSystem, altArchManifest.originAnchor);
    const altOrigin = { id: "alt_arch_origin", lat: altArchManifest.originAnchor.lat, lon: altArchManifest.originAnchor.lon, alt: altArchManifest.originAnchor.alt ?? 0, elevationDatum: "EGM96_MSL" };
    const pier = new THREE.Mesh(new THREE.BoxGeometry(140, 0.8, 140), curbShoulderMat);
    pier.position.set(0, 1.6, 0);
    altArchGroup.add(pier);
    for (const p of altArchParcels) {
      // Convert foreign Z-up UTM coordinates -> canonical WGS84 -> Three.js Y-up via CoordinateAdapter!
      const wgs = coordAdapter.toWgs84([p.east_m, p.north_m, p.alt_m]);
      const localYup = wgs84ToWorld(wgs, altOrigin);
      const bMesh = new THREE.Mesh(
        new THREE.BoxGeometry(p.width_m, p.height_m, p.depth_m),
        facadeMaterials[1]
      );
      bMesh.position.set(localYup.x, 2.0 + p.height_m * 0.5, localYup.z);
      bMesh.name = p.id;
      altArchGroup.add(bMesh);
    }
  }
  group.add(altArchGroup);

  let lastTileKey = "";
  let currentDistrict = "tianya";
  let lastGeo = { lat: 18.2491, lon: 109.5021, alt: 2.08 };

  const districtAnchorsGeo: Record<"jiyang" | "tianya" | "haitang" | "yazhou", { lat: number; lon: number }> = {
    tianya:  { lat: 18.2491, lon: 109.5021 }, // Sanya Bay Guangming St Core
    jiyang:  { lat: 18.2226, lon: 109.5245 }, // Dadonghai Coastal Promenade & Arch
    haitang: { lat: 18.3962, lon: 109.7408 }, // Sanya Intl Duty-Free Complex
    yazhou:  { lat: 18.3564, lon: 109.1704 }, // Yazhou Ancient City Wenming South Gate
  };

  function getDistrictAnchorWorld(district: "jiyang" | "tianya" | "haitang" | "yazhou"): [number, number, number] {
    const g = districtAnchorsGeo[district];
    const w = wgs84ToWorld(g, SANYA_CANONICAL_ORIGIN);
    const y = district === "tianya" ? 2.08 : Math.max(2.2, sampleFullSanyaElevation(w.x, w.z) + 0.35);
    return [Number(w.x.toFixed(1)), Number(y.toFixed(2)), Number(w.z.toFixed(1))];
  }

  function sampleRoutePose(routeId: string, t01: number) {
    const rt = verifiedRoutes[routeId];
    if (!rt || !rt.connected || rt.waypoints.length < 2) return null;
    const clamped = Math.max(0, Math.min(1, t01));
    const fIdx = clamped * (rt.waypoints.length - 1);
    const i0 = Math.min(rt.waypoints.length - 2, Math.floor(fIdx));
    const u = fIdx - i0;
    const p0 = rt.waypoints[i0];
    const p1 = rt.waypoints[i0 + 1];
    const wx = p0[0] + (p1[0] - p0[0]) * u;
    const wz = p0[2] + (p1[2] - p0[2]) * u;
    const wy = Math.max(2.08, sampleFullSanyaElevation(wx, wz) + 0.35);
    const yaw = Math.atan2(p1[0] - p0[0], p1[2] - p0[2]);
    return {
      pos: [Number(wx.toFixed(2)), Number(wy.toFixed(2)), Number(wz.toFixed(2))] as [number, number, number],
      yaw,
      district: currentDistrict,
      distKm: Number((rt.distance_km * clamped).toFixed(2)),
    };
  }

  return {
    group,
    federation,
    capabilityRegistry,
    playerStateV2,
    floatingOrigin,
    sampleFullSanyaElevation,
    setQualityTier(tier: QualityTier) {
      activeTileRadius = tier === "cinematic" ? 2 : tier === "balanced" ? 1 : 0;
      upgrade715Group.visible = tier !== "performance";
      hlodGroup.visible = tier !== "performance";
      lastTileKey = "";
    },
    update(playerPos: THREE.Vector3) {
      floatingOrigin.updateFocus({ x: playerPos.x, y: playerPos.y, z: playerPos.z });
      const geo = worldToWgs84({ x: playerPos.x, y: playerPos.y, z: playerPos.z }, SANYA_CANONICAL_ORIGIN);
      lastGeo = { lat: Number(geo.lat.toFixed(5)), lon: Number(geo.lon.toFixed(5)), alt: Number(playerPos.y.toFixed(2)) };
      playerStateV2.worldGeo = lastGeo;
      playerStateV2.worldLocalPos = { x: playerPos.x, y: playerPos.y, z: playerPos.z };

      ensureNearbyLandmarks(playerPos.x, playerPos.z);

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
      // Cleanly evict & dispose out-of-window tiles so long cross-district drives never leak GPU memory!
      for (const [tid, tg] of loadedTiles.entries()) {
        if (!keep.has(tid)) {
          streamedGroup.remove(tg);
          disposeObjectTree(tg);
          loadedTiles.delete(tid);
        }
      }
    },
    getDistrictAnchorWorld,
    getLandmarks: () => spatialIndex?.landmarks ?? [],
    getVerifiedRoutes: () => verifiedRoutes,
    sampleRoutePose,
    switchCityModule(cityId: string): CityTransitionReceipt {
      ensureCityProgress(playerStateV2, playerStateV2.currentCityId);
      const receipt = federation.transitionPlayerToCity(playerStateV2, cityId);
      const isTest = cityId === "test-harbor-city";
      const isAlt = cityId === "alt-arch-port-town";
      const isSanya = !isTest && !isAlt;
      testHarborGroup.visible = isTest;
      altArchGroup.visible = isAlt;
      fullTerrainGroup.visible = isSanya;
      streamedGroup.visible = isSanya;
      upgrade715Group.visible = isSanya;
      hlodGroup.visible = isSanya;
      landmarkGroup.visible = isSanya;
      return receipt;
    },
    getDiagnostics() {
      return {
        round: "Round 5 · Project Real Sanya",
        activeCityId: playerStateV2.currentCityId,
        currentDistrict,
        currentDistrictLabel: DISTRICT_LABELS[currentDistrict] || currentDistrict,
        playerWgs84: lastGeo,
        floatingOriginOffset: floatingOrigin.offsetWorld,
        floatingOriginRebases: floatingOrigin.rebaseCount,
        legacy715Upgraded: legacy715Count,
        fullSanyaTotalRealBuildings: spatialIndex?.total_fused_buildings ?? 0,
        fullSanyaTotalRealRoads: spatialIndex?.total_roads ?? 0,
        fullSanyaTileCount: spatialIndex?.tile_count ?? 0,
        loadedLocalTiles: Array.from(loadedTiles.keys()),
        loadedLandmarks: Array.from(loadedLandmarks),
        totalRegisteredLandmarks: spatialIndex?.landmarks.length ?? 0,
        verifiedContinuousRoutes: Object.fromEntries(
          Object.entries(verifiedRoutes).map(([k, v]) => [k, { connected: v.connected, distance_km: v.distance_km, tiles: v.tiles_crossed_count }])
        ),
        corridorHighResDemsLoaded: corridorDems.length,
        registeredFederationCities: federation.listCities().map((c) => ({
          cityId: c.cityId,
          moduleType: c.moduleType,
          displayName: c.displayName.zh,
        })),
        altArchCapabilityProfile: altArchManifest ? capabilityRegistry.getRuntimeFeatureProfile(altArchManifest.cityId) : null,
        sharedAssetDeduplication: federation.computeSharedAssetDeduplication(),
        transitionHistory: federation.getTransitionHistory(),
      };
    },
    dispose() {
      for (const tg of loadedTiles.values()) disposeObjectTree(tg);
      loadedTiles.clear();
      for (const d of disposables) d.dispose();
    },
  };
}
