#!/usr/bin/env python3
"""
Experiment B procedural hero asset builder (Blender 5.2.3 LTS):
  --mode glb      : Build & export meshopt-compressed GLBs for:
                    - 8 hero coconut palm variants (palm_hero_01..08.glb)
                    - 4 stylized solid-leaf B3 coconut palms (b3_palm_01..04.glb)
                    - 3 stylized solid-leaf B3 banyans (b3_banyan_01..03.glb)
                    - 3 stylized solid-leaf B3 Terminalia mantaly (b3_terminalia_01..03.glb)
                    - 3 coastal street furniture items (coastal_bollard, street_lamp, understory_shrub)
  --mode impostor : Bake 8-azimuth Impostor Atlas (albedo + normal + top-down) from the 8 hero palms
                    for B2 using Cycles Metal GPU (run via art-lab/tools/lock.sh).
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import common  # noqa: E402

EXP_B_DIR = common.ART_LAB_ROOT / "experiments" / "B"
ASSETS_DIR = EXP_B_DIR / "assets"
TEX_DIR = ASSETS_DIR / "textures"
GLB_DIR = ASSETS_DIR / "glb"
V1_TEX_DIR = common.REPO_ROOT / "assets" / "textures"

# 8 distinct hero coconut palm archetypes (used in B1 & B2)
HERO_PALM_SPECS = [
    {"id": 1, "name": "tall_lean",        "height": 13.0, "lean_x": 2.4,  "lean_y": 0.3,  "scurve": 0.0,  "n_fronds": 22, "dead": 1, "coconuts": 2, "wind_bias": 0.0,  "frond_len": 3.55, "twin": False},
    {"id": 2, "name": "mid_upright",      "height": 10.6, "lean_x": 0.9,  "lean_y": -0.2, "scurve": 0.15, "n_fronds": 24, "dead": 0, "coconuts": 2, "wind_bias": 0.0,  "frond_len": 3.45, "twin": False},
    {"id": 3, "name": "aged_deadfrond",   "height": 12.0, "lean_x": 1.8,  "lean_y": 0.4,  "scurve": 0.1,  "n_fronds": 19, "dead": 6, "coconuts": 2, "wind_bias": 0.0,  "frond_len": 3.40, "twin": False},
    {"id": 4, "name": "young_compact",    "height": 7.5,  "lean_x": 0.7,  "lean_y": 0.1,  "scurve": 0.0,  "n_fronds": 20, "dead": 0, "coconuts": 1, "wind_bias": 0.0,  "frond_len": 2.95, "twin": False},
    {"id": 5, "name": "twin_clump",       "height": 11.4, "lean_x": 1.7,  "lean_y": 0.8,  "scurve": 0.0,  "n_fronds": 19, "dead": 2, "coconuts": 2, "wind_bias": 0.0,  "frond_len": 3.25, "twin": True},
    {"id": 6, "name": "windswept_crown",  "height": 11.0, "lean_x": 1.5,  "lean_y": -0.5, "scurve": 0.2,  "n_fronds": 22, "dead": 1, "coconuts": 1, "wind_bias": 0.55, "frond_len": 3.50, "twin": False},
    {"id": 7, "name": "short_heavy_fruit","height": 8.8,  "lean_x": 1.1,  "lean_y": 0.2,  "scurve": 0.0,  "n_fronds": 21, "dead": 3, "coconuts": 3, "wind_bias": 0.0,  "frond_len": 3.30, "twin": False},
    {"id": 8, "name": "slender_scurve",   "height": 13.6, "lean_x": 1.6,  "lean_y": -0.4, "scurve": 0.85, "n_fronds": 19, "dead": 1, "coconuts": 1, "wind_bias": 0.15, "frond_len": 3.35, "twin": False},
]


def load_img(path: Path, colorspace: str = "sRGB"):
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def make_pbr_image_mat(name: str, albedo_path: Path, normal_path: Path = None, rough_path: Path = None, alpha_cutout: bool = False, roughness_default: float = 0.7):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness_default
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35

    tex_alb = nt.nodes.new("ShaderNodeTexImage")
    tex_alb.image = load_img(albedo_path, "sRGB")
    nt.links.new(tex_alb.outputs["Color"], bsdf.inputs["Base Color"])

    if alpha_cutout:
        # Sharp alpha cutout prevents mipmap translucency thinning in Cycles
        math_gt = nt.nodes.new("ShaderNodeMath")
        math_gt.operation = "GREATER_THAN"
        math_gt.inputs[1].default_value = 0.28
        nt.links.new(tex_alb.outputs["Alpha"], math_gt.inputs[0])
        nt.links.new(math_gt.outputs["Value"], bsdf.inputs["Alpha"])
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = 0.30
        bsdf.inputs["Roughness"].default_value = 0.44
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.16
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.04

    if rough_path and rough_path.exists():
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = load_img(rough_path, "Non-Color")
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_path and normal_path.exists():
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = load_img(normal_path, "Non-Color")
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = 0.85
        nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_vertex_color_mat(name: str, roughness: float = 0.68, attr_name: str = "Color"):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28

    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = attr_name
    nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def eval_trunk_point(t: float, height: float, lean_x: float, lean_y: float, scurve: float) -> Vector:
    """Evaluate curved palm trunk centerline in Blender space (Z=Up, X=lean toward sea)."""
    # Smooth quadratic coastal lean + optional graceful S-curve
    bend = (t ** 1.55)
    s_off = scurve * math.sin(t * math.pi * 1.6) * (1.0 - 0.35 * t)
    x = lean_x * bend + s_off
    y = lean_y * bend + 0.35 * scurve * math.sin(t * math.pi)
    # Slight arc-length compensation so height is exact
    z = height * t
    return Vector((x, y, z))


def add_palm_trunk_to_bm(bm: bmesh.types.BMesh, uv_layer, height: float, lean_x: float, lean_y: float, scurve: float, segs: int = 16, sides: int = 10, base_r: float = 0.33, top_r: float = 0.145, offset_xy=(0.0, 0.0), coconuts: int = 2, rng=None):
    """Build a curved tapered palm trunk with geometric ring bulges, fibrous crownshaft, and coconut clusters."""
    rng = rng or random.Random(1)
    rings = []
    ox, oy = offset_xy
    # Start -0.45m below ground so sloped coastal trunks never expose bottom rim
    for i in range(-1, segs + 1):
        t_raw = i / segs
        t = max(0.0, t_raw)
        p = eval_trunk_point(t, height, lean_x, lean_y, scurve) + Vector((ox, oy, -0.45 if i < 0 else 0.0))
        p_next = eval_trunk_point(min(1.0, t + 0.02), height, lean_x, lean_y, scurve) + Vector((ox, oy, 0.0))
        p_prev = eval_trunk_point(max(0.0, t - 0.02), height, lean_x, lean_y, scurve) + Vector((ox, oy, 0.0))
        tangent = (p_next - p_prev).normalized()
        up_ref = Vector((0, 1, 0)) if abs(tangent.y) < 0.9 else Vector((1, 0, 0))
        side_a = tangent.cross(up_ref).normalized()
        side_b = tangent.cross(side_a).normalized()

        # Root flare at bottom + subtle ring modulation + slight swell at crownshaft base
        flare = 1.0 + 0.42 * math.exp(-t * 14.0)
        r_lin = base_r * (1.0 - t) + top_r * t
        ring_bump = 1.0 + 0.035 * math.sin(i * math.pi)
        crown_swell = 1.0 + 0.18 * math.exp(-((t - 0.98) / 0.04) ** 2)
        rad = r_lin * flare * ring_bump * crown_swell

        ring_verts = []
        for j in range(sides):
            ang = (j / sides) * math.tau
            v_pos = p + (side_a * math.cos(ang) + side_b * math.sin(ang)) * rad
            ring_verts.append(bm.verts.new(v_pos))
        rings.append((t, ring_verts))

    for i in range(len(rings) - 1):
        t0, r0 = rings[i]
        t1, r1 = rings[i + 1]
        for j in range(sides):
            jn = (j + 1) % sides
            face = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            face.smooth = True
            u0 = j / sides
            u1 = (j + 1) / sides
            for loop, (uv_u, uv_v) in zip(face.loops, [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]):
                loop[uv_layer].uv = (uv_u, uv_v)

    # Cap top crownheart
    top_pos = eval_trunk_point(1.0, height, lean_x, lean_y, scurve) + Vector((ox, oy, 0.0))
    top_center = bm.verts.new(top_pos + Vector((0, 0, 0.22)))
    for j in range(sides):
        jn = (j + 1) % sides
        f = bm.faces.new((rings[-1][1][j], rings[-1][1][jn], top_center))
        f.smooth = True
        for loop in f.loops:
            loop[uv_layer].uv = (0.5, 0.96)

    # Add realistic coconut clusters nestled directly under the crownshaft
    for c_idx in range(coconuts):
        cluster_ang = (c_idx / max(1, coconuts)) * math.tau + rng.uniform(-0.3, 0.3)
        cluster_center = top_pos + Vector((math.cos(cluster_ang) * 0.26, math.sin(cluster_ang) * 0.26, -0.34))
        for k in range(5):
            ang_k = (k / 5.0) * math.tau + rng.uniform(-0.2, 0.2)
            nut_pos = cluster_center + Vector((math.cos(ang_k) * 0.13, math.sin(ang_k) * 0.13, -0.08 * (k % 2)))
            ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.115, matrix=Matrix.Translation(nut_pos) @ Matrix.Diagonal((1.0, 1.0, 1.25, 1.0)))
            for v in ret["verts"]:
                for f in v.link_faces:
                    f.smooth = True
                    for loop in f.loops:
                        # Map onto upper trunk dark olive/brown region (near v=0.88)
                        loop[uv_layer].uv = (0.25, 0.85)

    return top_pos


def add_pinnate_frond_to_bm(bm: bmesh.types.BMesh, uv_layer, crown_pos: Vector, az_rad: float, pitch_deg: float, length: float, width: float, droop: float, is_dead: bool, roll_deg: float = 0.0):
    """
    Build a 3D arched V-folded pinnate frond mesh (7 longitudinal segments x 3 across = 28 tris)
    mapped to palm_frond_albedo.png (left half = green, right half = dead brown).
    Completely eliminates flat-card / star-card look!
    """
    segs = 7
    u_min = 0.505 if is_dead else 0.005
    u_max = 0.995 if is_dead else 0.495
    u_mid = 0.5 * (u_min + u_max)

    # Local frond basis: forward along local +X, up along +Z, side along +Y
    rot = Euler((math.radians(roll_deg), math.radians(-pitch_deg), az_rad), "XYZ").to_matrix()

    rows = []
    for i in range(segs + 1):
        t = i / segs
        # Graceful parabolic arch: rises initially then droops naturally under gravity
        x_loc = length * t
        z_loc = length * (0.24 * math.sin(t * math.pi * 0.78) - droop * (t ** 2.05))
        # Taper width envelope lightly while texture carries crisp leaflet silhouette
        half_w = width * 0.5 * (0.35 + 0.65 * math.sin(max(0.02, t) * math.pi * 0.92 + 0.08))
        # V-fold cross section (leaflets angle downward from central rachis!)
        v_drop = -half_w * (0.34 if not is_dead else 0.52) * (0.4 + 0.6 * t)

        p_left = crown_pos + rot @ Vector((x_loc, -half_w, z_loc + v_drop))
        p_mid = crown_pos + rot @ Vector((x_loc, 0.0, z_loc))
        p_right = crown_pos + rot @ Vector((x_loc, half_w, z_loc + v_drop))
        rows.append((t, bm.verts.new(p_left), bm.verts.new(p_mid), bm.verts.new(p_right)))

    for i in range(segs):
        t0, l0, m0, r0 = rows[i]
        t1, l1, m1, r1 = rows[i + 1]
        # Left wing quad
        fl = bm.faces.new((l0, m0, m1, l1))
        fl.smooth = True
        for loop, uv in zip(fl.loops, [(u_min, t0), (u_mid, t0), (u_mid, t1), (u_min, t1)]):
            loop[uv_layer].uv = uv
        # Right wing quad
        fr = bm.faces.new((m0, r0, r1, m1))
        fr.smooth = True
        for loop, uv in zip(fr.loops, [(u_mid, t0), (u_max, t0), (u_max, t1), (u_mid, t1)]):
            loop[uv_layer].uv = uv


def build_hero_palm_objects(spec: dict, mat_trunk, mat_frond):
    """Build one hero coconut palm variant as [TrunkObj, FrondsObj] in the current Blender scene."""
    rng = random.Random(1000 + spec["id"] * 79)
    bm_t = bmesh.new()
    uv_t = bm_t.loops.layers.uv.new("UVMap")
    bm_f = bmesh.new()
    uv_f = bm_f.loops.layers.uv.new("UVMap")

    crowns = []
    c1 = add_palm_trunk_to_bm(
        bm_t, uv_t,
        height=spec["height"], lean_x=spec["lean_x"], lean_y=spec["lean_y"], scurve=spec["scurve"],
        coconuts=spec["coconuts"], rng=rng,
    )
    crowns.append((c1, spec["n_fronds"], spec["dead"], spec["frond_len"], spec["wind_bias"]))

    if spec["twin"]:
        # Second companion palm leaning obliquely from the same root base
        c2 = add_palm_trunk_to_bm(
            bm_t, uv_t,
            height=spec["height"] * 0.72, lean_x=spec["lean_x"] * 0.45 - 0.9, lean_y=-spec["lean_y"] * 1.4 - 0.9,
            scurve=0.15, base_r=0.25, top_r=0.12, offset_xy=(-0.22, -0.25), coconuts=1, rng=rng,
        )
        crowns.append((c2, 15, 2, spec["frond_len"] * 0.85, 0.0))

    for crown_pos, n_green, n_dead, f_len, wind_bias in crowns:
        # 3 natural tiers of living green pinnate fronds:
        #   Upper tier (25%): young upright fronds (+38..+62 deg, gentle droop)
        #   Mid tier   (45%): sweeping arched fronds (+8..+28 deg, classic droop)
        #   Lower tier (30%): heavy mature drooping fronds (-18..+4 deg, strong droop)
        golden_angle = 2.39996323
        for idx in range(n_green):
            frac = idx / max(1, n_green - 1)
            az = idx * golden_angle + rng.uniform(-0.18, 0.18)
            if wind_bias > 0.01:
                # Pull fronds leeward (toward -X / inland) for windswept coastal silhouette
                wx = math.cos(az) - wind_bias * 0.85
                wy = math.sin(az)
                az = math.atan2(wy, wx)

            if frac < 0.26:
                pitch = rng.uniform(38.0, 62.0)
                droop = rng.uniform(0.32, 0.48)
                flen = f_len * rng.uniform(0.76, 0.90)
                fwid = flen * 0.36
            elif frac < 0.72:
                pitch = rng.uniform(6.0, 30.0)
                droop = rng.uniform(0.52, 0.72)
                flen = f_len * rng.uniform(0.95, 1.12)
                fwid = flen * 0.39
            else:
                pitch = rng.uniform(-22.0, 4.0)
                droop = rng.uniform(0.68, 0.90)
                flen = f_len * rng.uniform(0.88, 1.05)
                fwid = flen * 0.37

            add_pinnate_frond_to_bm(
                bm_f, uv_f,
                crown_pos=crown_pos + Vector((0, 0, rng.uniform(-0.12, 0.16))),
                az_rad=az, pitch_deg=pitch, length=flen, width=fwid, droop=droop,
                is_dead=False, roll_deg=rng.uniform(-16.0, 16.0),
            )

        # Withered drooping dead fronds hanging below the living crown
        for d_idx in range(n_dead):
            az = (d_idx / max(1, n_dead)) * math.tau + rng.uniform(-0.45, 0.45)
            add_pinnate_frond_to_bm(
                bm_f, uv_f,
                crown_pos=crown_pos + Vector((0, 0, -0.25)),
                az_rad=az,
                pitch_deg=rng.uniform(-58.0, -34.0),
                length=f_len * rng.uniform(0.82, 0.98),
                width=f_len * 0.30,
                droop=rng.uniform(0.55, 0.85),
                is_dead=True,
                roll_deg=rng.uniform(-28.0, 28.0),
            )

    mesh_t = bpy.data.meshes.new(f"PalmHero_{spec['id']:02d}_Trunk")
    bm_t.to_mesh(mesh_t)
    bm_t.free()
    obj_t = bpy.data.objects.new(mesh_t.name, mesh_t)
    obj_t.data.materials.append(mat_trunk)
    bpy.context.scene.collection.objects.link(obj_t)

    mesh_f = bpy.data.meshes.new(f"PalmHero_{spec['id']:02d}_Fronds")
    bm_f.to_mesh(mesh_f)
    bm_f.free()
    obj_f = bpy.data.objects.new(mesh_f.name, mesh_f)
    obj_f.data.materials.append(mat_frond)
    bpy.context.scene.collection.objects.link(obj_f)

    return [obj_t, obj_f]


# ==============================================================================
# B3 Stylized Solid-Geometry + Vertex-Color Trees (NO alpha cards!)
# ==============================================================================

def paint_bm_vertex_color(bm: bmesh.types.BMesh, color_fn, layer_name: str = "Color"):
    cl = bm.loops.layers.color.get(layer_name) or bm.loops.layers.color.new(layer_name)
    for f in bm.faces:
        for loop in f.loops:
            col = color_fn(loop.vert.co, loop.vert.normal)
            loop[cl] = (col[0], col[1], col[2], 1.0)


def add_solid_serrated_palm_frond(bm: bmesh.types.BMesh, crown_pos: Vector, az_rad: float, pitch_deg: float, length: float, width: float, droop: float):
    """True opaque 3D solid serrated coconut frond (individual geometric pinnae teeth, zero alpha test!)."""
    rot = Euler((0.0, math.radians(-pitch_deg), az_rad), "XYZ").to_matrix()
    n_pairs = 11
    prev_mid = None
    for i in range(n_pairs + 1):
        t = i / n_pairs
        x = length * t
        z = length * (0.24 * math.sin(t * math.pi * 0.8) - droop * (t ** 2.0))
        mid = bm.verts.new(crown_pos + rot @ Vector((x, 0.0, z)))
        if i > 0 and i < n_pairs:
            # Each pair of pinnae: sharp diamond leaflet blade extending left & right and drooping in V-fold
            env = math.sin(t * math.pi) ** 0.65
            span = width * 0.52 * env
            v_drop = -span * 0.36
            tip_sweep = length * 0.10
            # Left blade (quad/tri fan)
            l_tip = bm.verts.new(crown_pos + rot @ Vector((x + tip_sweep, -span, z + v_drop)))
            l_back = bm.verts.new(crown_pos + rot @ Vector((x - length * 0.025, -span * 0.25, z + v_drop * 0.25)))
            f1 = bm.faces.new((prev_mid, mid, l_tip, l_back))
            f1.smooth = False
            # Right blade
            r_tip = bm.verts.new(crown_pos + rot @ Vector((x + tip_sweep, span, z + v_drop)))
            r_back = bm.verts.new(crown_pos + rot @ Vector((x - length * 0.025, span * 0.25, z + v_drop * 0.25)))
            f2 = bm.faces.new((mid, prev_mid, r_back, r_tip))
            f2.smooth = False
        prev_mid = mid


def build_b3_palm(variant_id: int, mat_trunk_vc, mat_leaf_vc):
    """Stylized solid-mesh coconut palm with vertex-color gradient (4 variants)."""
    presets = [
        (12.2, 2.1, 0.3, 0.0,  18, 3.4),
        (9.8,  1.2, -0.3, 0.2, 19, 3.2),
        (13.2, 1.5, 0.4, 0.7,  17, 3.3),
        (8.2,  1.6, 0.2, 0.0,  16, 2.9),
    ]
    h, lx, ly, sc, nf, flen = presets[(variant_id - 1) % len(presets)]
    rng = random.Random(3100 + variant_id * 53)

    bm_t = bmesh.new()
    uv_t = bm_t.loops.layers.uv.new("UVMap")
    crown = add_palm_trunk_to_bm(bm_t, uv_t, h, lx, ly, sc, segs=12, sides=8, coconuts=2, rng=rng)
    # Vertex color trunk: warm coastal sand-white wash on bottom 1.3m -> warm cinnamon grey-brown above
    def trunk_col(co, nrm):
        if co.z < 1.35:
            return (0.78, 0.76, 0.70)
        ring = 0.05 * math.sin(co.z * 22.0)
        return (0.34 + ring, 0.25 + ring * 0.8, 0.18 + ring * 0.6)
    paint_bm_vertex_color(bm_t, trunk_col)

    bm_f = bmesh.new()
    for i in range(nf):
        frac = i / max(1, nf - 1)
        az = i * 2.399963 + rng.uniform(-0.15, 0.15)
        pitch = rng.uniform(35, 58) if frac < 0.3 else (rng.uniform(4, 28) if frac < 0.75 else rng.uniform(-22, 2))
        droop = rng.uniform(0.35, 0.5) if frac < 0.3 else rng.uniform(0.55, 0.82)
        add_solid_serrated_palm_frond(bm_f, crown, az, pitch, flen * rng.uniform(0.85, 1.12), flen * 0.44, droop)

    def leaf_col(co, nrm):
        # Deep emerald-teal in crown interior -> sunlit warm lime-green at outer tips & top
        d = (co - crown).length / max(1.0, flen)
        up = max(0.0, min(1.0, (co.z - (crown.z - 1.5)) / 3.2))
        r = 0.08 + 0.24 * up + 0.12 * min(1.0, d)
        g = 0.24 + 0.32 * up + 0.14 * min(1.0, d)
        b = 0.09 + 0.03 * (1.0 - up)
        return (min(1.0, r), min(1.0, g), min(1.0, b))
    paint_bm_vertex_color(bm_f, leaf_col)

    objs = []
    for name, bm, mat in [(f"B3Palm_{variant_id:02d}_Trunk", bm_t, mat_trunk_vc), (f"B3Palm_{variant_id:02d}_Leaves", bm_f, mat_leaf_vc)]:
        m = bpy.data.meshes.new(name)
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(name, m)
        o.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    return objs


def add_tapered_branch(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: float, sides: int = 7):
    d = p1 - p0
    L = d.length
    if L < 1e-4:
        return
    t = d / L
    ref = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
    u = t.cross(ref).normalized()
    v = t.cross(u).normalized()
    ring0 = [bm.verts.new(p0 + (u * math.cos(a) + v * math.sin(a)) * r0) for a in [(i / sides) * math.tau for i in range(sides)]]
    ring1 = [bm.verts.new(p1 + (u * math.cos(a) + v * math.sin(a)) * r1) for a in [(i / sides) * math.tau for i in range(sides)]]
    for i in range(sides):
        j = (i + 1) % sides
        f = bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        f.smooth = True


def build_b3_banyan(variant_id: int, mat_trunk_vc, mat_leaf_vc):
    """South China Ficus microcarpa (大榕树): broad umbrella shade canopy + buttress trunk + hanging aerial roots."""
    rng = random.Random(3200 + variant_id * 67)
    height = [9.2, 10.6, 8.4][(variant_id - 1) % 3]
    canopy_r = [5.4, 6.2, 4.8][(variant_id - 1) % 3]

    bm_t = bmesh.new()
    # Thick gnarly trunk splitting into 5-6 spreading boughs
    split_z = height * 0.34
    add_tapered_branch(bm_t, Vector((0, 0, -0.1)), Vector((0.1, 0.05, split_z)), 0.72, 0.50, sides=9)
    # Root buttresses
    for k in range(5):
        a = (k / 5.0) * math.tau + rng.uniform(-0.2, 0.2)
        add_tapered_branch(bm_t, Vector((math.cos(a) * 0.95, math.sin(a) * 0.95, -0.05)), Vector((math.cos(a) * 0.22, math.sin(a) * 0.22, split_z * 0.75)), 0.24, 0.14, sides=5)

    bough_tips = []
    n_boughs = 6
    for b in range(n_boughs):
        ang = (b / n_boughs) * math.tau + rng.uniform(-0.25, 0.25)
        dist = canopy_r * rng.uniform(0.55, 0.85)
        mid_p = Vector((math.cos(ang) * dist * 0.45, math.sin(ang) * dist * 0.45, split_z + height * 0.22))
        tip_p = Vector((math.cos(ang) * dist, math.sin(ang) * dist, height * rng.uniform(0.62, 0.78)))
        add_tapered_branch(bm_t, Vector((0.05, 0.0, split_z - 0.15)), mid_p, 0.30, 0.20, sides=7)
        add_tapered_branch(bm_t, mid_p, tip_p, 0.20, 0.11, sides=6)
        bough_tips.append(tip_p)

        # Signature banyan hanging aerial roots (气生根)!
        for ar in range(2):
            root_top = mid_p.lerp(tip_p, rng.uniform(0.35, 0.85))
            root_bot = Vector((root_top.x + rng.uniform(-0.25, 0.25), root_top.y + rng.uniform(-0.25, 0.25), 0.0 if ar == 0 else root_top.z * 0.35))
            add_tapered_branch(bm_t, root_bot, root_top, 0.045, 0.032, sides=5)

    def banyan_bark_col(co, nrm):
        shade = min(1.0, max(0.0, co.z / (height * 0.7)))
        return (0.28 + 0.08 * shade, 0.24 + 0.07 * shade, 0.20 + 0.05 * shade)
    paint_bm_vertex_color(bm_t, banyan_bark_col)

    # Broad multi-puff sculpted opaque umbrella canopy with lush bottom-to-top vertex color gradient
    bm_f = bmesh.new()
    canopy_center = Vector((0, 0, height * 0.68))
    puff_centers = [Vector((0, 0, height * 0.82))] + [p + Vector((0, 0, 0.75)) for p in bough_tips]
    # Add outer rim & fill puffs for dense shade silhouette
    for k in range(12):
        ang = (k / 12.0) * math.tau + rng.uniform(-0.18, 0.18)
        rr = canopy_r * rng.uniform(0.45, 0.92)
        zz = height * rng.uniform(0.56, 0.84)
        puff_centers.append(Vector((math.cos(ang) * rr, math.sin(ang) * rr, zz)))

    for idx, pc in enumerate(puff_centers):
        rad = rng.uniform(1.65, 2.55) if idx > 0 else 2.85
        sx = rad * rng.uniform(1.0, 1.35)
        sy = rad * rng.uniform(1.0, 1.35)
        sz = rad * rng.uniform(0.52, 0.72)  # Broad umbrella flatness
        ret = bmesh.ops.create_icosphere(bm_f, subdivisions=2, radius=1.0)
        for v in ret["verts"]:
            # Organic leafy lobe displacement
            n_lobe = 1.0 + 0.16 * math.sin(v.co.x * 5.2 + idx) * math.cos(v.co.y * 4.8 - idx) + 0.10 * math.sin(v.co.z * 6.0)
            v.co = Vector((v.co.x * sx * n_lobe, v.co.y * sy * n_lobe, v.co.z * sz * n_lobe)) + pc
            for f in v.link_faces:
                f.smooth = True

    def banyan_leaf_col(co, nrm):
        # Cool deep jungle teal-green inside/underside -> vivid sunlit tropical green on crown dome
        h_norm = max(0.0, min(1.0, (co.z - height * 0.45) / (height * 0.55)))
        r_norm = min(1.0, math.hypot(co.x, co.y) / max(1.0, canopy_r))
        sun_t = max(0.0, min(1.0, 0.65 * h_norm + 0.25 * r_norm + 0.15 * max(0.0, nrm.z)))
        r = 0.045 + 0.21 * sun_t
        g = 0.155 + 0.34 * sun_t
        b = 0.075 + 0.03 * (1.0 - sun_t)
        return (r, g, b)
    paint_bm_vertex_color(bm_f, banyan_leaf_col)

    objs = []
    for name, bm, mat in [(f"B3Banyan_{variant_id:02d}_Trunk", bm_t, mat_trunk_vc), (f"B3Banyan_{variant_id:02d}_Leaves", bm_f, mat_leaf_vc)]:
        m = bpy.data.meshes.new(name)
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(name, m)
        o.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    return objs


def build_b3_terminalia(variant_id: int, mat_trunk_vc, mat_leaf_vc):
    """Terminalia mantaly (小叶榄仁): iconic Hainan avenue tree with horizontal pagoda tiers."""
    rng = random.Random(3300 + variant_id * 71)
    height = [10.4, 11.8, 9.2][(variant_id - 1) % 3]
    n_tiers = [4, 5, 4][(variant_id - 1) % 3]
    max_r = [4.0, 4.4, 3.6][(variant_id - 1) % 3]

    bm_t = bmesh.new()
    # Straight slender trunk with slight natural sway
    add_tapered_branch(bm_t, Vector((0, 0, -0.05)), Vector((0.06, -0.04, height * 0.94)), 0.24, 0.06, sides=8)

    bm_f = bmesh.new()
    for tier in range(n_tiers):
        tf = tier / max(1, n_tiers - 1)  # 0 = lowest broadest tier, 1 = top crown tier
        tz = height * (0.36 + 0.58 * tf)
        tier_r = max_r * (1.0 - 0.58 * tf) * rng.uniform(0.92, 1.08)
        n_whorls = 6 if tier < n_tiers - 1 else 5

        for w in range(n_whorls):
            ang = (w / n_whorls) * math.tau + tier * 0.55 + rng.uniform(-0.16, 0.16)
            blen = tier_r * rng.uniform(0.84, 1.08)
            p_start = Vector((0.0, 0.0, tz))
            p_end = Vector((math.cos(ang) * blen, math.sin(ang) * blen, tz + rng.uniform(0.05, 0.26)))
            add_tapered_branch(bm_t, p_start, p_end, 0.075 * (1.0 - 0.4 * tf), 0.025, sides=5)

            # Flat horizontal parasol leaf pads along each whorled branch
            for seg_f in (0.55, 0.92):
                pad_c = p_start.lerp(p_end, seg_f) + Vector((0, 0, 0.18))
                pad_r = tier_r * (0.36 if seg_f < 0.7 else 0.40)
                ret = bmesh.ops.create_icosphere(bm_f, subdivisions=2, radius=1.0)
                for v in ret["verts"]:
                    # Crisp horizontal umbrella tier flatness (signature Terminalia silhouette!)
                    lobe = 1.0 + 0.14 * math.sin(v.co.x * 5.0 + w) * math.cos(v.co.y * 5.0 + tier)
                    v.co = Vector((v.co.x * pad_r * lobe, v.co.y * pad_r * lobe, v.co.z * pad_r * 0.24)) + pad_c
                    for f in v.link_faces:
                        f.smooth = True

    def term_bark_col(co, nrm):
        if co.z < 1.2:
            return (0.76, 0.75, 0.70)  # municipal whitewash
        return (0.32, 0.28, 0.24)
    paint_bm_vertex_color(bm_t, term_bark_col)

    def term_leaf_col(co, nrm):
        # Fresh bright chartreuse-emerald Terminalia foliage: deeper green under each tier, luminous yellow-green top!
        h_t = max(0.0, min(1.0, (co.z - height * 0.30) / (height * 0.72)))
        up = max(0.0, min(1.0, nrm.z * 0.5 + 0.5))
        r = 0.08 + 0.28 * h_t * 0.7 + 0.12 * up
        g = 0.26 + 0.34 * h_t * 0.7 + 0.12 * up
        b = 0.08 + 0.02 * (1.0 - up)
        return (min(1.0, r), min(1.0, g), min(1.0, b))
    paint_bm_vertex_color(bm_f, term_leaf_col)

    objs = []
    for name, bm, mat in [(f"B3Term_{variant_id:02d}_Trunk", bm_t, mat_trunk_vc), (f"B3Term_{variant_id:02d}_Leaves", bm_f, mat_leaf_vc)]:
        m = bpy.data.meshes.new(name)
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(name, m)
        o.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    return objs


def make_uv_keep_mat(name: str, rgb, roughness: float = 0.7):
    """Lightweight placeholder material with a 4x4px dummy texture so gltf-transform preserves TEXCOORD_0 UVs."""
    dummy_path = TEX_DIR / "_uv_keep_4x4.png"
    if not dummy_path.exists():
        arr = np.ones((4, 4, 4), dtype=np.float32)
        img = bpy.data.images.new("_uv_keep_4x4", width=4, height=4, alpha=True)
        img.pixels.foreach_set(arr.ravel())
        img.filepath_raw = str(dummy_path)
        img.file_format = "PNG"
        img.save()
        bpy.data.images.remove(img)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_img(dummy_path, "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def build_coastal_furniture_glbs():
    """Export granite coastal bollard (sanya_bay_02.jpg), double-arm street lamp, and understory coastal shrub."""
    # 1. Granite coastal bollard (chamfered square post with tapered gable top; shares granite texture externally)
    common.clear_scene()
    mat_granite = make_uv_keep_mat("Mat_GraniteBollard_Shared", (0.62, 0.60, 0.57), roughness=0.78)
    bm = bmesh.new()
    # Base 0.28 x 0.28m, height 0.56m vertical + 0.16m chamfered top ridge
    w = 0.14
    z0, z1, z2 = 0.0, 0.56, 0.72
    v_bot = [bm.verts.new(p) for p in [(-w, -w, z0), (w, -w, z0), (w, w, z0), (-w, w, z0)]]
    v_mid = [bm.verts.new(p) for p in [(-w, -w, z1), (w, -w, z1), (w, w, z1), (-w, w, z1)]]
    v_top = [bm.verts.new(p) for p in [(-w * 0.45, -w * 0.88, z2), (w * 0.45, -w * 0.88, z2), (w * 0.45, w * 0.88, z2), (-w * 0.45, w * 0.88, z2)]]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((v_bot[i], v_bot[j], v_mid[j], v_mid[i]))
        bm.faces.new((v_mid[i], v_mid[j], v_top[j], v_top[i]))
    bm.faces.new(v_top)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = (l.vert.co.x * 2.0 + 0.5, l.vert.co.z * 1.5)
    m = bpy.data.meshes.new("CoastalBollard")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new("CoastalBollard", m)
    o.data.materials.append(mat_granite)
    bpy.context.scene.collection.objects.link(o)
    common.export_glb(str(GLB_DIR / "coastal_bollard.glb"), optimize=True)

    # 2. Double-arm coastal street lamp (9.5m tall)
    common.clear_scene()
    mat_pole = common.make_principled_material("Mat_LampPole", (0.58, 0.60, 0.62), roughness=0.35, metallic=0.75)
    mat_head = common.make_principled_material("Mat_LampHead", (0.85, 0.86, 0.84), roughness=0.25, metallic=0.2)
    bm = bmesh.new()
    add_tapered_branch(bm, Vector((0, 0, 0)), Vector((0, 0, 8.8)), 0.14, 0.065, sides=10)
    # Two curved arms reaching out toward both 3-lane carriageways (local +/-Y in Blender -> along road normal)
    for sgn in (-1.0, 1.0):
        p0 = Vector((0, 0, 8.4))
        p1 = Vector((0, sgn * 1.1, 9.2))
        p2 = Vector((0, sgn * 2.1, 9.35))
        add_tapered_branch(bm, p0, p1, 0.055, 0.045, sides=8)
        add_tapered_branch(bm, p1, p2, 0.045, 0.038, sides=8)
    m = bpy.data.meshes.new("StreetLampPole")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new("StreetLampPole", m)
    o.data.materials.append(mat_pole)
    bpy.context.scene.collection.objects.link(o)
    for idx, sgn in enumerate((-1.0, 1.0)):
        common.create_box(f"LampHead_{idx}", (0.0, 9.30, sgn * 2.25), (0.28, 0.11, 0.62), mat_head)
    common.export_glb(str(GLB_DIR / "street_lamp.glb"), optimize=True)

    # 3. Understory tropical shrub (organic jagged coastal foliage bush, NOT smooth blobs!)
    common.clear_scene()
    mat_shrub = make_vertex_color_mat("Mat_ShrubVC", roughness=0.76)
    bm = bmesh.new()
    rng = random.Random(404)
    for k in range(14):
        ang = (k / 14.0) * math.tau + rng.uniform(-0.2, 0.2)
        dist = rng.uniform(0.18, 0.62) if k > 1 else rng.uniform(0.0, 0.12)
        rad = rng.uniform(0.24, 0.42)
        pc = Vector((math.cos(ang) * dist, math.sin(ang) * dist, rng.uniform(0.16, 0.46)))
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
        for v in ret["verts"]:
            n_j = 1.0 + 0.32 * math.sin(v.co.x * 16.0 + k * 2.1) * math.cos(v.co.y * 15.0 - k) + 0.18 * math.sin(v.co.z * 18.0)
            v.co = Vector((v.co.x * 1.15 * n_j, v.co.y * 1.15 * n_j, v.co.z * 0.72 * n_j)) + pc
            for f in v.link_faces:
                f.smooth = False
    paint_bm_vertex_color(
        bm,
        lambda co, nrm: (
            0.05 + 0.16 * max(0.0, min(1.0, co.z * 1.35)),
            0.16 + 0.28 * max(0.0, min(1.0, co.z * 1.35)),
            0.05 + 0.03 * max(0.0, nrm.z),
        ),
    )
    m = bpy.data.meshes.new("UnderstoryShrub")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new("UnderstoryShrub", m)
    o.data.materials.append(mat_shrub)
    bpy.context.scene.collection.objects.link(o)
    common.export_glb(str(GLB_DIR / "understory_shrub.glb"), optimize=True)


def export_all_glbs():
    GLB_DIR.mkdir(parents=True, exist_ok=True)
    report = {}

    # 1. Export 8 Hero Coconut Palms (geometry + preserved TEXCOORD_0 UVs; textures shared externally at runtime!)
    for spec in HERO_PALM_SPECS:
        common.clear_scene()
        mat_trunk = make_uv_keep_mat("Mat_PalmTrunk_Shared", (0.32, 0.27, 0.22), roughness=0.84)
        mat_frond = make_uv_keep_mat("Mat_PalmFrond_Shared", (0.14, 0.30, 0.08), roughness=0.46)
        objs = build_hero_palm_objects(spec, mat_trunk, mat_frond)
        tris = sum(len(o.data.polygons) * 2 for o in objs)
        out_path = GLB_DIR / f"palm_hero_{spec['id']:02d}.glb"
        info = common.export_glb(str(out_path), optimize=True)
        report[out_path.name] = {"tris_approx": tris, "bytes": info["final_bytes"], "name": spec["name"]}
        print(f"[exp_B_assets] Exported {out_path.name} ({tris} tris, {info['final_bytes']/1024:.1f} KB)")

    # 2. Export B3 Stylized Solid-Leaf Trees (4 Palms + 3 Banyans + 3 Terminalia)
    for vid in range(1, 5):
        common.clear_scene()
        mt = make_vertex_color_mat("Mat_B3Trunk", roughness=0.82)
        ml = make_vertex_color_mat("Mat_B3Leaves", roughness=0.62)
        objs = build_b3_palm(vid, mt, ml)
        out_path = GLB_DIR / f"b3_palm_{vid:02d}.glb"
        info = common.export_glb(str(out_path), optimize=True)
        report[out_path.name] = {"bytes": info["final_bytes"]}

    for vid in range(1, 4):
        common.clear_scene()
        mt = make_vertex_color_mat("Mat_B3Trunk", roughness=0.85)
        ml = make_vertex_color_mat("Mat_B3Leaves", roughness=0.65)
        objs = build_b3_banyan(vid, mt, ml)
        out_path = GLB_DIR / f"b3_banyan_{vid:02d}.glb"
        info = common.export_glb(str(out_path), optimize=True)
        report[out_path.name] = {"bytes": info["final_bytes"]}

    for vid in range(1, 4):
        common.clear_scene()
        mt = make_vertex_color_mat("Mat_B3Trunk", roughness=0.82)
        ml = make_vertex_color_mat("Mat_B3Leaves", roughness=0.62)
        objs = build_b3_terminalia(vid, mt, ml)
        out_path = GLB_DIR / f"b3_terminalia_{vid:02d}.glb"
        info = common.export_glb(str(out_path), optimize=True)
        report[out_path.name] = {"bytes": info["final_bytes"]}

    # 3. Export Coastal Furniture
    build_coastal_furniture_glbs()

    (ASSETS_DIR / "glb_manifest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("[exp_B_assets] All GLB assets exported & meshopt-compressed.")


# ==============================================================================
# B2 8-Azimuth Impostor Atlas Baking in Blender Cycles Metal GPU
# ==============================================================================

def make_albedo_emit_mat(name: str, albedo_path: Path, alpha_cutout: bool):
    """Unlit emissive albedo material so Cycles bakes pure albedo + crisp alpha for real-time relighting."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_img(albedo_path, "sRGB")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], emit.inputs["Color"])
    if alpha_cutout:
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        math_gt = nt.nodes.new("ShaderNodeMath")
        math_gt.operation = "GREATER_THAN"
        math_gt.inputs[1].default_value = 0.35
        nt.links.new(tex.outputs["Alpha"], math_gt.inputs[0])
        nt.links.new(math_gt.outputs["Value"], mix.inputs["Fac"])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
        nt.links.new(emit.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_world_normal_emit_mat(name: str, albedo_path: Path, alpha_cutout: bool):
    """Emit camera/object-space normal encoded to [0..1] RGB for real-time directional sun shading on impostor."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # Convert World Normal -> Camera Space Normal via VectorTransform
    vt = nt.nodes.new("ShaderNodeVectorTransform")
    vt.vector_type = "NORMAL"
    vt.convert_from = "WORLD"
    vt.convert_to = "CAMERA"
    nt.links.new(geom.outputs["Normal"], vt.inputs["Vector"])

    # Map [-1, 1] -> [0, 1]
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    mul.inputs["Scale"].default_value = 0.5
    add = nt.nodes.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    add.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(vt.outputs["Vector"], mul.inputs[0])
    nt.links.new(mul.outputs["Vector"], add.inputs[0])

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(add.outputs["Vector"], emit.inputs["Color"])

    if alpha_cutout:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = load_img(albedo_path, "sRGB")
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        math_gt = nt.nodes.new("ShaderNodeMath")
        math_gt.operation = "GREATER_THAN"
        math_gt.inputs[1].default_value = 0.35
        nt.links.new(tex.outputs["Alpha"], math_gt.inputs[0])
        nt.links.new(math_gt.outputs["Value"], mix.inputs["Fac"])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
        nt.links.new(emit.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def read_render_png_as_array(png_path: Path) -> np.ndarray:
    img = bpy.data.images.load(str(png_path))
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return np.flipud(arr.reshape((h, w, 4)))


def save_atlas_png(path: Path, arr_topdown: np.ndarray, is_srgb: bool = True):
    h, w, _ = arr_topdown.shape
    flipped = np.flipud(np.clip(arr_topdown, 0.0, 1.0)).astype(np.float32)
    img = bpy.data.images.new(name=path.stem, width=w, height=h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "sRGB" if is_srgb else "Non-Color"
    img.pixels.foreach_set(flipped.ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    print(f"[exp_B_assets] Saved Impostor Atlas {path.name} ({w}x{h})")


def bake_b2_impostor_atlases():
    """
    Bake 8-azimuth Impostor Atlases (2048x2048 = 8 variants x 8 azimuths @ 256x256/cell)
    + Top-down Canopy Atlas (2048x256 = 8 variants @ 256x256) using Blender Cycles Metal GPU.
    """
    TILE = 256
    N_VAR = 8
    N_AZ = 8
    ORTHO_SCALE = 17.5  # Covers tree height up to 17.5m centered at z = 8.75m
    CENTER_Z = ORTHO_SCALE * 0.5  # 8.75m so bottom of cell is exact ground y = 0.0!

    atlas_albedo = np.zeros((N_VAR * TILE, N_AZ * TILE, 4), dtype=np.float32)
    atlas_normal = np.zeros((N_VAR * TILE, N_AZ * TILE, 4), dtype=np.float32)
    atlas_normal[..., 2] = 1.0
    atlas_top = np.zeros((TILE, N_VAR * TILE, 4), dtype=np.float32)

    tmp_png = TEX_DIR / "_tmp_bake_cell.png"

    for v_idx, spec in enumerate(HERO_PALM_SPECS):
        common.clear_scene()
        scene = common.setup_render_engine(width=TILE, height=TILE, samples=16)
        scene.render.film_transparent = True
        # Use Standard view transform for pure linear/sRGB albedo & normal data baking (no AgX tone distortion!)
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.cycles.use_denoising = False

        mat_t_alb = make_albedo_emit_mat("Bake_TrunkAlb", TEX_DIR / "palm_trunk_albedo.png", False)
        mat_f_alb = make_albedo_emit_mat("Bake_FrondAlb", TEX_DIR / "palm_frond_albedo.png", True)
        mat_t_nrm = make_world_normal_emit_mat("Bake_TrunkNrm", TEX_DIR / "palm_trunk_albedo.png", False)
        mat_f_nrm = make_world_normal_emit_mat("Bake_FrondNrm", TEX_DIR / "palm_frond_albedo.png", True)

        obj_t, obj_f = build_hero_palm_objects(spec, mat_t_alb, mat_f_alb)

        # Orthographic camera
        cam_data = bpy.data.cameras.new("BakeCam")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ORTHO_SCALE
        cam_data.clip_start = 0.1
        cam_data.clip_end = 100.0
        cam_obj = bpy.data.objects.new("BakeCam", cam_data)
        bpy.context.scene.collection.objects.link(cam_obj)
        scene.camera = cam_obj

        target = Vector((0.0, 0.0, CENTER_Z))

        # 8 Azimuth views around Z axis (slight 6 deg elevation to match drive/eye viewing)
        for az_i in range(N_AZ):
            az_rad = (az_i / N_AZ) * math.tau
            dist = 24.0
            elev_z = dist * math.tan(math.radians(6.0))
            cam_pos = Vector((math.cos(az_rad) * dist, math.sin(az_rad) * dist, CENTER_Z + elev_z))
            cam_obj.location = cam_pos
            cam_obj.rotation_mode = "QUATERNION"
            cam_obj.rotation_quaternion = (target - cam_pos).to_track_quat("-Z", "Y")

            # Pass 1: Pure Albedo + Alpha
            obj_t.data.materials[0] = mat_t_alb
            obj_f.data.materials[0] = mat_f_alb
            scene.render.filepath = str(tmp_png)
            bpy.ops.render.render(write_still=True)
            cell_alb = read_render_png_as_array(tmp_png)
            r0, r1 = v_idx * TILE, (v_idx + 1) * TILE
            c0, c1 = az_i * TILE, (az_i + 1) * TILE
            atlas_albedo[r0:r1, c0:c1] = cell_alb

            # Pass 2: Camera-Space Normal + Alpha
            obj_t.data.materials[0] = mat_t_nrm
            obj_f.data.materials[0] = mat_f_nrm
            scene.render.filepath = str(tmp_png)
            bpy.ops.render.render(write_still=True)
            cell_nrm = read_render_png_as_array(tmp_png)
            atlas_normal[r0:r1, c0:c1] = cell_nrm

        # Pass 3: Top-down orthographic crown view (for aerial cross-plane blending)
        obj_t.data.materials[0] = mat_t_alb
        obj_f.data.materials[0] = mat_f_alb
        cam_data.ortho_scale = 12.0
        cam_obj.location = Vector((spec["lean_x"], spec["lean_y"], 28.0))
        cam_obj.rotation_quaternion = Vector((0.0, 0.0, -1.0)).to_track_quat("-Z", "Y")
        scene.render.filepath = str(tmp_png)
        bpy.ops.render.render(write_still=True)
        atlas_top[:, v_idx * TILE : (v_idx + 1) * TILE] = read_render_png_as_array(tmp_png)

        print(f"[exp_B_assets] Baked impostor row {v_idx+1}/8 ({spec['name']})")

    tmp_png.unlink(missing_ok=True)
    save_atlas_png(TEX_DIR / "b2_impostor_albedo.png", atlas_albedo, is_srgb=True)
    save_atlas_png(TEX_DIR / "b2_impostor_normal.png", atlas_normal, is_srgb=False)
    save_atlas_png(TEX_DIR / "b2_impostor_top_albedo.png", atlas_top, is_srgb=True)

    meta = {
        "type": "8_azimuth_billboard_atlas_with_top_canopy_card",
        "variants": N_VAR,
        "azimuths": N_AZ,
        "tile_px": TILE,
        "ortho_scale_m": ORTHO_SCALE,
        "center_y_m": CENTER_Z,
        "top_ortho_scale_m": 12.0,
        "variant_top_offsets": [[s["lean_x"], s["height"] * 0.92, -s["lean_y"]] for s in HERO_PALM_SPECS],
    }
    (ASSETS_DIR / "b2_impostor_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["glb", "impostor", "all"], default="glb")
    args = parser.parse_args(argv)

    if args.mode in ("glb", "all"):
        export_all_glbs()
    if args.mode in ("impostor", "all"):
        bake_b2_impostor_atlases()


if __name__ == "__main__":
    main()
