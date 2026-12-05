#!/usr/bin/env python3
"""
CITY FORGE V3 — Reproducible Phoenix Island V3 Build, Export & 6-View (+Clay) QA Script.
"""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import bpy
from PIL import Image, ImageDraw
from city_forge.config import BLEND_DIR, GLB_DIR, RENDERS_DIR
from city_forge.materials import build_core_material_library
from city_forge.buildings.phoenix_v3 import build_phoenix_island_v3_all, build_phoenix_tower_v3, PHOENIX_TOWER_SPECS
from city_forge.pipeline.build_all import clear_scene, get_or_make_collection, link_only, export_objects_glb, save_blend, count_tris
from city_forge.pipeline.render_qa import configure_cycles, setup_tropical_world, set_camera


def main():
    clear_scene()
    mats = build_core_material_library()
    col0 = get_or_make_collection("PhoenixV3_LOD0")
    col1 = get_or_make_collection("PhoenixV3_LOD1")
    col2 = get_or_make_collection("PhoenixV3_LOD2")
    colc = get_or_make_collection("PhoenixV3_Collision")

    objs0 = build_phoenix_island_v3_all(mats, lod=0)
    for o in objs0:
        link_only(o, col0)
        o.asset_mark()
    export_objects_glb(objs0, GLB_DIR / "landmarks" / "phoenix_island_towers_lod0.glb")
    print(f"[Phoenix V3] Ensemble LOD0: {sum(count_tris(o) for o in objs0):,} tris ({len(objs0)} objects)")

    # Export individual centered hero towers (all 5) for MODEL INSPECTOR close inspection!
    for spec in PHOENIX_TOWER_SPECS:
        sid = spec["id"]
        tobj0 = build_phoenix_tower_v3(spec, mats, lod=0)
        link_only(tobj0, col0)
        export_objects_glb([tobj0], GLB_DIR / "landmarks" / f"{sid}_lod0.glb")
        bpy.data.objects.remove(tobj0, do_unlink=True)

        tobj1 = build_phoenix_tower_v3(spec, mats, lod=1)
        link_only(tobj1, col1)
        export_objects_glb([tobj1], GLB_DIR / "landmarks" / f"{sid}_lod1.glb")
        bpy.data.objects.remove(tobj1, do_unlink=True)

        tobj2 = build_phoenix_tower_v3(spec, mats, lod=2)
        link_only(tobj2, col2)
        export_objects_glb([tobj2], GLB_DIR / "landmarks" / f"{sid}_lod2.glb")
        bpy.data.objects.remove(tobj2, do_unlink=True)

        tobjc = build_phoenix_tower_v3(spec, mats, lod=-1)
        link_only(tobjc, colc)
        export_objects_glb([tobjc], GLB_DIR / "collision" / f"{sid}_col.glb")
        bpy.data.objects.remove(tobjc, do_unlink=True)

    objs1 = build_phoenix_island_v3_all(mats, lod=1)
    for o in objs1:
        link_only(o, col1)
    export_objects_glb(objs1, GLB_DIR / "landmarks" / "phoenix_island_towers_lod1.glb")
    print(f"[Phoenix V3] Ensemble LOD1: {sum(count_tris(o) for o in objs1):,} tris")

    objs2 = build_phoenix_island_v3_all(mats, lod=2)
    for o in objs2:
        link_only(o, col2)
    export_objects_glb(objs2, GLB_DIR / "landmarks" / "phoenix_island_towers_lod2.glb")
    print(f"[Phoenix V3] Ensemble LOD2: {sum(count_tris(o) for o in objs2):,} tris")

    objsc = build_phoenix_island_v3_all(mats, lod=-1)
    for o in objsc:
        link_only(o, colc)
    export_objects_glb(objsc, GLB_DIR / "collision" / "phoenix_island_towers_col.glb")
    print(f"[Phoenix V3] Collision: {sum(count_tris(o) for o in objsc):,} tris")

    for c in (col1, col2, colc):
        c.hide_viewport = True
        c.hide_render = True
    save_blend(BLEND_DIR / "sanya_phoenix_v3.blend")

    # 6-angle verification sheet (Front, Side, Back, Top, Eye-Level Podium & Marina, Pure White Clay!)
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(-750, -220, 0.0))
    wpl = bpy.context.active_object
    wpl.data.materials.append(mats["sanya_ocean"])
    link_only(wpl, col0)

    configure_cycles(640, 360, samples=12)
    setup_tropical_world("tropical_sunny", sun_elev_deg=42, sun_az_deg=132, sun_energy=4.5)

    views = [
        ("1. Front (Sanya Bay Photo-Matched)", (-350, -680, 16), (-735, -210, 44), 38.0, False),
        ("2. Side (Edge-On Twin Wings)",       (-1240, -520, 38), (-740, -220, 44), 38.0, False),
        ("3. Back (North-West Coastal)",       (-1120, 260, 45), (-725, -215, 42), 34.0, False),
        ("4. Top / Aerial (Island + Marina)",  (-660, -620, 460), (-750, -240, 10), 28.0, False),
        ("5. Eye-Level Podium & Marina",       (-685, -365, 4.5), (-725, -215, 48), 26.0, False),
        ("6. Pure White Clay (No Textures!)",  (-350, -680, 16), (-735, -210, 44), 38.0, True),
    ]

    clay_mat = bpy.data.materials.new("V3_PureClay")
    clay_mat.use_nodes = True
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.78, 0.78, 0.78, 1.0)
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    panels = []
    for idx, (label, pos, tgt, lens, is_clay) in enumerate(views):
        bpy.context.scene.view_layers[0].material_override = clay_mat if is_clay else None
        set_camera(pos, tgt, lens=lens)
        pth = f"/tmp/phx_v3_{idx}.png"
        bpy.context.scene.render.filepath = pth
        bpy.ops.render.render(write_still=True)
        panels.append((label, pth))

    canvas = Image.new("RGB", (1920, 768), (16, 20, 26))
    draw = ImageDraw.Draw(canvas)
    coords = [(0, 24), (640, 24), (1280, 24), (0, 408), (640, 408), (1280, 408)]
    for (label, pth), (x, y) in zip(panels, coords):
        im = Image.open(pth).convert("RGB").resize((640, 360))
        canvas.paste(im, (x, y))
        draw.rectangle([x, y - 24, x + 640, y], fill=(22, 28, 36))
        draw.text((x + 10, y - 18), label, fill=(240, 244, 248))
    out_sheet = RENDERS_DIR / "v3_phoenix_6view_qa.png"
    canvas.save(out_sheet)
    print(f"[DONE] Saved 6-view + Clay Phoenix V3 QA sheet -> {out_sheet}")


if __name__ == "__main__":
    main()
