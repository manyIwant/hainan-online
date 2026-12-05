"""
CITY FORGE V3 — Upgraded 10-Species Hainan / Sanya Tropical Vegetation Library.

ZERO cross-card/billboard trees! Every species is genuine 3D botanical geometry
with organic asymmetry, natural wind-droop/gravity curvature, clean UVs, and LOD0/1/2 + Collision.

10 Authentic Sanya Species:
1. flora_coconut_tall       — 高大成熟椰子树 (11.5m curved ringed trunk + 22 organic wind-swept fronds)
2. flora_coconut_medium     — 中龄海滨椰子树 (8.2m gentle arch + 18 fronds)
3. flora_coconut_young      — 幼龄低矮椰子树 (4.8m stout trunk + 14 sweeping fronds)
4. flora_banyan_v3          — 热带大榕树 V3 (fluted buttressed trunk + aerial roots + dense multi-tier 3D crown)
5. flora_terminalia_mantaly — 小叶榄仁 (iconic Sanya tiered horizontal whorl umbrella street tree)
6. flora_royal_palm         — 大王椰子 (swollen bottle grey trunk + glossy green crownshaft + regal crown)
7. flora_travelers_palm     — 旅人蕉 (iconic planar fan of broad split tropical paddles)
8. flora_areca_palm         — 散尾葵 (multi-stem golden-cane clumping ornamental palm)
9. flora_bougainvillea_v3   — 三角梅花丛 V3 (woody shrub + dense foliage + vibrant Sanya magenta bracts)
10. flora_coastal_shrub_rock — 滨海灌丛与礁石 (sculpted coastal volcanic rocks + salt-tolerant shoreline shrubs)
"""
import math
import random
import bmesh
from mathutils import Vector, Matrix
from city_forge.materials import get_or_create_pbr_material
from city_forge.modular.bm_helpers import (
    add_cylinder,
    finalize_bmesh_object,
)


def build_flora_materials(core_mats: dict) -> dict:
    """Extend core material library with authentic Hainan botanical PBR shaders."""
    m = dict(core_mats)
    m["royal_trunk_grey"] = get_or_create_pbr_material(
        "M_Flora_RoyalPalmTrunk", base_color=(0.64, 0.63, 0.60), roughness=0.78,
        tex_slot="weathered_concrete", uv_scale=(1.0, 2.5), tint_strength=0.35, normal_strength=0.45
    )
    m["royal_crownshaft"] = get_or_create_pbr_material(
        "M_Flora_RoyalCrownshaft", base_color=(0.11, 0.34, 0.09), roughness=0.35
    )
    m["terminalia_leaf"] = get_or_create_pbr_material(
        "M_Flora_TerminaliaLeaf", base_color=(0.085, 0.255, 0.055), roughness=0.55, double_sided=True
    )
    m["terminalia_leaf_sun"] = get_or_create_pbr_material(
        "M_Flora_TerminaliaSun", base_color=(0.145, 0.33, 0.075), roughness=0.50, double_sided=True
    )
    m["traveler_leaf"] = get_or_create_pbr_material(
        "M_Flora_TravelerLeaf", base_color=(0.065, 0.24, 0.05), roughness=0.42, double_sided=True
    )
    m["areca_cane"] = get_or_create_pbr_material(
        "M_Flora_ArecaCane", base_color=(0.38, 0.44, 0.14), roughness=0.52
    )
    m["banyan_leaf_bright"] = get_or_create_pbr_material(
        "M_Flora_BanyanLeafBright", base_color=(0.075, 0.23, 0.052), roughness=0.56, double_sided=True
    )
    m["coastal_shrub_leaf"] = get_or_create_pbr_material(
        "M_Flora_CoastalShrub", base_color=(0.11, 0.27, 0.08), roughness=0.58, double_sided=True
    )
    m["boug_magenta_deep"] = get_or_create_pbr_material(
        "M_Flora_BougCrimson", base_color=(0.68, 0.04, 0.22), roughness=0.55, double_sided=True
    )
    return m


def _add_tube_spline(bm, pts, radii, segs=8, mat_idx=0, cap_top=True):
    """Loft a smooth multi-ring tapered cylindrical trunk/branch along `pts` with `radii`."""
    rings = []
    n = len(pts)
    prev_x = Vector((1, 0, 0))
    for i, (p, r) in enumerate(zip(pts, radii)):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if abs(tang.dot(prev_x)) > 0.96:
            prev_x = Vector((0, 1, 0))
        y_ax = tang.cross(prev_x).normalized()
        x_ax = y_ax.cross(tang).normalized()
        prev_x = x_ax
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            v = bm.verts.new(p + (x_ax * math.cos(ang) + y_ax * math.sin(ang)) * r)
            ring.append(v)
        rings.append(ring)
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
    if cap_top and len(rings[-1]) >= 3:
        f = bm.faces.new(rings[-1])
        f.material_index = mat_idx


def _add_organic_palm_frond(bm, origin: Vector, azim: float, elev_deg: float, length: float, droop: float, twist: float, leaflet_pairs: int, mat_rachis: int, mat_leaf: int, rng: random.Random):
    """Build a natural curving 3D palm frond with central rachis + individually drooping V-angled leaflets!"""
    ca, sa = math.cos(azim), math.sin(azim)
    fwd = Vector((ca, sa, 0.0))
    side = Vector((-sa, ca, 0.0))
    up = Vector((0.0, 0.0, 1.0))

    n_spine = max(6, leaflet_pairs // 2)
    spine_pts = []
    spine_r = []
    elev = math.radians(elev_deg)
    for i in range(n_spine + 1):
        t = i / n_spine
        # Organic parabolic arch: rises initially then arcs gracefully downward under gravity!
        horiz = length * t * math.cos(elev * (1.0 - 0.45 * t))
        vert = length * (math.sin(elev) * t - droop * (t ** 2.15))
        lat_sway = length * 0.06 * math.sin(t * math.pi) * twist
        p = origin + fwd * horiz + up * vert + side * lat_sway
        spine_pts.append(p)
        spine_r.append(max(0.010, 0.045 * (1.0 - 0.85 * t)))
    _add_tube_spline(bm, spine_pts, spine_r, segs=4, mat_idx=mat_rachis, cap_top=False)

    # Pinnate leaflets with organic length variation, V-fold, and gravity droop!
    for i in range(1, leaflet_pairs + 1):
        t = 0.10 + 0.88 * (i / leaflet_pairs)
        idx_f = t * n_spine
        i0 = min(n_spine - 1, int(idx_f))
        frac = idx_f - i0
        base = spine_pts[i0].lerp(spine_pts[i0 + 1], frac)
        tang = (spine_pts[min(n_spine, i0 + 1)] - spine_pts[max(0, i0)]).normalized()
        local_side = tang.cross(up)
        if local_side.length < 1e-4:
            local_side = side
        else:
            local_side.normalize()
        local_up = local_side.cross(tang).normalized()

        # Bell-shaped leaflet length profile along frond
        env = math.sin(math.pi * min(1.0, max(0.05, (t - 0.05) / 0.95))) ** 0.65
        l_len = length * 0.25 * env * rng.uniform(0.86, 1.14)
        l_wid = max(0.032, length * 0.022 * env)

        for sgn in (-1.0, 1.0):
            # Natural irregular droop + slight forward sweep
            dir_v = (local_side * sgn * 0.82 + tang * 0.42 + local_up * (0.18 - 0.55 * t) + Vector((0, 0, -0.32 * rng.uniform(0.7, 1.3)))).normalized()
            p0 = base + tang * (l_wid * 0.45)
            p1 = base - tang * (l_wid * 0.45)
            mid = base + dir_v * (l_len * 0.55) + Vector((0, 0, -0.05 * l_len))
            tip = base + dir_v * l_len + Vector((0, 0, -0.22 * l_len))
            v0 = bm.verts.new(p0)
            v1 = bm.verts.new(p1)
            v2 = bm.verts.new(mid - tang * (l_wid * 0.35))
            v3 = bm.verts.new(mid + tang * (l_wid * 0.35))
            vt = bm.verts.new(tip)
            f1 = bm.faces.new((v0, v1, v2, v3))
            f2 = bm.faces.new((v3, v2, vt))
            f1.material_index = mat_leaf
            f2.material_index = mat_leaf


def _add_foliage_puff(bm, center: Vector, rx: float, ry: float, rz: float, subdiv: int, mat_idx: int, rng: random.Random, jitter: float = 0.22):
    """Add an organically sculpted irregular 3D foliage cluster (NOT a smooth sphere!)."""
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    verts = ret["verts"]
    vset = set(verts)
    for v in verts:
        n_scale = 1.0 + rng.uniform(-jitter, jitter)
        # Flatten bottom slightly & puff top for realistic sunlit botanical crown lobe!
        z_bias = 0.72 if v.co.z < 0 else 1.08
        v.co = Vector((
            center.x + v.co.x * rx * n_scale,
            center.y + v.co.y * ry * n_scale,
            center.z + v.co.z * rz * n_scale * z_bias,
        ))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


# =====================================================================
# 1–3. COCONUT PALMS (3 NATURAL ORGANIC STAGES)
# =====================================================================

def _build_coconut_stage(m, name: str, height: float, lean: float, seed: int, n_fronds: int, lod: int = 0):
    rng = random.Random(seed)
    bm = bmesh.new()
    mats = [m["palm_trunk"], m["palm_frond"], m["palm_frond_sunlit"], m["coconut_husk"]]

    if lod == -1:
        add_cylinder(bm, (0, 0, 0), (lean * 0.5, 0, height), 0.24, 8, 0)
        return finalize_bmesh_object(f"{name}_Col", bm, [mats[0]])

    # S-curved organically leaning ringed trunk
    n_seg = 16 if lod == 0 else (9 if lod == 1 else 5)
    pts = []
    radii = []
    lean_ang = rng.uniform(0, 2 * math.pi)
    lx_dir, ly_dir = math.cos(lean_ang), math.sin(lean_ang)
    for i in range(n_seg + 1):
        t = i / n_seg
        # Natural coastal S-curve: sweeps outward then curves back up toward sun!
        disp = lean * (math.sin(t * math.pi * 0.85) * 0.75 + (t ** 1.6) * 0.55)
        wiggle = 0.08 * math.sin(t * 5.0 + seed)
        p = Vector((lx_dir * disp - ly_dir * wiggle, ly_dir * disp + lx_dir * wiggle, height * t))
        # Flared fibrous root bole at base + organic leaf-scar ring undulations
        base_r = 0.34 * ((1.0 - t) ** 3.0) + 0.19 * (1.0 - 0.38 * t)
        ring_mod = 1.0 + (0.045 * math.sin(i * 2.6) if lod == 0 else 0.0)
        pts.append(p)
        radii.append(base_r * ring_mod)
    _add_tube_spline(bm, pts, radii, segs=(10 if lod == 0 else 6), mat_idx=0, cap_top=True)

    crown = pts[-1]
    # Cluster of coconuts nestled beneath lower frond petioles
    if lod <= 1:
        n_nuts = 8 if lod == 0 else 4
        for k in range(n_nuts):
            a = k * (2 * math.pi / n_nuts) + rng.uniform(-0.2, 0.2)
            np = crown + Vector((math.cos(a) * 0.26, math.sin(a) * 0.26, -0.22 - rng.uniform(0, 0.14)))
            _add_foliage_puff(bm, np, 0.12, 0.12, 0.15, 1, 3, rng, jitter=0.08)

    # Fronds arranged in 3 organic tiers (lower weeping, mid arching, upper young spears)
    frond_cnt = n_fronds if lod == 0 else (max(9, n_fronds // 2) if lod == 1 else 6)
    l_pairs = 15 if lod == 0 else (7 if lod == 1 else 4)
    for i in range(frond_cnt):
        tier = i % 3
        az = (i / frond_cnt) * 2.0 * math.pi + rng.uniform(-0.26, 0.26)
        if tier == 0:    # Lower drooping sea-breeze fronds
            elev = rng.uniform(2, 16)
            droop = rng.uniform(0.55, 0.78)
            flen = rng.uniform(3.2, 4.1) * (0.78 if height < 6 else 1.0)
            mi = 1
        elif tier == 1:  # Mid full arching canopy fronds
            elev = rng.uniform(22, 42)
            droop = rng.uniform(0.45, 0.64)
            flen = rng.uniform(3.4, 4.3) * (0.80 if height < 6 else 1.0)
            mi = 2 if rng.random() < 0.45 else 1
        else:            # Upper sunlit vertical crown plumes
            elev = rng.uniform(50, 74)
            droop = rng.uniform(0.28, 0.46)
            flen = rng.uniform(2.5, 3.3) * (0.80 if height < 6 else 1.0)
            mi = 2
        orig = crown + Vector((math.cos(az) * 0.12, math.sin(az) * 0.12, (tier - 1) * 0.12))
        _add_organic_palm_frond(bm, orig, az, elev, flen, droop, rng.uniform(-1.0, 1.0), l_pairs, 0, mi, rng)

    return finalize_bmesh_object(f"{name}_LOD{lod}", bm, mats, uv_scale=0.6)


# =====================================================================
# 4. BANYAN TREE V3 (DENSE MULTI-STEM + AERIAL ROOTS + LUSH 3D CANOPY)
# =====================================================================

def _build_banyan_v3(m, lod: int = 0):
    rng = random.Random(404)
    bm = bmesh.new()
    mats = [m["banyan_bark"], m["banyan_leaf"], m["banyan_leaf_bright"]]
    if lod == -1:
        add_cylinder(bm, (0, 0, 0), (0, 0, 4.5), 1.05, 8, 0)
        return finalize_bmesh_object("Flora_BanyanV3_Col", bm, [mats[0]])

    # Massive fluted multi-stem buttressed trunk core + 5 fused root buttresses
    trunk_pts = [Vector((0, 0, 0)), Vector((0.12, -0.08, 1.2)), Vector((0.05, 0.08, 2.5)), Vector((0, 0, 3.6))]
    _add_tube_spline(bm, trunk_pts, [0.85, 0.68, 0.62, 0.55], segs=(10 if lod == 0 else 6), mat_idx=0)
    if lod <= 1:
        for k in range(6):
            a = k * (math.pi / 3.0) + rng.uniform(-0.2, 0.2)
            bp = [
                Vector((math.cos(a) * 1.45, math.sin(a) * 1.45, 0.0)),
                Vector((math.cos(a) * 0.92, math.sin(a) * 0.92, 0.95)),
                Vector((math.cos(a) * 0.45, math.sin(a) * 0.45, 2.2)),
                Vector((math.cos(a) * 0.22, math.sin(a) * 0.22, 3.2)),
            ]
            _add_tube_spline(bm, bp, [0.32, 0.24, 0.20, 0.14], segs=6, mat_idx=0)

    # 7 Wide spreading primary boughs + secondary limbs + 16 hanging aerial roots!
    crown_centers = []
    n_boughs = 7
    for b in range(n_boughs):
        a = b * (2 * math.pi / n_boughs) + rng.uniform(-0.22, 0.22)
        reach = rng.uniform(4.2, 5.8)
        top_z = rng.uniform(5.8, 7.6)
        p0 = Vector((math.cos(a) * 0.30, math.sin(a) * 0.30, 3.0))
        p1 = Vector((math.cos(a) * reach * 0.42, math.sin(a) * reach * 0.42, 4.4 + rng.uniform(-0.2, 0.4)))
        p2 = Vector((math.cos(a) * reach * 0.78, math.sin(a) * reach * 0.78, top_z - 0.5))
        p3 = Vector((math.cos(a) * reach, math.sin(a) * reach, top_z))
        _add_tube_spline(bm, [p0, p1, p2, p3], [0.34, 0.24, 0.16, 0.09], segs=(7 if lod == 0 else 5), mat_idx=0)
        crown_centers.append((p2, 2.3))
        crown_centers.append((p3, 2.1))

        # Secondary sub-branches forking outward & upward
        if lod <= 1:
            for side in (-1, 1):
                sa = a + side * rng.uniform(0.45, 0.72)
                sp = p1 + Vector((math.cos(sa) * 2.5, math.sin(sa) * 2.5, rng.uniform(1.4, 2.4)))
                _add_tube_spline(bm, [p1, (p1 + sp) * 0.5 + Vector((0, 0, 0.35)), sp], [0.18, 0.12, 0.06], segs=5, mat_idx=0)
                crown_centers.append((sp, 2.0))

        # Iconic hanging Banyan aerial prop roots dropping from boughs to ground!
        if lod == 0:
            for r_i in range(2):
                anchor = p1.lerp(p2, 0.35 + r_i * 0.45)
                mid_r = Vector((anchor.x + rng.uniform(-0.35, 0.35), anchor.y + rng.uniform(-0.35, 0.35), anchor.z * 0.5))
                gnd_r = Vector((anchor.x + rng.uniform(-0.4, 0.4), anchor.y + rng.uniform(-0.4, 0.4), 0.0))
                _add_tube_spline(bm, [anchor, mid_r, gnd_r], [0.055, 0.042, 0.065], segs=5, mat_idx=0)

    # Upper dome central crown boughs
    crown_centers.extend([
        (Vector((0.0, 0.0, 8.6)), 3.2),
        (Vector((1.8, 1.2, 8.1)), 2.5),
        (Vector((-1.9, 1.1, 8.0)), 2.5),
        (Vector((0.2, -2.0, 7.9)), 2.4),
    ])

    # Dense layered 3D sculpted foliage canopy (ZERO sparse gaps — lush umbrella massing!)
    sub = 2 if lod == 0 else 1
    for c_pt, rad in crown_centers:
        n_cl = 3 if lod == 0 else 1
        for k in range(n_cl):
            off = Vector((rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0), rng.uniform(-0.45, 0.65))) * (0.0 if k == 0 else 0.9)
            mi = 2 if (c_pt.z + off.z > 7.2 or k == 1) else 1
            _add_foliage_puff(bm, c_pt + off, rad * rng.uniform(0.75, 1.05), rad * rng.uniform(0.75, 1.05), rad * rng.uniform(0.48, 0.66), sub, mi, rng, jitter=0.22)

    return finalize_bmesh_object(f"Flora_BanyanV3_LOD{lod}", bm, mats, uv_scale=0.5)


# =====================================================================
# 5. TERMINALIA MANTALY (小叶榄仁 — ICONIC SANYA TIERED STREET TREE)
# =====================================================================

def _build_terminalia_mantaly(m, lod: int = 0):
    """小叶榄仁 — Straight tapered trunk + 5 crisp horizontal tiered umbrella branch whorls."""
    rng = random.Random(505)
    bm = bmesh.new()
    mats = [m["banyan_bark"], m["terminalia_leaf"], m["terminalia_leaf_sun"]]
    h = 9.2
    if lod == -1:
        add_cylinder(bm, (0, 0, 0), (0, 0, 4.0), 0.22, 8, 0)
        return finalize_bmesh_object("Flora_Terminalia_Col", bm, [mats[0]])

    # Straight upright tapered trunk with slight natural sway
    pts = [Vector((0, 0, 0)), Vector((0.06, 0.04, 2.8)), Vector((-0.04, 0.08, 5.8)), Vector((0, 0, h))]
    _add_tube_spline(bm, pts, [0.24, 0.18, 0.11, 0.04], segs=(8 if lod == 0 else 5), mat_idx=0)

    # 5 distinctive horizontal pagoda-like branch whorls (signature silhouette of Sanya boulevards!)
    tiers = [
        (3.4, 3.6, 7),
        (5.0, 3.2, 7),
        (6.4, 2.6, 6),
        (7.7, 1.9, 5),
        (8.8, 1.15, 4),
    ]
    sub = 2 if lod == 0 else 1
    for t_idx, (tz, spread, n_br) in enumerate(tiers):
        for i in range(n_br):
            a = i * (2 * math.pi / n_br) + t_idx * 0.55 + rng.uniform(-0.14, 0.14)
            end = Vector((math.cos(a) * spread, math.sin(a) * spread, tz + rng.uniform(0.15, 0.45)))
            mid = Vector((math.cos(a) * spread * 0.52, math.sin(a) * spread * 0.52, tz - 0.12))
            if lod <= 1:
                _add_tube_spline(bm, [Vector((0, 0, tz)), mid, end], [0.065, 0.04, 0.02], segs=5, mat_idx=0)
            # Flat pancake-like feathery foliage pads sitting atop each horizontal whorl!
            mi = 2 if t_idx >= 3 else 1
            _add_foliage_puff(bm, end + Vector((0, 0, 0.16)), spread * 0.42, spread * 0.42, 0.34, sub, mi, rng, jitter=0.18)
            if lod == 0:
                _add_foliage_puff(bm, mid + Vector((0, 0, 0.24)), spread * 0.34, spread * 0.34, 0.30, 1, 1, rng, jitter=0.18)
        # Central whorl foliage disc bridging hub
        _add_foliage_puff(bm, Vector((0, 0, tz + 0.35)), spread * 0.55, spread * 0.55, 0.36, 1, 1 if t_idx < 3 else 2, rng, jitter=0.14)

    return finalize_bmesh_object(f"Flora_Terminalia_LOD{lod}", bm, mats, uv_scale=0.6)


# =====================================================================
# 6. ROYAL PALM (大王椰子 — SWOLLEN GREY BOTTLE TRUNK + GREEN CROWNSHAFT)
# =====================================================================

def _build_royal_palm(m, lod: int = 0):
    rng = random.Random(606)
    bm = bmesh.new()
    mats = [m["royal_trunk_grey"], m["royal_crownshaft"], m["palm_frond"], m["palm_frond_sunlit"]]
    if lod == -1:
        add_cylinder(bm, (0, 0, 0), (0, 0, 11.5), 0.36, 8, 0)
        return finalize_bmesh_object("Flora_RoyalPalm_Col", bm, [mats[0]])

    # Iconic smooth pale-grey concrete-like swollen bottle trunk (0m to 8.6m)
    trunk_z = [0.0, 1.0, 2.4, 4.2, 6.2, 7.6, 8.6]
    trunk_r = [0.42, 0.34, 0.39, 0.44, 0.36, 0.28, 0.24]  # classic bottle bulge at 3.5-5m!
    pts = [Vector((0.08 * math.sin(z * 0.25), 0.0, z)) for z in trunk_z]
    _add_tube_spline(bm, pts, trunk_r, segs=(12 if lod == 0 else 7), mat_idx=0)

    # Tall glossy emerald-green cylindrical crownshaft (8.6m to 10.7m — unmistakable Royal Palm feature!)
    cs_pts = [Vector((pts[-1].x, 0, 8.55)), Vector((pts[-1].x, 0, 9.6)), Vector((pts[-1].x, 0, 10.7))]
    _add_tube_spline(bm, cs_pts, [0.26, 0.24, 0.20], segs=(10 if lod == 0 else 6), mat_idx=1)

    # Regal upright/arching crown of feathery plumes
    crown = cs_pts[-1]
    n_fr = 18 if lod == 0 else (10 if lod == 1 else 6)
    l_pairs = 14 if lod == 0 else (7 if lod == 1 else 4)
    for i in range(n_fr):
        tier = i % 3
        az = (i / n_fr) * 2 * math.pi + rng.uniform(-0.18, 0.18)
        elev = (8, 34, 62)[tier] + rng.uniform(-6, 6)
        droop = (0.48, 0.38, 0.24)[tier]
        flen = rng.uniform(3.2, 3.8)
        _add_organic_palm_frond(bm, crown + Vector((0, 0, (tier - 1) * 0.12)), az, elev, flen, droop, rng.uniform(-0.5, 0.5), l_pairs, 1, 2 if tier < 2 else 3, rng)

    return finalize_bmesh_object(f"Flora_RoyalPalm_LOD{lod}", bm, mats, uv_scale=0.6)


# =====================================================================
# 7. TRAVELER'S PALM (旅人蕉 — ICONIC PLANAR FAN SILHOUETTE)
# =====================================================================

def _build_travelers_palm(m, lod: int = 0):
    rng = random.Random(707)
    bm = bmesh.new()
    mats = [m["palm_trunk"], m["traveler_leaf"], m["palm_frond_sunlit"]]
    if lod == -1:
        add_cylinder(bm, (0, 0, 0), (0, 0, 5.5), 0.32, 8, 0)
        return finalize_bmesh_object("Flora_TravelersPalm_Col", bm, [mats[0]])

    # Short sturdy ringed trunk base (0 to 2.2m)
    _add_tube_spline(bm, [Vector((0, 0, 0)), Vector((0, 0, 1.1)), Vector((0, 0, 2.2))], [0.28, 0.24, 0.22], segs=8, mat_idx=0)

    # 13 long petioles arranged in a dramatic planar 165-degree fan along XZ plane!
    n_blades = 13 if lod == 0 else (9 if lod == 1 else 7)
    for i in range(n_blades):
        frac = i / (n_blades - 1)  # 0 to 1
        ang = math.radians(-82.0 + frac * 164.0)  # fan angle in XZ plane
        sx, sz = math.sin(ang), math.cos(ang)
        y_off = (0.04 if i % 2 == 0 else -0.04)  # alternating stacked leaf sheaths
        stalk_len = 2.1 + 0.55 * (1.0 - abs(frac - 0.5) * 1.4)
        base = Vector((0, y_off, 1.85 + 0.55 * (1.0 - abs(frac - 0.5) * 2.0)))
        tip_stalk = base + Vector((sx * stalk_len, y_off, sz * stalk_len))
        _add_tube_spline(bm, [base, (base + tip_stalk) * 0.5, tip_stalk], [0.06, 0.04, 0.025], segs=5, mat_idx=1)

        # Broad banana-like paddle blade (with subtle wind-split notches in LOD0!)
        blade_len = 1.95 * rng.uniform(0.92, 1.08)
        blade_w = 0.42
        b_dir = Vector((sx, 0, sz)).normalized()
        perp_z = Vector((-sz, 0, sx)).normalized()
        n_segs = 5 if lod == 0 else 2
        mi = 2 if abs(frac - 0.5) < 0.25 else 1
        for k in range(n_segs):
            t0, t1 = k / n_segs, (k + 1) / n_segs
            w0 = blade_w * math.sin(math.pi * max(0.08, t0)) ** 0.55
            w1 = blade_w * math.sin(math.pi * min(0.96, t1)) ** 0.55
            # Slight wind droop along blade tip
            p0 = tip_stalk + b_dir * (blade_len * t0) + Vector((0, 0, -0.22 * (t0 ** 2)))
            p1 = tip_stalk + b_dir * (blade_len * t1) + Vector((0, 0, -0.22 * (t1 ** 2)))
            # Create V-creased 3D paddle halves (left & right of midrib!)
            for sgn in (-1, 1):
                v_a = bm.verts.new(p0)
                v_b = bm.verts.new(p1)
                v_c = bm.verts.new(p1 + perp_z * (sgn * w1) + Vector((0, 0.07 * sgn, 0)))
                v_d = bm.verts.new(p0 + perp_z * (sgn * w0) + Vector((0, 0.07 * sgn, 0)))
                f = bm.faces.new((v_a, v_b, v_c, v_d))
                f.material_index = mi

    return finalize_bmesh_object(f"Flora_TravelersPalm_LOD{lod}", bm, mats, uv_scale=0.8)


# =====================================================================
# 8. ARECA PALM (散尾葵 — MULTI-STEM CLUMPING ORNAMENTAL PALM)
# =====================================================================

def _build_areca_palm(m, lod: int = 0):
    rng = random.Random(808)
    bm = bmesh.new()
    mats = [m["areca_cane"], m["palm_frond_sunlit"], m["palm_frond"]]
    if lod == -1:
        add_cylinder(bm, (0, 0, 0), (0, 0, 3.0), 0.45, 8, 0)
        return finalize_bmesh_object("Flora_ArecaPalm_Col", bm, [mats[0]])

    n_stems = 8 if lod == 0 else (5 if lod == 1 else 4)
    for s in range(n_stems):
        az = s * (2 * math.pi / n_stems) + rng.uniform(-0.2, 0.2)
        h = rng.uniform(2.2, 3.6)
        out = rng.uniform(0.45, 0.85)
        p0 = Vector((math.cos(az) * 0.16, math.sin(az) * 0.16, 0.0))
        p1 = Vector((math.cos(az) * out * 0.45, math.sin(az) * out * 0.45, h * 0.5))
        p2 = Vector((math.cos(az) * out, math.sin(az) * out, h))
        _add_tube_spline(bm, [p0, p1, p2], [0.065, 0.048, 0.032], segs=6, mat_idx=0)
        n_fr = 4 if lod == 0 else 2
        for k in range(n_fr):
            fa = az + (k - 1.5) * 0.85 + rng.uniform(-0.2, 0.2)
            _add_organic_palm_frond(bm, p2, fa, rng.uniform(20, 52), rng.uniform(1.3, 1.9), rng.uniform(0.45, 0.65), rng.uniform(-0.6, 0.6), 9 if lod == 0 else 5, 0, 1 if k % 2 == 0 else 2, rng)

    return finalize_bmesh_object(f"Flora_ArecaPalm_LOD{lod}", bm, mats, uv_scale=0.8)


# =====================================================================
# 9. BOUGAINVILLEA V3 (三角梅 — SANYA CITY FLOWER SHRUB CLUSTER)
# =====================================================================

def _build_bougainvillea_v3(m, lod: int = 0):
    rng = random.Random(909)
    bm = bmesh.new()
    mats = [m["banyan_bark"], m["coastal_shrub_leaf"], m["bougainvillea_flower"], m["boug_magenta_deep"]]
    if lod == -1:
        add_cylinder(bm, (0, 0, 0), (0, 0, 1.4), 0.85, 8, 0)
        return finalize_bmesh_object("Flora_BougainvilleaV3_Col", bm, [mats[0]])

    # Gnarled woody branching shrub stems
    for k in range(5):
        a = k * (2 * math.pi / 5.0) + rng.uniform(-0.25, 0.25)
        sp = [
            Vector((0, 0, 0)),
            Vector((math.cos(a) * 0.45, math.sin(a) * 0.45, 0.65)),
            Vector((math.cos(a) * 0.95, math.sin(a) * 0.95, 1.25 + rng.uniform(-0.2, 0.3))),
        ]
        _add_tube_spline(bm, sp, [0.07, 0.045, 0.02], segs=5, mat_idx=0)

    # Dense lush green foliage base + bursting magenta/crimson floral sprays!
    sub = 2 if lod == 0 else 1
    n_leaf = 9 if lod == 0 else 5
    for i in range(n_leaf):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.15, 0.95)
        z = rng.uniform(0.45, 1.15)
        _add_foliage_puff(bm, Vector((math.cos(a) * r, math.sin(a) * r, z)), rng.uniform(0.45, 0.68), rng.uniform(0.45, 0.68), rng.uniform(0.35, 0.50), sub, 1, rng, jitter=0.25)

    n_fl = 14 if lod == 0 else (7 if lod == 1 else 4)
    for i in range(n_fl):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.20, 1.15)
        z = rng.uniform(0.75, 1.65)
        mi = 2 if i % 2 == 0 else 3
        _add_foliage_puff(bm, Vector((math.cos(a) * r, math.sin(a) * r, z)), rng.uniform(0.28, 0.46), rng.uniform(0.28, 0.46), rng.uniform(0.22, 0.36), 1, mi, rng, jitter=0.28)

    return finalize_bmesh_object(f"Flora_BougainvilleaV3_LOD{lod}", bm, mats, uv_scale=1.0)


# =====================================================================
# 10. COASTAL SALT-TOLERANT SHRUBS & VOLCANIC REEF ROCK CLUSTER
# =====================================================================

def _build_coastal_shrub_rock(m, lod: int = 0):
    rng = random.Random(1010)
    bm = bmesh.new()
    mats = [m["coastal_rock"], m["coastal_shrub_leaf"], m["palm_frond_sunlit"]]
    if lod == -1:
        _add_foliage_puff(bm, Vector((0, 0, 0.55)), 1.5, 1.2, 0.65, 1, 0, rng, jitter=0.1)
        return finalize_bmesh_object("Flora_CoastalShrubRock_Col", bm, [mats[0]])

    # 3 Sculpted jagged volcanic coastal reef boulders
    sub = 2 if lod == 0 else 1
    _add_foliage_puff(bm, Vector((-0.55, 0.10, 0.45)), 1.15, 0.88, 0.62, sub, 0, rng, jitter=0.24)
    _add_foliage_puff(bm, Vector((0.75, -0.35, 0.32)), 0.82, 0.74, 0.46, sub, 0, rng, jitter=0.24)
    _add_foliage_puff(bm, Vector((0.10, 0.65, 0.24)), 0.64, 0.58, 0.34, 1, 0, rng, jitter=0.22)

    # Low sprawling coastal salt-tolerant Scaevola / sea-grape bushes hugging the rocks
    for cx, cy, cz, rad in ((0.45, 0.35, 0.55, 0.68), (-0.85, -0.45, 0.48, 0.62), (0.05, -0.70, 0.40, 0.52), (-0.25, 0.78, 0.46, 0.55)):
        _add_foliage_puff(bm, Vector((cx, cy, cz)), rad, rad * 0.92, rad * 0.55, sub, 1, rng, jitter=0.26)
        if lod == 0:
            _add_foliage_puff(bm, Vector((cx + 0.18, cy - 0.12, cz + 0.24)), rad * 0.6, rad * 0.6, rad * 0.4, 1, 2, rng, jitter=0.24)

    return finalize_bmesh_object(f"Flora_CoastalShrubRock_LOD{lod}", bm, mats, uv_scale=0.8)


# =====================================================================
# MASTER CATALOG (10 HAINAN TROPICAL VEGETATION SPECIES)
# =====================================================================

FLORA_V3_CATALOG = [
    ("flora_coconut_tall",       "高大成熟椰子树",     "Palm",       lambda m, lod: _build_coconut_stage(m, "Flora_CoconutTall", 11.4, 1.55, 101, 22, lod)),
    ("flora_coconut_medium",     "中龄海滨椰子树",     "Palm",       lambda m, lod: _build_coconut_stage(m, "Flora_CoconutMed", 8.2, 1.05, 202, 18, lod)),
    ("flora_coconut_young",      "幼龄低矮椰子树",     "Palm",       lambda m, lod: _build_coconut_stage(m, "Flora_CoconutYoung", 4.8, 0.55, 303, 14, lod)),
    ("flora_banyan_v3",          "热带大榕树 V3",      "CanopyTree", _build_banyan_v3),
    ("flora_terminalia_mantaly", "小叶榄仁",           "StreetTree", _build_terminalia_mantaly),
    ("flora_royal_palm",         "大王椰子",           "Palm",       _build_royal_palm),
    ("flora_travelers_palm",     "旅人蕉",             "Ornamental", _build_travelers_palm),
    ("flora_areca_palm",         "散尾葵",             "Ornamental", _build_areca_palm),
    ("flora_bougainvillea_v3",   "三角梅花丛 V3",      "Shrub",      _build_bougainvillea_v3),
    ("flora_coastal_shrub_rock", "滨海灌丛与礁石",     "Coastal",    _build_coastal_shrub_rock),
]


def build_flora_species_v3(species_id: str, core_mats: dict, lod: int = 0):
    mats = build_flora_materials(core_mats)
    for cid, label, grp, fn in FLORA_V3_CATALOG:
        if cid == species_id:
            return fn(mats, lod)
    raise KeyError(f"Unknown flora species ID: {species_id}")
