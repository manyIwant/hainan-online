#!/usr/bin/env python3
"""
Round 3 Stage R3.1 — Hainan Living Island 3D Asset Kit Builder (Blender 4.0+ / 5.2 LTS).
Exports meshopt-compressed multi-material GLBs (preserving semantic material names via --join false --palette false)
under art-lab/round3/assets/glb/:
  - r3_suv.glb            (Coastal family SUV)
  - r3_city_bus.glb       (Sanya Route 8 coastal sightseeing city bus)
  - r3_bicycle.glb        (Sanya Bay rental cruiser bicycle)
  - r3_yacht.glb          (Sanya Bay coastal sightseeing yacht)
  - r3_coconut_stall.glb  (Hainan fresh coconut & tropical fruit vendor kiosk)
"""
import math
import os
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import common  # noqa: E402

R3_DIR = common.ART_LAB_ROOT / "round3"
GLB_DIR = R3_DIR / "assets" / "glb"


def make_mat(name: str, rgb, roughness: float = 0.50, metallic: float = 0.0, emissive=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emissive is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emissive, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 1.6
    return mat


def add_box(bm, center, size, bevel=0.0, rot_euler=(0, 0, 0)):
    m = Matrix.Translation(center) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel > 0:
        verts = ret["verts"]
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES")


def add_cyl(bm, center, radius, depth, segs=14, rot_euler=(0, 0, 0), radius2=None):
    r2 = radius if radius2 is None else radius2
    m = Matrix.Translation(center) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=r2, depth=depth, matrix=m)


def add_sphere(bm, center, radius, segs=10, rings=7):
    m = Matrix.Translation(center)
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius, matrix=m)


def add_extruded_profile_x(bm, profile_yz: list, half_width_x: float, x_taper_top: float = 1.0, z_ref_min: float = 0.2, z_ref_max: float = 1.75):
    n = len(profile_yz)
    left_v, right_v = [], []
    span_z = max(0.01, z_ref_max - z_ref_min)
    for (y, z) in profile_yz:
        t = max(0.0, min(1.0, (z - z_ref_min) / span_z))
        hw = half_width_x * (1.0 - (1.0 - x_taper_top) * t)
        left_v.append(bm.verts.new((-hw, y, z)))
        right_v.append(bm.verts.new((hw, y, z)))
    bm.faces.new(list(reversed(left_v)))
    bm.faces.new(right_v)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([left_v[i], left_v[j], right_v[j], right_v[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def make_obj(name: str, parts: list):
    objs = []
    for idx, (bm, mat) in enumerate(parts):
        mesh = bpy.data.meshes.new(f"{name}_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"{name}_{idx}" if len(parts) > 1 else name, mesh)
        obj.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(obj)
        objs.append(obj)
    return objs


def export_selected(objs: list, out_glb: Path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    raw = out_glb.with_name(out_glb.stem + ".raw.glb")
    bpy.ops.export_scene.gltf(
        filepath=str(raw),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
    )
    cmd = common._gltf_transform_cmd() + [
        "optimize", str(raw), str(out_glb),
        "--compress", "meshopt",
        "--texture-compress", "false",
        "--join", "false",
        "--palette", "false",
    ]
    env = dict(os.environ)
    env["PATH"] = env.get("PATH", "") + ":/opt/homebrew/bin:/usr/local/bin"
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"gltf-transform failed for {out_glb}: {proc.stdout}\n{proc.stderr}")
    raw.unlink(missing_ok=True)
    print(f"[r3_living_kit] exported {out_glb.name} ({out_glb.stat().st_size / 1024:.1f} KB)")


def build_suv(mats):
    bm_paint, bm_glass, bm_tire, bm_chrome, bm_dark, bm_head, bm_tail = [bmesh.new() for _ in range(7)]
    lower_profile = [
        (-2.34, 0.30), (-2.38, 0.56), (-2.32, 1.06), (-1.92, 1.12),
        (1.06, 1.08), (2.10, 0.96), (2.36, 0.78), (2.39, 0.48), (2.25, 0.28), (-2.22, 0.28),
    ]
    add_extruded_profile_x(bm_paint, lower_profile, half_width_x=0.97, x_taper_top=0.95, z_ref_min=0.28, z_ref_max=1.12)
    glass_profile = [(-2.12, 1.04), (-1.84, 1.66), (0.45, 1.67), (1.16, 1.04)]
    add_extruded_profile_x(bm_glass, glass_profile, half_width_x=0.84, x_taper_top=0.87, z_ref_min=1.04, z_ref_max=1.67)
    roof_profile = [(-1.90, 1.62), (-1.78, 1.72), (0.44, 1.72), (0.58, 1.63)]
    add_extruded_profile_x(bm_paint, roof_profile, half_width_x=0.76, x_taper_top=0.96, z_ref_min=1.62, z_ref_max=1.72)
    # Roof rails & side mirrors
    for sx in (-0.64, 0.64):
        add_box(bm_chrome, (sx, -0.68, 1.77), (0.05, 1.85, 0.06), bevel=0.01)
    for sx in (-1.01, 1.01):
        add_box(bm_paint, (sx, 0.76, 1.12), (0.20, 0.16, 0.12), bevel=0.02)
    # Grille, bumpers, skid plates, pillars
    add_box(bm_dark, (0.0, 2.36, 0.64), (1.46, 0.10, 0.30), bevel=0.02)
    add_box(bm_dark, (0.0, 2.34, 0.33), (1.84, 0.14, 0.16), bevel=0.02)
    add_box(bm_dark, (0.0, -2.35, 0.36), (1.82, 0.14, 0.18), bevel=0.02)
    for sx in (-0.78, 0.78):
        add_box(bm_dark, (sx, -0.25, 1.36), (0.07, 0.14, 0.56))
        add_box(bm_dark, (sx, -1.30, 1.36), (0.07, 0.16, 0.56))
    # Headlights & taillights
    for sx in (-0.72, 0.72):
        add_box(bm_head, (sx, 2.33, 0.80), (0.36, 0.14, 0.16), bevel=0.02)
        add_box(bm_tail, (sx, -2.34, 0.90), (0.44, 0.10, 0.18), bevel=0.02)
    # Wheels
    for wx in (-0.88, 0.88):
        for wy in (-1.42, 1.44):
            add_cyl(bm_tire, (wx, wy, 0.39), 0.39, 0.26, segs=18, rot_euler=(0, math.pi * 0.5, 0))
            rim_x = wx + (0.05 if wx > 0 else -0.05)
            add_cyl(bm_chrome, (rim_x, wy, 0.39), 0.25, 0.19, segs=14, rot_euler=(0, math.pi * 0.5, 0))
    return [
        (bm_paint, mats["suv_paint"]), (bm_glass, mats["glass"]), (bm_tire, mats["tire"]),
        (bm_chrome, mats["chrome"]), (bm_dark, mats["dark"]), (bm_head, mats["headlight"]), (bm_tail, mats["taillight"]),
    ]


def build_city_bus(mats):
    bm_body, bm_accent, bm_glass, bm_tire, bm_led, bm_head, bm_tail = [bmesh.new() for _ in range(7)]
    # Sanya Bay Coastal Route 8 sightseeing bus (10.6m x 2.52m x 3.16m, facing +Y)
    add_box(bm_body, (0.0, 0.0, 1.12), (2.50, 10.50, 1.42), bevel=0.08)       # lower white hull
    add_box(bm_accent, (0.0, 0.0, 0.82), (2.53, 10.20, 0.44), bevel=0.03)     # Sanya ocean-blue stripe
    add_box(bm_glass, (0.0, 0.15, 2.18), (2.42, 9.95, 1.06), bevel=0.05)      # panoramic window wrap
    add_box(bm_body, (0.0, 0.0, 2.92), (2.46, 10.40, 0.44), bevel=0.08)       # upper roof crown
    add_box(bm_accent, (0.0, -0.40, 3.22), (1.70, 3.60, 0.24), bevel=0.04)    # rooftop AC pod
    # Front LED route board ("8路 三亚湾")
    add_box(bm_led, (0.0, 5.24, 2.74), (1.42, 0.08, 0.28), bevel=0.01)
    add_box(bm_led, (1.25, 3.20, 2.74), (0.06, 1.10, 0.24), bevel=0.01)
    # Side folding passenger doors (right side +X in Blender when facing +Y)
    add_box(bm_glass, (1.26, 3.65, 1.38), (0.05, 1.05, 2.02))
    add_box(bm_glass, (1.26, -0.55, 1.38), (0.05, 1.05, 2.02))
    # Headlights & taillights
    for sx in (-0.96, 0.96):
        add_box(bm_head, (sx, 5.25, 0.72), (0.38, 0.10, 0.22), bevel=0.02)
        add_box(bm_tail, (sx, -5.25, 0.86), (0.34, 0.10, 0.36), bevel=0.02)
    # 4 heavy bus wheels
    for wx in (-1.16, 1.16):
        for wy in (-2.95, 3.15):
            add_cyl(bm_tire, (wx, wy, 0.48), 0.48, 0.32, segs=18, rot_euler=(0, math.pi * 0.5, 0))
            add_cyl(bm_body, (wx + (0.06 if wx > 0 else -0.06), wy, 0.48), 0.27, 0.24, segs=12, rot_euler=(0, math.pi * 0.5, 0))
    return [
        (bm_body, mats["bus_body"]), (bm_accent, mats["bus_accent"]), (bm_glass, mats["glass"]),
        (bm_tire, mats["tire"]), (bm_led, mats["bus_led"]), (bm_head, mats["headlight"]), (bm_tail, mats["taillight"]),
    ]


def build_bicycle(mats):
    bm_frame, bm_tire, bm_chrome, bm_basket = [bmesh.new() for _ in range(4)]
    # Rear & front wheels (facing +Y)
    for wy in (-0.56, 0.56):
        add_cyl(bm_tire, (0.0, wy, 0.34), 0.34, 0.06, segs=18, rot_euler=(0, math.pi * 0.5, 0))
        add_cyl(bm_chrome, (0.0, wy, 0.34), 0.24, 0.03, segs=12, rot_euler=(0, math.pi * 0.5, 0))
    # Frame tubes
    add_cyl(bm_frame, (0.0, 0.02, 0.52), 0.025, 0.78, segs=8, rot_euler=(math.pi * 0.44, 0, 0))   # down tube
    add_cyl(bm_frame, (0.0, -0.14, 0.62), 0.024, 0.62, segs=8, rot_euler=(-0.18, 0, 0))           # seat tube
    add_cyl(bm_frame, (0.0, -0.35, 0.45), 0.020, 0.54, segs=8, rot_euler=(math.pi * 0.34, 0, 0))  # chainstay
    add_cyl(bm_frame, (0.0, 0.44, 0.68), 0.024, 0.72, segs=8, rot_euler=(-0.22, 0, 0))            # fork & steerer
    # Handlebars, saddle, woven coastal basket
    add_box(bm_chrome, (0.0, 0.38, 1.02), (0.62, 0.05, 0.04), bevel=0.01)
    add_box(bm_tire, (0.0, -0.22, 0.94), (0.18, 0.28, 0.07), bevel=0.02)
    add_box(bm_basket, (0.0, 0.58, 0.86), (0.34, 0.26, 0.24), bevel=0.02)
    return [
        (bm_frame, mats["bike_frame"]), (bm_tire, mats["tire"]),
        (bm_chrome, mats["chrome"]), (bm_basket, mats["wood"]),
    ]


def build_yacht(mats):
    bm_white, bm_navy, bm_teak, bm_glass, bm_chrome = [bmesh.new() for _ in range(5)]
    # Sleek 11.2m Sanya Bay sightseeing yacht (facing +Y)
    hull_profile = [
        (-5.40, 0.15), (-5.50, 1.35), (2.80, 1.50), (5.55, 1.65),
        (5.65, 1.25), (4.60, 0.15), (-5.20, 0.10),
    ]
    add_extruded_profile_x(bm_white, hull_profile, half_width_x=1.78, x_taper_top=1.06, z_ref_min=0.10, z_ref_max=1.65)
    # Tapered bow nose cone
    add_cyl(bm_white, (0.0, 5.20, 0.95), 1.45, 2.20, segs=12, rot_euler=(-math.pi * 0.5, 0, 0), radius2=0.12)
    # Navy waterline stripe
    add_box(bm_navy, (0.0, -0.45, 0.52), (3.62, 9.60, 0.34), bevel=0.03)
    # Teak main deck & aft bench seating
    add_box(bm_teak, (0.0, -0.60, 1.44), (3.26, 9.20, 0.12), bevel=0.02)
    add_box(bm_white, (0.0, -4.60, 1.82), (2.80, 0.65, 0.56), bevel=0.04)
    # Streamlined glass bridge & white hardtop roof
    cabin_profile = [(-2.40, 1.46), (-1.90, 2.65), (1.35, 2.65), (2.45, 1.46)]
    add_extruded_profile_x(bm_glass, cabin_profile, half_width_x=1.36, x_taper_top=0.84, z_ref_min=1.46, z_ref_max=2.65)
    add_box(bm_white, (0.0, -0.45, 2.74), (2.60, 4.10, 0.18), bevel=0.05)
    # Radar mast & bow chrome safety rails
    add_box(bm_white, (0.0, -1.65, 3.22), (2.20, 0.35, 0.85), bevel=0.04)
    for sx in (-1.58, 1.58):
        add_box(bm_chrome, (sx, 1.80, 1.92), (0.04, 5.20, 0.04))
        for py in (-0.4, 1.4, 3.2, 4.2):
            add_cyl(bm_chrome, (sx, py, 1.70), 0.022, 0.48, segs=8)
    return [
        (bm_white, mats["bus_body"]), (bm_navy, mats["bus_accent"]), (bm_teak, mats["wood"]),
        (bm_glass, mats["glass"]), (bm_chrome, mats["chrome"]),
    ]


def build_coconut_stall(mats):
    bm_wood, bm_awning, bm_coco, bm_cream = [bmesh.new() for _ in range(4)]
    # Wooden counter & corner bamboo posts
    add_box(bm_wood, (0.0, 0.0, 0.52), (3.10, 1.55, 1.04), bevel=0.02)
    add_box(bm_cream, (0.0, 0.0, 1.06), (3.24, 1.72, 0.08), bevel=0.02)
    for px in (-1.45, 1.45):
        for py in (-0.70, 0.70):
            add_cyl(bm_wood, (px, py, 1.28), 0.055, 2.56, segs=10)
    # Sloped striped coastal canopy
    add_box(bm_awning, (0.0, 0.05, 2.56), (3.65, 2.40, 0.10), bevel=0.02, rot_euler=(0.18, 0, 0))
    # Stacked fresh green Hainan coconuts on display!
    for ix in range(-4, 5):
        for iy in (0.32, 0.55):
            add_sphere(bm_coco, (ix * 0.26, iy, 1.21), 0.115, segs=10, rings=7)
    for ix in range(-3, 4):
        add_sphere(bm_coco, (ix * 0.26 + 0.12, 0.43, 1.38), 0.115, segs=10, rings=7)
    # Hanging price menu board
    add_box(bm_cream, (0.0, 0.78, 2.18), (1.75, 0.05, 0.42), bevel=0.01)
    return [
        (bm_wood, mats["wood"]), (bm_awning, mats["awning_coral"]),
        (bm_coco, mats["coco_green"]), (bm_cream, mats["cream"]),
    ]


def main():
    GLB_DIR.mkdir(parents=True, exist_ok=True)
    common.clear_scene()

    mats = {
        "suv_paint": make_mat("Mat_SuvPaint", (0.78, 0.80, 0.82), 0.20, 0.45),
        "bus_body": make_mat("Mat_BusBody", (0.94, 0.95, 0.96), 0.26, 0.18),
        "bus_accent": make_mat("Mat_BusAccent", (0.08, 0.44, 0.72), 0.28, 0.22),
        "bus_led": make_mat("Mat_LedBoard", (0.98, 0.62, 0.14), 0.20, 0.0, emissive=(1.0, 0.64, 0.12)),
        "bike_frame": make_mat("Mat_BikeFrame", (0.12, 0.68, 0.56), 0.28, 0.45),
        "glass": make_mat("Mat_Windshield", (0.07, 0.11, 0.16), 0.06, 0.22),
        "tire": make_mat("Mat_Tire", (0.04, 0.04, 0.04), 0.88, 0.0),
        "chrome": make_mat("Mat_Chrome", (0.78, 0.80, 0.82), 0.16, 0.90),
        "dark": make_mat("Mat_DarkMetal", (0.14, 0.16, 0.18), 0.44, 0.68),
        "headlight": make_mat("Mat_Headlight", (0.96, 0.94, 0.86), 0.10, 0.10, emissive=(0.98, 0.92, 0.78)),
        "taillight": make_mat("Mat_Taillight", (0.80, 0.10, 0.08), 0.14, 0.08, emissive=(0.94, 0.14, 0.08)),
        "wood": make_mat("Mat_TeakWood", (0.44, 0.28, 0.14), 0.68, 0.0),
        "awning_coral": make_mat("Mat_AwningCoral", (0.82, 0.30, 0.20), 0.72, 0.0),
        "coco_green": make_mat("Mat_CoconutGreen", (0.18, 0.48, 0.16), 0.52, 0.0),
        "cream": make_mat("Mat_Cream", (0.92, 0.88, 0.78), 0.56, 0.0),
    }

    export_selected(make_obj("R3_SUV", build_suv(mats)), GLB_DIR / "r3_suv.glb")
    export_selected(make_obj("R3_CityBus", build_city_bus(mats)), GLB_DIR / "r3_city_bus.glb")
    export_selected(make_obj("R3_Bicycle", build_bicycle(mats)), GLB_DIR / "r3_bicycle.glb")
    export_selected(make_obj("R3_Yacht", build_yacht(mats)), GLB_DIR / "r3_yacht.glb")
    export_selected(make_obj("R3_CoconutStall", build_coconut_stall(mats)), GLB_DIR / "r3_coconut_stall.glb")
    print("[r3_living_kit.py] ALL 5 ROUND 3 GLBs EXPORTED ->", GLB_DIR)


if __name__ == "__main__":
    main()
