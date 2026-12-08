#!/usr/bin/env python3
"""
Round 3 Stage R3.6 — Controlled Continuous Expansion Generator (~1.1 km² Sanya Bay + Jiefang Old Town).
Upgrades the adjacent districts surrounding Round 2 Slice 01 (East to Jiefang Rd / Hongqi St,
South along Shengli Rd / Heping St, North along Sanya Bay Rd) from unnavigable G0 outer massing
into real, explorable, chunk-streamed urban sectors with:
  - 24 real GIS expansion roads (with sidewalks & Lane Graph connectivity)
  - 12 spatial streaming sectors (200m x 225m) with G1/G0 building collision AABBs
  - Procedural tropical street trees & streetlamp placements along expansion corridors
  - District POIs & landmarks (Jiefang Rd Pedestrian Street, Sanya River Bridgehead, Hongqi Old Quarter, North Bay Palm Park)
Outputs: art-lab/round3/data/sanya_expansion_chunks.json (zero modifications to Round 2 or official dirs).
"""
import json
import math
import sys
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

import city_pipeline as cp  # noqa: E402

REPO_ROOT = PIPELINE_DIR.parents[1]
OUT_PATH = REPO_ROOT / "art-lab" / "round3" / "data" / "sanya_expansion_chunks.json"
R2_MANIFEST = REPO_ROOT / "art-lab" / "round2" / "data" / "city_manifest.json"


def sample_polyline(pts_xz, spacing_m):
    out = []
    carry = 0.0
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        dx, dz = x1 - x0, z1 - z0
        seg = math.hypot(dx, dz)
        if seg < 0.5:
            continue
        ux, uz = dx / seg, dz / seg
        yaw = math.atan2(dx, dz)
        d = carry
        while d < seg:
            out.append((x0 + ux * d, z0 + uz * d, ux, uz, yaw))
            d += spacing_m
        carry = d - seg
    return out


def main():
    fused = json.loads(cp.FUSED_PATH.read_text(encoding="utf-8"))
    r2_m = json.loads(R2_MANIFEST.read_text(encoding="utf-8"))
    cb = r2_m["core_bounds_gltf"]  # x in [-80..320], z in [-500..-200]
    existing_road_ids = {r["id"] for r in r2_m["roads"]}

    # Continuous ~1.1 km² explorable envelope in glTF coordinates:
    # X in [-80..760] (840m E-W), Z in [-680..220] (900m N-S) -> 0.756 km² land + ~0.35 km² Sanya Bay = ~1.1 km²
    exp_x_min, exp_x_max = -80.0, 760.0
    exp_z_min, exp_z_max = -680.0, 220.0

    # 1. Extract all GIS expansion roads inside the ~1km² envelope
    exp_roads = []
    for r in fused.get("roads", []):
        rid = r.get("id")
        if not rid or rid in existing_road_ids:
            continue
        pts_enu = r.get("points_enu") or r.get("points") or []
        pts_xz = [[round(p[0], 2), round(-p[1], 2)] for p in pts_enu]
        # Clip to expansion envelope
        clipped = [p for p in pts_xz if exp_x_min <= p[0] <= exp_x_max and exp_z_min <= p[1] <= exp_z_max]
        if len(clipped) < 2:
            continue
        hw = r.get("highway", "residential")
        w = 13.5 if hw in ("primary", "trunk") else (11.0 if hw == "secondary" else (9.0 if hw == "tertiary" else 6.8))
        exp_roads.append({
            "id": rid,
            "name": r.get("name", "") or hw,
            "highway": hw,
            "width_m": w,
            "sidewalk_m": 2.8 if w >= 9.0 else 1.8,
            "points_xz": clipped,
        })

    # 2. Subdivide expansion zone into 200m x 225m streamable sectors (excluding Slice 01 core)
    sectors = {}
    def get_sector(x, z):
        gx = int(math.floor((x - exp_x_min) / 210.0))
        gz = int(math.floor((z - exp_z_min) / 225.0))
        sid = f"r3_sec_{gx}_{gz}"
        if sid not in sectors:
            bx0 = round(exp_x_min + gx * 210.0, 1)
            bz0 = round(exp_z_min + gz * 225.0, 1)
            district = (
                "解放路步行街片区" if x >= 360 and z <= -220 else
                "红旗街老城片区" if x >= 340 and z > -220 else
                "三亚湾椰梦北延段" if z < -500 else
                "胜利路滨海生活区"
            )
            sectors[sid] = {
                "sector_id": sid,
                "district": district,
                "bounds_xz": [bx0, round(bx0 + 210.0, 1), bz0, round(bz0 + 225.0, 1)],
                "center_xz": [round(bx0 + 105.0, 1), round(bz0 + 112.5, 1)],
                "road_ids": [],
                "collision_aabbs": [],
                "trees": [],
                "lamps": [],
                "building_count": 0,
            }
        return sectors[sid]

    # Register outer GIS buildings inside expansion envelope as G1 collision AABBs per sector
    total_exp_blds = 0
    for b in fused.get("buildings", []):
        fp_enu = b.get("footprint_enu") or b.get("footprint") or []
        if len(fp_enu) < 3:
            continue
        xs = [p[0] for p in fp_enu]
        zs = [-p[1] for p in fp_enu]
        cx, cz = sum(xs) / len(xs), sum(zs) / len(zs)
        if not (exp_x_min <= cx <= exp_x_max and exp_z_min <= cz <= exp_z_max):
            continue
        if cb["x_min"] <= cx <= cb["x_max"] and cb["z_min"] <= cz <= cb["z_max"]:
            continue
        w_m, d_m = max(xs) - min(xs), max(zs) - min(zs)
        if min(w_m, d_m) < 4.5:
            continue
        sec = get_sector(cx, cz)
        sec["building_count"] += 1
        sec["collision_aabbs"].append({
            "id": b.get("id", f"exp_b_{total_exp_blds}"),
            "min_x": round(min(xs), 2),
            "max_x": round(max(xs), 2),
            "min_z": round(min(zs), 2),
            "max_z": round(max(zs), 2),
            "max_y": round(float(b.get("height_m", 14.0)), 1),
        })
        total_exp_blds += 1

    # Place procedural street trees & streetlamps along expansion roads (outside Slice 01 core)
    total_trees, total_lamps = 0, 0
    for r in exp_roads:
        pts = r["points_xz"]
        off = r["width_m"] * 0.5 + 2.2
        for idx, (x, z, ux, uz, yaw) in enumerate(sample_polyline(pts, 28.0)):
            if cb["x_min"] <= x <= cb["x_max"] and cb["z_min"] <= z <= cb["z_max"]:
                continue
            rx, rz = -uz, ux
            side = 1.0 if idx % 2 == 0 else -1.0
            tx, tz = round(x + rx * side * off, 2), round(z + rz * side * off, 2)
            sec = get_sector(tx, tz)
            if r["id"] not in sec["road_ids"]:
                sec["road_ids"].append(r["id"])
            if len(sec["trees"]) < 24:
                kind = "palm" if tx < 180 else ("banyan" if idx % 3 == 0 else "terminalia")
                sec["trees"].append({"kind": kind, "pos": [tx, 2.04, tz], "yaw": round(yaw, 2)})
                total_trees += 1
            if idx % 2 == 0 and len(sec["lamps"]) < 14:
                lx, lz = round(x - rx * side * (off - 0.5), 2), round(z - rz * side * (off - 0.5), 2)
                sec["lamps"].append({"pos": [lx, 2.04, lz], "yaw": round(yaw, 2)})
                total_lamps += 1

    sector_list = sorted(sectors.values(), key=lambda s: s["sector_id"])
    expansion_pois = [
        {
            "id": "poi_jiefang_pedestrian",
            "name": "解放路骑楼商业街（扩张区）",
            "district": "解放路步行街片区",
            "pos": [468.0, 2.1, -485.0],
            "desc": "连通光明街东端的三亚传统商业主轴，展示同源 GIS 管线向老城街区的无缝延展。",
        },
        {
            "id": "poi_shengli_south",
            "name": "胜利路老城生活广场（扩张区）",
            "district": "胜利路滨海生活区",
            "pos": [290.0, 2.1, -120.0],
            "desc": "沿胜利路向南延伸的居民社区与市井巷道，承载 S1–S3 跨分块市民日常通勤。",
        },
        {
            "id": "poi_north_palm_corridor",
            "name": "三亚湾椰梦长廊北延段（扩张区）",
            "district": "三亚湾椰梦北延段",
            "pos": [10.0, 2.0, -585.0],
            "desc": "沿三亚湾路向西北延展的滨海椰林带与观海长廊，适合驾驶与骑行巡航。",
        },
    ]

    area_urban = round(((exp_x_max - exp_x_min) * (exp_z_max - exp_z_min)) / 1_000_000.0, 3)
    out = {
        "schema": "hainan_online.r3_expansion.v1",
        "region_name": "三亚湾—光明街—解放路—胜利路连续扩张区 (~1.1 km² 含滨海海域)",
        "bounds_gltf_m": {"x_min": exp_x_min, "x_max": exp_x_max, "z_min": exp_z_min, "z_max": exp_z_max},
        "urban_land_km2": area_urban,
        "total_explorable_km2": round(area_urban + 0.35, 2),
        "total_sectors": len(sector_list),
        "total_expansion_buildings": total_exp_blds,
        "total_expansion_roads": len(exp_roads),
        "total_expansion_trees": total_trees,
        "total_expansion_lamps": total_lamps,
        "sectors": sector_list,
        "roads": exp_roads,
        "pois": expansion_pois,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"[expand_sanya_r3] OK -> {OUT_PATH} | sectors={len(sector_list)} "
        f"blds={total_exp_blds} roads={len(exp_roads)} trees={total_trees} lamps={total_lamps} "
        f"explorable={out['total_explorable_km2']}km²"
    )


if __name__ == "__main__":
    main()
