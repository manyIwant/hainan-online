export type WeatherPreset = "noon" | "dusk" | "overcast" | "post_rain" | "night";

export type NavMode = "walk" | "drive" | "free" | "aerial";

export type BuildingArchetype =
  | "qilou_arcade"
  | "selfbuilt_shophouse"
  | "tropical_midrise_hotel"
  | "seaview_tower"
  | "commercial_podium"
  | "public_civic";

export interface CityBuildingRecord {
  id: string;
  name: string;
  chunk_id: string;
  is_core: boolean;
  typology: string;
  archetype: BuildingArchetype;
  palette: string;
  seed: number;
  age_wear: number;
  floors: number;
  height_m: number;
  height_provenance: string;
  base_y: number;
  center_xz: [number, number];
  major_m: number;
  minor_m: number;
  angle_rad: number;
  footprint_xz: [number, number][];
  has_qilou: boolean;
  has_ac_units: boolean;
  has_solar: boolean;
  has_shopfront: boolean;
}

export interface CityChunkData {
  chunk_id: string;
  is_core: boolean;
  bounds_xz: [number, number, number, number];
  buildings: CityBuildingRecord[];
}

export interface CityRoadRecord {
  id: string;
  name: string;
  highway: string;
  width_m: number;
  sidewalk_m: number;
  lanes: number;
  points_xz: [number, number][];
}

export interface CityFloraPlacement {
  kind: "palm" | "banyan" | "terminalia" | "fern" | "bougainvillea" | "planter";
  variant: number;
  pos: [number, number, number];
  yaw: number;
  scale: number;
  tree_pit: boolean;
}

export interface CityFurniturePlacement {
  kind:
    | "street_lamp"
    | "traffic_light"
    | "bus_shelter"
    | "bench"
    | "trash_bin"
    | "bollard"
    | "scooter"
    | "sedan"
    | "beach_umbrella"
    | "lifeguard_post";
  pos: [number, number, number];
  yaw: number;
}

export interface CityDecalPlacement {
  kind: "manhole" | "patch" | "sand_drift";
  pos: [number, number, number];
  yaw: number;
  scale: number;
}

export interface CityAabb {
  id: string;
  min_x: number;
  max_x: number;
  min_z: number;
  max_z: number;
  max_y: number;
}

export interface CityBookmark {
  id: string;
  label: string;
  pos: [number, number, number];
  target: [number, number, number];
}

export interface CityManifest {
  schema: string;
  slice_name: string;
  core_bounds_gltf: { x_min: number; x_max: number; z_min: number; z_max: number };
  stats: Record<string, number>;
  chunks: Array<{
    chunk_id: string;
    is_core: boolean;
    file: string;
    building_count: number;
    bounds_xz: [number, number, number, number];
  }>;
  roads: CityRoadRecord[];
  footways: Array<{ id: string; name: string; width_m: number; points_xz: [number, number][] }>;
  boardwalk_pts: [number, number, number][];
  flora: CityFloraPlacement[];
  furniture: CityFurniturePlacement[];
  decals: CityDecalPlacement[];
  collision_aabbs: CityAabb[];
  bookmarks: CityBookmark[];
}

export interface TerrainAndSdfData {
  coastline_xz: [number, number][];
  boardwalk_pts: [number, number, number][];
  grids: {
    core: { xs: number[]; zs: number[]; heights: number[][]; sdf: number[][] };
    macro: { xs: number[]; zs: number[]; heights: number[][]; sdf: number[][] };
  };
}
