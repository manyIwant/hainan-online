import type { QuestDef, SaveDataV1 } from "../core/types";
import type { WorldState } from "../core/worldState";
import type { GameEventBus } from "../core/eventBus";

const STORAGE_KEY = "hainan_online_r3_living_save_v1";

export class SaveSystem {
  constructor(
    private readonly state: WorldState,
    private readonly bus: GameEventBus
  ) {}

  public hasSave(): boolean {
    try {
      return Boolean(window.localStorage.getItem(STORAGE_KEY));
    } catch {
      return false;
    }
  }

  public save(
    playerPos: [number, number, number],
    playerYaw: number,
    quests: QuestDef[],
    source = "manual"
  ): SaveDataV1 {
    const payload = this.state.toSaveData(playerPos, playerYaw, quests);
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    } catch (err) {
      // Fallback: strip photo dataUrls if storage quota exceeded
      const slim = { ...payload, photos: payload.photos.map((p) => ({ ...p, dataUrl: "" })) };
      try {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(slim));
      } catch {
        console.warn("[SaveSystem] localStorage unavailable:", err);
      }
    }
    this.bus.emit("save:completed", { savedAtIso: payload.savedAtIso, source });
    this.bus.emit("toast:show", { text: `进度已保存（第 ${payload.dayNumber} 天 · ¥${payload.money}）`, tone: "success" });
    return payload;
  }

  public load(): SaveDataV1 | null {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return null;
      const parsed = JSON.parse(raw) as SaveDataV1;
      if (!parsed || parsed.version !== 1) return null;
      return parsed;
    } catch {
      return null;
    }
  }

  public clear(): void {
    try {
      window.localStorage.removeItem(STORAGE_KEY);
    } catch {
      // ignore
    }
  }

  public exportJson(
    playerPos: [number, number, number],
    playerYaw: number,
    quests: QuestDef[]
  ): string {
    return JSON.stringify(this.state.toSaveData(playerPos, playerYaw, quests), null, 2);
  }
}
