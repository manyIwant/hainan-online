"""
Round 1 Experiment E1 (Physical Sky Reference) — Blender 5.2.3 LTS Cycles Metal GPU + AgX.
Exact geometric parity with art-lab/realtime/src/experiments/E/sharedScene.ts:
  - 30m+ coastal asphalt street with lane markings, crosswalk & granite curbs
  - 2 multi-story Sanya Qilou buildings with real 3.4m deep colonnade arcade (x: 6.2..9.6),
    recessed windows, cantilevered balconies, AC units & hanging shop signs
  - 8 varied procedural 3D coconut palms (curved ringed trunks + 15 pinnate fronds + coconuts)
  - Sloping Sanya Bay sandy beach + shallow-to-deep South China Sea water shader
  - Distant urban horizon context blocks for 92m aerial view
  - 4 standard calibration spheres + 1.75m human proxy
  - Calls common.setup_standard_light(light) (MULTIPLE_SCATTERING physical sky / CIE_OVERCAST)
  - In post_rain mode, applies physical Rain Shelter dry/wet masking (dry matte arcade x>6.2 vs
    darkened glossy outdoor asphalt & path-traced mirror puddles x<6.2)

Usage:
  blender -b -P art-lab/blender/exp_E1.py -- --light all --cam eye,aerial --samples 64
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import common  # noqa: E402

COCONUT_PALM_SPECS = [
    {"x": -6.2, "z": 11.2, "height": 9.6, "leanX": -1.45, "leanZ": 0.35, "yaw": 0.3, "seed": 11},
    {"x": -8.6, "z": 7.4, "height": 10.8, "leanX": -1.85, "leanZ": -0.25, "yaw": 1.4, "seed": 22},
    {"x": -5.8, "z": 3.1, "height": 8.2, "leanX": -1.05, "leanZ": 0.45, "yaw": 2.5, "seed": 33},
    {"x": -9.8, "z": -0.8, "height": 11.4, "leanX": -2.15, "leanZ": -0.40, "yaw": 3.7, "seed": 44},
    {"x": -6.4, "z": -4.9, "height": 9.2, "leanX": -1.35, "leanZ": 0.20, "yaw": 4.8, "seed": 55},
    {"x": -10.4, "z": -8.6, "height": 10.4, "leanX": -1.95, "leanZ": -0.55, "yaw": 5.4, "seed": 66},
    {"x": -6.1, "z": -12.2, "height": 8.8, "leanX": -1.25, "leanZ": 0.30, "yaw": 0.9, "seed": 77},
    {"x": -9.2, "z": -15.6, "height": 11.0, "leanX": -1.75, "leanZ": -0.35, "yaw": 2.1, "seed": 88},
]


def mulberry32(seed: int):
    a = seed & 0xFFFFFFFF

    def next_f():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = ((a ^ (a >> 15)) * (1 | a)) & 0xFFFFFFFF
        t = (t + (((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF)) ^ t
        t &= 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0

    return next_f


def add_wet_shelter_nodes(
    mat,
    base_rgb,
    dry_roughness: float,
    is_post_rain: bool,
    porous_darken: float = 0.64,
    wet_roughness: float = 0.14,
    puddle_capable: bool = False,
    add_road_markings: bool = False,
    add_paver_grid: bool = False,
):
    """Build procedural PBR material with optional Rain Shelter dry/wet masking & path-traced puddles."""
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Fine surface grain / weathering noise
    noise_grain = nt.nodes.new("ShaderNodeTexNoise")
    noise_grain.inputs["Scale"].default_value = 3.8 if add_road_markings else 2.2
    noise_grain.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], noise_grain.inputs["Vector"])

    # Slight albedo modulation from noise
    mix_grain = nt.nodes.new("ShaderNodeMix")
    mix_grain.data_type = "RGBA"
    mix_grain.inputs[0].default_value = 0.16
    mix_grain.inputs[6].default_value = (*base_rgb, 1.0)
    mix_grain.inputs[7].default_value = (base_rgb[0] * 0.78, base_rgb[1] * 0.78, base_rgb[2] * 0.78, 1.0)
    nt.links.new(noise_grain.outputs["Fac"], mix_grain.inputs[0])
    color_sock = mix_grain.outputs[2]

    # Subtle bump
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08 if add_road_markings else 0.05
    bump.inputs["Distance"].default_value = 0.012
    nt.links.new(noise_grain.outputs["Fac"], bump.inputs["Height"])

    if add_road_markings:
        # Yellow dashed center line near x=0, white shoulder lines near x=+-3.85
        abs_x = nt.nodes.new("ShaderNodeMath")
        abs_x.operation = "ABSOLUTE"
        nt.links.new(sep.outputs["X"], abs_x.inputs[0])

        # Center yellow strip |x| < 0.08 and dashed along Y
        in_center = nt.nodes.new("ShaderNodeMath")
        in_center.operation = "LESS_THAN"
        in_center.inputs[1].default_value = 0.075
        nt.links.new(abs_x.outputs["Value"], in_center.inputs[0])

        mod_y = nt.nodes.new("ShaderNodeMath")
        mod_y.operation = "MODULO"
        mod_y.inputs[1].default_value = 4.2
        abs_y = nt.nodes.new("ShaderNodeMath")
        abs_y.operation = "ABSOLUTE"
        nt.links.new(sep.outputs["Y"], abs_y.inputs[0])
        nt.links.new(abs_y.outputs["Value"], mod_y.inputs[0])

        in_dash = nt.nodes.new("ShaderNodeMath")
        in_dash.operation = "LESS_THAN"
        in_dash.inputs[1].default_value = 2.1
        nt.links.new(mod_y.outputs["Value"], in_dash.inputs[0])

        yellow_mask = nt.nodes.new("ShaderNodeMath")
        yellow_mask.operation = "MULTIPLY"
        nt.links.new(in_center.outputs["Value"], yellow_mask.inputs[0])
        nt.links.new(in_dash.outputs["Value"], yellow_mask.inputs[1])

        mix_yellow = nt.nodes.new("ShaderNodeMix")
        mix_yellow.data_type = "RGBA"
        nt.links.new(yellow_mask.outputs["Value"], mix_yellow.inputs[0])
        nt.links.new(color_sock, mix_yellow.inputs[6])
        mix_yellow.inputs[7].default_value = (0.72, 0.44, 0.06, 1.0)
        color_sock = mix_yellow.outputs[2]

        # White edge shoulder line | |x| - 3.82 | < 0.06
        sub_e = nt.nodes.new("ShaderNodeMath")
        sub_e.operation = "SUBTRACT"
        sub_e.inputs[1].default_value = 3.82
        nt.links.new(abs_x.outputs["Value"], sub_e.inputs[0])
        abs_e = nt.nodes.new("ShaderNodeMath")
        abs_e.operation = "ABSOLUTE"
        nt.links.new(sub_e.outputs["Value"], abs_e.inputs[0])
        edge_mask = nt.nodes.new("ShaderNodeMath")
        edge_mask.operation = "LESS_THAN"
        edge_mask.inputs[1].default_value = 0.06
        nt.links.new(abs_e.outputs["Value"], edge_mask.inputs[0])

        mix_edge = nt.nodes.new("ShaderNodeMix")
        mix_edge.data_type = "RGBA"
        nt.links.new(edge_mask.outputs["Value"], mix_edge.inputs[0])
        nt.links.new(color_sock, mix_edge.inputs[6])
        mix_edge.inputs[7].default_value = (0.70, 0.69, 0.65, 1.0)
        color_sock = mix_edge.outputs[2]

    if add_paver_grid:
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.offset = 0.0
        brick.inputs["Scale"].default_value = 1.4
        brick.inputs["Mortar Size"].default_value = 0.025
        brick.inputs["Mortar Smooth"].default_value = 0.2
        brick.inputs["Color1"].default_value = (*base_rgb, 1.0)
        brick.inputs["Color2"].default_value = (base_rgb[0] * 0.90, base_rgb[1] * 0.90, base_rgb[2] * 0.89, 1.0)
        brick.inputs["Mortar"].default_value = (base_rgb[0] * 0.42, base_rgb[1] * 0.41, base_rgb[2] * 0.39, 1.0)
        nt.links.new(geom.outputs["Position"], brick.inputs["Vector"])
        color_sock = brick.outputs["Color"]

    if not is_post_rain:
        nt.links.new(color_sock, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = dry_roughness
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    # --- POST-RAIN PHYSICAL WETNESS + RAIN SHELTER MASKING ---
    # Sheltered Qilou arcade: Blender X in [6.2, 16.5], Y (=-ThreeZ) in [-14.8, 16.2], Z (=ThreeY) < 4.15
    mr_x = nt.nodes.new("ShaderNodeMapRange")
    mr_x.clamp = True
    mr_x.inputs["From Min"].default_value = 6.08
    mr_x.inputs["From Max"].default_value = 6.42
    nt.links.new(sep.outputs["X"], mr_x.inputs["Value"])

    mr_y1 = nt.nodes.new("ShaderNodeMapRange")
    mr_y1.clamp = True
    mr_y1.inputs["From Min"].default_value = -14.8
    mr_y1.inputs["From Max"].default_value = -14.4
    nt.links.new(sep.outputs["Y"], mr_y1.inputs["Value"])

    mr_y2 = nt.nodes.new("ShaderNodeMapRange")
    mr_y2.clamp = True
    mr_y2.inputs["From Min"].default_value = 16.2
    mr_y2.inputs["From Max"].default_value = 15.8
    nt.links.new(sep.outputs["Y"], mr_y2.inputs["Value"])

    mr_z = nt.nodes.new("ShaderNodeMapRange")
    mr_z.clamp = True
    mr_z.inputs["From Min"].default_value = 4.25
    mr_z.inputs["From Max"].default_value = 3.85
    nt.links.new(sep.outputs["Z"], mr_z.inputs["Value"])

    mul_xy = nt.nodes.new("ShaderNodeMath")
    mul_xy.operation = "MULTIPLY"
    nt.links.new(mr_x.outputs["Result"], mul_xy.inputs[0])
    nt.links.new(mr_y1.outputs["Result"], mul_xy.inputs[1])

    mul_xy2 = nt.nodes.new("ShaderNodeMath")
    mul_xy2.operation = "MULTIPLY"
    nt.links.new(mul_xy.outputs["Value"], mul_xy2.inputs[0])
    nt.links.new(mr_y2.outputs["Result"], mul_xy2.inputs[1])

    shelter_mask = nt.nodes.new("ShaderNodeMath")
    shelter_mask.operation = "MULTIPLY"
    nt.links.new(mul_xy2.outputs["Value"], shelter_mask.inputs[0])
    nt.links.new(mr_z.outputs["Result"], shelter_mask.inputs[1])

    # local_wet = 1.0 - shelter_mask (1.0 outside arcade, 0.0 dry inside Qilou arcade!)
    local_wet = nt.nodes.new("ShaderNodeMath")
    local_wet.operation = "SUBTRACT"
    local_wet.inputs[0].default_value = 1.0
    nt.links.new(shelter_mask.outputs["Value"], local_wet.inputs[1])

    # Porous darkening outside arcade
    dark_col = nt.nodes.new("ShaderNodeMix")
    dark_col.data_type = "RGBA"
    dark_col.blend_type = "MULTIPLY"
    dark_col.inputs[0].default_value = 1.0
    nt.links.new(color_sock, dark_col.inputs[6])
    dark_col.inputs[7].default_value = (porous_darken, porous_darken, porous_darken, 1.0)

    mix_wet_col = nt.nodes.new("ShaderNodeMix")
    mix_wet_col.data_type = "RGBA"
    nt.links.new(local_wet.outputs["Value"], mix_wet_col.inputs[0])
    nt.links.new(color_sock, mix_wet_col.inputs[6])
    nt.links.new(dark_col.outputs[2], mix_wet_col.inputs[7])

    # Wet roughness outside vs dry matte inside arcade
    mix_rough = nt.nodes.new("ShaderNodeMix")
    mix_rough.data_type = "FLOAT"
    nt.links.new(local_wet.outputs["Value"], mix_rough.inputs[0])
    mix_rough.inputs[2].default_value = dry_roughness
    mix_rough.inputs[3].default_value = wet_roughness

    if puddle_capable:
        puddle_noise = nt.nodes.new("ShaderNodeTexNoise")
        puddle_noise.inputs["Scale"].default_value = 0.24
        puddle_noise.inputs["Detail"].default_value = 4.0
        puddle_noise.inputs["Roughness"].default_value = 0.52
        nt.links.new(geom.outputs["Position"], puddle_noise.inputs["Vector"])

        puddle_ramp = nt.nodes.new("ShaderNodeMapRange")
        puddle_ramp.clamp = True
        puddle_ramp.inputs["From Min"].default_value = 0.44
        puddle_ramp.inputs["From Max"].default_value = 0.58
        nt.links.new(puddle_noise.outputs["Fac"], puddle_ramp.inputs["Value"])

        puddle_mask = nt.nodes.new("ShaderNodeMath")
        puddle_mask.operation = "MULTIPLY"
        nt.links.new(puddle_ramp.outputs["Result"], puddle_mask.inputs[0])
        nt.links.new(local_wet.outputs["Value"], puddle_mask.inputs[1])

        # Standing puddles darken slightly further and become mirror smooth (roughness=0.02, flat normal!)
        puddle_dark = nt.nodes.new("ShaderNodeMix")
        puddle_dark.data_type = "RGBA"
        puddle_dark.blend_type = "MULTIPLY"
        nt.links.new(puddle_mask.outputs["Value"], puddle_dark.inputs[0])
        nt.links.new(mix_wet_col.outputs[2], puddle_dark.inputs[6])
        puddle_dark.inputs[7].default_value = (0.76, 0.76, 0.76, 1.0)
        nt.links.new(puddle_dark.outputs[2], bsdf.inputs["Base Color"])

        final_rough = nt.nodes.new("ShaderNodeMix")
        final_rough.data_type = "FLOAT"
        nt.links.new(puddle_mask.outputs["Value"], final_rough.inputs[0])
        nt.links.new(mix_rough.outputs[0], final_rough.inputs[2])
        final_rough.inputs[3].default_value = 0.018
        nt.links.new(final_rough.outputs[0], bsdf.inputs["Roughness"])

        if "Coat Weight" in bsdf.inputs:
            nt.links.new(puddle_mask.outputs["Value"], bsdf.inputs["Coat Weight"])
            bsdf.inputs["Coat Roughness"].default_value = 0.01
            bsdf.inputs["Coat IOR"].default_value = 1.333

        # Flatten bump to mirror water plane inside puddles
        inv_puddle = nt.nodes.new("ShaderNodeMath")
        inv_puddle.operation = "SUBTRACT"
        inv_puddle.inputs[0].default_value = 1.0
        nt.links.new(puddle_mask.outputs["Value"], inv_puddle.inputs[1])
        bump_str = nt.nodes.new("ShaderNodeMath")
        bump_str.operation = "MULTIPLY"
        bump_str.inputs[1].default_value = 0.08 if add_road_markings else 0.05
        nt.links.new(inv_puddle.outputs["Value"], bump_str.inputs[0])
        nt.links.new(bump_str.outputs["Value"], bump.inputs["Strength"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        nt.links.new(mix_wet_col.outputs[2], bsdf.inputs["Base Color"])
        nt.links.new(mix_rough.outputs[0], bsdf.inputs["Roughness"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_water_material():
    mat = bpy.data.materials.new("Mat_SouthChinaSea")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Distance offshore (-22.5 - x) -> shallow turquoise near shore, deep cobalt offshore
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = -22.5
    mr.inputs["From Max"].default_value = -85.0
    nt.links.new(sep.outputs["X"], mr.inputs["Value"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    nt.links.new(mr.outputs["Result"], mix_col.inputs[0])
    mix_col.inputs[6].default_value = (0.07, 0.30, 0.29, 1.0)
    mix_col.inputs[7].default_value = (0.015, 0.08, 0.14, 1.0)
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    # Gentle ocean wave ripples
    wave = nt.nodes.new("ShaderNodeTexNoise")
    wave.inputs["Scale"].default_value = 0.45
    wave.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], wave.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.08
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_shop_material():
    mat = common.make_principled_material("Mat_ShopInteriorWarm", (0.24, 0.19, 0.14), 0.85, 0.0)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.22, 0.14, 0.06, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.45
    return mat


def create_mesh_from_bmesh(name: str, bm: bmesh.types.BMesh, mat):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj.data.materials.append(mat)
    return obj


def build_coconut_palms(trunk_mat, frond_mat, coconut_mat):
    """Build exact same 8 curved 3D coconut palms as sharedScene.ts using bmesh."""
    bm_trunk = bmesh.new()
    bm_frond = bmesh.new()
    bm_coco = bmesh.new()

    for spec in COCONUT_PALM_SPECS:
        rand = mulberry32(spec["seed"])
        x, z, h = spec["x"], spec["z"], spec["height"]
        lx, lz, yaw = spec["leanX"], spec["leanZ"], spec["yaw"]
        base_y = 0.06 if x < -7.4 else 0.12

        # Quadratic/cubic spine points in Three.js coords
        def spine_three(t: float) -> Vector:
            # Smooth curve matching CatmullRom through (0, 0.25, 0.72, 1.0)
            s = t * t * (1.35 - 0.35 * t)
            return Vector((x + lx * s, base_y + h * t, z + lz * s))

        segs = 18
        rad_segs = 9
        rings = []
        for i in range(segs + 1):
            t = i / segs
            pt = common.three_to_blender(spine_three(t))
            t_next = min(1.0, t + 0.02)
            t_prev = max(0.0, t - 0.02)
            tang = (common.three_to_blender(spine_three(t_next)) - common.three_to_blender(spine_three(t_prev))).normalized()
            ref = Vector((1, 0, 0)) if abs(tang.x) < 0.8 else Vector((0, 1, 0))
            n_vec = tang.cross(ref).normalized()
            b_vec = tang.cross(n_vec).normalized()
            ring_bump = 1.0 + 0.06 * math.sin(t * math.pi * 26.0)
            rad = (0.24 + (0.125 - 0.24) * (t ** 0.72)) * ring_bump
            ring_verts = []
            for j in range(rad_segs):
                phi = (j / rad_segs) * math.tau
                v_pos = pt + (n_vec * math.cos(phi) + b_vec * math.sin(phi)) * rad
                ring_verts.append(bm_trunk.verts.new(v_pos))
            rings.append(ring_verts)

        for i in range(segs):
            for j in range(rad_segs):
                jn = (j + 1) % rad_segs
                bm_trunk.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))

        crown_three = spine_three(1.0)

        # 5 coconuts under crown
        for k in range(5):
            ang = yaw + (k / 5.0) * math.tau
            c_pos = common.three_to_blender((
                crown_three.x + math.cos(ang) * 0.22,
                crown_three.y - 0.22,
                crown_three.z + math.sin(ang) * 0.22,
            ))
            ret = bmesh.ops.create_uvsphere(bm_coco, u_segments=8, v_segments=6, radius=0.145)
            for v in ret["verts"]:
                v.co.x *= 0.88
                v.co.y *= 0.88
                v.co.z *= 1.15
                v.co += c_pos

        # 15 arched pinnate fronds
        frond_count = 15
        for f in range(frond_count):
            tier = 0 if f < 5 else (1 if f < 11 else 2)
            az = yaw + (f / frond_count) * math.tau + (rand() - 0.5) * 0.25
            frond_len = (2.55 if tier == 0 else (3.25 if tier == 1 else 2.95)) * (0.92 + rand() * 0.16)
            lift = 1.35 if tier == 0 else (0.65 if tier == 1 else -0.15)
            droop = 0.85 if tier == 0 else (1.65 if tier == 1 else 2.25)

            dir_x = math.cos(az)
            dir_z = math.sin(az)
            side_x = -dir_z
            side_z = dir_x

            def arch_pt(u: float) -> Vector:
                horiz = u * frond_len
                dy = lift * math.sin(u * math.pi * 0.65) - droop * u * u
                return Vector((crown_three.x + dir_x * horiz, crown_three.y + dy, crown_three.z + dir_z * horiz))

            # Rachis ribbon
            r_pairs = []
            for s in range(9):
                u = s / 8.0
                p = arch_pt(u)
                hw = 0.055 + (0.012 - 0.055) * u
                v0 = bm_frond.verts.new(common.three_to_blender((p.x - side_x * hw, p.y, p.z - side_z * hw)))
                v1 = bm_frond.verts.new(common.three_to_blender((p.x + side_x * hw, p.y, p.z + side_z * hw)))
                r_pairs.append((v0, v1))
            for s in range(8):
                bm_frond.faces.new((r_pairs[s][0], r_pairs[s][1], r_pairs[s + 1][1], r_pairs[s + 1][0]))

            # 13 pairs of pinnate leaflets
            for lp in range(1, 14):
                u = 0.14 + (lp / 13.5) * 0.84
                base = arch_pt(u)
                env = math.sin(u * math.pi)
                leaf_len = (0.52 + 0.58 * env) * (0.88 if tier == 0 else 1.0)
                leaf_w = 0.068 * (0.65 + 0.35 * env)
                for side in (-1.0, 1.0):
                    sx = side_x * side
                    sz = side_z * side
                    mid = Vector((
                        base.x + sx * leaf_len * 0.52 + dir_x * leaf_len * 0.18,
                        base.y + 0.04 - leaf_len * 0.14,
                        base.z + sz * leaf_len * 0.52 + dir_z * leaf_len * 0.18,
                    ))
                    tip = Vector((
                        base.x + sx * leaf_len * 0.94 + dir_x * leaf_len * 0.34,
                        base.y - leaf_len * 0.46,
                        base.z + sz * leaf_len * 0.94 + dir_z * leaf_len * 0.34,
                    ))
                    vb0 = bm_frond.verts.new(common.three_to_blender((base.x - dir_x * leaf_w * 0.5, base.y, base.z - dir_z * leaf_w * 0.5)))
                    vb1 = bm_frond.verts.new(common.three_to_blender((base.x + dir_x * leaf_w * 0.5, base.y, base.z + dir_z * leaf_w * 0.5)))
                    vm0 = bm_frond.verts.new(common.three_to_blender((mid.x - dir_x * leaf_w * 0.42, mid.y, mid.z - dir_z * leaf_w * 0.42)))
                    vm1 = bm_frond.verts.new(common.three_to_blender((mid.x + dir_x * leaf_w * 0.42, mid.y, mid.z + dir_z * leaf_w * 0.42)))
                    vt = bm_frond.verts.new(common.three_to_blender((tip.x, tip.y, tip.z)))
                    bm_frond.faces.new((vb0, vb1, vm1, vm0))
                    bm_frond.faces.new((vm0, vm1, vt))

    create_mesh_from_bmesh("PalmTrunks_Merged", bm_trunk, trunk_mat)
    create_mesh_from_bmesh("PalmFronds_Merged", bm_frond, frond_mat)
    create_mesh_from_bmesh("PalmCoconuts_Merged", bm_coco, coconut_mat)


def build_beach_slope(sand_mat):
    bm = bmesh.new()
    nx, nz = 26, 20
    grid = []
    for iz in range(nz + 1):
        row = []
        wz = -230.0 + (iz / nz) * 460.0
        for ix in range(nx + 1):
            wx = -62.5 + (ix / nx) * 52.0
            t = max(0.0, min(1.0, (-10.5 - wx) / 52.0))
            dune = math.sin(wz * 0.09) * 0.04 * (1.0 - t)
            wy = 0.10 - 0.32 * min(1.0, t * 4.3) - 3.6 * max(0.0, t - 0.23) + dune
            row.append(bm.verts.new(common.three_to_blender((wx, wy, wz))))
        grid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
    create_mesh_from_bmesh("SanyaBay_BeachSlope", bm, sand_mat)


def build_qilou_building(name, z_min, z_max, floors, wall_mat, sign_mat, trim_mat, ceiling_mat, shutter_mat, glass_mat, shop_mat, metal_mat, ac_mat, pillar_count, has_shutters):
    len_z = z_max - z_min
    mid_z = (z_min + z_max) * 0.5
    arcade_h = 4.15
    floor_h = 3.25
    upper_floors = floors - 1
    upper_h = upper_floors * floor_h
    total_h = arcade_h + upper_h

    # Ground recessed core (x: 9.6 -> 16.5) leaving x: 6.2 -> 9.6 open 3.4m deep arcade
    common.create_box(f"{name}_GroundCore", (13.05, 0.14 + (arcade_h - 0.14) * 0.5, mid_z), (6.9, arcade_h - 0.14, len_z), wall_mat)

    bay_count = pillar_count - 1
    bay_span = len_z / bay_count
    for bi in range(bay_count):
        bz = z_min + (bi + 0.5) * bay_span
        common.create_box(f"{name}_ShopFrame_{bi}", (9.56, 1.85, bz), (0.16, 3.1, bay_span * 0.68), shutter_mat)
        common.create_box(f"{name}_ShopGlass_{bi}", (9.62, 1.85, bz), (0.06, 2.75, bay_span * 0.58), shop_mat)
        common.create_box(f"{name}_ShopTransom_{bi}", (9.52, 2.72, bz), (0.14, 0.10, bay_span * 0.64), trim_mat)
        if bi % 2 == 0:
            common.create_box(f"{name}_Sign_{bi}", (7.55, 3.38, bz), (1.15, 0.42, 0.10), sign_mat)

    # Colonnade pillars along x = 6.45
    for pi in range(pillar_count):
        pz = z_min + 0.45 + (pi / (pillar_count - 1)) * (len_z - 0.9)
        common.create_box(f"{name}_Plinth_{pi}", (6.45, 0.46, pz), (0.62, 0.64, 0.62), trim_mat)
        common.create_box(f"{name}_Pillar_{pi}", (6.45, 2.28, pz), (0.48, 3.05, 0.48), wall_mat)
        common.create_box(f"{name}_Capital_{pi}", (6.45, 3.92, pz), (0.64, 0.24, 0.64), trim_mat)

    # Overhanging arcade soffit slab & lintel
    common.create_box(f"{name}_ArcadeSoffit", (7.88, 4.18, mid_z), (3.56, 0.26, len_z + 0.16), ceiling_mat)
    common.create_box(f"{name}_FrontLintel", (6.18, 4.24, mid_z), (0.22, 0.36, len_z + 0.14), trim_mat)

    # Upper floors overhanging arcade
    common.create_box(f"{name}_UpperMass", (11.35, arcade_h + upper_h * 0.5, mid_z), (10.3, upper_h, len_z), wall_mat)
    for fl in range(1, upper_floors + 1):
        fy = arcade_h + fl * floor_h
        common.create_box(f"{name}_Cornice_{fl}", (6.08, fy, mid_z), (0.36, 0.18, len_z + 0.18), trim_mat)
    common.create_box(f"{name}_Parapet", (6.32, total_h + 0.58, mid_z), (0.34, 1.16, len_z), trim_mat)
    common.create_box(f"{name}_RoofSlab", (11.35, total_h + 0.12, mid_z), (10.3, 0.24, len_z), ceiling_mat)
    common.create_box(f"{name}_Penthouse", (13.2, total_h + 1.35, mid_z + 1.5), (3.6, 2.5, 4.2), wall_mat)

    for fl in range(upper_floors):
        base_fy = arcade_h + fl * floor_h
        for bi in range(bay_count):
            bz = z_min + (bi + 0.5) * bay_span
            is_balc = (bi + fl) % 2 == 0
            common.create_box(f"{name}_WinHead_{fl}_{bi}", (6.14, base_fy + 2.58, bz), (0.22, 0.14, 1.62), trim_mat)
            common.create_box(f"{name}_WinSill_{fl}_{bi}", (6.12, base_fy + 0.88, bz), (0.24, 0.12, 1.62), trim_mat)
            common.create_box(f"{name}_WinJambL_{fl}_{bi}", (6.15, base_fy + 1.73, bz - 0.74), (0.20, 1.62, 0.14), trim_mat)
            common.create_box(f"{name}_WinJambR_{fl}_{bi}", (6.15, base_fy + 1.73, bz + 0.74), (0.20, 1.62, 0.14), trim_mat)
            common.create_box(f"{name}_WinGlass_{fl}_{bi}", (6.19, base_fy + 1.73, bz), (0.06, 1.54, 1.32), glass_mat)
            common.create_box(f"{name}_MullV_{fl}_{bi}", (6.15, base_fy + 1.73, bz), (0.08, 1.54, 0.06), shutter_mat)
            common.create_box(f"{name}_MullH_{fl}_{bi}", (6.15, base_fy + 2.15, bz), (0.08, 0.06, 1.32), shutter_mat)

            if has_shutters:
                common.create_box(f"{name}_ShutL_{fl}_{bi}", (6.10, base_fy + 1.73, bz - 0.96), (0.08, 1.58, 0.34), shutter_mat)
                common.create_box(f"{name}_ShutR_{fl}_{bi}", (6.10, base_fy + 1.73, bz + 0.96), (0.08, 1.58, 0.34), shutter_mat)

            if is_balc:
                common.create_box(f"{name}_Balc_{fl}_{bi}", (5.72, base_fy + 0.12, bz), (0.98, 0.16, 2.35), trim_mat)
                common.create_box(f"{name}_RTop_{fl}_{bi}", (5.28, base_fy + 1.05, bz), (0.06, 0.06, 2.32), metal_mat)
                common.create_box(f"{name}_RMid_{fl}_{bi}", (5.28, base_fy + 0.62, bz), (0.04, 0.04, 2.32), metal_mat)
                for rz in (-1.12, -0.56, 0.0, 0.56, 1.12):
                    common.create_box(f"{name}_RPost_{fl}_{bi}_{rz:.2f}", (5.28, base_fy + 0.60, bz + rz), (0.04, 0.92, 0.04), metal_mat)
                common.create_box(f"{name}_RSideL_{fl}_{bi}", (5.72, base_fy + 1.05, bz - 1.14), (0.92, 0.06, 0.06), metal_mat)
                common.create_box(f"{name}_RSideR_{fl}_{bi}", (5.72, base_fy + 1.05, bz + 1.14), (0.92, 0.06, 0.06), metal_mat)

            if (bi + fl) % 2 == 1:
                ac_z = bz + bay_span * 0.36
                ac_y = base_fy + 0.92
                common.create_box(f"{name}_AC_{fl}_{bi}", (5.95, ac_y, ac_z), (0.44, 0.58, 0.80), ac_mat)
                common.create_box(f"{name}_ACFan_{fl}_{bi}", (5.72, ac_y, ac_z - 0.12), (0.04, 0.38, 0.38), metal_mat)


def build_scene(light_name: str):
    is_post_rain = light_name == "post_rain"
    common.setup_standard_light(light_name)

    # Materials matched in linear sRGB to sharedScene.ts
    road_mat = add_wet_shelter_nodes(
        bpy.data.materials.new("Mat_RoadAsphalt"),
        (0.088, 0.094, 0.102),
        dry_roughness=0.90,
        is_post_rain=is_post_rain,
        porous_darken=0.60,
        wet_roughness=0.13,
        puddle_capable=True,
        add_road_markings=True,
    )
    sidewalk_mat = add_wet_shelter_nodes(
        bpy.data.materials.new("Mat_SidewalkArcadePaver"),
        (0.42, 0.39, 0.34),
        dry_roughness=0.88,
        is_post_rain=is_post_rain,
        porous_darken=0.64,
        wet_roughness=0.15,
        puddle_capable=True,
        add_paver_grid=True,
    )
    curb_mat = add_wet_shelter_nodes(
        bpy.data.materials.new("Mat_CurbGranite"),
        (0.36, 0.35, 0.33),
        dry_roughness=0.85,
        is_post_rain=is_post_rain,
        porous_darken=0.66,
        wet_roughness=0.16,
    )
    plaster_cream = add_wet_shelter_nodes(
        bpy.data.materials.new("Mat_QilouPlasterCream"),
        (0.65, 0.58, 0.46),
        dry_roughness=0.88,
        is_post_rain=is_post_rain,
        porous_darken=0.75,
        wet_roughness=0.28,
    )
    plaster_ochre = add_wet_shelter_nodes(
        bpy.data.materials.new("Mat_QilouPlasterOchre"),
        (0.54, 0.38, 0.24),
        dry_roughness=0.88,
        is_post_rain=is_post_rain,
        porous_darken=0.75,
        wet_roughness=0.28,
    )
    trim_mat = common.make_principled_material("Mat_TrimStone", (0.64, 0.60, 0.53), 0.82, 0.0)
    ceiling_mat = common.make_principled_material("Mat_ArcadeCeiling", (0.42, 0.40, 0.36), 0.90, 0.0)
    shutter_mat = common.make_principled_material("Mat_ShutterWood", (0.14, 0.08, 0.05), 0.74, 0.0)
    glass_mat = common.make_principled_material("Mat_WindowGlass", (0.03, 0.05, 0.07), 0.08, 0.15)
    shop_mat = make_emissive_shop_material()
    metal_mat = common.make_principled_material("Mat_DarkMetal", (0.07, 0.08, 0.09), 0.42, 0.72)
    ac_mat = common.make_principled_material("Mat_ACUnit", (0.58, 0.57, 0.54), 0.52, 0.25)
    sign_red = common.make_principled_material("Mat_SignRed", (0.42, 0.08, 0.06), 0.48, 0.05)
    sign_teal = common.make_principled_material("Mat_SignTeal", (0.06, 0.24, 0.26), 0.48, 0.05)
    tactile_mat = add_wet_shelter_nodes(
        bpy.data.materials.new("Mat_Tactile"),
        (0.52, 0.40, 0.10),
        dry_roughness=0.84,
        is_post_rain=is_post_rain,
        porous_darken=0.72,
        wet_roughness=0.18,
        puddle_capable=True,
    )
    stripe_mat = add_wet_shelter_nodes(
        bpy.data.materials.new("Mat_Crosswalk"),
        (0.68, 0.67, 0.64),
        dry_roughness=0.84,
        is_post_rain=is_post_rain,
        porous_darken=0.70,
        wet_roughness=0.14,
        puddle_capable=True,
    )
    sand_mat = add_wet_shelter_nodes(
        bpy.data.materials.new("Mat_BeachSand"),
        (0.64, 0.50, 0.30),
        dry_roughness=0.94,
        is_post_rain=is_post_rain,
        porous_darken=0.65,
        wet_roughness=0.28,
    )
    grass_mat = common.make_principled_material("Mat_Grass", (0.11, 0.19, 0.07), 0.92, 0.0)
    palm_trunk = common.make_principled_material("Mat_PalmTrunk", (0.24, 0.19, 0.15), 0.90, 0.0)
    palm_frond = common.make_principled_material("Mat_PalmFrond", (0.10, 0.24, 0.06), 0.52, 0.0)
    coco_mat = common.make_principled_material("Mat_Coconut", (0.17, 0.21, 0.06), 0.65, 0.0)
    ctx_mat = common.make_principled_material("Mat_ContextBlocks", (0.50, 0.48, 0.44), 0.88, 0.0)
    water_mat = make_water_material()

    # 1. Road, crosswalk, curbs, sidewalks & arcade floor
    common.create_box("CoastalRoad", (0.0, -0.05, 0.0), (8.4, 0.10, 240.0), road_mat)
    for i in range(6):
        sx = -3.1 + i * 1.24
        common.create_box(f"Crosswalk_{i}", (sx, 0.004, 1.6), (0.55, 0.008, 2.8), stripe_mat)

    common.create_box("EastSidewalk_ArcadeFloor", (7.0, 0.07, 0.0), (5.6, 0.14, 240.0), sidewalk_mat)
    common.create_box("EastCurb", (4.28, 0.075, 0.0), (0.22, 0.15, 240.0), curb_mat)
    common.create_box("TactilePaving", (5.25, 0.144, 0.0), (0.34, 0.008, 48.0), tactile_mat)
    common.create_box("WestPromenade", (-5.7, 0.06, 0.0), (3.0, 0.12, 240.0), sidewalk_mat)
    common.create_box("WestCurb", (-4.28, 0.065, 0.0), (0.22, 0.13, 240.0), curb_mat)
    common.create_box("WestVerge", (-8.85, 0.04, 0.0), (3.3, 0.08, 240.0), grass_mat)
    common.create_box("EastUrbanGround", (94.9, 0.06, 0.0), (170.2, 0.12, 260.0), sidewalk_mat)

    # 2. Beach slope & South China Sea
    build_beach_slope(sand_mat)
    common.create_box("SouthChinaSea", (-311.5, -0.24, 0.0), (580.0, 0.04, 700.0), water_mat)

    # 3. Two Qilou buildings
    build_qilou_building("Qilou_South_4F", -0.8, 14.8, 4, plaster_cream, sign_red, trim_mat, ceiling_mat, shutter_mat, glass_mat, shop_mat, metal_mat, ac_mat, 5, False)
    build_qilou_building("Qilou_North_3F", -16.2, -1.6, 3, plaster_ochre, sign_teal, trim_mat, ceiling_mat, shutter_mat, glass_mat, shop_mat, metal_mat, ac_mat, 5, True)

    # 4. Distant urban context blocks
    ctx_specs = [
        (13.5, 9.0, 29.0, 12.0, 18.0, 20.0),
        (14.5, 11.5, 56.0, 13.0, 23.0, 24.0),
        (14.0, 7.5, -31.0, 12.0, 15.0, 22.0),
        (16.0, 13.0, -60.0, 14.0, 26.0, 26.0),
        (34.0, 14.0, 8.0, 16.0, 28.0, 22.0),
        (36.0, 10.5, -24.0, 16.0, 21.0, 24.0),
        (38.0, 16.5, 42.0, 18.0, 33.0, 28.0),
        (62.0, 19.0, -10.0, 20.0, 38.0, 32.0),
        (65.0, 15.0, 34.0, 20.0, 30.0, 28.0),
        (64.0, 22.0, -52.0, 20.0, 44.0, 30.0),
    ]
    for i, (cx, cy, cz, sx, sy, sz) in enumerate(ctx_specs):
        common.create_box(f"ContextBlock_{i}", (cx, cy, cz), (sx, sy, sz), ctx_mat)

    # 5. 8 Coconut palms
    build_coconut_palms(palm_trunk, palm_frond, coco_mat)

    # 6. 4 Standard calibration spheres at (1.2 + offset, 0.35, 6.5) + 1.75m human proxy at (4.8, 0.14, 5.2)
    cal_specs = [
        ("Sphere_Gray18", (0.18, 0.18, 0.18), 0.85, 0.0, 1.2 - 1.5 * 1.05),
        ("Sphere_White85", (0.85, 0.85, 0.85), 0.85, 0.0, 1.2 - 0.5 * 1.05),
        ("Sphere_Black04", (0.04, 0.04, 0.04), 0.85, 0.0, 1.2 + 0.5 * 1.05),
        ("Sphere_Chrome", (0.95, 0.95, 0.95), 0.02, 1.0, 1.2 + 1.5 * 1.05),
    ]
    for s_name, rgb, rough, metal, sx in cal_specs:
        s_mat = common.make_principled_material(f"Mat_{s_name}", rgb, rough, metal)
        common.create_uv_sphere(s_name, (sx, 0.35, 6.5), 0.35, s_mat)
    common.create_human_proxy(origin_three=(4.8, 0.14, 5.2))


def main():
    args = common.parse_cli_args(default_variant="E1")
    out_dir = Path(args.out_dir) if args.out_dir else (common.ART_LAB_ROOT / "out" / "round1" / "E" / "E1")
    out_dir.mkdir(parents=True, exist_ok=True)

    lights = ["noon", "dusk", "overcast", "post_rain"] if args.light == "all" else [s.strip() for s in args.light.split(",") if s.strip()]
    cam_ids = ["eye", "aerial"] if args.cam == "all" else [s.strip() for s in args.cam.split(",") if s.strip()]

    for light_name in lights:
        common.clear_scene()
        scene = common.setup_render_engine(width=1600, height=900, samples=args.samples)
        build_scene(light_name)
        cams = common.setup_cameras("E")

        for cam_id in cam_ids:
            if cam_id not in cams:
                raise KeyError(f"Unknown camera '{cam_id}' in E.json")
            scene.camera = cams[cam_id]
            out_path = out_dir / f"blender_{light_name}_{cam_id}.png"
            scene.render.filepath = str(out_path)
            bpy.ops.render.render(write_still=True)
            print(f"[exp_E1.py] Rendered {out_path}")


if __name__ == "__main__":
    main()
