#!/usr/bin/env node
/**
 * CITY FORGE — Automated glTF/GLB Optimization Pipeline (Dedup + Weld + Quantize + Meshopt).
 *
 * Optimizes all exported GLBs in assets/glb/ using @gltf-transform/cli + meshoptimizer
 * and writes a complete size & compression report to data/processed/glb_optimization_report.json.
 */
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

const REPO_ROOT = path.resolve(import.meta.dirname, "../..");
const GLB_ROOT = path.join(REPO_ROOT, "assets/glb");
const REPORT_PATH = path.join(REPO_ROOT, "data/processed/glb_optimization_report.json");

function walk(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full, out);
    else if (entry.isFile() && entry.name.endsWith(".glb")) out.push(full);
  }
  return out;
}

const files = walk(GLB_ROOT).sort();
let totalRaw = 0;
let totalOpt = 0;
const entries = [];

console.log(`[OptimizeGLB] Optimizing ${files.length} GLB files with gltf-transform (meshopt + quantize + dedup)...`);

for (const file of files) {
  const rel = path.relative(REPO_ROOT, file);
  const rawBytes = fs.statSync(file).size;
  totalRaw += rawBytes;

  const tmpOut = file + ".opt.glb";
  try {
    execFileSync(
      "gltf-transform",
      ["optimize", file, tmpOut, "--compress", "meshopt", "--texture-compress", "false"],
      { stdio: "pipe", timeout: 45000 }
    );
    const optBytes = fs.statSync(tmpOut).size;
    if (optBytes > 256) {
      fs.renameSync(tmpOut, file);
      totalOpt += optBytes;
      const ratio = ((1 - optBytes / rawBytes) * 100).toFixed(1);
      entries.push({ file: rel, raw_bytes: rawBytes, opt_bytes: optBytes, saved_pct: Number(ratio), codec: "EXT_meshopt_compression" });
    } else {
      fs.unlinkSync(tmpOut);
      totalOpt += rawBytes;
      entries.push({ file: rel, raw_bytes: rawBytes, opt_bytes: rawBytes, saved_pct: 0, codec: "unmodified" });
    }
  } catch (err) {
    if (fs.existsSync(tmpOut)) fs.unlinkSync(tmpOut);
    totalOpt += rawBytes;
    console.warn(`  [WARN] Skipped ${rel}: ${err.message.slice(0, 120)}`);
    entries.push({ file: rel, raw_bytes: rawBytes, opt_bytes: rawBytes, saved_pct: 0, codec: "raw" });
  }
}

const summary = {
  total_files: files.length,
  total_raw_mb: Number((totalRaw / 1e6).toFixed(2)),
  total_opt_mb: Number((totalOpt / 1e6).toFixed(2)),
  total_saved_pct: Number(((1 - totalOpt / Math.max(1, totalRaw)) * 100).toFixed(1)),
  entries,
};

fs.writeFileSync(REPORT_PATH, JSON.stringify(summary, null, 2));
console.log(
  `[OptimizeGLB] Done! ${files.length} GLBs: ${summary.total_raw_mb} MB -> ${summary.total_opt_mb} MB (saved ${summary.total_saved_pct}%)`
);
