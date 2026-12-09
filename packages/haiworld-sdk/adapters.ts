/**
 * HAINAN ONLINE · ROUND 5 (PROJECT REAL SANYA) — HAIWORLD SDK Multi-Author Adapter Layer.
 *
 * Bridges heterogeneous independent city implementations without requiring authors to
 * rewrite their coordinate systems, building generators, input handlers, save backends,
 * or UI stacks into Sanya's internal format.
 */
import { wgs84ToWorld, worldToWgs84, type GeoPoint, type EnuOrigin } from "../geo-engine/index";
import type { CrossCityPlayerStateV2 } from "../hainan-core/playerState";

function haversineKm(a: GeoPoint, b: GeoPoint): number {
  const R = 6371.0;
  const dLat = ((b.lat - a.lat) * Math.PI) / 180;
  const dLon = ((b.lon - a.lon) * Math.PI) / 180;
  const p1 = (a.lat * Math.PI) / 180;
  const p2 = (b.lat * Math.PI) / 180;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}

export type CityCoordinateSystem =
  | "wgs84_ecef_enu_yup"
  | "spherical_equirectangular_yup"
  | "utm_zone_49n_zup"
  | "local_offset_yup";

export type CityAssetFormat = "glb_meshopt" | "procedural_json_parcels" | "tiled_binary_hlod";
export type CitySaveDriver = "local_json" | "indexeddb" | "remote_api_adapter" | "hybrid_sync";

export interface CityCapabilities {
  freeExplore: boolean;
  firstPerson: boolean;
  thirdPerson: boolean;
  publicTransit: boolean;
  interiors: boolean;
  cityMissions: boolean;
  multiplayerSync: boolean;
  sharedVehicles: boolean;
  sharedCharacters: boolean;
  customUiOverlay: boolean;
  rendererTier: "webgl2" | "webgpu_with_webgl2_fallback";
  authMode: "guest_offline_first" | "account_online_optional" | "account_required";
}

export interface CityAdapterManifest {
  schemaVersion: "1.1.0";
  cityId: string;
  version: string;
  moduleKind: "official_city" | "community_city" | "synthetic_test_module" | "synthetic_independent_adapter_test";
  displayName: { zh: string; en: string };
  author: { name: string; independentArchitectureNote?: string };
  coordinateSystem: CityCoordinateSystem;
  originAnchor: GeoPoint;
  assetFormat: CityAssetFormat;
  saveDriver: CitySaveDriver;
  capabilities: CityCapabilities;
  sharedAssetRefs: string[];
  localAssetPrefix: string;
  connectionNodes: Array<{
    id: string;
    corridor: string;
    mode: "highway" | "rail" | "ferry" | "air";
    wgs84: GeoPoint;
  }>;
}

/** 1. CoordinateAdapter — bridges arbitrary city coordinate spaces <-> canonical WGS84 / Three.js World */
export class CoordinateAdapter {
  private readonly enuOrigin: EnuOrigin;
  constructor(private readonly system: CityCoordinateSystem, private readonly anchor: GeoPoint) {
    this.enuOrigin = { id: "adapter_origin", lat: anchor.lat, lon: anchor.lon, alt: anchor.alt ?? 0, elevationDatum: "EGM96_MSL" };
  }

  toWgs84(localPos: [number, number, number]): GeoPoint {
    const [a, b, c] = localPos;
    if (this.system === "utm_zone_49n_zup") {
      // Z-up: a=East(m), b=North(m), c=Up(m) -> Three.js World (x=East, y=Up, z=-North)
      return worldToWgs84({ x: a, y: c, z: -b }, this.enuOrigin);
    }
    if (this.system === "spherical_equirectangular_yup") {
      const R = 6378137.0;
      const dLat = (-c / R) * (180 / Math.PI);
      const dLon = (a / (R * Math.cos((this.anchor.lat * Math.PI) / 180))) * (180 / Math.PI);
      return {
        lat: this.anchor.lat + dLat,
        lon: this.anchor.lon + dLon,
        alt: (this.anchor.alt ?? 0) + b,
      };
    }
    return worldToWgs84({ x: a, y: b, z: c }, this.enuOrigin);
  }

  fromWgs84(coord: GeoPoint): [number, number, number] {
    if (this.system === "utm_zone_49n_zup") {
      const w = wgs84ToWorld(coord, this.enuOrigin);
      return [Number(w.x.toFixed(3)), Number((-w.z).toFixed(3)), Number(w.y.toFixed(3))];
    }
    if (this.system === "spherical_equirectangular_yup") {
      const R = 6378137.0;
      const east = ((coord.lon - this.anchor.lon) * Math.PI / 180) * R * Math.cos((this.anchor.lat * Math.PI) / 180);
      const south = -((coord.lat - this.anchor.lat) * Math.PI / 180) * R;
      const up = (coord.alt ?? 0) - (this.anchor.alt ?? 0);
      return [Number(east.toFixed(3)), Number(up.toFixed(3)), Number(south.toFixed(3))];
    }
    const w = wgs84ToWorld(coord, this.enuOrigin);
    return [Number(w.x.toFixed(3)), Number(w.y.toFixed(3)), Number(w.z.toFixed(3))];
  }
}

/** 2. SharedAssetResolver + AssetAdapter */
export class SharedAssetResolver {
  private readonly owners = new Map<string, Set<string>>();

  registerRefs(cityId: string, refs: string[]): void {
    for (const ref of refs) {
      if (!ref.startsWith("hainan-core:")) {
        throw new Error(`Invalid shared asset ref "${ref}" in city "${cityId}": must start with "hainan-core:"`);
      }
      if (!this.owners.has(ref)) this.owners.set(ref, new Set());
      this.owners.get(ref)!.add(cityId);
    }
  }

  getDeduplicationStats(): { totalRefs: number; uniqueCoreAssets: number; deduplicatedCount: number } {
    let totalRefs = 0;
    for (const set of this.owners.values()) totalRefs += set.size;
    return {
      totalRefs,
      uniqueCoreAssets: this.owners.size,
      deduplicatedCount: totalRefs - this.owners.size,
    };
  }
}

/** 3. InputAdapter — semantic input action bridge across heterogeneous city controllers */
export type SemanticInputAction = "move" | "look" | "interact" | "boardVehicle" | "cameraCycle" | "toggleMap";
export class InputAdapter {
  private readonly bindings = new Map<string, Record<SemanticInputAction, string>>();

  registerCityBindings(cityId: string, map: Record<SemanticInputAction, string>): void {
    this.bindings.set(cityId, map);
  }

  resolveBinding(cityId: string, action: SemanticInputAction): string {
    return this.bindings.get(cityId)?.[action] ?? action;
  }
}

/** 4. PlayerStateAdapter + SaveAdapter — portable traveler state + isolated city progression + version migration */
export interface AdaptedSaveEnvelope {
  envelopeVersion: number;
  savedAtIso: string;
  activeCityId: string;
  cityVersions: Record<string, string>;
  universalPlayer: CrossCityPlayerStateV2;
  isolatedCityData: Record<string, Record<string, unknown>>;
}

export class SaveAdapter {
  createEnvelope(
    player: CrossCityPlayerStateV2,
    cityVersions: Record<string, string>,
    isolatedCityData: Record<string, Record<string, unknown>> = {}
  ): AdaptedSaveEnvelope {
    return {
      envelopeVersion: 3,
      savedAtIso: new Date().toISOString(),
      activeCityId: player.currentCityId,
      cityVersions: { ...cityVersions },
      universalPlayer: JSON.parse(JSON.stringify(player)),
      isolatedCityData: JSON.parse(JSON.stringify(isolatedCityData)),
    };
  }

  migrateCityVersion(envelope: AdaptedSaveEnvelope, cityId: string, newVersion: string): AdaptedSaveEnvelope {
    const next: AdaptedSaveEnvelope = JSON.parse(JSON.stringify(envelope));
    const prevVersion = next.cityVersions[cityId] ?? "0.0.0";
    next.cityVersions[cityId] = newVersion;
    next.isolatedCityData[cityId] = {
      ...(next.isolatedCityData[cityId] ?? {}),
      _migratedFrom: prevVersion,
      _migratedTo: newVersion,
    };
    return next;
  }
}

/** 5. TransportGraphAdapter + CityCapabilityRegistry */
export class CityCapabilityRegistry {
  private readonly manifests = new Map<string, CityAdapterManifest>();
  readonly sharedAssets = new SharedAssetResolver();

  register(manifest: CityAdapterManifest): void {
    if (this.manifests.has(manifest.cityId)) {
      throw new Error(`Duplicate cityId "${manifest.cityId}"`);
    }
    this.sharedAssets.registerRefs(manifest.cityId, manifest.sharedAssetRefs);
    this.manifests.set(manifest.cityId, manifest);
  }

  get(cityId: string): CityAdapterManifest | undefined {
    return this.manifests.get(cityId);
  }

  /** Computes graceful HUD/feature degradation flags when entering any city module. */
  getRuntimeFeatureProfile(cityId: string): {
    enableInteriorsPrompt: boolean;
    enableTransitHud: boolean;
    enableMultiplayerSync: boolean;
    enableCustomCityOverlay: boolean;
    offlinePlayable: boolean;
  } {
    const m = this.manifests.get(cityId);
    if (!m) throw new Error(`Unknown cityId "${cityId}"`);
    return {
      enableInteriorsPrompt: m.capabilities.interiors,
      enableTransitHud: m.capabilities.publicTransit,
      enableMultiplayerSync: m.capabilities.multiplayerSync,
      enableCustomCityOverlay: m.capabilities.customUiOverlay,
      offlinePlayable: m.capabilities.authMode !== "account_required",
    };
  }

  computeInterCityDistanceKm(fromCityId: string, toCityId: string): number {
    const a = this.manifests.get(fromCityId);
    const b = this.manifests.get(toCityId);
    if (!a || !b) throw new Error("Both cities must be registered");
    return Number(haversineKm(a.originAnchor, b.originAnchor).toFixed(3));
  }
}
