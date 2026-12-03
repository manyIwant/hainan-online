/**
 * Hainan Online — Multi-City World Registry & City Module Loader Interface.
 *
 * Architecture designed from Day 1 so independent cities (Haikou, Wenchang, Qionghai, Wanning)
 * can plug into the same world without rebuilding Sanya assets.
 */
import { GeoAnchor } from "./CoordinateSystem";

export interface CameraPreset {
  id: string;
  label_zh: string;
  position_enu: [number, number, number];
  target_enu: [number, number, number];
  lighting: "tropical_sunny" | "phoenix_sunset" | "old_town_afternoon";
}

export interface CityModuleConfig {
  schema_version: string;
  city_id: string;
  display_name: { zh: string; en: string };
  crs: {
    geographic: string;
    projected: string;
    local_origin_wgs84: GeoAnchor;
    local_origin_utm49n: { easting_m: number; northing_m: number };
  };
  chunk_index_path: string;
  asset_registry_path: string;
  camera_presets: CameraPreset[];
}

export interface ChunkRecord {
  chunk_id: string;
  cx: number;
  cz: number;
  bounds_gltf_xz: [number, number, number, number];
  center_gltf: [number, number, number];
  building_count: number;
  triangles: { lod0: number; lod1: number; lod2: number; collision: number };
  glb: { lod0: string; lod1: string; lod2: string; collision: string };
}

export interface ChunkIndex {
  city_id: string;
  chunk_size_m: number;
  chunks: ChunkRecord[];
}

export interface HainanWorldConfig {
  world_id: string;
  chunk_spec: {
    chunk_size_m: number;
    lod_distances_m: {
      lod0_max: number;
      lod1_max: number;
      lod2_max: number;
      unload_beyond: number;
    };
  };
  cities: Array<{
    city_id: string;
    name_zh: string;
    name_en: string;
    status: "active" | "external_partner_reserved" | "planned";
    config_path?: string;
    anchor_wgs84: GeoAnchor;
  }>;
}

export interface LoadedCityModule {
  config: CityModuleConfig;
  chunkIndex: ChunkIndex;
  instances: Record<string, Array<{ pos_gltf: [number, number, number]; rot_y: number; scale: number }>>;
}

export class WorldRegistry {
  public worldConfig!: HainanWorldConfig;

  public async loadWorld(): Promise<HainanWorldConfig> {
    const res = await fetch("/world/hainan_world.json");
    if (!res.ok) throw new Error(`Failed to load hainan_world.json: ${res.status}`);
    this.worldConfig = await res.json();
    return this.worldConfig;
  }

  public async loadCityModule(cityId: string): Promise<LoadedCityModule> {
    const entry = this.worldConfig.cities.find((c) => c.city_id === cityId);
    if (!entry || !entry.config_path) {
      throw new Error(`City module '${cityId}' is not configured or active.`);
    }
    const cfgRes = await fetch(`/${entry.config_path}`);
    const config: CityModuleConfig = await cfgRes.json();

    const [chunkRes, instRes] = await Promise.all([
      fetch(`/${config.chunk_index_path}`),
      fetch(`/world/cities/${cityId}/instances/instanced_props.json`),
    ]);
    const chunkIndex: ChunkIndex = await chunkRes.json();
    const instances = instRes.ok ? await instRes.json() : {};
    return { config, chunkIndex, instances };
  }
}
