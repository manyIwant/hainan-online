#!/usr/bin/env node
/**
 * HAINAN ONLINE · ROUND 5 (PROJECT REAL SANYA) — Real Apple Silicon M5 Desktop Benchmark Harness.
 *
 * Refuses to certify software rasterizers (SwiftShader / llvmpipe / Mesa).
 * Designed to run on physical Apple Silicon MacBook Air M5 / 24 GB across all 10 Section 11 scenarios:
 *   1. high_density_urban  2. residential  3. coast  4. hotel_haitang  5. mountain_slope
 *   6. aerial_overview  7. cross_district_drive  8. multi_character_plaza  9. night  10. rain
 */
import fs from "node:fs";
import path from "node:path";

const TARGET_URL = process.argv[2] || "http://127.0.0.1:4173/living.html?autostart=1&clean=1";

async function main() {
  let playwright;
  try {
    playwright = await import("playwright");
  } catch {
    console.error("[R5-M5-BENCH] Please install playwright (`npm i -D playwright`) before running on Apple Silicon.");
    process.exit(1);
  }

  const browser = await playwright.chromium.launch({ headless: false });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  await page.goto(TARGET_URL, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForFunction(() => window.__GAME__ && window.__GAME__.ready === true, { timeout: 120000 });

  const gpuInfo = await page.evaluate(() => {
    const c = document.querySelector("#app canvas");
    const gl = c ? c.getContext("webgl2") || c.getContext("webgl") : null;
    if (!gl) return { renderer: "NONE", vendor: "NONE" };
    const ext = gl.getExtension("WEBGL_debug_renderer_info");
    return {
      vendor: ext ? gl.getParameter(ext.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR),
      renderer: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
    };
  });

  if (/swiftshader|llvmpipe|software|mesa/i.test(gpuInfo.renderer)) {
    console.error(`[R5-M5-BENCH] REFUSED! Software rasterizer detected: "${gpuInfo.renderer}". Physical Apple Silicon hardware required.`);
    await browser.close();
    process.exit(2);
  }

  const scenarios = [
    { id: "high_density_urban", setup: "window.__GAME__.teleportToDistrict('tianya')" },
    { id: "residential", setup: "window.__GAME__.teleportToDistrict('jiyang')" },
    { id: "coast", setup: "window.__GAME__.teleportToLandmark('lm_coconut_dream_pavilion')" },
    { id: "hotel_haitang", setup: "window.__GAME__.teleportToLandmark('lm_haitang_dutyfree')" },
    { id: "mountain_slope", setup: "window.__GAME__.teleportToLandmark('lm_luhuitou_peak')" },
    { id: "aerial_overview", setup: "window.__GAME__.setLookAt([65,95,-320],[160,6,-475],54)" },
    { id: "cross_district_drive", setup: "window.__GAME__.driveContinuousRouteStep('tianya_to_jiyang', 0.45)" },
    { id: "multi_character_plaza", setup: "window.__GAME__.setPlayerPose([170,2.08,-451],0,0)" },
    { id: "night", setup: "window.__GAME__.setHour(21.0)" },
    { id: "rain", setup: "window.__GAME__.setWeather('post_rain')" },
  ];

  const results = {};
  for (const sc of scenarios) {
    await page.evaluate(sc.setup);
    await page.waitForTimeout(1200);
    const sample = await page.evaluate(async () => {
      const times = [];
      let prev = performance.now();
      for (let i = 0; i < 180; i++) {
        await new Promise((r) => requestAnimationFrame(r));
        const now = performance.now();
        times.push(now - prev);
        prev = now;
      }
      times.sort((a, b) => a - b);
      const mean = times.reduce((a, b) => a + b, 0) / times.length;
      const p50 = times[Math.floor(times.length * 0.5)];
      const p95 = times[Math.floor(times.length * 0.95)];
      const p99 = times[Math.floor(times.length * 0.99)];
      const m = window.__GAME__.metrics(0);
      return {
        avg_fps: Number((1000 / mean).toFixed(1)),
        low_1pct_fps: Number((1000 / p99).toFixed(1)),
        p50_ms: Number(p50.toFixed(2)),
        p95_ms: Number(p95.toFixed(2)),
        p99_ms: Number(p99.toFixed(2)),
        draw_calls: m.draw_calls,
        triangles: m.triangles,
        vram_est_mb: m.vram_est_mb,
      };
    });
    results[sc.id] = sample;
    console.log(`[R5-M5-BENCH] ${sc.id}: avg=${sample.avg_fps}fps 1%low=${sample.low_1pct_fps}fps calls=${sample.draw_calls}`);
  }

  const outPath = path.resolve("art-lab/review/round5/perf/apple_silicon_m5_benchmark.json");
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, JSON.stringify({ generated_at_utc: new Date().toISOString(), gpuInfo, scenarios: results }, null, 2));
  await browser.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
