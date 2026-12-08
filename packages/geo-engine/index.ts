/**
 * @hainan-online/geo-engine — Unified WGS84 / ECEF / ENU / World Coordinate Engine
 *
 * Single source of truth for Sanya Online and all future Hainan Online federated city modules
 * (Haikou, Danzhou, Wenchang, etc.). Supports:
 *   - WGS84 geodetic (latDeg, lonDeg, altM) <-> ECEF (meters)
 *   - ECEF <-> Local Tangent Plane ENU (East, North, Up in meters)
 *   - ENU <-> Three.js Right-Handed Y-Up World Coordinates (X = East, Y = Up, Z = -North)
 *   - Floating Origin / Local Rebasing for island-scale (>100 km) millimeter precision
 *   - Exact backward compatibility with Round 2/3/3.5 Sanya Bay Core Origin (18.2450°N, 109.5005°E)
 */

export const WGS84_A = 6378137.0; // semi-major axis (m)
export const WGS84_F = 1.0 / 298.257223563; // flattening
export const WGS84_E2 = WGS84_F * (2.0 - WGS84_F); // first eccentricity squared

const DEG2RAD = Math.PI / 180.0;
const RAD2DEG = 180.0 / Math.PI;

export interface GeoPoint {
  lat: number; // WGS84 latitude in degrees
  lon: number; // WGS84 longitude in degrees
  alt?: number; // orthometric / ellipsoidal elevation in meters (EGM96/Copernicus MSL approximation)
}

export interface Vec3 {
  x: number;
  y: number;
  z: number;
}

export interface EnuOrigin {
  id: string;
  lat: number;
  lon: number;
  alt: number;
  elevationDatum: string;
}

/**
 * Authoritative Sanya Bay Core ENU origin — strictly aligned with Round 2/3/3.5 GIS data
 * so the existing 1.11 km² Sanya Bay slice sits at exact (0, 0, 0) without drift, while
 * the full 1,921 km² Sanya municipality spans roughly X ∈ [-58 km, +34 km], Z ∈ [-43 km, +12 km].
 */
export const SANYA_CANONICAL_ORIGIN: EnuOrigin = {
  id: "sanya_core_enu_v1",
  lat: 18.2450,
  lon: 109.5005,
  alt: 0.0,
  elevationDatum: "EGM96_MSL",
};

/**
 * Future Hainan Island macro reference origin (near Qiongzhong geographic center of Hainan Island)
 * for cross-city federated distance & corridor calculations.
 */
export const HAINAN_ISLAND_ORIGIN: EnuOrigin = {
  id: "hainan_island_enu_v1",
  lat: 19.1500,
  lon: 109.7500,
  alt: 0.0,
  elevationDatum: "EGM96_MSL",
};

export function wgs84ToEcef(pt: GeoPoint): Vec3 {
  const latR = pt.lat * DEG2RAD;
  const lonR = pt.lon * DEG2RAD;
  const alt = pt.alt ?? 0.0;
  const sinLat = Math.sin(latR);
  const cosLat = Math.cos(latR);
  const sinLon = Math.sin(lonR);
  const cosLon = Math.cos(lonR);
  const N = WGS84_A / Math.sqrt(1.0 - WGS84_E2 * sinLat * sinLat);
  return {
    x: (N + alt) * cosLat * cosLon,
    y: (N + alt) * cosLat * sinLon,
    z: (N * (1.0 - WGS84_E2) + alt) * sinLat,
  };
}

export function ecefToWgs84(ecef: Vec3): GeoPoint {
  const { x, y, z } = ecef;
  const lon = Math.atan2(y, x);
  const p = Math.hypot(x, y);
  let lat = Math.atan2(z, p * (1.0 - WGS84_E2));
  let alt = 0.0;
  for (let i = 0; i < 6; i++) {
    const sinLat = Math.sin(lat);
    const N = WGS84_A / Math.sqrt(1.0 - WGS84_E2 * sinLat * sinLat);
    alt = p / Math.cos(lat) - N;
    lat = Math.atan2(z, p * (1.0 - (WGS84_E2 * N) / (N + alt)));
  }
  return {
    lat: lat * RAD2DEG,
    lon: lon * RAD2DEG,
    alt,
  };
}

export function wgs84ToEnu(pt: GeoPoint, origin: EnuOrigin = SANYA_CANONICAL_ORIGIN): Vec3 {
  const p = wgs84ToEcef(pt);
  const o = wgs84ToEcef(origin);
  const dx = p.x - o.x;
  const dy = p.y - o.y;
  const dz = p.z - o.z;

  const latR = origin.lat * DEG2RAD;
  const lonR = origin.lon * DEG2RAD;
  const sinLat = Math.sin(latR);
  const cosLat = Math.cos(latR);
  const sinLon = Math.sin(lonR);
  const cosLon = Math.cos(lonR);

  const east = -sinLon * dx + cosLon * dy;
  const north = -sinLat * cosLon * dx - sinLat * sinLon * dy + cosLat * dz;
  const up = cosLat * cosLon * dx + cosLat * sinLon * dy + sinLat * dz;
  return { x: east, y: north, z: up };
}

export function enuToWgs84(enu: Vec3, origin: EnuOrigin = SANYA_CANONICAL_ORIGIN): GeoPoint {
  const o = wgs84ToEcef(origin);
  const latR = origin.lat * DEG2RAD;
  const lonR = origin.lon * DEG2RAD;
  const sinLat = Math.sin(latR);
  const cosLat = Math.cos(latR);
  const sinLon = Math.sin(lonR);
  const cosLon = Math.cos(lonR);

  const { x: e, y: n, z: u } = enu;
  const dx = -sinLon * e - sinLat * cosLon * n + cosLat * cosLon * u;
  const dy = cosLon * e - sinLat * sinLon * n + cosLat * sinLon * u;
  const dz = cosLat * n + sinLat * u;
  return ecefToWgs84({ x: o.x + dx, y: o.y + dy, z: o.z + dz });
}

/**
 * Three.js World Space Convention (Y-Up, Right-Handed):
 *   World X = +East (m)
 *   World Y = +Up   (m)
 *   World Z = -North (m)  (so +Z is South, -Z is North — matching Round 2/3/3.5!)
 */
export function wgs84ToWorld(pt: GeoPoint, origin: EnuOrigin = SANYA_CANONICAL_ORIGIN): Vec3 {
  const enu = wgs84ToEnu(pt, origin);
  return { x: enu.x, y: enu.z, z: -enu.y };
}

export function worldToWgs84(world: Vec3, origin: EnuOrigin = SANYA_CANONICAL_ORIGIN): GeoPoint {
  return enuToWgs84({ x: world.x, y: -world.z, z: world.y }, origin);
}

/** Convert a world position from City A's local ENU origin directly into City B's local ENU origin via ECEF. */
export function transformCityWorldPosition(
  posInA: Vec3,
  originA: EnuOrigin,
  originB: EnuOrigin
): Vec3 {
  const geo = worldToWgs84(posInA, originA);
  return wgs84ToWorld(geo, originB);
}

/** Haversine great-circle distance in meters between two WGS84 points. */
export function haversineMeters(a: GeoPoint, b: GeoPoint): number {
  const dLat = (b.lat - a.lat) * DEG2RAD;
  const dLon = (b.lon - a.lon) * DEG2RAD;
  const lat1 = a.lat * DEG2RAD;
  const lat2 = b.lat * DEG2RAD;
  const h =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
  return 2 * 6371008.8 * Math.asin(Math.min(1, Math.sqrt(h)));
}

/**
 * Floating Origin Controller for large-scale (>10 km to 300 km Hainan-wide) WebGL/Three.js rendering.
 * Keeps GPU float32 vertex coordinates within [-rebaseThresholdM, +rebaseThresholdM] of camera
 * to prevent vertex jitter at 30–250 km distances from Sanya Bay origin.
 */
export class FloatingOriginController {
  public offsetWorld: Vec3 = { x: 0, y: 0, z: 0 };
  public rebaseCount = 0;
  public readonly thresholdMeters: number;

  constructor(thresholdMeters = 2048) {
    this.thresholdMeters = thresholdMeters;
  }

  /** Returns true if a rebase occurred and scene root groups must shift by -offsetWorld. */
  public updateFocus(worldPos: Vec3): boolean {
    const localX = worldPos.x - this.offsetWorld.x;
    const localZ = worldPos.z - this.offsetWorld.z;
    if (Math.hypot(localX, localZ) >= this.thresholdMeters) {
      this.offsetWorld = {
        x: Math.round(worldPos.x / 512) * 512,
        y: 0,
        z: Math.round(worldPos.z / 512) * 512,
      };
      this.rebaseCount += 1;
      return true;
    }
    return false;
  }

  public worldToRenderLocal(worldPos: Vec3): Vec3 {
    return {
      x: worldPos.x - this.offsetWorld.x,
      y: worldPos.y - this.offsetWorld.y,
      z: worldPos.z - this.offsetWorld.z,
    };
  }

  public renderLocalToWorld(localPos: Vec3): Vec3 {
    return {
      x: localPos.x + this.offsetWorld.x,
      y: localPos.y + this.offsetWorld.y,
      z: localPos.z + this.offsetWorld.z,
    };
  }
}
