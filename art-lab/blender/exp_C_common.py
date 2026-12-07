"""
Shared procedural coastal geometry, smooth Bezier coastline, analytical bathymetry (0->8m over 150m),
rocky headland, promenade, coastal road, coconut palms, and CC0 texture helpers for Experiment C.
Matches art-lab/realtime/src/experiments/C/shared.ts 1:1.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import common  # noqa: E402

TEX_ROOT = common.REPO_ROOT / "assets" / "textures"

# ============================================================================
# 1. Exact Smooth Bezier Coastline & Analytical Bathymetry (Three.js XZ coords)
# ============================================================================

P0_X = -20.0
P1_X = 10.0
P2_X = 12.0
P3_X = -12.0


def coast_x(z: float) -> float:
    if -160.0 <= z <= 160.0:
        t = (z + 160.0) / 320.0
        omt = 1.0 - t
        return (
            omt * omt * omt * P0_X
            + 3.0 * omt * omt * t * P1_X
            + 3.0 * omt * t * t * P2_X
            + t * t * t * P3_X
        )
    if z > 160.0:
        d = z - 160.0
        return P3_X - 0.225 * 140.0 * (1.0 - math.exp(-d / 140.0))
    d = -160.0 - z
    return P0_X - 0.28125 * 140.0 * (1.0 - math.exp(-d / 140.0))


def coast_slope(z: float) -> float:
    if -160.0 <= z <= 160.0:
        t = (z + 160.0) / 320.0
        omt = 1.0 - t
        dxdt = (
            3.0 * omt * omt * (P1_X - P0_X)
            + 6.0 * omt * t * (P2_X - P1_X)
            + 3.0 * t * t * (P3_X - P2_X)
        )
        return dxdt / 320.0
    if z > 160.0:
        return -0.225 * math.exp(-(z - 160.0) / 140.0)
    return 0.28125 * math.exp(-(-160.0 - z) / 140.0)


def smin(a: float, b: float, k: float) -> float:
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def sd_ellipse_approx(x: float, z: float, cx: float, cz: float, rx: float, rz: float) -> float:
    dx = (x - cx) / rx
    dz = (z - cz) / rz
    k0 = math.hypot(dx, dz)
    if k0 < 1e-6:
        return -min(rx, rz)
    k1 = math.hypot(dx / rx, dz / rz)
    return (k0 * (k0 - 1.0)) / max(1e-6, k1)


def sd_capsule_2d(px: float, pz: float, ax: float, az: float, bx: float, bz: float, r: float) -> float:
    pax = px - ax
    paz = pz - az
    bax = bx - ax
    baz = bz - az
    h = max(0.0, min(1.0, (pax * bax + paz * baz) / (bax * bax + baz * baz)))
    return math.hypot(pax - bax * h, paz - baz * h) - r


def headland_sdf(x: float, z: float) -> float:
    d_spine = sd_capsule_2d(x, z, -4.0, -70.0, -40.0, -64.0, 10.5)
    d_tip = sd_ellipse_approx(x, z, -44.0, -63.0, 11.0, 8.8)
    d_north = sd_ellipse_approx(x, z, -24.0, -79.0, 15.0, 10.5)
    d_south = sd_ellipse_approx(x, z, -19.0, -54.0, 9.5, 6.8)
    d_stack1 = math.hypot(x - (-56.0), z - (-71.0)) - 4.4
    d_stack2 = math.hypot(x - (-50.5), z - (-53.5)) - 3.1

    d = smin(d_spine, d_tip, 4.0)
    d = smin(d, d_north, 4.5)
    d = smin(d, d_south, 3.5)
    d = min(d, d_stack1)
    d = min(d, d_stack2)
    return d


def beach_signed_dist(x: float, z: float) -> float:
    cx = coast_x(z)
    sl = coast_slope(z)
    return (cx - x) / math.hypot(1.0, sl)


def coast_sdf(x: float, z: float) -> float:
    return smin(beach_signed_dist(x, z), headland_sdf(x, z), 4.2)


def water_depth_from_sdf(s: float) -> float:
    if s <= 0.0:
        return 0.0
    if s <= 150.0:
        return 0.045 * s + 0.000056 * s * s
    return 8.01 + 18.0 * (1.0 - math.exp(-0.0618 * (s - 150.0) / 18.0))


def terrain_height(x: float, z: float) -> float:
    sb = beach_signed_dist(x, z)
    sh = headland_sdf(x, z)
    sc = smin(sb, sh, 4.2)

    if sc > 0.0:
        depth = water_depth_from_sdf(sc)
        y = -depth
    else:
        u = max(0.0, -sb)
        if u <= 19.0:
            r = u / 19.0
            p = 0.85 * r + 1.3 * r * r - 1.15 * r * r * r
            y = 1.25 * p
            dry_mask = smoothstep(4.6, 8.5, u) * (1.0 - smoothstep(16.0, 19.0, u))
            y += dry_mask * 0.045 * math.sin(z * 0.24 + x * 0.45) * math.cos(z * 0.11 - x * 0.22)
        elif u <= 38.0:
            y = 1.25
        else:
            hill_rise = smoothstep(38.0, 210.0, u)
            ridge = (
                0.55
                + 0.3 * math.sin(z * 0.014 + 0.7)
                + 0.15 * math.cos(z * 0.031 - u * 0.018)
            )
            y = 1.25 + 16.0 * hill_rise * ridge

    if sh < 2.0:
        rock_foot = smoothstep(2.0, -6.5, sh)
        rock_noise = 0.35 * math.sin(x * 0.31 + z * 0.27) + 0.22 * math.cos(x * 0.57 - z * 0.43)
        rock_y = rock_foot * (3.6 + 1.2 * smoothstep(-4.0, -11.0, sh)) + rock_foot * rock_noise
        y = max(y, rock_y - 0.18)
    return y


def build_adaptive_axis(points):
    vals = []
    for i in range(len(points) - 1):
        a, step_a = points[i]
        b, _ = points[i + 1]
        n = max(1, round(abs(b - a) / step_a))
        for k in range(n):
            vals.append(a + (b - a) * k / n)
    vals.append(points[-1][0])
    return vals


# ============================================================================
# 2. Texture Loader Helper (CC0 V1 textures)
# ============================================================================

def load_image(rel_path: str, colorspace: str = "sRGB"):
    full = TEX_ROOT / rel_path
    img = bpy.data.images.load(str(full), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def add_img_tex(nt, rel_path: str, colorspace: str = "sRGB", loc=(0, 0)):
    node = nt.nodes.new("ShaderNodeTexImage")
    node.image = load_image(rel_path, colorspace)
    node.location = loc
    return node


# ============================================================================
# 3. Coastal Terrain Mesh & Cycles Material (Dry Sand + 4.2m Wet Swash Band
#    + Underwater Seabed + Optional Projected Caustics for C2)
# ============================================================================

def create_coastal_terrain(caustics_strength: float = 0.0, stylized: bool = False):
    xs = build_adaptive_axis([
        (-4500.0, 750.0),
        (-1600.0, 260.0),
        (-600.0, 35.0),
        (-160.0, 5.0),
        (-70.0, 1.8),
        (-25.0, 0.8),
        (22.0, 0.7),
        (45.0, 2.5),
        (130.0, 10.0),
        (650.0, 55.0),
        (3200.0, 600.0),
    ])
    zs = build_adaptive_axis([
        (-4500.0, 750.0),
        (-1600.0, 260.0),
        (-420.0, 22.0),
        (-180.0, 2.6),
        (180.0, 2.6),
        (420.0, 22.0),
        (1600.0, 260.0),
        (4500.0, 750.0),
    ])

    nx, nz = len(xs), len(zs)
    verts = []
    u_lands = []
    depths = []
    sdfs = []
    rock_proxs = []

    for iz, wz in enumerate(zs):
        for ix, wx in enumerate(xs):
            wy = terrain_height(wx, wz)
            sb = beach_signed_dist(wx, wz)
            sh = headland_sdf(wx, wz)
            sc = smin(sb, sh, 4.2)
            depth = water_depth_from_sdf(sc)
            # Three.js (wx, wy, wz) -> Blender (wx, -wz, wy)
            verts.append((wx, -wz, wy))
            u_lands.append(max(0.0, -sb))
            depths.append(depth)
            sdfs.append(sc)
            rock_proxs.append(1.0 - smoothstep(-1.0, 14.0, sh))

    faces = []
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            a = iz * nx + ix
            b = a + 1
            c = a + nx
            d = c + 1
            # Blender (+X right, +Y north = -three_z): iz increases -> bl_y decreases (-Y),
            # so (c - a) x (b - a) = (0,-1,0) x (1,0,0) = (0,0,+1) UPWARD normal!
            faces.append((a, c, d, b))

    mesh = bpy.data.meshes.new("CoastalTerrainMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    for attr_name, values in [
        ("u_land", u_lands),
        ("water_depth", depths),
        ("coast_sdf", sdfs),
        ("rock_prox", rock_proxs),
    ]:
        attr = mesh.attributes.new(name=attr_name, type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", values)

    obj = bpy.data.objects.new("CoastalTerrain", mesh)
    bpy.context.scene.collection.objects.link(obj)

    mat = build_terrain_material(caustics_strength=caustics_strength, stylized=stylized)
    obj.data.materials.append(mat)
    return obj


def build_terrain_material(caustics_strength: float = 0.0, stylized: bool = False):
    mat = bpy.data.materials.new("Mat_CoastalTerrain")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # World coordinates for seamless world-space texture projection
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Multi-scale Sand Albedo & Normal
    map_fine = nt.nodes.new("ShaderNodeMapping")
    map_fine.inputs["Scale"].default_value = (0.26, 0.26, 0.26)
    nt.links.new(geom.outputs["Position"], map_fine.inputs["Vector"])

    map_macro = nt.nodes.new("ShaderNodeMapping")
    map_macro.inputs["Scale"].default_value = (0.045, 0.045, 0.045)
    nt.links.new(geom.outputs["Position"], map_macro.inputs["Vector"])

    sand_fine = add_img_tex(nt, "coastal_sand/albedo.jpg", "sRGB")
    sand_macro = add_img_tex(nt, "coastal_sand/albedo.jpg", "sRGB")
    sand_norm_tex = add_img_tex(nt, "coastal_sand/normal.jpg", "Non-Color")
    grass_tex = add_img_tex(nt, "tropical_grass/albedo.jpg", "sRGB")

    nt.links.new(map_fine.outputs["Vector"], sand_fine.inputs["Vector"])
    nt.links.new(map_macro.outputs["Vector"], sand_macro.inputs["Vector"])
    nt.links.new(map_fine.outputs["Vector"], sand_norm_tex.inputs["Vector"])

    map_grass = nt.nodes.new("ShaderNodeMapping")
    map_grass.inputs["Scale"].default_value = (0.07, 0.07, 0.07)
    nt.links.new(geom.outputs["Position"], map_grass.inputs["Vector"])
    nt.links.new(map_grass.outputs["Vector"], grass_tex.inputs["Vector"])

    mix_sand = nt.nodes.new("ShaderNodeMix")
    mix_sand.data_type = "RGBA"
    mix_sand.inputs[0].default_value = 0.38
    nt.links.new(sand_fine.outputs["Color"], mix_sand.inputs[6])
    nt.links.new(sand_macro.outputs["Color"], mix_sand.inputs[7])

    # Warm Sanya cream-gold coral sand tint
    tint_dry = nt.nodes.new("ShaderNodeMix")
    tint_dry.data_type = "RGBA"
    tint_dry.blend_type = "MULTIPLY"
    tint_dry.inputs[0].default_value = 1.0
    nt.links.new(mix_sand.outputs[2], tint_dry.inputs[6])
    tint_dry.inputs[7].default_value = (1.15, 1.06, 0.92, 1.0) if not stylized else (1.08, 0.98, 0.80, 1.0)

    # Wet sand color (darkened ~0.44x)
    tint_wet = nt.nodes.new("ShaderNodeMix")
    tint_wet.data_type = "RGBA"
    tint_wet.blend_type = "MULTIPLY"
    tint_wet.inputs[0].default_value = 1.0
    nt.links.new(tint_dry.outputs[2], tint_wet.inputs[6])
    tint_wet.inputs[7].default_value = (0.44, 0.41, 0.37, 1.0)

    # Read u_land attribute + organic noise scallop -> exact ~4.2m wet sand swash band!
    attr_uland = nt.nodes.new("ShaderNodeAttribute")
    attr_uland.attribute_name = "u_land"

    noise_swash = nt.nodes.new("ShaderNodeTexNoise")
    noise_swash.inputs["Scale"].default_value = 0.09
    noise_swash.inputs["Detail"].default_value = 3.0
    nt.links.new(geom.outputs["Position"], noise_swash.inputs["Vector"])

    # Scalloped u_land: u_land + (noise - 0.5) * 1.4
    sub_half = nt.nodes.new("ShaderNodeMath")
    sub_half.operation = "SUBTRACT"
    sub_half.inputs[1].default_value = 0.5
    nt.links.new(noise_swash.outputs["Fac"], sub_half.inputs[0])

    mul_scallop = nt.nodes.new("ShaderNodeMath")
    mul_scallop.operation = "MULTIPLY"
    mul_scallop.inputs[1].default_value = 1.4
    nt.links.new(sub_half.outputs["Value"], mul_scallop.inputs[0])

    add_u = nt.nodes.new("ShaderNodeMath")
    add_u.operation = "ADD"
    nt.links.new(attr_uland.outputs["Fac"], add_u.inputs[0])
    nt.links.new(mul_scallop.outputs["Value"], add_u.inputs[1])

    # Wetness mask: 1.0 for u < 3.4m, smooth transition to 0.0 by u = 4.9m (width ~4.2m!)
    wet_map = nt.nodes.new("ShaderNodeMapRange")
    wet_map.interpolation_type = "SMOOTHSTEP"
    wet_map.inputs["From Min"].default_value = 3.4
    wet_map.inputs["From Max"].default_value = 4.9
    wet_map.inputs["To Min"].default_value = 1.0
    wet_map.inputs["To Max"].default_value = 0.0
    nt.links.new(add_u.outputs["Value"], wet_map.inputs["Value"])

    # Mix dry sand & wet sand
    mix_wet = nt.nodes.new("ShaderNodeMix")
    mix_wet.data_type = "RGBA"
    nt.links.new(wet_map.outputs["Result"], mix_wet.inputs[0])
    nt.links.new(tint_dry.outputs[2], mix_wet.inputs[6])
    nt.links.new(tint_wet.outputs[2], mix_wet.inputs[7])

    # Underwater seabed brightening so shallow sand gleams clearly under volume water!
    attr_depth = nt.nodes.new("ShaderNodeAttribute")
    attr_depth.attribute_name = "water_depth"

    underwater_map = nt.nodes.new("ShaderNodeMapRange")
    underwater_map.interpolation_type = "SMOOTHSTEP"
    underwater_map.inputs["From Min"].default_value = 0.02
    underwater_map.inputs["From Max"].default_value = 0.25
    underwater_map.inputs["To Min"].default_value = 0.0
    underwater_map.inputs["To Max"].default_value = 1.0
    nt.links.new(attr_depth.outputs["Fac"], underwater_map.inputs["Value"])

    seabed_col = nt.nodes.new("ShaderNodeMix")
    seabed_col.data_type = "RGBA"
    seabed_col.blend_type = "MULTIPLY"
    seabed_col.inputs[0].default_value = 1.0
    nt.links.new(tint_dry.outputs[2], seabed_col.inputs[6])
    seabed_col.inputs[7].default_value = (0.95, 0.96, 0.88, 1.0)

    mix_seabed = nt.nodes.new("ShaderNodeMix")
    mix_seabed.data_type = "RGBA"
    nt.links.new(underwater_map.outputs["Result"], mix_seabed.inputs[0])
    nt.links.new(mix_wet.outputs[2], mix_seabed.inputs[6])
    nt.links.new(seabed_col.outputs[2], mix_seabed.inputs[7])

    # Backshore grass blend past coastal road (u_land > 35m) — macro foliage anti-tiling!
    grass_map = nt.nodes.new("ShaderNodeMapRange")
    grass_map.interpolation_type = "SMOOTHSTEP"
    grass_map.inputs["From Min"].default_value = 35.0
    grass_map.inputs["From Max"].default_value = 41.0
    grass_map.inputs["To Min"].default_value = 0.0
    grass_map.inputs["To Max"].default_value = 1.0
    nt.links.new(attr_uland.outputs["Fac"], grass_map.inputs["Value"])

    grass_macro = nt.nodes.new("ShaderNodeTexNoise")
    grass_macro.inputs["Scale"].default_value = 0.022
    grass_macro.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], grass_macro.inputs["Vector"])

    grass_var = nt.nodes.new("ShaderNodeMix")
    grass_var.data_type = "RGBA"
    grass_var.inputs[6].default_value = (0.28, 0.48, 0.19, 1.0)
    grass_var.inputs[7].default_value = (0.50, 0.64, 0.28, 1.0)
    nt.links.new(grass_macro.outputs["Fac"], grass_var.inputs[0])

    grass_tint = nt.nodes.new("ShaderNodeMix")
    grass_tint.data_type = "RGBA"
    grass_tint.blend_type = "MULTIPLY"
    grass_tint.inputs[0].default_value = 0.85
    nt.links.new(grass_tex.outputs["Color"], grass_tint.inputs[6])
    nt.links.new(grass_var.outputs[2], grass_tint.inputs[7])

    mix_all_col = nt.nodes.new("ShaderNodeMix")
    mix_all_col.data_type = "RGBA"
    nt.links.new(grass_map.outputs["Result"], mix_all_col.inputs[0])
    nt.links.new(mix_seabed.outputs[2], mix_all_col.inputs[6])
    nt.links.new(grass_tint.outputs[2], mix_all_col.inputs[7])

    nt.links.new(mix_all_col.outputs[2], bsdf.inputs["Base Color"])

    # Glossy wet sand roughness (0.075 in wet swash zone -> 0.88 on dry sand!)
    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.0
    rough_map.inputs["From Max"].default_value = 1.0
    rough_map.inputs["To Min"].default_value = 0.88
    rough_map.inputs["To Max"].default_value = 0.075
    nt.links.new(wet_map.outputs["Result"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Subtle bump on dry sand, smooth mirror film on wet sand
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(sand_norm_tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Projected Seabed Caustics (active in C2!)
    if caustics_strength > 0.01:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 0.55
        nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])

        caust_ramp = nt.nodes.new("ShaderNodeValToRGB")
        caust_ramp.color_ramp.elements[0].position = 0.0
        caust_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
        caust_ramp.color_ramp.elements[1].position = 0.16
        caust_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(vor.outputs["Distance"], caust_ramp.inputs["Fac"])

        # Depth window for caustics (0.08m .. 5.5m)
        d_in = nt.nodes.new("ShaderNodeMapRange")
        d_in.interpolation_type = "SMOOTHSTEP"
        d_in.inputs["From Min"].default_value = 0.04
        d_in.inputs["From Max"].default_value = 0.25
        nt.links.new(attr_depth.outputs["Fac"], d_in.inputs["Value"])

        d_out = nt.nodes.new("ShaderNodeMapRange")
        d_out.interpolation_type = "SMOOTHSTEP"
        d_out.inputs["From Min"].default_value = 2.0
        d_out.inputs["From Max"].default_value = 6.2
        d_out.inputs["To Min"].default_value = 1.0
        d_out.inputs["To Max"].default_value = 0.0
        nt.links.new(attr_depth.outputs["Fac"], d_out.inputs["Value"])

        mul_d = nt.nodes.new("ShaderNodeMath")
        mul_d.operation = "MULTIPLY"
        nt.links.new(d_in.outputs["Result"], mul_d.inputs[0])
        nt.links.new(d_out.outputs["Result"], mul_d.inputs[1])

        mul_c = nt.nodes.new("ShaderNodeMath")
        mul_c.operation = "MULTIPLY"
        nt.links.new(caust_ramp.outputs["Color"], mul_c.inputs[0])
        nt.links.new(mul_d.outputs["Value"], mul_c.inputs[1])

        mul_str = nt.nodes.new("ShaderNodeMath")
        mul_str.operation = "MULTIPLY"
        mul_str.inputs[1].default_value = caustics_strength * 2.2
        nt.links.new(mul_c.outputs["Value"], mul_str.inputs[0])

        bsdf.inputs["Emission Color"].default_value = (0.68, 0.98, 0.92, 1.0)
        nt.links.new(mul_str.outputs["Value"], bsdf.inputs["Emission Strength"])

    return mat


# ============================================================================
# 4. Rocky Headland, Coastal Promenade, Road & Coconut Palms
# ============================================================================

def build_rock_material(stylized: bool = False):
    mat = bpy.data.materials.new("Mat_CoastalRock")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    map_r = nt.nodes.new("ShaderNodeMapping")
    map_r.inputs["Scale"].default_value = (0.14, 0.14, 0.14)
    nt.links.new(geom.outputs["Position"], map_r.inputs["Vector"])

    rock_alb = add_img_tex(nt, "coastal_rock/albedo.jpg", "sRGB")
    rock_rough = add_img_tex(nt, "coastal_rock/roughness.jpg", "Non-Color")
    nt.links.new(map_r.outputs["Vector"], rock_alb.inputs["Vector"])
    nt.links.new(map_r.outputs["Vector"], rock_rough.inputs["Vector"])

    # Tidal wetness darkening below Z = 1.35m
    wet_z = nt.nodes.new("ShaderNodeMapRange")
    wet_z.interpolation_type = "SMOOTHSTEP"
    wet_z.inputs["From Min"].default_value = 0.25
    wet_z.inputs["From Max"].default_value = 1.35
    wet_z.inputs["To Min"].default_value = 1.0
    wet_z.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], wet_z.inputs["Value"])

    dry_col = nt.nodes.new("ShaderNodeMix")
    dry_col.data_type = "RGBA"
    dry_col.blend_type = "MULTIPLY"
    dry_col.inputs[0].default_value = 1.0
    nt.links.new(rock_alb.outputs["Color"], dry_col.inputs[6])
    dry_col.inputs[7].default_value = (0.52, 0.49, 0.45, 1.0) if not stylized else (0.58, 0.54, 0.48, 1.0)

    wet_col = nt.nodes.new("ShaderNodeMix")
    wet_col.data_type = "RGBA"
    wet_col.blend_type = "MULTIPLY"
    wet_col.inputs[0].default_value = 1.0
    nt.links.new(dry_col.outputs[2], wet_col.inputs[6])
    wet_col.inputs[7].default_value = (0.36, 0.38, 0.34, 1.0)

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    nt.links.new(wet_z.outputs["Result"], mix_col.inputs[0])
    nt.links.new(dry_col.outputs[2], mix_col.inputs[6])
    nt.links.new(wet_col.outputs[2], mix_col.inputs[7])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mix_r = nt.nodes.new("ShaderNodeMix")
    mix_r.data_type = "FLOAT"
    nt.links.new(wet_z.outputs["Result"], mix_r.inputs[0])
    nt.links.new(rock_rough.outputs["Color"], mix_r.inputs[2])
    mix_r.inputs[3].default_value = 0.14
    nt.links.new(mix_r.outputs[0], bsdf.inputs["Roughness"])

    return mat


def create_sculpted_boulder(name, three_pos, rx, ry, rz, rot_y, seed, mat, subdiv=3):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    rng = random.Random(seed)
    ph1, ph2, ph3 = rng.random() * 6.28, rng.random() * 6.28, rng.random() * 6.28
    for v in bm.verts:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        # Match Three.js (x, y_up, z) -> Blender (x, -z, y)
        n1 = math.sin(vx * 3.1 + ph1) * math.cos(vz * 2.8 + ph2)
        n2 = math.sin(vy * 5.2 + vx * 2.3 + ph3) * 0.45
        strata = math.sin(vy * 9.0 + ph1) * 0.08
        sc = 1.0 + 0.19 * n1 + 0.11 * n2 + strata
        tx = vx * rx * sc
        ty = vy * ry * sc
        tz = vz * rz * sc
        if ty < -ry * 0.45:
            ty = -ry * 0.45 + (ty + ry * 0.45) * 0.35
        v.co = Vector((tx, -tz, ty))

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = common.three_to_blender(three_pos)
    obj.rotation_euler = Euler((0.0, 0.0, rot_y), "XYZ")
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_rocky_headland(stylized: bool = False):
    rock_mat = build_rock_material(stylized=stylized)
    specs = [
        (-16.0, 2.2, -72.0, 12.5, 4.8, 10.0, 0.3),
        (-26.0, 2.8, -68.0, 11.0, 5.6, 9.2, -0.4),
        (-35.0, 2.4, -65.0, 9.8, 4.9, 8.2, 0.7),
        (-44.0, 1.8, -63.0, 9.2, 4.2, 7.6, -0.25),
        (-49.5, 0.8, -61.5, 5.8, 2.5, 5.0, 0.9),
        (-22.0, 2.1, -80.0, 11.5, 4.4, 8.8, 0.55),
        (-33.0, 1.4, -81.0, 8.5, 3.2, 7.2, -0.7),
        (-10.0, 1.6, -79.0, 9.0, 3.3, 8.0, 0.15),
        (-18.0, 1.2, -55.0, 7.8, 2.6, 6.0, -0.5),
        (-27.0, 0.9, -56.0, 6.2, 2.2, 5.2, 0.8),
        (-11.5, 0.8, -58.0, 5.5, 1.8, 4.8, 0.2),
        (-56.0, 1.2, -71.0, 4.4, 3.4, 3.8, 0.4),
        (-50.5, 0.6, -53.5, 3.1, 2.1, 2.8, -0.6),
        (-38.5, 0.4, -55.0, 3.4, 1.5, 2.8, 1.1),
        (-44.0, 0.4, -74.5, 4.2, 1.7, 3.6, -0.9),
        (-22.0, 0.5, -49.0, 2.9, 1.2, 2.4, 0.6),
    ]
    for idx, (x, y, z, rx, ry, rz, rot_y) in enumerate(specs):
        create_sculpted_boulder(f"HeadlandBoulder_{idx}", (x, y, z), rx, ry, rz, rot_y, 100 + idx * 37, rock_mat, 3)

    cap_mat = common.make_principled_material("Mat_HeadlandScrub", (0.14, 0.24, 0.08), roughness=0.92)
    cap_specs = [
        (-17.0, 5.6, -73.0, 8.0, 1.4, 6.5),
        (-26.5, 6.8, -68.5, 7.0, 1.5, 5.8),
        (-23.0, 5.2, -80.0, 7.5, 1.2, 5.5),
    ]
    for idx, (x, y, z, rx, ry, rz) in enumerate(cap_specs):
        create_sculpted_boulder(f"HeadlandCap_{idx}", (x, y, z), rx, ry, rz, 0.0, 500 + idx * 29, cap_mat, 2)


def create_curved_ribbon(name, z_min, z_max, segments, off_in, off_out, y_top, mat, thickness=0.0):
    verts = []
    faces = []
    row_v = 4 if thickness > 0 else 2
    for i in range(segments + 1):
        f = i / segments
        z = z_min + (z_max - z_min) * f
        cx = coast_x(z)
        sl = coast_slope(z)
        inv_l = 1.0 / math.hypot(1.0, sl)
        nx, nz = inv_l, -sl * inv_l
        x0, z0 = cx + nx * off_in, z + nz * off_in
        x1, z1 = cx + nx * off_out, z + nz * off_out
        if thickness > 0:
            verts.append(common.three_to_blender((x0, y_top - thickness, z0)))
            verts.append(common.three_to_blender((x0, y_top, z0)))
            verts.append(common.three_to_blender((x1, y_top, z1)))
            verts.append(common.three_to_blender((x1, y_top - thickness, z1)))
        else:
            verts.append(common.three_to_blender((x0, y_top, z0)))
            verts.append(common.three_to_blender((x1, y_top, z1)))

        if i < segments:
            b0 = i * row_v
            b1 = (i + 1) * row_v
            for k in range(row_v - 1):
                faces.append((b0 + k, b0 + k + 1, b1 + k + 1, b1 + k))

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_textured_mat(name, rel_albedo, tint=(1, 1, 1), roughness=0.85, scale=0.25):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])
    tex = add_img_tex(nt, rel_albedo, "sRGB")
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    nt.links.new(tex.outputs["Color"], mul.inputs[6])
    mul.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(mul.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def create_palm_template_meshes():
    # Curved palm trunk mesh (Blender local Z up)
    bm_t = bmesh.new()
    segs_y, rad_segs = 12, 8
    rings = []
    for iy in range(segs_y + 1):
        t = iy / segs_y
        h = t * 9.5
        lean_x = -math.sin(t * math.pi * 0.55) * 1.45
        radius = 0.26 * (1.0 - 0.48 * t) + 0.04 * math.exp(-t * 8.0)
        ring = []
        for ix in range(rad_segs):
            ang = (ix / rad_segs) * math.pi * 2.0
            ring.append(bm_t.verts.new((lean_x + math.cos(ang) * radius, -math.sin(ang) * radius, h)))
        rings.append(ring)
    for iy in range(segs_y):
        for ix in range(rad_segs):
            nx = (ix + 1) % rad_segs
            bm_t.faces.new((rings[iy][ix], rings[iy][nx], rings[iy + 1][nx], rings[iy + 1][ix]))
    trunk_mesh = bpy.data.meshes.new("PalmTrunkMesh")
    bm_t.to_mesh(trunk_mesh)
    bm_t.free()
    for p in trunk_mesh.polygons:
        p.use_smooth = True
    trunk_mat = build_textured_mat("Mat_PalmBark", "palm_bark/albedo.jpg", (0.72, 0.58, 0.46), 0.90, 0.5)
    trunk_mesh.materials.append(trunk_mat)

    # 14 arching pinnate fronds crown mesh
    bm_c = bmesh.new()
    base_x = -math.sin(math.pi * 0.55) * 1.45
    base_z = 9.4
    for f in range(14):
        tier = 0 if f < 8 else 1
        az = (f / (8 if tier == 0 else 6)) * math.pi * 2.0 + (0.42 if tier == 1 else 0.0)
        length = 3.9 if tier == 0 else 3.1
        pitch_up = 0.32 if tier == 0 else 0.72
        droop = 2.15 if tier == 0 else 1.15
        dx, dy = math.cos(az), -math.sin(az)
        sx, sy = -dy, dx
        rows = []
        segs = 7
        for s in range(segs + 1):
            t = s / segs
            dist = t * length
            z_off = dist * pitch_up - t * t * droop
            w = math.sin((t ** 0.75) * math.pi) * 0.72
            cx, cy, cz = base_x + dx * dist, dy * dist, base_z + z_off
            v0 = bm_c.verts.new((cx - sx * w, cy - sy * w, cz - w * 0.26))
            v1 = bm_c.verts.new((cx, cy, cz + 0.05))
            v2 = bm_c.verts.new((cx + sx * w, cy + sy * w, cz - w * 0.26))
            rows.append((v0, v1, v2))
        for s in range(segs):
            r0, r1 = rows[s], rows[s + 1]
            bm_c.faces.new((r0[0], r0[1], r1[1], r1[0]))
            bm_c.faces.new((r0[1], r0[2], r1[2], r1[1]))

    crown_mesh = bpy.data.meshes.new("PalmCrownMesh")
    bm_c.to_mesh(crown_mesh)
    bm_c.free()
    for p in crown_mesh.polygons:
        p.use_smooth = True
    crown_mat = common.make_principled_material("Mat_PalmFrond", (0.08, 0.22, 0.045), roughness=0.68)
    crown_mesh.materials.append(crown_mat)
    return trunk_mesh, crown_mesh


def build_coastal_promenade_and_road():
    prom_mat = build_textured_mat("Mat_Promenade", "weathered_concrete/albedo.jpg", (0.78, 0.72, 0.62), 0.85, 0.35)
    road_mat = build_textured_mat("Mat_CoastalRoad", "asphalt_road/albedo.jpg", (0.34, 0.36, 0.39), 0.86, 0.30)
    line_w = common.make_principled_material("Mat_LineWhite", (0.78, 0.75, 0.68), 0.82)
    line_y = common.make_principled_material("Mat_LineYellow", (0.68, 0.45, 0.10), 0.82)

    create_curved_ribbon("Promenade", -480, 480, 210, 18.6, 24.0, 1.32, prom_mat, thickness=0.45)
    create_curved_ribbon("CoastalRoad", -520, 520, 220, 26.2, 35.2, 1.27, road_mat, thickness=0.0)
    create_curved_ribbon("RoadLineL", -510, 510, 200, 26.55, 26.72, 1.285, line_w, thickness=0.0)
    create_curved_ribbon("RoadLineR", -510, 510, 200, 34.68, 34.85, 1.285, line_w, thickness=0.0)
    create_curved_ribbon("RoadLineC", -510, 510, 200, 30.62, 30.78, 1.285, line_y, thickness=0.0)

    # Granite bollards (instanced mesh data)
    bm_b = bmesh.new()
    bmesh.ops.create_cube(bm_b, size=1.0, matrix=Matrix.Diagonal((0.28, 0.28, 0.72, 1.0)))
    bollard_mesh = bpy.data.meshes.new("BollardMesh")
    bm_b.to_mesh(bollard_mesh)
    bm_b.free()
    bollard_mat = common.make_principled_material("Mat_Bollard", (0.56, 0.53, 0.47), 0.78)
    bollard_mesh.materials.append(bollard_mat)

    col = bpy.context.scene.collection
    n_bol = 160
    for i in range(n_bol):
        z = -440.0 + 880.0 * i / (n_bol - 1)
        cx = coast_x(z)
        sl = coast_slope(z)
        inv_l = 1.0 / math.hypot(1.0, sl)
        x = cx + inv_l * 19.0
        zb = z - sl * inv_l * 19.0
        ob = bpy.data.objects.new(f"Bollard_{i}", bollard_mesh)
        ob.location = common.three_to_blender((x, 1.68, zb))
        ob.rotation_euler = Euler((0.0, 0.0, math.atan2(sl, 1.0)), "XYZ")
        col.objects.link(ob)

    # Instanced Coconut Palm Grove
    trunk_mesh, crown_mesh = create_palm_template_meshes()
    rng = random.Random(2026)

    def place_palm(idx, x, y, z, scale, rot_z, tilt):
        loc = common.three_to_blender((x, y, z))
        rot = Euler((tilt, tilt * 0.5, rot_z), "XYZ")
        sc = (scale, scale, scale)
        t_obj = bpy.data.objects.new(f"PalmTrunk_{idx}", trunk_mesh)
        t_obj.location, t_obj.rotation_euler, t_obj.scale = loc, rot, sc
        col.objects.link(t_obj)
        c_obj = bpy.data.objects.new(f"PalmCrown_{idx}", crown_mesh)
        c_obj.location, c_obj.rotation_euler, c_obj.scale = loc, rot, sc
        col.objects.link(c_obj)

    p_idx = 0
    z = -420.0
    while z <= 420.0:
        zp = z + (rng.random() - 0.5) * 4.5
        cx = coast_x(zp)
        sl = coast_slope(zp)
        inv_l = 1.0 / math.hypot(1.0, sl)
        off = 24.4 + (rng.random() - 0.5) * 1.4
        x = cx + inv_l * off
        zf = zp - sl * inv_l * off
        place_palm(p_idx, x, 1.24, zf, 0.82 + rng.random() * 0.42, (rng.random() - 0.5) * 1.4, (rng.random() - 0.5) * 0.14)
        p_idx += 1
        z += 13.5

    z = -420.0
    while z <= 420.0:
        zp = z + (rng.random() - 0.5) * 5.0
        cx = coast_x(zp)
        sl = coast_slope(zp)
        inv_l = 1.0 / math.hypot(1.0, sl)
        off = 38.0 + rng.random() * 54.0
        x = cx + inv_l * off
        zf = zp - sl * inv_l * off
        place_palm(p_idx, x, terrain_height(x, zf) - 0.1, zf, 0.78 + rng.random() * 0.55, rng.random() * 6.28, (rng.random() - 0.5) * 0.18)
        p_idx += 1
        z += 9.5


def render_experiment_c_variant(variant_id: str, build_water_fn, caustics_strength: float = 0.0, stylized: bool = False):
    """Shared CLI entry point for exp_C1.py, exp_C2.py, exp_C3.py."""
    args = common.parse_cli_args(default_variant=variant_id)
    common.clear_scene()
    scene = common.setup_render_engine(width=1600, height=900, samples=args.samples)
    # Increase Cycles bounce limits for clean water transmission + volume + reflection
    scene.cycles.max_bounces = 10
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 2

    light_info = common.setup_standard_light(args.light)
    create_coastal_terrain(caustics_strength=caustics_strength, stylized=stylized)
    build_rocky_headland(stylized=stylized)
    build_coastal_promenade_and_road()
    build_water_fn(args.light, light_info)

    cams = common.setup_cameras("C")
    for c_obj in cams.values():
        if c_obj.data.clip_end < 6500.0:
            c_obj.data.clip_end = 6500.0
    out_dir = Path(args.out_dir) if args.out_dir else (common.ART_LAB_ROOT / "out" / "round1" / "C" / variant_id)
    out_dir.mkdir(parents=True, exist_ok=True)

    target_cams = list(cams.keys()) if args.cam == "all" else [args.cam]
    for cam_id in target_cams:
        if cam_id not in cams:
            raise KeyError(f"Unknown camera '{cam_id}' in C.json")
        scene.camera = cams[cam_id]
        if args.out_file and len(target_cams) == 1:
            out_path = Path(args.out_file)
            out_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            out_path = out_dir / f"blender_{cam_id}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"[exp_{variant_id}.py] Rendered {out_path}")
