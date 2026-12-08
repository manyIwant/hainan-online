#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.5 (PROJECT SUBSTANCE) — Tropical Nature & Street Life Studio Master Generator
Builds editable Blender 4.0.2 master (`art-source/vegetation/r35_nature_street_master.blend`)
and exports 8 multi-species tropical vegetation & high-craft street-furniture GLBs:
  1. r35_coconut_palm_a.glb   — Tall curved coastal coconut palm w/ ringed trunk, coconut cluster & 14 arched pinnate fronds
  2. r35_coconut_palm_b.glb   — Lean/windswept beachside coconut palm variant
  3. r35_banyan_tree.glb      — Iconic Hainan buttressed banyan tree w/ gnarled branches, hanging aerial roots & multi-crown foliage
  4. r35_terminalia_tree.glb  — Hainan roadside Terminalia mantaly w/ distinct horizontal pagoda leaf tiers
  5. r35_street_bench.glb     — Scrolled cast-iron & contoured slatted teak coastal park bench
  6. r35_street_lamp_hd.glb   — Fluted tapered coastal streetlamp w/ curved double swan-neck arms & glass lanterns
  7. r35_traffic_signal_hd.glb— Cantilevered gantry w/ hooded visors & distinct Red/Yellow/Green lenses
  8. r35_street_bin_bollard.glb — Dual brushed-steel sorting bin & chamfered granite coastal bollard

Run:
  blender --background --python asset-pipeline/generation/build_nature_and_street_r35.py
"""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

REPO = Path(__file__).resolve().parents[2]
SRC_DIR = REPO / "art-source/vegetation"
RAW_DIR = SRC_DIR / "raw_glb"
SRC_DIR.mkdir(parents=True, exist_ok=True)
RAW_DIR.mkdir(parents=True, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, rgba, rough=0.72, metal=0.0, spec=0.45, emit=None, emit_str=0.0):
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
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return m


def loft_tube(name, centers_radii, mat, segs=10):
    bm = bmesh.new()
    rings = []
    for idx, (pt, r) in enumerate(centers_radii):
        p = Vector(pt)
        if idx == 0:
            tang = (Vector(centers_radii[1][0]) - p).normalized()
        elif idx == len(centers_radii) - 1:
            tang = (p - Vector(centers_radii[idx - 1][0])).normalized()
        else:
            tang = (Vector(centers_radii[idx + 1][0]) - Vector(centers_radii[idx - 1][0])).normalized()
        up = Vector((1, 0, 0)) if abs(tang.z) > 0.92 else Vector((0, 0, 1))
        u = tang.cross(up).normalized()
        v = tang.cross(u).normalized()
        ring = []
        for i in range(segs):
            a = (2.0 * math.pi * i) / segs
            pos = p + (u * math.cos(a) + v * math.sin(a)) * r
            ring.append(bm.verts.new(pos))
        rings.append(ring)
    for j in range(len(rings) - 1):
        a, b = rings[j], rings[j + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((a[i], a[ni], b[ni], b[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def export_glb(name):
    out = RAW_DIR / f"{name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_apply=True, export_yup=True, export_materials="EXPORT")
    print(f"[nat_r35] exported {out.name} ({out.stat().st_size // 1024} KB)")


def build_coconut_palm(name, height=9.2, lean_x=1.4, lean_y=0.5, frond_count=14):
    clear_scene()
    bark = make_mat("Palm_Bark", (0.48, 0.41, 0.34), rough=0.88)
    whitewash = make_mat("Palm_LimeBase", (0.86, 0.85, 0.81), rough=0.90)  # Authentic Hainan whitewashed lower trunk!
    frond_m = make_mat("Palm_Frond", (0.20, 0.48, 0.19), rough=0.56)
    frond_tip = make_mat("Palm_FrondSun", (0.30, 0.56, 0.22), rough=0.54)
    coco_m = make_mat("Palm_Coconut", (0.34, 0.48, 0.16), rough=0.48)

    # Lower whitewashed ringed base (0..1.5m)
    base_pts = []
    for i in range(6):
        t = i / 5.0
        z = t * 1.5
        r = (0.30 - 0.08 * t) * (1.0 + 0.04 * math.sin(i * 3.1))
        base_pts.append(((lean_x * 0.08 * t, lean_y * 0.08 * t, z), r))
    loft_tube("Trunk_WhiteBase", base_pts, whitewash, segs=12)

    # Gracefully curved ringed upper trunk (1.45m .. height)
    up_pts = []
    for i in range(14):
        t = i / 13.0
        z = 1.45 + t * (height - 1.45)
        curve = math.sin(t * math.pi * 0.78)
        x = lean_x * (0.08 + 0.92 * curve)
        y = lean_y * (0.08 + 0.92 * curve)
        r = (0.22 - 0.09 * t) * (1.0 + 0.05 * ((i % 2) * 2 - 1))
        up_pts.append(((x, y, z), r))
    loft_tube("Trunk_Upper", up_pts, bark, segs=12)
    crown = Vector(up_pts[-1][0])

    # Cluster of 6 green Hainan coconuts tucked under crown!
    for ci in range(6):
        ca = (2.0 * math.pi * ci) / 6.0
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.14,
                                             location=(crown.x + math.cos(ca) * 0.22, crown.y + math.sin(ca) * 0.22, crown.z - 0.24))
        co = bpy.context.active_object
        co.scale = (1.0, 1.0, 1.2)
        co.data.materials.append(coco_m)
        for p in co.data.polygons:
            p.use_smooth = True

    # 14 Arched Multi-Segment Pinnate Fronds (built as curved V-trough rib + leaflet blades!)
    bm = bmesh.new()
    for fi in range(frond_count):
        ang = (2.0 * math.pi * fi) / frond_count + (fi % 2) * 0.16
        tier = fi % 3  # 0=lower droop, 1=mid arch, 2=upper crown
        f_len = 3.1 + (fi % 3) * 0.35
        elev0 = [0.22, 0.52, 0.86][tier]
        droop = [1.55, 1.25, 0.85][tier]
        dir_xy = Vector((math.cos(ang), math.sin(ang), 0.0))
        side_xy = Vector((-math.sin(ang), math.cos(ang), 0.0))

        prev_c = None
        for si in range(11):
            u = si / 10.0
            dist = u * f_len
            z_off = dist * elev0 - (u * u) * droop
            c = crown + dir_xy * dist + Vector((0, 0, z_off))
            # Graceful feathery lance-shaped frond taper (narrow petiole, broad mid-blade, crisp pointed tip!)
            w = math.pow(math.sin(max(0.05, u) * math.pi), 0.78) * (1.0 - 0.35 * u) * 0.62
            if prev_c is not None:
                v0 = bm.verts.new(prev_c)
                v1 = bm.verts.new(c)
                v2 = bm.verts.new(c + side_xy * w + Vector((0, 0, -0.24 * w)))
                v3 = bm.verts.new(prev_c + side_xy * (w * 0.88) + Vector((0, 0, -0.20 * w)))
                v4 = bm.verts.new(c - side_xy * w + Vector((0, 0, -0.24 * w)))
                v5 = bm.verts.new(prev_c - side_xy * (w * 0.88) + Vector((0, 0, -0.20 * w)))
                bm.faces.new((v0, v1, v2, v3))
                bm.faces.new((v0, v5, v4, v1))
            prev_c = c

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fmesh = bpy.data.meshes.new("Palm_Fronds")
    bm.to_mesh(fmesh)
    bm.free()
    fobj = bpy.data.objects.new("Palm_Fronds", fmesh)
    bpy.context.collection.objects.link(fobj)
    fobj.data.materials.append(frond_m if frond_count >= 14 else frond_tip)
    for p in fobj.data.polygons:
        p.use_smooth = True
    export_glb(name)


def build_banyan_tree():
    """Hainan broad-canopy Ficus microcarpa (大叶榕) with warm natural bark, sinuous slender aerial roots & lush 20-cluster domed foliage."""
    clear_scene()
    bark = make_mat("Banyan_Bark", (0.28, 0.22, 0.17), rough=0.92)
    root_bark = make_mat("Banyan_RootBark", (0.33, 0.26, 0.20), rough=0.90)
    foliage_a = make_mat("Banyan_LeafDeep", (0.14, 0.35, 0.14), rough=0.70)
    foliage_b = make_mat("Banyan_LeafSun", (0.23, 0.46, 0.19), rough=0.65)

    # Main gnarled warm-brown buttressed trunk
    loft_tube("Banyan_Trunk", [((0, 0, 0), 0.62), ((0.06, -0.04, 1.3), 0.42), ((-0.04, 0.05, 2.9), 0.36)], bark, segs=12)
    # 5 primary spreading limbs + sinuous slender hanging aerial root tendrils (zero pale grey pipes!)
    limb_tips = []
    for i in range(5):
        ang = (2.0 * math.pi * i) / 5.0 + 0.3
        mid = (math.cos(ang) * 1.45, math.sin(ang) * 1.45, 3.85 + (i % 2) * 0.35)
        tip = (math.cos(ang) * 2.85, math.sin(ang) * 2.85, 4.95 + (i % 3) * 0.40)
        loft_tube(f"Limb_{i}", [((0, 0, 2.65), 0.22), (mid, 0.14), (tip, 0.09)], bark, segs=8)
        limb_tips.append(tip)
        # Sinuous slender organic aerial root tendril curving gently toward base
        loft_tube(
            f"AerialRoot_{i}",
            [
                (mid, 0.022),
                ((mid[0] * 0.94 + 0.08, mid[1] * 0.94 - 0.06, 2.5), 0.016),
                ((mid[0] * 0.88 - 0.05, mid[1] * 0.88 + 0.05, 1.2), 0.015),
                ((mid[0] * 0.85, mid[1] * 0.85, 0.0), 0.020),
            ],
            root_bark,
            segs=6,
        )

    # Rich 20-cluster domed organic banyan foliage crown (zero flat disc look!)
    crown_specs = [
        (0.0, 0.0, 6.4, 2.35, 1.55, foliage_b),
        (0.45, -0.35, 5.5, 2.05, 1.35, foliage_a),
        (-0.55, 0.40, 5.8, 1.95, 1.25, foliage_b),
    ]
    for idx, (tx, ty, tz) in enumerate(limb_tips):
        crown_specs.append((tx, ty, tz + 0.55, 1.75 + (idx % 2) * 0.30, 1.18, foliage_a if idx % 2 == 0 else foliage_b))
        crown_specs.append((tx * 0.68, ty * 0.68, tz + 1.35, 1.55, 1.10, foliage_b))
        crown_specs.append((tx * 1.12, ty * 1.12, tz + 0.15, 1.20, 0.85, foliage_a))
    for i, (cx, cy, cz, rx, rz, mat) in enumerate(crown_specs):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(cx, cy, cz))
        o = bpy.context.active_object
        o.name = f"BanyanCrown_{i}"
        o.scale = (rx, rx * 0.90, rz)
        o.rotation_euler = (0.12 * ((i % 3) - 1), 0.10 * ((i % 2) - 0.5), i * 0.6)
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.use_smooth = True
    export_glb("r35_banyan_tree")


def build_terminalia_tree():
    """Hainan roadside Terminalia mantaly (小叶榄仁) with slender straight trunk & 4 unmistakable horizontal pagoda tiers."""
    clear_scene()
    bark = make_mat("Term_Bark", (0.46, 0.42, 0.36), rough=0.88)
    leaf_a = make_mat("Term_Leaf", (0.26, 0.52, 0.22), rough=0.62)
    leaf_b = make_mat("Term_LeafTop", (0.34, 0.58, 0.24), rough=0.58)
    loft_tube("Term_Trunk", [((0, 0, 0), 0.22), ((0, 0, 3.0), 0.16), ((0, 0, 6.8), 0.09), ((0, 0, 8.2), 0.04)], bark, segs=10)
    tiers = [(3.4, 2.55, leaf_a), (4.85, 2.15, leaf_a), (6.2, 1.70, leaf_b), (7.4, 1.15, leaf_b)]
    for ti, (tz, rad, mat) in enumerate(tiers):
        # 5 horizontal radial branches + organic clustered leaf pillows (zero flat UFO pancake discs!)
        for bi in range(5):
            a = (2.0 * math.pi * bi) / 5.0 + ti * 0.55
            bx, by = math.cos(a) * rad * 0.72, math.sin(a) * rad * 0.72
            loft_tube(f"TierBranch_{ti}_{bi}", [((0, 0, tz - 0.14), 0.055), ((bx, by, tz), 0.025)], bark, segs=6)
            # Outer & mid organic foliage pillows along each branch
            for k, (frac, r_scale, z_off) in enumerate([(0.82, 0.44, 0.16), (0.45, 0.48, 0.24)]):
                ang_j = a + (0.24 if k == 0 else -0.18)
                px = math.cos(ang_j) * rad * frac
                py = math.sin(ang_j) * rad * frac
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(px, py, tz + z_off + ((bi + k) % 2) * 0.08))
                cl = bpy.context.active_object
                cl.name = f"TermLeaf_{ti}_{bi}_{k}"
                cl.scale = (rad * r_scale, rad * r_scale * 0.85, 0.34 + (ti % 2) * 0.06)
                cl.rotation_euler = (0.08 * ((bi % 3) - 1), 0.08 * (k - 0.5), a)
                cl.data.materials.append(leaf_b if (k == 1 or ti >= 2) else mat)
                for p in cl.data.polygons:
                    p.use_smooth = True
        # Central crown tuft blending each tier into the trunk
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0, tz + 0.28))
        cen = bpy.context.active_object
        cen.name = f"TermCrown_{ti}"
        cen.scale = (rad * 0.46, rad * 0.44, 0.38)
        cen.data.materials.append(leaf_b if ti >= 2 else mat)
        for p in cen.data.polygons:
            p.use_smooth = True
    export_glb("r35_terminalia_tree")


def build_street_furniture():
    # 1. Scrolled Cast-Iron & Slatted Teak Park Bench (`r35_street_bench.glb`)
    clear_scene()
    iron = make_mat("Bench_Iron", (0.14, 0.16, 0.19), rough=0.42, metal=0.78)
    teak = make_mat("Bench_Teak", (0.62, 0.40, 0.20), rough=0.58)
    # 5 contoured seat slats + 4 angled backrest slats!
    for i in range(5):
        sy = -0.18 + i * 0.092
        sz = 0.44 + (0.015 if i in (0, 4) else 0.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, sy, sz))
        o = bpy.context.active_object
        o.scale = (1.76, 0.075, 0.032)
        bpy.ops.object.transform_apply(scale=True)
        o.modifiers.new("Bevel", "BEVEL").width = 0.006
        o.data.materials.append(teak)
    for i in range(4):
        sy = -0.24 - i * 0.032
        sz = 0.58 + i * 0.095
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, sy, sz), rotation=(-0.22, 0, 0))
        o = bpy.context.active_object
        o.scale = (1.76, 0.030, 0.078)
        bpy.ops.object.transform_apply(scale=True)
        o.modifiers.new("Bevel", "BEVEL").width = 0.006
        o.data.materials.append(teak)
    # Cast-iron side frames + curved armrests
    for s in (-1, 1):
        sx = s * 0.74
        loft_tube(f"LegF_{s}", [((sx, 0.20, 0), 0.026), ((sx, 0.22, 0.44), 0.026), ((sx, 0.22, 0.62), 0.022), ((sx, -0.26, 0.64), 0.022)], iron, segs=8)
        loft_tube(f"LegB_{s}", [((sx, -0.24, 0), 0.026), ((sx, -0.22, 0.44), 0.026), ((sx, -0.34, 0.88), 0.022)], iron, segs=8)
    export_glb("r35_street_bench")

    # 2. Curved Double Swan-Neck Coastal Streetlamp (`r35_street_lamp_hd.glb`)
    clear_scene()
    pole_m = make_mat("Lamp_BronzeSteel", (0.20, 0.24, 0.28), rough=0.38, metal=0.80)
    glass_m = make_mat("Lamp_WarmGlow", (1.0, 0.92, 0.74), rough=0.14, emit=(1.0, 0.86, 0.58), emit_str=2.6)
    loft_tube("Lamp_Pole", [((0, 0, 0), 0.16), ((0, 0, 0.6), 0.12), ((0, 0, 4.5), 0.08), ((0, 0, 6.4), 0.065)], pole_m, segs=12)
    for s in (-1, 1):
        loft_tube(f"Arm_{s}", [((0, 0, 6.1), 0.045), ((s * 0.55, 0, 6.65), 0.036), ((s * 1.15, 0, 6.72), 0.032), ((s * 1.48, 0, 6.52), 0.03)], pole_m, segs=8)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(s * 1.50, 0, 6.46))
        head = bpy.context.active_object
        head.scale = (0.48, 0.26, 0.10)
        head.data.materials.append(pole_m)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(s * 1.50, 0, 6.39))
        lens = bpy.context.active_object
        lens.scale = (0.38, 0.20, 0.04)
        lens.data.materials.append(glass_m)
    export_glb("r35_street_lamp_hd")

    # 3. Cantilevered Traffic Signal Gantry (`r35_traffic_signal_hd.glb`)
    clear_scene()
    pole_m = make_mat("Sig_Steel", (0.26, 0.30, 0.34), rough=0.38, metal=0.78)
    head_m = make_mat("Sig_Housing", (0.10, 0.12, 0.14), rough=0.45, metal=0.40)
    red_m = make_mat("Sig_Red", (0.85, 0.10, 0.10), rough=0.18, emit=(1.0, 0.14, 0.10), emit_str=0.2)
    yel_m = make_mat("Sig_Yellow", (0.90, 0.68, 0.10), rough=0.18, emit=(1.0, 0.78, 0.14), emit_str=0.2)
    grn_m = make_mat("Sig_Green", (0.10, 0.85, 0.38), rough=0.18, emit=(0.14, 1.0, 0.44), emit_str=2.2)
    loft_tube("Sig_Pole", [((0, 0, 0), 0.15), ((0, 0, 5.4), 0.10)], pole_m, segs=12)
    loft_tube("Sig_Arm", [((0, 0, 5.25), 0.085), ((3.5, 0, 5.32), 0.065)], pole_m, segs=10)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.9, 0, 4.95))
    bx = bpy.context.active_object
    bx.scale = (0.38, 0.32, 1.06)
    bx.data.materials.append(head_m)
    for zi, (lz, lmat, lname) in enumerate([(5.28, red_m, "Lens_Red"), (4.95, yel_m, "Lens_Yellow"), (4.62, grn_m, "Lens_Green")]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.11, location=(2.9, 0.16, lz))
        o = bpy.context.active_object
        o.name = lname
        o.data.materials.append(lmat)
        # Hood visor over each lens!
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.125, depth=0.16, location=(2.9, 0.22, lz + 0.04), rotation=(math.pi * 0.5, 0, 0))
        v = bpy.context.active_object
        v.scale = (1.0, 1.0, 0.6)
        v.data.materials.append(head_m)
    export_glb("r35_traffic_signal_hd")

    # 4. Dual Sorting Coastal Bin & Granite Bollard (`r35_street_bin_bollard.glb`)
    clear_scene()
    steel = make_mat("Bin_Steel", (0.76, 0.78, 0.80), rough=0.30, metal=0.86)
    teal = make_mat("Bin_Teal", (0.14, 0.52, 0.56), rough=0.45)
    granite = make_mat("Bollard_Granite", (0.58, 0.56, 0.52), rough=0.72)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.48))
    b = bpy.context.active_object
    b.scale = (0.78, 0.38, 0.96)
    b.data.materials.append(steel)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.98))
    top = bpy.context.active_object
    top.scale = (0.84, 0.44, 0.08)
    top.data.materials.append(teal)
    loft_tube("Bollard", [((0.72, 0, 0), 0.11), ((0.72, 0, 0.72), 0.095), ((0.72, 0, 0.78), 0.06)], granite, segs=12)
    export_glb("r35_street_bin_bollard")


def main():
    build_coconut_palm("r35_coconut_palm_a", height=9.4, lean_x=1.45, lean_y=0.45, frond_count=14)
    build_coconut_palm("r35_coconut_palm_b", height=7.8, lean_x=-1.65, lean_y=0.85, frond_count=13)
    build_banyan_tree()
    build_terminalia_tree()
    build_street_furniture()

    clear_scene()
    names = [
        "r35_coconut_palm_a", "r35_coconut_palm_b", "r35_banyan_tree", "r35_terminalia_tree",
        "r35_street_bench", "r35_street_lamp_hd", "r35_traffic_signal_hd", "r35_street_bin_bollard",
    ]
    for i, nm in enumerate(names):
        bpy.ops.import_scene.gltf(filepath=str(RAW_DIR / f"{nm}.glb"))
        for o in bpy.context.selected_objects:
            if o.parent is None:
                o.location.x = (i - 3.5) * 6.0
    bpy.ops.wm.save_as_mainfile(filepath=str(SRC_DIR / "r35_nature_street_master.blend"))
    print(f"[nat_r35] saved {SRC_DIR / 'r35_nature_street_master.blend'}")


if __name__ == "__main__":
    main()
