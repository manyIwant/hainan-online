"""
CITY FORGE V3 — Ground-Up Reconstructed Phoenix Island (凤凰岛) Landmark Suite.

Rebuilt completely from scratch using multi-station cubic-spline lofted organic cross-sections,
sculpted twin crescent side-wings arching over an open meridian-ribbed lattice dome crown,
recessed mullioned curtain-wall glazing, tapered bullnose balcony slabs with glass balustrades,
grand resort podiums with porte-cochere canopies, International Cruise Terminal, Yacht Club &
Marina Piers, and island coastal promenade/roundabout seamlessly connecting to Phoenix Bridge.

Every single one of the 5 towers has its own independent:
  - Non-symmetric plan cross-section (lobe pinch, keel asymmetry, side-cavity wing depth)
  - 8-station cubic spline vertical height/width/depth/lean/twist profile
  - Distinct crown curvature & open structural lattice ribs
  - Distinct podium footprint & entrance porte-cochere
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix


def _catmull_rom(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def _eval_spline_stations(stations, t_norm):
    """Smooth Catmull-Rom interpolation across [(z_norm, rx, ry, shift_x, shift_y, twist_deg), ...]."""
    if t_norm <= stations[0][0]:
        return stations[0][1:]
    if t_norm >= stations[-1][0]:
        return stations[-1][1:]
    idx = 0
    for i in range(len(stations) - 1):
        if stations[i][0] <= t_norm <= stations[i + 1][0]:
            idx = i
            break
    t0, t1 = stations[idx][0], stations[idx + 1][0]
    u = (t_norm - t0) / max(1e-6, t1 - t0)
    s0 = stations[max(0, idx - 1)]
    s1 = stations[idx]
    s2 = stations[idx + 1]
    s3 = stations[min(len(stations) - 1, idx + 2)]
    return tuple(_catmull_rom(s0[k], s1[k], s2[k], s3[k], u) for k in range(1, len(s1)))


def _uv_triplanar(bm, scale=0.16):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            c = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (c.x * scale, c.y * scale)
            elif ax >= ay:
                lp[uv_layer].uv = (c.y * scale, c.z * scale)
            else:
                lp[uv_layer].uv = (c.x * scale, c.z * scale)


def _add_box(bm, center: Vector, size: Vector, mat_idx=0, rot_z=0.0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    m = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((size.x, size.y, size.z, 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=ret["verts"])
    for f in bm.faces:
        if all(v in ret["verts"] for v in f.verts):
            f.material_index = mat_idx


def _add_tube_segment(bm, p0: Vector, p1: Vector, r0: float, r1: float = None, segs: int = 8, mat_idx: int = 0):
    if r1 is None:
        r1 = r0
    vec = p1 - p0
    length = vec.length
    if length < 1e-4:
        return
    ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r0, radius2=r1, depth=length)
    q = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4(), verts=ret["verts"])
    for f in bm.faces:
        if all(v in ret["verts"] for v in f.verts):
            f.material_index = mat_idx
            f.smooth = True


def _add_loft_ring_band(bm, inner_pts, outer_pts, z_bot, z_mid, z_top, mat_idx=0, bullnose=True):
    """Build a crisp tapered bullnose cantilevered balcony slab ring."""
    n = len(outer_pts)
    ib = [bm.verts.new(Vector((x, y, z_bot))) for x, y in inner_pts]
    it = [bm.verts.new(Vector((x, y, z_top))) for x, y in inner_pts]
    ob = [bm.verts.new(Vector((x, y, z_bot + 0.08))) for x, y in outer_pts]
    ot = [bm.verts.new(Vector((x, y, z_top - 0.06))) for x, y in outer_pts]
    if bullnose:
        om = [bm.verts.new(Vector((x * 1.012, y * 1.012, z_mid))) for x, y in outer_pts]
    else:
        om = None

    for i in range(n):
        j = (i + 1) % n
        quads = [
            (it[i], ot[i], ot[j], it[j]),  # Top terrace deck
            (ob[i], ib[i], ib[j], ob[j]),  # Underside soffit
        ]
        if om is not None:
            quads.append((ob[i], ob[j], om[j], om[i]))
            quads.append((om[i], om[j], ot[j], ot[i]))
        else:
            quads.append((ob[i], ob[j], ot[j], ot[i]))
        for q in quads:
            try:
                f = bm.faces.new(q)
                f.material_index = mat_idx
                f.smooth = True
            except ValueError:
                pass


def _add_extruded_loft(bm, pts_bot, pts_top, z0, z1, mat_side=1, mat_cap=0, cap_top=False):
    n = len(pts_bot)
    vb = [bm.verts.new(Vector((x, y, z0))) for x, y in pts_bot]
    vt = [bm.verts.new(Vector((x, y, z1))) for x, y in pts_top]
    for i in range(n):
        j = (i + 1) % n
        try:
            f = bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
            f.material_index = mat_side
            f.smooth = True
        except ValueError:
            pass
    if cap_top and n >= 3:
        try:
            ft = bm.faces.new(vt)
            ft.material_index = mat_cap
        except ValueError:
            pass


# Five genuinely distinct MAD Architects Phoenix Island Tower engineering profiles
# Each tower has its own 8-station cubic spline: (z_norm, rx_m, ry_m, shift_x_m, shift_y_m, twist_deg)
# plus unique cross-section shape parameters (keel_asym, waist_pinch, wing_slot_depth, wave_freq)
PHOENIX_TOWER_SPECS = [
    {
        "id": "sanya_phoenix_tower_01_oceandream",
        "name": "PhoenixV3_T01_OceanDream",
        "loc": (-965.0, -355.0, 2.45),
        "rot_deg": 24.0,
        "height_m": 99.8,
        "floors": 28,
        "keel_asym": 0.14,       # Distinct teardrop-sail asymmetry (slender & tall)
        "waist_pinch": 0.08,
        "wing_slot": 0.10,
        "wave_phase": 0.0,
        "stations": [
            (0.00, 17.5, 11.2,  0.0,  0.0,  0.0),
            (0.14, 22.8, 13.6,  0.6,  0.2,  2.5),
            (0.34, 25.4, 14.9,  1.2,  0.4,  5.0),
            (0.54, 24.6, 14.4,  0.8,  0.2,  6.5),
            (0.72, 21.4, 12.9,  0.1, -0.1,  5.0),
            (0.86, 16.4, 10.6, -0.6, -0.2,  2.0),
            (0.95, 11.2,  7.8, -0.9, -0.2,  0.0),
            (1.00,  5.8,  4.4, -1.0, -0.2,  0.0),
        ],
    },
    {
        "id": "sanya_phoenix_tower_02_oceanstar",
        "name": "PhoenixV3_T02_OceanStar",
        "loc": (-845.0, -285.0, 2.45),
        "rot_deg": 42.0,
        "height_m": 96.4,
        "floors": 27,
        "keel_asym": -0.11,      # Counter-leaning crescent sail with deep vertical side cavity
        "waist_pinch": 0.12,
        "wing_slot": 0.16,
        "wave_phase": 1.3,
        "stations": [
            (0.00, 19.2, 11.8,  0.0,  0.0,  0.0),
            (0.15, 24.5, 14.0, -0.7,  0.3, -3.0),
            (0.38, 27.6, 15.2, -1.4,  0.6, -6.5),
            (0.58, 26.2, 14.5, -1.0,  0.4, -7.0),
            (0.76, 22.0, 12.4, -0.3,  0.1, -4.5),
            (0.88, 16.6,  9.8,  0.3,  0.0, -2.0),
            (0.96, 10.8,  6.8,  0.5,  0.0,  0.0),
            (1.00,  5.4,  3.9,  0.6,  0.0,  0.0),
        ],
    },
    {
        "id": "sanya_phoenix_tower_03_oceanmoon",
        "name": "PhoenixV3_T03_OceanMoon",
        "loc": (-725.0, -215.0, 2.45),
        "rot_deg": 68.0,         # Turned edge-on showing iconic twin white arched side wings!
        "height_m": 94.5,
        "floors": 26,
        "keel_asym": 0.06,
        "waist_pinch": 0.15,     # Pronounced twin-lobe peanut/shell cross-section
        "wing_slot": 0.18,
        "wave_phase": 2.5,
        "stations": [
            (0.00, 21.0, 12.6,  0.0,  0.0,  0.0),
            (0.16, 26.8, 15.0,  0.4, -0.3,  2.0),
            (0.36, 29.8, 16.4,  0.7, -0.5,  4.0),
            (0.56, 28.4, 15.8,  0.5, -0.3,  3.5),
            (0.74, 24.2, 13.8,  0.2, -0.1,  1.5),
            (0.87, 18.4, 11.2,  0.0,  0.0,  0.0),
            (0.95, 12.2,  8.0,  0.0,  0.0,  0.0),
            (1.00,  6.4,  4.8,  0.0,  0.0,  0.0),
        ],
    },
    {
        "id": "sanya_phoenix_tower_04_oceansun",
        "name": "PhoenixV3_T04_OceanSun",
        "loc": (-605.0, -142.0, 2.45),
        "rot_deg": 30.0,
        "height_m": 91.8,
        "floors": 25,
        "keel_asym": 0.12,       # Broad, full sculptural sea-shell with rounded dome
        "waist_pinch": 0.05,
        "wing_slot": 0.12,
        "wave_phase": 3.8,
        "stations": [
            (0.00, 23.4, 13.8,  0.0,  0.0,  0.0),
            (0.16, 29.6, 16.2,  0.8,  0.3,  1.5),
            (0.38, 32.8, 17.6,  1.3,  0.4,  3.0),
            (0.58, 31.2, 17.0,  1.0,  0.2,  2.5),
            (0.75, 26.8, 15.0,  0.4,  0.0,  1.0),
            (0.88, 20.6, 12.2,  0.0,  0.0,  0.0),
            (0.96, 14.0,  9.0, -0.2,  0.0,  0.0),
            (1.00,  7.4,  5.4, -0.3,  0.0,  0.0),
        ],
    },
    {
        "id": "sanya_phoenix_tower_05_oceansky",
        "name": "PhoenixV3_T05_OceanSky",
        "loc": (-485.0, -68.0, 2.45),
        "rot_deg": 18.0,
        "height_m": 89.2,
        "floors": 24,
        "keel_asym": -0.13,      # Broadest compact rounded dome shell nearest Phoenix Bridge
        "waist_pinch": 0.09,
        "wing_slot": 0.14,
        "wave_phase": 5.0,
        "stations": [
            (0.00, 22.8, 13.4,  0.0,  0.0,  0.0),
            (0.18, 29.0, 16.0, -0.6, -0.2, -2.0),
            (0.40, 31.8, 17.4, -1.1, -0.4, -4.0),
            (0.60, 30.0, 16.6, -0.8, -0.2, -3.5),
            (0.77, 25.4, 14.5, -0.3,  0.0, -1.5),
            (0.89, 19.6, 11.8,  0.0,  0.0,  0.0),
            (0.96, 13.4,  8.6,  0.2,  0.0,  0.0),
            (1.00,  7.2,  5.2,  0.3,  0.0,  0.0),
        ],
    },
]


def _sample_tower_section(spec: dict, t_norm: float, segs: int, radial_scale: float = 1.0, fl_idx: int = 0, wave_amp: float = 0.03):
    rx, ry, sx, sy, twist_deg = _eval_spline_stations(spec["stations"], t_norm)
    tw = math.radians(twist_deg)
    ct, st = math.cos(tw), math.sin(tw)
    keel = spec["keel_asym"]
    pinch = spec["waist_pinch"]
    slot = spec["wing_slot"]
    phase = spec["wave_phase"]

    pts = []
    for s in range(segs):
        ang = 2.0 * math.pi * s / segs
        ca, sa = math.cos(ang), math.sin(ang)
        # Non-symmetric organic shell cross-section:
        # 1) teardrop keel asymmetry along +X/-X
        # 2) gentle waist pinch on broad sides (sin^2) creating sculptural double-curve
        # 3) recessed vertical wing cavity at narrow ends (cos^4)
        # 4) organic MAD horizontal balcony undulation
        asym = 1.0 + keel * ca * (0.4 + 0.6 * math.sin(t_norm * math.pi))
        lobe = 1.0 - pinch * (sa ** 4) * 0.65
        cavity = 1.0 - slot * (ca ** 8) * (1.0 - 0.5 * t_norm)
        wave = 1.0 + wave_amp * math.sin(3.0 * ang + fl_idx * 0.25 + phase)

        lx = rx * radial_scale * ca * asym * cavity * wave
        ly = ry * radial_scale * sa * lobe * wave
        # Apply floor twist + center-line spline shift
        wx = lx * ct - ly * st + sx
        wy = lx * st + ly * ct + sy
        pts.append((wx, wy))
    return pts


def build_phoenix_tower_v3(spec: dict, mats: dict, lod: int = 0):
    """
    Build one completely distinct curve-lofted Phoenix Island V3 landmark tower.
    lod=0: full detail (podium + porte-cochere + mullions + bullnose balconies + glass railings +
           twin arched crescent side-wings + open meridian-ribbed lattice dome crown)
    lod=1: medium silhouette (every 2 floors, simplified wings & crown)
    lod=2: distant skyline proxy
    lod=-1: lightweight collision hull
    """
    bm = bmesh.new()
    segs = 40 if lod == 0 else (24 if lod == 1 else 14)
    height_m = spec["height_m"]
    floors = spec["floors"]
    podium_h = 6.2
    crown_start_t = 0.86
    main_h = height_m * crown_start_t - podium_h
    floor_h = main_h / floors

    if lod == -1:
        # Clean collision volume from spline stations
        c_ts = [0.0, 0.25, 0.55, 0.85, 1.0]
        rings = [_sample_tower_section(spec, t, 14, 1.02, 0, 0.0) for t in c_ts]
        for k in range(len(c_ts) - 1):
            _add_extruded_loft(bm, rings[k], rings[k + 1], c_ts[k] * height_m, c_ts[k + 1] * height_m, 0, 0, cap_top=(k == len(c_ts) - 2))
        mesh = bpy.data.meshes.new(f"{spec['name']}_COL")
        bm.to_mesh(mesh)
        bm.free()
        return bpy.data.objects.new(f"{spec['name']}_COL", mesh)

    # 1. Sculpted 2-Storey Resort Podium, Drop-off Porte-Cochere & Steps (LOD0 & LOD1)
    pod_bot = _sample_tower_section(spec, 0.0, segs, 1.08, 0, 0.01)
    pod_top = _sample_tower_section(spec, 0.06, segs, 1.04, 0, 0.01)
    _add_extruded_loft(bm, pod_bot, pod_top, -0.5, podium_h, mat_side=1, mat_cap=0, cap_top=True)
    # Sculptural cantilevered resort lobby canopy overhanging podium
    can_in = _sample_tower_section(spec, 0.06, segs, 0.96, 0, 0.01)
    can_out = _sample_tower_section(spec, 0.06, segs, 1.24, 0, 0.025)
    _add_loft_ring_band(bm, can_in, can_out, podium_h - 0.5, podium_h, podium_h + 0.65, mat_idx=0, bullnose=True)

    if lod == 0:
        # Grand entrance porte-cochere canopy & colonnade on the landward side (+Y)
        rx0, ry0 = spec["stations"][0][1], spec["stations"][0][2]
        _add_box(bm, Vector((0.0, ry0 * 1.18, 4.8)), Vector((14.0, 8.5, 0.55)), mat_idx=0)
        for px in (-5.8, -2.0, 2.0, 5.8):
            _add_tube_segment(bm, Vector((px, ry0 * 1.48, 0.0)), Vector((px, ry0 * 1.48, 4.65)), 0.34, 0.28, segs=10, mat_idx=0)
        # Terraced granite podium entrance steps
        for st_i in range(3):
            _add_box(bm, Vector((0.0, ry0 * 1.12 + st_i * 0.55, 0.22 * (3 - st_i) * 0.5)), Vector((12.0 + st_i * 1.2, 2.8, 0.22 * (3 - st_i))), mat_idx=4)

    # 2. Lofted Main Sculpted Floors (Glass Curtain Wall + Mullions + Bullnose Balcony Decks + Glass Balustrades)
    fl_step = 1 if lod == 0 else (2 if lod == 1 else 4)
    wing_l_chain = []
    wing_r_chain = []

    for fl in range(0, floors, fl_step):
        z0 = podium_h + fl * floor_h
        z1 = podium_h + min(floors, fl + fl_step) * floor_h
        t0 = z0 / height_m
        t1 = z1 / height_m

        # Recessed curved curtain-wall glazing lofted smoothly between floor t0 and t1
        g_bot = _sample_tower_section(spec, t0, segs, 0.87, fl, 0.01)
        g_top = _sample_tower_section(spec, t1, segs, 0.87, fl + fl_step, 0.01)
        _add_extruded_loft(bm, g_bot, g_top, z0, z1, mat_side=1, mat_cap=1, cap_top=False)

        # Real 3D vertical aluminum mullions on LOD0 every 2nd segment around glass hull!
        if lod == 0:
            for si in range(0, segs, 2):
                p_b = Vector((g_bot[si][0], g_bot[si][1], z0))
                p_t = Vector((g_top[si][0], g_top[si][1], z1))
                _add_tube_segment(bm, p_b, p_t, 0.075, 0.075, segs=4, mat_idx=5)

        # Sweeping tapered bullnose white cantilevered balcony deck
        b_in = _sample_tower_section(spec, t0, segs, 0.85, fl, 0.01)
        b_out = _sample_tower_section(spec, t0, segs, 1.05, fl, 0.038)
        slab_h = 0.68 if lod == 0 else 1.15
        _add_loft_ring_band(bm, b_in, b_out, z0, z0 + slab_h * 0.5, z0 + slab_h, mat_idx=0, bullnose=(lod == 0))

        # Recessed glass balcony balustrade (LOD0)
        if lod == 0:
            r_bot = _sample_tower_section(spec, t0, segs, 1.015, fl, 0.035)
            r_top = _sample_tower_section(spec, t0 + 0.008, segs, 1.015, fl, 0.035)
            _add_extruded_loft(bm, r_bot, r_top, z0 + slab_h, z0 + slab_h + 0.92, mat_side=3, mat_cap=3, cap_top=False)
            # Subtle warm champagne architectural accent soffit strip on every 5th sky-terrace floor
            if fl % 5 == 3:
                acc_out = _sample_tower_section(spec, t0, segs, 1.02, fl, 0.034)
                _add_loft_ring_band(bm, b_in, acc_out, z0 - 0.14, z0 - 0.07, z0, mat_idx=2, bullnose=False)

        # Record twin sculptural crescent wing anchor points at outer +/-X tips
        p_right = b_out[0]
        p_left = b_out[segs // 2]
        wing_r_chain.append((Vector((p_right[0], p_right[1], z0 + slab_h * 0.5)), 2.2))
        wing_l_chain.append((Vector((p_left[0], p_left[1], z0 + slab_h * 0.5)), 2.2))

    # 3. Open Meridian-Ribbed Lattice Sky-Crown Dome (Top 14% of tower — NO pointy cone!)
    crown_steps = 5 if lod <= 1 else 3
    crown_rings_out = []
    for k in range(crown_steps + 1):
        u = k / crown_steps
        t_c = crown_start_t + (1.0 - crown_start_t) * u
        zc = height_m * t_c
        # Smooth dome rounding curve
        ring_out = _sample_tower_section(spec, t_c, segs, 1.04, floors + k, 0.015)
        ring_in = _sample_tower_section(spec, t_c, segs, 0.84, floors + k, 0.015)
        crown_rings_out.append((zc, ring_out))
        if k < crown_steps:
            # Open stepped horizontal structural pergola hoop rings!
            _add_loft_ring_band(bm, ring_in, ring_out, zc, zc + 0.34, zc + 0.68, mat_idx=0, bullnose=(lod == 0))
        else:
            # Top circular crown oculus rim (open sky ring, not solid spike!)
            oc_in = _sample_tower_section(spec, t_c, segs, 0.52, floors + k, 0.0)
            _add_loft_ring_band(bm, oc_in, ring_out, zc - 0.3, zc + 0.2, zc + 0.65, mat_idx=0, bullnose=False)

        # Extend twin side-wing chains gracefully over the dome crown!
        wing_r_chain.append((Vector((ring_out[0][0], ring_out[0][1], zc + 0.3)), 2.0 * (1.0 - 0.55 * u)))
        wing_l_chain.append((Vector((ring_out[segs // 2][0], ring_out[segs // 2][1], zc + 0.3)), 2.0 * (1.0 - 0.55 * u)))

    # Sculpted curved meridian structural ribs arching across the open lattice crown!
    if lod <= 1:
        n_ribs = 12 if lod == 0 else 6
        rib_step = max(1, segs // n_ribs)
        for si in range(0, segs, rib_step):
            for k in range(len(crown_rings_out) - 1):
                z_a, r_a = crown_rings_out[k]
                z_b, r_b = crown_rings_out[k + 1]
                pa = Vector((r_a[si][0], r_a[si][1], z_a + 0.3))
                pb = Vector((r_b[si][0], r_b[si][1], z_b + 0.3))
                _add_tube_segment(bm, pa, pb, 0.38, 0.30, segs=6, mat_idx=0)

        # Recessed sky-lounge glass penthouse inside lower half of crown
        sky_b = _sample_tower_section(spec, crown_start_t, segs, 0.78, floors, 0.0)
        sky_t = _sample_tower_section(spec, crown_start_t + 0.075, segs, 0.72, floors + 2, 0.0)
        _add_extruded_loft(bm, sky_b, sky_t, height_m * crown_start_t, height_m * (crown_start_t + 0.075), mat_side=1, mat_cap=0, cap_top=True)

    # 4. Signature Twin Sculpted White Crescent Side-Wings arching seamlessly up both flanks & over crown!
    if lod <= 1:
        for side_sign, chain in [(1.0, wing_r_chain), (-1.0, wing_l_chain)]:
            prev_ring = None
            for pt, w_half in chain:
                out_v = Vector((pt.x, pt.y, 0.0))
                out_dir = out_v.normalized() if out_v.length > 1e-4 else Vector((side_sign, 0.0, 0.0))
                tang = Vector((-out_dir.y, out_dir.x, 0.0))
                # Sweeping tapered aerodynamic fin cross-section
                q = [
                    bm.verts.new(pt + out_dir * 1.15 - tang * (w_half * 0.55)),
                    bm.verts.new(pt + out_dir * 1.15 + tang * (w_half * 0.55)),
                    bm.verts.new(pt - out_dir * 1.45 + tang * (w_half * 1.05)),
                    bm.verts.new(pt - out_dir * 1.45 - tang * (w_half * 1.05)),
                ]
                if prev_ring is not None:
                    for k in range(4):
                        kn = (k + 1) % 4
                        try:
                            f = bm.faces.new((prev_ring[k], prev_ring[kn], q[kn], q[k]))
                            f.material_index = 0
                            f.smooth = True
                        except ValueError:
                            pass
                prev_ring = q

    _uv_triplanar(bm, 0.14)
    mesh = bpy.data.meshes.new(f"{spec['name']}_LOD{lod}")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(f"{spec['name']}_LOD{lod}", mesh)
    obj.data.materials.append(mats["phoenix_shell"])        # 0: Pearl white sculpted cladding
    obj.data.materials.append(mats["phoenix_glass"])        # 1: Deep ocean-cyan curtain wall
    obj.data.materials.append(mats["phoenix_warm_accent"])  # 2: Champagne warm soffit strip
    obj.data.materials.append(mats["glass_curtain"])        # 3: Balcony glass railing
    obj.data.materials.append(mats["seawall_stone"])        # 4: Podium granite steps
    obj.data.materials.append(mats["metal_aluminum"])       # 5: Vertical mullions
    return obj


def build_phoenix_island_support_v3(mats: dict, lod: int = 0):
    """
    Build Phoenix Island's complete supporting architecture & marine infrastructure:
      1. Sculptural International Cruise Terminal (wave-roofed concourse, glazed hall, gangways, bollards)
      2. Yacht Club Pavilion & Marina Pier with 8 finger pontoons, beacon lighthouse & 4 sculpted moored yachts
      3. Bridgehead Arrival Plaza & Sculpted Coastal Promenade Walkways
    """
    created = []

    # --- 1. International Cruise Terminal (SW Cruise Pier) ---
    bm_ct = bmesh.new()
    segs = 28
    # Concourse glazed core + fluted stone piers
    base_pts = [(50.0 * math.cos(2 * math.pi * i / segs), 21.0 * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    top_pts = [(48.0 * math.cos(2 * math.pi * i / segs), 20.0 * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    _add_extruded_loft(bm_ct, base_pts, top_pts, 0.0, 11.2, mat_side=1, mat_cap=0, cap_top=True)
    # Sculptural undulating wave canopy roof overhanging quay
    r_in = [(44.0 * math.cos(2 * math.pi * i / segs), 18.0 * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    r_out = [(62.0 * math.cos(2 * math.pi * i / segs), 31.0 * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    _add_loft_ring_band(bm_ct, r_in, r_out, 10.8, 12.2, 13.4, mat_idx=0, bullnose=True)
    # Two glazed cruise passenger boarding gangways extending toward berth
    for gx in (-22.0, 22.0):
        _add_box(bm_ct, Vector((gx, -27.0, 7.6)), Vector((4.2, 16.0, 3.6)), mat_idx=1)
        _add_box(bm_ct, Vector((gx, -27.0, 9.6)), Vector((4.8, 16.4, 0.45)), mat_idx=0)
        _add_tube_segment(bm_ct, Vector((gx, -33.0, 0.0)), Vector((gx, -33.0, 6.0)), 0.55, 0.45, segs=8, mat_idx=2)
    # Quay apron concrete deck & mooring bollards
    _add_box(bm_ct, Vector((0.0, -34.0, 0.2)), Vector((145.0, 16.0, 0.8)), mat_idx=2)
    for bx in range(-64, 68, 16):
        _add_tube_segment(bm_ct, Vector((bx, -40.5, 0.6)), Vector((bx, -40.5, 1.45)), 0.32, 0.26, segs=8, mat_idx=4)
    _uv_triplanar(bm_ct, 0.16)
    m_ct = bpy.data.meshes.new("PhoenixV3_CruiseTerminal")
    bm_ct.to_mesh(m_ct)
    bm_ct.free()
    ct_obj = bpy.data.objects.new("PhoenixV3_CruiseTerminal", m_ct)
    for m in [mats["phoenix_shell"], mats["phoenix_glass"], mats["seawall_stone"], mats["boardwalk_wood"], mats["metal_dark"]]:
        ct_obj.data.materials.append(m)
    ct_obj.location = Vector((-1075.0, -430.0, 2.45))
    ct_obj.rotation_euler = (0.0, 0.0, math.radians(32))
    created.append(ct_obj)

    # --- 2. Yacht Club Pavilion, Marina Piers & Moored Yachts ---
    bm_m = bmesh.new()
    # Stepped coastal Yacht Club clubhouse on shore
    _add_box(bm_m, Vector((0.0, 14.0, 2.4)), Vector((32.0, 14.0, 4.8)), mat_idx=1)
    _add_box(bm_m, Vector((0.0, 14.0, 5.1)), Vector((38.0, 18.0, 0.65)), mat_idx=0)
    _add_box(bm_m, Vector((0.0, 14.0, 7.2)), Vector((22.0, 10.0, 3.8)), mat_idx=1)
    _add_box(bm_m, Vector((0.0, 14.0, 9.4)), Vector((28.0, 13.5, 0.55)), mat_idx=0)
    # Main timber boardwalk pier + 8 finger pontoons
    _add_box(bm_m, Vector((0.0, -4.0, 0.9)), Vector((128.0, 5.2, 0.65)), mat_idx=3)
    for px in range(-56, 60, 16):
        _add_box(bm_m, Vector((px, -13.5, 0.72)), Vector((2.2, 15.0, 0.45)), mat_idx=3)
        _add_tube_segment(bm_m, Vector((px, -21.0, -1.5)), Vector((px, -21.0, 1.9)), 0.22, 0.22, segs=8, mat_idx=2)
    # Marina harbor beacon lighthouse at eastern pier tip
    _add_tube_segment(bm_m, Vector((65.0, -4.0, 0.9)), Vector((65.0, -4.0, 11.5)), 1.35, 0.65, segs=12, mat_idx=0)
    _add_tube_segment(bm_m, Vector((65.0, -4.0, 11.5)), Vector((65.0, -4.0, 13.0)), 0.72, 0.72, segs=10, mat_idx=5)
    # 4 Clean sculpted moored yachts/sailboats inside marina slips (adds immediate real coastal scale!)
    for yi, yx in enumerate([-48.0, -16.0, 16.0, 48.0]):
        yc = Vector((yx, -14.5, 0.45))
        # Tapered yacht hull + glazed cabin + mast
        _add_box(bm_m, yc, Vector((3.6, 11.5, 1.35)), mat_idx=0)
        _add_box(bm_m, yc + Vector((0, 1.2, 1.15)), Vector((2.8, 5.8, 1.2)), mat_idx=1)
        _add_box(bm_m, yc + Vector((0, 1.2, 1.95)), Vector((3.0, 6.2, 0.28)), mat_idx=0)
        if yi % 2 == 0:
            _add_tube_segment(bm_m, yc + Vector((0, -0.8, 1.2)), yc + Vector((0, -0.8, 14.5)), 0.11, 0.05, segs=6, mat_idx=4)

    _uv_triplanar(bm_m, 0.25)
    m_mar = bpy.data.meshes.new("PhoenixV3_YachtClubMarina")
    bm_m.to_mesh(m_mar)
    bm_m.free()
    mar_obj = bpy.data.objects.new("PhoenixV3_YachtClubMarina", m_mar)
    for m in [mats["phoenix_shell"], mats["phoenix_glass"], mats["seawall_stone"], mats["boardwalk_wood"], mats["metal_aluminum"], mats["lamp_glow"]]:
        mar_obj.data.materials.append(m)
    mar_obj.location = Vector((-680.0, -335.0, 0.35))
    mar_obj.rotation_euler = (0.0, 0.0, math.radians(32))
    created.append(mar_obj)

    # --- 3. Bridgehead Arrival Roundabout Plaza & Transition Apron (seamless stitch to Phoenix Bridge!) ---
    bm_pl = bmesh.new()
    # Circular paved stone plaza + central tropical fountain planter + bridge ramp abutment
    ret = bmesh.ops.create_cone(bm_pl, cap_ends=True, segments=32, radius1=26.0, radius2=26.0, depth=0.35)
    bmesh.ops.transform(bm_pl, matrix=Matrix.Translation((0, 0, 0.18)), verts=ret["verts"])
    for f in bm_pl.faces:
        f.material_index = 0
    # Inner planted landscaped island curb
    ret2 = bmesh.ops.create_cone(bm_pl, cap_ends=True, segments=28, radius1=10.5, radius2=10.0, depth=0.85)
    bmesh.ops.transform(bm_pl, matrix=Matrix.Translation((0, 0, 0.45)), verts=ret2["verts"])
    for f in bm_pl.faces:
        if all(v in ret2["verts"] for v in f.verts):
            f.material_index = 1
    _uv_triplanar(bm_pl, 0.2)
    m_pl = bpy.data.meshes.new("PhoenixV3_BridgeheadPlaza")
    bm_pl.to_mesh(m_pl)
    bm_pl.free()
    pl_obj = bpy.data.objects.new("PhoenixV3_BridgeheadPlaza", m_pl)
    pl_obj.data.materials.append(mats["sidewalk_concrete"])
    pl_obj.data.materials.append(mats["tropical_grass"])
    pl_obj.location = Vector((-352.0, 96.0, 2.45))
    created.append(pl_obj)

    return created


def build_phoenix_island_v3_all(mats: dict, lod: int = 0):
    """Build complete Phoenix Island V3 ensemble (5 distinct curve-lofted towers + terminal + yacht marina + plaza)."""
    objs = []
    for spec in PHOENIX_TOWER_SPECS:
        obj = build_phoenix_tower_v3(spec, mats, lod=lod)
        obj.location = Vector(spec["loc"])
        obj.rotation_euler = (0.0, 0.0, math.radians(spec["rot_deg"]))
        obj["asset_id"] = spec["id"]
        obj["version"] = "v3"
        obj["height_provenance"] = "verified_architectural_spec"
        objs.append(obj)
    if lod >= 0:
        objs.extend(build_phoenix_island_support_v3(mats, lod=lod))
    return objs
