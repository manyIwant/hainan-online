"""
CITY FORGE — Full 3D Tropical Natural Asset Library for Sanya.

Strictly NO cross-card billboard trees for near/mid LODs:
  - Coconut Palms (3 growth stages & silhouettes: tall curved coastal, mid upright, young low)
    with segmented ringed trunks, 3D coconut clusters, and arched 3D pinnate fronds with V-folded leaflets!
  - Tropical Banyan Tree (榕树) with buttressed trunk, hanging aerial roots, and layered 3D branch/foliage crown.
  - Royal / Fan Palm & Flowering Sanya Bougainvillea (三角梅) tropical shrub.
  - Coastal Basalt Reef Boulders.
  - Multi-LOD (LOD0 / LOD1 / LOD2) + simplified collision proxies.
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


def _assign_uv_planar_or_cyl(bm, scale=1.0):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for loop in f.loops:
            co = loop.vert.co
            u = (math.atan2(co.y, co.x) / (2 * math.pi) + 0.5) * scale
            v = co.z * scale * 0.25
            loop[uv_layer].uv = (u, v)


def _add_tube_along_curve(bm, points, radii, rings_sides=8, mat_index=0, ring_bulge=0.0):
    """Build a smooth 3D segmented tube (trunk, branch, aerial root) along 3D control points."""
    rings = []
    n = len(points)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        if i == 0:
            tangent = (points[1] - points[0]).normalized()
        elif i == n - 1:
            tangent = (points[-1] - points[-2]).normalized()
        else:
            tangent = (points[i + 1] - points[i - 1]).normalized()

        up_ref = Vector((0, 0, 1)) if abs(tangent.z) < 0.92 else Vector((1, 0, 0))
        side = tangent.cross(up_ref).normalized()
        binorm = side.cross(tangent).normalized()

        # Subtle palm trunk leaf-scar ring ridge
        r_eff = rad * (1.0 + ring_bulge * (1.0 if i % 2 == 1 else -0.4))
        ring_verts = []
        for s in range(rings_sides):
            ang = 2.0 * math.pi * s / rings_sides
            offset = (side * math.cos(ang) + binorm * math.sin(ang)) * r_eff
            v = bm.verts.new(pt + offset)
            ring_verts.append(v)
        rings.append(ring_verts)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(rings_sides):
            sn = (s + 1) % rings_sides
            try:
                f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.material_index = mat_index
                f.smooth = True
            except ValueError:
                pass

    # Cap top
    if len(rings[-1]) >= 3:
        try:
            f = bm.faces.new(rings[-1])
            f.material_index = mat_index
        except ValueError:
            pass


def _add_pinnate_palm_frond(
    bm,
    origin: Vector,
    azimuth: float,
    pitch_deg: float,
    length: float,
    droop: float,
    num_leaflet_pairs: int,
    mat_frond: int,
    roll_deg: float = 0.0,
    simplified: bool = False,
):
    """Build a genuine 3D arched pinnate coconut palm frond with individual V-folded leaflets."""
    rot_z = Matrix.Rotation(azimuth, 3, "Z")
    rot_roll = Matrix.Rotation(math.radians(roll_deg), 3, "X")

    def frond_pt(t: float) -> Vector:
        # Local frame: +X along frond, +Z up
        p0 = math.radians(pitch_deg)
        x = length * t
        z = math.sin(p0) * length * t - droop * length * (t ** 2.15)
        y = 0.0
        local = rot_roll @ Vector((x, y, z))
        return origin + (rot_z @ local)

    def frond_frame(t: float):
        dt = 0.02
        p_a = frond_pt(max(0.0, t - dt))
        p_b = frond_pt(min(1.0, t + dt))
        fwd = (p_b - p_a).normalized()
        up_w = Vector((0, 0, 1))
        right = fwd.cross(up_w)
        if right.length < 1e-4:
            right = Vector((1, 0, 0))
        right.normalize()
        up = right.cross(fwd).normalized()
        return fwd, right, up

    # Central curved rachis (3D triangular prism)
    rachis_steps = 5 if simplified else 9
    rachis_rings = []
    for i in range(rachis_steps + 1):
        t = i / rachis_steps
        c = frond_pt(t)
        _, right, up = frond_frame(t)
        w = 0.042 * (1.0 - 0.8 * t)
        h = 0.032 * (1.0 - 0.8 * t)
        v0 = bm.verts.new(c - right * w)
        v1 = bm.verts.new(c + right * w)
        v2 = bm.verts.new(c + up * h)
        rachis_rings.append((v0, v1, v2))

    for i in range(rachis_steps):
        a0, a1, a2 = rachis_rings[i]
        b0, b1, b2 = rachis_rings[i + 1]
        for quad in [(a0, a1, b1, b0), (a1, a2, b2, b1), (a2, a0, b0, b2)]:
            try:
                f = bm.faces.new(quad)
                f.material_index = mat_frond
                f.smooth = True
            except ValueError:
                pass

    if simplified:
        # LOD1/LOD2: 3D arched twin ribbon blades (still real 3D arched V-cross-section, NOT flat cross-cards!)
        blade_steps = 6
        left_edge, mid_edge, right_edge = [], [], []
        for i in range(blade_steps + 1):
            t = 0.12 + 0.88 * (i / blade_steps)
            c = frond_pt(t)
            _, right, up = frond_frame(t)
            envelope = math.sin(math.pi * (i / blade_steps)) ** 0.7
            half_w = length * 0.24 * envelope
            drop_z = half_w * 0.42
            mid_edge.append(bm.verts.new(c + up * 0.03))
            left_edge.append(bm.verts.new(c - right * half_w - up * drop_z))
            right_edge.append(bm.verts.new(c + right * half_w - up * drop_z))
        for i in range(blade_steps):
            for quad in [
                (mid_edge[i], left_edge[i], left_edge[i + 1], mid_edge[i + 1]),
                (mid_edge[i], mid_edge[i + 1], right_edge[i + 1], right_edge[i]),
            ]:
                try:
                    f = bm.faces.new(quad)
                    f.material_index = mat_frond
                    f.smooth = True
                except ValueError:
                    pass
        return

    # LOD0: Individual lush overlapping 3D arched leaflets on both sides of the rachis!
    for j in range(num_leaflet_pairs):
        t = 0.10 + 0.87 * (j / max(1, num_leaflet_pairs - 1))
        c = frond_pt(t)
        fwd, right, up = frond_frame(t)
        env = math.sin(math.pi * ((t - 0.06) / 0.94)) ** 0.62
        l_len = length * 0.31 * max(0.30, env)
        l_wid = 0.125 * (0.72 + 0.55 * env)

        for sign in (-1.0, 1.0):
            # V-folded full leaflets sweeping forward & drooping naturally under tropical sun
            dir_mid = (right * sign * 0.84 + fwd * 0.36 + up * 0.16).normalized()
            dir_tip = (right * sign * 0.68 + fwd * 0.25 - up * 0.66).normalized()

            p_base_a = c - fwd * (l_wid * 0.58)
            p_base_b = c + fwd * (l_wid * 0.58)
            p_mid_a = c + dir_mid * (l_len * 0.52) - fwd * (l_wid * 0.48) + up * 0.04
            p_mid_b = c + dir_mid * (l_len * 0.52) + fwd * (l_wid * 0.48) + up * 0.04
            p_tip = c + dir_mid * (l_len * 0.52) + dir_tip * (l_len * 0.58)

            va = bm.verts.new(p_base_a)
            vb = bm.verts.new(p_base_b)
            vma = bm.verts.new(p_mid_a)
            vmb = bm.verts.new(p_mid_b)
            vt = bm.verts.new(p_tip)

            try:
                f1 = bm.faces.new((va, vb, vmb, vma))
                f2 = bm.faces.new((vma, vmb, vt))
                f1.material_index = mat_frond
                f2.material_index = mat_frond
                f1.smooth = True
                f2.smooth = True
            except ValueError:
                pass


def build_coconut_palm(name: str, mats: dict, variant: str = "tall_curved", lod: int = 0, seed: int = 42):
    """
    Build a high-craft lush 3D Sanya Coconut Palm (Cocos nucifera).
    Variants:
      - 'tall_curved': Iconic 13.5m coastal leaning Sanya Bay palm
      - 'medium_upright': 9.2m promenade palm
      - 'young_low': 4.8m young beachside palm with lush wide fronds
    """
    rng = random.Random(seed)
    bm = bmesh.new()

    if variant == "tall_curved":
        height = 13.5
        lean_x, lean_y = 2.6, 0.55
        r_base, r_top = 0.29, 0.13
        n_fronds = 20 if lod == 0 else (12 if lod == 1 else 7)
        frond_len = 3.85
        leaflets = 20
    elif variant == "medium_upright":
        height = 9.2
        lean_x, lean_y = 0.85, -0.35
        r_base, r_top = 0.25, 0.13
        n_fronds = 18 if lod == 0 else (11 if lod == 1 else 7)
        frond_len = 3.55
        leaflets = 18
    else:  # young_low
        height = 4.6
        lean_x, lean_y = 0.45, 0.20
        r_base, r_top = 0.23, 0.14
        n_fronds = 16 if lod == 0 else (10 if lod == 1 else 6)
        frond_len = 3.10
        leaflets = 16

    trunk_segs = 18 if lod == 0 else (10 if lod == 1 else 6)
    trunk_sides = 10 if lod == 0 else (7 if lod == 1 else 5)
    pts, rads = [], []
    for i in range(trunk_segs + 1):
        t = i / trunk_segs
        x = lean_x * (math.sin(t * math.pi * 0.72)) * (0.4 + 0.6 * t)
        y = lean_y * (t ** 1.4)
        z = height * t
        flare = 0.12 * math.exp(-t * 14.0)
        rad = r_base * (1.0 - t) + r_top * t + flare
        pts.append(Vector((x, y, z)))
        rads.append(rad)

    _add_tube_along_curve(bm, pts, rads, rings_sides=trunk_sides, mat_index=0, ring_bulge=0.055 if lod == 0 else 0.0)
    crown_pos = pts[-1]

    if lod <= 1:
        n_nuts = 6 if lod == 0 else 4
        for k in range(n_nuts):
            ang = k * (2 * math.pi / n_nuts) + rng.uniform(-0.2, 0.2)
            nut_center = crown_pos + Vector((math.cos(ang) * 0.22, math.sin(ang) * 0.22, -0.22 - rng.uniform(0.0, 0.14)))
            ret = bmesh.ops.create_icosphere(bm, subdivisions=2 if lod == 0 else 1, radius=0.115)
            for v in ret["verts"]:
                v.co.z *= 1.18
                v.co += nut_center
            for f in bm.faces:
                if all(v in ret["verts"] for v in f.verts):
                    f.material_index = 3
                    f.smooth = True

    golden_angle = 2.3999632297
    for k in range(n_fronds):
        tier_t = k / max(1, n_fronds - 1)
        az = k * golden_angle + rng.uniform(-0.14, 0.14)
        pitch = -12.0 + tier_t * 68.0 + rng.uniform(-5.0, 5.0)
        droop = 0.44 - tier_t * 0.16 + rng.uniform(-0.04, 0.04)
        flen = frond_len * (0.94 + 0.14 * math.sin(tier_t * math.pi)) * (1.0 if tier_t < 0.85 else 0.80)
        mat_f = 2 if tier_t > 0.55 else 1
        _add_pinnate_palm_frond(
            bm,
            origin=crown_pos + Vector((0, 0, -0.05 + tier_t * 0.26)),
            azimuth=az,
            pitch_deg=pitch,
            length=flen,
            droop=droop,
            num_leaflet_pairs=leaflets,
            mat_frond=mat_f,
            roll_deg=rng.uniform(-16.0, 16.0),
            simplified=(lod >= 1),
        )

    _assign_uv_planar_or_cyl(bm, scale=1.0)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["palm_trunk"])          # 0
    obj.data.materials.append(mats["palm_frond"])          # 1
    obj.data.materials.append(mats["palm_frond_sunlit"])   # 2
    obj.data.materials.append(mats["coconut_husk"])        # 3
    return obj


def _add_leaf_sprig(bm, center: Vector, radius: float, rng: random.Random, mat_idx: int, n_leaves: int = 12):
    """Build a dense, realistic 3D botanical leaf-sprig cluster (folded ovate leaves, NEVER smooth cartoon spheres!)."""
    for _ in range(n_leaves):
        # Random point in flattened ellipsoidal crown pocket
        u = rng.uniform(0, 2 * math.pi)
        v = rng.uniform(-0.65, 0.85)
        r = radius * (rng.random() ** 0.45)
        pos = center + Vector((math.cos(u) * math.sqrt(max(0.05, 1 - v * v)) * r * 1.15,
                               math.sin(u) * math.sqrt(max(0.05, 1 - v * v)) * r * 1.15,
                               v * r * 0.65))
        # Outward-tilted leaf orientation
        out_dir = (pos - center)
        if out_dir.length < 1e-4:
            out_dir = Vector((math.cos(u), math.sin(u), 0.3))
        out_dir.normalize()
        rot = Euler((
            rng.uniform(-0.65, 0.55),
            rng.uniform(-0.55, 0.55),
            math.atan2(out_dir.y, out_dir.x) + rng.uniform(-0.5, 0.5),
        ), "XYZ").to_matrix()

        llen = rng.uniform(0.42, 0.72)
        lwid = llen * rng.uniform(0.46, 0.62)
        fold = lwid * 0.22
        # Folded 3D diamond/ovate leaf cluster blade (2 crisp angled triangles with natural V-crease)
        p0 = pos + rot @ Vector((0.0, 0.0, 0.0))
        p1 = pos + rot @ Vector((llen * 0.48, -lwid * 0.5, fold))
        p2 = pos + rot @ Vector((llen * 0.48, 0.0, -fold * 0.3))
        p3 = pos + rot @ Vector((llen * 0.48, lwid * 0.5, fold))
        p4 = pos + rot @ Vector((llen, 0.0, -llen * 0.14))

        v0, v1, v2, v3, v4 = bm.verts.new(p0), bm.verts.new(p1), bm.verts.new(p2), bm.verts.new(p3), bm.verts.new(p4)
        for tri in [(v0, v1, v2), (v0, v2, v3), (v1, v4, v2), (v2, v4, v3)]:
            try:
                f = bm.faces.new(tri)
                f.material_index = mat_idx
                f.smooth = False
            except ValueError:
                pass


def build_banyan_tree(name: str, mats: dict, lod: int = 0, seed: int = 108):
    """
    Build a realistic tropical Sanya Banyan tree (Ficus microcarpa / 热带榕树) with:
      - Fluted buttressed trunk + 6 gnarled primary limbs + secondary boughs
      - Hanging aerial prop roots descending organically to the ground
      - Dense 3D multi-layered botanical leaf-sprig crown (ZERO cartoon blob spheres!)
    """
    rng = random.Random(seed)
    bm = bmesh.new()

    trunk_pts = [
        Vector((0.0, 0.0, 0.0)),
        Vector((0.08, -0.05, 1.0)),
        Vector((-0.05, 0.08, 2.2)),
        Vector((0.0, 0.0, 3.3)),
    ]
    _add_tube_along_curve(bm, trunk_pts, [0.72, 0.50, 0.43, 0.36], rings_sides=10 if lod == 0 else 6, mat_index=0)

    canopy_nodes = []
    n_limbs = 6 if lod == 0 else 4
    for i in range(n_limbs):
        ang = i * (2 * math.pi / n_limbs) + rng.uniform(-0.22, 0.22)
        reach = rng.uniform(3.5, 4.9)
        top_z = rng.uniform(5.2, 6.8)
        p0 = Vector((0.0, 0.0, 2.8))
        p1 = Vector((math.cos(ang) * reach * 0.42, math.sin(ang) * reach * 0.42, 4.1 + rng.uniform(-0.2, 0.4)))
        p2 = Vector((math.cos(ang) * reach * 0.82, math.sin(ang) * reach * 0.82, top_z - 0.5))
        p3 = Vector((math.cos(ang) * reach, math.sin(ang) * reach, top_z))
        _add_tube_along_curve(bm, [p0, p1, p2, p3], [0.24, 0.18, 0.12, 0.07], rings_sides=7 if lod == 0 else 5, mat_index=0)
        canopy_nodes.append((p2, 2.2, 1))
        canopy_nodes.append((p3, 2.0, 2 if i % 2 == 0 else 1))

        # Secondary forked bough
        if lod == 0:
            ang2 = ang + rng.choice([-0.48, 0.48])
            p_sub = p1 + Vector((math.cos(ang2) * 2.2, math.sin(ang2) * 2.2, 1.8))
            _add_tube_along_curve(bm, [p1, (p1 + p_sub) * 0.5 + Vector((0, 0, 0.3)), p_sub], [0.13, 0.09, 0.05], rings_sides=5, mat_index=0)
            canopy_nodes.append((p_sub, 1.8, 1))

            # Hanging aerial prop roots
            for r_i in range(2):
                anchor = p1.lerp(p2, 0.25 + 0.45 * r_i)
                g_off = Vector((rng.uniform(-0.30, 0.30), rng.uniform(-0.30, 0.30), 0.0))
                root_pts = [
                    anchor,
                    Vector((anchor.x + g_off.x * 0.4, anchor.y + g_off.y * 0.4, anchor.z * 0.62)),
                    Vector((anchor.x + g_off.x * 0.85, anchor.y + g_off.y * 0.85, anchor.z * 0.26)),
                    Vector((anchor.x + g_off.x, anchor.y + g_off.y, 0.0)),
                ]
                _add_tube_along_curve(bm, root_pts, [0.052, 0.038, 0.042, 0.062], rings_sides=5, mat_index=0)

    # Upper crown pockets
    canopy_nodes.extend([
        (Vector((0.0, 0.0, 7.2)), 2.8, 2),
        (Vector((1.2, -0.9, 6.6)), 2.2, 2),
        (Vector((-1.3, 1.0, 6.7)), 2.3, 1),
        (Vector((0.0, 0.0, 5.8)), 2.6, 1),
    ])

    leaves_per_node = 42 if lod == 0 else 16
    for ctr, rad, mi in canopy_nodes:
        _add_leaf_sprig(bm, ctr, rad, rng, mat_idx=mi, n_leaves=leaves_per_node)

    _assign_uv_planar_or_cyl(bm, scale=1.0)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["banyan_bark"])        # 0
    obj.data.materials.append(mats["banyan_leaf"])        # 1
    obj.data.materials.append(mats["palm_frond_sunlit"])  # 2
    return obj


def build_bougainvillea_shrub(name: str, mats: dict, lod: int = 0, seed: int = 77):
    """Build a realistic 3D Sanya Bougainvillea (三角梅) flowering tropical shrub using layered 3D leaf & bract sprigs."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # Woody stems
    for i in range(4):
        ang = i * 1.57 + rng.uniform(-0.3, 0.3)
        p0 = Vector((0, 0, 0))
        p1 = Vector((math.cos(ang) * 0.45, math.sin(ang) * 0.45, 0.65))
        _add_tube_along_curve(bm, [p0, p1], [0.04, 0.02], rings_sides=5, mat_index=0)

    n_leaf_sprigs = 95 if lod == 0 else 32
    _add_leaf_sprig(bm, Vector((0, 0, 0.72)), 1.05, rng, mat_idx=1, n_leaves=n_leaf_sprigs)
    # Vibrant magenta Bougainvillea flower bract clusters blooming across outer crown
    n_flower_sprigs = 48 if lod == 0 else 16
    _add_leaf_sprig(bm, Vector((0, 0, 0.96)), 1.12, rng, mat_idx=2, n_leaves=n_flower_sprigs)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["banyan_bark"])           # 0
    obj.data.materials.append(mats["banyan_leaf"])           # 1
    obj.data.materials.append(mats["bougainvillea_flower"])  # 2
    return obj


def build_coastal_boulder(name: str, mats: dict, radius: float = 1.6, seed: int = 31):
    """Build a natural displaced coastal reef/granite boulder for Sanya Bay & Phoenix Island shore."""
    rng = random.Random(seed)
    bm = bmesh.new()
    ret = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=radius)
    ph1, ph2, ph3 = rng.uniform(0, 6), rng.uniform(0, 6), rng.uniform(0, 6)
    for v in ret["verts"]:
        p = v.co
        d = (
            0.22 * math.sin(p.x * 1.4 + ph1) * math.cos(p.y * 1.3 + ph2)
            + 0.11 * math.sin(p.z * 2.7 + ph3)
            + 0.06 * math.cos((p.x + p.y) * 3.5)
        )
        v.co = Vector((p.x * (1.2 + d), p.y * (0.92 - d * 0.5), max(-radius * 0.25, p.z * 0.64 * (1.0 + d))))
    for f in bm.faces:
        f.material_index = 0
        f.smooth = True
    _assign_uv_planar_or_cyl(bm, scale=0.6)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["coastal_rock"])
    return obj
