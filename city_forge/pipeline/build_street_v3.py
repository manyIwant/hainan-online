#!/usr/bin/env python3
"""
CITY FORGE V3 — Build, Export & Clay+PBR Verify All 18 Sanya Street Furniture Assets.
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
from city_forge.street.street_v3 import STREET_V3_CATALOG, build_street_asset_v3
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
    col = get_or_make_collection("Sanya_StreetKit_V3")

    out_dir = GLB_DIR / "street_v3"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Also refresh legacy street/ GLBs so the 5 V2 UV notices drop to ZERO!
    legacy_map = {
        "street_palm_lamp": GLB_DIR / "street" / "palm_lamp.glb",
        "street_traffic_light": GLB_DIR / "street" / "traffic_light.glb",
        "street_bus_shelter": GLB_DIR / "street" / "bus_shelter.glb",
        "street_coastal_bench": GLB_DIR / "street" / "coastal_bench.glb",
        "street_coastal_bollard": GLB_DIR / "street" / "coastal_bollard.glb",
        "street_beach_umbrella": GLB_DIR / "street" / "beach_umbrella.glb",
    }

    manifest = []
    objs = []
    for idx, (cid, label, grp, _) in enumerate(STREET_V3_CATALOG):
        obj = build_street_asset_v3(cid, core_mats)
        link_only(obj, col)
        obj.location = (0, 0, 0)
        bpy.context.view_layer.update()
        dims = obj_dims(obj)
        tris = count_tris(obj)
        obj.asset_mark()
        obj.asset_data.description = f"{label} ({grp}) — {dims[0]}x{dims[1]}x{dims[2]}m"
        export_objects_glb([obj], out_dir / f"{cid}_lod0.glb")
        if cid in legacy_map:
            export_objects_glb([obj], legacy_map[cid])

        row, col_i = idx // 6, idx % 6
        obj.location = ((col_i - 2.5) * 6.4, (row - 1.0) * 6.4, 0.0)
        objs.append((cid, label, obj, dims))
        manifest.append({
            "id": cid,
            "name": label,
            "group": grp,
            "dimensions_m": dims,
            "tris": tris,
            "glb": f"assets/glb/street_v3/{cid}_lod0.glb",
            "blend": "assets/blend/sanya_street_v3.blend",
        })
        print(f"[Street V3] {cid:26s} | {tris:5d} tris | {dims[0]}x{dims[1]}x{dims[2]}m")

    save_blend(BLEND_DIR / "sanya_street_v3.blend")
    (out_dir / "street_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))

    # Render PBR + Clay overview & close-ups of the 18 street furniture kit!
    bpy.ops.mesh.primitive_plane_add(size=180, location=(0, 0, -0.01))
    gnd = bpy.context.active_object
    gmat = bpy.data.materials.new("StreetFloor")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.28, 0.30, 0.33, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    gnd.data.materials.append(gmat)
    link_only(gnd, col)

    configure_cycles(960, 540, samples=12)
    setup_tropical_world("tropical_sunny", sun_elev_deg=42, sun_az_deg=142, sun_energy=4.2)

    clay_mat = bpy.data.materials.new("V3_StreetClay")
    clay_mat.use_nodes = True
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.78, 0.78, 0.78, 1.0)
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    views = [
        ("A. All 18 Sanya Street Assets — PBR Textured", (0.0, -25.5, 14.5), (0.0, 0.0, 1.4), 32.0, False),
        ("B. All 18 Sanya Street Assets — Pure White Clay", (0.0, -25.5, 14.5), (0.0, 0.0, 1.4), 32.0, True),
        ("C. Close-Up: Hydrant, Cabinet, Tree Pit, Curb+Drain & Dual Bin (PBR)", (4.5, -9.8, 3.6), (4.5, 0.0, 0.7), 44.0, False),
        ("D. Close-Up: Bus Shelter, Traffic Light, Barrier & Planter (Clay)", (-6.5, -13.5, 4.2), (-5.5, -5.5, 1.4), 38.0, True),
    ]
    panels = []
    for idx, (lbl, pos, tgt, lens, is_clay) in enumerate(views):
        bpy.context.scene.view_layers[0].material_override = clay_mat if is_clay else None
        set_camera(pos, tgt, lens=lens)
        p = f"/tmp/street_v3_{idx}.png"
        bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        panels.append((lbl, p))

    canvas = Image.new("RGB", (1920, 1128), (16, 20, 26))
    draw = ImageDraw.Draw(canvas)
    coords = [(0, 24), (960, 24), (0, 588), (960, 588)]
    for (lbl, pth), (x, y) in zip(panels, coords):
        im = Image.open(pth).convert("RGB").resize((960, 540))
        canvas.paste(im, (x, y))
        draw.rectangle([x, y - 24, x + 960, y], fill=(22, 28, 36))
        draw.text((x + 12, y - 18), lbl, fill=(240, 244, 248))
    out_p = RENDERS_DIR / "v3_street_kit_18_qa.png"
    canvas.save(out_p)
    print(f"[DONE] Saved Street Kit V3 QA sheet -> {out_p}")


if __name__ == "__main__":
    main()
