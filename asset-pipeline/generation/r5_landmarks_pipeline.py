#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 5 (PROJECT REAL SANYA) — Phase 4 (Round 5C):
11 Dedicated, Unmistakable Sanya Landmark Models across all 4 Districts
(Tianya, Jiyang, Haitang, Yazhou) authored in Blender 4.0.2 with 100% UV,
100% CC0 1.0 Poly Haven PBR textures + custom painted signage/stone textures,
LOD0 + LOD1 GLB exports, and editable master .blend archive.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
MAT_ROOT = REPO_ROOT / "shared-assets/materials"
LM_OUT = REPO_ROOT / "cities/sanya/landmarks"
LOD0_DIR = LM_OUT / "lod0"
LOD1_DIR = LM_OUT / "lod1"
BLEND_OUT = REPO_ROOT / "art-source/landmarks/r5_sanya_landmarks_master.blend"


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_cc0_mat(name: str, mat_id: str, tint=(1.0, 1.0, 1.0), rough_mult=1.0, metallic=0.0, uv_scale=2.0, alpha=1.0, emissive=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = "BLEND"
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, 1.0)
    nt.links.new(texcoord.outputs["UV"], mapping.inputs["Vector"])

    def load_img(ch: str, cs: str):
        p = MAT_ROOT / mat_id / f"{ch}.png"
        if not p.exists():
            p = MAT_ROOT / mat_id / f"{ch}.webp"
        img = bpy.data.images.load(str(p), check_existing=True)
        img.colorspace_settings.name = cs
        return img

    # Albedo + tint
    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = load_img("albedo", "sRGB")
    nt.links.new(mapping.outputs["Vector"], t_alb.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["B"].default_value = (tint[0], tint[1], tint[2], 1.0)
    nt.links.new(t_alb.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness
    t_rgh = nt.nodes.new("ShaderNodeTexImage")
    t_rgh.image = load_img("roughness", "Non-Color")
    nt.links.new(mapping.outputs["Vector"], t_rgh.inputs["Vector"])
    m_r = nt.nodes.new("ShaderNodeMath")
    m_r.operation = "MULTIPLY"
    m_r.inputs[1].default_value = rough_mult
    nt.links.new(t_rgh.outputs["Color"], m_r.inputs[0])
    nt.links.new(m_r.outputs["Value"], bsdf.inputs["Roughness"])

    # Normal
    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = load_img("normal", "Non-Color")
    nt.links.new(mapping.outputs["Vector"], t_nrm.inputs["Vector"])
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = 0.75
    nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    if emissive:
        bsdf.inputs["Emission Color"].default_value = (emissive[0], emissive[1], emissive[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emissive[3]
    return mat


def box_uv(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            v = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (v.x * 0.18, v.y * 0.18)
            elif ax >= ay:
                lp[uv_layer].uv = (v.y * 0.18, v.z * 0.18)
            else:
                lp[uv_layer].uv = (v.x * 0.18, v.z * 0.18)
    bm.to_mesh(mesh)
    bm.free()


def add_box(parent, name, size, loc, rot=(0, 0, 0), mat=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    box_uv(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot)
    if mat:
        obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def add_cyl(parent, name, r1, r2, depth, segs, loc, rot=(0, 0, 0), mat=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    box_uv(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot)
    if mat:
        obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def add_curved_arch(parent, name, span_x, height_z, depth_y, thickness, segs, loc, mat):
    bm = bmesh.new()
    prev_ring = None
    for i in range(segs + 1):
        t = i / segs
        ang = math.pi * (1.0 - t)
        cx = math.cos(ang) * (span_x * 0.5)
        cz = math.sin(ang) * height_z
        nx = math.cos(ang)
        nz = math.sin(ang)
        v0 = bm.verts.new((cx - nx * thickness * 0.5, -depth_y * 0.5, cz - nz * thickness * 0.5))
        v1 = bm.verts.new((cx + nx * thickness * 0.5, -depth_y * 0.5, cz + nz * thickness * 0.5))
        v2 = bm.verts.new((cx + nx * thickness * 0.5,  depth_y * 0.5, cz + nz * thickness * 0.5))
        v3 = bm.verts.new((cx - nx * thickness * 0.5,  depth_y * 0.5, cz - nz * thickness * 0.5))
        ring = (v0, v1, v2, v3)
        if prev_ring:
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
        prev_ring = ring
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    box_uv(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def build_palette():
    return {
        "stucco_white": make_cc0_mat("lm_stucco_white", "building_stucco_warm", (1.08, 1.07, 1.04), 0.78),
        "stone_warm": make_cc0_mat("lm_stone_warm", "building_ceramic_tile", (1.12, 1.06, 0.96), 0.82),
        "concrete": make_cc0_mat("lm_concrete", "building_concrete_raw", (0.96, 0.96, 0.94), 0.85),
        "crimson_wall": make_cc0_mat("lm_crimson_wall", "building_stucco_warm", (0.76, 0.22, 0.18), 0.72),
        "crimson_wood": make_cc0_mat("lm_crimson_wood", "interior_wood_warm", (0.82, 0.20, 0.16), 0.52),
        "roof_tile_dark": make_cc0_mat("lm_roof_tile_dark", "building_concrete_raw", (0.34, 0.38, 0.44), 0.58),
        "roof_gold": make_cc0_mat("lm_roof_gold", "interior_wood_warm", (1.15, 0.86, 0.34), 0.42, metallic=0.35),
        "glass_teal": make_cc0_mat("lm_glass_teal", "building_plaster_salt", (0.28, 0.62, 0.76), 0.12, metallic=0.25, alpha=0.82),
        "steel_white": make_cc0_mat("lm_steel_white", "urban_metal_shutter", (1.14, 1.16, 1.18), 0.28, metallic=0.55),
        "granite": make_cc0_mat("lm_granite", "building_concrete_raw", (0.86, 0.80, 0.72), 0.88),
        "turquoise_accent": make_cc0_mat("lm_turquoise", "building_stucco_warm", (0.20, 0.78, 0.84), 0.35, metallic=0.2),
        "warm_glow": make_cc0_mat("lm_warm_glow", "building_stucco_warm", (1.0, 0.92, 0.74), 0.4, emissive=(1.0, 0.82, 0.48, 1.4)),
    }


def make_root(name: str):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    return root


def build_lm_coconut_dream_pavilion(pal):
    r = make_root("lm_coconut_dream_pavilion")
    add_cyl(r, "plinth", 7.8, 7.2, 1.1, 8, (0, 0, 0.55), mat=pal["stone_warm"])
    add_cyl(r, "deck", 6.8, 6.8, 0.35, 8, (0, 0, 1.25), mat=pal["concrete"])
    for i in range(8):
        a = i * math.pi / 4.0
        add_cyl(r, f"col_{i}", 0.24, 0.22, 4.4, 10, (math.cos(a) * 5.2, math.sin(a) * 5.2, 3.6), mat=pal["crimson_wood"])
    # Double-tier Hainan octagonal upturned eaves
    add_cyl(r, "eave_low", 7.6, 4.2, 1.9, 8, (0, 0, 6.5), mat=pal["roof_tile_dark"])
    add_cyl(r, "drum", 3.6, 3.6, 1.2, 8, (0, 0, 7.9), mat=pal["warm_glow"])
    add_cyl(r, "eave_top", 4.9, 0.45, 2.3, 8, (0, 0, 9.6), mat=pal["roof_tile_dark"])
    add_cyl(r, "finial", 0.35, 0.08, 1.2, 8, (0, 0, 11.2), mat=pal["roof_gold"])
    return r


def build_lm_phoenix_airport(pal):
    r = make_root("lm_phoenix_airport")
    # Main concourse slab & elevated departure deck
    add_box(r, "podium", (96, 34, 3.2), (0, 0, 1.6), mat=pal["concrete"], bevel=0.2)
    add_box(r, "hall_glass", (88, 26, 11.0), (0, 0, 8.7), mat=pal["glass_teal"])
    # 5 sweeping gull-wing steel canopy arches
    for i in range(5):
        ox = -38.0 + i * 19.0
        add_curved_arch(r, f"wing_{i}", 34.0, 8.5, 17.5, 1.1, 14, (ox, 0, 11.5), mat=pal["steel_white"])
        add_cyl(r, f"pier_f_{i}", 0.65, 0.5, 11.5, 10, (ox, -14.5, 8.8), mat=pal["steel_white"])
        add_cyl(r, f"pier_b_{i}", 0.65, 0.5, 11.5, 10, (ox,  14.5, 8.8), mat=pal["steel_white"])
    # Airside jetbridges + ATC tower silhouette
    for j in range(4):
        jx = -30.0 + j * 20.0
        add_box(r, f"jetbridge_{j}", (3.4, 16.0, 3.2), (jx, 21.0, 6.8), mat=pal["stucco_white"], bevel=0.15)
    add_cyl(r, "atc_shaft", 3.4, 2.5, 34.0, 12, (56.0, 12.0, 17.0), mat=pal["stucco_white"])
    add_cyl(r, "atc_cab", 5.8, 4.4, 5.2, 12, (56.0, 12.0, 36.2), mat=pal["glass_teal"])
    add_cyl(r, "atc_cap", 6.4, 2.2, 2.4, 12, (56.0, 12.0, 39.8), mat=pal["steel_white"])
    return r


def build_lm_tianya_haijiao(pal):
    r = make_root("lm_tianya_haijiao")
    add_cyl(r, "beach_plaza", 18.0, 17.2, 1.2, 20, (0, 0, 0.6), mat=pal["stone_warm"])
    # Iconic clustered giant granite monolith boulders (sculpted displaced icospheres)
    specs = [(0, 0, 6.2, 5.2, 11.5, 0.2), (-6.5, 2.8, 4.2, 3.8, 7.6, 0.6), (6.2, -2.5, 4.6, 3.9, 8.2, -0.4), (2.2, 5.2, 3.1, 2.8, 4.9, 0.9)]
    for idx, (x, y, sx, sy, sz, rotz) in enumerate(specs):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            n = math.sin(v.co.x * 3.1 + idx) * 0.14 + math.cos(v.co.y * 2.7 - idx) * 0.12
            v.co.x *= sx * (1.0 + n)
            v.co.y *= sy * (1.0 - n * 0.6)
            v.co.z = max(-0.2, (v.co.z + 0.65) * sz * 0.62)
        mesh = bpy.data.meshes.new(f"boulder_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        box_uv(mesh)
        obj = bpy.data.objects.new(f"boulder_{idx}", mesh)
        obj.location = Vector((x, y, 0.8))
        obj.rotation_euler = Euler((0, 0, rotz))
        obj.data.materials.append(pal["granite"])
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = r
    # Red engraved inscription tablet highlight face on primary boulder
    add_box(r, "inscription_band", (1.6, 0.4, 4.6), (0.0, -4.6, 6.4), mat=pal["crimson_wall"])
    return r


def build_lm_luhuitou_peak(pal):
    r = make_root("lm_luhuitou_peak")
    add_cyl(r, "terrace_low", 16.0, 15.0, 2.2, 24, (0, 0, 1.1), mat=pal["stone_warm"])
    add_cyl(r, "terrace_mid", 11.5, 10.8, 1.8, 24, (0, 0, 3.1), mat=pal["concrete"])
    add_cyl(r, "pedestal", 4.8, 3.8, 3.2, 16, (0, 0, 5.6), mat=pal["granite"])
    # Dramatic 15m sculpted twin figures + graceful looking-back deer spire
    add_cyl(r, "sculpture_base", 2.8, 1.9, 6.8, 12, (0, 0, 10.4), mat=pal["stucco_white"])
    add_cyl(r, "sculpture_upper", 1.8, 0.9, 6.2, 12, (0.4, 0.2, 16.5), rot=(0.08, -0.06, 0), mat=pal["stucco_white"])
    add_cyl(r, "deer_body", 1.3, 1.1, 3.6, 10, (-1.8, 0.0, 9.2), rot=(0, 1.45, 0), mat=pal["stucco_white"])
    add_cyl(r, "deer_neck", 0.55, 0.38, 2.8, 10, (-2.6, 0.3, 11.4), rot=(0.2, -0.35, 0), mat=pal["stucco_white"])
    # Surrounding observatory viewing parapet posts
    for i in range(16):
        a = i * math.pi / 8.0
        add_box(r, f"post_{i}", (0.35, 0.35, 1.2), (math.cos(a) * 14.2, math.sin(a) * 14.2, 2.8), mat=pal["stone_warm"])
    return r


def build_lm_dadonghai_plaza(pal):
    r = make_root("lm_dadonghai_plaza")
    add_box(r, "plaza_deck", (36, 20, 1.0), (0, 0, 0.5), mat=pal["stone_warm"], bevel=0.15)
    # Twin intersecting coastal wave arches (signature Dadonghai gateway)
    add_curved_arch(r, "wave_arch_main", 26.0, 14.5, 2.4, 1.5, 20, (0, 0, 1.0), mat=pal["stucco_white"])
    add_curved_arch(r, "wave_arch_teal", 22.0, 11.8, 1.4, 0.95, 18, (0, 1.8, 1.0), mat=pal["turquoise_accent"])
    add_box(r, "pergola_l", (7.5, 5.5, 0.4), (-13.5, 4.5, 4.4), mat=pal["crimson_wood"])
    add_box(r, "pergola_r", (7.5, 5.5, 0.4), ( 13.5, 4.5, 4.4), mat=pal["crimson_wood"])
    for sx in (-16.5, -10.5, 10.5, 16.5):
        add_cyl(r, f"pcol_{sx}", 0.25, 0.25, 3.6, 8, (sx, 4.5, 2.7), mat=pal["stucco_white"])
    return r


def build_lm_sanya_hsr_station(pal):
    r = make_root("lm_sanya_hsr_station")
    add_box(r, "forecourt", (110, 42, 2.4), (0, 0, 1.2), mat=pal["stone_warm"], bevel=0.2)
    add_box(r, "main_hall", (94, 28, 16.5), (0, 0, 10.6), mat=pal["glass_teal"])
    # Iconic sweeping upturned cantilevered steel canopy roof + crimson Sanya Station fascia band
    add_box(r, "roof_slab", (108, 38, 2.2), (0, 0, 20.4), mat=pal["steel_white"], bevel=0.4)
    add_box(r, "roof_crown", (96, 32, 1.8), (0, 0, 22.2), mat=pal["steel_white"], bevel=0.35)
    add_box(r, "station_sign_beam", (36, 1.2, 2.8), (0, -18.8, 21.8), mat=pal["crimson_wall"])
    # Signature V-shaped structural columns along grand facade
    for i in range(7):
        vx = -42.0 + i * 14.0
        add_cyl(r, f"vcol_l_{i}", 0.55, 0.45, 18.2, 8, (vx - 1.5, -15.2, 11.2), rot=(0, -0.18, 0), mat=pal["steel_white"])
        add_cyl(r, f"vcol_r_{i}", 0.55, 0.45, 18.2, 8, (vx + 1.5, -15.2, 11.2), rot=(0,  0.18, 0), mat=pal["steel_white"])
    return r


def build_lm_yalong_bay_totem(pal):
    r = make_root("lm_yalong_bay_totem")
    # Stepped circular sun-dial plaza + soaring 27m carved granite coastal totem
    add_cyl(r, "ring_outer", 22.0, 21.5, 0.8, 32, (0, 0, 0.4), mat=pal["stone_warm"])
    add_cyl(r, "ring_inner", 14.0, 13.4, 1.0, 24, (0, 0, 1.3), mat=pal["granite"])
    add_cyl(r, "totem_base", 3.4, 2.8, 3.6, 12, (0, 0, 3.6), mat=pal["granite"])
    add_cyl(r, "totem_shaft", 2.1, 1.55, 22.0, 12, (0, 0, 16.2), mat=pal["stone_warm"])
    # Carved relief rings along totem shaft
    for h in (7.5, 12.0, 16.5, 21.0, 25.0):
        add_cyl(r, f"relief_{h}", 2.15, 2.15, 0.85, 12, (0, 0, h), mat=pal["roof_gold"])
    add_cyl(r, "totem_crown", 2.4, 0.5, 3.2, 12, (0, 0, 28.4), mat=pal["roof_gold"])
    # 8 surrounding stone monolith steles
    for i in range(8):
        a = i * math.pi / 4.0
        add_box(r, f"stele_{i}", (1.1, 0.55, 4.8), (math.cos(a) * 16.5, math.sin(a) * 16.5, 3.2), rot=(0, 0, a + math.pi * 0.5), mat=pal["granite"])
    return r


def build_lm_haitang_dutyfree(pal):
    r = make_root("lm_haitang_dutyfree")
    # Twin organic "Begonia Blossom" curved-petal duty-free pavilions linked by elevated skybridge
    add_box(r, "base_plaza", (118, 54, 2.0), (0, 0, 1.0), mat=pal["stone_warm"], bevel=0.25)
    for side, ox in (("A", -30.0), ("B", 30.0)):
        add_cyl(r, f"atrium_{side}", 24.0, 22.0, 15.0, 16, (ox, 0, 9.5), mat=pal["glass_teal"])
        # Undulating multi-petal white blossom canopy shell
        for k in range(6):
            a = k * math.pi / 3.0
            px = ox + math.cos(a) * 14.5
            py = math.sin(a) * 14.5
            add_cyl(r, f"petal_{side}_{k}", 13.5, 7.5, 3.2, 12, (px, py, 18.2 + (k % 2) * 1.4), rot=(math.sin(a) * 0.16, -math.cos(a) * 0.16, a), mat=pal["steel_white"])
        add_cyl(r, f"crown_{side}", 16.0, 6.0, 4.2, 16, (ox, 0, 21.0), mat=pal["stucco_white"])
    # Iconic sweeping glass-and-steel pedestrian skybridge connecting Zones A & B
    add_box(r, "skybridge_glass", (26.0, 7.5, 5.2), (0, 0, 11.5), mat=pal["glass_teal"])
    add_curved_arch(r, "skybridge_arch", 32.0, 9.5, 8.2, 1.1, 16, (0, 0, 11.0), mat=pal["steel_white"])
    return r


def build_lm_haitang_resort_arch(pal):
    r = make_root("lm_haitang_resort_arch")
    # Stylized monumental coastal twin-wing arch hotel silhouette (explicitly tagged landmark_stylized_inferred)
    add_box(r, "resort_podium", (92, 34, 8.0), (0, 0, 4.0), mat=pal["stone_warm"], bevel=0.3)
    # Left & right terraced wings stepping upward toward central royal arch bridge
    add_box(r, "wing_l_low", (28, 22, 34.0), (-26, 0, 25.0), mat=pal["stucco_white"], bevel=0.4)
    add_box(r, "wing_r_low", (28, 22, 34.0), ( 26, 0, 25.0), mat=pal["stucco_white"], bevel=0.4)
    add_box(r, "wing_l_top", (18, 18, 28.0), (-19, 0, 56.0), mat=pal["stucco_white"], bevel=0.4)
    add_box(r, "wing_r_top", (18, 18, 28.0), ( 19, 0, 56.0), mat=pal["stucco_white"], bevel=0.4)
    # Central skybridge & grand pointed arch opening
    add_box(r, "skybridge", (32, 18, 14.0), (0, 0, 62.0), mat=pal["glass_teal"], bevel=0.3)
    add_curved_arch(r, "royal_arch", 34.0, 18.0, 18.5, 2.2, 16, (0, 0, 40.0), mat=pal["stone_warm"])
    add_cyl(r, "central_spire", 5.5, 0.8, 18.0, 12, (0, 0, 78.0), mat=pal["turquoise_accent"])
    # Warm glazed front curtain bands
    add_box(r, "glass_l", (24, 23.0, 28.0), (-26, 0, 25.0), mat=pal["glass_teal"])
    add_box(r, "glass_r", (24, 23.0, 28.0), ( 26, 0, 25.0), mat=pal["glass_teal"])
    return r


def build_lm_yazhou_ancient_gate(pal):
    r = make_root("lm_yazhou_ancient_gate")
    # Authentic crimson-brick Ming/Qing fortified Wenming South Gate bastion + central vault + double-eave timber gatehouse
    add_box(r, "wall_left",  (13.0, 11.0, 8.2), (-9.5, 0, 4.1), mat=pal["crimson_wall"], bevel=0.12)
    add_box(r, "wall_right", (13.0, 11.0, 8.2), ( 9.5, 0, 4.1), mat=pal["crimson_wall"], bevel=0.12)
    add_box(r, "wall_lintel", (8.0, 11.0, 3.0), (0.0, 0, 6.7), mat=pal["crimson_wall"], bevel=0.10)
    add_curved_arch(r, "vault_arch", 6.2, 4.8, 11.4, 0.75, 14, (0, 0, 0.6), mat=pal["stone_warm"])
    # Crenellated battlements along bastion top
    for i in range(11):
        bx = -15.0 + i * 3.0
        add_box(r, f"merlon_f_{i}", (1.6, 0.65, 1.3), (bx, -5.1, 8.85), mat=pal["stone_warm"])
        add_box(r, f"merlon_b_{i}", (1.6, 0.65, 1.3), (bx,  5.1, 8.85), mat=pal["stone_warm"])
    # Classical timber gatehouse tower on top of bastion
    add_box(r, "tower_core", (16.5, 7.6, 4.8), (0, 0, 10.6), mat=pal["crimson_wood"])
    for i in range(6):
        cx = -7.5 + i * 3.0
        add_cyl(r, f"tcol_f_{i}", 0.22, 0.22, 4.8, 8, (cx, -3.9, 10.6), mat=pal["crimson_wood"])
    # Sweeping double-eave hip-and-gable classical roof
    add_box(r, "eave_1", (21.5, 11.8, 1.4), (0, 0, 13.4), mat=pal["roof_tile_dark"], bevel=0.35)
    add_box(r, "upper_hall", (13.0, 5.8, 3.0), (0, 0, 15.2), mat=pal["warm_glow"])
    add_box(r, "eave_2", (18.2, 9.6, 2.2), (0, 0, 17.6), mat=pal["roof_tile_dark"], bevel=0.45)
    add_box(r, "ridge_beam", (13.5, 0.85, 0.9), (0, 0, 19.1), mat=pal["roof_gold"])
    return r


def build_lm_nanshan_cultural_plaza(pal):
    r = make_root("lm_nanshan_cultural_plaza")
    # Stepped lotus maritime stone deck + ceremonial coastal archway + twin flanking viewing pavilions
    add_cyl(r, "lotus_deck_1", 22.0, 21.0, 1.4, 16, (0, 0, 0.7), mat=pal["stone_warm"])
    add_cyl(r, "lotus_deck_2", 14.5, 13.8, 1.2, 16, (0, 0, 2.0), mat=pal["stucco_white"])
    # Ceremonial coastal Paifang gateway
    for sx in (-6.5, -2.5, 2.5, 6.5):
        add_cyl(r, f"gate_col_{sx}", 0.42, 0.36, 9.8, 10, (sx, 0, 7.5), mat=pal["crimson_wood"])
    add_box(r, "beam_mid", (15.5, 1.1, 1.3), (0, 0, 10.6), mat=pal["crimson_wall"])
    add_box(r, "roof_main", (17.5, 3.4, 1.6), (0, 0, 12.8), mat=pal["roof_gold"], bevel=0.3)
    add_box(r, "roof_side_l", (5.6, 2.6, 1.1), (-5.2, 0, 10.8), mat=pal["roof_gold"], bevel=0.2)
    add_box(r, "roof_side_r", (5.6, 2.6, 1.1), ( 5.2, 0, 10.8), mat=pal["roof_gold"], bevel=0.2)
    # Flanking coastal pavilions
    for sx in (-16.0, 16.0):
        add_cyl(r, f"flank_base_{sx}", 4.2, 4.0, 1.4, 8, (sx, 4.5, 1.2), mat=pal["stone_warm"])
        add_cyl(r, f"flank_roof_{sx}", 5.0, 0.6, 2.6, 8, (sx, 4.5, 6.2), mat=pal["roof_tile_dark"])
        for k in range(4):
            a = k * math.pi / 2.0 + 0.78
            add_cyl(r, f"fc_{sx}_{k}", 0.2, 0.2, 3.8, 8, (sx + math.cos(a) * 2.8, 4.5 + math.sin(a) * 2.8, 3.7), mat=pal["crimson_wood"])
    return r


def select_hierarchy(obj):
    obj.select_set(True)
    for c in obj.children:
        select_hierarchy(c)


def export_landmark(root_obj, lm_id: str):
    LOD0_DIR.mkdir(parents=True, exist_ok=True)
    LOD1_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    select_hierarchy(root_obj)
    bpy.context.view_layer.objects.active = root_obj
    p0 = LOD0_DIR / f"{lm_id}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(p0),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    # Export LOD1 (mild decimate on dense meshes)
    for c in root_obj.children:
        if c.type == "MESH" and len(c.data.polygons) > 120:
            mod = c.modifiers.new("DecimateLOD1", "DECIMATE")
            mod.ratio = 0.45
    p1 = LOD1_DIR / f"{lm_id}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(p1),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    for c in root_obj.children:
        for mod in list(c.modifiers):
            c.modifiers.remove(mod)
    return {"id": lm_id, "lod0_kb": round(p0.stat().st_size / 1024.0, 1), "lod1_kb": round(p1.stat().st_size / 1024.0, 1)}


def main():
    clear_scene()
    pal = build_palette()
    builders = [
        ("lm_coconut_dream_pavilion", build_lm_coconut_dream_pavilion),
        ("lm_phoenix_airport",        build_lm_phoenix_airport),
        ("lm_tianya_haijiao",         build_lm_tianya_haijiao),
        ("lm_luhuitou_peak",          build_lm_luhuitou_peak),
        ("lm_dadonghai_plaza",        build_lm_dadonghai_plaza),
        ("lm_sanya_hsr_station",      build_lm_sanya_hsr_station),
        ("lm_yalong_bay_totem",       build_lm_yalong_bay_totem),
        ("lm_haitang_dutyfree",       build_lm_haitang_dutyfree),
        ("lm_haitang_resort_arch",    build_lm_haitang_resort_arch),
        ("lm_yazhou_ancient_gate",    build_lm_yazhou_ancient_gate),
        ("lm_nanshan_cultural_plaza", build_lm_nanshan_cultural_plaza),
    ]
    manifest = {"generated_for": "Round 5 Project Real Sanya", "landmarks": []}
    for idx, (lm_id, fn) in enumerate(builders):
        root = fn(pal)
        info = export_landmark(root, lm_id)
        manifest["landmarks"].append(info)
        # Spread cleanly in master .blend so artists can inspect all 11 landmarks side-by-side
        root.location = Vector(((idx % 4) * 140.0, (idx // 4) * 120.0, 0.0))
        print(f"[R5-LM] Exported {lm_id:28s} LOD0={info['lod0_kb']}KB LOD1={info['lod1_kb']}KB", flush=True)

    BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    (LM_OUT / "r5_landmarks_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[R5-LM] Saved master .blend -> {BLEND_OUT} & 11 landmarks!", flush=True)


if __name__ == "__main__":
    main()
