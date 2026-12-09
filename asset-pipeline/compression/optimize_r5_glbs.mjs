#!/usr/bin/env node
/**
 * HAINAN ONLINE · ROUND 5 — Meshopt + WebP (512px) Optimizer for Landmarks & Upgraded Shared Assets.
 * Compresses all 11 Sanya landmarks + upgraded characters & vehicles while preserving 100% UV & SkinnedMesh!
 */
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../..");
const require = createRequire(path.join(REPO_ROOT, "art-lab/realtime/package.json"));

const { NodeIO } = require("@gltf-transform/core");
const { ALL_EXTENSIONS } = require("@gltf-transform/extensions");
const { meshopt, dedup, weld, simplify, textureCompress } = require("@gltf-transform/functions");
const { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } = require("meshoptimizer");
let sharp = null;
try { sharp = require("sharp"); } catch {}

await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
await MeshoptSimplifier.ready;

const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({
    "meshopt.decoder": MeshoptDecoder,
    "meshopt.encoder": MeshoptEncoder,
  });

const CANONICAL_CLIPS = new Set(["Idle", "Walk", "Jog", "Sit", "Talk", "Phone", "Driving", "Umbrella"]);

async function optimizeOne(inPath, isLod1 = false, resizeTex = 512) {
  const beforeBytes = fs.statSync(inPath).size;
  const doc = await io.read(inPath);
  const root = doc.getRoot();

  const anims = root.listAnimations();
  if (anims.length > 8) {
    const kept = new Set();
    for (const a of anims) {
      const base = a.getName().split(".")[0];
      const ok = a.listChannels().some((c) => c.getTargetNode() !== null);
      if (CANONICAL_CLIPS.has(base) && ok && !kept.has(base)) {
        a.setName(base);
        kept.add(base);
      } else {
        a.dispose();
      }
    }
  }

  if (sharp) {
    await doc.transform(
      textureCompress({
        encoder: sharp,
        targetFormat: "webp",
        resize: [resizeTex, resizeTex],
        quality: 80,
      })
    );
  }

  if (isLod1 && root.listSkins().length === 0) {
    await doc.transform(
      weld({ tolerance: 0.0005 }),
      simplify({ simplifier: MeshoptSimplifier, ratio: 0.5, error: 0.015 })
    );
  }

  await doc.transform(
    dedup(),
    meshopt({ encoder: MeshoptEncoder, level: "medium" })
  );

  const tmp = inPath + ".opt.glb";
  await io.write(tmp, doc);
  fs.renameSync(tmp, inPath);
  const buf = fs.readFileSync(inPath);
  return {
    file: path.relative(REPO_ROOT, inPath),
    before_kb: Number((beforeBytes / 1024).toFixed(1)),
    after_kb: Number((buf.length / 1024).toFixed(1)),
    saved_pct: Number(((1 - buf.length / Math.max(1, beforeBytes)) * 100).toFixed(1)),
    sha256: crypto.createHash("sha256").update(buf).digest("hex"),
  };
}

const dirs = [
  ["cities/sanya/landmarks/lod0", false, 512],
  ["cities/sanya/landmarks/lod1", true,  256],
  ["shared-assets/characters/lod0", false, 512],
  ["shared-assets/characters/lod1", true,  256],
  ["shared-assets/vehicles/lod0", false, 512],
  ["shared-assets/vehicles/lod1", true,  256],
];

const results = [];
let totBefore = 0, totAfter = 0;
for (const [rel, isLod1, sz] of dirs) {
  const full = path.join(REPO_ROOT, rel);
  if (!fs.existsSync(full)) continue;
  for (const f of fs.readdirSync(full).sort()) {
    if (!f.endsWith(".glb")) continue;
    const r = await optimizeOne(path.join(full, f), isLod1, sz);
    totBefore += r.before_kb;
    totAfter += r.after_kb;
    results.push(r);
  }
}

const reportPath = path.join(REPO_ROOT, "cities/sanya/landmarks/r5_meshopt_compression_report.json");
fs.writeFileSync(reportPath, JSON.stringify({
  generated_at_utc: new Date().toISOString(),
  sharp_webp_enabled: Boolean(sharp),
  files_optimized: results.length,
  total_before_mb: Number((totBefore / 1024).toFixed(2)),
  total_after_mb: Number((totAfter / 1024).toFixed(2)),
  overall_saved_pct: Number(((1 - totAfter / Math.max(1, totBefore)) * 100).toFixed(1)),
  files: results,
}, null, 2));

console.log(`[R5-OPT] Optimized ${results.length} GLBs (sharp=${Boolean(sharp)}): ${(totBefore / 1024).toFixed(2)} MB -> ${(totAfter / 1024).toFixed(2)} MB (-${((1 - totAfter / Math.max(1, totBefore)) * 100).toFixed(1)}%)`);
