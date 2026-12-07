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

function escapeHtml(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function shortGpuName(raw) {
  if (!raw) return "Unknown GPU";
  const m = raw.match(/Apple\s+M\d+(\s+(Pro|Max|Ultra))?/i);
  if (m) return m[0];
  return raw.slice(0, 28);
}

function formatTris(n) {
  if (!Number.isFinite(n)) return "-";
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}k`;
  return String(n);
}

function fileToDataUri(filePath) {
  const abs = path.resolve(filePath);
  if (!fs.existsSync(abs)) return null;
  const ext = path.extname(abs).toLowerCase();
  const mime = ext === ".jpg" || ext === ".jpeg" ? "image/jpeg" : "image/png";
  const b64 = fs.readFileSync(abs).toString("base64");
  return `data:${mime};base64,${b64}`;
}

function loadMetrics(cell) {
  if (cell.metricsData) return cell.metricsData;
  if (cell.metrics && fs.existsSync(path.resolve(cell.metrics))) {
    return JSON.parse(fs.readFileSync(path.resolve(cell.metrics), "utf-8"));
  }
  const autoJson = cell.image ? path.resolve(cell.image).replace(/\.png$/i, ".metrics.json") : "";
  if (autoJson && fs.existsSync(autoJson)) {
    return JSON.parse(fs.readFileSync(autoJson, "utf-8"));
  }
  return null;
}

function buildBadgeText(cell, m) {
  if (cell.badge) return cell.badge;
  if (cell.engine === "blender") {
    return "BLENDER CYCLES 离线";
  }
  const gpuShort = shortGpuName(m?.gpu_renderer);
  const p95Val = m?.uncapped_frame_ms_p95 ?? m?.frame_ms_p95;
  const p95 = p95Val !== undefined && p95Val !== null ? `p95 ${p95Val}ms` : "p95 -";
  const gpuP95 = m?.gpu_ms_p95 !== undefined && m?.gpu_ms_p95 !== null ? ` · gpu ${m.gpu_ms_p95}ms` : "";
  const calls = m?.draw_calls !== undefined ? `${m.draw_calls} calls` : "- calls";
  const tris = m?.triangles !== undefined ? `${formatTris(m.triangles)} tris` : "- tris";
  return `THREE.JS r170 实时 · ${gpuShort} · ${p95}${gpuP95} · ${calls} · ${tris}`;
}

function buildHtml(spec) {
  const cols = spec.columns || [];
  const rows = spec.rows || [];
  const summaryRows = [];

  const gridColsCss = `170px repeat(${cols.length}, minmax(360px, 1fr))`;

  let bodyRowsHtml = "";
  for (const row of rows) {
    bodyRowsHtml += `<div class="row-label"><div class="row-title">${escapeHtml(row.label)}</div>${row.note ? `<div class="row-note">${escapeHtml(row.note)}</div>` : ""}</div>`;
    for (const col of cols) {
      const cell = row.cells?.[col.id];
      if (!cell || !cell.image) {
        bodyRowsHtml += `<div class="cell empty"><span>N/A</span></div>`;
        continue;
      }
      const dataUri = fileToDataUri(cell.image);
      const m = loadMetrics(cell);
      const badge = buildBadgeText(cell, m);
      const isBlender = cell.engine === "blender";
      bodyRowsHtml += `
        <div class="cell">
          ${dataUri ? `<img src="${dataUri}" />` : `<div class="missing">Missing: ${escapeHtml(cell.image)}</div>`}
          <div class="badge ${isBlender ? "badge-blender" : "badge-three"}">${escapeHtml(badge)}</div>
          ${cell.caption ? `<div class="caption">${escapeHtml(cell.caption)}</div>` : ""}
        </div>
      `;
      if (m) {
        summaryRows.push({
          row: row.label,
          col: cell.caption || col.label || col.id,
          engine: isBlender ? "Cycles" : "Three.js r170",
          gpu: m.gpu_renderer || "-",
          fps: m.fps ?? "-",
          p50: m.uncapped_frame_ms_p50 ?? m.frame_ms_p50 ?? "-",
          p95: m.uncapped_frame_ms_p95 ?? m.frame_ms_p95 ?? "-",
          gpuP95: m.gpu_ms_p95 !== undefined && m.gpu_ms_p95 !== null ? m.gpu_ms_p95 : "N/A",
          vsync: m.vsync_capped === false ? "uncapped" : (m.vsync_capped === true ? "capped" : "-"),
          calls: m.draw_calls ?? "-",
          tris: m.triangles ?? "-",
          textures: m.textures ?? "-",
          geometries: m.geometries ?? "-",
        });
      }
    }
  }

  const colHeadersHtml = `<div class="col-corner">Variant / View</div>` + cols.map((c) => `<div class="col-header">${escapeHtml(c.label || c.id)}</div>`).join("");

  const tableRowsHtml = summaryRows.map((r) => `
    <tr>
      <td>${escapeHtml(r.row)}</td>
      <td>${escapeHtml(r.col)}</td>
      <td>${escapeHtml(r.engine)}</td>
      <td class="mono">${escapeHtml(r.gpu)}</td>
      <td class="num">${escapeHtml(r.vsync)}</td>
      <td class="num">${escapeHtml(r.fps)}</td>
      <td class="num">${escapeHtml(r.p50)}</td>
      <td class="num ${Number(r.p95) > 16.7 ? "warn" : "ok"}">${escapeHtml(r.p95)}</td>
      <td class="num ${r.gpuP95 !== "N/A" ? (Number(r.gpuP95) > 12.0 ? "warn" : "ok") : ""}">${escapeHtml(r.gpuP95)}</td>
      <td class="num">${escapeHtml(r.calls)}</td>
      <td class="num">${escapeHtml(formatTris(Number(r.tris)))} (${escapeHtml(r.tris)})</td>
      <td class="num">${escapeHtml(r.textures)}</td>
      <td class="num">${escapeHtml(r.geometries)}</td>
    </tr>
  `).join("");

  const extraHtml = spec.footerNote ? `<div class="footer-note">${escapeHtml(spec.footerNote)}</div>` : "";

  return `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 24px;
    background: #111419;
    color: #e6ecf2;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
  .header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 16px;
    border-bottom: 1px solid #262c36;
    padding-bottom: 10px;
  }
  .title { font-size: 20px; font-weight: 700; letter-spacing: 0.02em; }
  .subtitle { font-size: 12px; color: #9aa6b4; }
  .grid {
    display: grid;
    grid-template-columns: ${gridColsCss};
    gap: 12px;
    align-items: stretch;
  }
  .col-corner, .col-header {
    background: #1a1f28;
    border: 1px solid #2a313d;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
    font-weight: 600;
    color: #c9d4e0;
  }
  .row-label {
    background: #171b22;
    border: 1px solid #262c36;
    border-radius: 6px;
    padding: 12px;
    display: flex;
    flex-direction: column;
    justify-content: center;
  }
  .row-title { font-size: 14px; font-weight: 700; color: #f0f4f8; }
  .row-note { font-size: 11px; color: #8c98a6; margin-top: 4px; line-height: 1.4; }
  .cell {
    position: relative;
    background: #0b0d11;
    border: 1px solid #2a313d;
    border-radius: 6px;
    overflow: hidden;
    aspect-ratio: 16 / 9;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .cell img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }
  .cell.empty { color: #5b6573; font-size: 13px; }
  .badge {
    position: absolute;
    top: 8px;
    left: 8px;
    padding: 4px 8px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.02em;
    backdrop-filter: blur(6px);
  }
  .badge-blender {
    background: rgba(214, 114, 34, 0.88);
    color: #fff;
    border: 1px solid rgba(255, 195, 130, 0.5);
  }
  .badge-three {
    background: rgba(14, 24, 38, 0.84);
    color: #d7ebff;
    border: 1px solid rgba(92, 162, 255, 0.45);
  }
  .caption {
    position: absolute;
    bottom: 8px;
    left: 8px;
    padding: 3px 8px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 600;
    background: rgba(10, 14, 20, 0.82);
    color: #e6ecf2;
    border: 1px solid rgba(255, 255, 255, 0.18);
  }
  .summary {
    margin-top: 20px;
    background: #171b22;
    border: 1px solid #262c36;
    border-radius: 8px;
    padding: 14px;
  }
  .summary h3 {
    margin: 0 0 10px 0;
    font-size: 14px;
    color: #c9d4e0;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
  }
  th, td {
    padding: 6px 10px;
    border-bottom: 1px solid #242a34;
    text-align: left;
  }
  th { color: #94a1b2; font-weight: 600; }
  td.num { text-align: right; font-variant-numeric: tabular-nums; }
  td.mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px; color: #a7b4c4; }
  td.ok { color: #56d364; font-weight: 600; }
  td.warn { color: #ff7b72; font-weight: 600; }
  .footer-note {
    margin-top: 12px;
    font-size: 12px;
    color: #9aa6b4;
    line-height: 1.5;
  }
</style>
</head>
<body>
  <div class="header">
    <div class="title">${escapeHtml(spec.title || "HAINAN ONLINE · ART DIRECTION BOARD")}</div>
    <div class="subtitle">${escapeHtml(spec.subtitle || new Date().toISOString())}</div>
  </div>
  <div class="grid">
    ${colHeadersHtml}
    ${bodyRowsHtml}
  </div>
  ${summaryRows.length ? `
    <div class="summary">
      <h3>Real-Time GPU Performance Telemetry Summary (1600×900 DPR 1)</h3>
      <table>
        <thead>
          <tr>
            <th>Row</th><th>View</th><th>Engine</th><th>GPU Renderer</th>
            <th style="text-align:right">Mode</th><th style="text-align:right">FPS</th>
            <th style="text-align:right">Uncapped p50</th><th style="text-align:right">Uncapped p95</th>
            <th style="text-align:right">GPU p95</th>
            <th style="text-align:right">Calls</th><th style="text-align:right">Tris</th>
            <th style="text-align:right">Textures</th><th style="text-align:right">Geoms</th>
          </tr>
        </thead>
        <tbody>${tableRowsHtml}</tbody>
      </table>
    </div>
  ` : ""}
  ${extraHtml}
</body>
</html>`;
}

async function main() {
  const cfgIdx = process.argv.indexOf("--config");
  const outIdx = process.argv.indexOf("--out");
  if (cfgIdx < 0 || !process.argv[cfgIdx + 1]) {
    console.error("Usage: node board.mjs --config <board.json> [--out <board.png>]");
    process.exit(2);
  }
  const cfgPath = path.resolve(process.argv[cfgIdx + 1]);
  const spec = JSON.parse(fs.readFileSync(cfgPath, "utf-8"));
  const outPath = path.resolve(outIdx >= 0 && process.argv[outIdx + 1] ? process.argv[outIdx + 1] : spec.out);
  fs.mkdirSync(path.dirname(outPath), { recursive: true });

  const colsCount = Math.max(1, (spec.columns || []).length);
  const width = Math.max(1400, 220 + colsCount * 560);

  const html = buildHtml(spec);
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width, height: 900 }, deviceScaleFactor: 1 });
    await page.setContent(html, { waitUntil: "load" });
    await page.screenshot({ path: outPath, fullPage: true });
    console.log(`[board.mjs] OK: ${outPath}`);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("[board.mjs] ERROR:", err);
  process.exit(1);
});
