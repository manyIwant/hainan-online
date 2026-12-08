/**
 * @hainan-online/hainan-core — City-Agnostic Cross-City Player State (Save Schema v2)
 *
 * Ensures that moving from Sanya Online to any future federated city module
 * (Haikou, Danzhou, Wenchang, or synthetic test modules) preserves player identity,
 * appearance, inventory, settings, global progression, vehicle, time, and multiplayer hook
 * without hardcoding Sanya-specific state into the global player record.
 */

import type { GeoPoint, Vec3 } from "../geo-engine/index";

export interface PlayerAppearance {
  archetypeId: string; // e.g., "hainan-core:r4_char_player"
  skinToneHex: string;
  shirtPalette: string;
  accessoryIds: string[];
}

export interface InventoryItemV2 {
  id: string;
  originCityId: string;
  name: string;
  category: "supply" | "food" | "souvenir" | "ticket" | "key_item";
  count: number;
}

export interface CityScopedProgress {
  cityId: string;
  discoveredPois: string[];
  codexEntries: string[];
  quests: Array<{ id: string; status: string; stepsDone: boolean[] }>;
  customFlags: Record<string, string | number | boolean>;
}

export interface MultiplayerSessionHook {
  mode: "offline_local" | "online_federated";
  endpointUrl: string | null; // replaceable; never hardcode temporary proxy URLs
  sessionId: string | null;
  lastSyncedIso: string | null;
}

export interface CrossCityPlayerStateV2 {
  schemaVersion: "hainan-core.player-state/2.0";
  playerId: string;
  displayName: string;
  currentCityId: string;
  worldGeo: GeoPoint;
  worldLocalPos: Vec3;
  yawRad: number;
  appearance: PlayerAppearance;
  moneyCny: number;
  energy: number;
  mood: number;
  xp: number;
  dayNumber: number;
  worldHour: number;
  weatherPreset: string;
  activeVehicle: {
    assetId: string;
    kind: string;
    cityOriginId: string;
  } | null;
  inventory: InventoryItemV2[];
  settings: {
    qualityTier: "cinematic" | "balanced" | "performance";
    audioVolume: number;
    audioMuted: boolean;
    trafficDensity: number;
    npcDensity: number;
  };
  cityProgress: Record<string, CityScopedProgress>;
  multiplayer: MultiplayerSessionHook;
  savedAtIso: string;
}

export function createDefaultPlayerState(initialCityId = "sanya"): CrossCityPlayerStateV2 {
  return {
    schemaVersion: "hainan-core.player-state/2.0",
    playerId: "local_traveler_001",
    displayName: "海岛旅人",
    currentCityId: initialCityId,
    worldGeo: { lat: 18.2491, lon: 109.5021, alt: 2.08 },
    worldLocalPos: { x: 170.0, y: 2.08, z: -451.0 },
    yawRad: 0.25,
    appearance: {
      archetypeId: "hainan-core:r4_char_player",
      skinToneHex: "#d9a98b",
      shirtPalette: "coastal_linen_white",
      accessoryIds: ["camera_strap", "daypack_teal"],
    },
    moneyCny: 260,
    energy: 95,
    mood: 100,
    xp: 0,
    dayNumber: 1,
    worldHour: 9.0,
    weatherPreset: "noon",
    activeVehicle: null,
    inventory: [
      { id: "camera_body", originCityId: "hainan-core", name: "便携微单相机", category: "supply", count: 1 },
      { id: "hainan_transit_card", originCityId: "hainan-core", name: "海南全岛通交通卡", category: "ticket", count: 1 },
    ],
    settings: {
      qualityTier: "balanced",
      audioVolume: 0.55,
      audioMuted: false,
      trafficDensity: 0.85,
      npcDensity: 0.85,
    },
    cityProgress: {},
    multiplayer: {
      mode: "offline_local",
      endpointUrl: null,
      sessionId: null,
      lastSyncedIso: null,
    },
    savedAtIso: new Date().toISOString(),
  };
}

/** Ensures a city's isolated progress bucket exists without touching other cities' data. */
export function ensureCityProgress(state: CrossCityPlayerStateV2, cityId: string): CityScopedProgress {
  if (!state.cityProgress[cityId]) {
    state.cityProgress[cityId] = {
      cityId,
      discoveredPois: [],
      codexEntries: [],
      quests: [],
      customFlags: {},
    };
  }
  return state.cityProgress[cityId];
}

export function serializePlayerStateV2(state: CrossCityPlayerStateV2): string {
  return JSON.stringify({ ...state, savedAtIso: new Date().toISOString() }, null, 2);
}

export function deserializePlayerStateV2(raw: string): CrossCityPlayerStateV2 {
  const parsed = JSON.parse(raw) as CrossCityPlayerStateV2;
  if (parsed.schemaVersion !== "hainan-core.player-state/2.0") {
    throw new Error(`Unsupported player state schema: ${String((parsed as { schemaVersion?: unknown }).schemaVersion)}`);
  }
  return parsed;
}
