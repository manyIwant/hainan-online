#!/usr/bin/env python3
"""
Experiment B (Coastal Road & Coconut Grove - Sanya Bay Road 250m+ section)
Blender 5.2.3 LTS Cycles Metal GPU renderer for variants B1, B2, B3.

Usage:
  art-lab/tools/lock.sh /opt/homebrew/bin/blender -b -P art-lab/blender/exp_B.py -- --variant B1 --cam all --samples 64
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import common  # noqa: E402
import exp_B_assets as assets  # noqa: E402

EXP_B_DIR = common.ART_LAB_ROOT / "experiments" / "B"
ASSETS_DIR = EXP_B_DIR / "assets"
TEX_DIR = ASSETS_DIR / "textures"
V1_TEX_DIR = common.REPO_ROOT / "assets" / "textures"

ROAD_AZIMUTH_DEG = 168.05
AZ_RAD = math.radians(ROAD_AZIMUTH_DEG)
# Three.js (East=+X, Up=+Y, South=+Z)
T_X = math.sin(AZ_RAD)
T_Z = -math.cos(AZ_RAD)
R_X = -T_Z
R_Z = T_X

ROAD_LEN = 360.0  # [-180, +180]


def local_to_blender(s: float, u: float, y: float = 0.0) -> Vector:
    tx = s * T_X + u * R_X
    tz = s * T_Z + u * R_Z
    return common.three_to_blender((tx, y, tz))


def ground_height_at_u(u: float) -> float:
    if -12.0 <= u <= -1.5 or 1.5 <= u <= 12.0:
        lane_mid = -6.75 if u < 0 else 6.75
        return 0.03 * max(0.0, 1.0 - ((u - lane_mid) / 5.25) ** 2)
    if -1.5 < u < 1.5:
        return 0.18
    if -16.0 <= u < -12.0 or 12.0 < u <= 16.0:
        return 0.16
    if u < -16.0:
        return 0.16 + 0.015 * min(10.0, -16.0 - u)
    if 16.0 < u <= 36.0:
        t = (u - 16.0) / 20.0
        return 0.16 * (1.0 - t) - 0.12 * t
    if 36.0 < u <= 58.0:
        t = (u - 36.0) / 22.0
        return -0.12 * (1.0 - t) - 0.95 * t
    return -0.95


def make_strip_mesh(name: str, u_samples, s_min: float, s_max: float, s_segs: int, y_fn, uv_scale=(1.0, 1.0), uv_world_su=False, mat=None):
    """Build a corridor strip aligned along Sanya Bay Road (s, u) in Blender world coordinates."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    nu = len(u_samples)
    grid = []
    for i in range(s_segs + 1):
        sf = i / s_segs
        s = s_min + (s_max - s_min) * sf
        row = []
        for j, u in enumerate(u_samples):
            y = y_fn(s, u)
            row.append(bm.verts.new(local_to_blender(s, u, y)))
        grid.append((sf, s, row))

    u0, u1 = u_samples[0], u_samples[-1]
    u_span = max(1e-4, u1 - u0)

    for i in range(s_segs):
        sf0, s0, r0 = grid[i]
        sf1, s1, r1 = grid[i + 1]
        for j in range(nu - 1):
            ua, ub = u_samples[j], u_samples[j + 1]
            # Counter-clockwise facing +Z (Up) in Blender
            f = bm.faces.new((r0[j], r0[j + 1], r1[j + 1], r1[j]))
            f.smooth = True
            if uv_world_su:
                # Normalized [0..1] over (s_min..s_max, u0..u1) for world-space splat map
                uvs = [
                    ((s0 - s_min) / (s_max - s_min), 1.0 - (ua - u0) / u_span),
                    ((s0 - s_min) / (s_max - s_min), 1.0 - (ub - u0) / u_span),
                    ((s1 - s_min) / (s_max - s_min), 1.0 - (ub - u0) / u_span),
                    ((s1 - s_min) / (s_max - s_min), 1.0 - (ua - u0) / u_span),
                ]
            else:
                v0 = (s0 - s_min) / uv_scale[1]
                v1 = (s1 - s_min) / uv_scale[1]
                tu0 = (ua - u0) / uv_scale[0]
                tu1 = (ub - u0) / uv_scale[0]
                uvs = [(tu0, v0), (tu1, v0), (tu1, v1), (tu0, v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat:
        obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def add_decal_quad(bm: bmesh.types.BMesh, uv_layer, s: float, u: float, y: float, length: float, width: float, yaw_local: float = 0.0):
    """Add a road-aligned decal quad centered at (s, u, y)."""
    ca = math.cos(yaw_local)
    sa = math.sin(yaw_local)
    hl = length * 0.5
    hw = width * 0.5
    corners_local = [(-hl, -hw), (-hl, hw), (hl, hw), (hl, -hw)]
    verts = []
    for ds, du in corners_local:
        rs = ds * ca - du * sa
        ru = ds * sa + du * ca
        verts.append(bm.verts.new(local_to_blender(s + rs, u + ru, y)))
    f = bm.faces.new(verts)
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_layer].uv = uv


def make_tiled_pbr_mat(name: str, alb_path: Path, nrm_path: Path = None, rgh_path: Path = None, tint=(1.0, 1.0, 1.0), rough_mult=1.0, cookie_strength: float = 0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.38

    tex_alb = nt.nodes.new("ShaderNodeTexImage")
    tex_alb.image = assets.load_img(alb_path, "sRGB")

    # Apply tint
    mix_t = nt.nodes.new("ShaderNodeMix")
    mix_t.data_type = "RGBA"
    mix_t.blend_type = "MULTIPLY"
    mix_t.inputs[0].default_value = 1.0
    mix_t.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(tex_alb.outputs["Color"], mix_t.inputs[6])
    col_out = mix_t.outputs[2]

    if cookie_strength > 0.0:
        col_out = apply_b3_shadow_cookie_to_color(nt, col_out, cookie_strength)

    nt.links.new(col_out, bsdf.inputs["Base Color"])

    if rgh_path and rgh_path.exists():
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = assets.load_img(rgh_path, "Non-Color")
        mul_r = nt.nodes.new("ShaderNodeMath")
        mul_r.operation = "MULTIPLY"
        mul_r.inputs[1].default_value = rough_mult
        nt.links.new(tex_r.outputs["Color"], mul_r.inputs[0])
        nt.links.new(mul_r.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = min(1.0, 0.78 * rough_mult)

    if nrm_path and nrm_path.exists():
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = assets.load_img(nrm_path, "Non-Color")
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = 0.75
        nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def apply_b3_shadow_cookie_to_color(nt, color_socket, strength: float = 0.55):
    """Project B3 stylized dappled canopy shadow cookie onto world ground along noon sun direction."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # Scale world XY to 22m tile period for crisp dappled canopy projection
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0 / 24.0, 1.0 / 24.0, 1.0)
    nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])

    tex_ck = nt.nodes.new("ShaderNodeTexImage")
    tex_ck.image = assets.load_img(TEX_DIR / "b3_shadow_cookie.png", "Non-Color")
    tex_ck.extension = "REPEAT"
    nt.links.new(mapping.outputs["Vector"], tex_ck.inputs["Vector"])

    # Cool blue-tinted shade modulation (stylized tropical sun/shade contrast!)
    mix_ck = nt.nodes.new("ShaderNodeMix")
    mix_ck.data_type = "RGBA"
    mix_ck.blend_type = "MULTIPLY"
    mix_ck.inputs[0].default_value = strength
    nt.links.new(color_socket, mix_ck.inputs[6])
    nt.links.new(tex_ck.outputs["Color"], mix_ck.inputs[7])
    return mix_ck.outputs[2]


def make_decal_mat(name: str, rgba_path: Path, nrm_path: Path = None, roughness: float = 0.78, metallic: float = 0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = assets.load_img(rgba_path, "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])

    if nrm_path and nrm_path.exists():
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = assets.load_img(nrm_path, "Non-Color")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.9
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_b2_splat_ground_mat():
    """
    True 4-channel Splat Shader for B2 coastal grove & beach transition:
      R = Coastal sand (Poly Haven CC0)
      G = Patchy tropical grass (Poly Haven CC0)
      B = Fallen palm leaf litter (procedural)
      A = Exposed roots & dark tree-base soil (procedural)
    """
    mat = bpy.data.materials.new("Mat_B2_SplatGround")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.30

    uv = nt.nodes.new("ShaderNodeTexCoord")

    # Splat weight map sampled at 1x over the whole strip [0..1]
    tex_w = nt.nodes.new("ShaderNodeTexImage")
    tex_w.image = assets.load_img(TEX_DIR / "b2_splat_weights.png", "Non-Color")
    tex_w.extension = "EXTEND"
    nt.links.new(uv.outputs["UV"], tex_w.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex_w.outputs["Color"], sep.inputs["Color"])

    # World-tiled detail UVs (~5m tiles along 360m x 42m strip -> scale (72, 8.4))
    map_det = nt.nodes.new("ShaderNodeMapping")
    map_det.inputs["Scale"].default_value = (72.0, 8.4, 1.0)
    nt.links.new(uv.outputs["UV"], map_det.inputs["Vector"])

    def add_layer(img_path):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = assets.load_img(img_path, "sRGB")
        nt.links.new(map_det.outputs["Vector"], t.inputs["Vector"])
        return t.outputs["Color"]

    c_sand = add_layer(V1_TEX_DIR / "coastal_sand" / "albedo.jpg")
    c_grass = add_layer(V1_TEX_DIR / "tropical_grass" / "albedo.jpg")
    c_litter = add_layer(TEX_DIR / "b2_litter_albedo.png")
    c_roots = add_layer(TEX_DIR / "b2_roots_albedo.png")

    # Weighted blend: sand*R + grass*G + litter*B + roots*A
    def scale_col(col_sock, w_sock):
        sc = nt.nodes.new("ShaderNodeVectorMath")
        sc.operation = "SCALE"
        nt.links.new(col_sock, sc.inputs[0])
        nt.links.new(w_sock, sc.inputs["Scale"])
        return sc.outputs["Vector"]

    def add_col(a, b):
        ad = nt.nodes.new("ShaderNodeVectorMath")
        ad.operation = "ADD"
        nt.links.new(a, ad.inputs[0])
        nt.links.new(b, ad.inputs[1])
        return ad.outputs["Vector"]

    sum1 = add_col(scale_col(c_sand, sep.outputs["Red"]), scale_col(c_grass, sep.outputs["Green"]))
    sum2 = add_col(scale_col(c_litter, sep.outputs["Blue"]), scale_col(c_roots, tex_w.outputs["Alpha"]))
    final_col = add_col(sum1, sum2)

    nt.links.new(final_col, bsdf.inputs["Base Color"])

    # Combine litter & sand normal micro-relief
    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = assets.load_img(TEX_DIR / "b2_litter_normal.png", "Non-Color")
    nt.links.new(map_det.outputs["Vector"], t_nrm.inputs["Vector"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.65
    nt.links.new(t_nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_b3_clean_road_mat():
    """B3 clean color-coded coastal road with crisp markings & stylized dappled shadow cookie."""
    mat = bpy.data.materials.new("Mat_B3_CleanRoad")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35

    # Clean baked road markings tinted to a crisp cool slate-blue asphalt for strong color readability
    uv = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = assets.load_img(TEX_DIR / "b2_road_baked_albedo.png", "sRGB")
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])

    # Lift & tint cleanly toward crisp warm-slate coastal asphalt
    bc = nt.nodes.new("ShaderNodeBrightContrast")
    bc.inputs["Bright"].default_value = 0.04
    bc.inputs["Contrast"].default_value = 0.14
    nt.links.new(tex.outputs["Color"], bc.inputs["Color"])

    col_with_cookie = apply_b3_shadow_cookie_to_color(nt, bc.outputs["Color"], strength=0.62)
    nt.links.new(col_with_cookie, bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_sanya_sea_mat():
    """Sanya Bay tropical turquoise-to-deep-blue sea with crisp shoreline foam & controlled noon specular."""
    mat = bpy.data.materials.new("Mat_SanyaSea")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    uv = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    # u (X in UV) goes 0 at shoreline -> 1 at open sea (800m offshore)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position = 0.0
    el[0].color = (0.76, 0.84, 0.84, 1.0)     # white shoreline foam edge
    e1 = ramp.color_ramp.elements.new(0.012)
    e1.color = (0.055, 0.34, 0.34, 1.0)       # translucent tropical turquoise shallows
    e2 = ramp.color_ramp.elements.new(0.085)
    e2.color = (0.018, 0.17, 0.29, 1.0)       # vivid Sanya Bay jade-blue
    el[1].position = 0.45
    el[1].color = (0.008, 0.085, 0.20, 1.0)   # deep South China Sea cobalt
    nt.links.new(sep.outputs["X"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Gentle tropical sea ripples
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.32
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.58
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.12
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def place_instanced_group(proto_objs, transforms, col_name: str):
    """Link-instance Blender meshes cleanly (zero extra mesh memory for 468 palms!)."""
    col = bpy.data.collections.new(col_name)
    bpy.context.scene.collection.children.link(col)

    for idx, tr in enumerate(transforms):
        pos_bl = common.three_to_blender(tr["pos"])
        # Convert Three.js Y-up yaw + tilt to Blender Z-up Euler:
        # Three.js yaw rotates around +Y (counter-clockwise from +X toward -Z), which equals Blender +Z rotation!
        yaw = float(tr.get("yaw", 0.0))
        tilt = math.radians(float(tr.get("tilt_deg", 0.0)))
        sc = float(tr.get("scale", 1.0))

        for p_idx, proto in enumerate(proto_objs):
            inst = bpy.data.objects.new(f"{col_name}_{idx:03d}_{p_idx}", proto.data)
            inst.location = pos_bl
            inst.rotation_mode = "XYZ"
            inst.rotation_euler = Euler((0.0, tilt, yaw), "XYZ")
            inst.scale = (sc, sc, sc)
            col.objects.link(inst)


def build_corridor_geometry(variant: str, layout: dict):
    """Build the full Sanya Bay Road 360m coastal corridor tailored to variant B1 / B2 / B3."""
    s_min, s_max = -180.0, 180.0
    is_b3 = variant == "B3"
    cookie_w = 0.55 if is_b3 else 0.0

    # 1. Carriageways (two 10.5m 3-lane roadways: u in [-12, -1.5] and [1.5, 12])
    if variant == "B1":
        mat_road = make_tiled_pbr_mat(
            "Mat_B1_Asphalt",
            V1_TEX_DIR / "asphalt_road" / "albedo.jpg",
            V1_TEX_DIR / "asphalt_road" / "normal.jpg",
            V1_TEX_DIR / "asphalt_road" / "roughness.jpg",
            tint=(0.76, 0.77, 0.79),
            rough_mult=1.05,
        )
        road_uv = (5.25, 5.25)
    elif variant == "B2":
        mat_road = make_tiled_pbr_mat(
            "Mat_B2_BakedRoad",
            TEX_DIR / "b2_road_baked_albedo.png",
            V1_TEX_DIR / "asphalt_road" / "normal.jpg",
            TEX_DIR / "b2_road_baked_roughness.png",
        )
        road_uv = (10.5, 24.0)
    else:
        mat_road = make_b3_clean_road_mat()
        road_uv = (10.5, 24.0)

    make_strip_mesh("Road_SeaSide3Lanes", [1.5, 4.125, 6.75, 9.375, 12.0], s_min, s_max, 40, lambda s, u: ground_height_at_u(u), uv_scale=road_uv, mat=mat_road)
    make_strip_mesh("Road_Inland3Lanes", [-12.0, -9.375, -6.75, -4.125, -1.5], s_min, s_max, 40, lambda s, u: ground_height_at_u(u), uv_scale=road_uv, mat=mat_road)

    # 2. Granite Curbs (median edges u=+/-1.5 and sidewalk edges u=+/-12.0)
    mat_curb = make_tiled_pbr_mat(
        "Mat_GraniteCurb",
        V1_TEX_DIR / "weathered_concrete" / "albedo.jpg",
        V1_TEX_DIR / "weathered_concrete" / "normal.jpg",
        V1_TEX_DIR / "weathered_concrete" / "roughness.jpg",
        tint=(0.95, 0.93, 0.89) if not is_b3 else (0.98, 0.96, 0.92),
        cookie_strength=cookie_w * 0.8,
    )
    for cname, uc, h in [("Curb_MedL", -1.5, 0.18), ("Curb_MedR", 1.5, 0.18), ("Curb_Sea", 12.0, 0.16), ("Curb_Inland", -12.0, 0.16)]:
        make_strip_mesh(cname, [uc - 0.11, uc - 0.08, uc + 0.08, uc + 0.11], s_min, s_max, 18,
                        lambda s, u, _uc=uc, _h=h: _h if abs(u - _uc) < 0.095 else 0.0, uv_scale=(0.5, 2.0), mat=mat_curb)

    # 3. Central 3m Median Green Strip (u in [-1.5, 1.5])
    mat_grass = make_tiled_pbr_mat(
        "Mat_TropicalGrass",
        V1_TEX_DIR / "tropical_grass" / "albedo.jpg",
        V1_TEX_DIR / "tropical_grass" / "normal.jpg",
        V1_TEX_DIR / "tropical_grass" / "roughness.jpg",
        tint=(0.82, 0.95, 0.72) if not is_b3 else (0.68, 1.08, 0.56),
        cookie_strength=cookie_w,
    )
    make_strip_mesh("Median_Green", [-1.42, 0.0, 1.42], s_min, s_max, 24, lambda s, u: 0.185, uv_scale=(4.0, 4.0), mat=mat_grass)

    # 4. 4m Sidewalks (sea-side u in [12, 16] with blind path + inland u in [-16, -12])
    mat_sw = make_tiled_pbr_mat(
        "Mat_SidewalkPaver",
        TEX_DIR / "sidewalk_paver_albedo.png",
        TEX_DIR / "sidewalk_paver_normal.png",
        TEX_DIR / "sidewalk_paver_roughness.png",
        tint=(1.0, 0.98, 0.95) if not is_b3 else (1.06, 0.99, 0.91),
        cookie_strength=cookie_w,
    )
    make_strip_mesh("Sidewalk_Sea4m", [12.0, 13.0, 14.0, 15.0, 16.0], s_min, s_max, 40, lambda s, u: 0.16, uv_scale=(4.0, 4.0), mat=mat_sw)
    make_strip_mesh("Sidewalk_Inland4m", [-16.0, -15.0, -14.0, -13.0, -12.0], s_min, s_max, 30, lambda s, u: 0.16, uv_scale=(4.0, 4.0), mat=mat_sw)

    # 5. Inland Coastal Park Backing & Broad Aerial Horizon Ground (eliminates any black void in 175m aerial!)
    make_strip_mesh("Inland_ParkEdge", [-48.0, -32.0, -22.0, -16.0], s_min, s_max, 18, lambda s, u: ground_height_at_u(u), uv_scale=(6.0, 6.0), mat=mat_grass)
    mat_inland_bg = common.make_principled_material("Mat_InlandBackdrop", (0.16, 0.21, 0.12), roughness=0.92)
    make_strip_mesh("Inland_HorizonExtend", [-650.0, -180.0, -47.5], -720.0, 720.0, 12, lambda s, u: 0.26, uv_scale=(40.0, 40.0), mat=mat_inland_bg)
    # Corridor end extensions so road & beach continue smoothly off-frame in 175m aerial
    make_strip_mesh("Corridor_EndNorth", [-48.0, 36.0], -720.0, -179.5, 6, lambda s, u: 0.08, uv_scale=(12.0, 12.0), mat=mat_inland_bg)
    make_strip_mesh("Corridor_EndSouth", [-48.0, 36.0], 179.5, 720.0, 6, lambda s, u: 0.08, uv_scale=(12.0, 12.0), mat=mat_inland_bg)
    mat_sand_bg = common.make_principled_material("Mat_SandBackdrop", (0.58, 0.49, 0.35), roughness=0.92)
    make_strip_mesh("Beach_EndNorth", [35.8, 58.0], -720.0, -179.5, 6, lambda s, u: ground_height_at_u(u), uv_scale=(12.0, 12.0), mat=mat_sand_bg)
    make_strip_mesh("Beach_EndSouth", [35.8, 58.0], 179.5, 720.0, 6, lambda s, u: ground_height_at_u(u), uv_scale=(12.0, 12.0), mat=mat_sand_bg)

    # Subtle cream stucco resort boundary wall at u = -25m
    mat_wall = make_tiled_pbr_mat(
        "Mat_InlandWall",
        V1_TEX_DIR / "tropical_plaster" / "albedo.jpg",
        V1_TEX_DIR / "tropical_plaster" / "normal.jpg",
        V1_TEX_DIR / "tropical_plaster" / "roughness.jpg",
        tint=(0.94, 0.91, 0.85),
    )
    make_strip_mesh("Inland_LowWall", [-25.5, -25.1], s_min, s_max, 12, lambda s, u: 1.65 if abs(u + 25.3) < 0.18 else 0.18, uv_scale=(2.0, 6.0), mat=mat_wall)

    # 6. 20m Coastal Coconut Grove + Beach Edge (u in [16, 58])
    if variant == "B2":
        # B2 signature: World-space 4-channel Splat Shader covering entire grove + beach!
        mat_splat = make_b2_splat_ground_mat()
        u_pts = [16.0 + i * (42.0 / 28.0) for i in range(29)]
        make_strip_mesh("B2_SplatGroveAndBeach", u_pts, s_min, s_max, 64, lambda s, u: ground_height_at_u(u), uv_world_su=True, mat=mat_splat)
    else:
        # B1 & B3: Distinct grove lawn strip + sandy beach slope
        make_strip_mesh("Grove_Lawn20m", [16.0, 20.0, 24.0, 28.0, 32.0, 36.0], s_min, s_max, 42, lambda s, u: ground_height_at_u(u), uv_scale=(5.0, 5.0), mat=mat_grass)
        mat_sand = make_tiled_pbr_mat(
            "Mat_CoastalSand",
            V1_TEX_DIR / "coastal_sand" / "albedo.jpg",
            V1_TEX_DIR / "coastal_sand" / "normal.jpg",
            V1_TEX_DIR / "coastal_sand" / "roughness.jpg",
            tint=(1.05, 0.98, 0.85) if not is_b3 else (1.10, 1.02, 0.86),
            cookie_strength=cookie_w * 0.45,
        )
        make_strip_mesh("Beach_Sand", [35.8, 39.0, 43.0, 47.0, 52.0, 58.0], s_min, s_max, 42, lambda s, u: ground_height_at_u(u), uv_scale=(6.0, 6.0), mat=mat_sand)

    # 7. Sanya Bay Ocean Surface (u in [52, 850], extends far along s for clean aerial framing)
    mat_sea = make_sanya_sea_mat()
    make_strip_mesh("SanyaBay_Sea", [52.0, 60.0, 80.0, 140.0, 320.0, 850.0], -720.0, 720.0, 28, lambda s, u: -0.58, uv_world_su=False, uv_scale=(798.0, 1440.0), mat=mat_sea)

    # 8. B1 Exclusive: True Lived-In Road Decal Meshes (worn markings, asphalt patches, manholes, sand drifts!)
    if variant == "B1":
        mat_mark = make_decal_mat("Mat_B1_DecalMarkings", TEX_DIR / "road_decal_markings.png", roughness=0.72)
        make_strip_mesh("B1_Decal_MarkingsSea", [1.55, 6.75, 11.95], s_min, s_max, 30, lambda s, u: ground_height_at_u(u) + 0.011, uv_scale=(10.4, 24.0), mat=mat_mark)
        make_strip_mesh("B1_Decal_MarkingsInland", [-11.95, -6.75, -1.55], s_min, s_max, 30, lambda s, u: ground_height_at_u(u) + 0.011, uv_scale=(10.4, 24.0), mat=mat_mark)

        furn = layout["furniture"]
        # Asphalt repair patches
        mat_patch = make_decal_mat("Mat_B1_DecalPatch", TEX_DIR / "road_decal_patch.png", roughness=0.84)
        bm_p = bmesh.new()
        uv_p = bm_p.loops.layers.uv.new("UVMap")
        for p in furn["patches"]:
            add_decal_quad(bm_p, uv_p, p["s"], p["u"], ground_height_at_u(p["u"]) + 0.016, p["length"], p["width"], p["yaw"])
        mp = bpy.data.meshes.new("B1_Decal_Patches")
        bm_p.to_mesh(mp)
        bm_p.free()
        op = bpy.data.objects.new("B1_Decal_Patches", mp)
        op.data.materials.append(mat_patch)
        bpy.context.scene.collection.objects.link(op)

        # Cast-iron manholes
        mat_mh = make_decal_mat("Mat_B1_DecalManhole", TEX_DIR / "road_decal_manhole.png", TEX_DIR / "road_decal_manhole_normal.png", roughness=0.52, metallic=0.65)
        bm_m = bmesh.new()
        uv_m = bm_m.loops.layers.uv.new("UVMap")
        for mh in furn["manholes"]:
            d = mh["radius"] * 2.0
            add_decal_quad(bm_m, uv_m, mh["s"], mh["u"], ground_height_at_u(mh["u"]) + 0.019, d, d, 0.0)
        mm = bpy.data.meshes.new("B1_Decal_Manholes")
        bm_m.to_mesh(mm)
        bm_m.free()
        om = bpy.data.objects.new("B1_Decal_Manholes", mm)
        om.data.materials.append(mat_mh)
        bpy.context.scene.collection.objects.link(om)

        # Wind-blown sand encroachment onto sea-side sidewalk
        mat_sd = make_decal_mat("Mat_B1_DecalSandDrift", TEX_DIR / "road_decal_sand_drift.png", roughness=0.90)
        bm_s = bmesh.new()
        uv_s = bm_s.loops.layers.uv.new("UVMap")
        for sd in furn["sand_drifts"]:
            add_decal_quad(bm_s, uv_s, sd["s"], sd["u"], 0.168, sd["length"], sd["width"], sd["yaw"])
        ms = bpy.data.meshes.new("B1_Decal_SandDrifts")
        bm_s.to_mesh(ms)
        bm_s.free()
        os_obj = bpy.data.objects.new("B1_Decal_SandDrifts", ms)
        os_obj.data.materials.append(mat_sd)
        bpy.context.scene.collection.objects.link(os_obj)


def populate_trees_and_furniture(variant: str, layout: dict):
    """Build prototype meshes (hidden off-camera) and instance all trees + coastal street furniture."""
    # Hidden prototype collection
    proto_col = bpy.data.collections.new("Prototypes")
    bpy.context.scene.collection.children.link(proto_col)
    proto_col.hide_render = True
    proto_col.hide_viewport = True

    def move_to_proto(objs):
        for o in objs:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            proto_col.objects.link(o)
        return objs

    if variant in ("B1", "B2"):
        mat_trunk = assets.make_pbr_image_mat(
            "Mat_PalmTrunk_Render",
            TEX_DIR / "palm_trunk_albedo.png",
            TEX_DIR / "palm_trunk_normal.png",
            TEX_DIR / "palm_trunk_roughness.png",
            roughness_default=0.84,
        )
        mat_frond = assets.make_pbr_image_mat(
            "Mat_PalmFrond_Render",
            TEX_DIR / "palm_frond_albedo.png",
            TEX_DIR / "palm_frond_normal.png",
            TEX_DIR / "palm_frond_roughness.png",
            alpha_cutout=True,
            roughness_default=0.45,
        )
        protos = {}
        for spec in assets.HERO_PALM_SPECS:
            protos[spec["id"]] = move_to_proto(assets.build_hero_palm_objects(spec, mat_trunk, mat_frond))

        by_vid = {i: [] for i in range(1, 9)}
        for t in layout["trees"]:
            by_vid[int(t["variant"])].append(t)
        for vid, items in by_vid.items():
            if items:
                place_instanced_group(protos[vid], items, f"PalmVar_{vid:02d}")
    else:
        # B3: Mixed species (4 solid palms + 3 banyans + 3 Terminalia) with vertex-color gradients
        mat_t_vc = assets.make_vertex_color_mat("Mat_B3_TrunkVC", roughness=0.82)
        mat_l_vc = assets.make_vertex_color_mat("Mat_B3_LeafVC", roughness=0.60)
        protos = {}
        for v in range(1, 5):
            protos[("coconut_palm", v)] = move_to_proto(assets.build_b3_palm(v, mat_t_vc, mat_l_vc))
        for v in range(1, 4):
            protos[("banyan", v)] = move_to_proto(assets.build_b3_banyan(v, mat_t_vc, mat_l_vc))
            protos[("terminalia", v)] = move_to_proto(assets.build_b3_terminalia(v, mat_t_vc, mat_l_vc))

        buckets = {}
        for t in layout["trees"]:
            key = (t["species"], int(t["variant"]))
            buckets.setdefault(key, []).append(t)
        for key, items in buckets.items():
            place_instanced_group(protos[key], items, f"B3_{key[0]}_{key[1]:02d}")

    # Coastal furniture: granite bollards, median street lamps, understory shrubs
    furn = layout["furniture"]
    # Bollard prototype
    mat_granite = make_tiled_pbr_mat("Mat_BollardGranite", V1_TEX_DIR / "weathered_concrete" / "albedo.jpg", V1_TEX_DIR / "weathered_concrete" / "normal.jpg")
    bm = bmesh.new()
    w = 0.14
    v0 = [bm.verts.new(p) for p in [(-w, -w, 0), (w, -w, 0), (w, w, 0), (-w, w, 0)]]
    v1 = [bm.verts.new(p) for p in [(-w, -w, 0.56), (w, -w, 0.56), (w, w, 0.56), (-w, w, 0.56)]]
    v2 = [bm.verts.new(p) for p in [(-w * 0.45, -w * 0.88, 0.72), (w * 0.45, -w * 0.88, 0.72), (w * 0.45, w * 0.88, 0.72), (-w * 0.45, w * 0.88, 0.72)]]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
        bm.faces.new((v1[i], v1[j], v2[j], v2[i]))
    bm.faces.new(v2)
    mb = bpy.data.meshes.new("Proto_Bollard")
    bm.to_mesh(mb)
    bm.free()
    ob = bpy.data.objects.new("Proto_Bollard", mb)
    ob.data.materials.append(mat_granite)
    proto_col.objects.link(ob)
    place_instanced_group([ob], furn["bollards"], "CoastalBollards")

    # Shrub prototype (jagged multi-cluster coastal foliage, matching GLB)
    mat_sh = assets.make_vertex_color_mat("Mat_ShrubVC_Render", roughness=0.76)
    bm_s = bmesh.new()
    for k in range(14):
        ang = (k / 14.0) * math.tau + (k % 3) * 0.14
        dist = 0.22 + 0.36 * ((k * 37) % 10) / 10.0 if k > 1 else 0.08
        rad = 0.25 + 0.15 * ((k * 17) % 10) / 10.0
        pc = Vector((math.cos(ang) * dist, math.sin(ang) * dist, 0.18 + 0.26 * ((k * 23) % 10) / 10.0))
        ret = bmesh.ops.create_icosphere(bm_s, subdivisions=2, radius=rad)
        for v in ret["verts"]:
            n_j = 1.0 + 0.32 * math.sin(v.co.x * 16.0 + k * 2.1) * math.cos(v.co.y * 15.0 - k) + 0.18 * math.sin(v.co.z * 18.0)
            v.co = Vector((v.co.x * 1.15 * n_j, v.co.y * 1.15 * n_j, v.co.z * 0.72 * n_j)) + pc
            for f in v.link_faces:
                f.smooth = False
    assets.paint_bm_vertex_color(bm_s, lambda co, nrm: (0.05 + 0.16 * max(0.0, min(1.0, co.z * 1.35)), 0.16 + 0.28 * max(0.0, min(1.0, co.z * 1.35)), 0.05 + 0.03 * max(0.0, nrm.z)))
    ms = bpy.data.meshes.new("Proto_Shrub")
    bm_s.to_mesh(ms)
    bm_s.free()
    os_p = bpy.data.objects.new("Proto_Shrub", ms)
    os_p.data.materials.append(mat_sh)
    proto_col.objects.link(os_p)
    place_instanced_group([os_p], furn["shrubs"], "UnderstoryShrubs")

    # Street lamp prototype
    mat_pole = common.make_principled_material("Mat_LampPole", (0.58, 0.60, 0.62), roughness=0.35, metallic=0.75)
    bm_l = bmesh.new()
    assets.add_tapered_branch(bm_l, Vector((0, 0, 0)), Vector((0, 0, 8.8)), 0.14, 0.065, sides=8)
    for sgn in (-1.0, 1.0):
        assets.add_tapered_branch(bm_l, Vector((0, 0, 8.4)), Vector((0, sgn * 1.1, 9.2)), 0.055, 0.045, sides=6)
        assets.add_tapered_branch(bm_l, Vector((0, sgn * 1.1, 9.2)), Vector((0, sgn * 2.1, 9.35)), 0.045, 0.038, sides=6)
    ml = bpy.data.meshes.new("Proto_StreetLamp")
    bm_l.to_mesh(ml)
    bm_l.free()
    ol = bpy.data.objects.new("Proto_StreetLamp", ml)
    ol.data.materials.append(mat_pole)
    proto_col.objects.link(ol)
    place_instanced_group([ol], furn["lamps"], "StreetLamps")


def main():
    args = common.parse_cli_args(default_variant="B1")
    variant = args.variant.upper()
    if variant not in ("B1", "B2", "B3"):
        raise ValueError(f"Unknown variant '{variant}'. Expected B1, B2, or B3.")

    layout_path = ASSETS_DIR / f"layout_{variant}.json"
    layout = json.loads(layout_path.read_text(encoding="utf-8"))

    common.clear_scene()
    scene = common.setup_render_engine(width=1600, height=900, samples=args.samples)
    # Increase transparent bounce depth so overlapping alpha coconut fronds render cleanly with zero black artifacts!
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4

    # Mandatory shared Sanya standard noon light
    common.setup_standard_light("noon")

    build_corridor_geometry(variant, layout)
    populate_trees_and_furniture(variant, layout)

    cams = common.setup_cameras("B")
    out_dir = Path(args.out_dir) if args.out_dir else (common.ART_LAB_ROOT / "out" / "round1" / "B" / variant)
    out_dir.mkdir(parents=True, exist_ok=True)

    target_cams = list(cams.keys()) if args.cam == "all" else [args.cam]
    for cam_id in target_cams:
        if cam_id not in cams:
            raise KeyError(f"Unknown camera '{cam_id}' in B.json")
        scene.camera = cams[cam_id]
        out_path = Path(args.out_file) if (args.out_file and len(target_cams) == 1) else (out_dir / f"blender_{cam_id}.png")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"[exp_B.py] Rendered {variant}/{cam_id} -> {out_path}")


if __name__ == "__main__":
    main()
