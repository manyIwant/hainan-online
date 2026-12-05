#!/usr/bin/env python3
"""
CITY FORGE V3 — Build, Export & Clay+PBR Verify All 25 Modular Architectural Components.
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
from city_forge.modular.kit_factory import build_all_modular_components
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
    return [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3), round(max(zs) - min(zs), 3)]


def main():
    clear_scene()
    core_mats = build_core_material_library()
    col = get_or_make_collection("Sanya_ModularKit_V3")

    out_dir = GLB_DIR / "modular"
    out_dir.mkdir(parents=True, exist_ok=True)

    items = build_all_modular_components(core_mats)
    manifest = []

    # Export each component centered at origin (0,0,0), then arrange on a tidy 5x5 grid in .blend!
    for idx, (cid, label, group, obj) in enumerate(items):
        link_only(obj, col)
        obj.location = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()
        dims = obj_dims(obj)
        tris = count_tris(obj)
        obj.asset_mark()
        obj.asset_data.description = f"{label} ({group}) — {dims[0]}x{dims[1]}x{dims[2]}m"
        export_objects_glb([obj], out_dir / f"{cid}_lod0.glb")
        manifest.append({
            "id": cid,
            "name": label,
            "group": group,
            "dimensions_m": dims,
            "tris": tris,
            "glb": f"assets/glb/modular/{cid}_lod0.glb",
            "blend": "assets/blend/sanya_modular_kit_v3.blend",
        })
        print(f"[Modular V3] {cid:26s} | {tris:5d} tris | {dims[0]:.2f}x{dims[1]:.2f}x{dims[2]:.2f}m")

    # Arrange in clean 5x5 showcase gallery in the saved .blend file
    for idx, (cid, label, group, obj) in enumerate(items):
        row = idx // 5
        col_i = idx % 5
        obj.location = ((col_i - 2) * 5.2, (row - 2) * 5.2, 0.0)

    save_blend(BLEND_DIR / "sanya_modular_kit_v3.blend")
    (out_dir / "modular_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"[Modular V3] Saved {len(items)} assets to sanya_modular_kit_v3.blend (total {sum(x['tris'] for x in manifest):,} tris)")

    # Render Studio PBR + Pure White Clay 2-panel gallery overview of all 25 components!
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -0.01))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("StudioFloor")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.22, 0.24, 0.27, 1.0)
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    floor.data.materials.append(fmat)
    link_only(floor, col)

    configure_cycles(1280, 720, samples=12)
    setup_tropical_world("tropical_sunny", sun_elev_deg=44, sun_az_deg=142, sun_energy=4.0)

    clay_mat = bpy.data.materials.new("V3_ModClay")
    clay_mat.use_nodes = True
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.78, 0.78, 0.78, 1.0)
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    views = [
        ("A. 25 Modular Architectural Components — PBR Textured", (0.0, -25.5, 16.5), (0.0, 0.0, 1.0), 34.0, False),
        ("B. 25 Modular Architectural Components — Pure White Clay", (0.0, -25.5, 16.5), (0.0, 0.0, 1.0), 34.0, True),
        ("C. Close-Up: Doors, Windows & Security Grilles (Clay)", (-6.5, -17.5, 3.8), (-4.0, -9.8, 1.2), 45.0, True),
        ("D. Close-Up: Rooftop Tanks, Solar Heaters, AC & Qilou Trim (PBR)", (4.5, 1.5, 4.2), (1.0, 9.8, 1.2), 42.0, False),
    ]
    panels = []
    for idx, (label, pos, tgt, lens, is_clay) in enumerate(views):
        bpy.context.scene.view_layers[0].material_override = clay_mat if is_clay else None
        set_camera(pos, tgt, lens=lens)
        pth = f"/tmp/mod_v3_{idx}.png"
        bpy.context.scene.render.filepath = pth
        bpy.ops.render.render(write_still=True)
        panels.append((label, pth))

    canvas = Image.new("RGB", (1920, 1128), (16, 20, 26))
    draw = ImageDraw.Draw(canvas)
    coords = [(0, 24), (960, 24), (0, 588), (960, 588)]
    for (label, pth), (x, y) in zip(panels, coords):
        im = Image.open(pth).convert("RGB").resize((960, 540))
        canvas.paste(im, (x, y))
        draw.rectangle([x, y - 24, x + 960, y], fill=(22, 28, 36))
        draw.text((x + 12, y - 18), label, fill=(240, 244, 248))

    out_sheet = RENDERS_DIR / "v3_modular_kit_qa.png"
    canvas.save(out_sheet)
    print(f"[DONE] Saved Modular Kit V3 QA sheet -> {out_sheet}")


if __name__ == "__main__":
    main()
