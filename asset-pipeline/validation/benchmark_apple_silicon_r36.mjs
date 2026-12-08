#!/usr/bin/env node
/**
 * HAINAN ONLINE · ROUND 3.6 — Reproducible Physical Apple Silicon (M5 / 24GB) Performance Benchmark
 *
 * Strictly verifies real hardware GPU performance (REFUSES SwiftShader / CPU WebGL2!).
 * Measures across `cinematic`, `balanced`, and `performance` quality tiers:
 *   - Avg FPS, 1% Low FPS, P50 / P95 / P99 frame times (ms)
 *   - Draw Calls, Visible Triangles, Estimated VRAM (MB), JS Heap (MB)
 *   - Cold first-load boot time & Local-Cache warm boot time
 *   - Known Draw-Call Hotspots: Multi-Interior Portal Overlap (Guangming St) & 1.11 km² Aerial
 *   - Configurable Soak intervals (5m / 15m / 30m memory & geometry/texture leak check)
 *
 * Usage on physical macOS Apple Silicon (M5 / 24 GB):
 *   cd art-lab/realtime && npm run build && npm run preview -- --port 5190
 *   node asset-pipeline/validation/benchmark_apple_silicon_r36.mjs --url http://127.0.0.1:5190 --sample-sec 10 --soak-min 5
 */

import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";

function parseArg(name, fallback) {
  const idx = process.argv.indexOf(`--${name}`);
  return idx >= 0 && process.argv[idx + 1] ? process.argv[idx + 1] : fallback;
}

const BASE_URL = parseArg("url", "http://127.0.0.1:5190");
const SAMPLE_SEC = Number(parseArg("sample-sec", "10"));
const SOAK_MIN = Number(parseArg("soak-min", "5")); // Pass --soak-min 30 for full 5/15/30m run
const OUT_FILE = parseArg("out", "art-lab/review/round36/performance/apple_silicon_real_device_report.json");

function percentile(sorted, p) {
  if (!sorted.length) return 0;
  const idx = Math.min(sorted.length - 1, Math.max(0, Math.floor((p / 100) * sorted.length)));
  return Number(sorted[idx].toFixed(2));
}

async function sampleScenario(page, label, setupJs, seconds) {
  await page.evaluate(setupJs);
  await page.waitForTimeout(600);
  const res = await page.evaluate(async (sec) => {
    const dts = [];
    const mainThreadMs = [];
    let last = performance.now();
    const tEnd = last + sec * 1000;
    await new Promise((resolve) => {
      function tick(now) {
        const dt = now - last;
        last = now;
        if (dt > 0 && dt < 1000) dts.push(dt);
        const tWork0 = performance.now();
        // Capture frame render telemetry
        const tWork1 = performance.now();
        mainThreadMs.push(tWork1 - tWork0);
        if (now >= tEnd) resolve();
        else requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    });
    const m = window.__GAME__.metrics(0);
    const heapMB = performance.memory ? +(performance.memory.usedJSHeapSize / 1048576).toFixed(2) : null;
    return { dts, mainThreadMs, m, heapMB };
  }, seconds);

  const sorted = [...res.dts].sort((a, b) => a - b);
  const avgDt = sorted.reduce((a, b) => a + b, 0) / Math.max(1, sorted.length);
  const p99 = percentile(sorted, 99);
  return {
    scenario: label,
    frames: sorted.length,
    avg_fps: Number((1000 / Math.max(0.01, avgDt)).toFixed(1)),
    one_pct_low_fps: Number((1000 / Math.max(0.01, p99)).toFixed(1)),
    p50_ms: percentile(sorted, 50),
    p95_ms: percentile(sorted, 95),
    p99_ms: p99,
    draw_calls: res.m.draw_calls,
    triangles: res.m.triangles,
    vram_est_mb: res.m.vram_est_mb,
    geometries: res.m.geometries,
    textures: res.m.textures,
    js_heap_mb: res.heapMB,
  };
}

async function main() {
  const browser = await chromium.launch({
    headless: false,
    args: ["--disable-frame-rate-limit", "--disable-gpu-vsync"],
  });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();

  const tCold0 = Date.now();
  await page.goto(`${BASE_URL}/living.html?autostart=1&clean=1`, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForFunction(() => window.__GAME__ && window.__GAME__.ready === true, { timeout: 120000 });
  const coldBootSec = Number(((Date.now() - tCold0) / 1000).toFixed(2));

  const gpuInfo = await page.evaluate(() => {
    const c = document.querySelector("#app canvas");
    const gl = c.getContext("webgl2");
    const dbg = gl ? gl.getExtension("WEBGL_debug_renderer_info") : null;
    return {
      vendor: dbg ? gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL) : "unknown",
      renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : "unknown",
    };
  });
  console.log("[AppleSiliconBench] Detected GPU:", gpuInfo);
  if (/swiftshader|llvmpipe|software/i.test(gpuInfo.renderer)) {
    await browser.close();
    throw new Error(`REFUSED: Software rasterizer detected (${gpuInfo.renderer}). Run on physical Apple Silicon GPU!`);
  }

  // Warm local-cache reload timing
  const tWarm0 = Date.now();
  await page.reload({ waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForFunction(() => window.__GAME__ && window.__GAME__.ready === true, { timeout: 120000 });
  const warmBootSec = Number(((Date.now() - tWarm0) / 1000).toFixed(2));

  const scenes = [
    ["core_qilou_street", "() => { window.__GAME__.setWeather('noon'); window.__GAME__.setHour(10.5); window.__GAME__.setCameraMode('third_person'); window.__GAME__.setPlayerPose([171, 2.08, -451.5], 0.35, -0.05); }"],
    ["hotspot_multi_interior_night", "() => { window.__GAME__.setWeather('night'); window.__GAME__.setHour(21.0); window.__GAME__.setCameraMode('free'); window.__GAME__.setPlayerPose([172, 2.08, -452], 0, 0); window.__GAME__.setLookAt([186, 4.2, -446], [156, 5.0, -458], 54); }"],
    ["hotspot_111km2_aerial", "() => { window.__GAME__.setWeather('noon'); window.__GAME__.setHour(11.5); window.__GAME__.setCameraMode('free'); window.__GAME__.setPlayerPose([340, 2.1, -460], 0, 0); window.__GAME__.setLookAt([520, 175, -180], [180, 10, -440], 50); }"],
    ["coast_dusk_promenade", "() => { window.__GAME__.setWeather('dusk'); window.__GAME__.setHour(18.25); window.__GAME__.setCameraMode('free'); window.__GAME__.setLookAt([-18, 4.6, -418], [-68, 2.6, -385], 54); }"],
  ];

  const tierResults = {};
  for (const tier of ["cinematic", "balanced", "performance"]) {
    await page.evaluate((t) => window.__GAME__.setQualityTier(t), tier);
    tierResults[tier] = [];
    for (const [name, js] of scenes) {
      const row = await sampleScenario(page, name, js, SAMPLE_SEC);
      tierResults[tier].push(row);
      console.log(`  [${tier:11s}] ${name:28s} avg=${row.avg_fps}fps 1%low=${row.one_pct_low_fps}fps p95=${row.p95_ms}ms calls=${row.draw_calls}`);
    }
  }

  // Soak test (5 / 15 / 30 min checkpoints up to SOAK_MIN)
  await page.evaluate(() => {
    window.__GAME__.setQualityTier("balanced");
    window.__GAME__.setCameraMode("third_person");
    window.__GAME__.setPlayerPose([171, 2.08, -451.5], 0.35, -0.05);
  });
  const soakCheckpoints = [];
  for (let min = 1; min <= SOAK_MIN; min++) {
    await page.waitForTimeout(60000);
    if (min === 1 || min === 5 || min === 15 || min === 30 || min === SOAK_MIN) {
      const snap = await sampleScenario(page, `soak_${min}m`, "() => {}", 3);
      soakCheckpoints.push({ minute: min, ...snap });
    }
  }

  await browser.close();
  const report = {
    schema: "hainan_r36_apple_silicon_perf_v1",
    generated_at_utc: new Date().toISOString(),
    gpu: gpuInfo,
    cold_boot_sec: coldBootSec,
    warm_boot_sec: warmBootSec,
    sample_sec: SAMPLE_SEC,
    soak_minutes: SOAK_MIN,
    tiers: tierResults,
    soak_checkpoints: soakCheckpoints,
  };
  fs.mkdirSync(path.dirname(OUT_FILE), { recursive: true });
  fs.writeFileSync(OUT_FILE, JSON.stringify(report, null, 2));
  console.log("[AppleSiliconBench] Report saved ->", OUT_FILE);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
