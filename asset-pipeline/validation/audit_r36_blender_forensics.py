#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.6 — Independent Blender 4.0.2 & GLB Asset Forensics Auditor

Independently opens all 5 `.blend` master files under `art-source/` and inspects all 38
sculpted asset triples (raw GLB, LOD0 Meshopt, LOD1 Meshopt) to measure:
  - Openability & editable object hierarchy (MESH / EMPTY / ARMATURE / modifier counts)
  - Real skeletal skinning presence (ARMATURE objects, ARMATURE modifiers, vertex groups)
  - Real UV map coverage (% of meshes with valid UV layers)
  - Real PBR image texture usage vs flat scalar Principled BSDF colors
  - Mesh hygiene (duplicate vertices within 1e-4m, degenerate faces, non-manifold edges)
  - Exact byte/SHA-256 parity against `world-pack/manifest/world-pack-manifest.json`
"""

from __future__ import annotations

import hashlib
import json
import struct
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import kdtree

REPO_ROOT = Path(__file__).resolve().parents[2]
ART_SOURCE = REPO_ROOT / "art-source"
WORLD_PACK = REPO_ROOT / "world-pack"
OUT_JSON = REPO_ROOT / "art-lab/review/round36/baseline/blender_forensics_report.json"

MASTER_BLENDS = [
    "art-source/characters/r35_characters_master.blend",
    "art-source/vehicles/r35_vehicles_master.blend",
    "art-source/architecture/r35_arch_kit_master.blend",
    "art-source/interiors/r35_interiors_master.blend",
    "art-source/vegetation/r35_nature_street_master.blend",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_glb_json(p: Path) -> dict:
    """Parse GLB JSON chunk directly without trusting registry metadata."""
    data = p.read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        return {"valid_glb": False, "error": "Invalid glTF magic"}
    version, total_len = struct.unpack("<II", data[4:12])
    chunk_len, chunk_type = struct.unpack("<II", data[12:20])
    if chunk_type != 0x4E4F534A:
        return {"valid_glb": False, "error": "Missing JSON chunk"}
    gltf = json.loads(data[20 : 20 + chunk_len].decode("utf-8"))
    meshes = gltf.get("meshes", [])
    accessors = gltf.get("accessors", [])
    skins = gltf.get("skins", [])
    animations = gltf.get("animations", [])
    images = gltf.get("images", [])
    textures = gltf.get("textures", [])
    materials = gltf.get("materials", [])
    nodes = gltf.get("nodes", [])
    extensions_used = gltf.get("extensionsUsed", [])

    total_tris = 0
    total_verts = 0
    prim_count = 0
    prims_with_uv = 0
    prims_with_normal = 0
    prims_with_joints = 0
    for m in meshes:
        for prim in m.get("primitives", []):
            prim_count += 1
            attrs = prim.get("attributes", {})
            if "TEXCOORD_0" in attrs:
                prims_with_uv += 1
            if "NORMAL" in attrs:
                prims_with_normal += 1
            if "JOINTS_0" in attrs and "WEIGHTS_0" in attrs:
                prims_with_joints += 1
            if "POSITION" in attrs:
                total_verts += accessors[attrs["POSITION"]].get("count", 0)
            if "indices" in prim:
                total_tris += accessors[prim["indices"]].get("count", 0) // 3
            elif "POSITION" in attrs:
                total_tris += accessors[attrs["POSITION"]].get("count", 0) // 3

    mats_with_textures = 0
    for mat in materials:
        pbr = mat.get("pbrMetallicRoughness", {})
        if (
            "baseColorTexture" in pbr
            or "metallicRoughnessTexture" in pbr
            or "normalTexture" in mat
            or "emissiveTexture" in mat
        ):
            mats_with_textures += 1

    return {
        "valid_glb": True,
        "bytes": len(data),
        "sha256": sha256_file(p),
        "nodes": len(nodes),
        "meshes": len(meshes),
        "primitives": prim_count,
        "triangles": total_tris,
        "vertices": total_verts,
        "prims_with_uv": prims_with_uv,
        "prims_with_normal": prims_with_normal,
        "prims_with_skin_joints": prims_with_joints,
        "skins": len(skins),
        "animations": len(animations),
        "materials": len(materials),
        "materials_with_image_textures": mats_with_textures,
        "images": len(images),
        "textures": len(textures),
        "extensions_used": extensions_used,
    }


def inspect_blend(rel_path: str) -> dict:
    full_path = REPO_ROOT / rel_path
    if not full_path.exists():
        return {"path": rel_path, "exists": False}

    bpy.ops.wm.open_mainfile(filepath=str(full_path))

    obj_types: dict[str, int] = {}
    mesh_objs = []
    armature_objs = []
    total_verts = 0
    total_tris = 0
    meshes_with_uv = 0
    meshes_with_vertex_groups = 0
    meshes_with_armature_mod = 0
    total_dup_verts = 0
    total_zero_area_faces = 0
    total_non_manifold_edges = 0
    modifiers_used: dict[str, int] = {}

    for o in bpy.data.objects:
        obj_types[o.type] = obj_types.get(o.type, 0) + 1
        if o.type == "ARMATURE":
            armature_objs.append(o.name)
        for mod in o.modifiers:
            modifiers_used[mod.type] = modifiers_used.get(mod.type, 0) + 1
            if mod.type == "ARMATURE":
                meshes_with_armature_mod += 1
        if o.type == "MESH" and o.data:
            mesh_objs.append(o)
            me = o.data
            if len(me.uv_layers) > 0:
                meshes_with_uv += 1
            if len(o.vertex_groups) > 0:
                meshes_with_vertex_groups += 1

            bm = bmesh.new()
            bm.from_mesh(me)
            bm.verts.ensure_lookup_table()
            bm.faces.ensure_lookup_table()
            bm.edges.ensure_lookup_table()

            vcount = len(bm.verts)
            total_verts += vcount
            for f in bm.faces:
                total_tris += max(0, len(f.verts) - 2)
                if f.calc_area() < 1e-8:
                    total_zero_area_faces += 1
            for e in bm.edges:
                if not e.is_manifold:
                    total_non_manifold_edges += 1

            # Check duplicate vertices within 0.0001m via KDTree
            if vcount > 1:
                kd = kdtree.KDTree(vcount)
                for idx, v in enumerate(bm.verts):
                    kd.insert(v.co, idx)
                kd.balance()
                seen_dups = set()
                for idx, v in enumerate(bm.verts):
                    if idx in seen_dups:
                        continue
                    co_list = kd.find_range(v.co, 0.0001)
                    if len(co_list) > 1:
                        for _, found_idx, _ in co_list[1:]:
                            seen_dups.add(found_idx)
                total_dup_verts += len(seen_dups)
            bm.free()

    # Check material texture usage in the .blend
    mats_total = len(bpy.data.materials)
    mats_with_image_tex = 0
    mats_with_procedural_tex = 0
    mats_pure_scalar = 0
    for mat in bpy.data.materials:
        has_img = False
        has_proc = False
        if mat.use_nodes and mat.node_tree:
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE":
                    has_img = True
                elif n.type.startswith("TEX_"):
                    has_proc = True
        if has_img:
            mats_with_image_tex += 1
        elif has_proc:
            mats_with_procedural_tex += 1
        else:
            mats_pure_scalar += 1

    return {
        "path": rel_path,
        "exists": True,
        "bytes": full_path.stat().st_size,
        "mb": round(full_path.stat().st_size / (1024 * 1024), 2),
        "opened_cleanly": True,
        "object_counts_by_type": obj_types,
        "mesh_count": len(mesh_objs),
        "armature_count": len(armature_objs),
        "meshes_with_uv": meshes_with_uv,
        "uv_coverage_pct": round(100.0 * meshes_with_uv / max(1, len(mesh_objs)), 1),
        "meshes_with_vertex_groups": meshes_with_vertex_groups,
        "meshes_with_armature_modifier": meshes_with_armature_mod,
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "duplicate_vertices_1e4m": total_dup_verts,
        "zero_area_faces": total_zero_area_faces,
        "non_manifold_edges": total_non_manifold_edges,
        "modifiers_present": modifiers_used,
        "materials_total": mats_total,
        "materials_with_image_textures": mats_with_image_tex,
        "materials_with_procedural_textures": mats_with_procedural_tex,
        "materials_pure_scalar_bsdf": mats_pure_scalar,
        "embedded_images": len(bpy.data.images),
        "actions_animations": len(bpy.data.actions),
    }


def main() -> None:
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    print("[R36-Forensics] Auditing 5 .blend masters...", flush=True)
    blend_reports = []
    for rel in MASTER_BLENDS:
        rep = inspect_blend(rel)
        blend_reports.append(rep)
        print(
            f"  [blend] {Path(rel).name:32s} meshes={rep.get('mesh_count',0):3d} armatures={rep.get('armature_count',0)} "
            f"uv={rep.get('uv_coverage_pct',0):5.1f}% imgMats={rep.get('materials_with_image_textures',0)}/{rep.get('materials_total',0)} "
            f"dupV={rep.get('duplicate_vertices_1e4m',0)} nonManifold={rep.get('non_manifold_edges',0)}",
            flush=True,
        )

    print("[R36-Forensics] Auditing all 38 raw/LOD0/LOD1 GLBs + SHA-256 manifest parity...", flush=True)
    manifest = json.loads((WORLD_PACK / "manifest/world-pack-manifest.json").read_text(encoding="utf-8"))
    manifest_by_url = {f["url"]: f for f in manifest["files"]}
    reg = json.loads((WORLD_PACK / "manifest/asset_registry_r35.json").read_text(encoding="utf-8"))

    glb_reports = []
    hash_mismatches = 0
    for a in reg["assets"]:
        aid = a["id"]
        raw_p = REPO_ROOT / a["raw_glb"]
        l0_p = REPO_ROOT / a["runtime_lod0"]
        l1_p = REPO_ROOT / a["runtime_lod1"]
        raw_i = inspect_glb_json(raw_p) if raw_p.exists() else {"valid_glb": False}
        l0_i = inspect_glb_json(l0_p) if l0_p.exists() else {"valid_glb": False}
        l1_i = inspect_glb_json(l1_p) if l1_p.exists() else {"valid_glb": False}

        l0_url = "/" + a["runtime_lod0"]
        l1_url = "/" + a["runtime_lod1"]
        l0_match = manifest_by_url.get(l0_url, {}).get("sha256") == l0_i.get("sha256")
        l1_match = manifest_by_url.get(l1_url, {}).get("sha256") == l1_i.get("sha256")
        if not (l0_match and l1_match):
            hash_mismatches += 1

        tri_reduction_pct = round(
            100.0 * (1.0 - l1_i.get("triangles", 0) / max(1, l0_i.get("triangles", 1))), 1
        )
        glb_reports.append(
            {
                "id": aid,
                "category": a["category"],
                "raw": raw_i,
                "lod0": l0_i,
                "lod1": l1_i,
                "manifest_sha256_match_lod0": l0_match,
                "manifest_sha256_match_lod1": l1_match,
                "lod1_tri_reduction_pct": tri_reduction_pct,
            }
        )

    # Summary statistics
    total_l0_prims = sum(g["lod0"].get("primitives", 0) for g in glb_reports)
    total_l0_uv_prims = sum(g["lod0"].get("prims_with_uv", 0) for g in glb_reports)
    total_l0_skins = sum(g["lod0"].get("skins", 0) for g in glb_reports)
    total_l0_anims = sum(g["lod0"].get("animations", 0) for g in glb_reports)
    total_l0_imgs = sum(g["lod0"].get("images", 0) for g in glb_reports)
    total_l0_mats = sum(g["lod0"].get("materials", 0) for g in glb_reports)
    total_l0_tex_mats = sum(g["lod0"].get("materials_with_image_textures", 0) for g in glb_reports)

    out = {
        "audit": "Round 3.6 Project Authenticity — Blender & GLB Forensics",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "summary": {
            "master_blends_checked": len(blend_reports),
            "master_blends_opened_cleanly": sum(1 for b in blend_reports if b.get("opened_cleanly")),
            "total_armatures_in_blends": sum(b.get("armature_count", 0) for b in blend_reports),
            "total_actions_in_blends": sum(b.get("actions_animations", 0) for b in blend_reports),
            "total_embedded_images_in_blends": sum(b.get("embedded_images", 0) for b in blend_reports),
            "total_glb_assets": len(glb_reports),
            "manifest_sha256_mismatches": hash_mismatches,
            "lod0_total_primitives": total_l0_prims,
            "lod0_primitives_with_uv": total_l0_uv_prims,
            "lod0_uv_pct": round(100.0 * total_l0_uv_prims / max(1, total_l0_prims), 1),
            "lod0_total_skins": total_l0_skins,
            "lod0_total_animations": total_l0_anims,
            "lod0_total_images": total_l0_imgs,
            "lod0_total_materials": total_l0_mats,
            "lod0_materials_with_image_textures": total_l0_tex_mats,
            "lod0_materials_pure_scalar_pct": round(100.0 * (1.0 - total_l0_tex_mats / max(1, total_l0_mats)), 1),
        },
        "master_blends": blend_reports,
        "glb_assets": glb_reports,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[R36-Forensics] SUMMARY: {json.dumps(out['summary'], indent=2)}", flush=True)


if __name__ == "__main__":
    main()
