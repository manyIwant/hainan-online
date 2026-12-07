import * as THREE from "three";
import { createLabRenderer } from "./core/renderer";
import { LabPerfSampler } from "./core/perf";
import type { CityManifest, NavMode, TerrainAndSdfData, WeatherPreset } from "./city/types";
import { createMasterMaterialLibrary } from "./city/materials";
import { createAtmosphereSystem } from "./city/atmosphere";
import { createTerrainSystem } from "./city/terrain";
import { createOceanAndLandmarkSystem } from "./city/ocean";
import { createFloraAndStreetSystem } from "./city/floraAndStreet";
import { createCityChunkManager } from "./city/chunkManager";
import { createCityController, type PathSpec } from "./city/controls";

interface R2CameraConfig {
  cameras: Record<string, { label: string; position: [number, number, number]; target: [number, number, number]; fov_y_deg: number }>;
  paths: Record<string, PathSpec>;
}

function formatHour(h: number): string {
  const hr = Math.floor(((h % 24) + 24) % 24);
  const mn = Math.floor((((h % 1) + 1) % 1) * 60);
  return `${String(hr).padStart(2, "0")}:${String(mn).padStart(2, "0")}`;
}

async function bootstrapCity() {
  const container = document.getElementById("app")!;
  const loadingEl = document.getElementById("loading-screen")!;
  const loadingMsg = document.getElementById("loading-msg")!;

  const params = new URLSearchParams(window.location.search);
  const initCam = params.get("cam") || "walk_street";
  const initWeather = (params.get("weather") as WeatherPreset) || "noon";
  const initHourParam = params.get("hour");
  const initClean = params.get("clean") === "1" || params.get("hideHud") === "1";
  const initDebug = params.get("debug") === "1";

  if (initClean) document.body.classList.add("clean-ui");
  if (initDebug) document.body.classList.add("show-debug");

  const renderer = createLabRenderer(container);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(54, window.innerWidth / window.innerHeight, 0.15, 5000);
  const perf = new LabPerfSampler(renderer);

  // 1. Fetch core city data & camera config in parallel
  loadingMsg.textContent = "加载三亚湾 GIS 城市清单与海岸地形...";
  const [manifest, terrainData, camCfg] = (await Promise.all([
    fetch("/art-lab/round2/data/city_manifest.json").then((r) => r.json()),
    fetch("/art-lab/round2/data/terrain_and_sdf.json").then((r) => r.json()),
    fetch("/art-lab/cameras/R2.json").then((r) => r.json()),
  ])) as [CityManifest, TerrainAndSdfData, R2CameraConfig];

  // 2. Master PBR Materials + Unified Atmosphere (E1 CSM + RainShelter + HeightFog + E3 Cumulus)
  loadingMsg.textContent = "初始化统一 PBR 母材质与北纬 18° 大气光照...";
  const palmWindTime = { value: 0 };
  const mats = createMasterMaterialLibrary(palmWindTime);
  const atmo = createAtmosphereSystem(scene, camera, renderer, mats);
  const csmSetup = (m: THREE.Material) => atmo.setupMaterial(m);

  // 3. Terrain & SDF
  const terrain = createTerrainSystem(terrainData, mats, csmSetup);
  scene.add(terrain.group);

  // 4. Parallel load: Ocean + Phoenix Island + Far Skyline, Flora + Roads + Furniture, Spatial Building Chunks
  loadingMsg.textContent = "构建三亚湾海陆城切片、凤凰岛、植被与空间分块...";
  const chunkMgr = createCityChunkManager(manifest, mats, csmSetup);
  const [oceanSys, floraSys] = await Promise.all([
    createOceanAndLandmarkSystem(terrain, mats),
    createFloraAndStreetSystem(manifest, terrain, mats, csmSetup),
    chunkMgr.loadAll(),
  ]);

  scene.add(oceanSys.group);
  scene.add(floraSys.group);
  scene.add(chunkMgr.group);

  // Deploy building facade AC units & rooftop solar heaters / water tanks via GPU instancing
  await floraSys.deployBuildingProps(chunkMgr.acUnits, chunkMgr.solarHeaters, chunkMgr.waterTanks);

  // Bake E1 RainShelter top-down heightmap from all LOD0 Qilou & building roofs
  atmo.bakeRainShelter(chunkMgr.shelterMeshes);

  // Apply initial weather / hour
  atmo.applyWeather(initWeather);
  if (initHourParam !== null && Number.isFinite(Number(initHourParam))) {
    atmo.setHour(Number(initHourParam));
  }

  // 5. Wire UI element references BEFORE creating controller so onModeChanged can safely sync UI
  const modeBtns = Array.from(document.querySelectorAll<HTMLButtonElement>("[data-mode]"));
  const weatherBtns = Array.from(document.querySelectorAll<HTMLButtonElement>("[data-weather]"));
  const hourSlider = document.getElementById("time-slider") as HTMLInputElement;
  const hourLabel = document.getElementById("time-readout")!;
  const bmContainer = document.getElementById("bookmark-bar")!;
  const tourSelect = document.getElementById("tour-select") as HTMLSelectElement;
  const debugBody = document.getElementById("debug-body")!;
  const statusChip = document.getElementById("status-chip")!;

  let ctrlRef: ReturnType<typeof createCityController> | null = null;
  function syncUiState(curMode?: NavMode) {
    const m = curMode ?? ctrlRef?.mode ?? "walk";
    modeBtns.forEach((b) => b.classList.toggle("active", b.dataset.mode === m));
    weatherBtns.forEach((b) => b.classList.toggle("active", b.dataset.weather === atmo.currentWeather));
    hourSlider.value = atmo.currentHour.toFixed(2);
    hourLabel.textContent = formatHour(atmo.currentHour);
  }

  // 6. Navigation controller
  const ctrl = createCityController(
    camera,
    renderer.domElement,
    terrain,
    manifest.collision_aabbs,
    (mode) => syncUiState(mode)
  );
  ctrlRef = ctrl;

  let activeCamId = initCam;
  if (camCfg.cameras[initCam]) {
    const spec = camCfg.cameras[initCam];
    const mode: NavMode = initCam.startsWith("aerial")
      ? "aerial"
      : initCam.startsWith("drive")
        ? "drive"
        : "walk";
    ctrl.setMode(mode);
    ctrl.setCameraPose(spec.position, spec.target, spec.fov_y_deg);
  } else {
    const bm = manifest.bookmarks.find((b) => b.id === initCam) || manifest.bookmarks[0];
    if (bm) ctrl.jumpBookmark(bm);
  }

  // Resize handler
  const onResize = () => {
    const w = window.innerWidth;
    const h = window.innerHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
    mats.wetnessUniforms.uViewportSize.value.set(w, h);
    atmo.csm.updateFrustums();
  };
  window.addEventListener("resize", onResize);
  mats.wetnessUniforms.uViewportSize.value.set(window.innerWidth, window.innerHeight);

  // Wire UI event listeners

  modeBtns.forEach((b) => {
    b.addEventListener("click", () => {
      ctrl.setMode(b.dataset.mode as NavMode);
      syncUiState();
    });
  });

  weatherBtns.forEach((b) => {
    b.addEventListener("click", () => {
      atmo.applyWeather(b.dataset.weather as WeatherPreset);
      syncUiState();
    });
  });

  hourSlider.addEventListener("input", () => {
    const h = Number(hourSlider.value);
    atmo.setHour(h, { overcast: atmo.overcastFactor > 0.5, rain: atmo.rainFactor > 0.5 });
    hourLabel.textContent = formatHour(h);
  });

  manifest.bookmarks.forEach((bm, idx) => {
    const btn = document.createElement("button");
    btn.className = "chip-btn";
    btn.textContent = `${idx + 1} ${bm.label}`;
    btn.addEventListener("click", () => {
      activeCamId = bm.id;
      ctrl.jumpBookmark(bm);
      syncUiState();
    });
    bmContainer.appendChild(btn);
  });

  tourSelect.addEventListener("change", () => {
    const pid = tourSelect.value;
    if (!pid) {
      ctrl.stopPath();
    } else if (camCfg.paths[pid]) {
      ctrl.playPath(pid, camCfg.paths[pid]);
    }
  });

  document.getElementById("btn-help")?.addEventListener("click", () => {
    document.body.classList.toggle("show-help");
  });
  document.getElementById("btn-debug")?.addEventListener("click", () => {
    document.body.classList.toggle("show-debug");
  });

  // Keyboard shortcuts: 1-6 bookmarks, H help, D debug drawer, V toggle mode
  window.addEventListener("keydown", (e) => {
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement) return;
    if (e.key >= "1" && e.key <= "6") {
      const bm = manifest.bookmarks[Number(e.key) - 1];
      if (bm) {
        activeCamId = bm.id;
        ctrl.jumpBookmark(bm);
        syncUiState();
      }
    } else if (e.key === "d" || e.key === "D") {
      document.body.classList.toggle("show-debug");
    } else if (e.key === "h" || e.key === "H") {
      document.body.classList.toggle("show-help");
    }
  });

  syncUiState();

  // Hide loading overlay cleanly
  loadingEl.classList.add("hidden");
  setTimeout(() => loadingEl.remove(), 350);

  // 7. Render Loop
  const hiddenForPlanar: THREE.Object3D[] = [...floraSys.roadSurfaceMeshes, oceanSys.oceanMesh];
  let prevMs = performance.now();
  let elapsedSec = 0;
  let lastDebugUpdate = 0;
  let frameCount = 0;

  // Estimate GPU texture VRAM cleanly from loaded textures
  function estimateTextureVramMb(): number {
    let bytes = 0;
    const seen = new Set<string>();
    const addTex = (t: THREE.Texture | null | undefined) => {
      if (!t || seen.has(t.uuid)) return;
      seen.add(t.uuid);
      const img = t.image as { width?: number; height?: number } | undefined;
      if (img && img.width && img.height) {
        // RGBA8 + mipmap chain (~1.33x)
        bytes += img.width * img.height * 4 * 1.33;
      }
    };
    for (const t of mats.textures) addTex(t);
    addTex(terrain.sdfTex);
    return Number((bytes / (1024 * 1024)).toFixed(2));
  }

  let paused = false;

  function renderFrame(dtMs: number) {
    const dtSec = Math.min(0.05, Math.max(0.001, dtMs / 1000));
    elapsedSec += dtSec;
    palmWindTime.value = elapsedSec;

    ctrl.update(dtSec);
    chunkMgr.update(camera);
    terrain.update(elapsedSec, camera.position.y, atmo.sunDir, atmo.csm.lights[0]?.intensity ?? 3.8);
    oceanSys.update(elapsedSec, camera, atmo);
    atmo.update(dtSec, elapsedSec, hiddenForPlanar);

    perf.beginGpuFrame();
    renderer.render(scene, camera);
    perf.endGpuFrame();

    perf.recordFrame(dtMs, {
      exp: "R2",
      variant: "sanya_bay_slice_01",
      camera: activeCamId,
      light: atmo.currentWeather,
    });
    frameCount++;
  }

  let rafId = 0;

  function animate(nowMs: number) {
    rafId = 0;
    if (paused) {
      prevMs = nowMs;
      return;
    }
    rafId = requestAnimationFrame(animate);
    const dtMs = nowMs - prevMs;
    prevMs = nowMs;
    renderFrame(dtMs);

    if (nowMs - lastDebugUpdate > 250) {
      lastDebugUpdate = nowMs;
      const snap = perf.snapshot({
        exp: "R2",
        variant: "sanya_bay_slice_01",
        camera: activeCamId,
        light: atmo.currentWeather,
      });
      const cs = chunkMgr.getSummary();
      const modeName = { walk: "步行", drive: "驾驶", free: "自由", aerial: "航拍" }[ctrl.mode];
      statusChip.textContent = `${modeName} · ${formatHour(atmo.currentHour)} · ${snap.fps.toFixed(0)} FPS`;

      if (document.body.classList.contains("show-debug")) {
        debugBody.innerHTML = [
          `<div><b>GPU</b>: ${snap.gpu_renderer}</div>`,
          `<div><b>FPS / p95</b>: ${snap.fps} fps / ${snap.frame_ms_p95} ms ${snap.gpu_ms_p95 ? `(GPU ${snap.gpu_ms_p95} ms)` : ""}</div>`,
          `<div><b>Calls / Tris</b>: ${snap.draw_calls} calls / ${(snap.triangles / 1000).toFixed(1)}k tris</div>`,
          `<div><b>Geoms / Tex</b>: ${snap.geometries} geoms / ${snap.textures} tex (~${estimateTextureVramMb()} MB)</div>`,
          `<div><b>Chunks</b>: ${cs.visibleChunks}/${cs.totalChunks} vis (LOD0:${cs.lod0Active}, LOD1:${cs.lod1Active}, Blds:${cs.totalBuildings})</div>`,
          `<div><b>Instances</b>: Flora ${floraSys.stats.floraInstances} · Furn ${floraSys.stats.furnitureInstances} · Props ${floraSys.stats.buildingPropInstances}</div>`,
          `<div><b>Pos (ENU)</b>: (${ctrl.position.x.toFixed(1)}, ${ctrl.position.y.toFixed(1)}, ${ctrl.position.z.toFixed(1)}) · SDF ${terrain.sampleCoastSdf(ctrl.position.x, ctrl.position.z).toFixed(1)}m</div>`,
        ].join("");
      }
    }
  }

  rafId = requestAnimationFrame(animate);

  // 8. Expose clean automation & verification handle on window.__CITY__
  const cityApi = {
    ready: true,
    slice: manifest.slice_name,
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
    stepFrame(dtMs = 16.67) {
      renderFrame(dtMs);
    },
    setCamera(camId: string) {
      activeCamId = camId;
      if (camCfg.cameras[camId]) {
        const spec = camCfg.cameras[camId];
        const mode: NavMode = camId.startsWith("aerial")
          ? "aerial"
          : camId.startsWith("drive")
            ? "drive"
            : "walk";
        ctrl.setMode(mode);
        ctrl.setCameraPose(spec.position, spec.target, spec.fov_y_deg);
        syncUiState();
        return true;
      }
      const bm = manifest.bookmarks.find((b) => b.id === camId);
      if (bm) {
        ctrl.jumpBookmark(bm);
        syncUiState();
        return true;
      }
      return false;
    },
    setCameraPose(pos: [number, number, number], target: [number, number, number], fov = 54) {
      ctrl.setCameraPose(pos, target, fov);
    },
    setMode(m: NavMode) {
      ctrl.setMode(m);
      syncUiState();
    },
    setWeather(w: WeatherPreset) {
      atmo.applyWeather(w);
      syncUiState();
    },
    setHour(h: number, opts?: { overcast?: boolean; rain?: boolean }) {
      atmo.setHour(h, opts);
      syncUiState();
    },
    setCleanUi(clean: boolean) {
      document.body.classList.toggle("clean-ui", clean);
    },
    setDebugHud(show: boolean) {
      document.body.classList.toggle("show-debug", show);
    },
    playPath(pathId: string, durationSec?: number) {
      const spec = camCfg.paths[pathId];
      if (!spec) return false;
      ctrl.playPath(pathId, spec, durationSec);
      return true;
    },
    stopPath() {
      ctrl.stopPath();
    },
    stepMoveTest(forwardM: number, rightM = 0) {
      return ctrl.stepMoveTest(forwardM, rightM);
    },
    sampleGround(x: number, z: number) {
      return { height: terrain.sampleGroundHeight(x, z), sdf: terrain.sampleCoastSdf(x, z) };
    },
    async metrics(sampleSec = 3) {
      const rep = await perf.sampleWindow(sampleSec, {
        exp: "R2",
        variant: "sanya_bay_slice_01",
        camera: activeCamId,
        light: atmo.currentWeather,
      });
      return {
        ...rep,
        vram_est_mb: estimateTextureVramMb(),
        chunks: chunkMgr.getSummary(),
        flora_instances: floraSys.stats.floraInstances,
        furniture_instances: floraSys.stats.furnitureInstances,
        building_prop_instances: floraSys.stats.buildingPropInstances,
      };
    },
    getState() {
      return {
        ready: true,
        frameCount,
        mode: ctrl.mode,
        weather: atmo.currentWeather,
        hour: Number(atmo.currentHour.toFixed(2)),
        cameraId: activeCamId,
        position: [Number(ctrl.position.x.toFixed(2)), Number(ctrl.position.y.toFixed(2)), Number(ctrl.position.z.toFixed(2))],
        collisionCount: ctrl.collisionCount,
        activePathId: ctrl.activePathId,
        vramEstMb: estimateTextureVramMb(),
        chunks: chunkMgr.getSummary(),
        stats: floraSys.stats,
      };
    },
    listCameras() {
      return Object.keys(camCfg.cameras);
    },
    listBookmarks() {
      return manifest.bookmarks;
    },
    listPaths() {
      return Object.keys(camCfg.paths);
    },
  };

  (window as unknown as { __CITY__: typeof cityApi }).__CITY__ = cityApi;
}

bootstrapCity().catch((err) => {
  console.error("[cityMain] Fatal boot error:", err);
  const msg = document.getElementById("loading-msg");
  if (msg) msg.textContent = `加载失败: ${String(err)}`;
});
