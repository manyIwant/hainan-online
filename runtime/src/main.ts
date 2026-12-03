/**
 * HAINAN ONLINE · SANYA — Entry Point for the Real-World 3D Open-World Showcase Runtime.
 */
import * as THREE from "three";
import { WorldRegistry, CameraPreset } from "./core/WorldRegistry";
import { CityCoordinateSystem } from "./core/CoordinateSystem";
import { ChunkManager } from "./core/ChunkManager";
import { TropicalSky, LightingPreset } from "./environment/TropicalSky";
import { TropicalWater } from "./environment/TropicalWater";
import { RoamController } from "./controls/RoamController";
import { PerfMonitor } from "./perf/PerfMonitor";

declare global {
  interface Window {
    __HAINAN_APP__?: {
      setPreset: (id: string) => Promise<void>;
      setLighting: (preset: LightingPreset) => Promise<void>;
      getMetrics: () => any;
      presets: CameraPreset[];
    };
  }
}

async function boot() {
  const loadingEl = document.getElementById("loading")!;
  const statusEl = document.getElementById("loading-status")!;
  const container = document.getElementById("app")!;

  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    preserveDrawingBuffer: true,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.08;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(52, window.innerWidth / window.innerHeight, 0.4, 9000);

  const sky = new TropicalSky(scene, renderer);
  const water = new TropicalWater(scene);
  const controller = new RoamController(camera, renderer.domElement);
  const chunkManager = new ChunkManager(scene);
  chunkManager.onChunksUpdated = () => {
    renderer.shadowMap.needsUpdate = true;
  };
  const perf = new PerfMonitor("perf");

  const registry = new WorldRegistry();
  statusEl.textContent = "Loading Hainan World Registry (world/hainan_world.json)...";
  await registry.loadWorld();
  const sanya = await registry.loadCityModule("sanya");
  const crs = new CityCoordinateSystem(sanya.config.crs.local_origin_wgs84);

  // Calibrated real Sanya showcase camera presets (glTF coords: East=+X, Up=+Y, North=-Z)
  const presets: CameraPreset[] = [
    {
      id: "aerial_overview",
      label_zh: "1 航拍全景",
      position_enu: [-160, 290, -780],
      target_enu: [-260, 18, 120],
      lighting: "tropical_sunny",
    },
    {
      id: "phoenix_sunset",
      label_zh: "2 傍晚凤凰岛",
      position_enu: [-40, 26, -340],
      target_enu: [-725, 48, 215],
      lighting: "phoenix_sunset",
    },
    {
      id: "coastal_road_sunny",
      label_zh: "3 晴天滨海路",
      position_enu: [14, 4.5, -506],
      target_enu: [-140, 14, -260],
      lighting: "tropical_sunny",
    },
    {
      id: "coconut_boardwalk",
      label_zh: "4 椰梦长廊步道",
      position_enu: [-38, 3.8, -460],
      target_enu: [-480, 22, 60],
      lighting: "tropical_sunny",
    },
    {
      id: "jiefang_old_town",
      label_zh: "5 解放路老城",
      position_enu: [453, 4.8, -501],
      target_enu: [428, 12, -625],
      lighting: "old_town_afternoon",
    },
    {
      id: "skyline_luhuitou",
      label_zh: "6 天际线与鹿回头",
      position_enu: [-380, 58, -580],
      target_enu: [120, 28, 720],
      lighting: "tropical_sunny",
    },
  ];

  await chunkManager.mountCity(sanya, (msg) => {
    statusEl.textContent = msg;
  });

  let activeLighting: LightingPreset = "tropical_sunny";
  let lastSnapshot: any = null;

  async function applyLighting(preset: LightingPreset) {
    activeLighting = preset;
    await sky.applyPreset(preset);
    water.syncLighting(sky.sunDirection, sky.sunColor, preset);
    renderer.shadowMap.needsUpdate = true;
    document.querySelectorAll<HTMLButtonElement>("#light-buttons button[data-light]").forEach((b) => {
      b.classList.toggle("active", b.dataset.light === preset);
    });
  }

  async function applyPreset(id: string) {
    const p = presets.find((x) => x.id === id) || presets[0];
    controller.walkMode = false;
    controller.setView(p.position_enu, p.target_enu);
    await applyLighting(p.lighting);
    await chunkManager.updateStreaming(camera.position, true);
    renderer.shadowMap.needsUpdate = true;
    document.querySelectorAll<HTMLButtonElement>("#cam-buttons button").forEach((b) => {
      b.classList.toggle("active", b.dataset.preset === p.id);
    });
  }

  // Wire minimal camera preset buttons
  const camRow = document.getElementById("cam-buttons")!;
  for (const p of presets) {
    const btn = document.createElement("button");
    btn.textContent = p.label_zh;
    btn.dataset.preset = p.id;
    btn.addEventListener("click", () => applyPreset(p.id));
    camRow.appendChild(btn);
  }
  document.querySelectorAll<HTMLButtonElement>("#light-buttons button[data-light]").forEach((b) => {
    b.addEventListener("click", () => applyLighting(b.dataset.light as LightingPreset));
  });
  const modeBtn = document.getElementById("btn-mode")!;
  modeBtn.addEventListener("click", () => {
    controller.walkMode = !controller.walkMode;
    modeBtn.textContent = controller.walkMode
      ? "模式: 人眼漫步 (1.75m)"
      : "模式: 自由漫游 (WASD+拖拽)";
    modeBtn.classList.toggle("active", controller.walkMode);
  });

  window.addEventListener("keydown", (e) => {
    if (e.key >= "1" && e.key <= "6") {
      const idx = Number(e.key) - 1;
      if (presets[idx]) applyPreset(presets[idx].id);
    }
  });

  window.addEventListener("resize", () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  // Start on requested ?preset=<id> or default Aerial Overview & stream initial chunks
  const urlPreset = new URLSearchParams(window.location.search).get("preset") || "aerial_overview";
  await applyPreset(urlPreset);
  loadingEl.classList.add("hidden");

  window.__HAINAN_APP__ = {
    setPreset: applyPreset,
    setLighting: applyLighting,
    getMetrics: () => ({ ...lastSnapshot, lighting: activeLighting }),
    presets,
  };

  let prevMs = performance.now();
  let streamTick = 0;

  function animate(nowMs: number) {
    requestAnimationFrame(animate);
    const dtMs = Math.min(100, nowMs - prevMs);
    prevMs = nowMs;
    const elapsedSec = nowMs * 0.001;

    controller.update(dtMs * 0.001);
    sky.updateCenter(camera.position);
    water.update(elapsedSec);
    chunkManager.update(elapsedSec);

    streamTick += dtMs;
    if (streamTick > 500) {
      streamTick = 0;
      chunkManager.updateStreaming(camera.position, false);
    }

    renderer.render(scene, camera);
    lastSnapshot = perf.sample(dtMs, renderer, chunkManager, camera, crs);
  }
  requestAnimationFrame(animate);
}

boot().catch((err) => {
  console.error(err);
  const el = document.getElementById("loading-status");
  if (el) el.textContent = `Error: ${err.message}`;
});
