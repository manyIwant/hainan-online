import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import type { CityAabb } from "../../city/types";
import type { TerrainSystem } from "../../city/terrain";
import type { BusLiveStatus, BusStopDef, VehicleKind } from "../core/types";
import type { LaneGraph, LaneSpline } from "./laneGraph";
import type { GameEventBus } from "../core/eventBus";
import { createContactShadowMesh } from "../rendering/substanceLighting";

interface VehicleWheelRig {
  frontWheels: THREE.Object3D[];
  rearWheels: THREE.Object3D[];
  radius: number;
  spinAngle: number;
}

export interface DrivableVehicle {
  id: string;
  kind: Exclude<VehicleKind, "bus" | "yacht">;
  label: string;
  mesh: THREE.Group;
  wheels: VehicleWheelRig;
  pos: THREE.Vector3;
  yaw: number;
  speed: number;
  steerAngle: number;
  maxSpeed: number;
  accel: number;
  turnRate: number;
  pitchTilt: number;
  rollTilt: number;
}

interface AiCar {
  kind: "sedan" | "suv" | "ev_taxi" | "scooter";
  mesh: THREE.Group;
  wheels: VehicleWheelRig;
  lane: LaneSpline;
  s: number;
  speed: number;
  desiredSpeed: number;
  pos: THREE.Vector3;
  yaw: number;
}

export interface VehicleAndTrafficSystem {
  group: THREE.Group;
  playerVehicles: DrivableVehicle[];
  activePlayerVehicle: DrivableVehicle | null;
  isRidingBus: boolean;
  isRidingYacht: boolean;
  busPos: THREE.Vector3;
  busYaw: number;
  yachtPos: THREE.Vector3;
  yachtYaw: number;
  enterVehicle: (vehicleId: string) => DrivableVehicle | null;
  exitVehicle: () => THREE.Vector3 | null;
  boardBus: () => boolean;
  alightBus: () => THREE.Vector3 | null;
  boardYacht: () => boolean;
  disembarkYacht: () => THREE.Vector3 | null;
  getBusStatus: () => BusLiveStatus;
  getTrafficStats: () => { activeAiVehicles: number; busSpeedKmh: number; signalPhases: Record<string, string> };
  update: (
    dtSec: number,
    playerPos: THREE.Vector3,
    hour: number,
    nightFactor: number,
    isRaining: boolean,
    trafficDensity: number,
    getAllAabbs: () => CityAabb[]
  ) => void;
  dispose: () => void;
}

function extractWheelRig(root: THREE.Group, radius: number): VehicleWheelRig {
  const frontWheels: THREE.Object3D[] = [];
  const rearWheels: THREE.Object3D[] = [];
  root.traverse((o) => {
    if (o.name === "Wheel_FL" || o.name === "Wheel_FR") frontWheels.push(o);
    else if (o.name === "Wheel_RL" || o.name === "Wheel_RR") rearWheels.push(o);
  });
  return { frontWheels, rearWheels, radius, spinAngle: 0 };
}

function spinWheels(rig: VehicleWheelRig, speedMps: number, dtSec: number, steerRad = 0): void {
  if (rig.frontWheels.length === 0 && rig.rearWheels.length === 0) return;
  rig.spinAngle += (speedMps * dtSec) / Math.max(0.18, rig.radius);
  for (const w of rig.frontWheels) {
    w.rotation.order = "YXZ";
    w.rotation.y = steerRad;
    w.rotation.x = -rig.spinAngle;
  }
  for (const w of rig.rearWheels) {
    w.rotation.x = -rig.spinAngle;
  }
}

export async function createVehicleAndTrafficSystem(
  laneGraph: LaneGraph,
  busStops: BusStopDef[],
  terrain: TerrainSystem,
  bus: GameEventBus,
  csmSetup: (m: THREE.Material) => void
): Promise<VehicleAndTrafficSystem> {
  const group = new THREE.Group();
  group.name = "R35_VehiclesAndTraffic";
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);

  const nightEmissiveMats: Array<{ mat: THREE.MeshStandardMaterial; intensity: number }> = [];

  async function loadVehicleTemplate(url: string, paintHex?: string): Promise<THREE.Group> {
    const gltf = await loader.loadAsync(url);
    const root = new THREE.Group();
    const inner = gltf.scene;
    inner.traverse((o) => {
      if (!(o as THREE.Mesh).isMesh) return;
      const m = o as THREE.Mesh;
      m.castShadow = true;
      m.receiveShadow = true;
      const processMat = (orig: THREE.Material): THREE.Material => {
        if (!(orig instanceof THREE.MeshStandardMaterial)) return orig;
        const cloned = orig.clone();
        const nm = cloned.name || m.name || "";
        if (paintHex && /Body_Paint|SedanPaint|SuvPaint|ScooterPaint|BikeFrame/i.test(nm)) {
          cloned.color.set(paintHex);
          cloned.roughness = 0.22;
          cloned.metalness = 0.42;
        }
        if (/Headlight/i.test(nm)) {
          cloned.emissive.set("#fff0cc");
          cloned.emissiveIntensity = 0.12;
          nightEmissiveMats.push({ mat: cloned, intensity: 2.6 });
        } else if (/Taillight/i.test(nm)) {
          cloned.emissive.set("#ff2418");
          cloned.emissiveIntensity = 0.12;
          nightEmissiveMats.push({ mat: cloned, intensity: 2.2 });
        } else if (/Taxi_RoofSign|Taxi_Sign|LedBoard/i.test(nm)) {
          cloned.emissive.set("#ffd45a");
          cloned.emissiveIntensity = 1.25;
        } else if (/Glass_Cabin|Windshield/i.test(nm)) {
          cloned.color.set("#162834");
          cloned.roughness = 0.06;
          cloned.metalness = 0.35;
          cloned.transparent = true;
          cloned.opacity = 0.48;
          cloned.depthWrite = false;
        }
        csmSetup(cloned);
        return cloned;
      };
      m.material = Array.isArray(m.material) ? m.material.map(processMat) : processMat(m.material);
    });
    // Blender +Y forward -> glTF -Z forward; rotate Y by PI so vehicle nose points along +Z local forward!
    inner.rotation.y = Math.PI;
    root.add(inner);
    return root;
  }

  const [sedanBase, suvBase, taxiBase, scooterBase, bikeBase, busBase, yachtBase] = await Promise.all([
    loadVehicleTemplate("/world-pack/runtime-assets/glb/lod0/r35_sedan.glb"),
    loadVehicleTemplate("/world-pack/runtime-assets/glb/lod0/r35_suv.glb"),
    loadVehicleTemplate("/world-pack/runtime-assets/glb/lod0/r35_ev_taxi.glb"),
    loadVehicleTemplate("/world-pack/runtime-assets/glb/lod0/r35_scooter.glb"),
    loadVehicleTemplate("/world-pack/runtime-assets/glb/lod0/r35_bicycle.glb"),
    loadVehicleTemplate("/world-pack/runtime-assets/glb/lod0/r35_city_bus.glb"),
    loadVehicleTemplate("/world-pack/runtime-assets/glb/lod0/r35_yacht.glb"),
  ]);

  const cloneWithPaint = (
    base: THREE.Group,
    paintHex?: string,
    shadowSize?: [number, number]
  ): THREE.Group => {
    const g = base.clone(true);
    if (paintHex) {
      g.traverse((o) => {
        if ((o as THREE.Mesh).isMesh) {
          const mesh = o as THREE.Mesh;
          const recolor = (mat: THREE.Material): THREE.Material => {
            if (mat instanceof THREE.MeshStandardMaterial) {
              const nm = mat.name || "";
              if (/Body_Paint|SedanPaint|SuvPaint|ScooterPaint|BikeFrame/i.test(nm)) {
                const c = mat.clone();
                c.color.set(paintHex);
                return c;
              }
            }
            return mat;
          };
          mesh.material = Array.isArray(mesh.material) ? mesh.material.map(recolor) : recolor(mesh.material);
        }
      });
    }
    if (shadowSize) {
      g.add(createContactShadowMesh(shadowSize[0], shadowSize[1], 0.66, 0.03));
    }
    return g;
  };

  // 1. Four Player-Drivable Sculpted Blender Vehicles placed cleanly at iconic locations!
  const playerVehicles: DrivableVehicle[] = [];
  const pSpecs: Array<{
    id: string;
    kind: DrivableVehicle["kind"];
    label: string;
    base: THREE.Group;
    paint: string;
    shadow: [number, number];
    wheelRadius: number;
    pos: [number, number, number];
    yaw: number;
    maxSpeed: number;
    accel: number;
    turnRate: number;
  }> = [
    {
      id: "veh_player_sedan",
      kind: "sedan",
      label: "珍珠白滨海轿车",
      base: sedanBase,
      paint: "#edf0f4",
      shadow: [2.25, 4.95],
      wheelRadius: 0.34,
      pos: [188.5, 2.08, -449.8],
      yaw: -Math.PI * 0.45,
      maxSpeed: 16.5,
      accel: 8.5,
      turnRate: 1.9,
    },
    {
      id: "veh_player_suv",
      kind: "suv",
      label: "海蓝城市 SUV",
      base: suvBase,
      paint: "#2d5f7e",
      shadow: [2.35, 5.05],
      wheelRadius: 0.38,
      pos: [143.0, 2.08, -444.5],
      yaw: -Math.PI * 0.45,
      maxSpeed: 15.0,
      accel: 7.4,
      turnRate: 1.65,
    },
    {
      id: "veh_player_scooter",
      kind: "scooter",
      label: "三亚街区电动踏板车",
      base: scooterBase,
      paint: "#22a085",
      shadow: [1.05, 2.15],
      wheelRadius: 0.24,
      pos: [154.5, 2.08, -455.2],
      yaw: -Math.PI * 0.45,
      maxSpeed: 11.2,
      accel: 7.8,
      turnRate: 2.6,
    },
    {
      id: "veh_player_bicycle",
      kind: "bicycle",
      label: "椰梦长廊观海自行车",
      base: bikeBase,
      paint: "#e87838",
      shadow: [0.85, 1.95],
      wheelRadius: 0.33,
      pos: [18.0, 2.06, -422.0],
      yaw: -0.25,
      maxSpeed: 7.2,
      accel: 4.8,
      turnRate: 2.8,
    },
  ];

  for (const sp of pSpecs) {
    const mesh = cloneWithPaint(sp.base, sp.paint, sp.shadow);
    mesh.position.set(sp.pos[0], sp.pos[1], sp.pos[2]);
    mesh.rotation.y = sp.yaw;
    group.add(mesh);
    playerVehicles.push({
      id: sp.id,
      kind: sp.kind,
      label: sp.label,
      mesh,
      wheels: extractWheelRig(mesh, sp.wheelRadius),
      pos: new THREE.Vector3(...sp.pos),
      yaw: sp.yaw,
      speed: 0,
      steerAngle: 0,
      maxSpeed: sp.maxSpeed,
      accel: sp.accel,
      turnRate: sp.turnRate,
      pitchTilt: 0,
      rollTilt: 0,
    });
  }

  // 2. Autonomous Traffic AI (18 mixed sedans, SUVs, Sanya EV Taxis, & scooters across all GIS lanes!)
  const aiCars: AiCar[] = [];
  const fleetColors = ["#e8ebf0", "#3a4654", "#8f2c2a", "#3d6b85", "#c8b99c", "#2d6e58", "#d67a2e"];
  const totalAi = 18;
  for (let i = 0; i < totalAi; i++) {
    const lane = laneGraph.lanes[i % laneGraph.lanes.length];
    const kind: AiCar["kind"] =
      i % 5 === 0 ? "scooter" : i % 4 === 1 ? "ev_taxi" : i % 3 === 0 ? "suv" : "sedan";
    const base =
      kind === "suv" ? suvBase : kind === "ev_taxi" ? taxiBase : kind === "scooter" ? scooterBase : sedanBase;
    const shadow: [number, number] = kind === "scooter" ? [1.0, 2.0] : kind === "suv" ? [2.35, 5.0] : [2.2, 4.85];
    const wheelR = kind === "scooter" ? 0.24 : kind === "suv" ? 0.38 : 0.34;
    const mesh = cloneWithPaint(base, kind === "ev_taxi" ? undefined : fleetColors[i % fleetColors.length], shadow);
    const s = ((i * 53 + 17) % Math.max(20, Math.floor(lane.totalLen)));
    const sp = laneGraph.sampleSpline(lane, s);
    mesh.position.copy(sp.pos);
    mesh.rotation.y = sp.yaw;
    group.add(mesh);
    aiCars.push({
      kind,
      mesh,
      wheels: extractWheelRig(mesh, wheelR),
      lane,
      s,
      speed: lane.speedLimitMps * (0.72 + (i % 4) * 0.08),
      desiredSpeed: lane.speedLimitMps * (0.72 + (i % 4) * 0.08),
      pos: sp.pos.clone(),
      yaw: sp.yaw,
    });
  }

  // 3. Autonomous & Rideable Route 8 Coastal Bus (sculpted Blender bus w/ 18-seat walk-through cabin + LED boards!)
  const busMesh = cloneWithPaint(busBase, undefined, [3.15, 11.4]);
  const busWheels = extractWheelRig(busMesh, 0.50);
  {
    const bc = document.createElement("canvas");
    bc.width = 512;
    bc.height = 96;
    const bctx = bc.getContext("2d")!;
    bctx.fillStyle = "#0b1a26";
    bctx.fillRect(0, 0, 512, 96);
    bctx.strokeStyle = "#32b4d4";
    bctx.lineWidth = 4;
    bctx.strokeRect(4, 4, 504, 88);
    bctx.fillStyle = "#ffcb47";
    bctx.font = "bold 46px 'Noto Sans SC', 'PingFang SC', sans-serif";
    bctx.textBaseline = "middle";
    bctx.fillText("8路", 22, 50);
    bctx.fillStyle = "#7cf2ff";
    bctx.font = "600 30px 'Noto Sans SC', 'PingFang SC', sans-serif";
    bctx.fillText("凤凰岛 ⇄ 三亚湾 ⇄ 解放路", 112, 50);
    const btex = new THREE.CanvasTexture(bc);
    btex.colorSpace = THREE.SRGBColorSpace;
    const bmat = new THREE.MeshStandardMaterial({
      map: btex,
      emissiveMap: btex,
      emissive: new THREE.Color("#ffffff"),
      emissiveIntensity: 0.9,
      roughness: 0.2,
    });
    // Side & front LED route displays on bus exterior
    const sideGeo = new THREE.PlaneGeometry(3.4, 0.52);
    const sideL = new THREE.Mesh(sideGeo, bmat);
    sideL.position.set(1.31, 2.25, 0.2);
    sideL.rotation.y = Math.PI * 0.5;
    busMesh.add(sideL);
    const sideR = new THREE.Mesh(sideGeo, bmat);
    sideR.position.set(-1.31, 2.25, 0.2);
    sideR.rotation.y = -Math.PI * 0.5;
    busMesh.add(sideR);
    const frontSign = new THREE.Mesh(new THREE.PlaneGeometry(1.9, 0.38), bmat);
    frontSign.position.set(0, 2.66, 5.18);
    busMesh.add(frontSign);
  }
  let busS = laneGraph.busStopS[0] ?? 15;
  let busSpeed = 0;
  let busDwell = 3.5;
  let busLastStopIdx = 0;
  const busPos = new THREE.Vector3();
  let busYaw = 0;
  {
    const sp = laneGraph.sampleSpline(laneGraph.busLoop, busS);
    busPos.copy(sp.pos);
    busYaw = sp.yaw;
    busMesh.position.copy(busPos);
    busMesh.rotation.y = busYaw;
    group.add(busMesh);
  }

  // 4. Playable Sanya Bay Sightseeing Yacht (docked at coastal pier, loops around Phoenix Island!)
  const yachtMesh = yachtBase.clone(true);
  const yachtDockPos = new THREE.Vector3(-59.5, 0.02, -395.0);
  const yachtPos = yachtDockPos.clone();
  let yachtYaw = -Math.PI * 0.55;
  let yachtCruising = false;
  let yachtCruiseT = 0;
  yachtMesh.position.copy(yachtPos);
  yachtMesh.rotation.y = yachtYaw;
  group.add(yachtMesh);

  // Yacht scenic bay cruise spline (leaves pier -> circles toward Phoenix Island bridge & towers -> returns!)
  const yachtWaypoints = [
    new THREE.Vector3(-59.5, 0.02, -395.0),
    new THREE.Vector3(-120.0, 0.02, -375.0),
    new THREE.Vector3(-210.0, 0.02, -315.0),
    new THREE.Vector3(-240.0, 0.02, -235.0),
    new THREE.Vector3(-165.0, 0.02, -250.0),
    new THREE.Vector3(-98.0, 0.02, -340.0),
    new THREE.Vector3(-59.5, 0.02, -395.0),
  ];

  let activePlayerVehicle: DrivableVehicle | null = null;
  let isRidingBus = false;
  let isRidingYacht = false;

  const keys = new Set<string>();
  const onKeyDown = (e: KeyboardEvent) => keys.add(e.key.toLowerCase());
  const onKeyUp = (e: KeyboardEvent) => keys.delete(e.key.toLowerCase());
  window.addEventListener("keydown", onKeyDown);
  window.addEventListener("keyup", onKeyUp);

  function getBusStatus(): BusLiveStatus {
    const loopLen = laneGraph.busLoop.totalLen;
    const etasSec: Record<string, number> = {};
    let nextIdx = 0;
    let bestAhead = Infinity;
    for (let i = 0; i < busStops.length; i++) {
      const stopS = laneGraph.busStopS[i];
      const ahead = ((stopS - busS) % loopLen + loopLen) % loopLen;
      etasSec[busStops[i].id] = Math.round(ahead / 6.5 + (busDwell > 0 ? busDwell : 0));
      if (ahead > 4 && ahead < bestAhead) {
        bestAhead = ahead;
        nextIdx = i;
      }
    }
    return {
      routeName: "三亚 8路 滨海观光线",
      pos: [Number(busPos.x.toFixed(1)), Number(busPos.y.toFixed(1)), Number(busPos.z.toFixed(1))],
      speedKmh: Math.round(busSpeed * 3.6),
      currentStopName: busStops[busLastStopIdx]?.name ?? busStops[0].name,
      nextStopName: busStops[nextIdx]?.name ?? busStops[0].name,
      isDwelling: busDwell > 0.1,
      etasSec,
    };
  }

  let activeAiCount = aiCars.length;
  let lastAabbs: CityAabb[] = [];

  function pickSafeExit(origin: THREE.Vector3, yaw: number, lateral: number): THREE.Vector3 {
    const candidates = [
      new THREE.Vector3(Math.cos(yaw) * lateral, 0, -Math.sin(yaw) * lateral),
      new THREE.Vector3(-Math.cos(yaw) * lateral, 0, Math.sin(yaw) * lateral),
      new THREE.Vector3(-Math.sin(yaw) * (lateral + 1.2), 0, -Math.cos(yaw) * (lateral + 1.2)),
      new THREE.Vector3(Math.sin(yaw) * (lateral + 1.2), 0, Math.cos(yaw) * (lateral + 1.2)),
    ];
    for (const off of candidates) {
      const cx = origin.x + off.x;
      const cz = origin.z + off.z;
      if (terrain.sampleCoastSdf(cx, cz) < 8.0) continue;
      let hit = false;
      for (const b of lastAabbs) {
        if (cx >= b.min_x - 0.55 && cx <= b.max_x + 0.55 && cz >= b.min_z - 0.55 && cz <= b.max_z + 0.55) {
          hit = true;
          break;
        }
      }
      if (!hit) return new THREE.Vector3(cx, Math.max(2.08, terrain.sampleGroundHeight(cx, cz)), cz);
    }
    return origin.clone();
  }

  return {
    group,
    playerVehicles,
    get activePlayerVehicle() {
      return activePlayerVehicle;
    },
    get isRidingBus() {
      return isRidingBus;
    },
    get isRidingYacht() {
      return isRidingYacht;
    },
    busPos,
    get busYaw() {
      return busYaw;
    },
    yachtPos,
    get yachtYaw() {
      return yachtYaw;
    },
    enterVehicle(vehicleId: string) {
      const v = playerVehicles.find((x) => x.id === vehicleId);
      if (!v) return null;
      activePlayerVehicle = v;
      isRidingBus = false;
      isRidingYacht = false;
      bus.emit("player:vehicleChanged", { vehicleKind: v.kind, label: v.label });
      return v;
    },
    exitVehicle() {
      if (!activePlayerVehicle) return null;
      const v = activePlayerVehicle;
      v.speed = 0;
      activePlayerVehicle = null;
      const exitPos = pickSafeExit(v.pos, v.yaw, 2.2);
      bus.emit("player:vehicleChanged", { vehicleKind: null, label: "步行" });
      return exitPos;
    },
    boardBus() {
      activePlayerVehicle = null;
      isRidingYacht = false;
      isRidingBus = true;
      bus.emit("player:vehicleChanged", { vehicleKind: "bus", label: "三亚 8路 滨海公交" });
      return true;
    },
    alightBus() {
      if (!isRidingBus) return null;
      isRidingBus = false;
      const exitPos = pickSafeExit(busPos, busYaw, 3.0);
      bus.emit("player:vehicleChanged", { vehicleKind: null, label: "步行" });
      return exitPos;
    },
    boardYacht() {
      activePlayerVehicle = null;
      isRidingBus = false;
      isRidingYacht = true;
      yachtCruising = true;
      bus.emit("player:vehicleChanged", { vehicleKind: "yacht", label: "三亚湾观光游艇" });
      return true;
    },
    disembarkYacht() {
      if (!isRidingYacht) return null;
      isRidingYacht = false;
      yachtCruising = false;
      yachtCruiseT = 0;
      yachtPos.copy(yachtDockPos);
      yachtMesh.position.copy(yachtPos);
      bus.emit("player:vehicleChanged", { vehicleKind: null, label: "步行" });
      return new THREE.Vector3(-52.0, 1.28, -397.5);
    },
    getBusStatus,
    getTrafficStats: () => ({
      activeAiVehicles: activeAiCount,
      busSpeedKmh: Math.round(busSpeed * 3.6),
      signalPhases: Object.fromEntries(laneGraph.signals.map((s) => [s.id, s.phase])),
    }),
    update(dtSec, playerPos, hour, nightFactor, isRaining, trafficDensity, getAllAabbs) {
      lastAabbs = getAllAabbs();
      // 1. Update traffic signals
      laneGraph.updateSignals(dtSec);

      // 2. Night headlights & taillights
      for (const em of nightEmissiveMats) {
        em.mat.emissiveIntensity = nightFactor * em.intensity;
      }

      // 3. Player-driven vehicle physics (acceleration, braking, steering, suspension tilt, AABB collision)
      if (activePlayerVehicle) {
        const v = activePlayerVehicle;
        const uiBlocked = document.body.dataset.uiBlocked === "1";
        const throttle = uiBlocked ? 0 : (keys.has("w") || keys.has("arrowup") ? 1 : 0) - (keys.has("s") || keys.has("arrowdown") ? 1 : 0);
        const steer = uiBlocked ? 0 : (keys.has("a") || keys.has("arrowleft") ? 1 : 0) - (keys.has("d") || keys.has("arrowright") ? 1 : 0);
        const handbrake = uiBlocked || keys.has(" ");

        if (handbrake) {
          v.speed *= Math.max(0, 1 - dtSec * 6.5);
        } else if (throttle !== 0) {
          v.speed += throttle * v.accel * dtSec;
        } else {
          v.speed *= Math.max(0, 1 - dtSec * 2.4);
        }
        const maxRev = -v.maxSpeed * 0.35;
        v.speed = Math.max(maxRev, Math.min(v.maxSpeed, v.speed));

        const speedFactor = Math.min(1, Math.abs(v.speed) / 4.0);
        const dirSign = v.speed >= 0 ? 1 : -1;
        v.yaw += steer * v.turnRate * speedFactor * dirSign * dtSec;

        const nx = v.pos.x + Math.sin(v.yaw) * v.speed * dtSec;
        const nz = v.pos.z + Math.cos(v.yaw) * v.speed * dtSec;

        // Safe city & coastline boundary + building collision check
        const boxes = getAllAabbs();
        let blocked = terrain.sampleCoastSdf(nx, nz) < 16.0 || nx < -60 || nx > 730 || nz < -660 || nz > 190;
        if (!blocked) {
          for (const b of boxes) {
            if (nx >= b.min_x - 1.2 && nx <= b.max_x + 1.2 && nz >= b.min_z - 1.2 && nz <= b.max_z + 1.2) {
              blocked = true;
              break;
            }
          }
        }
        if (blocked) {
          v.speed *= -0.25;
        } else {
          v.pos.x = nx;
          v.pos.z = nz;
          v.pos.y = Math.max(2.10, terrain.sampleGroundHeight(nx, nz) + 0.08);
        }

        // Subtle physical suspension pitch (accel/brake) & roll (cornering) + live spinning/steering wheels!
        const targetPitch = -throttle * 0.028 * (v.kind === "bicycle" ? 0.3 : 1.0);
        const targetRoll = -steer * speedFactor * (v.kind === "scooter" || v.kind === "bicycle" ? 0.16 : 0.032);
        v.steerAngle = THREE.MathUtils.lerp(v.steerAngle, steer * 0.38, Math.min(1, dtSec * 10));
        v.pitchTilt = THREE.MathUtils.lerp(v.pitchTilt, targetPitch, Math.min(1, dtSec * 8));
        v.rollTilt = THREE.MathUtils.lerp(v.rollTilt, targetRoll, Math.min(1, dtSec * 8));
        v.mesh.position.copy(v.pos);
        v.mesh.rotation.set(v.pitchTilt, v.yaw, v.rollTilt);
        spinWheels(v.wheels, v.speed, dtSec, v.steerAngle);
      }

      // 4. Autonomous Traffic AI (density varies by hour: calm night 45%, peak daytime 100%, rain slows 22%)
      const timeFactor = hour >= 22 || hour < 6.5 ? 0.5 : hour >= 8 && hour <= 19 ? 1.0 : 0.78;
      const targetVisible = Math.max(6, Math.round(aiCars.length * trafficDensity * timeFactor));
      activeAiCount = targetVisible;
      const rainSlow = isRaining ? 0.78 : 1.0;

      for (let i = 0; i < aiCars.length; i++) {
        const car = aiCars[i];
        const active = i < targetVisible;
        car.mesh.visible = active;
        if (!active) continue;

        const sp = laneGraph.sampleSpline(car.lane, car.s);
        let targetV = car.desiredSpeed * rainSlow;

        // Obey intersection red lights!
        if (laneGraph.isStoppedByRedLight(sp.pos.x, sp.pos.z, sp.dir.x, sp.dir.z)) {
          targetV = 0;
        }

        // Yield to player when close in front!
        const pdx = playerPos.x - sp.pos.x;
        const pdz = playerPos.z - sp.pos.z;
        const pDist = Math.hypot(pdx, pdz);
        if (pDist < 9.5 && pdx * sp.dir.x + pdz * sp.dir.z > 1.0) {
          targetV = 0;
        }

        // Car-following headway spacing on same lane
        for (let j = 0; j < targetVisible; j++) {
          if (i === j || aiCars[j].lane !== car.lane) continue;
          const gap = aiCars[j].s - car.s;
          if (gap > 0 && gap < 14.0) {
            targetV = Math.min(targetV, gap < 8.5 ? 0 : aiCars[j].speed * 0.85);
          }
        }

        car.speed += (targetV - car.speed) * Math.min(1, dtSec * (targetV < car.speed ? 4.5 : 1.8));
        car.s += car.speed * dtSec;
        if (car.s >= car.lane.totalLen - 1.0) {
          car.s = 2.0;
        }
        const nextSp = laneGraph.sampleSpline(car.lane, car.s);
        car.pos.copy(nextSp.pos);
        car.pos.y = Math.max(2.08, terrain.sampleGroundHeight(car.pos.x, car.pos.z) + 0.04);
        car.yaw = nextSp.yaw;
        car.mesh.position.copy(car.pos);
        car.mesh.rotation.y = car.yaw;
        spinWheels(car.wheels, car.speed, dtSec, 0);
      }

      // 5. Autonomous Route 8 Coastal Bus (real stops + dwell + arrival events + spinning wheels)
      if (busDwell > 0) {
        busDwell = Math.max(0, busDwell - dtSec);
        busSpeed = THREE.MathUtils.lerp(busSpeed, 0, Math.min(1, dtSec * 5));
      } else {
        const spB = laneGraph.sampleSpline(laneGraph.busLoop, busS);
        let bTarget = laneGraph.busLoop.speedLimitMps * rainSlow;
        if (laneGraph.isStoppedByRedLight(spB.pos.x, spB.pos.z, spB.dir.x, spB.dir.z)) {
          bTarget = 0;
        }
        busSpeed += (bTarget - busSpeed) * Math.min(1, dtSec * 2.2);
        const prevS = busS;
        busS = (busS + busSpeed * dtSec) % laneGraph.busLoop.totalLen;

        // Check if bus crossed any of the 4 signed bus stops
        for (let si = 0; si < laneGraph.busStopS.length; si++) {
          const stS = laneGraph.busStopS[si];
          const crossed = prevS < stS && busS >= stS;
          if (crossed) {
            busS = stS;
            busSpeed = 0;
            busDwell = 6.5;
            busLastStopIdx = si;
            bus.emit("bus:arrived", { stopName: busStops[si].name });
            break;
          }
        }
      }
      const bSample = laneGraph.sampleSpline(laneGraph.busLoop, busS);
      busPos.copy(bSample.pos);
      busPos.y = Math.max(2.08, terrain.sampleGroundHeight(busPos.x, busPos.z) + 0.04);
      busYaw = bSample.yaw;
      busMesh.position.copy(busPos);
      busMesh.rotation.y = busYaw;
      spinWheels(busWheels, busSpeed, dtSec, 0);

      // 6. Sightseeing Coastal Yacht (gentle bob at pier, or smooth scenic bay cruise!)
      const bob = Math.sin(performance.now() * 0.002) * 0.08;
      if (yachtCruising) {
        yachtCruiseT += dtSec * 0.022; // ~45s full scenic bay loop around Phoenix Island view
        if (yachtCruiseT >= 1.0) {
          yachtCruiseT = 0;
          yachtCruising = false;
          if (isRidingYacht) {
            bus.emit("toast:show", { text: "三亚湾观光游艇已顺利返航靠岸，可按 E 离船。", tone: "success" });
          }
        }
        const segCount = yachtWaypoints.length - 1;
        const scaled = yachtCruiseT * segCount;
        const idx = Math.min(segCount - 1, Math.floor(scaled));
        const frac = scaled - idx;
        const p0 = yachtWaypoints[idx];
        const p1 = yachtWaypoints[idx + 1];
        yachtPos.lerpVectors(p0, p1, frac);
        yachtPos.y = 0.04 + bob;
        yachtYaw = Math.atan2(p1.x - p0.x, p1.z - p0.z);
      } else {
        yachtPos.set(yachtDockPos.x, 0.04 + bob, yachtDockPos.z);
      }
      yachtMesh.position.copy(yachtPos);
      yachtMesh.rotation.set(bob * 0.15, yachtYaw, Math.cos(performance.now() * 0.0017) * 0.03);
    },
    dispose() {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
    },
  };
}
