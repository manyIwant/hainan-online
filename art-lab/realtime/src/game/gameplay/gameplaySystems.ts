import * as THREE from "three";
import type { WeatherPreset } from "../../city/types";
import type { DynamicEventState, PhotoRecord, PoiDef, QuestDef } from "../core/types";
import type { WorldState } from "../core/worldState";
import type { GameEventBus } from "../core/eventBus";

export interface PhotoSettings {
  active: boolean;
  focalMm: number;   // 24, 35, 50, 85
  apertureF: number; // 1.8, 2.8, 5.6, 8.0
  exposureEv: number; // -0.6 .. +0.6
  showGrid: boolean;
}

export interface GameplaySystem {
  pois: PoiDef[];
  quests: QuestDef[];
  events: DynamicEventState[];
  photoSettings: PhotoSettings;
  acceptQuest: (questId: string) => boolean;
  capturePhoto: (
    renderer: THREE.WebGLRenderer,
    scene: THREE.Scene,
    camera: THREE.PerspectiveCamera,
    playerPos: THREE.Vector3
  ) => PhotoRecord;
  notifyShopVisit: (interiorId: string, itemId?: string) => void;
  notifyNpcTalk: (npcId: string) => void;
  notifyPlaqueRead: (plaqueId: string) => void;
  notifyBusRide: () => void;
  notifyYachtRide: () => void;
  triggerDynamicEvent: (eventId: string, active: boolean) => void;
  restoreQuestsFromSave: (saved: Array<{ id: string; status: QuestDef["status"]; stepsDone: boolean[] }>) => void;
  update: (
    dtSec: number,
    playerPos: THREE.Vector3,
    hour: number,
    weather: WeatherPreset,
    isRaining: boolean,
    onEventVisuals: { setMarket: (v: boolean) => void; setMusic: (v: boolean) => void }
  ) => void;
}

function buildPois(): PoiDef[] {
  return [
    {
      id: "poi_residence",
      name: "三亚湾海景公寓（住所）",
      district: "光明街东段",
      category: "interior",
      pos: [180.0, 2.1, -460.0],
      radius: 13,
      summary: "您在三亚湾的旅居起点，可随时入内休息、睡到次日清晨并保存进度。",
      codexNote: "光明街滨海居住区融合现代海景公寓与底层骑楼生活圈，步行三分钟可达三亚湾。",
      photoSubjectTag: "residence",
    },
    {
      id: "poi_yefeng_store",
      name: "椰风便利店（G4可进室内）",
      district: "光明街骑楼段",
      category: "interior",
      pos: [162.0, 2.1, -457.5],
      radius: 11,
      summary: "光明街日常补给站，供应冰镇青椰水、热椰丝包早餐与防晒用品。",
      codexNote: "三亚老街便利店与骑楼廊道无缝共生，清晨六点半即亮灯迎客。",
      photoSubjectTag: "qilou_shop",
    },
    {
      id: "poi_qingbuliang",
      name: "阿婆清补凉 · 海南食肆（G4可进室内）",
      district: "光明街南侧",
      category: "interior",
      pos: [162.0, 2.1, -428.5],
      radius: 11,
      summary: "地道海南清补凉、文昌鸡油饭与海鲜抱罗粉老店，同时也是热食配送取餐点。",
      codexNote: "清补凉以鲜榨老椰奶配十余种热带谷物水果，是北纬 18° 不可或缺的夏夜滋味。",
      photoSubjectTag: "hainan_food",
    },
    {
      id: "poi_haifeng_cafe",
      name: "海风咖啡馆（G4可进室内）",
      district: "三亚湾路口",
      category: "interior",
      pos: [56.0, 2.1, -441.5],
      radius: 12,
      summary: "面向三亚湾椰林的临街咖啡馆，供应海南兴隆手冲咖啡，也是热带骤雨时的避雨港湾。",
      codexNote: "海南兴隆咖啡始于二十世纪五十年代华侨农场，以炭焙焦香闻名。",
      photoSubjectTag: "coastal_cafe",
    },
    {
      id: "poi_guangming_banyan",
      name: "光明街大叶榕与骑楼长廊",
      district: "光明街核心",
      category: "flora",
      pos: [176.0, 2.1, -445.0],
      radius: 18,
      summary: "垂挂气生根的大叶榕与分层小叶榄仁交织成荫，是三亚最具生活烟火气的街景。",
      codexNote: "大叶榕（Ficus microcarpa）与小叶榄仁（Terminalia mantaly）共同构筑海南街道遮荫骨架。",
      photoSubjectTag: "tropical_street",
    },
    {
      id: "poi_coconut_stall",
      name: "三亚湾鲜椰摊与海滨市集",
      district: "三亚湾椰梦长廊",
      category: "coast",
      pos: [6.0, 2.1, -412.0],
      radius: 15,
      summary: "黎大哥经营的鲜砍金椰摊位，周末与傍晚会扩展为热闹的滨海热带市集。",
      codexNote: "海南金椰与青椰富含天然电解质，是三亚湾漫步途中的经典解暑饮品。",
      photoSubjectTag: "coconut_market",
    },
    {
      id: "poi_sanya_boardwalk",
      name: "三亚湾滨海木栈道与日落音乐台",
      district: "三亚湾海岸",
      category: "coast",
      pos: [-26.0, 1.3, -405.0],
      radius: 18,
      summary: "紧邻珊瑚沙滩与潮汐湿沙带的亲海木栈道，日落时分举办滨海原声音乐弹唱。",
      codexNote: "三亚湾海岸带呈现「骑楼街区→滨海大道→椰林草地→木栈道→干湿珊瑚沙→浅海」完整剖面。",
      photoSubjectTag: "sanya_beach",
    },
    {
      id: "poi_phoenix_view",
      name: "凤凰岛全景摄影观景点",
      district: "三亚湾海岸",
      category: "landmark",
      pos: [-36.0, 1.3, -408.0],
      radius: 22,
      summary: "正对凤凰岛五座流线塔楼与跨海拱桥的黄金机位，傍晚与夜晚灯光倒影尤为出彩。",
      codexNote: "凤凰岛塔楼（约99.8m）在日间呈珍珠白建筑体量，日落后启用渐变羽翼媒体立面。",
      photoSubjectTag: "phoenix_island",
    },
    {
      id: "poi_yacht_pier",
      name: "三亚湾观光游艇码头",
      district: "三亚湾浅海",
      category: "landmark",
      pos: [-52.0, 1.3, -397.0],
      radius: 15,
      summary: "伸入玉青色浅海的木质观光栈桥，可登船体验环凤凰岛海上航行。",
      codexNote: "浅海区因珊瑚砂底反射与 Beer-Lambert 光谱吸收，在正午呈现标志性的清透玉青色。",
      photoSubjectTag: "yacht_pier",
    },
    {
      id: "poi_bus_hub",
      name: "三亚 8 路滨海公交站",
      district: "光明街·三亚湾路",
      category: "architecture",
      pos: [148.0, 2.1, -440.5],
      radius: 14,
      summary: "真实环线运行的 8 路滨海观光公交停靠点，可查看实时到站时间并上车观城。",
      codexNote: "8 路公交串联凤凰岛、三亚湾椰梦长廊与光明街老城商圈，是本地人与游客共乘的城市动脉。",
      photoSubjectTag: "public_transit",
    },
    {
      id: "poi_jiefang_expansion",
      name: "解放路骑楼老城（~1.1km² 扩张区）",
      district: "解放路步行街片区",
      category: "expansion",
      pos: [430.0, 2.1, -482.0],
      radius: 45,
      summary: "沿光明街向东自然延展的解放路老城区，由 Round 3 流式分块管线无缝加载。",
      codexNote: "同源 OSM/Overture GIS 管线自动识别解放路 31 栋以上老城骑楼与连续商业路网。",
      photoSubjectTag: "expansion_jiefang",
    },
    {
      id: "poi_north_palm_expansion",
      name: "椰梦长廊北延段（~1.1km² 扩张区）",
      district: "三亚湾椰梦北延段",
      category: "expansion",
      pos: [10.0, 2.0, -560.0],
      radius: 45,
      summary: "沿三亚湾路向西北延伸的开阔椰林海岸公路，适合驾驶与滨海骑行。",
      codexNote: "22 公里椰梦长廊沿三亚湾弧形海岸舒展，是海南最长的滨海风光大道。",
      photoSubjectTag: "expansion_coast",
    },
  ];
}

function buildInitialQuests(): QuestDef[] {
  return [
    {
      id: "quest_photo_phoenix",
      career: "photographer",
      careerLabel: "城市摄影师",
      title: "北纬 18° · 凤凰岛与海湾光影",
      summary: "前往三亚湾海岸木栈道，使用专业摄影模式 (P) 拍摄一张构图达标的凤凰岛或滨海作品。",
      rewardMoney: 120,
      rewardXp: 150,
      status: "active",
      targetPos: [-36.0, 1.3, -408.0],
      steps: [
        { id: "reach_coast", desc: "抵达三亚湾木栈道观景点", done: false },
        { id: "shoot_photo", desc: "使用摄影模式 (P) 拍摄滨海或凤凰岛作品（评分 ≥ 70）", done: false },
      ],
    },
    {
      id: "quest_delivery_qingbuliang",
      career: "delivery",
      careerLabel: "骑楼鲜食配送",
      title: "阿婆清补凉 · 椰梦长廊急送",
      summary: "进入阿婆清补凉食肆取餐（购买或与吴兰阿婆对话），再送往三亚湾鲜椰摊交给黎大哥（雨天配送享额外小费）。",
      rewardMoney: 95,
      rewardXp: 120,
      status: "active",
      targetPos: [162.0, 2.1, -426.0],
      steps: [
        { id: "pickup_eatery", desc: "进入阿婆清补凉食肆与吴兰阿婆取餐", done: false },
        { id: "deliver_coconut", desc: "将冰爽清补凉送达三亚湾鲜椰摊黎大哥处", done: false },
      ],
    },
    {
      id: "quest_tour_guide",
      career: "tour_guide",
      careerLabel: "三亚湾旅游向导",
      title: "从南洋骑楼到海风咖啡的文化导览",
      summary: "研读光明街骑楼建筑志，走访海风咖啡馆与陈海涛交流，最后前往海边研读凤凰岛地标牌完成导览笔记。",
      rewardMoney: 110,
      rewardXp: 140,
      status: "available",
      targetPos: [170.5, 2.1, -457.5],
      steps: [
        { id: "read_qilou", desc: "在光明街阅读《海南南洋骑楼建筑志》", done: false },
        { id: "visit_cafe", desc: "进入海风咖啡馆并与陈海涛交流", done: false },
        { id: "read_phoenix", desc: "在三亚湾阅读《凤凰岛与三亚湾地标说明》", done: false },
      ],
    },
    {
      id: "quest_ecology_survey",
      career: "ecology_survey",
      careerLabel: "海滨生态调查",
      title: "热带滨海植物群落田野记录",
      summary: "实地考察光明街大叶榕/小叶榄仁带、三亚湾椰林植物说明牌，并乘 8 路公交或游艇完成一次移动观察。",
      rewardMoney: 105,
      rewardXp: 130,
      status: "available",
      targetPos: [12.0, 2.1, -418.0],
      steps: [
        { id: "read_flora", desc: "阅读《三亚湾热带滨海植物群落》生态牌", done: false },
        { id: "transit_observe", desc: "乘坐 8 路滨海公交或三亚湾观光游艇观察城市海岸带", done: false },
      ],
    },
  ];
}

export function createGameplaySystem(state: WorldState, bus: GameEventBus): GameplaySystem {
  const pois = buildPois();
  const quests = buildInitialQuests();

  const events: DynamicEventState[] = [
    {
      id: "ev_shop_hours",
      title: "光明街商铺早市营业中",
      category: "commerce",
      active: true,
      locationName: "光明街骑楼商业段",
      pos: [162, 2.1, -456],
      description: "椰风便利店、阿婆清补凉与海风咖啡馆已亮灯迎客，市民陆续前来采买早餐。",
      startedHour: 7.0,
    },
    {
      id: "ev_tropical_rain",
      title: "北纬 18° 热带阵雨来袭",
      category: "weather",
      active: false,
      locationName: "三亚湾全域",
      pos: [56, 2.1, -441],
      description: "突降热带午后阵雨！街道行人正跑往骑楼长廊与海风咖啡馆避雨，路面形成镜面积水。",
      startedHour: 15.0,
    },
    {
      id: "ev_weekend_market",
      title: "三亚湾滨海椰林市集",
      category: "market",
      active: false,
      locationName: "三亚湾鲜椰摊周边",
      pos: [6, 2.1, -412],
      description: "午后至傍晚海边椰林市集开张，增设鲜果与手工摊位，游客络绎不绝。",
      startedHour: 14.0,
    },
    {
      id: "ev_sunset_music",
      title: "三亚湾日落原声弹唱会",
      category: "music",
      active: false,
      locationName: "三亚湾木栈道音乐台",
      pos: [-25, 1.3, -405],
      description: "夕阳西下，木栈道海风音乐台亮起暖灯，吉他弹唱吸引周边游客驻足聆听。",
      startedHour: 17.5,
    },
    {
      id: "ev_bus_arrival",
      title: "8 路滨海观光公交准点运行",
      category: "transit",
      active: true,
      locationName: "光明街 ↔ 三亚湾路",
      pos: [148, 2.1, -440],
      description: "三亚 8 路环线正常运营中，可在「椰岛通」查看实时到站时间并随时上车。",
      startedHour: 6.5,
    },
  ];

  const photoSettings: PhotoSettings = {
    active: false,
    focalMm: 35,
    apertureF: 2.8,
    exposureEv: 0.0,
    showGrid: true,
  };

  function completeStep(questId: string, stepId: string, bonusMoney = 0, bonusNote = "") {
    const q = quests.find((x) => x.id === questId);
    if (!q || q.status === "completed") return;
    if (q.status === "available") q.status = "active";
    const step = q.steps.find((s) => s.id === stepId);
    if (!step || step.done) return;
    step.done = true;

    // Update next target marker for delivery quest
    if (questId === "quest_delivery_qingbuliang" && stepId === "pickup_eatery") {
      q.targetPos = [6.0, 2.1, -412.0];
    }

    const allDone = q.steps.every((s) => s.done);
    if (allDone) {
      q.status = "completed";
      const totalPay = q.rewardMoney + bonusMoney;
      state.adjustMoney(totalPay, `完成委托：${q.title}`);
      state.adjustVitals(5, 18, q.rewardXp);
      const note = bonusNote ? `（含${bonusNote} +¥${bonusMoney}）` : "";
      const msg = `委托完成「${q.title}」：获得 ¥${totalPay}${note} & ${q.rewardXp} XP！`;
      state.addLog(msg);
      bus.emit("quest:updated", { quest: q, message: msg });
      bus.emit("toast:show", { text: msg, tone: "success" });
    } else {
      const msg = `委托推进「${q.title}」：已完成「${step.desc}」`;
      state.addLog(msg);
      bus.emit("quest:updated", { quest: q, message: msg });
      bus.emit("toast:show", { text: msg, tone: "info" });
    }
  }

  function findNearestPoi(pos: THREE.Vector3): PoiDef {
    let best = pois[0];
    let bestD = Infinity;
    for (const p of pois) {
      const d = Math.hypot(pos.x - p.pos[0], pos.z - p.pos[2]);
      if (d < bestD) {
        bestD = d;
        best = p;
      }
    }
    return best;
  }

  let manualMarketOverride: boolean | null = null;
  let manualMusicOverride: boolean | null = null;

  return {
    pois,
    quests,
    events,
    photoSettings,
    acceptQuest(questId: string) {
      const q = quests.find((x) => x.id === questId);
      if (!q || q.status !== "available") return false;
      q.status = "active";
      state.addLog(`接受职业委托：${q.careerLabel} · ${q.title}`);
      bus.emit("quest:updated", { quest: q, message: `已接取「${q.title}」` });
      bus.emit("toast:show", { text: `已接取委托：${q.title}`, tone: "info" });
      return true;
    },
    capturePhoto(renderer, scene, camera, playerPos) {
      const nearest = findNearestPoi(playerPos);
      const look = new THREE.Vector3();
      camera.getWorldDirection(look);
      // Multi-landmark directional alignment scoring (blank walls score ~48-62; framed golden-hour landmarks earn 82-99!)
      const toPhoenix = new THREE.Vector3(-420 - camera.position.x, 28 - camera.position.y, -150 - camera.position.z).normalize();
      const phoenixDot = Math.max(0, look.dot(toPhoenix));
      const toNearestPoi = new THREE.Vector3(
        nearest.pos[0] - camera.position.x,
        Math.max(3.5, nearest.pos[1] + 2.5) - camera.position.y,
        nearest.pos[2] - camera.position.z
      ).normalize();
      const poiDot = Math.max(0, look.dot(toNearestPoi));
      const horizonBalance = 1.0 - Math.min(1.0, Math.abs(look.y) * 1.8); // penalize pointing straight at sky/asphalt
      const goldenBonus = (state.hour >= 17.2 && state.hour <= 19.2) || state.weather === "dusk" || state.weather === "post_rain" ? 16 : 6;
      const focalBonus = photoSettings.focalMm >= 35 && photoSettings.focalMm <= 85 ? 10 : 5;
      const subjectBonus = Math.round(Math.max(phoenixDot * 28, poiDot * 20) * (0.45 + 0.55 * horizonBalance));
      const score = Math.min(99, Math.max(38, 42 + goldenBonus + focalBonus + subjectBonus));

      // Render fresh crisp frame & downscale to 480x270 thumbnail for fast album storage!
      renderer.render(scene, camera);
      const srcCanvas = renderer.domElement;
      const thumb = document.createElement("canvas");
      thumb.width = 480;
      thumb.height = 270;
      const ctx = thumb.getContext("2d")!;
      ctx.drawImage(srcCanvas, 0, 0, thumb.width, thumb.height);
      const dataUrl = thumb.toDataURL("image/jpeg", 0.82);

      const subjectTag = phoenixDot > 0.45 && playerPos.x < 40 ? "phoenix_island" : nearest.photoSubjectTag;
      const photo: PhotoRecord = {
        id: `photo_${Date.now()}_${state.photos.length + 1}`,
        title: subjectTag === "phoenix_island" ? "三亚湾望凤凰岛" : `${nearest.name}掠影`,
        location: nearest.name,
        hour: Number(state.hour.toFixed(2)),
        weather: state.weather,
        focalMm: photoSettings.focalMm,
        score,
        subjectTag,
        dataUrl,
        timestampIso: new Date().toISOString(),
      };
      state.photos.unshift(photo);
      state.adjustVitals(0, 8, 25);
      state.addLog(`拍摄作品「${photo.title}」（${photo.focalMm}mm · 构图评分 ${photo.score}）。`);
      bus.emit("photo:captured", { photo });
      bus.emit("toast:show", { text: `已收录相册「${photo.title}」· 构图评分 ${photo.score}/100`, tone: "success" });

      if (score >= 70 && (subjectTag === "phoenix_island" || subjectTag === "sanya_beach" || playerPos.x < 65)) {
        completeStep("quest_photo_phoenix", "reach_coast");
        completeStep("quest_photo_phoenix", "shoot_photo");
      }
      return photo;
    },
    notifyShopVisit(interiorId: string) {
      if (interiorId === "qingbuliang_eatery") {
        completeStep("quest_delivery_qingbuliang", "pickup_eatery");
      } else if (interiorId === "haifeng_cafe") {
        completeStep("quest_tour_guide", "visit_cafe");
      }
    },
    notifyNpcTalk(npcId: string) {
      if (npcId === "npc_staff_qingbuliang") {
        completeStep("quest_delivery_qingbuliang", "pickup_eatery");
      } else if (npcId === "npc_staff_coconut") {
        const q = quests.find((x) => x.id === "quest_delivery_qingbuliang");
        if (q && q.steps[0].done && !q.steps[1].done) {
          const rainBonus = state.isRaining ? 40 : 0;
          completeStep("quest_delivery_qingbuliang", "deliver_coconut", rainBonus, rainBonus > 0 ? "雨天准时小费" : "");
        }
      } else if (npcId === "npc_staff_cafe") {
        completeStep("quest_tour_guide", "visit_cafe");
      }
    },
    notifyPlaqueRead(plaqueId: string) {
      state.codexEntries.add(plaqueId);
      if (plaqueId === "plaque_qilou") completeStep("quest_tour_guide", "read_qilou");
      if (plaqueId === "plaque_phoenix") completeStep("quest_tour_guide", "read_phoenix");
      if (plaqueId === "plaque_flora") completeStep("quest_ecology_survey", "read_flora");
    },
    notifyBusRide() {
      completeStep("quest_ecology_survey", "transit_observe");
    },
    notifyYachtRide() {
      completeStep("quest_ecology_survey", "transit_observe");
    },
    triggerDynamicEvent(eventId: string, active: boolean) {
      if (eventId === "ev_weekend_market") manualMarketOverride = active;
      if (eventId === "ev_sunset_music") manualMusicOverride = active;
      const ev = events.find((e) => e.id === eventId);
      if (ev) {
        ev.active = active;
        bus.emit("event:changed", { event: ev });
        if (active) {
          bus.emit("toast:show", { text: `城市动态事件：${ev.title}`, tone: "info" });
        }
      }
    },
    restoreQuestsFromSave(saved) {
      for (const s of saved) {
        const q = quests.find((x) => x.id === s.id);
        if (!q) continue;
        q.status = s.status;
        q.steps.forEach((st, idx) => {
          st.done = Boolean(s.stepsDone[idx]);
        });
      }
    },
    update(_dtSec, playerPos, hour, _weather, isRaining, onEventVisuals) {
      // 1. Discover POIs passively by real proximity
      for (const poi of pois) {
        if (state.discoveredPois.has(poi.id)) continue;
        const d = Math.hypot(playerPos.x - poi.pos[0], playerPos.z - poi.pos[2]);
        if (d <= poi.radius) {
          state.discoveredPois.add(poi.id);
          state.codexEntries.add(poi.id);
          state.adjustVitals(0, 6, 30);
          state.addLog(`发现三亚地标「${poi.name}」并收录至城市图鉴。`);
          bus.emit("poi:discovered", { poi });
          bus.emit("toast:show", { text: `发现地点：${poi.name}（+30 XP）`, tone: "success" });
        }
      }
      // Check photo quest reach_coast step
      if (playerPos.x < 10 && playerPos.z > -435 && playerPos.z < -365) {
        completeStep("quest_photo_phoenix", "reach_coast");
      }

      // 2. Drive Dynamic World Events from live clock & weather!
      const h = ((hour % 24) + 24) % 24;
      const setEv = (id: string, active: boolean) => {
        const ev = events.find((x) => x.id === id);
        if (ev && ev.active !== active) {
          ev.active = active;
          ev.startedHour = Number(h.toFixed(2));
          bus.emit("event:changed", { event: ev });
        }
      };

      setEv("ev_shop_hours", h >= 6.5 && h <= 22.5);
      setEv("ev_tropical_rain", isRaining);
      const marketOn = manualMarketOverride !== null ? manualMarketOverride : h >= 14.0 && h <= 20.5 && !isRaining;
      const musicOn = manualMusicOverride !== null ? manualMusicOverride : h >= 17.3 && h <= 19.8 && !isRaining;
      setEv("ev_weekend_market", marketOn);
      setEv("ev_sunset_music", musicOn);
      onEventVisuals.setMarket(marketOn);
      onEventVisuals.setMusic(musicOn);
    },
  };
}
