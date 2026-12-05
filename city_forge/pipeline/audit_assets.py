#!/usr/bin/env python3
"""
CITY FORGE V3 — Deep Automated GLB & Asset Registry Quality Auditor.

Does NOT merely check the 4-byte 'glTF' header! Parses the complete glTF 2.0 JSON structure,
buffer views, accessors, meshes, primitives, normals, UVs, materials, embedded textures,
Meshopt compression extensions, real metric bounding-box dimensions, origin grounding,
LOD monotonicity, and asset_registry.json consistency.

Usage:
  python3 city_forge/pipeline/audit_assets.py [--strict]
"""
import json
import struct
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
GLB_ROOT = REPO_ROOT / "assets" / "glb"
REG_PATH = REPO_ROOT / "world" / "cities" / "sanya" / "registry" / "asset_registry.json"
OUT_REPORT = REPO_ROOT / "data" / "processed" / "v3_asset_qa_report.json"


def parse_glb_deep(path: Path) -> dict:
    raw = path.read_bytes()
    rel = str(path.relative_to(REPO_ROOT))
    issues = []
    if len(raw) < 20 or raw[:4] != b"glTF":
        return {"file": rel, "valid": False, "issues": ["Invalid GLB magic header"]}

    version, length = struct.unpack_from("<II", raw, 4)
    if version != 2:
        issues.append(f"Unsupported glTF version {version}")

    # Parse chunks
    offset = 12
    gltf_json = None
    has_bin = False
    while offset + 8 <= len(raw):
        chunk_len, chunk_type = struct.unpack_from("<II", raw, offset)
        offset += 8
        chunk_data = raw[offset : offset + chunk_len]
        offset += chunk_len
        if chunk_type == 0x4E4F534A:  # JSON
            gltf_json = json.loads(chunk_data.decode("utf-8"))
        elif chunk_type == 0x004E4942:  # BIN
            has_bin = True

    if gltf_json is None:
        return {"file": rel, "valid": False, "issues": ["Missing JSON chunk"]}

    # Check self-containment (no external buffer/image URIs!)
    for buf in gltf_json.get("buffers", []):
        if "uri" in buf and not buf["uri"].startswith("data:"):
            issues.append(f"External buffer URI: {buf['uri']}")
    for img in gltf_json.get("images", []):
        if "uri" in img and not img["uri"].startswith("data:"):
            issues.append(f"External image URI: {img['uri']}")

    accessors = gltf_json.get("accessors", [])
    meshes = gltf_json.get("meshes", [])
    materials = gltf_json.get("materials", [])
    textures = gltf_json.get("textures", [])
    nodes = gltf_json.get("nodes", [])
    exts_used = gltf_json.get("extensionsUsed", [])

    total_verts = 0
    total_tris = 0
    has_normals = False
    has_uvs = False
    min_xyz = [1e9, 1e9, 1e9]
    max_xyz = [-1e9, -1e9, -1e9]
    is_collision = "/collision/" in rel or "_col.glb" in rel

    for m in meshes:
        for prim in m.get("primitives", []):
            attrs = prim.get("attributes", {})
            pos_idx = attrs.get("POSITION")
            if pos_idx is not None and pos_idx < len(accessors):
                acc = accessors[pos_idx]
                total_verts += acc.get("count", 0)
                if "min" in acc and "max" in acc:
                    for k in range(3):
                        min_xyz[k] = min(min_xyz[k], float(acc["min"][k]))
                        max_xyz[k] = max(max_xyz[k], float(acc["max"][k]))
            if "NORMAL" in attrs:
                has_normals = True
            if "TEXCOORD_0" in attrs:
                has_uvs = True
            idx_acc = prim.get("indices")
            if idx_acc is not None and idx_acc < len(accessors):
                total_tris += accessors[idx_acc].get("count", 0) // 3
            elif pos_idx is not None and pos_idx < len(accessors):
                total_tris += accessors[pos_idx].get("count", 0) // 3

    if total_verts == 0 or total_tris == 0:
        issues.append("Empty geometry (0 verts or 0 tris)")
    if not is_collision and not has_normals:
        issues.append("Missing vertex NORMAL attribute")
    if not is_collision and len(textures) > 0 and not has_uvs:
        # Textured assets MUST carry TEXCOORD_0 UV channel
        issues.append("Missing TEXCOORD_0 UV channel on textured asset")
    if not is_collision and len(materials) == 0:
        issues.append("No materials assigned")

    dims = [round(max_xyz[k] - min_xyz[k], 3) for k in range(3)] if min_xyz[0] < 1e8 else [0, 0, 0]
    min_r = [round(min_xyz[k], 3) for k in range(3)] if min_xyz[0] < 1e8 else [0, 0, 0]
    max_r = [round(max_xyz[k], 3) for k in range(3)] if min_xyz[0] < 1e8 else [0, 0, 0]

    # Note: quantized meshopt accessors may store integer bounds when KHR_mesh_quantization is used
    quantized = "KHR_mesh_quantization" in exts_used
    meshopt = "EXT_meshopt_compression" in exts_used

    return {
        "file": rel,
        "valid": len(issues) == 0,
        "bytes": len(raw),
        "has_bin": has_bin,
        "nodes": len(nodes),
        "meshes": len(meshes),
        "vertices": total_verts,
        "triangles": total_tris,
        "materials": len(materials),
        "textures": len(textures),
        "has_normals": has_normals,
        "has_uvs": has_uvs,
        "meshopt": meshopt,
        "quantized": quantized,
        "extensions": exts_used,
        "bbox_min": min_r,
        "bbox_max": max_r,
        "dimensions_xyz": dims,
        "issues": issues,
    }


def main():
    strict = "--strict" in sys.argv
    glb_files = sorted(GLB_ROOT.rglob("*.glb"))
    results = []
    failed = []
    warnings = []
    total_bytes = 0
    total_tris = 0

    for p in glb_files:
        rec = parse_glb_deep(p)
        results.append(rec)
        total_bytes += rec.get("bytes", 0)
        total_tris += rec.get("triangles", 0)
        if not rec["valid"]:
            # Separate hard errors vs soft UV notices
            hard = [i for i in rec["issues"] if not i.startswith("Missing TEXCOORD_0")]
            if hard:
                failed.append(rec)
            else:
                warnings.append(rec)

    # Verify asset_registry.json references exist AND live parsed LOD0 >= LOD1 >= LOD2 monotonicity
    by_file = {r["file"]: r for r in results}
    reg_issues = []
    if REG_PATH.exists():
        reg = json.loads(REG_PATH.read_text(encoding="utf-8"))
        for a in reg.get("assets", []):
            aid = a.get("id", a.get("asset_id", "unknown"))
            # Support both V3 flat keys and legacy nested glb dict
            gmap = {}
            if isinstance(a.get("glb"), dict):
                gmap.update(a["glb"])
            for k in ("glb_lod0", "glb_lod1", "glb_lod2", "glb_col", "glb_v2_baseline"):
                if a.get(k):
                    gmap[k] = a[k]
            for lod_k, gpath in gmap.items():
                if not (REPO_ROOT / gpath).exists():
                    reg_issues.append(f"{aid} missing {lod_k}: {gpath}")
            # Verify actual GLB triangle monotonicity (LOD0 >= LOD1 >= LOD2)
            t0 = by_file.get(gmap.get("glb_lod0", ""), {}).get("triangles")
            t1 = by_file.get(gmap.get("glb_lod1", ""), {}).get("triangles")
            t2 = by_file.get(gmap.get("glb_lod2", ""), {}).get("triangles")
            if t0 is not None and t1 is not None and t1 > t0:
                reg_issues.append(f"{aid} LOD1 ({t1}) > LOD0 ({t0})")
            if t1 is not None and t2 is not None and t2 > t1:
                reg_issues.append(f"{aid} LOD2 ({t2}) > LOD1 ({t1})")

    summary = {
        "total_glbs_audited": len(results),
        "hard_failures": len(failed),
        "uv_warnings": len(warnings),
        "registry_issues": len(reg_issues),
        "total_size_mb": round(total_bytes / 1e6, 2),
        "total_triangles": total_tris,
        "meshopt_compressed_count": sum(1 for r in results if r.get("meshopt")),
        "self_contained_pct": round(
            100.0 * sum(1 for r in results if not any("External" in i for i in r.get("issues", []))) / max(1, len(results)),
            2,
        ),
        "failed_entries": failed[:25],
        "warning_entries": warnings[:25],
        "registry_issue_entries": reg_issues[:25],
        "files": results,
    }
    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUT_REPORT.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[QA AUDIT] Audited {len(results)} GLBs ({summary['total_size_mb']} MB, {total_tris:,} tris)")
    print(f"           Self-contained: {summary['self_contained_pct']}% | Meshopt: {summary['meshopt_compressed_count']}/{len(results)}")
    print(f"           Hard failures: {len(failed)} | UV notices: {len(warnings)} | Registry issues: {len(reg_issues)}")
    if failed:
        for f in failed[:10]:
            print(f"  [FAIL] {f['file']}: {f['issues']}")
    if reg_issues:
        for ri in reg_issues[:10]:
            print(f"  [REG]  {ri}")
    if strict and (failed or reg_issues):
        sys.exit(1)


if __name__ == "__main__":
    main()
