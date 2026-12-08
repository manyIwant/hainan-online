import type { DynamicEventState, InteriorDef, PhotoRecord, PoiDef, QuestDef } from "./types";
import type { WeatherPreset } from "../../city/types";

export interface GameEventMap {
  "time:hourChanged": { day: number; hour: number };
  "weather:changed": { weather: WeatherPreset; isRaining: boolean };
  "player:enteredInterior": { interior: InteriorDef };
  "player:exitedInterior": { interiorId: InteriorDef["id"] };
  "player:vehicleChanged": { vehicleKind: string | null; label: string };
  "economy:changed": { money: number; delta: number; reason: string };
  "status:changed": { energy: number; mood: number; xp: number };
  "poi:discovered": { poi: PoiDef };
  "photo:captured": { photo: PhotoRecord };
  "quest:updated": { quest: QuestDef; message: string };
  "event:changed": { event: DynamicEventState };
  "npc:dialogue": { npcId: string; name: string; role: string; text: string; tip?: string };
  "bus:arrived": { stopName: string };
  "save:completed": { savedAtIso: string; source: string };
  "toast:show": { text: string; tone?: "info" | "success" | "warn" };
}

type Handler<T> = (payload: T) => void;

export class GameEventBus {
  private listeners = new Map<keyof GameEventMap, Set<Handler<unknown>>>();

  on<K extends keyof GameEventMap>(event: K, fn: Handler<GameEventMap[K]>): () => void {
    let set = this.listeners.get(event);
    if (!set) {
      set = new Set();
      this.listeners.set(event, set);
    }
    set.add(fn as Handler<unknown>);
    return () => set?.delete(fn as Handler<unknown>);
  }

  emit<K extends keyof GameEventMap>(event: K, payload: GameEventMap[K]): void {
    const set = this.listeners.get(event);
    if (!set) return;
    for (const fn of set) {
      try {
        (fn as Handler<GameEventMap[K]>)(payload);
      } catch (err) {
        console.error(`[EventBus] listener error on ${String(event)}:`, err);
      }
    }
  }

  clear(): void {
    this.listeners.clear();
  }
}
