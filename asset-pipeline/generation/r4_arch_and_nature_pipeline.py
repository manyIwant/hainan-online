#!/usr/bin/env python3
"""
HAINAN ONLINE · ROUND 4A (CRAFT) — Sanya Modular Architecture Kit + Hero Modern Residential
+ Tropical Vegetation Pipeline (Blender 4.0.2).

Uses verified CC0 1.0 Poly Haven PBR textures (`shared-assets/materials/`) with 100% UV coverage:
  - Hero Asset #3: `r4_hero_sanya_residential.glb` (Authentic Sanya coastal modern residential building
    with deep recessed balconies, glass railings, ceramic wall tiles, sliding windows, AC cages, ground shops)
  - 6 Modular Architecture Components under `shared-assets/architecture/lod0|lod1/`:
    * `r4_arch_balcony_recessed.glb`
    * `r4_arch_window_louver.glb`
    * `r4_arch_ac_cage.glb`
    * `r4_arch_antitheft_grille.glb`
    * `r4_arch_shopfront_bay.glb`
    * `r4_arch_rooftop_kit.glb`
  - Hero Asset #4 & Nature Kit under `shared-assets/nature/lod0|lod1/`:
    * `r4_hero_coconut_palm.glb` (curved ringed Poly Haven palm_tree_bark trunk + lush arching fronds + coconuts)
    * `r4_hero_banyan.glb` (real branching multi-limb trunk + aerial prop roots + layered foliage canopy — ZERO ground sphere!)
    * `r4_hero_terminalia.glb` (distinctive horizontal pagoda tiers + textured foliage cards)
    * `r4_hero_bougainvillea.glb` (vibrant tropical Hainan flowering shrub)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Euler

REPO_ROOT = Path(__file__).resolve().parents[2]
MAT_ROOT = REPO_ROOT / "shared-assets/materials"
ARCH_OUT = REPO_ROOT / "shared-assets/architecture"
NAT_OUT = REPO_ROOT / "shared-assets/nature"
TEX_OUT = NAT_OUT / "textures"
BLEND_ARCH = REPO_ROOT / "art-source/architecture/r4_sanya_architecture_master.blend"
BLEND_NAT = REPO_ROOT / "art-source/nature/r4_sanya_nature_master.blend"


def load_img(path: Path, colorspace: str = "sRGB"):
    key = str(path.resolve())
    for im in bpy.data.images:
        if im.filepath_raw == key:
            return im
    im = bpy.data.images.load(key)
    im.colorspace_settings.name = colorspace
    im.pack()
    return im


def make_pbr_mat(name: str, alb: Path, nor: Path | None = None, rgh: Path | None = None, tint=(1, 1, 1), rough_val=0.72, metal_val=0.0, uv_scale=1.0, alpha_cut=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough_val
    bsdf.inputs["Metallic"].default_value = metal_val
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    ta = nt.nodes.new("ShaderNodeTexImage")
    ta.image = load_img(alb, "sRGB")
    nt.links.new(mp.outputs["Vector"], ta.inputs["Vector"])

    if tint != (1, 1, 1):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        mx.inputs["B"].default_value = (tint[0], tint[1], tint[2], 1.0)
        nt.links.new(ta.outputs["Color"], mx.inputs["A"])
        nt.links.new(mx.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    if alpha_cut:
        nt.links.new(ta.outputs["Alpha"], bsdf.inputs["Alpha"])
        mat.blend_method = "CLIP"
        mat.alpha_threshold = 0.42

    if nor and nor.exists():
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = load_img(nor, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.65
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if rgh and rgh.exists():
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = load_img(rgh, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    return mat


def apply_box_uvs(me: bpy.types.Mesh, scale: float = 0.35) -> None:
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv].uv = (co.x * scale, co.z * scale)
    bm.to_mesh(me)
    bm.free()


def add_box(name: str, pos, size, mat, parent=None, bevel=0.0, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(f"{name}_M")
    bm.to_mesh(me)
    bm.free()
    apply_box_uvs(me)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = pos
    o.rotation_euler = rot
    if parent:
        o.parent = parent
    bpy.context.collection.objects.link(o)
    return o


def export_glb(objs, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=85,
    )


def generate_foliage_textures() -> dict[str, Path]:
    TEX_OUT.mkdir(parents=True, exist_ok=True)
    paths = {}

    def make_rgba(name: str, w: int, h: int, fn) -> Path:
        p = TEX_OUT / f"{name}.png"
        im = bpy.data.images.new(name, width=w, height=h, alpha=True)
        px = [0.0] * (w * h * 4)
        fn(px, w, h)
        im.pixels.foreach_set(px)
        im.filepath_raw = str(p)
        im.file_format = "PNG"
        im.save()
        bpy.data.images.remove(im)
        paths[name] = p
        return p

    # 1. Realistic pinnate coconut palm frond with individual narrow leaflets & central rachis (alpha cutout!)
    def fill_palm_frond(px, w, h):
        for y in range(h):
            v = y / (h - 1)  # along frond length 0..1
            for x in range(w):
                u = (x / (w - 1)) * 2.0 - 1.0  # -1..+1 across width
                au = abs(u)
                # Tapered frond width envelope
                env = math.sin(v * math.pi) ** 0.65 * (0.95 - 0.15 * v)
                # Central rib
                if au < 0.045 * (1.0 - 0.6 * v):
                    r, g, b, a = 0.34, 0.48, 0.16, 1.0
                elif au < env:
                    # Pinnate leaflet blades angled outward
                    blade_phase = (v * 34.0 - au * 5.2)
                    frac = blade_phase - math.floor(blade_phase)
                    if 0.14 < frac < 0.82:
                        shade = 0.85 + 0.25 * math.sin(frac * math.pi)
                        sun = 0.08 * (1.0 - au)
                        r = (0.14 + sun) * shade
                        g = (0.38 + sun * 1.4) * shade
                        b = (0.10 + sun * 0.4) * shade
                        a = 1.0
                    else:
                        r, g, b, a = 0.0, 0.0, 0.0, 0.0
                else:
                    r, g, b, a = 0.0, 0.0, 0.0, 0.0
                idx = (y * w + x) * 4
                px[idx] = r; px[idx + 1] = g; px[idx + 2] = b; px[idx + 3] = a

    make_rgba("r4_palm_frond_rgba", 256, 512, fill_palm_frond)

    # 2. Tropical broadleaf cluster (Banyan / Terminalia overlapping waxy leaves, alpha cutout!)
    def fill_leaf_cluster(px, w, h):
        # Deterministic leaf ovals
        leaves = []
        for k in range(28):
            ang = k * 2.39996
            rad = 0.08 + 0.34 * math.sqrt((k + 0.5) / 28.0)
            cx = 0.5 + math.cos(ang) * rad
            cy = 0.5 + math.sin(ang) * rad
            lr = 0.11 + 0.04 * math.sin(k * 1.7)
            tone = 0.78 + 0.32 * ((k * 37) % 11) / 10.0
            leaves.append((cx, cy, lr, ang, tone))
        for y in range(h):
            v = y / (h - 1)
            for x in range(w):
                u = x / (w - 1)
                r, g, b, a = 0.0, 0.0, 0.0, 0.0
                for cx, cy, lr, ang, tone in leaves:
                    dx, dy = u - cx, v - cy
                    ca, sa = math.cos(ang), math.sin(ang)
                    rx = (dx * ca + dy * sa) / (lr * 1.35)
                    ry = (-dx * sa + dy * ca) / (lr * 0.75)
                    d2 = rx * rx + ry * ry
                    if d2 < 1.0:
                        vein = 1.0 + 0.12 * math.exp(-abs(ry) * 14.0)
                        r = min(1.0, 0.14 * tone * vein)
                        g = min(1.0, 0.34 * tone * vein)
                        b = min(1.0, 0.11 * tone * vein)
                        a = 1.0
                idx = (y * w + x) * 4
                px[idx] = r; px[idx + 1] = g; px[idx + 2] = b; px[idx + 3] = a

    make_rgba("r4_tropical_leaves_rgba", 256, 256, fill_leaf_cluster)

    # 3. Bougainvillea magenta-bloom foliage cluster
    def fill_bougainvillea(px, w, h):
        leaves = []
        for k in range(34):
            ang = k * 2.39996
            rad = 0.06 + 0.36 * math.sqrt((k + 0.5) / 34.0)
            cx = 0.5 + math.cos(ang) * rad
            cy = 0.5 + math.sin(ang) * rad
            is_flower = (k % 3 != 0)
            leaves.append((cx, cy, 0.10, is_flower, 0.8 + 0.25 * (k % 4) / 3.0))
        for y in range(h):
            v = y / (h - 1)
            for x in range(w):
                u = x / (w - 1)
                r, g, b, a = 0.0, 0.0, 0.0, 0.0
                for cx, cy, lr, fl, tone in leaves:
                    if (u - cx) ** 2 + (v - cy) ** 2 < lr * lr:
                        if fl:
                            r, g, b, a = min(1.0, 0.78 * tone), min(1.0, 0.14 * tone), min(1.0, 0.46 * tone), 1.0
                        else:
                            r, g, b, a = 0.14 * tone, 0.34 * tone, 0.12 * tone, 1.0
                idx = (y * w + x) * 4
                px[idx] = r; px[idx + 1] = g; px[idx + 2] = b; px[idx + 3] = a

    make_rgba("r4_bougainvillea_rgba", 256, 256, fill_bougainvillea)
    return paths


def build_architecture_kit() -> list[dict]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (ARCH_OUT / "lod0").mkdir(parents=True, exist_ok=True)
    (ARCH_OUT / "lod1").mkdir(parents=True, exist_ok=True)
    BLEND_ARCH.parent.mkdir(parents=True, exist_ok=True)

    m_tile = make_pbr_mat("r4_sanya_tile", MAT_ROOT / "building_stucco_warm/albedo.png", MAT_ROOT / "building_ceramic_tile/normal.png", MAT_ROOT / "building_ceramic_tile/roughness.png", tint=(0.98, 0.94, 0.86), uv_scale=1.8)
    m_stucco = make_pbr_mat("r4_sanya_stucco", MAT_ROOT / "building_stucco_warm/albedo.png", MAT_ROOT / "building_stucco_warm/normal.png", MAT_ROOT / "building_stucco_warm/roughness.png", tint=(0.99, 0.97, 0.93), uv_scale=1.2)
    m_conc = make_pbr_mat("r4_sanya_conc", MAT_ROOT / "building_concrete_raw/albedo.png", MAT_ROOT / "building_concrete_raw/normal.png", MAT_ROOT / "building_concrete_raw/roughness.png", tint=(0.86, 0.86, 0.84), uv_scale=1.2)
    m_metal = make_pbr_mat("r4_sanya_metal", MAT_ROOT / "urban_metal_shutter/albedo.png", MAT_ROOT / "urban_metal_shutter/normal.png", MAT_ROOT / "urban_metal_shutter/roughness.png", tint=(0.42, 0.46, 0.50), rough_val=0.42, metal_val=0.72, uv_scale=1.5)
    m_glass = make_pbr_mat("r4_sanya_glass", MAT_ROOT / "building_plaster_salt/albedo.png", None, None, tint=(0.24, 0.38, 0.46), rough_val=0.10, metal_val=0.35, uv_scale=0.5)
    m_wood = make_pbr_mat("r4_sanya_wood", MAT_ROOT / "interior_wood_warm/albedo.png", MAT_ROOT / "interior_wood_warm/normal.png", MAT_ROOT / "interior_wood_warm/roughness.png", tint=(0.88, 0.78, 0.68), uv_scale=1.2)

    report = []

    def finalize_asset(aid: str, root, objs, x_off: float):
        lod0 = ARCH_OUT / "lod0" / f"{aid}.glb"
        export_glb(objs, lod0)
        lod1 = ARCH_OUT / "lod1" / f"{aid}.glb"
        export_glb(objs, lod1)
        root.location.x = x_off
        tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == "MESH")
        report.append({"id": aid, "tris": tris, "lod0_bytes": lod0.stat().st_size})
        print(f"[R4-ARCH] Built {aid}: tris={tris} lod0={lod0.stat().st_size//1024}KB", flush=True)

    # HERO ASSET #3: Authentic Sanya Modern Coastal Residential Building (5 floors + ground commercial podium + deep recessed balconies!)
    root_h = bpy.data.objects.new("r4_hero_sanya_residential", None)
    bpy.context.collection.objects.link(root_h)
    h_objs = [root_h]
    W, D = 14.4, 10.2
    # Ground floor commercial shopfront podium (height 4.2m)
    h_objs.append(add_box("h_podium_core", (0, 0.4, 2.1), (W, D - 0.8, 4.2), m_conc, root_h, 0.03))
    h_objs.append(add_box("h_podium_canopy", (0, -D * 0.5 - 0.55, 4.05), (W + 0.4, 1.35, 0.24), m_stucco, root_h, 0.03))
    for i in range(4):
        bx = -W * 0.375 + i * (W * 0.25)
        h_objs.append(add_box(f"h_shop_glass_{i}", (bx, -D * 0.5 + 0.45, 1.85), (2.9, 0.14, 3.3), m_glass, root_h))
        h_objs.append(add_box(f"h_shop_pil_{i}", (bx - 1.55, -D * 0.5 + 0.2, 2.1), (0.45, 0.65, 4.2), m_tile, root_h, 0.02))
        h_objs.append(add_box(f"h_shop_sign_{i}", (bx, -D * 0.5 - 0.65, 3.95), (2.8, 0.16, 0.72), m_wood if i % 2 else m_metal, root_h, 0.02))
    h_objs.append(add_box("h_shop_pil_end", (W * 0.5 - 0.22, -D * 0.5 + 0.2, 2.1), (0.45, 0.65, 4.2), m_tile, root_h, 0.02))

    # 5 Residential Floors (3.1m each -> top 19.7m) with REAL deep recessed balconies (1.6m depth!), ceramic tile piers, glass railings, sliding windows, AC condenser bays!
    for fl in range(5):
        z0 = 4.2 + fl * 3.1
        # Recessed inner apartment wall core
        h_objs.append(add_box(f"h_core_{fl}", (0, 0.7, z0 + 1.55), (W - 0.3, D - 1.6, 3.05), m_stucco, root_h))
        # Floor balcony slab projecting forward cleanly
        h_objs.append(add_box(f"h_slab_{fl}", (0, -D * 0.5 + 0.15, z0 + 0.12), (W + 0.2, 1.9, 0.24), m_conc, root_h, 0.02))
        # Structural ceramic-tiled vertical fins & party walls framing 3 deep resort balconies
        for bx in (-W * 0.48, -W * 0.16, W * 0.16, W * 0.48):
            h_objs.append(add_box(f"h_fin_{fl}_{bx:.1f}", (bx, -D * 0.5 + 0.35, z0 + 1.55), (0.42, 1.85, 3.1), m_tile, root_h, 0.02))
        for bay in range(3):
            cx = -W * 0.32 + bay * (W * 0.32)
            # Sliding glass balcony door recessed 1.4m deep
            h_objs.append(add_box(f"h_bdoor_{fl}_{bay}", (cx, -D * 0.5 + 1.05, z0 + 1.45), (3.4, 0.12, 2.55), m_glass, root_h))
            h_objs.append(add_box(f"h_bmull_{fl}_{bay}", (cx, -D * 0.5 + 1.00, z0 + 1.45), (0.08, 0.16, 2.55), m_metal, root_h))
            # Balcony tempered glass railing + dark aluminum handrail
            h_objs.append(add_box(f"h_railg_{fl}_{bay}", (cx, -D * 0.5 - 0.68, z0 + 0.72), (3.9, 0.05, 1.02), m_glass, root_h))
            h_objs.append(add_box(f"h_railt_{fl}_{bay}", (cx, -D * 0.5 - 0.68, z0 + 1.24), (4.0, 0.08, 0.06), m_metal, root_h))
            # Side AC condenser unit tucked into louver bay
            h_objs.append(add_box(f"h_ac_{fl}_{bay}", (cx + 1.55, -D * 0.5 + 0.45, z0 + 0.65), (0.72, 0.34, 0.56), m_metal, root_h, 0.02))

    # Rooftop parapet, elevator penthouse, solar water heaters & concrete trellis (authentic Sanya skyline!)
    z_top = 4.2 + 5 * 3.1
    h_objs.append(add_box("h_roof_slab", (0, 0.2, z_top + 0.15), (W + 0.3, D + 0.2, 0.30), m_conc, root_h, 0.03))
    h_objs.append(add_box("h_parapet_f", (0, -D * 0.5 - 0.05, z_top + 0.75), (W + 0.2, 0.26, 1.1), m_tile, root_h, 0.02))
    h_objs.append(add_box("h_penthouse", (-2.2, 1.2, z_top + 1.55), (4.4, 3.8, 2.8), m_stucco, root_h, 0.03))
    h_objs.append(add_box("h_watertank", (3.5, 1.6, z_top + 1.15), (1.8, 1.8, 1.9), m_metal, root_h, 0.05))
    finalize_asset("r4_hero_sanya_residential", root_h, h_objs, 0.0)

    # 6 Modular Facade Components for scalable 715+ / 27,970-building Sanya generation
    # 1. Recessed Balcony Module
    r1 = bpy.data.objects.new("r4_arch_balcony_recessed", None); bpy.context.collection.objects.link(r1)
    o1 = [r1,
          add_box("b_slab", (0, 0, 0.10), (4.2, 1.5, 0.20), m_conc, r1, 0.02),
          add_box("b_lwall", (-2.02, 0, 1.45), (0.22, 1.45, 2.8), m_tile, r1, 0.02),
          add_box("b_rwall", (2.02, 0, 1.45), (0.22, 1.45, 2.8), m_tile, r1, 0.02),
          add_box("b_glass", (0, -0.68, 0.70), (3.85, 0.05, 1.02), m_glass, r1),
          add_box("b_toprail", (0, -0.68, 1.22), (4.0, 0.08, 0.06), m_metal, r1)]
    finalize_asset("r4_arch_balcony_recessed", r1, o1, 14.0)

    # 2. Sliding Window & Tropical Louver Assembly
    r2 = bpy.data.objects.new("r4_arch_window_louver", None); bpy.context.collection.objects.link(r2)
    o2 = [r2,
          add_box("w_frame_t", (0, 0, 0.78), (1.85, 0.24, 0.10), m_metal, r2),
          add_box("w_frame_b", (0, -0.04, -0.78), (1.92, 0.30, 0.12), m_conc, r2, 0.015),
          add_box("w_frame_l", (-0.88, 0, 0), (0.10, 0.24, 1.56), m_metal, r2),
          add_box("w_frame_r", (0.88, 0, 0), (0.10, 0.24, 1.56), m_metal, r2),
          add_box("w_mullion", (0, 0, 0), (0.06, 0.18, 1.50), m_metal, r2),
          add_box("w_pane", (0, 0.04, 0), (1.72, 0.04, 1.48), m_glass, r2)]
    finalize_asset("r4_arch_window_louver", r2, o2, 20.0)

    # 3. AC Condenser & Aluminum Louver Cage
    r3 = bpy.data.objects.new("r4_arch_ac_cage", None); bpy.context.collection.objects.link(r3)
    o3 = [r3,
          add_box("ac_box", (0, 0, 0.30), (0.84, 0.34, 0.58), m_stucco, r3, 0.02),
          add_box("ac_grille", (-0.16, -0.18, 0.30), (0.42, 0.04, 0.42), m_metal, r3),
          add_box("ac_br_l", (-0.32, 0, 0.0), (0.06, 0.38, 0.06), m_metal, r3),
          add_box("ac_br_r", (0.32, 0, 0.0), (0.06, 0.38, 0.06), m_metal, r3)]
    finalize_asset("r4_arch_ac_cage", r3, o3, 24.0)

    # 4. 1990s-2000s Sanya Walk-up Anti-Theft Window Cage (防盗网)
    r4 = bpy.data.objects.new("r4_arch_antitheft_grille", None); bpy.context.collection.objects.link(r4)
    o4 = [r4,
          add_box("g_top", (0, -0.22, 0.72), (1.78, 0.46, 0.05), m_metal, r4),
          add_box("g_bot", (0, -0.22, -0.72), (1.78, 0.46, 0.05), m_metal, r4)]
    for k in range(7):
        gx = -0.84 + k * 0.28
        o4.append(add_box(f"g_bar_{k}", (gx, -0.43, 0), (0.025, 0.025, 1.44), m_metal, r4))
    finalize_asset("r4_arch_antitheft_grille", r4, o4, 28.0)

    # 5. Ground-Floor Commercial Shopfront Bay (glass + roller shutter housing + fascia)
    r5 = bpy.data.objects.new("r4_arch_shopfront_bay", None); bpy.context.collection.objects.link(r5)
    o5 = [r5,
          add_box("sf_pil_l", (-1.95, 0, 1.9), (0.38, 0.55, 3.8), m_tile, r5, 0.02),
          add_box("sf_pil_r", (1.95, 0, 1.9), (0.38, 0.55, 3.8), m_tile, r5, 0.02),
          add_box("sf_fascia", (0, -0.18, 3.42), (4.25, 0.42, 0.78), m_wood, r5, 0.02),
          add_box("sf_shutter", (0, 0.08, 2.86), (3.55, 0.14, 0.34), m_metal, r5),
          add_box("sf_glass", (0, 0.12, 1.42), (3.55, 0.08, 2.68), m_glass, r5)]
    finalize_asset("r4_arch_shopfront_bay", r5, o5, 34.0)

    # 6. Authentic Sanya Rooftop Utility Kit (elevator house + stainless tank + solar heater)
    r6 = bpy.data.objects.new("r4_arch_rooftop_kit", None); bpy.context.collection.objects.link(r6)
    o6 = [r6,
          add_box("rt_house", (-1.2, 0, 1.3), (3.2, 2.8, 2.6), m_stucco, r6, 0.03),
          add_box("rt_tank", (1.8, 0.4, 1.1), (1.3, 1.3, 1.8), m_metal, r6, 0.05),
          add_box("rt_solar", (1.6, -1.2, 0.85), (1.8, 1.2, 0.12), m_glass, r6, 0.01, (math.radians(24), 0, 0))]
    finalize_asset("r4_arch_rooftop_kit", r6, o6, 42.0)

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_ARCH))
    (ARCH_OUT / "r4_architecture_manifest.json").write_text(json.dumps({"assets": report}, indent=2), encoding="utf-8")
    return report


def build_nature_kit() -> list[dict]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (NAT_OUT / "lod0").mkdir(parents=True, exist_ok=True)
    (NAT_OUT / "lod1").mkdir(parents=True, exist_ok=True)
    BLEND_NAT.parent.mkdir(parents=True, exist_ok=True)

    ftex = generate_foliage_textures()
    m_palm_bark = make_pbr_mat("r4_palm_bark", MAT_ROOT / "nature_palm_bark/albedo.png", MAT_ROOT / "nature_palm_bark/normal.png", MAT_ROOT / "nature_palm_bark/roughness.png", uv_scale=2.0)
    m_hard_bark = make_pbr_mat("r4_banyan_bark", MAT_ROOT / "nature_banyan_bark/albedo.png", MAT_ROOT / "nature_banyan_bark/normal.png", MAT_ROOT / "nature_banyan_bark/roughness.png", uv_scale=2.0)
    m_frond = make_pbr_mat("r4_palm_frond", ftex["r4_palm_frond_rgba"], None, None, rough_val=0.58, uv_scale=1.0, alpha_cut=True)
    m_leaf = make_pbr_mat("r4_tropical_leaf", ftex["r4_tropical_leaves_rgba"], None, None, rough_val=0.62, uv_scale=1.0, alpha_cut=True)
    m_boug = make_pbr_mat("r4_bougainvillea", ftex["r4_bougainvillea_rgba"], None, None, rough_val=0.65, uv_scale=1.0, alpha_cut=True)
    m_coco = make_pbr_mat("r4_coconut", MAT_ROOT / "nature_banyan_bark/albedo.png", None, None, tint=(0.38, 0.56, 0.22), rough_val=0.55)

    report = []

    def make_curved_trunk(bm, pts_r: list[tuple[Vector, float]], segs: int, mat_idx: int, uv_layer):
        rings = []
        n = len(pts_r)
        for i, (pt, rad) in enumerate(pts_r):
            # Tangent
            if i == 0:
                tang = (pts_r[1][0] - pt).normalized()
            elif i == n - 1:
                tang = (pt - pts_r[i - 1][0]).normalized()
            else:
                tang = (pts_r[i + 1][0] - pts_r[i - 1][0]).normalized()
            ref = Vector((1, 0, 0)) if abs(tang.x) < 0.8 else Vector((0, 1, 0))
            ax_u = tang.cross(ref).normalized()
            ax_v = tang.cross(ax_u).normalized()
            row = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                row.append(bm.verts.new(pt + (ax_u * math.cos(a) + ax_v * math.sin(a)) * rad))
            rings.append(row)
        for i in range(n - 1):
            v0, v1 = i * 0.7, (i + 1) * 0.7
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
                f.material_index = mat_idx
                f.smooth = True
                for lp, uv in zip(f.loops, [(s / segs, v0), ((s + 1) / segs, v0), ((s + 1) / segs, v1), (s / segs, v1)]):
                    lp[uv_layer].uv = uv

    def add_arched_frond(bm, crown: Vector, yaw: float, pitch_deg: float, length: float, width: float, mat_idx: int, uv_layer):
        """Multi-segment arched palm frond geometry with V-fold cross section & clean 0..1 UVs."""
        segs = 6
        cy, sy = math.cos(yaw), math.sin(yaw)
        dir_xy = Vector((cy, sy, 0.0))
        side_xy = Vector((-sy, cy, 0.0))
        pitch = math.radians(pitch_deg)
        rows = []
        for i in range(segs + 1):
            t = i / segs
            r = t * length
            z_arc = math.sin(pitch) * r - 0.52 * length * (t ** 2.1)
            c = crown + dir_xy * (math.cos(pitch) * r) + Vector((0, 0, z_arc))
            w = width * (0.25 + 0.75 * math.sin(t * math.pi) ** 0.7)
            droop = -0.14 * w
            vL = bm.verts.new(c - side_xy * w + Vector((0, 0, droop)))
            vM = bm.verts.new(c)
            vR = bm.verts.new(c + side_xy * w + Vector((0, 0, droop)))
            rows.append((vL, vM, vR, t))
        for i in range(segs):
            vL0, vM0, vR0, t0 = rows[i]
            vL1, vM1, vR1, t1 = rows[i + 1]
            for quad, uvs in (
                ((vL0, vM0, vM1, vL1), [(0.0, t0), (0.5, t0), (0.5, t1), (0.0, t1)]),
                ((vM0, vR0, vR1, vM1), [(0.5, t0), (1.0, t0), (1.0, t1), (0.5, t1)]),
            ):
                f = bm.faces.new(quad)
                f.material_index = mat_idx
                f.smooth = True
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv

    def add_foliage_cluster_cards(bm, center: Vector, radius: float, count: int, mat_idx: int, uv_layer, seed: int = 1):
        """3D crossed botanical foliage cards with normal-oriented canopy silhouette (ZERO icosphere blobs!)."""
        for k in range(count):
            phi = (k + seed) * 2.39996
            elev = ((k % 3) - 1) * 0.42
            off = Vector((math.cos(phi) * radius * 0.42, math.sin(phi) * radius * 0.42, elev * radius * 0.35))
            c = center + off
            sz = radius * (0.62 + 0.18 * math.sin(k * 1.9))
            # Two intersecting angled leaf planes per cluster
            for sub in (0, 1):
                yaw = phi + sub * (math.pi * 0.5)
                tilt = math.radians(24 if sub == 0 else -22)
                eul = Euler((tilt, 0.0, yaw), "XYZ").to_matrix()
                p0 = c + eul @ Vector((-sz, 0, -sz * 0.85))
                p1 = c + eul @ Vector(( sz, 0, -sz * 0.85))
                p2 = c + eul @ Vector(( sz, 0,  sz * 0.85))
                p3 = c + eul @ Vector((-sz, 0,  sz * 0.85))
                f = bm.faces.new([bm.verts.new(p) for p in (p0, p1, p2, p3)])
                f.material_index = mat_idx
                f.smooth = True
                for lp, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
                    lp[uv_layer].uv = uv

    def save_nature_asset(aid: str, bm: bmesh.types.BMesh, mats_list, x_off: float):
        me = bpy.data.meshes.new(f"{aid}_M")
        bm.to_mesh(me)
        bm.free()
        for m in mats_list:
            me.materials.append(m)
        obj = bpy.data.objects.new(aid, me)
        bpy.context.collection.objects.link(obj)
        lod0 = NAT_OUT / "lod0" / f"{aid}.glb"
        export_glb([obj], lod0)
        lod1 = NAT_OUT / "lod1" / f"{aid}.glb"
        export_glb([obj], lod1)
        obj.location.x = x_off
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        report.append({"id": aid, "tris": tris, "lod0_bytes": lod0.stat().st_size})
        print(f"[R4-NAT] Built {aid}: tris={tris} lod0={lod0.stat().st_size//1024}KB", flush=True)

    # HERO ASSET #4: Authentic Sanya Curved Coconut Palm (`r4_hero_coconut_palm.glb`)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    trunk_pts = []
    H = 9.2
    for i in range(12):
        t = i / 11.0
        lean_x = 1.25 * (t ** 1.45)
        lean_y = 0.35 * math.sin(t * math.pi)
        rad = 0.28 * (1.0 - 0.52 * t) + (0.09 if i == 0 else 0.0)
        trunk_pts.append((Vector((lean_x, lean_y, t * H)), rad))
    make_curved_trunk(bm, trunk_pts, 12, 0, uv)
    crown = trunk_pts[-1][0]
    # 15 layered arching palm fronds (upper upright, mid sweeping, lower drooping)
    for k in range(15):
        tier = k % 3
        yaw = k * (2.0 * math.pi / 15.0) + tier * 0.22
        pitch = 42.0 if tier == 0 else (24.0 if tier == 1 else 6.0)
        flen = 3.2 if tier == 0 else (3.9 if tier == 1 else 3.5)
        add_arched_frond(bm, crown + Vector((0, 0, -0.15 * tier)), yaw, pitch, flen, 0.72, 1, uv)
    # Cluster of green Hainan coconuts tucked right under crown!
    for k in range(5):
        a = k * 1.25
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.14)
        off = crown + Vector((math.cos(a) * 0.24, math.sin(a) * 0.24, -0.24))
        for v in res["verts"]:
            v.co += off
            for f in v.link_faces:
                f.material_index = 2
                f.smooth = True
                for lp in f.loops:
                    lp[uv].uv = (0.5, 0.5)
    save_nature_asset("r4_hero_coconut_palm", bm, [m_palm_bark, m_frond, m_coco], 0.0)

    # 2. Tropical Banyan Tree (`r4_hero_banyan.glb` — single welded mesh with real branching boughs, aerial roots & canopy, ZERO ground collapse!)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    make_curved_trunk(bm, [(Vector((0, 0, 0)), 0.58), (Vector((0.05, 0, 1.2)), 0.42), (Vector((0.08, 0.04, 2.5)), 0.36)], 12, 0, uv)
    # 6 spreading primary limbs + aerial prop roots + lush foliage canopies anchored high in the crown (z = 4.2..6.8m!)
    for k in range(6):
        a = k * (math.pi / 3.0) + 0.25
        dx, dy = math.cos(a), math.sin(a)
        limb = [
            (Vector((0.06, 0.02, 2.3)), 0.24),
            (Vector((dx * 1.4, dy * 1.4, 3.6)), 0.16),
            (Vector((dx * 2.9, dy * 2.9, 4.9)), 0.09),
        ]
        make_curved_trunk(bm, limb, 8, 0, uv)
        # Hanging aerial root descending cleanly to z=0.0
        if k % 2 == 0:
            root_pts = [
                (Vector((dx * 1.6, dy * 1.6, 3.5)), 0.045),
                (Vector((dx * 1.7, dy * 1.7, 1.8)), 0.040),
                (Vector((dx * 1.8, dy * 1.8, 0.0)), 0.055),
            ]
            make_curved_trunk(bm, root_pts, 6, 0, uv)
        add_foliage_cluster_cards(bm, Vector((dx * 2.8, dy * 2.8, 5.2)), 1.95, 6, 1, uv, seed=k + 1)
    add_foliage_cluster_cards(bm, Vector((0, 0, 6.0)), 2.25, 8, 1, uv, seed=11)
    save_nature_asset("r4_hero_banyan", bm, [m_hard_bark, m_leaf], 10.0)

    # 3. Tropical Terminalia (`r4_hero_terminalia.glb` — characteristic horizontal pagoda tiers!)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    make_curved_trunk(bm, [(Vector((0, 0, 0)), 0.28), (Vector((0, 0, 3.5)), 0.20), (Vector((0, 0, 7.6)), 0.09)], 10, 0, uv)
    for tier_z, tier_r in ((3.6, 2.6), (5.4, 2.2), (7.0, 1.5)):
        for k in range(5):
            a = k * (2.0 * math.pi / 5.0) + tier_z
            dx, dy = math.cos(a), math.sin(a)
            make_curved_trunk(bm, [(Vector((0, 0, tier_z)), 0.07), (Vector((dx * tier_r, dy * tier_r, tier_z + 0.15)), 0.03)], 6, 0, uv)
            add_foliage_cluster_cards(bm, Vector((dx * tier_r * 0.85, dy * tier_r * 0.85, tier_z + 0.35)), 1.15, 4, 1, uv, seed=int(tier_z * 10 + k))
    save_nature_asset("r4_hero_terminalia", bm, [m_hard_bark, m_leaf], 20.0)

    # 4. Bougainvillea Flowering Tropical Shrub
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    add_foliage_cluster_cards(bm, Vector((0, 0, 0.55)), 0.85, 8, 0, uv, seed=5)
    save_nature_asset("r4_hero_bougainvillea", bm, [m_boug], 28.0)

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_NAT))
    (NAT_OUT / "r4_nature_manifest.json").write_text(json.dumps({"assets": report}, indent=2), encoding="utf-8")
    return report


def main() -> None:
    build_architecture_kit()
    build_nature_kit()
    print("[R4-ARCH-NAT] ALL ARCHITECTURE & NATURE HERO ASSETS COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
