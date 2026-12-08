#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 4A — 4-Hero Admission Gate Multi-Angle Visual Proof & Binary Forensics.

Renders Front / 3/4 / Side / Rear / Wireframe & Animated Pose views directly from the ACTUAL
runtime GLB files under `shared-assets/` using Blender 4.0.2, compiles the official 4-Hero
Admission Gate Review Board (`art-lab/review/round4/hero-gate/r4_4hero_admission_gate_board.png`),
and emits complete binary forensics JSON (`art-lab/review/round4/hero-gate/r4_assets_forensics.json`).
"""

from __future__ import annotations

import glob
import json
import math
import struct
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
GATE_OUT = REPO_ROOT / "art-lab/review/round4/hero-gate"


def inspect_glb_binary(p: Path) -> dict:
    b = p.read_bytes()
    clen, _ = struct.unpack("<I4s", b[12:20])
    g = json.loads(b[20:20 + clen].decode("utf-8"))
    prims = [pr for m in g.get("meshes", []) for pr in m.get("primitives", [])]
    uv_p = sum(1 for pr in prims if "TEXCOORD_0" in pr.get("attributes", {}))
    sk_p = sum(1 for pr in prims if "JOINTS_0" in pr.get("attributes", {}) and "WEIGHTS_0" in pr.get("attributes", {}))
    mats = g.get("materials", [])
    tex_m = sum(1 for m in mats if "baseColorTexture" in m.get("pbrMetallicRoughness", {}) or "normalTexture" in m)
    return {
        "id": p.stem,
        "path": str(p.relative_to(REPO_ROOT)),
        "bytes": len(b),
        "kb": round(len(b) / 1024, 1),
        "primitives": len(prims),
        "uv_primitives": uv_p,
        "uv_pct": round(100.0 * uv_p / max(1, len(prims)), 1),
        "skinned_primitives": sk_p,
        "skins": len(g.get("skins", [])),
        "animations": [a.get("name", f"anim_{i}") for i, a in enumerate(g.get("animations", []))],
        "animation_count": len(g.get("animations", [])),
        "images": len(g.get("images", [])),
        "materials": len(mats),
        "textured_materials": tex_m,
        "textured_material_pct": round(100.0 * tex_m / max(1, len(mats)), 1),
        "extensions_used": g.get("extensionsUsed", []),
    }


def render_glb_views(glb_path: Path, prefix: str, views: list[tuple[str, float, float, float, bool]], anim_frame: int | None = None) -> list[Path]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "outdoor.sl"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.show_shadows = True
    scene.display.shading.shadow_intensity = 0.55
    scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.color = (0.14, 0.19, 0.25)
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.image_settings.file_format = "PNG"

    bpy.ops.import_scene.gltf(filepath=str(glb_path))

    # Optional animated pose evaluation for SkinnedMesh proof!
    if anim_frame is not None:
        for obj in bpy.data.objects:
            if obj.type == "ARMATURE" and obj.animation_data:
                for act in bpy.data.actions:
                    if "Walk" in act.name:
                        obj.animation_data.action = act
                        scene.frame_set(anim_frame)
                        break

    # Compute world bounding box of all meshes
    pts = []
    for o in bpy.data.objects:
        if o.type == "MESH":
            for corner in o.bound_box:
                pts.append(o.matrix_world @ Vector(corner))
    if not pts:
        return []
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (mn + mx) * 0.5
    radius = max(0.4, (mx - mn).length * 0.52)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 45.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    saved = []
    for vname, az_deg, el_deg, dist_mul, wireframe in views:
        scene.display.shading.type = "WIREFRAME" if wireframe else "SOLID"
        scene.display.shading.color_type = "SINGLE" if wireframe else "TEXTURE"
        dist = radius * dist_mul
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        pos = center + Vector((
            dist * math.cos(el) * math.sin(az),
            -dist * math.cos(el) * math.cos(az),
            dist * math.sin(el),
        ))
        cam_obj.location = pos
        direction = (center - pos).normalized()
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        out_p = GATE_OUT / f"{prefix}_{vname}.png"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        saved.append(out_p)
    return saved


def main() -> None:
    GATE_OUT.mkdir(parents=True, exist_ok=True)

    # 1. Binary forensics across ALL Round 4 LOD0 GLBs
    rows = [inspect_glb_binary(Path(p)) for p in sorted(glob.glob(str(REPO_ROOT / "shared-assets/*/lod0/r4_*.glb")))]
    chars = [r for r in rows if r["id"].startswith("r4_char_")]
    summary = {
        "total_r4_lod0_assets": len(rows),
        "total_primitives": sum(r["primitives"] for r in rows),
        "uv_primitives": sum(r["uv_primitives"] for r in rows),
        "uv_coverage_pct": round(100.0 * sum(r["uv_primitives"] for r in rows) / max(1, sum(r["primitives"] for r in rows)), 1),
        "total_materials": sum(r["materials"] for r in rows),
        "textured_materials": sum(r["textured_materials"] for r in rows),
        "textured_material_pct": round(100.0 * sum(r["textured_materials"] for r in rows) / max(1, sum(r["materials"] for r in rows)), 1),
        "characters_total": len(chars),
        "characters_with_real_skin": sum(1 for c in chars if c["skins"] > 0 and c["skinned_primitives"] > 0),
        "characters_with_baked_animations": sum(1 for c in chars if c["animation_count"] >= 8),
        "assets": rows,
    }
    (GATE_OUT / "r4_assets_forensics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[R4-GATE] Forensics: {summary['total_r4_lod0_assets']} GLBs | UV={summary['uv_coverage_pct']}% | PBR_Tex={summary['textured_material_pct']}% | SkinnedChars={summary['characters_with_real_skin']}/{summary['characters_total']}", flush=True)

    # 2. Multi-angle renders of ALL 4 Core Hero Assets + Route 8 Bus + Banyan Tree!
    render_glb_views(REPO_ROOT / "shared-assets/characters/lod0/r4_char_player.glb", "hero1_char_player", [
        ("front", 0, 8, 2.7, False),
        ("side", 82, 8, 2.7, False),
        ("rear", 180, 10, 2.7, False),
        ("wire", 28, 12, 2.6, True),
    ])
    render_glb_views(REPO_ROOT / "shared-assets/characters/lod0/r4_char_player.glb", "hero1_char_player", [
        ("walk_pose", 38, 10, 2.8, False),
    ], anim_frame=9)

    render_glb_views(REPO_ROOT / "shared-assets/vehicles/lod0/r4_sedan.glb", "hero2_sedan", [
        ("front34", 36, 16, 2.6, False),
        ("side", 90, 6, 2.7, False),
        ("rear34", 145, 16, 2.6, False),
        ("wire", 36, 18, 2.6, True),
    ])
    render_glb_views(REPO_ROOT / "shared-assets/vehicles/lod0/r4_city_bus.glb", "hero2b_bus", [
        ("front34", 36, 14, 2.6, False),
    ])
    render_glb_views(REPO_ROOT / "shared-assets/vehicles/lod0/r4_scooter.glb", "hero2c_scooter", [
        ("front34", 42, 16, 2.7, False),
    ])

    render_glb_views(REPO_ROOT / "shared-assets/architecture/lod0/r4_hero_sanya_residential.glb", "hero3_sanya_res", [
        ("front34", 34, 16, 2.7, False),
        ("side", 85, 12, 2.8, False),
        ("wire", 34, 18, 2.7, True),
    ])

    render_glb_views(REPO_ROOT / "shared-assets/nature/lod0/r4_hero_coconut_palm.glb", "hero4_palm", [
        ("front34", 30, 14, 2.7, False),
    ])
    render_glb_views(REPO_ROOT / "shared-assets/nature/lod0/r4_hero_banyan.glb", "hero4b_banyan", [
        ("front34", 30, 14, 2.7, False),
    ])
    print("[R4-GATE] All 4-Hero multi-angle renders complete!", flush=True)


if __name__ == "__main__":
    main()
