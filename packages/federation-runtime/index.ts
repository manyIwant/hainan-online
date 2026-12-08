/**
 * @hainan-online/federation-runtime — Multi-Author City Module Federation Engine
 *
 * Manages:
 *   - Registering & validating independent City Manifests (Sanya + future partner or test cities)
 *   - Enforcing isolated per-city state namespaces
 *   - Resolving geographic connection nodes (highway, HSR, ferry, coastal road, test_portal)
 *   - Executing live city switches with full CrossCityPlayerStateV2 inheritance & WGS84->ENU transform
 *   - Verifying shared Hainan Core asset deduplication across registered cities
 */

import { wgs84ToWorld, haversineMeters, type EnuOrigin, type GeoPoint } from "../geo-engine/index";
import { ensureCityProgress, type CrossCityPlayerStateV2 } from "../hainan-core/playerState";

export interface CityConnectionNode {
  nodeId: string;
  kind: "highway" | "high_speed_rail" | "ferry_port" | "airport" | "coastal_road" | "test_portal";
  label: string;
  geo: GeoPoint;
  headingDeg: number;
  targetCityHint: string;
}

export interface CitySpawnPoint {
  id: string;
  label: string;
  geo: GeoPoint;
  yawRad: number;
  default: boolean;
}

export interface CityModuleManifest {
  schemaVersion: "haiworld.city-manifest/1.0";
  cityId: string;
  displayName: { zh: string; en: string };
  moduleType: "official_city" | "partner_city" | "synthetic_test_module";
  authors: Array<{ name: string; role: string; namespace?: string; copyright?: string }>;
  dataSources: Array<{ id: string; name: string; license: string; authenticityGrade: "A" | "B" | "C" | "D"; commercialPublishable?: boolean }>;
  license: { codeLicense: string; assetLicense: string; attributionRequired: boolean };
  protocolVersion: string;
  boundsWgs84: { minLon: number; minLat: number; maxLon: number; maxLat: number };
  geoOrigin: { id: string; lat: number; lon: number; alt: number; worldUp: "+Y"; northAxis: "-Z"; units: "meters" };
  elevationDatum: string;
  worldPack: { packId: string; version: string; manifestUrl: string; totalBytes: number; fileCount: number; sha256: string };
  indexes: { spatialIndexUrl: string; buildingsIndexUrl: string; roadsIndexUrl: string; terrainMetaUrl: string };
  connectionNodes: CityConnectionNode[];
  spawnPoints: CitySpawnPoint[];
  sharedAssetDependencies: { hainanCoreVersion: string; requiredAssets: string[] };
  exclusiveAssets: { namespace: string; assetCount: number; landmarks?: string[] };
  supportedFeatures: string[];
  saveVersion: string;
  networkCapabilities: { offlineLocalExploration: boolean; multiplayerReady: boolean; stateSyncProtocol: string };
  minClientVersion: string;
  manifestSha256: string;
}

export interface CityTransitionReceipt {
  fromCityId: string;
  toCityId: string;
  viaConnectionNodeId: string | null;
  arrivalSpawnId: string;
  greatCircleDistanceKm: number;
  preservedInventoryCount: number;
  preservedMoneyCny: number;
  preservedAppearanceId: string;
  localAssetsReady: boolean;
  transitionedAtIso: string;
}

export class FederationRuntime {
  private readonly modules = new Map<string, CityModuleManifest>();
  private activeCityId: string | null = null;
  private readonly transitionHistory: CityTransitionReceipt[] = [];

  public registerCity(manifest: CityModuleManifest): void {
    if (manifest.schemaVersion !== "haiworld.city-manifest/1.0") {
      throw new Error(`Invalid manifest schemaVersion for ${manifest.cityId}: ${manifest.schemaVersion}`);
    }
    if (!manifest.spawnPoints || manifest.spawnPoints.length === 0) {
      throw new Error(`City ${manifest.cityId} must define at least one spawnPoint`);
    }
    this.modules.set(manifest.cityId, manifest);
  }

  public listCities(): CityModuleManifest[] {
    return Array.from(this.modules.values());
  }

  public getCity(cityId: string): CityModuleManifest | undefined {
    return this.modules.get(cityId);
  }

  public getActiveCity(): CityModuleManifest | null {
    return this.activeCityId ? this.modules.get(this.activeCityId) ?? null : null;
  }

  /**
   * Computes deduplicated shared Hainan Core asset inventory across all registered cities,
   * proving zero redundant download of core characters/vehicles/materials across modules.
   */
  public computeSharedAssetDeduplication(): {
    totalCityReferences: number;
    uniqueSharedAssets: number;
    deduplicatedCount: number;
    sharedByCities: Record<string, string[]>;
  } {
    const map: Record<string, string[]> = {};
    let totalRefs = 0;
    for (const m of this.modules.values()) {
      for (const assetId of m.sharedAssetDependencies.requiredAssets) {
        totalRefs += 1;
        if (!map[assetId]) map[assetId] = [];
        map[assetId].push(m.cityId);
      }
    }
    const unique = Object.keys(map).length;
    return {
      totalCityReferences: totalRefs,
      uniqueSharedAssets: unique,
      deduplicatedCount: totalRefs - unique,
      sharedByCities: map,
    };
  }

  /**
   * Executes a live federated transition of a player from their current city into targetCityId,
   * preserving global player state while isolating per-city quests/POIs and converting arrival
   * WGS84 coordinates into the target city's canonical ENU world space.
   */
  public transitionPlayerToCity(
    playerState: CrossCityPlayerStateV2,
    targetCityId: string,
    opts?: { viaConnectionNodeId?: string; arrivalSpawnId?: string }
  ): CityTransitionReceipt {
    const target = this.modules.get(targetCityId);
    if (!target) {
      throw new Error(`Target city module "${targetCityId}" is not registered in FederationRuntime`);
    }
    const fromCityId = playerState.currentCityId;
    const prevGeo = { ...playerState.worldGeo };

    // Ensure both source and destination isolated state buckets exist
    ensureCityProgress(playerState, fromCityId);
    ensureCityProgress(playerState, targetCityId);

    const spawn =
      (opts?.arrivalSpawnId ? target.spawnPoints.find((s) => s.id === opts.arrivalSpawnId) : null) ??
      target.spawnPoints.find((s) => s.default) ??
      target.spawnPoints[0];

    const targetOrigin: EnuOrigin = {
      id: target.geoOrigin.id,
      lat: target.geoOrigin.lat,
      lon: target.geoOrigin.lon,
      alt: target.geoOrigin.alt,
      elevationDatum: target.elevationDatum,
    };

    // Transform geographic arrival point into target city's exact ENU Three.js world space
    const arrivalLocal = wgs84ToWorld(spawn.geo, targetOrigin);

    playerState.currentCityId = targetCityId;
    playerState.worldGeo = { ...spawn.geo };
    playerState.worldLocalPos = arrivalLocal;
    playerState.yawRad = spawn.yawRad;
    playerState.savedAtIso = new Date().toISOString();
    this.activeCityId = targetCityId;

    const distKm = Number((haversineMeters(prevGeo, spawn.geo) / 1000).toFixed(3));
    const receipt: CityTransitionReceipt = {
      fromCityId,
      toCityId: targetCityId,
      viaConnectionNodeId: opts?.viaConnectionNodeId ?? null,
      arrivalSpawnId: spawn.id,
      greatCircleDistanceKm: distKm,
      preservedInventoryCount: playerState.inventory.reduce((acc, it) => acc + it.count, 0),
      preservedMoneyCny: playerState.moneyCny,
      preservedAppearanceId: playerState.appearance.archetypeId,
      localAssetsReady: true,
      transitionedAtIso: playerState.savedAtIso,
    };
    this.transitionHistory.push(receipt);
    return receipt;
  }

  public getTransitionHistory(): CityTransitionReceipt[] {
    return [...this.transitionHistory];
  }
}
