"""
Shared architectural layout, bay rhythms, street geometry, and Blender 5.2.3 helpers
for Experiment A (Tropical Urban Architecture Facades: A1 / A2 / A3).

Coordinate convention:
  Three.js: East=+X, Up=+Y, South=+Z (North=-Z)
  Blender:  East=+X, North=+Y, Up=+Z  via common.three_to_blender(x, y, z) = (x, -z, y)

Parcel: 60m (X: -30..+30) x 40m (Z: -26..+14 in Three.js)
  - 12m Street (Z: 0..+12): North sidewalk (0..1.5), 2-lane asphalt (1.5..10.5), South sidewalk (10.5..12.0)
  - Building 1 (4F Qilou Arcade):       X: -24.0..0.0  (6 bays x 4m), Z: -12.0..0.0, H: 14.4m (+parapet 16.4m)
      Arcade clear depth: Z: -3.8..0.0 -> columns at Z=-0.35 (clear depth 3.45m >= 3.0m)
  - Narrow Alleyway:                    X: 0.0..+1.5
  - Building 2 (6F Self-Built House):   X: +1.5..+21.5 (5 bays x 4m), Z: -12.0..0.0, H: 19.3m (+parapet 20.4m)
  - Rear Setback Lane:                  Z: -15.0..-12.0
  - Building 3 (24F Coastal High-Rise): X: -16.0..+16.0 (8 bays x 4m), Z: -26.0..-15.0, H: 72.0m (+crown 76.5m)
"""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import common

REPO_ROOT = common.REPO_ROOT
ART_LAB_ROOT = common.ART_LAB_ROOT
TEX_ROOT = REPO_ROOT / "assets" / "textures"
EXP_A_ASSETS = ART_LAB_ROOT / "experiments" / "A"
OUT_A_ROOT = ART_LAB_ROOT / "out" / "round1" / "A"

# ---------------------------------------------------------------------------
# Shared Building Footprints & Floor Heights (Identical across A1 / A2 / A3)
# ---------------------------------------------------------------------------
QILOU_SPEC = {
    "name": "Bldg_Qilou_4F",
    "x0": -24.0,
    "x1": 0.0,
    "z_front": 0.0,       # Three.js Z (South street face)
    "z_back": -12.0,      # Three.js Z (North rear face)
    "arcade_z": -3.8,     # Recessed 1F shopfront wall (3.8m total, >3.2m clear inside columns)
    "col_z": -0.35,       # Arcade column centerline
    "bay_w": 4.0,
    "n_bays": 6,
    "gf_h": 4.2,          # Ground floor arcade clear/floor height
    "fl_h": 3.4,          # Upper floors (2F, 3F, 4F)
    "n_upper": 3,         # Total 4 floors -> roof at 4.2 + 3*3.4 = 14.4m
    "parapet_h": 1.6,
    # Bay pattern (max consecutive identical = 2 <= 3!)
    "bay_types": [
        "arch_shutter_a",
        "balcony_shutter_b",
        "pediment_double_c",
        "pediment_double_c",
        "balcony_shutter_b",
        "corner_pilaster_d",
    ],
}

SELFBUILT_SPEC = {
    "name": "Bldg_SelfBuilt_6F",
    "x0": 1.5,
    "x1": 21.5,
    "z_front": 0.0,
    "z_back": -12.0,
    "bay_w": 4.0,
    "n_bays": 5,
    "gf_h": 3.8,          # Ground floor shopfront
    "fl_h": 3.1,          # Upper 5 floors (2F..6F) -> roof at 3.8 + 5*3.1 = 19.3m
    "n_upper": 5,
    "parapet_h": 1.1,
    # Bay pattern per floor (max consecutive identical = 1 <= 3!)
    "bay_types": [
        "balcony_cage",
        "double_win_ac",
        "stair_vent",
        "balcony_open",
        "double_win_grille",
    ],
}

TOWER_SPEC = {
    "name": "Bldg_Tower_24F",
    "x0": -16.0,
    "x1": 16.0,
    "z_front": -15.0,
    "z_back": -26.0,
    "bay_w": 4.0,
    "n_bays": 8,
    "gf_h": 4.5,          # Ground lobby + podium
    "fl_h": 2.95,         # 23 upper floors -> 4.5 + 23*2.95 = 72.35m (24 stories)
    "n_upper": 23,
    "parapet_h": 1.4,
    # Bay pattern (max consecutive identical = 2 <= 3!)
    "bay_types": [
        "corner_loggia",
        "recessed_balcony",
        "wide_window",
        "core_recess",
        "core_recess",
        "wide_window",
        "recessed_balcony",
        "corner_loggia",
    ],
}

QILOU_ROOF_Y = QILOU_SPEC["gf_h"] + QILOU_SPEC["n_upper"] * QILOU_SPEC["fl_h"]        # 14.4m
SELFBUILT_ROOF_Y = SELFBUILT_SPEC["gf_h"] + SELFBUILT_SPEC["n_upper"] * SELFBUILT_SPEC["fl_h"]  # 19.3m
TOWER_ROOF_Y = TOWER_SPEC["gf_h"] + TOWER_SPEC["n_upper"] * TOWER_SPEC["fl_h"]        # 72.35m


def bvec(x: float, y_up: float, z_three: float) -> Vector:
    """Convert Three.js (x, y_up, z_south) to Blender (x, y_north=-z, z_up=y_up)."""
    return Vector((float(x), float(-z_three), float(y_up)))


def add_bm_box(bm: bmesh.types.BMesh, cx: float, cy_up: float, cz_three: float,
               sx: float, sy_up: float, sz_three: float,
               mat_idx: int = 0, uv_scale: float = 0.25):
    """Add an axis-aligned box in Three.js coordinates into a BMesh with clean box-projected UVs."""
    mat_t = Matrix.Translation(bvec(cx, cy_up, cz_three))
    mat_s = Matrix.Diagonal((sx, sz_three, sy_up, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_t @ mat_s)
    verts = ret["verts"]
    uv_layer = bm.loops.layers.uv.verify()
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in f.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    loop[uv_layer].uv = (co.x * uv_scale, co.y * uv_scale)
                elif ay >= ax:
                    loop[uv_layer].uv = (co.x * uv_scale, co.z * uv_scale)
                else:
                    loop[uv_layer].uv = (co.y * uv_scale, co.z * uv_scale)
    return verts


def add_bm_cylinder(bm: bmesh.types.BMesh, cx: float, cy_up: float, cz_three: float,
                    radius: float, height: float, segments: int = 16,
                    axis: str = "Y", mat_idx: int = 0, uv_scale: float = 0.5):
    """Add a cylinder centered at Three.js (cx, cy_up, cz_three). axis in {'X','Y','Z'} (Three.js)."""
    rot = Matrix.Identity(4)
    if axis == "X":
        rot = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    elif axis == "Z":
        rot = Matrix.Rotation(math.pi * 0.5, 4, "X")
    # Default create_cone is along Blender Z (= Three.js Y up)
    xform = Matrix.Translation(bvec(cx, cy_up, cz_three)) @ rot
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=height,
        matrix=xform,
    )
    verts = ret["verts"]
    vset = set(verts)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.x * uv_scale, co.z * uv_scale)
    return verts


def add_bm_box_rot(bm: bmesh.types.BMesh, cx: float, cy_up: float, cz_three: float,
                   sx: float, sy_up: float, sz_three: float,
                   rot_x_deg: float = 0.0, rot_y_deg: float = 0.0, rot_z_deg: float = 0.0,
                   mat_idx: int = 0, uv_scale: float = 0.25):
    """Add a rotated box in Three.js space (rotations in Blender XYZ mapped nicely)."""
    # Three.js rotX -> Blender rotX, Three.js rotY(yaw) -> Blender rotZ, Three.js rotZ -> Blender -rotY
    eul = Euler((math.radians(rot_x_deg), math.radians(-rot_z_deg), math.radians(rot_y_deg)), "XYZ")
    mat_t = Matrix.Translation(bvec(cx, cy_up, cz_three))
    mat_r = eul.to_matrix().to_4x4()
    mat_s = Matrix.Diagonal((sx, sz_three, sy_up, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_t @ mat_r @ mat_s)
    verts = ret["verts"]
    vset = set(verts)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.x * uv_scale, co.z * uv_scale)
    return verts


def finalize_bmesh_object(name: str, bm: bmesh.types.BMesh, materials: list, collection=None) -> bpy.types.Object:
    """Convert BMesh into a Blender mesh object with assigned material slots."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for mat in materials:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    target_col = collection or bpy.context.scene.collection
    target_col.objects.link(obj)
    return obj


def count_mesh_tris(obj: bpy.types.Object) -> int:
    """Count exact triangle count of a Blender mesh object (evaluated if modifiers exist)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mesh.calc_loop_triangles()
    n = len(mesh.loop_triangles)
    eval_obj.to_mesh_clear()
    return n


def load_image_cached(filepath: Path, colorspace: str = "sRGB") -> bpy.types.Image:
    key = f"{filepath.name}_{colorspace}_{filepath.parent.name}"
    if key in bpy.data.images:
        return bpy.data.images[key]
    img = bpy.data.images.load(str(filepath), check_existing=False)
    img.name = key
    img.colorspace_settings.name = colorspace
    return img


def make_cc0_weathered_material(
    name: str,
    tex_slot: str,
    tint_rgb=(1.0, 1.0, 1.0),
    uv_scale: float = 0.25,
    rough_bias: float = 0.0,
    weather_strength: float = 0.42,
    ao_strength: float = 0.45,
    mildew_color=(0.11, 0.12, 0.09),
) -> bpy.types.Material:
    """
    Create a CC0 PBR material (from assets/textures/<tex_slot>) layered with:
      1. World-space anisotropic vertical rain streaks & mildew mask (stronger near base & horizontal sills)
      2. Cycles Ambient Occlusion crevice darkening
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # UV + Mapping
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    slot_dir = TEX_ROOT / tex_slot
    albedo_img = load_image_cached(slot_dir / "albedo.jpg", "sRGB")
    normal_img = load_image_cached(slot_dir / "normal.jpg", "Non-Color")
    rough_img = load_image_cached(slot_dir / "roughness.jpg", "Non-Color")

    tex_alb = nt.nodes.new("ShaderNodeTexImage")
    tex_alb.image = albedo_img
    nt.links.new(mp.outputs["Vector"], tex_alb.inputs["Vector"])

    tex_nor = nt.nodes.new("ShaderNodeTexImage")
    tex_nor.image = normal_img
    nt.links.new(mp.outputs["Vector"], tex_nor.inputs["Vector"])

    tex_rgh = nt.nodes.new("ShaderNodeTexImage")
    tex_rgh.image = rough_img
    nt.links.new(mp.outputs["Vector"], tex_rgh.inputs["Vector"])

    # Tint albedo
    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    mix_tint.inputs[0].default_value = 1.0
    mix_tint.inputs[7].default_value = (*tint_rgb, 1.0)
    nt.links.new(tex_alb.outputs["Color"], mix_tint.inputs[6])

    # World-space rain streaks & base humidity mildew
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    # Stretch X/Y vs Z for vertical rain streaks (high freq horizontally, low freq vertically)
    comb_streak = nt.nodes.new("ShaderNodeCombineXYZ")
    mul_sx = nt.nodes.new("ShaderNodeMath")
    mul_sx.operation = "MULTIPLY"
    mul_sx.inputs[1].default_value = 0.85
    nt.links.new(sep_pos.outputs["X"], mul_sx.inputs[0])

    mul_sy = nt.nodes.new("ShaderNodeMath")
    mul_sy.operation = "MULTIPLY"
    mul_sy.inputs[1].default_value = 0.85
    nt.links.new(sep_pos.outputs["Y"], mul_sy.inputs[0])

    mul_sz = nt.nodes.new("ShaderNodeMath")
    mul_sz.operation = "MULTIPLY"
    mul_sz.inputs[1].default_value = 0.14  # vertical stretch
    nt.links.new(sep_pos.outputs["Z"], mul_sz.inputs[0])

    nt.links.new(mul_sx.outputs["Value"], comb_streak.inputs["X"])
    nt.links.new(mul_sy.outputs["Value"], comb_streak.inputs["Y"])
    nt.links.new(mul_sz.outputs["Value"], comb_streak.inputs["Z"])

    noise_streak = nt.nodes.new("ShaderNodeTexNoise")
    noise_streak.inputs["Scale"].default_value = 2.4
    noise_streak.inputs["Detail"].default_value = 6.0
    noise_streak.inputs["Roughness"].default_value = 0.65
    nt.links.new(comb_streak.outputs["Vector"], noise_streak.inputs["Vector"])

    ramp_streak = nt.nodes.new("ShaderNodeValToRGB")
    ramp_streak.color_ramp.elements[0].position = 0.46
    ramp_streak.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_streak.color_ramp.elements[1].position = 0.78
    ramp_streak.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(noise_streak.outputs["Fac"], ramp_streak.inputs["Fac"])

    # Periodic floor sill band modulation (sin/mod Z every ~3.1m for drip stains under sills/ACs)
    mod_z = nt.nodes.new("ShaderNodeMath")
    mod_z.operation = "MODULO"
    mod_z.inputs[1].default_value = 3.1
    nt.links.new(sep_pos.outputs["Z"], mod_z.inputs[0])

    sill_band = nt.nodes.new("ShaderNodeMapRange")
    sill_band.inputs["From Min"].default_value = 0.3
    sill_band.inputs["From Max"].default_value = 2.0
    sill_band.inputs["To Min"].default_value = 1.0
    sill_band.inputs["To Max"].default_value = 0.35
    nt.links.new(mod_z.outputs["Value"], sill_band.inputs["Value"])

    # Base splash dampness near ground Z=0..2.2m
    base_damp = nt.nodes.new("ShaderNodeMapRange")
    base_damp.inputs["From Min"].default_value = 0.0
    base_damp.inputs["From Max"].default_value = 2.5
    base_damp.inputs["To Min"].default_value = 0.55
    base_damp.inputs["To Max"].default_value = 0.0
    nt.links.new(sep_pos.outputs["Z"], base_damp.inputs["Value"])

    mul_sill_streak = nt.nodes.new("ShaderNodeMath")
    mul_sill_streak.operation = "MULTIPLY"
    nt.links.new(ramp_streak.outputs["Color"], mul_sill_streak.inputs[0])
    nt.links.new(sill_band.outputs["Result"], mul_sill_streak.inputs[1])

    add_weather = nt.nodes.new("ShaderNodeMath")
    add_weather.operation = "MAXIMUM"
    nt.links.new(mul_sill_streak.outputs["Value"], add_weather.inputs[0])
    nt.links.new(base_damp.outputs["Result"], add_weather.inputs[1])

    scale_w = nt.nodes.new("ShaderNodeMath")
    scale_w.operation = "MULTIPLY"
    scale_w.inputs[1].default_value = weather_strength
    nt.links.new(add_weather.outputs["Value"], scale_w.inputs[0])

    # Blend mildew/rain stain into tinted albedo
    mix_weather = nt.nodes.new("ShaderNodeMix")
    mix_weather.data_type = "RGBA"
    mix_weather.inputs[7].default_value = (*mildew_color, 1.0)
    nt.links.new(scale_w.outputs["Value"], mix_weather.inputs[0])
    nt.links.new(mix_tint.outputs[2], mix_weather.inputs[6])

    # Cycles AO darkening in crevices
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 1.4
    nt.links.new(mix_weather.outputs[2], ao.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs[0].default_value = ao_strength
    nt.links.new(mix_weather.outputs[2], mix_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    # Roughness with subtle bias + weathering increase
    rgh_add = nt.nodes.new("ShaderNodeMath")
    rgh_add.operation = "ADD"
    rgh_add.inputs[1].default_value = rough_bias
    nt.links.new(tex_rgh.outputs["Color"], rgh_add.inputs[0])

    rgh_clamp = nt.nodes.new("ShaderNodeClamp")
    rgh_clamp.inputs["Min"].default_value = 0.25
    rgh_clamp.inputs["Max"].default_value = 0.96
    nt.links.new(rgh_add.outputs["Value"], rgh_clamp.inputs["Value"])
    nt.links.new(rgh_clamp.outputs["Result"], bsdf.inputs["Roughness"])

    # Normal Map
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = 0.75
    nt.links.new(tex_nor.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_glass_material(name: str, tint=(0.06, 0.11, 0.14), roughness: float = 0.08) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.12
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.85
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.6
    return mat


def make_street_and_context(mat_asphalt, mat_sidewalk, mat_curb, mat_line, mat_tactile, mat_context, collection=None):
    """Build the 60x40m Jiefang-Rd style 12m street + sidewalks + tactile paving + lane markings + distant context apron."""
    bm = bmesh.new()
    mats = [mat_asphalt, mat_sidewalk, mat_curb, mat_line, mat_tactile, mat_context]

    # Distant context ground (1200x1200m at y=-0.06 so aerial 300m never sees black horizon void)
    add_bm_box(bm, 0.0, -0.09, 20.0, 1200.0, 0.06, 1200.0, mat_idx=5, uv_scale=0.02)

    # 12m Street Roadway asphalt (X=-120..+120, Z=1.5..10.5 -> width 9m)
    add_bm_box(bm, 0.0, -0.04, 6.0, 240.0, 0.08, 9.0, mat_idx=0, uv_scale=0.18)

    # North Sidewalk + Building Plot Slab (X=-30..+30, Z=-27..+1.5, top at Y=0.14)
    add_bm_box(bm, 0.0, 0.07, -12.75, 64.0, 0.14, 28.5, mat_idx=1, uv_scale=0.35)
    # North Curbstone (Z=1.35..1.55)
    add_bm_box(bm, 0.0, 0.08, 1.45, 64.0, 0.16, 0.22, mat_idx=2, uv_scale=0.5)
    # Yellow Tactile Blind Paving Strip along North Sidewalk (Z=0.85)
    add_bm_box(bm, 0.0, 0.144, 0.85, 56.0, 0.012, 0.36, mat_idx=4, uv_scale=1.0)

    # South Sidewalk (Z=10.5..12.5, top at Y=0.14)
    add_bm_box(bm, 0.0, 0.07, 11.5, 90.0, 0.14, 2.0, mat_idx=1, uv_scale=0.35)
    add_bm_box(bm, 0.0, 0.08, 10.55, 90.0, 0.16, 0.22, mat_idx=2, uv_scale=0.5)

    # Dashed Center Yellow/White Lane Divider (Z=6.0)
    for x in range(-48, 52, 8):
        add_bm_box(bm, float(x), 0.006, 6.0, 4.0, 0.012, 0.16, mat_idx=4, uv_scale=1.0)
    # Edge white lines
    add_bm_box(bm, 0.0, 0.005, 1.85, 110.0, 0.01, 0.12, mat_idx=3, uv_scale=1.0)
    add_bm_box(bm, 0.0, 0.005, 10.15, 110.0, 0.01, 0.12, mat_idx=3, uv_scale=1.0)

    # Zebra Crosswalk near X=-27
    for i in range(6):
        zz = 2.4 + i * 1.45
        add_bm_box(bm, -27.0, 0.007, zz, 3.2, 0.012, 0.55, mat_idx=3, uv_scale=1.0)

    return finalize_bmesh_object("Street_Jiefang_60x40", bm, mats, collection=collection)
