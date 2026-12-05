#!/usr/bin/env python3
"""
CITY FORGE V3 — Build, Export & Clay+PBR Verify All 12 Sanya Building Archetypes (Variant A + B, LOD0/1/2 + Collision).
"""
import sys
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import bpy
from mathutils import Vector
from PIL import Image, ImageDraw
from city_forge.config import BLEND_DIR, GLB_DIR, RENDERS_DIR
from city_forge.materials import build_core_material_library
from city_forge.buildings.archetypes_v3 import ARCHETYPE_CATALOG, build_archetype_v3
from city_forge.pipeline.build_all import (
    clear_scene,
    get_or_make_collection,
    link_only,
    export_objects_glb,
    save_blend,
    count_tris,
)
from city_forge.pipeline.render_qa import configure_cycles, setup_tropical_world, set_camera


def obj_dims(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)]


def main():
    clear_scene()
    core_mats = build_core_material_library()
    col_a = get_or_make_collection("Archetypes_V3_Standard")
    col_b = get_or_make_collection("Archetypes_V3_VariantB")
    col_lods = get_or_make_collection("Archetypes_V3_LODs")

    out_dir = GLB_DIR / "archetypes"
    col_dir = GLB_DIR / "collision"
    out_dir.mkdir(parents=True, exist_ok=True)
    col_dir.mkdir(parents=True, exist_ok=True)

    manifest = []
    primary_objs = []

    for idx, (cid, label, group, _) in enumerate(ARCHETYPE_CATALOG):
        # Standard Variant A (LOD0/1/2 + Collision)
        o0 = build_archetype_v3(cid, core_mats, variant="A", lod=0)
        link_only(o0, col_a)
        o0.location = (0, 0, 0)
        bpy.context.view_layer.update()
        dims = obj_dims(o0)
        t0 = count_tris(o0)
        o0.asset_mark()
        o0.asset_data.description = f"{label} ({group}) — {dims[0]}x{dims[1]}x{dims[2]}m"
        export_objects_glb([o0], out_dir / f"{cid}_lod0.glb")

        o1 = build_archetype_v3(cid, core_mats, variant="A", lod=1)
        link_only(o1, col_lods)
        t1 = count_tris(o1)
        export_objects_glb([o1], out_dir / f"{cid}_lod1.glb")
        bpy.data.objects.remove(o1, do_unlink=True)

        o2 = build_archetype_v3(cid, core_mats, variant="A", lod=2)
        link_only(o2, col_lods)
        t2 = count_tris(o2)
        export_objects_glb([o2], out_dir / f"{cid}_lod2.glb")
        bpy.data.objects.remove(o2, do_unlink=True)

        oc = build_archetype_v3(cid, core_mats, variant="A", lod=-1)
        link_only(oc, col_lods)
        tc = count_tris(oc)
        export_objects_glb([oc], col_dir / f"{cid}_col.glb")
        bpy.data.objects.remove(oc, do_unlink=True)

        # Structural Variant B (LOD0 + LOD1)
        ob0 = build_archetype_v3(cid, core_mats, variant="B", lod=0)
        link_only(ob0, col_b)
        tb0 = count_tris(ob0)
        ob0.asset_mark()
        export_objects_glb([ob0], out_dir / f"{cid}_varB_lod0.glb")

        # Arrange cleanly in 4x3 exhibition park inside .blend!
        row = idx // 4
        col_i = idx % 4
        o0.location = ((col_i - 1.5) * 44.0, (row - 1.0) * 42.0, 0.0)
        ob0.location = ((col_i - 1.5) * 44.0, (row - 1.0) * 42.0 + 18.0, 0.0)
        primary_objs.append((cid, label, o0, dims))

        manifest.append({
            "id": cid,
            "name": label,
            "group": group,
            "dimensions_m": dims,
            "tris": {"lod0": t0, "lod1": t1, "lod2": t2, "col": tc, "varB_lod0": tb0},
            "glb_lod0": f"assets/glb/archetypes/{cid}_lod0.glb",
            "glb_lod1": f"assets/glb/archetypes/{cid}_lod1.glb",
            "glb_lod2": f"assets/glb/archetypes/{cid}_lod2.glb",
            "glb_col": f"assets/glb/collision/{cid}_col.glb",
            "glb_varB": f"assets/glb/archetypes/{cid}_varB_lod0.glb",
            "blend": "assets/blend/sanya_archetypes_v3.blend",
        })
        print(f"[Archetype V3] {cid:26s} | LOD0:{t0:6d} LOD1:{t1:5d} LOD2:{t2:4d} VarB:{tb0:6d} | {dims[0]}x{dims[1]}x{dims[2]}m")

    col_b.hide_viewport = True
    col_b.hide_render = True
    save_blend(BLEND_DIR / "sanya_archetypes_v3.blend")
    (out_dir / "archetypes_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))

    # Render clean studio 4x3 grid of ALL 12 archetypes (individually framed close-ups, PBR + Pure White Clay!)
    bpy.ops.mesh.primitive_plane_add(size=1200, location=(0, 0, -0.02))
    gnd = bpy.context.active_object
    gmat = bpy.data.materials.new("ArchStudioGround")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.34, 0.36, 0.38, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    gnd.data.materials.append(gmat)
    link_only(gnd, col_a)

    configure_cycles(480, 340, samples=10)
    setup_tropical_world("tropical_sunny", sun_elev_deg=38, sun_az_deg=138, sun_energy=4.2)

    clay_mat = bpy.data.materials.new("V3_ArchClay")
    clay_mat.use_nodes = True
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.78, 0.78, 0.78, 1.0)
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    # Hide all other objects when rendering each individual building portrait for crystal-clear QA!
    pbr_imgs = []
    clay_imgs = []
    for idx, (cid, label, o0, dims) in enumerate(primary_objs):
        for _, _, other, _ in primary_objs:
            other.hide_render = (other != o0)
        cx, cy, cz = o0.location.x, o0.location.y, dims[2] * 0.48
        rad = max(dims[0], dims[1], dims[2]) * 1.48
        cam_pos = (cx - rad * 0.65, cy - rad * 1.12, max(4.5, dims[2] * 0.56))
        set_camera(cam_pos, (cx, cy, cz), lens=36.0)

        # PBR render
        bpy.context.scene.view_layers[0].material_override = None
        p_pbr = f"/tmp/arch_pbr_{idx}.png"
        bpy.context.scene.render.filepath = p_pbr
        bpy.ops.render.render(write_still=True)
        pbr_imgs.append((f"{idx+1:02d}. {cid.replace('arch_', '')} ({dims[2]:.0f}m)", p_pbr))

        # Pure White Clay render
        bpy.context.scene.view_layers[0].material_override = clay_mat
        p_clay = f"/tmp/arch_clay_{idx}.png"
        bpy.context.scene.render.filepath = p_clay
        bpy.ops.render.render(write_still=True)
        clay_imgs.append((f"{idx+1:02d}. {cid.replace('arch_', '')} [CLAY]", p_clay))

    # Compose 4x3 PBR sheet AND 4x3 Pure White Clay sheet!
    for imgs, out_name in (
        (pbr_imgs, "v3_12_archetypes_pbr.png"),
        (clay_imgs, "v3_12_archetypes_clay.png"),
    ):
        canvas = Image.new("RGB", (1920, 1092), (16, 20, 26))
        draw = ImageDraw.Draw(canvas)
        for idx, (lbl, pth) in enumerate(imgs):
            r, c = idx // 4, idx % 4
            x, y = c * 480, r * 364 + 24
            im = Image.open(pth).convert("RGB").resize((480, 340))
            canvas.paste(im, (x, y))
            draw.rectangle([x, y - 24, x + 480, y], fill=(22, 28, 36))
            draw.text((x + 8, y - 18), lbl, fill=(240, 244, 248))
        out_p = RENDERS_DIR / out_name
        canvas.save(out_p)
        print(f"[DONE] Saved {out_p}")


if __name__ == "__main__":
    main()
