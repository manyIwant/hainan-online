#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const PW_PATH = process.env.PLAYWRIGHT_MODULE || path.resolve(path.dirname(new URL(import.meta.url).pathname), "../realtime/node_modules/playwright");
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  ({ chromium } = require(PW_PATH));
}

function projectPoint(camSpec, width, height, pt) {
  const pos = camSpec.position;
  const tgt = camSpec.target;
  const up = [0, 1, 0];

  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm = (a) => {
    const l = Math.hypot(a[0], a[1], a[2]) || 1;
    return [a[0] / l, a[1] / l, a[2] / l];
  };

  const f = norm(sub(tgt, pos)); // forward
  const r = norm(cross(f, up));  // right
  const u = cross(r, f);         // true up

  const rel = sub(pt, pos);
  const cx = dot(rel, r);
  const cy = dot(rel, u);
  const cz = dot(rel, f);

  const fovY = (camSpec.fov_y_deg * Math.PI) / 180;
  const tanHalfY = Math.tan(fovY / 2);
  const aspect = width / height;
  const tanHalfX = tanHalfY * aspect;

  const ndcX = cx / (cz * tanHalfX);
  const ndcY = cy / (cz * tanHalfY);
  return {
    x: (ndcX * 0.5 + 0.5) * width,
    y: (0.5 - ndcY * 0.5) * height,
    depth: cz,
  };
}

function srgbToLinear(c) {
  const u = c / 255;
  return u <= 0.04045 ? u / 12.92 : Math.pow((u + 0.055) / 1.055, 2.4);
}

async function loadImagePixels(page, imgPath) {
  const b64 = fs.readFileSync(path.resolve(imgPath)).toString("base64");
  const uri = `data:image/png;base64,${b64}`;
  return await page.evaluate(async (dataUri) => {
    const img = new Image();
    img.src = dataUri;
    await new Promise((res, rej) => {
      img.onload = res;
      img.onerror = rej;
    });
    const canvas = document.createElement("canvas");
    canvas.width = img.width;
    canvas.height = img.height;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(img, 0, 0);
    const data = ctx.getImageData(0, 0, img.width, img.height).data;
    return { width: img.width, height: img.height, data: Array.from(data) };
  }, uri);
}

function analyzeImage(img, camSpec) {
  const { width, height, data } = img;
  const px = (x, y) => {
    const xi = Math.max(0, Math.min(width - 1, Math.round(x)));
    const yi = Math.max(0, Math.min(height - 1, Math.round(y)));
    const idx = (yi * width + xi) * 4;
    return [data[idx], data[idx + 1], data[idx + 2]];
  };
  const srgbLum = ([r, g, b]) => (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
  const linLum = ([r, g, b]) =>
    0.2126 * srgbToLinear(r) + 0.7152 * srgbToLinear(g) + 0.0722 * srgbToLinear(b);

  // 1. Detect ground/sky horizon edge at clean left/right columns
  const sampleCols = [80, 140, 1460, 1520];
  const horizonYs = [];
  for (const x of sampleCols) {
    let bestY = -1;
    let bestGrad = -1;
    for (let y = 50; y < height - 50; y++) {
      const top = px(x, y - 2);
      const bot = px(x, y + 2);
      const diff = Math.abs(top[0] - bot[0]) + Math.abs(top[1] - bot[1]) + Math.abs(top[2] - bot[2]);
      if (diff > bestGrad) {
        bestGrad = diff;
        bestY = y;
      }
    }
    horizonYs.push(bestY);
  }
  horizonYs.sort((a, b) => a - b);
  const horizonY = (horizonYs[1] + horizonYs[2]) / 2;

  // 2. Human proxy bounding box around projected (2.6, 0..1.75, 0)
  const hBot = projectPoint(camSpec, width, height, [2.6, 0.0, 0.0]);
  const hTop = projectPoint(camSpec, width, height, [2.6, 1.75, 0.0]);
  const roiX0 = Math.max(0, Math.floor(hBot.x - 140));
  const roiX1 = Math.min(width - 1, Math.ceil(hBot.x + 140));
  const roiY0 = Math.max(0, Math.floor(hTop.y - 40));
  const roiY1 = Math.min(height - 1, Math.ceil(hBot.y + 40));

  // Reference clean background column just outside the human ROI
  const refColX = Math.max(10, roiX0 - 25);
  let minY = height;
  let maxY = 0;
  let minX = width;
  let maxX = 0;
  for (let y = roiY0; y <= roiY1; y++) {
    const bg = px(refColX, y);
    for (let x = roiX0; x <= roiX1; x++) {
      const c = px(x, y);
      const d = Math.abs(c[0] - bg[0]) + Math.abs(c[1] - bg[1]) + Math.abs(c[2] - bg[2]);
      if (d > 18) {
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
      }
    }
  }
  const humanCenterY = (minY + maxY) / 2;
  const humanHeightPx = Math.max(0, maxY - minY);

  // 3. 18% Gray Sphere center sampling (-1.575, 0.35, 0.0)
  const gProj = projectPoint(camSpec, width, height, [-1.575, 0.35, 0.0]);
  let sumSrgb = 0;
  let sumLin = 0;
  let sumR = 0, sumG = 0, sumB = 0;
  let cnt = 0;
  const patchRadius = 6; // 13x13 center patch
  for (let dy = -patchRadius; dy <= patchRadius; dy++) {
    for (let dx = -patchRadius; dx <= patchRadius; dx++) {
      const c = px(gProj.x + dx, gProj.y + dy);
      sumR += c[0];
      sumG += c[1];
      sumB += c[2];
      sumSrgb += srgbLum(c);
      sumLin += linLum(c);
      cnt++;
    }
  }

  return {
    width,
    height,
    horizon_y_px: Number(horizonY.toFixed(2)),
    horizon_y_pct: Number(((horizonY / height) * 100).toFixed(3)),
    human_bbox: { minX, maxX, minY, maxY },
    human_projected_y: [Number(hTop.y.toFixed(2)), Number(hBot.y.toFixed(2))],
    human_center_y_px: Number(humanCenterY.toFixed(2)),
    human_center_y_pct: Number(((humanCenterY / height) * 100).toFixed(3)),
    human_height_px: Number(humanHeightPx.toFixed(2)),
    human_height_pct: Number(((humanHeightPx / height) * 100).toFixed(3)),
    gray18_projected_xy: [Number(gProj.x.toFixed(2)), Number(gProj.y.toFixed(2))],
    gray18_mean_rgb_255: [
      Number((sumR / cnt).toFixed(2)),
      Number((sumG / cnt).toFixed(2)),
      Number((sumB / cnt).toFixed(2)),
    ],
    gray18_srgb_lum: Number((sumSrgb / cnt).toFixed(5)),
    gray18_linear_lum: Number((sumLin / cnt).toFixed(5)),
  };
}

function parseCliArgs(argv, repoRoot) {
  const args = {
    blender: path.join(repoRoot, "art-lab/out/round0/parity/blender_eye.png"),
    three: path.join(repoRoot, "art-lab/out/round0/parity/three_eye.png"),
    cam: "eye",
    out: path.join(repoRoot, "art-lab/out/round0/parity/parity_report.json"),
  };
  const positional = [];
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    const v = argv[i + 1];
    if (k === "--blender") { args.blender = path.resolve(v); i++; }
    else if (k === "--three") { args.three = path.resolve(v); i++; }
    else if (k === "--cam") { args.cam = v; i++; }
    else if (k === "--out") { args.out = path.resolve(v); i++; }
    else if (!k.startsWith("--")) { positional.push(k); }
  }
  if (positional[0]) args.blender = path.resolve(positional[0]);
  if (positional[1]) args.three = path.resolve(positional[1]);
  if (positional[2]) args.out = path.resolve(positional[2]);
  return args;
}

async function main() {
  const repoRoot = path.resolve(import.meta.dirname, "../..");
  const cli = parseCliArgs(process.argv, repoRoot);
  const blenderImgPath = cli.blender;
  const threeImgPath = cli.three;
  const camCfg = JSON.parse(fs.readFileSync(path.join(repoRoot, "art-lab/cameras/parity.json"), "utf-8"));
  const camEye = camCfg.cameras[cli.cam];
  if (!camEye) {
    throw new Error(`Unknown camera '${cli.cam}' in parity.json`);
  }

  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage();
    const blPixels = await loadImagePixels(page, blenderImgPath);
    const thPixels = await loadImagePixels(page, threeImgPath);

    const bl = analyzeImage(blPixels, camEye);
    const th = analyzeImage(thPixels, camEye);

    const deltaHorizonPct = Number(Math.abs(th.horizon_y_pct - bl.horizon_y_pct).toFixed(3));
    const deltaHumanCenterPct = Number(Math.abs(th.human_center_y_pct - bl.human_center_y_pct).toFixed(3));
    const deltaHumanHeightPct = Number(Math.abs(th.human_height_pct - bl.human_height_pct).toFixed(3));
    const maxCompositionDiffPct = Math.max(deltaHorizonPct, deltaHumanCenterPct, deltaHumanHeightPct);

    const graySrgbRelPct = Number((((th.gray18_srgb_lum - bl.gray18_srgb_lum) / bl.gray18_srgb_lum) * 100).toFixed(3));
    const grayLinRelPct = Number((((th.gray18_linear_lum - bl.gray18_linear_lum) / bl.gray18_linear_lum) * 100).toFixed(3));

    const compositionPass = maxCompositionDiffPct < 2.0;
    const luminancePass = Math.abs(grayLinRelPct) <= 8.0 && Math.abs(graySrgbRelPct) <= 8.0;

    const report = {
      inputs: {
        blender: blenderImgPath,
        three: threeImgPath,
        camera: cli.cam,
      },
      blender: bl,
      three: th,
      comparison: {
        delta_horizon_y_pct: deltaHorizonPct,
        delta_human_center_y_pct: deltaHumanCenterPct,
        delta_human_height_pct: deltaHumanHeightPct,
        max_composition_deviation_pct: maxCompositionDiffPct,
        composition_pass_lt_2pct: compositionPass,
        gray18_srgb_lum_diff_pct: graySrgbRelPct,
        gray18_linear_lum_diff_pct: grayLinRelPct,
        luminance_pass_le_8pct: luminancePass,
        overall_pass: compositionPass && luminancePass,
      },
    };

    const outPath = cli.out;
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, JSON.stringify(report, null, 2));
    console.log(JSON.stringify(report, null, 2));
    if (!report.comparison.overall_pass) {
      process.exitCode = 1;
    }
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
