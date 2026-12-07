#!/usr/bin/env python3
"""
HAINAN ONLINE — Round 2 Reusable GIS City Generation Pipeline (Stage R2.1).
Reads strictly read-only from:
  - data/processed/sanya_fused.json
  - data/processed/sanya_dem_macro.npz
  - data/processed/sanya_dem_meta.json

Generates single-source-of-truth city chunks, terrain/SDF grids, spatial collision OBBs,
and calibrated Round 2 camera & tour paths:
  - art-lab/round2/data/city_manifest.json
  - art-lab/round2/data/terrain_and_sdf.json
  - art-lab/round2/data/chunks/chunk_{id}.json
  - art-lab/cameras/R2.json

Coordinate convention (Three.js / glTF world meters):
  X = East, Y = Up, Z = -North (origin lon 109.497, lat 18.244).
"""
import hashlib
import json
import math
import struct
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FUSED_PATH = REPO_ROOT / "data" / "processed" / "sanya_fused.json"
DEM_NPZ_PATH = REPO_ROOT / "data" / "processed" / "sanya_dem_macro.npz"
DEM_META_PATH = REPO_ROOT / "data" / "processed" / "sanya_dem_meta.json"

OUT_DATA_DIR = REPO_ROOT / "art-lab" / "round2" / "data"
OUT_CHUNKS_DIR = OUT_DATA_DIR / "chunks"
OUT_CAMERAS = REPO_ROOT / "art-lab" / "cameras" / "R2.json"

# Core 400m x 300m Sanya Bay Vertical Slice bounds in ENU (East, North)
SLICE_E_MIN = -80.0
SLICE_E_MAX = 320.0
SLICE_N_MIN = 200.0
SLICE_N_MAX = 500.0
# In Three.js glTF: X in [-80, 320], Z in [-500, -200]

# Outer urban context ring bounds (for LOD1 / LOD2 continuity)
OUTER_E_MIN = -450.0
OUTER_E_MAX = 850.0
OUTER_N_MIN = -650.0
OUTER_N_MAX = 950.0

STREET_GRADE_Y = 2.0
WATERLINE_Y = 0.0


def det_hash(s: str) -> int:
    return int(hashlib.md5(s.encode("utf-8")).hexdigest()[:8], 16)


def det_rand(seed_str: str):
    state = det_hash(seed_str) or 1

    def nxt() -> float:
        nonlocal state
        state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
        return state / 4294967296.0

    return nxt


def point_in_poly(x: float, y: float, poly: list) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1):
            inside = not inside
    return inside


def poly_area(poly: list) -> float:
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def pca_axes(pts_xz: list):
    n = len(pts_xz)
    cx = sum(p[0] for p in pts_xz) / n
    cz = sum(p[1] for p in pts_xz) / n
    rel = [(p[0] - cx, p[1] - cz) for p in pts_xz]
    cxx = sum(x * x for x, z in rel) / n
    czz = sum(z * z for x, z in rel) / n
    cxz = sum(x * z for x, z in rel) / n
    ang = 0.5 * math.atan2(2.0 * cxz, cxx - czz)
    ca, sa = math.cos(ang), math.sin(ang)
    us = [x * ca + z * sa for x, z in rel]
    vs = [-x * sa + z * ca for x, z in rel]
    major = max(us) - min(us)
    minor = max(vs) - min(vs)
    u_mid = 0.5 * (max(us) + min(us))
    v_mid = 0.5 * (max(vs) + min(vs))
    # Recenter onto OBB center
    ocx = cx + u_mid * ca - v_mid * sa
    ocz = cz + u_mid * sa + v_mid * ca
    return ocx, ocz, major, minor, ang


def dist_point_to_segment(px: float, pz: float, ax: float, az: float, bx: float, bz: float) -> float:
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    qx = ax + t * dx
    qz = az + t * dz
    return math.hypot(px - qx, pz - qz)


def dist_to_polyline(px: float, pz: float, pts_xz: list) -> float:
    best = 1e9
    for i in range(len(pts_xz) - 1):
        d = dist_point_to_segment(px, pz, pts_xz[i][0], pts_xz[i][1], pts_xz[i + 1][0], pts_xz[i + 1][1])
        if d < best:
            best = d
    return best


def read_dem_npz():
    """Read elevation.npy & bounds.npy from NPZ using stdlib only."""
    with zipfile.ZipFile(DEM_NPZ_PATH, "r") as zf:
        def load_npy(name):
            raw = zf.read(name)
            hlen = struct.unpack("<H", raw[8:10])[0]
            hdr = raw[10 : 10 + hlen].decode("latin1")
            payload = raw[10 + hlen :]
            # Parse shape and dtype minimally
            if "<f4" in hdr:
                fmt = "f"
                esize = 4
            elif "<f8" in hdr:
                fmt = "d"
                esize = 8
            else:
                raise ValueError(f"Unsupported npy header: {hdr}")
            count = len(payload) // esize
            vals = struct.unpack("<" + fmt * count, payload)
            return hdr, vals

        e_hdr, elev = load_npy("elevation.npy")
        _, bounds = load_npy("bounds.npy")
    meta = json.loads(DEM_META_PATH.read_text(encoding="utf-8"))
    rows, cols = int(meta["rows"]), int(meta["cols"])
    return rows, cols, meta["bounds_wgs84"], elev


def build_coast_and_terrain(fused: dict):
    """Build smooth unified terrain heightfield & coastline SDF across Sanya Bay + Luhuitou."""
    crs = fused["crs"]
    orig = crs["local_origin_wgs84"]
    lon0, lat0 = float(orig["lon"]), float(orig["lat"])
    m_per_lon = 111320.0 * math.cos(math.radians(lat0))
    m_per_lat = 110574.0

    rows, cols, dem_bounds, dem_vals = read_dem_npz()
    min_lon, min_lat, max_lon, max_lat = dem_bounds

    def sample_dem(east_m: float, north_m: float) -> float:
        lon = lon0 + east_m / m_per_lon
        lat = lat0 + north_m / m_per_lat
        u = (lon - min_lon) / (max_lon - min_lon) * (cols - 1)
        v = (max_lat - lat) / (max_lat - min_lat) * (rows - 1)
        c0 = max(0, min(cols - 2, int(math.floor(u))))
        r0 = max(0, min(rows - 2, int(math.floor(v))))
        fu = max(0.0, min(1.0, u - c0))
        fv = max(0.0, min(1.0, v - r0))
        v00 = dem_vals[r0 * cols + c0]
        v10 = dem_vals[r0 * cols + (c0 + 1)]
        v01 = dem_vals[(r0 + 1) * cols + c0]
        v11 = dem_vals[(r0 + 1) * cols + (c0 + 1)]
        return (v00 * (1 - fu) + v10 * fu) * (1 - fv) + (v01 * (1 - fu) + v11 * fu) * fv

    # Main coastline polyline way/14126980 in glTF XZ (East, -North)
    coast_raw = next(c["points_enu"] for c in fused["coastlines"] if c["osm_id"] == "way/14126980")
    coast_xz = [[round(p[0], 2), round(-p[1], 2)] for p in coast_raw]

    # Simple coastline side test: along Sanya Bay coast near our slice, east of coast is land, west is sea.
    # More generally, sample nearest coastline segment normal/side using polygon test with closed mainland ring.
    # Since way/14126980 goes from NW (-2234, 3209) down SE through (-60, 502) -> (23, 209) -> (451, -1147),
    # close it far east (+3500) to form a valid mainland polygon!
    mainland_poly_xz = coast_xz + [[3500.0, coast_xz[-1][1]], [3500.0, coast_xz[0][1]]]
    pi_ring_xz = [[p[0], -p[1]] for p in fused["phoenix_island"]["ring_enu"]]

    def coast_signed_dist(x: float, z: float) -> float:
        d = dist_to_polyline(x, z, coast_xz)
        on_land = point_in_poly(x, z, mainland_poly_xz)
        return d if on_land else -d

    def smoothstep(e0: float, e1: float, v: float) -> float:
        t = max(0.0, min(1.0, (v - e0) / (e1 - e0 + 1e-9)))
        return t * t * (3.0 - 2.0 * t)

    def terrain_height_at(x: float, z: float) -> float:
        # Keep Phoenix Island footprint clear under its own GLB deck
        dist_pi = math.hypot(x - (-755.5), z - 230.8)
        if dist_pi < 580.0:
            return -4.5
        sdf = coast_signed_dist(x, z)
        north_m = -z
        # Inside core slice & coastal promenade: smooth architectural/beach profile
        if sdf < -42.0:
            return -4.2
        if sdf < 0.0:
            # Shallow seabed rising from -4.2m at -42m offshore to 0.0m at waterline
            t = smoothstep(-42.0, 0.0, sdf)
            return -4.2 * (1.0 - t)
        if sdf < 18.0:
            # Sandy beach rising from 0.0m to +1.35m promenade edge
            t = smoothstep(0.0, 18.0, sdf)
            return 1.35 * t
        if sdf < 32.0:
            # Promenade & green palm belt rising smoothly from +1.35m to +2.0m street grade
            t = smoothstep(18.0, 32.0, sdf)
            return 1.35 + (STREET_GRADE_Y - 1.35) * t

        # Inland urban basin stays flat around +2.0m near core slice; distant Luhuitou mountains rise naturally
        dist_core = max(
            0.0,
            max(SLICE_E_MIN - x, x - SLICE_E_MAX, 0.0),
            max(-SLICE_N_MAX - z, z - (-SLICE_N_MIN), 0.0),
        )
        dem_h = sample_dem(x, north_m)
        if dist_core < 180.0:
            return STREET_GRADE_Y
        mountain_blend = smoothstep(180.0, 520.0, dist_core)
        hill_h = max(STREET_GRADE_Y, (dem_h - 3.0) * 0.85)
        return STREET_GRADE_Y * (1.0 - mountain_blend) + hill_h * mountain_blend

    # Build 2 grids:
    # 1) High-res local core grid covering [-140..380] x [-560..-140] at 4m step (131 x 106)
    core_xs = [-140.0 + i * 4.0 for i in range(131)]
    core_zs = [-560.0 + j * 4.0 for j in range(106)]
    core_h = []
    core_sdf = []
    for z in core_zs:
        rh = []
        rs = []
        for x in core_xs:
            rh.append(round(terrain_height_at(x, z), 3))
            rs.append(round(coast_signed_dist(x, z), 2))
        core_h.append(rh)
        core_sdf.append(rs)

    # 2) Macro basin grid covering [-1500..1100] x [-1100..800] at 40m step (66 x 48)
    macro_xs = [-1500.0 + i * 40.0 for i in range(66)]
    macro_zs = [-1100.0 + j * 40.0 for j in range(48)]
    macro_h = []
    macro_sdf = []
    for z in macro_zs:
        rh = []
        rs = []
        for x in macro_xs:
            rh.append(round(terrain_height_at(x, z), 2))
            rs.append(round(coast_signed_dist(x, z), 1))
        macro_h.append(rh)
        macro_sdf.append(rs)

    return (
        coast_xz,
        coast_signed_dist,
        terrain_height_at,
        {
            "core": {"xs": core_xs, "zs": core_zs, "heights": core_h, "sdf": core_sdf},
            "macro": {"xs": macro_xs, "zs": macro_zs, "heights": macro_h, "sdf": macro_sdf},
        },
    )


def classify_building_archetype(b: dict, coast_dist: float) -> dict:
    typ = b.get("typology", "old_town")
    floors = int(b.get("floors") or 3)
    h = float(b.get("height_m") or 10.0)
    area = float(b.get("area_m2") or 120.0)
    rand = det_rand(b["id"])

    if typ == "commercial_complex" or area > 1400:
        arch = "commercial_podium"
        palette = "warm_coral_plaster"
    elif typ == "public_building":
        arch = "public_civic"
        palette = "coastal_offwhite"
    elif typ == "seaview_apartment" or (h >= 42.0 and coast_dist < 260.0):
        arch = "seaview_tower"
        palette = "coastal_offwhite" if rand() < 0.65 else "cream_stucco"
    elif typ == "tropical_modern" or h >= 22.0:
        arch = "tropical_midrise_hotel"
        palette = ["cream_stucco", "warm_coral_plaster", "coastal_offwhite"][int(rand() * 3)]
    elif area >= 150.0 or floors <= 4:
        arch = "qilou_arcade"
        palette = ["ochre_oldtown", "cream_stucco", "weathered_tile"][int(rand() * 3)]
    else:
        arch = "selfbuilt_shophouse"
        palette = ["weathered_tile", "warm_coral_plaster", "ochre_oldtown"][int(rand() * 3)]

    return {
        "archetype": arch,
        "palette": palette,
        "seed": det_hash(b["id"]),
        "age_wear": round(0.18 + rand() * 0.55, 2),
        "has_qilou": arch in ("qilou_arcade", "commercial_podium") or (arch == "selfbuilt_shophouse" and rand() < 0.45),
        "has_ac_units": arch in ("qilou_arcade", "selfbuilt_shophouse", "tropical_midrise_hotel", "seaview_tower"),
        "has_solar": arch in ("qilou_arcade", "selfbuilt_shophouse", "tropical_midrise_hotel") and h < 45.0,
        "has_shopfront": arch in ("qilou_arcade", "selfbuilt_shophouse", "commercial_podium") or (h < 32.0 and rand() < 0.5),
    }


def extract_roads(fused: dict, coast_sdf_fn):
    """Extract driveable roads and coastal boardwalks around the 400x300m slice + outer connectors."""
    roads_out = []
    footways_out = []

    for r in fused["roads"]:
        pts_xz = [[round(p[0], 2), round(-p[1], 2)] for p in r["points_enu"]]
        if not pts_xz:
            continue
        # Keep roads touching extended slice [-220..520] x [-720..-80]
        if not any(-220 <= p[0] <= 520 and -720 <= p[1] <= -80 for p in pts_xz):
            continue
        hw = r.get("highway") or "residential"
        if r.get("is_bridge") or r["id"] == "osm_r145743176":
            continue  # Bridge comes from phoenix_bridge.glb
        if hw == "footway":
            footways_out.append({
                "id": r["id"],
                "name": r.get("name") or "滨海步道",
                "width_m": 3.6,
                "points_xz": pts_xz,
            })
            continue

        # Assign realistic urban cross-section widths
        name = r.get("name") or ""
        if "三亚湾路" in name or r["id"] in ("osm_r145743197", "osm_r1316089326", "osm_r1316089323"):
            width_m = 13.5
            sidewalk_m = 3.8
            lanes = 4
        elif "胜利路" in name or hw == "primary":
            width_m = 14.0
            sidewalk_m = 3.5
            lanes = 4
        elif "光明街" in name or hw == "secondary":
            width_m = 10.5
            sidewalk_m = 3.2
            lanes = 2
        elif hw == "tertiary":
            width_m = 9.5
            sidewalk_m = 2.6
            lanes = 2
        else:
            width_m = 7.0
            sidewalk_m = 1.8
            lanes = 2

        roads_out.append({
            "id": r["id"],
            "name": name or hw,
            "highway": hw,
            "width_m": width_m,
            "sidewalk_m": sidewalk_m,
            "lanes": lanes,
            "points_xz": pts_xz,
        })

    # Add clean continuous coastal boardwalk ribbon hugging the beach edge (sdf ~ 11..15m)
    # Sample along Z in [-515 .. -195] from coastline
    return roads_out, footways_out


def build_boardwalk_ribbon(coast_xz: list, terrain_fn) -> list:
    """Create a smooth coastal timber boardwalk path running along the Sanya Bay beach inside the slice."""
    pts = []
    # Trace coastline segments where N in [185..515] => Z in [-515..-185]
    # Find X on coastline for each Z step of 12m, then offset +9.5m East (landward on upper dry beach)
    for z in range(-516, -184, 12):
        best_x = None
        for i in range(len(coast_xz) - 1):
            x0, z0 = coast_xz[i]
            x1, z1 = coast_xz[i + 1]
            if (z0 <= z <= z1) or (z1 <= z <= z0):
                t = (z - z0) / (z1 - z0 + 1e-9)
                x = x0 + t * (x1 - x0)
                if best_x is None or x > best_x:
                    best_x = x
        if best_x is not None:
            bx = best_x + 11.5
            by = max(1.18, terrain_fn(bx, float(z)) + 0.14)
            pts.append([round(bx, 2), round(by, 3), round(float(z), 2)])
    return pts


def main():
    OUT_DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUT_CHUNKS_DIR.mkdir(parents=True, exist_ok=True)

    fused = json.loads(FUSED_PATH.read_text(encoding="utf-8"))
    pi_ring_enu = fused["phoenix_island"]["ring_enu"]

    coast_xz, coast_sdf_fn, terrain_fn, terrain_grids = build_coast_and_terrain(fused)
    roads, footways = extract_roads(fused, coast_sdf_fn)
    boardwalk_pts = build_boardwalk_ribbon(coast_xz, terrain_fn)

    # Collect road polylines inside core slice for clearance tests
    core_road_segs = []
    for r in roads:
        core_road_segs.append((r["width_m"] * 0.5 + r["sidewalk_m"], r["points_xz"]))

    def min_road_asphalt_dist(x: float, z: float) -> float:
        best = 1e9
        for r in roads:
            d = dist_to_polyline(x, z, r["points_xz"]) - r["width_m"] * 0.5
            if d < best:
                best = d
        return best

    def min_road_corridor_dist(x: float, z: float) -> float:
        best = 1e9
        for hw, pts in core_road_segs:
            d = dist_to_polyline(x, z, pts) - hw
            if d < best:
                best = d
        return best

    # Extract buildings (skip Phoenix Island footprint because D1/D3 GLBs render Phoenix Island)
    core_buildings = []
    outer_buildings = []
    core_aabbs = []

    for b in fused["buildings"]:
        ce, cn = b["centroid_enu"]
        if point_in_poly(ce, cn, pi_ring_enu):
            continue
        if not (OUTER_E_MIN <= ce <= OUTER_E_MAX and OUTER_N_MIN <= cn <= OUTER_N_MAX):
            continue

        fp_enu = b.get("footprint_enu") or []
        if len(fp_enu) < 3:
            continue
        fp_xz = [[round(p[0], 2), round(-p[1], 2)] for p in fp_enu]
        ocx, ocz, major, minor, ang = pca_axes(fp_xz)
        cdf = coast_sdf_fn(ocx, ocz)
        in_core = (SLICE_E_MIN <= ce <= SLICE_E_MAX and SLICE_N_MIN <= cn <= SLICE_N_MAX)

        # Ensure building sits on land and doesn't overlap asphalt
        if cdf < 24.0:
            continue

        meta = classify_building_archetype(b, cdf)
        base_y = round(terrain_fn(ocx, ocz), 3)

        # Clamp slight road overlap for core buildings if needed by trimming footprint scale slightly
        d_asphalt = min_road_asphalt_dist(ocx, ocz)
        scale_fix = 1.0
        if in_core and d_asphalt < minor * 0.42:
            # Keep building clear of asphalt curb
            target_half = max(3.2, d_asphalt - 1.2)
            if target_half < minor * 0.5:
                scale_fix = max(0.72, target_half / (minor * 0.5))
                fp_xz = [
                    [round(ocx + (p[0] - ocx) * scale_fix, 2), round(ocz + (p[1] - ocz) * scale_fix, 2)]
                    for p in fp_xz
                ]
                major *= scale_fix
                minor *= scale_fix

        # Determine chunk_id
        if in_core:
            qx = 0 if ce < 120.0 else 1
            qz = 0 if cn < 350.0 else 1
            chunk_id = f"core_{qx}_{qz}"
        else:
            ox = 0 if ce < 200.0 else 1
            oz = 0 if cn < 200.0 else 1
            chunk_id = f"outer_{ox}_{oz}"

        rec = {
            "id": b["id"],
            "name": b.get("name") or "",
            "chunk_id": chunk_id,
            "is_core": in_core,
            "typology": b.get("typology", "old_town"),
            "archetype": meta["archetype"],
            "palette": meta["palette"],
            "seed": meta["seed"],
            "age_wear": meta["age_wear"],
            "floors": int(b.get("floors") or 3),
            "height_m": round(float(b.get("height_m") or 10.0), 2),
            "height_provenance": b.get("height_provenance", "art_inferred"),
            "base_y": base_y,
            "center_xz": [round(ocx, 2), round(ocz, 2)],
            "major_m": round(major, 2),
            "minor_m": round(minor, 2),
            "angle_rad": round(ang, 5),
            "footprint_xz": fp_xz,
            "has_qilou": meta["has_qilou"],
            "has_ac_units": meta["has_ac_units"],
            "has_solar": meta["has_solar"],
            "has_shopfront": meta["has_shopfront"],
        }

        if in_core:
            core_buildings.append(rec)
            xs = [p[0] for p in fp_xz]
            zs = [p[1] for p in fp_xz]
            core_aabbs.append({
                "id": b["id"],
                "min_x": min(xs),
                "max_x": max(xs),
                "min_z": min(zs),
                "max_z": max(zs),
                "max_y": round(base_y + rec["height_m"], 2),
            })
        else:
            outer_buildings.append(rec)

    def inside_any_building(x: float, z: float, pad: float = 1.8) -> bool:
        for b in core_buildings:
            cx, cz = b["center_xz"]
            if abs(x - cx) > b["major_m"] * 0.7 + pad or abs(z - cz) > b["major_m"] * 0.7 + pad:
                continue
            if point_in_poly(x, z, b["footprint_xz"]):
                return True
            if dist_to_polyline(x, z, b["footprint_xz"] + [b["footprint_xz"][0]]) < pad:
                return True
        return False

    # Generate organic, road-aligned & courtyard vegetation + street furniture + coastal props
    flora_instances = []
    furniture_instances = []
    decals = []

    rand = det_rand("sanya_r2_slice_props_2026")

    def try_place_tree(kind: str, variant: int, x: float, z: float, scale: float, yaw: float, pit: bool):
        if not (SLICE_E_MIN - 20 <= x <= SLICE_E_MAX + 20 and -SLICE_N_MAX - 20 <= z <= -SLICE_N_MIN + 20):
            return False
        if coast_sdf_fn(x, z) < 13.0:
            return False
        if min_road_asphalt_dist(x, z) < 1.55:
            return False
        if inside_any_building(x, z, 2.2):
            return False
        # Avoid overlapping existing trees within 3.2m
        for ft in flora_instances:
            if ft["kind"] in ("palm", "banyan", "terminalia"):
                if math.hypot(ft["pos"][0] - x, ft["pos"][2] - z) < 3.4:
                    return False
        y = round(terrain_fn(x, z), 3)
        flora_instances.append({
            "kind": kind,
            "variant": variant,
            "pos": [round(x, 2), y, round(z, 2)],
            "yaw": round(yaw, 3),
            "scale": round(scale, 3),
            "tree_pit": pit,
        })
        return True

    # 1) Coconut Dream Corridor along Sanya Bay coastline & road
    for z in range(-510, -190, 8):
        # Find coastline X at this Z
        best_x = None
        for i in range(len(coast_xz) - 1):
            x0, z0 = coast_xz[i]
            x1, z1 = coast_xz[i + 1]
            if (z0 <= z <= z1) or (z1 <= z <= z0):
                t = (z - z0) / (z1 - z0 + 1e-9)
                x = x0 + t * (x1 - x0)
                if best_x is None or x > best_x:
                    best_x = x
        if best_x is None:
            continue
        # Two staggered rows of coconut palms in the coastal green belt (between boardwalk +14m and Sanya Bay Rd)
        for row_off in (16.5, 24.5, 32.0):
            px = best_x + row_off + (rand() - 0.5) * 3.4
            pz = float(z) + (rand() - 0.5) * 3.8
            v = int(rand() * 8) + 1
            sc = 0.88 + rand() * 0.28
            yaw = rand() * math.tau
            try_place_tree("palm", v, px, pz, sc, yaw, pit=(row_off > 28.0))

    # 2) Street Banyan & Madagascar Almond shade trees along Guangming St, Shengli Rd & inner streets
    for r in roads:
        pts = r["points_xz"]
        half_w = r["width_m"] * 0.5 + 1.9
        is_main = r["width_m"] >= 10.0
        step = 15.0 if is_main else 19.0
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            seg_len = math.hypot(bx - ax, bz - az)
            if seg_len < 4.0:
                continue
            dx, dz = (bx - ax) / seg_len, (bz - az) / seg_len
            nx, nz = -dz, dx
            n_steps = max(1, int(seg_len / step))
            for k in range(n_steps):
                t = (k + 0.35 + 0.3 * rand()) / n_steps
                mx = ax + (bx - ax) * t
                mz = az + (bz - az) * t
                if not (SLICE_E_MIN <= mx <= SLICE_E_MAX and -SLICE_N_MAX <= mz <= -SLICE_N_MIN):
                    continue
                for side in (-1.0, 1.0):
                    tx = mx + nx * side * (half_w + 0.4)
                    tz = mz + nz * side * (half_w + 0.4)
                    roll = rand()
                    if "三亚湾路" in r["name"] and side < 0:
                        try_place_tree("palm", int(rand() * 8) + 1, tx, tz, 0.95 + rand() * 0.2, rand() * math.tau, True)
                    elif roll < 0.46:
                        try_place_tree("banyan", int(rand() * 3) + 1, tx, tz, 0.85 + rand() * 0.3, rand() * math.tau, True)
                    elif roll < 0.84:
                        try_place_tree("terminalia", int(rand() * 3) + 1, tx, tz, 0.88 + rand() * 0.25, rand() * math.tau, True)
                    else:
                        try_place_tree("palm", int(rand() * 8) + 1, tx, tz, 0.90 + rand() * 0.22, rand() * math.tau, True)

                    # Streetlamp every ~30m on main roads
                    if is_main and (k % 2 == 0) and side == 1.0:
                        lx = mx + nx * (r["width_m"] * 0.5 + 0.75)
                        lz = mz + nz * (r["width_m"] * 0.5 + 0.75)
                        if not inside_any_building(lx, lz, 0.8) and coast_sdf_fn(lx, lz) > 15.0:
                            furniture_instances.append({
                                "kind": "street_lamp",
                                "pos": [round(lx, 2), round(terrain_fn(lx, lz), 3), round(lz, 2)],
                                "yaw": round(math.atan2(dx, dz), 3),
                            })

    # 3) Lush tropical understory shrubs (ferns & flowering bougainvillea) along green belt & streets
    for z in range(-498, -202, 5):
        best_x = None
        for i in range(len(coast_xz) - 1):
            x0, z0 = coast_xz[i]
            x1, z1 = coast_xz[i + 1]
            if (z0 <= z <= z1) or (z1 <= z <= z0):
                t = (z - z0) / (z1 - z0 + 1e-9)
                x = x0 + t * (x1 - x0)
                if best_x is None or x > best_x:
                    best_x = x
        if best_x is None:
            continue
        for off in (14.5, 22.0, 29.0):
            if rand() < 0.58:
                sx = best_x + off + (rand() - 0.5) * 2.4
                sz = float(z) + (rand() - 0.5) * 2.2
                if min_road_asphalt_dist(sx, sz) > 1.4 and not inside_any_building(sx, sz, 1.0):
                    flora_instances.append({
                        "kind": "bougainvillea" if rand() < 0.45 else "fern",
                        "variant": 1,
                        "pos": [round(sx, 2), round(terrain_fn(sx, sz), 3), round(sz, 2)],
                        "yaw": round(rand() * math.tau, 3),
                        "scale": round(0.85 + rand() * 0.55, 3),
                        "tree_pit": False,
                    })

    # 4) Qilou sidewalk planters, benches, trash bins & parked scooters along Guangming St & Shengli Rd
    for b in core_buildings:
        if not b["has_shopfront"]:
            continue
        cx, cz = b["center_xz"]
        # Find front sidewalk edge facing nearest road
        best_pt = None
        best_d = 1e9
        best_dir = (0.0, 1.0)
        for r in roads:
            pts = r["points_xz"]
            for i in range(len(pts) - 1):
                ax, az = pts[i]
                bx, bz = pts[i + 1]
                dx, dz = bx - ax, bz - az
                l2 = dx * dx + dz * dz
                if l2 < 1e-6:
                    continue
                t = max(0.0, min(1.0, ((cx - ax) * dx + (cz - az) * dz) / l2))
                qx, qz = ax + t * dx, az + t * dz
                d = math.hypot(cx - qx, cz - qz)
                if d < best_d:
                    best_d = d
                    best_pt = (qx, qz)
                    vx, vz = cx - qx, cz - qz
                    vl = max(1e-6, math.hypot(vx, vz))
                    best_dir = (vx / vl, vz / vl)
        if best_pt and best_d < 36.0:
            # Place planter / scooter / bench right along sidewalk edge
            rx, rz = best_pt
            px = rx + best_dir[0] * 6.8
            pz = rz + best_dir[1] * 6.8
            if min_road_asphalt_dist(px, pz) > 0.9 and not inside_any_building(px, pz, 0.4) and coast_sdf_fn(px, pz) > 16.0:
                py = round(terrain_fn(px, pz), 3)
                yaw = math.atan2(best_dir[0], best_dir[1])
                flora_instances.append({
                    "kind": "planter",
                    "variant": 1,
                    "pos": [round(px, 2), py, round(pz, 2)],
                    "yaw": round(yaw, 3),
                    "scale": 1.0,
                    "tree_pit": False,
                })
                if rand() < 0.55:
                    furniture_instances.append({
                        "kind": "scooter",
                        "pos": [round(px + best_dir[1] * 1.4, 2), py, round(pz - best_dir[0] * 1.4, 2)],
                        "yaw": round(yaw + (rand() - 0.5) * 0.4, 3),
                    })
                if rand() < 0.35:
                    furniture_instances.append({
                        "kind": "trash_bin",
                        "pos": [round(px - best_dir[1] * 1.3, 2), py, round(pz + best_dir[0] * 1.3, 2)],
                        "yaw": round(yaw, 3),
                    })

    # 5) Coastal facilities along boardwalk & beach: bollards, benches, umbrellas, lifeguard post
    for idx, bp in enumerate(boardwalk_pts):
        bx, by, bz = bp
        if idx % 2 == 0:
            furniture_instances.append({
                "kind": "bollard",
                "pos": [round(bx - 1.75, 2), round(by - 0.14, 3), round(bz, 2)],
                "yaw": 0.0,
            })
        if idx % 3 == 0:
            furniture_instances.append({
                "kind": "bench",
                "pos": [round(bx + 1.5, 2), round(by - 0.05, 3), round(bz, 2)],
                "yaw": -math.pi * 0.5,
            })
        if idx % 2 == 1:
            ux = bx - 5.2 - rand() * 3.0
            uz = bz + (rand() - 0.5) * 3.0
            if coast_sdf_fn(ux, uz) > 3.2:
                furniture_instances.append({
                    "kind": "beach_umbrella",
                    "pos": [round(ux, 2), round(terrain_fn(ux, uz), 3), round(uz, 2)],
                    "yaw": round(rand() * math.tau, 3),
                })

    # Add 1 lifeguard post near central Sanya Bay beach
    lg_x, lg_z = -24.0, -355.0
    furniture_instances.append({
        "kind": "lifeguard_post",
        "pos": [lg_x, round(terrain_fn(lg_x, lg_z), 3), lg_z],
        "yaw": -1.35,
    })

    # 6) Traffic lights at Guangming/Shengli (203.2, -448.0) & Guangming/SanyaBay (29.8, -426.1)
    for ix, iz in [(203.2, -448.0), (29.8, -426.1)]:
        for ox, oz, yaw in [(8.2, 8.2, -2.35), (-8.2, -8.2, 0.78), (8.2, -8.2, -0.78), (-8.2, 8.2, 2.35)]:
            tx, tz = ix + ox, iz + oz
            furniture_instances.append({
                "kind": "traffic_light",
                "pos": [round(tx, 2), round(terrain_fn(tx, tz), 3), round(tz, 2)],
                "yaw": yaw,
            })

    # 7) Parked sedans along wider road curbs & bus shelters
    for r in roads:
        if r["width_m"] >= 10.0 and len(r["points_xz"]) >= 2:
            for i in range(0, len(r["points_xz"]) - 1, 2):
                ax, az = r["points_xz"][i]
                bx, bz = r["points_xz"][i + 1]
                mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
                if not (SLICE_E_MIN + 20 <= mx <= SLICE_E_MAX - 20 and -SLICE_N_MAX + 20 <= mz <= -SLICE_N_MIN - 20):
                    continue
                seg = max(1e-6, math.hypot(bx - ax, bz - az))
                dx, dz = (bx - ax) / seg, (bz - az) / seg
                nx, nz = -dz, dx
                sx = mx + nx * (r["width_m"] * 0.5 - 1.35)
                sz = mz + nz * (r["width_m"] * 0.5 - 1.35)
                if coast_sdf_fn(sx, sz) > 20.0:
                    furniture_instances.append({
                        "kind": "sedan",
                        "pos": [round(sx, 2), round(terrain_fn(sx, sz), 3), round(sz, 2)],
                        "yaw": round(math.atan2(dx, dz), 3),
                    })
                if i % 4 == 0:
                    bsx = mx - nx * (r["width_m"] * 0.5 + 1.8)
                    bsz = mz - nz * (r["width_m"] * 0.5 + 1.8)
                    if not inside_any_building(bsx, bsz, 1.5) and coast_sdf_fn(bsx, bsz) > 20.0:
                        furniture_instances.append({
                            "kind": "bus_shelter",
                            "pos": [round(bsx, 2), round(terrain_fn(bsx, bsz), 3), round(bsz, 2)],
                            "yaw": round(math.atan2(-nx, -nz), 3),
                        })

    # 8) Road patina decals (manholes, asphalt patches, sand drift along Sanya Bay Rd)
    for r in roads:
        pts = r["points_xz"]
        for i in range(len(pts) - 1):
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if not (SLICE_E_MIN <= mx <= SLICE_E_MAX and -SLICE_N_MAX <= mz <= -SLICE_N_MIN):
                continue
            seg = max(1e-6, math.hypot(bx - ax, bz - az))
            dx, dz = (bx - ax) / seg, (bz - az) / seg
            yaw = math.atan2(dx, dz)
            decals.append({"kind": "manhole", "pos": [round(mx, 2), 2.02, round(mz, 2)], "yaw": round(yaw, 3), "scale": 1.0})
            if rand() < 0.65:
                decals.append({"kind": "patch", "pos": [round(mx + dx * 4.0, 2), 2.018, round(mz + dz * 4.0, 2)], "yaw": round(yaw + 0.1, 3), "scale": round(1.8 + rand() * 1.4, 2)})
            if coast_sdf_fn(mx, mz) < 42.0:
                decals.append({"kind": "sand_drift", "pos": [round(mx - dz * 3.0, 2), 2.016, round(mz + dx * 3.0, 2)], "yaw": round(yaw, 3), "scale": round(2.5 + rand() * 1.2, 2)})

    # Group buildings into chunks
    chunks_map = {}
    for b in core_buildings + outer_buildings:
        cid = b["chunk_id"]
        chunks_map.setdefault(cid, []).append(b)

    chunk_index = []
    for cid, blist in sorted(chunks_map.items()):
        cpath = OUT_CHUNKS_DIR / f"chunk_{cid}.json"
        is_core = cid.startswith("core_")
        xs = [p[0] for b in blist for p in b["footprint_xz"]]
        zs = [p[1] for b in blist for p in b["footprint_xz"]]
        cdata = {
            "chunk_id": cid,
            "is_core": is_core,
            "bounds_xz": [min(xs), max(xs), min(zs), max(zs)],
            "buildings": blist,
        }
        cpath.write_text(json.dumps(cdata, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        chunk_index.append({
            "chunk_id": cid,
            "is_core": is_core,
            "file": f"chunks/chunk_{cid}.json",
            "building_count": len(blist),
            "bounds_xz": cdata["bounds_xz"],
        })

    # Save terrain & coastline SDF
    terrain_file = OUT_DATA_DIR / "terrain_and_sdf.json"
    terrain_file.write_text(
        json.dumps(
            {
                "coastline_xz": coast_xz,
                "boardwalk_pts": boardwalk_pts,
                "grids": terrain_grids,
            },
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )

    # Save city manifest
    manifest = {
        "schema": "hainan_r2_city_slice_v1",
        "slice_name": "sanya_bay_guangming_slice_01",
        "crs": fused["crs"],
        "core_bounds_enu": {"e_min": SLICE_E_MIN, "e_max": SLICE_E_MAX, "n_min": SLICE_N_MIN, "n_max": SLICE_N_MAX},
        "core_bounds_gltf": {"x_min": SLICE_E_MIN, "x_max": SLICE_E_MAX, "z_min": -SLICE_N_MAX, "z_max": -SLICE_N_MIN},
        "stats": {
            "core_buildings": len(core_buildings),
            "outer_buildings": len(outer_buildings),
            "roads": len(roads),
            "footways": len(footways),
            "flora_instances": len(flora_instances),
            "furniture_instances": len(furniture_instances),
            "decals": len(decals),
        },
        "provenance": {
            "gis_footprints_and_roads": "measured_osm_overture (data/processed/sanya_fused.json)",
            "dem_hills": "Copernicus DEM GLO-30 (data/processed/sanya_dem_macro.npz)",
            "phoenix_island": "documented-secondary 99.8m / photo-inferred silhouette (art-lab/experiments/D)",
            "facade_details_signs_and_street_props": "art_inferred Hainan regional typology",
        },
        "chunks": chunk_index,
        "roads": roads,
        "footways": footways,
        "boardwalk_pts": boardwalk_pts,
        "flora": flora_instances,
        "furniture": furniture_instances,
        "decals": decals,
        "collision_aabbs": core_aabbs,
        "bookmarks": [
            {"id": "walk_street", "label": "光明街骑楼商业段", "pos": [188.0, 3.7, -445.0], "target": [110.0, 5.2, -432.0]},
            {"id": "intersection", "label": "光明街·胜利路十字路口", "pos": [203.0, 3.7, -462.0], "target": [182.0, 6.0, -430.0]},
            {"id": "sanya_bay_rd", "label": "三亚湾路椰梦长廊", "pos": [24.0, 3.3, -438.0], "target": [-18.0, 5.0, -350.0]},
            {"id": "walk_coast", "label": "三亚湾沙滩望凤凰岛", "pos": [-34.0, 2.7, -408.0], "target": [-220.0, 14.0, -240.0]},
            {"id": "bridgehead", "label": "凤凰岛大桥桥头", "pos": [-24.0, 3.8, -365.0], "target": [-220.0, 12.0, -220.0]},
            {"id": "aerial_slice", "label": "400×300m 城市切片航拍", "pos": [310.0, 165.0, -145.0], "target": [40.0, 10.0, -390.0]},
        ],
    }
    (OUT_DATA_DIR / "city_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    # Save calibrated R2 cameras & continuous paths
    cameras_cfg = {
        "exp": "R2",
        "aspect": 16.0 / 9.0,
        "cameras": {
            "walk_street": {
                "label": "Walk 1.7m · Guangming St Qilou & Shops",
                "position": [188.0, 3.7, -445.0],
                "target": [115.0, 5.4, -433.0],
                "fov_y_deg": 54.0,
                "near": 0.15,
                "far": 4500.0,
            },
            "walk_coast": {
                "label": "Walk 1.7m · Sanya Bay Beach & Phoenix Island Vista",
                "position": [-36.0, 2.7, -412.0],
                "target": [-240.0, 14.0, -210.0],
                "fov_y_deg": 52.0,
                "near": 0.15,
                "far": 4500.0,
            },
            "drive_boulevard": {
                "label": "Drive 1.3m · Sanya Bay Rd Coastal Boulevard",
                "position": [22.0, 3.3, -446.0],
                "target": [40.0, 5.2, -370.0],
                "fov_y_deg": 55.0,
                "near": 0.15,
                "far": 4500.0,
            },
            "aerial_slice": {
                "label": "Aerial 165m · Full 400x300m Slice + Phoenix Island",
                "position": [310.0, 165.0, -145.0],
                "target": [40.0, 12.0, -390.0],
                "fov_y_deg": 48.0,
                "near": 0.5,
                "far": 5000.0,
            },
        },
        "paths": {
            "walk_street_to_sea": {
                "speed_mps": 4.2,
                "eye_height_m": 1.7,
                "points": [
                    [202.0, 3.7, -447.0],
                    [155.0, 3.7, -440.0],
                    [105.0, 3.7, -434.0],
                    [58.0, 3.7, -428.0],
                    [26.0, 3.7, -424.0],
                    [-2.0, 3.2, -418.0],
                    [-26.0, 2.7, -412.0],
                    [-42.0, 2.5, -405.0],
                    [-46.0, 2.5, -398.0],
                ],
                "look_ahead_override_last": [-240.0, 14.0, -210.0],
            },
            "drive_continuous": {
                "speed_mps": 13.5,
                "eye_height_m": 1.3,
                "points": [
                    [290.0, 3.3, -464.0],
                    [203.0, 3.3, -448.0],
                    [120.0, 3.3, -437.0],
                    [44.0, 3.3, -425.0],
                    [27.0, 3.3, -442.0],
                    [16.0, 3.3, -465.0],
                    [4.0, 3.3, -490.0],
                ],
            },
            "aerial_orbit": {
                "speed_mps": 18.0,
                "orbit": {
                    "center": [95.0, 12.0, -360.0],
                    "radius": 240.0,
                    "height": 155.0,
                    "target_y": 14.0,
                },
            },
        },
    }
    OUT_CAMERAS.write_text(json.dumps(cameras_cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("[city_pipeline.py] OK:", json.dumps(manifest["stats"]))
    print(f"  Chunks written: {len(chunk_index)} -> {OUT_CHUNKS_DIR}")
    print(f"  Cameras written: {OUT_CAMERAS}")


if __name__ == "__main__":
    main()
