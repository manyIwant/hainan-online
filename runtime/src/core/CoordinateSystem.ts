/**
 * Hainan Online — Unified Multi-City Coordinate System (WGS84 <-> Local ENU glTF Y-Up).
 *
 * Every Hainan city module (Sanya, future Haikou, Wenchang, Qionghai, Wanning) declares its own
 * WGS84 & UTM49N anchor in city.config.json so rendering always stays near local (0,0,0)
 * without floating-point precision jitter, while remaining mathematically aligned on one datum.
 */
export interface GeoAnchor {
  lon: number;
  lat: number;
  elevation_m: number;
}

export class CityCoordinateSystem {
  public readonly originLon: number;
  public readonly originLat: number;
  private readonly metersPerDegLat: number;
  private readonly metersPerDegLon: number;

  constructor(anchor: GeoAnchor) {
    this.originLon = anchor.lon;
    this.originLat = anchor.lat;
    const latRad = (anchor.lat * Math.PI) / 180;
    // WGS84 ellipsoid local meridional & transverse radii at anchor latitude
    this.metersPerDegLat =
      111132.92 - 559.82 * Math.cos(2 * latRad) + 1.175 * Math.cos(4 * latRad);
    this.metersPerDegLon =
      111412.84 * Math.cos(latRad) - 93.5 * Math.cos(3 * latRad);
  }

  /** Convert WGS84 (lon, lat, elev) -> glTF Three.js (+X East, +Y Up, -Z North) meters. */
  public wgs84ToGltf(lon: number, lat: number, elev = 0): [number, number, number] {
    const east = (lon - this.originLon) * this.metersPerDegLon;
    const north = (lat - this.originLat) * this.metersPerDegLat;
    return [east, elev, -north];
  }

  /** Convert glTF Three.js (x, y, z) -> WGS84 (lon, lat, elev). */
  public gltfToWgs84(x: number, y: number, z: number): { lon: number; lat: number; elev: number } {
    const lon = this.originLon + x / this.metersPerDegLon;
    const lat = this.originLat + -z / this.metersPerDegLat;
    return { lon, lat, elev: y };
  }
}
