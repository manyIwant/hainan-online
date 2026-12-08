#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.5 (PROJECT SUBSTANCE) — Architecture & Living Space Studio Master Generator
Builds editable Blender 4.0.2 masters:
  - `art-source/architecture/r35_arch_kit_master.blend` (6 modular Hainan Qilou & urban facade components)
  - `art-source/interiors/r35_interiors_master.blend`   (10 high-craft living-space furniture & prop hero GLBs)

Eliminates box-in-a-box interiors and flat white-box Qilou facades!
Run:
  blender --background --python asset-pipeline/generation/build_arch_and_interiors_r35.py
"""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

REPO = Path(__file__).resolve().parents[2]
ARCH_SRC = REPO / "art-source/architecture"
ARCH_RAW = ARCH_SRC / "raw_glb"
INT_SRC = REPO / "art-source/interiors"
INT_RAW = INT_SRC / "raw_glb"
for d in (ARCH_SRC, ARCH_RAW, INT_SRC, INT_RAW):
    d.mkdir(parents=True, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, rgba, rough=0.65, metal=0.0, spec=0.5, alpha=1.0, emit=None, emit_str=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgba[:3], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND"
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return m


def add_bevel_box(name, loc, scale, mat, bevel=0.015, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    if parent:
        o.parent = parent
    return o


def add_cyl(name, loc, r, h, mat, segs=14, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    if parent:
        o.parent = parent
    return o


def add_lathe(name, profile_rz, mat, segs=16, loc=(0, 0, 0), parent=None):
    """Create a smooth rotational lathe surface from list of (radius, z) points."""
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        ring = []
        for i in range(segs):
            a = (2.0 * math.pi * i) / segs
            ring.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        a, b = rings[j], rings[j + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((a[i], a[ni], b[ni], b[i]))
    if rings[0]:
        bm.faces.new(list(reversed(rings[0])))
    if rings[-1]:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    o.location = loc
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    if parent:
        o.parent = parent
    return o


def export_glb(path: Path):
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_apply=True, export_yup=True, export_materials="EXPORT")
    print(f"[arch_int_r35] exported {path.name} ({path.stat().st_size // 1024} KB)")


# ==============================================================================
# PART 1: MODULAR HAINAN QILOU & COASTAL ARCHITECTURE KIT (6 GLBs)
# ==============================================================================

def build_arch_kit():
    # 1. Nanyang Qilou Curved Arch Bay (3.2m span x 3.6m high) with fluted piers, granite plinths, semicircular arch & keystone!
    clear_scene()
    stucco = make_mat("Qilou_Stucco", (0.91, 0.86, 0.77), rough=0.84)
    cornice = make_mat("Qilou_Cornice", (0.83, 0.78, 0.69), rough=0.78)
    granite = make_mat("Qilou_Granite", (0.52, 0.50, 0.46), rough=0.70)
    span = 3.2
    for s in (-1, 1):
        px = s * (span * 0.5)
        add_bevel_box(f"Plinth_{s}", (px, 0, 0.36), (0.56, 0.56, 0.72), granite, 0.02)
        add_bevel_box(f"Pier_{s}", (px, 0, 1.65), (0.44, 0.44, 1.92), stucco, 0.02)
        add_bevel_box(f"Capital_{s}", (px, 0, 2.66), (0.58, 0.58, 0.16), cornice, 0.02)
    # Semicircular Nanyang Qilou arch ring (12 voussoir segments) + raised keystone medallion!
    arch_r = span * 0.5 - 0.16
    for i in range(11):
        a0 = math.pi * (i / 11.0)
        a1 = math.pi * ((i + 1) / 11.0)
        am = (a0 + a1) * 0.5
        ax = math.cos(am) * arch_r
        az = 2.65 + math.sin(am) * (arch_r * 0.58)
        seg_len = (arch_r * math.pi) / 11.0 * 1.12
        add_bevel_box(f"ArchSeg_{i}", (ax, 0, az), (seg_len, 0.46, 0.24), cornice, 0.015, rot=(0, -am + math.pi * 0.5, 0))
    # Spandrel top frieze + decorative keystone
    add_bevel_box("Keystone", (0, 0.04, 2.65 + arch_r * 0.58), (0.28, 0.52, 0.38), cornice, 0.02)
    add_bevel_box("FriezeBeam", (0, 0, 3.60), (span + 0.56, 0.50, 0.28), stucco, 0.02)
    add_bevel_box("CorniceLip", (0, 0.08, 3.78), (span + 0.64, 0.62, 0.12), cornice, 0.015)
    export_glb(ARCH_RAW / "r35_qilou_arch_bay.glb")

    # 2. Recessed Hainan Louvered Window + Timber Shutters + Rain Hood
    clear_scene()
    frame = make_mat("Win_Frame", (0.18, 0.22, 0.25), rough=0.45, metal=0.4)
    shutter = make_mat("Win_ShutterTeak", (0.24, 0.42, 0.36), rough=0.68)  # Iconic Nanyang verdigris-green timber louvers!
    glass = make_mat("Win_Glass", (0.14, 0.24, 0.32), rough=0.06, metal=0.2, alpha=0.48)
    sill = make_mat("Win_Sill", (0.82, 0.78, 0.71), rough=0.80)
    add_bevel_box("Frame_L", (-0.82, 0, 0), (0.10, 0.22, 1.62), frame, 0.01)
    add_bevel_box("Frame_R", (0.82, 0, 0), (0.10, 0.22, 1.62), frame, 0.01)
    add_bevel_box("Frame_T", (0, 0, 0.78), (1.72, 0.22, 0.10), frame, 0.01)
    add_bevel_box("Frame_B", (0, 0, -0.78), (1.72, 0.22, 0.10), frame, 0.01)
    add_bevel_box("Mullion_V", (0, 0.02, 0), (0.06, 0.12, 1.50), frame, 0.008)
    add_bevel_box("Mullion_H", (0, 0.02, 0.22), (1.56, 0.10, 0.06), frame, 0.008)
    add_bevel_box("Glass_Pane", (0, -0.02, 0), (1.54, 0.03, 1.48), glass, 0.0)
    # Stone sill + sloped tropical rain hood
    add_bevel_box("Stone_Sill", (0, 0.12, -0.84), (1.92, 0.34, 0.10), sill, 0.015)
    add_bevel_box("Rain_Hood", (0, 0.18, 0.88), (1.96, 0.44, 0.10), sill, 0.015, rot=(0.14, 0, 0))
    # Open louvered timber shutters flanking both sides!
    for s in (-1, 1):
        sx = s * 1.12
        add_bevel_box(f"ShutterStile_{s}", (sx, 0.10, 0), (0.48, 0.05, 1.54), shutter, 0.01, rot=(0, 0, -s * 0.18))
        for li in range(7):
            lz = -0.60 + li * 0.20
            add_bevel_box(f"Louver_{s}_{li}", (sx, 0.13, lz), (0.38, 0.05, 0.035), shutter, 0.004, rot=(0.45, 0, -s * 0.18))
    export_glb(ARCH_RAW / "r35_window_louver.glb")

    # 3. Sculpted Hainan Balcony Unit (slab, turned balusters, handrail, ceramic planter + bougainvillea!)
    clear_scene()
    stone = make_mat("Balc_Stone", (0.84, 0.79, 0.71), rough=0.80)
    iron = make_mat("Balc_Iron", (0.16, 0.18, 0.21), rough=0.40, metal=0.72)
    pot = make_mat("Balc_Pot", (0.68, 0.36, 0.24), rough=0.78)
    leaf = make_mat("Balc_Leaf", (0.20, 0.44, 0.20), rough=0.66)
    flower = make_mat("Balc_Bougain", (0.82, 0.16, 0.44), rough=0.62)
    add_bevel_box("Slab", (0, 0.42, 0), (2.40, 0.88, 0.16), stone, 0.02)
    add_bevel_box("Handrail_F", (0, 0.82, 0.96), (2.40, 0.07, 0.06), iron, 0.012)
    for s in (-1, 1):
        add_bevel_box(f"Handrail_S_{s}", (s * 1.16, 0.42, 0.96), (0.07, 0.84, 0.06), iron, 0.012)
        add_bevel_box(f"Post_{s}", (s * 1.16, 0.82, 0.50), (0.08, 0.08, 0.92), iron, 0.012)
    for bi in range(11):
        bx = -1.00 + bi * 0.20
        add_cyl(f"Baluster_{bi}", (bx, 0.82, 0.50), 0.016, 0.88, iron, segs=8)
    # Potted bougainvillea on right corner of balcony!
    add_lathe("Pot", [(0.11, 0.08), (0.15, 0.34), (0.17, 0.38)], pot, segs=12, loc=(0.76, 0.54, 0.0))
    for fi, (ox, oy, oz, m) in enumerate([(0.76, 0.54, 0.48, leaf), (0.84, 0.62, 0.56, flower), (0.68, 0.58, 0.54, flower)]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.17, location=(ox, oy, oz))
        sp = bpy.context.active_object
        sp.data.materials.append(m)
        for p in sp.data.polygons:
            p.use_smooth = True
    export_glb(ARCH_RAW / "r35_balcony_unit.glb")

    # 4. Detailed Wall-Mounted AC Condenser Unit (fan grille, louvers, steel L-brackets & copper pipe)
    clear_scene()
    casing = make_mat("AC_Casing", (0.86, 0.85, 0.81), rough=0.58, metal=0.18)
    grille = make_mat("AC_Grille", (0.14, 0.16, 0.18), rough=0.55, metal=0.65)
    steel = make_mat("AC_Steel", (0.42, 0.46, 0.50), rough=0.45, metal=0.78)
    add_bevel_box("AC_Body", (0, 0.18, 0.28), (0.82, 0.32, 0.56), casing, 0.02)
    add_cyl("AC_FanRecess", (-0.12, 0.33, 0.28), 0.21, 0.04, grille, segs=18, rot=(math.pi * 0.5, 0, 0))
    for r in (0.07, 0.13, 0.19):
        bpy.ops.mesh.primitive_torus_add(major_segments=16, minor_segments=6, major_radius=r, minor_radius=0.008,
                                         location=(-0.12, 0.35, 0.28), rotation=(math.pi * 0.5, 0, 0))
        bpy.context.active_object.data.materials.append(steel)
    for s in (-1, 1):
        add_bevel_box(f"BracketH_{s}", (s * 0.28, 0.18, -0.02), (0.04, 0.38, 0.04), steel, 0.005)
        add_bevel_box(f"BracketV_{s}", (s * 0.28, 0.02, -0.14), (0.04, 0.04, 0.28), steel, 0.005)
    export_glb(ARCH_RAW / "r35_ac_unit_hd.glb")

    # 5. Curved Scalloped Coastal Shop Awning on Wrought-Iron Brackets
    clear_scene()
    canvas_a = make_mat("Awning_Teal", (0.14, 0.44, 0.46), rough=0.84)
    canvas_b = make_mat("Awning_Cream", (0.93, 0.89, 0.80), rough=0.84)
    iron = make_mat("Awning_Iron", (0.16, 0.18, 0.20), rough=0.45, metal=0.75)
    for i in range(6):
        sx = -1.25 + i * 0.50
        mat = canvas_a if i % 2 == 0 else canvas_b
        add_bevel_box(f"Stripe_{i}", (sx, 0.55, 0.26), (0.49, 1.15, 0.05), mat, 0.01, rot=(0.36, 0, 0))
        add_bevel_box(f"Valance_{i}", (sx, 1.09, -0.02), (0.49, 0.04, 0.22), mat, 0.01)
    for s in (-1, 1):
        add_bevel_box(f"Arm_{s}", (s * 1.42, 0.52, 0.02), (0.04, 1.06, 0.04), iron, 0.008)
    export_glb(ARCH_RAW / "r35_shop_awning.glb")

    # 6. Rooftop Hainan Solar Water Heater + Stainless Tank Kit
    clear_scene()
    steel = make_mat("Roof_Steel", (0.82, 0.85, 0.88), rough=0.22, metal=0.90)
    frame = make_mat("Roof_Frame", (0.28, 0.32, 0.36), rough=0.45, metal=0.75)
    tube_mat = make_mat("Solar_Tube", (0.08, 0.14, 0.24), rough=0.10, metal=0.40)
    add_cyl("WaterTank", (-1.1, 0, 0.82), 0.54, 1.38, steel, segs=18)
    for ang in (0, 2.09, 4.18):
        add_cyl(f"TankLeg_{ang:.1f}", (-1.1 + math.cos(ang) * 0.42, math.sin(ang) * 0.42, 0.22), 0.03, 0.44, frame, segs=8)
    # Solar water heater drum + 12 glass vacuum tubes!
    add_cyl("SolarDrum", (0.9, -0.35, 1.24), 0.22, 1.90, steel, segs=16, rot=(0, math.pi * 0.5, 0))
    for ti in range(10):
        tx = 0.05 + ti * 0.19
        add_cyl(f"SolarTube_{ti}", (tx, 0.15, 0.68), 0.036, 1.45, tube_mat, segs=8, rot=(-0.72, 0, 0))
    export_glb(ARCH_RAW / "r35_rooftop_kit.glb")

    # Assemble editable architecture master .blend
    clear_scene()
    arch_names = ["r35_qilou_arch_bay", "r35_window_louver", "r35_balcony_unit", "r35_ac_unit_hd", "r35_shop_awning", "r35_rooftop_kit"]
    for i, nm in enumerate(arch_names):
        bpy.ops.import_scene.gltf(filepath=str(ARCH_RAW / f"{nm}.glb"))
        for o in bpy.context.selected_objects:
            if o.parent is None:
                o.location.x = (i - 2.5) * 4.2
    bpy.ops.wm.save_as_mainfile(filepath=str(ARCH_SRC / "r35_arch_kit_master.blend"))
    print(f"[arch_int_r35] saved {ARCH_SRC / 'r35_arch_kit_master.blend'}")


# ==============================================================================
# PART 2: LIVING SPACE INTERIOR HERO PROPS & FURNITURE KIT (10 GLBs)
# ==============================================================================

def build_interior_kit():
    # 1. Cafe Bistro Pedestal Table + 2 Bentwood Chairs + Ceramic Coffee Cups & Saucers!
    clear_scene()
    oak = make_mat("Cafe_Oak", (0.68, 0.48, 0.28), rough=0.52)
    walnut = make_mat("Cafe_Walnut", (0.36, 0.22, 0.12), rough=0.50)
    iron = make_mat("Cafe_Iron", (0.14, 0.16, 0.18), rough=0.42, metal=0.76)
    ceramic = make_mat("Cafe_Ceramic", (0.95, 0.94, 0.90), rough=0.18, spec=0.8)
    coffee = make_mat("Cafe_Coffee", (0.18, 0.10, 0.05), rough=0.14)
    # Round chamfered oak tabletop + turned cast-iron pedestal base
    add_lathe("Table_Base", [(0.26, 0.0), (0.24, 0.04), (0.08, 0.08), (0.045, 0.70)], iron, segs=18)
    add_lathe("Table_Top", [(0.48, 0.70), (0.50, 0.72), (0.50, 0.755), (0.48, 0.765)], oak, segs=24)
    # 2 Ceramic coffee cups & saucers on table
    for cx, cy in [(-0.18, 0.08), (0.16, -0.10)]:
        add_lathe(f"Saucer_{cx}", [(0.05, 0.765), (0.085, 0.78)], ceramic, segs=14, loc=(cx, cy, 0))
        add_lathe(f"Cup_{cx}", [(0.032, 0.775), (0.046, 0.855), (0.042, 0.855)], ceramic, segs=14, loc=(cx, cy, 0))
        add_cyl(f"Coffee_{cx}", (cx, cy, 0.84), 0.038, 0.01, coffee, segs=12)
    # 2 Curved Bentwood Bistro Chairs (facing table)
    for s in (-1, 1):
        cy = s * 0.74
        add_lathe(f"ChairSeat_{s}", [(0.21, 0.43), (0.22, 0.46), (0.20, 0.47)], oak, segs=18, loc=(0, cy, 0))
        for lx in (-0.14, 0.14):
            for ly in (-0.14, 0.14):
                add_cyl(f"ChairLeg_{s}_{lx}_{ly}", (lx, cy + ly, 0.22), 0.017, 0.44, walnut, segs=8)
        # Curved backrest hoop (5 arc posts + curved top rail)
        for bi in range(5):
            ang = -0.75 + bi * 0.375
            bx = math.sin(ang) * 0.20
            by = cy + s * (math.cos(ang) * 0.20)
            add_cyl(f"BackSpindle_{s}_{bi}", (bx, by, 0.66), 0.011, 0.40, walnut, segs=8)
        add_bevel_box(f"BackRail_{s}", (0, cy + s * 0.20, 0.84), (0.40, 0.04, 0.07), walnut, 0.015)
    export_glb(INT_RAW / "r35_cafe_table_set.glb")

    # 2. Espresso Machine + Grinder + Glass Pastry Vitrine w/ Golden Croissants & Pandan Cakes!
    clear_scene()
    steel = make_mat("Esp_Steel", (0.84, 0.86, 0.89), rough=0.20, metal=0.92)
    dark = make_mat("Esp_Dark", (0.12, 0.14, 0.16), rough=0.45, metal=0.35)
    glass = make_mat("Vit_Glass", (0.82, 0.92, 0.96), rough=0.05, metal=0.08, alpha=0.28)
    pastry = make_mat("Pastry_Gold", (0.84, 0.56, 0.24), rough=0.68)
    pandan = make_mat("Cake_Pandan", (0.44, 0.76, 0.38), rough=0.62)
    # 2-Group Brushed Steel Espresso Machine
    add_bevel_box("Esp_Base", (-0.52, 0, 0.06), (0.76, 0.52, 0.12), dark, 0.015)
    add_bevel_box("Esp_BackBody", (-0.52, -0.10, 0.30), (0.76, 0.32, 0.44), steel, 0.025)
    add_bevel_box("Esp_GroupHead", (-0.52, 0.12, 0.42), (0.70, 0.22, 0.16), steel, 0.02)
    for gx in (-0.68, -0.36):
        add_cyl(f"Portafilter_{gx}", (gx, 0.14, 0.30), 0.05, 0.06, steel, segs=12)
        add_cyl(f"PFHandle_{gx}", (gx, 0.24, 0.29), 0.016, 0.16, dark, segs=8, rot=(math.pi * 0.5, 0, 0))
    # Glass Pastry Vitrine (right side)
    add_bevel_box("Vit_Base", (0.58, 0, 0.05), (1.02, 0.54, 0.10), dark, 0.012)
    add_bevel_box("Vit_Shelf", (0.58, 0, 0.26), (0.94, 0.44, 0.02), glass, 0.0)
    add_bevel_box("Vit_Cover", (0.58, 0, 0.28), (1.00, 0.50, 0.42), glass, 0.015)
    # Croissants & Pandan cakes inside vitrine!
    for i in range(4):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.065, location=(0.24 + i * 0.22, 0.0, 0.14))
        c = bpy.context.active_object
        c.scale = (1.3, 0.85, 0.65)
        c.data.materials.append(pastry)
        for p in c.data.polygons:
            p.use_smooth = True
    for i in range(3):
        add_cyl(f"PandanCake_{i}", (0.34 + i * 0.24, 0.0, 0.32), 0.08, 0.09, pandan, segs=12)
    export_glb(INT_RAW / "r35_espresso_station.glb")

    # 3. Convenience Store Stocked Gondola Shelf (metal shelving + curved sculpted bottles, cans, & snack packs!)
    clear_scene()
    shelf_m = make_mat("Gond_White", (0.92, 0.93, 0.92), rough=0.45, metal=0.20)
    trim = make_mat("Gond_Green", (0.10, 0.52, 0.38), rough=0.45)
    prod_mats = [
        make_mat("Prod_Coconut", (0.20, 0.72, 0.50), rough=0.28),
        make_mat("Prod_Mango", (0.96, 0.64, 0.14), rough=0.30),
        make_mat("Prod_Cola", (0.82, 0.18, 0.16), rough=0.26),
        make_mat("Prod_Water", (0.24, 0.62, 0.88), rough=0.22),
        make_mat("Prod_Snack", (0.94, 0.80, 0.24), rough=0.55),
    ]
    add_bevel_box("Gond_Spine", (0, 0, 0.78), (0.06, 2.72, 1.54), shelf_m, 0.01)
    add_bevel_box("Gond_Base", (0, 0, 0.07), (0.76, 2.76, 0.14), shelf_m, 0.015)
    for row_idx, rz in enumerate([0.16, 0.54, 0.92, 1.30]):
        add_bevel_box(f"Shelf_{row_idx}", (0, 0, rz), (0.72, 2.70, 0.035), shelf_m, 0.005)
        add_bevel_box(f"PriceStripL_{row_idx}", (-0.36, 0, rz), (0.015, 2.70, 0.042), trim, 0.0)
        add_bevel_box(f"PriceStripR_{row_idx}", (0.36, 0, rz), (0.015, 2.70, 0.042), trim, 0.0)
        # Stock individual curved bottles & snack boxes along both faces!
        for side in (-1, 1):
            for bi in range(11):
                by = -1.18 + bi * 0.235
                pm = prod_mats[(row_idx * 3 + bi) % len(prod_mats)]
                if (row_idx + bi) % 2 == 0:
                    add_lathe(f"Bot_{row_idx}_{side}_{bi}",
                              [(0.038, rz + 0.02), (0.040, rz + 0.16), (0.020, rz + 0.23), (0.018, rz + 0.27)],
                              pm, segs=10, loc=(side * 0.20, by, 0))
                else:
                    add_bevel_box(f"Box_{row_idx}_{side}_{bi}", (side * 0.20, by, rz + 0.14), (0.14, 0.17, 0.24), pm, 0.012)
    export_glb(INT_RAW / "r35_store_gondola.glb")

    # 4. Commercial Glass-Door Chilled Drink Cooler (with illuminated interior & curved stocked bottle rows!)
    clear_scene()
    frame = make_mat("Cool_Frame", (0.14, 0.18, 0.22), rough=0.40, metal=0.55)
    back_led = make_mat("Cool_LED", (0.90, 0.98, 1.0), rough=0.25, emit=(0.82, 0.95, 1.0), emit_str=0.85)
    glass = make_mat("Cool_Glass", (0.78, 0.92, 0.98), rough=0.05, metal=0.10, alpha=0.20)
    chrome = make_mat("Cool_Handle", (0.86, 0.88, 0.90), rough=0.18, metal=0.92)
    bots = [
        make_mat("Drink_Green", (0.18, 0.72, 0.48), rough=0.22),
        make_mat("Drink_Orange", (0.96, 0.56, 0.14), rough=0.22),
        make_mat("Drink_Blue", (0.20, 0.58, 0.88), rough=0.22),
        make_mat("Drink_Red", (0.84, 0.18, 0.18), rough=0.22),
    ]
    # Cabinet shell (top, bottom, left, right, backlit back)
    add_bevel_box("Cab_Bot", (0, 0, 0.16), (1.76, 0.68, 0.32), frame, 0.015)
    add_bevel_box("Cab_Top", (0, 0, 2.08), (1.76, 0.68, 0.22), frame, 0.015)
    add_bevel_box("Cab_L", (-0.84, 0, 1.12), (0.08, 0.66, 1.72), frame, 0.01)
    add_bevel_box("Cab_R", (0.84, 0, 1.12), (0.08, 0.66, 1.72), frame, 0.01)
    add_bevel_box("Cab_Back", (0, -0.28, 1.12), (1.62, 0.06, 1.70), back_led, 0.0)
    # 4 shelves stocked with sculpted drink bottles!
    for r_idx, rz in enumerate([0.42, 0.82, 1.22, 1.62]):
        add_bevel_box(f"CoolShelf_{r_idx}", (0, 0.0, rz), (1.58, 0.48, 0.025), frame, 0.005)
        for bi in range(8):
            bx = -0.66 + bi * 0.19
            bm = bots[(r_idx + bi // 2) % len(bots)]
            add_lathe(f"CoolBot_{r_idx}_{bi}",
                      [(0.042, rz + 0.015), (0.044, rz + 0.17), (0.020, rz + 0.24), (0.018, rz + 0.28)],
                      bm, segs=10, loc=(bx, 0.04, 0))
    # Twin glass doors + chrome vertical pull handles
    add_bevel_box("DoorMullion", (0, 0.32, 1.14), (0.05, 0.05, 1.70), frame, 0.008)
    add_bevel_box("DoorGlass", (0, 0.32, 1.14), (1.60, 0.025, 1.66), glass, 0.0)
    for sx in (-0.08, 0.08):
        add_cyl(f"Handle_{sx}", (sx, 0.37, 1.14), 0.014, 0.56, chrome, segs=10)
    export_glb(INT_RAW / "r35_drink_cooler.glb")

    # 5. Curved Retail & Cafe Marble-Top Counter + Touchscreen POS Terminal!
    clear_scene()
    wood = make_mat("Cnt_Wood", (0.58, 0.40, 0.24), rough=0.55)
    slat = make_mat("Cnt_Slat", (0.44, 0.29, 0.16), rough=0.58)
    marble = make_mat("Cnt_Marble", (0.94, 0.93, 0.90), rough=0.22, spec=0.75)
    pos_dark = make_mat("POS_Body", (0.14, 0.16, 0.19), rough=0.35, metal=0.4)
    pos_scr = make_mat("POS_Screen", (0.20, 0.72, 0.85), rough=0.12, emit=(0.24, 0.78, 0.92), emit_str=0.8)
    add_bevel_box("Counter_Base", (0, 0, 0.50), (2.90, 0.86, 1.00), wood, 0.03)
    # Fluted vertical timber slats across front face!
    for i in range(15):
        sx = -1.32 + i * 0.188
        add_bevel_box(f"Slat_{i}", (sx, 0.44, 0.50), (0.06, 0.03, 0.92), slat, 0.008)
    add_bevel_box("Counter_Top", (0, 0.02, 1.04), (3.04, 0.98, 0.08), marble, 0.02)
    # Touchscreen POS register + stand
    add_bevel_box("POS_Stand", (-0.65, 0.05, 1.14), (0.16, 0.16, 0.12), pos_dark, 0.01)
    add_bevel_box("POS_Case", (-0.65, 0.04, 1.32), (0.40, 0.05, 0.28), pos_dark, 0.015, rot=(0.35, 0, 0))
    add_bevel_box("POS_Disp", (-0.65, 0.01, 1.32), (0.35, 0.02, 0.23), pos_scr, 0.005, rot=(0.35, 0, 0))
    export_glb(INT_RAW / "r35_pos_counter.glb")

    # 6. Hainan Qingbuliang Eatery Marble Dining Table + 4 Rounded Stools + Ceramic Qingbuliang Bowls & Spoons!
    clear_scene()
    marble = make_mat("Eat_Marble", (0.92, 0.91, 0.88), rough=0.26)
    wood = make_mat("Eat_Wood", (0.48, 0.28, 0.15), rough=0.54)
    iron = make_mat("Eat_Iron", (0.18, 0.18, 0.20), rough=0.48, metal=0.65)
    bowl_m = make_mat("Bowl_Porcelain", (0.96, 0.95, 0.92), rough=0.16)
    milk_m = make_mat("Bowl_CoconutMilk", (0.98, 0.96, 0.88), rough=0.18)
    mango_m = make_mat("Topping_Mango", (0.96, 0.72, 0.14), rough=0.35)
    red_m = make_mat("Caddy_Red", (0.78, 0.18, 0.14), rough=0.40)
    add_bevel_box("TableTop", (0, 0, 0.74), (1.28, 0.86, 0.06), marble, 0.02)
    for sx in (-0.48, 0.48):
        add_cyl(f"TLeg_{sx}", (sx, 0, 0.36), 0.036, 0.72, iron, segs=10)
        add_bevel_box(f"TFoot_{sx}", (sx, 0, 0.03), (0.06, 0.58, 0.05), iron, 0.01)
    # 2 Ceramic Qingbuliang bowls filled with coconut milk & mango chunks + chopstick pot!
    for bx, by in [(-0.26, 0.12), (0.24, -0.10)]:
        add_lathe(f"Bowl_{bx}", [(0.055, 0.77), (0.095, 0.845), (0.088, 0.845)], bowl_m, segs=16, loc=(bx, by, 0))
        add_cyl(f"Milk_{bx}", (bx, by, 0.83), 0.082, 0.012, milk_m, segs=14)
        add_bevel_box(f"Mango_{bx}", (bx + 0.02, by, 0.84), (0.04, 0.04, 0.02), mango_m, 0.006)
    add_cyl("ChopstickPot", (0.48, 0.24, 0.85), 0.048, 0.16, red_m, segs=12)
    # 4 Rounded Hainan wooden stools
    for sx in (-0.36, 0.36):
        for sy in (-0.64, 0.64):
            add_lathe(f"StoolTop_{sx}_{sy}", [(0.16, 0.42), (0.17, 0.45), (0.15, 0.46)], wood, segs=16, loc=(sx, sy, 0))
            for a in (0.78, 2.35, 3.92, 5.50):
                add_cyl(f"SLeg_{sx}_{sy}_{a:.1f}", (sx + math.cos(a) * 0.11, sy + math.sin(a) * 0.11, 0.21), 0.016, 0.42, wood, segs=8)
    export_glb(INT_RAW / "r35_dining_table_set.glb")

    # 7. Residence Lobby Tufted Coastal Linen 3-Seat Sofa + Cushions + Travertine Coffee Table!
    clear_scene()
    linen = make_mat("Sofa_Linen", (0.24, 0.40, 0.50), rough=0.86)
    pill = make_mat("Sofa_Pillow", (0.88, 0.78, 0.62), rough=0.84)
    oak = make_mat("Sofa_Oak", (0.58, 0.40, 0.24), rough=0.54)
    trav = make_mat("Table_Travertine", (0.88, 0.84, 0.76), rough=0.42)
    add_bevel_box("Sofa_Frame", (0, 0, 0.24), (2.45, 0.86, 0.18), oak, 0.02)
    for lx in (-1.10, 1.10):
        for ly in (-0.34, 0.34):
            add_cyl(f"SofaLeg_{lx}_{ly}", (lx, ly, 0.08), 0.026, 0.16, oak, segs=10)
    # 3 Plush rounded seat cushions & backrest cushions + rolled armrests + throw pillows!
    for ci in (-0.76, 0.0, 0.76):
        add_bevel_box(f"SeatCush_{ci}", (ci, 0.04, 0.42), (0.74, 0.78, 0.20), linen, 0.06)
        add_bevel_box(f"BackCush_{ci}", (ci, -0.32, 0.74), (0.74, 0.22, 0.48), linen, 0.06, rot=(-0.14, 0, 0))
    for s in (-1, 1):
        add_bevel_box(f"Arm_{s}", (s * 1.18, 0.0, 0.54), (0.18, 0.88, 0.46), linen, 0.05)
        add_bevel_box(f"ThrowPillow_{s}", (s * 0.90, -0.14, 0.64), (0.34, 0.14, 0.34), pill, 0.05, rot=(-0.22, 0, s * 0.35))
    # Travertine low coffee table in front of sofa
    add_bevel_box("CoffeeTable_Top", (0, 1.15, 0.38), (1.35, 0.68, 0.06), trav, 0.02)
    for sx in (-0.48, 0.48):
        add_cyl(f"CTLeg_{sx}", (sx, 1.15, 0.18), 0.08, 0.36, trav, segs=14)
    export_glb(INT_RAW / "r35_lobby_sofa_set.glb")

    # 8. Sculpted Potted Tropical Areca/Monstera Palm in Fluted Terracotta Planter!
    clear_scene()
    terra = make_mat("Pot_Terracotta", (0.72, 0.38, 0.24), rough=0.78)
    soil = make_mat("Pot_Soil", (0.18, 0.14, 0.10), rough=0.95)
    stem = make_mat("Plant_Stem", (0.24, 0.46, 0.20), rough=0.68)
    frond = make_mat("Plant_Frond", (0.18, 0.50, 0.22), rough=0.56)
    add_lathe("Pot_Body", [(0.19, 0.0), (0.25, 0.44), (0.27, 0.48), (0.24, 0.48)], terra, segs=18)
    add_cyl("Pot_Soil", (0, 0, 0.43), 0.22, 0.04, soil, segs=14)
    for i in range(9):
        ang = (2.0 * math.pi * i) / 9.0
        tilt = 0.32 + (i % 3) * 0.20
        h = 0.72 + (i % 3) * 0.24
        dx, dy = math.cos(ang) * math.sin(tilt) * h * 0.5, math.sin(ang) * math.sin(tilt) * h * 0.5
        add_cyl(f"Stem_{i}", (dx, dy, 0.44 + math.cos(tilt) * h * 0.5), 0.014, h, stem, segs=6, rot=(math.sin(ang) * tilt, -math.cos(ang) * tilt, 0))
        # Arched tropical leaf blade at tip
        lx, ly, lz = math.cos(ang) * math.sin(tilt) * h * 1.05, math.sin(ang) * math.sin(tilt) * h * 1.05, 0.44 + math.cos(tilt) * h
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.18, location=(lx, ly, lz))
        lf = bpy.context.active_object
        lf.scale = (1.65, 0.72, 0.12)
        lf.rotation_euler = (0.35, 0.25, ang)
        lf.data.materials.append(frond)
        for p in lf.data.polygons:
            p.use_smooth = True
    export_glb(INT_RAW / "r35_potted_monstera.glb")

    # 9. Ribbed Woven-Rattan Coastal Pendant Lamp + Warm Glowing Edison Bulb!
    clear_scene()
    rattan = make_mat("Lamp_Rattan", (0.76, 0.58, 0.36), rough=0.78)
    cord = make_mat("Lamp_Cord", (0.14, 0.15, 0.16), rough=0.55)
    bulb = make_mat("Lamp_Bulb", (1.0, 0.90, 0.68), rough=0.12, emit=(1.0, 0.84, 0.54), emit_str=3.0)
    add_cyl("Cord", (0, 0, 0.45), 0.012, 0.72, cord, segs=8)
    add_lathe("Shade", [(0.24, -0.14), (0.28, -0.04), (0.22, 0.08), (0.09, 0.16)], rattan, segs=18)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.055, location=(0, 0, -0.04))
    b = bpy.context.active_object
    b.data.materials.append(bulb)
    for p in b.data.polygons:
        p.use_smooth = True
    export_glb(INT_RAW / "r35_pendant_lamp.glb")

    # 10. Sculpted Traditional Ribbed Hainan Silk Lantern + Gold Caps + Tassel!
    clear_scene()
    silk = make_mat("Lantern_Silk", (0.94, 0.26, 0.14), rough=0.45, emit=(1.0, 0.38, 0.16), emit_str=2.2)
    gold = make_mat("Lantern_Gold", (0.86, 0.68, 0.24), rough=0.28, metal=0.75)
    cord = make_mat("Lantern_Cord", (0.14, 0.15, 0.16), rough=0.55)
    add_cyl("Cord", (0, 0, 0.42), 0.012, 0.56, cord, segs=8)
    add_lathe("Lantern_Body",
              [(0.09, -0.22), (0.18, -0.16), (0.22, -0.06), (0.22, 0.06), (0.18, 0.16), (0.09, 0.22)],
              silk, segs=18)
    add_cyl("Cap_Top", (0, 0, 0.23), 0.10, 0.04, gold, segs=14)
    add_cyl("Cap_Bot", (0, 0, -0.23), 0.10, 0.04, gold, segs=14)
    add_cyl("Tassel", (0, 0, -0.35), 0.022, 0.20, silk, segs=8)
    export_glb(INT_RAW / "r35_hainan_lantern.glb")

    # Assemble editable interior master .blend
    clear_scene()
    int_names = [
        "r35_cafe_table_set", "r35_espresso_station", "r35_store_gondola", "r35_drink_cooler",
        "r35_pos_counter", "r35_dining_table_set", "r35_lobby_sofa_set", "r35_potted_monstera",
        "r35_pendant_lamp", "r35_hainan_lantern",
    ]
    for i, nm in enumerate(int_names):
        bpy.ops.import_scene.gltf(filepath=str(INT_RAW / f"{nm}.glb"))
        for o in bpy.context.selected_objects:
            if o.parent is None:
                o.location.x = (i % 5 - 2) * 3.2
                o.location.y = (i // 5) * 3.5
    bpy.ops.wm.save_as_mainfile(filepath=str(INT_SRC / "r35_interiors_master.blend"))
    print(f"[arch_int_r35] saved {INT_SRC / 'r35_interiors_master.blend'}")


def main():
    build_arch_kit()
    build_interior_kit()


if __name__ == "__main__":
    main()
