#!/usr/bin/env python3
"""
CITY FORGE V3 — Build, Export & Clay+PBR Verify All 10 Hainan Tropical Flora Species (LOD0/1/2 + Collision).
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
from city_forge.nature.flora_v3 import FLORA_V3_CATALOG, build_flora_species_v3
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
    col0 = get_or_make_collection("Flora_V3_LOD0")
    col_lods = get_or_make_collection("Flora_V3_LODs")

    out_dir = GLB_DIR / "flora_v3"
    col_dir = GLB_DIR / "collision"
    out_dir.mkdir(parents=True, exist_ok=True)
    col_dir.mkdir(parents=True, exist_ok=True)

    manifest = []
    primary_objs = []

    for idx, (cid, label, grp, _) in enumerate(FLORA_V3_CATALOG):
        o0 = build_flora_species_v3(cid, core_mats, lod=0)
        link_only(o0, col0)
        o0.location = (0, 0, 0)
        bpy.context.view_layer.update()
        dims = obj_dims(o0)
        t0 = count_tris(o0)
        o0.asset_mark()
        o0.asset_data.description = f"{label} ({grp}) — {dims[0]}x{dims[1]}x{dims[2]}m"
        export_objects_glb([o0], out_dir / f"{cid}_lod0.glb")

        o1 = build_flora_species_v3(cid, core_mats, lod=1)
        link_only(o1, col_lods)
        t1 = count_tris(o1)
        export_objects_glb([o1], out_dir / f"{cid}_lod1.glb")
        bpy.data.objects.remove(o1, do_unlink=True)

        o2 = build_flora_species_v3(cid, core_mats, lod=2)
        link_only(o2, col_lods)
        t2 = count_tris(o2)
        export_objects_glb([o2], out_dir / f"{cid}_lod2.glb")
        bpy.data.objects.remove(o2, do_unlink=True)

        oc = build_flora_species_v3(cid, core_mats, lod=-1)
        link_only(oc, col_lods)
        tc = count_tris(oc)
        export_objects_glb([oc], col_dir / f"{cid}_col.glb")
        bpy.data.objects.remove(oc, do_unlink=True)

        # Arrange in 5x2 botanical garden gallery inside .blend!
        row, col_i = idx // 5, idx % 5
        o0.location = ((col_i - 2.0) * 16.0, (row - 0.5) * 16.0, 0.0)
        primary_objs.append((cid, label, o0, dims))

        manifest.append({
            "id": cid,
            "name": label,
            "group": grp,
            "dimensions_m": dims,
            "tris": {"lod0": t0, "lod1": t1, "lod2": t2, "col": tc},
            "glb_lod0": f"assets/glb/flora_v3/{cid}_lod0.glb",
            "glb_lod1": f"assets/glb/flora_v3/{cid}_lod1.glb",
            "glb_lod2": f"assets/glb/flora_v3/{cid}_lod2.glb",
            "glb_col": f"assets/glb/collision/{cid}_col.glb",
            "blend": "assets/blend/sanya_flora_v3.blend",
        })
        print(f"[Flora V3] {cid:26s} | LOD0:{t0:6d} LOD1:{t1:5d} LOD2:{t2:4d} | {dims[0]}x{dims[1]}x{dims[2]}m")

    save_blend(BLEND_DIR / "sanya_flora_v3.blend")
    (out_dir / "flora_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))

    # Render individual studio portraits (5x2 PBR + 5x2 Pure White Clay!)
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.02))
    gnd = bpy.context.active_object
    gmat = bpy.data.materials.new("FloraGround")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.36, 0.38, 0.34, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    gnd.data.materials.append(gmat)
    link_only(gnd, col0)

    configure_cycles(384, 384, samples=10)
    setup_tropical_world("tropical_sunny", sun_elev_deg=40, sun_az_deg=140, sun_energy=4.2)

    clay_mat = bpy.data.materials.new("V3_FloraClay")
    clay_mat.use_nodes = True
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.78, 0.78, 0.78, 1.0)
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    pbr_imgs, clay_imgs = [], []
    for idx, (cid, label, o0, dims) in enumerate(primary_objs):
        for _, _, other, _ in primary_objs:
            other.hide_render = (other != o0)
        cx, cy, cz = o0.location.x, o0.location.y, dims[2] * 0.48
        rad = max(dims[0], dims[1], dims[2]) * 1.42
        set_camera((cx - rad * 0.45, cy - rad * 1.15, max(1.4, dims[2] * 0.46)), (cx, cy, cz), lens=38.0)

        bpy.context.scene.view_layers[0].material_override = None
        p_pbr = f"/tmp/flora_pbr_{idx}.png"
        bpy.context.scene.render.filepath = p_pbr
        bpy.ops.render.render(write_still=True)
        pbr_imgs.append((f"{idx+1:02d}. {cid.replace('flora_', '')} ({dims[2]:.1f}m)", p_pbr))

        bpy.context.scene.view_layers[0].material_override = clay_mat
        p_clay = f"/tmp/flora_clay_{idx}.png"
        bpy.context.scene.render.filepath = p_clay
        bpy.ops.render.render(write_still=True)
        clay_imgs.append((f"{idx+1:02d}. {cid.replace('flora_', '')} [CLAY]", p_clay))

    # Compose combined 5x4 (top 2 rows PBR, bottom 2 rows Pure White Clay) QA contact sheet!
    canvas = Image.new("RGB", (1920, 1632), (16, 20, 26))
    draw = ImageDraw.Draw(canvas)
    for block_i, imgs in enumerate((pbr_imgs, clay_imgs)):
        for idx, (lbl, pth) in enumerate(imgs):
            r = block_i * 2 + (idx // 5)
            c = idx % 5
            x, y = c * 384, r * 408 + 24
            im = Image.open(pth).convert("RGB").resize((384, 384))
            canvas.paste(im, (x, y))
            draw.rectangle([x, y - 24, x + 384, y], fill=(22, 28, 36))
            draw.text((x + 6, y - 18), lbl, fill=(240, 244, 248))
    out_p = RENDERS_DIR / "v3_flora_10species_qa.png"
    canvas.save(out_p)
    print(f"[DONE] Saved 10-species Flora V3 PBR+Clay QA sheet -> {out_p}")


if __name__ == "__main__":
    main()
