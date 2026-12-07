import fs from "node:fs";
import path from "node:path";

export function escapeHtml(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function shortGpuName(raw) {
  if (!raw) return "Unknown GPU";
  const m = raw.match(/Apple\s+M\d+(\s+(Pro|Max|Ultra))?/i);
  if (m) return m[0];
  return raw.slice(0, 28);
}

export function formatTris(n) {
  if (!Number.isFinite(n)) return "-";
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}k`;
  return String(n);
}

export function fileToDataUri(filePath) {
  const abs = path.resolve(filePath);
  if (!fs.existsSync(abs)) return null;
  const ext = path.extname(abs).toLowerCase();
  const mime = ext === ".jpg" || ext === ".jpeg" ? "image/jpeg" : "image/png";
  const b64 = fs.readFileSync(abs).toString("base64");
  return `data:${mime};base64,${b64}`;
}

export function loadMetrics(cell) {
  if (cell.metricsData) return cell.metricsData;
  if (cell.metrics && fs.existsSync(path.resolve(cell.metrics))) {
    return JSON.parse(fs.readFileSync(path.resolve(cell.metrics), "utf-8"));
  }
  const autoJson = cell.image && /\.png$/i.test(cell.image) ? path.resolve(cell.image).replace(/\.png$/i, ".metrics.json") : "";
  if (autoJson && fs.existsSync(autoJson)) {
    return JSON.parse(fs.readFileSync(autoJson, "utf-8"));
  }
  return null;
}

export function buildBadgeText(cell, m) {
  if (cell.badge) return cell.badge;
  if (cell.engine === "blender") return "BLENDER CYCLES 离线";
  const gpuShort = shortGpuName(m?.gpu_renderer);
  const p95Val = m?.uncapped_frame_ms_p95 ?? m?.frame_ms_p95;
  const p95 = p95Val !== undefined && p95Val !== null ? `p95 ${p95Val}ms` : "p95 -";
  const gpuP95 = m?.gpu_ms_p95 !== undefined && m?.gpu_ms_p95 !== null ? ` · gpu ${m.gpu_ms_p95}ms` : "";
  const calls = m?.draw_calls !== undefined ? `${m.draw_calls} calls` : "- calls";
  const tris = m?.triangles !== undefined ? `${formatTris(m.triangles)} tris` : "- tris";
  return `THREE.JS r170 · ${gpuShort} · ${p95}${gpuP95} · ${calls} · ${tris}`;
}

export const ALL_VARIANTS = [
  {
    id: "A1", exp: "A", name: "真实几何 Kit", family: "F2", verdict: "ADOPT",
    heroImage: "A/A1/three_drive.png", vramMb: 80.0, downloadMb: 26.56,
    adOneLiner: "LOD0 近景主力：骑楼进深与生活物件最真实；第2轮需改中文招牌与多面片花箱，去重GLB贴图。",
  },
  {
    id: "A2", exp: "A", name: "烘焙图集+Interior Mapping", family: "F2/LOD", verdict: "PARTIAL / LOD1",
    heroImage: "A/A2/three_drive.png", vramMb: 224.0, downloadMb: 44.16,
    adOneLiner: "仅作 55–350m LOD1 中景：1,408 tris 极省面，但近景扁平且无损PNG超40MB，需转KTX2并校准反照率。",
  },
  {
    id: "A3", exp: "A", name: "零贴图风格化体量", family: "F3", verdict: "REJECT",
    heroImage: "A/A3/three_drive.png", vramMb: 0.0, downloadMb: 0.69,
    adOneLiner: "淘汰：黏土倒角体块虽仅 0.69MB，但与「日光写实·生活痕迹」主线及海岸/地标写实体系冲突。",
  },
  {
    id: "B1", exp: "B", name: "3D英雄椰树+道路Decal", family: "F2", verdict: "ADOPT",
    heroImage: "B/B1/three_drive.png", vramMb: 137.3, downloadMb: 13.99,
    adOneLiner: "近中景核心：8变体3D羽叶+涂白环干+路面Decal，GPU p95 2.66–3.50ms；第2轮必须替换低模方块灌木并加树池。",
  },
  {
    id: "B2", exp: "B", name: "3倍密度Impostor", family: "F2/LOD", verdict: "REJECT",
    heroImage: "B/B2/three_drive.png", vramMb: 168.0, downloadMb: 17.85,
    adOneLiner: "淘汰近景：严重透明卡片Overdraw致车行 GPU p95 46.36ms，近景现明显抖动点阵噪点。",
  },
  {
    id: "B3", exp: "B", name: "混种植物+树荫Cookie", family: "F2/F3", verdict: "REJECT",
    heroImage: "B/B3/three_eye.png", vramMb: 73.3, downloadMb: 6.69,
    adOneLiner: "淘汰几何(仅吸收树荫Cookie与混种概念)：实机为光面绿坨+直杆假气根，严重低模卡通感且GPU p95达30.76ms。",
  },
  {
    id: "C1", exp: "C", name: "深度吸收+SDF浪花", family: "F1", verdict: "ADOPT",
    heroImage: "C/C1/three_eye.png", vramMb: 72.7, downloadMb: 7.71,
    adOneLiner: "海岸主力：自然浅深渐变+湿沙+金色夕阳反射，四视角 GPU p95 ≤ 11.48ms；第2轮接入高度雾消远景灰墙。",
  },
  {
    id: "C2", exp: "C", name: "Gerstner+折射反射焦散", family: "F1/F3", verdict: "PARTIAL / LOD1",
    heroImage: "C/C2/three_eye.png", vramMb: 79.9, downloadMb: 7.71,
    adOneLiner: "局部吸收近岸波浪/焦散逻辑：多Pass GPU p95 12.2–17.9ms 超预算且航拍现焦散方格，仅按视高门控近岸启用。",
  },
  {
    id: "C3", exp: "C", name: "风格化深度分带", family: "F3", verdict: "REJECT",
    heroImage: "C/C3/three_eye.png", vramMb: 70.0, downloadMb: 7.71,
    adOneLiner: "淘汰：卡通色带与短线浪花脱离三亚实景质感，与写实礁石海岸混搭违和。",
  },
  {
    id: "D1", exp: "D", name: "实测重建+独立CubeMap", family: "F1", verdict: "ADOPT",
    heroImage: "D/D1/three_photo_match.png", vramMb: 53.9, downloadMb: 4.01,
    adOneLiner: "地标主力：5塔轮廓误差仅 0.58%W，岛面草坪35.39%且具真地面PBR与独立CubeMap反射，GPU p95 ≤ 4.94ms。",
  },
  {
    id: "D2", exp: "D", name: "Hero+3层Impostor天际线", family: "F2", verdict: "HYBRID ADOPT",
    heroImage: "D/D2/three_aerial.png", vramMb: 22.7, downloadMb: 0.79,
    adOneLiner: "远景层融合：224 tris 三段空气透视天际线极省显存(-58%)与包体(-80%)，仅用于 Layer 2–3 (>1.1km)。",
  },
  {
    id: "D3", exp: "D", name: "LED媒体立面灯光身份", family: "F3", verdict: "HYBRID ADOPT",
    heroImage: "D/D3/three_night.png", vramMb: 24.0, downloadMb: 0.75,
    adOneLiner: "黄昏/夜景层融合：UV驱动五塔波浪LED秀与青光大桥夜景仅 2.47ms GPU；第2轮日间禁用LED并修正桥下海面过曝带。",
  },
  {
    id: "E1", exp: "E", name: "物理天空+CSM+RainShelter", family: "F1", verdict: "ADOPT CORE",
    heroImage: "E/E1/three_post_rain_eye.png", vramMb: 58.7, downloadMb: 0.50,
    adOneLiner: "全天候核心骨架：唯一实现真骑楼雨遮蔽、高度衰减水洼反射、3级CSM与高度雾，post_rain_eye GPU p95 仅3.84ms。",
  },
  {
    id: "E2", exp: "E", name: "实拍HDRI+LightProbe", family: "F2", verdict: "REJECT",
    heroImage: "E/E2/three_dusk_eye.png", vramMb: 68.2, downloadMb: 5.78,
    adOneLiner: "淘汰运行时(仅作参考)：离散HDRI无法连续时段过渡、单阴影航拍锯齿、缺水洼/雨遮蔽且GPU p95达14.6–28.1ms。",
  },
  {
    id: "E3", exp: "E", name: "手调关键帧+程序积云", family: "F3", verdict: "HYBRID ADOPT",
    heroImage: "E/E3/three_dusk_eye.png", vramMb: 39.2, downloadMb: 0.50,
    adOneLiner: "云层系统融合：3采样程序积云穹顶(<2ms)极佳地弥补E1无云空白；独立光照因缺CSM/水洼且Dusk暗部过紫不单独采用。",
  },
];

export function collectAllPerfRows(outRound1Dir) {
  return ALL_VARIANTS.map((v) => {
    const dir = path.join(outRound1Dir, v.exp, v.id);
    const files = fs.existsSync(dir) ? fs.readdirSync(dir).filter((f) => f.startsWith("three_") && f.endsWith(".metrics.json")) : [];
    let minFps = Infinity, maxFps = 0, worstUncappedP95 = 0, worstGpuP95 = 0, maxCalls = 0, maxTris = 0;
    for (const f of files) {
      const m = JSON.parse(fs.readFileSync(path.join(dir, f), "utf-8"));
      if (!Number.isFinite(m.fps)) continue;
      minFps = Math.min(minFps, m.fps);
      maxFps = Math.max(maxFps, m.fps);
      const p95 = m.uncapped_frame_ms_p95 ?? m.frame_ms_p95 ?? 0;
      worstUncappedP95 = Math.max(worstUncappedP95, p95);
      worstGpuP95 = Math.max(worstGpuP95, m.gpu_ms_p95 ?? 0);
      maxCalls = Math.max(maxCalls, m.draw_calls ?? 0);
      maxTris = Math.max(maxTris, m.triangles ?? 0);
    }
    return {
      ...v,
      minFps: minFps === Infinity ? 0 : Math.round(minFps),
      maxFps: Math.round(maxFps),
      worstUncappedP95: Number(worstUncappedP95.toFixed(1)),
      worstGpuP95: Number(worstGpuP95.toFixed(2)),
      maxCalls,
      maxTris,
      maxTrisLabel: formatTris(maxTris),
    };
  });
}

export function buildGridBoardHtml(spec) {
  const cols = spec.columns || [];
  const rows = spec.rows || [];
  const summaryRows = [];
  const gridColsCss = `185px repeat(${cols.length}, minmax(480px, 1fr))`;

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
      if (m && m.fps !== undefined) {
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

  return `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; }
  body { margin: 0; padding: 22px; background: #111419; color: #e6ecf2; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  .header { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 14px; border-bottom: 1px solid #262c36; padding-bottom: 10px; }
  .title { font-size: 20px; font-weight: 700; letter-spacing: 0.02em; }
  .subtitle { font-size: 12px; color: #9aa6b4; }
  .grid { display: grid; grid-template-columns: ${gridColsCss}; gap: 10px; align-items: stretch; }
  .col-corner, .col-header { background: #1a1f28; border: 1px solid #2a313d; border-radius: 6px; padding: 8px 12px; font-size: 13px; font-weight: 600; color: #c9d4e0; }
  .row-label { background: #171b22; border: 1px solid #262c36; border-radius: 6px; padding: 12px; display: flex; flex-direction: column; justify-content: center; }
  .row-title { font-size: 14px; font-weight: 700; color: #f0f4f8; }
  .row-note { font-size: 11px; color: #8c98a6; margin-top: 5px; line-height: 1.4; }
  .cell { position: relative; background: #0b0d11; border: 1px solid #2a313d; border-radius: 6px; overflow: hidden; aspect-ratio: 16 / 9; display: flex; align-items: center; justify-content: center; }
  .cell img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .cell.empty { color: #5b6573; font-size: 13px; }
  .badge { position: absolute; top: 8px; left: 8px; padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; background: rgba(14, 24, 38, 0.84); color: #d7ebff; border: 1px solid rgba(92, 162, 255, 0.45); }
  .badge-blender { background: rgba(214, 114, 34, 0.88); color: #fff; border: 1px solid rgba(255, 195, 130, 0.5); }
  .caption { position: absolute; bottom: 8px; left: 8px; padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; background: rgba(10, 14, 20, 0.82); color: #e6ecf2; border: 1px solid rgba(255, 255, 255, 0.18); }
  .summary { margin-top: 18px; background: #171b22; border: 1px solid #262c36; border-radius: 8px; padding: 14px; }
  .summary h3 { margin: 0 0 10px 0; font-size: 14px; color: #c9d4e0; }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th, td { padding: 6px 10px; border-bottom: 1px solid #242a34; text-align: left; }
  th { color: #94a1b2; font-weight: 600; }
  td.num { text-align: right; font-variant-numeric: tabular-nums; }
  td.mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px; color: #a7b4c4; }
  td.ok { color: #56d364; font-weight: 600; }
  td.warn { color: #ff7b72; font-weight: 600; }
</style>
</head>
<body>
  <div class="header">
    <div class="title">${escapeHtml(spec.title)}</div>
    <div class="subtitle">${escapeHtml(spec.subtitle)}</div>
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
</body>
</html>`;
}
