"""
CITY FORGE — Modular Sanya Street Assets & GIS Road/Sidewalk/Crosswalk Generator.

Produces realistic, reusable 3D modular assets matching Sanya's coastal tropical streetscape:
  - Sanya coastal twin-arm LED streetlamp
  - Sanya tropical arched bus shelter with backlit route display & bench
  - Cantilevered traffic signal gantry (3-aspect hooded LED lamps)
  - Coconut Dream Corridor beachside timber-and-stone viewing pavilion (椰梦长廊观海亭)
  - Curved granite-and-teak coastal promenade bench
  - Municipal white/silver road guardrail segment
  - GIS-driven 3D road carriageways, raised concrete curbs, tiled sidewalks, lane markings, and zebra crosswalks
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix


def _add_box(bm, center: Vector, size: Vector, mat_index=0, rot_z=0.0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    m = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((size.x, size.y, size.z, 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=ret["verts"])
    for f in bm.faces:
        if all(v in ret["verts"] for v in f.verts):
            f.material_index = mat_index
    return ret["verts"]


def _add_cyl(bm, p0: Vector, p1: Vector, r0: float, r1: float = None, segs: int = 10, mat_index: int = 0):
    if r1 is None:
        r1 = r0
    vec = p1 - p0
    length = vec.length
    if length < 1e-5:
        return
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length
    )
    mid = (p0 + p1) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(vec.normalized())
    m = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=ret["verts"])
    for f in bm.faces:
        if all(v in ret["verts"] for v in f.verts):
            f.material_index = mat_index
            f.smooth = True


def _box_uv(bm, scale=0.5):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv_layer].uv = (co.x * scale, co.z * scale)


def build_coastal_streetlight(name: str, mats: dict, twin_arm: bool = True):
    """Sanya Bay sleek white/aluminum coastal LED streetlight (8.5m height) with arched wave arms."""
    bm = bmesh.new()
    # Concrete base plinth
    _add_cyl(bm, Vector((0, 0, 0)), Vector((0, 0, 0.45)), 0.24, 0.19, segs=10, mat_index=1)
    # Tapered aluminum pole
    _add_cyl(bm, Vector((0, 0, 0.45)), Vector((0, 0, 8.2)), 0.125, 0.068, segs=10, mat_index=0)
    # Finial cap
    _add_cyl(bm, Vector((0, 0, 8.2)), Vector((0, 0, 8.55)), 0.075, 0.015, segs=8, mat_index=0)

    sides = (-1.0, 1.0) if twin_arm else (1.0,)
    for s in sides:
        # Gracefully arched cantilevered arm
        pts = [
            Vector((0, 0, 7.2)),
            Vector((s * 0.55, 0, 7.65)),
            Vector((s * 1.15, 0, 7.95)),
            Vector((s * 1.65, 0, 7.98)),
        ]
        for i in range(len(pts) - 1):
            _add_cyl(bm, pts[i], pts[i + 1], 0.042 - i * 0.006, 0.036 - i * 0.006, segs=8, mat_index=0)
        # Sleek LED luminaire housing
        _add_box(bm, Vector((s * 1.80, 0, 7.96)), Vector((0.58, 0.26, 0.09)), mat_index=0)
        # Emissive diffuser plate
        _add_box(bm, Vector((s * 1.80, 0, 7.90)), Vector((0.48, 0.20, 0.03)), mat_index=2)

    _box_uv(bm, 0.5)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["metal_aluminum"])    # 0
    obj.data.materials.append(mats["concrete_trim"])     # 1
    obj.data.materials.append(mats["lamp_glow"])         # 2
    return obj


def build_bus_shelter(name: str, mats: dict):
    """Authentic Sanya tropical coastal bus shelter (5.2m wide) with arched wave canopy, route display & bench."""
    bm = bmesh.new()
    # Raised platform curb
    _add_box(bm, Vector((0, 0, 0.06)), Vector((5.4, 2.0, 0.12)), mat_index=1)
    # 3 rear vertical steel columns
    for x in (-2.2, 0.0, 2.2):
        _add_cyl(bm, Vector((x, -0.68, 0.12)), Vector((x, -0.68, 2.75)), 0.065, 0.060, segs=10, mat_index=0)
        # Curved support ribs forward
        _add_box(bm, Vector((x, 0.05, 2.82)), Vector((0.10, 1.85, 0.08)), mat_index=0)

    # Arched tropical wave roof canopy
    steps = 10
    for i in range(steps):
        t0, t1 = i / steps, (i + 1) / steps
        y0 = -0.95 + 2.15 * t0
        y1 = -0.95 + 2.15 * t1
        z0 = 2.72 + 0.24 * math.sin(t0 * math.pi)
        z1 = 2.72 + 0.24 * math.sin(t1 * math.pi)
        ym = 0.5 * (y0 + y1)
        zm = 0.5 * (z0 + z1)
        _add_box(bm, Vector((0, ym, zm)), Vector((5.5, (y1 - y0) + 0.04, 0.07)), mat_index=2)

    # Backlit Sanya route map & ad lightbox panel (left bay)
    _add_box(bm, Vector((-1.1, -0.62, 1.48)), Vector((1.75, 0.16, 1.55)), mat_index=0)
    _add_box(bm, Vector((-1.1, -0.53, 1.48)), Vector((1.58, 0.03, 1.38)), mat_index=4)

    # Tempered glass back windbreak (right bay)
    _add_box(bm, Vector((1.1, -0.64, 1.45)), Vector((1.95, 0.04, 1.65)), mat_index=3)

    # Teak-slat waiting bench
    for sx in (0.35, 1.85):
        _add_box(bm, Vector((sx, -0.25, 0.28)), Vector((0.08, 0.42, 0.36)), mat_index=0)
    for slat_y in (-0.42, -0.26, -0.10):
        _add_box(bm, Vector((1.10, slat_y, 0.48)), Vector((1.90, 0.12, 0.045)), mat_index=5)

    # Bus stop signpost totems
    _add_cyl(bm, Vector((2.65, 0.55, 0.12)), Vector((2.65, 0.55, 2.45)), 0.045, 0.045, segs=8, mat_index=0)
    _add_box(bm, Vector((2.65, 0.55, 2.05)), Vector((0.42, 0.08, 0.65)), mat_index=4)

    _box_uv(bm, 0.4)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["metal_dark"])        # 0
    obj.data.materials.append(mats["sidewalk_concrete"]) # 1
    obj.data.materials.append(mats["phoenix_shell"])     # 2
    obj.data.materials.append(mats["glass_curtain"])     # 3
    obj.data.materials.append(mats["lamp_glow"])         # 4
    obj.data.materials.append(mats["boardwalk_wood"])    # 5
    return obj


def build_traffic_signal(name: str, mats: dict):
    """Cantilevered Sanya intersection traffic signal gantry (6.2m height, 4.2m arm)."""
    bm = bmesh.new()
    _add_cyl(bm, Vector((0, 0, 0)), Vector((0, 0, 6.2)), 0.14, 0.10, segs=10, mat_index=0)
    _add_cyl(bm, Vector((0, 0, 5.75)), Vector((4.2, 0, 5.75)), 0.09, 0.065, segs=8, mat_index=0)

    # Two horizontal 3-aspect LED signal heads along gantry (visible on both front & rear faces)
    for hx in (2.1, 3.6):
        _add_box(bm, Vector((hx, 0.0, 5.55)), Vector((1.12, 0.28, 0.38)), mat_index=1)
        for face_y in (-0.15, 0.15):
            _add_box(bm, Vector((hx - 0.32, face_y, 5.55)), Vector((0.22, 0.04, 0.22)), mat_index=2)  # Red
            _add_box(bm, Vector((hx, face_y, 5.55)), Vector((0.22, 0.04, 0.22)), mat_index=3)         # Amber
            _add_box(bm, Vector((hx + 0.32, face_y, 5.55)), Vector((0.22, 0.04, 0.22)), mat_index=4)  # Green

    # Pedestrian crossing signal head on vertical mast
    _add_box(bm, Vector((0, 0.0, 2.75)), Vector((0.28, 0.24, 0.62)), mat_index=1)
    for face_y in (-0.13, 0.13):
        _add_box(bm, Vector((0, face_y, 2.58)), Vector((0.16, 0.03, 0.18)), mat_index=4)

    _box_uv(bm, 0.5)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["metal_aluminum"])         # 0
    obj.data.materials.append(mats["metal_dark"])             # 1
    obj.data.materials.append(mats["signal_red"])             # 2
    obj.data.materials.append(mats["road_marking_yellow"])    # 3
    obj.data.materials.append(mats["signal_green"])           # 4
    return obj


def build_beach_pavilion(name: str, mats: dict):
    """Coconut Dream Corridor (椰梦长廊) coastal timber-and-stone viewing pavilion/pergola."""
    bm = bmesh.new()
    # Elevated coastal stone terrace deck with 2 wide beach steps
    _add_box(bm, Vector((0, 0, 0.22)), Vector((6.2, 4.6, 0.44)), mat_index=1)
    _add_box(bm, Vector((0, 0, 0.47)), Vector((5.8, 4.2, 0.08)), mat_index=0)  # Timber inlay deck
    _add_box(bm, Vector((0, 2.55, 0.12)), Vector((3.4, 0.55, 0.24)), mat_index=1)

    # 6 robust tropical hardwood columns with stone plinths
    for x in (-2.5, 0.0, 2.5):
        for y in (-1.75, 1.75):
            _add_box(bm, Vector((x, y, 0.72)), Vector((0.36, 0.36, 0.48)), mat_index=1)
            _add_box(bm, Vector((x, y, 2.25)), Vector((0.24, 0.24, 2.70)), mat_index=0)

    # Perimeter timber beams
    for y in (-1.75, 1.75):
        _add_box(bm, Vector((0, y, 3.62)), Vector((5.6, 0.22, 0.24)), mat_index=0)
    for x in (-2.5, 0.0, 2.5):
        _add_box(bm, Vector((x, 0, 3.62)), Vector((0.22, 4.1, 0.24)), mat_index=0)

    # Tropical pitched louvered shade roof with terracotta ridge overhang
    for side in (-1.0, 1.0):
        # Sloped roof planes
        ret = bmesh.ops.create_cube(bm, size=1.0)
        m = (
            Matrix.Translation(Vector((0, side * 1.18, 4.15)))
            @ Matrix.Rotation(math.radians(-side * 19.0), 4, "X")
            @ Matrix.Diagonal((6.5, 2.55, 0.12, 1.0))
        )
        bmesh.ops.transform(bm, matrix=m, verts=ret["verts"])
        for f in bm.faces:
            if all(v in ret["verts"] for v in f.verts):
                f.material_index = 2

    # Louvered sun rafters underneath
    for lx in range(-12, 13, 2):
        _add_box(bm, Vector((lx * 0.24, 0, 3.80)), Vector((0.07, 4.3, 0.12)), mat_index=0)

    # Built-in coastal teak benches along east/west sides
    for bx in (-2.05, 2.05):
        _add_box(bm, Vector((bx, 0, 0.88)), Vector((0.55, 2.6, 0.08)), mat_index=0)
        _add_box(bm, Vector((bx, -0.9, 0.68)), Vector((0.42, 0.16, 0.36)), mat_index=1)
        _add_box(bm, Vector((bx, 0.9, 0.68)), Vector((0.42, 0.16, 0.36)), mat_index=1)

    _box_uv(bm, 0.35)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["boardwalk_wood"])    # 0
    obj.data.materials.append(mats["seawall_stone"])     # 1
    obj.data.materials.append(mats["terracotta_roof"])   # 2
    return obj


def build_coastal_bench(name: str, mats: dict):
    """Granite-base & teak-slat Sanya waterfront bench (2.2m)."""
    bm = bmesh.new()
    for sx in (-0.82, 0.82):
        _add_box(bm, Vector((sx, 0, 0.22)), Vector((0.18, 0.56, 0.44)), mat_index=1)
    for sy in (-0.20, -0.07, 0.07, 0.20):
        _add_box(bm, Vector((0, sy, 0.47)), Vector((2.20, 0.10, 0.05)), mat_index=0)
    # Backrest posts & slats
    for sx in (-0.75, 0.75):
        _add_box(bm, Vector((sx, -0.26, 0.68)), Vector((0.06, 0.06, 0.46)), mat_index=2)
    for sz in (0.72, 0.86):
        _add_box(bm, Vector((0, -0.28, sz)), Vector((2.16, 0.04, 0.10)), mat_index=0)

    _box_uv(bm, 0.5)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["boardwalk_wood"])  # 0
    obj.data.materials.append(mats["seawall_stone"])   # 1
    obj.data.materials.append(mats["metal_dark"])      # 2
    return obj


def build_road_guardrail(name: str, mats: dict, length: float = 3.0):
    """Modular white/silver Sanya municipal road/sidewalk guardrail (3.0m segment)."""
    bm = bmesh.new()
    # Two vertical posts
    for px in (-length * 0.48, length * 0.48):
        _add_box(bm, Vector((px, 0, 0.45)), Vector((0.08, 0.08, 0.90)), mat_index=0)
        _add_box(bm, Vector((px, 0, 0.04)), Vector((0.18, 0.18, 0.08)), mat_index=1)
    # Top & bottom horizontal rails
    _add_box(bm, Vector((0, 0, 0.85)), Vector((length, 0.06, 0.06)), mat_index=0)
    _add_box(bm, Vector((0, 0, 0.18)), Vector((length, 0.05, 0.05)), mat_index=0)
    # Vertical balusters
    n_bars = 10
    for i in range(1, n_bars):
        bx = -length * 0.46 + (length * 0.92) * (i / n_bars)
        _add_box(bm, Vector((bx, 0, 0.51)), Vector((0.028, 0.028, 0.64)), mat_index=0)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["phoenix_shell"])   # 0
    obj.data.materials.append(mats["metal_dark"])      # 1
    return obj


def build_road_network_mesh(name: str, roads: list, mats: dict, elev_fn=None):
    """
    Generate real 3D road carriageways, raised concrete curbs, sidewalks, centerlines,
    and zebra crosswalks directly from fused OSM road polylines!
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    for r in roads:
        if r.get("is_bridge"):
            continue  # Bridges are built as dedicated 3D arch/pier structures
        pts = r.get("points_enu", [])
        if len(pts) < 2:
            continue
        hw = r.get("highway", "residential")
        width = float(r.get("width_m", 8.0))
        half_w = width * 0.5
        is_ped = hw in ("footway", "path", "pedestrian", "cycleway")
        sidewalk_w = 0.0 if is_ped else (2.6 if hw in ("primary", "secondary", "trunk") else 1.6)

        # Priority Z-layering to eliminate any coplanar Z-fighting at road intersections
        z_bias = {
            "trunk": 0.14,
            "primary": 0.13,
            "secondary": 0.12,
            "tertiary": 0.11,
            "residential": 0.10,
            "service": 0.09,
            "pedestrian": 0.15,
            "footway": 0.15,
            "path": 0.15,
        }.get(hw, 0.10)

        for i in range(len(pts) - 1):
            p0 = Vector((pts[i][0], pts[i][1], 0.0))
            p1 = Vector((pts[i + 1][0], pts[i + 1][1], 0.0))
            seg = p1 - p0
            seg_len = seg.length
            if seg_len < 0.8:
                continue
            fwd = seg / seg_len
            right = Vector((fwd.y, -fwd.x, 0.0))

            z0 = (elev_fn(p0.x, p0.y) if elev_fn else 2.0) + z_bias
            z1 = (elev_fn(p1.x, p1.y) if elev_fn else 2.0) + z_bias
            p0.z, p1.z = z0, z1

            # Main carriageway ribbon
            mat_main = 1 if is_ped else 0
            v00 = bm.verts.new(p0 - right * half_w)
            v01 = bm.verts.new(p0 + right * half_w)
            v11 = bm.verts.new(p1 + right * half_w)
            v10 = bm.verts.new(p1 - right * half_w)
            try:
                f = bm.faces.new((v00, v01, v11, v10))
                f.material_index = mat_main
                f.loops[0][uv_layer].uv = (0, 0)
                f.loops[1][uv_layer].uv = (width * 0.2, 0)
                f.loops[2][uv_layer].uv = (width * 0.2, seg_len * 0.2)
                f.loops[3][uv_layer].uv = (0, seg_len * 0.2)
            except ValueError:
                pass

            if not is_ped:
                # Raised sidewalks + curbs on both sides
                curb_h = 0.16
                for side in (-1.0, 1.0):
                    a_in = p0 + right * (side * half_w)
                    b_in = p1 + right * (side * half_w)
                    a_in_top = a_in + Vector((0, 0, curb_h))
                    b_in_top = b_in + Vector((0, 0, curb_h))
                    a_out_top = p0 + right * (side * (half_w + sidewalk_w)) + Vector((0, 0, curb_h))
                    b_out_top = p1 + right * (side * (half_w + sidewalk_w)) + Vector((0, 0, curb_h))
                    try:
                        # Top sidewalk strip
                        verts_top = (
                            bm.verts.new(a_in_top),
                            bm.verts.new(a_out_top),
                            bm.verts.new(b_out_top),
                            bm.verts.new(b_in_top),
                        ) if side > 0 else (
                            bm.verts.new(a_out_top),
                            bm.verts.new(a_in_top),
                            bm.verts.new(b_in_top),
                            bm.verts.new(b_out_top),
                        )
                        ft = bm.faces.new(verts_top)
                        ft.material_index = 1
                        for lp in ft.loops:
                            lp[uv_layer].uv = (lp.vert.co.x * 0.35, lp.vert.co.y * 0.35)
                        # Curb vertical face
                        fc = bm.faces.new((
                            bm.verts.new(a_in),
                            bm.verts.new(b_in),
                            bm.verts.new(b_in_top),
                            bm.verts.new(a_in_top),
                        ))
                        fc.material_index = 4
                    except ValueError:
                        pass

                # Yellow double centerline on primary/secondary roads
                if hw in ("trunk", "primary", "secondary") and seg_len > 4.0:
                    for off in (-0.14, 0.14):
                        c0 = p0 + right * off + Vector((0, 0, 0.025))
                        c1 = p1 + right * off + Vector((0, 0, 0.025))
                        try:
                            fl = bm.faces.new((
                                bm.verts.new(c0 - right * 0.06),
                                bm.verts.new(c0 + right * 0.06),
                                bm.verts.new(c1 + right * 0.06),
                                bm.verts.new(c1 - right * 0.06),
                            ))
                            fl.material_index = 3
                        except ValueError:
                            pass

                # Zebra crosswalk near start of longer major road segments
                if hw in ("primary", "secondary", "tertiary") and seg_len > 22.0 and (i % 3 == 0):
                    cw_c = p0 + fwd * 4.5 + Vector((0, 0, 0.03))
                    n_stripes = max(3, int(width / 1.15))
                    for si in range(n_stripes):
                        lat = -half_w + 0.65 + si * ((width - 1.3) / max(1, n_stripes - 1))
                        sc = cw_c + right * lat
                        try:
                            fz = bm.faces.new((
                                bm.verts.new(sc - right * 0.22 - fwd * 1.4),
                                bm.verts.new(sc + right * 0.22 - fwd * 1.4),
                                bm.verts.new(sc + right * 0.22 + fwd * 1.4),
                                bm.verts.new(sc - right * 0.22 + fwd * 1.4),
                            ))
                            fz.material_index = 2
                        except ValueError:
                            pass

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mats["asphalt_road"])          # 0
    obj.data.materials.append(mats["sidewalk_concrete"])     # 1
    obj.data.materials.append(mats["road_marking_white"])    # 2
    obj.data.materials.append(mats["road_marking_yellow"])   # 3
    obj.data.materials.append(mats["concrete_trim"])         # 4
    return obj
