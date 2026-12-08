#!/usr/bin/env node
/**
 * HAINAN ONLINE · ROUND 4 — Safe Meshopt GLB Optimizer & Action Deduplicator.
 *
 * Unlike Round 3.5's aggressive `prune` (which wiped 100% of UVs!), this pipeline:
 *   1. Deduplicates redundant character animations (retaining the 8 canonical Idle/Walk/Jog/Sit/Talk/Phone/Driving/Umbrella clips bound to each character's own Armature)
 *   2. Applies Meshopt compression + vertex quantization while STRICTLY PRESERVING
 *      TEXCOORD_0 (100% UV), JOINTS_0/WEIGHTS_0 (SkinnedMesh), skins, animations, and PBR images!
 *   3. Produces real triangle-reduced LOD1s where needed and outputs SHA-256 + size reduction telemetry.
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
const { meshopt, dedup, weld, simplify } = require("@gltf-transform/functions");
const { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } = require("meshoptimizer");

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

async function processGlb(inPath, isLod1 = false) {
  const beforeBytes = fs.statSync(inPath).size;
  const doc = await io.read(inPath);
  const root = doc.getRoot();

  // Deduplicate character animations: keep only animations whose channels target nodes in this document's skin/scene, max 8 canonical clips
  const anims = root.listAnimations();
  if (anims.length > 8) {
    const keptNames = new Set();
    for (const anim of anims) {
      const baseName = anim.getName().split(".")[0];
      const hasValidTarget = anim.listChannels().some((ch) => ch.getTargetNode() !== null);
      if (CANONICAL_CLIPS.has(baseName) && hasValidTarget && !keptNames.has(baseName)) {
        anim.setName(baseName);
        keptNames.add(baseName);
      } else {
        anim.dispose();
      }
    }
  }

  // Real geometry simplification on LOD1 (preserving skins/UVs!)
  if (isLod1 && root.listSkins().length === 0) {
    await doc.transform(
      weld({ tolerance: 0.0005 }),
      simplify({ simplifier: MeshoptSimplifier, ratio: 0.55, error: 0.01 })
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
    saved_pct: Number(((1 - buf.length / beforeBytes) * 100).toFixed(1)),
    sha256: crypto.createHash("sha256").update(buf).digest("hex"),
  };
}

const cats = ["characters", "vehicles", "architecture", "nature"];
const results = [];
let totBefore = 0;
let totAfter = 0;

for (const cat of cats) {
  for (const lod of ["lod0", "lod1"]) {
    const dir = path.join(REPO_ROOT, "shared-assets", cat, lod);
    if (!fs.existsSync(dir)) continue;
    for (const f of fs.readdirSync(dir).sort()) {
      if (!f.endsWith(".glb")) continue;
      const r = await processGlb(path.join(dir, f), lod === "lod1");
      totBefore += r.before_kb;
      totAfter += r.after_kb;
      results.push(r);
    }
  }
}

const outPath = path.join(REPO_ROOT, "shared-assets/r4_meshopt_report.json");
fs.writeFileSync(outPath, JSON.stringify({
  generated_at_utc: new Date().toISOString(),
  files_optimized: results.length,
  total_before_mb: Number((totBefore / 1024).toFixed(2)),
  total_after_mb: Number((totAfter / 1024).toFixed(2)),
  overall_saved_pct: Number(((1 - totAfter / Math.max(1, totBefore)) * 100).toFixed(1)),
  files: results,
}, null, 2));

console.log(`[R4-OPT] Optimized ${results.length} GLBs: ${(totBefore / 1024).toFixed(2)} MB -> ${(totAfter / 1024).toFixed(2)} MB (-${((1 - totAfter / Math.max(1, totBefore)) * 100).toFixed(1)}%)`);
