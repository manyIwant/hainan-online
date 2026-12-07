#!/usr/bin/env node
/**
 * Generate all 9 formal Round 1 Review Boards in art-lab/review/round1/:
 *   1. board_A_facades.png
 *   2. board_B_corridor.png
 *   3. board_C_coast.png
 *   4. board_D_phoenix.png
 *   5. board_D_photomatch.png
 *   6. board_E_lighting.png
 *   7. board_parity_cross_engine.png
 *   8. board_master_15_overview.png
 *   9. board_perf_cost_matrix.png
 *
 * Must be executed under art-lab/tools/lock.sh.
 */
import fs from "node:fs";
import path from "node:path";
import { fileToDataUri, loadMetrics, buildGridBoardHtml, ALL_VARIANTS, collectAllPerfRows } from "./round1_board_helpers.mjs";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const PW_PATH = process.env.PLAYWRIGHT_MODULE || path.resolve(path.dirname(new URL(import.meta.url).pathname), "../realtime/node_modules/playwright");
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  ({ chromium } = require(PW_PATH));
}

const ART_LAB = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const OUT_R1 = path.join(ART_LAB, "out", "round1");
const REVIEW_R1 = path.join(ART_LAB, "review", "round1");
const REFS_PHOTOS = path.join(ART_LAB, "refs", "photos");

function r1(rel) {
  return path.join(OUT_R1, rel);
}

function refPhoto(name) {
  return path.join(REFS_PHOTOS, name);
}

function escapeHtml(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function buildMaster15Html() {
  const verdictColors = {
    "ADOPT": { bg: "#143d26", border: "#3fb950", fg: "#7ee787" },
    "ADOPT CORE": { bg: "#143d26", border: "#3fb950", fg: "#7ee787" },
    "HYBRID ADOPT": { bg: "#1c334d", border: "#58a6ff", fg: "#a5d6ff" },
    "PARTIAL / LOD1": { bg: "#3b2f13", border: "#d29922", fg: "#f2cc60" },
    "REJECT": { bg: "#421a1d", border: "#f85149", fg: "#ffa198" },
  };

  const rowsHtml = ["A", "B", "C", "D", "E"].map((exp) => {
    const expTitles = {
      A: "Exp A · 城市建筑立面",
      B: "Exp B · 热带植被街道",
      C: "Exp C · 热带海水海岸",
      D: "Exp D · 凤凰岛天际线",
      E: "Exp E · 多时段天气光照",
    };
    const items = ALL_VARIANTS.filter((v) => v.exp === exp);
    const cards = items.map((v) => {
      const imgAbs = r1(v.heroImage);
      const uri = fileToDataUri(imgAbs);
      const m = loadMetrics({ image: imgAbs });
      const vc = verdictColors[v.verdict] || verdictColors["PARTIAL / LOD1"];
      const gpu95 = m?.gpu_ms_p95 !== undefined ? `${m.gpu_ms_p95}ms` : "-";
      const p95 = (m?.uncapped_frame_ms_p95 ?? m?.frame_ms_p95) !== undefined ? `${m.uncapped_frame_ms_p95 ?? m.frame_ms_p95}ms` : "-";
      const calls = m?.draw_calls ?? "-";
      return `
        <div class="card">
          <div class="thumb">
            ${uri ? `<img src="${uri}" />` : `<div class="miss">Missing</div>`}
            <div class="vpill" style="background:${vc.bg};border-color:${vc.border};color:${vc.fg}">${escapeHtml(v.verdict)}</div>
            <div class="stat">${escapeHtml(v.id)} · ${escapeHtml(v.family)} · GPU p95 ${gpu95} · p95 ${p95} · ${calls} calls · ${escapeHtml(v.downloadMb)}MB</div>
          </div>
          <div class="meta">
            <div class="cname">${escapeHtml(v.id)} · ${escapeHtml(v.name)}</div>
            <div class="cnote">${escapeHtml(v.adOneLiner)}</div>
          </div>
        </div>
      `;
    }).join("");
    return `
      <div class="exp-row">
        <div class="exp-label">${escapeHtml(expTitles[exp])}</div>
        <div class="exp-cards">${cards}</div>
      </div>
    `;
  }).join("");

  return `<!doctype html>
<html><head><meta charset="utf-8" />
<style>
  * { box-sizing: border-box; }
  body { margin: 0; padding: 24px; background: #0f1318; color: #e6edf3; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  .header { display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid #262c36; padding-bottom: 10px; margin-bottom: 16px; }
  .title { font-size: 22px; font-weight: 700; }
  .sub { font-size: 12px; color: #8b949e; }
  .exp-row { display: grid; grid-template-columns: 165px repeat(3, 1fr); gap: 12px; margin-bottom: 14px; align-items: stretch; }
  .exp-label { background: #161b22; border: 1px solid #282e38; border-radius: 6px; padding: 12px; font-size: 14px; font-weight: 700; display: flex; align-items: center; }
  .exp-cards { display: contents; }
  .card { background: #161b22; border: 1px solid #282e38; border-radius: 6px; overflow: hidden; display: flex; flex-direction: column; }
  .thumb { position: relative; aspect-ratio: 16/9; background: #090c10; }
  .thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .vpill { position: absolute; top: 8px; right: 8px; padding: 3px 9px; border-radius: 4px; font-size: 11px; font-weight: 700; border: 1px solid; letter-spacing: 0.03em; }
  .stat { position: absolute; bottom: 8px; left: 8px; padding: 3px 7px; border-radius: 4px; font-size: 10.5px; font-weight: 600; background: rgba(9,12,16,0.84); color: #d0d7de; border: 1px solid rgba(255,255,255,0.14); }
  .meta { padding: 8px 10px; }
  .cname { font-size: 13px; font-weight: 700; color: #f0f6fc; margin-bottom: 2px; }
  .cnote { font-size: 11px; color: #9aa6b4; line-height: 1.35; }
</style></head><body>
  <div class="header">
    <div class="title">HAINAN ONLINE · ROUND 1 MASTER OVERVIEW (15 VARIANTS · AD H1 VERDICTS)</div>
    <div class="sub">Real Apple M5 Metal WebGL2 (1600×900 DPR=1 Uncapped) + Blender 5.2.3 Cycles Reference</div>
  </div>
  ${rowsHtml}
</body></html>`;
}

function buildPerfCostMatrixHtml() {
  const rows = collectAllPerfRows(OUT_R1);
  const verdictColors = {
    "ADOPT": "#3fb950",
    "ADOPT CORE": "#3fb950",
    "HYBRID ADOPT": "#58a6ff",
    "PARTIAL / LOD1": "#d29922",
    "REJECT": "#f85149",
  };

  function barCell(val, maxVal, limit, unit, isLowerBetter = true) {
    if (val === null || val === undefined || Number.isNaN(val)) return `<td>-</td>`;
    const pct = Math.min(100, (val / maxVal) * 100);
    const pass = isLowerBetter ? val <= limit : val >= limit;
    const color = pass ? "#3fb950" : "#f85149";
    return `
      <td>
        <div class="bar-wrap">
          <div class="bar-track">
            <div class="bar-fill" style="width:${pct.toFixed(1)}%;background:${color}"></div>
            <div class="bar-limit" style="left:${Math.min(100, (limit / maxVal) * 100).toFixed(1)}%"></div>
          </div>
          <span class="bar-val" style="color:${color}">${val}${unit}</span>
        </div>
      </td>
    `;
  }

  const trHtml = rows.map((r) => `
    <tr>
      <td class="id">${escapeHtml(r.id)}</td>
      <td>${escapeHtml(r.name)}</td>
      <td style="color:${verdictColors[r.verdict] || "#ccc"};font-weight:700">${escapeHtml(r.verdict)}</td>
      <td class="num">${r.minFps}–${r.maxFps}</td>
      ${barCell(r.worstUncappedP95, 32, 16.7, "ms")}
      ${barCell(r.worstGpuP95, 50, 12.0, "ms")}
      ${barCell(r.maxCalls, 300, 300, "")}
      <td class="num">${r.maxTrisLabel}</td>
      ${barCell(r.vramMb, 600, 600, "MB")}
      ${barCell(r.downloadMb, 50, 40, "MB")}
    </tr>
  `).join("");

  return `<!doctype html>
<html><head><meta charset="utf-8" />
<style>
  * { box-sizing: border-box; }
  body { margin: 0; padding: 28px; background: #0f1318; color: #e6edf3; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  .header { display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid #262c36; padding-bottom: 12px; margin-bottom: 18px; }
  .title { font-size: 22px; font-weight: 700; }
  .sub { font-size: 12px; color: #8b949e; }
  .budgets { display: flex; gap: 16px; margin-bottom: 16px; flex-wrap: wrap; }
  .bchip { background: #161b22; border: 1px solid #2b323d; border-radius: 6px; padding: 8px 12px; font-size: 12px; }
  .bchip strong { color: #58a6ff; }
  table { width: 100%; border-collapse: collapse; background: #161b22; border: 1px solid #282e38; border-radius: 8px; overflow: hidden; font-size: 12.5px; }
  th, td { padding: 9px 12px; border-bottom: 1px solid #242a34; text-align: left; }
  th { background: #1b212a; color: #9aa6b4; font-weight: 600; font-size: 12px; }
  td.id { font-weight: 700; color: #f0f6fc; width: 52px; }
  td.num { text-align: right; font-variant-numeric: tabular-nums; }
  .bar-wrap { display: flex; align-items: center; gap: 8px; }
  .bar-track { position: relative; width: 110px; height: 10px; background: #0d1117; border: 1px solid #282e38; border-radius: 3px; overflow: hidden; }
  .bar-fill { height: 100%; }
  .bar-limit { position: absolute; top: 0; bottom: 0; width: 2px; background: #ffffff; opacity: 0.7; }
  .bar-val { font-variant-numeric: tabular-nums; font-weight: 600; min-width: 56px; text-align: right; font-size: 12px; }
</style></head><body>
  <div class="header">
    <div class="title">HAINAN ONLINE · ROUND 1 PERFORMANCE & RESOURCE COST MATRIX (15 VARIANTS)</div>
    <div class="sub">Hardware: Apple M5 Metal WebGL2 · 1600×900 DPR=1 Uncapped · White vertical tick = AD Hard Budget Limit</div>
  </div>
  <div class="budgets">
    <div class="bchip">Uncapped Frame p95: <strong>≤ 16.7 ms</strong> (60+ fps)</div>
    <div class="bchip">GPU Time p95: <strong>≤ 12.0 ms</strong></div>
    <div class="bchip">Draw Calls: <strong>≤ 300 street / ≤ 400 aerial</strong></div>
    <div class="bchip">Triangles: <strong>≤ 2.0M</strong></div>
    <div class="bchip">Texture VRAM: <strong>≤ 600 MB</strong></div>
    <div class="bchip">Initial Load: <strong>≤ 40 MB</strong></div>
  </div>
  <table>
    <thead>
      <tr>
        <th>ID</th><th>Variant</th><th>AD Verdict</th><th style="text-align:right">FPS Range</th>
        <th>Worst Uncapped p95</th><th>Worst GPU p95</th><th>Max Draw Calls</th><th style="text-align:right">Max Tris</th>
        <th>Est. VRAM</th><th>Initial Download</th>
      </tr>
    </thead>
    <tbody>${trHtml}</tbody>
  </table>
</body></html>`;
}

async function renderHtmlToPng(browser, html, outPath, width) {
  const page = await browser.newPage({ viewport: { width, height: 900 }, deviceScaleFactor: 1 });
  await page.setContent(html, { waitUntil: "load" });
  await page.screenshot({ path: outPath, fullPage: true });
  await page.close();
  console.log(`[build_round1_boards] OK: ${path.relative(ART_LAB, outPath)}`);
}

async function main() {
  fs.mkdirSync(REVIEW_R1, { recursive: true });

  const specs = [
    {
      out: "board_A_facades.png",
      width: 2680,
      title: "EXP A · TROPICAL URBAN FACADES (A1 REAL KIT · A2 BAKED+INTERIOR · A3 ZERO-TEX STYLIZED)",
      subtitle: "Standard Noon Sun (70° elev / 120° az) · Blender 5.2 Cycles Metal vs Three.js r170 WebGL2 (1600×900 DPR=1)",
      columns: [
        { id: "be", label: "Blender Cycles · Eye (3.1m)" },
        { id: "te", label: "Three.js r170 · Eye (3.1m)" },
        { id: "td", label: "Three.js r170 · Drive (56m)" },
        { id: "ta", label: "Three.js r170 · Aerial (271m)" },
      ],
      rows: [
        {
          label: "A1 · 真实几何 Kit (ADOPT)",
          note: "3.45m 骑楼廊道 · 真实凹窗/百叶/防盗网/空调/落水管/屋顶热水器",
          cells: {
            be: { image: r1("A/A1/blender_eye.png"), engine: "blender", caption: "A1 Blender Eye" },
            te: { image: r1("A/A1/three_eye.png"), engine: "three", caption: "A1 Three Eye" },
            td: { image: r1("A/A1/three_drive.png"), engine: "three", caption: "A1 Three Drive" },
            ta: { image: r1("A/A1/three_aerial.png"), engine: "three", caption: "A1 Three Aerial" },
          },
        },
        {
          label: "A2 · 烘焙图集+视差 (LOD1)",
          note: "1,408 tris · 远中景清晰，极近景阳台扁平，PNG包体 44.16MB 超预算",
          cells: {
            be: { image: r1("A/A2/blender_eye.png"), engine: "blender", caption: "A2 Blender Eye" },
            te: { image: r1("A/A2/three_eye.png"), engine: "three", caption: "A2 Three Eye" },
            td: { image: r1("A/A2/three_drive.png"), engine: "three", caption: "A2 Three Drive" },
            ta: { image: r1("A/A2/three_aerial.png"), engine: "three", caption: "A2 Three Aerial" },
          },
        },
        {
          label: "A3 · 零贴图风格化 (REJECT)",
          note: "0.69MB / 0MB 纹理 · 黏土体块与写实方向冲突",
          cells: {
            be: { image: r1("A/A3/blender_eye.png"), engine: "blender", caption: "A3 Blender Eye" },
            te: { image: r1("A/A3/three_eye.png"), engine: "three", caption: "A3 Three Eye" },
            td: { image: r1("A/A3/three_drive.png"), engine: "three", caption: "A3 Three Drive" },
            ta: { image: r1("A/A3/three_aerial.png"), engine: "three", caption: "A3 Three Aerial" },
          },
        },
      ],
    },
    {
      out: "board_B_corridor.png",
      width: 2680,
      title: "EXP B · TROPICAL VEGETATION & COASTAL STREET (B1 3D HERO PALM · B2 IMPOSTOR · B3 SHADE)",
      subtitle: "Standard Noon Sun · Sanya Bay Coastal Boulevard Cross-Section · Apple M5 Real-GPU Telemetry",
      columns: [
        { id: "be", label: "Blender Cycles · Eye (1.7m)" },
        { id: "te", label: "Three.js r170 · Eye (1.7m)" },
        { id: "td", label: "Three.js r170 · Drive (1.3m)" },
        { id: "ta", label: "Three.js r170 · Aerial (175m)" },
      ],
      rows: [
        {
          label: "B1 · 3D 英雄椰树+Decal (ADOPT)",
          note: "8变体3D羽叶+涂白环纹干+磨损Decal · GPU p95 2.66–3.50ms（需替换方块灌木）",
          cells: {
            be: { image: r1("B/B1/blender_eye.png"), engine: "blender", caption: "B1 Blender Eye" },
            te: { image: r1("B/B1/three_eye.png"), engine: "three", caption: "B1 Three Eye" },
            td: { image: r1("B/B1/three_drive.png"), engine: "three", caption: "B1 Three Drive" },
            ta: { image: r1("B/B1/three_aerial.png"), engine: "three", caption: "B1 Three Aerial" },
          },
        },
        {
          label: "B2 · 3x Impostor (REJECT近景)",
          note: "近景抖动噪点 + 车行 Overdraw GPU p95 46.36ms 严重超时",
          cells: {
            be: { image: r1("B/B2/blender_eye.png"), engine: "blender", caption: "B2 Blender Eye" },
            te: { image: r1("B/B2/three_eye.png"), engine: "three", caption: "B2 Three Eye" },
            td: { image: r1("B/B2/three_drive.png"), engine: "three", caption: "B2 Three Drive" },
            ta: { image: r1("B/B2/three_aerial.png"), engine: "three", caption: "B2 Three Aerial" },
          },
        },
        {
          label: "B3 · 混种+树荫 (REJECT几何)",
          note: "概念佳(树荫cookie/多树种)，但实体呈光面卡通块+直杆气根，且车行 GPU p95 30.76ms",
          cells: {
            be: { image: r1("B/B3/blender_eye.png"), engine: "blender", caption: "B3 Blender Eye" },
            te: { image: r1("B/B3/three_eye.png"), engine: "three", caption: "B3 Three Eye" },
            td: { image: r1("B/B3/three_drive.png"), engine: "three", caption: "B3 Three Drive" },
            ta: { image: r1("B/B3/three_aerial.png"), engine: "three", caption: "B3 Three Aerial" },
          },
        },
      ],
    },
    {
      out: "board_C_coast.png",
      width: 2680,
      title: "EXP C · TROPICAL SEA & COASTAL TRANSITION (C1 SDF ABSORPTION · C2 GERSTNER+REFR · C3 STYLIZED)",
      subtitle: "Physical Beer-Lambert Depth Absorption, Wet Sand & Shore Foam across Noon Eye, Dusk & Aerial",
      columns: [
        { id: "be", label: "Blender Cycles · Eye" },
        { id: "te", label: "Three.js r170 · Eye" },
        { id: "tdk", label: "Three.js r170 · Dusk" },
        { id: "ta", label: "Three.js r170 · Aerial" },
      ],
      rows: [
        {
          label: "C1 · 深度吸收+SDF浪花 (ADOPT)",
          note: "四视角 GPU p95 ≤ 11.48ms · 湿沙渐暗与黄金夕阳波光自然",
          cells: {
            be: { image: r1("C/C1/blender_eye.png"), engine: "blender", caption: "C1 Blender Eye" },
            te: { image: r1("C/C1/three_eye.png"), engine: "three", caption: "C1 Three Eye" },
            tdk: { image: r1("C/C1/three_dusk.png"), engine: "three", caption: "C1 Three Dusk" },
            ta: { image: r1("C/C1/three_aerial.png"), engine: "three", caption: "C1 Three Aerial" },
          },
        },
        {
          label: "C2 · Gerstner+折射焦散 (PARTIAL)",
          note: "近景波浪与焦散丰富，但多Pass GPU p95 12.2–17.9ms 偏高且航拍现焦散方格",
          cells: {
            be: { image: r1("C/C2/blender_eye.png"), engine: "blender", caption: "C2 Blender Eye" },
            te: { image: r1("C/C2/three_eye.png"), engine: "three", caption: "C2 Three Eye" },
            tdk: { image: r1("C/C2/three_dusk.png"), engine: "three", caption: "C2 Three Dusk" },
            ta: { image: r1("C/C2/three_aerial.png"), engine: "three", caption: "C2 Three Aerial" },
          },
        },
        {
          label: "C3 · 风格化分带 (REJECT)",
          note: "色阶分带与短划线浪花呈现卡通感，与写实礁石沙滩冲突",
          cells: {
            be: { image: r1("C/C3/blender_eye.png"), engine: "blender", caption: "C3 Blender Eye" },
            te: { image: r1("C/C3/three_eye.png"), engine: "three", caption: "C3 Three Eye" },
            tdk: { image: r1("C/C3/three_dusk.png"), engine: "three", caption: "C3 Three Dusk" },
            ta: { image: r1("C/C3/three_aerial.png"), engine: "three", caption: "C3 Three Aerial" },
          },
        },
      ],
    },
    {
      out: "board_D_phoenix.png",
      width: 2680,
      title: "EXP D · PHOENIX ISLAND LANDMARK & SANYA BAY SKYLINE (D1 HERO · D2 IMPOSTOR · D3 LED)",
      subtitle: "OSM Footprint Reconstruction + Photo-Matched Super-Ellipse Towers (documented-secondary 99.8m)",
      columns: [
        { id: "c1", label: "Photo-Match / Dusk Blender" },
        { id: "c2", label: "Photo-Match / Dusk Three.js" },
        { id: "c3", label: "Drive / Night Blender" },
        { id: "c4", label: "Aerial / Night Three.js" },
      ],
      rows: [
        {
          label: "D1 · 实测重建+独立CubeMap (ADOPT)",
          note: "顶轮廓均值误差 0.58%W · 岛面草坪 35.39% · GPU p95 3.56–4.94ms",
          cells: {
            c1: { image: r1("D/D1/blender_photo_match.png"), engine: "blender", caption: "D1 Blender Photo-Match" },
            c2: { image: r1("D/D1/three_photo_match.png"), engine: "three", caption: "D1 Three Photo-Match" },
            c3: { image: r1("D/D1/three_drive.png"), engine: "three", caption: "D1 Three Drive" },
            c4: { image: r1("D/D1/three_aerial.png"), engine: "three", caption: "D1 Three Aerial" },
          },
        },
        {
          label: "D2 · 3层Impostor天际线 (HYBRID)",
          note: "天际线 224 tris / 首载 0.79MB(-80%) · 仅宜作远景 L2-3，岛面去贴图失真实感",
          cells: {
            c1: { image: r1("D/D2/blender_photo_match.png"), engine: "blender", caption: "D2 Blender Photo-Match" },
            c2: { image: r1("D/D2/three_photo_match.png"), engine: "three", caption: "D2 Three Photo-Match" },
            c3: { image: r1("D/D2/three_drive.png"), engine: "three", caption: "D2 Three Drive" },
            c4: { image: r1("D/D2/three_aerial.png"), engine: "three", caption: "D2 Three Aerial" },
          },
        },
        {
          label: "D3 · 日间公平基线 (HYBRID LED)",
          note: "日间未裁剪LED着色器致 eye GPU p95 13.96ms，第2轮需日间静态关闭",
          cells: {
            c1: { image: r1("D/D3/blender_photo_match.png"), engine: "blender", caption: "D3 Blender Photo-Match" },
            c2: { image: r1("D/D3/three_photo_match.png"), engine: "three", caption: "D3 Three Photo-Match" },
            c3: { image: r1("D/D3/three_drive.png"), engine: "three", caption: "D3 Three Drive (Noon)" },
            c4: { image: r1("D/D3/three_aerial.png"), engine: "three", caption: "D3 Three Aerial (Noon)" },
          },
        },
        {
          label: "D3 · 黄昏与夜景灯光秀 (HYBRID)",
          note: "夜景 GPU p95 仅 2.47ms · 桥下海面光带过宽需改真实垂直倒影",
          cells: {
            c1: { image: r1("D/D3/blender_dusk.png"), engine: "blender", caption: "D3 Blender Dusk" },
            c2: { image: r1("D/D3/three_dusk.png"), engine: "three", caption: "D3 Three Dusk" },
            c3: { image: r1("D/D3/blender_night.png"), engine: "blender", caption: "D3 Blender Night" },
            c4: { image: r1("D/D3/three_night.png"), engine: "three", caption: "D3 Three Night" },
          },
        },
      ],
    },
    {
      out: "board_D_photomatch.png",
      width: 2150,
      title: "EXP D · REAL PHOTO REFERENCES & CONTOUR PHOTO-MATCH VERIFICATION",
      subtitle: "Target: Mean Apex Contour Error <= 3.0% Frame Width · Measured D1/D2: 0.58%W · D3: 0.62%W (PASS)",
      columns: [
        { id: "p1", label: "Real Photo / Contour Overlay" },
        { id: "p2", label: "Reference / Blender Render" },
        { id: "p3", label: "Reference / Three.js Render" },
      ],
      rows: [
        {
          label: "实景参考照片",
          note: "Wikimedia Commons CC0/CC-BY 登记于 refs/photos/PROVENANCE.json",
          cells: {
            p1: { image: refPhoto("phoenix_island_01.jpg"), badge: "REAL PHOTO · phoenix_island_01.jpg", caption: "Main Photo-Match Camera Target" },
            p2: { image: refPhoto("phoenix_island_02.jpg"), badge: "REAL PHOTO · phoenix_island_02.jpg", caption: "28F Balcony Bands & Crown" },
            p3: { image: refPhoto("sanya_bay_phoenix_2013.jpg"), badge: "REAL PHOTO · sanya_bay_phoenix_2013.jpg", caption: "North Bay & Skyline Context" },
          },
        },
        {
          label: "D1 · 照片叠加与双端匹配",
          note: "4非遮挡塔顶均值 0.58%W (9.3px)，最大 0.72%W (11.5px)",
          cells: {
            p1: { image: r1("D/D1/overlay_photo_match.png"), badge: "OVERLAY · D1 Mean Δ 0.58%W (PASS)", caption: "Cyan Photo vs Pink 3D Contour" },
            p2: { image: r1("D/D1/blender_photo_match.png"), engine: "blender", caption: "D1 Blender Photo-Match" },
            p3: { image: r1("D/D1/three_photo_match.png"), engine: "three", caption: "D1 Three Photo-Match" },
          },
        },
        {
          label: "D2 · 照片叠加与天际线对比",
          note: "同源五塔 0.58%W + 远景3层 Impostor 天际线色阶",
          cells: {
            p1: { image: r1("D/D2/overlay_photo_match.png"), badge: "OVERLAY · D2 Mean Δ 0.58%W (PASS)", caption: "D2 Contour Overlay" },
            p2: { image: r1("D/D2/blender_aerial.png"), engine: "blender", caption: "D2 Blender Aerial" },
            p3: { image: r1("D/D2/three_aerial.png"), engine: "three", caption: "D2 Three Aerial" },
          },
        },
        {
          label: "D3 · 照片叠加与黄昏/夜景",
          note: "Mean Δ 0.62%W · 5塔 LED UV 相位联动",
          cells: {
            p1: { image: r1("D/D3/overlay_photo_match.png"), badge: "OVERLAY · D3 Mean Δ 0.62%W (PASS)", caption: "D3 Contour Overlay" },
            p2: { image: r1("D/D3/three_dusk.png"), engine: "three", caption: "D3 Three Dusk" },
            p3: { image: r1("D/D3/three_night.png"), engine: "three", caption: "D3 Three Night" },
          },
        },
      ],
    },
    {
      out: "board_E_lighting.png",
      width: 2680,
      title: "EXP E · MULTI-TIME-OF-DAY & WEATHER LIGHTING (4 CONDITIONS × E1/E2/E3)",
      subtitle: "Strict Unified AgXToneMapping (exposure=0.90) · Zero Post-LUTs · 4 Calibration Spheres Visible",
      columns: [
        { id: "noon", label: "Noon (70° elev / 120° az)" },
        { id: "dusk", label: "Dusk (3° elev / 295° az)" },
        { id: "overcast", label: "Overcast (Diffuse CIE)" },
        { id: "post_rain", label: "Post-Rain (35° / Puddles+Shelter)" },
      ],
      rows: [
        {
          label: "E1 · Blender 物理参考",
          note: "Cycles 64spp OIDN · 物理天空 + 真实路径追踪水洼与骑楼干湿遮蔽",
          cells: {
            noon: { image: r1("E/E1/blender_noon_eye.png"), engine: "blender", caption: "E1 Blender Noon" },
            dusk: { image: r1("E/E1/blender_dusk_eye.png"), engine: "blender", caption: "E1 Blender Dusk" },
            overcast: { image: r1("E/E1/blender_overcast_eye.png"), engine: "blender", caption: "E1 Blender Overcast" },
            post_rain: { image: r1("E/E1/blender_post_rain_eye.png"), engine: "blender", caption: "E1 Blender Post-Rain" },
          },
        },
        {
          label: "E1 · 物理天空+CSM+RainShelter (ADOPT CORE)",
          note: "唯一实现真骑楼雨遮蔽+平面水洼反射+3级CSM · GPU p95 3.84–14.30ms",
          cells: {
            noon: { image: r1("E/E1/three_noon_eye.png"), engine: "three", caption: "E1 Three Noon" },
            dusk: { image: r1("E/E1/three_dusk_eye.png"), engine: "three", caption: "E1 Three Dusk" },
            overcast: { image: r1("E/E1/three_overcast_eye.png"), engine: "three", caption: "E1 Three Overcast" },
            post_rain: { image: r1("E/E1/three_post_rain_eye.png"), engine: "three", caption: "E1 Three Post-Rain" },
          },
        },
        {
          label: "E2 · 实拍HDRI+LightProbe (REJECT)",
          note: "离散HDRI无法连续插值 · 无平面水洼/雨遮蔽 · GPU p95 偏高 (14.6–28.1ms)",
          cells: {
            noon: { image: r1("E/E2/three_noon_eye.png"), engine: "three", caption: "E2 Three Noon" },
            dusk: { image: r1("E/E2/three_dusk_eye.png"), engine: "three", caption: "E2 Three Dusk" },
            overcast: { image: r1("E/E2/three_overcast_eye.png"), engine: "three", caption: "E2 Three Overcast" },
            post_rain: { image: r1("E/E2/three_post_rain_eye.png"), engine: "three", caption: "E2 Three Post-Rain" },
          },
        },
        {
          label: "E3 · 关键帧+程序积云 (HYBRID CLOUDS)",
          note: "3采样程序积云穹顶补足E1无云短板，但缺CSM/水洼且Dusk暗部过紫",
          cells: {
            noon: { image: r1("E/E3/three_noon_eye.png"), engine: "three", caption: "E3 Three Noon" },
            dusk: { image: r1("E/E3/three_dusk_eye.png"), engine: "three", caption: "E3 Three Dusk" },
            overcast: { image: r1("E/E3/three_overcast_eye.png"), engine: "three", caption: "E3 Three Overcast" },
            post_rain: { image: r1("E/E3/three_post_rain_eye.png"), engine: "three", caption: "E3 Three Post-Rain" },
          },
        },
        {
          label: "航拍阴影与雾效对比 (92m Aerial)",
          note: "E1 3级CSM全距阴影 vs E2/E3 单阴影锯齿与无遮蔽积水对比",
          cells: {
            noon: { image: r1("E/E1/three_dusk_aerial.png"), engine: "three", caption: "E1 Dusk Aerial (CSM+HeightFog)" },
            dusk: { image: r1("E/E2/three_dusk_aerial.png"), engine: "three", caption: "E2 Dusk Aerial (Single Shadow)" },
            overcast: { image: r1("E/E3/three_dusk_aerial.png"), engine: "three", caption: "E3 Dusk Aerial (Keyframe)" },
            post_rain: { image: r1("E/E1/three_post_rain_aerial.png"), engine: "three", caption: "E1 Post-Rain Aerial" },
          },
        },
      ],
    },
    {
      out: "board_parity_cross_engine.png",
      width: 1620,
      title: "CROSS-ENGINE PARITY · BLENDER 5.2 CYCLES (OFFLINE) vs THREE.JS R170 (REAL-TIME)",
      subtitle: "Same Camera Calibration + Unified AgX Tone Mapping (Three exposure=0.90) across Experiments A–E",
      columns: [
        { id: "bl", label: "Blender 5.2.3 LTS · Cycles Metal GPU (OIDN)" },
        { id: "th", label: "Three.js r170 · WebGL2 Apple M5 (1600×900)" },
      ],
      rows: [
        {
          label: "Exp A1 · Qilou Eye",
          note: "骑楼立面细节与材质糙度一致",
          cells: {
            bl: { image: r1("A/A1/blender_eye.png"), engine: "blender", caption: "A1 Blender Eye" },
            th: { image: r1("A/A1/three_eye.png"), engine: "three", caption: "A1 Three Eye" },
          },
        },
        {
          label: "Exp B1 · Palm Eye",
          note: "3D羽叶透光与人行道盲道一致",
          cells: {
            bl: { image: r1("B/B1/blender_eye.png"), engine: "blender", caption: "B1 Blender Eye" },
            th: { image: r1("B/B1/three_eye.png"), engine: "three", caption: "B1 Three Eye" },
          },
        },
        {
          label: "Exp C1 · Coast Eye",
          note: "浅滩透射渐变与湿沙带一致",
          cells: {
            bl: { image: r1("C/C1/blender_eye.png"), engine: "blender", caption: "C1 Blender Eye" },
            th: { image: r1("C/C1/three_eye.png"), engine: "three", caption: "C1 Three Eye" },
          },
        },
        {
          label: "Exp D1 · Phoenix Match",
          note: "五塔轮廓与镜面CubeMap倒影一致",
          cells: {
            bl: { image: r1("D/D1/blender_photo_match.png"), engine: "blender", caption: "D1 Blender Photo-Match" },
            th: { image: r1("D/D1/three_photo_match.png"), engine: "three", caption: "D1 Three Photo-Match" },
          },
        },
        {
          label: "Exp E1 · Dusk Eye",
          note: "3°低角暖金斜射与冷蓝天光填充一致",
          cells: {
            bl: { image: r1("E/E1/blender_dusk_eye.png"), engine: "blender", caption: "E1 Blender Dusk" },
            th: { image: r1("E/E1/three_dusk_eye.png"), engine: "three", caption: "E1 Three Dusk" },
          },
        },
        {
          label: "Exp E1 · Post-Rain Eye",
          note: "骑楼干湿遮蔽边界与水面反射一致",
          cells: {
            bl: { image: r1("E/E1/blender_post_rain_eye.png"), engine: "blender", caption: "E1 Blender Post-Rain" },
            th: { image: r1("E/E1/three_post_rain_eye.png"), engine: "three", caption: "E1 Three Post-Rain" },
          },
        },
      ],
    },
  ];

  const browser = await chromium.launch({ headless: true });
  try {
    for (const spec of specs) {
      const html = buildGridBoardHtml(spec);
      await renderHtmlToPng(browser, html, path.join(REVIEW_R1, spec.out), spec.width);
    }
    await renderHtmlToPng(browser, buildMaster15Html(), path.join(REVIEW_R1, "board_master_15_overview.png"), 2280);
    await renderHtmlToPng(browser, buildPerfCostMatrixHtml(), path.join(REVIEW_R1, "board_perf_cost_matrix.png"), 2000);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("[build_round1_boards] ERROR:", err);
  process.exit(1);
});
