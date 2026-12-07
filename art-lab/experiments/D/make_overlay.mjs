#!/usr/bin/env node
/**
 * Generate quantitative `overlay_photo_match.png` and `overlay_photo_match.metrics.json`
 * comparing `phoenix_island_01.jpg` (16:9 center crop) vs 3D `photo_match` render.
 *
 * Usage:
 *   node art-lab/experiments/D/make_overlay.mjs --variant D1 --render art-lab/out/round1/D/D1/blender_photo_match.png --out art-lab/out/round1/D/D1/overlay_photo_match.png
 */
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const PW_PATH = process.env.PLAYWRIGHT_MODULE || path.resolve(path.dirname(new URL(import.meta.url).pathname), "../../realtime/node_modules/playwright");
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  ({ chromium } = require(PW_PATH));
}

const REPO_ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "../../..");
const REF_PHOTO = path.join(REPO_ROOT, "art-lab/refs/photos/phoenix_island_01.jpg");
const FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg";

function parseArgs(argv) {
  const args = { variant: "D1", render: "", out: "", threeRender: "" };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i], v = argv[i + 1];
    if (k === "--variant") { args.variant = v; i++; }
    else if (k === "--render") { args.render = v; i++; }
    else if (k === "--three-render") { args.threeRender = v; i++; }
    else if (k === "--out") { args.out = v; i++; }
  }
  if (!args.render || !args.out) {
    console.error("Usage: node make_overlay.mjs --variant D1 --render <render.png> --out <overlay.png> [--three-render <three.png>]");
    process.exit(2);
  }
  return args;
}

async function main() {
  const args = parseArgs(process.argv);
  const outPng = path.resolve(args.out);
  const outJson = outPng.replace(/\.png$/i, ".metrics.json");
  fs.mkdirSync(path.dirname(outPng), { recursive: true });

  // Prepare 16:9 center-cropped 1600x900 reference photo PNG in memory
  const refCropPngBuf = execFileSync(FFMPEG_BIN, [
    "-v", "error", "-y",
    "-i", REF_PHOTO,
    "-vf", "crop=3435:1932:0:193,scale=1600:900",
    "-f", "image2pipe", "-vcodec", "png", "-"
  ], { maxBuffer: 32 * 1024 * 1024 });
  const renderPngBuf = fs.readFileSync(path.resolve(args.render));
  const threePngBuf = args.threeRender && fs.existsSync(path.resolve(args.threeRender))
    ? fs.readFileSync(path.resolve(args.threeRender))
    : null;

  const refB64 = "data:image/png;base64," + refCropPngBuf.toString("base64");
  const renB64 = "data:image/png;base64," + renderPngBuf.toString("base64");
  const threeB64 = threePngBuf ? ("data:image/png;base64," + threePngBuf.toString("base64")) : null;

  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
    const result = await page.evaluate(async ({ variant, refB64, renB64, threeB64 }) => {
      const loadImg = (src) => new Promise((res, rej) => {
        const im = new Image();
        im.onload = () => res(im);
        im.onerror = rej;
        im.src = src;
      });
      const W = 1600, H = 900;
      const [imRef, imRen] = await Promise.all([loadImg(refB64), loadImg(renB64)]);
      const imThree = threeB64 ? await loadImg(threeB64) : null;

      function getPixels(im) {
        const c = document.createElement("canvas");
        c.width = W; c.height = H;
        const g = c.getContext("2d");
        g.drawImage(im, 0, 0, W, H);
        return g.getImageData(0, 0, W, H).data;
      }

      const dRef = getPixels(imRef);
      const dRen = getPixels(imRen);
      const dThree = imThree ? getPixels(imThree) : null;

      // Extract upper tower silhouette y(x) for x in [530..1040]
      function extractProfile(data, isPhoto) {
        const prof = new Array(W).fill(590);
        // Reference sky color at top of tower zone (y=200) per column
        for (let x = 530; x <= 1040; x++) {
          const skyIdx = (220 * W + x) * 4;
          const sr = data[skyIdx], sg = data[skyIdx + 1], sb = data[skyIdx + 2];
          let topY = 585;
          for (let y = 315; y < 585; y++) {
            const idx = (y * W + x) * 4;
            const r = data[idx], g = data[idx + 1], b = data[idx + 2];
            const lum = 0.299 * r + 0.587 * g + 0.114 * b;
            let hit = false;
            if (isPhoto) {
              // Photo towers have dark glass stripes + neutral/cool grey concrete vs bright blue sky / white clouds
              hit = (lum < 168) || ((b - r < 22) && lum < 192);
            } else {
              // Render sky is smooth gradient; towers differ strongly in luminance/color from sky
              const diff = Math.abs(r - sr) + Math.abs(g - sg) + Math.abs(b - sb);
              hit = diff > 48 && lum < 225;
            }
            if (hit) {
              topY = y;
              break;
            }
          }
          prof[x] = topY;
        }
        // Median-3 smooth to kill 1px sky/lattice noise
        const sm = [...prof];
        for (let x = 532; x <= 1038; x++) {
          const arr = [prof[x - 1], prof[x], prof[x + 1]].sort((a, b) => a - b);
          sm[x] = arr[1];
        }
        return sm;
      }

      const pRef = extractProfile(dRef, true);
      const pRen = extractProfile(dRen, false);
      const pThree = dThree ? extractProfile(dThree, false) : null;

      // Measure the 4 unoccluded tower apexes in defined x windows:
      const towerWindows = [
        { name: "T1_South(9414)", x0: 580, x1: 660 },
        { name: "T3_NW(9413)",    x0: 672, x1: 752 },
        { name: "T4_Ctr(9417)",   x0: 805, x1: 915 },
        { name: "T5_East(9415)",  x0: 925, x1: 1035 },
      ];

      function findApex(prof, x0, x1) {
        let minY = 999;
        for (let x = x0; x <= x1; x++) if (prof[x] < minY) minY = prof[x];
        let sumX = 0, cnt = 0;
        for (let x = x0; x <= x1; x++) {
          if (prof[x] <= minY + 5) { sumX += x; cnt++; }
        }
        return { x: cnt ? sumX / cnt : (x0 + x1) * 0.5, y: minY };
      }

      const apexMetrics = [];
      let sumApexDist = 0, maxApexDist = 0;
      for (const tw of towerWindows) {
        const aRef = findApex(pRef, tw.x0, tw.x1);
        const aRen = findApex(pRen, tw.x0, tw.x1);
        const dx = aRen.x - aRef.x;
        const dy = aRen.y - aRef.y;
        const dist = Math.hypot(dx, dy);
        sumApexDist += dist;
        if (dist > maxApexDist) maxApexDist = dist;
        const entry = {
          tower: tw.name,
          photo_apex: [Number(aRef.x.toFixed(1)), Number(aRef.y.toFixed(1))],
          render_apex: [Number(aRen.x.toFixed(1)), Number(aRen.y.toFixed(1))],
          dx_px: Number(dx.toFixed(1)),
          dy_px: Number(dy.toFixed(1)),
          dist_px: Number(dist.toFixed(1)),
          dist_pct_width: Number(((dist / W) * 100).toFixed(2)),
        };
        if (pThree) {
          const aTh = findApex(pThree, tw.x0, tw.x1);
          const dt = Math.hypot(aTh.x - aRef.x, aTh.y - aRef.y);
          entry.three_apex = [Number(aTh.x.toFixed(1)), Number(aTh.y.toFixed(1))];
          entry.three_dist_pct_width = Number(((dt / W) * 100).toFixed(2));
        }
        apexMetrics.push(entry);
      }

      // Compute continuous tower-crown contour deviation across all columns where BOTH show tower tops (y < 525)
      let envSum = 0, envCnt = 0;
      for (let x = 545; x <= 1030; x++) {
        if (pRef[x] < 515 && pRen[x] < 515) {
          envSum += Math.abs(pRen[x] - pRef[x]);
          envCnt++;
        }
      }
      const meanApexPx = sumApexDist / towerWindows.length;
      const meanApexPct = (meanApexPx / W) * 100;
      const maxApexPct = (maxApexDist / W) * 100;
      const meanEnvPx = envCnt ? envSum / envCnt : 0;
      const meanEnvPct = (meanEnvPx / W) * 100;

      // Render visual overlay_photo_match.png
      const out = document.createElement("canvas");
      out.width = W; out.height = H;
      const ctx = out.getContext("2d");

      // Base: real photo
      ctx.drawImage(imRef, 0, 0, W, H);
      // 52% semi-transparent 3D render overlay
      ctx.save();
      ctx.globalAlpha = 0.52;
      ctx.drawImage(imRen, 0, 0, W, H);
      ctx.restore();

      // Draw continuous upper silhouette curves (Cyan = Real Photo, Magenta = 3D Render)
      function drawContour(prof, color, lineW, dash) {
        ctx.save();
        ctx.strokeStyle = color;
        ctx.lineWidth = lineW;
        ctx.setLineDash(dash);
        ctx.beginPath();
        let pen = false;
        for (let x = 535; x <= 1035; x++) {
          if (prof[x] < 545) {
            if (!pen) { ctx.moveTo(x, prof[x]); pen = true; }
            else ctx.lineTo(x, prof[x]);
          } else {
            pen = false;
          }
        }
        ctx.stroke();
        ctx.restore();
      }

      drawContour(pRef, "#00f5ff", 3.0, []);
      drawContour(pRen, "#ff2a85", 2.8, [8, 4]);

      // Draw tower apex markers & delta annotations
      ctx.font = "bold 14px -apple-system, BlinkMacSystemFont, monospace";
      for (const m of apexMetrics) {
        const [rx, ry] = m.photo_apex;
        const [bx, by] = m.render_apex;
        // Connecting line
        ctx.strokeStyle = "#ffe600";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(rx, ry);
        ctx.lineTo(bx, by);
        ctx.stroke();

        // Photo apex circle (Cyan)
        ctx.fillStyle = "#00f5ff";
        ctx.beginPath(); ctx.arc(rx, ry, 5, 0, Math.PI * 2); ctx.fill();
        // Render apex circle (Magenta)
        ctx.fillStyle = "#ff2a85";
        ctx.beginPath(); ctx.arc(bx, by, 5, 0, Math.PI * 2); ctx.fill();

        // Label above peak
        const label = `${m.tower.split("(")[0]} Δ${m.dist_pct_width}%`;
        const lx = bx - 44;
        const ly = Math.min(ry, by) - 18;
        ctx.fillStyle = "rgba(8, 14, 24, 0.78)";
        ctx.fillRect(lx - 4, ly - 14, 108, 19);
        ctx.fillStyle = "#ffffff";
        ctx.fillText(label, lx, ly);
      }

      // Quantitative HUD panel top-left
      const pass = maxApexPct <= 3.0 && meanEnvPct <= 3.0;
      ctx.fillStyle = "rgba(10, 16, 26, 0.84)";
      ctx.fillRect(24, 22, 540, 162);
      ctx.strokeStyle = pass ? "#22e58a" : "#ff4d4f";
      ctx.lineWidth = 2.5;
      ctx.strokeRect(24, 22, 540, 162);

      ctx.fillStyle = "#ffffff";
      ctx.font = "bold 18px -apple-system, BlinkMacSystemFont, sans-serif";
      ctx.fillText(`Experiment D · ${variant} Photo-Match Contour Verification`, 40, 50);

      ctx.font = "14px -apple-system, BlinkMacSystemFont, monospace";
      ctx.fillStyle = "#00f5ff";
      ctx.fillText("━━ Cyan solid : Real Photo (phoenix_island_01.jpg 16:9 crop)", 40, 78);
      ctx.fillStyle = "#ff2a85";
      ctx.fillText("┅┅ Pink dashed: 3D Render (Cycles photo_match camera)", 40, 100);

      ctx.fillStyle = "#e8f0f8";
      ctx.fillText(`Mean Apex Error    : ${meanApexPx.toFixed(1)} px  (${meanApexPct.toFixed(2)}% frame width)`, 40, 128);
      ctx.fillText(`Max  Apex Error    : ${maxApexDist.toFixed(1)} px  (${maxApexPct.toFixed(2)}% frame width)  [Limit <= 3.0%]`, 40, 150);
      ctx.fillStyle = pass ? "#22e58a" : "#ff4d4f";
      ctx.font = "bold 15px -apple-system, BlinkMacSystemFont, monospace";
      ctx.fillText(`Mean Upper-Envelope Δ: ${meanEnvPx.toFixed(1)} px (${meanEnvPct.toFixed(2)}%W)  →  ${pass ? "PASS" : "FAIL"}`, 40, 174);

      return {
        dataUrl: out.toDataURL("image/png"),
        metrics: {
          variant,
          frame_width_px: W,
          frame_height_px: H,
          mean_apex_error_px: Number(meanApexPx.toFixed(2)),
          mean_apex_error_pct_width: Number(meanApexPct.toFixed(2)),
          max_apex_error_px: Number(maxApexDist.toFixed(2)),
          max_apex_error_pct_width: Number(maxApexPct.toFixed(2)),
          mean_envelope_error_px: Number(meanEnvPx.toFixed(2)),
          mean_envelope_error_pct_width: Number(meanEnvPct.toFixed(2)),
          threshold_pct_width: 3.0,
          pass,
          towers: apexMetrics,
        },
      };
    }, { variant: args.variant, refB64, renB64, threeB64 });

    const pngBase64 = result.dataUrl.replace(/^data:image\/png;base64,/, "");
    fs.writeFileSync(outPng, Buffer.from(pngBase64, "base64"));
    fs.writeFileSync(outJson, JSON.stringify(result.metrics, null, 2));
    console.log(`[make_overlay.mjs] OK ${outPng} | mean_apex=${result.metrics.mean_apex_error_pct_width}%W max_apex=${result.metrics.max_apex_error_pct_width}%W env=${result.metrics.mean_envelope_error_pct_width}%W pass=${result.metrics.pass}`);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("[make_overlay.mjs] ERROR:", err);
  process.exit(1);
});
