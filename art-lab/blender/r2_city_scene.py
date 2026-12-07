#!/usr/bin/env python3
"""
Round 2 Stage R2.2 — Master Blender 5.2.3 LTS City Slice Builder & Offline Cycles Parity Renderer.
Builds the complete 400m x 300m Sanya Bay vertical slice + outer urban context + Phoenix Island
from single-source-of-truth art-lab/round2/data/ and art-lab/round2/assets/:
  - Saves art-lab/round2/blender/sanya_r2_slice.blend
  - Renders 4 Cycles Metal GPU (64 samples + OIDN + AgX/None) offline parity shots to
    art-lab/out/round2/blender/blender_{walk_street,walk_coast,drive_boulevard,aerial_slice}.png

Must run through art-lab/tools/lock.sh.
"""
import json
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
import r2_flora_kit as fk  # noqa: E402

R2_DIR = common.ART_LAB_ROOT / "round2"
DATA_DIR = R2_DIR / "data"
TEX_DIR = R2_DIR / "assets" / "textures"
V1_TEX_DIR = common.REPO_ROOT / "assets" / "textures"
EXP_B_DIR = common.ART_LAB_ROOT / "experiments" / "B" / "assets"
EXP_D_DIR = common.ART_LAB_ROOT / "experiments" / "D" / "assets"
OUT_BLENDER = common.ART_LAB_ROOT / "out" / "round2" / "blender"
BLEND_OUT = R2_DIR / "blender" / "sanya_r2_slice.blend"


def three_pt_to_bl(pt):
    return Vector((float(pt[0]), float(-pt[2]), float(pt[1])))


def make_cc0_mat(name: str, folder: str, uv_scale: float = 0.25, tint=(1.0, 1.0, 1.0), rough_bias: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])

    # Use Generated/Box projection via UV or Object coords
    base_dir = V1_TEX_DIR / folder
    alb = nt.nodes.new("ShaderNodeTexImage")
    alb.projection = "BOX"
    alb.projection_blend = 0.2
    alb.image = fk.load_img(base_dir / "albedo.jpg", "sRGB")
    nt.links.new(mapping.outputs["Vector"], alb.inputs["Vector"])

    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    mul.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(alb.outputs["Color"], mul.inputs[6])
    nt.links.new(mul.outputs[2], bsdf.inputs["Base Color"])

    r_path = base_dir / "roughness.jpg"
    if r_path.exists():
        rtex = nt.nodes.new("ShaderNodeTexImage")
        rtex.projection = "BOX"
        rtex.image = fk.load_img(r_path, "Non-Color")
        nt.links.new(mapping.outputs["Vector"], rtex.inputs["Vector"])
        if abs(rough_bias) > 0.01:
            add = nt.nodes.new("ShaderNodeMath")
            add.operation = "ADD"
            add.use_clamp = True
            add.inputs[1].default_value = rough_bias
            nt.links.new(rtex.outputs["Color"], add.inputs[0])
            nt.links.new(add.outputs["Value"], bsdf.inputs["Roughness"])
        else:
            nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])

    n_path = base_dir / "normal.jpg"
    if n_path.exists():
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.projection = "BOX"
        ntex.image = fk.load_img(n_path, "Non-Color")
        nt.links.new(mapping.outputs["Vector"], ntex.inputs["Vector"])
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = 0.65
        nt.links.new(ntex.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_water_mat():
    mat = bpy.data.materials.new(name="Mat_R2_SanyaSea")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.24, 0.30, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.07
    bsdf.inputs["IOR"].default_value = 1.333

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.55
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.06
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_terrain_mesh(terrain_data: dict, sand_mat, grass_mat):
    """Build smooth terrain grid from terrain_and_sdf.json (core + macro)."""
    core = terrain_data["grids"]["core"]
    xs = core["xs"]
    zs = core["zs"]
    hs = core["heights"]
    sdfs = core["sdf"]

    bm = bmesh.new()
    verts = []
    for j, z in enumerate(zs):
        row = []
        for i, x in enumerate(xs):
            # Blender: X=x, Y=-z, Z=h
            v = bm.verts.new((x, -z, hs[j][i]))
            row.append(v)
        verts.append(row)

    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            f.smooth = True
            avg_sdf = 0.25 * (sdfs[j][i] + sdfs[j][i + 1] + sdfs[j + 1][i + 1] + sdfs[j + 1][i])
            f.material_index = 0 if avg_sdf < 18.5 else 1

    mesh = bpy.data.meshes.new("R2_CoreTerrain")
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new("R2_CoreTerrain", mesh)
    obj.data.materials.append(sand_mat)
    obj.data.materials.append(grass_mat)
    bpy.context.scene.collection.objects.link(obj)

    # Macro distant hills (Luhuitou)
    macro = terrain_data["grids"]["macro"]
    mxs, mzs, mhs = macro["xs"], macro["zs"], macro["heights"]
    bm2 = bmesh.new()
    mv = []
    for j, z in enumerate(mzs):
        row = []
        for i, x in enumerate(mxs):
            h = mhs[j][i]
            # Drop macro inside core rectangle so core high-res mesh dominates cleanly
            if -135 <= x <= 375 and -555 <= z <= -145:
                h = min(h, 0.5)
            row.append(bm2.verts.new((x, -z, h)))
        mv.append(row)
    for j in range(len(mzs) - 1):
        for i in range(len(mxs) - 1):
            f = bm2.faces.new((mv[j][i], mv[j][i + 1], mv[j + 1][i + 1], mv[j + 1][i]))
            f.smooth = True
    mesh2 = bpy.data.meshes.new("R2_MacroTerrain")
    bm2.to_mesh(mesh2); bm2.free()
    obj2 = bpy.data.objects.new("R2_MacroTerrain", mesh2)
    obj2.data.materials.append(grass_mat)
    bpy.context.scene.collection.objects.link(obj2)

    # Sea plane
    bpy.ops.mesh.primitive_plane_add(size=8000.0, location=(-600.0, 200.0, 0.0))
    sea = bpy.context.active_object
    sea.name = "R2_SouthChinaSea"
    sea.data.materials.append(make_water_mat())


def build_roads_and_boardwalk(manifest: dict, asphalt_mat, sidewalk_mat, wood_mat):
    bm_road = bmesh.new()
    bm_sw = bmesh.new()
    for r in manifest["roads"]:
        pts = r["points_xz"]
        hw = r["width_m"] * 0.5
        sw = r["sidewalk_m"]
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            dx, dz = bx - ax, bz - az
            seg = math.hypot(dx, dz)
            if seg < 0.2:
                continue
            nx, nz = -dz / seg, dx / seg
            # Road asphalt quad at Z=2.01
            v0 = bm_road.verts.new((ax - nx * hw, -(az - nz * hw), 2.02))
            v1 = bm_road.verts.new((ax + nx * hw, -(az + nz * hw), 2.02))
            v2 = bm_road.verts.new((bx + nx * hw, -(bz + nz * hw), 2.02))
            v3 = bm_road.verts.new((bx - nx * hw, -(bz - nz * hw), 2.02))
            bm_road.faces.new((v0, v1, v2, v3))

            # Left & right raised sidewalks at Z=2.14
            for side in (-1.0, 1.0):
                i0 = hw
                i1 = hw + sw
                va = bm_sw.verts.new((ax + nx * side * i0, -(az + nz * side * i0), 2.14))
                vb = bm_sw.verts.new((ax + nx * side * i1, -(az + nz * side * i1), 2.14))
                vc = bm_sw.verts.new((bx + nx * side * i1, -(bz + nz * side * i1), 2.14))
                vd = bm_sw.verts.new((bx + nx * side * i0, -(bz + nz * side * i0), 2.14))
                bm_sw.faces.new((va, vb, vc, vd) if side > 0 else (vd, vc, vb, va))

    mr = bpy.data.meshes.new("R2_Roads")
    bm_road.to_mesh(mr); bm_road.free()
    oroad = bpy.data.objects.new("R2_Roads", mr)
    oroad.data.materials.append(asphalt_mat)
    bpy.context.scene.collection.objects.link(oroad)

    msw = bpy.data.meshes.new("R2_Sidewalks")
    bm_sw.to_mesh(msw); bm_sw.free()
    osw = bpy.data.objects.new("R2_Sidewalks", msw)
    osw.data.materials.append(sidewalk_mat)
    bpy.context.scene.collection.objects.link(osw)

    # Timber coastal boardwalk
    bpts = manifest["boardwalk_pts"]
    bm_bw = bmesh.new()
    for i in range(len(bpts) - 1):
        ax, ay, az = bpts[i]
        bx, by, bz = bpts[i + 1]
        dx, dz = bx - ax, bz - az
        seg = max(1e-5, math.hypot(dx, dz))
        nx, nz = -dz / seg, dx / seg
        hw = 1.65
        v0 = bm_bw.verts.new((ax - nx * hw, -(az - nz * hw), ay))
        v1 = bm_bw.verts.new((ax + nx * hw, -(az + nz * hw), ay))
        v2 = bm_bw.verts.new((bx + nx * hw, -(bz + nz * hw), by))
        v3 = bm_bw.verts.new((bx - nx * hw, -(bz - nz * hw), by))
        bm_bw.faces.new((v0, v1, v2, v3))
    mbw = bpy.data.meshes.new("R2_Boardwalk")
    bm_bw.to_mesh(mbw); bm_bw.free()
    obw = bpy.data.objects.new("R2_Boardwalk", mbw)
    obw.data.materials.append(wood_mat)
    bpy.context.scene.collection.objects.link(obw)


def build_buildings(manifest: dict, wall_mats: dict, sign_mat, shop_mat, glass_mat):
    """Build detailed LOD0 core buildings (with Qilou colonnades, balconies, signs, shopfronts) + outer boxes."""
    bm_walls = {k: bmesh.new() for k in wall_mats}
    bm_glass = bmesh.new()
    bm_signs = bmesh.new()
    bm_shops = bmesh.new()
    uv_signs = bm_signs.loops.layers.uv.verify()
    uv_shops = bm_shops.loops.layers.uv.verify()

    for ch in manifest["chunks"]:
        cdata = json.loads((DATA_DIR / ch["file"]).read_text(encoding="utf-8"))
        for b in cdata["buildings"]:
            rng = random.Random(b["seed"])
            pal = b["palette"]
            bm_w = bm_walls.get(pal, bm_walls["cream_stucco"])
            base_z = b["base_y"]
            h = b["height_m"]
            cx, cz = b["center_xz"]
            bl_cx, bl_cy = cx, -cz

            if not b["is_core"]:
                # Outer building footprint extrusion
                fp = b["footprint_xz"]
                bot = [bm_w.verts.new((p[0], -p[1], base_z)) for p in fp]
                top = [bm_w.verts.new((p[0], -p[1], base_z + h)) for p in fp]
                n = len(fp)
                for i in range(n):
                    ni = (i + 1) % n
                    bm_w.faces.new((bot[i], bot[ni], top[ni], top[i]))
                bm_w.faces.new(top)
                continue

            # Core building: OBB oriented detailed multi-story construction
            maj = max(6.0, b["major_m"])
            min_w = max(5.0, b["minor_m"])
            ang = b["angle_rad"]
            # Local -> Blender XY: rotate around Z by +ang
            rot = Matrix.Rotation(ang, 4, "Z")
            trans = Matrix.Translation((bl_cx, bl_cy, base_z)) @ rot

            def box_to_bm(bm, lx, ly, lz, sx, sy, sz):
                m = trans @ Matrix.Translation((lx, ly, lz)) @ Matrix.Diagonal((sx, sy, sz, 1))
                bmesh.ops.create_cube(bm, size=1.0, matrix=m)

            floors = max(2, b["floors"])
            fh = h / floors

            # Ground floor Qilou arcade or recessed shopfront
            if b["has_qilou"]:
                arcade_d = min(3.1, min_w * 0.28)
                # Recessed ground core
                box_to_bm(bm_w, 0, -arcade_d * 0.5, fh * 0.5, maj, min_w - arcade_d, fh)
                # Front colonnade piers along +Y and -Y sides? Put Qilou arcade on the road-facing +Y/+X perimeter
                n_bays = max(2, int(maj / 4.2))
                for k in range(n_bays + 1):
                    px = -maj * 0.5 + 0.35 + (k / n_bays) * (maj - 0.7)
                    box_to_bm(bm_w, px, min_w * 0.5 - 0.3, fh * 0.5, 0.52, 0.52, fh)
                # Upper massing full depth
                box_to_bm(bm_w, 0, 0, fh + (h - fh) * 0.5, maj, min_w, h - fh)
            else:
                box_to_bm(bm_w, 0, 0, h * 0.5, maj, min_w, h)

            # Parapet rim
            box_to_bm(bm_w, 0, 0, h + 0.35, maj + 0.2, min_w + 0.2, 0.7)

            # Floor ledge bands & cantilevered balconies / recessed glass windows
            for fl in range(1, floors):
                fz = fl * fh
                box_to_bm(bm_w, 0, 0, fz, maj + 0.35, min_w + 0.35, 0.22)
                # Recessed window strip on long faces
                if fl >= 1:
                    box_to_bm(bm_glass, 0, min_w * 0.5 + 0.02, fz + fh * 0.52, maj * 0.82, 0.06, fh * 0.50)
                    box_to_bm(bm_glass, 0, -min_w * 0.5 - 0.02, fz + fh * 0.52, maj * 0.82, 0.06, fh * 0.50)
                    if fl % 2 == 1 or b["archetype"] == "seaview_tower":
                        box_to_bm(bm_w, 0, min_w * 0.5 + 0.45, fz + 0.15, maj * 0.72, 0.9, 0.16)

            # Chinese Shopfront & Horizontal Lightbox Sign on ground floor (+Y & -Y faces)
            if b["has_shopfront"]:
                for side_s in (-1.0, 1.0):
                    sy_shop = (min_w * 0.5 - (3.0 if (b["has_qilou"] and side_s > 0) else 0.0)) * side_s
                    sy_sign = min_w * 0.5 * side_s + 0.16 * side_s
                    n_shops = max(1, min(4, int(maj / 4.8)))
                    bay_w = (maj - 0.8) / n_shops
                    for s_i in range(n_shops):
                        sx = -maj * 0.5 + 0.4 + (s_i + 0.5) * bay_w
                        # Shopfront quad
                        sf_idx = rng.randint(0, 11)
                        sc, sr = sf_idx % 4, sf_idx // 4
                        u0, u1 = sc * 0.25, (sc + 1) * 0.25
                        v0, v1 = 1.0 - (sr + 1) / 3.0, 1.0 - sr / 3.0
                        sw_q = bay_w * 0.88
                        sh_q = min(3.1, fh * 0.88)
                        pts_l = [
                            Vector((sx - sw_q * 0.5, sy_shop + 0.04 * side_s, 0.05)),
                            Vector((sx + sw_q * 0.5, sy_shop + 0.04 * side_s, 0.05)),
                            Vector((sx + sw_q * 0.5, sy_shop + 0.04 * side_s, 0.05 + sh_q)),
                            Vector((sx - sw_q * 0.5, sy_shop + 0.04 * side_s, 0.05 + sh_q)),
                        ]
                        if side_s < 0:
                            pts_l = [pts_l[1], pts_l[0], pts_l[3], pts_l[2]]
                        vs = [bm_shops.verts.new(trans @ p) for p in pts_l]
                        f_sh = bm_shops.faces.new(vs)
                        for lp, uv in zip(f_sh.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                            lp[uv_shops].uv = uv

                        # Horizontal Chinese lightbox sign above arcade/shopfront
                        sg_idx = rng.randint(0, 15)
                        gc, gr = sg_idx % 4, sg_idx // 4
                        su0, su1 = gc * 0.25, (gc + 1) * 0.25
                        sv0, sv1 = 1.0 - (gr + 1) * 0.125, 1.0 - gr * 0.125
                        sgn_w = min(3.6, bay_w * 0.84)
                        sgn_h = 0.95
                        sz_bot = max(2.8, fh - 0.25)
                        pts_s = [
                            Vector((sx - sgn_w * 0.5, sy_sign, sz_bot)),
                            Vector((sx + sgn_w * 0.5, sy_sign, sz_bot)),
                            Vector((sx + sgn_w * 0.5, sy_sign, sz_bot + sgn_h)),
                            Vector((sx - sgn_w * 0.5, sy_sign, sz_bot + sgn_h)),
                        ]
                        if side_s < 0:
                            pts_s = [pts_s[1], pts_s[0], pts_s[3], pts_s[2]]
                        vsg = [bm_signs.verts.new(trans @ p) for p in pts_s]
                        f_sg = bm_signs.faces.new(vsg)
                        for lp, uv in zip(f_sg.loops, [(su0, sv0), (su1, sv0), (su1, sv1), (su0, sv1)]):
                            lp[uv_signs].uv = uv

    for k, bm in bm_walls.items():
        m = bpy.data.meshes.new(f"R2_Bld_{k}")
        bm.to_mesh(m); bm.free()
        o = bpy.data.objects.new(f"R2_Bld_{k}", m)
        o.data.materials.append(wall_mats[k])
        bpy.context.scene.collection.objects.link(o)

    for name, bm, mat in [("R2_Bld_Glass", bm_glass, glass_mat), ("R2_Signs", bm_signs, sign_mat), ("R2_Shops", bm_shops, shop_mat)]:
        m = bpy.data.meshes.new(name)
        bm.to_mesh(m); bm.free()
        o = bpy.data.objects.new(name, m)
        o.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(o)


def import_and_instance_glbs(manifest: dict):
    """Link/import GLB prototypes once and instance them across all flora/furniture + Phoenix Island."""
    # 1. Import Phoenix Island D1/D3 assets in world coordinates
    for glb_name in ["phoenix_towers_d1.glb", "phoenix_island_env.glb", "phoenix_bridge.glb"]:
        p = EXP_D_DIR / glb_name
        if p.exists():
            bpy.ops.import_scene.gltf(filepath=str(p))

    # 2. Import flora & urban GLB prototypes into hidden prototype collection and instance
    proto_col = bpy.data.collections.new("R2_Prototypes")
    bpy.context.scene.collection.children.link(proto_col)
    proto_col.hide_render = True
    proto_col.hide_viewport = True

    def load_proto(path: Path, mat_overrides: dict = None) -> list:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        added = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        for o in added:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            proto_col.objects.link(o)
            if mat_overrides:
                for idx, m in enumerate(list(o.data.materials)):
                    for key_sub, rep_mat in mat_overrides.items():
                        if key_sub in m.name:
                            o.data.materials[idx] = rep_mat
        return added

    bark_mat = fk.make_pbr_mat("Mat_BL_Bark", TEX_DIR / "banyan_bark_albedo.png", TEX_DIR / "banyan_bark_normal.png", 0.86)
    banyan_l = fk.make_alpha_card_mat("Mat_BL_BanyanLeaf", TEX_DIR / "banyan_leaf_cluster_albedo.png", TEX_DIR / "banyan_leaf_cluster_normal.png")
    term_l = fk.make_alpha_card_mat("Mat_BL_TermLeaf", TEX_DIR / "terminalia_leaf_cluster_albedo.png", TEX_DIR / "terminalia_leaf_cluster_normal.png")
    shrub_m = fk.make_alpha_card_mat("Mat_BL_Shrub", TEX_DIR / "shrub_fern_bougainvillea_albedo.png", TEX_DIR / "shrub_fern_bougainvillea_normal.png")
    palm_trunk_m = fk.make_pbr_mat("Mat_BL_PalmTrunk", EXP_B_DIR / "textures" / "palm_trunk_albedo.png", EXP_B_DIR / "textures" / "palm_trunk_normal.png", 0.78)
    palm_frond_m = fk.make_alpha_card_mat("Mat_BL_PalmFrond", EXP_B_DIR / "textures" / "palm_frond_albedo.png", EXP_B_DIR / "textures" / "palm_frond_normal.png")

    protos = {}
    for i in range(1, 9):
        protos[f"palm_{i}"] = load_proto(EXP_B_DIR / "glb" / f"palm_hero_0{i}.glb", {"Trunk": palm_trunk_m, "Frond": palm_frond_m, "Coconut": bark_mat})
    for i in range(1, 4):
        protos[f"banyan_{i}"] = load_proto(R2_DIR / "assets" / "glb" / "flora" / f"r2_banyan_0{i}.glb", {"Bark": bark_mat, "BanyanLeaf": banyan_l})
        protos[f"terminalia_{i}"] = load_proto(R2_DIR / "assets" / "glb" / "flora" / f"r2_terminalia_0{i}.glb", {"Bark": bark_mat, "TerminaliaLeaf": term_l})
    protos["fern_1"] = load_proto(R2_DIR / "assets" / "glb" / "flora" / "r2_shrub_fern.glb", {"Shrub": shrub_m})
    protos["bougainvillea_1"] = load_proto(R2_DIR / "assets" / "glb" / "flora" / "r2_shrub_bougainvillea.glb", {"Shrub": shrub_m})
    protos["planter_1"] = load_proto(R2_DIR / "assets" / "glb" / "flora" / "r2_planter_qilou.glb", {"Shrub": shrub_m})
    protos["tree_pit"] = load_proto(R2_DIR / "assets" / "glb" / "flora" / "r2_tree_pit.glb")

    for k, fname in [
        ("street_lamp", EXP_B_DIR / "glb" / "street_lamp.glb"),
        ("bollard", EXP_B_DIR / "glb" / "coastal_bollard.glb"),
        ("traffic_light", R2_DIR / "assets" / "glb" / "urban" / "r2_traffic_light.glb"),
        ("bus_shelter", R2_DIR / "assets" / "glb" / "urban" / "r2_bus_shelter.glb"),
        ("bench", R2_DIR / "assets" / "glb" / "urban" / "r2_bench.glb"),
        ("trash_bin", R2_DIR / "assets" / "glb" / "urban" / "r2_trash_bin.glb"),
        ("scooter", R2_DIR / "assets" / "glb" / "urban" / "r2_scooter.glb"),
        ("sedan", R2_DIR / "assets" / "glb" / "urban" / "r2_sedan.glb"),
        ("beach_umbrella", R2_DIR / "assets" / "glb" / "urban" / "r2_beach_umbrella.glb"),
        ("lifeguard_post", R2_DIR / "assets" / "glb" / "urban" / "r2_lifeguard_post.glb"),
    ]:
        protos[k] = load_proto(fname)

    inst_col = bpy.data.collections.new("R2_Instances")
    bpy.context.scene.collection.children.link(inst_col)

    def place_proto(key: str, pos, yaw: float, scale: float = 1.0):
        bl_pos = three_pt_to_bl(pos)
        for p_obj in protos.get(key, []):
            inst = bpy.data.objects.new(f"Inst_{key}", p_obj.data)
            inst.location = bl_pos
            inst.rotation_euler = (0.0, 0.0, yaw)
            inst.scale = (scale, scale, scale)
            inst_col.objects.link(inst)

    for fl in manifest["flora"]:
        key = f"{fl['kind']}_{fl['variant']}"
        place_proto(key, fl["pos"], fl["yaw"], fl["scale"])
        if fl.get("tree_pit"):
            place_proto("tree_pit", fl["pos"], fl["yaw"], 1.0)

    for fu in manifest["furniture"]:
        place_proto(fu["kind"], fu["pos"], fu["yaw"], 1.0)


def main():
    OUT_BLENDER.mkdir(parents=True, exist_ok=True)
    common.clear_scene()
    scene = common.setup_render_engine(1600, 900, samples=64)

    manifest = json.loads((DATA_DIR / "city_manifest.json").read_text(encoding="utf-8"))
    terrain_data = json.loads((DATA_DIR / "terrain_and_sdf.json").read_text(encoding="utf-8"))

    sand_mat = make_cc0_mat("Mat_R2_Sand", "coastal_sand", 0.18)
    grass_mat = make_cc0_mat("Mat_R2_Grass", "tropical_grass", 0.16, tint=(0.82, 0.86, 0.72))
    asphalt_mat = make_cc0_mat("Mat_R2_Asphalt", "asphalt_road", 0.22)
    sidewalk_mat = make_cc0_mat("Mat_R2_Sidewalk", "weathered_concrete", 0.35, tint=(0.98, 0.94, 0.86))
    wood_mat = make_cc0_mat("Mat_R2_Boardwalk", "boardwalk_wood", 0.35)

    wall_mats = {
        "cream_stucco": make_cc0_mat("Mat_R2_Cream", "tropical_plaster", 0.20, tint=(0.94, 0.90, 0.82)),
        "warm_coral_plaster": make_cc0_mat("Mat_R2_Coral", "tropical_plaster", 0.20, tint=(0.92, 0.78, 0.68)),
        "ochre_oldtown": make_cc0_mat("Mat_R2_Ochre", "oldtown_tile", 0.24, tint=(0.92, 0.84, 0.72)),
        "weathered_tile": make_cc0_mat("Mat_R2_Tile", "oldtown_tile", 0.24, tint=(0.86, 0.84, 0.80)),
        "coastal_offwhite": make_cc0_mat("Mat_R2_Offwhite", "weathered_concrete", 0.18, tint=(0.96, 0.96, 0.94)),
    }
    sign_mat = fk.make_pbr_mat("Mat_R2_Signs", TEX_DIR / "signage_atlas_albedo.png", roughness=0.32)
    shop_mat = fk.make_pbr_mat("Mat_R2_Shops", TEX_DIR / "storefront_atlas_albedo.png", roughness=0.45)
    glass_mat = fk.make_pbr_mat("Mat_R2_BldGlass", None, None, roughness=0.08, base_tint=(0.06, 0.14, 0.22))

    build_terrain_mesh(terrain_data, sand_mat, grass_mat)
    build_roads_and_boardwalk(manifest, asphalt_mat, sidewalk_mat, wood_mat)
    build_buildings(manifest, wall_mats, sign_mat, shop_mat, glass_mat)
    import_and_instance_glbs(manifest)

    common.setup_standard_light("noon")
    cam_cfg = common.load_camera_config("R2")

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    print(f"[r2_city_scene.py] Saved master blend -> {BLEND_OUT}")

    for cname in ["walk_street", "walk_coast", "drive_boulevard", "aerial_slice"]:
        cam = common.create_camera_from_spec(cname, cam_cfg["cameras"][cname])
        scene.camera = cam
        out_png = OUT_BLENDER / f"blender_{cname}.png"
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"[r2_city_scene.py] Rendered {out_png}")


if __name__ == "__main__":
    main()
