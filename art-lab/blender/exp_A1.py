"""
Experiment A1 — Geometry Kit (F1/F2):
  - Blender 5.2.3 Geometry Nodes procedural facade kit instancing
  - True 0.22m recessed window cavities with mullions/frames/shutters
  - 4F Qilou (arcade depth >=3.4m, 4m column spacing, Haikou Zhongshan/Snack St typology ref)
  - 6F Self-built tropical residential (balconies, anti-theft grilles, AC brackets, ceramic tiles)
  - 24F Sanya residential tower (recessed loggias, slab bands, rooftop solar & water tanks)
  - CC0 PBR materials layered with world-space rain streaks/mildew + Cycles AO
  - Exports:
      art-lab/experiments/A/A1/a1_shells.glb     (merged building shells + street, meshopt)
      art-lab/experiments/A/A1/a1_kits.glb       (unique kit prototypes at origin, meshopt)
      art-lab/experiments/A/A1/a1_instances.json (exact Three.js InstancedMesh transforms)
      art-lab/experiments/A/A1/a1_stats.json     (per-building triangle & instance stats)
      art-lab/experiments/A/A1/scene_A1.blend    (saved for A2 2048 atlas Cycles baking)
  - Renders:
      art-lab/out/round1/A/A1/blender_{eye,drive,aerial}.png (64 samples + OIDN, AgX/None)
"""
import json
import math
import os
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
import exp_A_common as A  # noqa: E402


# ---------------------------------------------------------------------------
# Material Palette (CC0 PBR + World-Space Weathering + Cycles AO)
# ---------------------------------------------------------------------------
def build_a1_materials() -> dict:
    mats = {}
    # Building primary CC0 weathered materials
    mats["qilou_plaster"] = A.make_cc0_weathered_material(
        "A1_QilouPlaster", "tropical_plaster",
        tint_rgb=(0.88, 0.83, 0.72), uv_scale=0.35, rough_bias=0.05, weather_strength=0.46, ao_strength=0.50
    )
    mats["qilou_trim"] = A.make_cc0_weathered_material(
        "A1_QilouTrim", "tropical_plaster",
        tint_rgb=(0.94, 0.90, 0.80), uv_scale=0.50, rough_bias=0.02, weather_strength=0.32, ao_strength=0.48
    )
    mats["selfbuilt_tile"] = A.make_cc0_weathered_material(
        "A1_SelfBuiltTile", "oldtown_tile",
        tint_rgb=(0.86, 0.78, 0.69), uv_scale=0.65, rough_bias=-0.10, weather_strength=0.44, ao_strength=0.46
    )
    mats["selfbuilt_plinth"] = A.make_cc0_weathered_material(
        "A1_SelfBuiltPlinth", "weathered_concrete",
        tint_rgb=(0.68, 0.66, 0.63), uv_scale=0.40, rough_bias=0.08, weather_strength=0.52, ao_strength=0.50
    )
    mats["tower_stucco"] = A.make_cc0_weathered_material(
        "A1_TowerStucco", "tropical_plaster",
        tint_rgb=(0.91, 0.84, 0.75), uv_scale=0.22, rough_bias=0.04, weather_strength=0.30, ao_strength=0.40
    )
    mats["tower_band"] = A.make_cc0_weathered_material(
        "A1_TowerBand", "weathered_concrete",
        tint_rgb=(0.95, 0.93, 0.89), uv_scale=0.30, rough_bias=0.02, weather_strength=0.24, ao_strength=0.38
    )
    mats["concrete_roof"] = A.make_cc0_weathered_material(
        "A1_ConcreteRoof", "weathered_concrete",
        tint_rgb=(0.56, 0.55, 0.52), uv_scale=0.25, rough_bias=0.12, weather_strength=0.50, ao_strength=0.50
    )
    mats["recess_wall"] = A.make_cc0_weathered_material(
        "A1_RecessWall", "weathered_concrete",
        tint_rgb=(0.48, 0.46, 0.43), uv_scale=0.45, rough_bias=0.10, weather_strength=0.55, ao_strength=0.60
    )

    # Street materials
    mats["asphalt"] = A.make_cc0_weathered_material(
        "A1_Asphalt", "asphalt_road",
        tint_rgb=(0.34, 0.35, 0.37), uv_scale=0.25, rough_bias=0.05, weather_strength=0.20, ao_strength=0.35
    )
    mats["sidewalk"] = A.make_cc0_weathered_material(
        "A1_Sidewalk", "oldtown_tile",
        tint_rgb=(0.74, 0.71, 0.65), uv_scale=0.55, rough_bias=0.05, weather_strength=0.35, ao_strength=0.42
    )
    mats["curb"] = A.make_cc0_weathered_material(
        "A1_Curb", "weathered_concrete",
        tint_rgb=(0.64, 0.62, 0.59), uv_scale=0.50, rough_bias=0.10, weather_strength=0.40, ao_strength=0.45
    )
    mats["road_white"] = common.make_principled_material("A1_RoadWhite", (0.78, 0.77, 0.73), 0.78, 0.0)
    mats["tactile_yellow"] = common.make_principled_material("A1_TactileYellow", (0.72, 0.54, 0.12), 0.72, 0.0)
    mats["context_ground"] = common.make_principled_material("A1_ContextGround", (0.36, 0.35, 0.32), 0.92, 0.0)

    # Kit detail materials
    mats["glass"] = A.make_glass_material("A1_WindowGlass", (0.05, 0.09, 0.12), 0.07)
    mats["alu_frame"] = common.make_principled_material("A1_AluFrame", (0.22, 0.24, 0.26), 0.34, 0.78)
    mats["white_railing"] = common.make_principled_material("A1_WhiteRailing", (0.82, 0.81, 0.78), 0.42, 0.35)
    mats["stainless"] = common.make_principled_material("A1_StainlessSteel", (0.84, 0.86, 0.88), 0.20, 0.92)
    mats["shutter_wood"] = A.make_cc0_weathered_material(
        "A1_ShutterWood", "boardwalk_wood",
        tint_rgb=(0.42, 0.21, 0.12), uv_scale=0.80, rough_bias=0.05, weather_strength=0.28, ao_strength=0.45
    )
    mats["shutter_teal"] = common.make_principled_material("A1_ShutterTeal", (0.14, 0.34, 0.33), 0.58, 0.05)
    mats["ac_body"] = common.make_principled_material("A1_ACBody", (0.76, 0.74, 0.68), 0.52, 0.15)
    mats["ac_dark"] = common.make_principled_material("A1_ACDark", (0.08, 0.09, 0.10), 0.62, 0.35)
    mats["awning_red"] = common.make_principled_material("A1_AwningRed", (0.58, 0.15, 0.11), 0.68, 0.0)
    mats["awning_blue"] = common.make_principled_material("A1_AwningBlue", (0.11, 0.26, 0.44), 0.62, 0.08)
    mats["sign_red"] = common.make_principled_material("A1_SignRed", (0.64, 0.10, 0.08), 0.38, 0.08)
    mats["sign_gold"] = common.make_principled_material("A1_SignGold", (0.78, 0.58, 0.18), 0.32, 0.55)
    mats["sign_green"] = common.make_principled_material("A1_SignGreen", (0.09, 0.32, 0.20), 0.40, 0.05)
    mats["shutter_roller"] = common.make_principled_material("A1_RollerShutter", (0.48, 0.50, 0.52), 0.42, 0.70)
    mats["foliage"] = common.make_principled_material("A1_PlanterFoliage", (0.13, 0.31, 0.10), 0.62, 0.0)
    mats["solar_tube"] = common.make_principled_material("A1_SolarTube", (0.04, 0.07, 0.14), 0.12, 0.25)
    mats["pvc_pipe"] = common.make_principled_material("A1_PVCPipe", (0.66, 0.67, 0.65), 0.48, 0.05)
    mats["plastic_stool"] = common.make_principled_material("A1_PlasticStool", (0.68, 0.18, 0.14), 0.40, 0.0)
    mats["fabric_cloth"] = common.make_principled_material("A1_FabricCloth", (0.75, 0.68, 0.55), 0.85, 0.0)
    return mats


# ---------------------------------------------------------------------------
# Pierced Recessed-Window Facade Bay Builder (True 0.22m Recess!)
# ---------------------------------------------------------------------------
def add_pierced_wall_bay(
    bm: bmesh.types.BMesh,
    x_center: float,
    y_bot: float,
    z_front: float,
    bay_w: float,
    fl_h: float,
    win_w: float,
    win_h: float,
    sill_h: float,
    recess_d: float = 0.22,
    wall_mat: int = 0,
    recess_mat: int = 1,
    glass_mat: int = 2,
    trim_mat: int = 3,
    add_sill_ledge: bool = True,
):
    """Build a front-facing (+Z) facade bay with genuine recessed window opening of depth `recess_d`."""
    x0 = x_center - bay_w * 0.5
    x1 = x_center + bay_w * 0.5
    wx0 = x_center - win_w * 0.5
    wx1 = x_center + win_w * 0.5
    wy0 = y_bot + sill_h
    wy1 = wy0 + win_h
    y_top = y_bot + fl_h

    # Wall thickness around opening = recess_d + 0.10
    z_mid = z_front - recess_d * 0.5

    # Bottom spandrel
    if wy0 > y_bot + 0.02:
        A.add_bm_box(bm, x_center, (y_bot + wy0) * 0.5, z_mid, bay_w, wy0 - y_bot, recess_d, wall_mat, 0.35)
    # Top lintel
    if y_top > wy1 + 0.02:
        A.add_bm_box(bm, x_center, (wy1 + y_top) * 0.5, z_mid, bay_w, y_top - wy1, recess_d, wall_mat, 0.35)
    # Left pier
    lw = wx0 - x0
    if lw > 0.02:
        A.add_bm_box(bm, x0 + lw * 0.5, (wy0 + wy1) * 0.5, z_mid, lw, win_h, recess_d, wall_mat, 0.35)
    # Right pier
    rw = x1 - wx1
    if rw > 0.02:
        A.add_bm_box(bm, wx1 + rw * 0.5, (wy0 + wy1) * 0.5, z_mid, rw, win_h, recess_d, wall_mat, 0.35)

    # Recessed backing wall + interior glass plane at z_front - recess_d
    A.add_bm_box(bm, x_center, (wy0 + wy1) * 0.5, z_front - recess_d - 0.05, win_w + 0.06, win_h + 0.06, 0.08, glass_mat, 0.5)

    # Protruding sill & drip brow for crisp noon sunlight shadow
    if add_sill_ledge:
        A.add_bm_box(bm, x_center, wy0 - 0.04, z_front + 0.045, win_w + 0.16, 0.075, recess_d + 0.09, trim_mat, 0.5)
        A.add_bm_box(bm, x_center, wy1 + 0.045, z_front + 0.05, win_w + 0.18, 0.085, recess_d + 0.10, trim_mat, 0.5)


# ---------------------------------------------------------------------------
# Building Shell Builders (A1 High-Detail Structural Shells)
# ---------------------------------------------------------------------------
def build_qilou_shell(mats: dict, instances: dict, col) -> bpy.types.Object:
    spec = A.QILOU_SPEC
    bm = bmesh.new()
    mat_list = [
        mats["qilou_plaster"],   # 0
        mats["recess_wall"],     # 1
        mats["glass"],           # 2
        mats["qilou_trim"],      # 3
        mats["concrete_roof"],   # 4
        mats["shutter_roller"],  # 5
        mats["selfbuilt_plinth"],# 6
    ]

    x0, x1 = spec["x0"], spec["x1"]
    xc = (x0 + x1) * 0.5
    w = x1 - x0
    zf, zb = spec["z_front"], spec["z_back"]
    az = spec["arcade_z"]  # -3.8m (clear depth inside 0.55m columns = 3.18m >= 3.0m!)
    gf_h = spec["gf_h"]
    fl_h = spec["fl_h"]
    roof_y = A.QILOU_ROOF_Y

    # 1F Rear structural volume behind arcade (Z: -12.0 to -3.8)
    A.add_bm_box(bm, xc, gf_h * 0.5, (zb + az) * 0.5, w, gf_h, az - zb, 0, 0.3)
    # 1F Arcade ceiling beam & floor slab at Y=gf_h (overhanging from -3.8 to 0.0)
    A.add_bm_box(bm, xc, gf_h - 0.18, (az + zf) * 0.5, w, 0.36, zf - az, 3, 0.35)
    # Arcade front transverse lintel beam along Z=-0.35
    A.add_bm_box(bm, xc, gf_h - 0.42, spec["col_z"], w, 0.52, 0.52, 3, 0.35)
    # Arcade raised tile floor apron (Z=-3.8..0.0)
    A.add_bm_box(bm, xc, 0.16, (az + zf) * 0.5, w, 0.08, zf - az, 6, 0.4)

    # 1F Shopfronts recessed inside arcade at Z = -3.8
    for bi in range(spec["n_bays"]):
        bx = x0 + (bi + 0.5) * spec["bay_w"]
        # Shop opening with corrugated roller shutter / glass storefront
        if bi in (1, 4):
            # Partially closed roller shutter
            A.add_bm_box(bm, bx, 2.55, az + 0.06, 2.8, 1.5, 0.12, 5, 0.6)
            A.add_bm_box(bm, bx, 0.95, az - 0.02, 2.8, 1.7, 0.12, 2, 0.5)
        else:
            # Open glass storefront with recessed doorway
            A.add_bm_box(bm, bx, 1.65, az - 0.04, 2.9, 3.0, 0.12, 2, 0.5)
            A.add_bm_box(bm, bx, 3.35, az + 0.08, 3.2, 0.38, 0.20, 3, 0.4)
        # Arcade ceiling cross-beams between columns and shop wall
        A.add_bm_box(bm, x0 + bi * spec["bay_w"], gf_h - 0.36, (az + spec["col_z"]) * 0.5, 0.38, 0.32, abs(az - spec["col_z"]), 3, 0.4)

    # Upper floors core massing (behind front facade recess, Z: -12.0 to -0.40)
    upper_h = spec["n_upper"] * fl_h
    A.add_bm_box(bm, xc, gf_h + upper_h * 0.5, (zb + (zf - 0.40)) * 0.5, w, upper_h, abs(zb - (zf - 0.40)), 0, 0.3)

    # Upper floors front pierced facade (2F, 3F, 4F) with real 0.24m recessed windows
    for fi in range(spec["n_upper"]):
        yb = gf_h + fi * fl_h
        # Horizontal floor cornice band
        A.add_bm_box(bm, xc, yb + 0.08, zf + 0.08, w + 0.16, 0.22, 0.24, 3, 0.4)
        for bi, btype in enumerate(spec["bay_types"]):
            bx = x0 + (bi + 0.5) * spec["bay_w"]
            # Pilaster divider on bay edge
            A.add_bm_box(bm, x0 + bi * spec["bay_w"], yb + fl_h * 0.5, zf + 0.07, 0.36, fl_h, 0.18, 3, 0.4)
            if btype == "pediment_double_c":
                # Twin arched windows side by side
                add_pierced_wall_bay(bm, bx - 0.92, yb, zf, 1.84, fl_h, 1.05, 1.95, 0.82, 0.24, 0, 1, 2, 3)
                add_pierced_wall_bay(bm, bx + 0.92, yb, zf, 1.84, fl_h, 1.05, 1.95, 0.82, 0.24, 0, 1, 2, 3)
                instances["Kit_QilouArchShutter"].append(((bx - 0.92, yb + 1.795, zf - 0.10), 0.0, (0.95, 1.0, 1.0)))
                instances["Kit_QilouArchShutter"].append(((bx + 0.92, yb + 1.795, zf - 0.10), 0.0, (0.95, 1.0, 1.0)))
            elif btype == "balcony_shutter_b":
                add_pierced_wall_bay(bm, bx, yb, zf, spec["bay_w"], fl_h, 1.85, 2.15, 0.45, 0.24, 0, 1, 2, 3)
                # French balcony slab + railing kit
                A.add_bm_box(bm, bx, yb + 0.12, zf + 0.34, 2.5, 0.16, 0.72, 3, 0.4)
                instances["Kit_BalconyRailing"].append(((bx, yb + 0.20, zf + 0.65), 0.0, (0.72, 0.92, 0.85)))
                instances["Kit_QilouArchShutter"].append(((bx, yb + 1.52, zf - 0.10), 0.0, (1.58, 1.08, 1.0)))
            else:
                add_pierced_wall_bay(bm, bx, yb, zf, spec["bay_w"], fl_h, 1.65, 1.95, 0.80, 0.24, 0, 1, 2, 3)
                instances["Kit_QilouArchShutter"].append(((bx, yb + 1.775, zf - 0.10), 0.0, (1.42, 1.0, 1.0)))
            # Molded spandrel relief panel below window
            A.add_bm_box(bm, bx, yb + 0.46, zf + 0.05, 2.4, 0.42, 0.10, 3, 0.5)
        # Rightmost pilaster
        A.add_bm_box(bm, x1, yb + fl_h * 0.5, zf + 0.07, 0.38, fl_h, 0.18, 3, 0.4)

    # Ornate Hainan/Nanyang Stepped Parapet Roofline (referencing Haikou Zhongshan & Snack St)
    A.add_bm_box(bm, xc, roof_y + 0.15, (zb + zf) * 0.5, w, 0.30, zf - zb, 4, 0.25)
    # Perimeter parapet walls (rear, left, right)
    A.add_bm_box(bm, xc, roof_y + 0.65, zb + 0.18, w, 1.0, 0.32, 0, 0.35)
    A.add_bm_box(bm, x0 + 0.18, roof_y + 0.65, (zb + zf) * 0.5, 0.32, 1.0, zf - zb, 0, 0.35)
    A.add_bm_box(bm, x1 - 0.18, roof_y + 0.65, (zb + zf) * 0.5, 0.32, 1.0, zf - zb, 0, 0.35)
    # Front decorative stepped pediment + cornice + finial piers
    A.add_bm_box(bm, xc, roof_y + 0.18, zf + 0.18, w + 0.36, 0.32, 0.44, 3, 0.4)
    A.add_bm_box(bm, xc, roof_y + 0.85, zf - 0.12, w, 1.05, 0.34, 3, 0.4)
    # Raised central baroque crest above bays 2-3 (X=-16..-8)
    A.add_bm_box(bm, -12.0, roof_y + 1.65, zf - 0.10, 8.2, 0.85, 0.38, 3, 0.4)
    A.add_bm_box(bm, -12.0, roof_y + 2.22, zf - 0.08, 4.6, 0.48, 0.42, 3, 0.4)
    for bi in range(spec["n_bays"] + 1):
        px = x0 + bi * spec["bay_w"]
        # Finial posts along parapet
        A.add_bm_box(bm, px, roof_y + 1.60, zf - 0.08, 0.44, 0.95, 0.44, 3, 0.5)
        A.add_bm_box(bm, px, roof_y + 2.20, zf - 0.08, 0.26, 0.34, 0.26, 3, 0.5)

    # Roof stair penthouse
    A.add_bm_box(bm, -20.5, roof_y + 1.35, -8.5, 3.6, 2.5, 4.2, 0, 0.35)

    # Qilou Ground-Floor Colonnade Pillars (7 pillars at 4m spacing -> Kit_QilouPillar)
    for bi in range(spec["n_bays"] + 1):
        px = x0 + bi * spec["bay_w"]
        if bi == 0:
            px += 0.28
        elif bi == spec["n_bays"]:
            px -= 0.28
        instances["Kit_QilouPillar"].append(((px, 0.16, spec["col_z"]), 0.0, (1.0, 1.0, 1.0)))

    # Qilou Street Life Props
    # Projecting shop signs & fascia signs
    instances["Kit_ShopSignH"].append(((-18.0, 3.85, zf + 0.16), 0.0, (1.05, 1.0, 1.0)))
    instances["Kit_ShopSignH"].append(((-10.0, 3.85, zf + 0.16), 0.0, (1.20, 1.0, 1.0)))
    instances["Kit_ShopSignH"].append(((-2.2, 3.85, zf + 0.16), 0.0, (0.95, 1.0, 1.0)))
    instances["Kit_ShopSignV"].append(((-16.0, 6.2, zf + 0.48), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_ShopSignV"].append(((-4.0, 6.8, zf + 0.48), 0.0, (1.0, 1.15, 1.0)))
    # AC units on Qilou facade (selective bays, varied heights)
    instances["Kit_ACUnitBracket"].append(((-21.3, 5.1, zf + 0.24), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_ACUnitBracket"].append(((-13.3, 8.5, zf + 0.24), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_ACUnitBracket"].append(((-5.3, 5.1, zf + 0.24), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_ACUnitBracket"].append(((-1.1, 8.5, zf + 0.24), 0.0, (1.0, 1.0, 1.0)))
    # Planter boxes & arcade stools/tables & bollards
    for px in (-21.8, -14.2, -6.2, -2.0):
        instances["Kit_PlanterBox"].append(((px, 0.16, 0.45), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_ArcadeTableSet"].append(((-10.0, 0.18, -2.1), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_ArcadeTableSet"].append(((-6.0, 0.18, -2.2), 18.0, (1.0, 1.0, 1.0)))
    instances["Kit_UtilityBoxPipe"].append(((-0.22, 0.16, 0.05), 0.0, (1.0, 1.0, 1.0)))
    # Rooftop Solar Water Heaters & Water Tanks on Qilou Roof
    instances["Kit_SolarHeater"].append(((-14.5, roof_y + 0.30, -5.5), 0.0, (1.05, 1.05, 1.05)))
    instances["Kit_SolarHeater"].append(((-9.5, roof_y + 0.30, -5.5), 0.0, (1.05, 1.05, 1.05)))
    instances["Kit_WaterTank"].append(((-4.2, roof_y + 0.30, -7.8), 0.0, (1.05, 1.05, 1.05)))

    return A.finalize_bmesh_object(spec["name"], bm, mat_list, collection=col)


def build_selfbuilt_shell(mats: dict, instances: dict, col) -> bpy.types.Object:
    spec = A.SELFBUILT_SPEC
    bm = bmesh.new()
    mat_list = [
        mats["selfbuilt_tile"],   # 0
        mats["recess_wall"],      # 1
        mats["glass"],            # 2
        mats["selfbuilt_plinth"], # 3
        mats["concrete_roof"],    # 4
        mats["shutter_roller"],   # 5
        mats["qilou_trim"],       # 6
    ]

    x0, x1 = spec["x0"], spec["x1"]
    xc = (x0 + x1) * 0.5
    w = x1 - x0
    zf, zb = spec["z_front"], spec["z_back"]
    gf_h = spec["gf_h"]
    fl_h = spec["fl_h"]
    roof_y = A.SELFBUILT_ROOF_Y

    # Core structural body behind front 0.42m facade recess plane (keeps 1F & upper recessed glass completely open)
    A.add_bm_box(bm, xc, roof_y * 0.5, (zb + (zf - 0.44)) * 0.5, w, roof_y, abs(zb - (zf - 0.44)), 0, 0.45)

    # 1F Street Shops (Z = 0.0, Y = 0..3.8m)
    for bi in range(spec["n_bays"]):
        bx = x0 + (bi + 0.5) * spec["bay_w"]
        if bi == 2:
            # Residential stair lobby recessed doorway
            add_pierced_wall_bay(bm, bx, 0.14, zf, spec["bay_w"], gf_h - 0.14, 1.8, 2.6, 0.0, 0.35, 3, 1, 2, 6, False)
        else:
            # Commercial shopfront with recessed glazing & partial shutter
            add_pierced_wall_bay(bm, bx, 0.14, zf, spec["bay_w"], gf_h - 0.14, 3.0, 2.75, 0.0, 0.28, 3, 1, 2, 6, False)
            if bi in (0, 3):
                A.add_bm_box(bm, bx, 2.45, zf - 0.14, 2.95, 0.85, 0.08, 5, 0.6)
        # Ground-floor shop awnings on alternating bays
        if bi in (0, 1, 3, 4):
            instances["Kit_ShopAwning"].append(((bx, 3.35, zf + 0.04), 0.0, (0.96, 1.0, 1.0)))

    # Upper Floors (2F–6F: 5 floors) with real 0.22m window recesses, varied bays (consecutive repeat <= 1!)
    for fi in range(spec["n_upper"]):
        yb = gf_h + fi * fl_h
        # Horizontal floor drip-edge band
        A.add_bm_box(bm, xc, yb + 0.04, zf + 0.04, w + 0.08, 0.14, 0.16, 6, 0.4)
        for bi, btype in enumerate(spec["bay_types"]):
            bx = x0 + (bi + 0.5) * spec["bay_w"]
            # Slight floor-based variation so vertical stacks also feel organic/lived-in
            if btype == "balcony_cage":
                add_pierced_wall_bay(bm, bx, yb, zf, spec["bay_w"], fl_h, 2.2, 2.15, 0.20, 0.24, 0, 1, 2, 6)
                # Cantilevered concrete balcony slab (1.05m projection)
                A.add_bm_box(bm, bx, yb + 0.09, zf + 0.52, 3.35, 0.16, 1.08, 6, 0.4)
                instances["Kit_WindowRecessFrame"].append(((bx, yb + 1.275, zf - 0.12), 0.0, (1.10, 1.15, 1.0)))
                instances["Kit_BalconyRailing"].append(((bx, yb + 0.17, zf + 0.98), 0.0, (0.96, 1.0, 1.0)))
                if fi in (0, 2, 4):
                    instances["Kit_SecurityGrille"].append(((bx, yb + 1.35, zf + 0.72), 0.0, (1.42, 1.12, 1.35)))
                if fi in (1, 3):
                    instances["Kit_BalconyClothes"].append(((bx, yb + 1.95, zf + 0.82), 0.0, (1.0, 1.0, 1.0)))
            elif btype == "double_win_ac":
                add_pierced_wall_bay(bm, bx, yb, zf, spec["bay_w"], fl_h, 1.95, 1.55, 0.90, 0.24, 0, 1, 2, 6)
                instances["Kit_WindowRecessFrame"].append(((bx, yb + 1.675, zf - 0.12), 0.0, (0.98, 0.85, 1.0)))
                instances["Kit_ACUnitBracket"].append(((bx + 1.38, yb + 0.88, zf + 0.24), 0.0, (1.0, 1.0, 1.0)))
                if fi in (0, 1, 3):
                    instances["Kit_SecurityGrille"].append(((bx, yb + 1.68, zf + 0.16), 0.0, (0.98, 0.86, 0.95)))
            elif btype == "stair_vent":
                # Recessed stairwell vertical window band
                add_pierced_wall_bay(bm, bx, yb, zf, spec["bay_w"], fl_h, 1.25, 2.25, 0.42, 0.26, 3, 1, 2, 6)
                instances["Kit_WindowRecessFrame"].append(((bx, yb + 1.545, zf - 0.14), 0.0, (0.62, 1.22, 1.0)))
            elif btype == "balcony_open":
                add_pierced_wall_bay(bm, bx, yb, zf, spec["bay_w"], fl_h, 2.15, 2.10, 0.22, 0.24, 0, 1, 2, 6)
                A.add_bm_box(bm, bx, yb + 0.09, zf + 0.48, 3.25, 0.16, 1.00, 6, 0.4)
                instances["Kit_WindowRecessFrame"].append(((bx, yb + 1.27, zf - 0.12), 0.0, (1.08, 1.12, 1.0)))
                instances["Kit_BalconyRailing"].append(((bx, yb + 0.17, zf + 0.92), 0.0, (0.94, 1.0, 1.0)))
                if fi % 2 == 0:
                    instances["Kit_ACUnitBracket"].append(((bx - 1.38, yb + 0.55, zf + 0.24), 0.0, (1.0, 1.0, 1.0)))
                else:
                    instances["Kit_PlanterBox"].append(((bx + 0.7, yb + 0.18, zf + 0.65), 0.0, (0.65, 0.75, 0.65)))
            else:  # double_win_grille
                add_pierced_wall_bay(bm, bx, yb, zf, spec["bay_w"], fl_h, 2.05, 1.58, 0.88, 0.24, 0, 1, 2, 6)
                instances["Kit_WindowRecessFrame"].append(((bx, yb + 1.67, zf - 0.12), 0.0, (1.02, 0.86, 1.0)))
                instances["Kit_SecurityGrille"].append(((bx, yb + 1.68, zf + 0.16), 0.0, (1.02, 0.88, 0.98)))
                if fi in (0, 2, 4):
                    instances["Kit_ACUnitBracket"].append(((bx - 1.40, yb + 0.90, zf + 0.24), 0.0, (1.0, 1.0, 1.0)))

    # West alley side-wall windows (so eye camera looking into alley sees real recessed side windows too)
    for fi in range(spec["n_upper"]):
        yb = gf_h + fi * fl_h
        A.add_bm_box(bm, x0 - 0.03, yb + 1.6, -4.5, 0.10, 1.3, 1.2, 2, 0.5)
        A.add_bm_box(bm, x0 - 0.06, yb + 0.92, -4.5, 0.16, 0.08, 1.35, 6, 0.5)

    # Rooftop Parapet & Stair Bulkhead
    A.add_bm_box(bm, xc, roof_y + 0.14, (zb + zf) * 0.5, w, 0.28, zf - zb, 4, 0.25)
    ph = spec["parapet_h"]
    A.add_bm_box(bm, xc, roof_y + ph * 0.5, zf - 0.14, w, ph, 0.28, 0, 0.4)
    A.add_bm_box(bm, xc, roof_y + ph * 0.5, zb + 0.14, w, ph, 0.28, 0, 0.4)
    A.add_bm_box(bm, x0 + 0.14, roof_y + ph * 0.5, (zb + zf) * 0.5, 0.28, ph, zf - zb, 0, 0.4)
    A.add_bm_box(bm, x1 - 0.14, roof_y + ph * 0.5, (zb + zf) * 0.5, 0.28, ph, zf - zb, 0, 0.4)
    # Stairwell penthouse on roof
    A.add_bm_box(bm, 11.5, roof_y + 1.45, -8.8, 4.2, 2.7, 4.4, 3, 0.35)

    # Street-level life objects on 6F Self-built
    instances["Kit_ShopSignH"].append(((3.6, 3.65, zf + 0.14), 0.0, (1.0, 0.95, 1.0)))
    instances["Kit_ShopSignH"].append(((15.5, 3.65, zf + 0.14), 0.0, (1.15, 0.95, 1.0)))
    instances["Kit_ShopSignV"].append(((7.4, 6.4, zf + 0.50), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_UtilityBoxPipe"].append(((1.72, 0.16, zf + 0.10), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_UtilityBoxPipe"].append(((13.4, 0.16, zf + 0.10), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_PlanterBox"].append(((5.4, 0.16, 0.55), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_PlanterBox"].append(((13.6, 0.16, 0.55), 0.0, (1.0, 1.0, 1.0)))
    instances["Kit_ArcadeTableSet"].append(((8.2, 0.16, 0.82), 12.0, (0.95, 0.95, 0.95)))

    # Rooftop Solar Water Heaters (x3) & Stainless Water Tanks (x2) — clearly visible in 300m aerial!
    instances["Kit_SolarHeater"].append(((5.2, roof_y + 0.28, -4.5), 0.0, (1.15, 1.15, 1.15)))
    instances["Kit_SolarHeater"].append(((9.4, roof_y + 0.28, -4.5), 0.0, (1.15, 1.15, 1.15)))
    instances["Kit_SolarHeater"].append(((15.8, roof_y + 0.28, -4.5), 0.0, (1.15, 1.15, 1.15)))
    instances["Kit_WaterTank"].append(((17.8, roof_y + 0.28, -8.5), 0.0, (1.12, 1.12, 1.12)))
    instances["Kit_WaterTank"].append(((15.2, roof_y + 0.28, -8.5), 0.0, (1.05, 1.05, 1.05)))

    return A.finalize_bmesh_object(spec["name"], bm, mat_list, collection=col)


def build_tower_shell(mats: dict, instances: dict, col) -> bpy.types.Object:
    """24-story Sanya Coastal Residential High-Rise (behind Qilou & Self-built)."""
    spec = A.TOWER_SPEC
    bm = bmesh.new()
    mat_list = [
        mats["tower_stucco"],     # 0
        mats["recess_wall"],      # 1
        mats["glass"],            # 2
        mats["tower_band"],       # 3
        mats["concrete_roof"],    # 4
        mats["selfbuilt_plinth"], # 5
    ]

    x0, x1 = spec["x0"], spec["x1"]
    xc = (x0 + x1) * 0.5
    w = x1 - x0
    zf, zb = spec["z_front"], spec["z_back"]
    gf_h = spec["gf_h"]
    fl_h = spec["fl_h"]
    roof_y = A.TOWER_ROOF_Y

    # Ground-floor podium lobby (Y=0..4.5)
    A.add_bm_box(bm, xc, gf_h * 0.5, (zb + zf) * 0.5, w, gf_h, zf - zb, 5, 0.25)

    # Twin-wing structural cores (central recessed core between X=-4..+4 recessed by 1.8m for authentic Sanya skyline)
    upper_h = spec["n_upper"] * fl_h
    # Left wing (X=-16..-4)
    A.add_bm_box(bm, -10.0, gf_h + upper_h * 0.5, (zb + (zf - 0.9)) * 0.5, 12.0, upper_h, abs(zb - (zf - 0.9)), 0, 0.20)
    # Right wing (X=+4..+16)
    A.add_bm_box(bm, 10.0, gf_h + upper_h * 0.5, (zb + (zf - 0.9)) * 0.5, 12.0, upper_h, abs(zb - (zf - 0.9)), 0, 0.20)
    # Central recessed core (X=-4..+4, recessed to zf - 2.0)
    A.add_bm_box(bm, 0.0, gf_h + upper_h * 0.5, (zb + (zf - 2.0)) * 0.5, 8.2, upper_h, abs(zb - (zf - 2.0)), 3, 0.22)

    # 23 upper floors: horizontal slab bands, recessed loggia dividers, recessed windows & instanced railings
    for fi in range(spec["n_upper"]):
        yb = gf_h + fi * fl_h
        # Continuous horizontal concrete slab bands on wings & core (signature Sanya residential rhythm!)
        A.add_bm_box(bm, -10.0, yb + 0.09, zf - 0.12, 12.3, 0.20, 1.35, 3, 0.25)
        A.add_bm_box(bm, 10.0, yb + 0.09, zf - 0.12, 12.3, 0.20, 1.35, 3, 0.25)
        A.add_bm_box(bm, 0.0, yb + 0.09, zf - 1.65, 8.1, 0.20, 0.85, 3, 0.25)

        for bi, btype in enumerate(spec["bay_types"]):
            bx = x0 + (bi + 0.5) * spec["bay_w"]
            if btype == "core_recess":
                # Central core recessed narrow window
                A.add_bm_box(bm, bx, yb + 1.45, zf - 1.98, 1.9, 1.65, 0.12, 2, 0.4)
                # Vertical fin between bays
                A.add_bm_box(bm, x0 + bi * spec["bay_w"], yb + fl_h * 0.5, zf - 1.65, 0.34, fl_h, 0.85, 3, 0.3)
            elif btype in ("corner_loggia", "recessed_balcony"):
                # Deep recessed loggia (0.9m recess) with side divider walls & dark glazing behind
                A.add_bm_box(bm, bx, yb + 1.40, zf - 0.88, 3.1, 2.25, 0.10, 2, 0.4)
                A.add_bm_box(bm, x0 + bi * spec["bay_w"] + 0.16, yb + fl_h * 0.5, zf - 0.38, 0.32, fl_h, 1.05, 0, 0.25)
                if bi == 7:
                    A.add_bm_box(bm, x1 - 0.16, yb + fl_h * 0.5, zf - 0.38, 0.32, fl_h, 1.05, 0, 0.25)
                # Instanced white balcony railing
                instances["Kit_BalconyRailing"].append(((bx, yb + 0.19, zf + 0.44), 0.0, (1.05, 0.96, 0.95)))
                # Every 3rd floor add an AC unit in loggia corner
                if (fi + bi) % 3 == 0:
                    instances["Kit_ACUnitBracket"].append(((bx + 1.25, yb + 0.65, zf - 0.30), 0.0, (0.95, 0.95, 0.95)))
            else:  # wide_window
                # Slight forward projecting bay with recessed window & white frame
                add_pierced_wall_bay(bm, bx, yb, zf + 0.15, spec["bay_w"], fl_h, 2.45, 1.75, 0.72, 0.24, 0, 1, 2, 3, False)
                instances["Kit_WindowRecessFrame"].append(((bx, yb + 1.595, zf + 0.02), 0.0, (1.22, 0.95, 1.0)))

    # Side walls (East & West) recessed window accents for aerial & oblique drive readability
    for fi in range(0, spec["n_upper"], 2):
        yb = gf_h + fi * fl_h
        for side_x in (x0 - 0.04, x1 + 0.04):
            A.add_bm_box(bm, side_x, yb + 1.5, -18.5, 0.10, 1.6, 2.2, 2, 0.4)
            A.add_bm_box(bm, side_x, yb + 1.5, -22.5, 0.10, 1.6, 2.2, 2, 0.4)

    # Rooftop Slab, Parapet, Architectural Pergola Crown & Elevator Machine Room
    A.add_bm_box(bm, xc, roof_y + 0.18, (zb + zf) * 0.5, w, 0.36, zf - zb, 4, 0.20)
    ph = spec["parapet_h"]
    A.add_bm_box(bm, xc, roof_y + ph * 0.5, zf - 0.16, w, ph, 0.32, 3, 0.3)
    A.add_bm_box(bm, xc, roof_y + ph * 0.5, zb + 0.16, w, ph, 0.32, 3, 0.3)
    A.add_bm_box(bm, x0 + 0.16, roof_y + ph * 0.5, (zb + zf) * 0.5, 0.32, ph, zf - zb, 3, 0.3)
    A.add_bm_box(bm, x1 - 0.16, roof_y + ph * 0.5, (zb + zf) * 0.5, 0.32, ph, zf - zb, 3, 0.3)

    # Central elevator overrun & twin coastal decorative trellis frames (as in sanya_river_01.jpg)
    A.add_bm_box(bm, 0.0, roof_y + 2.1, -21.8, 7.6, 3.9, 5.8, 3, 0.25)
    # Decorative rooftop perimeter pergola beam
    for bx_p in (-14.5, -10.0, -5.5, 5.5, 10.0, 14.5):
        A.add_bm_box(bm, bx_p, roof_y + 2.0, zf - 0.5, 0.45, 2.6, 0.45, 3, 0.4)
    A.add_bm_box(bm, -10.0, roof_y + 3.25, zf - 0.5, 10.2, 0.35, 0.65, 3, 0.4)
    A.add_bm_box(bm, 10.0, roof_y + 3.25, zf - 0.5, 10.2, 0.35, 0.65, 3, 0.4)

    # Rooftop Solar Water Heater Banks (x6) & Large Stainless Water Tanks (x4) on 24F Tower Roof!
    for sx in (-13.0, -9.2, -5.4, 5.4, 9.2, 13.0):
        instances["Kit_SolarHeater"].append(((sx, roof_y + 0.36, -18.2), 0.0, (1.35, 1.35, 1.35)))
    for tx in (-11.5, -8.5, 8.5, 11.5):
        instances["Kit_WaterTank"].append(((tx, roof_y + 0.36, -22.8), 0.0, (1.30, 1.30, 1.30)))

    return A.finalize_bmesh_object(spec["name"], bm, mat_list, collection=col)


# ---------------------------------------------------------------------------
# Kit Prototypes (Centered at Origin for Geometry Nodes & Three.js InstancedMesh)
# ---------------------------------------------------------------------------
def build_kit_prototypes(mats: dict, proto_col) -> dict:
    protos = {}

    # 1. Kit_WindowRecessFrame (2.0m W x 1.8m H aluminum sliding frame + mullion)
    bm = bmesh.new()
    ml = [mats["alu_frame"], mats["glass"]]
    # Outer frame
    A.add_bm_box(bm, 0.0, 0.88, 0.0, 2.0, 0.07, 0.12, 0, 1.0)
    A.add_bm_box(bm, 0.0, -0.88, 0.0, 2.0, 0.07, 0.12, 0, 1.0)
    A.add_bm_box(bm, -0.96, 0.0, 0.0, 0.07, 1.8, 0.12, 0, 1.0)
    A.add_bm_box(bm, 0.96, 0.0, 0.0, 0.07, 1.8, 0.12, 0, 1.0)
    # Center vertical mullion + horizontal transom bar
    A.add_bm_box(bm, 0.0, 0.0, 0.01, 0.055, 1.74, 0.09, 0, 1.0)
    A.add_bm_box(bm, 0.0, 0.36, 0.01, 1.90, 0.045, 0.08, 0, 1.0)
    protos["Kit_WindowRecessFrame"] = A.finalize_bmesh_object("Kit_WindowRecessFrame", bm, ml, proto_col)

    # 2. Kit_QilouArchShutter (1.15m W x 1.90m H Nanyang louvered wooden shutter + arched transom)
    bm = bmesh.new()
    ml = [mats["shutter_wood"], mats["shutter_teal"], mats["qilou_trim"]]
    # Outer frame
    A.add_bm_box(bm, -0.53, 0.0, 0.0, 0.07, 1.90, 0.12, 0, 1.0)
    A.add_bm_box(bm, 0.53, 0.0, 0.0, 0.07, 1.90, 0.12, 0, 1.0)
    A.add_bm_box(bm, 0.0, 0.92, 0.0, 1.14, 0.08, 0.12, 2, 1.0)
    A.add_bm_box(bm, 0.0, -0.92, 0.0, 1.14, 0.08, 0.12, 2, 1.0)
    A.add_bm_box(bm, 0.0, 0.42, 0.01, 1.06, 0.06, 0.10, 0, 1.0)
    # Left & right louvered shutter leaves (slightly angled open for lived-in depth!)
    A.add_bm_box_rot(bm, -0.26, -0.25, 0.04, 0.46, 1.28, 0.045, rot_y_deg=14.0, mat_idx=0, uv_scale=1.0)
    A.add_bm_box_rot(bm, 0.26, -0.25, 0.04, 0.46, 1.28, 0.045, rot_y_deg=-10.0, mat_idx=0, uv_scale=1.0)
    # Slatted louver ribs
    for k in range(8):
        ly = -0.78 + k * 0.15
        A.add_bm_box(bm, -0.26, ly, 0.065, 0.36, 0.035, 0.04, 1, 1.0)
        A.add_bm_box(bm, 0.26, ly, 0.065, 0.36, 0.035, 0.04, 1, 1.0)
    # Arched transom fanlight spokes
    for ang in (-45, 0, 45):
        A.add_bm_box_rot(bm, 0.0, 0.64, 0.02, 0.04, 0.42, 0.06, rot_z_deg=ang, mat_idx=2, uv_scale=1.0)
    protos["Kit_QilouArchShutter"] = A.finalize_bmesh_object("Kit_QilouArchShutter", bm, ml, proto_col)

    # 3. Kit_BalconyRailing (3.4m W x 1.05m H)
    bm = bmesh.new()
    ml = [mats["white_railing"], mats["alu_frame"]]
    # Top handrail & bottom rail
    A.add_bm_box(bm, 0.0, 1.02, 0.0, 3.4, 0.065, 0.075, 0, 1.0)
    A.add_bm_box(bm, 0.0, 0.12, 0.0, 3.4, 0.05, 0.05, 0, 1.0)
    # Side returns
    A.add_bm_box(bm, -1.68, 1.02, -0.45, 0.065, 0.065, 0.92, 0, 1.0)
    A.add_bm_box(bm, 1.68, 1.02, -0.45, 0.065, 0.065, 0.92, 0, 1.0)
    # Vertical balusters (15 bars)
    for i in range(15):
        bx = -1.65 + i * (3.30 / 14.0)
        A.add_bm_box(bm, bx, 0.56, 0.0, 0.032, 0.92, 0.032, 1 if i in (0, 7, 14) else 0, 1.0)
    protos["Kit_BalconyRailing"] = A.finalize_bmesh_object("Kit_BalconyRailing", bm, ml, proto_col)

    # 4. Kit_SecurityGrille (Anti-theft stainless cage protruding +Z)
    bm = bmesh.new()
    ml = [mats["stainless"], mats["awning_blue"]]
    gw, gh, gd = 2.15, 1.72, 0.40
    # Outer perimeter box bars
    for sy in (-gh * 0.5, gh * 0.5):
        A.add_bm_box(bm, 0.0, sy, gd * 0.5, gw, 0.03, 0.03, 0, 1.0)
        for sx in (-gw * 0.5, gw * 0.5):
            A.add_bm_box(bm, sx, sy, 0.0, 0.03, 0.03, gd, 0, 1.0)
    # Front vertical stainless bars
    for i in range(11):
        bx = -gw * 0.5 + i * (gw / 10.0)
        A.add_bm_box(bm, bx, 0.0, gd * 0.5, 0.022, gh, 0.022, 0, 1.0)
    # Horizontal stiffeners
    for sy in (-gh * 0.25, 0.0, gh * 0.25):
        A.add_bm_box(bm, 0.0, sy, gd * 0.5, gw, 0.022, 0.022, 0, 1.0)
    # Side bars
    for sx in (-gw * 0.5, gw * 0.5):
        A.add_bm_box(bm, sx, 0.0, 0.0, 0.022, gh, 0.022, 0, 1.0)
    # Sloped translucent/blue polycarbonate rain hood on top
    A.add_bm_box_rot(bm, 0.0, gh * 0.5 + 0.06, gd * 0.28, gw + 0.12, 0.025, gd + 0.14, rot_x_deg=14.0, mat_idx=1, uv_scale=1.0)
    protos["Kit_SecurityGrille"] = A.finalize_bmesh_object("Kit_SecurityGrille", bm, ml, proto_col)

    # 5. Kit_ACUnitBracket (Outdoor AC compressor + L-brackets + fan grille + pipe)
    bm = bmesh.new()
    ml = [mats["ac_body"], mats["ac_dark"], mats["stainless"], mats["pvc_pipe"]]
    # Main compressor body (0.84m W x 0.56m H x 0.34m D)
    A.add_bm_box(bm, 0.0, 0.0, 0.0, 0.84, 0.56, 0.34, 0, 1.0)
    # Circular fan shroud on front face (+Z)
    A.add_bm_cylinder(bm, -0.14, 0.0, 0.175, 0.21, 0.03, segments=16, axis="Z", mat_idx=1)
    # Horizontal louver slats on right front
    for k in range(4):
        A.add_bm_box(bm, 0.24, -0.15 + k * 0.10, 0.175, 0.24, 0.035, 0.02, 1, 1.0)
    # Twin L-brackets underneath + wall vertical mount
    for bx in (-0.28, 0.28):
        A.add_bm_box(bm, bx, -0.31, -0.02, 0.045, 0.045, 0.42, 2, 1.0)
        A.add_bm_box(bm, bx, -0.45, -0.21, 0.045, 0.34, 0.045, 2, 1.0)
        A.add_bm_box_rot(bm, bx, -0.42, -0.07, 0.035, 0.035, 0.34, rot_x_deg=-38.0, mat_idx=2, uv_scale=1.0)
    # Copper/PVC condensate hose curving down
    A.add_bm_cylinder(bm, 0.45, -0.22, -0.08, 0.022, 0.55, segments=8, axis="Y", mat_idx=3)
    protos["Kit_ACUnitBracket"] = A.finalize_bmesh_object("Kit_ACUnitBracket", bm, ml, proto_col)

    # 6. Kit_ShopAwning (3.6m W x 1.35m projection sloped corrugated canopy + supports)
    bm = bmesh.new()
    ml = [mats["awning_red"], mats["awning_blue"], mats["alu_frame"]]
    # Sloped canopy panels (alternating stripes)
    for i in range(6):
        sx = -1.5 + i * 0.60
        A.add_bm_box_rot(bm, sx, -0.22, 0.68, 0.59, 0.04, 1.42, rot_x_deg=22.0, mat_idx=i % 2, uv_scale=1.0)
    # Front scalloped valance flap
    A.add_bm_box(bm, 0.0, -0.60, 1.33, 3.60, 0.24, 0.03, 0, 1.0)
    # Metal struts
    for sx in (-1.65, 0.0, 1.65):
        A.add_bm_box_rot(bm, sx, -0.42, 0.55, 0.04, 0.04, 1.15, rot_x_deg=-16.0, mat_idx=2, uv_scale=1.0)
    protos["Kit_ShopAwning"] = A.finalize_bmesh_object("Kit_ShopAwning", bm, ml, proto_col)

    # 7. Kit_ShopSignH (Horizontal fascia signboard 3.4m W x 0.85m H)
    bm = bmesh.new()
    ml = [mats["sign_red"], mats["sign_gold"], mats["alu_frame"]]
    A.add_bm_box(bm, 0.0, 0.0, 0.0, 3.40, 0.85, 0.16, 0, 1.0)
    # Gold border frame
    A.add_bm_box(bm, 0.0, 0.39, 0.08, 3.44, 0.07, 0.04, 1, 1.0)
    A.add_bm_box(bm, 0.0, -0.39, 0.08, 3.44, 0.07, 0.04, 1, 1.0)
    # Stylized geometric character plaques (4 embossed gold blocks)
    for k in range(4):
        A.add_bm_box(bm, -1.05 + k * 0.70, 0.0, 0.095, 0.42, 0.46, 0.035, 1, 1.0)
    protos["Kit_ShopSignH"] = A.finalize_bmesh_object("Kit_ShopSignH", bm, ml, proto_col)

    # 8. Kit_ShopSignV (Vertical projecting blade signboard 0.65m D x 2.6m H)
    bm = bmesh.new()
    ml = [mats["sign_green"], mats["sign_gold"], mats["alu_frame"]]
    A.add_bm_box(bm, 0.0, 0.0, 0.24, 0.16, 2.55, 0.68, 0, 1.0)
    # Brackets to wall
    for sy in (-0.95, 0.95):
        A.add_bm_box(bm, 0.0, sy, -0.25, 0.06, 0.06, 0.55, 2, 1.0)
    # Vertical embossed gold glyphs on both sides
    for k in range(4):
        A.add_bm_box(bm, 0.09, 0.85 - k * 0.56, 0.24, 0.025, 0.36, 0.36, 1, 1.0)
        A.add_bm_box(bm, -0.09, 0.85 - k * 0.56, 0.24, 0.025, 0.36, 0.36, 1, 1.0)
    protos["Kit_ShopSignV"] = A.finalize_bmesh_object("Kit_ShopSignV", bm, ml, proto_col)

    # 9. Kit_QilouPillar (4.04m H colonnade column with plinth, shaft, capital)
    bm = bmesh.new()
    ml = [mats["qilou_trim"], mats["selfbuilt_plinth"]]
    # Base plinth
    A.add_bm_box(bm, 0.0, 0.45, 0.0, 0.68, 0.90, 0.68, 1, 0.6)
    A.add_bm_box(bm, 0.0, 0.96, 0.0, 0.62, 0.14, 0.62, 0, 0.6)
    # Main shaft
    A.add_bm_box(bm, 0.0, 2.28, 0.0, 0.54, 2.52, 0.54, 0, 0.5)
    # Capital moldings
    A.add_bm_box(bm, 0.0, 3.60, 0.0, 0.64, 0.16, 0.64, 0, 0.6)
    A.add_bm_box(bm, 0.0, 3.78, 0.0, 0.72, 0.20, 0.72, 0, 0.6)
    protos["Kit_QilouPillar"] = A.finalize_bmesh_object("Kit_QilouPillar", bm, ml, proto_col)

    # 10. Kit_UtilityBoxPipe (Electric meter box + vertical rainwater downpipe 14m)
    bm = bmesh.new()
    ml = [mats["pvc_pipe"], mats["alu_frame"], mats["ac_body"]]
    # Rainwater downpipe
    A.add_bm_cylinder(bm, 0.0, 6.8, 0.0, 0.06, 13.6, segments=10, axis="Y", mat_idx=0)
    # Wall clamps
    for cy in (1.5, 4.5, 7.5, 10.5, 13.0):
        A.add_bm_box(bm, 0.0, cy, -0.04, 0.16, 0.06, 0.14, 1, 1.0)
    # Metal electric meter cabinet near eye level
    A.add_bm_box(bm, 0.34, 1.55, 0.06, 0.48, 0.66, 0.22, 2, 1.0)
    A.add_bm_box(bm, 0.34, 1.55, 0.175, 0.40, 0.58, 0.02, 1, 1.0)
    protos["Kit_UtilityBoxPipe"] = A.finalize_bmesh_object("Kit_UtilityBoxPipe", bm, ml, proto_col)

    # 11. Kit_PlanterBox (Concrete trough + multi-tier tropical foliage)
    bm = bmesh.new()
    ml = [mats["selfbuilt_plinth"], mats["foliage"], mats["awning_red"]]
    A.add_bm_box(bm, 0.0, 0.26, 0.0, 1.05, 0.52, 0.52, 0, 0.8)
    A.add_bm_box(bm, 0.0, 0.54, 0.0, 1.12, 0.08, 0.58, 0, 0.8)
    # Foliage clusters (faceted organic bush volumes + tropical bougainvillea blossoms)
    for ox, oy, oz, sx, sy, sz in [
        (-0.28, 0.82, 0.02, 0.52, 0.54, 0.44),
        (0.05, 0.96, -0.02, 0.56, 0.64, 0.48),
        (0.32, 0.78, 0.04, 0.48, 0.48, 0.42),
    ]:
        A.add_bm_box_rot(bm, ox, oy, oz, sx, sy, sz, rot_x_deg=12, rot_y_deg=24, rot_z_deg=8, mat_idx=1, uv_scale=1.0)
    # Bougainvillea flower accents
    for ox, oy, oz in [(-0.22, 1.06, 0.14), (0.12, 1.22, 0.10), (0.34, 0.98, 0.15)]:
        A.add_bm_box_rot(bm, ox, oy, oz, 0.14, 0.12, 0.12, rot_y_deg=35, mat_idx=2, uv_scale=1.0)
    protos["Kit_PlanterBox"] = A.finalize_bmesh_object("Kit_PlanterBox", bm, ml, proto_col)

    # 12. Kit_ArcadeTableSet (Local Hainan folding street table + 3 red plastic stools)
    bm = bmesh.new()
    ml = [mats["stainless"], mats["plastic_stool"], mats["alu_frame"]]
    # Round stainless tabletop + legs
    A.add_bm_cylinder(bm, 0.0, 0.74, 0.0, 0.46, 0.04, segments=14, axis="Y", mat_idx=0)
    for lx, lz in [(-0.26, -0.26), (0.26, -0.26), (-0.26, 0.26), (0.26, 0.26)]:
        A.add_bm_cylinder(bm, lx, 0.37, lz, 0.02, 0.74, segments=6, axis="Y", mat_idx=2)
    # 3 classic red plastic stools
    for sx, sz in [(-0.62, 0.10), (0.58, -0.18), (0.05, 0.62)]:
        A.add_bm_box(bm, sx, 0.44, sz, 0.30, 0.04, 0.30, 1, 1.0)
        for dx in (-0.11, 0.11):
            for dz in (-0.11, 0.11):
                A.add_bm_box(bm, sx + dx, 0.22, sz + dz, 0.035, 0.44, 0.035, 1, 1.0)
    protos["Kit_ArcadeTableSet"] = A.finalize_bmesh_object("Kit_ArcadeTableSet", bm, ml, proto_col)

    # 13. Kit_BalconyClothes (Drying rack pole + hung fabrics)
    bm = bmesh.new()
    ml = [mats["stainless"], mats["fabric_cloth"], mats["awning_blue"]]
    A.add_bm_cylinder(bm, 0.0, 0.0, 0.0, 0.018, 2.2, segments=8, axis="X", mat_idx=0)
    A.add_bm_box(bm, -0.55, -0.34, 0.0, 0.42, 0.62, 0.04, 1, 1.0)
    A.add_bm_box(bm, 0.05, -0.38, 0.0, 0.48, 0.70, 0.04, 2, 1.0)
    A.add_bm_box(bm, 0.62, -0.28, 0.0, 0.36, 0.50, 0.04, 1, 1.0)
    protos["Kit_BalconyClothes"] = A.finalize_bmesh_object("Kit_BalconyClothes", bm, ml, proto_col)

    # 14. Kit_SolarHeater (2.8m W x 2.3m D rooftop vacuum-tube solar heater + stainless tank)
    bm = bmesh.new()
    ml = [mats["stainless"], mats["solar_tube"], mats["alu_frame"]]
    # Angled galvanized stand frame
    for sx in (-1.25, 0.0, 1.25):
        A.add_bm_box(bm, sx, 0.06, 0.0, 0.08, 0.08, 2.1, 2, 1.0)
        A.add_bm_box(bm, sx, 0.72, -0.85, 0.08, 1.35, 0.08, 2, 1.0)
        A.add_bm_box_rot(bm, sx, 0.68, 0.05, 0.07, 0.07, 2.25, rot_x_deg=26.0, mat_idx=2, uv_scale=1.0)
    # Gleaming horizontal insulated cylinder tank at top-rear
    A.add_bm_cylinder(bm, 0.0, 1.48, -0.80, 0.34, 2.85, segments=16, axis="X", mat_idx=0)
    # Dark blue-black glass vacuum collector bank tilted 26 deg facing South (+Z)
    A.add_bm_box_rot(bm, 0.0, 0.78, 0.14, 2.72, 0.10, 2.05, rot_x_deg=26.0, mat_idx=1, uv_scale=1.0)
    # Bright stainless reflector ribs across collector for aerial specular readability
    for rx in (-0.9, 0.0, 0.9):
        A.add_bm_box_rot(bm, rx, 0.84, 0.14, 0.07, 0.04, 2.08, rot_x_deg=26.0, mat_idx=0, uv_scale=1.0)
    protos["Kit_SolarHeater"] = A.finalize_bmesh_object("Kit_SolarHeater", bm, ml, proto_col)

    # 15. Kit_WaterTank (Vertical cylindrical stainless steel rooftop water tank on raised stand)
    bm = bmesh.new()
    ml = [mats["stainless"], mats["alu_frame"], mats["selfbuilt_plinth"]]
    # Concrete/steel raised plinth
    A.add_bm_box(bm, 0.0, 0.25, 0.0, 1.65, 0.50, 1.65, 2, 0.8)
    # Main cylindrical stainless tank (radius 0.82m, height 2.2m)
    A.add_bm_cylinder(bm, 0.0, 1.60, 0.0, 0.82, 2.20, segments=20, axis="Y", mat_idx=0)
    # Stiffening rings
    for ry in (0.95, 1.60, 2.25):
        A.add_bm_cylinder(bm, 0.0, ry, 0.0, 0.85, 0.06, segments=20, axis="Y", mat_idx=1)
    # Top inspection hatch lid
    A.add_bm_cylinder(bm, 0.0, 2.75, 0.0, 0.32, 0.12, segments=14, axis="Y", mat_idx=0)
    protos["Kit_WaterTank"] = A.finalize_bmesh_object("Kit_WaterTank", bm, ml, proto_col)

    # 16. Kit_StreetBollard (Sidewalk stone bollard)
    bm = bmesh.new()
    ml = [mats["curb"], mats["stainless"]]
    A.add_bm_box(bm, 0.0, 0.36, 0.0, 0.20, 0.72, 0.20, 0, 1.0)
    A.add_bm_box(bm, 0.0, 0.62, 0.0, 0.21, 0.06, 0.21, 1, 1.0)
    protos["Kit_StreetBollard"] = A.finalize_bmesh_object("Kit_StreetBollard", bm, ml, proto_col)

    return protos


# ---------------------------------------------------------------------------
# Blender 5.2.3 Geometry Nodes Instancer
# ---------------------------------------------------------------------------
def create_gn_instancer(proto_name: str, proto_obj: bpy.types.Object, inst_list: list, col) -> bpy.types.Object:
    """Create a point-cloud emitter mesh + Geometry Nodes InstanceOnPoints modifier."""
    mesh = bpy.data.meshes.new(f"GN_Points_{proto_name}")
    verts = []
    rot_z_vals = []
    scale_vals = []
    for pos_three, rot_y_deg, scale_three in inst_list:
        verts.append(A.bvec(*pos_three))
        rot_z_vals.append((0.0, 0.0, math.radians(rot_y_deg)))
        # Scale in Blender: (sx, sz, sy)
        scale_vals.append((float(scale_three[0]), float(scale_three[2]), float(scale_three[1])))

    mesh.from_pydata(verts, [], [])
    mesh.update()

    # Store per-point rotation & scale attributes for Geometry Nodes
    attr_rot = mesh.attributes.new(name="inst_rot", type="FLOAT_VECTOR", domain="POINT")
    attr_rot.data.foreach_set("vector", [c for v in rot_z_vals for c in v])
    attr_scl = mesh.attributes.new(name="inst_scale", type="FLOAT_VECTOR", domain="POINT")
    attr_scl.data.foreach_set("vector", [c for v in scale_vals for c in v])

    emitter = bpy.data.objects.new(f"GN_Inst_{proto_name}", mesh)
    col.objects.link(emitter)

    # Build GeometryNodeTree
    ng = bpy.data.node_groups.new(f"GNTree_{proto_name}", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")
    n_obj = ng.nodes.new("GeometryNodeObjectInfo")
    n_obj.inputs["Object"].default_value = proto_obj
    n_obj.inputs["As Instance"].default_value = True

    n_rot = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n_rot.data_type = "FLOAT_VECTOR"
    n_rot.inputs["Name"].default_value = "inst_rot"

    n_scl = ng.nodes.new("GeometryNodeInputNamedAttribute")
    n_scl.data_type = "FLOAT_VECTOR"
    n_scl.inputs["Name"].default_value = "inst_scale"

    n_inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    ng.links.new(n_in.outputs["Geometry"], n_inst.inputs["Points"])
    ng.links.new(n_obj.outputs["Geometry"], n_inst.inputs["Instance"])
    ng.links.new(n_rot.outputs["Attribute"], n_inst.inputs["Rotation"])
    ng.links.new(n_scl.outputs["Attribute"], n_inst.inputs["Scale"])
    ng.links.new(n_inst.outputs["Instances"], n_out.inputs["Geometry"])

    mod = emitter.modifiers.new(name="FacadeKitGN", type="NODES")
    mod.node_group = ng
    return emitter


def export_selected_glb(objs: list, out_path: Path, optimize: bool = True) -> dict:
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_viewport = False
        o.hide_render = False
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
    info = {
        "filepath": str(out_path),
        "raw_bytes": raw_path.stat().st_size,
    }
    if not optimize:
        raw_path.replace(out_path)
        info["final_bytes"] = info["raw_bytes"]
        return info

    import os
    import subprocess
    cmd = common._gltf_transform_cmd() + [
        "meshopt", str(raw_path), str(out_path),
    ]
    env = dict(os.environ)
    env["PATH"] = env.get("PATH", "") + ":/opt/homebrew/bin:/usr/local/bin"
    proc = subprocess.run(cmd, check=False, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"gltf-transform failed: {proc.stderr}\n{proc.stdout}")
    info["final_bytes"] = out_path.stat().st_size
    info["extensions"] = common.glb_extensions_used(out_path)
    raw_path.unlink(missing_ok=True)
    return info


def build_a1_scene():
    mats = build_a1_materials()

    shell_col = bpy.data.collections.new("A1_Shells")
    proto_col = bpy.data.collections.new("A1_KitPrototypes")
    gn_col = bpy.data.collections.new("A1_GN_Instances")
    bpy.context.scene.collection.children.link(shell_col)
    bpy.context.scene.collection.children.link(proto_col)
    bpy.context.scene.collection.children.link(gn_col)

    # Instance registry keyed by kit prototype name
    proto_names = [
        "Kit_WindowRecessFrame", "Kit_QilouArchShutter", "Kit_BalconyRailing",
        "Kit_SecurityGrille", "Kit_ACUnitBracket", "Kit_ShopAwning",
        "Kit_ShopSignH", "Kit_ShopSignV", "Kit_QilouPillar",
        "Kit_UtilityBoxPipe", "Kit_PlanterBox", "Kit_ArcadeTableSet",
        "Kit_BalconyClothes", "Kit_SolarHeater", "Kit_WaterTank",
        "Kit_StreetBollard",
    ]
    instances = {k: [] for k in proto_names}

    # Build street + 3 hero building shells
    street_obj = A.make_street_and_context(
        mats["asphalt"], mats["sidewalk"], mats["curb"],
        mats["road_white"], mats["tactile_yellow"], mats["context_ground"],
        collection=shell_col,
    )
    qilou_obj = build_qilou_shell(mats, instances, shell_col)
    selfbuilt_obj = build_selfbuilt_shell(mats, instances, shell_col)
    tower_obj = build_tower_shell(mats, instances, shell_col)

    # Street sidewalk bollards along North curb
    for bx in range(-22, 22, 4):
        instances["Kit_StreetBollard"].append(((float(bx) + 0.8, 0.14, 1.25), 0.0, (1.0, 1.0, 1.0)))

    # Build kit prototypes (hidden from render; referenced by Geometry Nodes)
    protos = build_kit_prototypes(mats, proto_col)
    for p in protos.values():
        p.hide_render = True
        p.hide_viewport = True

    # Create Geometry Nodes instancers
    gn_objs = {}
    for pname, inst_list in instances.items():
        if inst_list:
            gn_objs[pname] = create_gn_instancer(pname, protos[pname], inst_list, gn_col)

    return {
        "mats": mats,
        "shells": {"street": street_obj, "qilou": qilou_obj, "selfbuilt": selfbuilt_obj, "tower": tower_obj},
        "protos": protos,
        "gn_objs": gn_objs,
        "instances": instances,
    }


def main():
    args = common.parse_cli_args(default_variant="A1")
    common.clear_scene()
    scene = common.setup_render_engine(width=1600, height=900, samples=args.samples)
    common.setup_standard_light("noon")

    built = build_a1_scene()
    cams = common.setup_cameras("A")

    # Compute exact per-building & prototype triangle stats
    proto_tris = {}
    for pname, pobj in built["protos"].items():
        pobj.hide_viewport = False
        proto_tris[pname] = A.count_mesh_tris(pobj)
        pobj.hide_viewport = True

    shell_tris = {k: A.count_mesh_tris(obj) for k, obj in built["shells"].items()}
    # Attribute instanced kit tris to buildings by X/Z/Y location
    bldg_kit_tris = {"qilou": 0, "selfbuilt": 0, "tower": 0, "street": 0}
    total_instances = 0
    for pname, ilist in built["instances"].items():
        pt = proto_tris[pname]
        total_instances += len(ilist)
        for pos, _rot, _scl in ilist:
            x, y, z = pos
            if z < -13.0:
                bldg_kit_tris["tower"] += pt
            elif z > 0.9:
                bldg_kit_tris["street"] += pt
            elif x <= 0.6:
                bldg_kit_tris["qilou"] += pt
            else:
                bldg_kit_tris["selfbuilt"] += pt

    asset_dir = A.EXP_A_ASSETS / "A1"
    asset_dir.mkdir(parents=True, exist_ok=True)

    # Save .blend BEFORE export hiding so exp_A2.py can open and bake high-poly A1 facades directly!
    blend_path = asset_dir / "scene_A1.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[exp_A1.py] Saved {blend_path}")

    # Export Shells GLB (merged shells + street) and Kits GLB (unique prototypes at origin)
    shells_info = export_selected_glb(list(built["shells"].values()), asset_dir / "a1_shells.glb", optimize=True)
    kits_info = export_selected_glb(list(built["protos"].values()), asset_dir / "a1_kits.glb", optimize=True)
    for p in built["protos"].values():
        p.hide_render = True
        p.hide_viewport = True

    # Write instances JSON for Three.js InstancedMesh
    inst_json = {}
    for pname, ilist in built["instances"].items():
        if ilist:
            inst_json[pname] = [
                {"pos": [round(v, 4) for v in pos], "rotY": round(rot, 2), "scale": [round(s, 4) for s in scl]}
                for pos, rot, scl in ilist
            ]
    (asset_dir / "a1_instances.json").write_text(json.dumps(inst_json, indent=2), encoding="utf-8")

    stats = {
        "variant": "A1",
        "shell_tris": shell_tris,
        "kit_instanced_tris": bldg_kit_tris,
        "building_total_tris": {
            "qilou": shell_tris["qilou"] + bldg_kit_tris["qilou"],
            "selfbuilt": shell_tris["selfbuilt"] + bldg_kit_tris["selfbuilt"],
            "tower": shell_tris["tower"] + bldg_kit_tris["tower"],
            "street": shell_tris["street"] + bldg_kit_tris["street"],
        },
        "scene_total_tris": sum(shell_tris.values()) + sum(bldg_kit_tris.values()),
        "kit_prototypes": len(proto_tris),
        "total_kit_instances": total_instances,
        "proto_tris": proto_tris,
        "exports": {"a1_shells_glb": shells_info, "a1_kits_glb": kits_info},
    }
    (asset_dir / "a1_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print("[exp_A1.py] Stats:", json.dumps(stats["building_total_tris"]), "total_tris=", stats["scene_total_tris"])

    # Render Cycles views (skip if SKIP_RENDER=1)
    if os.environ.get("SKIP_RENDER") == "1":
        print("[exp_A1.py] SKIP_RENDER=1 -> skipping Cycles render.")
        return
    out_dir = Path(args.out_dir) if args.out_dir else (A.OUT_A_ROOT / "A1")
    out_dir.mkdir(parents=True, exist_ok=True)
    target_cams = list(cams.keys()) if args.cam == "all" else [args.cam]
    for cam_id in target_cams:
        scene.camera = cams[cam_id]
        out_path = out_dir / f"blender_{cam_id}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"[exp_A1.py] Rendered {out_path}")


if __name__ == "__main__":
    main()
