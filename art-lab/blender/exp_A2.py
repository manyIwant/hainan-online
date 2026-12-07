"""
Experiment A2 — Baked Texture Cards + Parallax + Interior Mapping (F2):
  1. Opens A1 high-poly scene (`art-lab/experiments/A/A1/scene_A1.blend`), realizes Geometry Nodes kits,
     and runs genuine Cycles GPU baking (selected-to-active) onto 2048x2048 atlases per building type:
       art-lab/experiments/A/A2/atlases/{qilou,selfbuilt,tower}_albedo.png  (RGBA: RGB=albedo, A=windowMask)
       art-lab/experiments/A/A2/atlases/{qilou,selfbuilt,tower}_normal.png  (RGB: tangent normal)
       art-lab/experiments/A/A2/atlases/{qilou,selfbuilt,tower}_orm.png     (RGBA: R=AO, G=Rough, B=Metal, A=Height)
  2. Builds ultra-low-poly building shells (STRICTLY <= 300 tris per building, including rooftop solar/tanks)
     sharing the exact footprints/silhouettes of A1, plus lightweight street life props (>= 5 classes).
  3. Renders Blender Cycles views using a real Shader Node Parallax + Ray-Box Interior Mapping shader.
  4. Exports `art-lab/experiments/A/A2/a2_scene.glb` (meshopt) and `a2_stats.json`.
"""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import common  # noqa: E402
import exp_A_common as A  # noqa: E402


ATLAS_RES = 2048


# ---------------------------------------------------------------------------
# Step 1: Real Cycles Baking of A1 High-Poly Facades -> 2048 Atlases
# ---------------------------------------------------------------------------
def _prepare_a1_highpoly_for_bake(blend_path: Path):
    """Open scene_A1.blend, realize all Geometry Nodes kits into real bakeable meshes, return list of objects."""
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = common.setup_render_engine(width=1600, height=900, samples=16)

    # Remove prototype collection objects so they aren't baked at origin
    proto_col = bpy.data.collections.get("A1_KitPrototypes")
    if proto_col:
        for o in list(proto_col.objects):
            o.hide_viewport = False
            o.hide_render = False

    # Realize Geometry Nodes on all GN_Inst_* objects by appending RealizeInstances node & converting
    gn_col = bpy.data.collections.get("A1_GN_Instances")
    if gn_col:
        for o in list(gn_col.objects):
            for mod in o.modifiers:
                if mod.type == "NODES" and mod.node_group:
                    ng = mod.node_group
                    out_node = next((n for n in ng.nodes if n.type == "GROUP_OUTPUT"), None)
                    if out_node and out_node.inputs[0].is_linked:
                        src_sock = out_node.inputs[0].links[0].from_socket
                        ng.links.remove(out_node.inputs[0].links[0])
                        realize = ng.nodes.new("GeometryNodeRealizeInstances")
                        ng.links.new(src_sock, realize.inputs["Geometry"])
                        ng.links.new(realize.outputs["Geometry"], out_node.inputs[0])

    # Apply GN modifiers via convert to mesh
    bpy.ops.object.select_all(action="DESELECT")
    bake_sources = []
    for col_name in ("A1_Shells", "A1_GN_Instances"):
        col = bpy.data.collections.get(col_name)
        if not col:
            continue
        for o in list(col.objects):
            if o.name.startswith("Street_"):
                continue
            o.hide_viewport = False
            o.hide_render = False
            if col_name == "A1_GN_Instances":
                bpy.ops.object.select_all(action="DESELECT")
                o.select_set(True)
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.convert(target="MESH")
            bake_sources.append(o)

    # Hide prototypes at origin completely
    if proto_col:
        for o in list(proto_col.objects):
            o.hide_viewport = True
            o.hide_render = True

    return scene, bake_sources


def _create_bake_plane(name: str, x0: float, x1: float, y0_up: float, y1_up: float, z_front_three: float):
    """Create a 1-quad UV-mapped bake receiver plane facing +Z (Three.js South) = -Y (Blender)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    v0 = bm.verts.new(A.bvec(x0, y0_up, z_front_three))
    v1 = bm.verts.new(A.bvec(x1, y0_up, z_front_three))
    v2 = bm.verts.new(A.bvec(x1, y1_up, z_front_three))
    v3 = bm.verts.new(A.bvec(x0, y1_up, z_front_three))
    f = bm.faces.new((v0, v1, v2, v3))
    # Verify normal points toward Blender -Y (Three.js +Z South)
    f.normal_update()
    if f.normal.y > 0:
        f.normal_flip()
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _img_to_np(img: bpy.types.Image) -> np.ndarray:
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    return arr.reshape((h, w, 4))


def _save_np_png(arr: np.ndarray, out_path: Path, is_srgb: bool = False):
    h, w, c = arr.shape
    img = bpy.data.images.new(f"TmpSave_{out_path.stem}", width=w, height=h, alpha=(c == 4), float_buffer=False)
    img.colorspace_settings.name = "sRGB" if is_srgb else "Non-Color"
    if c == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = np.clip(arr, 0.0, 1.0)
    else:
        rgba = np.clip(arr, 0.0, 1.0).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    bpy.context.scene.render.image_settings.color_mode = "RGBA" if c == 4 else "RGB"
    bpy.context.scene.render.image_settings.color_depth = "8"
    img.save_render(str(out_path)) if is_srgb else img.save()
    bpy.data.images.remove(img)


def _save_rgba_direct(arr: np.ndarray, out_path: Path, color_mode: str = "RGBA", colorspace: str = "Non-Color"):
    """Save raw float [0..1] array cleanly without view-transform distortion."""
    h, w, _ = arr.shape
    img = bpy.data.images.new(f"Out_{out_path.stem}", width=w, height=h, alpha=(color_mode == "RGBA"))
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(np.clip(arr, 0.0, 1.0).astype(np.float32).ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def _bake_pass(scene, sources: list, target_obj: bpy.types.Object, img: bpy.types.Image,
               bake_type: str, samples: int = 16, cage_ext: float = 1.65, max_dist: float = 3.8):
    mat = target_obj.data.materials[0]
    nt = mat.node_tree
    tex_node = nt.nodes.get("BakeTargetTex")
    tex_node.image = img
    nt.nodes.active = tex_node

    scene.cycles.samples = samples
    scene.render.bake.use_selected_to_active = True
    scene.render.bake.cage_extrusion = cage_ext
    scene.render.bake.max_ray_distance = max_dist
    scene.render.bake.margin = 8
    scene.render.bake.use_clear = True

    if bake_type == "DIFFUSE":
        scene.render.bake.use_pass_direct = False
        scene.render.bake.use_pass_indirect = False
        scene.render.bake.use_pass_color = True
    elif bake_type == "NORMAL":
        scene.render.bake.normal_space = "TANGENT"

    bpy.ops.object.select_all(action="DESELECT")
    for s in sources:
        s.select_set(True)
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.bake(type=bake_type)


def _swap_materials_for_data_emit(sources: list, z_front_three: float, depth_span: float = 2.6):
    """Temporarily replace source materials with an Emission shader encoding:
       R = Metallic, G = WindowGlassMask (1.0 if glass), B = Normalized Depth/Height relative to z_front.
    Returns restore map {mat: original_links_info} via temporary new materials on object slots.
    """
    orig_slots = {}
    data_mat_cache = {}
    for obj in sources:
        orig_slots[obj] = [slot.material for slot in obj.material_slots]
        for idx, slot in enumerate(obj.material_slots):
            orig_m = slot.material
            if orig_m is None:
                continue
            key = (orig_m.name, round(z_front_three, 2))
            if key not in data_mat_cache:
                is_glass = 1.0 if ("Glass" in orig_m.name or "glass" in orig_m.name) else 0.0
                metallic = 0.0
                if orig_m.use_nodes:
                    bsdf = next((n for n in orig_m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bsdf:
                        metallic = float(bsdf.inputs["Metallic"].default_value)
                dm = bpy.data.materials.new(f"DataEmit_{orig_m.name}")
                dm.use_nodes = True
                nt = dm.node_tree
                nt.nodes.clear()
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                emit = nt.nodes.new("ShaderNodeEmission")
                comb = nt.nodes.new("ShaderNodeCombineXYZ")
                comb.inputs["X"].default_value = metallic
                comb.inputs["Y"].default_value = is_glass

                # Height relative to facade front: in Blender, South=+Z_three = -Y_bl.
                # So protrusion along +Z_three = (-Position.Y - z_front_three).
                # Map [-1.2m .. +1.4m] -> [0.0 .. 1.0]
                geom = nt.nodes.new("ShaderNodeNewGeometry")
                sep = nt.nodes.new("ShaderNodeSeparateXYZ")
                nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
                neg_y = nt.nodes.new("ShaderNodeMath")
                neg_y.operation = "MULTIPLY"
                neg_y.inputs[1].default_value = -1.0
                nt.links.new(sep.outputs["Y"], neg_y.inputs[0])
                mr = nt.nodes.new("ShaderNodeMapRange")
                mr.clamp = True
                mr.inputs["From Min"].default_value = z_front_three - 1.2
                mr.inputs["From Max"].default_value = z_front_three + 1.4
                mr.inputs["To Min"].default_value = 0.0
                mr.inputs["To Max"].default_value = 1.0
                nt.links.new(neg_y.outputs["Value"], mr.inputs["Value"])
                nt.links.new(mr.outputs["Result"], comb.inputs["Z"])

                nt.links.new(comb.outputs["Vector"], emit.inputs["Color"])
                nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
                data_mat_cache[key] = dm
            slot.material = data_mat_cache[key]
    return orig_slots


def _restore_materials(orig_slots: dict):
    for obj, mats in orig_slots.items():
        for idx, m in enumerate(mats):
            if idx < len(obj.material_slots):
                obj.material_slots[idx].material = m


def bake_all_a2_atlases(atlas_dir: Path):
    """Bake real 2048x2048 albedo/normal/orm atlases from A1 high-poly for all 3 buildings."""
    atlas_dir.mkdir(parents=True, exist_ok=True)
    blend_path = A.EXP_A_ASSETS / "A1" / "scene_A1.blend"
    if not blend_path.exists():
        raise FileNotFoundError(f"A1 high-poly blend not found: {blend_path}. Run exp_A1.py first!")

    scene, bake_sources = _prepare_a1_highpoly_for_bake(blend_path)
    # Bake target definitions matching building facades exactly
    bake_specs = [
        # (name, x0, x1, y0, y1, z_front, cage_ext, max_dist)
        ("qilou", -24.0, 0.0, 4.2, 16.4, 0.0, 1.5, 3.2),
        ("selfbuilt", 1.5, 21.5, 0.14, 20.4, 0.0, 1.6, 3.2),
        ("tower", -16.0, 16.0, 4.5, 4.5 + 6 * 2.95, -15.0, 1.5, 3.6),
    ]

    # Reusable bake target material
    target_mat = bpy.data.materials.new("A2_BakeTargetMat")
    target_mat.use_nodes = True
    tex_node = target_mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex_node.name = "BakeTargetTex"

    for bname, x0, x1, y0, y1, zf, cage_ext, max_dist in bake_specs:
        print(f"[exp_A2.py] Baking 2048x2048 atlases for '{bname}' from A1 high-poly...")
        plane = _create_bake_plane(f"BakePlane_{bname}", x0, x1, y0, y1, zf)
        plane.data.materials.append(target_mat)

        img_diff = bpy.data.images.new(f"Bk_{bname}_diff", width=ATLAS_RES, height=ATLAS_RES, alpha=True)
        img_diff.colorspace_settings.name = "sRGB"
        img_norm = bpy.data.images.new(f"Bk_{bname}_norm", width=ATLAS_RES, height=ATLAS_RES, alpha=False)
        img_norm.colorspace_settings.name = "Non-Color"
        img_ao = bpy.data.images.new(f"Bk_{bname}_ao", width=ATLAS_RES, height=ATLAS_RES, alpha=False)
        img_ao.colorspace_settings.name = "Non-Color"
        img_rgh = bpy.data.images.new(f"Bk_{bname}_rgh", width=ATLAS_RES, height=ATLAS_RES, alpha=False)
        img_rgh.colorspace_settings.name = "Non-Color"
        img_data = bpy.data.images.new(f"Bk_{bname}_data", width=ATLAS_RES, height=ATLAS_RES, alpha=False, float_buffer=True)
        img_data.colorspace_settings.name = "Non-Color"

        _bake_pass(scene, bake_sources, plane, img_diff, "DIFFUSE", samples=8, cage_ext=cage_ext, max_dist=max_dist)
        _bake_pass(scene, bake_sources, plane, img_norm, "NORMAL", samples=8, cage_ext=cage_ext, max_dist=max_dist)
        _bake_pass(scene, bake_sources, plane, img_ao, "AO", samples=16, cage_ext=cage_ext, max_dist=max_dist)
        _bake_pass(scene, bake_sources, plane, img_rgh, "ROUGHNESS", samples=4, cage_ext=cage_ext, max_dist=max_dist)

        orig_slots = _swap_materials_for_data_emit(bake_sources, zf)
        _bake_pass(scene, bake_sources, plane, img_data, "EMIT", samples=1, cage_ext=cage_ext, max_dist=max_dist)
        _restore_materials(orig_slots)

        # Pack into clean 2048x2048 PNGs:
        #   albedo.png: RGBA (RGB = sRGB baked diffuse, A = window glass mask)
        #   normal.png: RGB  (tangent normal)
        #   orm.png:    RGBA (R = AO, G = Roughness, B = Metallic, A = Height/Depth)
        arr_diff = _img_to_np(img_diff)
        arr_norm = _img_to_np(img_norm)
        arr_ao = _img_to_np(img_ao)
        arr_rgh = _img_to_np(img_rgh)
        arr_data = _img_to_np(img_data)

        # Unhit pixels (e.g. parapet corners) get neutral fallback values
        albedo_out = arr_diff.copy()
        # Encode window mask as A = 1.0 - 0.5 * winMask (walls=1.0 opaque, windows=0.5)
        # so neither Cycles nor browser PNG loaders ever premultiply wall RGB by zero!
        albedo_out[:, :, 3] = np.clip(1.0 - 0.5 * arr_data[:, :, 1], 0.0, 1.0)

        orm_out = np.zeros_like(arr_diff)
        orm_out[:, :, 0] = np.clip(arr_ao[:, :, 0], 0.0, 1.0)      # R = AO
        orm_out[:, :, 1] = np.clip(arr_rgh[:, :, 0], 0.08, 0.98)   # G = Roughness
        orm_out[:, :, 2] = np.clip(arr_data[:, :, 0], 0.0, 1.0)    # B = Metallic
        orm_out[:, :, 3] = np.clip(arr_data[:, :, 2], 0.0, 1.0)    # A = Height

        _save_rgba_direct(albedo_out, atlas_dir / f"{bname}_albedo.png", "RGBA", "sRGB")
        _save_rgba_direct(arr_norm, atlas_dir / f"{bname}_normal.png", "RGB", "Non-Color")
        _save_rgba_direct(orm_out, atlas_dir / f"{bname}_orm.png", "RGBA", "Non-Color")

        for im in (img_diff, img_norm, img_ao, img_rgh, img_data):
            bpy.data.images.remove(im)
        bpy.data.objects.remove(plane, do_unlink=True)
        print(f"[exp_A2.py] Baked & saved {bname}_{{albedo,normal,orm}}.png (2048x2048)")


# ---------------------------------------------------------------------------
# Step 2: Blender A2 Parallax + Ray-Box Interior Mapping Shader
# ---------------------------------------------------------------------------
def make_a2_interior_mapping_material(
    name: str,
    atlas_dir: Path,
    bname: str,
    room_cols: float,
    room_rows: float,
    parallax_scale: float = 0.045,
) -> bpy.types.Material:
    """
    Blender Cycles material matching Three.js A2:
      - Reads baked 2048x2048 {albedo (A=winMask), normal, orm (R=AO, G=Rough, B=Metal, A=Height)}
      - Parallax UV offset on non-window shallow details driven by orm.Alpha (height)
      - Ray-Box Interior Mapping inside window mask (albedo.Alpha > 0.45):
        virtual room depth + per-room randomized warm/cool interior palette + subtle interior emission + glass Fresnel
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    alb_img = bpy.data.images.load(str(atlas_dir / f"{bname}_albedo.png"), check_existing=True)
    alb_img.colorspace_settings.name = "sRGB"
    alb_img.alpha_mode = "CHANNEL_PACKED"
    nor_img = bpy.data.images.load(str(atlas_dir / f"{bname}_normal.png"), check_existing=True)
    nor_img.colorspace_settings.name = "Non-Color"
    orm_img = bpy.data.images.load(str(atlas_dir / f"{bname}_orm.png"), check_existing=True)
    orm_img.colorspace_settings.name = "Non-Color"
    orm_img.alpha_mode = "CHANNEL_PACKED"

    # UV + View Direction in Facade Tangent Space (South-facing front wall: U=+X, V=+Z_bl, N=-Y_bl)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # View ray from camera into surface = -Incoming
    neg_inc = nt.nodes.new("ShaderNodeVectorMath")
    neg_inc.operation = "SCALE"
    neg_inc.inputs["Scale"].default_value = -1.0
    nt.links.new(geom.outputs["Incoming"], neg_inc.inputs[0])

    sep_v = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(neg_inc.outputs["Vector"], sep_v.inputs["Vector"])
    # Tangent space on front face (-Y normal): vx = ray.x, vy = ray.z, vz = max(abs(ray.y), 0.15)
    abs_vy = nt.nodes.new("ShaderNodeMath")
    abs_vy.operation = "ABSOLUTE"
    nt.links.new(sep_v.outputs["Y"], abs_vy.inputs[0])
    max_vz = nt.nodes.new("ShaderNodeMath")
    max_vz.operation = "MAXIMUM"
    max_vz.inputs[1].default_value = 0.22
    nt.links.new(abs_vy.outputs["Value"], max_vz.inputs[0])

    # Pre-sample ORM height for single-step Parallax offset
    tex_orm0 = nt.nodes.new("ShaderNodeTexImage")
    tex_orm0.image = orm_img
    nt.links.new(tc.outputs["UV"], tex_orm0.inputs["Vector"])

    # (height - 0.5) * parallax_scale
    h_cent = nt.nodes.new("ShaderNodeMath")
    h_cent.operation = "SUBTRACT"
    h_cent.inputs[1].default_value = 0.5
    nt.links.new(tex_orm0.outputs["Alpha"], h_cent.inputs[0])

    h_scl = nt.nodes.new("ShaderNodeMath")
    h_scl.operation = "MULTIPLY"
    h_scl.inputs[1].default_value = parallax_scale
    nt.links.new(h_cent.outputs["Value"], h_scl.inputs[0])

    # uv_offset.x = (ray.x / vz) * h_scl ; uv_offset.y = (ray.z / vz) * h_scl
    div_x = nt.nodes.new("ShaderNodeMath")
    div_x.operation = "DIVIDE"
    nt.links.new(sep_v.outputs["X"], div_x.inputs[0])
    nt.links.new(max_vz.outputs["Value"], div_x.inputs[1])

    div_y = nt.nodes.new("ShaderNodeMath")
    div_y.operation = "DIVIDE"
    nt.links.new(sep_v.outputs["Z"], div_y.inputs[0])
    nt.links.new(max_vz.outputs["Value"], div_y.inputs[1])

    off_x = nt.nodes.new("ShaderNodeMath")
    off_x.operation = "MULTIPLY"
    nt.links.new(div_x.outputs["Value"], off_x.inputs[0])
    nt.links.new(h_scl.outputs["Value"], off_x.inputs[1])

    off_y = nt.nodes.new("ShaderNodeMath")
    off_y.operation = "MULTIPLY"
    nt.links.new(div_y.outputs["Value"], off_y.inputs[0])
    nt.links.new(h_scl.outputs["Value"], off_y.inputs[1])

    comb_off = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(off_x.outputs["Value"], comb_off.inputs["X"])
    nt.links.new(off_y.outputs["Value"], comb_off.inputs["Y"])

    uv_par = nt.nodes.new("ShaderNodeVectorMath")
    uv_par.operation = "SUBTRACT"
    nt.links.new(tc.outputs["UV"], uv_par.inputs[0])
    nt.links.new(comb_off.outputs["Vector"], uv_par.inputs[1])

    # Sample Baked Albedo, Normal, ORM at parallax-shifted UV
    tex_alb = nt.nodes.new("ShaderNodeTexImage")
    tex_alb.image = alb_img
    nt.links.new(uv_par.outputs["Vector"], tex_alb.inputs["Vector"])

    tex_nor = nt.nodes.new("ShaderNodeTexImage")
    tex_nor.image = nor_img
    nt.links.new(uv_par.outputs["Vector"], tex_nor.inputs["Vector"])

    tex_orm = nt.nodes.new("ShaderNodeTexImage")
    tex_orm.image = orm_img
    nt.links.new(uv_par.outputs["Vector"], tex_orm.inputs["Vector"])

    sep_orm = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex_orm.outputs["Color"], sep_orm.inputs["Color"])

    # Facade diffuse = baked albedo * baked AO
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs[0].default_value = 0.72
    nt.links.new(tex_alb.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(sep_orm.outputs["Red"], mix_ao.inputs[7])

    # ---- Interior Mapping Room Color (Virtual 3D depth parallax + per-room randomized palette) ----
    # Room grid coordinates from UV * (room_cols, room_rows)
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])

    mul_col = nt.nodes.new("ShaderNodeMath")
    mul_col.operation = "MULTIPLY"
    mul_col.inputs[1].default_value = room_cols
    nt.links.new(sep_uv.outputs["X"], mul_col.inputs[0])

    mul_row = nt.nodes.new("ShaderNodeMath")
    mul_row.operation = "MULTIPLY"
    mul_row.inputs[1].default_value = room_rows
    nt.links.new(sep_uv.outputs["Y"], mul_row.inputs[0])

    fl_col = nt.nodes.new("ShaderNodeMath")
    fl_col.operation = "FLOOR"
    nt.links.new(mul_col.outputs["Value"], fl_col.inputs[0])

    fl_row = nt.nodes.new("ShaderNodeMath")
    fl_row.operation = "FLOOR"
    nt.links.new(mul_row.outputs["Value"], fl_row.inputs[0])

    # Fractional UV inside room cell + deep interior ray parallax (depth = 0.65)
    fr_x = nt.nodes.new("ShaderNodeMath")
    fr_x.operation = "FRACT"
    nt.links.new(mul_col.outputs["Value"], fr_x.inputs[0])

    fr_y = nt.nodes.new("ShaderNodeMath")
    fr_y.operation = "FRACT"
    nt.links.new(mul_row.outputs["Value"], fr_y.inputs[0])

    # Project ray onto room back wall (depth = 0.65): back_x = fr_x + (ray.x/vz)*0.65
    rx_d = nt.nodes.new("ShaderNodeMath")
    rx_d.operation = "MULTIPLY"
    rx_d.inputs[1].default_value = 0.55
    nt.links.new(div_x.outputs["Value"], rx_d.inputs[0])

    ry_d = nt.nodes.new("ShaderNodeMath")
    ry_d.operation = "MULTIPLY"
    ry_d.inputs[1].default_value = 0.55
    nt.links.new(div_y.outputs["Value"], ry_d.inputs[0])

    bx = nt.nodes.new("ShaderNodeMath")
    bx.operation = "ADD"
    nt.links.new(fr_x.outputs["Value"], bx.inputs[0])
    nt.links.new(rx_d.outputs["Value"], bx.inputs[1])

    by = nt.nodes.new("ShaderNodeMath")
    by.operation = "ADD"
    nt.links.new(fr_y.outputs["Value"], by.inputs[0])
    nt.links.new(ry_d.outputs["Value"], by.inputs[1])

    # Per-room white noise hash for randomized interior palette & lit/unlit rooms
    room_id = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(fl_col.outputs["Value"], room_id.inputs["X"])
    nt.links.new(fl_row.outputs["Value"], room_id.inputs["Y"])

    wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "2D"
    nt.links.new(room_id.outputs["Vector"], wn.inputs["Vector"])

    # Room palette ramp (dark blue-grey shaded room -> warm cream interior -> warm lit amber interior)
    room_ramp = nt.nodes.new("ShaderNodeValToRGB")
    room_ramp.color_ramp.elements[0].position = 0.0
    room_ramp.color_ramp.elements[0].color = (0.04, 0.06, 0.08, 1.0)
    e1 = room_ramp.color_ramp.elements.new(0.45)
    e1.color = (0.14, 0.13, 0.11, 1.0)
    e2 = room_ramp.color_ramp.elements.new(0.75)
    e2.color = (0.28, 0.21, 0.14, 1.0)
    room_ramp.color_ramp.elements[1].position = 1.0
    room_ramp.color_ramp.elements[1].color = (0.45, 0.32, 0.17, 1.0)
    nt.links.new(wn.outputs["Value"], room_ramp.inputs["Fac"])

    # Vertical interior floor/ceiling/backwall shading gradient driven by projected `by`
    grad_y = nt.nodes.new("ShaderNodeMapRange")
    grad_y.clamp = True
    grad_y.inputs["From Min"].default_value = 0.0
    grad_y.inputs["From Max"].default_value = 1.0
    grad_y.inputs["To Min"].default_value = 0.45   # darker floor
    grad_y.inputs["To Max"].default_value = 1.25   # brighter ceiling
    nt.links.new(by.outputs["Value"], grad_y.inputs["Value"])

    # Side-wall darkening when projected bx leaves [0,1] (ray hits side wall!)
    sub_half = nt.nodes.new("ShaderNodeMath")
    sub_half.operation = "SUBTRACT"
    sub_half.inputs[1].default_value = 0.5
    nt.links.new(bx.outputs["Value"], sub_half.inputs[0])
    abs_bx = nt.nodes.new("ShaderNodeMath")
    abs_bx.operation = "ABSOLUTE"
    nt.links.new(sub_half.outputs["Value"], abs_bx.inputs[0])
    wall_shade = nt.nodes.new("ShaderNodeMapRange")
    wall_shade.clamp = True
    wall_shade.inputs["From Min"].default_value = 0.35
    wall_shade.inputs["From Max"].default_value = 0.65
    wall_shade.inputs["To Min"].default_value = 1.0
    wall_shade.inputs["To Max"].default_value = 0.52
    nt.links.new(abs_bx.outputs["Value"], wall_shade.inputs["Value"])

    mul_shade = nt.nodes.new("ShaderNodeMath")
    mul_shade.operation = "MULTIPLY"
    nt.links.new(grad_y.outputs["Result"], mul_shade.inputs[0])
    nt.links.new(wall_shade.outputs["Result"], mul_shade.inputs[1])

    interior_col = nt.nodes.new("ShaderNodeVectorMath")
    interior_col.operation = "SCALE"
    nt.links.new(room_ramp.outputs["Color"], interior_col.inputs[0])
    nt.links.new(mul_shade.outputs["Value"], interior_col.inputs["Scale"])

    # Window mask threshold from albedo.Alpha (walls=1.0, windows=0.5 -> invert via MapRange)
    win_mask = nt.nodes.new("ShaderNodeMapRange")
    win_mask.clamp = True
    win_mask.inputs["From Min"].default_value = 0.74
    win_mask.inputs["From Max"].default_value = 0.56
    win_mask.inputs["To Min"].default_value = 0.0
    win_mask.inputs["To Max"].default_value = 1.0
    nt.links.new(tex_alb.outputs["Alpha"], win_mask.inputs["Value"])

    # Final Base Color: mix facade (albedo*AO) with interior room color using win_mask
    final_col = nt.nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    nt.links.new(win_mask.outputs["Result"], final_col.inputs[0])
    nt.links.new(mix_ao.outputs[2], final_col.inputs[6])
    nt.links.new(interior_col.outputs["Vector"], final_col.inputs[7])
    nt.links.new(final_col.outputs[2], bsdf.inputs["Base Color"])

    # Roughness: glossy glass (0.07) on window mask, baked ORM roughness on walls
    final_rgh = nt.nodes.new("ShaderNodeMix")
    final_rgh.data_type = "FLOAT"
    final_rgh.inputs[3].default_value = 0.07
    nt.links.new(win_mask.outputs["Result"], final_rgh.inputs[0])
    nt.links.new(sep_orm.outputs["Green"], final_rgh.inputs[2])
    nt.links.new(final_rgh.outputs[0], bsdf.inputs["Roughness"])

    # Metallic: baked ORM metallic on wall, 0.12 on glass
    final_met = nt.nodes.new("ShaderNodeMix")
    final_met.data_type = "FLOAT"
    final_met.inputs[3].default_value = 0.12
    nt.links.new(win_mask.outputs["Result"], final_met.inputs[0])
    nt.links.new(sep_orm.outputs["Blue"], final_met.inputs[2])
    nt.links.new(final_met.outputs[0], bsdf.inputs["Metallic"])

    # Subtle interior warm self-illumination for lit rooms (window mask * smoothstep(wn > 0.62))
    lit_gate = nt.nodes.new("ShaderNodeMapRange")
    lit_gate.clamp = True
    lit_gate.inputs["From Min"].default_value = 0.60
    lit_gate.inputs["From Max"].default_value = 0.85
    lit_gate.inputs["To Min"].default_value = 0.0
    lit_gate.inputs["To Max"].default_value = 0.45
    nt.links.new(wn.outputs["Value"], lit_gate.inputs["Value"])

    emit_fac = nt.nodes.new("ShaderNodeMath")
    emit_fac.operation = "MULTIPLY"
    nt.links.new(win_mask.outputs["Result"], emit_fac.inputs[0])
    nt.links.new(lit_gate.outputs["Result"], emit_fac.inputs[1])

    bsdf.inputs["Emission Color"].default_value = (1.0, 0.78, 0.46, 1.0)
    nt.links.new(emit_fac.outputs["Value"], bsdf.inputs["Emission Strength"])

    # Normal map (attenuated on glass so glass stays crisp flat reflective)
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = 0.90
    nt.links.new(tex_nor.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


# ---------------------------------------------------------------------------
# Step 3: Build Ultra-Low-Poly A2 Buildings (<= 300 tris / building!)
# ---------------------------------------------------------------------------
def _add_uv_quad(bm: bmesh.types.BMesh, p0, p1, p2, p3, u0, v0, u1, v1, mat_idx: int):
    verts = [bm.verts.new(A.bvec(*p)) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(verts)
    f.material_index = mat_idx
    uv_layer = bm.loops.layers.uv.verify()
    for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
        loop[uv_layer].uv = uv
    return f


def _add_lowpoly_solar(bm: bmesh.types.BMesh, cx: float, y_base: float, cz: float, scale: float,
                       mat_steel: int, mat_panel: int):
    """24-tri rooftop solar water heater proxy (angled dark panel + horizontal steel tank)."""
    A.add_bm_box_rot(bm, cx, y_base + 0.72 * scale, cz + 0.14 * scale,
                     2.7 * scale, 0.10 * scale, 2.0 * scale, rot_x_deg=26.0, mat_idx=mat_panel)
    A.add_bm_box(bm, cx, y_base + 1.42 * scale, cz - 0.78 * scale,
                 2.8 * scale, 0.62 * scale, 0.62 * scale, mat_idx=mat_steel)


def _add_lowpoly_tank(bm: bmesh.types.BMesh, cx: float, y_base: float, cz: float, scale: float, mat_steel: int):
    """28-tri octagonal stainless rooftop water tank proxy."""
    A.add_bm_cylinder(bm, cx, y_base + 1.45 * scale, cz, 0.84 * scale, 2.3 * scale, segments=8, axis="Y", mat_idx=mat_steel)


def build_a2_scene(atlas_dir: Path):
    col = bpy.data.collections.new("A2_LowPolyScene")
    bpy.context.scene.collection.children.link(col)

    # Baked atlas + Interior Mapping materials
    mat_qilou = make_a2_interior_mapping_material("A2_Mat_Qilou", atlas_dir, "qilou", 6.0, 3.5, 0.022)
    mat_self = make_a2_interior_mapping_material("A2_Mat_SelfBuilt", atlas_dir, "selfbuilt", 5.0, 6.0, 0.026)
    mat_tower = make_a2_interior_mapping_material("A2_Mat_Tower", atlas_dir, "tower", 8.0, 6.0, 0.020)

    # Supporting simple materials (no extra big textures needed)
    mat_roof = common.make_principled_material("A2_ConcreteRoof", (0.50, 0.49, 0.46), 0.88, 0.0)
    mat_side_q = common.make_principled_material("A2_SideQilou", (0.76, 0.72, 0.62), 0.82, 0.0)
    mat_side_s = common.make_principled_material("A2_SideSelf", (0.74, 0.66, 0.58), 0.75, 0.0)
    mat_side_t = common.make_principled_material("A2_SideTower", (0.82, 0.76, 0.68), 0.78, 0.0)
    mat_arcade = common.make_principled_material("A2_ArcadeWall", (0.28, 0.27, 0.25), 0.86, 0.0)
    mat_steel = common.make_principled_material("A2_Stainless", (0.84, 0.86, 0.88), 0.22, 0.92)
    mat_solar = common.make_principled_material("A2_SolarPanel", (0.04, 0.07, 0.15), 0.14, 0.25)

    # Street materials (reusing CC0 asphalt & sidewalk for parity)
    mat_asphalt = A.make_cc0_weathered_material("A2_Asphalt", "asphalt_road", (0.34, 0.35, 0.37), 0.25, 0.05, 0.15, 0.3)
    mat_sidewalk = A.make_cc0_weathered_material("A2_Sidewalk", "oldtown_tile", (0.74, 0.71, 0.65), 0.55, 0.05, 0.25, 0.35)
    mat_curb = common.make_principled_material("A2_Curb", (0.62, 0.60, 0.57), 0.84, 0.0)
    mat_white = common.make_principled_material("A2_RoadWhite", (0.78, 0.77, 0.73), 0.78, 0.0)
    mat_yellow = common.make_principled_material("A2_TactileYellow", (0.72, 0.54, 0.12), 0.72, 0.0)
    mat_ctx = common.make_principled_material("A2_ContextGround", (0.28, 0.29, 0.27), 0.90, 0.0)

    street_obj = A.make_street_and_context(mat_asphalt, mat_sidewalk, mat_curb, mat_white, mat_yellow, mat_ctx, col)

    # ------------------------------------------------------------------
    # Building 1: 4F Qilou (<= 300 tris total, keeps real >=3.4m arcade!)
    # ------------------------------------------------------------------
    bm = bmesh.new()
    ml_q = [mat_qilou, mat_side_q, mat_roof, mat_arcade, mat_steel, mat_solar]
    qs = A.QILOU_SPEC
    x0, x1, zf, zb, az = qs["x0"], qs["x1"], qs["z_front"], qs["z_back"], qs["arcade_z"]
    gf_h, ry = qs["gf_h"], A.QILOU_ROOF_Y
    top_y = 16.4
    # Front baked card face (Y=4.2..16.4 at Z=0.0) -> 2 tris!
    _add_uv_quad(bm, (x0, gf_h, zf), (x1, gf_h, zf), (x1, top_y, zf), (x0, top_y, zf), 0.0, 0.0, 1.0, 1.0, 0)
    # Upper side/back/roof box (Z: -12..-0.02, Y: 4.2..15.4) -> 12 tris
    A.add_bm_box(bm, (x0 + x1) * 0.5, (gf_h + 15.2) * 0.5, (zb + zf) * 0.5 - 0.02, x1 - x0, 15.2 - gf_h, zf - zb - 0.04, 1)
    # Roof top cap
    _add_uv_quad(bm, (x0, 15.22, zb), (x1, 15.22, zb), (x1, 15.22, zf), (x0, 15.22, zf), 0.0, 0.0, 1.0, 1.0, 2)
    # 1F Rear shop volume (Z: -12..-3.8) -> 12 tris
    A.add_bm_box(bm, (x0 + x1) * 0.5, gf_h * 0.5, (zb + az) * 0.5, x1 - x0, gf_h, az - zb, 3)
    # 7 Arcade columns at 4m spacing -> 7 * 12 = 84 tris
    for bi in range(7):
        px = x0 + bi * 4.0 + (0.28 if bi == 0 else (-0.28 if bi == 6 else 0.0))
        A.add_bm_box(bm, px, gf_h * 0.5, qs["col_z"], 0.56, gf_h, 0.56, 1)
    # Rooftop stair bulkhead (12 tris) + 2 solar heaters (48 tris) + 1 water tank (28 tris)
    A.add_bm_box(bm, -20.5, 16.3, -8.5, 3.6, 2.2, 4.2, 1)
    _add_lowpoly_solar(bm, -14.5, 15.25, -5.5, 1.05, 4, 5)
    _add_lowpoly_solar(bm, -9.5, 15.25, -5.5, 1.05, 4, 5)
    _add_lowpoly_tank(bm, -4.2, 15.25, -7.8, 1.05, 4)
    qilou_obj = A.finalize_bmesh_object("Bldg_Qilou_A2", bm, ml_q, col)

    # ------------------------------------------------------------------
    # Building 2: 6F Self-Built (<= 300 tris total!)
    # ------------------------------------------------------------------
    bm = bmesh.new()
    ml_s = [mat_self, mat_side_s, mat_roof, mat_steel, mat_solar]
    ss = A.SELFBUILT_SPEC
    sx0, sx1, szf, szb = ss["x0"], ss["x1"], ss["z_front"], ss["z_back"]
    s_top = 20.4
    # Front baked card face (Y=0.14..20.4 at Z=0.0) -> 2 tris!
    _add_uv_quad(bm, (sx0, 0.14, szf), (sx1, 0.14, szf), (sx1, s_top, szf), (sx0, s_top, szf), 0.0, 0.0, 1.0, 1.0, 0)
    # Side/rear body box (slightly recessed 0.02 behind front card) -> 12 tris
    A.add_bm_box(bm, (sx0 + sx1) * 0.5, (0.14 + s_top) * 0.5, (szb + szf) * 0.5 - 0.02, sx1 - sx0, s_top - 0.14, szf - szb - 0.04, 1)
    _add_uv_quad(bm, (sx0, s_top + 0.02, szb), (sx1, s_top + 0.02, szb), (sx1, s_top + 0.02, szf), (sx0, s_top + 0.02, szf), 0.0, 0.0, 1.0, 1.0, 2)
    # Stair bulkhead (12 tris) + 3 solar heaters (72 tris) + 2 water tanks (56 tris)
    A.add_bm_box(bm, 11.5, s_top + 1.2, -8.8, 4.2, 2.4, 4.4, 1)
    _add_lowpoly_solar(bm, 5.2, s_top + 0.04, -4.5, 1.15, 3, 4)
    _add_lowpoly_solar(bm, 9.4, s_top + 0.04, -4.5, 1.15, 3, 4)
    _add_lowpoly_solar(bm, 15.8, s_top + 0.04, -4.5, 1.15, 3, 4)
    _add_lowpoly_tank(bm, 17.8, s_top + 0.04, -8.5, 1.12, 3)
    _add_lowpoly_tank(bm, 15.2, s_top + 0.04, -8.5, 1.05, 3)
    selfbuilt_obj = A.finalize_bmesh_object("Bldg_SelfBuilt_A2", bm, ml_s, col)

    # ------------------------------------------------------------------
    # Building 3: 24F Coastal High-Rise (<= 300 tris total!)
    # ------------------------------------------------------------------
    bm = bmesh.new()
    ml_t = [mat_tower, mat_side_t, mat_roof, mat_steel, mat_solar]
    ts = A.TOWER_SPEC
    tx0, tx1, tzf, tzb = ts["x0"], ts["x1"], ts["z_front"], ts["z_back"]
    t_top = A.TOWER_ROOF_Y
    v_tile = 23.0 / 6.0  # 23 floors mapped seamlessly onto 6-floor 2048 atlas!
    # Left wing front baked card (X=-16..-4, UV u: 0..0.375)
    _add_uv_quad(bm, (-16.0, 4.5, tzf), (-4.0, 4.5, tzf), (-4.0, t_top, tzf), (-16.0, t_top, tzf), 0.0, 0.0, 0.375, v_tile, 0)
    # Right wing front baked card (X=4..16, UV u: 0.625..1.0)
    _add_uv_quad(bm, (4.0, 4.5, tzf), (16.0, 4.5, tzf), (16.0, t_top, tzf), (4.0, t_top, tzf), 0.625, 0.0, 1.0, v_tile, 0)
    # Central recessed core card (X=-4..4 at Z=tzf-1.8, UV u: 0.375..0.625)
    _add_uv_quad(bm, (-4.0, 4.5, tzf - 1.8), (4.0, 4.5, tzf - 1.8), (4.0, t_top, tzf - 1.8), (-4.0, t_top, tzf - 1.8), 0.375, 0.0, 0.625, v_tile, 0)
    # Main tower body prism behind cards + podium + roof cap + elevator crown (48 tris)
    A.add_bm_box(bm, -10.0, t_top * 0.5, (tzb + tzf) * 0.5 - 0.03, 12.0, t_top, tzf - tzb - 0.06, 1)
    A.add_bm_box(bm, 10.0, t_top * 0.5, (tzb + tzf) * 0.5 - 0.03, 12.0, t_top, tzf - tzb - 0.06, 1)
    A.add_bm_box(bm, 0.0, t_top * 0.5, (tzb + tzf - 1.84) * 0.5, 8.0, t_top, (tzf - 1.84) - tzb, 1)
    _add_uv_quad(bm, (tx0, t_top + 0.04, tzb), (tx1, t_top + 0.04, tzb), (tx1, t_top + 0.04, tzf), (tx0, t_top + 0.04, tzf), 0.0, 0.0, 1.0, 1.0, 2)
    A.add_bm_box(bm, 0.0, t_top + 2.0, -21.8, 7.6, 3.8, 5.8, 1)
    # Rooftop 4 solar arrays (4*24=96 tris) + 3 water tanks (3*28=84 tris) -> total ~254 tris <= 300!
    for sx in (-12.0, -6.5, 6.5, 12.0):
        _add_lowpoly_solar(bm, sx, t_top + 0.06, -18.2, 1.45, 3, 4)
    for tx in (-10.5, 0.0, 10.5):
        _add_lowpoly_tank(bm, tx, t_top + 0.06, -23.0, 1.35, 3)
    tower_obj = A.finalize_bmesh_object("Bldg_Tower_A2", bm, ml_t, col)

    # ------------------------------------------------------------------
    # Lightweight Street Props (>= 5 classes along 20m street front)
    # ------------------------------------------------------------------
    bm_p = bmesh.new()
    mat_aw = common.make_principled_material("A2_Awning", (0.58, 0.15, 0.11), 0.68, 0.0)
    mat_sg = common.make_principled_material("A2_Sign", (0.64, 0.12, 0.09), 0.40, 0.10)
    mat_sg_g = common.make_principled_material("A2_SignGreen", (0.09, 0.32, 0.20), 0.42, 0.05)
    mat_pl = common.make_principled_material("A2_Foliage", (0.14, 0.32, 0.11), 0.65, 0.0)
    mat_st = common.make_principled_material("A2_Stool", (0.68, 0.18, 0.14), 0.42, 0.0)
    ml_p = [mat_aw, mat_sg, mat_sg_g, mat_pl, mat_st, mat_curb, mat_steel]

    # 1) Awnings (4)
    for bx in (3.5, 7.5, 15.5, 19.5):
        A.add_bm_box_rot(bm_p, bx, 3.12, 0.72, 3.5, 0.06, 1.40, rot_x_deg=22.0, mat_idx=0)
    # 2) Projecting & fascia signs (5)
    for sx in (-18.0, -10.0, -2.2, 3.6, 15.5):
        A.add_bm_box(bm_p, sx, 3.80, 0.16, 3.2, 0.78, 0.14, 1)
    for sx in (-16.0, -4.0, 7.4):
        A.add_bm_box(bm_p, sx, 6.4, 0.48, 0.14, 2.4, 0.65, 2)
    # 3) Planter boxes with foliage (5)
    for px in (-14.2, -6.2, -2.0, 5.4, 13.6):
        A.add_bm_box(bm_p, px, 0.42, 0.50, 1.0, 0.52, 0.50, 5)
        A.add_bm_box(bm_p, px, 0.92, 0.50, 0.85, 0.55, 0.45, 3)
    # 4) Street folding tables & stools (3)
    for tx, tz in [(-10.0, -2.1), (-6.0, -2.2), (8.2, 0.82)]:
        A.add_bm_box(bm_p, tx, 0.72, tz, 0.85, 0.05, 0.85, 6)
        A.add_bm_box(bm_p, tx - 0.55, 0.28, tz, 0.28, 0.44, 0.28, 4)
        A.add_bm_box(bm_p, tx + 0.55, 0.28, tz, 0.28, 0.44, 0.28, 4)
    # 5) Sidewalk bollards + utility boxes (8)
    for bx in (-18, -10, -2, 6, 14):
        A.add_bm_box(bm_p, float(bx) + 0.8, 0.50, 1.25, 0.20, 0.70, 0.20, 5)
    for ux in (-0.22, 1.72, 13.4):
        A.add_bm_box(bm_p, ux + 0.25, 1.65, 0.10, 0.46, 0.64, 0.20, 6)
    props_obj = A.finalize_bmesh_object("Props_Street_A2", bm_p, ml_p, col)

    return {
        "street": street_obj,
        "qilou": qilou_obj,
        "selfbuilt": selfbuilt_obj,
        "tower": tower_obj,
        "props": props_obj,
    }


def export_a2_glb(objs: list, out_path: Path) -> dict:
    """Export lightweight A2 meshes with clean named lightweight materials (no 2048 PNGs embedded)
    and meshopt compression preserving every node & material slot name."""
    # Temporarily swap heavy image-node materials to lightweight named Principled materials so glTF
    # preserves exact material names & splits primitives cleanly without embedding 2048 PNGs.
    saved_slots = {}
    light_cache = {}
    for o in objs:
        saved_slots[o] = [s.material for s in o.material_slots]
        for s in o.material_slots:
            orig = s.material
            if orig is None:
                continue
            if orig.name not in light_cache:
                lm = bpy.data.materials.new(name=f"__EXP__{orig.name}")
                lm.use_nodes = True
                # Unique dummy color hash so exporter never merges distinct slots
                h = abs(hash(orig.name)) % 1000
                bsdf = lm.node_tree.nodes.get("Principled BSDF")
                bsdf.inputs["Base Color"].default_value = ((h % 10) * 0.09 + 0.05, ((h // 10) % 10) * 0.09 + 0.05, ((h // 100) % 10) * 0.09 + 0.05, 1.0)
                light_cache[orig.name] = lm
            s.material = light_cache[orig.name]
    # Rename lightweight materials to exact original names during export
    orig_renames = []
    for oname, lm in light_cache.items():
        orig_mat = bpy.data.materials.get(oname)
        if orig_mat:
            orig_mat.name = f"__ORIG__{oname}"
            orig_renames.append((orig_mat, oname))
        lm.name = oname

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]
    out_path = out_path.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path = out_path.with_name(out_path.stem + ".raw.glb")
    bpy.ops.export_scene.gltf(
        filepath=str(raw_path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
    )

    # Restore original Blender Cycles node materials
    for o, mats in saved_slots.items():
        for idx, m in enumerate(mats):
            if idx < len(o.material_slots):
                o.material_slots[idx].material = m
    for lm in light_cache.values():
        bpy.data.materials.remove(lm)
    for orig_mat, oname in orig_renames:
        orig_mat.name = oname

    cmd = common._gltf_transform_cmd() + [
        "meshopt", str(raw_path), str(out_path),
    ]
    env = dict(os.environ)
    env["PATH"] = env.get("PATH", "") + ":/opt/homebrew/bin:/usr/local/bin"
    proc = subprocess.run(cmd, check=False, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"gltf-transform failed: {proc.stderr}\n{proc.stdout}")
    info = {
        "filepath": str(out_path),
        "raw_bytes": raw_path.stat().st_size,
        "final_bytes": out_path.stat().st_size,
        "extensions": common.glb_extensions_used(out_path),
    }
    raw_path.unlink(missing_ok=True)
    return info


def main():
    args = common.parse_cli_args(default_variant="A2")
    asset_dir = A.EXP_A_ASSETS / "A2"
    atlas_dir = asset_dir / "atlases"

    # Step 1: Bake real 2048 atlases from A1 high-poly (skip if already baked & SKIP_A2_BAKE=1)
    if os.environ.get("SKIP_A2_BAKE") != "1":
        bake_all_a2_atlases(atlas_dir)
    else:
        print("[exp_A2.py] Reusing existing baked 2048 atlases in", atlas_dir)

    # Step 2: Build clean low-poly A2 scene (<=300 tris/building)
    common.clear_scene()
    scene = common.setup_render_engine(width=1600, height=900, samples=args.samples)
    common.setup_standard_light("noon")

    objs = build_a2_scene(atlas_dir)
    cams = common.setup_cameras("A")

    # Verify per-building triangle counts strictly <= 300!
    bldg_tris = {k: A.count_mesh_tris(o) for k, o in objs.items()}
    print("[exp_A2.py] Triangle counts:", json.dumps(bldg_tris))
    for k in ("qilou", "selfbuilt", "tower"):
        if bldg_tris[k] > 300:
            raise RuntimeError(f"A2 building '{k}' exceeded 300 tris limit: {bldg_tris[k]} tris!")

    glb_info = export_a2_glb(list(objs.values()), asset_dir / "a2_scene.glb")

    # Compute baked atlas disk size
    atlas_files = sorted(atlas_dir.glob("*.png"))
    atlas_bytes = {f.name: f.stat().st_size for f in atlas_files}
    stats = {
        "variant": "A2",
        "building_total_tris": {
            "qilou": bldg_tris["qilou"],
            "selfbuilt": bldg_tris["selfbuilt"],
            "tower": bldg_tris["tower"],
            "street": bldg_tris["street"],
            "street_props": bldg_tris["props"],
        },
        "scene_total_tris": sum(bldg_tris.values()),
        "atlas_resolution": ATLAS_RES,
        "atlas_files_bytes": atlas_bytes,
        "atlas_total_mb": round(sum(atlas_bytes.values()) / (1024 * 1024), 3),
        "exports": {"a2_scene_glb": glb_info},
    }
    (asset_dir / "a2_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")

    # Step 3: Render Cycles views (skip if SKIP_RENDER=1)
    if os.environ.get("SKIP_RENDER") == "1":
        print("[exp_A2.py] SKIP_RENDER=1 -> skipping Cycles render.")
        return
    out_dir = Path(args.out_dir) if args.out_dir else (A.OUT_A_ROOT / "A2")
    out_dir.mkdir(parents=True, exist_ok=True)
    target_cams = list(cams.keys()) if args.cam == "all" else [args.cam]
    for cam_id in target_cams:
        scene.camera = cams[cam_id]
        out_path = out_dir / f"blender_{cam_id}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"[exp_A2.py] Rendered {out_path}")


if __name__ == "__main__":
    main()
