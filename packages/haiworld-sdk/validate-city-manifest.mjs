#!/usr/bin/env node
/**
 * HAIWORLD SDK — Executable City Module Manifest & Asset Compliance Validator.
 *
 * Usage:
 *   node packages/haiworld-sdk/validate-city-manifest.mjs cities/sanya/city-manifest.json
 *   node packages/haiworld-sdk/validate-city-manifest.mjs examples/city-integration/test-harbor-city/city-manifest.json
 */

import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../..");

export function validateCityManifest(manifestPath) {
  const errors = [];
  const warnings = [];
  const absPath = path.resolve(manifestPath);
  if (!fs.existsSync(absPath)) {
    return { valid: false, errors: [`Manifest not found: ${absPath}`], warnings };
  }

  let m;
  try {
    m = JSON.parse(fs.readFileSync(absPath, "utf-8"));
  } catch (e) {
    return { valid: false, errors: [`Invalid JSON: ${e.message}`], warnings };
  }

  const requiredTop = [
    "schemaVersion", "cityId", "displayName", "moduleType", "authors", "dataSources",
    "license", "protocolVersion", "boundsWgs84", "geoOrigin", "elevationDatum",
    "worldPack", "indexes", "connectionNodes", "spawnPoints",
    "sharedAssetDependencies", "exclusiveAssets", "supportedFeatures",
    "saveVersion", "networkCapabilities", "minClientVersion", "manifestSha256",
  ];
  for (const k of requiredTop) {
    if (m[k] === undefined || m[k] === null) {
      errors.push(`Missing required top-level field: ${k}`);
    }
  }

  if (m.schemaVersion !== "haiworld.city-manifest/1.0") {
    errors.push(`Unsupported schemaVersion: ${m.schemaVersion}`);
  }
  if (!/^[a-z0-9][a-z0-9_-]{1,31}$/.test(String(m.cityId || ""))) {
    errors.push(`Invalid cityId format: ${m.cityId}`);
  }
  if (!["official_city", "partner_city", "synthetic_test_module"].includes(m.moduleType)) {
    errors.push(`Invalid moduleType: ${m.moduleType}`);
  }

  // Coordinate system invariants
  const go = m.geoOrigin || {};
  if (go.worldUp !== "+Y" || go.northAxis !== "-Z" || go.units !== "meters") {
    errors.push(`geoOrigin must enforce worldUp="+Y", northAxis="-Z", units="meters"`);
  }
  const b = m.boundsWgs84 || {};
  if (!(b.minLon < b.maxLon && b.minLat < b.maxLat)) {
    errors.push(`Invalid boundsWgs84: min must be strictly less than max`);
  }

  // Spawn points must fall inside declared city WGS84 bounds
  if (!Array.isArray(m.spawnPoints) || m.spawnPoints.length === 0) {
    errors.push("At least one spawnPoint is required");
  } else {
    let hasDefault = false;
    for (const sp of m.spawnPoints) {
      if (sp.default) hasDefault = true;
      const g = sp.geo || {};
      if (g.lon < b.minLon || g.lon > b.maxLon || g.lat < b.minLat || g.lat > b.maxLat) {
        errors.push(`SpawnPoint "${sp.id}" geo (${g.lat}, ${g.lon}) lies outside city boundsWgs84`);
      }
    }
    if (!hasDefault) warnings.push("No spawnPoint marked default: true");
  }

  // Connection nodes check
  if (!Array.isArray(m.connectionNodes) || m.connectionNodes.length === 0) {
    errors.push("At least one connectionNode is required for federation readiness");
  }

  // Verify data sources authenticity grades & licensing
  if (Array.isArray(m.dataSources)) {
    for (const ds of m.dataSources) {
      if (!["A", "B", "C", "D"].includes(ds.authenticityGrade)) {
        errors.push(`DataSource "${ds.id}" has invalid authenticityGrade: ${ds.authenticityGrade}`);
      }
      if (!ds.license) {
        errors.push(`DataSource "${ds.id}" missing license declaration`);
      }
    }
  }

  // Verify indexed files exist on disk (for official_city modules)
  if (m.moduleType === "official_city" && m.indexes) {
    for (const [k, rel] of Object.entries(m.indexes)) {
      const target = path.resolve(REPO_ROOT, String(rel));
      if (!fs.existsSync(target)) {
        errors.push(`Indexed file missing on disk (${k}): ${rel}`);
      }
    }
  }

  // Verify self-hash if finalized
  const copy = { ...m, manifestSha256: "PENDING_HASH" };
  const computed = crypto.createHash("sha256").update(JSON.stringify(copy)).digest("hex");
  if (m.manifestSha256 && m.manifestSha256 !== "PENDING_HASH" && m.manifestSha256 !== computed) {
    warnings.push(`manifestSha256 differs from canonical recomputed hash (stored=${m.manifestSha256.slice(0, 12)}, computed=${computed.slice(0, 12)})`);
  }

  return {
    valid: errors.length === 0,
    cityId: m.cityId,
    moduleType: m.moduleType,
    computedSha256: computed,
    errors,
    warnings,
  };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const targets = process.argv.slice(2);
  if (targets.length === 0) {
    console.error("Usage: node validate-city-manifest.mjs <path/to/city-manifest.json> [...]");
    process.exit(2);
  }
  let allOk = true;
  for (const t of targets) {
    const res = validateCityManifest(t);
    console.log(JSON.stringify({ file: t, ...res }, null, 2));
    if (!res.valid) allOk = false;
  }
  process.exit(allOk ? 0 : 1);
}
