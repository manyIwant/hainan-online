#!/usr/bin/env python3
"""
Round 2 Stage R2.2 — Reusable Urban, Architecture & Coastal Kit Builder (Blender 5.2.3 LTS).
Exports lightweight meshopt-compressed GLBs under art-lab/round2/assets/glb/urban/:
  - Architecture: r2_ac_unit.glb, r2_solar_heater.glb, r2_water_tank.glb, r2_awning.glb, r2_sign_horiz.glb, r2_sign_vert.glb
  - Street furniture: r2_traffic_light.glb, r2_bus_shelter.glb, r2_bench.glb, r2_trash_bin.glb, r2_scooter.glb, r2_sedan.glb
  - Coastal: r2_beach_umbrella.glb, r2_lifeguard_post.glb
And saves art-lab/round2/blender/r2_urban_kit.blend.
"""
import math
import os
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import common  # noqa: E402

R2_DIR = common.ART_LAB_ROOT / "round2"
GLB_URBAN_DIR = R2_DIR / "assets" / "glb" / "urban"
BLEND_DIR = R2_DIR / "blender"


def make_mat(name: str, rgb, roughness: float = 0.55, metallic: float = 0.0, emissive=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emissive is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emissive, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 2.0
    return mat


def add_box(bm, center, size, bevel=0.0):
    m = Matrix.Translation(center) @ Matrix.Diagonal((*size, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel > 0:
        verts = ret["verts"]
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES")


def add_cyl(bm, center, radius, depth, segs=12, rot_euler=(0, 0, 0)):
    from mathutils import Euler
    m = Matrix.Translation(center) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth, matrix=m)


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
        "optimize",
        str(raw),
        str(out_glb),
        "--compress",
        "meshopt",
        "--texture-compress",
        "false",
        "--join",
        "false",
        "--palette",
        "false",
    ]
    env = dict(os.environ)
    env["PATH"] = env.get("PATH", "") + ":/opt/homebrew/bin:/usr/local/bin"
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"gltf-transform failed for {out_glb}: {proc.stdout}\n{proc.stderr}")
    raw.unlink(missing_ok=True)


def make_obj(name: str, parts: list):
    """parts: list of (bmesh, material)"""
    objs = []
    for idx, (bm, mat) in enumerate(parts):
        mesh = bpy.data.meshes.new(f"{name}_{idx}")
        bm.to_mesh(mesh); bm.free()
        obj = bpy.data.objects.new(f"{name}_{idx}" if len(parts) > 1 else name, mesh)
        obj.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(obj)
        objs.append(obj)
    return objs


def add_extruded_profile_x(bm, profile_yz: list, half_width_x: float, x_taper_top: float = 1.0, z_ref_min: float = 0.2, z_ref_max: float = 1.45):
    """Extrude a 2D (y, z) side profile along X with optional top inward taper (for automotive tumblehome)."""
    n = len(profile_yz)
    left_v = []
    right_v = []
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


def build_sedan_parts(m_paint, m_glass, m_tire, m_chrome, m_dark, m_headlight, m_taillight):
    """Sculpted compact/midsize coastal sedan (~4.55m x 1.84m x 1.44m, facing +Y in Blender Z-up)."""
    bm_paint = bmesh.new()
    bm_glass = bmesh.new()
    bm_tire = bmesh.new()
    bm_chrome = bmesh.new()
    bm_dark = bmesh.new()
    bm_head = bmesh.new()
    bm_tail = bmesh.new()

    # Main lower body side silhouette (Y: -2.24 rear -> +2.28 front, Z: ground=0)
    lower_profile = [
        (-2.22, 0.24),
        (-2.26, 0.44),
        (-2.22, 0.86),
        (-1.82, 0.94),  # trunk lip
        (-1.38, 0.96),  # rear deck base
        (0.95, 0.92),   # beltline front
        (1.98, 0.80),   # sloped hood
        (2.26, 0.64),   # nose
        (2.28, 0.40),   # front bumper
        (2.16, 0.22),   # front chin
        (-2.08, 0.22),  # rocker panel
    ]
    add_extruded_profile_x(bm_paint, lower_profile, half_width_x=0.91, x_taper_top=0.93, z_ref_min=0.22, z_ref_max=0.96)

    # Greenhouse glass core (sloped windshield + rear window, tapered inward)
    glass_profile = [
        (-1.52, 0.90),
        (-0.88, 1.38),
        (0.32, 1.39),
        (1.06, 0.88),
    ]
    add_extruded_profile_x(bm_glass, glass_profile, half_width_x=0.77, x_taper_top=0.84, z_ref_min=0.88, z_ref_max=1.39)

    # Painted roof cap + sleek C/B/A pillar framing on top of greenhouse
    roof_profile = [
        (-0.92, 1.35),
        (-0.82, 1.43),
        (0.28, 1.44),
        (0.42, 1.36),
    ]
    add_extruded_profile_x(bm_paint, roof_profile, half_width_x=0.69, x_taper_top=0.96, z_ref_min=1.35, z_ref_max=1.44)

    # Side mirrors (body-colored caps)
    for sx in (-0.94, 0.94):
        add_box(bm_paint, (sx, 0.68, 0.98), (0.18, 0.14, 0.10), bevel=0.02)

    # Dark lower bumpers, grille, wheel arch surrounds & B-pillars
    add_box(bm_dark, (0.0, 2.24, 0.50), (1.30, 0.10, 0.22), bevel=0.015)   # front grille
    add_box(bm_dark, (0.0, 2.22, 0.27), (1.68, 0.14, 0.12), bevel=0.015)   # front air dam
    add_box(bm_dark, (0.0, -2.23, 0.30), (1.66, 0.12, 0.16), bevel=0.015)  # rear diffuser
    for sx in (-0.70, 0.70):
        add_box(bm_dark, (sx, -0.22, 1.15), (0.06, 0.12, 0.44))            # B-pillar

    # Headlights (front +Y) and Taillights (rear -Y)
    for sx in (-0.66, 0.66):
        add_box(bm_head, (sx, 2.21, 0.66), (0.34, 0.14, 0.13), bevel=0.02)
        add_box(bm_tail, (sx, -2.22, 0.74), (0.40, 0.10, 0.14), bevel=0.015)
    # Rear reflective strip & license plate trim
    add_box(bm_chrome, (0.0, 2.28, 0.53), (0.28, 0.04, 0.06))
    add_box(bm_chrome, (0.0, -2.26, 0.56), (0.46, 0.04, 0.14))

    # 4 Wheels: tires + metallic alloy rims
    for wx in (-0.82, 0.82):
        for wy in (-1.36, 1.38):
            add_cyl(bm_tire, (wx, wy, 0.33), 0.33, 0.23, segs=18, rot_euler=(0, math.pi * 0.5, 0))
            rim_x = wx + (0.045 if wx > 0 else -0.045)
            add_cyl(bm_chrome, (rim_x, wy, 0.33), 0.21, 0.17, segs=14, rot_euler=(0, math.pi * 0.5, 0))

    return [
        (bm_paint, m_paint),
        (bm_glass, m_glass),
        (bm_tire, m_tire),
        (bm_chrome, m_chrome),
        (bm_dark, m_dark),
        (bm_head, m_headlight),
        (bm_tail, m_taillight),
    ]


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    glb_only = "--glb-only" in argv
    only_asset = None
    if "--only" in argv:
        idx = argv.index("--only")
        if idx + 1 < len(argv):
            only_asset = argv[idx + 1]

    GLB_URBAN_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    common.clear_scene()

    m_white_metal = make_mat("Mat_WhiteMetal", (0.76, 0.75, 0.72), 0.42, 0.25)
    m_dark_metal = make_mat("Mat_DarkMetal", (0.14, 0.16, 0.18), 0.45, 0.70)
    m_chrome = make_mat("Mat_Chrome", (0.72, 0.74, 0.76), 0.18, 0.90)
    m_solar_glass = make_mat("Mat_SolarTube", (0.06, 0.12, 0.24), 0.12, 0.35)
    m_wood = make_mat("Mat_TeakWood", (0.38, 0.24, 0.13), 0.65, 0.0)
    m_green_bin = make_mat("Mat_GreenBin", (0.14, 0.36, 0.22), 0.50, 0.0)
    m_red_accent = make_mat("Mat_CoralAccent", (0.74, 0.22, 0.18), 0.48, 0.0)
    m_cream = make_mat("Mat_Cream", (0.86, 0.82, 0.72), 0.55, 0.0)
    m_scooter_paint = make_mat("Mat_ScooterPaint", (0.20, 0.44, 0.64), 0.28, 0.35)
    m_sedan_paint = make_mat("Mat_SedanPaint", (0.72, 0.74, 0.76), 0.22, 0.52)
    m_glass = make_mat("Mat_Windshield", (0.07, 0.10, 0.14), 0.06, 0.18)
    m_tire = make_mat("Mat_Tire", (0.04, 0.04, 0.04), 0.86, 0.0)
    m_headlight = make_mat("Mat_Headlight", (0.96, 0.94, 0.86), 0.12, 0.10, emissive=(0.95, 0.90, 0.76))
    m_taillight = make_mat("Mat_Taillight", (0.78, 0.10, 0.08), 0.16, 0.08, emissive=(0.88, 0.12, 0.08))
    m_signal_green = make_mat("Mat_SignalGreen", (0.12, 0.88, 0.32), 0.2, 0.0, emissive=(0.12, 0.88, 0.32))
    m_signal_red = make_mat("Mat_SignalRed", (0.92, 0.18, 0.12), 0.2, 0.0, emissive=(0.92, 0.18, 0.12))

    def should_build(tag: str) -> bool:
        return only_asset is None or only_asset == tag

    # 1. AC Unit
    if should_build("ac_unit"):
        bm1, bm2 = bmesh.new(), bmesh.new()
        add_box(bm1, (0, 0.14, 0.28), (0.76, 0.28, 0.52), bevel=0.015)
        add_cyl(bm2, (-0.14, 0.285, 0.28), 0.18, 0.02, segs=16, rot_euler=(math.pi * 0.5, 0, 0))
        add_box(bm2, (-0.28, 0.12, 0.0), (0.04, 0.32, 0.04))
        add_box(bm2, (0.28, 0.12, 0.0), (0.04, 0.32, 0.04))
        export_selected(make_obj("ACUnit", [(bm1, m_white_metal), (bm2, m_dark_metal)]), GLB_URBAN_DIR / "r2_ac_unit.glb")

    # 2. Solar Water Heater
    if should_build("solar_heater"):
        bm1, bm2, bm3 = bmesh.new(), bmesh.new(), bmesh.new()
        add_cyl(bm1, (0, 0, 1.05), 0.22, 1.75, segs=16, rot_euler=(0, math.pi * 0.5, 0))
        add_box(bm2, (0, 0.58, 0.55), (1.65, 1.35, 0.06))
        add_box(bm3, (-0.75, 0.2, 0.5), (0.05, 0.9, 1.0))
        add_box(bm3, (0.75, 0.2, 0.5), (0.05, 0.9, 1.0))
        export_selected(make_obj("SolarHeater", [(bm1, m_chrome), (bm2, m_solar_glass), (bm3, m_dark_metal)]), GLB_URBAN_DIR / "r2_solar_heater.glb")

    # 3. Rooftop Stainless Water Tank
    if should_build("water_tank"):
        bm1, bm2 = bmesh.new(), bmesh.new()
        add_cyl(bm1, (0, 0, 1.05), 0.62, 1.45, segs=18)
        add_box(bm2, (0, 0, 0.16), (1.05, 1.05, 0.32))
        export_selected(make_obj("WaterTank", [(bm1, m_chrome), (bm2, m_dark_metal)]), GLB_URBAN_DIR / "r2_water_tank.glb")

    # 4. Traffic Light Pole
    if should_build("traffic_light"):
        bm1, bm2, bm3 = bmesh.new(), bmesh.new(), bmesh.new()
        add_cyl(bm1, (0, 0, 2.9), 0.11, 5.8, segs=12)
        add_cyl(bm1, (1.8, 0, 5.5), 0.08, 3.8, segs=10, rot_euler=(0, math.pi * 0.5, 0))
        add_box(bm1, (2.4, 0, 5.25), (1.35, 0.28, 0.42), bevel=0.02)
        add_cyl(bm2, (2.05, 0.15, 5.25), 0.11, 0.04, segs=12, rot_euler=(math.pi * 0.5, 0, 0))
        add_cyl(bm3, (2.75, 0.15, 5.25), 0.11, 0.04, segs=12, rot_euler=(math.pi * 0.5, 0, 0))
        export_selected(make_obj("TrafficLight", [(bm1, m_dark_metal), (bm2, m_signal_green), (bm3, m_signal_red)]), GLB_URBAN_DIR / "r2_traffic_light.glb")

    # 5. Bus Shelter
    if should_build("bus_shelter"):
        bm1, bm2, bm3 = bmesh.new(), bmesh.new(), bmesh.new()
        add_box(bm1, (0, 0, 2.55), (4.2, 1.55, 0.10), bevel=0.02)  # roof
        for px in (-1.85, 0.0, 1.85):
            add_cyl(bm1, (px, -0.55, 1.25), 0.06, 2.5, segs=10)
        add_box(bm2, (0, -0.52, 1.35), (3.7, 0.04, 1.9))  # glass back
        add_box(bm3, (0, -0.15, 0.45), (2.8, 0.46, 0.06), bevel=0.01)  # bench
        export_selected(make_obj("BusShelter", [(bm1, m_dark_metal), (bm2, m_glass), (bm3, m_wood)]), GLB_URBAN_DIR / "r2_bus_shelter.glb")

    # 6. Coastal Bench
    if should_build("bench"):
        bm1, bm2 = bmesh.new(), bmesh.new()
        add_box(bm1, (0, 0, 0.44), (1.75, 0.48, 0.06), bevel=0.01)
        add_box(bm1, (0, -0.22, 0.72), (1.75, 0.05, 0.34), bevel=0.01)
        add_box(bm2, (-0.72, 0, 0.22), (0.06, 0.44, 0.44))
        add_box(bm2, (0.72, 0, 0.22), (0.06, 0.44, 0.44))
        export_selected(make_obj("Bench", [(bm1, m_wood), (bm2, m_dark_metal)]), GLB_URBAN_DIR / "r2_bench.glb")

    # 7. Dual Trash Bin
    if should_build("trash_bin"):
        bm1, bm2 = bmesh.new(), bmesh.new()
        add_box(bm1, (-0.22, 0, 0.42), (0.38, 0.36, 0.84), bevel=0.02)
        add_box(bm1, (0.22, 0, 0.42), (0.38, 0.36, 0.84), bevel=0.02)
        add_box(bm2, (0, 0, 0.90), (0.88, 0.42, 0.08), bevel=0.015)
        export_selected(make_obj("TrashBin", [(bm1, m_green_bin), (bm2, m_dark_metal)]), GLB_URBAN_DIR / "r2_trash_bin.glb")

    # 8. Parked Electric Scooter (Sanya iconic street prop!)
    if should_build("scooter"):
        bm1, bm2, bm3 = bmesh.new(), bmesh.new(), bmesh.new()
        add_cyl(bm1, (0, -0.58, 0.24), 0.24, 0.11, segs=14, rot_euler=(0, math.pi * 0.5, 0))
        add_cyl(bm1, (0, 0.58, 0.24), 0.24, 0.11, segs=14, rot_euler=(0, math.pi * 0.5, 0))
        add_box(bm2, (0, -0.1, 0.42), (0.34, 0.92, 0.24), bevel=0.04)  # body
        add_box(bm2, (0, 0.46, 0.82), (0.22, 0.18, 0.58), bevel=0.03)  # stem apron
        add_box(bm1, (0, -0.22, 0.60), (0.26, 0.52, 0.10), bevel=0.03)  # seat
        add_box(bm3, (0, 0.46, 1.08), (0.66, 0.06, 0.05), bevel=0.01)  # handlebars
        export_selected(make_obj("Scooter", [(bm1, m_tire), (bm2, m_scooter_paint), (bm3, m_chrome)]), GLB_URBAN_DIR / "r2_scooter.glb")

    # 9. Parked Sedan (sculpted coastal sedan with sloped windshield, roof, wheel rims, headlights/taillights)
    if should_build("sedan"):
        sedan_parts = build_sedan_parts(
            m_sedan_paint, m_glass, m_tire, m_chrome, m_dark_metal, m_headlight, m_taillight
        )
        export_selected(make_obj("Sedan", sedan_parts), GLB_URBAN_DIR / "r2_sedan.glb")

    # 10. Beach Umbrella
    if should_build("beach_umbrella"):
        bm1, bm2, bm3 = bmesh.new(), bmesh.new(), bmesh.new()
        add_cyl(bm1, (0, 0, 1.25), 0.035, 2.5, segs=8)
        m_can = Matrix.Translation((0, 0, 2.38))
        bmesh.ops.create_cone(bm2, cap_ends=True, cap_tris=False, segments=10, radius1=1.45, radius2=0.08, depth=0.45, matrix=m_can)
        add_box(bm3, (-0.75, 0, 0.26), (0.58, 1.65, 0.08), bevel=0.02)  # lounger
        add_box(bm3, (0.75, 0, 0.26), (0.58, 1.65, 0.08), bevel=0.02)
        export_selected(make_obj("BeachUmbrella", [(bm1, m_wood), (bm2, m_cream), (bm3, m_wood)]), GLB_URBAN_DIR / "r2_beach_umbrella.glb")

    # 11. Lifeguard Post
    if should_build("lifeguard_post"):
        bm1, bm2 = bmesh.new(), bmesh.new()
        for lx in (-1.0, 1.0):
            for ly in (-1.0, 1.0):
                add_cyl(bm1, (lx, ly, 1.4), 0.08, 2.8, segs=8)
        add_box(bm1, (0, 0, 2.1), (2.4, 2.4, 0.14))  # deck
        add_box(bm2, (0, 0, 3.05), (2.1, 2.1, 1.75))  # cabin
        add_box(bm1, (0, 0, 4.1), (2.7, 2.7, 0.16), bevel=0.02)  # roof
        export_selected(make_obj("LifeguardPost", [(bm1, m_wood), (bm2, m_red_accent)]), GLB_URBAN_DIR / "r2_lifeguard_post.glb")

    if not glb_only and only_asset is None:
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "r2_urban_kit.blend"))
    print("[r2_urban_kit.py] OK ->", GLB_URBAN_DIR)


if __name__ == "__main__":
    main()
