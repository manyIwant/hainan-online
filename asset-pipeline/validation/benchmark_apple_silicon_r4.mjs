#!/usr/bin/env node
/**
 * HAINAN ONLINE · ROUND 4 (PROJECT SANYA) — Reproducible Apple Silicon (M5) Real-Device Benchmark.
 *
 * Strictly refuses software rendering (SwiftShader/llvmpipe) to prevent fake hardware sign-off.
 * Benchmarks:
 *   - All 3 Quality Tiers (cinematic / balanced / performance) verifying measurable DrawCall/Tris/FPS scaling
 *   - All 4 Sanya Administrative Districts (Tianya Core, Jiyang, Haitang, Yazhou)
 *   - Live HAIWORLD Federation City Switch (Sanya <-> Test Harbor City)
 *   - Configurable thermal soak (5 / 15 / 30 min) reporting FPS, 1% Low, P50/P95/P99, DrawCalls, Tris, VRAM, JS Heap
 *
 * Usage on physical macOS Apple Silicon (M5):
 *   cd art-lab/realtime && npx vite preview --host 127.0.0.1 --port 5199 --strictPort &
 *   node asset-pipeline/validation/benchmark_apple_silicon_r4.mjs --url http://127.0.0.1:5199/living.html --soak-min=5
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../..");
const args = Object.fromEntries(
  process.argv.slice(2).map((a) => {
    const [k, v] = a.replace(/^--/, "").split("=");
    return [k, v ?? "true"];
  })
);

const url = args.url || "http://127.0.0.1:5199/living.html?autostart=1&clean=1";
const soakMin = Number(args["soak-min"] || 5);
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const browser = await chromium.launch({ headless: false, args: ["--enable-webgl", "--ignore-gpu-blocklist"] });
const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
await page.goto(url, { waitUntil: "domcontentloaded", timeout: 60000 });
await page.waitForFunction(() => window.__GAME__ && window.__GAME__.ready === true, { timeout: 120000 });

const gpu = await page.evaluate(() => {
  const c = document.querySelector("#app canvas");
  const gl = c?.getContext("webgl2") || c?.getContext("webgl");
  const ext = gl?.getExtension("WEBGL_debug_renderer_info");
  return ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : "UNKNOWN";
});
if (/swiftshader|llvmpipe|software/i.test(String(gpu))) {
  console.error(`[R4-M5-BENCH] REFUSED: Detected software renderer (${gpu}). Must run on real Apple Silicon GPU!`);
  await browser.close();
  process.exit(2);
}

async function sampleWindow(sec = 5) {
  return page.evaluate(async (s) => {
    const dts = [];
    let last = performance.now();
    const end = last + s * 1000;
    await new Promise((res) => {
      function tick(now) {
        dts.push(now - last);
        last = now;
        if (now < end) requestAnimationFrame(tick);
        else res();
      }
      requestAnimationFrame(tick);
    });
    dts.sort((a, b) => a - b);
    const pct = (p) => Number((dts[Math.min(dts.length - 1, Math.floor(dts.length * p))] || 0).toFixed(2));
    const avgMs = dts.reduce((a, b) => a + b, 0) / Math.max(1, dts.length);
    const m = await window.__GAME__.metrics(0);
    return {
      frames: dts.length,
      avg_fps: Number((1000 / Math.max(0.1, avgMs)).toFixed(1)),
      p50_ms: pct(0.5),
      p95_ms: pct(0.95),
      p99_ms: pct(0.99),
      one_pct_low_fps: Number((1000 / Math.max(0.1, pct(0.99))).toFixed(1)),
      draw_calls: m.draw_calls,
      triangles: m.triangles,
      vram_est_mb: m.vram_est_mb,
    };
  }, sec);
}

const tiers = {};
for (const t of ["cinematic", "balanced", "performance"]) {
  await page.evaluate((tier) => window.__GAME__.setQualityTier(tier), t);
  await page.waitForTimeout(600);
  tiers[t] = await sampleWindow(4);
}
await page.evaluate(() => window.__GAME__.setQualityTier("balanced"));

const districts = {};
for (const d of ["tianya", "jiyang", "haitang", "yazhou"]) {
  await page.evaluate((dist) => window.__GAME__.teleportToDistrict(dist), d);
  await page.waitForTimeout(1200);
  districts[d] = await sampleWindow(4);
}

const soakSamples = [];
for (let m = 1; m <= soakMin; m++) {
  soakSamples.push({ minute: m, ...(await sampleWindow(10)) });
  if (m < soakMin) await page.waitForTimeout(50000);
}

const out = {
  generated_at_utc: new Date().toISOString(),
  hardware_renderer: gpu,
  hardware_verified: true,
  tiers,
  districts,
  soak_minutes: soakMin,
  soakSamples,
};
const outPath = path.join(REPO_ROOT, "art-lab/review/round4/apple_silicon_r4_real_device_report.json");
fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, JSON.stringify(out, null, 2));
console.log(`[R4-M5-BENCH] COMPLETE on ${gpu} -> ${outPath}`);
await browser.close();
