import * as THREE from "three";
import { createLabRenderer } from "./core/renderer";
import { LabCameraController, loadCameraConfig } from "./core/cameras";
import { PathPlayer } from "./core/pathPlayer";
import { LabPerfSampler } from "./core/perf";
import type { ExperimentHandle, ExperimentMountFn, LightPresetName, PerfMetricsReport } from "./core/types";

declare global {
  interface Window {
    __LAB__?: {
      ready: boolean;
      exp: string;
      variant: string;
      camera: string;
      light: string;
      setCamera: (camName: string) => Promise<void>;
      setVariant: (variant: string) => Promise<void>;
      setLight: (light: LightPresetName) => Promise<void>;
      playPath: (pathName: string) => void;
      stopPath: () => void;
      metrics: (sampleSec?: number) => Promise<PerfMetricsReport> | PerfMetricsReport;
    };
  }
}

const experimentModules = {
  ...import.meta.glob("./experiments/*/*/index.ts"),
  ...import.meta.glob("../../../experiments/*/*/index.ts"),
  ...import.meta.glob("../../../experiments/*/realtime/*/index.ts"),
} as Record<string, () => Promise<{ default?: ExperimentMountFn; mount?: ExperimentMountFn }>>;

function resolveModuleLoader(exp: string, variant: string): (() => Promise<{ default?: ExperimentMountFn; mount?: ExperimentMountFn }>) | null {
  const expLower = exp.toLowerCase();
  const vNorm = variant.toLowerCase();
  const candidates = vNorm.startsWith("v") ? [vNorm, vNorm.slice(1)] : [vNorm, `v${vNorm}`, `${expLower}${vNorm}`];

  for (const [key, loader] of Object.entries(experimentModules)) {
    const normKey = key.toLowerCase();
    for (const c of candidates) {
      if (
        normKey.endsWith(`/experiments/${expLower}/${c}/index.ts`) ||
        normKey.endsWith(`/experiments/${expLower}/realtime/${c}/index.ts`)
      ) {
        return loader;
      }
    }
  }
  return null;
}

async function boot() {
  const params = new URLSearchParams(window.location.search);
  const exp = params.get("exp") || "parity";
  let variant = params.get("v") || "1";
  let camName = params.get("cam") || "eye";
  let lightName: LightPresetName = params.get("light") || "noon";
  if (params.get("hud") === "0") {
    document.body.classList.add("clean-hud");
  }

  const appEl = document.getElementById("app")!;
  const metaEl = document.getElementById("hud-meta")!;
  const perfEl = document.getElementById("hud-perf")!;
  const controlsEl = document.getElementById("hud-controls")!;

  const renderer = createLabRenderer(appEl);
  let scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(45, window.innerWidth / Math.max(1, window.innerHeight), 0.1, 3000);
  const camCtrl = new LabCameraController(camera, renderer.domElement);
  const pathPlayer = new PathPlayer(camera);
  const perfSampler = new LabPerfSampler(renderer);

  const cameraConfig = await loadCameraConfig(exp);
  if (!cameraConfig.cameras[camName]) {
    camName = Object.keys(cameraConfig.cameras)[0];
  }
  camCtrl.applyPreset(camName, cameraConfig.cameras[camName]);

  let currentHandle: ExperimentHandle | null = null;

  async function mountVariant(targetVariant: string) {
    if (currentHandle?.dispose) {
      currentHandle.dispose();
    }
    currentHandle = null;
    scene = new THREE.Scene();
    variant = targetVariant;

    const loader = resolveModuleLoader(exp, variant);
    if (!loader) {
      throw new Error(`No experiment module found for exp=${exp}, v=${variant}. Available: ${Object.keys(experimentModules).join(", ")}`);
    }
    const mod = await loader();
    const mountFn = mod.mount ?? mod.default;
    if (!mountFn) {
      throw new Error(`Experiment module for exp=${exp}, v=${variant} does not export mount or default`);
    }
    const handle = await mountFn({
      scene,
      camera,
      renderer,
      exp,
      variant,
      light: lightName,
      cameraConfig,
    });
    currentHandle = handle ?? null;
    if (currentHandle?.setLight) {
      await currentHandle.setLight(lightName);
    }
    updateHudButtons();
  }

  async function setCamera(targetCam: string) {
    pathPlayer.stop();
    if (!cameraConfig.cameras[targetCam]) {
      throw new Error(`Unknown camera preset '${targetCam}' in ${exp}.json`);
    }
    camName = targetCam;
    camCtrl.applyPreset(camName, cameraConfig.cameras[camName]);
    updateHudButtons();
  }

  async function setLight(targetLight: LightPresetName) {
    lightName = targetLight;
    if (currentHandle?.setLight) {
      await currentHandle.setLight(lightName);
    }
    updateHudButtons();
  }

  function updateHudButtons() {
    metaEl.textContent = `exp=${exp} | v=${variant} | cam=${camName} | light=${lightName} | ${perfSampler.gpuInfo.renderer}`;
    controlsEl.innerHTML = "";
    for (const name of Object.keys(cameraConfig.cameras)) {
      const btn = document.createElement("button");
      btn.textContent = name;
      btn.classList.toggle("active", name === camName);
      btn.onclick = () => setCamera(name);
      controlsEl.appendChild(btn);
    }
    for (const l of ["noon", "golden", "overcast"]) {
      const btn = document.createElement("button");
      btn.textContent = l;
      btn.classList.toggle("active", l === lightName);
      btn.onclick = () => setLight(l);
      controlsEl.appendChild(btn);
    }
  }

  await mountVariant(variant);

  window.addEventListener("resize", () => {
    camera.aspect = window.innerWidth / Math.max(1, window.innerHeight);
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  // Render initial warm-up frames before marking ready
  renderer.render(scene, camera);

  window.__LAB__ = {
    ready: true,
    exp,
    variant,
    camera: camName,
    light: lightName,
    setCamera: async (c: string) => {
      await setCamera(c);
      window.__LAB__!.camera = camName;
    },
    setVariant: async (v: string) => {
      await mountVariant(v);
      window.__LAB__!.variant = variant;
    },
    setLight: async (l: LightPresetName) => {
      await setLight(l);
      window.__LAB__!.light = lightName;
    },
    playPath: (pathName: string) => {
      pathPlayer.play(pathName, cameraConfig.paths?.[pathName]);
    },
    stopPath: () => {
      pathPlayer.stop();
    },
    metrics: (sampleSec = 0) => {
      const meta = { exp, variant, camera: camName, light: lightName };
      if (sampleSec > 0) {
        return perfSampler.sampleWindow(sampleSec, meta);
      }
      return perfSampler.snapshot(meta);
    },
  };

  let prevMs = performance.now();
  let hudTick = 0;

  function frame(nowMs: number) {
    requestAnimationFrame(frame);
    const dtMs = nowMs - prevMs;
    prevMs = nowMs;
    const dtSec = Math.min(0.1, Math.max(0, dtMs * 0.001));
    const elapsedSec = nowMs * 0.001;

    if (pathPlayer.isPlaying) {
      pathPlayer.update(dtSec);
    } else {
      camCtrl.update(dtSec);
    }

    currentHandle?.update?.(dtSec, elapsedSec);
    perfSampler.beginGpuFrame();
    renderer.render(scene, camera);
    perfSampler.endGpuFrame();

    const meta = { exp, variant, camera: camName, light: lightName };
    perfSampler.recordFrame(dtMs, meta);

    hudTick += dtMs;
    if (hudTick > 350) {
      hudTick = 0;
      const snap = perfSampler.snapshot(meta);
      perfEl.textContent = `${snap.fps} fps | p50 ${snap.frame_ms_p50}ms | p95 ${snap.frame_ms_p95}ms | calls ${snap.draw_calls} | tris ${(snap.triangles / 1000).toFixed(1)}k`;
    }
  }

  requestAnimationFrame(frame);
}

boot().catch((err) => {
  console.error(err);
  const el = document.getElementById("hud-meta");
  if (el) el.textContent = `ERROR: ${err.message}`;
});
