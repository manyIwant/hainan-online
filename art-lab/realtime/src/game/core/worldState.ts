import type { WeatherPreset } from "../../city/types";
import type {
  GameSettings,
  InteriorDef,
  InventoryItem,
  PhotoRecord,
  QuestDef,
  SaveDataV1,
} from "./types";
import { GameEventBus } from "./eventBus";

export class WorldState {
  public dayNumber = 1;
  public hour = 8.5; // Start fresh morning at 08:30 outside Sanya Bay Seaview Residence
  public weather: WeatherPreset = "noon";
  public isRaining = false;

  public money = 260; // Pure virtual in-game island currency (¥)
  public energy = 92; // 0..100
  public mood = 88;   // 0..100
  public xp = 0;

  public activeInteriorId: InteriorDef["id"] | null = null;
  public activeVehicleKind: string | null = null;
  public isSeated = false;

  public inventory: InventoryItem[] = [
    { id: "camera_body", name: "便携微单相机", count: 1, category: "supply" },
    { id: "island_card", name: "三亚公交一卡通", count: 1, category: "supply" },
  ];
  public discoveredPois = new Set<string>();
  public codexEntries = new Set<string>();
  public photos: PhotoRecord[] = [];
  public npcMetCount: Record<string, number> = {};
  public restCount = 0;
  public playTimeSec = 0;
  public travelLog: Array<{ hour: number; day: number; text: string }> = [
    { day: 1, hour: 8.5, text: "清晨抵达三亚湾海景公寓，开启「活着的海南」自由探索之旅。" },
  ];

  public settings: GameSettings = {
    quality: "standard",
    trafficDensity: 0.85,
    npcDensity: 0.85,
    audioVolume: 0.55,
    audioMuted: false,
    timeScale: 1.0, // 1 game minute per real second (~24 min full day cycle)
    showHud: true,
  };

  private lastBroadcastHourInt = 8;

  constructor(private readonly bus: GameEventBus) {}

  public resetNewGame(): void {
    this.dayNumber = 1;
    this.hour = 8.5;
    this.weather = "noon";
    this.isRaining = false;
    this.money = 260;
    this.energy = 92;
    this.mood = 88;
    this.xp = 0;
    this.activeInteriorId = null;
    this.activeVehicleKind = null;
    this.isSeated = false;
    this.inventory = [
      { id: "camera_body", name: "便携微单相机", count: 1, category: "supply" },
      { id: "island_card", name: "三亚公交一卡通", count: 1, category: "supply" },
    ];
    this.discoveredPois.clear();
    this.codexEntries.clear();
    this.photos = [];
    this.npcMetCount = {};
    this.restCount = 0;
    this.playTimeSec = 0;
    this.travelLog = [
      { day: 1, hour: 8.5, text: "清晨抵达三亚湾海景公寓，开启「活着的海南」自由探索之旅。" },
    ];
    this.lastBroadcastHourInt = 8;
  }

  public tickClock(dtSec: number): void {
    this.playTimeSec += dtSec;
    if (this.settings.timeScale <= 0) return;
    // timeScale = game minutes per real second -> hours = dtSec * timeScale / 60
    this.hour += (dtSec * this.settings.timeScale) / 60.0;
    if (this.hour >= 24.0) {
      this.hour -= 24.0;
      this.dayNumber += 1;
    }
    const hInt = Math.floor(this.hour);
    if (hInt !== this.lastBroadcastHourInt) {
      this.lastBroadcastHourInt = hInt;
      this.bus.emit("time:hourChanged", { day: this.dayNumber, hour: this.hour });
    }
    // Gentle natural energy decay when walking/exploring outdoors
    if (!this.isSeated) {
      this.energy = Math.max(15, this.energy - dtSec * 0.018);
    } else {
      this.energy = Math.min(100, this.energy + dtSec * 0.35);
      this.mood = Math.min(100, this.mood + dtSec * 0.2);
    }
  }

  public addLog(text: string): void {
    this.travelLog.unshift({ day: this.dayNumber, hour: Number(this.hour.toFixed(2)), text });
    if (this.travelLog.length > 40) this.travelLog.pop();
  }

  public adjustMoney(delta: number, reason: string): boolean {
    if (delta < 0 && this.money + delta < 0) {
      this.bus.emit("toast:show", { text: `海岛币不足（需 ¥${-delta}，当前 ¥${this.money}）`, tone: "warn" });
      return false;
    }
    this.money = Math.round(this.money + delta);
    this.bus.emit("economy:changed", { money: this.money, delta, reason });
    return true;
  }

  public adjustVitals(energyDelta: number, moodDelta: number, xpDelta = 0): void {
    this.energy = Math.max(0, Math.min(100, this.energy + energyDelta));
    this.mood = Math.max(0, Math.min(100, this.mood + moodDelta));
    this.xp += xpDelta;
    this.bus.emit("status:changed", { energy: this.energy, mood: this.mood, xp: this.xp });
  }

  public addItem(id: string, name: string, category: InventoryItem["category"], count = 1): void {
    const existing = this.inventory.find((it) => it.id === id);
    if (existing) existing.count += count;
    else this.inventory.push({ id, name, category, count });
  }

  public recordNpcMeet(npcId: string): number {
    const next = (this.npcMetCount[npcId] || 0) + 1;
    this.npcMetCount[npcId] = next;
    return next;
  }

  public toSaveData(
    playerPos: [number, number, number],
    playerYaw: number,
    quests: QuestDef[]
  ): SaveDataV1 {
    return {
      version: 1,
      savedAtIso: new Date().toISOString(),
      dayNumber: this.dayNumber,
      hour: Number(this.hour.toFixed(3)),
      weather: this.weather,
      playerPos: [Number(playerPos[0].toFixed(2)), Number(playerPos[1].toFixed(2)), Number(playerPos[2].toFixed(2))],
      playerYaw: Number(playerYaw.toFixed(4)),
      activeInteriorId: this.activeInteriorId,
      money: this.money,
      energy: Math.round(this.energy),
      mood: Math.round(this.mood),
      xp: this.xp,
      inventory: this.inventory.map((i) => ({ ...i })),
      discoveredPois: Array.from(this.discoveredPois),
      codexEntries: Array.from(this.codexEntries),
      // Cap persisted photo thumbnails to last 12 to keep localStorage lightweight
      photos: this.photos.slice(0, 12),
      quests: quests.map((q) => ({
        id: q.id,
        status: q.status,
        stepsDone: q.steps.map((s) => s.done),
      })),
      npcMetCount: { ...this.npcMetCount },
      restCount: this.restCount,
      playTimeSec: Math.round(this.playTimeSec),
      travelLog: this.travelLog.slice(0, 20),
      settings: { ...this.settings },
    };
  }

  public loadFromSaveData(save: SaveDataV1): void {
    this.dayNumber = save.dayNumber ?? 1;
    this.hour = save.hour ?? 8.5;
    this.weather = save.weather ?? "noon";
    this.isRaining = this.weather === "post_rain";
    this.activeInteriorId = save.activeInteriorId ?? null;
    this.money = save.money ?? 260;
    this.energy = save.energy ?? 90;
    this.mood = save.mood ?? 85;
    this.xp = save.xp ?? 0;
    this.inventory = Array.isArray(save.inventory) ? save.inventory : [];
    this.discoveredPois = new Set(save.discoveredPois || []);
    this.codexEntries = new Set(save.codexEntries || []);
    this.photos = Array.isArray(save.photos) ? save.photos : [];
    this.npcMetCount = { ...(save.npcMetCount || {}) };
    this.restCount = save.restCount ?? 0;
    this.playTimeSec = save.playTimeSec ?? 0;
    if (Array.isArray(save.travelLog) && save.travelLog.length > 0) {
      this.travelLog = save.travelLog.slice(0, 20);
    }
    if (save.settings) {
      this.settings = { ...this.settings, ...save.settings };
    }
    this.lastBroadcastHourInt = Math.floor(this.hour);
    this.addLog(`已恢复第 ${this.dayNumber} 天 ${formatClock(this.hour)} 的存档进度。`);
  }
}

export function formatClock(hour: number): string {
  const h = ((hour % 24) + 24) % 24;
  const hh = Math.floor(h);
  const mm = Math.floor((h - hh) * 60);
  return `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
}
