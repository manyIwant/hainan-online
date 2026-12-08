import type { WeatherPreset } from "../../city/types";
import type {
  BusLiveStatus,
  Interactable,
  InteriorDef,
  ShopItemDef,
} from "../core/types";
import { formatClock, type WorldState } from "../core/worldState";
import type { GameEventBus } from "../core/eventBus";
import type { GameplaySystem } from "../gameplay/gameplaySystems";

export interface GameUiCallbacks {
  onStartNewGame: () => void;
  onContinueGame: () => void;
  onFreeExplore: () => void;
  onSetWeather: (w: WeatherPreset) => void;
  onSetHour: (h: number) => void;
  onTogglePhotoMode: (active?: boolean) => void;
  onCapturePhoto: () => void;
  onUpdatePhotoSettings: () => void;
  onBuyItem: (venueName: string, item: ShopItemDef, interiorId?: string) => void;
  onResidenceRest: (sleepToMorning: boolean) => void;
  onSaveGame: (source: string) => void;
  onAcceptQuest: (questId: string) => void;
  onTriggerEvent: (eventId: string, active: boolean) => void;
  onCycleCamera: () => void;
  onSettingsChanged: () => void;
  onBoardBus: () => void;
  onExitVehicle: () => void;
  onSetQualityTier?: (tier: "cinematic" | "balanced" | "performance") => void;
  getQualityTier?: () => "cinematic" | "balanced" | "performance";
  getLocalWorldSummary?: () => string;
}

export interface GameUiController {
  isMainMenuOpen: () => boolean;
  isPhoneOpen: () => boolean;
  isModalOpen: () => boolean;
  hideMainMenu: () => void;
  showMainMenu: (hasSave: boolean) => void;
  togglePhone: (force?: boolean, tab?: string) => void;
  openShopModal: (title: string, subtitle: string, clerkName: string, greeting: string, items: ShopItemDef[], interiorId?: string) => void;
  openResidenceModal: (greeting: string) => void;
  openDialogueModal: (name: string, role: string, text: string, tip?: string) => void;
  openPlaqueModal: (title: string, body: string) => void;
  closeModal: () => void;
  setPhotoModeUi: (active: boolean) => void;
  setCleanHud: (hidden: boolean) => void;
  updateHud: (params: {
    playerPos: [number, number, number];
    playerYaw: number;
    district: string;
    cameraMode: string;
    vehicleLabel: string | null;
    activeInteractable: Interactable | null;
    busStatus: BusLiveStatus;
    fps: number;
    lodCounts: Record<string, number>;
    activeSectors: number;
    totalSectors: number;
    roadsForMap: Array<[number, number][]>;
    interiorsForMap: Array<{ name: string; pos: [number, number] }>;
  }) => void;
  dispose: () => void;
}

const WEATHER_LABELS: Record<WeatherPreset, string> = {
  noon: "晴朗日光",
  overcast: "热带多云",
  dusk: "滨海日落",
  post_rain: "热带阵雨/雨后",
  night: "海湾夜景",
};

export function createGameUi(
  state: WorldState,
  gameplay: GameplaySystem,
  bus: GameEventBus,
  hasSaveInit: boolean,
  cb: GameUiCallbacks
): GameUiController {
  const el = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

  const mainMenu = el<HTMLDivElement>("main-menu");
  const btnContinue = el<HTMLButtonElement>("btn-menu-continue");
  const hudRoot = el<HTMLDivElement>("hud-root");
  const hudClock = el<HTMLSpanElement>("hud-clock");
  const hudWeather = el<HTMLSpanElement>("hud-weather");
  const hudDistrict = el<HTMLSpanElement>("hud-district");
  const hudMoney = el<HTMLSpanElement>("hud-money");
  const hudEnergy = el<HTMLSpanElement>("hud-energy");
  const hudMood = el<HTMLSpanElement>("hud-mood");
  const hudModeChip = el<HTMLSpanElement>("hud-mode-chip");
  const promptBox = el<HTMLDivElement>("interact-prompt");
  const promptLabel = el<HTMLSpanElement>("interact-label");
  const promptHint = el<HTMLSpanElement>("interact-hint");
  const toastStack = el<HTMLDivElement>("toast-stack");
  const minimapCanvas = el<HTMLCanvasElement>("minimap-canvas");
  const minimapCtx = minimapCanvas.getContext("2d")!;

  const phoneDrawer = el<HTMLDivElement>("phone-drawer");
  const phoneBody = el<HTMLDivElement>("phone-body");
  const phoneTabs = Array.from(document.querySelectorAll<HTMLButtonElement>(".phone-tab"));

  const modalOverlay = el<HTMLDivElement>("game-modal");
  const modalCard = el<HTMLDivElement>("game-modal-card");

  const photoHud = el<HTMLDivElement>("photo-hud");
  const photoGrid = el<HTMLDivElement>("photo-grid");
  const photoFocalLabel = el<HTMLSpanElement>("photo-focal-val");
  const photoExpLabel = el<HTMLSpanElement>("photo-exp-val");

  let activePhoneTab = "map";
  let phoneOpen = false;
  let modalOpen = false;
  let mainMenuOpen = true;
  let lastBusStatus: BusLiveStatus | null = null;
  let lastPlayerPos: [number, number, number] = [180, 2.1, -456];
  let lastMapRoads: Array<[number, number][]> = [];
  let lastMapInteriors: Array<{ name: string; pos: [number, number] }> = [];

  btnContinue.style.display = hasSaveInit ? "block" : "none";

  // Main menu actions
  el<HTMLButtonElement>("btn-menu-new").onclick = () => {
    hideMainMenu();
    cb.onStartNewGame();
  };
  btnContinue.onclick = () => {
    hideMainMenu();
    cb.onContinueGame();
  };
  el<HTMLButtonElement>("btn-menu-free").onclick = () => {
    hideMainMenu();
    cb.onFreeExplore();
  };

  // Phone tabs
  for (const t of phoneTabs) {
    t.onclick = () => {
      activePhoneTab = t.dataset.tab || "map";
      for (const b of phoneTabs) b.classList.toggle("active", b === t);
      renderPhoneBody();
    };
  }
  el<HTMLButtonElement>("btn-phone-close").onclick = () => togglePhone(false);

  // Photo mode controls
  el<HTMLButtonElement>("btn-photo-shutter").onclick = () => cb.onCapturePhoto();
  el<HTMLButtonElement>("btn-photo-exit").onclick = () => cb.onTogglePhotoMode(false);
  el<HTMLButtonElement>("btn-photo-grid").onclick = () => {
    gameplay.photoSettings.showGrid = !gameplay.photoSettings.showGrid;
    photoGrid.style.display = gameplay.photoSettings.showGrid ? "block" : "none";
  };
  for (const fb of Array.from(document.querySelectorAll<HTMLButtonElement>("[data-focal]"))) {
    fb.onclick = () => {
      gameplay.photoSettings.focalMm = Number(fb.dataset.focal || 35);
      photoFocalLabel.textContent = `${gameplay.photoSettings.focalMm}mm`;
      cb.onUpdatePhotoSettings();
    };
  }
  const expSlider = el<HTMLInputElement>("photo-exp-slider");
  expSlider.oninput = () => {
    gameplay.photoSettings.exposureEv = Number(expSlider.value);
    photoExpLabel.textContent = `${gameplay.photoSettings.exposureEv >= 0 ? "+" : ""}${gameplay.photoSettings.exposureEv.toFixed(1)} EV`;
    cb.onUpdatePhotoSettings();
  };

  // Subscribe to toasts
  bus.on("toast:show", ({ text, tone }) => {
    const div = document.createElement("div");
    div.className = `toast-item ${tone || "info"}`;
    div.textContent = text;
    toastStack.appendChild(div);
    setTimeout(() => {
      div.style.opacity = "0";
      setTimeout(() => div.remove(), 350);
    }, 3400);
    while (toastStack.children.length > 4) toastStack.firstElementChild?.remove();
  });

  function hideMainMenu() {
    mainMenuOpen = false;
    mainMenu.classList.add("hidden");
  }
  function showMainMenu(hasSave: boolean) {
    mainMenuOpen = true;
    btnContinue.style.display = hasSave ? "block" : "none";
    mainMenu.classList.remove("hidden");
  }

  function closeModal() {
    modalOpen = false;
    modalOverlay.classList.add("hidden");
  }
  modalOverlay.onclick = (e) => {
    if (e.target === modalOverlay) closeModal();
  };

  function openShopModal(
    title: string,
    subtitle: string,
    clerkName: string,
    greeting: string,
    items: ShopItemDef[],
    interiorId?: string
  ) {
    modalOpen = true;
    modalOverlay.classList.remove("hidden");
    modalCard.innerHTML = `
      <div class="modal-hdr">
        <div>
          <div class="modal-title">${title}</div>
          <div class="modal-sub">${subtitle} · 当前海岛币：<b>¥${state.money}</b></div>
        </div>
        <button class="modal-x" id="m-close">✕</button>
      </div>
      <div class="npc-quote"><b>${clerkName}</b>：「${greeting}」</div>
      <div class="shop-grid">
        ${items
          .map(
            (it) => `
          <div class="shop-row">
            <div>
              <div class="shop-name">${it.name}</div>
              <div class="shop-desc">${it.desc}（精力 +${it.energyGain} · 心情 +${it.moodGain}）</div>
            </div>
            <button class="act-btn" data-buy="${it.id}">购买 ¥${it.price}</button>
          </div>`
          )
          .join("")}
      </div>
    `;
    modalCard.querySelector<HTMLButtonElement>("#m-close")!.onclick = closeModal;
    modalCard.querySelectorAll<HTMLButtonElement>("[data-buy]").forEach((btn) => {
      btn.onclick = () => {
        const it = items.find((x) => x.id === btn.dataset.buy);
        if (it) {
          cb.onBuyItem(title, it, interiorId);
          // Refresh balance display
          openShopModal(title, subtitle, clerkName, greeting, items, interiorId);
        }
      };
    });
  }

  function openResidenceModal(greeting: string) {
    modalOpen = true;
    modalOverlay.classList.remove("hidden");
    modalCard.innerHTML = `
      <div class="modal-hdr">
        <div>
          <div class="modal-title">三亚湾海景公寓 · 玩家住所</div>
          <div class="modal-sub">第 ${state.dayNumber} 天 ${formatClock(state.hour)} · 精力 ${Math.round(state.energy)}% · 心情 ${Math.round(state.mood)}%</div>
        </div>
        <button class="modal-x" id="m-close">✕</button>
      </div>
      <div class="npc-quote"><b>周叔</b>：「${greeting}」</div>
      <div class="res-actions">
        <button class="act-btn primary" id="res-nap">小憩 2 小时（恢复精力 +35 & 自动存档）</button>
        <button class="act-btn primary" id="res-morning">安睡至次日清晨 08:00（全满恢复 & 自动存档）</button>
        <button class="act-btn" id="res-save">仅保存当前世界进度</button>
      </div>
      <div class="log-head">近期旅居日志</div>
      <div class="log-list">
        ${state.travelLog.slice(0, 6).map((l) => `<div class="log-row">D${l.day} ${formatClock(l.hour)} · ${l.text}</div>`).join("")}
      </div>
    `;
    modalCard.querySelector<HTMLButtonElement>("#m-close")!.onclick = closeModal;
    modalCard.querySelector<HTMLButtonElement>("#res-nap")!.onclick = () => {
      cb.onResidenceRest(false);
      closeModal();
    };
    modalCard.querySelector<HTMLButtonElement>("#res-morning")!.onclick = () => {
      cb.onResidenceRest(true);
      closeModal();
    };
    modalCard.querySelector<HTMLButtonElement>("#res-save")!.onclick = () => {
      cb.onSaveGame("residence");
      closeModal();
    };
  }

  function openDialogueModal(name: string, role: string, text: string, tip?: string) {
    modalOpen = true;
    modalOverlay.classList.remove("hidden");
    modalCard.innerHTML = `
      <div class="modal-hdr">
        <div>
          <div class="modal-title">${name}</div>
          <div class="modal-sub">${role}</div>
        </div>
        <button class="modal-x" id="m-close">✕</button>
      </div>
      <div class="npc-quote">${text}</div>
      ${tip ? `<div class="tip-box"><b>本地生活贴士：</b>${tip}</div>` : ""}
      <div style="text-align:right;margin-top:12px;"><button class="act-btn primary" id="m-ok">告别继续探索</button></div>
    `;
    modalCard.querySelector<HTMLButtonElement>("#m-close")!.onclick = closeModal;
    modalCard.querySelector<HTMLButtonElement>("#m-ok")!.onclick = closeModal;
  }

  function openPlaqueModal(title: string, body: string) {
    modalOpen = true;
    modalOverlay.classList.remove("hidden");
    modalCard.innerHTML = `
      <div class="modal-hdr">
        <div>
          <div class="modal-title">${title}</div>
          <div class="modal-sub">三亚城市人文与自然生态铭牌 · 已收录图鉴</div>
        </div>
        <button class="modal-x" id="m-close">✕</button>
      </div>
      <div class="npc-quote">${body}</div>
      <div style="text-align:right;margin-top:12px;"><button class="act-btn primary" id="m-ok">收下知识笔记</button></div>
    `;
    modalCard.querySelector<HTMLButtonElement>("#m-close")!.onclick = closeModal;
    modalCard.querySelector<HTMLButtonElement>("#m-ok")!.onclick = closeModal;
  }

  function renderPhoneBody() {
    if (!phoneOpen) return;
    if (activePhoneTab === "map") {
      phoneBody.innerHTML = `
        <div class="ph-sec-title">三亚湾 · 椰岛全域地图 (~1.11 km²)</div>
        <canvas id="phone-world-map" width="320" height="230" style="width:100%;border-radius:10px;border:1px solid rgba(255,255,255,0.14);background:#0c2233;"></canvas>
        <div class="ph-legend">
          <span><i style="background:#38e29d"></i>玩家</span>
          <span><i style="background:#3bb5ff"></i>8路公交</span>
          <span><i style="background:#ffbd4a"></i>G4可进室内</span>
          <span><i style="background:#ff6b6b"></i>委托目标</span>
        </div>
        <div class="ph-mini-list" style="max-height:170px;overflow-y:auto;">
          ${gameplay.pois
            .map((p) => `<div class="ph-row"><span>${state.discoveredPois.has(p.id) ? "✓" : "○"} ${p.name}</span><span class="muted">${p.district}</span></div>`)
            .join("")}
        </div>
      `;
      const mc = phoneBody.querySelector<HTMLCanvasElement>("#phone-world-map");
      if (mc) drawWorldMap(mc.getContext("2d")!, mc.width, mc.height);
    } else if (activePhoneTab === "quests") {
      phoneBody.innerHTML = `
        <div class="ph-sec-title">三亚原创职业与委托（经验 ${state.xp} XP）</div>
        ${gameplay.quests
          .map(
            (q) => `
          <div class="ph-card">
            <div class="ph-card-top">
              <span class="badge ${q.status}">${q.careerLabel} · ${q.status === "completed" ? "已完成" : q.status === "active" ? "进行中" : "可接取"}</span>
              <span class="reward">¥${q.rewardMoney}</span>
            </div>
            <div class="ph-card-title">${q.title}</div>
            <div class="ph-card-sub">${q.summary}</div>
            <div class="ph-steps">
              ${q.steps.map((s) => `<div class="${s.done ? "done" : ""}">${s.done ? "✓" : "•"} ${s.desc}</div>`).join("")}
            </div>
            ${q.status === "available" ? `<button class="act-btn small" data-accept="${q.id}">接取委托</button>` : ""}
          </div>`
          )
          .join("")}
      `;
      phoneBody.querySelectorAll<HTMLButtonElement>("[data-accept]").forEach((b) => {
        b.onclick = () => {
          cb.onAcceptQuest(b.dataset.accept!);
          renderPhoneBody();
        };
      });
    } else if (activePhoneTab === "bus") {
      const bs = lastBusStatus;
      phoneBody.innerHTML = `
        <div class="ph-sec-title">三亚 8 路滨海观光线 · 实时到站</div>
        <div class="ph-card">
          <div class="ph-card-title">${bs?.routeName ?? "三亚 8路"}</div>
          <div class="ph-card-sub" id="ph-bus-live-sub">状态：${bs?.isDwelling ? `正在【${bs.currentStopName}】上下客` : `行驶中（${bs?.speedKmh ?? 0} km/h）→ 下一站：${bs?.nextStopName ?? "-"}`}</div>
        </div>
        <div class="ph-mini-list" id="ph-bus-live-etas">
          ${Object.entries(bs?.etasSec ?? {})
            .map(([sid, sec]) => {
              const nameMap: Record<string, string> = {
                stop_guangming_east: "光明街东·海景公寓站",
                stop_guangming_qilou: "光明街骑楼商业站",
                stop_sanyabay_gate: "三亚湾路口·海风站",
                stop_coconut_promenade: "椰梦长廊观海站",
              };
              return `<div class="ph-row"><span>${nameMap[sid] || sid}</span><b>${sec <= 3 ? "即将进站" : `约 ${sec} 秒`}</b></div>`;
            })
            .join("")}
        </div>
        <div class="ph-sec-title" style="margin-top:12px;">动态城市事件</div>
        ${gameplay.events
          .map(
            (ev) => `
          <div class="ph-card">
            <div class="ph-card-top"><span class="badge ${ev.active ? "active" : "available"}">${ev.active ? "进行中" : "未触发"}</span><span class="muted">${ev.locationName}</span></div>
            <div class="ph-card-title">${ev.title}</div>
            <div class="ph-card-sub">${ev.description}</div>
          </div>`
          )
          .join("")}
      `;
    } else if (activePhoneTab === "photos") {
      phoneBody.innerHTML = `
        <div class="ph-sec-title">城市摄影作品集（${state.photos.length} 张）</div>
        <div style="margin-bottom:10px;"><button class="act-btn primary small" id="ph-open-cam">启动专业摄影模式 (P)</button></div>
        ${
          state.photos.length === 0
            ? `<div class="ph-card-sub">尚未拍摄照片。按 P 键可随时调整焦距、构图与曝光，记录三亚湾光影！</div>`
            : state.photos
                .map(
                  (ph) => `
              <div class="ph-photo-card">
                ${ph.dataUrl ? `<img src="${ph.dataUrl}" alt="${ph.title}"/>` : ""}
                <div class="ph-photo-meta">
                  <b>${ph.title}</b> · 评分 ${ph.score}/100<br/>
                  <span>${ph.location} · ${formatClock(ph.hour)} · ${ph.focalMm}mm · ${WEATHER_LABELS[ph.weather]}</span>
                </div>
              </div>`
                )
                .join("")
        }
      `;
      phoneBody.querySelector<HTMLButtonElement>("#ph-open-cam")!.onclick = () => {
        togglePhone(false);
        cb.onTogglePhotoMode(true);
      };
    } else if (activePhoneTab === "codex") {
      phoneBody.innerHTML = `
        <div class="ph-sec-title">三亚探索图鉴（已发现 ${state.discoveredPois.size}/${gameplay.pois.length}）</div>
        ${gameplay.pois
          .map((p) => {
            const found = state.discoveredPois.has(p.id);
            return `
              <div class="ph-card">
                <div class="ph-card-top"><span class="badge ${found ? "completed" : "available"}">${found ? "已收录" : "未探索"}</span><span class="muted">${p.district}</span></div>
                <div class="ph-card-title">${p.name}</div>
                <div class="ph-card-sub">${found ? p.codexNote : p.summary}</div>
              </div>`;
          })
          .join("")}
      `;
    } else if (activePhoneTab === "bag") {
      phoneBody.innerHTML = `
        <div class="ph-sec-title">随身物品与钱包（¥${state.money}）</div>
        <div class="ph-mini-list">
          ${state.inventory
            .map(
              (i) =>
                `<div class="ph-row"><span>${i.name} <b>×${i.count}</b></span>${
                  i.id !== "residence_key" && i.id !== "island_transit_card"
                    ? `<button class="act-btn small" style="padding:2px 8px;font-size:11px;" data-use="${i.id}">享用</button>`
                    : `<span class="muted">随身证件</span>`
                }</div>`
            )
            .join("")}
        </div>
        <div class="ph-sec-title" style="margin-top:12px;">天气与时段快速体验</div>
        <div class="ph-btn-grid">
          ${(["noon", "overcast", "dusk", "post_rain", "night"] as WeatherPreset[])
            .map((w) => `<button class="act-btn small ${state.weather === w ? "primary" : ""}" data-w="${w}">${WEATHER_LABELS[w]}</button>`)
            .join("")}
        </div>
        <div class="ph-sec-title" style="margin-top:12px;">旅行日志</div>
        <div class="log-list">
          ${state.travelLog.slice(0, 8).map((l) => `<div class="log-row">D${l.day} ${formatClock(l.hour)} · ${l.text}</div>`).join("")}
        </div>
      `;
      phoneBody.querySelectorAll<HTMLButtonElement>("[data-use]").forEach((b) => {
        b.onclick = () => {
          const id = b.dataset.use!;
          const idx = state.inventory.findIndex((x) => x.id === id);
          if (idx >= 0) {
            const item = state.inventory[idx];
            item.count -= 1;
            if (item.count <= 0) state.inventory.splice(idx, 1);
            state.adjustVitals(15, 12);
            bus.emit("toast:show", { text: `享用了 ${item.name}（精力 +15，心情 +12）`, tone: "success" });
            renderPhoneBody();
          }
        };
      });
      phoneBody.querySelectorAll<HTMLButtonElement>("[data-w]").forEach((b) => {
        b.onclick = () => {
          cb.onSetWeather(b.dataset.w as WeatherPreset);
          renderPhoneBody();
        };
      });
    } else {
      const curTier = cb.getQualityTier ? cb.getQualityTier() : "balanced";
      const lwInfo = cb.getLocalWorldSummary ? cb.getLocalWorldSummary() : "本地世界资源包已就绪";
      phoneBody.innerHTML = `
        <div class="ph-sec-title">系统设置 · 画质分级与本地世界</div>
        <div class="ph-card" style="margin-bottom:8px;">
          <div style="font-size:12px;color:#8de3c4;font-weight:700;">Project Local World 离线资源状态</div>
          <div style="font-size:11px;color:#cfe2ed;margin-top:3px;">${lwInfo}</div>
        </div>
        <div class="ph-row"><span>画面品质分级</span>
          <select id="set-quality">
            <option value="cinematic" ${curTier === "cinematic" ? "selected" : ""}>电影级 (Cinematic)</option>
            <option value="balanced" ${curTier === "balanced" ? "selected" : ""}>均衡默认 (Balanced)</option>
            <option value="performance" ${curTier === "performance" ? "selected" : ""}>流畅性能 (Performance)</option>
          </select>
        </div>
        <div class="ph-row"><span>环境时间流速</span>
          <select id="set-timescale">
            <option value="0" ${state.settings.timeScale === 0 ? "selected" : ""}>暂停时钟</option>
            <option value="1" ${state.settings.timeScale === 1 ? "selected" : ""}>标准 (1分/秒)</option>
            <option value="4" ${state.settings.timeScale === 4 ? "selected" : ""}>加速 (4分/秒)</option>
          </select>
        </div>
        <div class="ph-row"><span>城市车流与人流密度</span>
          <select id="set-density">
            <option value="0.5" ${state.settings.npcDensity <= 0.55 ? "selected" : ""}>轻量 (50%)</option>
            <option value="0.85" ${state.settings.npcDensity > 0.55 && state.settings.npcDensity <= 0.9 ? "selected" : ""}>标准 (85%)</option>
            <option value="1.0" ${state.settings.npcDensity > 0.9 ? "selected" : ""}>热闹 (100%)</option>
          </select>
        </div>
        <div class="ph-row"><span>空间音频</span>
          <button class="act-btn small" id="set-mute">${state.settings.audioMuted ? "已静音（点击开启）" : "已开启（点击静音）"}</button>
        </div>
        <div style="display:flex;gap:8px;margin-top:12px;flex-wrap:wrap;">
          <button class="act-btn primary small" id="set-save">立即保存进度</button>
          <button class="act-btn small" id="set-cam">切换 1P/3P/自由视角 (V)</button>
          <a class="act-btn small" href="/artlab2.html" target="_blank" style="text-decoration:none;display:inline-flex;align-items:center;">Art Lab 2.0 资产审查</a>
          <button class="act-btn small" id="set-menu">返回主菜单</button>
        </div>
      `;
      phoneBody.querySelector<HTMLSelectElement>("#set-quality")!.onchange = (e) => {
        const t = (e.target as HTMLSelectElement).value as "cinematic" | "balanced" | "performance";
        cb.onSetQualityTier?.(t);
        bus.emit("toast:show", { text: `画质已切换为：${t === "cinematic" ? "电影级" : t === "performance" ? "流畅性能" : "均衡默认"}`, tone: "info" });
      };
      phoneBody.querySelector<HTMLSelectElement>("#set-timescale")!.onchange = (e) => {
        state.settings.timeScale = Number((e.target as HTMLSelectElement).value);
        cb.onSettingsChanged();
      };
      phoneBody.querySelector<HTMLSelectElement>("#set-density")!.onchange = (e) => {
        const d = Number((e.target as HTMLSelectElement).value);
        state.settings.npcDensity = d;
        state.settings.trafficDensity = d;
        cb.onSettingsChanged();
      };
      phoneBody.querySelector<HTMLButtonElement>("#set-mute")!.onclick = () => {
        state.settings.audioMuted = !state.settings.audioMuted;
        cb.onSettingsChanged();
        renderPhoneBody();
      };
      phoneBody.querySelector<HTMLButtonElement>("#set-save")!.onclick = () => cb.onSaveGame("phone");
      phoneBody.querySelector<HTMLButtonElement>("#set-cam")!.onclick = () => cb.onCycleCamera();
      phoneBody.querySelector<HTMLButtonElement>("#set-menu")!.onclick = () => {
        togglePhone(false);
        showMainMenu(true);
      };
    }
  }

  function drawWorldMap(ctx: CanvasRenderingContext2D, W: number, H: number) {
    // Map covers X in [-90..560], Z in [-600..-140]
    const toPx = (x: number, z: number): [number, number] => [
      ((x + 90) / 650) * W,
      ((z + 600) / 460) * H,
    ];
    ctx.clearRect(0, 0, W, H);
    // Sea on left, land on right
    ctx.fillStyle = "#11486b";
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "#223340";
    ctx.beginPath();
    ctx.moveTo(toPx(-45, -600)[0], 0);
    ctx.lineTo(W, 0);
    ctx.lineTo(W, H);
    ctx.lineTo(toPx(50, -140)[0], H);
    ctx.closePath();
    ctx.fill();

    // Draw real GIS roads
    ctx.strokeStyle = "rgba(220,232,245,0.45)";
    ctx.lineWidth = 2;
    for (const r of lastMapRoads) {
      ctx.beginPath();
      r.forEach(([x, z], idx) => {
        const [px, py] = toPx(x, z);
        if (idx === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.stroke();
    }

    // Draw G4 Interiors
    ctx.fillStyle = "#ffbd4a";
    for (const it of lastMapInteriors) {
      const [px, py] = toPx(it.pos[0], it.pos[1]);
      ctx.fillRect(px - 3.5, py - 3.5, 7, 7);
    }

    // Active quest markers
    ctx.fillStyle = "#ff6b6b";
    for (const q of gameplay.quests) {
      if (q.status === "active" && q.targetPos) {
        const [px, py] = toPx(q.targetPos[0], q.targetPos[2]);
        ctx.beginPath();
        ctx.arc(px, py, 4.5, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Route 8 Bus
    if (lastBusStatus) {
      const [bx, by] = toPx(lastBusStatus.pos[0], lastBusStatus.pos[2]);
      ctx.fillStyle = "#3bb5ff";
      ctx.beginPath();
      ctx.arc(bx, by, 4.5, 0, Math.PI * 2);
      ctx.fill();
    }

    // Player
    const [ux, uy] = toPx(lastPlayerPos[0], lastPlayerPos[2]);
    ctx.fillStyle = "#38e29d";
    ctx.beginPath();
    ctx.arc(ux, uy, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }

  function drawMinimap(playerPos: [number, number, number], playerYaw: number, busStatus: BusLiveStatus) {
    const W = minimapCanvas.width;
    const H = minimapCanvas.height;
    const cx = W * 0.5;
    const cy = H * 0.5;
    const scale = 0.52; // px per meter (~135m radius radar)

    minimapCtx.clearRect(0, 0, W, H);
    minimapCtx.fillStyle = "rgba(13, 30, 44, 0.88)";
    minimapCtx.fillRect(0, 0, W, H);

    // Subtle coastline sea fill on West side
    const seaEdgeX = cx + (-32 - playerPos[0]) * scale;
    if (seaEdgeX > 0) {
      minimapCtx.fillStyle = "rgba(21, 98, 138, 0.72)";
      minimapCtx.fillRect(0, 0, Math.min(W, seaEdgeX), H);
    }

    // Roads
    minimapCtx.strokeStyle = "rgba(215, 226, 238, 0.52)";
    minimapCtx.lineWidth = 3;
    for (const r of lastMapRoads) {
      minimapCtx.beginPath();
      r.forEach(([x, z], i) => {
        const px = cx + (x - playerPos[0]) * scale;
        const py = cy + (z - playerPos[2]) * scale;
        if (i === 0) minimapCtx.moveTo(px, py);
        else minimapCtx.lineTo(px, py);
      });
      minimapCtx.stroke();
    }

    // G4 Interiors (amber squares)
    minimapCtx.fillStyle = "#ffbd4a";
    for (const it of lastMapInteriors) {
      const px = cx + (it.pos[0] - playerPos[0]) * scale;
      const py = cy + (it.pos[1] - playerPos[2]) * scale;
      minimapCtx.fillRect(px - 3, py - 3, 6, 6);
    }

    // Route 8 Bus (sky blue dot)
    {
      const px = cx + (busStatus.pos[0] - playerPos[0]) * scale;
      const py = cy + (busStatus.pos[2] - playerPos[2]) * scale;
      minimapCtx.fillStyle = "#3bb5ff";
      minimapCtx.beginPath();
      minimapCtx.arc(px, py, 4, 0, Math.PI * 2);
      minimapCtx.fill();
    }

    // Player heading triangle at center
    minimapCtx.save();
    minimapCtx.translate(cx, cy);
    minimapCtx.rotate(-playerYaw);
    minimapCtx.fillStyle = "#38e29d";
    minimapCtx.beginPath();
    minimapCtx.moveTo(0, -7);
    minimapCtx.lineTo(5, 6);
    minimapCtx.lineTo(-5, 6);
    minimapCtx.closePath();
    minimapCtx.fill();
    minimapCtx.restore();
  }

  function togglePhone(force?: boolean, tab?: string) {
    if (tab) {
      activePhoneTab = tab;
      for (const b of phoneTabs) b.classList.toggle("active", b.dataset.tab === tab);
    }
    phoneOpen = force !== undefined ? force : !phoneOpen;
    phoneDrawer.classList.toggle("hidden", !phoneOpen);
    if (phoneOpen) renderPhoneBody();
  }

  function setPhotoModeUi(active: boolean) {
    photoHud.classList.toggle("hidden", !active);
    photoGrid.style.display = active && gameplay.photoSettings.showGrid ? "block" : "none";
    hudRoot.classList.toggle("hidden", active || !state.settings.showHud);
  }

  function setCleanHud(hidden: boolean) {
    state.settings.showHud = !hidden;
    hudRoot.classList.toggle("hidden", hidden || gameplay.photoSettings.active);
  }

  let mapTick = 0;

  return {
    isMainMenuOpen: () => mainMenuOpen,
    isPhoneOpen: () => phoneOpen,
    isModalOpen: () => modalOpen,
    hideMainMenu,
    showMainMenu,
    togglePhone,
    openShopModal,
    openResidenceModal,
    openDialogueModal,
    openPlaqueModal,
    closeModal,
    setPhotoModeUi,
    setCleanHud,
    updateHud(p) {
      lastBusStatus = p.busStatus;
      lastPlayerPos = p.playerPos;
      lastMapRoads = p.roadsForMap;
      lastMapInteriors = p.interiorsForMap;

      hudClock.textContent = `D${state.dayNumber} · ${formatClock(state.hour)}`;
      hudWeather.textContent = WEATHER_LABELS[state.weather];
      hudDistrict.textContent = p.district;
      hudMoney.textContent = `¥${state.money}`;
      hudEnergy.textContent = `${Math.round(state.energy)}%`;
      hudMood.textContent = `${Math.round(state.mood)}%`;
      const camLabel = p.cameraMode === "third_person" ? "第三人称" : p.cameraMode === "first_person" ? "第一人称" : "自由镜头";
      hudModeChip.textContent = p.vehicleLabel ? `${p.vehicleLabel}（E 下车）` : `${camLabel} · 步行`;

      document.body.dataset.uiBlocked = mainMenuOpen || modalOpen ? "1" : "0";

      if (p.activeInteractable && !modalOpen && !mainMenuOpen && !gameplay.photoSettings.active) {
        promptBox.classList.remove("hidden");
        promptLabel.textContent = p.activeInteractable.label;
        promptHint.textContent = p.activeInteractable.hint;
      } else {
        promptBox.classList.add("hidden");
      }

      mapTick++;
      if (mapTick % 3 === 0) {
        drawMinimap(p.playerPos, p.playerYaw, p.busStatus);
        if (phoneOpen && activePhoneTab === "map") {
          const mc = phoneBody.querySelector<HTMLCanvasElement>("#phone-world-map");
          if (mc) drawWorldMap(mc.getContext("2d")!, mc.width, mc.height);
        } else if (phoneOpen && activePhoneTab === "bus") {
          const subEl = phoneBody.querySelector<HTMLElement>("#ph-bus-live-sub");
          const etasEl = phoneBody.querySelector<HTMLElement>("#ph-bus-live-etas");
          const bs = p.busStatus;
          if (subEl) {
            subEl.textContent = `状态：${bs.isDwelling ? `正在【${bs.currentStopName}】上下客` : `行驶中（${bs.speedKmh} km/h）→ 下一站：${bs.nextStopName}`}`;
          }
          if (etasEl) {
            const nameMap: Record<string, string> = {
              stop_guangming_east: "光明街东·海景公寓站",
              stop_guangming_qilou: "光明街骑楼商业站",
              stop_sanyabay_gate: "三亚湾路口·海风站",
              stop_coconut_promenade: "椰梦长廊观海站",
            };
            etasEl.innerHTML = Object.entries(bs.etasSec)
              .map(([sid, sec]) => `<div class="ph-row"><span>${nameMap[sid] || sid}</span><b>${sec <= 3 ? "即将进站" : `约 ${sec} 秒`}</b></div>`)
              .join("");
          }
        }
      }
    },
    dispose() {
      // DOM elements owned by living.html
    },
  };
}
