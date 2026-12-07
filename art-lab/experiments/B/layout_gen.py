#!/usr/bin/env python3
"""
Deterministic layout & camera generator for Experiment B (Coastal Road & Coconut Grove).
Uses the true Sanya Bay Road azimuth (168.05 deg, osm_r145743197 from V1 sanya_fused.json)
so Blender Cycles and Three.js r170 share pixel-exact tree placements, road decals,
bollard/lamp positions, and camera/path definitions.
"""
import json
import math
import random
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = Path(__file__).resolve().parent / "assets"
CAMERAS_PATH = REPO_ROOT / "art-lab" / "cameras" / "B.json"

# True Sanya Bay Road straight segment azimuth from V1 data/processed/sanya_fused.json (osm_r145743197)
ROAD_AZIMUTH_DEG = 168.05
AZ_RAD = math.radians(ROAD_AZIMUTH_DEG)
# Three.js CRS: East=+X, Up=+Y, North=-Z (South=+Z)
T_X = math.sin(AZ_RAD)       # +0.207058 (along road SSE)
T_Z = -math.cos(AZ_RAD)      # +0.978329
# Right-hand sea direction (WSW, toward Sanya Bay): T x Up
R_X = -T_Z                   # -0.978329
R_Z = T_X                    # +0.207058

# Road cross-section (u > 0 toward Sanya Bay sea, u < 0 toward inland/city)
ROAD_LEN_TOTAL = 360.0       # [-180, +180] so 20s @ 16.7m/s (334m) drive path never loops
CORE_SECTION_LEN = 250.0     # [-125, +125] core documented Sanya Bay Road section


def local_to_three(s: float, u: float, y: float = 0.0):
    return [
        round(s * T_X + u * R_X, 4),
        round(y, 4),
        round(s * T_Z + u * R_Z, 4),
    ]


def ground_height_at_u(u: float) -> float:
    """Continuous cross-section elevation matching both Blender and Three.js terrain."""
    if -12.0 <= u <= -1.5 or 1.5 <= u <= 12.0:
        # Slight road crown (+0.03m at lane center)
        lane_mid = -6.75 if u < 0 else 6.75
        return 0.03 * max(0.0, 1.0 - ((u - lane_mid) / 5.25) ** 2)
    if -1.5 < u < 1.5:
        return 0.18
    if -16.0 <= u < -12.0 or 12.0 < u <= 16.0:
        return 0.16
    if u < -16.0:
        return 0.16 + 0.015 * min(10.0, -16.0 - u)
    if 16.0 < u <= 36.0:
        # 20m coconut grove gently slopes toward beach
        t = (u - 16.0) / 20.0
        return 0.16 * (1.0 - t) - 0.12 * t
    if 36.0 < u <= 58.0:
        # Sandy beach slope down to waterline
        t = (u - 36.0) / 22.0
        return -0.12 * (1.0 - t) - 0.95 * t
    return -0.95


def compute_nnd_stats(points_su):
    """Compute nearest-neighbor distance (NND) mean, std, and CV = std / mean."""
    n = len(points_su)
    if n < 2:
        return {"count": n, "nnd_mean": 0.0, "nnd_std": 0.0, "nnd_cv": 0.0}
    nnds = []
    for i in range(n):
        si, ui = points_su[i]
        best = 1e9
        for j in range(n):
            if i == j:
                continue
            d = math.hypot(si - points_su[j][0], ui - points_su[j][1])
            if d < best:
                best = d
        nnds.append(best)
    mean = sum(nnds) / n
    var = sum((x - mean) ** 2 for x in nnds) / n
    std = math.sqrt(var)
    cv = std / mean if mean > 1e-6 else 0.0
    return {
        "count": n,
        "nnd_mean": round(mean, 4),
        "nnd_std": round(std, 4),
        "nnd_cv": round(cv, 4),
        "nnd_min": round(min(nnds), 4),
        "nnd_max": round(max(nnds), 4),
    }


def compute_row_spacing_cv(s_values):
    """Compute spacing CV along a roadside tree row."""
    if len(s_values) < 3:
        return 0.0
    sv = sorted(s_values)
    gaps = [sv[i + 1] - sv[i] for i in range(len(sv) - 1)]
    mean = sum(gaps) / len(gaps)
    std = math.sqrt(sum((g - mean) ** 2 for g in gaps) / len(gaps))
    return round(std / mean, 4) if mean > 1e-6 else 0.0


def generate_row_s(rng: random.Random, s_min: float, s_max: float, target_count: int, jitter_ratio: float = 0.42):
    """Generate non-uniform roadside s positions with natural micro-clumping & gaps (CV ~0.32-0.44)."""
    raw_gaps = []
    for i in range(target_count):
        r = rng.random()
        if r < 0.34:
            g = rng.uniform(0.38, 0.68)
        elif r > 0.72:
            g = rng.uniform(1.38, 2.05)
        else:
            g = rng.uniform(0.76, 1.24)
        raw_gaps.append(g)
    total = sum(raw_gaps)
    span = s_max - s_min
    s_list = []
    acc = s_min
    for i in range(target_count):
        acc += (raw_gaps[i] / total) * span
        s_val = acc - 0.5 * (raw_gaps[i] / total) * span
        s_list.append(max(s_min + 0.5, min(s_max - 0.5, s_val)))
    s_list.sort()
    return s_list


def poisson_grove(
    rng: random.Random,
    s_min: float,
    s_max: float,
    u_min: float,
    u_max: float,
    target_n: int,
    base_min_dist: float,
    existing_su=None,
):
    """Density-modulated Poisson-disk sampling producing organic groves with CV in [0.30, 0.45]."""
    pts = list(existing_su or [])
    added = []
    attempts = 0
    max_attempts = target_n * 180

    # Create 4 organic dense palm clusters & 3 open lawn/view pockets along the 360m corridor
    cluster_centers = [
        (-130.0, 24.0), (-55.0, 22.0), (12.0, 26.0), (88.0, 23.0), (145.0, 25.0)
    ]

    while len(added) < target_n and attempts < max_attempts:
        attempts += 1
        s = rng.uniform(s_min, s_max)
        u = rng.uniform(u_min, u_max)
        # Modulate local minimum distance: tighter inside organic clusters, looser in open pockets
        near_cluster = min(math.hypot((s - cs) * 0.45, u - cu) for cs, cu in cluster_centers)
        if near_cluster < 14.0:
            local_min = base_min_dist * 0.62
        elif near_cluster > 26.0:
            local_min = base_min_dist * 1.48
        else:
            local_min = base_min_dist * rng.uniform(0.85, 1.25)

        ok = True
        for ps, pu in pts:
            if math.hypot(s - ps, u - pu) < local_min:
                ok = False
                break
        if ok:
            pts.append((s, u))
            added.append((s, u))
    return added


def make_palm_record(
    rng: random.Random,
    s: float,
    u: float,
    zone: str,
    variant_id: int,
    lean_bias_sea: float = 1.0,
    scale_range=(0.82, 1.22),
):
    y = ground_height_at_u(u)
    scale = round(rng.uniform(*scale_range), 3)
    # Natural lean toward sea (+u, i.e. heading ~258 deg) with organic spread +/- 42 deg
    # In local model space, palm variants lean toward +X; we align model +X near sea vector R
    sea_yaw = math.atan2(-R_Z, R_X)  # Three.js Y-rotation aligning local +X to (R_X, 0, R_Z)
    yaw_jitter = math.radians(rng.uniform(-48.0, 48.0) if lean_bias_sea > 0.5 else rng.uniform(-180.0, 180.0))
    yaw = round(sea_yaw + yaw_jitter, 4)
    tilt_deg = round(rng.uniform(2.0, 9.5) * lean_bias_sea, 2)
    # 18% of hero palms explicitly flagged with heavier dead fronds / dry tint
    has_dead_fronds = (variant_id in (3, 7)) or (rng.random() < 0.16)
    return {
        "species": "coconut_palm",
        "variant": variant_id,  # 1..8
        "zone": zone,
        "s": round(s, 3),
        "u": round(u, 3),
        "pos": local_to_three(s, u, y),
        "yaw": yaw,
        "tilt_deg": tilt_deg,
        "scale": scale,
        "phase": round(rng.uniform(0.0, math.tau), 3),
        "has_dead_fronds": has_dead_fronds,
        "tint": round(rng.uniform(0.90, 1.08), 3),
    }


def generate_shared_road_furniture():
    """Shared granite bollards, street lamps, and understory shrubs for realistic coastal context."""
    rng = random.Random(202604)
    # Granite coastal bollards along sea-side edge of grove promenade (u = 35.6m, inspired by sanya_bay_02.jpg)
    bollards = []
    s = -172.0
    while s <= 172.0:
        u = 35.6
        bollards.append({
            "s": round(s, 2),
            "u": u,
            "pos": local_to_three(s, u, ground_height_at_u(u)),
            "yaw": round(math.atan2(-R_Z, R_X), 4),
        })
        s += 4.5

    # Coastal double-arm median street lamps every 28m
    lamps = []
    s = -168.0
    while s <= 168.0:
        u = 0.0
        lamps.append({
            "s": round(s, 2),
            "u": u,
            "pos": local_to_three(s, u, ground_height_at_u(u)),
            "yaw": round(math.atan2(-T_Z, T_X), 4),
        })
        s += 28.0

    # Understory coastal shrubs in median & grove pockets
    shrubs = []
    for _ in range(110):
        zone = "median" if rng.random() < 0.35 else "grove"
        s = rng.uniform(-172.0, 172.0)
        u = rng.uniform(-0.85, 0.85) if zone == "median" else rng.uniform(16.8, 34.0)
        shrubs.append({
            "zone": zone,
            "s": round(s, 2),
            "u": round(u, 2),
            "pos": local_to_three(s, u, ground_height_at_u(u)),
            "scale": round(rng.uniform(0.65, 1.35), 3),
            "yaw": round(rng.uniform(0.0, math.tau), 3),
        })

    # B1 road wear decals: asphalt patches, manholes, sand encroachment patches
    patches = []
    for _ in range(28):
        s = rng.uniform(-165.0, 165.0)
        side = 1 if rng.random() < 0.6 else -1
        u = side * rng.uniform(2.2, 11.0)
        patches.append({
            "s": round(s, 2),
            "u": round(u, 2),
            "pos": local_to_three(s, u, ground_height_at_u(u) + 0.012),
            "length": round(rng.uniform(2.4, 7.5), 2),
            "width": round(rng.uniform(1.6, 3.6), 2),
            "yaw": round(rng.uniform(-0.08, 0.08), 4),
            "darkness": round(rng.uniform(0.55, 0.82), 3),
        })

    manholes = []
    for s_m in range(-162, 168, 22):
        # Alternate sea-side and inland-side curb lanes
        for side_u in (11.15, -11.15):
            if rng.random() < 0.72:
                sj = s_m + rng.uniform(-2.5, 2.5)
                manholes.append({
                    "s": round(sj, 2),
                    "u": side_u,
                    "pos": local_to_three(sj, side_u, ground_height_at_u(side_u) + 0.014),
                    "radius": 0.42,
                })

    sand_drifts = []
    for _ in range(36):
        s = rng.uniform(-168.0, 168.0)
        u = rng.uniform(14.8, 16.4)
        sand_drifts.append({
            "s": round(s, 2),
            "u": round(u, 2),
            "pos": local_to_three(s, u, 0.168),
            "length": round(rng.uniform(3.0, 9.0), 2),
            "width": round(rng.uniform(1.4, 3.2), 2),
            "yaw": round(rng.uniform(-0.22, 0.22), 4),
        })

    return {
        "bollards": bollards,
        "lamps": lamps,
        "shrubs": shrubs,
        "patches": patches,
        "manholes": manholes,
        "sand_drifts": sand_drifts,
    }


def build_layout_B1(furniture):
    """B1: 156 Hero Coconut Palms (8 variants) - roadside rows + jitter + Poisson coastal grove."""
    rng = random.Random(10101)
    trees = []
    all_su = []

    # 1. Sea-side 4m sidewalk tree pits (u = 12.75m, casts noon shadow onto sidewalk & bikeway)
    s_sea_row = generate_row_s(rng, -170.0, 170.0, 26)
    for idx, s in enumerate(s_sea_row):
        u = 12.75 + rng.uniform(-0.18, 0.18)
        vid = (idx % 8) + 1
        trees.append(make_palm_record(rng, s, u, "sidewalk_sea", vid, lean_bias_sea=1.0, scale_range=(0.88, 1.18)))
        all_su.append((s, u))

    # 2. Central median palms (u = 0.0m, casts noon shadow directly across sea-side 3 lanes!)
    s_med_row = generate_row_s(rng, -168.0, 168.0, 22)
    for idx, s in enumerate(s_med_row):
        u = rng.uniform(-0.35, 0.35)
        vid = ((idx * 3 + 1) % 8) + 1
        trees.append(make_palm_record(rng, s, u, "median", vid, lean_bias_sea=0.75, scale_range=(0.90, 1.20)))
        all_su.append((s, u))

    # 3. Inland-side sidewalk & edge palms (u = -13.2..-19.5, casts noon shadow onto inland lanes!)
    s_inland_row = generate_row_s(rng, -170.0, 170.0, 24)
    for idx, s in enumerate(s_inland_row):
        u = -13.1 + rng.uniform(-0.25, 0.25) if idx % 3 != 0 else rng.uniform(-21.5, -16.8)
        vid = ((idx * 5 + 2) % 8) + 1
        trees.append(make_palm_record(rng, s, u, "inland", vid, lean_bias_sea=0.85, scale_range=(0.92, 1.24)))
        all_su.append((s, u))

    # 4. 20m Coastal Coconut Grove (u = 16.8..34.8m, density-modulated Poisson disk)
    grove_pts = poisson_grove(rng, -172.0, 172.0, 16.8, 34.8, 84, base_min_dist=5.4, existing_su=all_su)
    for idx, (s, u) in enumerate(grove_pts):
        vid = (idx % 8) + 1
        trees.append(make_palm_record(rng, s, u, "coastal_grove", vid, lean_bias_sea=1.15, scale_range=(0.78, 1.28)))
        all_su.append((s, u))

    stats_all = compute_nnd_stats(all_su)
    stats_grove = compute_nnd_stats(grove_pts)
    row_cv = compute_row_spacing_cv(s_sea_row)
    dead_count = sum(1 for t in trees if t["has_dead_fronds"])

    return {
        "variant": "B1",
        "road_azimuth_deg": ROAD_AZIMUTH_DEG,
        "road_length_m": ROAD_LEN_TOTAL,
        "core_section_m": CORE_SECTION_LEN,
        "stats": {
            "tree_count": len(trees),
            "dead_frond_trees": dead_count,
            "dead_frond_ratio": round(dead_count / max(1, len(trees)), 3),
            "distinct_silhouettes": 8,
            "all_trees_nnd": stats_all,
            "grove_nnd": stats_grove,
            "sea_sidewalk_row_cv": row_cv,
        },
        "trees": trees,
        "furniture": furniture,
    }


def build_layout_B2(b1_layout, furniture):
    """B2: Exactly 3x coconut palm density of B1 (468 palms) for LOD0 + 8-azimuth Impostor."""
    rng = random.Random(20202)
    target_total = b1_layout["stats"]["tree_count"] * 3
    trees = []
    all_su = []

    # Start with denser roadside rows (proportional 3x across zones so overall NND CV stays in [0.30, 0.45])
    s_sea = generate_row_s(rng, -172.0, 172.0, 62)
    for idx, s in enumerate(s_sea):
        u = 12.75 + rng.uniform(-0.22, 0.22)
        vid = (idx % 8) + 1
        trees.append(make_palm_record(rng, s, u, "sidewalk_sea", vid, lean_bias_sea=1.0, scale_range=(0.82, 1.22)))
        all_su.append((s, u))

    s_med = generate_row_s(rng, -170.0, 170.0, 56)
    for idx, s in enumerate(s_med):
        u = rng.uniform(-0.65, 0.65)
        vid = ((idx * 3 + 2) % 8) + 1
        trees.append(make_palm_record(rng, s, u, "median", vid, lean_bias_sea=0.8, scale_range=(0.85, 1.22)))
        all_su.append((s, u))

    s_in = generate_row_s(rng, -172.0, 172.0, 74)
    for idx, s in enumerate(s_in):
        u = -13.1 + rng.uniform(-0.30, 0.30) if idx % 2 == 0 else rng.uniform(-22.5, -16.5)
        vid = ((idx * 5 + 1) % 8) + 1
        trees.append(make_palm_record(rng, s, u, "inland", vid, lean_bias_sea=0.85, scale_range=(0.82, 1.26)))
        all_su.append((s, u))

    # Fill remaining trees in dense 20m coastal coconut grove (+ back-edge beach palms)
    remaining = target_total - len(trees)
    grove_pts = poisson_grove(rng, -174.0, 174.0, 16.5, 35.4, remaining, base_min_dist=3.0, existing_su=all_su)
    while len(grove_pts) < remaining:
        s = rng.uniform(-174.0, 174.0)
        u = rng.uniform(16.5, 35.4)
        if all(math.hypot(s - ps, u - pu) >= 2.0 for ps, pu in all_su):
            grove_pts.append((s, u))
            all_su.append((s, u))
    for idx, (s, u) in enumerate(grove_pts):
        vid = (idx % 8) + 1
        trees.append(make_palm_record(rng, s, u, "coastal_grove", vid, lean_bias_sea=1.15, scale_range=(0.72, 1.30)))
        if (s, u) not in all_su:
            all_su.append((s, u))

    # Recompute exact all_su from trees
    all_su = [(t["s"], t["u"]) for t in trees]
    grove_su = [(t["s"], t["u"]) for t in trees if t["zone"] == "coastal_grove"]
    stats_all = compute_nnd_stats(all_su)
    stats_grove = compute_nnd_stats(grove_su)
    row_cv = compute_row_spacing_cv(s_sea)
    dead_count = sum(1 for t in trees if t["has_dead_fronds"])

    return {
        "variant": "B2",
        "road_azimuth_deg": ROAD_AZIMUTH_DEG,
        "road_length_m": ROAD_LEN_TOTAL,
        "core_section_m": CORE_SECTION_LEN,
        "stats": {
            "tree_count": len(trees),
            "density_ratio_vs_B1": round(len(trees) / max(1, b1_layout["stats"]["tree_count"]), 3),
            "dead_frond_trees": dead_count,
            "dead_frond_ratio": round(dead_count / max(1, len(trees)), 3),
            "distinct_silhouettes": 8,
            "all_trees_nnd": stats_all,
            "grove_nnd": stats_grove,
            "sea_sidewalk_row_cv": row_cv,
        },
        "trees": trees,
        "furniture": furniture,
    }


def build_layout_B3(furniture):
    """
    B3: Shade-First Composition (F3) - Mixed species:
      - Terminalia mantaly (小叶榄仁, 3 variants): signature tiered pagoda street trees in central median & inland sidewalk
      - Ficus microcarpa (榕树, 3 variants): broad shady banyan canopies along sidewalks & grove edge
      - Stylized solid-leaf Coconut Palm (4 variants): coastal palm grove & beach edge
      Total = 10 distinct tree silhouettes!
    """
    rng = random.Random(30303)
    trees = []
    all_su = []

    def add_tree(species: str, variant: int, zone: str, s: float, u: float, scale_rng, lean_sea=0.3):
        y = ground_height_at_u(u)
        sea_yaw = math.atan2(-R_Z, R_X)
        yaw = round(sea_yaw + math.radians(rng.uniform(-35, 35) if lean_sea > 0.6 else rng.uniform(-180, 180)), 4)
        trees.append({
            "species": species,
            "variant": variant,
            "zone": zone,
            "s": round(s, 3),
            "u": round(u, 3),
            "pos": local_to_three(s, u, y),
            "yaw": yaw,
            "tilt_deg": round(rng.uniform(1.5, 7.0) * lean_sea, 2),
            "scale": round(rng.uniform(*scale_rng), 3),
            "phase": round(rng.uniform(0.0, math.tau), 3),
            "tint": round(rng.uniform(0.92, 1.08), 3),
        })
        all_su.append((s, u))

    # 1. Central median: iconic Terminalia mantaly (小叶榄仁) tiered shade avenue (casts crisp rhythmic shade on 6 lanes!)
    s_med = generate_row_s(rng, -168.0, 168.0, 28)
    for idx, s in enumerate(s_med):
        u = rng.uniform(-0.28, 0.28)
        sp = "terminalia" if idx % 5 != 0 else "banyan"
        vid = (idx % 3) + 1
        add_tree(sp, vid, "median", s, u, (0.88, 1.16) if sp == "terminalia" else (0.76, 0.94), lean_sea=0.1)

    # 2. Sea-side 4m sidewalk: alternating Ficus Banyan (broad deep shade) & Coconut Palms
    s_sea = generate_row_s(rng, -170.0, 170.0, 26)
    for idx, s in enumerate(s_sea):
        u = 12.85 + rng.uniform(-0.18, 0.18)
        if idx % 3 == 0:
            add_tree("banyan", (idx % 3) + 1, "sidewalk_sea", s, u + 0.35, (0.85, 1.12), lean_sea=0.15)
        elif idx % 3 == 1:
            add_tree("terminalia", (idx % 3) + 1, "sidewalk_sea", s, u, (0.86, 1.12), lean_sea=0.1)
        else:
            add_tree("coconut_palm", (idx % 4) + 1, "sidewalk_sea", s, u, (0.90, 1.18), lean_sea=1.0)

    # 3. Inland sidewalk & boulevard edge: Banyan + Terminalia shade wall (projects shade over inland lanes!)
    s_in = generate_row_s(rng, -170.0, 170.0, 28)
    for idx, s in enumerate(s_in):
        u = -13.2 + rng.uniform(-0.25, 0.25) if idx % 4 != 0 else rng.uniform(-20.5, -16.8)
        if idx % 2 == 0:
            add_tree("banyan", (idx % 3) + 1, "inland", s, u, (0.90, 1.22), lean_sea=0.12)
        else:
            add_tree("terminalia", (idx % 3) + 1, "inland", s, u, (0.90, 1.18), lean_sea=0.1)

    # 4. 20m Coastal Grove: Lush mix of stylized Coconut Palms (65%) + Banyan shade islands (22%) + Terminalia (13%)
    grove_pts = poisson_grove(rng, -172.0, 172.0, 17.2, 34.8, 86, base_min_dist=5.2, existing_su=all_su)
    for idx, (s, u) in enumerate(grove_pts):
        if u > 27.5:
            # Near beach: mostly ocean-leaning coconut palms
            add_tree("coconut_palm", (idx % 4) + 1, "coastal_grove", s, u, (0.82, 1.25), lean_sea=1.1)
        else:
            r = rng.random()
            if r < 0.52:
                add_tree("coconut_palm", (idx % 4) + 1, "coastal_grove", s, u, (0.84, 1.24), lean_sea=1.0)
            elif r < 0.80:
                add_tree("banyan", (idx % 3) + 1, "coastal_grove", s, u, (0.82, 1.18), lean_sea=0.15)
            else:
                add_tree("terminalia", (idx % 3) + 1, "coastal_grove", s, u, (0.86, 1.16), lean_sea=0.1)

    species_counts = {}
    for t in trees:
        species_counts[t["species"]] = species_counts.get(t["species"], 0) + 1

    stats_all = compute_nnd_stats(all_su)
    stats_grove = compute_nnd_stats(grove_pts)
    row_cv = compute_row_spacing_cv(s_sea)

    return {
        "variant": "B3",
        "road_azimuth_deg": ROAD_AZIMUTH_DEG,
        "road_length_m": ROAD_LEN_TOTAL,
        "core_section_m": CORE_SECTION_LEN,
        "stats": {
            "tree_count": len(trees),
            "species_counts": species_counts,
            "distinct_silhouettes": 10,
            "all_trees_nnd": stats_all,
            "grove_nnd": stats_grove,
            "sea_sidewalk_row_cv": row_cv,
        },
        "trees": trees,
        "furniture": furniture,
    }


def build_cameras_json():
    """Write art-lab/cameras/B.json matching parity.json schema."""
    # Eye camera: 1.7m on sea-side 4m sidewalk (clear sightline down tactile blind path, hero palms, road edge & shadows)
    eye_pos = local_to_three(-19.2, 14.35, 1.7 + 0.16)
    eye_tgt = local_to_three(24.0, 15.1, 2.7)

    # Drive camera: 1.3m in middle lane of sea-side 3-lane carriageway (SSE direction)
    drive_pos = local_to_three(-82.0, 6.75, 1.3 + 0.03)
    drive_tgt = local_to_three(38.0, 7.6, 2.3)

    # Aerial camera: 175m high over Sanya Bay looking obliquely across beach -> 20m grove -> 6-lane road -> inland edge
    aerial_pos = local_to_three(-105.0, 125.0, 175.0)
    aerial_tgt = local_to_three(8.0, 10.0, 0.0)

    # Walk path: 1.4 m/s @ 1.7m over 20s = 28m along sea-side 4m sidewalk (with gentle sightline weave)
    walk_pts = [
        local_to_three(-16.0, 14.15, 1.86),
        local_to_three(-6.0, 14.35, 1.86),
        local_to_three(4.0, 14.20, 1.86),
        local_to_three(14.0, 14.40, 1.86),
        local_to_three(24.0, 14.15, 1.86),
    ]

    # Drive path: 16.7 m/s (60 km/h) @ 1.3m over 20s = 334m straight along sea-side middle lane (s = -165 -> +175)
    drive_pts = [
        local_to_three(-165.0, 6.75, 1.33),
        local_to_three(-80.0, 6.75, 1.33),
        local_to_three(5.0, 6.75, 1.33),
        local_to_three(90.0, 6.75, 1.33),
        local_to_three(175.0, 6.75, 1.33),
    ]

    return {
        "exp": "B",
        "aspect": 1.7777777777777777,
        "road_reference": {
            "name": "三亚湾路 (Sanya Bay Road)",
            "source_id": "osm_r145743197",
            "source_file": "data/processed/sanya_fused.json",
            "azimuth_deg": ROAD_AZIMUTH_DEG,
            "core_length_m": CORE_SECTION_LEN,
            "total_corridor_m": ROAD_LEN_TOTAL,
        },
        "cameras": {
            "eye": {
                "label": "B Eye 1.7m (Sea-Side Sidewalk & Coconut Grove)",
                "position": eye_pos,
                "target": eye_tgt,
                "fov_y_deg": 45.0,
                "near": 0.1,
                "far": 2500.0,
            },
            "drive": {
                "label": "B Drive 1.3m (6-Lane Sanya Bay Road 60km/h)",
                "position": drive_pos,
                "target": drive_tgt,
                "fov_y_deg": 45.0,
                "near": 0.1,
                "far": 2500.0,
            },
            "aerial": {
                "label": "B Aerial 175m (Road + 20m Grove + Beach Overview)",
                "position": aerial_pos,
                "target": aerial_tgt,
                "fov_y_deg": 45.0,
                "near": 1.0,
                "far": 3000.0,
            },
        },
        "paths": {
            "walk": {
                "speed_mps": 1.4,
                "eye_height_m": 1.86,
                "points": walk_pts,
            },
            "drive": {
                "speed_mps": 16.7,
                "eye_height_m": 1.33,
                "points": drive_pts,
            },
            "aerial": {
                "speed_mps": 18.0,
                "orbit": {
                    "center": [0.0, 0.0, 0.0],
                    "radius": 150.0,
                    "height": 175.0,
                    "target_y": 2.0,
                },
            },
        },
    }


def main():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    furniture = generate_shared_road_furniture()

    b1 = build_layout_B1(furniture)
    b2 = build_layout_B2(b1, furniture)
    b3 = build_layout_B3(furniture)
    cams = build_cameras_json()

    (ASSETS_DIR / "layout_B1.json").write_text(json.dumps(b1, indent=2), encoding="utf-8")
    (ASSETS_DIR / "layout_B2.json").write_text(json.dumps(b2, indent=2), encoding="utf-8")
    (ASSETS_DIR / "layout_B3.json").write_text(json.dumps(b3, indent=2), encoding="utf-8")
    CAMERAS_PATH.write_text(json.dumps(cams, indent=2), encoding="utf-8")

    for name, lay in [("B1", b1), ("B2", b2), ("B3", b3)]:
        st = lay["stats"]
        print(
            f"[{name}] trees={st['tree_count']} silhouettes={st['distinct_silhouettes']} "
            f"all_NND_CV={st['all_trees_nnd']['nnd_cv']} (mean={st['all_trees_nnd']['nnd_mean']}m) "
            f"grove_NND_CV={st['grove_nnd']['nnd_cv']} row_CV={st['sea_sidewalk_row_cv']}"
        )
    print(f"Wrote cameras to {CAMERAS_PATH}")


if __name__ == "__main__":
    main()
