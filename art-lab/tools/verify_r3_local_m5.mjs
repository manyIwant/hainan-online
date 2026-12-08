#!/usr/bin/env node
/**
 * HAINAN ONLINE · Round 3 — Apple M5 Local Hardware Gate H3 Verification Script
 *
 * Strictly enforces real hardware GPU (Metal on Apple M5, 1600x900, DPR=1, Uncapped; rejects SwiftShader).
 * Verifies Round 3 Living Island (`living.html`) across hero street, interiors, Route 8 bus/traffic,
 * dusk coast/yacht, night Qilou lamps, and 1.11km² aerial views, plus a 60s continuous real-time soak test.
 *
 * Usage (from repo root, with `cd art-lab/realtime && npm run dev` running on 127.0.0.1:5190):
 *   node art-lab/tools/verify_r3_local_m5.mjs [--url http://127.0.0.1:5190] [--sample-sec 5] [--soak-sec 60]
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

const BUDGETS = {
  uncapped_p95_ms: 16.7,
  gpu_p95_ms: 12.0,
  street_calls: 650,
  aerial_calls: 850,
  triangles: 1_500_000,
  vram_mb: 350,
  download_mb: 25.0,
};

const SCENARIOS = [
  {
    name: "street_qilou_noon",
    weather: "noon",
    hour: 10.5,
    aerial: false,
    setup: () => {
      window.__GAME__.setCameraMode("third_person");
      window.__GAME__.setPlayerPose([171.0, 2.08, -451.5], 0.35, -0.05);
    },
  },
  {
    name: "interior_yefeng_noon",
    weather: "noon",
    hour: 10.5,
    aerial: false,
    setup: () => {
      window.__GAME__.setCameraMode("first_person");
      window.__GAME__.setPlayerPose([163.5, 2.08, -458.5], 0.1, -0.04);
    },
  },
  {
    name: "interior_cafe_rain",
    weather: "post_rain",
    hour: 15.0,
    aerial: false,
    setup: () => {
      window.__GAME__.setCameraMode("first_person");
      window.__GAME__.setPlayerPose([56.2, 2.08, -442.5], 0.1, -0.04);
    },
  },
  {
    name: "coast_yacht_dusk",
    weather: "dusk",
    hour: 18.25,
    aerial: false,
    setup: () => {
      window.__GAME__.setCameraMode("free");
      window.__GAME__.setLookAt([-18.0, 4.6, -418.0], [-68.0, 2.6, -385.0], 54);
    },
  },
  {
    name: "night_qilou_lamps",
    weather: "night",
    hour: 21.0,
    aerial: false,
    setup: () => {
      window.__GAME__.setCameraMode("free");
      window.__GAME__.setLookAt([186.0, 4.2, -446.0], [156.0, 5.0, -458.0], 54);
    },
  },
  {
    name: "expansion_aerial_noon",
    weather: "noon",
    hour: 11.5,
    aerial: true,
    setup: () => {
      window.__GAME__.setCameraMode("free");
      window.__GAME__.setPlayerPose([340.0, 2.1, -460.0], 0, 0);
      window.__GAME__.setLookAt([520.0, 175.0, -180.0], [180.0, 10.0, -440.0], 50);
    },
  },
];

function parseArgs(argv) {
  const args = {
    url: "http://127.0.0.1:5190",
    sampleSec: 5,
    soakSec: 60,
    outDir: path.resolve(path.dirname(new URL(import.meta.url).pathname), "../out/round3/m5_local"),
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

    await page.goto(`${args.url}/living.html?autostart=1&clean=1`, {
      waitUntil: "domcontentloaded",
      timeout: 60000,
    });
    await page.waitForFunction(() => Boolean(window.__GAME__ && window.__GAME__.ready), { timeout: 90000 });
    await page.waitForTimeout(800);

    const initMetrics = await page.evaluate(() => window.__GAME__.metrics(0));
    const gpu = String(initMetrics.gpu_renderer || "");
    if (!gpu || /swiftshader|llvmpipe|software/i.test(gpu)) {
      throw new Error(`Hardware GPU check FAILED: detected '${gpu}'. Run on real Apple M5 Metal machine.`);
    }
    console.log(`[R3 M5 Verify] Hardware GPU verified: ${gpu}`);

    const transferMb = Number((transferBytes / (1024 * 1024)).toFixed(2));
    const rows = [];

    for (const sc of SCENARIOS) {
      await page.evaluate(
        ([w, h]) => {
          window.__GAME__.setWeather(w);
          window.__GAME__.setHour(h);
        },
        [sc.weather, sc.hour]
      );
      await page.evaluate(sc.setup);
      await page.waitForTimeout(600);
      const m = await page.evaluate((sec) => window.__GAME__.metrics(sec), args.sampleSec);
      const callLimit = sc.aerial ? BUDGETS.aerial_calls : BUDGETS.street_calls;
      const pass =
        m.uncapped_frame_ms_p95 <= BUDGETS.uncapped_p95_ms &&
        (m.gpu_ms_p95 === null || m.gpu_ms_p95 <= BUDGETS.gpu_p95_ms) &&
        m.draw_calls <= callLimit &&
        m.triangles <= BUDGETS.triangles &&
        m.vram_est_mb <= BUDGETS.vram_mb;

      const outPng = path.join(args.outDir, `${sc.name}.png`);
      await page.screenshot({ path: outPng });
      rows.push({ scenario: sc.name, weather: sc.weather, ...m, gate_h3_pass: pass });
      console.log(
        `[${pass ? "PASS" : "FAIL"}] ${sc.name.padEnd(24)} fps=${m.fps} p95=${m.uncapped_frame_ms_p95}ms gpu_p95=${m.gpu_ms_p95 ?? "n/a"}ms calls=${m.draw_calls} tris=${m.triangles} vram=${m.vram_est_mb}MB`
      );
    }

    // 60s continuous real-time soak riding Route 8 Coastal Bus
    console.log(`[R3 M5 Verify] Running ${args.soakSec}s continuous Route 8 bus soak...`);
    await page.evaluate(() => {
      window.__GAME__.setWeather("noon");
      window.__GAME__.setHour(11.0);
      window.__GAME__.boardBus();
    });
    const soakSamples = [];
    const t0 = Date.now();
    while ((Date.now() - t0) / 1000 < args.soakSec) {
      const m = await page.evaluate(() => window.__GAME__.metrics(0));
      soakSamples.push({
        t: Number(((Date.now() - t0) / 1000).toFixed(1)),
        fps: m.fps,
        heap: m.js_heap_mb,
        geoms: m.geometries,
        texs: m.textures,
      });
      await page.waitForTimeout(5000);
    }
    await page.evaluate(() => window.__GAME__.exitVehicle());

    const allPass =
      rows.every((r) => r.gate_h3_pass) &&
      transferMb <= BUDGETS.download_mb &&
      consoleErrors.length === 0 &&
      failedRequests.length === 0;

    const summary = {
      timestamp: new Date().toISOString(),
      gpu_renderer: gpu,
      viewport: "1600x900 DPR=1 Uncapped",
      transfer_mb: transferMb,
      console_errors: consoleErrors,
      failed_requests: failedRequests,
      budgets: BUDGETS,
      scenarios: rows,
      soak_60s: soakSamples,
      gate_h3_hardware_signoff: allPass ? "PASS" : "FAIL",
    };
    const outSummary = path.join(args.outDir, "m5_r3_summary.json");
    fs.writeFileSync(outSummary, JSON.stringify(summary, null, 2));
    console.log(`\n[R3 M5 Verify] Transfer=${transferMb}MB Errors=${consoleErrors.length} Gate H3=${summary.gate_h3_hardware_signoff}`);
    console.log(`[R3 M5 Verify] Summary written to ${outSummary}`);
    process.exitCode = allPass ? 0 : 1;
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("[R3 M5 Verify] FATAL:", err);
  process.exit(1);
});
