"""
Experiment A3 — Stylized Massing (F3):
  - Exaggerated overhangs (~1.25x) & chunky thickened balcony slabs (0.34-0.42m)
  - ZERO photo textures (0 image textures in Blender & Three.js!)
  - Constrained Sanya coastal architectural palette (Limestone Cream, Coral Terracotta,
    Sun-Bleached Sand, Nanyang Teal, Harbor Slate, Vermilion Awning, Coastal White)
  - Per-vertex baked attributes exported cleanly to GLB (COLOR_0 + COLOR_1):
      * COLOR_0 (RGB): Stylized Sanya palette color + per-bay subtle tonal variation
      * COLOR_1 (RGBA):
          R = Raycast BVH Vertex AO (real recessed window/arcade/under-balcony occlusion!)
          G = Geometric Curvature / Edge Wear (convex corners bleached, concave creases darkened)
          B = Height Darkening gradient (humid darker street plinth -> sun-washed upper tiers)
          A = Roughness encoding
  - Exports:
      art-lab/experiments/A/A3/a3_stylized.glb (meshopt, 0 textures)
      art-lab/experiments/A/A3/a3_stats.json
  - Renders:
      art-lab/out/round1/A/A3/blender_{eye,drive,aerial}.png
"""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import common  # noqa: E402
import exp_A_common as A  # noqa: E402


# ---------------------------------------------------------------------------
# Constrained Sanya Stylized Palette (Rich Linear RGB calibrated for AgX)
# ---------------------------------------------------------------------------
PALETTE = {
    "qilou_cream":     (0.58, 0.46, 0.30),
    "qilou_cream_alt": (0.50, 0.39, 0.25),
    "qilou_trim":      (0.74, 0.65, 0.48),
    "sanya_coral":     (0.46, 0.16, 0.09),
    "sanya_sand":      (0.54, 0.36, 0.21),
    "sanya_ochre":     (0.52, 0.31, 0.14),
    "tower_cream":     (0.66, 0.56, 0.43),
    "tower_band":      (0.80, 0.75, 0.65),
    "nanyang_teal":    (0.03, 0.18, 0.18),
    "mahogany":        (0.18, 0.06, 0.03),
    "vermilion":       (0.48, 0.06, 0.03),
    "harbor_slate":    (0.12, 0.16, 0.22),
    "deep_shadow":     (0.04, 0.06, 0.09),
    "glass_teal":      (0.02, 0.08, 0.12),
    "stainless":       (0.72, 0.76, 0.80),
    "solar_indigo":    (0.02, 0.05, 0.16),
    "foliage_jade":    (0.05, 0.24, 0.09),
    "plinth_stone":    (0.24, 0.22, 0.19),
    "roof_slate":      (0.22, 0.22, 0.21),
    "asphalt_slate":   (0.06, 0.07, 0.08),
    "sidewalk_sand":   (0.42, 0.36, 0.27),
    "tactile_amber":   (0.62, 0.36, 0.04),
    "white_chalk":     (0.76, 0.72, 0.64),
    "context_sand":    (0.24, 0.23, 0.20),
}


def add_stylized_box(bm: bmesh.types.BMesh, cx: float, cy_up: float, cz_three: float,
                     sx: float, sy_up: float, sz_three: float,
                     color_key: str, roughness: float = 0.78,
                     bevel: float = 0.03, rot_x_deg: float = 0.0, rot_y_deg: float = 0.0,
                     mat_idx: int = 0):
    """Add a beveled architectural box tagged with palette color + roughness on its faces."""
    eul = Euler((math.radians(rot_x_deg), 0.0, math.radians(rot_y_deg)), "XYZ")
    xform = Matrix.Translation(A.bvec(cx, cy_up, cz_three)) @ eul.to_matrix().to_4x4() @ Matrix.Diagonal((sx, sz_three, sy_up, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=xform)
    verts = ret["verts"]
    vset = set(verts)
    edges = [e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset]
    if bevel > 0.0 and min(sx, sy_up, sz_three) > bevel * 3.0:
        bev = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        for v in bev.get("verts", []):
            vset.add(v)
    col_layer = bm.loops.layers.color.verify()
    # We also store roughness on a custom float layer per face
    rgh_layer = bm.faces.layers.float.get("stylized_rgh") or bm.faces.layers.float.new("stylized_rgh")
    rgb = PALETTE[color_key]
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f[rgh_layer] = roughness
            for loop in f.loops:
                loop[col_layer] = (rgb[0], rgb[1], rgb[2], 1.0)


def add_stylized_cyl(bm: bmesh.types.BMesh, cx: float, cy_up: float, cz_three: float,
                     radius: float, height: float, segments: int, axis: str,
                     color_key: str, roughness: float = 0.35, mat_idx: int = 0):
    rot = Matrix.Identity(4)
    if axis == "X":
        rot = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    elif axis == "Z":
        rot = Matrix.Rotation(math.pi * 0.5, 4, "X")
    xform = Matrix.Translation(A.bvec(cx, cy_up, cz_three)) @ rot
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                                radius1=radius, radius2=radius, depth=height, matrix=xform)
    vset = set(ret["verts"])
    col_layer = bm.loops.layers.color.verify()
    rgh_layer = bm.faces.layers.float.get("stylized_rgh") or bm.faces.layers.float.new("stylized_rgh")
    rgb = PALETTE[color_key]
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = True
            f[rgh_layer] = roughness
            for loop in f.loops:
                loop[col_layer] = (rgb[0], rgb[1], rgb[2], 1.0)


def add_stylized_pierced_bay(
    bm: bmesh.types.BMesh,
    xc: float, yb: float, zf: float,
    bay_w: float, fl_h: float,
    win_w: float, win_h: float, sill_h: float,
    recess_d: float,
    wall_col: str, trim_col: str, shutter_col: str,
    overhang_mul: float = 1.25,
    with_shutters: bool = False,
):
    """Stylized deeply recessed window bay with 1.25x exaggerated beveled hood & chunky sill."""
    x0, x1 = xc - bay_w * 0.5, xc + bay_w * 0.5
    wx0, wx1 = xc - win_w * 0.5, xc + win_w * 0.5
    wy0, wy1 = yb + sill_h, yb + sill_h + win_h
    y_top = yb + fl_h
    z_mid = zf - recess_d * 0.5

    if wy0 > yb + 0.02:
        add_stylized_box(bm, xc, (yb + wy0) * 0.5, z_mid, bay_w, wy0 - yb, recess_d, wall_col, 0.82, bevel=0.02)
    if y_top > wy1 + 0.02:
        add_stylized_box(bm, xc, (wy1 + y_top) * 0.5, z_mid, bay_w, y_top - wy1, recess_d, wall_col, 0.82, bevel=0.02)
    if wx0 - x0 > 0.02:
        add_stylized_box(bm, (x0 + wx0) * 0.5, (wy0 + wy1) * 0.5, z_mid, wx0 - x0, win_h, recess_d, wall_col, 0.82, bevel=0.02)
    if x1 - wx1 > 0.02:
        add_stylized_box(bm, (wx1 + x1) * 0.5, (wy0 + wy1) * 0.5, z_mid, x1 - wx1, win_h, recess_d, wall_col, 0.82, bevel=0.02)

    # Deep recessed stylized glass plane (mat_idx=1 for reflective stylized glass!)
    add_stylized_box(bm, xc, (wy0 + wy1) * 0.5, zf - recess_d - 0.04, win_w + 0.04, win_h + 0.04, 0.08,
                     "glass_teal", 0.12, bevel=0.0, mat_idx=1)

    # Chunky exaggerated beveled sill & 1.25x projecting window hood (casts bold stylized noon shadow!)
    hood_proj = 0.22 * overhang_mul
    add_stylized_box(bm, xc, wy0 - 0.07, zf + hood_proj * 0.45, win_w + 0.28, 0.14, recess_d + hood_proj * 0.9,
                     trim_col, 0.72, bevel=0.025)
    add_stylized_box(bm, xc, wy1 + 0.08, zf + hood_proj * 0.55, win_w + 0.34, 0.16, recess_d + hood_proj * 1.15,
                     trim_col, 0.72, bevel=0.03)

    # Stylized frame mullions or angled louvered shutters
    if with_shutters:
        add_stylized_box(bm, xc - win_w * 0.24, (wy0 + wy1) * 0.5 - 0.12, zf - recess_d * 0.35,
                         win_w * 0.44, win_h * 0.76, 0.08, shutter_col, 0.62, bevel=0.015, rot_y_deg=16.0)
        add_stylized_box(bm, xc + win_w * 0.24, (wy0 + wy1) * 0.5 - 0.12, zf - recess_d * 0.35,
                         win_w * 0.44, win_h * 0.76, 0.08, shutter_col, 0.62, bevel=0.015, rot_y_deg=-12.0)
    else:
        add_stylized_box(bm, xc, (wy0 + wy1) * 0.5, zf - recess_d * 0.55, 0.09, win_h, 0.10, "harbor_slate", 0.45, bevel=0.01)
        add_stylized_box(bm, xc, wy0 + win_h * 0.62, zf - recess_d * 0.55, win_w, 0.08, 0.10, "harbor_slate", 0.45, bevel=0.01)


def add_stylized_solar_and_tank(bm: bmesh.types.BMesh, kind: str, cx: float, yb: float, cz: float, scale: float):
    if kind == "solar":
        add_stylized_box(bm, cx, yb + 0.80 * scale, cz + 0.15 * scale,
                         2.85 * scale, 0.16 * scale, 2.15 * scale, "solar_indigo", 0.18, bevel=0.03, rot_x_deg=26.0, mat_idx=1)
        add_stylized_cyl(bm, cx, yb + 1.56 * scale, cz - 0.82 * scale,
                         0.40 * scale, 3.0 * scale, 14, "X", "stainless", 0.24, mat_idx=2)
        add_stylized_box(bm, cx - 1.15 * scale, yb + 0.65 * scale, cz - 0.82 * scale,
                         0.16 * scale, 1.3 * scale, 0.16 * scale, "harbor_slate", 0.55, bevel=0.02)
        add_stylized_box(bm, cx + 1.15 * scale, yb + 0.65 * scale, cz - 0.82 * scale,
                         0.16 * scale, 1.3 * scale, 0.16 * scale, "harbor_slate", 0.55, bevel=0.02)
    else:
        add_stylized_box(bm, cx, yb + 0.28 * scale, cz, 1.85 * scale, 0.56 * scale, 1.85 * scale, "plinth_stone", 0.82, bevel=0.04)
        add_stylized_cyl(bm, cx, yb + 1.72 * scale, cz, 0.90 * scale, 2.35 * scale, 16, "Y", "stainless", 0.22, mat_idx=2)


# ---------------------------------------------------------------------------
# Build the 3 Stylized Buildings + Street
# ---------------------------------------------------------------------------
def build_a3_qilou(mats: list, col) -> bpy.types.Object:
    spec = A.QILOU_SPEC
    bm = bmesh.new()
    x0, x1, zf, zb, az = spec["x0"], spec["x1"], spec["z_front"], spec["z_back"], spec["arcade_z"]
    xc, w = (x0 + x1) * 0.5, x1 - x0
    gf_h, fl_h, roof_y = spec["gf_h"], spec["fl_h"], A.QILOU_ROOF_Y

    # 1F Rear block + arcade floor + chunky overhanging 1.25x arcade soffit fascia
    add_stylized_box(bm, xc, gf_h * 0.5, (zb + az) * 0.5, w, gf_h, az - zb, "qilou_cream_alt", 0.84, bevel=0.04)
    add_stylized_box(bm, xc, 0.16, (az + zf) * 0.5, w, 0.10, zf - az, "plinth_stone", 0.86, bevel=0.02)
    # Exaggerated 1.25x overhanging arcade cornice & fascia beam!
    add_stylized_box(bm, xc, gf_h - 0.22, (az + zf + 0.26) * 0.5, w + 0.36, 0.48, (zf + 0.26) - az, "qilou_trim", 0.78, bevel=0.05)

    # 7 Chunky chamfered Qilou columns with exaggerated capitals
    for bi in range(spec["n_bays"] + 1):
        px = x0 + bi * 4.0 + (0.32 if bi == 0 else (-0.32 if bi == 6 else 0.0))
        add_stylized_box(bm, px, 0.52, spec["col_z"], 0.80, 0.96, 0.80, "plinth_stone", 0.84, bevel=0.05)
        add_stylized_box(bm, px, 2.25, spec["col_z"], 0.64, 2.55, 0.64, "qilou_trim", 0.80, bevel=0.04)
        add_stylized_box(bm, px, 3.66, spec["col_z"], 0.88, 0.34, 0.88, "qilou_trim", 0.78, bevel=0.05)

    # Recessed 1F shopfronts
    for bi in range(spec["n_bays"]):
        bx = x0 + (bi + 0.5) * 4.0
        add_stylized_box(bm, bx, 1.7, az + 0.04, 2.8, 2.9, 0.14, "glass_teal", 0.12, bevel=0.0, mat_idx=1)

    # Upper core (recessed behind 0.34m front wall cavity)
    upper_h = spec["n_upper"] * fl_h
    add_stylized_box(bm, xc, gf_h + upper_h * 0.5, (zb + (zf - 0.42)) * 0.5, w, upper_h, abs(zb - (zf - 0.42)),
                     "qilou_cream", 0.82, bevel=0.04)

    # Upper floors with 1.25x bold horizontal cornices, thickened balconies & stylized shutters
    for fi in range(spec["n_upper"]):
        yb = gf_h + fi * fl_h
        # 1.25x exaggerated floor belt cornice
        add_stylized_box(bm, xc, yb + 0.12, zf + 0.20, w + 0.44, 0.32, 0.46, "qilou_trim", 0.76, bevel=0.04)
        for bi, btype in enumerate(spec["bay_types"]):
            bx = x0 + (bi + 0.5) * 4.0
            wcol = "qilou_cream" if (bi + fi) % 2 == 0 else "qilou_cream_alt"
            scol = "nanyang_teal" if bi in (1, 4) else "mahogany"
            # Chunky pilaster
            add_stylized_box(bm, x0 + bi * 4.0, yb + fl_h * 0.5, zf + 0.14, 0.46, fl_h, 0.30, "qilou_trim", 0.78, bevel=0.04)
            if btype == "pediment_double_c":
                add_stylized_pierced_bay(bm, bx - 0.92, yb, zf, 1.84, fl_h, 1.00, 1.90, 0.80, 0.30, wcol, "qilou_trim", scol, 1.25, True)
                add_stylized_pierced_bay(bm, bx + 0.92, yb, zf, 1.84, fl_h, 1.00, 1.90, 0.80, 0.30, wcol, "qilou_trim", scol, 1.25, True)
            elif btype == "balcony_shutter_b":
                add_stylized_pierced_bay(bm, bx, yb, zf, 4.0, fl_h, 1.80, 2.10, 0.45, 0.30, wcol, "qilou_trim", scol, 1.25, True)
                # Thickened 1.25x stylized French balcony slab & chunky parapet!
                add_stylized_box(bm, bx, yb + 0.18, zf + 0.48, 2.85, 0.34, 1.00, "qilou_trim", 0.76, bevel=0.04)
                add_stylized_box(bm, bx, yb + 0.72, zf + 0.88, 2.75, 0.74, 0.18, "white_chalk", 0.72, bevel=0.03)
            else:
                add_stylized_pierced_bay(bm, bx, yb, zf, 4.0, fl_h, 1.65, 1.95, 0.80, 0.30, wcol, "qilou_trim", scol, 1.25, True)
        add_stylized_box(bm, x1, yb + fl_h * 0.5, zf + 0.14, 0.48, fl_h, 0.30, "qilou_trim", 0.78, bevel=0.04)

    # Stylized 1.25x overhanging roof eave & sculptural stepped pediment
    add_stylized_box(bm, xc, roof_y + 0.22, (zb + zf) * 0.5, w, 0.40, zf - zb, "roof_slate", 0.86, bevel=0.03)
    add_stylized_box(bm, xc, roof_y + 0.28, zf + 0.36, w + 0.72, 0.44, 0.82, "qilou_trim", 0.74, bevel=0.06)
    add_stylized_box(bm, xc, roof_y + 1.00, zf - 0.08, w, 1.15, 0.42, "qilou_trim", 0.76, bevel=0.05)
    add_stylized_box(bm, -12.0, roof_y + 1.90, zf - 0.05, 8.6, 1.05, 0.48, "sanya_coral", 0.76, bevel=0.06)
    add_stylized_box(bm, -12.0, roof_y + 2.58, zf - 0.02, 5.0, 0.58, 0.54, "qilou_trim", 0.74, bevel=0.06)
    for bi in range(spec["n_bays"] + 1):
        add_stylized_box(bm, x0 + bi * 4.0, roof_y + 1.85, zf - 0.05, 0.58, 1.15, 0.58, "qilou_trim", 0.75, bevel=0.06)
    add_stylized_box(bm, -20.5, roof_y + 1.5, -8.5, 3.8, 2.6, 4.4, "qilou_cream_alt", 0.82, bevel=0.05)

    # Stylized bold shop signs & planters
    for sx in (-18.0, -10.0, -2.2):
        add_stylized_box(bm, sx, 3.88, zf + 0.26, 3.3, 0.88, 0.26, "vermilion", 0.52, bevel=0.04)
    for sx in (-16.0, -4.0):
        add_stylized_box(bm, sx, 6.4, zf + 0.62, 0.24, 2.7, 0.78, "nanyang_teal", 0.50, bevel=0.04)
    for px in (-21.8, -14.2, -6.2, -2.0):
        add_stylized_box(bm, px, 0.42, 0.52, 1.10, 0.56, 0.56, "plinth_stone", 0.82, bevel=0.04)
        add_stylized_box(bm, px, 0.96, 0.52, 0.95, 0.68, 0.54, "foliage_jade", 0.76, bevel=0.08)

    # Rooftop stylized solar heaters & water tank
    add_stylized_solar_and_tank(bm, "solar", -14.5, roof_y + 0.40, -5.5, 1.10)
    add_stylized_solar_and_tank(bm, "solar", -9.5, roof_y + 0.40, -5.5, 1.10)
    add_stylized_solar_and_tank(bm, "tank", -4.2, roof_y + 0.40, -7.8, 1.10)

    return A.finalize_bmesh_object("Bldg_Qilou_A3", bm, mats, col)


def build_a3_selfbuilt(mats: list, col) -> bpy.types.Object:
    spec = A.SELFBUILT_SPEC
    bm = bmesh.new()
    x0, x1, zf, zb = spec["x0"], spec["x1"], spec["z_front"], spec["z_back"]
    xc, w = (x0 + x1) * 0.5, x1 - x0
    gf_h, fl_h, roof_y = spec["gf_h"], spec["fl_h"], A.SELFBUILT_ROOF_Y

    # Core structural volume behind 0.44m front cavity
    add_stylized_box(bm, xc, roof_y * 0.5, (zb + (zf - 0.44)) * 0.5, w, roof_y, abs(zb - (zf - 0.44)),
                     "sanya_sand", 0.82, bevel=0.04)

    # 1F Shops with bold 1.25x projecting vermilion canopies
    for bi in range(spec["n_bays"]):
        bx = x0 + (bi + 0.5) * 4.0
        add_stylized_pierced_bay(bm, bx, 0.14, zf, 4.0, gf_h - 0.14, 2.75 if bi != 2 else 1.8, 2.75, 0.0, 0.34,
                                 "plinth_stone", "qilou_trim", "harbor_slate", 1.25, False)
        if bi in (0, 1, 3, 4):
            # Exaggerated 1.25x projecting chunky awning (1.70m projection!)
            add_stylized_box(bm, bx, 3.16, zf + 0.85, 3.70, 0.16, 1.72, "vermilion" if bi % 2 == 0 else "nanyang_teal",
                             0.64, bevel=0.03, rot_x_deg=20.0)

    # Upper 5 floors (2F..6F): 1.25x cantilevered THICKENED balcony bands (0.36m thick!) + bold coral/sand rhythm
    for fi in range(spec["n_upper"]):
        yb = gf_h + fi * fl_h
        # Thick stylized horizontal slab trim
        add_stylized_box(bm, xc, yb + 0.10, zf + 0.12, w + 0.24, 0.26, 0.32, "white_chalk", 0.76, bevel=0.04)
        for bi, btype in enumerate(spec["bay_types"]):
            bx = x0 + (bi + 0.5) * 4.0
            wcol = "sanya_coral" if (bi in (0, 3)) else ("sanya_ochre" if bi == 2 else "sanya_sand")
            if btype in ("balcony_cage", "balcony_open"):
                add_stylized_pierced_bay(bm, bx, yb, zf, 4.0, fl_h, 2.15, 2.05, 0.22, 0.32, wcol, "white_chalk", "harbor_slate", 1.25, False)
                # THICKENED 0.36m balcony slab protruding 1.35m (1.25x A1's 1.05m!)
                add_stylized_box(bm, bx, yb + 0.18, zf + 0.68, 3.55, 0.36, 1.36, "white_chalk", 0.74, bevel=0.05)
                # Bold stylized thickened balcony parapet wall + graphic slot rail
                add_stylized_box(bm, bx, yb + 0.78, zf + 1.24, 3.50, 0.84, 0.22, "sanya_coral" if btype == "balcony_cage" else "qilou_trim",
                                 0.74, bevel=0.04)
                add_stylized_box(bm, bx - 1.66, yb + 0.78, zf + 0.66, 0.20, 0.84, 1.20, "white_chalk", 0.74, bevel=0.03)
                add_stylized_box(bm, bx + 1.66, yb + 0.78, zf + 0.66, 0.20, 0.84, 1.20, "white_chalk", 0.74, bevel=0.03)
                if btype == "balcony_cage" and fi in (0, 2, 4):
                    # Stylized chunky top frame hood
                    add_stylized_box(bm, bx, yb + 2.45, zf + 0.78, 3.50, 0.16, 1.15, "nanyang_teal", 0.55, bevel=0.03)
            elif btype == "stair_vent":
                add_stylized_pierced_bay(bm, bx, yb, zf, 4.0, fl_h, 1.30, 2.20, 0.42, 0.34, "harbor_slate", "white_chalk", "harbor_slate", 1.25, False)
            else:
                add_stylized_pierced_bay(bm, bx, yb, zf, 4.0, fl_h, 1.98, 1.56, 0.88, 0.32, wcol, "white_chalk", "harbor_slate", 1.25, False)
                # Stylized chunky AC block + bracket
                add_stylized_box(bm, bx + 1.35, yb + 0.90, zf + 0.28, 0.90, 0.62, 0.42, "white_chalk", 0.62, bevel=0.04)
                add_stylized_box(bm, bx + 1.22, yb + 0.90, zf + 0.50, 0.42, 0.42, 0.06, "deep_shadow", 0.75, bevel=0.01)

    # Rooftop thick overhanging cornice (1.25x) + parapet + stair bulkhead + solar & tanks
    add_stylized_box(bm, xc, roof_y + 0.20, (zb + zf) * 0.5, w, 0.36, zf - zb, "roof_slate", 0.86, bevel=0.03)
    add_stylized_box(bm, xc, roof_y + 0.26, zf + 0.30, w + 0.60, 0.42, 0.72, "white_chalk", 0.74, bevel=0.05)
    add_stylized_box(bm, xc, roof_y + 0.82, zf - 0.16, w, 1.15, 0.36, "sanya_coral", 0.78, bevel=0.04)
    add_stylized_box(bm, xc, roof_y + 0.82, zb + 0.16, w, 1.15, 0.36, "sanya_sand", 0.78, bevel=0.04)
    add_stylized_box(bm, x0 + 0.16, roof_y + 0.82, (zb + zf) * 0.5, 0.36, 1.15, zf - zb, "sanya_sand", 0.78, bevel=0.04)
    add_stylized_box(bm, x1 - 0.16, roof_y + 0.82, (zb + zf) * 0.5, 0.36, 1.15, zf - zb, "sanya_sand", 0.78, bevel=0.04)
    add_stylized_box(bm, 11.5, roof_y + 1.55, -8.8, 4.4, 2.8, 4.6, "qilou_trim", 0.80, bevel=0.05)

    # Stylized street planters & sign
    add_stylized_box(bm, 7.4, 6.4, zf + 0.62, 0.24, 2.5, 0.76, "vermilion", 0.50, bevel=0.04)
    for px in (5.4, 13.6):
        add_stylized_box(bm, px, 0.42, 0.55, 1.10, 0.56, 0.56, "plinth_stone", 0.82, bevel=0.04)
        add_stylized_box(bm, px, 0.96, 0.55, 0.95, 0.68, 0.54, "foliage_jade", 0.76, bevel=0.08)

    # Rooftop Solar Heaters & Water Tanks
    for sx in (5.2, 9.4, 15.8):
        add_stylized_solar_and_tank(bm, "solar", sx, roof_y + 0.38, -4.5, 1.18)
    add_stylized_solar_and_tank(bm, "tank", 17.8, roof_y + 0.38, -8.5, 1.15)
    add_stylized_solar_and_tank(bm, "tank", 15.2, roof_y + 0.38, -8.5, 1.08)

    return A.finalize_bmesh_object("Bldg_SelfBuilt_A3", bm, mats, col)


def build_a3_tower(mats: list, col) -> bpy.types.Object:
    spec = A.TOWER_SPEC
    bm = bmesh.new()
    x0, x1, zf, zb = spec["x0"], spec["x1"], spec["z_front"], spec["z_back"]
    xc, w = (x0 + x1) * 0.5, x1 - x0
    gf_h, fl_h, roof_y = spec["gf_h"], spec["fl_h"], A.TOWER_ROOF_Y

    # Ground podium + twin wings + recessed central core
    add_stylized_box(bm, xc, gf_h * 0.5, (zb + zf) * 0.5, w, gf_h, zf - zb, "plinth_stone", 0.84, bevel=0.05)
    upper_h = spec["n_upper"] * fl_h
    add_stylized_box(bm, -10.0, gf_h + upper_h * 0.5, (zb + (zf - 1.0)) * 0.5, 12.0, upper_h, abs(zb - (zf - 1.0)),
                     "tower_cream", 0.78, bevel=0.06)
    add_stylized_box(bm, 10.0, gf_h + upper_h * 0.5, (zb + (zf - 1.0)) * 0.5, 12.0, upper_h, abs(zb - (zf - 1.0)),
                     "tower_cream", 0.78, bevel=0.06)
    add_stylized_box(bm, 0.0, gf_h + upper_h * 0.5, (zb + (zf - 2.2)) * 0.5, 8.2, upper_h, abs(zb - (zf - 2.2)),
                     "sanya_sand", 0.80, bevel=0.06)

    # 23 Floors: bold 1.25x cantilevered THICKENED horizontal balcony ribbons (0.38m thick!) + deep recessed loggias
    for fi in range(spec["n_upper"]):
        yb = gf_h + fi * fl_h
        # Thickened 1.25x cantilevered floor slab bands wrapping wings!
        add_stylized_box(bm, -10.0, yb + 0.19, zf + 0.16, 12.9, 0.38, 2.05, "tower_band", 0.74, bevel=0.05)
        add_stylized_box(bm, 10.0, yb + 0.19, zf + 0.16, 12.9, 0.38, 2.05, "tower_band", 0.74, bevel=0.05)
        add_stylized_box(bm, 0.0, yb + 0.16, zf - 1.55, 8.3, 0.32, 1.15, "tower_band", 0.74, bevel=0.04)

        # Bold stylized solid/slotted balcony parapet bands & deep recessed glazing
        for bi, btype in enumerate(spec["bay_types"]):
            bx = x0 + (bi + 0.5) * 4.0
            if btype == "core_recess":
                add_stylized_box(bm, bx, yb + 1.55, zf - 2.12, 2.1, 1.75, 0.16, "glass_teal", 0.12, bevel=0.0, mat_idx=1)
            elif btype in ("corner_loggia", "recessed_balcony"):
                add_stylized_box(bm, bx, yb + 1.48, zf - 0.92, 3.1, 2.15, 0.14, "glass_teal", 0.12, bevel=0.0, mat_idx=1)
                # Chunky stylized balcony parapet band (alternating coral/cream accent every 4 floors!)
                pcol = "sanya_coral" if (fi % 4 == 0 and btype == "corner_loggia") else "white_chalk"
                add_stylized_box(bm, bx, yb + 0.76, zf + 1.05, 3.65, 0.78, 0.22, pcol, 0.72, bevel=0.04)
                add_stylized_box(bm, x0 + bi * 4.0 + 0.22, yb + fl_h * 0.5, zf - 0.10, 0.42, fl_h, 1.65, "tower_cream", 0.78, bevel=0.04)
            else:
                # Wide bay window projecting with chunky 1.25x brow
                add_stylized_box(bm, bx, yb + 1.52, zf - 0.10, 3.7, 2.35, 0.65, "sanya_sand", 0.78, bevel=0.04)
                add_stylized_box(bm, bx, yb + 1.55, zf + 0.22, 2.5, 1.65, 0.14, "glass_teal", 0.12, bevel=0.0, mat_idx=1)

    # Rooftop crown, bold 1.25x cantilevered roof overhang, elevator room, solar heaters & tanks
    add_stylized_box(bm, xc, roof_y + 0.25, (zb + zf) * 0.5, w, 0.48, zf - zb, "roof_slate", 0.85, bevel=0.04)
    add_stylized_box(bm, xc, roof_y + 0.36, zf + 0.55, w + 1.4, 0.58, 1.35, "tower_band", 0.72, bevel=0.07)
    add_stylized_box(bm, xc, roof_y + 1.05, zf - 0.18, w, 1.45, 0.42, "sanya_coral", 0.76, bevel=0.05)
    add_stylized_box(bm, 0.0, roof_y + 2.25, -21.8, 7.8, 4.1, 6.0, "tower_band", 0.76, bevel=0.07)
    add_stylized_box(bm, -10.0, roof_y + 3.45, zf - 0.4, 10.6, 0.52, 0.95, "tower_band", 0.74, bevel=0.06)
    add_stylized_box(bm, 10.0, roof_y + 3.45, zf - 0.4, 10.6, 0.52, 0.95, "tower_band", 0.74, bevel=0.06)
    for sx in (-13.0, -9.2, -5.4, 5.4, 9.2, 13.0):
        add_stylized_solar_and_tank(bm, "solar", sx, roof_y + 0.50, -18.2, 1.40)
    for tx in (-11.5, -8.5, 8.5, 11.5):
        add_stylized_solar_and_tank(bm, "tank", tx, roof_y + 0.50, -22.8, 1.35)

    return A.finalize_bmesh_object("Bldg_Tower_A3", bm, mats, col)


def build_a3_street(mats: list, col) -> bpy.types.Object:
    bm = bmesh.new()
    add_stylized_box(bm, 0.0, -0.09, 20.0, 1200.0, 0.06, 1200.0, "context_sand", 0.92, bevel=0.0)
    add_stylized_box(bm, 0.0, -0.04, 6.0, 240.0, 0.08, 9.0, "asphalt_slate", 0.88, bevel=0.0)
    add_stylized_box(bm, 0.0, 0.07, -12.75, 64.0, 0.14, 28.5, "sidewalk_sand", 0.84, bevel=0.02)
    add_stylized_box(bm, 0.0, 0.08, 1.45, 64.0, 0.18, 0.26, "plinth_stone", 0.82, bevel=0.03)
    add_stylized_box(bm, 0.0, 0.145, 0.85, 56.0, 0.016, 0.40, "tactile_amber", 0.74, bevel=0.0)
    add_stylized_box(bm, 0.0, 0.07, 11.5, 90.0, 0.14, 2.0, "sidewalk_sand", 0.84, bevel=0.02)
    add_stylized_box(bm, 0.0, 0.08, 10.55, 90.0, 0.18, 0.26, "plinth_stone", 0.82, bevel=0.03)
    for x in range(-48, 52, 8):
        add_stylized_box(bm, float(x), 0.008, 6.0, 4.0, 0.014, 0.18, "tactile_amber", 0.72, bevel=0.0)
    for i in range(6):
        add_stylized_box(bm, -27.0, 0.009, 2.4 + i * 1.45, 3.2, 0.014, 0.58, "white_chalk", 0.76, bevel=0.0)
    for bx in range(-22, 22, 4):
        add_stylized_box(bm, float(bx) + 0.8, 0.50, 1.25, 0.24, 0.76, 0.24, "plinth_stone", 0.80, bevel=0.03)
    return A.finalize_bmesh_object("Street_A3", bm, mats, col)


# ---------------------------------------------------------------------------
# Compute Per-Vertex AO (BVH Hemisphere Raycast) + Curvature + Height Darkening
# ---------------------------------------------------------------------------
def bake_vertex_style_attributes(objs: list, building_heights: dict):
    """
    Computes exact per-vertex:
      - R: Vertex AO via 20-ray BVH hemisphere casting against combined scene geometry
      - G: Curvature / Convexity Edge Wear (from mesh vertex dihedral angles & Laplacian)
      - B: Height Darkening factor (humid street plinth darkening + building normalized height)
      - A: Surface Roughness
    Writes into Blender Color Attributes:
      `Col` (COLOR_0) and `StyleAttr` (COLOR_1) so glTF 2.0 exports BOTH natively!
    """
    # Build combined world-space BVHTree for fast scene-wide vertex AO raycasting
    all_verts = []
    all_polys = []
    v_offset = 0
    for obj in objs:
        mesh = obj.data
        mesh.calc_loop_triangles()
        mw = obj.matrix_world
        for v in mesh.vertices:
            all_verts.append(mw @ v.co)
        for tri in mesh.loop_triangles:
            all_polys.append((tri.vertices[0] + v_offset, tri.vertices[1] + v_offset, tri.vertices[2] + v_offset))
        v_offset += len(mesh.vertices)

    bvh = BVHTree.FromPolygons(all_verts, all_polys)

    # Precompute 20 Fibonacci hemisphere sample directions (local +Z up)
    n_rays = 20
    hemi_dirs = []
    golden = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n_rays):
        z = (i + 0.5) / n_rays
        r = math.sqrt(max(0.0, 1.0 - z * z))
        theta = golden * i
        hemi_dirs.append(Vector((math.cos(theta) * r, math.sin(theta) * r, z)))

    ao_dist = 3.2
    for obj in objs:
        mesh = obj.data
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bm.normal_update()

        max_h = building_heights.get(obj.name, 20.0)
        is_street = obj.name.startswith("Street_")

        # Ensure COLOR_0 ("Col") and COLOR_1 ("StyleAttr") loop color layers
        col_layer = bm.loops.layers.color.get("Col") or bm.loops.layers.color.verify()
        if col_layer.name != "Col":
            col_layer.name = "Col"
        style_layer = bm.loops.layers.color.get("StyleAttr") or bm.loops.layers.color.new("StyleAttr")
        rgh_layer = bm.faces.layers.float.get("stylized_rgh")

        # Per-vertex AO & Curvature computation
        v_ao = {}
        v_curv = {}
        v_hdark = {}

        for v in bm.verts:
            co = v.co
            n = v.normal.normalized() if v.normal.length > 1e-6 else Vector((0, 0, 1))

            # 1. Geometric Curvature (Laplacian dot normal -> convex positive, concave negative)
            if v.link_edges:
                avg_nb = Vector((0.0, 0.0, 0.0))
                for e in v.link_edges:
                    avg_nb += e.other_vert(v).co
                avg_nb /= len(v.link_edges)
                lap = co - avg_nb  # points outward on convex corners!
                # Normalize by mean edge length for scale-invariant architectural edge wear
                mean_len = sum(e.calc_length() for e in v.link_edges) / len(v.link_edges)
                signed_c = lap.dot(n) / max(0.02, mean_len)
                # Map [-0.5 .. +0.5] -> [0.0 .. 1.0] (only sharp beveled corners > 0.68 trigger edge wear)
                curv = max(0.0, min(1.0, 0.5 + signed_c * 0.72))
            else:
                curv = 0.5
            v_curv[v.index] = curv

            # 2. Height Darkening (Blender Z = Three.js Y up!)
            # Strong humid street plinth darkening near Z=0..5.0m + sun-washed upper lift
            z_up = max(0.0, co.z)
            plinth = min(1.0, z_up / 5.0)
            norm_h = min(1.0, z_up / max(4.0, max_h))
            hdark = 0.42 + 0.36 * plinth + 0.22 * norm_h if not is_street else 0.88
            v_hdark[v.index] = max(0.0, min(1.0, hdark))

            # 3. Vertex AO via BVH hemisphere raycast
            if is_street and (abs(co.x) > 40.0 or abs(co.y) > 40.0):
                v_ao[v.index] = 1.0
                continue
            # Build orthonormal basis around vertex normal
            up_ref = Vector((0.0, 0.0, 1.0)) if abs(n.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            t1 = n.cross(up_ref).normalized()
            t2 = n.cross(t1).normalized()
            origin = co + n * 0.04
            occ = 0.0
            for d in hemi_dirs:
                ray_dir = t1 * d.x + t2 * d.y + n * d.z
                hit_loc, _hit_n, _hit_idx, hit_dist = bvh.ray_cast(origin, ray_dir, ao_dist)
                if hit_loc is not None and hit_dist < ao_dist:
                    occ += (1.0 - hit_dist / ao_dist)
            ao_val = max(0.18, min(1.0, 1.0 - (occ / n_rays) * 1.15))
            v_ao[v.index] = ao_val

        # Write to loop attributes
        for f in bm.faces:
            rgh = float(f[rgh_layer]) if rgh_layer else 0.78
            for loop in f.loops:
                vi = loop.vert.index
                loop[style_layer] = (v_ao[vi], v_curv[vi], v_hdark[vi], rgh)

        bm.to_mesh(mesh)
        bm.free()
        if len(mesh.color_attributes) > 0:
            mesh.color_attributes.active_color_index = 0
        mesh.update()
        print(f"[exp_A3.py] Baked vertex AO + curvature + height darkening for {obj.name} ({len(mesh.vertices)} verts)")


# ---------------------------------------------------------------------------
# Zero-Texture Stylized PBR Material (Blender Cycles)
# ---------------------------------------------------------------------------
def make_a3_stylized_material(name: str, metallic: float = 0.0, roughness_override: float = -1.0) -> bpy.types.Material:
    """
    Zero-image-texture stylized shader reading `Col` (palette) and `StyleAttr` (R=AO, G=Curvature, B=Height, A=Roughness).
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    attr_col = nt.nodes.new("ShaderNodeAttribute")
    attr_col.attribute_name = "Col"

    attr_sty = nt.nodes.new("ShaderNodeAttribute")
    attr_sty.attribute_name = "StyleAttr"

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr_sty.outputs["Color"], sep.inputs["Color"])

    # Combine Vertex AO (Red) * Height Darkening (Blue)
    mul_ah = nt.nodes.new("ShaderNodeMath")
    mul_ah.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Red"], mul_ah.inputs[0])
    nt.links.new(sep.outputs["Blue"], mul_ah.inputs[1])

    # Apply AO * Height darkening to base palette color
    shade_col = nt.nodes.new("ShaderNodeMix")
    shade_col.data_type = "RGBA"
    shade_col.blend_type = "MULTIPLY"
    shade_col.inputs[0].default_value = 0.92
    nt.links.new(attr_col.outputs["Color"], shade_col.inputs[6])
    nt.links.new(mul_ah.outputs["Value"], shade_col.inputs[7])

    # Convex curvature edge wear (Green > 0.65 -> crisp sun-bleached chalky rim ONLY on sharp beveled edges!)
    edge_mask = nt.nodes.new("ShaderNodeMapRange")
    edge_mask.clamp = True
    edge_mask.inputs["From Min"].default_value = 0.65
    edge_mask.inputs["From Max"].default_value = 0.94
    edge_mask.inputs["To Min"].default_value = 0.0
    edge_mask.inputs["To Max"].default_value = 0.30 if metallic < 0.5 else 0.14
    nt.links.new(sep.outputs["Green"], edge_mask.inputs["Value"])

    # Concave crease darkening (Green < 0.44 -> harbor slate crevice!)
    crease_mask = nt.nodes.new("ShaderNodeMapRange")
    crease_mask.clamp = True
    crease_mask.inputs["From Min"].default_value = 0.44
    crease_mask.inputs["From Max"].default_value = 0.18
    crease_mask.inputs["To Min"].default_value = 0.0
    crease_mask.inputs["To Max"].default_value = 0.35
    nt.links.new(sep.outputs["Green"], crease_mask.inputs["Value"])

    # Blend edge wear (warm sun-bleached chalk)
    mix_wear = nt.nodes.new("ShaderNodeMix")
    mix_wear.data_type = "RGBA"
    mix_wear.inputs[7].default_value = (0.94, 0.90, 0.82, 1.0)
    nt.links.new(edge_mask.outputs["Result"], mix_wear.inputs[0])
    nt.links.new(shade_col.outputs[2], mix_wear.inputs[6])

    # Blend concave crease darkening (cool coastal shadow tint)
    mix_crease = nt.nodes.new("ShaderNodeMix")
    mix_crease.data_type = "RGBA"
    mix_crease.inputs[7].default_value = (0.10, 0.14, 0.18, 1.0)
    nt.links.new(crease_mask.outputs["Result"], mix_crease.inputs[0])
    nt.links.new(mix_wear.outputs[2], mix_crease.inputs[6])

    nt.links.new(mix_crease.outputs[2], bsdf.inputs["Base Color"])

    if roughness_override >= 0.0:
        bsdf.inputs["Roughness"].default_value = roughness_override
    else:
        nt.links.new(attr_sty.outputs["Alpha"], bsdf.inputs["Roughness"])

    return mat


def export_a3_glb(objs: list, out_path: Path) -> dict:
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
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=True,
        export_attributes=True,
    )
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
    args = common.parse_cli_args(default_variant="A3")
    common.clear_scene()
    scene = common.setup_render_engine(width=1600, height=900, samples=args.samples)
    common.setup_standard_light("noon")

    col = bpy.data.collections.new("A3_Stylized")
    bpy.context.scene.collection.children.link(col)

    # 3 Zero-texture stylized materials: matte architectural plaster/wood (0), stylized glass (1), stylized metal (2)
    mat_matte = make_a3_stylized_material("A3_Mat_StylizedMatte", metallic=0.0, roughness_override=-1.0)
    mat_glass = make_a3_stylized_material("A3_Mat_StylizedGlass", metallic=0.14, roughness_override=0.10)
    mat_metal = make_a3_stylized_material("A3_Mat_StylizedMetal", metallic=0.88, roughness_override=0.24)
    mats = [mat_matte, mat_glass, mat_metal]

    street = build_a3_street(mats, col)
    qilou = build_a3_qilou(mats, col)
    selfbuilt = build_a3_selfbuilt(mats, col)
    tower = build_a3_tower(mats, col)
    objs = [street, qilou, selfbuilt, tower]

    # Bake per-vertex AO + Curvature Edge Wear + Height Darkening
    bake_vertex_style_attributes(objs, {
        "Bldg_Qilou_A3": A.QILOU_ROOF_Y + 2.0,
        "Bldg_SelfBuilt_A3": A.SELFBUILT_ROOF_Y + 1.5,
        "Bldg_Tower_A3": A.TOWER_ROOF_Y + 3.0,
        "Street_A3": 1.0,
    })

    cams = common.setup_cameras("A")
    bldg_tris = {
        "qilou": A.count_mesh_tris(qilou),
        "selfbuilt": A.count_mesh_tris(selfbuilt),
        "tower": A.count_mesh_tris(tower),
        "street": A.count_mesh_tris(street),
    }

    asset_dir = A.EXP_A_ASSETS / "A3"
    glb_info = export_a3_glb(objs, asset_dir / "a3_stylized.glb")
    stats = {
        "variant": "A3",
        "building_total_tris": bldg_tris,
        "scene_total_tris": sum(bldg_tris.values()),
        "photo_textures": 0,
        "exports": {"a3_stylized_glb": glb_info},
    }
    (asset_dir / "a3_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print("[exp_A3.py] Stats:", json.dumps(bldg_tris), "total_tris=", stats["scene_total_tris"])

    if os.environ.get("SKIP_RENDER") == "1":
        print("[exp_A3.py] SKIP_RENDER=1 -> skipping Cycles render.")
        return
    out_dir = Path(args.out_dir) if args.out_dir else (A.OUT_A_ROOT / "A3")
    out_dir.mkdir(parents=True, exist_ok=True)
    target_cams = list(cams.keys()) if args.cam == "all" else [args.cam]
    for cam_id in target_cams:
        scene.camera = cams[cam_id]
        out_path = out_dir / f"blender_{cam_id}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"[exp_A3.py] Rendered {out_path}")


if __name__ == "__main__":
    main()
