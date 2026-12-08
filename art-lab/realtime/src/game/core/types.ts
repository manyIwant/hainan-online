import * as THREE from "three";
import type { WeatherPreset } from "../../city/types";

export type CameraMode = "third_person" | "first_person" | "free" | "photo";

export type PlayerActionState =
  | "idle"
  | "walk"
  | "jog"
  | "sit"
  | "interact"
  | "drive"
  | "photo"
  | "bus_passenger"
  | "yacht_passenger";

export type FidelityTier = "G0" | "G1" | "G2" | "G3" | "G4";

export type VehicleKind = "sedan" | "suv" | "scooter" | "bicycle" | "bus" | "yacht";

export type SimLodTier = "S0" | "S1" | "S2" | "S3";

export type QualityTier = "low" | "standard" | "high";

export type SurfaceMaterial = "asphalt" | "paver" | "sand" | "wood" | "grass" | "interior_tile";

export interface ShopItemDef {
  id: string;
  name: string;
  price: number;
  energyGain: number;
  moodGain: number;
  category: "drink" | "food" | "souvenir" | "supply";
  desc: string;
}

export interface InteriorDef {
  id: "yefeng_convenience" | "haifeng_cafe" | "qingbuliang_eatery" | "residence_lobby";
  name: string;
  subtitle: string;
  fidelityTier: FidelityTier;
  center: [number, number, number]; // world [x, baseY, z]
  yaw: number;                      // facing direction of entrance
  width: number;
  depth: number;
  height: number;
  openHour: number;
  closeHour: number;
  doorPos: [number, number, number];
  insideAnchor: [number, number, number];
  counterPos: [number, number, number];
  seatPositions: Array<{ pos: [number, number, number]; yaw: number }>;
  clerkName: string;
  clerkRole: string;
  clerkGreeting: string;
  items: ShopItemDef[];
  themeColor: string;
  accentColor: string;
}

export interface Interactable {
  id: string;
  kind:
    | "door"
    | "shop_counter"
    | "seat"
    | "vehicle"
    | "bus_stop"
    | "bus_board"
    | "yacht_board"
    | "npc"
    | "plaque"
    | "residence_rest"
    | "coconut_stall"
    | "photo_spot";
  label: string;
  hint: string;
  pos: THREE.Vector3;
  radius: number;
  priority?: number;
  payload?: Record<string, unknown>;
  onInteract: () => void;
}

export interface PhotoRecord {
  id: string;
  title: string;
  location: string;
  hour: number;
  weather: WeatherPreset;
  focalMm: number;
  score: number;
  subjectTag: string;
  dataUrl: string;
  timestampIso: string;
}

export interface PoiDef {
  id: string;
  name: string;
  district: string;
  category: "landmark" | "architecture" | "flora" | "coast" | "interior" | "expansion";
  pos: [number, number, number];
  radius: number;
  summary: string;
  codexNote: string;
  photoSubjectTag: string;
}

export interface QuestStep {
  id: string;
  desc: string;
  done: boolean;
}

export interface QuestDef {
  id: string;
  career: "photographer" | "tour_guide" | "delivery" | "ecology_survey";
  careerLabel: string;
  title: string;
  summary: string;
  rewardMoney: number;
  rewardXp: number;
  status: "available" | "active" | "completed";
  steps: QuestStep[];
  targetPos?: [number, number, number];
  meta?: Record<string, unknown>;
}

export interface DynamicEventState {
  id: string;
  title: string;
  category: "weather" | "commerce" | "market" | "music" | "transit";
  active: boolean;
  locationName: string;
  pos: [number, number, number];
  description: string;
  startedHour: number;
}

export interface BusStopDef {
  id: string;
  name: string;
  pos: [number, number, number];
  yaw: number;
  routeIndex: number;
}

export interface BusLiveStatus {
  routeName: string;
  pos: [number, number, number];
  speedKmh: number;
  currentStopName: string;
  nextStopName: string;
  isDwelling: boolean;
  etasSec: Record<string, number>;
}

export interface CitizenScheduleSlot {
  startHour: number;
  endHour: number;
  activity:
    | "sleep_home"
    | "commute"
    | "work_shop"
    | "stroll_beach"
    | "shop_visit"
    | "cafe_relax"
    | "park_rest"
    | "listen_music"
    | "rain_shelter";
  targetPos: [number, number, number];
  interiorId?: InteriorDef["id"];
}

export interface CitizenProfile {
  id: string;
  name: string;
  occupation: string;
  district: string;
  homePos: [number, number, number];
  workPos: [number, number, number];
  shirtColor: string;
  pantsColor: string;
  skinTone: string;
  hasHat: boolean;
  umbrellaColor: string;
  speedMps: number;
  greetings: string[];
  localTip: string;
  schedule: CitizenScheduleSlot[];
}

export interface InventoryItem {
  id: string;
  name: string;
  count: number;
  category: ShopItemDef["category"];
}

export interface GameSettings {
  quality: QualityTier;
  trafficDensity: number; // 0.4 .. 1.0
  npcDensity: number;     // 0.4 .. 1.0
  audioVolume: number;    // 0.0 .. 1.0
  audioMuted: boolean;
  timeScale: number;      // game minutes per real second (0 = paused clock)
  showHud: boolean;
}

export interface SaveDataV1 {
  version: 1;
  savedAtIso: string;
  dayNumber: number;
  hour: number;
  weather: WeatherPreset;
  playerPos: [number, number, number];
  playerYaw: number;
  activeInteriorId: InteriorDef["id"] | null;
  money: number;
  energy: number;
  mood: number;
  xp: number;
  inventory: InventoryItem[];
  discoveredPois: string[];
  codexEntries: string[];
  photos: PhotoRecord[];
  quests: Array<{ id: string; status: QuestDef["status"]; stepsDone: boolean[] }>;
  npcMetCount: Record<string, number>;
  restCount: number;
  playTimeSec: number;
  travelLog?: Array<{ day: number; hour: number; text: string }>;
  settings: GameSettings;
}

export interface ExpansionSectorData {
  sector_id: string;
  district: string;
  bounds_xz: [number, number, number, number];
  center_xz: [number, number];
  road_ids: string[];
  collision_aabbs: Array<{ id: string; min_x: number; max_x: number; min_z: number; max_z: number; max_y: number }>;
  trees: Array<{ kind: "palm" | "banyan" | "terminalia"; pos: [number, number, number]; yaw: number }>;
  lamps: Array<{ pos: [number, number, number]; yaw: number }>;
  building_count: number;
}

export interface ExpansionDataset {
  schema: string;
  region_name: string;
  bounds_gltf_m: { x_min: number; x_max: number; z_min: number; z_max: number };
  urban_land_km2: number;
  total_explorable_km2: number;
  total_sectors: number;
  total_expansion_buildings: number;
  total_expansion_roads: number;
  total_expansion_trees: number;
  total_expansion_lamps: number;
  sectors: ExpansionSectorData[];
  roads: Array<{ id: string; name: string; highway: string; width_m: number; sidewalk_m: number; points_xz: [number, number][] }>;
  pois: Array<{ id: string; name: string; district: string; pos: [number, number, number]; desc: string }>;
}
