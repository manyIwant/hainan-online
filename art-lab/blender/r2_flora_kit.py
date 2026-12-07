#!/usr/bin/env python3
"""
Round 2 Stage R2.2 — Realistic Tropical Flora & Planter Kit Builder (Blender 5.2.3 LTS).
Replaces Round 1's rejected B1 icosahedron rock shrubs and B3 plastic-blob banyans/almonds with:
  - 3 realistic Banyan variants (r2_banyan_01..03.glb): buttressed multi-stem trunks, twisting
    limbs, curved hanging aerial roots + layered crossed alpha-cutout leaf cards.
  - 3 realistic Madagascar Almond variants (r2_terminalia_01..03.glb): tiered horizontal whorl
    branches + layered delicate leaf-deck alpha cards.
  - 4 understory & street planter assets:
    - r2_shrub_fern.glb (crossed lush tropical fern cards)
    - r2_shrub_bougainvillea.glb (twigs + lush leaf/bract alpha cards w/ magenta bougainvillea)
    - r2_planter_qilou.glb (beveled terracotta/stone Qilou sidewalk planter + real multi-card flora)
    - r2_tree_pit.glb (recessed granite sidewalk tree-pit curb + dark mulch/gravel bed)

Also saves art-lab/round2/blender/r2_flora_kit.blend and renders a Cycles Metal QA lineup
to art-lab/out/round2/qa_flora_kit.png.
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

R2_DIR = common.ART_LAB_ROOT / "round2"
TEX_DIR = R2_DIR / "assets" / "textures"
GLB_FLORA_DIR = R2_DIR / "assets" / "glb" / "flora"
BLEND_DIR = R2_DIR / "blender"
OUT_QA = common.ART_LAB_ROOT / "out" / "round2" / "qa_flora_kit.png"
UV_KEEP_4X4 = common.ART_LAB_ROOT / "experiments" / "B" / "assets" / "textures" / "_uv_keep_4x4.png"


def load_img(path: Path, colorspace: str = "sRGB"):
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def make_alpha_card_mat(name: str, albedo_path: Path, normal_path: Path = None, roughness: float = 0.48):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.32
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.18
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.04

    tex_a = nt.nodes.new("ShaderNodeTexImage")
    tex_a.image = load_img(albedo_path, "sRGB")
    nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.30
    nt.links.new(tex_a.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])

    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.30

    if normal_path and normal_path.exists():
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = load_img(normal_path, "Non-Color")
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = 0.75
        nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_pbr_mat(name: str, albedo_path: Path, normal_path: Path = None, roughness: float = 0.75, base_tint=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.30

    if albedo_path and albedo_path.exists():
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = load_img(albedo_path, "sRGB")
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])
    elif base_tint is not None:
        bsdf.inputs["Base Color"].default_value = (*base_tint, 1.0)

    if normal_path and normal_path.exists():
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = load_img(normal_path, "Non-Color")
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = 0.85
        nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_uv_stub_mat(name: str):
    """Lightweight placeholder material referencing 4x4 PNG so GLB keeps UVs & distinct material names at minimal size."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    # Assign a deterministic unique roughness/metallic signature per material name so
    # gltf-transform optimize never deduplicates/merges Mat_Bark with Mat_BanyanLeaf!
    h = sum((idx + 1) * ord(ch) for idx, ch in enumerate(name)) % 997
    bsdf.inputs["Roughness"].default_value = 0.25 + (h / 997.0) * 0.65
    bsdf.inputs["Metallic"].default_value = 0.01 + ((h * 7) % 100) * 0.0005
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_img(UV_KEEP_4X4, "sRGB")
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_tapered_tube(bm: bmesh.types.BMesh, points: list, radii: list, sides: int = 7, v_scale: float = 1.0):
    uv_layer = bm.loops.layers.uv.verify()
    rings = []
    acc_len = 0.0
    for idx, (pt, rad) in enumerate(zip(points, radii)):
        if idx > 0:
            acc_len += (pt - points[idx - 1]).length
        if idx == 0:
            tang = (points[1] - points[0]).normalized()
        elif idx == len(points) - 1:
            tang = (points[-1] - points[-2]).normalized()
        else:
            tang = (points[idx + 1] - points[idx - 1]).normalized()
        up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
        binorm = tang.cross(up_ref).normalized()
        norm = binorm.cross(tang).normalized()

        ring = []
        for s in range(sides):
            ang = (s / sides) * math.tau
            off = (binorm * math.cos(ang) + norm * math.sin(ang)) * rad
            v = bm.verts.new(pt + off)
            ring.append(v)
        rings.append((ring, acc_len * v_scale))

    for i in range(len(rings) - 1):
        r0, v0 = rings[i]
        r1, v1 = rings[i + 1]
        for s in range(sides):
            ns = (s + 1) % sides
            f = bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))
            f.smooth = True
            u0 = s / sides
            u1 = (s + 1) / sides
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv


def add_curved_leaf_card(
    bm: bmesh.types.BMesh,
    center: Vector,
    rot: Euler,
    width: float,
    height: float,
    camber: float = 0.14,
    u_range=(0.0, 1.0),
    v_range=(0.0, 1.0),
):
    """Build a 2x2 subdivided slightly arched quad card so leaves catch light smoothly without flat paper look."""
    uv_layer = bm.loops.layers.uv.verify()
    mat = rot.to_matrix()
    u0, u1 = u_range
    v0, v1 = v_range
    grid = []
    for iy in range(3):
        tv = iy / 2.0
        row = []
        for ix in range(3):
            tu = ix / 2.0
            lx = (tu - 0.5) * width
            ly = (tv - 0.5) * height
            # Gentle umbrella arch downward at edges
            lz = camber * (1.0 - 2.2 * ((tu - 0.5) ** 2 + (tv - 0.5) ** 2))
            wp = center + mat @ Vector((lx, ly, lz))
            row.append((bm.verts.new(wp), u0 + tu * (u1 - u0), v0 + tv * (v1 - v0)))
        grid.append(row)

    for iy in range(2):
        for ix in range(2):
            v_bl, u_bl, t_bl = grid[iy][ix]
            v_br, u_br, t_br = grid[iy][ix + 1]
            v_tr, u_tr, t_tr = grid[iy + 1][ix + 1]
            v_tl, u_tl, t_tl = grid[iy + 1][ix]
            f = bm.faces.new((v_bl, v_br, v_tr, v_tl))
            f.smooth = True
            for loop, uv in zip(f.loops, [(u_bl, t_bl), (u_br, t_br), (u_tr, t_tr), (u_tl, t_tl)]):
                loop[uv_layer].uv = uv


def build_banyan(variant_idx: int, bark_mat, leaf_mat):
    rng = random.Random(400 + variant_idx * 37)
    bm_bark = bmesh.new()
    bm_leaf = bmesh.new()

    height = 8.4 + variant_idx * 0.8
    # Main gnarly buttressed trunk
    trunk_pts = [
        Vector((0, 0, -0.15)),
        Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 1.3)),
        Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 2.8)),
        Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 4.0)),
    ]
    add_tapered_tube(bm_bark, trunk_pts, [0.62, 0.44, 0.36, 0.28], sides=9, v_scale=0.18)

    # Flared buttress roots around base
    for b in range(5):
        ang = (b / 5.0) * math.tau + rng.uniform(-0.25, 0.25)
        r_pts = [
            Vector((math.cos(ang) * 0.25, math.sin(ang) * 0.25, 1.5)),
            Vector((math.cos(ang) * 0.55, math.sin(ang) * 0.55, 0.65)),
            Vector((math.cos(ang) * 0.85, math.sin(ang) * 0.85, -0.1)),
        ]
        add_tapered_tube(bm_bark, r_pts, [0.16, 0.13, 0.08], sides=6, v_scale=0.25)

    # Spreading primary limbs + secondary twigs + organic curved hanging aerial roots + crossed leaf cards
    n_limbs = 6 + (variant_idx % 2)
    for l_idx in range(n_limbs):
        ang = (l_idx / n_limbs) * math.tau + rng.uniform(-0.25, 0.25)
        reach = rng.uniform(3.4, 4.8)
        top_z = height * rng.uniform(0.72, 0.94)
        p0 = trunk_pts[-1] - Vector((0, 0, 0.4))
        p1 = Vector((math.cos(ang) * reach * 0.45, math.sin(ang) * reach * 0.45, 4.9 + rng.uniform(-0.3, 0.4)))
        p2 = Vector((math.cos(ang) * reach, math.sin(ang) * reach, top_z))
        add_tapered_tube(bm_bark, [p0, p1, p2], [0.20, 0.13, 0.06], sides=6, v_scale=0.2)

        # Curved natural aerial root clustered near main trunk/inner crown (not hanging at outer tips)
        if l_idx % 2 == 0:
            ar_top = p0.lerp(p1, 0.55)
            ar_mid = Vector((ar_top.x + rng.uniform(-0.18, 0.18), ar_top.y + rng.uniform(-0.18, 0.18), ar_top.z * 0.50))
            ar_bot = Vector((ar_top.x * 0.85, ar_top.y * 0.85, -0.05))
            add_tapered_tube(bm_bark, [ar_top, ar_mid, ar_bot], [0.028, 0.020, 0.030], sides=5, v_scale=0.2)

        # Sub-branches & 4 crossed arched leaf cluster cards per sub-branch
        for sb in range(3):
            sub_ang = ang + (sb - 1) * 0.55 + rng.uniform(-0.18, 0.18)
            sub_reach = reach * rng.uniform(0.72, 1.15)
            sub_z = top_z + rng.uniform(-0.7, 0.9)
            sp = Vector((math.cos(sub_ang) * sub_reach, math.sin(sub_ang) * sub_reach, sub_z))
            add_tapered_tube(bm_bark, [p1, sp], [0.08, 0.035], sides=5, v_scale=0.25)

            for card_i in range(3):
                c_pos = p2.lerp(sp, 0.55) + Vector((rng.uniform(-0.85, 0.85), rng.uniform(-0.85, 0.85), rng.uniform(-0.4, 0.7)))
                rot = Euler((rng.uniform(0.65, 1.35), rng.uniform(-0.4, 0.4), rng.uniform(0, math.tau)), "XYZ")
                w = rng.uniform(2.1, 2.9)
                add_curved_leaf_card(bm_leaf, c_pos, rot, w, w * 0.92, camber=0.26)

    # Crown top cap cards
    for c in range(7):
        ang = (c / 7.0) * math.tau + rng.uniform(-0.2, 0.2)
        rad = rng.uniform(0.4, 2.2)
        c_pos = Vector((math.cos(ang) * rad, math.sin(ang) * rad, height * rng.uniform(0.84, 0.98)))
        rot = Euler((rng.uniform(0.8, 1.4), rng.uniform(-0.3, 0.3), ang), "XYZ")
        w = rng.uniform(2.3, 3.0)
        add_curved_leaf_card(bm_leaf, c_pos, rot, w, w * 0.95, camber=0.28)

    mesh_b = bpy.data.meshes.new(f"Banyan_{variant_idx}_Trunk")
    bm_bark.to_mesh(mesh_b); bm_bark.free()
    obj_b = bpy.data.objects.new(f"Banyan_{variant_idx}_Trunk", mesh_b)
    obj_b.data.materials.append(bark_mat)

    mesh_l = bpy.data.meshes.new(f"Banyan_{variant_idx}_Leaves")
    bm_leaf.to_mesh(mesh_l); bm_leaf.free()
    obj_l = bpy.data.objects.new(f"Banyan_{variant_idx}_Leaves", mesh_l)
    obj_l.data.materials.append(leaf_mat)
    return [obj_b, obj_l]


def build_terminalia(variant_idx: int, bark_mat, leaf_mat):
    """Madagascar Almond (小叶榄仁): straight central leader with 3–4 distinctive horizontal pagoda tiers."""
    rng = random.Random(600 + variant_idx * 41)
    bm_bark = bmesh.new()
    bm_leaf = bmesh.new()

    height = 9.0 + variant_idx * 0.75
    trunk_pts = [
        Vector((0, 0, -0.15)),
        Vector((rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), height * 0.35)),
        Vector((rng.uniform(-0.10, 0.10), rng.uniform(-0.10, 0.10), height * 0.68)),
        Vector((0, 0, height)),
    ]
    add_tapered_tube(bm_bark, trunk_pts, [0.24, 0.18, 0.12, 0.05], sides=7, v_scale=0.14)

    tiers = [0.46, 0.64, 0.80, 0.94]
    tier_radii = [3.3, 2.9, 2.3, 1.5]
    for t_idx, (tf, trad) in enumerate(zip(tiers, tier_radii)):
        tz = height * tf
        n_branches = 5 if t_idx < 3 else 4
        for b in range(n_branches):
            ang = (b / n_branches) * math.tau + t_idx * 0.55 + rng.uniform(-0.18, 0.18)
            r_len = trad * rng.uniform(0.85, 1.15)
            p0 = Vector((0, 0, tz))
            p1 = Vector((math.cos(ang) * r_len * 0.55, math.sin(ang) * r_len * 0.55, tz + 0.12))
            p2 = Vector((math.cos(ang) * r_len, math.sin(ang) * r_len, tz + 0.25))
            add_tapered_tube(bm_bark, [p0, p1, p2], [0.065, 0.042, 0.022], sides=5, v_scale=0.2)

            # Flat horizontal layered rosette decks (signature Terminalia silhouette!)
            for frac in (0.55, 0.95):
                cp = p0.lerp(p2, frac) + Vector((0, 0, rng.uniform(0.02, 0.14)))
                rot = Euler((rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), ang + rng.uniform(-0.5, 0.5)), "XYZ")
                w = rng.uniform(1.8, 2.4) * (1.0 - t_idx * 0.1)
                add_curved_leaf_card(bm_leaf, cp, rot, w, w, camber=0.10)
                # Diagonal cross card for low-angle visibility
                rot2 = Euler((rng.uniform(0.55, 0.9), 0.0, ang + 0.6), "XYZ")
                add_curved_leaf_card(bm_leaf, cp + Vector((0, 0, 0.08)), rot2, w * 0.85, w * 0.85, camber=0.08)

    mesh_b = bpy.data.meshes.new(f"Terminalia_{variant_idx}_Trunk")
    bm_bark.to_mesh(mesh_b); bm_bark.free()
    obj_b = bpy.data.objects.new(f"Terminalia_{variant_idx}_Trunk", mesh_b)
    obj_b.data.materials.append(bark_mat)

    mesh_l = bpy.data.meshes.new(f"Terminalia_{variant_idx}_Leaves")
    bm_leaf.to_mesh(mesh_l); bm_leaf.free()
    obj_l = bpy.data.objects.new(f"Terminalia_{variant_idx}_Leaves", mesh_l)
    obj_l.data.materials.append(leaf_mat)
    return [obj_b, obj_l]


def build_shrub(kind: str, shrub_mat):
    """Build multi-card crossed tropical fern or flowering bougainvillea bush (zero low-poly icospheres!)."""
    rng = random.Random(900 if kind == "fern" else 950)
    bm = bmesh.new()
    u_range = (0.0, 0.49) if kind == "fern" else (0.51, 1.0)
    n_cards = 8 if kind == "fern" else 10
    radius = 0.72 if kind == "fern" else 0.88
    h_base = 0.55 if kind == "fern" else 0.72
    for i in range(n_cards):
        ang = (i / n_cards) * math.tau + rng.uniform(-0.2, 0.2)
        dist = rng.uniform(0.08, radius * 0.42)
        cx = math.cos(ang) * dist
        cy = math.sin(ang) * dist
        cz = h_base * rng.uniform(0.45, 0.75)
        tilt = rng.uniform(0.85, 1.35)
        rot = Euler((tilt, rng.uniform(-0.25, 0.25), ang), "XYZ")
        w = rng.uniform(0.75, 1.05)
        h = w * rng.uniform(0.95, 1.25)
        add_curved_leaf_card(bm, Vector((cx, cy, cz)), rot, w, h, camber=0.12, u_range=u_range, v_range=(0.04, 0.96))

    mesh = bpy.data.meshes.new(f"Shrub_{kind}")
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(f"Shrub_{kind}", mesh)
    obj.data.materials.append(shrub_mat)
    return [obj]


def build_planter_qilou(stone_mat, shrub_mat):
    """Sidewalk concrete/terracotta planter box with lush tropical ferns & bougainvillea (replaces green cube!)."""
    bm = bmesh.new()
    # Planter trough: 1.4m x 0.65m x 0.52m tall
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0.24)) @ Matrix.Diagonal((1.4, 0.64, 0.48, 1)))
    # Top rim lip
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0.49)) @ Matrix.Diagonal((1.48, 0.72, 0.06, 1)))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.02, segments=2, affect="EDGES")
    mesh_box = bpy.data.meshes.new("Planter_Box")
    bm.to_mesh(mesh_box); bm.free()
    obj_box = bpy.data.objects.new("Planter_Box", mesh_box)
    obj_box.data.materials.append(stone_mat)

    bm_fol = bmesh.new()
    rng = random.Random(712)
    for ix in (-0.36, 0.0, 0.36):
        u_rng = (0.51, 1.0) if ix == 0.0 else (0.0, 0.49)
        for k in range(4):
            ang = (k / 4.0) * math.tau + rng.uniform(-0.2, 0.2)
            rot = Euler((rng.uniform(0.9, 1.35), 0.0, ang), "XYZ")
            add_curved_leaf_card(bm_fol, Vector((ix, 0, 0.78)), rot, 0.62, 0.68, camber=0.10, u_range=u_rng, v_range=(0.04, 0.96))
    mesh_fol = bpy.data.meshes.new("Planter_Foliage")
    bm_fol.to_mesh(mesh_fol); bm_fol.free()
    obj_fol = bpy.data.objects.new("Planter_Foliage", mesh_fol)
    obj_fol.data.materials.append(shrub_mat)
    return [obj_box, obj_fol]


def build_tree_pit(granite_mat, soil_mat):
    """Recessed 1.5m x 1.5m granite sidewalk tree pit curb + dark soil bed."""
    bm_curb = bmesh.new()
    # 4 granite curb bars around 1.48m square
    bars = [
        ((0, 0.68, 0.04), (1.48, 0.12, 0.08)),
        ((0, -0.68, 0.04), (1.48, 0.12, 0.08)),
        ((0.68, 0, 0.04), (0.12, 1.24, 0.08)),
        ((-0.68, 0, 0.04), (0.12, 1.24, 0.08)),
    ]
    for pos, dim in bars:
        bmesh.ops.create_cube(bm_curb, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Diagonal((*dim, 1)))
    bmesh.ops.bevel(bm_curb, geom=bm_curb.edges[:], offset=0.012, segments=1, affect="EDGES")
    mesh_c = bpy.data.meshes.new("TreePit_Granite")
    bm_curb.to_mesh(mesh_c); bm_curb.free()
    obj_c = bpy.data.objects.new("TreePit_Granite", mesh_c)
    obj_c.data.materials.append(granite_mat)

    bm_soil = bmesh.new()
    bmesh.ops.create_cube(bm_soil, size=1.0, matrix=Matrix.Translation((0, 0, 0.015)) @ Matrix.Diagonal((1.24, 1.24, 0.03, 1)))
    mesh_s = bpy.data.meshes.new("TreePit_Soil")
    bm_soil.to_mesh(mesh_s); bm_soil.free()
    obj_s = bpy.data.objects.new("TreePit_Soil", mesh_s)
    obj_s.data.materials.append(soil_mat)
    return [obj_c, obj_s]


def export_objects_as_glb(objs: list, out_glb: Path):
    """Temporarily replace textures with 4x4 UV stub, export meshopt GLB, then restore materials."""
    orig_mats = {}
    stub_cache = {}
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
        orig_mats[obj.name] = list(obj.data.materials)
        new_mats = []
        for m in obj.data.materials:
            if m.name not in stub_cache:
                stub_cache[m.name] = make_uv_stub_mat(m.name)
            new_mats.append(stub_cache[m.name])
        obj.data.materials.clear()
        for sm in new_mats:
            obj.data.materials.append(sm)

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
    import subprocess, os
    cmd = common._gltf_transform_cmd() + ["optimize", str(raw), str(out_glb), "--compress", "meshopt", "--texture-compress", "false", "--join", "false"]
    env = dict(os.environ)
    env["PATH"] = env.get("PATH", "") + ":/opt/homebrew/bin:/usr/local/bin"
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"gltf-transform failed: {proc.stdout}\n{proc.stderr}")
    raw.unlink(missing_ok=True)

    for obj in objs:
        obj.data.materials.clear()
        for m in orig_mats[obj.name]:
            obj.data.materials.append(m)


def main():
    glb_only = "--glb-only" in sys.argv
    GLB_FLORA_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    OUT_QA.parent.mkdir(parents=True, exist_ok=True)

    common.clear_scene()
    scene = bpy.context.scene if glb_only else common.setup_render_engine(1600, 900, samples=48)

    bark_mat = make_pbr_mat("Mat_Bark", TEX_DIR / "banyan_bark_albedo.png", TEX_DIR / "banyan_bark_normal.png", roughness=0.86)
    banyan_leaf_mat = make_alpha_card_mat("Mat_BanyanLeaf", TEX_DIR / "banyan_leaf_cluster_albedo.png", TEX_DIR / "banyan_leaf_cluster_normal.png")
    term_leaf_mat = make_alpha_card_mat("Mat_TerminaliaLeaf", TEX_DIR / "terminalia_leaf_cluster_albedo.png", TEX_DIR / "terminalia_leaf_cluster_normal.png")
    shrub_mat = make_alpha_card_mat("Mat_ShrubCard", TEX_DIR / "shrub_fern_bougainvillea_albedo.png", TEX_DIR / "shrub_fern_bougainvillea_normal.png")
    stone_mat = make_pbr_mat("Mat_PlanterStone", None, None, roughness=0.82, base_tint=(0.56, 0.48, 0.42))
    granite_mat = make_pbr_mat("Mat_TreePitGranite", None, None, roughness=0.72, base_tint=(0.64, 0.62, 0.58))
    soil_mat = make_pbr_mat("Mat_TreePitSoil", None, None, roughness=0.95, base_tint=(0.14, 0.11, 0.09))

    assets_groups = []
    # Build 3 Banyans
    for i in range(1, 4):
        objs = build_banyan(i, bark_mat, banyan_leaf_mat)
        for o in objs:
            scene.collection.objects.link(o)
        export_objects_as_glb(objs, GLB_FLORA_DIR / f"r2_banyan_0{i}.glb")
        assets_groups.append((f"banyan_{i}", objs))

    # Build 3 Terminalia
    for i in range(1, 4):
        objs = build_terminalia(i, bark_mat, term_leaf_mat)
        for o in objs:
            scene.collection.objects.link(o)
        export_objects_as_glb(objs, GLB_FLORA_DIR / f"r2_terminalia_0{i}.glb")
        assets_groups.append((f"terminalia_{i}", objs))

    # Build shrubs, planter, tree pit
    fern_objs = build_shrub("fern", shrub_mat)
    boug_objs = build_shrub("bougainvillea", shrub_mat)
    planter_objs = build_planter_qilou(stone_mat, shrub_mat)
    pit_objs = build_tree_pit(granite_mat, soil_mat)
    for lst, fname in [
        (fern_objs, "r2_shrub_fern.glb"),
        (boug_objs, "r2_shrub_bougainvillea.glb"),
        (planter_objs, "r2_planter_qilou.glb"),
        (pit_objs, "r2_tree_pit.glb"),
    ]:
        for o in lst:
            scene.collection.objects.link(o)
        export_objects_as_glb(lst, GLB_FLORA_DIR / fname)

    if glb_only:
        print("[r2_flora_kit.py] --glb-only OK ->", GLB_FLORA_DIR)
        return

    # Arrange showcase lineup for QA render + save .blend
    # Put banyan_1 at x=-6, terminalia_1 at x=+3.5, bougainvillea at x=-1.2, fern at x=-2.8, planter at x=+0.4, tree pit under banyan_1
    for name, objs in assets_groups:
        if name not in ("banyan_1", "terminalia_1"):
            for o in objs:
                o.hide_render = True
                o.hide_viewport = True
    for o in assets_groups[0][1]:
        o.location = (-5.5, 0, 0)
    for o in pit_objs:
        o.location = (-5.5, 0, 0)
    for o in assets_groups[3][1]:
        o.location = (3.8, 0, 0)
    for o in fern_objs:
        o.location = (-1.6, -2.5, 0)
    for o in boug_objs:
        o.location = (0.0, -2.5, 0)
    for o in planter_objs:
        o.location = (1.8, -2.5, 0)

    # Ground plane for QA render
    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.data.materials.append(make_pbr_mat("Mat_QAGround", None, None, roughness=0.85, base_tint=(0.45, 0.44, 0.40)))

    common.setup_standard_light("noon")
    cam_spec = {"position": [-0.6, 4.2, 16.5], "target": [-0.6, 3.4, 0.0], "fov_y_deg": 42.0, "near": 0.1, "far": 500.0}
    cam = common.create_camera_from_spec("QA_Flora", cam_spec)
    scene.camera = cam

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / "r2_flora_kit.blend"))
    scene.render.filepath = str(OUT_QA)
    bpy.ops.render.render(write_still=True)
    print("[r2_flora_kit.py] OK ->", GLB_FLORA_DIR, "and", OUT_QA)


if __name__ == "__main__":
    main()
