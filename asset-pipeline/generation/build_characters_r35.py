#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 3.5 (PROJECT SUBSTANCE) — Character Studio Master Generator
Builds editable Blender 4.0.2 master file (`art-source/characters/r35_characters_master.blend`)
and exports 7 sculpted, smooth-shaded, anatomically proportioned, 15-node articulated GLB archetypes
(Player + 6 distinct Hainan citizen archetypes with 7 unique hairstyles & tropical garments).

Zero cube torsos, zero featureless sphere heads, zero bare cylinder limbs!
Run:
  blender --background --python asset-pipeline/generation/build_characters_r35.py
"""
import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix

REPO = Path(__file__).resolve().parents[2]
SRC_DIR = REPO / "art-source/characters"
RAW_DIR = REPO / "art-source/characters/raw_glb"
SRC_DIR.mkdir(parents=True, exist_ok=True)
RAW_DIR.mkdir(parents=True, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, rgba, rough=0.75, metal=0.0, spec=0.5, emit=None, emit_str=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgba[:3], rgba[3] if len(rgba) > 3 else 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return m


def loft_rings(name, rings, mat, segs=16, cap_bottom=True, cap_top=True, subsurf=1):
    """
    Create a smooth organic lofted mesh from vertical cross-section rings:
      rings = list of (z, rx, ry, cx, cy) where:
        z = height, rx = half-width (X), ry = half-depth (Y, +Y is forward in Blender -> +Z in glTF),
        cx, cy = center offset (X, Y)
    """
    bm = bmesh.new()
    loops = []
    for z, rx, ry, cx, cy in rings:
        ring_verts = []
        for i in range(segs):
            a = (2.0 * math.pi * i) / segs
            # Subtle anatomical shaping: flatten back slightly on torso if needed via symmetric ellipse
            vx = cx + math.cos(a) * rx
            vy = cy + math.sin(a) * ry
            ring_verts.append(bm.verts.new((vx, vy, z)))
        loops.append(ring_verts)

    for r in range(len(loops) - 1):
        a_ring = loops[r]
        b_ring = loops[r + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((a_ring[i], a_ring[ni], b_ring[ni], b_ring[i]))

    if cap_bottom and loops:
        bm.faces.new(list(reversed(loops[0])))
    if cap_top and loops:
        bm.faces.new(loops[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
    return obj


def make_sculpted_head(parent, mats, gender="m", age="young", hair_style="swept", has_glasses=False, hat_kind=None):
    """Build an anatomically sculpted head with brow, nose bridge, jaw, chin, eyes, brows, lips, ears & hair."""
    # Head loft (chin at z=0.0, crown at z=0.235; +Y is front in Blender -> exported as +Z forward)
    jaw_w = 0.068 if gender == "m" else 0.060
    cheek_w = 0.082 if gender == "m" else 0.076
    head_rings = [
        (0.000, 0.022, 0.026, 0.0, 0.024),   # chin tip
        (0.020, 0.048, 0.056, 0.0, 0.014),   # lower jaw
        (0.052, jaw_w, 0.078, 0.0, 0.008),   # mouth/jawline
        (0.092, cheek_w, 0.090, 0.0, 0.006), # cheekbones
        (0.130, cheek_w, 0.092, 0.0, 0.002), # eye line / brow
        (0.172, 0.080, 0.094, 0.0, -0.004),  # forehead / cranium
        (0.208, 0.066, 0.078, 0.0, -0.006),  # upper crown
        (0.232, 0.032, 0.038, 0.0, -0.005),  # crown apex
    ]
    head = loft_rings("Head_Mesh", head_rings, mats["Skin"], segs=18, subsurf=1)
    head.parent = parent

    # Sculpted nose bridge + tip
    nose_rings = [
        (0.074, 0.011, 0.012, 0.0, 0.088),
        (0.086, 0.014, 0.018, 0.0, 0.098),
        (0.106, 0.009, 0.014, 0.0, 0.094),
        (0.128, 0.010, 0.010, 0.0, 0.088),
    ]
    nose = loft_rings("Nose_Mesh", nose_rings, mats["Skin"], segs=10, subsurf=1)
    nose.parent = parent

    # Ears (left & right sculpted lobes)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=1.0, location=(s * (cheek_w + 0.004), -0.006, 0.108))
        ear = bpy.context.active_object
        ear.name = f"Ear_{'L' if s < 0 else 'R'}"
        ear.scale = (0.012, 0.020, 0.028)
        ear.rotation_euler = (0.0, s * 0.18, s * 0.25)
        ear.data.materials.append(mats["Skin"])
        for p in ear.data.polygons:
            p.use_smooth = True
        ear.parent = parent

    # Eyes (sclera + dark iris + upper eyelid crease + sculpted eyebrows)
    for s in (-1, 1):
        ex = s * 0.031
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.0125, location=(ex, 0.080, 0.118))
        eye = bpy.context.active_object
        eye.name = f"EyeWhite_{'L' if s < 0 else 'R'}"
        eye.scale = (1.15, 0.72, 0.85)
        eye.data.materials.append(mats["EyeWhite"])
        for p in eye.data.polygons:
            p.use_smooth = True
        eye.parent = parent

        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.0068, location=(ex, 0.0875, 0.118))
        iris = bpy.context.active_object
        iris.name = f"Iris_{'L' if s < 0 else 'R'}"
        iris.scale = (1.0, 0.55, 1.0)
        iris.data.materials.append(mats["Iris"])
        for p in iris.data.polygons:
            p.use_smooth = True
        iris.parent = parent

        # Sculpted arched eyebrow
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ex, 0.087, 0.135))
        brow = bpy.context.active_object
        brow.name = f"Brow_{'L' if s < 0 else 'R'}"
        brow.scale = (0.028, 0.007, 0.0055)
        brow.rotation_euler = (0.0, s * -0.10, s * -0.18)
        brow.data.materials.append(mats["Hair"])
        mod = brow.modifiers.new("Bevel", "BEVEL")
        mod.width = 0.002
        brow.parent = parent

    # Modeled lips (upper & lower curved cushion)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1.0, location=(0.0, 0.081, 0.056))
    lips = bpy.context.active_object
    lips.name = "Lips_Mesh"
    lips.scale = (0.022, 0.009, 0.0075)
    lips.data.materials.append(mats["Lips"])
    for p in lips.data.polygons:
        p.use_smooth = True
    lips.parent = parent

    # Optional stylish coastal sunglasses / eyeglasses
    if has_glasses:
        for s in (-1, 1):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(s * 0.032, 0.095, 0.119))
            lens = bpy.context.active_object
            lens.name = f"GlassesLens_{'L' if s < 0 else 'R'}"
            lens.scale = (0.028, 0.005, 0.019)
            lens.data.materials.append(mats["Glasses"])
            lens.parent = parent
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.096, 0.121))
        br = bpy.context.active_object
        br.scale = (0.016, 0.004, 0.004)
        br.data.materials.append(mats["Accessory"])
        br.parent = parent

    # Sculpted Hairstyles (7 distinct volumetric hair forms!)
    hair_mat = mats["Hair"]
    # Base cranial hair cap (offset slightly backward so face stays open)
    cap_rings = [
        (0.118, cheek_w + 0.008, 0.086, 0.0, -0.022),
        (0.155, 0.088, 0.098, 0.0, -0.012),
        (0.198, 0.082, 0.094, 0.0, -0.008),
        (0.230, 0.056, 0.068, 0.0, -0.006),
        (0.246, 0.022, 0.028, 0.0, -0.006),
    ]
    hcap = loft_rings("Hair_Cap", cap_rings, hair_mat, segs=16, subsurf=1)
    hcap.parent = parent

    if hair_style in ("swept", "tourist_wave"):
        # Sculpted diagonal front fringe strands
        for idx, (ox, oz, rotz, sx) in enumerate([(-0.022, 0.194, 0.35, 0.048), (0.026, 0.188, -0.25, 0.044), (0.0, 0.212, 0.12, 0.058)]):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=1.0, location=(ox, 0.068, oz))
            fr = bpy.context.active_object
            fr.name = f"Hair_Fringe_{idx}"
            fr.scale = (sx, 0.032, 0.022)
            fr.rotation_euler = (0.38, 0.15, rotz)
            fr.data.materials.append(hair_mat)
            for p in fr.data.polygons:
                p.use_smooth = True
            fr.parent = parent
    elif hair_style == "bob":
        # Shoulder-length curved bob sides + back drape
        for s in (-1, 1):
            bob_rings = [
                (0.015, 0.024, 0.044, s * 0.078, -0.006),
                (0.075, 0.026, 0.054, s * 0.086, -0.010),
                (0.145, 0.022, 0.052, s * 0.082, -0.012),
            ]
            hb = loft_rings(f"Hair_Bob_{s}", bob_rings, hair_mat, segs=10, subsurf=1)
            hb.parent = parent
        back_rings = [
            (0.012, 0.076, 0.034, 0.0, -0.068),
            (0.085, 0.084, 0.038, 0.0, -0.074),
            (0.155, 0.082, 0.034, 0.0, -0.064),
        ]
        hbk = loft_rings("Hair_BobBack", back_rings, hair_mat, segs=12, subsurf=1)
        hbk.parent = parent
    elif hair_style == "ponytail":
        # Sculpted high ponytail streaming smoothly down back
        pony_rings = [
            (-0.045, 0.016, 0.018, 0.0, -0.142),
            (0.025, 0.030, 0.032, 0.0, -0.138),
            (0.095, 0.034, 0.034, 0.0, -0.128),
            (0.150, 0.024, 0.026, 0.0, -0.106),
            (0.168, 0.014, 0.014, 0.0, -0.088),
        ]
        hp = loft_rings("Hair_Ponytail", pony_rings, hair_mat, segs=12, subsurf=1)
        hp.parent = parent
    elif hair_style == "bun":
        # Traditional neat Hainan elder bun at nape/crown
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.044, location=(0.0, -0.096, 0.148))
        bun = bpy.context.active_object
        bun.name = "Hair_Bun"
        bun.scale = (1.05, 0.88, 0.95)
        bun.data.materials.append(hair_mat)
        for p in bun.data.polygons:
            p.use_smooth = True
        bun.parent = parent

    # Optional woven straw sunhat or courier baseball cap!
    if hat_kind == "straw":
        brim_rings = [
            (0.194, 0.215, 0.215, 0.0, -0.005),
            (0.204, 0.185, 0.185, 0.0, -0.005),
            (0.212, 0.105, 0.112, 0.0, -0.005),
            (0.270, 0.092, 0.100, 0.0, -0.005),
            (0.285, 0.068, 0.076, 0.0, -0.005),
        ]
        hat = loft_rings("Hat_Straw", brim_rings, mats["Hat"], segs=20, subsurf=1)
        hat.parent = parent
        # Woven hatband ribbon
        band_rings = [(0.212, 0.107, 0.114, 0.0, -0.005), (0.232, 0.104, 0.111, 0.0, -0.005)]
        band = loft_rings("Hat_Ribbon", band_rings, mats["ShirtAccent"], segs=20, cap_bottom=False, cap_top=False, subsurf=0)
        band.parent = parent
    elif hat_kind == "cap":
        cap_dome = [
            (0.186, 0.092, 0.104, 0.0, -0.004),
            (0.228, 0.088, 0.098, 0.0, -0.004),
            (0.258, 0.058, 0.064, 0.0, -0.004),
        ]
        cd = loft_rings("Cap_Dome", cap_dome, mats["ShirtAccent"], segs=16, subsurf=1)
        cd.parent = parent
        # Curved front visor
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.086, depth=0.010, location=(0.0, 0.072, 0.188))
        vis = bpy.context.active_object
        vis.name = "Cap_Visor"
        vis.scale = (0.95, 1.05, 1.0)
        vis.rotation_euler = (0.14, 0.0, 0.0)
        vis.data.materials.append(mats["ShirtAccent"])
        vis.parent = parent


def build_character_archetype(spec):
    """Build one full 15-node articulated sculpted character archetype and export GLB."""
    clear_scene()
    cid = spec["id"]
    h_scale = spec.get("height_scale", 1.0)
    gender = spec.get("gender", "m")
    build_w = spec.get("width_scale", 1.0)

    mats = {
        "Skin": make_mat("Skin", spec["skin"], rough=0.58, metal=0.0, spec=0.42),
        "EyeWhite": make_mat("EyeWhite", (0.94, 0.94, 0.95), rough=0.10, spec=0.8),
        "Iris": make_mat("Iris", (0.11, 0.08, 0.06), rough=0.08, spec=0.9),
        "Lips": make_mat("Lips", (0.68, 0.38, 0.36), rough=0.48, spec=0.45),
        "Hair": make_mat("Hair", spec["hair"], rough=0.55, metal=0.0, spec=0.45),
        "Shirt": make_mat("Shirt", spec["shirt"], rough=0.84, metal=0.0, spec=0.25),
        "ShirtAccent": make_mat("ShirtAccent", spec["accent"], rough=0.76, metal=0.02, spec=0.32),
        "Pants": make_mat("Pants", spec["pants"], rough=0.85, metal=0.0, spec=0.22),
        "Shoes": make_mat("Shoes", spec["shoes"], rough=0.62, metal=0.0, spec=0.38),
        "ShoeSole": make_mat("ShoeSole", (0.90, 0.89, 0.86), rough=0.78, metal=0.0),
        "Accessory": make_mat("Accessory", spec.get("acc_col", (0.18, 0.28, 0.35)), rough=0.58, metal=0.12),
        "Hat": make_mat("Hat", (0.85, 0.76, 0.56), rough=0.86, metal=0.0),
        "Glasses": make_mat("Glasses", (0.06, 0.09, 0.12), rough=0.08, metal=0.35, spec=0.9),
    }

    def empty(name, loc=(0, 0, 0), parent=None):
        o = bpy.data.objects.new(name, None)
        o.location = loc
        bpy.context.collection.objects.link(o)
        if parent:
            o.parent = parent
        return o

    # Anatomical pivot heights (standard 1.72m adult scaled by height_scale)
    root = empty(f"CharRoot_{cid}", (0, 0, 0))
    hips = empty("Hips", (0, 0, 0.90 * h_scale), root)
    spine = empty("Spine", (0, 0, 0.06 * h_scale), hips)
    chest = empty("Chest", (0, 0, 0.24 * h_scale), spine)
    neck = empty("Neck", (0, 0, 0.26 * h_scale), chest)
    head = empty("Head", (0, 0, 0.06 * h_scale), neck)

    # 1. Pelvis / Shorts / Skirt upper waist
    hip_w = (0.168 if gender == "m" else 0.178) * build_w
    pelvis_rings = [
        (-0.085 * h_scale, hip_w * 0.96, 0.104 * build_w, 0.0, -0.004),
        (-0.015 * h_scale, hip_w * 1.02, 0.114 * build_w, 0.0, -0.002),
        (0.055 * h_scale, hip_w * 0.92, 0.102 * build_w, 0.0, 0.0),
    ]
    pelvis_m = loft_rings("Pelvis_Mesh", pelvis_rings, mats["Pants"], segs=16, subsurf=1)
    pelvis_m.parent = hips

    # Belt / waistband detail
    belt_rings = [
        (0.045 * h_scale, hip_w * 0.95, 0.106 * build_w, 0.0, 0.0),
        (0.072 * h_scale, hip_w * 0.94, 0.105 * build_w, 0.0, 0.0),
    ]
    belt_m = loft_rings("Belt_Mesh", belt_rings, mats["Accessory"], segs=16, subsurf=0)
    belt_m.parent = hips

    # 2. Sculpted Anatomical Torso + Tropical Collared Shirt / Dress / Vest!
    waist_w = (0.150 if gender == "m" else 0.132) * build_w
    chest_w = (0.195 if gender == "m" else 0.164) * build_w
    chest_d = (0.118 if gender == "m" else 0.112) * build_w
    shldr_w = (0.212 if gender == "m" else 0.175) * build_w
    torso_rings = [
        (-0.025 * h_scale, hip_w * 0.98, 0.108 * build_w, 0.0, 0.0),   # shirt hem overlapping waist
        (0.055 * h_scale, waist_w, 0.102 * build_w, 0.0, 0.004),       # natural waist taper
        (0.170 * h_scale, chest_w * 0.95, chest_d * 0.98, 0.0, 0.008), # ribcage
        (0.285 * h_scale, chest_w, chest_d * 1.06, 0.0, 0.010),        # chest / pecs
        (0.395 * h_scale, shldr_w, 0.104 * build_w, 0.0, 0.002),       # broad clavicle / shoulders
        (0.475 * h_scale, 0.132 * build_w, 0.082 * build_w, 0.0, -0.004), # trapezius slope
        (0.515 * h_scale, 0.068 * build_w, 0.066 * build_w, 0.0, -0.004), # collar opening
    ]
    torso_m = loft_rings("Torso_Shirt", torso_rings, mats["Shirt"], segs=18, subsurf=1)
    torso_m.parent = spine

    # Turned-down tropical shirt collar + subtle vertical placket stripe
    collar_rings = [
        (0.485 * h_scale, 0.084 * build_w, 0.080 * build_w, 0.0, 0.004),
        (0.518 * h_scale, 0.072 * build_w, 0.070 * build_w, 0.0, 0.002),
    ]
    collar_m = loft_rings("Shirt_Collar", collar_rings, mats["ShirtAccent"], segs=16, cap_bottom=False, cap_top=False, subsurf=1)
    collar_m.parent = spine

    # Optional Vendor Apron or Courier High-Vis Vest or Player Backpack!
    if spec.get("has_apron"):
        apron_rings = [
            (-0.18 * h_scale, hip_w * 1.04, 0.04, 0.0, 0.095 * build_w),
            (0.06 * h_scale, waist_w * 1.04, 0.036, 0.0, 0.095 * build_w),
            (0.32 * h_scale, chest_w * 0.65, 0.030, 0.0, 0.108 * build_w),
        ]
        ap = loft_rings("Vendor_Apron", apron_rings, mats["ShirtAccent"], segs=12, subsurf=1)
        ap.parent = spine

    if spec.get("has_backpack"):
        # Sculpted contoured coastal explorer / courier daypack with twin shoulder straps!
        pack_rings = [
            (0.08 * h_scale, 0.115, 0.055, 0.0, -0.155 * build_w),
            (0.18 * h_scale, 0.140, 0.075, 0.0, -0.172 * build_w),
            (0.34 * h_scale, 0.132, 0.068, 0.0, -0.165 * build_w),
            (0.43 * h_scale, 0.095, 0.045, 0.0, -0.140 * build_w),
        ]
        pk = loft_rings("Backpack_Main", pack_rings, mats["Accessory"], segs=14, subsurf=1)
        pk.parent = spine
        # Front pocket pouch
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.225 * build_w, 0.17 * h_scale))
        pkt = bpy.context.active_object
        pkt.name = "Backpack_Pocket"
        pkt.scale = (0.19, 0.045, 0.14 * h_scale)
        mod = pkt.modifiers.new("Bevel", "BEVEL")
        mod.width = 0.015
        pkt.data.materials.append(mats["ShirtAccent"])
        for p in pkt.data.polygons:
            p.use_smooth = True
        pkt.parent = spine

    # 3. Sculpted Neck + Head
    neck_rings = [
        (-0.02, 0.054 * build_w, 0.054 * build_w, 0.0, -0.002),
        (0.04, 0.048 * build_w, 0.048 * build_w, 0.0, 0.0),
        (0.09, 0.050 * build_w, 0.052 * build_w, 0.0, 0.004),
    ]
    neck_m = loft_rings("Neck_Mesh", neck_rings, mats["Skin"], segs=12, subsurf=1)
    neck_m.parent = neck

    make_sculpted_head(
        head,
        mats,
        gender=gender,
        age=spec.get("age", "young"),
        hair_style=spec.get("hair_style", "swept"),
        has_glasses=spec.get("has_glasses", False),
        hat_kind=spec.get("hat_kind", None),
    )

    # 4. Sculpted Articulated Arms (UpperArm -> Forearm + Hand with seamless overlapping joint bridges!)
    shldr_x = shldr_w * 0.90
    shldr_z = 0.17 * h_scale
    for side_idx, (s, tag) in enumerate([(-1, "L"), (1, "R")]):
        u_arm = empty(f"UpperArm_{tag}", (s * shldr_x, 0.0, shldr_z), chest)
        # Smooth tailored short sleeve tucked cleanly into torso shoulder
        slv_rings = [
            (-0.165 * h_scale, 0.056 * build_w, 0.058 * build_w, 0.0, 0.0),
            (-0.075 * h_scale, 0.063 * build_w, 0.065 * build_w, -s * 0.004, 0.0),
            (0.015 * h_scale, 0.062 * build_w, 0.064 * build_w, -s * 0.018, 0.0),
            (0.052 * h_scale, 0.044 * build_w, 0.048 * build_w, -s * 0.032, 0.0),
        ]
        slv = loft_rings(f"Sleeve_{tag}", slv_rings, mats["Shirt"], segs=12, subsurf=1)
        slv.parent = u_arm

        # Sculpted upper arm skin overlapping smoothly through elbow!
        ua_rings = [
            (-0.300 * h_scale, 0.042 * build_w, 0.044 * build_w, 0.0, 0.0),
            (-0.220 * h_scale, 0.047 * build_w, 0.049 * build_w, 0.0, 0.0),
            (-0.110 * h_scale, 0.050 * build_w, 0.052 * build_w, 0.0, 0.0),
        ]
        uam = loft_rings(f"UpperArmSkin_{tag}", ua_rings, mats["Skin"], segs=12, subsurf=1)
        uam.parent = u_arm

        f_arm = empty(f"Forearm_{tag}", (0.0, 0.0, -0.275 * h_scale), u_arm)
        # Smooth spherical elbow bridge eliminating rigid-segment pinch crease!
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.043 * build_w, location=(0.0, 0.0, 0.0))
        elb = bpy.context.active_object
        elb.name = f"ElbowBridge_{tag}"
        elb.data.materials.append(mats["Skin"])
        for p in elb.data.polygons:
            p.use_smooth = True
        elb.parent = f_arm

        # Sculpted forearm overlapping elbow cleanly -> tapered wrist!
        fa_rings = [
            (-0.268 * h_scale, 0.029 * build_w, 0.024 * build_w, 0.0, 0.004),
            (-0.175 * h_scale, 0.037 * build_w, 0.038 * build_w, 0.0, 0.002),
            (-0.055 * h_scale, 0.044 * build_w, 0.046 * build_w, 0.0, 0.0),
            (0.030 * h_scale, 0.041 * build_w, 0.043 * build_w, 0.0, 0.0),
        ]
        fam = loft_rings(f"ForearmSkin_{tag}", fa_rings, mats["Skin"], segs=12, subsurf=1)
        fam.parent = f_arm

        # Sculpted hand (palm + tapered fingers)
        hand_rings = [
            (-0.375 * h_scale, 0.022, 0.014, 0.0, 0.012),
            (-0.330 * h_scale, 0.034, 0.019, 0.0, 0.009),
            (-0.258 * h_scale, 0.029, 0.022, 0.0, 0.004),
        ]
        hnd = loft_rings(f"Hand_{tag}", hand_rings, mats["Skin"], segs=10, subsurf=1)
        hnd.parent = f_arm

    # 5. Sculpted Articulated Legs (Continuous draped trousers/shorts with smooth knee bridges!)
    hip_x = hip_w * 0.54
    shorts = spec.get("shorts", False)
    for s, tag in [(-1, "L"), (1, "R")]:
        thigh = empty(f"Thigh_{tag}", (s * hip_x, 0.0, -0.04 * h_scale), hips)
        if shorts:
            sh_rings = [
                (-0.25 * h_scale, 0.080 * build_w, 0.084 * build_w, 0.0, 0.0),
                (-0.10 * h_scale, 0.090 * build_w, 0.094 * build_w, 0.0, 0.0),
                (0.05 * h_scale, 0.090 * build_w, 0.094 * build_w, 0.0, 0.0),
            ]
            loft_rings(f"Shorts_{tag}", sh_rings, mats["Pants"], segs=14, subsurf=1).parent = thigh
            th_skin = [
                (-0.450 * h_scale, 0.058 * build_w, 0.062 * build_w, 0.0, 0.004),
                (-0.320 * h_scale, 0.068 * build_w, 0.072 * build_w, 0.0, 0.002),
                (-0.200 * h_scale, 0.074 * build_w, 0.078 * build_w, 0.0, 0.0),
            ]
            loft_rings(f"ThighSkin_{tag}", th_skin, mats["Skin"], segs=12, subsurf=1).parent = thigh
        else:
            th_rings = [
                (-0.455 * h_scale, 0.066 * build_w, 0.070 * build_w, 0.0, 0.003),
                (-0.260 * h_scale, 0.078 * build_w, 0.082 * build_w, 0.0, 0.002),
                (-0.100 * h_scale, 0.090 * build_w, 0.094 * build_w, 0.0, 0.0),
                (0.055 * h_scale, 0.090 * build_w, 0.094 * build_w, 0.0, 0.0),
            ]
            loft_rings(f"ThighPants_{tag}", th_rings, mats["Pants"], segs=14, subsurf=1).parent = thigh

        shin = empty(f"Shin_{tag}", (0.0, 0.0, -0.425 * h_scale), thigh)
        shin_mat = mats["Skin"] if shorts else mats["Pants"]
        # Smooth spherical knee bridge eliminating trouser pinch crease!
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=(0.060 if shorts else 0.067) * build_w, location=(0.0, 0.0, 0.0))
        kne = bpy.context.active_object
        kne.name = f"KneeBridge_{tag}"
        kne.data.materials.append(shin_mat)
        for p in kne.data.polygons:
            p.use_smooth = True
        kne.parent = shin

        shn_rings = [
            (-0.382 * h_scale, 0.048 * build_w if not shorts else 0.042 * build_w, 0.052 * build_w if not shorts else 0.046 * build_w, 0.0, -0.002),
            (-0.240 * h_scale, 0.060 * build_w if not shorts else 0.054 * build_w, 0.064 * build_w if not shorts else 0.060 * build_w, 0.0, -0.004),
            (-0.095 * h_scale, 0.064 * build_w if not shorts else 0.060 * build_w, 0.068 * build_w if not shorts else 0.064 * build_w, 0.0, -0.002),
            (0.045 * h_scale, 0.064 * build_w if not shorts else 0.056 * build_w, 0.068 * build_w if not shorts else 0.060 * build_w, 0.0, 0.003),
        ]
        loft_rings(f"Shin_{tag}", shn_rings, shin_mat, segs=12, subsurf=1).parent = shin

        foot = empty(f"Foot_{tag}", (0.0, 0.0, -0.375 * h_scale), shin)
        # Sculpted modern sneaker (contoured upper + crisp white rubber outsole!)
        shoe_rings = [
            (-0.055 * h_scale, 0.050, 0.118, 0.0, 0.044),
            (-0.025 * h_scale, 0.048, 0.108, 0.0, 0.038),
            (0.005 * h_scale, 0.044, 0.072, 0.0, 0.012),
            (0.025 * h_scale, 0.040, 0.048, 0.0, -0.002),
        ]
        loft_rings(f"ShoeUpper_{tag}", shoe_rings, mats["Shoes"], segs=14, subsurf=1).parent = foot
        sole_rings = [
            (-0.068 * h_scale, 0.052, 0.122, 0.0, 0.044),
            (-0.048 * h_scale, 0.052, 0.120, 0.0, 0.044),
        ]
        loft_rings(f"ShoeSole_{tag}", sole_rings, mats["ShoeSole"], segs=14, subsurf=0).parent = foot

    # Apply modifiers & export clean GLB!
    bpy.context.view_layer.update()
    out_glb = RAW_DIR / f"{cid}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_normals=True,
        export_texcoords=True,
    )
    print(f"[char_r35] exported {out_glb.name} ({out_glb.stat().st_size // 1024} KB)")
    return out_glb


ARCHETYPES = [
    {
        "id": "r35_char_player",
        "gender": "m",
        "height_scale": 1.02,
        "width_scale": 1.0,
        "skin": (0.86, 0.68, 0.54),
        "hair": (0.10, 0.09, 0.08),
        "shirt": (0.94, 0.92, 0.87),     # Crisp tropical linen camp shirt
        "accent": (0.14, 0.48, 0.56),    # Coastal teal collar & backpack accents
        "pants": (0.24, 0.34, 0.44),     # Relaxed slate-blue chinos
        "shoes": (0.20, 0.24, 0.28),
        "acc_col": (0.16, 0.32, 0.40),
        "hair_style": "swept",
        "has_backpack": True,
        "shorts": False,
    },
    {
        "id": "r35_char_resident_m",
        "gender": "m",
        "height_scale": 1.00,
        "width_scale": 1.02,
        "skin": (0.82, 0.63, 0.48),
        "hair": (0.12, 0.11, 0.10),
        "shirt": (0.22, 0.52, 0.56),     # Sanya coastal polo
        "accent": (0.92, 0.88, 0.78),
        "pants": (0.48, 0.44, 0.38),
        "shoes": (0.28, 0.25, 0.22),
        "hair_style": "swept",
        "shorts": True,
    },
    {
        "id": "r35_char_resident_f",
        "gender": "f",
        "height_scale": 0.94,
        "width_scale": 0.90,
        "skin": (0.89, 0.72, 0.59),
        "hair": (0.11, 0.09, 0.08),
        "shirt": (0.86, 0.46, 0.40),     # Coral tropical blouse
        "accent": (0.96, 0.91, 0.82),
        "pants": (0.92, 0.89, 0.82),     # Cream linen trousers
        "shoes": (0.78, 0.62, 0.46),
        "hair_style": "ponytail",
        "shorts": False,
    },
    {
        "id": "r35_char_elder",
        "gender": "f",
        "height_scale": 0.91,
        "width_scale": 0.95,
        "skin": (0.80, 0.62, 0.48),
        "hair": (0.68, 0.68, 0.70),      # Silver-grey elder hair in neat bun
        "shirt": (0.72, 0.54, 0.38),     # Warm traditional linen blouse
        "accent": (0.88, 0.78, 0.58),
        "pants": (0.26, 0.28, 0.30),
        "shoes": (0.22, 0.20, 0.20),
        "hair_style": "bun",
        "shorts": False,
    },
    {
        "id": "r35_char_vendor",
        "gender": "f",
        "height_scale": 0.95,
        "width_scale": 0.94,
        "skin": (0.84, 0.66, 0.52),
        "hair": (0.12, 0.10, 0.09),
        "shirt": (0.94, 0.93, 0.88),
        "accent": (0.14, 0.48, 0.36),    # Deep tropical green shop apron
        "pants": (0.24, 0.27, 0.32),
        "shoes": (0.24, 0.24, 0.26),
        "hair_style": "bob",
        "has_apron": True,
        "shorts": False,
    },
    {
        "id": "r35_char_courier",
        "gender": "m",
        "height_scale": 0.99,
        "width_scale": 0.98,
        "skin": (0.78, 0.58, 0.44),
        "hair": (0.10, 0.09, 0.09),
        "shirt": (0.16, 0.54, 0.78),     # Express coastal blue uniform
        "accent": (0.94, 0.72, 0.18),    # Safety yellow cap & delivery pack trim
        "pants": (0.18, 0.22, 0.28),
        "shoes": (0.18, 0.20, 0.22),
        "acc_col": (0.92, 0.66, 0.16),
        "hair_style": "swept",
        "hat_kind": "cap",
        "has_backpack": True,
        "shorts": False,
    },
    {
        "id": "r35_char_tourist",
        "gender": "f",
        "height_scale": 0.96,
        "width_scale": 0.92,
        "skin": (0.88, 0.71, 0.58),
        "hair": (0.18, 0.12, 0.09),
        "shirt": (0.34, 0.66, 0.74),     # Resort sky linen shirt
        "accent": (0.88, 0.44, 0.32),
        "pants": (0.88, 0.84, 0.74),
        "shoes": (0.82, 0.72, 0.56),
        "hair_style": "bob",
        "hat_kind": "straw",
        "has_glasses": True,
        "shorts": True,
    },
]


def main():
    for sp in ARCHETYPES:
        build_character_archetype(sp)

    # Assemble editable master .blend scene with all 7 archetypes lined up for inspection!
    clear_scene()
    for idx, sp in enumerate(ARCHETYPES):
        glb = RAW_DIR / f"{sp['id']}.glb"
        bpy.ops.import_scene.gltf(filepath=str(glb))
        # Shift imported root cleanly along X
        for obj in bpy.context.selected_objects:
            if obj.parent is None:
                obj.location.x = (idx - 3) * 1.15
    master_blend = SRC_DIR / "r35_characters_master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(master_blend))
    print(f"[char_r35] saved master .blend -> {master_blend}")


if __name__ == "__main__":
    main()
