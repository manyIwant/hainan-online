#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const PW_PATH = process.env.PLAYWRIGHT_MODULE || path.resolve(path.dirname(new URL(import.meta.url).pathname), "../realtime/node_modules/playwright");
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  ({ chromium } = require(PW_PATH));
}

const FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg";

function parseArgs(argv) {
  const args = {
    url: "",
    pathName: "walk",
    out: "",
    durationSec: 20,
    keepWebm: false,
    hideHud: true,
    timeoutMs: 60000,
  };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    const v = argv[i + 1];
    if (k === "--url") { args.url = v; i++; }
    else if (k === "--path") { args.pathName = v; i++; }
    else if (k === "--out") { args.out = v; i++; }
    else if (k === "--duration-sec") { args.durationSec = Number(v); i++; }
    else if (k === "--keep-webm") { args.keepWebm = true; }
    else if (k === "--show-hud") { args.hideHud = false; }
    else if (k === "--timeout-ms") { args.timeoutMs = Number(v); i++; }
  }
  if (!args.url || !args.out) {
    console.error("Usage: node record.mjs --url <url> --path <walk|drive|aerial> --out <out.mp4> [--duration-sec 20]");
    process.exit(2);
  }
  return args;
}

async function main() {
  const args = parseArgs(process.argv);
  const outMp4 = path.resolve(args.out);
  const outWebm = outMp4.replace(/\.mp4$/i, "") + ".webm";
  fs.mkdirSync(path.dirname(outMp4), { recursive: true });

  const browser = await chromium.launch({
    headless: true,
    args: [
      "--headless=new",
      "--use-angle=metal",
      "--enable-webgl",
      "--ignore-gpu-blocklist",
    ],
  });

  try {
    const context = await browser.newContext({
      viewport: { width: 1600, height: 900 },
      deviceScaleFactor: 1,
    });
    const page = await context.newPage();
    await page.goto(args.url, { waitUntil: "domcontentloaded", timeout: args.timeoutMs });

    await page.waitForFunction(() => Boolean(window.__LAB__ && window.__LAB__.ready), { timeout: args.timeoutMs });

    const gpu = await page.evaluate(() => {
      const canvas = document.querySelector("canvas");
      const gl = canvas?.getContext("webgl2") || canvas?.getContext("webgl");
      if (!gl) return "";
      const ext = gl.getExtension("WEBGL_debug_renderer_info");
      return ext ? String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) || "") : String(gl.getParameter(gl.RENDERER) || "");
    });
    if (!gpu || /swiftshader|llvmpipe/i.test(gpu)) {
      throw new Error(`GPU check FAILED in record.mjs: renderer='${gpu}'`);
    }

    if (args.hideHud) {
      await page.evaluate(() => document.body.classList.add("clean-hud"));
    }

    const base64Webm = await page.evaluate(async ({ pathName, durationSec }) => {
      const canvas = document.querySelector("canvas");
      if (!canvas) throw new Error("No canvas element found");
      window.__LAB__.playPath(pathName);

      const stream = canvas.captureStream(60);
      const mimeTypes = ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"];
      const mimeType = mimeTypes.find((m) => MediaRecorder.isTypeSupported(m)) || "video/webm";
      const chunks = [];
      const recorder = new MediaRecorder(stream, {
        mimeType,
        videoBitsPerSecond: 12_000_000,
      });

      const done = new Promise((resolve) => {
        recorder.ondataavailable = (e) => {
          if (e.data && e.data.size > 0) chunks.push(e.data);
        };
        recorder.onstop = () => resolve();
      });

      recorder.start(250);
      await new Promise((r) => setTimeout(r, durationSec * 1000));
      recorder.stop();
      await done;

      const blob = new Blob(chunks, { type: mimeType });
      const buf = new Uint8Array(await blob.arrayBuffer());
      let bin = "";
      const chunkSize = 0x8000;
      for (let i = 0; i < buf.length; i += chunkSize) {
        bin += String.fromCharCode(...buf.subarray(i, i + chunkSize));
      }
      return btoa(bin);
    }, { pathName: args.pathName, durationSec: args.durationSec });

    fs.writeFileSync(outWebm, Buffer.from(base64Webm, "base64"));

    execFileSync(FFMPEG_BIN, [
      "-y",
      "-i", outWebm,
      "-c:v", "libx264",
      "-pix_fmt", "yuv420p",
      "-crf", "18",
      "-preset", "medium",
      "-movflags", "+faststart",
      outMp4,
    ], { stdio: "pipe" });

    if (!args.keepWebm && fs.existsSync(outWebm)) {
      fs.unlinkSync(outWebm);
    }
    console.log(`[record.mjs] OK: ${outMp4} (${args.durationSec}s, GPU=${gpu})`);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("[record.mjs] ERROR:", err);
  process.exit(1);
});
