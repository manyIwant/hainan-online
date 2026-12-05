"""
CITY FORGE V4 — Experiment C: Real-Reference-Driven Split-Grammar Procedural Modeling Engine.

Reads `assets/v4_reference/facade_grammar_spec.json` (extracted automatically via OpenCV edge/color
analysis of `ref_01` + real OSM `osm_w548104592` dimensions) and compiles formal architectural Split-Grammar
rules (`SplitZ -> SplitX -> Rule(bay_type, retrofit_constraints)`), demonstrating scalable, real-reference-
constrained procedural generation across city blocks!
"""
import json
import random
from pathlib import Path
import bmesh
from city_forge.modular.bm_helpers import add_box, add_cylinder, add_frame_rect
from city_forge.v4.geo_utils_v4 import (
    finalize_v4_object,
    add_facing_atlas_quad,
    add_recessed_window_v4,
    add_curved_balcony_v4,
    window_cell_uv,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
GRAMMAR_PATH = REPO_ROOT / "assets" / "v4_reference" / "facade_grammar_spec.json"


def build_exp_c_grammar_proc(mats: dict, lod: int = 0, seed: int = 2025):
    """Compile real reference grammar JSON into a constrained, scalable 3D Sanya building."""
    spec = json.loads(GRAMMAR_PATH.read_text(encoding="utf-8"))
    rng = random.Random(seed)
    bm = bmesh.new()

    mat_list = [
        mats["stucco_ochre"],      # 0
        mats["terracotta_tile"],   # 1
        mats["aged_concrete"],     # 2
        mats["roof_tiles"],        # 3
        mats["window_interior"],   # 4
        mats["signage_atlas"],     # 5
        mats["trim_cream"],        # 6
        mats["trim_terracotta"],   # 7
        mats["bronze_frame"],      # 8
        mats["stainless_steel"],   # 9
        mats["galvanized_steel"],  # 10
        mats["ac_beige"],          # 11
        mats["granite_plinth"],    # 12
        mats["rooftop_slate"],     # 13
    ]

    dims = spec["module_dimensions_m"]
    W, D, H = dims["width"], dims["depth"], dims["height"]
    zones = {z["zone"]: z for z in spec["extracted_vertical_zones"]}
    z1 = zones["ground_retail_colonnade"]
    z2 = zones["commercial_podium_billboard"]
    z3 = zones["residential_curved_balconies"]
    z4 = zones["tropical_cornice_hip_crown"]

    # Ground plinth
    add_box(bm, (0, -0.3, 0.08), (W + 1.0, D + 2.0, 0.16), 12)

    # RULE 1: SplitZ -> Ground Retail Colonnade
    set1 = z1["setback_y"]
    add_box(bm, (0, set1 * 0.5, z1["z_end"] * 0.5), (W - 0.3, D - set1, z1["z_end"]), 2)
    n_podium_bays = z2["pilaster_bays"]
    bay_w = W / n_podium_bays
    for i in range(n_podium_bays + 1):
        px = -W * 0.5 + i * bay_w
        add_box(bm, (px, -D * 0.5 + 0.38, z1["z_end"] * 0.5), (0.64, 0.76, z1["z_end"]), 1)
    if lod <= 1:
        for i in range(n_podium_bays):
            bx = -W * 0.5 + (i + 0.5) * bay_w
            add_facing_atlas_quad(bm, (bx, -D * 0.5 + set1 - 0.04, 1.75), bay_w - 0.9, 3.0, 4, facing="-Y", uv_rect=window_cell_uv(12 + i))
            add_box(bm, (bx, -D * 0.5 - 0.06, z1["z_end"] - 0.52), (bay_w - 0.08, 0.20, z1["sign_frieze_h"]), 6)
            v1 = 1.0 - (524 + (i % 4) * 120) / 1024.0
            v0 = 1.0 - (524 + (i % 4) * 120 + 104) / 1024.0
            add_facing_atlas_quad(bm, (bx, -D * 0.5 - 0.17, z1["z_end"] - 0.52), bay_w - 0.18, z1["sign_frieze_h"] - 0.12, 5, facing="-Y", uv_rect=(0.02, v0, 0.98, v1))

    # RULE 2: SplitZ -> Commercial Billboard Podium
    pod_h = z2["z_end"] - z2["z_start"]
    add_box(bm, (0, 0.25, z2["z_start"] + pod_h * 0.5), (W - 0.2, D - 0.5, pod_h), 2)
    add_box(bm, (0, -D * 0.5 + 0.16, z2["z_start"] + pod_h * 0.5), (W, 0.32, pod_h), 1)
    add_box(bm, (0, -D * 0.5 - 0.10, z2["z_end"] - 0.10), (W + 0.4, 0.52, 0.28), 6)
    if lod <= 1:
        for i in range(n_podium_bays + 1):
            px = -W * 0.5 + i * bay_w
            add_box(bm, (px, -D * 0.5 - 0.10, z2["z_start"] + pod_h * 0.5), (0.68, 0.28, pod_h - 0.25), 1)
        for i in range(n_podium_bays):
            bx = -W * 0.5 + (i + 0.5) * bay_w
            u0, u1 = (i % 4) * 0.25 + 0.01, ((i % 4) + 1) * 0.25 - 0.01
            add_frame_rect(bm, (bx, -D * 0.5 - 0.08, z2["z_start"] + pod_h * 0.5), bay_w - 1.0, pod_h - 1.2, 0.16, 0.09, 10)
            add_facing_atlas_quad(bm, (bx, -D * 0.5 - 0.15, z2["z_start"] + pod_h * 0.5), bay_w - 1.16, pod_h - 1.36, 5, facing="-Y", uv_rect=(u0, 0.51, u1, 0.99))

    # RULE 3: SplitZ -> Setback Residential Block with Constrained Stochastic Retrofits
    set3 = z3["setback_y"]
    res_h = z3["z_end"] - z3["z_start"]
    y_res = -D * 0.5 + set3
    add_box(bm, (0, set3 * 0.5 + 0.15, z3["z_start"] + res_h * 0.5), (W - 0.5, D - set3 - 0.3, res_h), 2)
    add_box(bm, (0, y_res + 0.16, z3["z_start"] + res_h * 0.5), (W - 0.4, 0.32, res_h), 0)

    n_fl = z3["floors"]
    fl_h = res_h / n_fl
    n_balc = z3["balcony_bays"]
    balc_span = (W - 2.4) / n_balc

    if lod <= 1:
        for fl in range(n_fl):
            zb = z3["z_start"] + fl * fl_h
            add_box(bm, (0, y_res - 0.02, zb + 0.08), (W - 0.3, 0.20, 0.14), 7)
            for b in range(n_balc):
                bx = -(W - 2.4) * 0.5 + (b + 0.5) * balc_span
                enc = rng.random() < 0.55
                add_curved_balcony_v4(
                    bm, bx, y_res, zb,
                    width=balc_span * 0.72, depth=1.25, height=fl_h,
                    m_stucco=0, m_trim_red=7, m_cream=6, m_metal=8, m_steel=9, m_glass=4,
                    segments=10, enclosed_cage=enc, has_laundry_bar=(not enc),
                    cell_base=rng.randint(0, 15), detail_lod=lod,
                )
            # Procedural AC units placed by rule near bay dividers
            if lod == 0:
                for b in range(1, n_balc):
                    wx = -(W - 2.4) * 0.5 + b * balc_span
                    add_recessed_window_v4(bm, wx, y_res, zb + 0.90, 1.35, 1.45, 8, 6, 4, 0, facing="-Y", cell_idx=rng.randint(0, 15))
                    if rng.random() < 0.75:
                        add_box(bm, (wx + 0.55, y_res - 0.20, zb + 0.52), (0.82, 0.32, 0.54), 11)
        # Side & rear procedural grammar rules (distinct from street facade!)
        for fl in range(5):
            zb = 4.2 + fl * 3.2
            for rx in (-6.8, -2.6, 2.6, 6.8):
                add_facing_atlas_quad(bm, (rx, D * 0.5 + 0.02, zb + 1.5), 1.4, 1.35, 4, facing="+Y", uv_rect=window_cell_uv(rng.randint(0, 15)))
            if lod == 0:
                add_facing_atlas_quad(bm, (-W * 0.5 - 0.02, 1.0, zb + 1.5), 1.1, 1.1, 4, facing="-X", uv_rect=window_cell_uv(rng.randint(0, 15)))
                add_facing_atlas_quad(bm, (W * 0.5 + 0.02, 1.0, zb + 1.5), 1.1, 1.1, 4, facing="+X", uv_rect=window_cell_uv(rng.randint(0, 15)))

    # RULE 4: SplitZ -> Tropical Cornice & Pitched Roof Skirt + Procedural Rooftop Equipment
    ov = z4["eave_overhang"]
    add_box(bm, (0, set3 * 0.5, z4["z_start"] + 0.25), (W + ov, D - set3 + ov, 0.42), 6)
    for st in range(3):
        f = st / 2.0
        add_box(bm, (0, set3 * 0.5, z4["z_start"] + 0.65 + f * 1.1), (W + ov - f * 2.8, D - set3 + ov - f * 2.8, 0.52), 3)
    add_box(bm, (0, set3 * 0.5, z4["z_start"] + 1.55), (W - 2.6, D - set3 - 2.6, 0.20), 13)
    add_box(bm, (-0.5, D * 0.5 - 2.4, z4["z_start"] + 2.95), (3.8, 3.2, 2.7), 2)
    if lod == 0:
        add_cylinder(bm, (-5.2, 2.2, z4["z_start"] + 1.9), (-5.2, 2.2, z4["z_start"] + 3.2), 0.52, 12, 9)

    return finalize_v4_object(f"V4_EXP_C_GrammarProc_LOD{lod}", bm, mat_list, default_uv_scale=0.24)
