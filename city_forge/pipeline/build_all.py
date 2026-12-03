#!/usr/bin/env python3
"""
CITY FORGE — Master End-to-End Sanya Asset Factory & Scene Assembly Pipeline (Blender 4.2 LTS).

Run via:
  /home/antigravity/tools/blender --background --python city_forge/pipeline/build_all.py
"""
import json
import math
import os
import random
import sys
from pathlib import Path

# Ensure repo root is on sys.path inside Blender's bundled Python
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import bpy
from mathutils import Vector

from city_forge.config import BLEND_DIR, DATA_PROC, GLB_DIR, WORLD_SANYA
from city_forge.materials import build_core_material_library
from city_forge.nature.vegetation import (
    build_coconut_palm,
    build_banyan_tree,
    build_bougainvillea_shrub,
    build_coastal_boulder,
)
from city_forge.street.furniture import (
    build_coastal_streetlight,
    build_bus_shelter,
    build_traffic_signal,
    build_beach_pavilion,
    build_coastal_bench,
    build_road_guardrail,
    build_road_network_mesh,
)
from city_forge.buildings.landmarks import (
    build_phoenix_island_complex,
    build_marine_arch_bridge,
    build_jiefang_qilou_hero,
)
from city_forge.buildings.generator import build_chunk_buildings_object
from city_forge.terrain.terrain_builder import build_core_and_macro_terrain


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_make_collection(name: str, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_only(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def count_tris(obj) -> int:
    if obj.type != "MESH" or not obj.data:
        return 0
    return sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)


def export_objects_glb(objs, out_path: Path):
    """Export specific Blender objects cleanly to glTF 2.0 binary (.glb) with embedded PBR textures."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_viewport = False
        o.hide_render = False
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_image_quality=82,
        export_yup=True,
    )


def save_blend(out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path), compress=True)


def build_flora_library(registry: list):
    print("\n=== [1/5] Building 3D Tropical Flora Library (LOD0 / LOD1 / LOD2) ===")
    clear_scene()
    mats = build_core_material_library()
    col_lod0 = get_or_make_collection("Flora_LOD0")
    col_lod1 = get_or_make_collection("Flora_LOD1")
    col_lod2 = get_or_make_collection("Flora_LOD2")

    specs = [
        ("sanya_coconut_tall",   lambda lod: build_coconut_palm(f"CoconutPalm_Tall_LOD{lod}", mats, "tall_curved", lod=lod, seed=11), (0, 0, 0)),
        ("sanya_coconut_mid",    lambda lod: build_coconut_palm(f"CoconutPalm_Mid_LOD{lod}", mats, "medium_upright", lod=lod, seed=22), (8, 0, 0)),
        ("sanya_coconut_young",  lambda lod: build_coconut_palm(f"CoconutPalm_Young_LOD{lod}", mats, "young_low", lod=lod, seed=33), (15, 0, 0)),
        ("sanya_banyan_tree",    lambda lod: build_banyan_tree(f"BanyanTree_LOD{lod}", mats, lod=lod, seed=44), (24, 0, 0)),
        ("sanya_bougainvillea",  lambda lod: build_bougainvillea_shrub(f"BougainvilleaShrub_LOD{lod}", mats, lod=lod, seed=55), (32, 0, 0)),
        ("sanya_coastal_boulder",lambda lod: build_coastal_boulder(f"CoastalBoulder_LOD{lod}", mats, radius=1.6, seed=66), (37, 0, 0)),
    ]

    for asset_id, builder, (sx, sy, sz) in specs:
        lod_tris = {}
        lod_files = {}
        for lod, col in [(0, col_lod0), (1, col_lod1), (2, col_lod2)]:
            if asset_id == "sanya_coastal_boulder" and lod > 0:
                continue
            obj = builder(lod)
            link_only(obj, col)
            # Export at origin for clean GPU instancing!
            glb_path = GLB_DIR / "assets" / f"{asset_id}_lod{lod}.glb"
            export_objects_glb([obj], glb_path)
            lod_tris[f"lod{lod}"] = count_tris(obj)
            lod_files[f"lod{lod}"] = str(glb_path.relative_to(REPO_ROOT))
            # Offset in .blend library for clear artist inspection
            obj.location = Vector((sx, sy + lod * 12.0, sz))
        registry.append({
            "asset_id": asset_id,
            "category": "tropical_flora",
            "source": "CITY FORGE Procedural 3D Botanical Generator (Blender 4.2)",
            "license": "MIT (Geometry) + CC0 1.0 (Poly Haven Bark/Rock PBR)",
            "instanced": True,
            "triangles": lod_tris,
            "glb": lod_files,
            "blend_source": "assets/blend/sanya_flora_library.blend",
        })
        print(f"  [Flora] {asset_id}: tris={lod_tris}")

    save_blend(BLEND_DIR / "sanya_flora_library.blend")


def build_street_kit(registry: list):
    print("\n=== [2/5] Building Modular Sanya Street Kit ===")
    clear_scene()
    mats = build_core_material_library()
    col = get_or_make_collection("StreetKit_LOD0")

    specs = [
        ("sanya_streetlight_twin", lambda: build_coastal_streetlight("Sanya_Streetlight_Twin", mats, twin_arm=True), (0, 0, 0)),
        ("sanya_bus_shelter",      lambda: build_bus_shelter("Sanya_BusShelter", mats), (8, 0, 0)),
        ("sanya_traffic_signal",   lambda: build_traffic_signal("Sanya_TrafficSignal", mats), (16, 0, 0)),
        ("sanya_beach_pavilion",   lambda: build_beach_pavilion("Sanya_BeachPavilion", mats), (25, 0, 0)),
        ("sanya_coastal_bench",    lambda: build_coastal_bench("Sanya_CoastalBench", mats), (33, 0, 0)),
        ("sanya_road_guardrail",   lambda: build_road_guardrail("Sanya_RoadGuardrail", mats), (38, 0, 0)),
    ]

    for asset_id, builder, (sx, sy, sz) in specs:
        obj = builder()
        link_only(obj, col)
        glb_path = GLB_DIR / "assets" / f"{asset_id}_lod0.glb"
        export_objects_glb([obj], glb_path)
        tris = count_tris(obj)
        obj.location = Vector((sx, sy, sz))
        registry.append({
            "asset_id": asset_id,
            "category": "street_furniture",
            "source": "CITY FORGE Modular Street Kit (Blender 4.2)",
            "license": "MIT (Geometry) + CC0 1.0 (Poly Haven Wood/Stone PBR)",
            "instanced": True,
            "triangles": {"lod0": tris},
            "glb": {"lod0": str(glb_path.relative_to(REPO_ROOT))},
            "blend_source": "assets/blend/sanya_street_kit.blend",
        })
        print(f"  [Street] {asset_id}: tris={tris}")

    save_blend(BLEND_DIR / "sanya_street_kit.blend")


def build_landmarks(fused: dict, registry: list):
    print("\n=== [3/5] Building Handcrafted Sanya Hero Landmarks ===")
    clear_scene()
    mats = build_core_material_library()
    col_pi = get_or_make_collection("Landmark_PhoenixIsland")
    col_br = get_or_make_collection("Landmark_Bridges")
    col_jf = get_or_make_collection("Landmark_JiefangQilou")

    # 1. Phoenix Island 5 MAD Towers + Cruise Terminal (LOD0 & LOD1)
    pi_objs_lod0 = build_phoenix_island_complex(mats, lod=0)
    for o in pi_objs_lod0:
        link_only(o, col_pi)
    export_objects_glb(pi_objs_lod0, GLB_DIR / "landmarks" / "phoenix_island_towers_lod0.glb")
    tris_pi0 = sum(count_tris(o) for o in pi_objs_lod0)

    pi_objs_lod1 = build_phoenix_island_complex(mats, lod=1)
    for o in pi_objs_lod1:
        link_only(o, col_pi)
    export_objects_glb(pi_objs_lod1, GLB_DIR / "landmarks" / "phoenix_island_towers_lod1.glb")
    tris_pi1 = sum(count_tris(o) for o in pi_objs_lod1)
    for o in pi_objs_lod1:
        bpy.data.objects.remove(o, do_unlink=True)

    registry.append({
        "asset_id": "sanya_landmark_phoenix_island",
        "name_zh": "凤凰岛五栋标志性异形建筑群与邮轮码头",
        "category": "hero_landmark",
        "coordinates_wgs84": [109.4898, 18.2416],
        "height_provenance": "verified_architectural_spec (99.8m, 28F, MAD Architects)",
        "source": "CITY FORGE Handcrafted Landmark (Blender 4.2)",
        "license": "MIT",
        "triangles": {"lod0": tris_pi0, "lod1": tris_pi1},
        "glb": {
            "lod0": "assets/glb/landmarks/phoenix_island_towers_lod0.glb",
            "lod1": "assets/glb/landmarks/phoenix_island_towers_lod1.glb",
        },
        "blend_source": "assets/blend/sanya_landmarks.blend",
    })
    print(f"  [Landmark] Phoenix Island 5 Towers + Terminal: LOD0={tris_pi0} tris, LOD1={tris_pi1} tris")

    # 2. Phoenix Island Bridge (exact OSM bridge endpoints: SW Phoenix NE tip -> Bridgehead Park)
    # Real OSM way/145743176 runs approx from (-330, 112) to (-35, 372)
    pi_bridge = build_marine_arch_bridge(
        "Landmark_PhoenixIslandBridge",
        p_start=Vector((-335.0, 110.0, 2.4)),
        p_end=Vector((-32.0, 374.0, 2.4)),
        mats=mats,
        width=15.0,
        deck_clear_z=11.0,
        arch_height=26.0,
        n_spans=3,
        is_phoenix_bridge=True,
    )
    link_only(pi_bridge, col_br)
    export_objects_glb([pi_bridge], GLB_DIR / "landmarks" / "phoenix_island_bridge_lod0.glb")
    registry.append({
        "asset_id": "sanya_landmark_phoenix_bridge",
        "name_zh": "凤凰岛大桥（三亚湾大桥）",
        "category": "hero_landmark",
        "coordinates_wgs84": [109.4953, 18.2462],
        "osm_ref": "way/145743176",
        "source": "CITY FORGE Handcrafted Marine Arch Bridge",
        "license": "MIT",
        "triangles": {"lod0": count_tris(pi_bridge)},
        "glb": {"lod0": "assets/glb/landmarks/phoenix_island_bridge_lod0.glb"},
        "blend_source": "assets/blend/sanya_landmarks.blend",
    })
    print(f"  [Landmark] Phoenix Island Bridge: {count_tris(pi_bridge)} tris")

    # 3. Sanya River Typical Bridge (spanning Sanya River mouth near 109.5030E, 18.2395N)
    river_bridge = build_marine_arch_bridge(
        "Landmark_SanyaRiverBridge",
        p_start=Vector((525.0, -455.0, 2.4)),
        p_end=Vector((695.0, -515.0, 2.4)),
        mats=mats,
        width=16.5,
        deck_clear_z=8.0,
        arch_height=8.0,
        n_spans=3,
        is_phoenix_bridge=False,
    )
    link_only(river_bridge, col_br)
    export_objects_glb([river_bridge], GLB_DIR / "landmarks" / "sanya_river_bridge_lod0.glb")
    registry.append({
        "asset_id": "sanya_landmark_sanya_river_bridge",
        "name_zh": "三亚河入海口典型拱桥",
        "category": "hero_landmark",
        "coordinates_wgs84": [109.5028, 18.2396],
        "source": "CITY FORGE Handcrafted Waterfront Arch Bridge",
        "license": "MIT",
        "triangles": {"lod0": count_tris(river_bridge)},
        "glb": {"lod0": "assets/glb/landmarks/sanya_river_bridge_lod0.glb"},
        "blend_source": "assets/blend/sanya_landmarks.blend",
    })
    print(f"  [Landmark] Sanya River Bridge: {count_tris(river_bridge)} tris")

    # 4. Hero Jiefang Road Qilou Shophouse Block (placed right on real Jiefang Rd South!)
    qilou_hero = build_jiefang_qilou_hero("Landmark_JiefangRd_QilouShophouse", mats, length=34.0, depth=14.0, floors=5)
    # Place along real Jiefang Rd orientation (~NW-SE) at ENU (435, -45)
    qilou_hero.location = Vector((438.0, -48.0, 2.1))
    qilou_hero.rotation_euler = (0.0, 0.0, math.radians(-112.0))
    link_only(qilou_hero, col_jf)
    export_objects_glb([qilou_hero], GLB_DIR / "landmarks" / "jiefang_qilou_hero_lod0.glb")
    registry.append({
        "asset_id": "sanya_landmark_jiefang_qilou",
        "name_zh": "解放路典型骑楼临街商业建筑",
        "category": "hero_landmark",
        "coordinates_wgs84": [109.5011, 18.2435],
        "source": "CITY FORGE Handcrafted Jiefang Qilou Shophouse",
        "license": "MIT",
        "triangles": {"lod0": count_tris(qilou_hero)},
        "glb": {"lod0": "assets/glb/landmarks/jiefang_qilou_hero_lod0.glb"},
        "blend_source": "assets/blend/sanya_landmarks.blend",
    })
    print(f"  [Landmark] Jiefang Rd Qilou Shophouse: {count_tris(qilou_hero)} tris")

    save_blend(BLEND_DIR / "sanya_landmarks.blend")


def generate_instanced_placements(fused: dict, tmodel):
    """
    Generate geographically-grounded GPU instancing placements for:
      - Coconut palms (3 growth variants) along Coconut Dream Corridor beach park, Phoenix Island, and Sanya Bay Rd
      - Tropical Banyans along Bridgehead Park, Jiefang Rd parks, and Sanya River promenade
      - Bougainvillea flowering shrubs along medians, parks, and beach promenade
      - Coastal reef boulders along Phoenix Island seawall & shoreline
      - Modular streetlamps, bus shelters, traffic signals, beach pavilions, coastal benches along real OSM roads!
    """
    rng = random.Random(202612)
    instances = {
        "sanya_coconut_tall": [],
        "sanya_coconut_mid": [],
        "sanya_coconut_young": [],
        "sanya_banyan_tree": [],
        "sanya_bougainvillea": [],
        "sanya_coastal_boulder": [],
        "sanya_streetlight_twin": [],
        "sanya_bus_shelter": [],
        "sanya_traffic_signal": [],
        "sanya_beach_pavilion": [],
        "sanya_coastal_bench": [],
        "sanya_road_guardrail": [],
    }

    def add_inst(key, east, north, z, yaw_rad, scale=1.0):
        # Convert Blender ENU (East, North, Up) -> glTF Three.js (East, Up, -North)
        instances[key].append({
            "pos_gltf": [round(east, 2), round(z, 2), round(-north, 2)],
            "rot_y": round(yaw_rad, 3),
            "scale": round(scale, 3),
        })

    # 1. Coconut Dream Corridor (椰梦长廊) & Sanya Bay Beachfront Palm Groves + Boardwalk Facilities!
    # Sample along real Sanya Bay shoreline from north=+740m down to -360m
    for idx, north in enumerate(range(-340, 740, 14)):
        shore_x = tmodel._shore_east_at_north(float(north))
        # Beachside dense natural coconut palm belt (3 staggered rows from beach edge to Sanya Bay Rd)
        for row_idx, d_inland in enumerate([8.0, 22.0, 38.0]):
            e = shore_x + d_inland + rng.uniform(-4.5, 4.5)
            n = north + rng.uniform(-5.0, 5.0)
            z = tmodel.sample_urban_ground(e, n)
            if z < 0.8:
                continue
            r = rng.random()
            variant = "sanya_coconut_tall" if r < 0.50 else ("sanya_coconut_mid" if r < 0.82 else "sanya_coconut_young")
            # Lean slightly seaward (~SW = -135 deg) like real Sanya Bay trade-wind palms!
            yaw = math.radians(-135 + rng.uniform(-55, 55))
            add_inst(variant, e, n, z - 0.15, yaw, rng.uniform(0.84, 1.18))

        # Bougainvillea flowering shrubs nestled along the coastal promenade garden
        if idx % 2 == 0:
            e = shore_x + 30.0 + rng.uniform(-6, 6)
            n = north + rng.uniform(-4, 4)
            z = tmodel.sample_urban_ground(e, n)
            if z > 1.2:
                add_inst("sanya_bougainvillea", e, n, z - 0.05, rng.uniform(0, 6.28), rng.uniform(0.85, 1.35))

        # Beach viewing pavilions (椰梦长廊观海亭) every ~140m along the waterfront promenade!
        if idx % 10 == 3 and north > -180:
            e = shore_x + 14.0
            z = tmodel.sample_urban_ground(e, float(north))
            add_inst("sanya_beach_pavilion", e, float(north), z - 0.05, math.radians(-35), 1.0)

        # Coastal granite-teak benches facing the ocean every ~42m
        if idx % 3 == 1 and north > -220:
            e = shore_x + 16.5
            z = tmodel.sample_urban_ground(e, float(north))
            add_inst("sanya_coastal_bench", e, float(north), z, math.radians(-35), 1.0)

        # Coastal reef boulders clustered naturally along bridgehead & south rocky edge
        if north < -160 and idx % 2 == 0:
            e = shore_x - 8.0 + rng.uniform(-5, 5)
            z = tmodel.sample_urban_ground(e, float(north))
            add_inst("sanya_coastal_boulder", e, float(north), max(0.0, z - 0.3), rng.uniform(0, 6.28), rng.uniform(0.8, 1.8))

    # 2. Phoenix Island Lush Resort Palm Groves & Coastal Boulders!
    for t_i in range(42):
        u = t_i / 41.0
        # Along Phoenix Island's SW-NE spine (-1040,-400) -> (-420,-20)
        cx = -1040 + u * 620
        cy = -400 + u * 380
        for side in (-1.0, 1.0):
            lat = side * rng.uniform(44.0, 92.0)
            # Perpendicular to SW-NE spine (~32 deg)
            e = cx - math.sin(math.radians(32)) * lat + rng.uniform(-8, 8)
            n = cy + math.cos(math.radians(32)) * lat + rng.uniform(-8, 8)
            if tmodel.phoenix_poly is not None:
                from shapely.geometry import Point
                if not tmodel.phoenix_poly.contains(Point(e, n)):
                    continue
            variant = "sanya_coconut_tall" if rng.random() < 0.6 else "sanya_coconut_mid"
            add_inst(variant, e, n, 2.35, rng.uniform(0, 6.28), rng.uniform(0.88, 1.15))
            if t_i % 3 == 0:
                add_inst("sanya_bougainvillea", e + 3.0, n - 2.0, 2.40, rng.uniform(0, 6.28), rng.uniform(0.9, 1.25))

    # 3. Tropical Banyans in Bridgehead Park & along Sanya River Waterfront!
    banyan_spots = [
        (55, 290), (85, 210), (110, 120), (135, 30), (165, -80),
        (195, -190), (240, -290), (495, -390), (540, -320), (590, -210),
        (360, 420), (280, 510), (120, 450), (-80, 490), (-210, 580),
    ]
    for e, n in banyan_spots:
        z = tmodel.sample_urban_ground(float(e), float(n))
        if z > 1.0:
            add_inst("sanya_banyan_tree", float(e), float(n), z - 0.1, rng.uniform(0, 6.28), rng.uniform(0.88, 1.22))

    # 4. Auto-place Streetlamps, Bus Shelters, Traffic Signals & Guardrails along REAL OSM Roads!
    placed_lamps = []
    bus_count = 0
    sig_count = 0
    for r in fused["roads"]:
        if r.get("is_bridge"):
            continue
        hw = r.get("highway", "")
        if hw not in ("trunk", "primary", "secondary", "tertiary"):
            continue
        pts = r["points_enu"]
        half_w = float(r["width_m"]) * 0.5
        accum = 0.0
        for i in range(len(pts) - 1):
            p0 = Vector((pts[i][0], pts[i][1]))
            p1 = Vector((pts[i + 1][0], pts[i + 1][1]))
            seg = p1 - p0
            slen = seg.length
            if slen < 4.0:
                continue
            fwd = seg / slen
            right = Vector((fwd.y, -fwd.x))
            yaw = math.atan2(fwd.y, fwd.x)

            # Place coastal streetlights every ~34m along sidewalk edge
            dist = 10.0
            while dist < slen:
                pt = p0 + fwd * dist
                side_pt = pt + right * (half_w + 1.1)
                if all((side_pt.x - lx) ** 2 + (side_pt.y - ly) ** 2 > 22.0 ** 2 for lx, ly in placed_lamps):
                    z = tmodel.sample_urban_ground(side_pt.x, side_pt.y)
                    if z > 1.2:
                        add_inst("sanya_streetlight_twin", side_pt.x, side_pt.y, z + 0.14, yaw, 1.0)
                        placed_lamps.append((side_pt.x, side_pt.y))
                dist += 34.0

            # Bus shelters on major boulevards (Sanya Bay Rd / Jiefang Rd / Shengli Rd)
            if hw in ("primary", "secondary") and slen > 32.0 and bus_count < 16 and (i % 4 == 1):
                bp = p0 + fwd * (slen * 0.5) + right * (half_w + 2.2)
                z = tmodel.sample_urban_ground(bp.x, bp.y)
                if z > 1.3:
                    add_inst("sanya_bus_shelter", bp.x, bp.y, z + 0.16, yaw, 1.0)
                    bus_count += 1

            # Traffic signal gantries at major arterial junctions
            if hw in ("primary", "secondary") and slen > 25.0 and sig_count < 14 and (i % 5 == 0):
                sp = p0 + fwd * 5.0 + right * (half_w + 1.4)
                z = tmodel.sample_urban_ground(sp.x, sp.y)
                if z > 1.3:
                    add_inst("sanya_traffic_signal", sp.x, sp.y, z + 0.14, yaw + math.pi * 0.5, 1.0)
                    sig_count += 1

            # Municipal guardrails along primary road sidewalk edge
            if hw == "primary" and slen > 20.0 and (i % 3 == 0):
                for g_step in range(3):
                    gp = p0 + fwd * (10.0 + g_step * 3.1) + right * (half_w + 0.25)
                    z = tmodel.sample_urban_ground(gp.x, gp.y)
                    if z > 1.3:
                        add_inst("sanya_road_guardrail", gp.x, gp.y, z + 0.16, yaw, 1.0)

    inst_path = WORLD_SANYA / "instances" / "instanced_props.json"
    inst_path.parent.mkdir(parents=True, exist_ok=True)
    with open(inst_path, "w", encoding="utf-8") as f:
        json.dump(instances, f, indent=2)
    counts = {k: len(v) for k, v in instances.items()}
    print(f"  [Instances] Saved {sum(counts.values())} GPU-instanced placements: {counts}")
    return instances


def build_terrain_roads_and_chunks(fused: dict, registry: list):
    print("\n=== [4/5] Building Real GIS Terrain, Roads & 250m Spatial Building Chunks ===")
    clear_scene()
    mats = build_core_material_library()

    col_terrain = get_or_make_collection("Sanya_Terrain")
    col_roads = get_or_make_collection("Sanya_Roads")
    col_chunks = get_or_make_collection("Sanya_BuildingChunks_LOD0")
    col_landmarks = get_or_make_collection("Sanya_Landmarks")

    # 1. Terrain (Core + Phoenix Island Platform + Luhuitou Macro Backdrop)
    terrain_objs, tmodel = build_core_and_macro_terrain(fused, mats)
    for o in terrain_objs:
        link_only(o, col_terrain)

    terrain_dir = GLB_DIR / "terrain"
    export_objects_glb([terrain_objs[0]], terrain_dir / "sanya_terrain_core.glb")
    if len(terrain_objs) > 1:
        export_objects_glb([terrain_objs[1]], terrain_dir / "sanya_phoenix_platform.glb")
    if len(terrain_objs) > 2:
        export_objects_glb([terrain_objs[2]], terrain_dir / "sanya_terrain_macro.glb")
    print(f"  [Terrain] Exported {len(terrain_objs)} terrain meshes (tris={[count_tris(o) for o in terrain_objs]})")

    # 2. Road Network (Asphalt + Curbs + Sidewalks + Centerlines + Crosswalks)
    roads_obj = build_road_network_mesh("Sanya_RoadNetwork", fused["roads"], mats, elev_fn=tmodel.sample_urban_ground)
    link_only(roads_obj, col_roads)
    export_objects_glb([roads_obj], terrain_dir / "sanya_roads.glb")
    print(f"  [Roads] Exported Sanya_RoadNetwork: {count_tris(roads_obj)} tris")

    # 3. Spatial 250m Building Chunks (LOD0 + LOD1 + LOD2 + separate Collision Mesh!)
    by_chunk = {}
    for b in fused["buildings"]:
        if b["typology"] == "landmark_override":
            continue
        by_chunk.setdefault(b["chunk_id"], []).append(b)

    chunk_index_path = WORLD_SANYA / "chunks" / "chunk_index.json"
    with open(chunk_index_path, "r", encoding="utf-8") as f:
        chunk_index = json.load(f)
    chunk_meta_by_id = {c["chunk_id"]: c for c in chunk_index["chunks"]}

    total_b_tris_lod0 = 0
    exported_chunks = 0
    for cid, b_list in sorted(by_chunk.items()):
        cmeta = chunk_meta_by_id.get(cid)
        if not cmeta:
            continue
        cx_i, cz_i = cmeta["cx"], cmeta["cz"]
        # Center of chunk in Blender ENU (East = (cx+0.5)*250, North = -(cz+0.5)*250)
        center_enu = Vector(((cx_i + 0.5) * 250.0, -(cz_i + 0.5) * 250.0, 0.0))

        # LOD0
        obj0 = build_chunk_buildings_object(cid, b_list, mats, lod=0, chunk_center=center_enu)
        if not obj0:
            continue
        link_only(obj0, col_chunks)
        p0 = GLB_DIR / "chunks" / f"{cid}_lod0.glb"
        export_objects_glb([obj0], p0)
        t0 = count_tris(obj0)
        total_b_tris_lod0 += t0

        # LOD1
        obj1 = build_chunk_buildings_object(cid, b_list, mats, lod=1, chunk_center=center_enu)
        p1 = GLB_DIR / "chunks" / f"{cid}_lod1.glb"
        t1 = 0
        if obj1:
            link_only(obj1, col_chunks)
            export_objects_glb([obj1], p1)
            t1 = count_tris(obj1)
            bpy.data.objects.remove(obj1, do_unlink=True)

        # LOD2
        obj2 = build_chunk_buildings_object(cid, b_list, mats, lod=2, chunk_center=center_enu)
        p2 = GLB_DIR / "chunks" / f"{cid}_lod2.glb"
        t2 = 0
        if obj2:
            link_only(obj2, col_chunks)
            export_objects_glb([obj2], p2)
            t2 = count_tris(obj2)
            bpy.data.objects.remove(obj2, do_unlink=True)

        # Independent Collision Hull
        objc = build_chunk_buildings_object(cid, b_list, mats, lod=-1, chunk_center=center_enu)
        pc = GLB_DIR / "collision" / f"{cid}_col.glb"
        tc = 0
        if objc:
            link_only(objc, col_chunks)
            export_objects_glb([objc], pc)
            tc = count_tris(objc)
            bpy.data.objects.remove(objc, do_unlink=True)

        cmeta["glb"] = {
            "lod0": str(p0.relative_to(REPO_ROOT)),
            "lod1": str(p1.relative_to(REPO_ROOT)),
            "lod2": str(p2.relative_to(REPO_ROOT)),
            "collision": str(pc.relative_to(REPO_ROOT)),
        }
        cmeta["triangles"] = {"lod0": t0, "lod1": t1, "lod2": t2, "collision": tc}
        cmeta["center_gltf"] = [round(center_enu.x, 2), 0.0, round(-center_enu.y, 2)]
        exported_chunks += 1

    # Save enriched chunk_index.json
    chunk_index["chunks"] = [c for c in chunk_index["chunks"] if "glb" in c]
    with open(chunk_index_path, "w", encoding="utf-8") as f:
        json.dump(chunk_index, f, indent=2, ensure_ascii=False)
    print(f"  [Chunks] Exported {exported_chunks} spatial building chunks (LOD0+LOD1+LOD2+Collision). Total LOD0 tris={total_b_tris_lod0:,}")

    # 4. Generate GPU-instanced placements JSON
    generate_instanced_placements(fused, tmodel)

    # 5. Also link hero landmarks into master showcase .blend so artists can open ONE complete editable scene!
    for o in build_phoenix_island_complex(mats, lod=0):
        link_only(o, col_landmarks)
    link_only(
        build_marine_arch_bridge(
            "Landmark_PhoenixIslandBridge",
            Vector((-335.0, 110.0, 2.4)), Vector((-32.0, 374.0, 2.4)),
            mats, width=15.0, deck_clear_z=11.0, arch_height=26.0, n_spans=3, is_phoenix_bridge=True,
        ),
        col_landmarks,
    )
    link_only(
        build_marine_arch_bridge(
            "Landmark_SanyaRiverBridge",
            Vector((525.0, -455.0, 2.4)), Vector((695.0, -515.0, 2.4)),
            mats, width=16.5, deck_clear_z=8.0, arch_height=8.0, n_spans=3, is_phoenix_bridge=False,
        ),
        col_landmarks,
    )
    qh = build_jiefang_qilou_hero("Landmark_JiefangRd_QilouShophouse", mats, length=34.0, depth=14.0, floors=5)
    qh.location = Vector((438.0, -48.0, 2.1))
    qh.rotation_euler = (0.0, 0.0, math.radians(-112.0))
    link_only(qh, col_landmarks)

    # Add preview water plane for Cycles renders in master .blend
    bpy.ops.mesh.primitive_plane_add(size=6500, location=(-200, -300, 0.0))
    water = bpy.context.active_object
    water.name = "Sanya_Ocean_PreviewPlane"
    water.data.materials.append(mats["sanya_ocean"])
    link_only(water, col_terrain)

    save_blend(BLEND_DIR / "sanya_showcase_master.blend")
    print("  [Master] Saved editable Blender 4.2 master scene -> assets/blend/sanya_showcase_master.blend")


def main():
    with open(DATA_PROC / "sanya_fused.json", "r", encoding="utf-8") as f:
        fused = json.load(f)

    registry = []
    build_flora_library(registry)
    build_street_kit(registry)
    build_landmarks(fused, registry)
    build_terrain_roads_and_chunks(fused, registry)

    print("\n=== [5/5] Writing Reusable Asset Registry ===")
    reg_path = WORLD_SANYA / "registry" / "asset_registry.json"
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    reg_doc = {
        "schema_version": "1.0.0",
        "city_id": "sanya",
        "generator": "CITY FORGE (Blender 4.2.23 LTS)",
        "total_registered_assets": len(registry),
        "assets": registry,
    }
    with open(reg_path, "w", encoding="utf-8") as f:
        json.dump(reg_doc, f, indent=2, ensure_ascii=False)
    print(f"[DONE] CITY FORGE build complete! Registry saved to {reg_path}")


if __name__ == "__main__":
    main()
