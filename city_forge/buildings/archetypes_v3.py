"""
CITY FORGE V3 — 12 Authentic Sanya / Southern China 3D Building Archetypes.

Zero Western templates! Every building follows authentic Hainan / Southern China
construction grammar and assembles real 3D architectural elements (recessed windows,
stainless security cages 防盗网, breeze-block balconies 花格砖, glass ocean balconies,
Qilou arcades 骑楼, shop signboards & awnings, AC units + brackets, PVC drainpipes,
rooftop stainless water tanks, solar water heaters, stair penthouses, terracotta hip roofs).

Each archetype supports:
- variant = "A" (standard) or "B" (structural/height/material variant)
- lod = 0 (full 3D detail), 1 (medium silhouette), 2 (far block), -1 (collision hull)
"""
import math
import random
import bmesh
from city_forge.materials import get_or_create_pbr_material
from city_forge.modular.kit_factory import build_modular_materials
from city_forge.modular.bm_helpers import (
    add_box,
    add_cylinder,
    add_frame_rect,
    add_arch_ribbon,
    finalize_bmesh_object,
)


def build_archetype_materials(core_mats: dict) -> dict:
    """Build Hainan-specific architectural facade PBR palette."""
    m = build_modular_materials(core_mats)
    m["wall_old_stucco"] = get_or_create_pbr_material(
        "M_Arch_OldStucco", base_color=(0.76, 0.72, 0.64), roughness=0.88,
        tex_slot="weathered_concrete", uv_scale=(0.25, 0.25), tint_strength=0.45, normal_strength=0.6
    )
    m["wall_old_stucco_b"] = get_or_create_pbr_material(
        "M_Arch_OldStuccoWarm", base_color=(0.82, 0.74, 0.62), roughness=0.86,
        tex_slot="weathered_concrete", uv_scale=(0.25, 0.25), tint_strength=0.48, normal_strength=0.55
    )
    m["wall_mosaic_tile"] = get_or_create_pbr_material(
        "M_Arch_MosaicTile", base_color=(0.78, 0.80, 0.82), roughness=0.55,
        tex_slot="oldtown_tile", uv_scale=(0.55, 0.55), tint_strength=0.40, normal_strength=0.45
    )
    m["wall_mosaic_ochre"] = get_or_create_pbr_material(
        "M_Arch_MosaicOchre", base_color=(0.82, 0.68, 0.52), roughness=0.58,
        tex_slot="oldtown_tile", uv_scale=(0.55, 0.55), tint_strength=0.55, normal_strength=0.45
    )
    m["wall_qilou_cream"] = get_or_create_pbr_material(
        "M_Arch_QilouCream", base_color=(0.90, 0.84, 0.70), roughness=0.80,
        tex_slot="weathered_concrete", uv_scale=(0.3, 0.3), tint_strength=0.45, normal_strength=0.45
    )
    m["wall_qilou_mint"] = get_or_create_pbr_material(
        "M_Arch_QilouMint", base_color=(0.74, 0.83, 0.78), roughness=0.80,
        tex_slot="weathered_concrete", uv_scale=(0.3, 0.3), tint_strength=0.45, normal_strength=0.45
    )
    m["wall_modern_white"] = get_or_create_pbr_material(
        "M_Arch_ModernWhite", base_color=(0.93, 0.93, 0.91), roughness=0.42
    )
    m["wall_resort_sand"] = get_or_create_pbr_material(
        "M_Arch_ResortSand", base_color=(0.88, 0.81, 0.69), roughness=0.68,
        tex_slot="weathered_concrete", uv_scale=(0.22, 0.22), tint_strength=0.40, normal_strength=0.35
    )
    m["wall_campus_beige"] = get_or_create_pbr_material(
        "M_Arch_CampusBeige", base_color=(0.86, 0.82, 0.74), roughness=0.72
    )
    m["wall_campus_red"] = get_or_create_pbr_material(
        "M_Arch_CampusRedBrick", base_color=(0.56, 0.24, 0.18), roughness=0.78,
        tex_slot="oldtown_tile", uv_scale=(0.45, 0.45), tint_strength=0.72, normal_strength=0.5
    )
    m["stone_plinth"] = get_or_create_pbr_material(
        "M_Arch_StonePlinth", base_color=(0.42, 0.41, 0.39), roughness=0.76,
        tex_slot="coastal_rock", uv_scale=(0.4, 0.4), tint_strength=0.35, normal_strength=0.6
    )
    m["mall_panel_champagne"] = get_or_create_pbr_material(
        "M_Arch_MallChampagne", base_color=(0.76, 0.68, 0.54), roughness=0.36, metallic=0.55
    )
    m["mall_panel_slate"] = get_or_create_pbr_material(
        "M_Arch_MallSlate", base_color=(0.24, 0.28, 0.33), roughness=0.38, metallic=0.65
    )
    m["roof_corrugated_blue"] = get_or_create_pbr_material(
        "M_Arch_CorrugatedBlue", base_color=(0.14, 0.32, 0.56), roughness=0.42, metallic=0.62
    )
    return m


# =====================================================================
# REUSABLE FACADE STAMPING HELPERS (True 3D Modular Details!)
# =====================================================================

def _stamp_window_3d(bm, x, y_face, z_base, w, h, m_frame, m_glass, m_sill, facing=-1, grille=False, m_steel=0, louver=False, m_wood=0):
    """Stamp a recessed 3D window with frame, sill, mullions & optional Hainan security cage or louvers."""
    d_sign = facing  # -1 for -Y front face, +1 for +Y back face
    add_box(bm, (x, y_face + d_sign * 0.05, z_base + 0.03), (w + 0.12, 0.14, 0.06), m_sill)
    add_frame_rect(bm, (x, y_face + d_sign * 0.01, z_base + h * 0.5), w, h, 0.12, 0.055, m_frame)
    add_box(bm, (x, y_face - d_sign * 0.02, z_base + h * 0.5), (w - 0.10, 0.02, h - 0.10), m_glass)
    # Center vertical mullion + upper transom
    add_box(bm, (x, y_face + d_sign * 0.01, z_base + h * 0.5), (0.04, 0.09, h - 0.08), m_frame)
    add_box(bm, (x, y_face + d_sign * 0.01, z_base + h * 0.74), (w - 0.08, 0.08, 0.04), m_frame)
    if louver:
        for k in range(7):
            lz = z_base + 0.12 + k * ((h - 0.22) / 7.0)
            add_box(bm, (x, y_face + d_sign * 0.04, lz), (w - 0.12, 0.09, 0.02), m_wood, rot_euler=(d_sign * 0.55, 0, 0))
    if grille:
        cd = 0.36
        fy = y_face + d_sign * cd
        add_frame_rect(bm, (x, fy, z_base + h * 0.5), w + 0.04, h + 0.04, 0.025, 0.025, m_steel)
        for sx in (x - w * 0.5, x + w * 0.5):
            for sz in (z_base, z_base + h):
                add_box(bm, (sx, y_face + d_sign * cd * 0.5, sz), (0.022, cd, 0.022), m_steel)
        for i in range(1, 7):
            rx = x - w * 0.5 + i * (w / 7.0)
            add_box(bm, (rx, fy, z_base + h * 0.5), (0.014, 0.014, h), m_steel)
        # Corrugated rain hood over security cage
        add_box(bm, (x, y_face + d_sign * (cd * 0.55), z_base + h + 0.05), (w + 0.10, cd + 0.14, 0.025), m_steel, rot_euler=(d_sign * 0.18, 0, 0))


def _stamp_ac_unit_3d(bm, x, y_face, z_base, m_ac, m_dark, m_steel, facing=-1):
    """Stamp a 3D outdoor split AC condenser on triangular brackets."""
    s = facing
    add_box(bm, (x, y_face + s * 0.20, z_base + 0.30), (0.82, 0.32, 0.54), m_ac)
    add_cylinder(bm, (x - 0.12, y_face + s * 0.35, z_base + 0.30), (x - 0.12, y_face + s * 0.37, z_base + 0.30), 0.19, 10, m_dark)
    for sx in (x - 0.28, x + 0.28):
        add_box(bm, (sx, y_face + s * 0.20, z_base + 0.02), (0.035, 0.38, 0.035), m_steel)


def _stamp_balcony_3d(bm, x, y_face, z_base, w, dep, style, m_slab, m_rail, m_glass, m_breeze, m_wall, facing=-1):
    """Stamp a real 3D balcony: 'old_breeze', 'metal', 'glass', 'enclosed'."""
    s = facing
    cy = y_face + s * (dep * 0.5)
    oy = y_face + s * (dep - 0.06)
    add_box(bm, (x, cy, z_base + 0.09), (w, dep, 0.18), m_slab)
    if style == "old_breeze":
        # Concrete piers + openwork breeze blocks
        for sx in (x - w * 0.5 + 0.12, x + w * 0.5 - 0.12):
            add_box(bm, (sx, oy, z_base + 0.60), (0.24, 0.16, 0.90), m_slab)
            add_box(bm, (sx, cy, z_base + 0.60), (0.14, dep, 0.90), m_slab)
        add_box(bm, (x, oy, z_base + 1.04), (w + 0.04, 0.20, 0.08), m_slab)
        add_box(bm, (x, oy, z_base + 0.26), (w - 0.30, 0.14, 0.18), m_slab)
        for c in range(5):
            cx = x - w * 0.36 + c * (w * 0.72 / 4.0)
            add_frame_rect(bm, (cx, oy, z_base + 0.64), w * 0.16, 0.56, 0.12, 0.035, m_breeze)
    elif style == "enclosed":
        add_box(bm, (x, oy, z_base + 0.54), (w, 0.14, 0.88), m_wall)
        for sx in (x - w * 0.5 + 0.07, x + w * 0.5 - 0.07):
            add_box(bm, (sx, cy, z_base + 0.54), (0.14, dep, 0.88), m_wall)
            add_box(bm, (sx, cy, z_base + 1.85), (0.02, dep - 0.12, 1.75), m_glass)
        add_frame_rect(bm, (x, oy, z_base + 1.85), w, 1.78, 0.08, 0.05, m_rail)
        add_box(bm, (x, oy, z_base + 1.85), (w - 0.10, 0.02, 1.68), m_glass)
        add_box(bm, (x, oy, z_base + 1.85), (0.045, 0.08, 1.70), m_rail)
        add_box(bm, (x, cy, z_base + 2.78), (w, dep, 0.14), m_slab)
    elif style == "glass":
        add_box(bm, (x, oy, z_base + 0.68), (w - 0.08, 0.025, 0.96), m_glass)
        add_box(bm, (x, oy, z_base + 1.18), (w, 0.07, 0.05), m_rail)
        for sx in (x - w * 0.5 + 0.05, x + w * 0.5 - 0.05):
            add_box(bm, (sx, cy, z_base + 0.68), (0.025, dep - 0.08, 0.96), m_glass)
            add_box(bm, (sx, cy, z_base + 1.18), (0.07, dep, 0.05), m_rail)
    else:  # metal rail
        add_box(bm, (x, oy, z_base + 1.12), (w, 0.05, 0.045), m_rail)
        add_box(bm, (x, oy, z_base + 0.30), (w, 0.04, 0.04), m_rail)
        for sx in (x - w * 0.5 + 0.05, x + w * 0.5 - 0.05):
            add_box(bm, (sx, cy, z_base + 1.12), (0.05, dep, 0.045), m_rail)
        n_p = max(6, int(w / 0.22))
        for i in range(n_p):
            px = x - w * 0.5 + 0.06 + i * (w - 0.12) / (n_p - 1)
            add_box(bm, (px, oy, z_base + 0.71), (0.02, 0.02, 0.82), m_rail)


def _stamp_rooftop_furniture(bm, roof_z, w, d, m_conc, m_roof, m_steel, m_galv, m_solar, m_dark, include_solar=True, include_tank=True, include_penthouse=True):
    """Stamp authentic Hainan rooftop elements: parapet, stair penthouse, stainless water tank, solar heaters."""
    # Perimeter parapet wall
    ph = 0.85
    add_box(bm, (0, -d * 0.5 + 0.12, roof_z + ph * 0.5), (w, 0.24, ph), m_conc)
    add_box(bm, (0, d * 0.5 - 0.12, roof_z + ph * 0.5), (w, 0.24, ph), m_conc)
    add_box(bm, (-w * 0.5 + 0.12, 0, roof_z + ph * 0.5), (0.24, d - 0.48, ph), m_conc)
    add_box(bm, (w * 0.5 - 0.12, 0, roof_z + ph * 0.5), (0.24, d - 0.48, ph), m_conc)
    if include_penthouse:
        px, py = -w * 0.18, d * 0.12
        add_box(bm, (px, py, roof_z + 1.35), (3.4, 2.8, 2.7), m_conc)
        add_box(bm, (px, py, roof_z + 2.78), (3.65, 3.05, 0.16), m_roof)
        add_box(bm, (px, py - 1.42, roof_z + 1.05), (1.0, 0.08, 2.05), m_dark)
    if include_tank:
        tx, ty = w * 0.26, d * 0.18
        add_box(bm, (tx, ty, roof_z + 0.30), (1.1, 1.1, 0.60), m_galv)
        add_cylinder(bm, (tx, ty, roof_z + 0.60), (tx, ty, roof_z + 1.90), 0.56, 14, m_steel)
        add_cylinder(bm, (tx, ty, roof_z + 1.90), (tx, ty, roof_z + 2.08), 0.56, 14, m_steel, radius2=0.14)
    if include_solar:
        for sx in (-w * 0.28, w * 0.05):
            sy = -d * 0.18
            add_box(bm, (sx, sy, roof_z + 0.55), (1.75, 1.35, 0.08), m_solar, rot_euler=(0.48, 0, 0))
            add_cylinder(bm, (sx - 0.90, sy + 0.60, roof_z + 1.05), (sx + 0.90, sy + 0.60, roof_z + 1.05), 0.22, 12, m_steel)


def _stamp_pitched_hip_roof(bm, roof_z, w, d, ridge_h, overhang, m_roof, m_trim):
    """Build a multi-stepped Hainan tropical overhanging pitched hip roof."""
    ow, od = w + overhang * 2.0, d + overhang * 2.0
    # Soffit fascia eaves
    add_box(bm, (0, 0, roof_z + 0.12), (ow, od, 0.24), m_trim)
    # Stepped hip roof tiers (clean, solid manifold geometry with eaves overhang)
    steps = 6
    for i in range(steps):
        t0 = i / steps
        t1 = (i + 1) / steps
        tm = 0.5 * (t0 + t1)
        sw = ow * (1.0 - tm * 0.68)
        sd = od * (1.0 - tm * 0.82)
        sz = roof_z + 0.24 + tm * ridge_h
        add_box(bm, (0, 0, sz), (sw, sd, ridge_h / steps + 0.06), m_roof)
    # Ridge cap beam
    add_box(bm, (0, 0, roof_z + 0.24 + ridge_h + 0.08), (ow * 0.34, 0.28, 0.20), m_trim)


def _stamp_shopfront_bay(bm, x, y_face, z_base, w, h, m_frame, m_glass, m_sign, m_gold, m_aw1, m_aw2, shutter=False, m_galv=0, awning=True):
    """Stamp a realistic Sanya ground-floor commercial shopfront with 3D signboard, glass door or shutter, & awning."""
    if shutter:
        add_box(bm, (x, y_face - 0.06, z_base + h - 0.22), (w - 0.16, 0.26, 0.34), m_frame)
        for k in range(10):
            add_box(bm, (x, y_face - 0.02, z_base + 0.12 + k * ((h - 0.50) / 10.0)), (w - 0.22, 0.04, 0.18), m_galv)
    else:
        add_frame_rect(bm, (x, y_face, z_base + h * 0.48), w - 0.18, h - 0.16, 0.16, 0.07, m_frame)
        add_box(bm, (x, y_face + 0.03, z_base + h * 0.48), (w - 0.30, 0.02, h - 0.28), m_glass)
        add_box(bm, (x, y_face, z_base + h * 0.48), (0.06, 0.12, h - 0.22), m_frame)
    # 3D Illuminated shop signboard fascia above bay
    add_box(bm, (x, y_face - 0.16, z_base + h + 0.46), (w - 0.12, 0.24, 0.84), m_sign)
    for g in range(4):
        gx = x - w * 0.28 + g * (w * 0.18)
        add_box(bm, (gx, y_face - 0.30, z_base + h + 0.46), (0.28, 0.05, 0.38), m_gold)
    if awning:
        for i in range(6):
            ax = x - (w - 0.20) * 0.5 + (i + 0.5) * ((w - 0.20) / 6.0)
            mi = m_aw1 if i % 2 == 0 else m_aw2
            add_box(bm, (ax, y_face - 0.62, z_base + h - 0.22), ((w - 0.22) / 6.0, 1.15, 0.04), mi, rot_euler=(-0.30, 0, 0))


# =====================================================================
# THE 12 AUTHENTIC SANYA BUILDING ARCHETYPES
# =====================================================================

def _arch_01_old_multistory(m, variant="A", lod=0):
    """01. 老旧多层住宅 — 1990s 6-storey Hainan concrete walk-up apartment."""
    bm = bmesh.new()
    w = 18.0 if variant == "A" else 15.2
    d = 10.6 if variant == "A" else 9.8
    floors = 6 if variant == "A" else 5
    fh = 2.95
    h = floors * fh
    mats = [
        m["wall_old_stucco"] if variant == "A" else m["wall_old_stucco_b"],  # 0
        m["concrete_trim"],       # 1
        m["metal_aluminum"],      # 2
        m["glass_window"],        # 3
        m["stainless_steel"],     # 4
        m["breeze_block"],        # 5
        m["ac_unit"],             # 6
        m["rubber_dark"],         # 7
        m["galvanized_steel"],    # 8
        m["solar_tube_dark"],     # 9
        m["rooftop_concrete"],    # 10
        m["pvc_white"],           # 11
        m["stone_plinth"],        # 12
    ]
    if lod == -1:
        add_box(bm, (0, 0, h * 0.5), (w, d, h), 0)
        return finalize_bmesh_object(f"Arch01_OldMulti_{variant}_Col", bm, [mats[0]])
    # Main body + damp-proof stone base plinth
    add_box(bm, (0, 0, 0.55), (w + 0.12, d + 0.12, 1.10), 12)
    add_box(bm, (0, 0, h * 0.5), (w, d, h), 0)
    # Recessed protruding central stairwell tower (classic Chinese 单元楼 spine!)
    add_box(bm, (0, -d * 0.5 - 0.35, h * 0.5 + 1.0), (2.8, 0.85, h + 2.0), 1)
    if lod == 2:
        add_box(bm, (0, 0, h + 0.35), (w + 0.2, d + 0.2, 0.7), 1)
        return finalize_bmesh_object(f"Arch01_OldMulti_{variant}_LOD2", bm, mats)

    # Entrance lobby portal at stairwell base
    add_box(bm, (0, -d * 0.5 - 1.05, 2.65), (3.4, 1.10, 0.16), 1)
    add_box(bm, (0, -d * 0.5 - 0.78, 1.25), (1.7, 0.12, 2.45), 7)

    # Floors: alternating old breeze-block balconies, enclosed balconies, & security-grille windows!
    rng = random.Random(101 if variant == "A" else 102)
    bx_positions = [-w * 0.35, -w * 0.16, w * 0.16, w * 0.35]
    for fl in range(floors):
        zb = fl * fh
        # Stairwell landing window
        if fl > 0:
            add_box(bm, (0, -d * 0.5 - 0.78, zb + 0.4), (1.35, 0.08, 1.45), 3)
            add_frame_rect(bm, (0, -d * 0.5 - 0.79, zb + 0.4), 1.35, 1.45, 0.08, 0.05, 2)
        for idx, bx in enumerate(bx_positions):
            is_outer = idx in (0, 3)
            if is_outer and fl >= 1:
                style = "enclosed" if (rng.random() < 0.35) else "old_breeze"
                _stamp_balcony_3d(bm, bx, -d * 0.5, zb, 3.1, 1.15, style, 1, 2, 3, 5, 0, facing=-1)
                if lod == 0 and rng.random() < 0.75:
                    _stamp_ac_unit_3d(bm, bx + 1.15, -d * 0.5, zb + 0.45, 6, 7, 8, facing=-1)
            else:
                if lod == 0:
                    _stamp_window_3d(bm, bx, -d * 0.5, zb + 0.95, 1.55, 1.40, 2, 3, 1, facing=-1, grille=(fl < 3 or rng.random() < 0.5), m_steel=4)
                else:
                    add_box(bm, (bx, -d * 0.5 - 0.02, zb + 1.65), (1.55, 0.08, 1.40), 3)
            # Back facade windows
            if lod == 0:
                _stamp_window_3d(bm, bx, d * 0.5, zb + 0.95, 1.45, 1.35, 2, 3, 1, facing=1, grille=(fl == 0), m_steel=4)
        # Exterior PVC drainpipes running full height
        if lod == 0 and fl == 0:
            for px in (-w * 0.47, w * 0.47):
                add_cylinder(bm, (px, -d * 0.5 - 0.10, 0.15), (px, -d * 0.5 - 0.10, h), 0.06, 8, 11)
    # Floor slab string-course moldings
    for fl in range(1, floors + 1):
        add_box(bm, (0, 0, fl * fh), (w + 0.18, d + 0.18, 0.14), 1)
    _stamp_rooftop_furniture(bm, h, w, d, 1, 10, 4, 8, 9, 7, include_solar=(lod == 0), include_tank=True, include_penthouse=True)
    return finalize_bmesh_object(f"Arch01_OldMulti_{variant}_LOD{lod}", bm, mats, uv_scale=0.35)


def _arch_02_urban_village(m, variant="A", lod=0):
    """02. 城中村自建房 — Tight-lot 5-storey Hainan self-built house with 2F cantilever & security cages."""
    bm = bmesh.new()
    w = 9.2 if variant == "A" else 8.0
    d = 10.2 if variant == "A" else 9.0
    floors = 5 if variant == "A" else 4
    fh = 3.05
    h = 3.6 + (floors - 1) * fh
    mats = [
        m["wall_mosaic_tile"] if variant == "A" else m["wall_mosaic_ochre"],  # 0
        m["concrete_trim"],       # 1
        m["metal_aluminum"],      # 2
        m["glass_window"],        # 3
        m["stainless_steel"],     # 4
        m["galvanized_steel"],    # 5
        m["ac_unit"],             # 6
        m["rubber_dark"],         # 7
        m["solar_tube_dark"],     # 8
        m["roof_corrugated_blue"],# 9
        m["signboard_teal"],      # 10
        m["signboard_gold"],      # 11
        m["awning_stripe_blue"],  # 12
        m["awning_stripe_cream"], # 13
    ]
    if lod == -1:
        add_box(bm, (0, -0.25, h * 0.5), (w + 0.4, d + 0.7, h), 0)
        return finalize_bmesh_object(f"Arch02_UrbanVillage_{variant}_Col", bm, [mats[0]])

    # Ground floor recessed base + cantilevered upper block (iconic Southern China 握手楼 overhang!)
    add_box(bm, (0, 0.25, 1.80), (w, d - 0.50, 3.60), 0)
    add_box(bm, (0, -0.15, 3.60 + (h - 3.60) * 0.5), (w + 0.25, d + 0.40, h - 3.60), 0)
    # Ground floor roller shutter + narrow side doorway
    if lod <= 1:
        _stamp_shopfront_bay(bm, -1.2, -d * 0.5 + 0.50, 0.0, 4.6, 3.0, 7, 3, 10, 11, 12, 13, shutter=True, m_galv=5, awning=(lod == 0))
        add_box(bm, (w * 0.34, -d * 0.5 + 0.48, 1.25), (1.35, 0.14, 2.50), 4)
    if lod == 2:
        add_box(bm, (0, -0.15, h + 1.1), (w * 0.8, d * 0.75, 2.2), 9)
        return finalize_bmesh_object(f"Arch02_UrbanVillage_{variant}_LOD2", bm, mats)

    # Upper floors: dense protruding stainless security cages + small balconies + AC units
    for fl in range(1, floors):
        zb = 3.60 + (fl - 1) * fh
        fy = -d * 0.5 - 0.35
        if lod == 0:
            _stamp_window_3d(bm, -w * 0.26, fy, zb + 0.90, 1.65, 1.45, 2, 3, 1, facing=-1, grille=True, m_steel=4)
            _stamp_window_3d(bm, w * 0.26, fy, zb + 0.90, 1.65, 1.45, 2, 3, 1, facing=-1, grille=(fl % 2 == 1), m_steel=4)
            _stamp_ac_unit_3d(bm, 0.0, fy, zb + 0.35, 6, 7, 5, facing=-1)
            if fl in (2, 4):
                _stamp_balcony_3d(bm, w * 0.26, fy, zb, 2.6, 0.95, "metal", 1, 4, 3, 1, 0, facing=-1)
            # Side alley windows
            for sx_s in (-1, 1):
                add_box(bm, (sx_s * (w * 0.5 + 0.14), 0.0, zb + 1.60), (0.08, 1.2, 1.2), 3)
        else:
            add_box(bm, (-w * 0.26, fy - 0.04, zb + 1.60), (1.65, 0.12, 1.45), 3)
            add_box(bm, (w * 0.26, fy - 0.04, zb + 1.60), (1.65, 0.12, 1.45), 3)
    # Iconic corrugated blue-steel rooftop rain canopy shed + stainless water tank + solar heater!
    add_box(bm, (0, -0.15, h + 0.35), (w + 0.30, d + 0.45, 0.70), 1)
    for sx in (-w * 0.44, w * 0.44):
        for sy in (-d * 0.40, d * 0.35):
            add_cylinder(bm, (sx, sy, h + 0.70), (sx, sy, h + 2.75), 0.055, 8, 5)
    add_box(bm, (0, -0.15, h + 2.85), (w + 0.85, d + 0.95, 0.12), 9, rot_euler=(0.08, 0, 0))
    _stamp_rooftop_furniture(bm, h, w, d, 1, 1, 4, 5, 8, 7, include_solar=(lod == 0), include_tank=True, include_penthouse=False)
    return finalize_bmesh_object(f"Arch02_UrbanVillage_{variant}_LOD{lod}", bm, mats, uv_scale=0.45)


def _arch_03_qilou_arcade(m, variant="A", lod=0):
    """03. 热带骑楼商业 — Authentic Hainan Nanyang Qilou 3-storey colonnade arcade with mountain gable 山花."""
    bm = bmesh.new()
    w = 13.6 if variant == "A" else 10.8
    d = 12.0
    arc_d = 3.0
    h_gf = 4.2
    h_up = 6.8 if variant == "A" else 3.6
    h = h_gf + h_up
    mats = [
        m["wall_qilou_cream"] if variant == "A" else m["wall_qilou_mint"],  # 0
        m["concrete_trim"],       # 1
        m["wood_teak"],           # 2
        m["metal_dark"],          # 3
        m["glass_shopfront"],     # 4
        m["terracotta_roof"],     # 5
        m["signboard_red"] if variant == "A" else m["signboard_teal"],  # 6
        m["signboard_gold"],      # 7
        m["awning_stripe_blue"],  # 8
        m["awning_stripe_cream"], # 9
        m["stucco_cream"],        # 10
    ]
    if lod == -1:
        add_box(bm, (0, 0, h * 0.5), (w, d, h), 0)
        return finalize_bmesh_object(f"Arch03_Qilou_{variant}_Col", bm, [mats[0]])

    # Ground floor recessed shop block (behind 3.0m shaded Qilou colonnade walkway!)
    add_box(bm, (0, arc_d * 0.5, h_gf * 0.5), (w, d - arc_d, h_gf), 0)
    # Arcade walkway tiled floor + upper overhanging floor volume
    add_box(bm, (0, -d * 0.5 + arc_d * 0.5, 0.12), (w, arc_d, 0.24), 1)
    add_box(bm, (0, 0, h_gf + h_up * 0.5), (w, d, h_up), 0)

    # Colonnade piers + semicircular Nanyang arches across the front (-Y)
    n_bays = 3 if variant == "A" else 2
    bay_w = w / n_bays
    for i in range(n_bays + 1):
        px = -w * 0.5 + i * bay_w
        pw = 0.62 if i in (0, n_bays) else 0.54
        # Base plinth + column shaft + capital
        add_box(bm, (px, -d * 0.5 + 0.34, 0.55), (pw + 0.10, 0.72, 1.10), 1)
        add_box(bm, (px, -d * 0.5 + 0.34, h_gf * 0.5), (pw, 0.62, h_gf), 0)
        add_box(bm, (px, -d * 0.5 + 0.34, h_gf - 0.18), (pw + 0.16, 0.76, 0.26), 10)
        if i < n_bays:
            cx = px + bay_w * 0.5
            # Semicircular colonnade arch under floor beam
            if lod <= 1:
                add_arch_ribbon(bm, (cx, -d * 0.5 + 0.34, h_gf - 1.15), bay_w * 0.44, 0.92, 0.52, 0.22, segments=10, mat_idx=10)
            # Inner recessed shopfront inside the arcade
            if lod == 0:
                _stamp_shopfront_bay(bm, cx, -d * 0.5 + arc_d, 0.20, bay_w - 0.45, 3.10, 3, 4, 6, 7, 8, 9, shutter=False, awning=False)
                # Hanging vertical Qilou signboard under colonnade
                add_box(bm, (cx, -d * 0.5 + 0.50, h_gf - 0.75), (1.6, 0.14, 0.55), 6)
                add_box(bm, (cx, -d * 0.5 + 0.42, h_gf - 0.75), (1.1, 0.04, 0.26), 7)

    # Upper floors: Nanyang louvered shutter windows + pilasters + stepped string courses
    n_up_fl = 2 if variant == "A" else 1
    if lod <= 1:
        for fl in range(n_up_fl):
            zb = h_gf + fl * (h_up / n_up_fl)
            add_box(bm, (0, -d * 0.5 - 0.08, zb), (w + 0.24, 0.28, 0.20), 10)
            for i in range(n_bays):
                cx = -w * 0.5 + (i + 0.5) * bay_w
                if lod == 0:
                    _stamp_window_3d(bm, cx, -d * 0.5, zb + 0.75, 1.55, 1.85, 3, 4, 10, facing=-1, louver=True, m_wood=2)
                    # Decorative arched eyebrow lintel over each Qilou window
                    add_arch_ribbon(bm, (cx, -d * 0.5 - 0.08, zb + 2.55), 0.85, 0.35, 0.20, 0.12, segments=8, mat_idx=10)
                else:
                    add_box(bm, (cx, -d * 0.5 - 0.04, zb + 1.65), (1.55, 0.10, 1.85), 2)
            # Classical pilasters between bays
            for i in range(n_bays + 1):
                px = -w * 0.5 + i * bay_w
                add_box(bm, (px, -d * 0.5 - 0.06, zb + (h_up / n_up_fl) * 0.5), (0.36, 0.16, h_up / n_up_fl), 10)

    # Iconic Hainan Qilou sculpted Nanyang parapet gable (山花) + pitched terracotta roof behind
    add_box(bm, (0, -d * 0.5 - 0.16, h + 0.14), (w + 0.45, 0.50, 0.28), 10)
    add_box(bm, (0, -d * 0.5 + 0.10, h + 0.78), (w - 0.10, 0.30, 1.05), 0)
    add_arch_ribbon(bm, (0, -d * 0.5 + 0.06, h + 1.25), 2.15, 1.35, 0.34, 0.26, segments=14, mat_idx=10)
    add_cylinder(bm, (0, -d * 0.5 + 0.05, h + 1.65), (0, -d * 0.5 - 0.12, h + 1.65), 0.42, 12, 5)
    # Corner ornamental urn finials
    for sx in (-w * 0.48, w * 0.48):
        add_box(bm, (sx, -d * 0.5 + 0.10, h + 1.10), (0.50, 0.45, 1.35), 10)
        add_cylinder(bm, (sx, -d * 0.5 + 0.10, h + 1.78), (sx, -d * 0.5 + 0.10, h + 2.15), 0.18, 10, 10, radius2=0.06)
    _stamp_pitched_hip_roof(bm, h - 0.10, w - 0.4, d - 1.2, 2.2, 0.15, 5, 10)
    return finalize_bmesh_object(f"Arch03_Qilou_{variant}_LOD{lod}", bm, mats, uv_scale=0.4)


def _arch_04_oldtown_shop(m, variant="A", lod=0):
    """04. 老城区临街商铺 — Jiefang Road 4-storey streetfront retail podium + residential apartments above."""
    bm = bmesh.new()
    w = 16.0 if variant == "A" else 12.6
    d = 11.2
    h_gf = 4.4
    up_floors = 3 if variant == "A" else 4
    fh = 3.0
    h = h_gf + up_floors * fh
    mats = [
        m["wall_mosaic_ochre"] if variant == "A" else m["wall_mosaic_tile"],  # 0
        m["concrete_trim"],       # 1
        m["metal_dark"],          # 2
        m["glass_shopfront"],     # 3
        m["glass_window"],        # 4
        m["signboard_red"],       # 5
        m["signboard_teal"],      # 6
        m["signboard_gold"],      # 7
        m["awning_stripe_blue"],  # 8
        m["awning_stripe_cream"], # 9
        m["ac_unit"],             # 10
        m["rubber_dark"],         # 11
        m["galvanized_steel"],    # 12
        m["stainless_steel"],     # 13
        m["solar_tube_dark"],     # 14
    ]
    if lod == -1:
        add_box(bm, (0, 0, h * 0.5), (w, d, h), 0)
        return finalize_bmesh_object(f"Arch04_OldTownShop_{variant}_Col", bm, [mats[0]])

    add_box(bm, (0, 0, h * 0.5), (w, d, h), 0)
    # Continuous ground-floor retail strip with 3 distinct tenant bays (different signboard colors + awnings!)
    n_shops = 4 if variant == "A" else 3
    sw = w / n_shops
    if lod <= 1:
        for i in range(n_shops):
            sx = -w * 0.5 + (i + 0.5) * sw
            sign_m = 5 if i % 2 == 0 else 6
            _stamp_shopfront_bay(bm, sx, -d * 0.5, 0.0, sw - 0.16, 3.35, 2, 3, sign_m, 7, 8, 9, shutter=(i == n_shops - 1), m_galv=12, awning=(lod == 0 and i % 2 == 0))
    if lod == 2:
        add_box(bm, (0, -d * 0.5 - 0.15, h_gf - 0.4), (w, 0.3, 0.9), 5)
        return finalize_bmesh_object(f"Arch04_OldTownShop_{variant}_LOD2", bm, mats)

    # Upper residential floors with metal-rail balconies & AC units
    for fl in range(up_floors):
        zb = h_gf + fl * fh
        add_box(bm, (0, -d * 0.5 - 0.05, zb), (w + 0.16, 0.18, 0.14), 1)
        for i in range(n_shops):
            sx = -w * 0.5 + (i + 0.5) * sw
            if i in (0, n_shops - 1):
                _stamp_balcony_3d(bm, sx, -d * 0.5, zb, sw - 0.55, 1.15, "metal", 1, 2, 4, 1, 0, facing=-1)
            elif lod == 0:
                _stamp_window_3d(bm, sx, -d * 0.5, zb + 0.85, 1.85, 1.45, 2, 4, 1, facing=-1, grille=(fl == 0), m_steel=13)
            if lod == 0 and i % 2 == 1:
                _stamp_ac_unit_3d(bm, sx + sw * 0.35, -d * 0.5, zb + 0.4, 10, 11, 12, facing=-1)
    _stamp_rooftop_furniture(bm, h, w, d, 1, 1, 13, 12, 14, 11, include_solar=(lod == 0), include_tank=True, include_penthouse=True)
    return finalize_bmesh_object(f"Arch04_OldTownShop_{variant}_LOD{lod}", bm, mats, uv_scale=0.4)


def _arch_05_modern_seaview(m, variant="A", lod=0):
    """05. 现代海景公寓 — 14-storey Sanya Bay sleek white coastal condo with continuous glass balconies."""
    bm = bmesh.new()
    w = 24.0 if variant == "A" else 20.0
    d = 13.5 if variant == "A" else 12.2
    floors = 14 if variant == "A" else 11
    fh = 3.15
    h_lob = 4.8
    h = h_lob + (floors - 1) * fh
    mats = [
        m["wall_modern_white"],   # 0
        m["phoenix_shell"],       # 1
        m["glass_curtain"],       # 2
        m["glass_railing"],       # 3
        m["metal_dark"],          # 4
        m["wood_teak"],           # 5
        m["stone_plinth"],        # 6
        m["rooftop_concrete"],    # 7
    ]
    if lod == -1:
        add_box(bm, (0, 0, h * 0.5), (w + 1.6, d + 2.4, h), 0)
        return finalize_bmesh_object(f"Arch05_ModernSeaview_{variant}_Col", bm, [mats[0]])

    # Double-height resort stone & glass lobby podium
    add_box(bm, (0, 0, h_lob * 0.5), (w - 0.8, d - 0.6, h_lob), 6)
    add_box(bm, (0, -d * 0.5 - 0.8, h_lob - 0.25), (10.5, 2.4, 0.36), 1)  # Porte-cochere canopy
    add_box(bm, (0, -d * 0.5 + 0.28, h_lob * 0.45), (8.6, 0.14, h_lob - 0.6), 2)
    # Main tower structural core
    add_box(bm, (0, 0, h_lob + (h - h_lob) * 0.5), (w, d, h - h_lob), 0)

    if lod == 2:
        add_box(bm, (0, 0, h + 1.2), (w + 0.8, d + 0.8, 2.4), 1)
        return finalize_bmesh_object(f"Arch05_ModernSeaview_{variant}_LOD2", bm, mats)

    # Sweeping horizontal white eyebrow balcony ribbons + recessed ocean glazing
    for fl in range(1, floors):
        zb = h_lob + (fl - 1) * fh
        # Undulating offset alternating per floor for organic coastal rhythm!
        wave = 0.35 * math.sin(fl * 0.7) if variant == "A" else (0.30 if fl % 2 == 0 else 0.0)
        # Continuous cantilevered front & wraparound bullnose slab
        add_box(bm, (0, -d * 0.5 - 0.78 - wave * 0.5, zb + 0.12), (w + 1.4 + wave, 1.75 + wave, 0.24), 1, bevel_width=0.02)
        if lod == 0:
            # Laminated ocean glass railing + warm teak top rail
            add_box(bm, (0, -d * 0.5 - 1.56 - wave, zb + 0.72), (w + 1.2 + wave, 0.03, 0.98), 3)
            add_box(bm, (0, -d * 0.5 - 1.56 - wave, zb + 1.22), (w + 1.28 + wave, 0.08, 0.05), 5)
            # Floor-to-ceiling ocean glass bays across facade
            for b in range(5):
                bx = -w * 0.40 + b * (w * 0.20)
                add_box(bm, (bx, -d * 0.5 - 0.02, zb + fh * 0.52), (w * 0.16, 0.06, fh - 0.36), 2)
                add_box(bm, (bx, -d * 0.5 - 0.04, zb + fh * 0.52), (0.06, 0.10, fh - 0.34), 4)
            # Rear horizontal corridor windows
            add_box(bm, (0, d * 0.5 + 0.02, zb + fh * 0.55), (w * 0.78, 0.06, 1.45), 2)
        else:
            add_box(bm, (0, -d * 0.5 - 1.52, zb + 0.70), (w + 1.2, 0.04, 0.95), 3)
            add_box(bm, (0, -d * 0.5 - 0.02, zb + fh * 0.52), (w * 0.88, 0.06, fh - 0.50), 2)

    # Vertical architectural white fin blades framing the tower sides
    for sx in (-w * 0.5 - 0.35, w * 0.5 + 0.35):
        add_box(bm, (sx, -0.3, h_lob + (h - h_lob) * 0.5 + 1.2), (0.45, d + 1.4, h - h_lob + 2.4), 1)
    # Sculpted overhanging rooftop sky-crown canopy
    add_box(bm, (0, -0.3, h + 2.2), (w + 2.2, d + 2.4, 0.42), 1)
    add_box(bm, (0, 0.4, h + 1.1), (w * 0.55, d * 0.52, 2.2), 7)
    return finalize_bmesh_object(f"Arch05_ModernSeaview_{variant}_LOD{lod}", bm, mats, uv_scale=0.3)


def _arch_06_tropical_resort(m, variant="A", lod=0):
    """06. 热带度假酒店 — 7-storey stepped Sanya luxury resort hotel with pitched terracotta hip roofs."""
    bm = bmesh.new()
    w = 32.0 if variant == "A" else 26.0
    d = 15.0
    floors = 7 if variant == "A" else 5
    fh = 3.4
    h_lob = 5.4
    h = h_lob + (floors - 1) * fh
    mats = [
        m["wall_resort_sand"],    # 0
        m["terracotta_roof"],     # 1
        m["wood_teak"],           # 2
        m["glass_curtain"],       # 3
        m["glass_railing"],       # 4
        m["stone_plinth"],        # 5
        m["concrete_trim"],       # 6
        m["tropical_grass"],      # 7
    ]
    if lod == -1:
        add_box(bm, (0, 0, (h + 3.5) * 0.5), (w + 2.0, d + 3.0, h + 3.5), 0)
        return finalize_bmesh_object(f"Arch06_TropicalResort_{variant}_Col", bm, [mats[0]])

    # Stone podium + open-air tropical lobby colonnade + dramatic porte-cochere
    add_box(bm, (0, 0.6, h_lob * 0.5), (w, d - 1.2, h_lob), 5)
    add_box(bm, (0, -d * 0.5 - 2.6, h_lob - 0.4), (11.0, 5.2, 0.42), 2)
    _stamp_pitched_hip_roof(bm, h_lob - 0.15, 11.4, 5.4, 2.2, 0.8, 1, 2)
    for px in (-4.8, -1.6, 1.6, 4.8):
        add_cylinder(bm, (px, -d * 0.5 - 4.6, 0.0), (px, -d * 0.5 - 4.6, h_lob - 0.4), 0.34, 12, 5)

    # Stepped resort wings (central recessed body cleanly joined to projecting left/right sea-view wings — ZERO coplanar overlap!)
    add_box(bm, (0, 0.2, h_lob + (h - h_lob) * 0.5), (w * 0.44, d - 0.4, h - h_lob), 0)
    for sx in (-w * 0.36, w * 0.36):
        add_box(bm, (sx, -0.9, h_lob + (h - h_lob) * 0.46), (w * 0.28, d + 1.8, (h - h_lob) * 0.92), 0)

    if lod <= 1:
        n_bays = 7 if variant == "A" else 6
        bw = (w - 1.6) / n_bays
        for fl in range(1, floors):
            zb = h_lob + (fl - 1) * fh
            for b in range(n_bays):
                bx = -w * 0.5 + 0.8 + (b + 0.5) * bw
                fy = -d * 0.5 - (1.8 if (b == 0 or b == n_bays - 1) else 0.0)
                _stamp_balcony_3d(bm, bx, fy, zb, bw - 0.35, 1.65, "glass", 6, 2, 4, 6, 0, facing=-1)
                if lod == 0:
                    add_box(bm, (bx, fy - 0.02, zb + fh * 0.52), (bw - 0.75, 0.06, fh - 0.45), 3)
                    # Tropical teak divider screen + balcony planter box
                    add_box(bm, (bx + bw * 0.46, fy - 0.80, zb + fh * 0.50), (0.14, 1.55, fh - 0.20), 2)
                    if fl % 2 == 1:
                        add_box(bm, (bx, fy - 1.48, zb + 0.32), (bw * 0.55, 0.36, 0.32), 7)

    # Grand Southeast-Asian / Hainan overhanging terracotta hip roofs (main + 2 wing pavilions!)
    _stamp_pitched_hip_roof(bm, h, w + 0.6, d + 0.6, 3.8, 1.8, 1, 2)
    for sx in (-w * 0.36, w * 0.36):
        _stamp_pitched_hip_roof(bm, h_lob + (h - h_lob) * 0.92, w * 0.28 + 0.4, d + 2.0, 2.6, 1.3, 1, 2)
    return finalize_bmesh_object(f"Arch06_TropicalResort_{variant}_LOD{lod}", bm, mats, uv_scale=0.35)


def _arch_07_highrise_res(m, variant="A", lod=0):
    """07. 高层住宅 — 18-storey contemporary Sanya H-plan high-rise residential tower."""
    bm = bmesh.new()
    w = 26.0 if variant == "A" else 22.0
    d = 15.5
    floors = 18 if variant == "A" else 15
    fh = 3.05
    h_pod = 4.6
    h = h_pod + (floors - 1) * fh
    mats = [
        m["wall_campus_beige"] if variant == "A" else m["wall_modern_white"],  # 0
        m["stone_plinth"],        # 1
        m["concrete_trim"],       # 2
        m["metal_dark"],          # 3
        m["glass_window"],        # 4
        m["glass_railing"],       # 5
        m["metal_aluminum"],      # 6
        m["rooftop_concrete"],    # 7
    ]
    if lod == -1:
        add_box(bm, (0, 0, h * 0.5), (w, d + 1.5, h), 0)
        return finalize_bmesh_object(f"Arch07_HighriseRes_{variant}_Col", bm, [mats[0]])

    # 2-storey stone residential base + lobby entrance
    add_box(bm, (0, 0, h_pod * 0.5), (w + 0.4, d + 0.4, h_pod), 1)
    # H-plan massing: central recessed lift core + twin projecting residential wings!
    add_box(bm, (0, 0.8, h_pod + (h - h_pod) * 0.5), (w * 0.36, d - 1.6, h - h_pod), 2)
    for sx in (-w * 0.31, w * 0.31):
        add_box(bm, (sx, 0.0, h_pod + (h - h_pod) * 0.5), (w * 0.38, d, h - h_pod), 0)

    if lod == 2:
        add_box(bm, (0, 0, h + 1.8), (w + 0.6, d + 0.6, 3.6), 2)
        return finalize_bmesh_object(f"Arch07_HighriseRes_{variant}_LOD2", bm, mats)

    # Vertical architectural fins + balconies + recessed AC louver shafts
    for fl in range(1, floors):
        zb = h_pod + (fl - 1) * fh
        for sx in (-w * 0.31, w * 0.31):
            _stamp_balcony_3d(bm, sx, -d * 0.5, zb, w * 0.28, 1.35, "glass" if fl % 3 != 0 else "enclosed", 2, 3, 5, 2, 0, facing=-1)
            if lod == 0:
                add_box(bm, (sx, -d * 0.5 - 0.02, zb + fh * 0.52), (w * 0.24, 0.06, fh - 0.50), 4)
                add_box(bm, (sx, d * 0.5 + 0.02, zb + fh * 0.52), (w * 0.24, 0.06, 1.55), 4)
        # Central core recessed louver bay
        if lod == 0:
            add_box(bm, (0, -d * 0.5 + 1.6, zb + fh * 0.52), (3.2, 0.08, 1.85), 4)
        # Horizontal accent cornice every 5 floors
        if fl % 5 == 0:
            add_box(bm, (0, 0, zb), (w + 0.55, d + 0.55, 0.28), 2)

    # Distinct stepped crown frame + rooftop elevator machine penthouse
    add_box(bm, (0, 0, h + 1.5), (w + 0.6, d + 0.6, 0.45), 2)
    for sx in (-w * 0.5, -w * 0.12, w * 0.12, w * 0.5):
        add_box(bm, (sx, -d * 0.5, h + 0.8), (0.65, 0.65, 1.6), 2)
        add_box(bm, (sx, d * 0.5, h + 0.8), (0.65, 0.65, 1.6), 2)
    add_box(bm, (0, 0.6, h + 1.9), (7.5, 6.2, 3.8), 7)
    return finalize_bmesh_object(f"Arch07_HighriseRes_{variant}_LOD{lod}", bm, mats, uv_scale=0.3)


def _arch_08_commercial_mall(m, variant="A", lod=0):
    """08. 商业综合体 — 4-storey Sanya urban shopping mall with glazed corner atrium & brise-soleil."""
    bm = bmesh.new()
    w = 34.0 if variant == "A" else 28.0
    d = 22.0 if variant == "A" else 18.5
    h = 20.5 if variant == "A" else 16.5
    mats = [
        m["mall_panel_champagne"] if variant == "A" else m["mall_panel_slate"],  # 0
        m["wall_modern_white"],   # 1
        m["glass_curtain"],       # 2
        m["glass_shopfront"],     # 3
        m["metal_dark"],          # 4
        m["signboard_red"],       # 5
        m["signboard_teal"],      # 6
        m["signboard_gold"],      # 7
        m["galvanized_steel"],    # 8
        m["rooftop_concrete"],    # 9
    ]
    if lod == -1:
        add_box(bm, (0, 0, h * 0.5), (w, d, h), 0)
        return finalize_bmesh_object(f"Arch08_CommercialMall_{variant}_Col", bm, [mats[0]])

    # Main stepped commercial podium mass
    add_box(bm, (0, 0, h * 0.5), (w, d, h), 0)
    # Recessed sculptural glass atrium entrance notch on front center
    add_box(bm, (0, -d * 0.5 - 0.10, h * 0.44), (11.5, 0.30, h * 0.82), 2)
    # Grand cantilevered steel-and-glass entrance canopy
    add_box(bm, (0, -d * 0.5 - 2.2, 5.2), (13.5, 4.4, 0.36), 4)
    add_box(bm, (0, -d * 0.5 - 2.2, 5.42), (13.2, 4.1, 0.08), 2)

    if lod <= 1:
        # Horizontal architectural louver fins (brise-soleil) wrapping upper facade wings
        n_fins = 10 if lod == 0 else 5
        for i in range(n_fins):
            fz = 6.2 + i * ((h - 7.5) / n_fins)
            for sx in (-w * 0.33, w * 0.33):
                add_box(bm, (sx, -d * 0.5 - 0.28, fz), (w * 0.31, 0.56, 0.16), 1)
        # Atrium mullion grid
        if lod == 0:
            for x in (-4.2, -1.4, 1.4, 4.2):
                add_box(bm, (x, -d * 0.5 - 0.22, h * 0.44), (0.14, 0.26, h * 0.82), 4)
            for z in (5.4, 10.2, 15.0):
                if z < h - 1.5:
                    add_box(bm, (0, -d * 0.5 - 0.22, z), (11.6, 0.26, 0.16), 4)
            # Ground floor glazed retail storefronts flanking entrance
            for sx in (-w * 0.33, w * 0.33):
                add_box(bm, (sx, -d * 0.5 - 0.04, 2.4), (w * 0.28, 0.10, 4.4), 3)
        # Large glowing 3D mall signage boards + rooftop cinema/logo crown
        add_box(bm, (-w * 0.33, -d * 0.5 - 0.40, h - 2.4), (7.2, 0.45, 2.2), 5)
        add_box(bm, (w * 0.33, -d * 0.5 - 0.40, h - 2.4), (7.2, 0.45, 2.2), 6)
        add_box(bm, (0, -d * 0.5 - 0.32, h + 1.0), (9.5, 0.45, 1.8), 7)
        # Rooftop commercial HVAC chiller louver enclosure
        add_box(bm, (0, 2.0, h + 1.4), (12.0, 6.5, 2.8), 8)
    add_box(bm, (0, 0, h + 0.12), (w + 0.4, d + 0.4, 0.24), 9)
    return finalize_bmesh_object(f"Arch08_CommercialMall_{variant}_LOD{lod}", bm, mats, uv_scale=0.3)


def _arch_09_glass_office(m, variant="A", lod=0):
    """09. 玻璃幕墙办公楼 — 12-storey Sanya CBD aluminum-mullion glass curtain-wall tower."""
    bm = bmesh.new()
    w = 24.0 if variant == "A" else 19.5
    d = 16.5 if variant == "A" else 15.0
    floors = 12 if variant == "A" else 9
    fh = 3.85
    h_lob = 6.2
    h = h_lob + (floors - 1) * fh
    mats = [
        m["glass_curtain"],       # 0
        m["metal_dark"],          # 1
        m["metal_aluminum"],      # 2
        m["stone_plinth"],        # 3
        m["mall_panel_slate"],    # 4
        m["rooftop_concrete"],    # 5
    ]
    if lod == -1:
        add_box(bm, (0, 0, h * 0.5), (w, d, h), 0)
        return finalize_bmesh_object(f"Arch09_GlassOffice_{variant}_Col", bm, [mats[0]])

    # Double-height stone-framed corporate lobby + recessed glazing + steel canopy
    add_box(bm, (0, 0, h_lob * 0.5), (w - 0.6, d - 0.6, h_lob), 0)
    for sx in (-w * 0.48, -w * 0.18, w * 0.18, w * 0.48):
        add_box(bm, (sx, -d * 0.5 + 0.25, h_lob * 0.5), (1.1, 0.9, h_lob), 3)
        add_box(bm, (sx, d * 0.5 - 0.25, h_lob * 0.5), (1.1, 0.9, h_lob), 3)
    add_box(bm, (0, -d * 0.5 - 1.6, h_lob - 0.5), (9.0, 3.2, 0.28), 2)

    # Main glazed curtain wall volume + upper setback sky terrace
    h_main = h_lob + (floors - 3) * fh
    add_box(bm, (0, 0, h_lob + (h_main - h_lob) * 0.5), (w, d, h_main - h_lob), 0)
    # Upper 2-floor setback executive suite
    add_box(bm, (0, 0.8, h_main + (h - h_main) * 0.5), (w - 3.6, d - 2.4, h - h_main), 0)

    if lod <= 1:
        # Horizontal spandrel shadow bands at every floor slab
        for fl in range(1, floors + 1):
            zb = h_lob + (fl - 1) * fh
            tw = w if fl <= floors - 2 else w - 3.6
            td = d if fl <= floors - 2 else d - 2.4
            ty = 0.0 if fl <= floors - 2 else 0.8
            add_box(bm, (0, ty, zb), (tw + 0.18, td + 0.18, 0.72), 4)
        # Vertical aluminum curtain-wall fins (true 3D shadow depth in clay!)
        if lod == 0:
            n_mull = 13 if variant == "A" else 11
            for i in range(n_mull):
                mx = -w * 0.5 + i * (w / (n_mull - 1))
                add_box(bm, (mx, -d * 0.5 - 0.12, h_lob + (h_main - h_lob) * 0.5), (0.14, 0.28, h_main - h_lob), 2)
                add_box(bm, (mx, d * 0.5 + 0.12, h_lob + (h_main - h_lob) * 0.5), (0.14, 0.28, h_main - h_lob), 2)
            for j in range(7):
                my = -d * 0.5 + j * (d / 6.0)
                add_box(bm, (-w * 0.5 - 0.12, my, h_lob + (h_main - h_lob) * 0.5), (0.28, 0.14, h_main - h_lob), 2)
                add_box(bm, (w * 0.5 + 0.12, my, h_lob + (h_main - h_lob) * 0.5), (0.28, 0.14, h_main - h_lob), 2)

    # Rooftop mechanical louvered crown screen
    add_box(bm, (0, 0.8, h + 1.6), (w - 5.2, d - 4.0, 3.2), 1)
    add_box(bm, (0, 0.8, h + 3.25), (w - 4.8, d - 3.6, 0.18), 5)
    return finalize_bmesh_object(f"Arch09_GlassOffice_{variant}_LOD{lod}", bm, mats, uv_scale=0.3)


def _arch_10_public_campus(m, variant="A", lod=0):
    """10. 公共建筑及校园 — 4-storey Sanya school/civic building with open-air tropical exterior corridors."""
    bm = bmesh.new()
    w = 30.0 if variant == "A" else 24.0
    d = 12.5
    floors = 4 if variant == "A" else 3
    fh = 3.6
    h = floors * fh
    mats = [
        m["wall_campus_beige"],   # 0
        m["wall_campus_red"] if variant == "A" else m["concrete_trim"],  # 1
        m["concrete_trim"],       # 2
        m["metal_dark"],          # 3
        m["glass_window"],        # 4
        m["terracotta_roof"],     # 5
        m["stone_plinth"],        # 6
        m["signboard_gold"],      # 7
    ]
    if lod == -1:
        add_box(bm, (0, 0, h * 0.5), (w, d, h), 0)
        return finalize_bmesh_object(f"Arch10_PublicCampus_{variant}_Col", bm, [mats[0]])

    # Classroom/office main block set back 2.2m behind open-air shaded tropical corridor (走廊)!
    add_box(bm, (0, 1.1, h * 0.5), (w, d - 2.2, h), 0)
    # Stone podium + ceremonial steps at center
    add_box(bm, (0, 0, 0.30), (w + 0.6, d + 0.6, 0.60), 6)
    add_box(bm, (0, -d * 0.5 - 0.8, 0.18), (7.4, 1.6, 0.36), 6)
    # Central ceremonial portico & roof pediment
    add_box(bm, (0, -d * 0.5 + 0.6, h * 0.5 + 0.6), (6.6, 1.8, h + 1.2), 1)
    add_box(bm, (0, -d * 0.5 - 0.35, h - 0.6), (4.6, 0.14, 0.72), 7)  # Civic name plaque bar

    # Open-air exterior corridor decks, railings & rhythmic vertical sunshade columns across front!
    n_cols = 9 if variant == "A" else 7
    for fl in range(floors):
        zb = fl * fh
        add_box(bm, (0, -d * 0.5 + 1.1, zb + 0.12), (w, 2.2, 0.24), 2)
        if fl > 0 and lod <= 1:
            # Corridor safety parapet wall (1.1m tall)
            for side in (-1, 1):
                cw = w * 0.5 - 3.6
                cx = side * (3.6 + cw * 0.5)
                add_box(bm, (cx, -d * 0.5 + 0.10, zb + 0.65), (cw, 0.18, 0.95), 0)
                add_box(bm, (cx, -d * 0.5 + 0.10, zb + 1.16), (cw, 0.22, 0.08), 2)
        if lod == 0:
            # Classroom windows recessed along corridor wall
            for i in range(n_cols - 1):
                wx = -w * 0.5 + (i + 0.5) * (w / (n_cols - 1))
                if abs(wx) < 3.4:
                    continue
                add_frame_rect(bm, (wx, -d * 0.5 + 2.18, zb + 1.95), 2.3, 1.65, 0.12, 0.06, 3)
                add_box(bm, (wx, -d * 0.5 + 2.22, zb + 1.95), (2.18, 0.02, 1.54), 4)
    # Full-height exterior corridor columns & vertical tropical sun-breaker fins
    for i in range(n_cols):
        cx = -w * 0.5 + 0.35 + i * ((w - 0.70) / (n_cols - 1))
        add_box(bm, (cx, -d * 0.5 + 0.24, h * 0.5), (0.48, 0.56, h), 1)
    # Overhanging tropical cornice + pitched hip roof
    _stamp_pitched_hip_roof(bm, h, w + 0.4, d + 0.4, 2.6, 1.1, 5, 2)
    return finalize_bmesh_object(f"Arch10_PublicCampus_{variant}_LOD{lod}", bm, mats, uv_scale=0.35)


def _arch_11_tropical_villa(m, variant="A", lod=0):
    """11. 热带低层别墅 — 2.5-storey Hainan coastal garden villa with timber veranda & hip roof."""
    bm = bmesh.new()
    w = 13.0 if variant == "A" else 10.6
    d = 10.5 if variant == "A" else 9.4
    mats = [
        m["wall_resort_sand"] if variant == "A" else m["wall_modern_white"],  # 0
        m["terracotta_roof"],     # 1
        m["wood_teak"],           # 2
        m["stone_plinth"],        # 3
        m["glass_curtain"],       # 4
        m["glass_railing"],       # 5
        m["concrete_trim"],       # 6
        m["tropical_grass"],      # 7
    ]
    h_tot = 9.8
    if lod == -1:
        add_box(bm, (0, 0, h_tot * 0.5), (w + 1.5, d + 2.5, h_tot), 0)
        return finalize_bmesh_object(f"Arch11_TropicalVilla_{variant}_Col", bm, [mats[0]])

    # Raised stone garden plinth & terrace steps
    add_box(bm, (0, -0.4, 0.35), (w + 1.4, d + 2.4, 0.70), 3)
    # Ground floor main mass + side sun-room wing
    add_box(bm, (0, 0.6, 0.70 + 1.85), (w, d - 1.2, 3.70), 0)
    # Covered tropical veranda along front (-Y) supported by warm teak columns
    add_box(bm, (0, -d * 0.5 - 0.5, 4.35), (w + 0.8, 2.8, 0.22), 2)
    for px in (-w * 0.46, -w * 0.16, w * 0.16, w * 0.46):
        add_box(bm, (px, -d * 0.5 - 1.65, 2.52), (0.28, 0.28, 3.65), 2)
    # 2nd floor asymmetric stepped volume (smaller on left for open sky terrace!)
    w2 = w * 0.72
    x2 = w * 0.14 if variant == "A" else -w * 0.14
    add_box(bm, (x2, 0.5, 4.40 + 1.65), (w2, d - 1.4, 3.30), 0)

    if lod <= 1:
        # 2nd floor sea-view balcony over veranda
        _stamp_balcony_3d(bm, x2, -d * 0.5 + 1.2, 4.35, w2 - 0.4, 1.95, "glass", 6, 2, 5, 6, 0, facing=-1)
        # Open sky-terrace pergola over the ground floor wing
        px_perg = -w * 0.34 if variant == "A" else w * 0.34
        add_box(bm, (px_perg, 0.2, 4.45), (w * 0.26, d - 2.0, 0.14), 6)
        if lod == 0:
            for j in range(6):
                add_box(bm, (px_perg, -3.2 + j * 1.2, 7.1), (w * 0.28, 0.14, 0.18), 2)
            # Ground floor & 2F panoramic glass sliding doors + wooden louver shutters
            add_box(bm, (0, -d * 0.5 + 1.18, 2.20), (w * 0.65, 0.08, 2.85), 4)
            add_box(bm, (x2, -d * 0.5 + 1.18, 5.95), (w2 * 0.62, 0.08, 2.55), 4)
            # Garden planter borders
            for sx in (-w * 0.42, w * 0.42):
                add_box(bm, (sx, -d * 0.5 - 1.35, 0.90), (2.2, 0.75, 0.45), 7)

    # Multi-tiered overhanging terracotta pitched hip roof
    _stamp_pitched_hip_roof(bm, 7.65, w2 + 0.4, d - 1.0, 2.35, 1.25, 1, 2)
    _stamp_pitched_hip_roof(bm, 4.35, w * 0.32, d - 1.2, 1.15, 0.85, 1, 2) if variant == "B" else None
    return finalize_bmesh_object(f"Arch11_TropicalVilla_{variant}_LOD{lod}", bm, mats, uv_scale=0.4)


def _arch_12_coastal_pavilion(m, variant="A", lod=0):
    """12. 滨海特色建筑 — Sanya Coconut Corridor sculpted wave-canopy waterfront pavilion & visitor center."""
    bm = bmesh.new()
    w = 20.0 if variant == "A" else 14.5
    d = 11.5 if variant == "A" else 9.5
    mats = [
        m["phoenix_shell"],       # 0 (sculpted white marine concrete)
        m["boardwalk_wood"],      # 1
        m["glass_curtain"],       # 2
        m["wood_teak"],           # 3
        m["metal_dark"],          # 4
        m["stone_plinth"],        # 5
    ]
    h_tot = 7.4
    if lod == -1:
        add_box(bm, (0, 0, h_tot * 0.5), (w + 3.0, d + 3.0, h_tot), 0)
        return finalize_bmesh_object(f"Arch12_CoastalPavilion_{variant}_Col", bm, [mats[0]])

    # Raised coastal boardwalk timber platform + stone steps
    add_box(bm, (0, 0, 0.38), (w + 3.2, d + 3.2, 0.76), 5)
    add_box(bm, (0, 0, 0.80), (w + 2.8, d + 2.8, 0.10), 1)

    # Recessed panoramic ocean-glass enclosure inside the shaded canopy
    add_box(bm, (0, 0.6, 0.85 + 2.05), (w * 0.68, d * 0.64, 4.10), 2)
    if lod == 0:
        for i in range(7):
            mx = -w * 0.34 + i * (w * 0.68 / 6.0)
            add_box(bm, (mx, 0.6 - d * 0.32 - 0.04, 2.90), (0.09, 0.14, 4.10), 4)
        # Warm timber sun-shading slats along back wing
        for i in range(16):
            sx = -w * 0.34 + i * (w * 0.68 / 15.0)
            add_box(bm, (sx, 0.6 + d * 0.32 + 0.18, 2.90), (0.08, 0.24, 4.10), 3)

    # Sculpted undulating wave-shell white concrete roof canopy (multi-segment organic spline arch!)
    n_seg = 18 if lod == 0 else (10 if lod == 1 else 6)
    cw = w + 4.4
    cd = d + 4.2
    seg_w = cw / n_seg
    for i in range(n_seg):
        t = i / (n_seg - 1) if n_seg > 1 else 0.5
        sx = -cw * 0.5 + (i + 0.5) * seg_w
        # Graceful ocean-wave double crest curve
        z_wave = 5.45 + 1.15 * math.sin(t * math.pi * (1.8 if variant == "A" else 1.0)) + 0.35 * math.cos(t * math.pi * 2.0)
        slope = 0.22 * math.cos(t * math.pi * (1.8 if variant == "A" else 1.0))
        add_box(bm, (sx, -0.2, z_wave), (seg_w + 0.15, cd, 0.34), 0, rot_euler=(0.06, -slope, 0.0))
        if lod == 0:
            # Exposed warm teak soffit ribs underneath the wave canopy
            add_box(bm, (sx, -0.2, z_wave - 0.22), (0.12, cd - 0.8, 0.14), 3, rot_euler=(0.06, -slope, 0.0))

    # Dramatic angled sculptural V-columns supporting the wave roof
    n_v = 4 if variant == "A" else 3
    for i in range(n_v):
        vx = -w * 0.44 + i * (w * 0.88 / (n_v - 1))
        for sy in (-d * 0.5 - 0.6, d * 0.5 + 0.6):
            add_cylinder(bm, (vx, sy, 0.82), (vx - 0.75, sy, 5.45), 0.18, 10, 0)
            add_cylinder(bm, (vx, sy, 0.82), (vx + 0.75, sy, 5.45), 0.18, 10, 0)
    return finalize_bmesh_object(f"Arch12_CoastalPavilion_{variant}_LOD{lod}", bm, mats, uv_scale=0.4)


# =====================================================================
# MASTER CATALOG (12 SANYA BUILDING ARCHETYPES)
# =====================================================================

ARCHETYPE_CATALOG = [
    ("arch_01_old_multistory",   "老旧多层住宅",     "Residential",  _arch_01_old_multistory),
    ("arch_02_urban_village",    "城中村自建房",     "Residential",  _arch_02_urban_village),
    ("arch_03_qilou_arcade",     "热带骑楼商业",     "Heritage",     _arch_03_qilou_arcade),
    ("arch_04_oldtown_shop",     "老城区临街商铺",   "Commercial",   _arch_04_oldtown_shop),
    ("arch_05_modern_seaview",   "现代海景公寓",     "Residential",  _arch_05_modern_seaview),
    ("arch_06_tropical_resort",  "热带度假酒店",     "Hospitality",  _arch_06_tropical_resort),
    ("arch_07_highrise_res",     "高层住宅",         "Residential",  _arch_07_highrise_res),
    ("arch_08_commercial_mall",  "商业综合体",       "Commercial",   _arch_08_commercial_mall),
    ("arch_09_glass_office",     "玻璃幕墙办公楼",   "Office",       _arch_09_glass_office),
    ("arch_10_public_campus",    "公共建筑及校园",   "Civic",        _arch_10_public_campus),
    ("arch_11_tropical_villa",   "热带低层别墅",     "Residential",  _arch_11_tropical_villa),
    ("arch_12_coastal_pavilion", "滨海特色建筑",     "Coastal",      _arch_12_coastal_pavilion),
]


def build_archetype_v3(arch_id: str, core_mats: dict, variant: str = "A", lod: int = 0):
    mats = build_archetype_materials(core_mats)
    for cid, label, grp, fn in ARCHETYPE_CATALOG:
        if cid == arch_id:
            return fn(mats, variant=variant, lod=lod)
    raise KeyError(f"Unknown archetype ID: {arch_id}")
