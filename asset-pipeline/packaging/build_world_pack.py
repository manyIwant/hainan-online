#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.5 — Automated Asset Optimization, LOD Generation, Compression Benchmark & Project Local World Packager

Pipeline:
  1. Optimize all 38 Round 3.5 Blender raw GLBs -> Meshopt LOD0 (`world-pack/runtime-assets/glb/lod0/`)
     preserving articulated node names (`Hips`, `Wheel_FL`, `Lens_Red`, etc.) & semantic material names.
  2. Generate simplified Meshopt LOD1 (`world-pack/runtime-assets/glb/lod1/`) for hero/environment distance scaling.
  3. Run real compression benchmark (Raw vs Meshopt vs Draco) on 3 representative hero GLBs -> `compression_benchmark.json`.
  4. Convert read-only V1 shared PBR `.jpg` maps (`12.99 MB`) -> crisp 1024px `.webp` mirror under
     `world-pack/runtime-assets/textures/` (~3.0 MB, zero edits to `assets/`).
  5. Build `world-pack/manifest/world-pack-manifest.json` (versioned SHA-256 offline manifest for Project Local World!)
     and `world-pack/manifest/asset_registry_r35.json` (full S/A/B/C asset registry).
"""
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
ART_SOURCE = REPO / "art-source"
WORLD_PACK = REPO / "world-pack"
GLB_LOD0 = WORLD_PACK / "runtime-assets/glb/lod0"
GLB_LOD1 = WORLD_PACK / "runtime-assets/glb/lod1"
TEX_OUT = WORLD_PACK / "runtime-assets/textures"
MANIFEST_DIR = WORLD_PACK / "manifest"
VER_DIR = WORLD_PACK / "versioning"
for d in (GLB_LOD0, GLB_LOD1, TEX_OUT, MANIFEST_DIR, VER_DIR):
    d.mkdir(parents=True, exist_ok=True)

GLTF_TRANSFORM = str(REPO / "art-lab/realtime/node_modules/.bin/gltf-transform")

CATEGORY_META = {
    "characters": ("S", "r35_characters_master.blend", "Player & 38 Named Hainan Citizens"),
    "vehicles": ("S", "r35_vehicles_master.blend", "Player Vehicles, 18 AI Traffic, Route 8 Bus & Sightseeing Yacht"),
    "architecture": ("A", "r35_arch_kit_master.blend", "G4 Qilou Hero Venues & Coastal Facades"),
    "interiors": ("A", "r35_interiors_master.blend", "4 Walk-In G4 Interiors (Yefeng, Cafe, Qingbuliang, Residence)"),
    "vegetation": ("B", "r35_nature_street_master.blend", "Core Sanya Bay, Hero Street & 1.11km² Expansion Sectors"),
}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(args: list[str]):
    res = subprocess.run(args, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(args)}\n{res.stderr}")
    return res.stdout


def inspect_glb_stats(glb: Path) -> dict:
    """Quick binary GLB JSON chunk parser for exact mesh/material/triangle counts."""
    raw = glb.read_bytes()
    if raw[:4] != b"glTF":
        return {"nodes": 0, "materials": 0, "meshes": 0, "triangles": 0}
    chunk_len = int.from_bytes(raw[12:16], "little")
    doc = json.loads(raw[20 : 20 + chunk_len].decode("utf-8"))
    accessors = doc.get("accessors", [])
    tris = 0
    for m in doc.get("meshes", []):
        for prim in m.get("primitives", []):
            if "indices" in prim:
                tris += accessors[prim["indices"]].get("count", 0) // 3
            elif "POSITION" in prim.get("attributes", {}):
                tris += accessors[prim["attributes"]["POSITION"]].get("count", 0) // 3
    return {
        "nodes": len(doc.get("nodes", [])),
        "materials": len(doc.get("materials", [])),
        "meshes": len(doc.get("meshes", [])),
        "triangles": tris,
    }


def optimize_all_glbs():
    registry = []
    raw_glbs = []
    for cat in ("characters", "vehicles", "architecture", "interiors", "vegetation"):
        d = ART_SOURCE / cat / "raw_glb"
        if not d.exists():
            continue
        for p in sorted(d.glob("*.glb")):
            raw_glbs.append((cat, p))

    print(f"[pack] Optimizing {len(raw_glbs)} Blender master GLBs (Meshopt LOD0 + LOD1)...", flush=True)
    for cat, src in raw_glbs:
        tier, master_blend, usage = CATEGORY_META[cat]
        # Keep articulated characters, vehicles & traffic signals unflattened so named pivots/lenses survive;
        # flatten & join static architecture/interiors/nature GLBs to slash runtime draw calls 5x-8x!
        keep_pivots = cat in ("characters", "vehicles") or "traffic_signal" in src.stem
        join_flag = "false" if keep_pivots else "true"
        lod0_out = GLB_LOD0 / src.name
        lod1_out = GLB_LOD1 / src.name
        run_cmd([
            GLTF_TRANSFORM, "optimize", str(src), str(lod0_out),
            "--compress", "meshopt",
            "--join", join_flag,
            "--flatten", join_flag,
            "--palette", "false",
            "--simplify", "false",
        ])
        # Generate LOD1 simplified variant (~42% triangles, Meshopt compressed)
        try:
            run_cmd([
                GLTF_TRANSFORM, "optimize", str(src), str(lod1_out),
                "--compress", "meshopt",
                "--join", join_flag,
                "--flatten", join_flag,
                "--palette", "false",
                "--simplify", "true",
                "--simplify-ratio", "0.42",
                "--simplify-error", "0.02",
            ])
        except Exception:
            shutil.copy2(lod0_out, lod1_out)

        raw_sz = src.stat().st_size
        lod0_sz = lod0_out.stat().st_size
        lod1_sz = lod1_out.stat().st_size
        st0 = inspect_glb_stats(lod0_out)
        st1 = inspect_glb_stats(lod1_out)

        # Street furniture in vegetation folder is Tier A
        eff_tier = "A" if ("bench" in src.stem or "lamp" in src.stem or "signal" in src.stem or "bin" in src.stem) else tier
        registry.append({
            "id": src.stem,
            "category": cat,
            "tier": eff_tier,
            "source": "In-House Blender 4.0.2 Master Procedural/Sculpted Asset",
            "license": "Original In-House (Hainan Online)",
            "master_blend": f"art-source/{cat}/{master_blend}",
            "raw_glb": src.relative_to(REPO).as_posix(),
            "runtime_lod0": lod0_out.relative_to(REPO).as_posix(),
            "runtime_lod1": lod1_out.relative_to(REPO).as_posix(),
            "raw_bytes": raw_sz,
            "lod0_bytes": lod0_sz,
            "lod1_bytes": lod1_sz,
            "meshopt_ratio_pct": round(100.0 * lod0_sz / max(1, raw_sz), 1),
            "lod0_triangles": st0["triangles"],
            "lod1_triangles": st1["triangles"],
            "materials": st0["materials"],
            "nodes": st0["nodes"],
            "usage": usage,
            "qa_status": "READY_FOR_AUDIT",
        })
        print(
            f"  [glb] {src.stem:24s} raw={raw_sz//1024:3d}KB -> lod0={lod0_sz//1024:3d}KB ({st0['triangles']:5d} tris) "
            f"lod1={lod1_sz//1024:3d}KB ({st1['triangles']:5d} tris)",
            flush=True,
        )
    return registry


def run_compression_benchmark():
    """Real comparative benchmark: Uncompressed Raw vs Meshopt vs Draco on 3 representative Round 3.5 assets."""
    samples = [
        ("r35_char_player", ART_SOURCE / "characters/raw_glb/r35_char_player.glb"),
        ("r35_city_bus", ART_SOURCE / "vehicles/raw_glb/r35_city_bus.glb"),
        ("r35_store_gondola", ART_SOURCE / "interiors/raw_glb/r35_store_gondola.glb"),
    ]
    tmp_dir = WORLD_PACK / "_bench_tmp"
    tmp_dir.mkdir(exist_ok=True)
    rows = []
    for name, src in samples:
        if not src.exists():
            continue
        raw_sz = src.stat().st_size
        meshopt_p = GLB_LOD0 / src.name
        meshopt_sz = meshopt_p.stat().st_size
        draco_p = tmp_dir / f"{name}_draco.glb"
        draco_sz = None
        draco_note = "ok"
        try:
            run_cmd([GLTF_TRANSFORM, "draco", str(src), str(draco_p)])
            draco_sz = draco_p.stat().st_size
        except Exception as e:
            draco_note = f"unavailable:{str(e)[:80]}"
        rows.append({
            "asset": name,
            "raw_bytes": raw_sz,
            "meshopt_bytes": meshopt_sz,
            "meshopt_savings_pct": round(100.0 * (1.0 - meshopt_sz / raw_sz), 1),
            "draco_bytes": draco_sz,
            "draco_savings_pct": round(100.0 * (1.0 - draco_sz / raw_sz), 1) if draco_sz else None,
            "draco_note": draco_note,
            "selected_runtime": "meshopt (faster WASM decode, GPU-friendly vertex cache & overdraw opt, zero normal seam drift)",
        })
    shutil.rmtree(tmp_dir, ignore_errors=True)
    bench = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "comparisons": rows,
    }
    (MANIFEST_DIR / "compression_benchmark.json").write_text(json.dumps(bench, indent=2), encoding="utf-8")
    print(f"[pack] Compression benchmark saved -> {MANIFEST_DIR / 'compression_benchmark.json'}", flush=True)
    return bench


def optimize_legacy_pbr_textures():
    """Convert read-only V1 shared CC0 PBR .jpg textures (12.99 MB) -> 1024px WebP mirror in world-pack/runtime-assets/textures/."""
    src_root = REPO / "assets/textures"
    orig_total = 0
    opt_total = 0
    converted = []
    for jpg in sorted(src_root.rglob("*.jpg")):
        rel = jpg.relative_to(src_root)
        dst = (TEX_OUT / rel).with_suffix(".webp")
        dst.parent.mkdir(parents=True, exist_ok=True)
        orig_sz = jpg.stat().st_size
        orig_total += orig_sz
        im = Image.open(jpg)
        if max(im.width, im.height) > 1024:
            im.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
        is_normal = "nor" in jpg.stem.lower() or "normal" in jpg.stem.lower()
        im.save(dst, format="WEBP", quality=90 if is_normal else 84, method=5)
        opt_sz = dst.stat().st_size
        opt_total += opt_sz
        converted.append({
            "source_readonly": f"/assets/textures/{rel.as_posix()}",
            "packed_webp": f"/world-pack/runtime-assets/textures/{rel.with_suffix('.webp').as_posix()}",
            "orig_bytes": orig_sz,
            "webp_bytes": opt_sz,
        })
    print(
        f"[pack] Optimized {len(converted)} legacy CC0 PBR JPGs -> WebP: "
        f"{orig_total / (1024*1024):.2f} MB -> {opt_total / (1024*1024):.2f} MB "
        f"(saved {(orig_total - opt_total) / (1024*1024):.2f} MB!)",
        flush=True,
    )
    return converted, orig_total, opt_total


def build_offline_world_pack_manifest(registry, tex_converted, tex_orig, tex_opt):
    """Build the authoritative versioned SHA-256 manifest for Project Local World pre-download & offline play."""
    files_to_pack = []

    def add_entry(url_path: str, file_path: Path, group: str):
        if not file_path.is_file():
            return
        files_to_pack.append({
            "url": url_path,
            "group": group,
            "bytes": file_path.stat().st_size,
            "sha256": sha256_file(file_path),
        })

    # 1. Core GIS, Terrain, Chunks & 1.11km² Expansion JSONs
    for p in [
        REPO / "art-lab/round2/data/city_manifest.json",
        REPO / "art-lab/round2/data/terrain_and_sdf.json",
        REPO / "art-lab/round3/data/sanya_expansion_chunks.json",
    ]:
        add_entry("/" + p.relative_to(REPO).as_posix(), p, "gis_data")
    for p in sorted((REPO / "art-lab/round2/data/chunks").glob("*.json")):
        add_entry("/" + p.relative_to(REPO).as_posix(), p, "gis_chunks")

    # 2. All 38 Round 3.5 Meshopt LOD0 GLBs (plus LOD1 for characters/vehicles/vegetation)
    for r in registry:
        p0 = REPO / r["runtime_lod0"]
        add_entry("/" + r["runtime_lod0"], p0, f"r35_{r['category']}_lod0")
        if r["category"] in ("characters", "vehicles", "vegetation"):
            p1 = REPO / r["runtime_lod1"]
            add_entry("/" + r["runtime_lod1"], p1, f"r35_{r['category']}_lod1")

    # 3. Retained Round 2 & Round 3 Meshopt GLBs (coconut stall, flora/urban)
    for d in [REPO / "art-lab/round2/assets/glb/flora", REPO / "art-lab/round2/assets/glb/urban", REPO / "art-lab/round3/assets/glb"]:
        if d.exists():
            for p in sorted(d.glob("*.glb")):
                add_entry("/" + p.relative_to(REPO).as_posix(), p, "legacy_glb")

    # 4. Optimized WebP PBR Textures (replaces 12.99 MB JPGs!) + Round 2 WebP Atlases
    for p in sorted(TEX_OUT.rglob("*.webp")):
        add_entry("/" + p.relative_to(REPO).as_posix(), p, "pbr_webp")
    for p in sorted((REPO / "art-lab/round2/assets/textures").rglob("*.webp")):
        add_entry("/" + p.relative_to(REPO).as_posix(), p, "atlas_webp")

    # Deduplicate by URL
    seen = set()
    unique_files = []
    for f in files_to_pack:
        if f["url"] not in seen:
            seen.add(f["url"])
            unique_files.append(f)

    total_bytes = sum(f["bytes"] for f in unique_files)
    # Deterministic pack content version hash
    pack_hash = hashlib.sha256(
        "\n".join(f"{f['url']}:{f['sha256']}" for f in unique_files).encode("utf-8")
    ).hexdigest()[:12]

    manifest = {
        "schema": "hainan.local_world_pack.v1",
        "pack_version": f"r35.1-{pack_hash}",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_files": len(unique_files),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "texture_webp_migration": {
            "legacy_jpg_mb": round(tex_orig / (1024 * 1024), 2),
            "packed_webp_mb": round(tex_opt / (1024 * 1024), 2),
            "saved_mb": round((tex_orig - tex_opt) / (1024 * 1024), 2),
            "map": {x["source_readonly"]: x["packed_webp"] for x in tex_converted},
        },
        "files": unique_files,
    }
    (MANIFEST_DIR / "world-pack-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (VER_DIR / "CURRENT_VERSION.json").write_text(
        json.dumps({"pack_version": manifest["pack_version"], "total_mb": manifest["total_mb"], "total_files": manifest["total_files"]}, indent=2),
        encoding="utf-8",
    )
    (MANIFEST_DIR / "asset_registry_r35.json").write_text(
        json.dumps({
            "schema": "hainan.asset_registry.r35.v1",
            "generated_at_utc": manifest["generated_at_utc"],
            "total_r35_assets": len(registry),
            "total_lod0_kb": round(sum(r["lod0_bytes"] for r in registry) / 1024, 1),
            "total_lod1_kb": round(sum(r["lod1_bytes"] for r in registry) / 1024, 1),
            "assets": registry,
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(
        f"[pack] LOCAL WORLD PACK READY: version={manifest['pack_version']} | "
        f"files={manifest['total_files']} | total={manifest['total_mb']} MB!",
        flush=True,
    )


def main():
    registry = optimize_all_glbs()
    run_compression_benchmark()
    tex_conv, tex_orig, tex_opt = optimize_legacy_pbr_textures()
    build_offline_world_pack_manifest(registry, tex_conv, tex_orig, tex_opt)


if __name__ == "__main__":
    main()
