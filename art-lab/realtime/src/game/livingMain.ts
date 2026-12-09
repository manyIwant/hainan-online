import * as THREE from "three";
import { createLabRenderer } from "../core/renderer";
import { LabPerfSampler } from "../core/perf";
import type { CityAabb, CityManifest, TerrainAndSdfData, WeatherPreset } from "../city/types";
import { createMasterMaterialLibrary } from "../city/materials";
import { createAtmosphereSystem } from "../city/atmosphere";
import { createTerrainSystem } from "../city/terrain";
import { createOceanAndLandmarkSystem } from "../city/ocean";
import { createFloraAndStreetSystem } from "../city/floraAndStreet";
import { createCityChunkManager } from "../city/chunkManager";

import { GameEventBus } from "./core/eventBus";
import { WorldState } from "./core/worldState";
import { SaveSystem } from "./save/saveSystem";
import { createInteriorSystem } from "./interiors/interiorSystem";
import { createHeroUpgradesSystem } from "./world/heroUpgrades";
import { createFullSanyaWorldStreamer } from "./world/fullSanyaWorldStreamer";
import { createCharacterController } from "./player/characterController";
import { InteractionSystem } from "./player/interactionSystem";
import { createLaneGraph } from "./traffic/laneGraph";
import { createVehicleAndTrafficSystem } from "./traffic/vehicleSystem";
import { createNpcEcosystem } from "./npc/npcSystem";
import { createGameplaySystem } from "./gameplay/gameplaySystems";
import { createSpatialAudioSystem } from "./audio/audioSystem";
import { createGameUi } from "./ui/gameUi";
import {
  ensureLocalWorldPackReady,
  installThreeWebpUrlModifier,
  type LocalWorldStatus,
} from "./localWorld/localWorldCache";
import {
  preloadAllR35ArchAndInteriors,
  preloadAllR35Characters,
  preloadAllR35NatureAndStreet,
} from "./assets/r35AssetLibrary";
import {
  createSubstanceLightingController,
  type QualityTier,
} from "./rendering/substanceLighting";

async function bootLivingIsland(): Promise<void> {
  // 0. Project Local World: transparent WebP texture redirection + persistent Cache Storage / IndexedDB sync!
  installThreeWebpUrlModifier(THREE.DefaultLoadingManager);

  const appEl = document.getElementById("app")!;
  const loadingEl = document.getElementById("loading")!;
  const loadingMsg = document.getElementById("loading-msg")!;
  const setStatus = (msg: string) => {
    loadingMsg.textContent = msg;
  };

  setStatus("正在校验 Project Local World 本地世界资源包...");
  const localWorldRes = await ensureLocalWorldPackReady((_st, msg) => setStatus(msg));
  const localWorldStatus: LocalWorldStatus = localWorldRes.status;

  const urlParams = new URLSearchParams(window.location.search);
  const cleanUiParam = urlParams.get("clean") === "1";
  const autostartParam = urlParams.get("autostart") === "1" || cleanUiParam;
  const initWeather = (urlParams.get("weather") as WeatherPreset | null) || "noon";
  const initQuality = (urlParams.get("quality") as QualityTier | null) || "balanced";

  // 1. Renderer & Scene (inheriting Round 0/1/2 AgX @ 0.90 calibration!)
  const renderer = createLabRenderer(appEl);
  const canvas = renderer.domElement;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(56, window.innerWidth / window.innerHeight, 0.15, 4200);
  const perf = new LabPerfSampler(renderer);

  window.addEventListener("resize", () => {
    const w = window.innerWidth;
    const h = window.innerHeight;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    mats.wetnessUniforms.uViewportSize.value.set(w, h);
  });

  // 2. Load Round 2 GIS Foundation (read-only reuse, cached locally via Project Local World!)
  setStatus("正在加载三亚湾 GIS 城市数据与 Round 3.5 高精度 Blender 资产...");
  const [manifest, terrData] = await Promise.all([
    fetch("/art-lab/round2/data/city_manifest.json").then((r) => r.json()) as Promise<CityManifest>,
    fetch("/art-lab/round2/data/terrain_and_sdf.json").then((r) => r.json()) as Promise<TerrainAndSdfData>,
  ]);

  const palmWindTime = { value: 0 };
  const mats = createMasterMaterialLibrary(palmWindTime);
  const atmo = createAtmosphereSystem(scene, camera, renderer, mats);
  const csmSetup = (m: THREE.Material) => atmo.setupMaterial(m);

  // Round 3.5 Substance Lighting, Multi-Room Night Windows & 3 Quality Tiers!
  const substance = createSubstanceLightingController(scene, renderer, atmo, mats);
  substance.setQualityTier(initQuality);
  scene.add(substance.group);

  // Preload all 38 sculpted Blender R3.5 Meshopt GLBs in parallel before building world/interiors/NPCs!
  setStatus("正在加载 38 套高精度雕塑角色、车辆、骑楼、室内与热带植被...");
  await Promise.all([
    preloadAllR35Characters(csmSetup),
    preloadAllR35ArchAndInteriors(csmSetup),
    preloadAllR35NatureAndStreet(csmSetup),
  ]);

  // 3. Build Physical World Layer (Round 2 Core + Round 3.5 Sculpted Architecture, Interiors, Nature & ~1.1km² Expansion!)
  setStatus("正在构建三亚湾地形、海洋、骑楼街区与 4 座高精度可进室内...");
  const terrain = createTerrainSystem(terrData, mats, csmSetup);
  scene.add(terrain.group);

  const chunkMgr = createCityChunkManager(manifest, mats, csmSetup);
  // Filter out legacy boxy Round 2 parked sedans/scooters so only sculpted Blender R3.5 vehicles appear on streets!
  const r35FloraManifest: CityManifest = {
    ...manifest,
    furniture: manifest.furniture.filter((f) => f.kind !== "sedan" && f.kind !== "scooter"),
  };
  const [oceanSys, floraSys, heroSys, fullSanyaSys] = await Promise.all([
    createOceanAndLandmarkSystem(terrain, mats),
    createFloraAndStreetSystem(r35FloraManifest, terrain, mats, csmSetup),
    createHeroUpgradesSystem(manifest, terrain, mats, csmSetup),
    createFullSanyaWorldStreamer(mats, csmSetup),
    chunkMgr.loadAll(),
  ]);
  scene.add(oceanSys.group, floraSys.group, chunkMgr.group, heroSys.group, fullSanyaSys.group);

  await floraSys.deployBuildingProps(chunkMgr.acUnits, chunkMgr.solarHeaters, chunkMgr.waterTanks);

  const interiorSys = createInteriorSystem(mats, csmSetup);
  scene.add(interiorSys.group);

  // Round 4 AUTH-PERF-002 cure: connect quality tier changes to real frustum, prop/interior culling & outer tile radius!
  substance.onTierChange((tier) => {
    fullSanyaSys.setQualityTier(tier);
    camera.far = tier === "cinematic" ? 85000 : tier === "balanced" ? 45000 : 850;
    camera.updateProjectionMatrix();
    floraSys.group.traverse((o) => {
      if (o.name && /prop|ac|solar|tank|bin|bollard/i.test(o.name)) {
        o.visible = tier !== "performance";
      }
    });
    heroSys.group.visible = tier !== "performance";
  });

  // Clear any Round 2 street tree/prop instances overlapping the 4 new G4 Qilou footprints & arcades (keeps Round 2 code untouched!)
  {
    floraSys.group.updateMatrixWorld(true);
    const tmpM = new THREE.Matrix4();
    const tmpP = new THREE.Vector3();
    const tmpQ = new THREE.Quaternion();
    const tmpS = new THREE.Vector3();
    const clearanceZones = interiorSys.interiors.map((it) => {
      const d = it.def;
      const hw = d.width * 0.5 + 1.2;
      const hd = d.depth * 0.5 + 3.2; // covers building + 2.6m Qilou arcade + doorway step
      return { cx: d.center[0], cz: d.center[2], hw, hd };
    });
    floraSys.group.traverse((obj) => {
      if (obj instanceof THREE.InstancedMesh) {
        let dirty = false;
        for (let i = 0; i < obj.count; i++) {
          obj.getMatrixAt(i, tmpM);
          tmpM.decompose(tmpP, tmpQ, tmpS);
          const wx = tmpP.x + obj.position.x;
          const wz = tmpP.z + obj.position.z;
          for (const z of clearanceZones) {
            if (Math.abs(wx - z.cx) < z.hw && Math.abs(wz - z.cz) < z.hd) {
              tmpS.set(0, 0, 0);
              tmpM.compose(tmpP, tmpQ, tmpS);
              obj.setMatrixAt(i, tmpM);
              dirty = true;
              break;
            }
          }
        }
        if (dirty) obj.instanceMatrix.needsUpdate = true;
      }
    });
  }

  // Bake RainShelter using buildings + Qilou overhangs
  const shelterCasters = [...chunkMgr.shelterMeshes, interiorSys.group];
  atmo.bakeRainShelter(shelterCasters);

  // 4. Core State, Save, EventBus & Spatial Audio
  const bus = new GameEventBus();
  const state = new WorldState(bus);
  const saveSys = new SaveSystem(state, bus);
  const audio = createSpatialAudioSystem();
  const gameplay = createGameplaySystem(state, bus);

  // Unlock Web Audio smoothly on first user interaction
  const unlockOnce = () => {
    audio.unlock();
    window.removeEventListener("pointerdown", unlockOnce);
    window.removeEventListener("keydown", unlockOnce);
  };
  window.addEventListener("pointerdown", unlockOnce);
  window.addEventListener("keydown", unlockOnce);

  // 5. Player Character Controller & Unified Interaction System
  setStatus("正在初始化高精度角色系统、自主车流、8 路公交与市民生态...");
  const getAllAabbs = (): CityAabb[] => [
    ...manifest.collision_aabbs,
    ...interiorSys.allWallAabbs,
    ...heroSys.getActiveExpansionAabbs(),
  ];

  const player = createCharacterController(
    camera,
    canvas,
    terrain,
    getAllAabbs,
    (x, z) => Boolean(interiorSys.getInteriorAtPos(x, z)),
    csmSetup
  );
  scene.add(player.avatar.root);

  const interactions = new InteractionSystem();

  // 6. Living City Layer: GIS Lane Graph, 7-Type Sculpted Vehicle & Traffic System, 38 Stratified Citizens
  const laneGraph = createLaneGraph(manifest, heroSys.busStops);
  const vehicles = await createVehicleAndTrafficSystem(laneGraph, heroSys.busStops, terrain, bus, csmSetup);
  scene.add(vehicles.group);

  const npcs = createNpcEcosystem(terrain, state, bus, csmSetup);
  scene.add(npcs.group);

  // Helper to sync Atmosphere + Round 3.5 Substance Night Neutralizer with WorldState
  function applyWeatherPreset(w: WeatherPreset) {
    state.weather = w;
    state.isRaining = w === "post_rain";
    atmo.applyWeather(w);
    state.hour = atmo.currentHour;
    substance.applyNightAndSubstanceBalance(atmo.nightFactor, state.weather);
    bus.emit("weather:changed", { weather: w, isRaining: state.isRaining });
  }

  function setWorldHour(h: number) {
    state.hour = ((h % 24) + 24) % 24;
    atmo.setHour(state.hour, {
      overcast: state.weather === "overcast",
      rain: state.isRaining,
    });
    substance.applyNightAndSubstanceBalance(atmo.nightFactor, state.weather);
  }

  // 7. Wire UI Controller
  const mapRoads: Array<[number, number][]> = [
    ...manifest.roads.map((r) => r.points_xz),
    ...(heroSys.expansion?.roads.map((r) => r.points_xz) ?? []),
  ];
  const mapInteriors = interiorSys.interiors.map((i) => ({
    name: i.def.name,
    pos: [i.def.center[0], i.def.center[2]] as [number, number],
  }));

  const ui = createGameUi(state, gameplay, bus, saveSys.hasSave(), {
    onStartNewGame() {
      state.resetNewGame();
      applyWeatherPreset("noon");
      setWorldHour(8.5);
      player.setPose([170.0, 2.08, -451.0], 0.35, -0.04);
      bus.emit("toast:show", { text: "欢迎来到三亚湾！走进骑楼商铺或按 Tab 打开「椰岛通」开启旅程。", tone: "success" });
    },
    onContinueGame() {
      const saved = saveSys.load();
      if (!saved) return;
      state.loadFromSaveData(saved);
      gameplay.restoreQuestsFromSave(saved.quests);
      applyWeatherPreset(saved.weather);
      setWorldHour(saved.hour);
      player.setPose(saved.playerPos, saved.playerYaw, -0.05);
      audio.setVolume(state.settings.audioVolume, state.settings.audioMuted);
      bus.emit("toast:show", { text: `已继续第 ${saved.dayNumber} 天进度（¥${saved.money}）。`, tone: "success" });
    },
    onFreeExplore() {
      state.settings.timeScale = 1.0;
      applyWeatherPreset("noon");
      setWorldHour(11.0);
      bus.emit("toast:show", { text: "自由探索模式：无任务压力，尽情漫步、骑行、乘公交或拍照。", tone: "info" });
    },
    onSetWeather(w) {
      applyWeatherPreset(w);
    },
    onSetHour(h) {
      setWorldHour(h);
    },
    onTogglePhotoMode(force) {
      const next = force !== undefined ? force : !gameplay.photoSettings.active;
      gameplay.photoSettings.active = next;
      if (next) {
        player.setCameraMode("photo");
        updatePhotoCameraOptics();
      } else {
        camera.fov = 56;
        camera.updateProjectionMatrix();
        renderer.toneMappingExposure = 0.90;
        player.setCameraMode("third_person");
      }
      ui.setPhotoModeUi(next);
    },
    onCapturePhoto() {
      audio.playChime("photo");
      gameplay.capturePhoto(renderer, scene, camera, player.position);
    },
    onUpdatePhotoSettings() {
      updatePhotoCameraOptics();
    },
    onBuyItem(venueName, item, interiorId) {
      if (!state.adjustMoney(-item.price, `购买 ${item.name}`)) return;
      audio.playChime("cash");
      state.addItem(item.id, item.name, item.category, 1);
      state.adjustVitals(item.energyGain, item.moodGain, 15);
      state.addLog(`在${venueName}购买「${item.name}」（¥${item.price}）。`);
      bus.emit("toast:show", { text: `已购买 ${item.name}（精力 +${item.energyGain}，心情 +${item.moodGain}）`, tone: "success" });
      if (interiorId) gameplay.notifyShopVisit(interiorId, item.id);
    },
    onResidenceRest(sleepToMorning) {
      state.restCount++;
      if (sleepToMorning) {
        state.dayNumber += 1;
        state.energy = 100;
        state.mood = 96;
        applyWeatherPreset("noon");
        setWorldHour(8.0);
        state.addLog(`在三亚湾海景公寓安睡至第 ${state.dayNumber} 天清晨 08:00。`);
      } else {
        state.adjustVitals(35, 18, 10);
        setWorldHour(state.hour + 2.0);
        state.addLog("在公寓小憩 2 小时，精神焕发。");
      }
      saveSys.save([player.position.x, player.position.y, player.position.z], player.yaw, gameplay.quests, "residence_rest");
    },
    onSaveGame(source) {
      saveSys.save([player.position.x, player.position.y, player.position.z], player.yaw, gameplay.quests, source);
    },
    onAcceptQuest(questId) {
      gameplay.acceptQuest(questId);
    },
    onTriggerEvent(evId, active) {
      gameplay.triggerDynamicEvent(evId, active);
    },
    onCycleCamera() {
      player.cycleCameraMode();
    },
    onSettingsChanged() {
      audio.setVolume(state.settings.audioVolume, state.settings.audioMuted);
    },
    onBoardBus() {
      vehicles.boardBus();
      gameplay.notifyBusRide();
      audio.playChime("bus");
    },
    onExitVehicle() {
      exitAnyVehicle();
    },
    onSetQualityTier(tier) {
      substance.setQualityTier(tier);
    },
    getQualityTier() {
      return substance.qualityTier;
    },
    getLocalWorldSummary() {
      const onlineNow = navigator.onLine;
      const modeTxt = !onlineNow ? "离线本地运行中 (0 网络依赖)" : "在线已同步本地包";
      return `${modeTxt} · v${localWorldStatus.packVersion} · 已缓存 ${localWorldStatus.cachedFiles}/${localWorldStatus.totalFiles} 文件 (${(localWorldStatus.cachedBytes / (1024 * 1024)).toFixed(1)} MB)`;
    },
  });

  function updatePhotoCameraOptics() {
    // 35mm full-frame vertical FOV approximation: 24mm->74°, 35mm->54°, 50mm->39°, 85mm->24°
    const fovMap: Record<number, number> = { 24: 72, 35: 54, 50: 39, 85: 25 };
    camera.fov = fovMap[gameplay.photoSettings.focalMm] ?? 54;
    camera.updateProjectionMatrix();
    renderer.toneMappingExposure = Math.max(0.45, Math.min(1.45, 0.90 * Math.pow(2, gameplay.photoSettings.exposureEv * 0.6)));
  }

  function exitAnyVehicle() {
    if (vehicles.activePlayerVehicle) {
      const p = vehicles.exitVehicle();
      player.setVehicleOverride(false);
      if (p) player.setPose([p.x, p.y, p.z], player.yaw);
    } else if (vehicles.isRidingBus) {
      const p = vehicles.alightBus();
      player.setVehicleOverride(false);
      if (p) player.setPose([p.x, p.y, p.z], player.yaw);
    } else if (vehicles.isRidingYacht) {
      const p = vehicles.disembarkYacht();
      player.setVehicleOverride(false);
      if (p) player.setPose([p.x, p.y, p.z], player.yaw);
    }
  }

  // 8. Register All Real World Interactables (Doors, Counters, Seats, Vehicles, Bus, Yacht, Stall, Plaques, NPCs)
  for (const intr of interiorSys.interiors) {
    const def = intr.def;
    // Operable shop door
    interactions.register({
      id: `door_${def.id}`,
      kind: "door",
      label: `${def.name} · 开关店门`,
      hint: "按 E 开关门并自由走入室内",
      pos: new THREE.Vector3(...def.doorPos),
      radius: 2.8,
      priority: 1,
      onInteract() {
        const opened = interiorSys.toggleDoor(def.id);
        player.triggerInteractAnim();
        audio.playChime("interact");
        bus.emit("toast:show", { text: `${def.name}店门已${opened ? "打开" : "关闭"}`, tone: "info" });
      },
    });
    // Shop counter or Residence reception desk
    interactions.register({
      id: `counter_${def.id}`,
      kind: def.id === "residence_lobby" ? "residence_rest" : "shop_counter",
      label: def.id === "residence_lobby" ? "海景公寓前台（休息/存档）" : `${def.name} · 柜台消费`,
      hint: def.id === "residence_lobby" ? "按 E 休息、睡至清晨或保存进度" : `按 E 向${def.clerkName}点单购物`,
      pos: new THREE.Vector3(...def.counterPos),
      radius: 3.4,
      priority: 3,
      onInteract() {
        player.triggerInteractAnim();
        audio.playChime("interact");
        if (def.id === "residence_lobby") {
          ui.openResidenceModal(def.clerkGreeting);
        } else if (!interiorSys.isOpenAtHour(def, state.hour)) {
          bus.emit("toast:show", { text: `${def.name}目前非营业时段（营业 ${def.openHour}:00 - ${def.closeHour}:00）`, tone: "warn" });
        } else {
          gameplay.notifyShopVisit(def.id);
          ui.openShopModal(def.name, def.subtitle, def.clerkName, def.clerkGreeting, def.items, def.id);
        }
      },
    });
    // Sittable interior chairs/sofas
    def.seatPositions.forEach((sp, si) => {
      interactions.register({
        id: `seat_${def.id}_${si}`,
        kind: "seat",
        label: `${def.name} · 坐下休息`,
        hint: "按 E 落座（移动或再按 E 起身）",
        pos: new THREE.Vector3(...sp.pos),
        radius: 2.2,
        priority: 2,
        onInteract() {
          player.enterSeat(sp.pos, sp.yaw);
          state.isSeated = true;
          audio.playChime("interact");
          bus.emit("toast:show", { text: `已在${def.name}坐下休息，精力缓慢恢复中...`, tone: "info" });
        },
      });
    });
  }

  // Street & Coastal Sittable Benches
  for (const b of heroSys.benchSeats) {
    interactions.register({
      id: b.id,
      kind: "seat",
      label: `${b.label} · 坐下观景`,
      hint: "按 E 落座（移动即可起身）",
      pos: new THREE.Vector3(...b.pos),
      radius: 2.6,
      priority: 2,
      onInteract() {
        player.enterSeat(b.pos, b.yaw);
        state.isSeated = true;
        audio.playChime("interact");
      },
    });
  }

  // City Heritage & Ecology Plaques
  for (const pl of heroSys.plaques) {
    interactions.register({
      id: pl.id,
      kind: "plaque",
      label: `阅读：${pl.title}`,
      hint: "按 E 查阅城市知识并收录图鉴",
      pos: new THREE.Vector3(...pl.pos),
      radius: 3.0,
      priority: 2,
      onInteract() {
        player.triggerInteractAnim();
        audio.playChime("interact");
        gameplay.notifyPlaqueRead(pl.id);
        ui.openPlaqueModal(pl.title, pl.body);
      },
    });
  }

  // Coastal Coconut & Fruit Stall
  interactions.register({
    id: "interact_coconut_stall",
    kind: "coconut_stall",
    label: "三亚湾鲜椰摊 · 购买金椰/交付外卖",
    hint: "按 E 与黎大哥互动",
    pos: heroSys.coconutStallPos.clone(),
    radius: 4.0,
    priority: 3,
    onInteract() {
      player.triggerInteractAnim();
      audio.playChime("interact");
      gameplay.notifyNpcTalk("npc_staff_coconut");
      ui.openShopModal(
        "三亚湾鲜椰与热带鲜果摊",
        "现砍海南金椰 · 芒果切盘 · 滨海市集",
        "黎大哥",
        "刚摘的本地金椰现砍现喝！要是顺路带了阿婆清补凉来，直接交给我准没错！",
        [
          { id: "fresh_golden_coconut", name: "现砍三亚金椰", price: 15, energyGain: 24, moodGain: 20, category: "drink", desc: "清甜甘冽，三亚湾漫步灵魂饮品。" },
          { id: "fresh_mango_box", name: "现切台农芒果盒", price: 22, energyGain: 26, moodGain: 18, category: "food", desc: "阳光熟透的热带鲜果。" },
        ]
      );
    },
  });

  // 4 Player-Drivable Vehicles
  for (const v of vehicles.playerVehicles) {
    interactions.register({
      id: `interact_${v.id}`,
      kind: "vehicle",
      label: `驾驶：${v.label}`,
      hint: "按 E 上车驾驶（WASD 驾驶，Space 刹车，E 下车）",
      pos: v.pos.clone(),
      radius: 3.6,
      priority: 3,
      onInteract() {
        vehicles.enterVehicle(v.id);
        player.setVehicleOverride(true, v.pos, v.yaw, "drive");
        audio.playChime("interact");
        bus.emit("toast:show", { text: `已上车：${v.label}（WASD 驾驶，E 下车）`, tone: "info" });
      },
    });
  }

  // 4 Signed Route 8 Bus Stops
  for (const st of heroSys.busStops) {
    interactions.register({
      id: `interact_${st.id}`,
      kind: "bus_stop",
      label: `公交站牌：${st.name}`,
      hint: "按 E 查看 8 路实时到站信息",
      pos: new THREE.Vector3(...st.pos),
      radius: 3.4,
      priority: 2,
      onInteract() {
        audio.playChime("bus");
        ui.togglePhone(true, "bus");
      },
    });
  }

  // Moving Route 8 Bus Boarding Interactable (position synced each tick!)
  interactions.register({
    id: "interact_bus_route8",
    kind: "bus_board",
    label: "乘坐 三亚 8 路滨海观光公交",
    hint: "按 E 上车观城（途中随时按 E 下车）",
    pos: vehicles.busPos.clone(),
    radius: 7.2,
    priority: 4,
    onInteract() {
      vehicles.boardBus();
      player.setVehicleOverride(true, vehicles.busPos, vehicles.busYaw, "bus_passenger");
      gameplay.notifyBusRide();
      audio.playChime("bus");
      bus.emit("toast:show", { text: "已登上三亚 8 路滨海观光公交！按 E 可随时下车。", tone: "success" });
    },
  });

  // Sanya Bay Sightseeing Yacht Boarding Interactable
  interactions.register({
    id: "interact_yacht_sanya",
    kind: "yacht_board",
    label: "登船：三亚湾凤凰岛观光游艇",
    hint: "按 E 出海环游三亚湾（随时按 E 返航离船）",
    pos: heroSys.yachtPierPos.clone(),
    radius: 7.5,
    priority: 4,
    onInteract() {
      vehicles.boardYacht();
      player.setVehicleOverride(true, vehicles.yachtPos, vehicles.yachtYaw, "yacht_passenger");
      gameplay.notifyYachtRide();
      audio.playChime("interact");
      bus.emit("toast:show", { text: "观光游艇离港！正在驶向凤凰岛海域（按 E 可随时返航）。", tone: "success" });
    },
  });

  // All 38 Named Citizens (Staff + Roving Citizens) as Conversational NPCs
  for (const cit of npcs.citizens) {
    interactions.register({
      id: `npc_${cit.profile.id}`,
      kind: "npc",
      label: `交谈：${cit.profile.name}（${cit.profile.occupation}）`,
      hint: "按 E 打招呼并打听三亚本地贴士",
      pos: cit.pos.clone(),
      radius: 2.8,
      priority: 2,
      onInteract() {
        player.triggerInteractAnim();
        audio.playChime("interact");
        gameplay.notifyNpcTalk(cit.profile.id);
        const dlg = npcs.interactWithCitizen(cit.profile.id);
        if (dlg) ui.openDialogueModal(dlg.name, dlg.role, dlg.text, dlg.tip);
      },
    });
  }

  // 9. Global Keyboard Shortcuts (E interact/exit, V camera, P photo, Tab/M phone, H hide HUD, Esc close)
  window.addEventListener("keydown", (e) => {
    if (ui.isMainMenuOpen()) return;
    const tag = (e.target as HTMLElement | null)?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    const k = e.key.toLowerCase();

    if (k === "escape") {
      if (ui.isModalOpen()) ui.closeModal();
      else if (gameplay.photoSettings.active) {
        gameplay.photoSettings.active = false;
        player.setCameraMode("third_person");
        camera.fov = 56;
        camera.updateProjectionMatrix();
        renderer.toneMappingExposure = 0.90;
        ui.setPhotoModeUi(false);
      } else if (ui.isPhoneOpen()) ui.togglePhone(false);
      return;
    }

    if (k === "tab" || k === "m") {
      e.preventDefault();
      if (!ui.isModalOpen() && !gameplay.photoSettings.active) ui.togglePhone();
      return;
    }
    if (k === "p") {
      if (!ui.isModalOpen()) {
        ui.togglePhone(false);
        const next = !gameplay.photoSettings.active;
        gameplay.photoSettings.active = next;
        player.setCameraMode(next ? "photo" : "third_person");
        if (next) updatePhotoCameraOptics();
        else {
          camera.fov = 56;
          camera.updateProjectionMatrix();
          renderer.toneMappingExposure = 0.90;
        }
        ui.setPhotoModeUi(next);
      }
      return;
    }
    if (k === " " && gameplay.photoSettings.active) {
      e.preventDefault();
      audio.playChime("photo");
      gameplay.capturePhoto(renderer, scene, camera, player.position);
      return;
    }
    if (k === "v" && !gameplay.photoSettings.active && !ui.isModalOpen()) {
      const nm = player.cycleCameraMode();
      bus.emit("toast:show", {
        text: `视角已切换：${nm === "third_person" ? "第三人称跟随" : nm === "first_person" ? "第一人称沉浸" : "自由航拍镜头"}`,
        tone: "info",
      });
      return;
    }
    if (k === "h" && !ui.isModalOpen()) {
      ui.setCleanHud(state.settings.showHud);
      return;
    }
    if (k === "e" && !ui.isModalOpen() && !gameplay.photoSettings.active) {
      if (vehicles.activePlayerVehicle || vehicles.isRidingBus || vehicles.isRidingYacht) {
        exitAnyVehicle();
        return;
      }
      if (state.isSeated) {
        player.standUp();
        state.isSeated = false;
        return;
      }
      interactions.triggerActive();
    }
  });

  // Initial World Setup
  applyWeatherPreset(initWeather);
  if (initWeather === "noon") setWorldHour(9.5);
  if (autostartParam) ui.hideMainMenu();
  if (cleanUiParam) ui.setCleanHud(true);

  loadingEl.classList.add("hidden");
  setTimeout(() => loadingEl.remove(), 300);

  // 10. Fixed-Timestep Simulation + Render Loop (decoupled simulation from framerate!)
  const hiddenForPlanar: THREE.Object3D[] = [...floraSys.roadSurfaceMeshes, oceanSys.oceanMesh];
  const FIXED_DT = 1 / 30;
  let simAccum = 0;
  let elapsedSec = 0;
  let prevMs = performance.now();
  let frameCount = 0;
  let paused = false;
  let rafId = 0;
  let lastInteriorId = state.activeInteriorId;
  const lookDir = new THREE.Vector3();

  function stepSimulation(dtSec: number) {
    state.tickClock(dtSec);
    // Keep sun position & R3.5 night lighting balance synced continuously as game clock advances!
    atmo.setHour(state.hour, { overcast: state.weather === "overcast", rain: state.isRaining });
    substance.applyNightAndSubstanceBalance(atmo.nightFactor, state.weather);

    const inInterior = interiorSys.getInteriorAtPos(player.position.x, player.position.z);
    const curInteriorId = inInterior ? inInterior.def.id : null;
    if (curInteriorId !== lastInteriorId) {
      if (curInteriorId && inInterior) {
        state.activeInteriorId = curInteriorId;
        bus.emit("player:enteredInterior", { interior: inInterior.def });
        bus.emit("toast:show", { text: `已进入：${inInterior.def.name}`, tone: "info" });
      } else if (lastInteriorId) {
        state.activeInteriorId = null;
        bus.emit("player:exitedInterior", { interiorId: lastInteriorId });
      }
      lastInteriorId = curInteriorId;
    }

    // Update Vehicles, Bus, Yacht & live 3D Traffic Signal heads
    vehicles.update(dtSec, player.position, state.hour, atmo.nightFactor, state.isRaining, state.settings.trafficDensity, getAllAabbs);
    heroSys.updateTrafficSignals(vehicles.getTrafficStats().signalPhases);

    if (vehicles.activePlayerVehicle) {
      player.setVehicleOverride(true, vehicles.activePlayerVehicle.pos, vehicles.activePlayerVehicle.yaw, "drive");
    } else if (vehicles.isRidingBus) {
      player.setVehicleOverride(true, vehicles.busPos, vehicles.busYaw, "bus_passenger");
    } else if (vehicles.isRidingYacht) {
      player.setVehicleOverride(true, vehicles.yachtPos, vehicles.yachtYaw, "yacht_passenger");
    }

    // Sync moving interactable positions
    for (const v of vehicles.playerVehicles) interactions.updatePosition(`interact_${v.id}`, v.pos);
    interactions.updatePosition("interact_bus_route8", vehicles.busPos);
    for (const cit of npcs.citizens) interactions.updatePosition(`npc_${cit.profile.id}`, cit.pos);

    // Update Player Controller
    player.update(dtSec, state.isRaining);
    if (player.actionState !== "sit") state.isSeated = false;

    // Update Interiors (doors, lights, portal culling)
    interiorSys.update(dtSec, player.position, atmo.nightFactor, state.hour);

    // Update Gameplay (POIs, Dynamic World Events)
    let musicNow = false;
    gameplay.update(dtSec, player.position, state.hour, state.weather, state.isRaining, {
      setMarket: (v) => heroSys.setWeekendMarketVisible(v),
      setMusic: (v) => {
        musicNow = v;
        heroSys.setSunsetMusicActive(v);
      },
    });

    // Update Citizens (38 persistent citizens with S0-S3 LOD + rain shelter reflex!)
    npcs.update(dtSec, player.position, state.hour, state.isRaining, musicNow, state.settings.npcDensity);

    // Update Hero Upgrades & ~1.1km² Expansion Streamer
    heroSys.update(player.position, atmo.nightFactor, elapsedSec);

    // Update Spatial Web Audio
    const coastSdf = terrain.sampleCoastSdf(player.position.x, player.position.z);
    const distMusic = player.position.distanceTo(heroSys.musicStagePos);
    audio.update({
      dtSec,
      coastSdf,
      insideInterior: Boolean(state.activeInteriorId),
      isRaining: state.isRaining,
      playerSpeed: player.speedMps,
      surface: player.getSurfaceMaterial(),
      vehicleKind: vehicles.activePlayerVehicle?.kind ?? (vehicles.isRidingBus ? "bus" : vehicles.isRidingYacht ? "yacht" : null),
      vehicleSpeed: vehicles.activePlayerVehicle?.speed ?? (vehicles.isRidingBus ? 7.0 : vehicles.isRidingYacht ? 5.0 : 0),
      distToMusicStage: distMusic,
      musicActive: musicNow,
      hour: state.hour,
    });
  }

  function renderOneFrame(dtMs: number) {
    const dtSec = Math.min(0.08, Math.max(0.001, dtMs / 1000));
    elapsedSec += dtSec;
    palmWindTime.value = elapsedSec;

    simAccum += dtSec;
    let steps = 0;
    while (simAccum >= FIXED_DT && steps < 3) {
      stepSimulation(FIXED_DT);
      simAccum -= FIXED_DT;
      steps++;
    }
    if (steps === 0) stepSimulation(dtSec);

    chunkMgr.update(camera);
    terrain.update(elapsedSec, camera.position.y, atmo.sunDir, atmo.csm.lights[0]?.intensity ?? 3.8);
    fullSanyaSys.update(player.position);
    oceanSys.update(elapsedSec, camera, atmo);
    atmo.update(dtSec, elapsedSec, hiddenForPlanar);

    perf.beginGpuFrame();
    renderer.render(scene, camera);
    perf.endGpuFrame();
    perf.recordFrame(dtMs, { exp: "R4", variant: "project_sanya", camera: player.cameraMode, light: state.weather });
    frameCount++;

    // Round 4 AUTH-UX-002 cure: draw minimap & HUD immediately on Frame 1 (no blank spawn minimap!)
    if (frameCount <= 2 || frameCount % 3 === 0) {
      camera.getWorldDirection(lookDir);
      const best = interactions.findBest(player.position, lookDir);
      const diag = fullSanyaSys.getDiagnostics();
      const district = state.activeInteriorId
        ? interiorSys.getById(state.activeInteriorId)?.def.name ?? "室内"
        : Math.abs(player.position.x) > 850 || Math.abs(player.position.z + 400) > 850
          ? String(diag.currentDistrictLabel || "三亚全域")
          : player.position.x > 330
            ? "天涯/吉阳 · 解放路老城扩张区"
            : player.position.x < 10
              ? "天涯区 · 三亚湾椰梦长廊"
              : "天涯区 · 光明街三亚湾核心";
      const snap = perf.snapshot({ exp: "R4", variant: "project_sanya", camera: player.cameraMode, light: state.weather });
      const expStats = heroSys.getExpansionStats();
      ui.updateHud({
        playerPos: [player.position.x, player.position.y, player.position.z],
        playerYaw: player.yaw,
        district,
        cameraMode: player.cameraMode,
        vehicleLabel: vehicles.activePlayerVehicle?.label ?? (vehicles.isRidingBus ? "三亚 8 路滨海公交" : vehicles.isRidingYacht ? "三亚湾观光游艇" : null),
        activeInteractable: best,
        busStatus: vehicles.getBusStatus(),
        fps: snap.fps,
        lodCounts: npcs.getLodCounts(),
        activeSectors: expStats.activeSectors,
        totalSectors: expStats.totalSectors,
        roadsForMap: mapRoads,
        interiorsForMap: mapInteriors,
      });
    }
  }

  function animate(nowMs: number) {
    rafId = 0;
    if (paused) {
      prevMs = nowMs;
      return;
    }
    rafId = requestAnimationFrame(animate);
    const dtMs = nowMs - prevMs;
    prevMs = nowMs;
    renderOneFrame(dtMs);
  }
  rafId = requestAnimationFrame(animate);

  // Estimate GPU texture + render-target VRAM accurately (includes CanvasTextures, SDF, CSM cascades & planar RT)
  function estimateTextureVramMb(): number {
    let bytes = 0;
    const seen = new Set<string>();
    const addTex = (t: THREE.Texture | null | undefined) => {
      if (!t || seen.has(t.uuid)) return;
      seen.add(t.uuid);
      const img = t.image as { width?: number; height?: number } | undefined;
      if (img && img.width && img.height) bytes += img.width * img.height * 4 * 1.33;
    };
    for (const t of mats.textures) addTex(t);
    addTex(terrain.sdfTex);
    scene.traverse((obj) => {
      if (obj instanceof THREE.Mesh) {
        const list = Array.isArray(obj.material) ? obj.material : [obj.material];
        for (const mat of list) {
          const m = mat as THREE.MeshStandardMaterial;
          if (m?.map) addTex(m.map);
          if (m?.emissiveMap) addTex(m.emissiveMap);
          if (m?.normalMap) addTex(m.normalMap);
        }
      }
    });
    // Include CSM shadow maps + planar reflection RT + PMREM (~42MB)
    bytes += 42 * 1024 * 1024;
    return Number((bytes / (1024 * 1024)).toFixed(2));
  }

  // 11. Expose Clean Automation, Full-Sanya Continuous Exploration & HAIWORLD Federation API on window.__GAME__
  const gameApi = {
    ready: true,
    version: "R5_Project_Real_Sanya",
    getSanyaDiagnostics() {
      return fullSanyaSys.getDiagnostics();
    },
    getLandmarks() {
      return fullSanyaSys.getLandmarks();
    },
    getVerifiedRoutes() {
      return fullSanyaSys.getVerifiedRoutes();
    },
    sampleElevation(wx: number, wz: number) {
      return fullSanyaSys.sampleFullSanyaElevation(wx, wz);
    },
    driveContinuousRouteStep(routeId: string, t01: number) {
      const sample = fullSanyaSys.sampleRoutePose(routeId, t01);
      if (!sample) return null;
      player.setPose(sample.pos, sample.yaw, -0.04);
      fullSanyaSys.update(player.position);
      return { ...sample, diagnostics: fullSanyaSys.getDiagnostics() };
    },
    teleportToLandmark(lmId: string) {
      const lm = fullSanyaSys.getLandmarks().find((l) => l.id === lmId);
      if (!lm) return null;
      const [lx, lz] = lm.world_xz;
      const ly = Math.max(2.08, fullSanyaSys.sampleFullSanyaElevation(lx, lz) + 0.35);
      player.setPose([lx, ly, lz + 34], Math.PI, -0.05);
      fullSanyaSys.update(player.position);
      return { landmark: lm, pos: [lx, ly, lz + 34], diagnostics: fullSanyaSys.getDiagnostics() };
    },
    teleportToDistrict(district: "jiyang" | "tianya" | "haitang" | "yazhou") {
      const pos = fullSanyaSys.getDistrictAnchorWorld(district);
      player.setPose(pos, 0.35, -0.05);
      fullSanyaSys.update(player.position);
      return { district, pos, diagnostics: fullSanyaSys.getDiagnostics() };
    },
    switchCityModule(cityId: string) {
      const receipt = fullSanyaSys.switchCityModule(cityId);
      const lp = fullSanyaSys.playerStateV2.worldLocalPos;
      player.setPose([lp.x, Math.max(2.08, lp.y), lp.z], fullSanyaSys.playerStateV2.yawRad, -0.05);
      return receipt;
    },
    getCharacterRigInfo() {
      let skinnedCount = 0;
      let maxBones = 0;
      const skinnedNames: string[] = [];
      scene.traverse((o) => {
        if ((o as THREE.SkinnedMesh).isSkinnedMesh) {
          skinnedCount++;
          const sm = o as THREE.SkinnedMesh;
          maxBones = Math.max(maxBones, sm.skeleton?.bones.length ?? 0);
          if (skinnedNames.length < 12) skinnedNames.push(sm.name || sm.parent?.name || "SkinnedMesh");
        }
      });
      return {
        skinnedMeshCountInScene: skinnedCount,
        maxBonesPerSkeleton: maxBones,
        sampleSkinnedMeshes: skinnedNames,
      };
    },
    setQualityTier(tier: QualityTier) {
      substance.setQualityTier(tier);
      return substance.qualityTier;
    },
    getQualityTier() {
      return substance.qualityTier;
    },
    getLocalWorldStatus() {
      return { ...localWorldStatus, onlineNow: navigator.onLine };
    },
    setPaused(p: boolean) {
      paused = p;
      if (paused && rafId) {
        cancelAnimationFrame(rafId);
        rafId = 0;
      } else if (!paused && !rafId) {
        prevMs = performance.now();
        rafId = requestAnimationFrame(animate);
      }
    },
    stepFrame(dtMs = 33.33) {
      renderOneFrame(dtMs);
    },
    stepSimSeconds(sec: number) {
      const steps = Math.max(1, Math.round(sec / 0.25));
      for (let i = 0; i < steps; i++) stepSimulation(0.25);
    },
    startNewGame() {
      ui.hideMainMenu();
      state.resetNewGame();
      applyWeatherPreset("noon");
      setWorldHour(8.5);
      player.setPose([170.0, 2.08, -451.0], 0.35, -0.04);
    },
    continueGame() {
      const saved = saveSys.load();
      if (!saved) return false;
      ui.hideMainMenu();
      state.loadFromSaveData(saved);
      gameplay.restoreQuestsFromSave(saved.quests);
      applyWeatherPreset(saved.weather);
      setWorldHour(saved.hour);
      player.setPose(saved.playerPos, saved.playerYaw, -0.05);
      return true;
    },
    setCleanUi(clean: boolean) {
      ui.hideMainMenu();
      ui.setCleanHud(clean);
    },
    setCameraMode(m: "third_person" | "first_person" | "free" | "photo") {
      player.setCameraMode(m);
    },
    setPlayerPose(pos: [number, number, number], yaw: number, pitch = -0.06) {
      player.setPose(pos, yaw, pitch);
    },
    setLookAt(pos: [number, number, number], target: [number, number, number], fov = 54) {
      player.setLookAt(pos, target, fov);
    },
    setWeather(w: WeatherPreset) {
      applyWeatherPreset(w);
    },
    setHour(h: number) {
      setWorldHour(h);
    },
    togglePhone(open: boolean, tab?: string) {
      ui.togglePhone(open, tab);
    },
    closeModal() {
      ui.closeModal();
    },
    triggerInteractable(id: string) {
      return interactions.triggerById(id);
    },
    stepMoveTest(fwd: number, right = 0) {
      return player.stepMoveTest(fwd, right);
    },
    enterVehicle(id: string) {
      const v = vehicles.enterVehicle(id);
      if (v) player.setVehicleOverride(true, v.pos, v.yaw, "drive");
      return Boolean(v);
    },
    boardBus() {
      vehicles.boardBus();
      player.setVehicleOverride(true, vehicles.busPos, vehicles.busYaw, "bus_passenger");
      gameplay.notifyBusRide();
      return true;
    },
    boardYacht() {
      vehicles.boardYacht();
      player.setVehicleOverride(true, vehicles.yachtPos, vehicles.yachtYaw, "yacht_passenger");
      gameplay.notifyYachtRide();
      return true;
    },
    exitVehicle() {
      exitAnyVehicle();
    },
    buyItem(interiorId: "yefeng_convenience" | "haifeng_cafe" | "qingbuliang_eatery", itemId: string) {
      const intr = interiorSys.getById(interiorId);
      const item = intr?.def.items.find((x) => x.id === itemId);
      if (!intr || !item) return false;
      if (!state.adjustMoney(-item.price, `购买 ${item.name}`)) return false;
      state.addItem(item.id, item.name, item.category, 1);
      state.adjustVitals(item.energyGain, item.moodGain, 15);
      gameplay.notifyShopVisit(interiorId, itemId);
      return true;
    },
    capturePhoto(focalMm = 50) {
      gameplay.photoSettings.focalMm = focalMm;
      updatePhotoCameraOptics();
      const ph = gameplay.capturePhoto(renderer, scene, camera, player.position);
      camera.fov = 56;
      camera.updateProjectionMatrix();
      renderer.toneMappingExposure = 0.90;
      return ph;
    },
    restAndSave(sleepToMorning = false) {
      state.restCount++;
      if (sleepToMorning) {
        state.dayNumber += 1;
        state.energy = 100;
        state.mood = 96;
        setWorldHour(8.0);
      } else {
        state.adjustVitals(35, 18, 10);
      }
      return saveSys.save([player.position.x, player.position.y, player.position.z], player.yaw, gameplay.quests, "api_rest");
    },
    saveNow() {
      return saveSys.save([player.position.x, player.position.y, player.position.z], player.yaw, gameplay.quests, "api_save");
    },
    getState() {
      const exp = heroSys.getExpansionStats();
      return {
        ready: true,
        frameCount,
        day: state.dayNumber,
        hour: Number(state.hour.toFixed(2)),
        weather: state.weather,
        isRaining: state.isRaining,
        money: state.money,
        energy: Math.round(state.energy),
        mood: Math.round(state.mood),
        xp: state.xp,
        position: [Number(player.position.x.toFixed(2)), Number(player.position.y.toFixed(2)), Number(player.position.z.toFixed(2))],
        cameraMode: player.cameraMode,
        actionState: player.actionState,
        activeInteriorId: state.activeInteriorId,
        activeVehicle: vehicles.activePlayerVehicle?.kind ?? (vehicles.isRidingBus ? "bus" : vehicles.isRidingYacht ? "yacht" : null),
        inventoryCount: state.inventory.reduce((a, b) => a + b.count, 0),
        discoveredPois: Array.from(state.discoveredPois),
        photoCount: state.photos.length,
        quests: gameplay.quests.map((q) => ({ id: q.id, status: q.status, doneSteps: q.steps.filter((s) => s.done).length, totalSteps: q.steps.length })),
        activeEvents: gameplay.events.filter((e) => e.active).map((e) => e.id),
        bus: vehicles.getBusStatus(),
        traffic: vehicles.getTrafficStats(),
        npcLod: npcs.getLodCounts(),
        npcSheltering: npcs.getShelteringCount(),
        audio: audio.getDebugState(),
        expansion: exp,
        hasSave: saveSys.hasSave(),
        collisionCount: player.collisionCount,
      };
    },
    async metrics(sampleSec = 0) {
      const rep = await perf.sampleWindow(sampleSec, { exp: "R3", variant: "living_island", camera: player.cameraMode, light: state.weather });
      return {
        ...rep,
        vram_est_mb: estimateTextureVramMb(),
        chunks: chunkMgr.getSummary(),
        expansion: heroSys.getExpansionStats(),
        npcLod: npcs.getLodCounts(),
      };
    },
  };

  (window as unknown as { __GAME__: typeof gameApi }).__GAME__ = gameApi;
}

bootLivingIsland().catch((err) => {
  console.error("[livingMain] boot failed:", err);
  const el = document.getElementById("loading-msg");
  if (el) el.textContent = `加载失败：${String(err)}`;
});
