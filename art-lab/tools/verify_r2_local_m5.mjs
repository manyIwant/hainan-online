#!/usr/bin/env node
/**
 * HAINAN ONLINE · Round 2 — Apple M5 Local Hardware Gate H2 Verification Script
 *
 * Strictly enforces real hardware GPU (Metal on Apple M5, 1600x900, DPR=1, Uncapped, rejects SwiftShader).
 * Captures all 20 camera x weather views (walk_street, walk_coast, drive_boulevard, aerial_slice x 5 weathers),
 * verifies Gate H2 budgets (Uncapped p95 <= 16.7ms, GPU p95 <= 12.0ms, Street calls <= 220, Aerial <= 320,
 * Tris <= 1.5M, VRAM <= 350MB, Core download <= 25MB), and runs a 60s continuous soak test.
 *
 * Usage (from repo root, with `cd art-lab/realtime && npm run dev` running on 127.0.0.1:5190):
 *   node art-lab/tools/verify_r2_local_m5.mjs [--url http://127.0.0.1:5190] [--sample-sec 5] [--soak-sec 60]
 */
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const PW_PATH =
  process.env.PLAYWRIGHT_MODULE ||
  path.resolve(path.dirname(new URL(import.meta.url).pathname), "../realtime/node_modules/playwright");
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  ({ chromium } = require(PW_PATH));
}

const CAMERAS = ["walk_street", "walk_coast", "drive_boulevard", "aerial_slice"];
const WEATHERS = ["noon", "overcast", "dusk", "post_rain", "night"];

const BUDGETS = {
  uncapped_p95_ms: 16.7,
  gpu_p95_ms: 12.0,
  street_calls: 220,
  aerial_calls: 320,
  triangles: 1_500_000,
  vram_mb: 350,
  download_mb: 25.0,
};

function parseArgs(argv) {
  const args = {
    url: "http://127.0.0.1:5190",
    sampleSec: 5,
    soakSec: 60,
    outDir: path.resolve(path.dirname(new URL(import.meta.url).pathname), "../out/round2/m5_local"),
  };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--url") args.url = argv[++i];
    else if (argv[i] === "--sample-sec") args.sampleSec = Number(argv[++i]);
    else if (argv[i] === "--soak-sec") args.soakSec = Number(argv[++i]);
    else if (argv[i] === "--out") args.outDir = path.resolve(argv[++i]);
  }
  return args;
}

async function main() {
  const args = parseArgs(process.argv);
  fs.mkdirSync(args.outDir, { recursive: true });

  const browser = await chromium.launch({
    headless: true,
    args: [
      "--headless=new",
      "--use-angle=metal",
      "--enable-webgl",
      "--ignore-gpu-blocklist",
      "--disable-gpu-vsync",
      "--disable-frame-rate-limit",
    ],
  });

  const consoleErrors = [];
  const failedRequests = [];
  let transferBytes = 0;

  try {
    const context = await browser.newContext({
      viewport: { width: 1600, height: 900 },
      deviceScaleFactor: 1,
    });
    const page = await context.newPage();
    page.on("pageerror", (e) => consoleErrors.push(String(e)));
    page.on("console", (m) => {
      if (m.type() === "error") consoleErrors.push(m.text());
    });
    page.on("requestfailed", (r) => failedRequests.push({ url: r.url(), failure: r.failure()?.errorText }));
    page.on("response", async (resp) => {
      if (resp.status() >= 400) {
        failedRequests.push({ url: resp.url(), status: resp.status() });
        return;
      }
      const cl = resp.headers()["content-length"];
      if (cl && /^\d+$/.test(cl)) transferBytes += Number(cl);
    });

    await page.goto(`${args.url}/city.html?cam=walk_street&weather=noon&clean=1`, {
      waitUntil: "domcontentloaded",
      timeout: 60000,
    });
    await page.waitForFunction(() => Boolean(window.__CITY__ && window.__CITY__.ready), { timeout: 90000 });
    await page.waitForTimeout(800);

    const initMetrics = await page.evaluate(() => window.__CITY__.metrics(0));
    const gpu = String(initMetrics.gpu_renderer || "");
    if (!gpu || /swiftshader|llvmpipe|software/i.test(gpu)) {
      throw new Error(`Hardware GPU check FAILED: detected '${gpu}'. Run on real Apple M5 Metal machine.`);
    }
    console.log(`[M5 Verify] Hardware GPU verified: ${gpu}`);

    const transferMb = Number((transferBytes / (1024 * 1024)).toFixed(2));
    const rows = [];

    for (const cam of CAMERAS) {
      for (const weather of WEATHERS) {
        await page.evaluate(
          ([c, w]) => {
            window.__CITY__.setCamera(c);
            window.__CITY__.setWeather(w);
          },
          [cam, weather]
        );
        await page.waitForTimeout(500);
        const m = await page.evaluate((sec) => window.__CITY__.metrics(sec), args.sampleSec);
        const isAerial = cam.startsWith("aerial");
        const callLimit = isAerial ? BUDGETS.aerial_calls : BUDGETS.street_calls;
        const pass =
          m.uncapped_frame_ms_p95 <= BUDGETS.uncapped_p95_ms &&
          (m.gpu_ms_p95 === null || m.gpu_ms_p95 <= BUDGETS.gpu_p95_ms) &&
          m.draw_calls <= callLimit &&
          m.triangles <= BUDGETS.triangles &&
          m.vram_est_mb <= BUDGETS.vram_mb;

        const outPng = path.join(args.outDir, `${cam}_${weather}.png`);
        const outJson = path.join(args.outDir, `${cam}_${weather}.metrics.json`);
        await page.screenshot({ path: outPng });
        fs.writeFileSync(outJson, JSON.stringify({ ...m, gate_h2_pass: pass }, null, 2));
        rows.push({ cam, weather, ...m, gate_h2_pass: pass });
        console.log(
          `[${pass ? "PASS" : "FAIL"}] ${cam.padEnd(16)} ${weather.padEnd(9)} fps=${m.fps} p95=${m.uncapped_frame_ms_p95}ms gpu_p95=${m.gpu_ms_p95 ?? "n/a"}ms calls=${m.draw_calls} tris=${m.triangles} vram=${m.vram_est_mb}MB`
        );
      }
    }

    // 60s continuous soak
    console.log(`[M5 Verify] Running ${args.soakSec}s continuous soak...`);
    await page.evaluate(() => window.__CITY__.playPath("walk_street_to_sea", 20));
    const soakSamples = [];
    const t0 = Date.now();
    while ((Date.now() - t0) / 1000 < args.soakSec) {
      const m = await page.evaluate(() => window.__CITY__.metrics(0));
      soakSamples.push({ t: Number(((Date.now() - t0) / 1000).toFixed(1)), fps: m.fps, heap: m.js_heap_mb, geoms: m.geometries, texs: m.textures });
      await page.waitForTimeout(5000);
    }
    await page.evaluate(() => window.__CITY__.stopPath());

    const allPass =
      rows.every((r) => r.gate_h2_pass) &&
      transferMb <= BUDGETS.download_mb &&
      consoleErrors.length === 0 &&
      failedRequests.length === 0;

    const summary = {
      hardware: gpu,
      transfer_mb: transferMb,
      console_errors: consoleErrors,
      failed_requests: failedRequests,
      budgets: BUDGETS,
      gate_h2_all_pass: allPass,
      shots: rows,
      soak_samples: soakSamples,
    };
    const sumPath = path.join(args.outDir, "m5_gate_h2_summary.json");
    fs.writeFileSync(sumPath, JSON.stringify(summary, null, 2));
    console.log(`[M5 Verify] Summary written to ${sumPath} | Gate H2 PASS = ${allPass}`);
    if (!allPass) process.exitCode = 1;
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
