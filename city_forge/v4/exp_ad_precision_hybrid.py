"""
CITY FORGE V4 — Experiment A: High-Craft Precision Architectural Geometry Modeling.
AND Experiment D: AAA Game Hybrid Pipeline (Precision Geometry + Trim/Interior/Signage Atlases + RGBA Weathering Decals).

Subject: Real Sanya Jiefang Road Pedestrian Street Commercial-Residential Building (Unit A)
         OSM Way `osm_w548104592` (18.2495855°N, 109.5025642°E)
         Metric footprint: 21.60m (W) x 14.40m (D) x 22.60m (cornice) / 25.4m (rooftop peak).

Both Exp A and Exp D share the exact same verified physical coordinates & dimensions so
the Dual-Viewport 3D Lab isolates the EXACT visual & performance impact of:
- Exp A: High-craft hand-modeled precision geometry with clean calibrated base PBR materials
         (no signage atlas, no 16-room interior atlas, no RGBA monsoon weathering decals).
- Exp D: Full AAA Game Hybrid (precision geometry + 16-room interior window atlas +
         crisp CJK/Latin signage & billboard atlas + offset RGBA tropical monsoon rain-drip,
         AC condensate rust & plinth splash-zone weathering decal layer + textured LOD0/1/2!).
"""
import math
import bmesh
from city_forge.modular.bm_helpers import add_box, add_cylinder, add_frame_rect
from city_forge.v4.geo_utils_v4 import (
    finalize_v4_object,
    add_facing_atlas_quad,
    add_recessed_window_v4,
    add_curved_balcony_v4,
    window_cell_uv,
)


def _add_ac_unit_with_pipes(bm, x, y_face, z_base, m_ac, m_dark, m_galv, m_pvc, facing="-Y"):
    s = -1.0 if facing == "-Y" else (1.0 if facing == "+Y" else 0.0)
    if facing in ("-Y", "+Y"):
        add_box(bm, (x, y_face + s * 0.22, z_base + 0.30), (0.86, 0.34, 0.56), m_ac, bevel_width=0.012)
        add_cylinder(bm, (x - 0.14, y_face + s * 0.38, z_base + 0.30), (x - 0.14, y_face + s * 0.40, z_base + 0.30), 0.21, 12, m_dark)
        for sx in (x - 0.29, x + 0.29):
            add_box(bm, (sx, y_face + s * 0.22, z_base + 0.01), (0.04, 0.42, 0.04), m_galv)
            add_box(bm, (sx, y_face + s * 0.18, z_base - 0.10), (0.03, 0.36, 0.03), m_galv, rot_euler=(s * 0.55, 0, 0))
        add_cylinder(bm, (x + 0.45, y_face + s * 0.22, z_base + 0.24), (x + 0.45, y_face + s * 0.04, z_base + 0.12), 0.025, 6, m_pvc)
    else:
        sx = -1.0 if facing == "-X" else 1.0
        add_box(bm, (x + sx * 0.22, y_face, z_base + 0.30), (0.34, 0.86, 0.56), m_ac, bevel_width=0.012)
        add_cylinder(bm, (x + sx * 0.38, y_face - 0.14, z_base + 0.30), (x + sx * 0.40, y_face - 0.14, z_base + 0.30), 0.21, 12, m_dark)
        for sy in (y_face - 0.29, y_face + 0.29):
            add_box(bm, (x + sx * 0.22, sy, z_base + 0.01), (0.42, 0.04, 0.04), m_galv)


def build_jiefang_hero_building(mats: dict, mode: str = "exp_d", lod: int = 0):
    """
    Build the real Sanya Jiefang Road Pedestrian Street Building (`osm_w548104592`).
    - mode="exp_a": Precision Geometry + Clean Base PBR (no decals, generic reflective glass, clean blank billboard panels)
    - mode="exp_d": Full AAA Hybrid (Precision Geometry + 16-Room Interior Atlas + Real Sanya Signage Atlas + RGBA Weathering Decals!)
    - lod: 0 (Hero), 1 (Medium Textured — NEVER white box!), 2 (Far Textured — NEVER white box!)
    """
    is_hybrid = (mode == "exp_d")
    bm = bmesh.new()

    # For Exp A, use clean tinted architectural glass & plain sign panels to isolate pure geometry vs Exp D hybrid atlases!
    import bpy
    from city_forge.v4.materials_v4 import make_v4_pbr
    glass_a = make_v4_pbr("M_V4_ExpA_CleanGlass", base_color=(0.11, 0.18, 0.23, 1.0), roughness=0.09, metallic=0.22)
    panel_a = make_v4_pbr("M_V4_ExpA_SignPanel", base_color=(0.30, 0.34, 0.40, 1.0), roughness=0.52)

    mat_list = [
        mats["stucco_ochre"],      # 0: 4F-6F warm Hainan ochre stucco
        mats["terracotta_tile"],   # 1: 2F-3F pilasters & warm mosaic ceramic tile
        mats["aged_concrete"],     # 2: Side fire-wall & rear weathered concrete
        mats["roof_tiles"],        # 3: Terracotta pitched roof eaves
        mats["window_interior"] if is_hybrid else glass_a,  # 4: 16-room interior atlas (D) vs clean glass (A)
        mats["signage_atlas"] if is_hybrid else panel_a,    # 5: Signage & billboard atlas (D) vs plain panel (A)
        mats["trim_cream"],        # 6: Cornice & slab trim
        mats["trim_terracotta"],   # 7: Terracotta molding bands
        mats["bronze_frame"],      # 8: Dark bronze-aluminum window/shop frames
        mats["stainless_steel"],   # 9: 304 stainless security cages & rooftop tanks
        mats["galvanized_steel"],  # 10: Steel brackets, louvers, handrails
        mats["ac_beige"],          # 11: Split AC outdoor condensers
        mats["pvc_pipe"],          # 12: Exterior PVC rainwater pipes
        mats["awning_red"],        # 13: Ground-floor red street stall awnings
        mats["granite_plinth"],    # 14: Ground granite sidewalk plinth
        mats["solar_glass"],       # 15: Rooftop solar water heater vacuum tubes
        mats["rooftop_slate"],     # 16: Waterproof rooftop deck
        mats["weathering_decal"],  # 17: Transparent RGBA tropical monsoon & AC-rust decals (Exp D only!)
    ]

    W = 21.60
    D = 14.40
    # Vertical zoning directly calibrated from ref_01_jiefang_pedestrian_oblique.jpg:
    # 1F Retail Colonnade: 0.00 -> 4.20m
    # 2F-3F Commercial Billboard Podium: 4.20 -> 10.60m
    # 4F-6F Residential Curved-Balcony Block (set back 0.85m): 10.60 -> 20.50m (3 x 3.30m)
    # Cornice & Pitched Tropical Roof Skirt: 20.50 -> 22.60m (+ rooftop mechanicals to 25.4m)
    z_1f = 4.20
    z_pod = 10.60
    z_res = 20.50
    res_setback = 0.85

    # ------------------------------------------------------------------
    # LOD2 (Far Distance ~700-900 tris, STILL FULLY TEXTURED — ZERO WHITE BOX!)
    # ------------------------------------------------------------------
    if lod == 2:
        add_box(bm, (0, 0.4, z_1f * 0.5), (W, D - 0.8, z_1f), 14)
        add_box(bm, (0, 0.0, z_1f + (z_pod - z_1f) * 0.5), (W, D, z_pod - z_1f), 1)
        add_box(bm, (0, res_setback * 0.5, z_pod + (z_res - z_pod) * 0.5), (W - 0.4, D - res_setback, z_res - z_pod), 0)
        # Retain textured billboards + curved balcony silhouettes + terracotta roof skirt so LOD2 matches LOD0!
        add_facing_atlas_quad(bm, (0, -D * 0.5 - 0.04, z_1f + 3.2), W - 1.2, 5.2, 5, facing="-Y", uv_rect=(0.0, 0.50, 1.0, 1.0))
        add_facing_atlas_quad(bm, (0, -D * 0.5 + 0.04, z_1f - 0.55), W - 0.8, 0.95, 5, facing="-Y", uv_rect=(0.0, 0.25, 1.0, 0.37))
        for bx in (-6.8, 0.0, 6.8):
            add_box(bm, (bx, -D * 0.5 + res_setback - 0.65, z_pod + 4.9), (4.8, 1.35, 9.6), 0)
            add_box(bm, (bx, -D * 0.5 + res_setback - 1.35, z_pod + 4.9), (4.4, 0.08, 8.6), 4)
        add_box(bm, (0, res_setback * 0.5, z_res + 0.9), (W + 1.2, D - res_setback + 1.4, 1.8), 3)
        add_box(bm, (-4.5, 2.5, z_res + 2.6), (4.2, 3.6, 2.8), 2)
        return finalize_v4_object(f"V4_{mode.upper()}_Jiefang_LOD2", bm, mat_list, default_uv_scale=0.22)

    # ------------------------------------------------------------------
    # 0. SIDEWALK PLINTH & GRANITE BASE CURB (Real Grounding!)
    # ------------------------------------------------------------------
    add_box(bm, (0, -0.4, 0.08), (W + 1.2, D + 2.4, 0.16), 14, bevel_width=0.015)

    # ------------------------------------------------------------------
    # 1. GROUND FLOOR (1F, 0.16m -> 4.20m) — Deep Recessed Commercial Colonnade
    # ------------------------------------------------------------------
    col_setback = 1.65
    # Inner retail volume set back 1.65m behind street piers
    add_box(bm, (0, col_setback * 0.5, 0.16 + (z_1f - 0.16) * 0.5), (W - 0.4, D - col_setback, z_1f - 0.16), 2)
    # 5 Heavy chamfered streetfront structural colonnade piers (matching ref_01 & ref_06 rhythm!)
    pier_xs = [-W * 0.5 + 0.45, -5.2, 0.0, 5.2, W * 0.5 - 0.45]
    for idx, px in enumerate(pier_xs):
        pw = 0.88 if idx in (0, 4) else 0.72
        add_box(bm, (px, -D * 0.5 + 0.45, 0.55), (pw + 0.10, 0.96, 0.82), 14, bevel_width=0.015)  # granite base guard
        add_box(bm, (px, -D * 0.5 + 0.45, z_1f * 0.5), (pw, 0.84, z_1f), 1, bevel_width=0.018)    # terracotta mosaic pier
        add_box(bm, (px, -D * 0.5 + 0.45, z_1f - 0.25), (pw + 0.14, 0.98, 0.28), 6, bevel_width=0.01)

    # Recessed 1F Glass Retail Storefronts (4 distinct tenant bays inside colonnade!)
    bay_centers = [-7.8, -2.6, 2.6, 7.8]
    bay_w = 4.45
    y_shop = -D * 0.5 + col_setback
    for i, bx in enumerate(bay_centers):
        # Outer dark bronze storefront surround + central double glass entrance door
        add_frame_rect(bm, (bx, y_shop - 0.02, 1.78), bay_w, 3.18, 0.16, 0.08, 8)
        for mx in (bx - 1.10, bx, bx + 1.10):
            add_box(bm, (mx, y_shop - 0.02, 1.78), (0.06, 0.14, 3.06), 8)
        add_box(bm, (bx, y_shop - 0.02, 2.75), (bay_w - 0.10, 0.14, 0.06), 8)  # door transom bar
        # Shopfront interior display backing (mapped to warm retail rooms in atlas!)
        add_facing_atlas_quad(bm, (bx, y_shop + 0.04, 1.78), bay_w - 0.16, 3.04, 4, facing="-Y", uv_rect=window_cell_uv(12 + i))
        # Stainless pull handles on double doors
        if lod == 0:
            for hx in (bx - 0.12, bx + 0.12):
                add_cylinder(bm, (hx, y_shop - 0.10, 0.95), (hx, y_shop - 0.10, 1.48), 0.018, 8, 9)

        # Continuous white ACP commercial fascia signboard band above 1F colonnade (3.20m -> 4.22m)!
        fy = -D * 0.5 - 0.12
        add_box(bm, (bx, fy + 0.10, 3.74), (bay_w + 0.55, 0.26, 0.98), 6, bevel_width=0.012)
        # Explicit UV slice of each ground-floor fascia brand (JEANSWEST / EMINU / YISHION / 海南特产)
        v1 = 1.0 - (524 + i * 120) / 1024.0
        v0 = 1.0 - (524 + i * 120 + 104) / 1024.0
        add_facing_atlas_quad(bm, (bx, fy - 0.035, 3.74), bay_w + 0.44, 0.88, 5, facing="-Y", uv_rect=(0.02, v0, 0.98, v1))

        # Projecting red streetfront scalloped canopy awning (matching ref_01 coastal pedestrian stalls!)
        if lod == 0:
            add_box(bm, (bx, -D * 0.5 - 0.65, 2.98), (bay_w + 0.25, 1.25, 0.055), 13, rot_euler=(-0.28, 0, 0))
            add_box(bm, (bx, -D * 0.5 - 1.24, 2.66), (bay_w + 0.25, 0.03, 0.26), 13)
            for ax in (bx - bay_w * 0.42, bx + bay_w * 0.42):
                add_cylinder(bm, (ax, -D * 0.5 - 0.04, 2.65), (ax, -D * 0.5 - 1.20, 2.80), 0.018, 6, 10)

    # ------------------------------------------------------------------
    # 2. 2F–3F COMMERCIAL BILLBOARD PODIUM (4.20m -> 10.60m)
    # ------------------------------------------------------------------
    # Core structural mass (front clad in warm terracotta mosaic, sides/rear in aged concrete!)
    add_box(bm, (0, 0.35, z_1f + (z_pod - z_1f) * 0.5), (W - 0.20, D - 0.70, z_pod - z_1f), 2)
    # Front terracotta mosaic cladding wall plane (thick 0.35m exterior skin)
    add_box(bm, (0, -D * 0.5 + 0.18, z_1f + (z_pod - z_1f) * 0.5), (W, 0.36, z_pod - z_1f), 1)
    # Heavy projecting horizontal belt cornice at 4.25m & 10.55m (terrace ledge!)
    add_box(bm, (0, -D * 0.5 - 0.08, z_1f + 0.10), (W + 0.36, 0.44, 0.24), 6, bevel_width=0.015)
    add_box(bm, (0, -D * 0.5 - 0.14, z_pod - 0.12), (W + 0.52, 0.64, 0.34), 6, bevel_width=0.02)
    add_box(bm, (0, -D * 0.5 - 0.18, z_pod - 0.34), (W + 0.42, 0.48, 0.14), 7)  # terracotta under-band!

    # 5 Projecting terracotta-mosaic structural pilasters dividing 4 tall commercial billboard frames
    for idx, px in enumerate(pier_xs):
        pw = 0.92 if idx in (0, 4) else 0.74
        add_box(bm, (px, -D * 0.5 - 0.14, z_1f + (z_pod - z_1f) * 0.5), (pw, 0.34, z_pod - z_1f - 0.36), 1, bevel_width=0.018)
        if lod == 0:
            # Stepped terracotta capital & mid-pilaster reveal collar
            add_box(bm, (px, -D * 0.5 - 0.22, z_pod - 0.52), (pw + 0.14, 0.46, 0.20), 6, bevel_width=0.01)
            add_box(bm, (px, -D * 0.5 - 0.20, z_1f + 3.20), (pw + 0.10, 0.40, 0.14), 7)

    # 4 Tall Double-Height Steel-Framed Commercial Billboard Lightboxes + Gooseneck Floodlight Arms!
    for i, bx in enumerate(bay_centers):
        fw, fh = 4.15, 5.15
        fcz = z_1f + 3.18
        add_frame_rect(bm, (bx, -D * 0.5 - 0.12, fcz), fw, fh, 0.22, 0.11, 10)
        u0, u1 = i * 0.25 + 0.01, (i + 1) * 0.25 - 0.01
        add_facing_atlas_quad(bm, (bx, -D * 0.5 - 0.21, fcz), fw - 0.18, fh - 0.18, 5, facing="-Y", uv_rect=(u0, 0.51, u1, 0.99))
        if lod == 0:
            # 2 projecting gooseneck signboard floodlight arms + fixture hoods above each billboard
            for lx in (bx - 1.15, bx + 1.15):
                add_cylinder(bm, (lx, -D * 0.5 - 0.10, z_pod - 0.42), (lx, -D * 0.5 - 0.88, z_pod - 0.32), 0.018, 6, 8)
                add_box(bm, (lx, -D * 0.5 - 0.90, z_pod - 0.34), (0.24, 0.18, 0.10), 8, rot_euler=(0.45, 0, 0))

    # ------------------------------------------------------------------
    # 3. 4F–6F RESIDENTIAL UPPER BLOCK (10.60m -> 20.50m, set back 0.85m!)
    # ------------------------------------------------------------------
    y_res_front = -D * 0.5 + res_setback
    res_d = D - res_setback
    # Rear/side core in aged concrete, front facade skin in warm Hainan ochre stucco!
    add_box(bm, (0, res_setback * 0.5 + 0.18, z_pod + (z_res - z_pod) * 0.5), (W - 0.56, res_d - 0.36, z_res - z_pod), 2)
    add_box(bm, (0, y_res_front + 0.18, z_pod + (z_res - z_pod) * 0.5), (W - 0.40, 0.36, z_res - z_pod), 0)
    # Left & Right corner residential ochre-stucco return pilasters (gives crisp front-to-side material transition!)
    for sx in (-(W - 0.40) * 0.5 + 0.45, (W - 0.40) * 0.5 - 0.45):
        add_box(bm, (sx, y_res_front + 0.60, z_pod + (z_res - z_pod) * 0.5), (0.94, 1.30, z_res - z_pod), 0)

    # 3 Columns of Signature Curved Semicircular Projecting Balconies across 4F, 5F, 6F!
    # Authentic non-uniform lived-in variation: some balconies have retrofitted stainless security cages,
    # some remain open with laundry drying poles, AC units placed asymmetrically in corners!
    balc_xs = [-6.80, 0.00, 6.80]
    cage_matrix = [
        [True,  False, True],   # 4F
        [False, True,  True],   # 5F
        [True,  True,  False],  # 6F
    ]
    for fl in range(3):
        zb = z_pod + fl * 3.30
        # Horizontal terracotta accent string-course at each floor slab
        add_box(bm, (0, y_res_front - 0.04, zb + 0.10), (W - 0.24, 0.24, 0.16), 7)
        for bi, bx in enumerate(balc_xs):
            enc = cage_matrix[fl][bi]
            add_curved_balcony_v4(
                bm, bx, y_res_front, zb,
                width=4.65, depth=1.35, height=3.30,
                m_stucco=0, m_trim_red=7, m_cream=6, m_metal=8, m_steel=9, m_glass=4,
                segments=14,
                enclosed_cage=enc,
                has_laundry_bar=(not enc),
                cell_base=fl * 4 + bi,
                detail_lod=lod,
            )
        # Intermediate vertical recessed stair/bedroom windows between curved balcony bays!
        for wi, wx in enumerate((-3.40, 3.40)):
            add_recessed_window_v4(
                bm, wx, y_res_front, zb + 0.92, 1.48, 1.55,
                m_frame=8, m_sill=6, m_glass=4, m_wall=0,
                facing="-Y", cell_idx=(fl * 5 + wi + 3) % 16,
                security_grille=(lod == 0 and (fl == 0 or wi == 1)), m_steel=9,
            )
            if lod == 0:
                _add_ac_unit_with_pipes(bm, wx + (0.62 if wi == 0 else -0.62), y_res_front, zb + 0.24, 11, 8, 10, 12, facing="-Y")

    # Full-height Exterior PVC Rainwater Downpipes tucked cleanly beside pilasters (with clamp rings!)
    if lod == 0:
        for px in (-9.6, 9.6):
            add_cylinder(bm, (px, y_res_front - 0.08, z_pod + 0.1), (px, y_res_front - 0.08, z_res), 0.06, 8, 12)
            for cz in (12.0, 14.8, 17.6, 20.0):
                add_cylinder(bm, (px, y_res_front - 0.08, cz - 0.025), (px, y_res_front - 0.08, cz + 0.025), 0.072, 8, 10)
            # Offset jog down to 1F colonnade gutter
            add_cylinder(bm, (px, -D * 0.5 + 0.65, 0.25), (px, -D * 0.5 + 0.65, z_pod), 0.065, 8, 12)

    # ------------------------------------------------------------------
    # 4. DISTINCT SIDE FIRE-WALLS (-X / +X) & REAR RESIDENTIAL ELEVATION (+Y)
    #    (Grounded in ref_09_hexi_district_side_rear_context.jpg — ZERO front copy-paste!)
    # ------------------------------------------------------------------
    # Side elevations: concrete expansion joints, small frosted stairwell/utility windows, galvanized risers, AC clusters
    for side_x, f_dir in ((-W * 0.5, "-X"), (W * 0.5, "+X")):
        sgn = -1.0 if f_dir == "-X" else 1.0
        # Horizontal floor-slab concrete drip bands along fire-wall
        for z_band in (4.20, 7.40, 10.60, 13.90, 17.20, 20.50):
            add_box(bm, (side_x + sgn * 0.03, 0.4, z_band), (0.14, D - 1.2, 0.18), 6)
        if lod == 0:
            # Utility stairwell landing windows & bathroom louver vents on side wall
            for fl_z in (5.2, 8.4, 11.6, 14.9, 18.2):
                for sy in (-1.2, 3.6):
                    add_box(bm, (side_x + sgn * 0.02, sy, fl_z), (0.14, 1.10, 1.15), 8)
                    add_facing_atlas_quad(bm, (side_x + sgn * 0.095, sy, fl_z), 0.96, 1.02, 4, facing=f_dir, uv_rect=window_cell_uv(int(fl_z + sy)))
                if fl_z > 10.0:
                    _add_ac_unit_with_pipes(bm, side_x, 1.2, fl_z - 0.55, 11, 8, 10, 12, facing=f_dir)
            # Exposed galvanized vertical fire-riser & plumbing stack on side wall
            add_cylinder(bm, (side_x + sgn * 0.10, 5.2, 0.2), (side_x + sgn * 0.10, 5.2, z_res + 0.5), 0.055, 8, 10)
            add_cylinder(bm, (side_x + sgn * 0.10, 5.5, 0.2), (side_x + sgn * 0.10, 5.5, z_res + 0.5), 0.042, 8, 12)

    # Rear Residential Elevation (+Y): protruding central concrete stairwell spine + service balconies + rear service door!
    y_back = D * 0.5
    add_box(bm, (0.0, y_back + 0.45, z_res * 0.5 + 1.2), (3.4, 0.95, z_res + 2.4), 2, bevel_width=0.02)  # Stairwell shaft
    add_box(bm, (0.0, y_back + 0.94, 1.30), (1.8, 0.14, 2.55), 8)  # Rear residential unit entry door
    add_box(bm, (0.0, y_back + 1.35, 2.75), (2.6, 0.95, 0.16), 6)  # Entry concrete rain hood
    for fl in range(1, 6):
        zb = 4.20 + (fl - 1) * 3.26
        # Stairwell landing window on protruding shaft
        add_box(bm, (0.0, y_back + 0.94, zb + 1.3), (1.45, 0.10, 1.45), 8)
        add_facing_atlas_quad(bm, (0.0, y_back + 0.995, zb + 1.3), 1.32, 1.32, 4, facing="+Y", uv_rect=window_cell_uv(fl + 7))
        # Left & right rear recessed kitchen/bedroom windows + service balconies
        for bx in (-7.2, -3.8, 3.8, 7.2):
            if abs(bx) > 5.5 and fl >= 2:
                # Rear concrete utility/laundry service balcony with galvanized rail
                add_box(bm, (bx, y_back + 0.52, zb + 0.09), (2.8, 1.05, 0.18), 6)
                add_box(bm, (bx, y_back + 0.98, zb + 0.62), (2.8, 0.12, 0.92), 2)
                if lod == 0:
                    _add_ac_unit_with_pipes(bm, bx + 0.85, y_back + 1.02, zb + 0.32, 11, 8, 10, 12, facing="+Y")
            elif lod == 0:
                add_recessed_window_v4(
                    bm, bx, y_back, zb + 0.95, 1.55, 1.40,
                    m_frame=8, m_sill=6, m_glass=4, m_wall=2,
                    facing="+Y", cell_idx=(fl * 3 + int(abs(bx))) % 16,
                    security_grille=(fl <= 2), m_steel=9,
                )

    # ------------------------------------------------------------------
    # 5. TROPICAL CORNICE, PITCHED TERRACOTTA HIP-EAVE SKIRT & ROOFTOP EQUIPMENT
    # ------------------------------------------------------------------
    # Double-stepped cream & terracotta tropical rain cornice (20.50m -> 21.15m)
    add_box(bm, (0, res_setback * 0.5, z_res + 0.15), (W + 0.45, res_d + 0.65, 0.28), 6, bevel_width=0.018)
    add_box(bm, (0, res_setback * 0.5, z_res + 0.42), (W + 1.10, res_d + 1.30, 0.24), 6, bevel_width=0.018)
    add_box(bm, (0, res_setback * 0.5, z_res + 0.28), (W + 0.72, res_d + 0.88, 0.12), 7)

    # Iconic Hainan perimeter pitched terracotta hip-eave roof skirt (matching ref_01's blue/terracotta pitched top!)
    for step in range(5):
        f = step / 4.0
        sw = (W + 1.45) - f * 3.8
        sd = (res_d + 1.65) - f * 3.8
        add_box(bm, (0, res_setback * 0.5, z_res + 0.66 + f * 1.45), (sw, sd, 0.38), 3)
    # Inner recessed waterproof flat rooftop terrace deck + parapet flashing
    add_box(bm, (0, res_setback * 0.5, z_res + 1.60), (W - 2.6, res_d - 2.6, 0.20), 16)

    # Rooftop Stair/Elevator Machine Penthouse (aligned cleanly over rear stairwell shaft!)
    add_box(bm, (0.0, y_back - 2.2, z_res + 3.05), (4.2, 3.8, 3.0), 2, bevel_width=0.02)
    add_box(bm, (0.0, y_back - 2.2, z_res + 4.62), (4.65, 4.25, 0.20), 6, bevel_width=0.015)
    add_box(bm, (0.0, y_back - 4.14, z_res + 2.75), (1.05, 0.10, 2.10), 8)  # rooftop steel fire door

    # Twin 304 Stainless Rooftop Water Tanks + Twin 18-Tube Solar Water Heaters + Antenna Mast!
    if lod == 0:
        for tx in (-5.6, -3.6):
            ty = 2.6
            add_box(bm, (tx, ty, z_res + 1.98), (1.05, 1.05, 0.58), 10)
            add_cylinder(bm, (tx, ty, z_res + 2.28), (tx, ty, z_res + 3.55), 0.56, 16, 9)
            add_cylinder(bm, (tx, ty, z_res + 3.55), (tx, ty, z_res + 3.74), 0.56, 16, 9, radius2=0.14)
        for sx in (3.8, 6.4):
            sy = 1.4
            add_box(bm, (sx, sy, z_res + 2.25), (1.85, 1.40, 0.08), 15, rot_euler=(0.48, 0, 0))
            add_cylinder(bm, (sx - 0.95, sy + 0.62, z_res + 2.75), (sx + 0.95, sy + 0.62, z_res + 2.75), 0.23, 12, 9)
            add_box(bm, (sx, sy + 0.60, z_res + 2.15), (1.60, 0.06, 0.95), 10)
        # Rooftop telecom/TV mast
        add_cylinder(bm, (7.6, -1.8, z_res + 1.7), (7.6, -1.8, z_res + 5.6), 0.045, 8, 10)
        for az_z in (z_res + 4.4, z_res + 5.1):
            add_box(bm, (7.6, -1.8, az_z), (1.1, 0.04, 0.04), 10)

    # ------------------------------------------------------------------
    # 6. EXPERIMENT D EXCLUSIVE: AAA TRANSPARENT RGBA WEATHERING & MONSOON DECAL LAYER!
    #    (Forza Horizon 5 / GTA V Decal Technique — subtle offset 0.018m proud of walls!)
    # ------------------------------------------------------------------
    if is_hybrid and lod == 0:
        # Left half of decal atlas = vertical monsoon rain-drip streaks (u: 0.0..0.5)
        # Right half of decal atlas = lower sidewalk splash-zone algae grime (u: 0.5..1.0)
        # Monsoon drips under top cornice & 2F-3F terrace ledge
        add_facing_atlas_quad(bm, (0.0, y_res_front - 0.025, z_res - 1.15), W - 1.2, 2.2, 17, facing="-Y", uv_rect=(0.02, 0.05, 0.48, 0.98))
        add_facing_atlas_quad(bm, (0.0, -D * 0.5 - 0.025, z_pod - 1.05), W - 0.8, 1.9, 17, facing="-Y", uv_rect=(0.04, 0.10, 0.46, 0.98))
        # Dark AC condensate drip stains directly below each front & side AC condenser!
        for fl in range(3):
            zb = z_pod + fl * 3.30
            for wx in (-2.78, 2.78):
                add_facing_atlas_quad(bm, (wx, y_res_front - 0.022, zb - 0.35), 0.95, 1.35, 17, facing="-Y", uv_rect=(0.10, 0.05, 0.38, 0.98))
        # Side & rear upper monsoon staining + lower sidewalk splash grime!
        for sx, fd in ((-W * 0.5 - 0.025, "-X"), (W * 0.5 + 0.025, "+X")):
            add_facing_atlas_quad(bm, (sx, 0.4, z_res - 2.0), D - 2.0, 3.8, 17, facing=fd, uv_rect=(0.02, 0.05, 0.48, 0.98))
            add_facing_atlas_quad(bm, (sx, 0.4, 1.15), D - 2.0, 2.1, 17, facing=fd, uv_rect=(0.52, 0.02, 0.98, 0.95))
        add_facing_atlas_quad(bm, (0.0, y_back + 0.025, 1.20), W - 1.6, 2.2, 17, facing="+Y", uv_rect=(0.52, 0.02, 0.98, 0.95))

    return finalize_v4_object(f"V4_{mode.upper()}_Jiefang_LOD{lod}", bm, mat_list, default_uv_scale=0.24)
