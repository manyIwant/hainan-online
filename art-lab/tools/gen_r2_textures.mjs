#!/usr/bin/env node
/**
 * Generate copyright-free, high-craft Round 2 textures via Playwright HTML5 Canvas:
 *   - signage_atlas_{albedo,emissive}.png (2048x2048: 24 authentic Sanya Chinese shop signs)
 *   - storefront_atlas_{albedo,emissive}.png (2048x1024: 12 Qilou/street shopfronts + roller shutters)
 *   - lod1_facade_atlas_{albedo,emissive}.webp (2048x1024: calibrated warm Sanya mid-dist facade atlas)
 *   - banyan_leaf_cluster_{albedo,normal,roughness}.png (1024x1024)
 *   - terminalia_leaf_cluster_{albedo,normal,roughness}.png (1024x1024)
 *   - shrub_fern_bougainvillea_{albedo,normal}.png (1024x1024)
 *   - banyan_bark_{albedo,normal,roughness}.png (512x1024)
 *
 * Run via art-lab/tools/lock.sh.
 */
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

const ART_LAB = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const TEX_DIR = path.join(ART_LAB, "round2", "assets", "textures");

const SIGN_SPECS = [
  // 16 horizontal signs (top half: 4 cols x 4 rows of 512x256)
  { title: "三亚清补凉老店", sub: "COCONUT DESSERT · 百年传承", bg: "#9e2a22", fg: "#fff4d6", accent: "#f2b84b", badge: "老字号" },
  { title: "阿婆抱罗粉", sub: "正宗海南粉 · 陵水酸粉", bg: "#1c4a3c", fg: "#f7f3e8", accent: "#d9a441", badge: "特色" },
  { title: "椰子鸡海鲜大排档", sub: "鲜活现捞 · 椰香火锅", bg: "#163b5c", fg: "#ffffff", accent: "#4cc2d9", badge: "海鲜" },
  { title: "光明便利店 24H", sub: "烟酒茶饮 · 日用百货", bg: "#d95b26", fg: "#ffffff", accent: "#ffd25a", badge: "24H" },
  { title: "南国热带水果行", sub: "贵妃芒 · 海南椰青 · 快递全国", bg: "#2b5c2f", fg: "#fffbe6", accent: "#f5c242", badge: "鲜果" },
  { title: "正宗文昌鸡饭", sub: "白切文昌鸡 · 鸡油香饭", bg: "#7d291e", fg: "#fcefd7", accent: "#e8a838", badge: "名吃" },
  { title: "老盐柠檬茶铺", sub: "现捣青柠 · 海盐冰饮", bg: "#e8d6a8", fg: "#213a2e", accent: "#2f7854", badge: "冷饮" },
  { title: "海湾大药房", sub: "医保定点 · 24小时售药", bg: "#1b5e3f", fg: "#ffffff", accent: "#8ce0b0", badge: "✚" },
  { title: "三亚湾泳具超市", sub: "潜水镜 · 沙滩拖 · 防晒服", bg: "#1b4f78", fg: "#fff7e8", accent: "#ffb84d", badge: "海滩" },
  { title: "南洋骑楼咖啡", sub: "兴隆手冲 · 斑斓糕点", bg: "#3b2c25", fg: "#f2e5cf", accent: "#c79352", badge: "CAFE" },
  { title: "海南海味干货行", sub: "干鱿鱼 · 鲍鱼干 · 虾米", bg: "#5e3622", fg: "#fff3db", accent: "#e6af4b", badge: "特产" },
  { title: "兴隆老爸茶楼", sub: "早茶点心 · 椰香菠萝包", bg: "#8c3b20", fg: "#fff8eb", accent: "#f4c862", badge: "茶楼" },
  { title: "顺风电动车维修", sub: "换电瓶 · 补胎 · 租车", bg: "#23395d", fg: "#ffffff", accent: "#ff9f1c", badge: "便民" },
  { title: "椰风海韵民宿", sub: "一线海景房 · 钟点/日租", bg: "#265466", fg: "#f6f2e9", accent: "#e09f5a", badge: "住宿" },
  { title: "黎家竹筒饭", sub: "五脚猪 · 椰子饭 · 野菜", bg: "#423222", fg: "#f9eed8", accent: "#82b366", badge: "风味" },
  { title: "光明五金建材", sub: "水电配件 · 门锁防盗网", bg: "#36454f", fg: "#f5f5f5", accent: "#e06d53", badge: "五金" },
  // 8 vertical signs (bottom half: 8 cols x 1 row of 256x1024)
  { title: "清补凉老店", sub: "椰奶冰沙", bg: "#9e2a22", fg: "#fff3d1", accent: "#f0b443" },
  { title: "抱罗粉·海南粉", sub: "老字号", bg: "#1c4a3c", fg: "#f7f3e8", accent: "#d9a441" },
  { title: "椰子鸡海鲜", sub: "活海鲜", bg: "#163b5c", fg: "#ffffff", accent: "#4cc2d9" },
  { title: "兴隆咖啡茶楼", sub: "老爸茶", bg: "#3b2c25", fg: "#f2e5cf", accent: "#c79352" },
  { title: "热带水果批发", sub: "现切现寄", bg: "#2b5c2f", fg: "#fffbe6", accent: "#f5c242" },
  { title: "海湾大药房", sub: "健康药店", bg: "#1b5e3f", fg: "#ffffff", accent: "#8ce0b0" },
  { title: "三亚湾潜泳", sub: "沙滩用品", bg: "#1b4f78", fg: "#fff7e8", accent: "#ffb84d" },
  { title: "文昌鸡饭店", sub: "海南名菜", bg: "#7d291e", fg: "#fcefd7", accent: "#e8a838" },
];

const BROWSER_SCRIPT = () => {
  function seeded(seed) {
    let s = seed >>> 0;
    return () => {
      s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }

  function weatherCanvas(ctx, w, h, seed, grimeStrength = 0.16) {
    const r = seeded(seed);
    // Subtle sun fade + rain streak grime
    for (let i = 0; i < Math.floor((w * h) / 650); i++) {
      const x = r() * w;
      const y = r() * h;
      const rw = 2 + r() * 8;
      const rh = 4 + r() * 26;
      ctx.fillStyle = r() < 0.5 ? `rgba(255,250,240,${(r() * 0.06).toFixed(3)})` : `rgba(28,24,20,${(r() * grimeStrength).toFixed(3)})`;
      ctx.fillRect(x, y, rw, rh);
    }
  }

  // 1. Signage Atlas (2048x2048) Albedo + Emissive
  window.genSignage = (specs) => {
    const cAlb = document.createElement("canvas");
    cAlb.width = 2048; cAlb.height = 2048;
    const ctx = cAlb.getContext("2d");

    const cEm = document.createElement("canvas");
    cEm.width = 2048; cEm.height = 2048;
    const ectx = cEm.getContext("2d");
    ectx.fillStyle = "#000000";
    ectx.fillRect(0, 0, 2048, 2048);

    // Top half: 16 horizontal signs (4x4, each 512x256)
    for (let i = 0; i < 16; i++) {
      const sp = specs[i];
      const col = i % 4;
      const row = Math.floor(i / 4);
      const x = col * 512;
      const y = row * 256;

      // Outer brushed metal lightbox frame
      ctx.fillStyle = "#2d3238";
      ctx.fillRect(x, y, 512, 256);
      ctx.fillStyle = sp.bg;
      ctx.fillRect(x + 12, y + 12, 488, 232);

      // Decorative inner rule
      ctx.strokeStyle = sp.accent;
      ctx.lineWidth = 4;
      ctx.strokeRect(x + 20, y + 20, 472, 216);

      // Badge pill on left
      ctx.fillStyle = sp.accent;
      ctx.fillRect(x + 32, y + 40, 82, 42);
      ctx.fillStyle = "#1a1815";
      ctx.font = "bold 22px 'PingFang SC', 'Hiragino Sans GB', sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(sp.badge || "三亚", x + 73, y + 61);

      // Main Chinese title
      ctx.fillStyle = sp.fg;
      ctx.font = "900 46px 'PingFang SC', 'Hiragino Sans GB', 'STHeiti', sans-serif";
      ctx.textAlign = "left";
      ctx.fillText(sp.title, x + 128, y + 88);

      // Subtitle
      ctx.fillStyle = sp.accent;
      ctx.font = "600 23px 'PingFang SC', 'Hiragino Sans GB', sans-serif";
      ctx.fillText(sp.sub, x + 36, y + 178);

      // Emissive lightbox face (darker frame, warm/colored backlit panel)
      ectx.fillStyle = sp.bg;
      ectx.globalAlpha = 0.42;
      ectx.fillRect(x + 16, y + 16, 480, 224);
      ectx.globalAlpha = 1.0;
      ectx.fillStyle = sp.fg;
      ectx.font = "900 46px 'PingFang SC', 'Hiragino Sans GB', 'STHeiti', sans-serif";
      ectx.textAlign = "left";
      ectx.textBaseline = "middle";
      ectx.fillText(sp.title, x + 128, y + 88);
      ectx.fillStyle = sp.accent;
      ectx.font = "600 23px 'PingFang SC', 'Hiragino Sans GB', sans-serif";
      ectx.fillText(sp.sub, x + 36, y + 178);

      weatherCanvas(ctx, 512, 256, 100 + i, 0.14);
    }

    // Bottom half: 8 vertical signs (8x1, each 256x1024)
    for (let j = 0; j < 8; j++) {
      const sp = specs[16 + j];
      const x = j * 256;
      const y = 1024;
      ctx.fillStyle = "#2d3238";
      ctx.fillRect(x, y, 256, 1024);
      ctx.fillStyle = sp.bg;
      ctx.fillRect(x + 14, y + 14, 228, 996);
      ctx.strokeStyle = sp.accent;
      ctx.lineWidth = 4;
      ctx.strokeRect(x + 22, y + 22, 212, 980);

      // Vertical Chinese characters
      const chars = Array.from(sp.title);
      ctx.fillStyle = sp.fg;
      ctx.font = "900 84px 'PingFang SC', 'Hiragino Sans GB', sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      const startY = y + 140;
      const stepY = Math.min(115, 720 / Math.max(1, chars.length));
      chars.forEach((ch, idx) => {
        ctx.fillText(ch, x + 128, startY + idx * stepY);
      });

      ctx.fillStyle = sp.accent;
      ctx.font = "bold 32px 'PingFang SC', sans-serif";
      ctx.fillText(sp.sub, x + 128, y + 935);

      // Emissive
      ectx.fillStyle = sp.bg;
      ectx.globalAlpha = 0.35;
      ectx.fillRect(x + 18, y + 18, 220, 988);
      ectx.globalAlpha = 1.0;
      ectx.fillStyle = sp.fg;
      ectx.font = "900 84px 'PingFang SC', 'Hiragino Sans GB', sans-serif";
      ectx.textAlign = "center";
      ectx.textBaseline = "middle";
      chars.forEach((ch, idx) => {
        ectx.fillText(ch, x + 128, startY + idx * stepY);
      });
    }
    weatherCanvas(ctx, 2048, 2048, 777, 0.10);
    return { alb: cAlb.toDataURL("image/png"), em: cEm.toDataURL("image/png") };
  };

  // 2. Storefront Atlas (2048x1024: 4 cols x 3 rows = 12 bays of 512x341)
  window.genStorefront = () => {
    const cAlb = document.createElement("canvas");
    cAlb.width = 2048; cAlb.height = 1024;
    const ctx = cAlb.getContext("2d");

    const cEm = document.createElement("canvas");
    cEm.width = 2048; cEm.height = 1024;
    const ectx = cEm.getContext("2d");
    ectx.fillStyle = "#000";
    ectx.fillRect(0, 0, 2048, 1024);

    const r = seeded(303);
    const tilePalette = ["#9b8d7c", "#7d8882", "#a89882", "#76695e"];
    for (let idx = 0; idx < 12; idx++) {
      const col = idx % 4;
      const row = Math.floor(idx / 4);
      const x = col * 512;
      const y = row * 341;
      const w = 512;
      const h = 341;

      // Side pilasters & tiled wainscoting
      ctx.fillStyle = tilePalette[idx % tilePalette.length];
      ctx.fillRect(x, y, w, h);

      // Recessed shop opening
      const ox = x + 36;
      const oy = y + 22;
      const ow = w - 72;
      const oh = h - 22;

      const isClosedShutter = idx % 4 === 3;
      const isHalfOpen = idx % 3 === 1;

      // Interior warm-lit backdrop
      const grad = ctx.createLinearGradient(ox, oy, ox, oy + oh);
      grad.addColorStop(0, "#3b3026");
      grad.addColorStop(0.55, "#5c4a38");
      grad.addColorStop(1, "#2a221c");
      ctx.fillStyle = grad;
      ctx.fillRect(ox, oy, ow, oh);

      // Shelves & warm goods silhouette inside glass shop
      if (!isClosedShutter) {
        for (let sy = oy + 58; sy < oy + oh - 40; sy += 46) {
          ctx.fillStyle = "#8a7052";
          ctx.fillRect(ox + 22, sy, ow - 44, 6);
          for (let sx = ox + 30; sx < ox + ow - 45; sx += 24) {
            ctx.fillStyle = ["#c94a38", "#e6b44c", "#4b9178", "#d9d2c5"][Math.floor(r() * 4)];
            ctx.fillRect(sx, sy - 22 - r() * 10, 14, 22 + r() * 10);
          }
        }
        // Glass door mullions
        ctx.strokeStyle = "#2b3036";
        ctx.lineWidth = 8;
        ctx.strokeRect(ox + 6, oy + 6, ow - 12, oh - 10);
        ctx.beginPath();
        ctx.moveTo(ox + ow * 0.5, oy + 6);
        ctx.lineTo(ox + ow * 0.5, oy + oh);
        ctx.stroke();

        // Warm interior emissive for dusk/night
        ectx.fillStyle = idx % 2 === 0 ? "#ffd89b" : "#ffe7c2";
        ectx.globalAlpha = 0.65;
        ectx.fillRect(ox + 10, oy + 10, ow - 20, oh - 20);
        ectx.globalAlpha = 1.0;
      }

      // Corrugated steel roller shutter (full or half-rolled at top)
      const shutterH = isClosedShutter ? oh : (isHalfOpen ? 92 : 42);
      ctx.fillStyle = "#7a8086";
      ctx.fillRect(ox, oy, ow, shutterH);
      for (let sy = oy + 4; sy < oy + shutterH; sy += 10) {
        ctx.fillStyle = "rgba(255,255,255,0.16)";
        ctx.fillRect(ox, sy, ow, 3);
        ctx.fillStyle = "rgba(0,0,0,0.22)";
        ctx.fillRect(ox, sy + 5, ow, 3);
      }
      if (isClosedShutter) {
        ectx.fillStyle = "#000";
        ectx.fillRect(ox, oy, ow, oh);
      } else {
        ectx.fillStyle = "#000";
        ectx.fillRect(ox, oy, ow, shutterH);
      }

      // Threshold step grime
      ctx.fillStyle = "rgba(35,32,28,0.38)";
      ctx.fillRect(x, y + h - 18, w, 18);
    }
    weatherCanvas(ctx, 2048, 1024, 909, 0.14);
    return { alb: cAlb.toDataURL("image/png"), em: cEm.toDataURL("image/png") };
  };

  // 3. Calibrated LOD1 Warm Sanya Facade Atlas (2048x1024 WebP)
  window.genLod1Atlas = () => {
    const cAlb = document.createElement("canvas");
    cAlb.width = 2048; cAlb.height = 1024;
    const ctx = cAlb.getContext("2d");

    const cEm = document.createElement("canvas");
    cEm.width = 2048; cEm.height = 1024;
    const ectx = cEm.getContext("2d");
    ectx.fillStyle = "#000";
    ectx.fillRect(0, 0, 2048, 1024);

    // 4 architectural strips horizontally (each 512x1024: Qilou / Selfbuilt / Midrise Hotel / Seaview Tower)
    const wallColors = ["#d9d0c1", "#d4b89c", "#e4dfd4", "#ece9e1"];
    const r = seeded(505);
    for (let col = 0; col < 4; col++) {
      const x = col * 512;
      ctx.fillStyle = wallColors[col];
      ctx.fillRect(x, 0, 512, 1024);

      const floors = col === 0 ? 4 : (col === 1 ? 6 : (col === 2 ? 10 : 16));
      const bays = col === 0 ? 4 : 4;
      const fh = 1024 / floors;
      const bw = 512 / bays;

      for (let f = 0; f < floors; f++) {
        const fy = 1024 - (f + 1) * fh;
        // Horizontal concrete slab band
        ctx.fillStyle = col === 3 ? "#f5f3ee" : "#c7beb0";
        ctx.fillRect(x, fy, 512, Math.max(4, fh * 0.14));

        for (let b = 0; b < bays; b++) {
          const bx = x + b * bw;
          // Recessed window + balcony shadow
          const wx = bx + bw * 0.16;
          const wy = fy + fh * 0.22;
          const ww = bw * 0.68;
          const wh = fh * 0.56;
          ctx.fillStyle = "#2b3b47";
          ctx.fillRect(wx, wy, ww, wh);
          // Window highlight reflection + balcony railing bars
          ctx.fillStyle = "rgba(155,195,220,0.34)";
          ctx.fillRect(wx + 3, wy + 3, ww - 6, wh * 0.65);

          // Night-lit windows (warm 2700K / 4000K in ~38% of apartments)
          if (r() < 0.38) {
            ectx.fillStyle = r() < 0.7 ? "#ffcf86" : "#fff1d0";
            ectx.fillRect(wx + 2, wy + 2, ww - 4, wh - 4);
          }

          if (col >= 2) {
            // White vertical balcony railing
            ctx.fillStyle = "#e8e6e0";
            ctx.fillRect(wx - 4, wy + wh * 0.56, ww + 8, Math.max(2, fh * 0.06));
          }
        }
      }
    }
    weatherCanvas(ctx, 2048, 1024, 606, 0.08);
    return {
      alb: cAlb.toDataURL("image/webp", 0.88),
      em: cEm.toDataURL("image/webp", 0.88),
    };
  };

  // 4. Botanical Alpha-Cutout Foliage Clusters (Banyan, Terminalia, Fern/Bougainvillea)
  window.genFoliageCluster = (mode) => {
    const N = 1024;
    const cAlb = document.createElement("canvas");
    cAlb.width = N; cAlb.height = N;
    const ctx = cAlb.getContext("2d");
    ctx.clearRect(0, 0, N, N);

    const cNrm = document.createElement("canvas");
    cNrm.width = N; cNrm.height = N;
    const nctx = cNrm.getContext("2d");
    nctx.fillStyle = "rgb(128,128,255)";
    nctx.fillRect(0, 0, N, N);

    const r = seeded(mode === "banyan" ? 111 : mode === "terminalia" ? 222 : 333);

    function drawLeaf(cx, cy, len, wid, angle, color, veinColor) {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(angle);
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.bezierCurveTo(len * 0.32, -wid, len * 0.75, -wid * 0.72, len, 0);
      ctx.bezierCurveTo(len * 0.75, wid * 0.72, len * 0.32, wid, 0, 0);
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.fill();
      ctx.strokeStyle = veinColor;
      ctx.lineWidth = Math.max(1.5, wid * 0.09);
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(len * 0.92, 0);
      ctx.stroke();
      ctx.restore();

      nctx.save();
      nctx.translate(cx, cy);
      nctx.rotate(angle);
      const nx = Math.round(128 + Math.cos(angle) * 35);
      const ny = Math.round(128 + Math.sin(angle) * 35);
      nctx.fillStyle = `rgb(${nx},${ny},240)`;
      nctx.beginPath();
      nctx.ellipse(len * 0.5, 0, len * 0.48, wid * 0.7, 0, 0, Math.PI * 2);
      nctx.fill();
      nctx.restore();
    }

    if (mode === "banyan") {
      // Twigs radiating from bottom-center + dense glossy tropical Ficus microcarpa leaves
      const count = 210;
      ctx.strokeStyle = "#4e3e2f";
      ctx.lineWidth = 6;
      for (let b = 0; b < 9; b++) {
        ctx.beginPath();
        ctx.moveTo(512, 920);
        const ex = 160 + (b / 8) * 704 + (r() - 0.5) * 60;
        const ey = 160 + r() * 440;
        ctx.quadraticCurveTo(512 + (ex - 512) * 0.4, 640, ex, ey);
        ctx.stroke();
      }
      for (let i = 0; i < count; i++) {
        const ang = r() * Math.PI * 2;
        const rad = Math.sqrt(r()) * 410;
        const lx = 512 + Math.cos(ang) * rad * 1.05;
        const ly = 500 + Math.sin(ang) * rad * 0.92;
        const len = 68 + r() * 58;
        const wid = len * (0.34 + r() * 0.12);
        const shade = Math.floor(r() * 45);
        const col = `rgb(${44 + shade},${98 + shade},${34 + Math.floor(shade * 0.4)})`;
        drawLeaf(lx, ly, len, wid, ang + (r() - 0.5) * 1.1, col, "rgba(130,175,90,0.45)");
      }
    } else if (mode === "terminalia") {
      // Tiered horizontal radiating whorls of small delicate Terminalia mantaly leaves with twigs
      ctx.strokeStyle = "#544535";
      ctx.lineWidth = 4;
      for (let w = 0; w < 34; w++) {
        const cx = 140 + r() * 744;
        const cy = 140 + r() * 744;
        ctx.beginPath();
        ctx.moveTo(512, 860);
        ctx.lineTo(cx, cy);
        ctx.stroke();
        const leavesInRosette = 18;
        for (let k = 0; k < leavesInRosette; k++) {
          const a = (k / leavesInRosette) * Math.PI * 2 + r() * 0.25;
          const len = 48 + r() * 40;
          const wid = len * 0.24;
          const s = Math.floor(r() * 42);
          const col = `rgb(${58 + s},${118 + s},${42 + Math.floor(s * 0.5)})`;
          drawLeaf(cx, cy, len, wid, a, col, "rgba(165,205,115,0.45)");
        }
      }
    } else {
      // Left half (x < 512): Tropical Fern fronds; Right half (x >= 512): Bougainvillea shrub w/ magenta bracts
      // Ferns
      for (let f = 0; f < 56; f++) {
        const bx = 256 + (r() - 0.5) * 200;
        const by = 560 + (r() - 0.5) * 260;
        const a = -Math.PI * 0.5 + (r() - 0.5) * 2.5;
        const len = 100 + r() * 95;
        const s = Math.floor(r() * 36);
        drawLeaf(bx, by, len, len * 0.22, a, `rgb(${44 + s},${114 + s},${36 + s * 0.3})`, "rgba(145,195,95,0.5)");
      }
      // Bougainvillea twigs + dense green leaves + vibrant magenta/coral flower clusters
      ctx.strokeStyle = "#4d3b2c";
      ctx.lineWidth = 4;
      for (let t = 0; t < 10; t++) {
        ctx.beginPath();
        ctx.moveTo(768, 920);
        ctx.quadraticCurveTo(768 + (r() - 0.5) * 160, 620, 768 + (r() - 0.5) * 320, 180 + r() * 420);
        ctx.stroke();
      }
      for (let i = 0; i < 230; i++) {
        const ang = r() * Math.PI * 2;
        const rad = Math.sqrt(r()) * 210;
        const bx = 768 + Math.cos(ang) * rad * 0.92;
        const by = 530 + Math.sin(ang) * rad * 1.65;
        const a = r() * Math.PI * 2;
        const isFlower = r() < 0.44;
        const len = isFlower ? 42 + r() * 28 : 54 + r() * 34;
        const col = isFlower
          ? (r() < 0.75 ? `rgb(${204 + Math.floor(r() * 42)},${38 + Math.floor(r() * 35)},${116 + Math.floor(r() * 45)})` : "#e85d75")
          : `rgb(${40 + Math.floor(r() * 34)},${96 + Math.floor(r() * 34)},${32 + Math.floor(r() * 18)})`;
        drawLeaf(bx, by, len, len * 0.36, a, col, "rgba(255,215,230,0.35)");
      }
    }
    return { alb: cAlb.toDataURL("image/png"), nrm: cNrm.toDataURL("image/png") };
  };

  // 5. Fissured Tropical Banyan/Almond Bark w/ Base Limewash (512x1024)
  window.genBark = () => {
    const W = 512, H = 1024;
    const cAlb = document.createElement("canvas");
    cAlb.width = W; cAlb.height = H;
    const ctx = cAlb.getContext("2d");

    const cNrm = document.createElement("canvas");
    cNrm.width = W; cNrm.height = H;
    const nctx = cNrm.getContext("2d");

    ctx.fillStyle = "#6c5d4e";
    ctx.fillRect(0, 0, W, H);
    nctx.fillStyle = "rgb(128,128,255)";
    nctx.fillRect(0, 0, W, H);

    const r = seeded(808);
    for (let i = 0; i < 650; i++) {
      const x = r() * W;
      const y = r() * H;
      const bw = 3 + r() * 12;
      const bh = 25 + r() * 95;
      const shade = Math.floor(-24 + r() * 48);
      ctx.fillStyle = `rgb(${106 + shade},${92 + shade},${78 + shade})`;
      ctx.fillRect(x, y, bw, bh);
      const nx = Math.max(40, Math.min(216, 128 + shade * 2));
      nctx.fillStyle = `rgb(${nx},128,235)`;
      nctx.fillRect(x, y, bw, bh);
    }

    // Pure fissured tropical bark (no baked white band so branches never repeat limewash;
    // base limewash is applied via vertex-color/height gradient in Blender & Three.js)
    return { alb: cAlb.toDataURL("image/png"), nrm: cNrm.toDataURL("image/png") };
  };
};

function saveDataUrl(dataUrl, outPath) {
  const b64 = dataUrl.split(",")[1];
  fs.writeFileSync(outPath, Buffer.from(b64, "base64"));
}

async function main() {
  fs.mkdirSync(TEX_DIR, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage();
    await page.setContent("<!doctype html><html><body></body></html>");
    await page.addScriptTag({ content: `(${BROWSER_SCRIPT.toString()})();` });

    const sign = await page.evaluate((s) => window.genSignage(s), SIGN_SPECS);
    saveDataUrl(sign.alb, path.join(TEX_DIR, "signage_atlas_albedo.png"));
    saveDataUrl(sign.em, path.join(TEX_DIR, "signage_atlas_emissive.png"));

    const sf = await page.evaluate(() => window.genStorefront());
    saveDataUrl(sf.alb, path.join(TEX_DIR, "storefront_atlas_albedo.png"));
    saveDataUrl(sf.em, path.join(TEX_DIR, "storefront_atlas_emissive.png"));

    const lod1 = await page.evaluate(() => window.genLod1Atlas());
    saveDataUrl(lod1.alb, path.join(TEX_DIR, "lod1_facade_atlas_albedo.webp"));
    saveDataUrl(lod1.em, path.join(TEX_DIR, "lod1_facade_atlas_emissive.webp"));

    for (const mode of ["banyan", "terminalia", "shrub_fern_bougainvillea"]) {
      const res = await page.evaluate((m) => window.genFoliageCluster(m), mode);
      const prefix = mode === "shrub_fern_bougainvillea" ? "shrub_fern_bougainvillea" : `${mode}_leaf_cluster`;
      saveDataUrl(res.alb, path.join(TEX_DIR, `${prefix}_albedo.png`));
      saveDataUrl(res.nrm, path.join(TEX_DIR, `${prefix}_normal.png`));
    }

    const bark = await page.evaluate(() => window.genBark());
    saveDataUrl(bark.alb, path.join(TEX_DIR, "banyan_bark_albedo.png"));
    saveDataUrl(bark.nrm, path.join(TEX_DIR, "banyan_bark_normal.png"));

    console.log("[gen_r2_textures.mjs] OK ->", TEX_DIR);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("[gen_r2_textures.mjs] ERROR:", err);
  process.exit(1);
});
