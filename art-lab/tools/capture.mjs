#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const PW_PATH = process.env.PLAYWRIGHT_MODULE || "/Users/a11/manyiwant/haiz-gpt-audit-functional-20261108/node_modules/playwright";
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  ({ chromium } = require(PW_PATH));
}

function parseArgs(argv) {
  const args = {
    url: "",
    out: "",
    metrics: "",
    mode: "auto",
    cam: "",
    variant: "",
    light: "",
    sampleSec: 5,
    waitMs: 800,
    hideHud: false,
    timeoutMs: 60000,
  };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    const v = argv[i + 1];
    if (k === "--url") { args.url = v; i++; }
    else if (k === "--out") { args.out = v; i++; }
    else if (k === "--metrics") { args.metrics = v; i++; }
    else if (k === "--mode") { args.mode = v; i++; }
    else if (k === "--cam") { args.cam = v; i++; }
    else if (k === "--variant") { args.variant = v; i++; }
    else if (k === "--light") { args.light = v; i++; }
    else if (k === "--sample-sec") { args.sampleSec = Number(v); i++; }
    else if (k === "--wait-ms") { args.waitMs = Number(v); i++; }
    else if (k === "--timeout-ms") { args.timeoutMs = Number(v); i++; }
    else if (k === "--hide-hud") { args.hideHud = true; }
  }
  if (!args.url || !args.out) {
    console.error("Usage: node capture.mjs --url <url> --out <out.png> [--metrics <out.metrics.json>] [--cam <id>] [--variant <v>] [--light <l>] [--sample-sec 5] [--hide-hud]");
    process.exit(2);
  }
  if (!args.metrics) {
    args.metrics = args.out.replace(/\.png$/i, "") + ".metrics.json";
  }
  return args;
}

async function main() {
  const args = parseArgs(process.argv);
  fs.mkdirSync(path.dirname(path.resolve(args.out)), { recursive: true });
  fs.mkdirSync(path.dirname(path.resolve(args.metrics)), { recursive: true });

  const browser = await chromium.launch({
    headless: true,
    args: [
      "--headless=new",
      "--use-angle=metal",
      "--enable-webgl",
      "--ignore-gpu-blocklist",
    ],
  });

  const consoleErrors = [];
  try {
    const context = await browser.newContext({
      viewport: { width: 1600, height: 900 },
      deviceScaleFactor: 1,
    });
    const page = await context.newPage();
    page.on("pageerror", (err) => consoleErrors.push(String(err)));
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });

    await page.goto(args.url, { waitUntil: "domcontentloaded", timeout: args.timeoutMs });

    await page.waitForFunction(
      (mode) => {
        if (mode === "lab") return Boolean(window.__LAB__ && window.__LAB__.ready);
        if (mode === "v1") return Boolean(window.__HAINAN_APP__);
        return Boolean((window.__LAB__ && window.__LAB__.ready) || window.__HAINAN_APP__);
      },
      args.mode,
      { timeout: args.timeoutMs }
    );

    const detectedMode = await page.evaluate(() => (window.__LAB__?.ready ? "lab" : "v1"));

    // Mandatory GPU verification
    const gpu = await page.evaluate(() => {
      const canvas = document.querySelector("canvas");
      if (!canvas) return { vendor: "NO_CANVAS", renderer: "NO_CANVAS" };
      const gl = canvas.getContext("webgl2") || canvas.getContext("webgl");
      if (!gl) return { vendor: "NO_WEBGL", renderer: "NO_WEBGL" };
      const ext = gl.getExtension("WEBGL_debug_renderer_info");
      if (ext) {
        return {
          vendor: String(gl.getParameter(ext.UNMASKED_VENDOR_WEBGL) || ""),
          renderer: String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) || ""),
        };
      }
      return {
        vendor: String(gl.getParameter(gl.VENDOR) || ""),
        renderer: String(gl.getParameter(gl.RENDERER) || ""),
      };
    });

    if (!gpu.renderer || /swiftshader|llvmpipe|NO_CANVAS|NO_WEBGL/i.test(gpu.renderer)) {
      throw new Error(`GPU check FAILED! Detected renderer='${gpu.renderer}', vendor='${gpu.vendor}'. Refusing software rendering.`);
    }

    if (detectedMode === "lab") {
      if (args.variant) await page.evaluate((v) => window.__LAB__.setVariant(v), args.variant);
      if (args.cam) await page.evaluate((c) => window.__LAB__.setCamera(c), args.cam);
      if (args.light) await page.evaluate((l) => window.__LAB__.setLight(l), args.light);
      if (args.hideHud) {
        await page.evaluate(() => document.body.classList.add("clean-hud"));
      }
    } else {
      if (args.cam) await page.evaluate((c) => window.__HAINAN_APP__.setPreset(c), args.cam);
      if (args.light) await page.evaluate((l) => window.__HAINAN_APP__.setLighting(l), args.light);
      if (args.hideHud) {
        await page.evaluate(() => {
          const ui = document.getElementById("ui");
          if (ui) ui.style.display = "none";
          const perf = document.getElementById("perf");
          if (perf) perf.style.display = "none";
        });
      }
    }

    if (args.waitMs > 0) {
      await page.waitForTimeout(args.waitMs);
    }

    let metrics;
    if (detectedMode === "lab") {
      metrics = await page.evaluate((sec) => window.__LAB__.metrics(sec), args.sampleSec);
    } else {
      metrics = await page.evaluate(async ({ sec, gpuInfo, presetId }) => {
        const deltas = [];
        const endAt = performance.now() + sec * 1000;
        await new Promise((resolve) => {
          let prev = performance.now();
          function step(now) {
            const dt = now - prev;
            prev = now;
            if (dt > 0 && dt < 500) deltas.push(dt);
            if (now >= endAt) resolve();
            else requestAnimationFrame(step);
          }
          requestAnimationFrame(step);
        });
        const sorted = [...deltas].sort((a, b) => a - b);
        const pct = (p) => sorted.length ? Number(sorted[Math.min(sorted.length - 1, Math.max(0, Math.ceil(sorted.length * p) - 1))].toFixed(3)) : 0;
        const mean = deltas.length ? deltas.reduce((a, b) => a + b, 0) / deltas.length : 0;
        const appSnap = window.__HAINAN_APP__.getMetrics() || {};
        const perfMem = performance.memory;
        return {
          mode: "v1",
          preset: presetId || new URLSearchParams(location.search).get("preset") || "aerial_overview",
          lighting: appSnap.lighting || "unknown",
          gpu_vendor: gpuInfo.vendor,
          gpu_renderer: gpuInfo.renderer,
          resolution: [window.innerWidth, window.innerHeight],
          dpr: window.devicePixelRatio || 1,
          sample_sec: sec,
          sample_frames: deltas.length,
          fps: Number((mean > 0 ? 1000 / mean : 0).toFixed(1)),
          frame_ms_mean: Number(mean.toFixed(3)),
          frame_ms_p50: pct(0.5),
          frame_ms_p95: pct(0.95),
          draw_calls: appSnap.drawCalls ?? 0,
          triangles: appSnap.triangles ?? 0,
          geometries: appSnap.geometries ?? 0,
          textures: appSnap.textures ?? 0,
          chunks_loaded: appSnap.chunksLoaded ?? 0,
          chunks_total: appSnap.chunksTotal ?? 0,
          instanced_objects: appSnap.instancedObjects ?? 0,
          js_heap_mb: perfMem ? Number((perfMem.usedJSHeapSize / (1024 * 1024)).toFixed(2)) : null,
        };
      }, { sec: args.sampleSec, gpuInfo: gpu, presetId: args.cam });
    }

    metrics.captured_at = new Date().toISOString();
    metrics.url = args.url;
    metrics.console_errors = consoleErrors;

    await page.screenshot({ path: args.out });
    fs.writeFileSync(args.metrics, JSON.stringify(metrics, null, 2));
    console.log(`[capture.mjs] OK: ${args.out} | GPU=${metrics.gpu_renderer} | p50=${metrics.frame_ms_p50}ms p95=${metrics.frame_ms_p95}ms | calls=${metrics.draw_calls} tris=${metrics.triangles}`);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("[capture.mjs] ERROR:", err);
  process.exit(1);
});
