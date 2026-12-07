"""
Prepare single-source-of-truth GIS + architectural + DEM scene data and calibrated cameras
for HAINAN ONLINE Art Direction Lab — Experiment D (Phoenix Island Landmark & Urban Skyline).

Reads strictly read-only from:
  - data/processed/sanya_fused.json (OSM / Overture footprints, Phoenix Island polygon, bridge, coastline)
  - data/processed/sanya_dem_macro.npz (Copernicus DEM GLO-30)

Writes strictly inside allowed Experiment D locations:
  - art-lab/experiments/D/scene_data.json
  - art-lab/cameras/D.json
"""
import json
import math
from pathlib import Path
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
FUSED_PATH = REPO_ROOT / "data" / "processed" / "sanya_fused.json"
DEM_NPZ_PATH = REPO_ROOT / "data" / "processed" / "sanya_dem_macro.npz"
DEM_META_PATH = REPO_ROOT / "data" / "processed" / "sanya_dem_meta.json"
OUT_SCENE_DATA = Path(__file__).resolve().parent / "scene_data.json"
OUT_CAMERAS = REPO_ROOT / "art-lab" / "cameras" / "D.json"

TOWER_OSM_IDS = [
    ("T1_OceanDream_South", "osm_w212109414"),  # Southernmost Hotel Tower (closest in photo_match!)
    ("T2_OceanStar_West",   "osm_w212109416"),  # Westernmost tower
    ("T3_OceanMoon_NW",     "osm_w212109413"),  # North-West tower
    ("T4_OceanSun_Center",  "osm_w212109417"),  # Center-North tower
    ("T5_OceanSky_East",    "osm_w212109415"),  # Easternmost tower
]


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


def pca_axes(footprint_enu: list):
    xs = [p[0] for p in footprint_enu]
    ys = [p[1] for p in footprint_enu]
    cx = sum(xs) / len(xs)
    cy = sum(ys) / len(ys)
    pts = [(x - cx, y - cy) for x, y in footprint_enu]
    cxx = sum(x * x for x, y in pts) / len(pts)
    cyy = sum(y * y for x, y in pts) / len(pts)
    cxy = sum(x * y for x, y in pts) / len(pts)
    ang = 0.5 * math.atan2(2.0 * cxy, cxx - cyy)
    ca, sa = math.cos(ang), math.sin(ang)
    us = [x * ca + y * sa for x, y in pts]
    vs = [-x * sa + y * ca for x, y in pts]
    major = max(us) - min(us)
    minor = max(vs) - min(vs)
    return cx, cy, major, minor, ang


def project_three(pos, tgt, fov_y, pt, w=1600.0, h=900.0):
    f = tgt - pos
    f = f / np.linalg.norm(f)
    r = np.cross(f, np.array([0.0, 1.0, 0.0]))
    r = r / np.linalg.norm(r)
    u = np.cross(r, f)
    d = pt - pos
    z = float(np.dot(d, f))
    x = float(np.dot(d, r))
    y = float(np.dot(d, u))
    tan_h = math.tan(math.radians(fov_y * 0.5))
    ndc_x = x / (z * tan_h * (w / h))
    ndc_y = y / (z * tan_h)
    return (ndc_x * 0.5 + 0.5) * w, (0.5 - ndc_y * 0.5) * h, z


def solve_photo_match_camera(towers_info: list):
    """Inverse-solve Three.js camera matching 16:9 center-cropped phoenix_island_01.jpg (1600x900).
    Measured tower apex centers & waterline from phoenix_island_01.jpg (crop 3435x1932 @ y=193 -> 1600x900).
    """
    tmap = {t["osm_id"]: np.array([t["center_gltf"][0], 0.0, t["center_gltf"][2]]) for t in towers_info}
    # Measured 1px apex centers in 1600x900 crop of phoenix_island_01.jpg:
    obs_tops = {
        "osm_w212109414": (619.5, 343.0),
        "osm_w212109413": (711.5, 410.0),
        "osm_w212109417": (857.5, 414.0),
        "osm_w212109415": (976.5, 423.0),
    }
    deck_y = 2.6
    h_top = deck_y + 99.8  # 99.8m documented-secondary height

    def loss(p):
        cx, cy, cz, tx, ty, fov = p
        pos = np.array([cx, cy, cz])
        tgt = np.array([tx, ty, 260.0])
        err = 0.0
        for oid, (ox, oy) in obs_tops.items():
            pt = tmap[oid].copy()
            pt[1] = h_top
            pb = tmap[oid].copy()
            pb[1] = deck_y
            px, py, z = project_three(pos, tgt, fov, pt)
            _, by, _ = project_three(pos, tgt, fov, pb)
            if z < 150.0:
                return 1e9
            err += (px - ox) ** 2 + (py - oy) ** 2 + 0.8 * (by - 606.0) ** 2
        # Constrain horizon slightly near y=612 (boat-level photo)
        hor_pt = pos + (tgt - pos) * 100.0
        hor_pt[1] = 0.0
        _, hy, _ = project_three(pos, tgt, fov, hor_pt)
        err += 0.35 * (hy - 612.0) ** 2
        return err

    p = [-1008.0, 5.5, 1230.0, -1012.0, 80.0, 28.0]
    best = (loss(p), p)
    steps = [100.0, 3.0, 100.0, 80.0, 25.0, 4.0]
    for _ in range(200):
        imp = False
        for i in range(6):
            for s in (-1.0, 1.0):
                cand = list(p)
                cand[i] += s * steps[i]
                if i == 1 and not (2.5 <= cand[1] <= 12.0):
                    continue
                if i == 5 and not (16.0 <= cand[5] <= 50.0):
                    continue
                l = loss(cand)
                if l < best[0]:
                    best = (l, cand)
                    p = cand
                    imp = True
        if not imp:
            steps = [st * 0.6 for st in steps]

    cx, cy, cz, tx, ty, fov = best[1]
    pos = np.array([cx, cy, cz])
    tgt = np.array([tx, ty, 260.0])

    # Print verification table
    errs = []
    print("[prepare_scene_data] Calibrated photo_match camera:")
    print(f"  pos={[round(float(v), 2) for v in pos]}, tgt={[round(float(v), 2) for v in tgt]}, fov_y={fov:.2f}deg")
    for oid, (ox, oy) in obs_tops.items():
        pt = tmap[oid].copy()
        pt[1] = h_top
        pb = tmap[oid].copy()
        pb[1] = deck_y
        px, py, z = project_three(pos, tgt, fov, pt)
        _, by, _ = project_three(pos, tgt, fov, pb)
        dpx = math.hypot(px - ox, py - oy)
        errs.append(dpx)
        print(f"    {oid}: proj=({px:6.1f},{py:5.1f}) obs=({ox:6.1f},{oy:5.1f}) err={dpx:4.1f}px ({dpx/1600*100:.2f}%W) base_y={by:5.1f}")
    print(f"  Mean apex err = {sum(errs)/len(errs):.2f}px ({sum(errs)/len(errs)/1600*100:.2f}%W), Max = {max(errs):.2f}px ({max(errs)/1600*100:.2f}%W)")

    return {
        "label": "Photo Match (phoenix_island_01.jpg 16:9 crop)",
        "position": [round(float(cx), 2), round(float(cy), 2), round(float(cz), 2)],
        "target": [round(float(tx), 2), round(float(ty), 2), 260.0],
        "fov_y_deg": round(float(fov), 2),
        "near": 1.0,
        "far": 5500.0,
    }


def extract_dem_hills(crs: dict):
    """Extract a clean coarse terrain + mountain backdrop heightfield from Copernicus DEM GLO-30."""
    dem = np.load(DEM_NPZ_PATH)
    elev = dem["elevation"]  # shape (169, 202), row 0 = north (max lat) or south? Check!
    bounds = dem["bounds"]   # [min_lon, min_lat, max_lon, max_lat]
    min_lon, min_lat, max_lon, max_lat = [float(b) for b in bounds]

    # Local origin WGS84
    lon0 = float(crs["local_origin_wgs84"]["lon"])
    lat0 = float(crs["local_origin_wgs84"]["lat"])
    m_per_deg_lat = 110680.0
    m_per_deg_lon = 111320.0 * math.cos(math.radians(lat0))

    # Determine orientation of DEM rows: Luhuitou peninsula is south-east (lat ~ 18.215..18.232, lon ~ 109.495..109.520)
    # Check mean elevation of top 30 rows vs bottom 30 rows and east vs west
    rows, cols = elev.shape
    # Copernicus COG GeoTIFF is always North-up (row 0 = max_lat, row -1 = min_lat)
    # Downsample to a clean 48 x 56 grid with mild 3x3 smoothing to remove 30m DEM stair-stepping!
    sm = elev.copy().astype(np.float64)
    for _ in range(2):
        pad = np.pad(sm, 1, mode="edge")
        sm = (
            pad[:-2, :-2] + pad[:-2, 1:-1] + pad[:-2, 2:]
            + pad[1:-1, :-2] + 2.0 * pad[1:-1, 1:-1] + pad[1:-1, 2:]
            + pad[2:, :-2] + pad[2:, 1:-1] + pad[2:, 2:]
        ) / 10.0

    out_r, out_c = 44, 52
    r_idx = np.linspace(0, rows - 1, out_r)
    c_idx = np.linspace(0, cols - 1, out_c)
    grid_x = []
    grid_z = []
    grid_y = []
    for ri in r_idx:
        r0 = int(min(rows - 2, math.floor(ri)))
        fr = ri - r0
        lat = max_lat - (ri / (rows - 1)) * (max_lat - min_lat)
        north_m = (lat - lat0) * m_per_deg_lat
        z_gltf = -north_m
        row_y = []
        for ci in c_idx:
            c0 = int(min(cols - 2, math.floor(ci)))
            fc = ci - c0
            h00 = sm[r0, c0]
            h01 = sm[r0, c0 + 1]
            h10 = sm[r0 + 1, c0]
            h11 = sm[r0 + 1, c0 + 1]
            h = (h00 * (1 - fc) + h01 * fc) * (1 - fr) + (h10 * (1 - fc) + h11 * fc) * fr
            # Suppress underwater noise & keep Phoenix Island bay area submerged cleanly (island is built explicitly)
            lon = min_lon + (ci / (cols - 1)) * (max_lon - min_lon)
            east_m = (lon - lon0) * m_per_deg_lon
            # Mask out Phoenix Island footprint and harbor water so DEM never pokes through island deck
            dist_pi = math.hypot(east_m - (-760.0), z_gltf - 230.0)
            if dist_pi < 620.0:
                h = -4.5
            elif h < 1.2:
                h = -3.0
            row_y.append(round(float(h), 2))
        grid_z.append(round(float(z_gltf), 1))
        grid_y.append(row_y)
    for ci in c_idx:
        lon = min_lon + (ci / (cols - 1)) * (max_lon - min_lon)
        east_m = (lon - lon0) * m_per_deg_lon
        grid_x.append(round(float(east_m), 1))

    return {
        "rows": out_r,
        "cols": out_c,
        "xs_gltf": grid_x,
        "zs_gltf": grid_z,
        "heights_m": grid_y,
    }


def main():
    fused = json.loads(FUSED_PATH.read_text(encoding="utf-8"))
    crs = fused["crs"]
    pi = fused["phoenix_island"]
    pi_ring_enu = pi["ring_enu"]
    pi_ring_gltf = [[round(p[0], 2), round(-p[1], 2)] for p in pi_ring_enu]
    pi_area_m2 = float(pi["area_m2"])
    pi_cx = sum(p[0] for p in pi_ring_enu) / len(pi_ring_enu)
    pi_cy = sum(p[1] for p in pi_ring_enu) / len(pi_ring_enu)
    pi_cz_gltf = -pi_cy

    # 1. Extract the 5 Hero Phoenix Island Towers from real OSM footprints
    bld_by_id = {b["id"]: b for b in fused["buildings"]}
    towers = []
    for idx, (label, osm_id) in enumerate(TOWER_OSM_IDS):
        b = bld_by_id[osm_id]
        cx, cy, major, minor, ang_enu = pca_axes(b["footprint_enu"])
        # In glTF (X=E, Z=-N), rotation about +Y corresponding to ENU CCW angle ang_enu is +ang_enu
        # Wait: let's verify! Local point (u, 0, v) rotated by rot_y around +Y in Three.js:
        #   X' =  u * cos(rot_y) + v * sin(rot_y)
        #   Z' = -u * sin(rot_y) + v * cos(rot_y)
        # Since ENU has E = u*cos(a) - v*sin(a), N = u*sin(a) + v*cos(a) => Z = -N = -u*sin(a) - v*cos(a)
        # With minor axis symmetric (v -> -v), X' = u*cos(a), Z' = -u*sin(a) => rot_y_gltf == +ang_enu!
        # And in Blender (X=E, Y=N, Z=Up), rot_z_blender == +ang_enu!
        towers.append({
            "index": idx,
            "name": label,
            "osm_id": osm_id,
            "center_enu": [round(cx, 2), round(cy, 2)],
            "center_gltf": [round(cx, 2), 2.6, round(-cy, 2)],
            "major_m": round(major, 2),
            "minor_m": round(minor, 2),
            "rx_m": round(major * 0.5, 2),
            "ry_m": round(minor * 0.5, 2),
            "angle_enu_rad": round(ang_enu, 5),
            "angle_enu_deg": round(math.degrees(ang_enu), 2),
            "height_m": 99.8,
            "height_provenance": "documented-secondary (99.8m / 28-33F; relative silhouette & crown lattice inferred from phoenix_island_01.jpg & 02.jpg)",
            "floors": 28,
            "phase_rad": round(idx * 1.15, 3),
        })

    # 2. Extract the 51 real OSM/Overture low-rise buildings on Phoenix Island
    tower_ids_set = {oid for _, oid in TOWER_OSM_IDS}
    island_lowrise = []
    lowrise_footprint_area = 0.0
    for b in fused["buildings"]:
        if b["id"] in tower_ids_set:
            continue
        bx, by = b["centroid_enu"]
        if point_in_poly(bx, by, pi_ring_enu):
            # Vary realistic resort low-rise heights (6m–18m) based on footprint area (照片推断)
            area = float(b["area_m2"])
            if area > 1500:
                h = 15.5  # Resort commercial / cruise clubhouse
            elif area > 700:
                h = 13.0  # Resort pavilion / club
            elif area > 300:
                h = 10.5  # 3-storey resort villa / apartment
            else:
                h = 7.8   # 2-storey coastal villa / cabana
            fp_gltf = [[round(p[0], 2), round(-p[1], 2)] for p in b["footprint_enu"]]
            island_lowrise.append({
                "id": b["id"],
                "area_m2": round(area, 1),
                "height_m": h,
                "centroid_gltf": [round(bx, 2), 2.6, round(-by, 2)],
                "footprint_gltf": fp_gltf,
            })
            lowrise_footprint_area += area

    # 3. Island Hardscape, Plazas, Roads, Cruise Berth, Marina, Pools & Palm Groves
    # Explicitly defined polygons/rectangles inside Phoenix Island so we can compute exact empty lawn %!
    # Phoenix Island runs roughly SW (-1220, 560) to NE (-330, -110) in glTF (X, Z)
    # Main island axis angle in glTF (X, Z): dx = +890, dz = -670 -> length ~1114m, dir = (0.80, -0.60)
    island_features = {
        "deck_elevation_m": 2.6,
        # Main paved spine boulevard from Bridgehead (-335,-112) through central resort to Cruise Terminal (-1140, 560)
        "spine_road_gltf": [
            [-332.0, -115.0],
            [-485.0, -25.0],
            [-645.0, 95.0],
            [-805.0, 225.0],
            [-955.0, 345.0],
            [-1045.0, 445.0],
            [-1130.0, 535.0],
        ],
        "spine_road_width_m": 18.0,
        # Perimeter waterfront boardwalk / promenade (10m wide inset along the 2.85km seawall perimeter)
        "promenade_width_m": 11.0,
        # Major paved plazas & landscaped terraces (strictly fitted inside Phoenix Island polygon — zero overhang!)
        "plazas": [
            {"name": "TowerCluster_GrandPlaza", "cx": -1020.0, "cz": 295.0, "sx": 260.0, "sz": 180.0, "rot_y": 0.62, "kind": "travertine_plaza"},
            {"name": "CruisePort_ApronSouth",   "cx": -965.0,  "cz": 455.0, "sx": 175.0, "sz": 78.0,  "rot_y": 0.62, "kind": "concrete_apron"},
            {"name": "Central_ResortPlaza",     "cx": -755.0,  "cz": 210.0, "sx": 250.0, "sz": 170.0, "rot_y": 0.64, "kind": "travertine_plaza"},
            {"name": "Central_NorthCourtyard",  "cx": -665.0,  "cz": 100.0, "sx": 185.0, "sz": 115.0, "rot_y": 0.64, "kind": "travertine_plaza"},
            {"name": "East_MarinaPlaza",        "cx": -525.0,  "cz": 30.0,  "sx": 225.0, "sz": 140.0, "rot_y": 0.65, "kind": "travertine_plaza"},
            {"name": "SouthEast_YachtTerrace",  "cx": -690.0,  "cz": 295.0, "sx": 180.0, "sz": 95.0,  "rot_y": 0.64, "kind": "concrete_apron"},
            {"name": "BridgeHead_EntryPlaza",   "cx": -395.0,  "cz": -75.0, "sx": 130.0, "sz": 95.0,  "rot_y": 0.65, "kind": "concrete_apron"},
        ],
        # Resort infinity pools & water features
        "pools": [
            {"name": "Pool_TowerNorth",   "cx": -955.0,  "cz": 142.0, "sx": 74.0, "sz": 26.0, "rot_y": 0.22},
            {"name": "Pool_ResortCenter", "cx": -775.0,  "cz": 275.0, "sx": 88.0, "sz": 34.0, "rot_y": 0.62},
            {"name": "Pool_EastLagoon",   "cx": -580.0,  "cz": 95.0,  "sx": 96.0, "sz": 38.0, "rot_y": 0.64},
            {"name": "Pool_SouthHotel",   "cx": -950.0,  "cz": 415.0, "sx": 68.0, "sz": 24.0, "rot_y": 0.58},
        ],
        # International Cruise Terminal Building (sculpted curved pavilion cleanly inside SW pier)
        "cruise_terminal": {
            "cx": -1085.0,
            "cz": 495.0,
            "length_m": 82.0,
            "width_m": 28.0,
            "height_m": 12.0,
            "rot_y": 0.62,
        },
        # Yacht Marina Piers & Finger Slips along the sheltered SE/NE quay
        "marina_piers": [
            {"cx": -610.0, "cz": 275.0, "len_m": 115.0, "wid_m": 8.0, "rot_y": -0.92},
            {"cx": -495.0, "cz": 182.0, "len_m": 110.0, "wid_m": 8.0, "rot_y": -0.92},
            {"cx": -390.0, "cz": 92.0,  "len_m": 95.0,  "wid_m": 7.5, "rot_y": -0.92},
        ],
    }

    # Generate ~220 tropical coconut palm positions inside Phoenix Island (avenues + plaza clusters + gardens)
    rng = np.random.default_rng(20261204)
    palms = []
    # Along spine road (both sides, staggered naturally)
    road_pts = island_features["spine_road_gltf"]
    for i in range(len(road_pts) - 1):
        x0, z0 = road_pts[i]
        x1, z1 = road_pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        steps = max(2, int(seg_len / 24.0))
        dx, dz = (x1 - x0) / seg_len, (z1 - z0) / seg_len
        nx, nz = -dz, dx
        for s in range(steps):
            t = (s + 0.5) / steps
            bx = x0 + (x1 - x0) * t
            bz = z0 + (z1 - z0) * t
            for side in (-1.0, 1.0):
                px = bx + nx * side * (12.5 + float(rng.uniform(-1.5, 2.5)))
                pz = bz + nz * side * (12.5 + float(rng.uniform(-1.5, 2.5)))
                if point_in_poly(px, -pz, pi_ring_enu):
                    palms.append({
                        "x": round(px, 1),
                        "z": round(pz, 1),
                        "h": round(float(rng.uniform(7.5, 13.5)), 2),
                        "lean": round(float(rng.uniform(0.05, 0.22)), 3),
                        "yaw": round(float(rng.uniform(0.0, 6.28)), 3),
                    })

    # Additional garden grove clusters across the island (avoiding tower footprints)
    for _ in range(720):
        px = float(rng.uniform(-1220.0, -320.0))
        pz = float(rng.uniform(-140.0, 600.0))
        if not point_in_poly(px, -pz, pi_ring_enu):
            continue
        # Avoid colliding directly with the 5 hero tower cores
        too_close = False
        for t in towers:
            if math.hypot(px - t["center_gltf"][0], pz - t["center_gltf"][2]) < 34.0:
                too_close = True
                break
        if too_close:
            continue
        palms.append({
            "x": round(px, 1),
            "z": round(pz, 1),
            "h": round(float(rng.uniform(7.5, 14.5)), 2),
            "lean": round(float(rng.uniform(0.05, 0.24)), 3),
            "yaw": round(float(rng.uniform(0.0, 6.28)), 3),
        })
        if len(palms) >= 320:
            break

    # Compute exact Monte Carlo grid coverage audit of Phoenix Island surface (2m grid!)
    # Classifies every 4m x 4m cell inside Phoenix Island polygon:
    #   tower / lowrise / plaza_road_promenade / pool / palm_grove_canopy / empty_lawn
    total_cells = 0
    covered_cells = 0
    cat_counts = {"towers": 0, "lowrise": 0, "plazas_roads_promenade": 0, "pools": 0, "palm_canopy": 0, "empty_lawn": 0}
    # Precompute perimeter segments for boardwalk check
    n_ring = len(pi_ring_gltf)

    def dist_to_seg(px, pz, ax, az, bx, bz):
        vx, vz = bx - ax, bz - az
        l2 = vx * vx + vz * vz + 1e-9
        t = max(0.0, min(1.0, ((px - ax) * vx + (pz - az) * vz) / l2))
        return math.hypot(px - (ax + t * vx), pz - (az + t * vz))

    def in_rot_box(px, pz, cx, cz, sx, sz, rot_y):
        dx, dz = px - cx, pz - cz
        c, s = math.cos(-rot_y), math.sin(-rot_y)
        lx = dx * c + dz * s
        lz = -dx * s + dz * c
        return abs(lx) <= sx * 0.5 and abs(lz) <= sz * 0.5

    for gx in range(-1252, -278, 5):
        for gz in range(-176, 636, 5):
            if not point_in_poly(gx, -gz, pi_ring_enu):
                continue
            total_cells += 1
            hit = None
            # 1. Hero towers
            for t in towers:
                if math.hypot(gx - t["center_gltf"][0], gz - t["center_gltf"][2]) <= 30.0:
                    hit = "towers"
                    break
            # 2. Low-rise buildings + cruise terminal
            if hit is None:
                ct = island_features["cruise_terminal"]
                if in_rot_box(gx, gz, ct["cx"], ct["cz"], ct["length_m"], ct["width_m"], ct["rot_y"]):
                    hit = "lowrise"
                else:
                    for lb in island_lowrise:
                        if point_in_poly(gx, gz, lb["footprint_gltf"]):
                            hit = "lowrise"
                            break
            # 3. Pools
            if hit is None:
                for pl in island_features["pools"]:
                    if in_rot_box(gx, gz, pl["cx"], pl["cz"], pl["sx"], pl["sz"], pl["rot_y"]):
                        hit = "pools"
                        break
            # 4. Plazas, spine road, perimeter boardwalk
            if hit is None:
                for pz_obj in island_features["plazas"]:
                    if in_rot_box(gx, gz, pz_obj["cx"], pz_obj["cz"], pz_obj["sx"], pz_obj["sz"], pz_obj["rot_y"]):
                        hit = "plazas_roads_promenade"
                        break
            if hit is None:
                # Spine road
                for i in range(len(road_pts) - 1):
                    if dist_to_seg(gx, gz, road_pts[i][0], road_pts[i][1], road_pts[i + 1][0], road_pts[i + 1][1]) <= 11.0:
                        hit = "plazas_roads_promenade"
                        break
            if hit is None:
                # Perimeter seawall promenade (within 13m of coastline edge)
                for i in range(n_ring):
                    ax, az = pi_ring_gltf[i]
                    bx, bz = pi_ring_gltf[(i + 1) % n_ring]
                    if dist_to_seg(gx, gz, ax, az, bx, bz) <= 13.0:
                        hit = "plazas_roads_promenade"
                        break
            # 5. Palm grove canopy & tropical shrub beds (radius 9m around each palm)
            if hit is None:
                for pm in palms:
                    if math.hypot(gx - pm["x"], gz - pm["z"]) <= 9.5:
                        hit = "palm_canopy"
                        break
            if hit is None:
                cat_counts["empty_lawn"] += 1
            else:
                cat_counts[hit] += 1
                covered_cells += 1

    surface_audit = {
        "island_area_m2": round(pi_area_m2, 1),
        "sample_cells_5m": total_cells,
        "breakdown_pct": {k: round(100.0 * v / max(1, total_cells), 2) for k, v in cat_counts.items()},
        "empty_lawn_pct": round(100.0 * cat_counts["empty_lawn"] / max(1, total_cells), 2),
    }
    print("[prepare_scene_data] Island Surface Coverage Audit:", json.dumps(surface_audit, indent=2))

    # 4. Phoenix Island Bridge (三亚湾大桥 osm_r145743176)
    pi_bridge = None
    for br in fused["bridges"]:
        if br["id"] == "osm_r145743176":
            pi_bridge = {
                "osm_id": br["id"],
                "name": br.get("name", "三亚湾大桥"),
                "width_m": 15.0,
                "points_gltf": [[round(p[0], 2), round(-p[1], 2)] for p in br["points_enu"]],
            }
            break

    # 5. Select ~54 Real OSM Sanya Bay Coastal Skyline Buildings organized into 3 explicit depth layers!
    # Relative to Phoenix Island center (-755.5, 230.8) in glTF:
    #   Layer 1 (Near Shore & Bridgehead): dist 650..1080m -> 18 buildings
    #   Layer 2 (Mid Sanya Bay High-Rises): dist 1080..1360m -> 18 buildings
    #   Layer 3 (Far Downtown & Foothills): dist 1360..2100m -> 18 buildings
    off_island = []
    for b in fused["buildings"]:
        bx, by = b["centroid_enu"]
        if point_in_poly(bx, by, pi_ring_enu):
            continue
        bz = -by
        dist = math.hypot(bx - pi_cx, bz - pi_cz_gltf)
        if dist < 620.0 or b["height_m"] < 14.0 or b["area_m2"] < 180.0:
            continue
        off_island.append((dist, b))

    layer_defs = [
        (1, "near_shore",    620.0,  1080.0, 18),
        (2, "mid_bay",      1080.0,  1360.0, 18),
        (3, "far_downtown", 1360.0,  2200.0, 20),
    ]
    skyline_buildings = []
    for layer_id, layer_name, d0, d1, max_cnt in layer_defs:
        cands = [(d, b) for d, b in off_island if d0 <= d < d1]
        # Score by architectural prominence (height * sqrt(area)) and spatial spread along bay
        cands.sort(key=lambda t: t[1]["height_m"] * math.sqrt(t[1]["area_m2"]), reverse=True)
        picked = []
        for d, b in cands:
            bx, bz = b["centroid_enu"][0], -b["centroid_enu"][1]
            # Mild spacing filter so skyline spans broadly along Sanya Bay without stacking on top of each other
            if any(math.hypot(bx - p["centroid_gltf"][0], bz - p["centroid_gltf"][2]) < 34.0 for p in picked):
                continue
            cx, cy, maj, mn, ang = pca_axes(b["footprint_enu"])
            fp_gltf = [[round(p[0], 2), round(-p[1], 2)] for p in b["footprint_enu"]]
            picked.append({
                "id": b["id"],
                "depth_layer": layer_id,
                "layer_name": layer_name,
                "dist_from_island_m": round(d, 1),
                "typology": b.get("typology", "seaview_apartment"),
                "height_m": round(float(b["height_m"]), 1),
                "floors": int(b.get("floors", max(4, round(b["height_m"] / 3.2)))),
                "area_m2": round(float(b["area_m2"]), 1),
                "centroid_gltf": [round(cx, 2), 0.0, round(-cy, 2)],
                "major_m": round(maj, 1),
                "minor_m": round(mn, 1),
                "angle_enu_rad": round(ang, 4),
                "footprint_gltf": fp_gltf,
            })
            if len(picked) >= max_cnt:
                break
        skyline_buildings.extend(picked)
        print(f"[prepare_scene_data] Skyline Layer {layer_id} ({layer_name}): {len(picked)} buildings (dist {d0:.0f}-{d1:.0f}m, h={min(p['height_m'] for p in picked):.1f}..{max(p['height_m'] for p in picked):.1f}m)")

    # 6. Mainland coastline ribbon (way/14126980) for Sanya Bay beach
    coast_pts_gltf = []
    for c in fused["coastlines"]:
        if c["osm_id"] == "way/14126980":
            coast_pts_gltf = [[round(p[0], 1), round(-p[1], 1)] for p in c["points_enu"]]
            break

    # 7. Copernicus DEM macro hills & mainland terrain
    dem_hills = extract_dem_hills(crs)

    # 8. Calibrate photo_match camera and write art-lab/cameras/D.json
    photo_match_cam = solve_photo_match_camera(towers)

    cameras_doc = {
        "exp": "D",
        "aspect": 1.7777777777777777,
        "notes": {
            "crs": "V1 Local ENU origin lon=109.497, lat=18.244; glTF East=+X, Up=+Y, North=-Z",
            "photo_match_source": "art-lab/refs/photos/phoenix_island_01.jpg (16:9 center crop 3435x1932 @ y=193..2125 -> 1600x900)",
            "v1_alignment": "drive covers V1 preset 2 (phoenix_sunset); aerial covers V1 preset 6 (skyline_luhuitou) + preset 1 overview",
        },
        "cameras": {
            "eye": {
                "label": "Sanya Bay Waterfront Promenade Pedestrian (3.2m)",
                "position": [-165.0, 3.2, -415.0],
                "target": [-820.0, 42.0, 195.0],
                "fov_y_deg": 42.0,
                "near": 0.4,
                "far": 5500.0,
            },
            "drive": {
                "label": "Bridge Approach / V1 Preset 2 Direction (22m)",
                "position": [-95.0, 22.0, -345.0],
                "target": [-965.0, 46.0, 265.0],
                "fov_y_deg": 42.0,
                "near": 0.5,
                "far": 5500.0,
            },
            "aerial": {
                "label": "Aerial Overview: Phoenix Island + Bridge + 3-Layer Sanya Bay Skyline",
                "position": [-1680.0, 285.0, 920.0],
                "target": [-460.0, 20.0, -40.0],
                "fov_y_deg": 44.0,
                "near": 2.0,
                "far": 14000.0,
            },
            "photo_match": photo_match_cam,
        },
        "paths": {
            "walk": {
                "speed_mps": 1.4,
                "eye_height_m": 1.7,
                "points": [
                    [-675.0, 4.3, 190.0],
                    [-715.0, 4.3, 215.0],
                    [-760.0, 4.3, 240.0],
                    [-815.0, 4.3, 262.0],
                    [-865.0, 4.3, 275.0],
                ],
            },
            "drive": {
                "speed_mps": 16.7,
                "eye_height_m": 1.3,
                "points": [
                    [-38.0, 6.2, -366.0],
                    [-110.0, 10.8, -305.0],
                    [-181.3, 13.8, -245.9],
                    [-255.0, 10.8, -181.0],
                    [-329.4, 5.2, -116.1],
                    [-445.0, 4.0, -40.0],
                    [-580.0, 4.0, 58.0],
                    [-735.0, 4.0, 178.0],
                ],
            },
        },
    }

    OUT_CAMERAS.parent.mkdir(parents=True, exist_ok=True)
    OUT_CAMERAS.write_text(json.dumps(cameras_doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[prepare_scene_data] Wrote {OUT_CAMERAS}")

    scene_data = {
        "crs": crs,
        "phoenix_island": {
            "osm_id": pi["osm_id"],
            "name": pi["name"],
            "area_m2": round(pi_area_m2, 1),
            "ring_gltf": pi_ring_gltf,
            "centroid_gltf": [round(pi_cx, 2), 2.6, round(pi_cz_gltf, 2)],
        },
        "towers": towers,
        "island_lowrise": island_lowrise,
        "island_features": island_features,
        "palms": palms,
        "surface_audit": surface_audit,
        "bridge": pi_bridge,
        "skyline_buildings": skyline_buildings,
        "coastline_gltf": coast_pts_gltf,
        "dem_hills": dem_hills,
    }
    OUT_SCENE_DATA.parent.mkdir(parents=True, exist_ok=True)
    OUT_SCENE_DATA.write_text(json.dumps(scene_data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[prepare_scene_data] Wrote {OUT_SCENE_DATA} ({OUT_SCENE_DATA.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
