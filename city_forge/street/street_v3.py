"""
CITY FORGE V3 — Complete 18-Asset Sanya / Chinese Street Furniture Kit.

Includes upgraded versions of all 6 V1/V2 props (with clean UVs fixing every V2 UV notice!)
PLUS 12 brand-new authentic Chinese/Hainan street-level life details:
CN traffic signs, granite curb + cast-iron storm drain, granite tree pit + grate,
municipal utility/telecom cabinet, CN red fire hydrant, dual sorting trash bin,
bike/e-scooter parking rack, vendor canopy tent, street planter box, coastal boardwalk railing,
smart parking boom barrier, and Sanya bus stop sign pole.
"""
import math
import random
import bmesh
from mathutils import Vector
from city_forge.materials import get_or_create_pbr_material
from city_forge.modular.kit_factory import build_modular_materials
from city_forge.modular.bm_helpers import (
    add_box,
    add_cylinder,
    add_frame_rect,
    finalize_bmesh_object,
)


def build_street_materials(core_mats: dict) -> dict:
    m = build_modular_materials(core_mats)
    m["cn_sign_blue"] = get_or_create_pbr_material(
        "M_Street_CNSignBlue", base_color=(0.05, 0.24, 0.62), roughness=0.35
    )
    m["cn_hydrant_red"] = get_or_create_pbr_material(
        "M_Street_HydrantRed", base_color=(0.76, 0.06, 0.05), roughness=0.34, metallic=0.25
    )
    m["cn_cabinet_green"] = get_or_create_pbr_material(
        "M_Street_CabinetGreen", base_color=(0.32, 0.44, 0.36), roughness=0.48, metallic=0.35
    )
    m["hazard_yellow"] = get_or_create_pbr_material(
        "M_Street_HazardYellow", base_color=(0.94, 0.72, 0.05), roughness=0.38
    )
    m["granite_grey"] = get_or_create_pbr_material(
        "M_Street_GraniteGrey", base_color=(0.58, 0.57, 0.55), roughness=0.76,
        tex_slot="weathered_concrete", uv_scale=(0.8, 0.8), tint_strength=0.35, normal_strength=0.45
    )
    m["cast_iron"] = get_or_create_pbr_material(
        "M_Street_CastIron", base_color=(0.14, 0.15, 0.16), roughness=0.58, metallic=0.82
    )
    m["lamp_glow"] = get_or_create_pbr_material(
        "M_Street_WarmLamp", base_color=(1.0, 0.94, 0.80), roughness=0.2,
        emission_color=(1.0, 0.88, 0.64), emission_strength=2.2
    )
    m["signal_red"] = get_or_create_pbr_material(
        "M_Street_SigRed", base_color=(0.9, 0.08, 0.06), roughness=0.2,
        emission_color=(1.0, 0.12, 0.08), emission_strength=1.6
    )
    m["signal_amber"] = get_or_create_pbr_material(
        "M_Street_SigAmber", base_color=(0.95, 0.62, 0.04), roughness=0.2,
        emission_color=(1.0, 0.68, 0.06), emission_strength=1.2
    )
    m["signal_green"] = get_or_create_pbr_material(
        "M_Street_SigGreen", base_color=(0.06, 0.82, 0.28), roughness=0.2,
        emission_color=(0.1, 0.95, 0.35), emission_strength=1.8
    )
    m["thatch_straw"] = get_or_create_pbr_material(
        "M_Street_ThatchStraw", base_color=(0.68, 0.56, 0.34), roughness=0.92,
        tex_slot="coastal_sand", uv_scale=(1.5, 1.5), tint_strength=0.55, normal_strength=0.65
    )
    m["shrub_leaf"] = get_or_create_pbr_material(
        "M_Street_PlanterLeaf", base_color=(0.09, 0.28, 0.06), roughness=0.58
    )
    return m


# 1. Sanya Coastal Double-Arm Palm Streetlamp
def _st_palm_lamp(m):
    bm = bmesh.new()
    mats = [m["metal_dark"], m["stainless_steel"], m["lamp_glow"], m["granite_grey"]]
    # Granite & cast flange base + tapered pole (7.6m tall)
    add_cylinder(bm, (0, 0, 0), (0, 0, 0.45), 0.24, 10, 3, radius2=0.18)
    add_cylinder(bm, (0, 0, 0.45), (0, 0, 7.20), 0.11, 12, 0, radius2=0.065)
    # Twin curved sweeping Sanya coastal luminaire arms
    for side in (-1, 1):
        pts = [(side * 0.06, 0, 6.45), (side * 0.65, 0, 7.15), (side * 1.38, 0, 7.45)]
        add_cylinder(bm, pts[0], pts[1], 0.042, 8, 1)
        add_cylinder(bm, pts[1], pts[2], 0.036, 8, 1)
        # Sleek LED luminaire head + glowing lens
        add_box(bm, (side * 1.58, 0, 7.46), (0.62, 0.26, 0.11), 0, bevel_width=0.015)
        add_box(bm, (side * 1.58, 0, 7.40), (0.50, 0.20, 0.03), 2)
    # Decorative mid-pole banner brackets (very Sanya!)
    for z in (3.6, 4.9):
        add_cylinder(bm, (-0.58, 0, z), (0.58, 0, z), 0.018, 6, 1)
    add_box(bm, (0, 0, 7.42), (0.14, 0.14, 0.48), 1)
    return finalize_bmesh_object("Street_PalmLamp_V3", bm, mats, uv_scale=0.6)


# 2. Chinese Cantilevered Traffic Signal Gantry
def _st_traffic_light(m):
    bm = bmesh.new()
    mats = [m["galvanized_steel"], m["metal_dark"], m["signal_red"], m["signal_amber"], m["signal_green"]]
    add_cylinder(bm, (0, 0, 0), (0, 0, 6.2), 0.16, 12, 0, radius2=0.12)
    add_box(bm, (0, 0, 0.12), (0.52, 0.52, 0.24), 1)
    # Horizontal cantilever boom (4.4m over roadway)
    add_cylinder(bm, (0, 0, 5.85), (4.4, 0, 5.85), 0.10, 10, 0, radius2=0.075)
    # Twin traffic signal heads + sun visors
    for bx in (2.2, 3.8):
        add_box(bm, (bx, -0.14, 5.85), (0.44, 0.22, 1.18), 1, bevel_width=0.01)
        for idx, (dz, mi) in enumerate(((0.34, 2), (0.0, 3), (-0.34, 4))):
            add_cylinder(bm, (bx, -0.24, 5.85 + dz), (bx, -0.28, 5.85 + dz), 0.12, 12, mi)
            add_box(bm, (bx, -0.34, 5.85 + dz + 0.11), (0.28, 0.18, 0.03), 1)  # hood visor
    # Pedestrian signal box at 2.7m on vertical pole
    add_box(bm, (0.22, -0.14, 2.75), (0.34, 0.18, 0.68), 1)
    add_box(bm, (0.22, -0.24, 2.90), (0.20, 0.02, 0.22), 2)
    add_box(bm, (0.22, -0.24, 2.60), (0.20, 0.02, 0.22), 4)
    return finalize_bmesh_object("Street_TrafficLight_V3", bm, mats, uv_scale=0.5)


# 3. Sanya Bus Shelter
def _st_bus_shelter(m):
    bm = bmesh.new()
    mats = [m["metal_dark"], m["stainless_steel"], m["glass_railing"], m["cn_sign_blue"], m["signboard_gold"], m["wood_teak"], m["lamp_glow"]]
    w, d, h = 5.4, 1.85, 2.85
    # 3 Rear structural columns + cantilevered curved aluminum canopy
    for sx in (-w * 0.44, 0.0, w * 0.44):
        add_box(bm, (sx, 0.65, h * 0.5), (0.14, 0.16, h), 0)
        add_box(bm, (sx, -0.05, h - 0.10), (0.12, d, 0.14), 0)
    add_box(bm, (0, -0.05, h + 0.02), (w + 0.45, d + 0.25, 0.12), 1, bevel_width=0.015)
    add_box(bm, (0, -0.05, h - 0.06), (w * 0.8, 0.35, 0.03), 6)  # ceiling LED strip
    # Illuminated Sanya bus route lightbox + rear tempered glass windscreens
    add_box(bm, (-w * 0.22, 0.56, 1.48), (2.15, 0.18, 1.45), 0)
    add_box(bm, (-w * 0.22, 0.46, 1.48), (1.96, 0.03, 1.26), 3)
    add_box(bm, (w * 0.22, 0.58, 1.45), (2.10, 0.03, 1.65), 2)
    # Station name header sign
    add_box(bm, (0, -d * 0.5 - 0.05, h + 0.18), (2.8, 0.10, 0.34), 3)
    add_box(bm, (0, -d * 0.5 - 0.11, h + 0.18), (2.2, 0.02, 0.14), 4)
    # Slatted teak waiting bench
    for sx in (-1.3, 0.0, 1.3):
        add_box(bm, (sx, 0.25, 0.24), (0.08, 0.42, 0.48), 1)
    for j in range(4):
        add_box(bm, (0, 0.08 + j * 0.11, 0.50), (3.1, 0.085, 0.04), 5)
    return finalize_bmesh_object("Street_BusShelter_V3", bm, mats, uv_scale=0.5)


# 4. Coconut Corridor Coastal Bench
def _st_coastal_bench(m):
    bm = bmesh.new()
    mats = [m["wood_teak"], m["cast_iron"]]
    w = 1.95
    for sx in (-0.78, 0.78):
        add_box(bm, (sx, 0.0, 0.22), (0.07, 0.56, 0.44), 1, bevel_width=0.008)
        add_box(bm, (sx, 0.24, 0.62), (0.06, 0.07, 0.48), 1, rot_euler=(-0.16, 0, 0))
        add_box(bm, (sx, -0.02, 0.58), (0.06, 0.50, 0.05), 1)  # armrest
    # Seat slats
    for j in range(5):
        add_box(bm, (0, -0.22 + j * 0.105, 0.45), (w, 0.085, 0.038), 0, bevel_width=0.005)
    # Backrest slats
    for j in range(3):
        add_box(bm, (0, 0.22 + j * 0.03, 0.58 + j * 0.115), (w, 0.035, 0.09), 0, rot_euler=(-0.18, 0, 0))
    return finalize_bmesh_object("Street_CoastalBench_V3", bm, mats, uv_scale=1.0)


# 5. Marine Coastal Bollard
def _st_coastal_bollard(m):
    bm = bmesh.new()
    mats = [m["stainless_steel"], m["hazard_yellow"], m["granite_grey"]]
    add_cylinder(bm, (0, 0, 0), (0, 0, 0.08), 0.16, 12, 2)
    add_cylinder(bm, (0, 0, 0.08), (0, 0, 0.88), 0.085, 14, 0)
    add_cylinder(bm, (0, 0, 0.66), (0, 0, 0.78), 0.088, 14, 1)  # reflective safety band
    add_cylinder(bm, (0, 0, 0.88), (0, 0, 0.94), 0.085, 14, 0, radius2=0.03)
    return finalize_bmesh_object("Street_CoastalBollard_V3", bm, mats, uv_scale=1.2)


# 6. Sanya Bay Thatched Beach Umbrella + Lounger
def _st_beach_umbrella(m):
    bm = bmesh.new()
    mats = [m["wood_teak"], m["thatch_straw"], m["awning_stripe_cream"]]
    add_cylinder(bm, (0, 0, 0), (0, 0, 2.55), 0.055, 10, 0)
    # Multi-tiered conical tropical palm-thatch canopy
    add_cylinder(bm, (0, 0, 2.05), (0, 0, 2.52), 1.68, 16, 1, radius2=0.85)
    add_cylinder(bm, (0, 0, 2.48), (0, 0, 2.84), 0.95, 16, 1, radius2=0.08)
    # Wooden beach lounger beside umbrella
    lx = 1.15
    add_box(bm, (lx, 0.0, 0.28), (0.72, 1.95, 0.08), 0)
    for sx in (lx - 0.30, lx + 0.30):
        for sy in (-0.82, 0.82):
            add_box(bm, (sx, sy, 0.14), (0.06, 0.06, 0.28), 0)
    add_box(bm, (lx, 0.18, 0.35), (0.64, 1.25, 0.06), 2)  # mattress pad
    add_box(bm, (lx, -0.68, 0.56), (0.64, 0.65, 0.06), 2, rot_euler=(-0.55, 0, 0))  # inclined backrest
    return finalize_bmesh_object("Street_BeachUmbrella_V3", bm, mats, uv_scale=0.8)


# 7. Chinese Blue Directional Road Sign
def _st_cn_traffic_sign(m):
    bm = bmesh.new()
    mats = [m["galvanized_steel"], m["cn_sign_blue"], m["pvc_white"], m["cn_hydrant_red"]]
    add_cylinder(bm, (0, 0, 0), (0, 0, 4.6), 0.085, 10, 0)
    add_cylinder(bm, (0, 0, 4.3), (2.2, 0, 4.3), 0.065, 8, 0)
    # Main Chinese highway/avenue blue panel with white border & direction arrows
    add_box(bm, (1.25, -0.07, 4.15), (2.35, 0.05, 1.25), 1, bevel_width=0.01)
    add_frame_rect(bm, (1.25, -0.10, 4.15), 2.25, 1.15, 0.02, 0.045, 2)
    # Stylized route name bars + arrow indicators
    for rz in (4.42, 4.08, 3.78):
        add_box(bm, (1.15, -0.105, rz), (1.35, 0.02, 0.12), 2)
    add_box(bm, (2.05, -0.105, 4.15), (0.12, 0.02, 0.55), 2)
    # Secondary circular speed-limit sign on lower pole
    add_cylinder(bm, (0, -0.09, 2.55), (0, -0.12, 2.55), 0.34, 16, 3)
    add_cylinder(bm, (0, -0.11, 2.55), (0, -0.13, 2.55), 0.26, 16, 2)
    return finalize_bmesh_object("Street_CNTrafficSign_V3", bm, mats, uv_scale=0.8)


# 8. Granite Curb + Cast-Iron Storm Drain Grate (3.0m road edge module)
def _st_curb_drain(m):
    bm = bmesh.new()
    mats = [m["granite_grey"], m["cast_iron"], m["asphalt_road"]]
    # 3 granite curb blocks with chamfered road face
    for idx in (-1, 0, 1):
        add_box(bm, (idx * 1.0, 0.0, 0.11), (0.98, 0.22, 0.22), 0, bevel_width=0.015)
    # Road gutter apron + recessed cast-iron slotted storm drain grate
    add_box(bm, (0, -0.34, 0.02), (3.0, 0.48, 0.04), 2)
    add_frame_rect(bm, (0, -0.34, 0.045), 0.82, 0.04, 0.44, 0.04, 1)
    for i in range(9):
        gx = -0.34 + i * 0.085
        add_box(bm, (gx, -0.34, 0.046), (0.032, 0.38, 0.035), 1)
    return finalize_bmesh_object("Street_CurbDrain_V3", bm, mats, uv_scale=1.0)


# 9. Granite Street Tree Pit + Slotted Grate
def _st_tree_pit(m):
    bm = bmesh.new()
    mats = [m["granite_grey"], m["cast_iron"], m["coastal_rock"]]
    s = 1.60
    # 4 Granite surround kerbs
    add_box(bm, (0, -s * 0.5 + 0.08, 0.075), (s, 0.16, 0.15), 0, bevel_width=0.01)
    add_box(bm, (0, s * 0.5 - 0.08, 0.075), (s, 0.16, 0.15), 0, bevel_width=0.01)
    add_box(bm, (-s * 0.5 + 0.08, 0, 0.075), (0.16, s - 0.32, 0.15), 0, bevel_width=0.01)
    add_box(bm, (s * 0.5 - 0.08, 0, 0.075), (0.16, s - 0.32, 0.15), 0, bevel_width=0.01)
    # Recessed soil/gravel bed + cast-iron tree grate with central trunk cutout!
    add_box(bm, (0, 0, 0.02), (s - 0.30, s - 0.30, 0.04), 2)
    for i in range(-4, 5):
        p = i * 0.14
        if abs(p) < 0.22:
            # Split slats leaving 0.44m center trunk opening
            add_box(bm, (p, -0.44, 0.085), (0.045, 0.38, 0.03), 1)
            add_box(bm, (p, 0.44, 0.085), (0.045, 0.38, 0.03), 1)
        else:
            add_box(bm, (p, 0.0, 0.085), (0.045, s - 0.34, 0.03), 1)
    return finalize_bmesh_object("Street_TreePit_V3", bm, mats, uv_scale=1.0)


# 10. Municipal Electrical / Telecom Utility Cabinet
def _st_utility_cabinet(m):
    bm = bmesh.new()
    mats = [m["cn_cabinet_green"], m["granite_grey"], m["metal_dark"], m["hazard_yellow"]]
    # Concrete sidewalk plinth
    add_box(bm, (0, 0, 0.11), (1.36, 0.72, 0.22), 1, bevel_width=0.015)
    # Dual-door green steel enclosure + overhanging rain cap
    add_box(bm, (0, 0, 0.94), (1.24, 0.60, 1.44), 0, bevel_width=0.015)
    add_box(bm, (0, 0, 1.70), (1.34, 0.70, 0.09), 0, bevel_width=0.012)
    # Door seam, handles, ventilation louvers & high-voltage hazard placard
    add_box(bm, (0, -0.305, 0.94), (0.02, 0.02, 1.36), 2)
    for sx in (-0.08, 0.08):
        add_box(bm, (sx, -0.32, 0.92), (0.03, 0.04, 0.16), 2)
    for k in range(5):
        add_box(bm, (-0.34, -0.305, 0.42 + k * 0.055), (0.36, 0.02, 0.02), 2)
        add_box(bm, (0.34, -0.305, 0.42 + k * 0.055), (0.36, 0.02, 0.02), 2)
    add_box(bm, (0.34, -0.31, 1.24), (0.22, 0.02, 0.22), 3)
    return finalize_bmesh_object("Street_UtilityCabinet_V3", bm, mats, uv_scale=0.8)


# 11. Chinese Outdoor Red Fire Hydrant (SS100/65)
def _st_fire_hydrant(m):
    bm = bmesh.new()
    mats = [m["cn_hydrant_red"], m["stainless_steel"], m["granite_grey"]]
    # Base flange + main barrel + stepped bonnet + pentagon operating nut
    add_cylinder(bm, (0, 0, 0), (0, 0, 0.06), 0.18, 12, 2)
    add_cylinder(bm, (0, 0, 0.06), (0, 0, 0.76), 0.105, 14, 0)
    add_cylinder(bm, (0, 0, 0.76), (0, 0, 0.82), 0.125, 14, 0)  # top flange ring
    add_cylinder(bm, (0, 0, 0.82), (0, 0, 0.94), 0.10, 14, 0, radius2=0.055)
    add_cylinder(bm, (0, 0, 0.94), (0, 0, 1.00), 0.032, 6, 1)  # wrench nut
    # Dual side 65mm hose nozzles + front 100mm pumper nozzle + caps
    add_cylinder(bm, (-0.21, 0, 0.56), (0.21, 0, 0.56), 0.048, 10, 0)
    add_cylinder(bm, (-0.23, 0, 0.56), (-0.20, 0, 0.56), 0.054, 10, 1)
    add_cylinder(bm, (0.20, 0, 0.56), (0.23, 0, 0.56), 0.054, 10, 1)
    add_cylinder(bm, (0, 0, 0.52), (0, -0.20, 0.52), 0.064, 12, 0)
    add_cylinder(bm, (0, -0.19, 0.52), (0, -0.22, 0.52), 0.070, 12, 1)
    return finalize_bmesh_object("Street_FireHydrant_V3", bm, mats, uv_scale=1.5)


# 12. Sanya Dual-Bin Sorting Trash Can
def _st_trash_bin_dual(m):
    bm = bmesh.new()
    mats = [m["metal_dark"], m["cn_sign_blue"], m["granite_grey"], m["stainless_steel"]]
    # Shared base + arched rain hood roof + center cigarette/battery bin
    add_box(bm, (0, 0, 0.05), (1.06, 0.46, 0.10), 0)
    add_box(bm, (-0.26, 0, 0.52), (0.44, 0.40, 0.86), 1, bevel_width=0.01)  # Blue recyclable
    add_box(bm, (0.26, 0, 0.52), (0.44, 0.40, 0.86), 2, bevel_width=0.01)   # Grey other
    for sx in (-0.26, 0.26):
        add_box(bm, (sx, -0.205, 0.78), (0.30, 0.04, 0.18), 0)  # Throw-in slot
    for sx in (-0.50, 0.50):
        add_box(bm, (sx, 0, 0.58), (0.04, 0.06, 1.06), 3)
    add_box(bm, (0, 0, 1.12), (1.14, 0.52, 0.07), 3, bevel_width=0.012)
    return finalize_bmesh_object("Street_TrashBinDual_V3", bm, mats, uv_scale=1.0)


# 13. Shared Bicycle / E-Scooter Parking Rack
def _st_bike_rack(m):
    bm = bmesh.new()
    mats = [m["stainless_steel"], m["cn_sign_blue"]]
    # Ground anchor rail (2.6m long) + 6 inverted-U tubular wheel hoops
    add_box(bm, (0, 0, 0.025), (2.60, 0.14, 0.05), 1)
    for i in range(6):
        rx = -1.10 + i * 0.44
        add_cylinder(bm, (rx, -0.32, 0.03), (rx, -0.32, 0.76), 0.022, 8, 0)
        add_cylinder(bm, (rx, 0.32, 0.03), (rx, 0.32, 0.76), 0.022, 8, 0)
        add_cylinder(bm, (rx, -0.32, 0.76), (rx, 0.32, 0.76), 0.022, 8, 0)
    return finalize_bmesh_object("Street_BikeRack_V3", bm, mats, uv_scale=1.0)


# 14. Street Vendor / Coastal Stall Folding Canopy Tent
def _st_shop_canopy(m):
    bm = bmesh.new()
    mats = [m["awning_stripe_blue"], m["awning_stripe_cream"], m["galvanized_steel"]]
    s = 2.80
    # 4 Telescoping steel legs + scissor eaves truss
    for sx in (-s * 0.5, s * 0.5):
        for sy in (-s * 0.5, s * 0.5):
            add_box(bm, (sx, sy, 1.15), (0.045, 0.045, 2.30), 2)
    # Sloped 4-sided pyramid tent canopy + hanging striped valance
    for i in range(4):
        frac = i / 4.0
        cw = s * (1.0 - frac * 0.85)
        add_box(bm, (0, 0, 2.32 + frac * 0.65), (cw, cw, 0.16), 0 if i % 2 == 0 else 1)
    # Hanging perimeter valance
    add_frame_rect(bm, (0, 0, 2.18), s + 0.04, 0.28, s + 0.04, 0.03, 0)
    return finalize_bmesh_object("Street_ShopCanopy_V3", bm, mats, uv_scale=0.6)


# 15. Municipal Stone Street Planter Box with Tropical Foliage
def _st_planter_box(m):
    rng = random.Random(1515)
    bm = bmesh.new()
    mats = [m["granite_grey"], m["wood_teak"], m["shrub_leaf"], m["bougainvillea_flower"]]
    add_box(bm, (0, 0, 0.34), (1.80, 0.74, 0.68), 0, bevel_width=0.015)
    add_box(bm, (0, 0, 0.70), (1.88, 0.82, 0.08), 1, bevel_width=0.01)
    # Sculpted 3D foliage tufts + magenta bougainvillea blooms bursting out of planter
    for x in (-0.52, 0.0, 0.52):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.38)
        vset = set(ret["verts"])
        for v in ret["verts"]:
            v.co = Vector((x + v.co.x * 1.1, v.co.y * 0.85, 0.88 + v.co.z * 0.75 * rng.uniform(0.85, 1.15)))
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 2
    for x, y, z in ((-0.45, -0.15, 1.12), (0.12, 0.10, 1.18), (0.55, -0.08, 1.08)):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.18)
        vset = set(ret["verts"])
        for v in ret["verts"]:
            v.co += Vector((x, y, z))
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 3
    return finalize_bmesh_object("Street_PlanterBox_V3", bm, mats, uv_scale=1.0)


# 16. Coastal Boardwalk Railing Module (2.8m)
def _st_boardwalk_railing(m):
    bm = bmesh.new()
    mats = [m["wood_teak"], m["stainless_steel"], m["boardwalk_wood"]]
    w = 2.80
    # Plinth timber curb + 3 heavy chamfered posts + top handrail + 4 horizontal marine steel cables
    add_box(bm, (0, 0, 0.06), (w, 0.16, 0.12), 2)
    for px in (-w * 0.48, 0.0, w * 0.48):
        add_box(bm, (px, 0, 0.58), (0.11, 0.11, 1.08), 0, bevel_width=0.01)
    add_box(bm, (0, 0, 1.12), (w + 0.06, 0.13, 0.07), 0, bevel_width=0.012)
    for cz in (0.28, 0.48, 0.68, 0.88):
        add_cylinder(bm, (-w * 0.48, 0, cz), (w * 0.48, 0, cz), 0.010, 6, 1)
    return finalize_bmesh_object("Street_BoardwalkRailing_V3", bm, mats, uv_scale=0.8)


# 17. Smart Residential Parking Boom Barrier Gate
def _st_parking_barrier(m):
    bm = bmesh.new()
    mats = [m["hazard_yellow"], m["metal_dark"], m["cn_hydrant_red"], m["pvc_white"], m["stainless_steel"]]
    # Main drive pedestal box
    add_box(bm, (0, 0, 0.56), (0.38, 0.32, 1.12), 0, bevel_width=0.015)
    add_box(bm, (0, 0, 1.14), (0.42, 0.36, 0.06), 1)
    # 3.6m horizontal striped aluminum boom arm (alternating red/white reflective segments!)
    for i in range(9):
        bx = 0.28 + i * 0.40
        add_box(bm, (bx, -0.18, 0.90), (0.39, 0.045, 0.095), 2 if i % 2 == 0 else 3)
    # Companion LPR license-plate camera + LED display totem stand
    add_cylinder(bm, (-0.75, 0.15, 0.0), (-0.75, 0.15, 1.48), 0.065, 10, 4)
    add_box(bm, (-0.75, 0.08, 1.38), (0.26, 0.16, 0.46), 1)
    return finalize_bmesh_object("Street_ParkingBarrier_V3", bm, mats, uv_scale=0.8)


# 18. Sanya Old Town Bus Stop Sign Pole
def _st_bus_stop_pole(m):
    bm = bmesh.new()
    mats = [m["stainless_steel"], m["cn_sign_blue"], m["pvc_white"], m["hazard_yellow"]]
    add_cylinder(bm, (0, 0, 0), (0, 0, 2.75), 0.045, 10, 0)
    add_cylinder(bm, (0, 0, 0), (0, 0, 0.12), 0.14, 10, 0)
    # Rounded blue header plaque + lower route timetable frame
    add_box(bm, (0, 0, 2.48), (0.58, 0.07, 0.48), 1, bevel_width=0.015)
    add_box(bm, (0, -0.04, 2.52), (0.44, 0.02, 0.14), 3)
    add_box(bm, (0, 0, 1.58), (0.52, 0.06, 0.88), 0)
    add_box(bm, (0, -0.035, 1.58), (0.44, 0.02, 0.78), 2)
    return finalize_bmesh_object("Street_BusStopPole_V3", bm, mats, uv_scale=1.0)


# =====================================================================
# MASTER CATALOG (18 SANYA STREET FURNITURE ASSETS)
# =====================================================================

STREET_V3_CATALOG = [
    ("street_palm_lamp",         "椰风双臂路灯",       "Lighting",     _st_palm_lamp),
    ("street_traffic_light",     "中国悬臂信号灯",     "Traffic",      _st_traffic_light),
    ("street_bus_shelter",       "三亚公交候车亭",     "Transit",      _st_bus_shelter),
    ("street_coastal_bench",     "滨海防腐木长椅",     "Seating",      _st_coastal_bench),
    ("street_coastal_bollard",   "滨海防撞警示柱",     "Safety",       _st_coastal_bollard),
    ("street_beach_umbrella",    "三亚湾茅草沙滩伞",   "Coastal",      _st_beach_umbrella),
    ("street_cn_traffic_sign",   "中国蓝底交通指示牌", "Traffic",      _st_cn_traffic_sign),
    ("street_curb_drain",        "花岗岩路缘石与雨水口","RoadEdge",    _st_curb_drain),
    ("street_tree_pit",          "行道树池与镂空树箅", "Landscape",    _st_tree_pit),
    ("street_utility_cabinet",   "市政配电通信交接箱", "Utility",      _st_utility_cabinet),
    ("street_fire_hydrant",      "中国地上红色消火栓", "Safety",       _st_fire_hydrant),
    ("street_trash_bin_dual",    "分类双桶垃圾箱",     "Sanitation",   _st_trash_bin_dual),
    ("street_bike_rack",         "共享单车停放架",     "Transit",      _st_bike_rack),
    ("street_shop_canopy",       "临街折叠遮阳棚",     "Commercial",   _st_shop_canopy),
    ("street_planter_box",       "市政石材花箱",       "Landscape",    _st_planter_box),
    ("street_boardwalk_railing", "滨海木栈道护栏",     "Coastal",      _st_boardwalk_railing),
    ("street_parking_barrier",   "智能小区道闸栏杆",   "Traffic",      _st_parking_barrier),
    ("street_bus_stop_pole",     "老城区公交站牌柱",   "Transit",      _st_bus_stop_pole),
]


def build_street_asset_v3(asset_id: str, core_mats: dict):
    mats = build_street_materials(core_mats)
    for cid, label, grp, fn in STREET_V3_CATALOG:
        if cid == asset_id:
            return fn(mats)
    raise KeyError(f"Unknown street asset ID: {asset_id}")
