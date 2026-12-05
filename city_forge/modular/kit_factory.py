"""
CITY FORGE V3 — Sanya / Southern China Modular Architectural Component Factory (25 Components).

Every component is built in real meters, oriented facing -Y (front facade outward),
bottom at Z = 0, with crisp recessed 3D geometry, metric box UVs, and glTF 2.0 PBR materials.

Groups:
- Doors & Windows (9): sliding, casement, aluminum_3bay, floor_glass, security_grille (防盗网),
                       louver, shop_glass_door, roller_shutter (卷帘门), lobby_entry
- Balconies (6):       cantilever, metal_rail, glass_rail, enclosed, corner, old_residential
- Attachments (10):    ac_unit, drainpipe, sun_awning, rain_canopy, roof_tank, solar_heater,
                       stair_penthouse, hvac_vent, shop_signboard, facade_trim (骑楼山花)
"""
import math
import bmesh
from city_forge.materials import get_or_create_pbr_material
from city_forge.modular.bm_helpers import (
    add_box,
    add_cylinder,
    add_frame_rect,
    add_arch_ribbon,
    finalize_bmesh_object,
)


def build_modular_materials(core_mats: dict) -> dict:
    """Extend core material library with specialized Hainan architectural detail PBR materials."""
    m = dict(core_mats)
    m["stainless_steel"] = get_or_create_pbr_material(
        "M_Mod_StainlessSteel", base_color=(0.82, 0.84, 0.86), roughness=0.22, metallic=0.92
    )
    m["galvanized_steel"] = get_or_create_pbr_material(
        "M_Mod_GalvanizedSteel", base_color=(0.64, 0.66, 0.68), roughness=0.42, metallic=0.80
    )
    m["pvc_white"] = get_or_create_pbr_material(
        "M_Mod_PVCWhite", base_color=(0.88, 0.87, 0.84), roughness=0.45, metallic=0.0
    )
    m["wood_teak"] = get_or_create_pbr_material(
        "M_Mod_TeakWood", base_color=(0.42, 0.25, 0.13), roughness=0.58,
        tex_slot="boardwalk_wood", uv_scale=(1.2, 1.2), tint_strength=0.65, normal_strength=0.45
    )
    m["awning_stripe_blue"] = get_or_create_pbr_material(
        "M_Mod_AwningCoastalBlue", base_color=(0.12, 0.36, 0.62), roughness=0.78
    )
    m["awning_stripe_cream"] = get_or_create_pbr_material(
        "M_Mod_AwningCream", base_color=(0.94, 0.91, 0.84), roughness=0.78
    )
    m["solar_tube_dark"] = get_or_create_pbr_material(
        "M_Mod_SolarTubeDark", base_color=(0.04, 0.06, 0.14), roughness=0.08, metallic=0.35
    )
    m["signboard_red"] = get_or_create_pbr_material(
        "M_Mod_SignRed", base_color=(0.76, 0.10, 0.08), roughness=0.35,
        emission_color=(0.95, 0.22, 0.14), emission_strength=0.35
    )
    m["signboard_gold"] = get_or_create_pbr_material(
        "M_Mod_SignGold", base_color=(0.95, 0.78, 0.28), roughness=0.28, metallic=0.65,
        emission_color=(1.0, 0.85, 0.42), emission_strength=0.55
    )
    m["signboard_teal"] = get_or_create_pbr_material(
        "M_Mod_SignTeal", base_color=(0.06, 0.42, 0.48), roughness=0.35,
        emission_color=(0.14, 0.62, 0.70), emission_strength=0.25
    )
    m["breeze_block"] = get_or_create_pbr_material(
        "M_Mod_BreezeBlock", base_color=(0.72, 0.68, 0.61), roughness=0.86,
        tex_slot="weathered_concrete", uv_scale=(1.0, 1.0), tint_strength=0.45, normal_strength=0.55
    )
    m["stucco_cream"] = get_or_create_pbr_material(
        "M_Mod_QilouStucco", base_color=(0.89, 0.84, 0.72), roughness=0.78,
        tex_slot="weathered_concrete", uv_scale=(0.6, 0.6), tint_strength=0.45, normal_strength=0.45
    )
    m["glass_railing"] = get_or_create_pbr_material(
        "M_Mod_GlassRailing", base_color=(0.24, 0.46, 0.54), roughness=0.08, metallic=0.12, alpha=0.55
    )
    m["rubber_dark"] = get_or_create_pbr_material(
        "M_Mod_DarkRubber", base_color=(0.09, 0.10, 0.11), roughness=0.72, metallic=0.15
    )
    m["door_security_brown"] = get_or_create_pbr_material(
        "M_Mod_SecurityDoorBrown", base_color=(0.26, 0.14, 0.10), roughness=0.42, metallic=0.45
    )
    return m


# =====================================================================
# GROUP A: DOORS & WINDOWS (9 COMPONENTS)
# =====================================================================

def _build_win_sliding(m):
    """01. 推拉窗 (1.50 x 0.20 x 1.50m) — dual staggered sashes + sill drip."""
    bm = bmesh.new()
    mats = [m["metal_dark"], m["glass_window"], m["concrete_trim"], m["metal_aluminum"]]
    w, h, d = 1.50, 1.50, 0.16
    cz = h * 0.5
    # Concrete sill with overhang & drip edge
    add_box(bm, (0, -0.04, 0.03), (w + 0.14, d + 0.12, 0.06), 2, bevel_width=0.008)
    # Outer aluminum frame
    add_frame_rect(bm, (0, 0.0, cz + 0.03), w, h - 0.06, d, 0.055, 0)
    # Left & Right staggered sliding sashes
    sw = (w - 0.11) * 0.52
    sh = h - 0.17
    add_frame_rect(bm, (-w * 0.24, -0.02, cz + 0.03), sw, sh, 0.035, 0.035, 3)
    add_box(bm, (-w * 0.24, -0.02, cz + 0.03), (sw - 0.06, 0.012, sh - 0.06), 1)
    add_frame_rect(bm, (w * 0.24, 0.02, cz + 0.03), sw, sh, 0.035, 0.035, 3)
    add_box(bm, (w * 0.24, 0.02, cz + 0.03), (sw - 0.06, 0.012, sh - 0.06), 1)
    # Sliding latch handle
    add_box(bm, (-0.02, -0.045, cz), (0.018, 0.025, 0.14), 0)
    return finalize_bmesh_object("Mod_Win_Sliding", bm, mats, uv_scale=0.8)


def _build_win_casement(m):
    """02. 平开窗 (1.20 x 0.22 x 1.50m) — upper transom + twin side-hung sashes + handles."""
    bm = bmesh.new()
    mats = [m["metal_dark"], m["glass_window"], m["concrete_trim"], m["stainless_steel"]]
    w, h, d = 1.20, 1.50, 0.16
    add_box(bm, (0, -0.04, 0.03), (w + 0.12, d + 0.10, 0.06), 2, bevel_width=0.008)
    add_frame_rect(bm, (0, 0, h * 0.5 + 0.03), w, h - 0.06, d, 0.055, 0)
    # Transom bar at 74% height
    tz = 0.06 + (h - 0.06) * 0.72
    add_box(bm, (0, 0, tz), (w - 0.08, d * 0.9, 0.05), 0)
    # Top transom glass
    th = (h - 0.03) - tz - 0.05
    add_box(bm, (0, 0.0, tz + 0.025 + th * 0.5), (w - 0.12, 0.014, th), 1)
    # Two lower casement leaves (right leaf cracked slightly open 12 deg for realism!)
    lw = (w - 0.14) * 0.5
    lh = tz - 0.10
    lcz = 0.085 + lh * 0.5
    add_box(bm, (0, 0, lcz), (0.045, d * 0.85, lh), 0)  # center mullion
    add_frame_rect(bm, (-lw * 0.5 - 0.01, -0.01, lcz), lw, lh, 0.045, 0.04, 0)
    add_box(bm, (-lw * 0.5 - 0.01, -0.01, lcz), (lw - 0.07, 0.012, lh - 0.07), 1)
    add_frame_rect(bm, (lw * 0.5 + 0.01, -0.01, lcz), lw, lh, 0.045, 0.04, 0)
    add_box(bm, (lw * 0.5 + 0.01, -0.01, lcz), (lw - 0.07, 0.012, lh - 0.07), 1)
    # Handles
    add_box(bm, (-0.06, -0.045, lcz - 0.06), (0.02, 0.04, 0.12), 3)
    add_box(bm, (0.06, -0.045, lcz - 0.06), (0.02, 0.04, 0.12), 3)
    return finalize_bmesh_object("Mod_Win_Casement", bm, mats, uv_scale=0.8)


def _build_win_aluminum(m):
    """03. 铝合金窗 (2.20 x 0.20 x 1.45m) — classic Southern China 3-bay silver aluminum window."""
    bm = bmesh.new()
    mats = [m["metal_aluminum"], m["glass_window"], m["concrete_trim"]]
    w, h, d = 2.20, 1.45, 0.15
    add_box(bm, (0, -0.035, 0.03), (w + 0.12, d + 0.09, 0.06), 2, bevel_width=0.008)
    add_frame_rect(bm, (0, 0, h * 0.5 + 0.03), w, h - 0.06, d, 0.05, 0)
    # Upper fanlight bar
    fz = 1.08
    add_box(bm, (0, 0, fz), (w - 0.08, d * 0.85, 0.045), 0)
    # 2 vertical mullions dividing into 3 bays
    for x in (-w / 6.0, w / 6.0):
        add_box(bm, (x, 0, h * 0.5 + 0.03), (0.045, d * 0.85, h - 0.12), 0)
    # Glass panes with subtle inner sash frames
    bay_w = (w - 0.16) / 3.0
    for idx in (-1, 0, 1):
        bx = idx * (w / 3.0 - 0.02)
        add_frame_rect(bm, (bx, -0.01 if idx == 0 else 0.01, 0.58), bay_w - 0.02, 0.94, 0.032, 0.028, 0)
        add_box(bm, (bx, -0.01 if idx == 0 else 0.01, 0.58), (bay_w - 0.07, 0.01, 0.88), 1)
        add_box(bm, (bx, 0.0, 1.25), (bay_w - 0.04, 0.01, 0.28), 1)
    return finalize_bmesh_object("Mod_Win_Aluminum", bm, mats, uv_scale=0.8)


def _build_win_floor_glass(m):
    """04. 落地玻璃窗 (2.80 x 0.22 x 2.75m) — Sanya oceanfront resort/tower floor-to-ceiling window."""
    bm = bmesh.new()
    mats = [m["metal_dark"], m["glass_curtain"], m["metal_aluminum"]]
    w, h, d = 2.80, 2.75, 0.18
    add_frame_rect(bm, (0, 0, h * 0.5), w, h, d, 0.075, 0)
    # Vertical structural mullions (3 bays)
    for x in (-w / 6.0, w / 6.0):
        add_box(bm, (x, 0, h * 0.5), (0.065, d, h - 0.10), 0)
    # Safety waist transom & top transom
    add_box(bm, (0, 0, 0.95), (w - 0.10, d * 0.7, 0.05), 2)
    add_box(bm, (0, 0, 2.25), (w - 0.10, d * 0.7, 0.05), 0)
    # Glass glazing
    add_box(bm, (0, 0.01, h * 0.5), (w - 0.14, 0.018, h - 0.14), 1)
    # Interior stainless safety bar across waist
    add_cylinder(bm, (-w * 0.46, 0.05, 1.05), (w * 0.46, 0.05, 1.05), 0.016, 8, 2)
    return finalize_bmesh_object("Mod_Win_FloorGlass", bm, mats, uv_scale=0.6)


def _build_win_security_grille(m):
    """05. 防盗网窗 (1.60 x 0.52 x 1.65m) — iconic Hainan boxed stainless security cage + rain hood."""
    bm = bmesh.new()
    mats = [m["stainless_steel"], m["metal_aluminum"], m["glass_window"], m["galvanized_steel"]]
    w, h = 1.56, 1.52
    cage_d = 0.42
    # Inner sliding window
    add_frame_rect(bm, (0, 0.04, h * 0.5), w - 0.08, h - 0.08, 0.12, 0.045, 1)
    add_box(bm, (0, 0.04, h * 0.5), (w - 0.16, 0.012, h - 0.16), 2)
    add_box(bm, (0, 0.03, h * 0.5), (0.04, 0.06, h - 0.14), 1)
    # Protruding stainless-steel box cage (outer square tubing frame)
    add_frame_rect(bm, (0, -cage_d, h * 0.5), w, h, 0.025, 0.025, 0)
    for sx in (-w * 0.5 + 0.012, w * 0.5 - 0.012):
        for sz in (0.012, h * 0.5, h - 0.012):
            add_box(bm, (sx, -cage_d * 0.5, sz), (0.022, cage_d, 0.022), 0)
    # Front vertical stainless rods (every 0.12m)
    n_v = 12
    for i in range(1, n_v):
        x = -w * 0.5 + i * (w / n_v)
        add_cylinder(bm, (x, -cage_d, 0.02), (x, -cage_d, h - 0.02), 0.009, 6, 0)
    # Front horizontal tie bars
    for z in (0.38, 0.76, 1.14):
        add_box(bm, (0, -cage_d, z), (w, 0.018, 0.020), 0)
    # Side vertical rods
    for side in (-w * 0.5 + 0.012, w * 0.5 - 0.012):
        for d_off in (-0.14, -0.28):
            add_cylinder(bm, (side, d_off, 0.02), (side, d_off, h - 0.02), 0.008, 6, 0)
    # Bottom flower-pot shelf slats
    for i in range(1, 10):
        x = -w * 0.5 + i * (w / 10.0)
        add_box(bm, (x, -cage_d * 0.5, 0.015), (0.018, cage_d, 0.015), 0)
    # Sloped corrugated metal rain hood on top
    add_box(bm, (0, -cage_d * 0.56, h + 0.045), (w + 0.08, cage_d + 0.16, 0.022), 3, rot_euler=(-0.18, 0, 0))
    return finalize_bmesh_object("Mod_Win_SecurityGrille", bm, mats, uv_scale=1.0)


def _build_win_louver(m):
    """06. 热带百叶窗 (1.40 x 0.20 x 1.50m) — Hainan tropical sun-shading tilted louver blades."""
    bm = bmesh.new()
    mats = [m["wood_teak"], m["metal_dark"], m["concrete_trim"]]
    w, h, d = 1.40, 1.50, 0.16
    add_box(bm, (0, -0.03, 0.03), (w + 0.10, d + 0.08, 0.06), 2, bevel_width=0.006)
    add_frame_rect(bm, (0, 0, h * 0.5 + 0.03), w, h - 0.06, d, 0.06, 1)
    add_box(bm, (0, 0, h * 0.5 + 0.03), (0.045, d * 0.9, h - 0.14), 1)
    # 12 angled tropical louver slats in each half
    n_slats = 12
    z0, z1 = 0.12, h - 0.08
    for i in range(n_slats):
        z = z0 + (i + 0.5) * (z1 - z0) / n_slats
        for side in (-1, 1):
            bx = side * (w * 0.24)
            add_box(bm, (bx, -0.01, z), (w * 0.42, 0.11, 0.018), 0, rot_euler=(-0.55, 0, 0))
    return finalize_bmesh_object("Mod_Win_Louver", bm, mats, uv_scale=1.0)


def _build_door_shop_glass(m):
    """07. 商铺玻璃门 (2.40 x 0.22 x 2.65m) — commercial double glass storefront door + handles."""
    bm = bmesh.new()
    mats = [m["metal_dark"], m["glass_shopfront"], m["stainless_steel"]]
    w, h, d = 2.40, 2.65, 0.18
    add_frame_rect(bm, (0, 0, h * 0.5), w, h, d, 0.07, 0)
    # Transom at 2.15m
    add_box(bm, (0, 0, 2.15), (w - 0.10, d, 0.065), 0)
    # Top glass transom
    add_box(bm, (0, 0, 2.40), (w - 0.14, 0.016, 0.44), 1)
    # Two framed glass door leaves + bottom kick plates
    dw = (w - 0.18) * 0.5
    for side in (-1, 1):
        dx = side * (dw * 0.5 + 0.015)
        add_frame_rect(bm, (dx, 0, 1.07), dw, 2.10, 0.055, 0.055, 0)
        add_box(bm, (dx, 0, 0.11), (dw - 0.04, 0.06, 0.18), 2)  # stainless kickplate
        add_box(bm, (dx, 0, 1.12), (dw - 0.10, 0.014, 1.88), 1)
        # Tubular stainless pull handles (front & back)
        hx = side * 0.10
        for hy in (-0.065, 0.065):
            add_cylinder(bm, (hx, hy, 0.85), (hx, hy, 1.35), 0.016, 8, 2)
            add_cylinder(bm, (hx, 0, 0.90), (hx, hy, 0.90), 0.012, 6, 2)
            add_cylinder(bm, (hx, 0, 1.30), (hx, hy, 1.30), 0.012, 6, 2)
    return finalize_bmesh_object("Mod_Door_ShopGlass", bm, mats, uv_scale=0.6)


def _build_door_roller_shutter(m):
    """08. 卷帘门 (3.00 x 0.34 x 2.85m) — classic Southern China corrugated commercial roller shutter."""
    bm = bmesh.new()
    mats = [m["galvanized_steel"], m["metal_dark"], m["stainless_steel"]]
    w, h = 3.00, 2.85
    # Upper coil housing box
    add_box(bm, (0, -0.10, h - 0.18), (w + 0.08, 0.34, 0.36), 1, bevel_width=0.01)
    # Left & right vertical guide channels
    for sx in (-w * 0.5 + 0.035, w * 0.5 - 0.035):
        add_box(bm, (sx, -0.02, (h - 0.34) * 0.5), (0.07, 0.10, h - 0.34), 1)
    # Corrugated horizontal shutter slats (24 ribs for unmistakable clay/wireframe silhouette!)
    n_slats = 22
    shutter_h = h - 0.38
    slat_h = shutter_h / n_slats
    for i in range(n_slats):
        z = 0.06 + (i + 0.5) * slat_h
        add_box(bm, (0, -0.01, z), (w - 0.12, 0.028, slat_h * 0.78), 0)
        add_box(bm, (0, -0.024, z), (w - 0.12, 0.012, slat_h * 0.35), 0)
    # Heavy bottom lock rail + keyhole + pull handle
    add_box(bm, (0, -0.025, 0.045), (w - 0.10, 0.055, 0.09), 1)
    add_box(bm, (0, -0.06, 0.05), (0.20, 0.02, 0.035), 2)
    return finalize_bmesh_object("Mod_Door_RollerShutter", bm, mats, uv_scale=0.8)


def _build_door_lobby_entry(m):
    """09. 单元门头/入户大门 (3.20 x 0.85 x 3.10m) — residential unit entrance portal + canopy + intercom."""
    bm = bmesh.new()
    mats = [m["concrete_trim"], m["door_security_brown"], m["glass_window"], m["stainless_steel"], m["metal_dark"]]
    w, h = 3.20, 3.10
    # Architectural stone/concrete portal piers & lintel
    for sx in (-w * 0.5 + 0.22, w * 0.5 - 0.22):
        add_box(bm, (sx, -0.18, h * 0.5), (0.44, 0.46, h), 0, bevel_width=0.015)
    add_box(bm, (0, -0.22, h - 0.22), (w + 0.16, 0.56, 0.44), 0, bevel_width=0.018)
    # Protruding entry canopy slab with soffit accent
    add_box(bm, (0, -0.52, h - 0.46), (w + 0.26, 0.72, 0.12), 4, bevel_width=0.01)
    # Unit number plaque on lintel
    add_box(bm, (0, -0.51, h - 0.22), (0.95, 0.04, 0.22), 3)
    # Double security door + sidelights
    add_frame_rect(bm, (0, 0.0, 1.32), w - 0.88, 2.64, 0.14, 0.06, 4)
    for side in (-1, 1):
        add_box(bm, (side * 0.48, 0.0, 1.15), (0.90, 0.06, 2.24), 1)
        add_box(bm, (side * 0.48, -0.02, 1.45), (0.48, 0.03, 1.10), 2)  # door vision glass
        add_cylinder(bm, (side * 0.10, -0.07, 0.95), (side * 0.10, -0.07, 1.35), 0.015, 8, 3)
    # Entry threshold step
    add_box(bm, (0, -0.26, 0.06), (w - 0.60, 0.52, 0.12), 0, bevel_width=0.01)
    # Keypad intercom panel on right pier
    add_box(bm, (w * 0.5 - 0.22, -0.43, 1.38), (0.16, 0.05, 0.28), 3)
    return finalize_bmesh_object("Mod_Door_LobbyEntry", bm, mats, uv_scale=0.5)


# =====================================================================
# GROUP B: BALCONIES (6 COMPONENTS)
# =====================================================================

def _build_balc_cantilever(m):
    """10. 悬挑现代阳台 (3.40 x 1.45 x 1.20m) — sculpted bullnose concrete slab + sleek rail."""
    bm = bmesh.new()
    mats = [m["phoenix_shell"], m["metal_dark"], m["glass_railing"], m["concrete_trim"]]
    w, d, rh = 3.40, 1.45, 1.12
    # Main cantilevered slab with recessed drip groove
    add_box(bm, (0, -d * 0.5, 0.11), (w, d, 0.22), 0, bevel_width=0.025)
    add_box(bm, (0, -d + 0.05, 0.02), (w - 0.12, 0.05, 0.04), 3)  # soffit reveal
    # Slim upturned curb
    add_box(bm, (0, -d + 0.06, 0.27), (w, 0.12, 0.10), 0)
    # Corner + intermediate dark metal posts
    for px in (-w * 0.5 + 0.06, -w * 0.17, w * 0.17, w * 0.5 - 0.06):
        add_box(bm, (px, -d + 0.06, 0.22 + rh * 0.5), (0.045, 0.045, rh), 1)
    for sx in (-w * 0.5 + 0.06, w * 0.5 - 0.06):
        add_box(bm, (sx, -d * 0.5, 0.22 + rh * 0.5), (0.045, 0.045, rh), 1)
    # Continuous top handrail
    add_box(bm, (0, -d + 0.06, 0.22 + rh), (w, 0.06, 0.045), 1, bevel_width=0.008)
    for sx in (-w * 0.5 + 0.06, w * 0.5 - 0.06):
        add_box(bm, (sx, -d * 0.5, 0.22 + rh), (0.06, d, 0.045), 1)
    # Tempered glass guard panels
    add_box(bm, (0, -d + 0.06, 0.22 + rh * 0.48), (w - 0.16, 0.018, rh - 0.16), 2)
    for sx in (-w * 0.5 + 0.06, w * 0.5 - 0.06):
        add_box(bm, (sx, -d * 0.5, 0.22 + rh * 0.48), (0.018, d - 0.16, rh - 0.16), 2)
    return finalize_bmesh_object("Mod_Balc_Cantilever", bm, mats, uv_scale=0.5)


def _build_balc_metal_rail(m):
    """11. 金属栏杆阳台 (3.00 x 1.25 x 1.15m) — classic Sanya residential vertical picket railing."""
    bm = bmesh.new()
    mats = [m["concrete_trim"], m["metal_dark"], m["stainless_steel"]]
    w, d, rh = 3.00, 1.25, 1.05
    add_box(bm, (0, -d * 0.5, 0.09), (w, d, 0.18), 0, bevel_width=0.012)
    add_box(bm, (0, -d + 0.06, 0.23), (w, 0.12, 0.10), 0)
    # Top & bottom horizontal bars (front + sides)
    for z in (0.36, 0.18 + rh):
        add_box(bm, (0, -d + 0.06, z), (w - 0.04, 0.05, 0.04), 1)
        for sx in (-w * 0.5 + 0.05, w * 0.5 - 0.05):
            add_box(bm, (sx, -d * 0.5, z), (0.05, d - 0.06, 0.04), 1)
    # Front vertical pickets (every 0.13m)
    n_p = 21
    for i in range(n_p):
        x = -w * 0.5 + 0.06 + i * (w - 0.12) / (n_p - 1)
        is_post = (i in (0, 7, 14, n_p - 1))
        sz = 0.042 if is_post else 0.018
        add_box(bm, (x, -d + 0.06, 0.36 + (rh - 0.18) * 0.5), (sz, sz, rh - 0.18), 1)
    # Side pickets
    for sx in (-w * 0.5 + 0.05, w * 0.5 - 0.05):
        for j in range(1, 8):
            y = -j * (d - 0.12) / 8.0
            add_box(bm, (sx, y, 0.36 + (rh - 0.18) * 0.5), (0.018, 0.018, rh - 0.18), 1)
    # Top stainless handrail cap
    add_cylinder(bm, (-w * 0.5 + 0.04, -d + 0.06, 0.20 + rh), (w * 0.5 - 0.04, -d + 0.06, 0.20 + rh), 0.024, 10, 2)
    return finalize_bmesh_object("Mod_Balc_MetalRail", bm, mats, uv_scale=0.5)


def _build_balc_glass_rail(m):
    """12. 玻璃栏杆海景阳台 (3.60 x 1.50 x 1.22m) — frameless spigot glass + warm teak rail."""
    bm = bmesh.new()
    mats = [m["concrete_trim"], m["glass_railing"], m["wood_teak"], m["stainless_steel"]]
    w, d, rh = 3.60, 1.50, 1.08
    add_box(bm, (0, -d * 0.5, 0.10), (w, d, 0.20), 0, bevel_width=0.018)
    # Decking planks on floor
    add_box(bm, (0, -d * 0.5, 0.215), (w - 0.16, d - 0.16, 0.03), 2)
    # Stainless floor spigots
    for x in (-w * 0.42, -w * 0.14, w * 0.14, w * 0.42):
        add_box(bm, (x, -d + 0.07, 0.26), (0.05, 0.06, 0.12), 3)
    # Laminated glass panels
    add_box(bm, (0, -d + 0.07, 0.24 + rh * 0.5), (w - 0.08, 0.02, rh - 0.06), 1)
    for sx in (-w * 0.5 + 0.07, w * 0.5 - 0.07):
        add_box(bm, (sx, -d * 0.5, 0.24 + rh * 0.5), (0.02, d - 0.10, rh - 0.06), 1)
    # Warm tropical teak top rail
    add_box(bm, (0, -d + 0.07, 0.22 + rh), (w - 0.02, 0.075, 0.05), 2, bevel_width=0.01)
    for sx in (-w * 0.5 + 0.07, w * 0.5 - 0.07):
        add_box(bm, (sx, -d * 0.5, 0.22 + rh), (0.075, d - 0.04, 0.05), 2, bevel_width=0.01)
    return finalize_bmesh_object("Mod_Balc_GlassRail", bm, mats, uv_scale=0.5)


def _build_balc_enclosed(m):
    """13. 封闭式铝合金阳台 (3.20 x 1.25 x 2.85m) — common retrofitted Sanya sun-room balcony."""
    bm = bmesh.new()
    mats = [m["concrete_trim"], m["metal_aluminum"], m["glass_window"], m["stucco_cream"]]
    w, d, h = 3.20, 1.25, 2.85
    # Floor & Ceiling slabs
    add_box(bm, (0, -d * 0.5, 0.08), (w, d, 0.16), 0, bevel_width=0.01)
    add_box(bm, (0, -d * 0.5, h - 0.08), (w, d, 0.16), 0, bevel_width=0.01)
    # Solid lower parapet wall (0.95m high, non-overlapping sides)
    add_box(bm, (0, -d + 0.08, 0.55), (w, 0.16, 0.88), 3)
    for sx in (-w * 0.5 + 0.08, w * 0.5 - 0.08):
        add_box(bm, (sx, -(d - 0.16) * 0.5, 0.55), (0.16, d - 0.16, 0.88), 3)
    # Upper 4-bay aluminum sliding window enclosure
    win_h = h - 0.16 - 0.99
    win_cz = 0.99 + win_h * 0.5
    add_frame_rect(bm, (0, -d + 0.08, win_cz), w - 0.06, win_h, 0.10, 0.05, 1)
    for x in (-w * 0.25, 0.0, w * 0.25):
        add_box(bm, (x, -d + 0.08, win_cz), (0.045, 0.09, win_h - 0.08), 1)
    add_box(bm, (0, -d + 0.08, win_cz + win_h * 0.28), (w - 0.12, 0.08, 0.04), 1)
    add_box(bm, (0, -d + 0.08, win_cz), (w - 0.14, 0.014, win_h - 0.10), 2)
    # Side enclosure glass + mullions
    for sx in (-w * 0.5 + 0.08, w * 0.5 - 0.08):
        add_box(bm, (sx, -d * 0.5, win_cz), (0.014, d - 0.16, win_h - 0.10), 2)
        add_box(bm, (sx, -d * 0.5, win_cz), (0.08, 0.045, win_h - 0.06), 1)
    return finalize_bmesh_object("Mod_Balc_Enclosed", bm, mats, uv_scale=0.5)


def _build_balc_corner(m):
    """14. 转角 L 型阳台 (3.20 x 3.20 x 1.20m) — wraparound L-shaped corner ocean balcony."""
    bm = bmesh.new()
    mats = [m["phoenix_shell"], m["metal_dark"], m["glass_railing"]]
    arm, dep, rh = 3.20, 1.30, 1.08
    # L-shaped cantilevered slab (front arm + right arm)
    add_box(bm, (0, -dep * 0.5, 0.10), (arm, dep, 0.20), 0, bevel_width=0.02)
    add_box(bm, (arm * 0.5 - dep * 0.5, dep * 0.5 + (arm - dep) * 0.5 - dep * 0.5, 0.10), (dep, arm - dep, 0.20), 0, bevel_width=0.02)
    # Front railing along -Y
    add_box(bm, (0, -dep + 0.06, 0.20 + rh), (arm, 0.06, 0.045), 1)
    add_box(bm, (0, -dep + 0.06, 0.20 + rh * 0.5), (arm - 0.08, 0.02, rh - 0.06), 2)
    # Right side railing along +X
    rx = arm * 0.5 - 0.06
    add_box(bm, (rx, (arm - dep) * 0.5 - dep * 0.5, 0.20 + rh), (0.06, arm, 0.045), 1)
    add_box(bm, (rx, (arm - dep) * 0.5 - dep * 0.5, 0.20 + rh * 0.5), (0.02, arm - 0.08, rh - 0.06), 2)
    # Corner structural posts
    for px, py in ((-arm * 0.5 + 0.06, -dep + 0.06), (0.0, -dep + 0.06), (rx, -dep + 0.06), (rx, 0.4), (rx, arm - dep - 0.06)):
        add_box(bm, (px, py, 0.20 + rh * 0.5), (0.05, 0.05, rh), 1)
    return finalize_bmesh_object("Mod_Balc_Corner", bm, mats, uv_scale=0.5)


def _build_balc_old_residential(m):
    """15. 老式住宅通透花砖阳台 (2.80 x 1.15 x 1.15m) — 1990s Hainan breeze-block parapet + clothes rail."""
    bm = bmesh.new()
    mats = [m["concrete_trim"], m["breeze_block"], m["galvanized_steel"], m["pvc_white"]]
    w, d = 2.80, 1.15
    # Weathered floor slab + water-drip soffit
    add_box(bm, (0, -d * 0.5, 0.08), (w, d, 0.16), 0, bevel_width=0.01)
    # Solid corner piers + top coping + bottom plinth
    for sx in (-w * 0.5 + 0.12, w * 0.5 - 0.12):
        add_box(bm, (sx, -d + 0.09, 0.62), (0.24, 0.18, 0.94), 0)
        add_box(bm, (sx, -d * 0.5, 0.62), (0.16, d - 0.10, 0.94), 0)
    add_box(bm, (0, -d + 0.09, 0.26), (w - 0.36, 0.16, 0.20), 0)
    add_box(bm, (0, -d + 0.09, 1.07), (w + 0.04, 0.22, 0.09), 0, bevel_width=0.01)
    # Openwork Southern China breeze blocks (花格砖 — 7 columns x 2 rows with diamond/cross voids!)
    n_cols = 7
    bw = (w - 0.48) / n_cols
    for c in range(n_cols):
        cx = -w * 0.5 + 0.24 + (c + 0.5) * bw
        for r in range(2):
            cz = 0.52 + r * 0.32
            add_frame_rect(bm, (cx, -d + 0.09, cz), bw - 0.015, 0.30, 0.14, 0.035, 1)
            # Inner diagonal diamond lattice inside each breeze block
            add_box(bm, (cx, -d + 0.09, cz), (bw * 0.52, 0.12, 0.028), 1, rot_euler=(0, 0.78, 0))
            add_box(bm, (cx, -d + 0.09, cz), (bw * 0.52, 0.12, 0.028), 1, rot_euler=(0, -0.78, 0))
    # Protruding galvanized laundry drying pole brackets
    for sx in (-0.95, 0.95):
        add_box(bm, (sx, -d - 0.18, 1.02), (0.03, 0.42, 0.03), 2)
    add_cylinder(bm, (-1.15, -d - 0.34, 1.02), (1.15, -d - 0.34, 1.02), 0.014, 8, 2)
    # Small rainwater overflow spout
    add_cylinder(bm, (w * 0.36, -d + 0.12, 0.14), (w * 0.36, -d - 0.14, 0.12), 0.028, 8, 3)
    return finalize_bmesh_object("Mod_Balc_OldResidential", bm, mats, uv_scale=0.7)


# =====================================================================
# GROUP C: FACADE & ROOF ATTACHMENTS (10 COMPONENTS)
# =====================================================================

def _build_att_ac_unit(m):
    """16. 空调外机与三角支架 (0.92 x 0.48 x 0.74m) — condenser unit + recessed fan grill + steel L-brackets."""
    bm = bmesh.new()
    mats = [m["ac_unit"], m["rubber_dark"], m["galvanized_steel"], m["pvc_white"]]
    # Two triangular galvanized steel wall brackets
    for sx in (-0.30, 0.30):
        add_box(bm, (sx, -0.02, 0.22), (0.038, 0.038, 0.44), 2)  # vertical wall leg
        add_box(bm, (sx, -0.22, 0.20), (0.038, 0.44, 0.038), 2)  # horizontal arm
        add_box(bm, (sx, -0.20, 0.10), (0.03, 0.38, 0.03), 2, rot_euler=(-0.55, 0, 0))  # diagonal brace
    # Main condenser casing (beveled)
    add_box(bm, (0, -0.23, 0.50), (0.86, 0.34, 0.58), 0, bevel_width=0.015)
    # Recessed circular dark fan cavity + concentric guard rings + hub
    add_cylinder(bm, (-0.14, -0.39, 0.50), (-0.14, -0.408, 0.50), 0.22, 16, 1)
    # Cross fan grill ribs
    for ang in (0.0, math.pi / 4, math.pi / 2, 3 * math.pi / 4):
        add_box(bm, (-0.14, -0.412, 0.50), (0.43, 0.01, 0.014), 0, rot_euler=(0, ang, 0))
    # Right-side service panel + nameplate + louver vents
    add_box(bm, (0.28, -0.405, 0.62), (0.20, 0.01, 0.07), 2)
    for k in range(5):
        add_box(bm, (0.28, -0.402, 0.30 + k * 0.045), (0.18, 0.01, 0.018), 1)
    # Insulated refrigerant pipe bundle looping into wall
    add_cylinder(bm, (0.43, -0.26, 0.36), (0.48, -0.26, 0.26), 0.026, 8, 3)
    add_cylinder(bm, (0.48, -0.26, 0.26), (0.48, -0.02, 0.26), 0.026, 8, 3)
    return finalize_bmesh_object("Mod_Att_ACUnit", bm, mats, uv_scale=1.2)


def _build_att_drainpipe(m):
    """17. 外墙 PVC 雨水立管 (0.24 x 0.26 x 3.20m) — downpipe, wall clamps, hopper & bottom elbow shoe."""
    bm = bmesh.new()
    mats = [m["pvc_white"], m["galvanized_steel"]]
    # Main vertical PVC pipe
    add_cylinder(bm, (0, -0.10, 0.24), (0, -0.10, 3.05), 0.052, 12, 0)
    # Top rainwater collector hopper box
    add_cylinder(bm, (0, -0.10, 3.00), (0, -0.10, 3.20), 0.056, 12, 0, radius2=0.11)
    # Pipe coupling sleeves + wall mounting clamps every 0.85m
    for z in (0.45, 1.30, 2.15, 2.85):
        add_cylinder(bm, (0, -0.10, z - 0.02), (0, -0.10, z + 0.02), 0.062, 12, 1)
        add_box(bm, (0, -0.04, z), (0.03, 0.08, 0.028), 1)
        add_box(bm, (0, -0.008, z), (0.14, 0.016, 0.032), 1)
    # Bottom 45° discharge elbow shoe
    add_cylinder(bm, (0, -0.10, 0.24), (0, -0.22, 0.08), 0.054, 12, 0)
    return finalize_bmesh_object("Mod_Att_Drainpipe", bm, mats, uv_scale=1.0)


def _build_att_sun_awning(m):
    """18. 商铺折臂遮阳棚 (3.20 x 1.45 x 0.78m) — striped coastal shop awning with scalloped valance & arms."""
    bm = bmesh.new()
    mats = [m["awning_stripe_blue"], m["awning_stripe_cream"], m["metal_aluminum"], m["metal_dark"]]
    w, d = 3.20, 1.42
    # Wall roller cassette bar
    add_cylinder(bm, (-w * 0.5, -0.06, 0.68), (w * 0.5, -0.06, 0.68), 0.055, 10, 2)
    # Alternating colored canopy stripes sloped down at 22 deg
    n_stripes = 10
    sw = w / n_stripes
    for i in range(n_stripes):
        sx = -w * 0.5 + (i + 0.5) * sw
        mi = 0 if i % 2 == 0 else 1
        add_box(bm, (sx, -d * 0.5 - 0.02, 0.44), (sw - 0.004, d + 0.06, 0.026), mi, rot_euler=(-0.34, 0, 0))
        # Hanging front valance flap
        add_box(bm, (sx, -d - 0.01, 0.11), (sw - 0.004, 0.02, 0.19), mi)
    # Front aluminum drop bar
    add_box(bm, (0, -d, 0.21), (w + 0.04, 0.045, 0.05), 2)
    # Two articulated folding tension arms underneath
    for side in (-1, 1):
        ax = side * (w * 0.36)
        add_cylinder(bm, (ax, -0.05, 0.56), (ax * 0.85, -d * 0.52, 0.34), 0.022, 8, 3)
        add_cylinder(bm, (ax * 0.85, -d * 0.52, 0.34), (ax, -d + 0.04, 0.21), 0.020, 8, 3)
    return finalize_bmesh_object("Mod_Att_SunAwning", bm, mats, uv_scale=1.0)


def _build_att_rain_canopy(m):
    """19. 不锈钢钢化玻璃雨棚 (2.80 x 1.25 x 0.65m) — cantilevered glass doorway canopy with tie rods."""
    bm = bmesh.new()
    mats = [m["stainless_steel"], m["glass_railing"], m["metal_dark"]]
    w, d = 2.80, 1.22
    # Wall ledger beam
    add_box(bm, (0, -0.04, 0.14), (w, 0.08, 0.12), 2)
    # 3 tapered cantilevered steel ribs
    for rx in (-w * 0.40, 0.0, w * 0.40):
        add_box(bm, (rx, -d * 0.52, 0.11), (0.045, d, 0.06), 0, rot_euler=(-0.06, 0, 0))
        # Diagonal stainless tension tie-rod + wall clevis
        add_cylinder(bm, (rx, -0.04, 0.62), (rx, -d * 0.82, 0.14), 0.012, 8, 0)
        add_box(bm, (rx, -0.02, 0.62), (0.08, 0.04, 0.08), 0)
    # Tempered glass canopy sheet + front drip trim
    add_box(bm, (0, -d * 0.52, 0.16), (w + 0.04, d + 0.06, 0.022), 1, rot_euler=(-0.06, 0, 0))
    add_box(bm, (0, -d - 0.04, 0.115), (w + 0.06, 0.035, 0.045), 0)
    return finalize_bmesh_object("Mod_Att_RainCanopy", bm, mats, uv_scale=0.8)


def _build_att_roof_tank(m):
    """20. 屋顶不锈钢水箱 (1.40 x 1.40 x 2.15m) — iconic Southern China 304 stainless cylindrical water tower."""
    bm = bmesh.new()
    mats = [m["stainless_steel"], m["galvanized_steel"], m["pvc_white"]]
    # 4-legged steel angle frame stand (0.65m tall)
    r_leg = 0.52
    for ang_deg in (45, 135, 225, 315):
        a = math.radians(ang_deg)
        lx, ly = math.cos(a) * r_leg, math.sin(a) * r_leg
        add_cylinder(bm, (lx, ly, 0.0), (lx * 0.92, ly * 0.92, 0.68), 0.028, 8, 1)
    # Cross braces
    add_box(bm, (0, 0, 0.25), (0.98, 0.03, 0.035), 1)
    add_box(bm, (0, 0, 0.25), (0.03, 0.98, 0.035), 1)
    add_box(bm, (0, 0, 0.66), (1.02, 1.02, 0.045), 1)
    # Cylindrical stainless tank with horizontal stiffening ribs & conical top lid
    add_cylinder(bm, (0, 0, 0.68), (0, 0, 1.92), 0.58, 20, 0)
    for rz in (0.98, 1.30, 1.62):
        add_cylinder(bm, (0, 0, rz - 0.015), (0, 0, rz + 0.015), 0.598, 20, 0)
    add_cylinder(bm, (0, 0, 1.92), (0, 0, 2.08), 0.59, 20, 0, radius2=0.14)
    # Manhole hatch on top
    add_cylinder(bm, (0.20, 0, 1.98), (0.20, 0, 2.14), 0.16, 12, 0)
    # Inlet/outlet PVC vertical standpipes
    add_cylinder(bm, (0.64, 0.10, 0.0), (0.64, 0.10, 1.75), 0.026, 8, 2)
    add_cylinder(bm, (0.55, 0.10, 1.75), (0.64, 0.10, 1.75), 0.026, 8, 2)
    add_cylinder(bm, (0.64, -0.14, 0.0), (0.64, -0.14, 0.80), 0.026, 8, 2)
    add_cylinder(bm, (0.55, -0.14, 0.80), (0.64, -0.14, 0.80), 0.026, 8, 2)
    return finalize_bmesh_object("Mod_Att_RoofTank", bm, mats, uv_scale=0.8)


def _build_att_solar_heater(m):
    """21. 屋顶真空管太阳能热水器 (2.10 x 1.85 x 1.38m) — 18 dark glass vacuum tubes + insulated tank."""
    bm = bmesh.new()
    mats = [m["stainless_steel"], m["solar_tube_dark"], m["galvanized_steel"], m["pvc_white"]]
    w = 2.00
    # Sloped steel support frame (32 deg south-facing tilt)
    for sx in (-0.82, 0.82):
        add_box(bm, (sx, 0.0, 0.03), (0.045, 1.70, 0.045), 2)  # bottom rail
        add_cylinder(bm, (sx, 0.78, 0.04), (sx, 0.78, 1.10), 0.025, 8, 2)  # rear vertical post
        add_cylinder(bm, (sx, -0.82, 0.04), (sx, 0.78, 1.10), 0.025, 8, 2)  # sloped stringer
        add_cylinder(bm, (sx, -0.10, 0.04), (sx, 0.78, 0.65), 0.020, 8, 2)  # cross brace
    add_box(bm, (0, -0.80, 0.09), (w, 0.08, 0.08), 2)  # bottom tube tail trough
    # 18 vacuum collector glass tubes
    n_tubes = 18
    for i in range(n_tubes):
        tx = -0.90 + i * (1.80 / (n_tubes - 1))
        add_cylinder(bm, (tx, -0.80, 0.11), (tx, 0.66, 1.06), 0.029, 8, 1)
    # Horizontal insulated white/stainless header storage tank at top
    add_cylinder(bm, (-w * 0.52, 0.74, 1.14), (w * 0.52, 0.74, 1.14), 0.23, 18, 0)
    # End caps & feed pipe
    add_cylinder(bm, (-w * 0.52 - 0.02, 0.74, 1.14), (-w * 0.52, 0.74, 1.14), 0.235, 18, 3)
    add_cylinder(bm, (w * 0.52, 0.74, 1.14), (w * 0.52 + 0.02, 0.74, 1.14), 0.235, 18, 3)
    add_cylinder(bm, (0.98, 0.74, 0.0), (0.98, 0.74, 0.96), 0.022, 8, 3)
    return finalize_bmesh_object("Mod_Att_SolarHeater", bm, mats, uv_scale=0.8)


def _build_att_stair_penthouse(m):
    """22. 屋顶楼梯间/电梯机房 (3.80 x 3.20 x 2.95m) — rooftop stair bulkhead with steel door & louver."""
    bm = bmesh.new()
    mats = [m["concrete_trim"], m["rooftop_concrete"], m["metal_dark"], m["galvanized_steel"]]
    w, d, h = 3.80, 3.20, 2.75
    add_box(bm, (0, 0, h * 0.5), (w, d, h), 0, bevel_width=0.02)
    # Overhanging roof slab + parapet lip
    add_box(bm, (0, 0, h + 0.08), (w + 0.24, d + 0.24, 0.16), 1, bevel_width=0.015)
    # Recessed rooftop steel fire door on front (-Y, cleanly proud of wall face)
    add_box(bm, (-0.75, -d * 0.5 - 0.04, 1.08), (1.06, 0.08, 2.16), 2)
    add_box(bm, (-0.75, -d * 0.5 - 0.085, 1.08), (0.94, 0.03, 2.04), 3)
    add_box(bm, (-0.75, -d * 0.5 - 0.28, 2.26), (1.35, 0.52, 0.10), 0)  # small concrete rain hood
    # Machine-room exhaust louver vent on front right
    add_frame_rect(bm, (0.85, -d * 0.5 - 0.02, 1.85), 1.05, 0.65, 0.08, 0.05, 2)
    for k in range(5):
        add_box(bm, (0.85, -d * 0.5 - 0.03, 1.62 + k * 0.11), (0.94, 0.07, 0.02), 3, rot_euler=(-0.5, 0, 0))
    return finalize_bmesh_object("Mod_Att_StairPenthouse", bm, mats, uv_scale=0.4)


def _build_att_hvac_vent(m):
    """23. 商业空调排风百叶/冷机格栅 (1.60 x 0.90 x 1.25m) — commercial rooftop/wall HVAC plenum."""
    bm = bmesh.new()
    mats = [m["galvanized_steel"], m["metal_dark"], m["rubber_dark"]]
    w, d, h = 1.60, 0.85, 1.15
    # Base plinth rails
    for sy in (-0.34, 0.34):
        add_box(bm, (0, sy, 0.05), (w + 0.06, 0.08, 0.10), 1)
    # Main steel housing
    add_box(bm, (0, 0, 0.10 + h * 0.5), (w, d, h), 0, bevel_width=0.015)
    # Front intake louver blades
    add_frame_rect(bm, (0, -d * 0.5 - 0.01, 0.10 + h * 0.5), w - 0.22, h - 0.22, 0.06, 0.05, 1)
    for k in range(8):
        add_box(bm, (0, -d * 0.5 - 0.02, 0.28 + k * 0.105), (w - 0.30, 0.08, 0.02), 1, rot_euler=(-0.45, 0, 0))
    # Top twin axial exhaust fan cowls
    for sx in (-0.42, 0.42):
        add_cylinder(bm, (sx, 0, 0.10 + h), (sx, 0, 0.10 + h + 0.14), 0.32, 16, 1)
        add_cylinder(bm, (sx, 0, 0.10 + h + 0.02), (sx, 0, 0.10 + h + 0.12), 0.26, 16, 2)
    return finalize_bmesh_object("Mod_Att_HVACVent", bm, mats, uv_scale=0.6)


def _build_att_shop_signboard(m):
    """24. 临街商铺立体发光招牌灯箱 (3.60 x 0.34 x 0.95m) — Sanya streetfront 3D signboard."""
    bm = bmesh.new()
    mats = [m["signboard_red"], m["signboard_gold"], m["metal_dark"], m["metal_aluminum"]]
    w, h, d = 3.60, 0.92, 0.22
    # Structural steel wall standoffs
    for sx in (-1.45, 0.0, 1.45):
        add_box(bm, (sx, -0.05, h * 0.5), (0.06, 0.10, h - 0.14), 2)
    # Main illuminated fascia box + aluminum perimeter molding
    add_box(bm, (0, -0.18, h * 0.5), (w, d, h), 0, bevel_width=0.015)
    add_frame_rect(bm, (0, -0.295, h * 0.5), w + 0.04, h + 0.04, 0.06, 0.045, 3)
    # Raised 3D stylized Chinese character-block relief glyphs + underline bar (gives real 3D shadow in clay!)
    for idx in range(5):
        gx = -1.20 + idx * 0.58
        # Sculpted character-like multi-stroke block glyph (not a single blank bar!)
        add_box(bm, (gx, -0.32, h * 0.68), (0.36, 0.055, 0.08), 1)
        add_box(bm, (gx, -0.32, h * 0.50), (0.30, 0.055, 0.07), 1)
        add_box(bm, (gx, -0.32, h * 0.34), (0.38, 0.055, 0.08), 1)
        add_box(bm, (gx, -0.32, h * 0.52), (0.08, 0.055, 0.44), 1)
        if idx % 2 == 0:
            add_box(bm, (gx - 0.13, -0.32, h * 0.46), (0.06, 0.055, 0.26), 1)
            add_box(bm, (gx + 0.13, -0.32, h * 0.46), (0.06, 0.055, 0.26), 1)
    # Side logo emblem badge
    add_cylinder(bm, (1.42, -0.29, h * 0.52), (1.42, -0.34, h * 0.52), 0.22, 16, 1)
    # Bottom accent trim strip
    add_box(bm, (0, -0.31, 0.14), (w - 0.30, 0.04, 0.045), 1)
    return finalize_bmesh_object("Mod_Att_ShopSignboard", bm, mats, uv_scale=0.6)


def _build_att_facade_trim(m):
    """25. 骑楼南洋檐口与山花装饰构件 (3.60 x 0.48 x 1.25m) — Hainan Qilou stucco cornice + arch pediment."""
    bm = bmesh.new()
    mats = [m["stucco_cream"], m["concrete_trim"], m["terracotta_roof"]]
    w = 3.60
    # Stepped classical Nanyang cornice ledges
    add_box(bm, (0, -0.14, 0.10), (w, 0.28, 0.14), 0, bevel_width=0.01)
    add_box(bm, (0, -0.22, 0.26), (w + 0.16, 0.44, 0.16), 0, bevel_width=0.015)
    # Row of 14 dentil brackets under main cornice
    for i in range(14):
        dx = -w * 0.45 + i * (w * 0.90 / 13.0)
        add_box(bm, (dx, -0.24, 0.15), (0.10, 0.16, 0.10), 1)
    # Stepped parapet wing walls + side finials
    add_box(bm, (0, -0.10, 0.54), (w - 0.10, 0.22, 0.42), 0)
    for sx in (-w * 0.46, w * 0.46):
        add_box(bm, (sx, -0.12, 0.62), (0.28, 0.30, 0.56), 1, bevel_width=0.012)
        add_cylinder(bm, (sx, -0.12, 0.90), (sx, -0.12, 1.06), 0.10, 10, 1, radius2=0.04)
    # Central arched Nanyang pediment (山花) with recessed medallion
    add_arch_ribbon(bm, (0, -0.15, 0.64), 0.78, 0.56, 0.26, 0.14, segments=14, mat_idx=1)
    add_cylinder(bm, (0, -0.10, 0.84), (0, -0.22, 0.84), 0.20, 14, 2)
    add_box(bm, (0, -0.16, 0.48), (1.35, 0.24, 0.10), 1)
    return finalize_bmesh_object("Mod_Att_FacadeTrim", bm, mats, uv_scale=0.6)


# =====================================================================
# MASTER CATALOG (25 MODULAR ARCHITECTURAL COMPONENTS)
# =====================================================================

MODULAR_KIT_CATALOG = [
    # Doors & Windows (9)
    ("mod_win_sliding",         "推拉窗",           "Doors & Windows", _build_win_sliding),
    ("mod_win_casement",        "平开窗",           "Doors & Windows", _build_win_casement),
    ("mod_win_aluminum",        "铝合金三联窗",     "Doors & Windows", _build_win_aluminum),
    ("mod_win_floor_glass",     "海景落地玻璃窗",   "Doors & Windows", _build_win_floor_glass),
    ("mod_win_security_grille", "不锈钢防盗网窗",   "Doors & Windows", _build_win_security_grille),
    ("mod_win_louver",          "热带百叶窗",       "Doors & Windows", _build_win_louver),
    ("mod_door_shop_glass",     "临街商铺玻璃门",   "Doors & Windows", _build_door_shop_glass),
    ("mod_door_roller_shutter", "商业波纹卷帘门",   "Doors & Windows", _build_door_roller_shutter),
    ("mod_door_lobby_entry",    "住宅单元门头大门", "Doors & Windows", _build_door_lobby_entry),
    # Balconies (6)
    ("mod_balc_cantilever",     "悬挑现代阳台",     "Balconies",       _build_balc_cantilever),
    ("mod_balc_metal_rail",     "金属栏杆阳台",     "Balconies",       _build_balc_metal_rail),
    ("mod_balc_glass_rail",     "玻璃栏杆海景阳台", "Balconies",       _build_balc_glass_rail),
    ("mod_balc_enclosed",       "封闭铝合金阳台",   "Balconies",       _build_balc_enclosed),
    ("mod_balc_corner",         "转角 L 型阳台",    "Balconies",       _build_balc_corner),
    ("mod_balc_old_residential","老式花格砖阳台",   "Balconies",       _build_balc_old_residential),
    # Facade & Roof Attachments (10)
    ("mod_att_ac_unit",         "空调外机与支架",   "Attachments",     _build_att_ac_unit),
    ("mod_att_drainpipe",       "外墙 PVC 雨水管",  "Attachments",     _build_att_drainpipe),
    ("mod_att_sun_awning",      "商铺折臂遮阳棚",   "Attachments",     _build_att_sun_awning),
    ("mod_att_rain_canopy",     "不锈钢玻璃雨棚",   "Attachments",     _build_att_rain_canopy),
    ("mod_att_roof_tank",       "屋顶不锈钢水箱",   "Attachments",     _build_att_roof_tank),
    ("mod_att_solar_heater",    "真空管太阳能热水器","Attachments",    _build_att_solar_heater),
    ("mod_att_stair_penthouse", "屋顶楼梯机房",     "Attachments",     _build_att_stair_penthouse),
    ("mod_att_hvac_vent",       "商业空调排风冷机", "Attachments",     _build_att_hvac_vent),
    ("mod_att_shop_signboard",  "立体发光商铺招牌", "Attachments",     _build_att_shop_signboard),
    ("mod_att_facade_trim",     "骑楼南洋山花檐口", "Attachments",     _build_att_facade_trim),
]


def build_modular_component(asset_id: str, core_mats: dict):
    """Build a single modular component Blender Object by its Asset ID."""
    mats = build_modular_materials(core_mats)
    for cid, label, group, fn in MODULAR_KIT_CATALOG:
        if cid == asset_id:
            return fn(mats)
    raise KeyError(f"Unknown modular component ID: {asset_id}")


def build_all_modular_components(core_mats: dict):
    """Build all 25 modular components and return list of (id, label, group, obj)."""
    mats = build_modular_materials(core_mats)
    out = []
    for cid, label, group, fn in MODULAR_KIT_CATALOG:
        obj = fn(mats)
        out.append((cid, label, group, obj))
    return out
