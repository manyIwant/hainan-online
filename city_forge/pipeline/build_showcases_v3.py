#!/usr/bin/env python3
"""
CITY FORGE V3 — Assemble Two Continuous Eye-Level Showcase Corridors + Clay & PBR QA Renders.

Showcase A: 椰梦长廊滨海样板段 (Coconut Dream Corridor — 220m continuous coastal promenade, beach,
            boardwalk, palm grove, 4-lane Sanya Bay Blvd, curbs/drains, street kit & resort skyline)
Showcase B: 解放路老城区样板段 (Jiefang Road Old Town — 180m continuous commercial-residential avenue,
            Qilou arcades, streetfront shops, 1990s apartments, urban-village alley, mall, tree pits,
            Terminalia/Banyan street trees, hydrants, utility cabinets, bike racks & bus stops)
"""
import sys
import math
import random
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import bpy
import bmesh
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw
from city_forge.config import BLEND_DIR, GLB_DIR, RENDERS_DIR
from city_forge.materials import build_core_material_library
from city_forge.modular.bm_helpers import add_box, finalize_bmesh_object
from city_forge.buildings.archetypes_v3 import build_archetype_v3
from city_forge.nature.flora_v3 import build_flora_species_v3
from city_forge.street.street_v3 import build_street_asset_v3
from city_forge.pipeline.build_all import (
    clear_scene,
    get_or_make_collection,
    link_only,
    export_objects_glb,
    save_blend,
    count_tris,
)
from city_forge.pipeline.render_qa import configure_cycles, setup_tropical_world, set_camera


def _place_instance(template_obj, col, loc, rot_z_deg=0.0, scale=1.0, name_suffix=""):
    """Create a lightweight linked mesh-data instance (instantaneous & clean glTF sharing)."""
    inst = bpy.data.objects.new(f"{template_obj.name}_{name_suffix}", template_obj.data)
    inst.location = loc
    inst.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    inst.scale = (scale, scale, scale)
    col.objects.link(inst)
    return inst


def _build_road_and_ground_coconut(mats, col):
    """Build continuous layered beach -> seawall -> boardwalk -> palm lawn -> 4-lane Sanya Bay Blvd -> north sidewalk."""
    bm = bmesh.new()
    mlist = [
        mats["sanya_ocean"],         # 0
        mats["beach_sand"],          # 1
        mats["seawall_stone"],       # 2
        mats["boardwalk_wood"],      # 3
        mats["tropical_grass"],      # 4
        mats["asphalt_road"],        # 5
        mats["road_marking_white"],  # 6
        mats["road_marking_yellow"], # 7
        mats["sidewalk_concrete"],   # 8
    ]
    L = 230.0
    # Ocean plane extending far south
    add_box(bm, (0, -140.0, -0.55), (520.0, 220.0, 0.20), 0)
    # Sloping golden Sanya Bay beach sand (y = -48..-18)
    add_box(bm, (0, -33.0, -0.15), (L + 40.0, 32.0, 0.40), 1, rot_euler=(0.045, 0, 0))
    # Seawall concrete coping step (y = -18..-16.2)
    add_box(bm, (0, -17.1, 0.42), (L, 1.8, 0.85), 2)
    # Raised coastal timber boardwalk (y = -16.2..-11.6)
    add_box(bm, (0, -13.9, 0.72), (L, 4.6, 0.24), 3)
    # Lush Coconut Dream Corridor park lawn (y = -11.6..+7.5)
    add_box(bm, (0, -2.0, 0.50), (L, 19.2, 0.56), 4)
    # Winding granite park footpath through the coconut grove
    add_box(bm, (0, -5.5, 0.80), (L, 2.8, 0.06), 8)
    # 4-Lane Sanya Bay Boulevard asphalt roadway (y = +7.5..+22.5)
    add_box(bm, (0, 15.0, 0.62), (L, 15.0, 0.16), 5)
    # Double yellow centerline
    add_box(bm, (0, 14.85, 0.715), (L, 0.14, 0.02), 7)
    add_box(bm, (0, 15.15, 0.715), (L, 0.14, 0.02), 7)
    # White dashed lane dividers & solid edge lines
    for y_edge in (8.0, 22.0):
        add_box(bm, (0, y_edge, 0.715), (L, 0.14, 0.02), 6)
    for x in range(-105, 108, 12):
        add_box(bm, (x, 11.4, 0.715), (5.5, 0.14, 0.02), 6)
        add_box(bm, (x, 18.6, 0.715), (5.5, 0.14, 0.02), 6)
    # Crosswalk zebra stripes at x = -20 and x = +48
    for cx in (-20.0, 48.0):
        for k in range(11):
            add_box(bm, (cx, 8.6 + k * 1.28, 0.718), (3.8, 0.52, 0.02), 6)
    # North granite resort sidewalk + hotel setback plaza (y = +22.5..+68)
    add_box(bm, (0, 26.0, 0.76), (L, 7.0, 0.24), 8)
    add_box(bm, (0, 48.0, 0.72), (L, 38.0, 0.20), 4)
    add_box(bm, (0, 38.0, 0.74), (L, 16.0, 0.20), 8)

    obj = finalize_bmesh_object("ShowcaseA_CoconutGround", bm, mlist, uv_scale=0.15)
    link_only(obj, col)
    return obj


def _build_road_and_ground_jiefang(mats, col):
    """Build continuous urban Jiefang Road 4-lane avenue + granite sidewalks + side alley + building plots."""
    bm = bmesh.new()
    mlist = [
        mats["asphalt_road"],        # 0
        mats["road_marking_white"],  # 1
        mats["road_marking_yellow"], # 2
        mats["sidewalk_concrete"],   # 3
        mats["seawall_stone"],       # 4
    ]
    L = 190.0
    # 4-lane urban avenue (y = -7.5..+7.5)
    add_box(bm, (0, 0.0, 0.0), (L, 15.0, 0.20), 0)
    # Double yellow centerline
    add_box(bm, (0, -0.15, 0.11), (L, 0.14, 0.02), 2)
    add_box(bm, (0, 0.15, 0.11), (L, 0.14, 0.02), 2)
    for y_e in (-7.0, 7.0):
        add_box(bm, (0, y_e, 0.11), (L, 0.14, 0.02), 1)
    for x in range(-88, 90, 12):
        add_box(bm, (x, -3.5, 0.11), (5.5, 0.14, 0.02), 1)
        add_box(bm, (x, 3.5, 0.11), (5.5, 0.14, 0.02), 1)
    # Zebra crosswalks at x = -28 and x = +32
    for cx in (-28.0, 32.0):
        for k in range(11):
            add_box(bm, (cx, -6.4 + k * 1.28, 0.115), (3.8, 0.52, 0.02), 1)
    # North & South wide granite urban sidewalks + building footprints (y = ±7.5..±54)
    add_box(bm, (0, 29.0, 0.12), (L, 43.0, 0.24), 3)
    add_box(bm, (0, -29.0, 0.12), (L, 43.0, 0.24), 3)
    # Subtle side alley asphalt strip cutting north at x = +16
    add_box(bm, (16.0, 24.0, 0.14), (7.2, 33.0, 0.18), 0)
    # Raised granite curb borders along sidewalk edges
    add_box(bm, (0, 7.65, 0.18), (L, 0.30, 0.24), 4)
    add_box(bm, (0, -7.65, 0.18), (L, 0.30, 0.24), 4)

    obj = finalize_bmesh_object("ShowcaseB_JiefangGround", bm, mlist, uv_scale=0.18)
    link_only(obj, col)
    return obj


def build_showcase_a_coconut(core_mats, templates, col):
    """Assemble Showcase A: 椰梦长廊滨海样板段."""
    rng = random.Random(3001)
    _build_road_and_ground_coconut(core_mats, col)

    # 1. Beachfront Reef Rocks, Shrubs & Thatched Umbrellas (y = -28..-20)
    for x in (-82, -48, -12, 34, 76):
        _place_instance(templates["flora_coastal_shrub_rock"], col, (x, rng.uniform(-25, -20), 0.12), rng.uniform(0, 360), rng.uniform(0.95, 1.3), f"rock_{x}")
    for x in (-64, -36, -24, 10, 22, 58, 70):
        _place_instance(templates["street_beach_umbrella"], col, (x, rng.uniform(-27, -23), 0.10), rng.uniform(-25, 25), 1.0, f"umb_{x}")

    # 2. Coastal Boardwalk Railings, Benches, Bollards & Trash Bins (y = -16..-12)
    for x in range(-96, 98, 6):
        if -14 <= x <= 14:  # Open viewing deck in front of Coastal Pavilion!
            continue
        _place_instance(templates["street_boardwalk_railing"], col, (x, -16.1, 0.84), 0.0, 1.0, f"rail_{x}")
    for x in (-74, -46, -22, 22, 52, 80):
        _place_instance(templates["street_coastal_bench"], col, (x, -12.4, 0.84), 180.0, 1.0, f"bench_{x}")
        _place_instance(templates["street_trash_bin_dual"], col, (x + 3.2, -12.2, 0.84), 180.0, 1.0, f"bin_{x}")
    for x in (-16, -12, 12, 16):
        _place_instance(templates["street_coastal_bollard"], col, (x, -11.5, 0.84), 0.0, 1.0, f"bol_{x}")

    # Hero Coastal Wave Pavilion anchoring the promenade at x = 0, y = -3.5!
    _place_instance(templates["arch_12_coastal_pavilion_A"], col, (0.0, -3.5, 0.78), 0.0, 1.0, "pav_hero")

    # 3. Lush Multi-Species Coconut Dream Grove (y = -11..+6.5, avoiding pavilion footprint!)
    palm_keys = ["flora_coconut_tall", "flora_coconut_medium", "flora_coconut_young"]
    for x in range(-96, 98, 9):
        if -14 <= x <= 14:
            continue
        # Double staggered row of organic coconuts with varied stage, height, rotation
        pk1 = rng.choice(palm_keys)
        _place_instance(templates[pk1], col, (x + rng.uniform(-2.2, 2.2), rng.uniform(-10.5, -7.2), 0.78), rng.uniform(0, 360), rng.uniform(0.88, 1.15), f"p1_{x}")
        pk2 = rng.choice(palm_keys)
        _place_instance(templates[pk2], col, (x + rng.uniform(-2.0, 2.0), rng.uniform(-2.0, 4.2), 0.78), rng.uniform(0, 360), rng.uniform(0.85, 1.12), f"p2_{x}")
    # Accent Banyan, Traveler's Palms, Areca Palms & Bougainvillea beds
    for x in (-62, 54):
        _place_instance(templates["flora_banyan_v3"], col, (x, 1.2, 0.78), rng.uniform(0, 360), 0.92, f"banyan_{x}")
    for x in (-20, 20, -44, 42):
        _place_instance(templates["flora_travelers_palm"], col, (x, -0.5, 0.78), rng.uniform(-30, 30), 1.0, f"trav_{x}")
        _place_instance(templates["flora_bougainvillea_v3"], col, (x + 2.8, -3.2, 0.78), rng.uniform(0, 360), 1.1, f"boug_{x}")
    for x in (-80, -32, 32, 74):
        _place_instance(templates["flora_areca_palm"], col, (x, 4.5, 0.78), rng.uniform(0, 360), 1.0, f"areca_{x}")

    # 4. Sanya Bay Boulevard Street Furniture (y = +7.6 & +22.5)
    for x in range(-90, 95, 22):
        _place_instance(templates["street_palm_lamp"], col, (x, 7.2, 0.78), 0.0, 1.0, f"lampS_{x}")
        _place_instance(templates["street_palm_lamp"], col, (x + 11, 22.8, 0.88), 180.0, 1.0, f"lampN_{x}")
        _place_instance(templates["street_curb_drain"], col, (x + 5, 7.6, 0.70), 0.0, 1.0, f"curbS_{x}")
        _place_instance(templates["street_curb_drain"], col, (x + 5, 22.4, 0.70), 180.0, 1.0, f"curbN_{x}")
    _place_instance(templates["street_traffic_light"], col, (-24.5, 7.2, 0.78), 90.0, 1.0, "tlight_A")
    _place_instance(templates["street_cn_traffic_sign"], col, (42.0, 7.2, 0.78), 90.0, 1.0, "sign_A")
    _place_instance(templates["street_bus_shelter"], col, (8.0, 24.5, 0.88), 0.0, 1.0, "bus_A")
    _place_instance(templates["street_bike_rack"], col, (16.0, 24.4, 0.88), 0.0, 1.0, "bike_A")
    _place_instance(templates["street_parking_barrier"], col, (-28.0, 26.8, 0.88), 0.0, 1.0, "bar_A")

    # North sidewalk tree pits with Royal Palms & Terminalia Mantaly
    for idx, x in enumerate(range(-84, 88, 16)):
        _place_instance(templates["street_tree_pit"], col, (x, 23.6, 0.88), 0.0, 1.0, f"pitN_{x}")
        sp = "flora_royal_palm" if idx % 2 == 0 else "flora_terminalia_mantaly"
        _place_instance(templates[sp], col, (x, 23.6, 0.90), rng.uniform(0, 360), 0.95, f"trN_{x}")
        if idx % 3 == 0:
            _place_instance(templates["street_planter_box"], col, (x + 6.5, 24.0, 0.88), 0.0, 1.0, f"plN_{x}")

    # 5. North Fronting Sanya Bay Resort & Seaview Skyline (y = +38..+44, facing -Y toward ocean!)
    buildings_a = [
        ("arch_05_modern_seaview_A",  (-76.0, 41.0, 0.82), 0.0),
        ("arch_11_tropical_villa_A",  (-46.0, 37.0, 0.82), 0.0),
        ("arch_06_tropical_resort_A", (-10.0, 42.0, 0.82), 0.0),
        ("arch_05_modern_seaview_B",  (32.0, 40.5, 0.82),  0.0),
        ("arch_07_highrise_res_A",    (68.0, 43.0, 0.82),  0.0),
    ]
    for idx, (bk, loc, rz) in enumerate(buildings_a):
        _place_instance(templates[bk], col, loc, rz, 1.0, f"bA_{idx}")


def build_showcase_b_jiefang(core_mats, templates, col):
    """Assemble Showcase B: 解放路老城区样板段."""
    rng = random.Random(4002)
    _build_road_and_ground_jiefang(core_mats, col)

    # 1. North Continuous Old-Town Street Wall (y = +18..+24, facing -Y onto Jiefang Road!)
    north_row = [
        ("arch_08_commercial_mall_A", (-68.0, 24.5, 0.24), 0.0),
        ("arch_03_qilou_arcade_A",    (-38.0, 19.2, 0.24), 0.0),
        ("arch_03_qilou_arcade_B",    (-24.8, 19.2, 0.24), 0.0),
        ("arch_04_oldtown_shop_A",    (-9.5,  19.0, 0.24), 0.0),
        ("arch_04_oldtown_shop_B",    (5.2,   19.0, 0.24), 0.0),
        # Side alley gap at x = +16 leads back to Urban Village self-built houses!
        ("arch_02_urban_village_A",   (11.5,  33.5, 0.24), 90.0),
        ("arch_02_urban_village_B",   (22.5,  34.0, 0.24), -90.0),
        ("arch_03_qilou_arcade_A",    (28.5,  19.2, 0.24), 0.0),
        ("arch_01_old_multistory_A",  (47.0,  20.5, 0.24), 0.0),
        ("arch_04_oldtown_shop_A",    (67.0,  19.0, 0.24), 0.0),
        # Second-row urban skyline backdrop behind Jiefang Road!
        ("arch_09_glass_office_A",    (-18.0, 42.0, 0.24), 0.0),
        ("arch_10_public_campus_A",   (52.0,  42.0, 0.24), 0.0),
    ]
    for idx, (bk, loc, rz) in enumerate(north_row):
        _place_instance(templates[bk], col, loc, rz, 1.0, f"bBN_{idx}")

    # 2. South Continuous Old-Town Street Wall (y = -19..-23, facing +Y = rot 180 deg onto Jiefang Road!)
    south_row = [
        ("arch_04_oldtown_shop_B",    (-64.0, -19.0, 0.24), 180.0),
        ("arch_03_qilou_arcade_A",    (-48.5, -19.2, 0.24), 180.0),
        ("arch_01_old_multistory_B",  (-30.5, -20.5, 0.24), 180.0),
        ("arch_04_oldtown_shop_A",    (-11.5, -19.0, 0.24), 180.0),
        ("arch_03_qilou_arcade_B",    (4.5,   -19.2, 0.24), 180.0),
        ("arch_02_urban_village_A",   (17.5,  -19.5, 0.24), 180.0),
        ("arch_03_qilou_arcade_A",    (32.0,  -19.2, 0.24), 180.0),
        ("arch_04_oldtown_shop_A",    (50.0,  -19.0, 0.24), 180.0),
        ("arch_07_highrise_res_B",    (74.0,  -24.0, 0.24), 180.0),
    ]
    for idx, (bk, loc, rz) in enumerate(south_row):
        _place_instance(templates[bk], col, loc, rz, 1.0, f"bBS_{idx}")

    # 3. Authentic Chinese Urban Sidewalk Life — Tree Pits, Terminalia, Banyan, Hydrants, Cabinets, Bikes, Vendors!
    for idx, x in enumerate(range(-74, 78, 16)):
        for side_y, rot in ((9.2, 0.0), (-9.2, 180.0)):
            if side_y > 0 and 11 <= x <= 21:
                continue  # keep side alley mouth unobstructed!
            _place_instance(templates["street_tree_pit"], col, (x, side_y, 0.24), 0.0, 1.0, f"pitB_{idx}_{int(side_y)}")
            tree_k = "flora_banyan_v3" if (idx == 4 and side_y < 0) else "flora_terminalia_mantaly"
            _place_instance(templates[tree_k], col, (x, side_y, 0.26), rng.uniform(0, 360), 0.88 if tree_k == "flora_banyan_v3" else 0.95, f"trB_{idx}_{int(side_y)}")
        # Streetlamps & curb storm drains along both edges
        _place_instance(templates["street_palm_lamp"], col, (x + 7, 8.2, 0.24), 180.0, 0.92, f"lBN_{idx}")
        _place_instance(templates["street_palm_lamp"], col, (x + 7, -8.2, 0.24), 0.0, 0.92, f"lBS_{idx}")
        _place_instance(templates["street_curb_drain"], col, (x + 4, 7.6, 0.14), 180.0, 1.0, f"dBN_{idx}")
        _place_instance(templates["street_curb_drain"], col, (x + 4, -7.6, 0.14), 0.0, 1.0, f"dBS_{idx}")

    # Detailed street props carefully positioned on clear sidewalks (ZERO building overlap!)
    props_b = [
        ("street_traffic_light",   (-32.0, 8.2,  0.24), -90.0),
        ("street_traffic_light",   (36.0,  -8.2, 0.24), 90.0),
        ("street_cn_traffic_sign", (-18.0, -8.3, 0.24), 90.0),
        ("street_bus_shelter",     (-6.0,  10.8, 0.24), 0.0),
        ("street_bus_stop_pole",   (24.0,  -9.6, 0.24), 180.0),
        ("street_fire_hydrant",    (-21.0, 8.8,  0.24), 0.0),
        ("street_fire_hydrant",    (42.0,  -8.8, 0.24), 180.0),
        ("street_utility_cabinet", (-44.0, 11.4, 0.24), 0.0),
        ("street_utility_cabinet", (21.5,  -11.2,0.24), 180.0),
        ("street_bike_rack",       (-15.5, 11.2, 0.24), 0.0),
        ("street_bike_rack",       (6.5,   -11.0,0.24), 180.0),
        ("street_trash_bin_dual",  (-1.0,  9.4,  0.24), 0.0),
        ("street_trash_bin_dual",  (27.5,  -9.4, 0.24), 180.0),
        ("street_shop_canopy",     (-34.0, 11.5, 0.24), 0.0),
        ("street_shop_canopy",     (38.0,  -11.5,0.24), 180.0),
        ("street_planter_box",     (-52.0, 9.6,  0.24), 0.0),
        ("street_planter_box",     (0.0,   -9.6, 0.24), 180.0),
        ("street_planter_box",     (54.0,  9.6,  0.24), 0.0),
    ]
    for idx, (pk, loc, rz) in enumerate(props_b):
        _place_instance(templates[pk], col, loc, rz, 1.0, f"prB_{idx}")


def main():
    clear_scene()
    core_mats = build_core_material_library()
    col_tpl = get_or_make_collection("_Templates")
    col_a = get_or_make_collection("ShowcaseA_CoconutCorridor")
    col_b = get_or_make_collection("ShowcaseB_JiefangOldTown")

    # Build reusable V3 templates (LOD0 for hero close-ups; instanced cleanly!)
    templates = {}
    arch_list = [
        ("arch_01_old_multistory", "A"), ("arch_01_old_multistory", "B"),
        ("arch_02_urban_village", "A"),  ("arch_02_urban_village", "B"),
        ("arch_03_qilou_arcade", "A"),   ("arch_03_qilou_arcade", "B"),
        ("arch_04_oldtown_shop", "A"),   ("arch_04_oldtown_shop", "B"),
        ("arch_05_modern_seaview", "A"), ("arch_05_modern_seaview", "B"),
        ("arch_06_tropical_resort", "A"),
        ("arch_07_highrise_res", "A"),   ("arch_07_highrise_res", "B"),
        ("arch_08_commercial_mall", "A"),
        ("arch_09_glass_office", "A"),
        ("arch_10_public_campus", "A"),
        ("arch_11_tropical_villa", "A"),
        ("arch_12_coastal_pavilion", "A"),
    ]
    for aid, var in arch_list:
        o = build_archetype_v3(aid, core_mats, variant=var, lod=0)
        link_only(o, col_tpl)
        templates[f"{aid}_{var}"] = o

    for fid in (
        "flora_coconut_tall", "flora_coconut_medium", "flora_coconut_young",
        "flora_banyan_v3", "flora_terminalia_mantaly", "flora_royal_palm",
        "flora_travelers_palm", "flora_areca_palm", "flora_bougainvillea_v3",
        "flora_coastal_shrub_rock",
    ):
        o = build_flora_species_v3(fid, core_mats, lod=0)
        link_only(o, col_tpl)
        templates[fid] = o

    for sid in (
        "street_palm_lamp", "street_traffic_light", "street_bus_shelter",
        "street_coastal_bench", "street_coastal_bollard", "street_beach_umbrella",
        "street_cn_traffic_sign", "street_curb_drain", "street_tree_pit",
        "street_utility_cabinet", "street_fire_hydrant", "street_trash_bin_dual",
        "street_bike_rack", "street_shop_canopy", "street_planter_box",
        "street_boardwalk_railing", "street_parking_barrier", "street_bus_stop_pole",
    ):
        o = build_street_asset_v3(sid, core_mats)
        link_only(o, col_tpl)
        templates[sid] = o

    # Hide template collection before assembly & export
    col_tpl.hide_viewport = True
    col_tpl.hide_render = True

    build_showcase_a_coconut(core_mats, templates, col_a)
    build_showcase_b_jiefang(core_mats, templates, col_b)

    out_dir = GLB_DIR / "showcase_v3"
    out_dir.mkdir(parents=True, exist_ok=True)

    objs_a = list(col_a.objects)
    export_objects_glb(objs_a, out_dir / "coconut_corridor_v3.glb")
    print(f"[Showcase V3] Showcase A (Coconut Corridor): {len(objs_a)} objects, {sum(count_tris(o) for o in objs_a):,} instanced tris")

    objs_b = list(col_b.objects)
    export_objects_glb(objs_b, out_dir / "jiefang_oldtown_v3.glb")
    print(f"[Showcase V3] Showcase B (Jiefang Old Town): {len(objs_b)} objects, {sum(count_tris(o) for o in objs_b):,} instanced tris")

    # Offset Showcase B cleanly in .blend so both corridors can be inspected in Blender without overlapping
    for o in objs_b:
        o.location.y += 140.0
    save_blend(BLEND_DIR / "sanya_showcase_v3.blend")
    for o in objs_b:
        o.location.y -= 140.0

    # Render Eye-Level + Elevated + Pure White Clay 4-panel verification sheets for BOTH Showcases!
    configure_cycles(960, 540, samples=14)
    setup_tropical_world("tropical_sunny", sun_elev_deg=36, sun_az_deg=134, sun_energy=4.4)

    clay_mat = bpy.data.materials.new("V3_ShowcaseClay")
    clay_mat.use_nodes = True
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.78, 0.78, 0.78, 1.0)
    clay_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    def render_sheet(show_col, hide_col, views, out_filename):
        show_col.hide_render = False
        hide_col.hide_render = True
        panels = []
        for idx, (lbl, pos, tgt, lens, is_clay) in enumerate(views):
            bpy.context.scene.view_layers[0].material_override = clay_mat if is_clay else None
            set_camera(pos, tgt, lens=lens)
            p = f"/tmp/sc_{out_filename}_{idx}.png"
            bpy.context.scene.render.filepath = p
            bpy.ops.render.render(write_still=True)
            panels.append((lbl, p))
        canvas = Image.new("RGB", (1920, 1128), (16, 20, 26))
        draw = ImageDraw.Draw(canvas)
        coords = [(0, 24), (960, 24), (0, 588), (960, 588)]
        for (lbl, pth), (x, y) in zip(panels, coords):
            im = Image.open(pth).convert("RGB").resize((960, 540))
            canvas.paste(im, (x, y))
            draw.rectangle([x, y - 24, x + 960, y], fill=(22, 28, 36))
            draw.text((x + 12, y - 18), lbl, fill=(240, 244, 248))
        out_p = RENDERS_DIR / out_filename
        canvas.save(out_p)
        print(f"[DONE] Saved Showcase QA sheet -> {out_p}")

    render_sheet(
        col_a, col_b,
        [
            ("A1. Coconut Dream Boardwalk & Pavilion — Eye-Level PBR", (-34.0, -13.8, 2.3), (12.0, -2.5, 4.0), 28.0, False),
            ("A2. Sanya Bay Blvd + Resort Skyline — Eye-Level PBR",    (-58.0, 11.5, 2.6),  (16.0, 26.0, 8.5), 28.0, False),
            ("A3. Coconut Corridor Continuous Cross-Section — Aerial", (-72.0, -48.0, 34.0),(6.0, 12.0, 4.0),  30.0, False),
            ("A4. Coconut Corridor — Pure White Clay Verification",    (-34.0, -13.8, 2.3), (12.0, -2.5, 4.0), 28.0, True),
        ],
        "v3_showcase_a_coconut.png",
    )

    render_sheet(
        col_b, col_a,
        [
            ("B1. Jiefang Road Qilou & Shops — Eye-Level Street PBR",  (-54.0, -1.8, 2.2),  (18.0, 6.5, 5.5),  28.0, False),
            ("B2. Old Town Sidewalk, Hydrant, Tree Pits & Alley PBR",  (28.0, 10.6, 2.0),   (-14.0, 14.5, 4.2),28.0, False),
            ("B3. Jiefang Old Town Continuous Block — Elevated View",  (-62.0, -26.0, 26.0),(12.0, 10.0, 5.0), 28.0, False),
            ("B4. Jiefang Road — Pure White Clay Verification",        (-54.0, -1.8, 2.2),  (18.0, 6.5, 5.5),  28.0, True),
        ],
        "v3_showcase_b_jiefang.png",
    )


if __name__ == "__main__":
    main()
