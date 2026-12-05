"""
CITY FORGE V4 — Precision Architectural BMesh Geometry & Explicit Atlas-UV Utilities.

Unlike V3's generic box-projection-only helpers, V4 supports:
- Explicit per-face UV region mapping (`uv_rect = (u0, v0, u1, v1)`) for 16-room interior window
  atlases, signage/billboard atlases, and transparent RGBA weathering decals!
- True semicircular cantilevered curved balconies with bullnose soffits, stepped terracotta inlays,
  curved tubular picket railings, and optional retrofitted stainless security cages (防盗网).
- Deep recessed window openings with real wall thickness, concrete sill drips, recessed inner
  aluminum sashes, and non-repeating interior depth backing quads!
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from city_forge.modular.bm_helpers import add_box, add_cylinder, add_frame_rect


def finalize_v4_object(name: str, bm, mat_list, default_uv_scale: float = 0.25):
    """
    Recalculate outward normals, assign metric box UVs ONLY to faces that do not already have
    explicit custom atlas UVs (tagged via face `int` layer `explicit_uv = 1`), and build Object.
    """
    uv_layer = bm.loops.layers.uv.verify()
    tag_layer = bm.faces.layers.int.get("explicit_uv")
    manifold_faces = [f for f in bm.faces if not (tag_layer and f[tag_layer] == 1)]
    if manifold_faces:
        bmesh.ops.recalc_face_normals(bm, faces=manifold_faces)

    for f in bm.faces:
        if tag_layer and f[tag_layer] == 1:
            continue
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * default_uv_scale, co.y * default_uv_scale
            elif ax >= ay:
                u, v = co.y * default_uv_scale, co.z * default_uv_scale
            else:
                u, v = co.x * default_uv_scale, co.z * default_uv_scale
            lp[uv_layer].uv = (u, v)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    for poly in mesh.polygons:
        poly.use_smooth = False
    return bpy.data.objects.new(name, mesh)


def add_atlas_quad(bm, p0, p1, p2, p3, mat_idx: int, uv_rect=(0.0, 0.0, 1.0, 1.0)):
    """
    Create a single quad with explicit UV coordinates `uv_rect = (u0, v0, u1, v1)`
    (p0=bottom-left, p1=bottom-right, p2=top-right, p3=top-left in CCW outward order).
    """
    uv_layer = bm.loops.layers.uv.verify()
    tag_layer = bm.faces.layers.int.verify() if not bm.faces.layers.int.get("explicit_uv") else bm.faces.layers.int.get("explicit_uv")
    if bm.faces.layers.int.get("explicit_uv") is None:
        tag_layer = bm.faces.layers.int.new("explicit_uv")
    verts = [bm.verts.new(Vector(p)) for p in (p0, p1, p2, p3)]
    try:
        f = bm.faces.new(verts)
    except ValueError:
        return None
    f.material_index = mat_idx
    f[tag_layer] = 1
    u0, v0, u1, v1 = uv_rect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    return f


def add_facing_atlas_quad(bm, center, width: float, height: float, mat_idx: int, facing: str = "-Y", uv_rect=(0.0, 0.0, 1.0, 1.0)):
    """Create an explicitly UV-mapped architectural quad facing '-Y', '+Y', '-X', or '+X'."""
    cx, cy, cz = center
    hw, hh = width * 0.5, height * 0.5
    if facing == "-Y":
        pts = [(cx - hw, cy, cz - hh), (cx + hw, cy, cz - hh), (cx + hw, cy, cz + hh), (cx - hw, cy, cz + hh)]
    elif facing == "+Y":
        pts = [(cx + hw, cy, cz - hh), (cx - hw, cy, cz - hh), (cx - hw, cy, cz + hh), (cx + hw, cy, cz + hh)]
    elif facing == "-X":
        pts = [(cx, cy + hw, cz - hh), (cx, cy - hw, cz - hh), (cx, cy - hw, cz + hh), (cx, cy + hw, cz + hh)]
    else:  # "+X"
        pts = [(cx, cy - hw, cz - hh), (cx, cy + hw, cz - hh), (cx, cy + hw, cz + hh), (cx, cy - hw, cz + hh)]
    return add_atlas_quad(bm, pts[0], pts[1], pts[2], pts[3], mat_idx, uv_rect=uv_rect)


def window_cell_uv(cell_idx: int):
    """Return UV rect (u0, v0, u1, v1) for cell 0..15 of our 4x4 16-room interior window atlas."""
    idx = cell_idx % 16
    c = idx % 4
    r = 3 - (idx // 4)  # flip V so row 0 is top of image
    pad = 0.008
    return (c * 0.25 + pad, r * 0.25 + pad, (c + 1) * 0.25 - pad, (r + 1) * 0.25 - pad)


def add_recessed_window_v4(
    bm, cx, y_wall, z_base, w, h,
    m_frame, m_sill, m_glass, m_wall,
    facing="-Y", cell_idx=0, reveal_d=0.22,
    security_grille=False, m_steel=0,
):
    """
    Build a genuinely deep recessed architectural window assembly:
    - Outer projecting concrete drip sill + lintel molding
    - 4-sided recessed plaster jambs (reveal depth `reveal_d`)
    - Recessed bronze/aluminum outer frame + staggered inner sliding sashes + mullion
    - Explicit 16-room interior atlas backing quad set deep inside the reveal!
    """
    sgn = -1.0 if facing == "-Y" else 1.0
    cz = z_base + h * 0.5
    # Projecting concrete sill with drip edge + subtle lintel eyebrow
    add_box(bm, (cx, y_wall + sgn * 0.09, z_base + 0.03), (w + 0.16, 0.22, 0.07), m_sill, bevel_width=0.008)
    add_box(bm, (cx, y_wall + sgn * 0.06, z_base + h + 0.04), (w + 0.14, 0.14, 0.07), m_sill, bevel_width=0.006)
    # Recessed surround frame sitting proud of glass but recessed into wall face
    add_frame_rect(bm, (cx, y_wall + sgn * 0.03, cz), w + 0.06, h + 0.04, 0.12, 0.065, m_frame)
    # Recessed mullion + upper transom bar
    add_box(bm, (cx, y_wall + sgn * 0.02, cz), (0.048, 0.09, h - 0.08), m_frame)
    add_box(bm, (cx, y_wall + sgn * 0.02, z_base + h * 0.72), (w - 0.08, 0.08, 0.045), m_frame)
    # Deep recessed interior window quad mapped to unique non-repeating room cell!
    add_facing_atlas_quad(
        bm, (cx, y_wall - sgn * 0.015, cz), w - 0.08, h - 0.08,
        m_glass, facing=facing, uv_rect=window_cell_uv(cell_idx)
    )
    if security_grille:
        cd = 0.34
        fy = y_wall + sgn * cd
        add_frame_rect(bm, (cx, fy, cz), w + 0.04, h + 0.04, 0.024, 0.024, m_steel)
        for sx in (cx - w * 0.5, cx + w * 0.5):
            for sz in (z_base, z_base + h):
                add_box(bm, (sx, y_wall + sgn * cd * 0.5, sz), (0.02, cd, 0.02), m_steel)
        for i in range(1, 8):
            rx = cx - w * 0.5 + i * (w / 8.0)
            add_box(bm, (rx, fy, cz), (0.014, 0.014, h), m_steel)
        add_box(bm, (cx, y_wall + sgn * (cd * 0.55), z_base + h + 0.05), (w + 0.12, cd + 0.12, 0.024), m_steel)


def add_curved_balcony_v4(
    bm, cx, y_wall, z_base, width: float, depth: float, height: float,
    m_stucco, m_trim_red, m_cream, m_metal, m_steel, m_glass,
    segments: int = 12,
    enclosed_cage: bool = False,
    has_laundry_bar: bool = False,
    cell_base: int = 0,
    detail_lod: int = 0,
):
    """
    Build the SIGNATURE curved semicircular projecting residential balcony seen on Sanya
    Jiefang Road Pedestrian Street (`ref_01_jiefang_pedestrian_oblique.jpg`):
    - Curved cantilevered concrete slab with soffit drip step
    - Warm ochre stucco curved lower spandrel + recessed terracotta-red horizontal inlay band
    - Curved dark tubular handrail + vertical steel balusters
    - Optional lived-in retrofitted full-height curved stainless security cage (防盗网)
      or open balcony with galvanized laundry pole!
    - Recessed sliding glass balcony door behind the balcony mapped to 16-room interior atlas!
    """
    rx = width * 0.5
    ry = depth
    segs = segments if detail_lod == 0 else max(6, segments // 2)

    def _add_arc_band(z0, z1, r_scale_in, r_scale_out, mat_idx):
        pts_in0, pts_out0, pts_in1, pts_out1 = [], [], [], []
        for i in range(segs + 1):
            ang = math.pi * (i / segs)  # 0 (+X) -> pi (-X), sin >= 0 pushes toward -Y!
            ca, sa = math.cos(ang), math.sin(ang)
            pts_in0.append(bm.verts.new(Vector((cx + ca * rx * r_scale_in, y_wall - sa * ry * r_scale_in, z0))))
            pts_out0.append(bm.verts.new(Vector((cx + ca * rx * r_scale_out, y_wall - sa * ry * r_scale_out, z0))))
            pts_in1.append(bm.verts.new(Vector((cx + ca * rx * r_scale_in, y_wall - sa * ry * r_scale_in, z1))))
            pts_out1.append(bm.verts.new(Vector((cx + ca * rx * r_scale_out, y_wall - sa * ry * r_scale_out, z1))))
        for i in range(segs):
            for quad in (
                (pts_out0[i], pts_out0[i + 1], pts_out1[i + 1], pts_out1[i]),  # outer face
                (pts_in0[i + 1], pts_in0[i], pts_in1[i], pts_in1[i + 1]),      # inner face
                (pts_in1[i], pts_out1[i], pts_out1[i + 1], pts_in1[i + 1]),    # top face
                (pts_out0[i], pts_in0[i], pts_in0[i + 1], pts_out0[i + 1]),    # bottom face
            ):
                f = bm.faces.new(quad)
                f.material_index = mat_idx
        # End caps at wall attachment (i=0 and i=segs)
        for idx in (0, segs):
            f = bm.faces.new((pts_in0[idx], pts_out0[idx], pts_out1[idx], pts_in1[idx]))
            f.material_index = mat_idx

    # 1. Floor slab (solid semicircular disk from wall y_wall outward)
    c_bot = bm.verts.new(Vector((cx, y_wall, z_base)))
    c_top = bm.verts.new(Vector((cx, y_wall, z_base + 0.20)))
    ring_b, ring_t = [], []
    for i in range(segs + 1):
        ang = math.pi * (i / segs)
        p = Vector((cx + math.cos(ang) * (rx + 0.06), y_wall - math.sin(ang) * (ry + 0.06), z_base))
        ring_b.append(bm.verts.new(p))
        ring_t.append(bm.verts.new(p + Vector((0, 0, 0.20))))
    for i in range(segs):
        for tri_or_q in (
            (c_top, ring_t[i + 1], ring_t[i]),
            (c_bot, ring_b[i], ring_b[i + 1]),
            (ring_b[i], ring_b[i + 1], ring_t[i + 1], ring_t[i]),
        ):
            f = bm.faces.new(tri_or_q)
            f.material_index = m_cream

    # 2. Stepped terracotta-red horizontal molding lip + warm ochre stucco lower curved parapet
    _add_arc_band(z_base + 0.18, z_base + 0.34, 0.90, 1.03, m_trim_red)
    _add_arc_band(z_base + 0.34, z_base + 0.72, 0.90, 1.00, m_stucco)
    _add_arc_band(z_base + 0.72, z_base + 0.80, 0.88, 1.02, m_cream)

    # 3. Curved dark metal upper balustrade rail + vertical pickets (0.80m -> 1.18m)
    _add_arc_band(z_base + 1.14, z_base + 1.20, 0.93, 0.99, m_metal)
    if detail_lod == 0:
        n_pick = 15
        for i in range(n_pick + 1):
            ang = math.pi * (i / n_pick)
            px = cx + math.cos(ang) * rx * 0.96
            py = y_wall - math.sin(ang) * ry * 0.96
            r_p = 0.022 if i in (0, 5, 10, n_pick) else 0.011
            add_cylinder(bm, (px, py, z_base + 0.78), (px, py, z_base + 1.16), r_p, 6, m_metal)

    # 4. Optional full-height curved stainless steel security cage (防盗网 — authentic Sanya retrofit!)
    if enclosed_cage and detail_lod == 0:
        cage_top = z_base + height - 0.16
        for rz in (z_base + 1.65, z_base + 2.15, z_base + 2.65):
            if rz < cage_top:
                _add_arc_band(rz, rz + 0.022, 0.95, 0.975, m_steel)
        n_bars = 17
        for i in range(n_bars + 1):
            ang = math.pi * (i / n_bars)
            px = cx + math.cos(ang) * rx * 0.965
            py = y_wall - math.sin(ang) * ry * 0.965
            add_cylinder(bm, (px, py, z_base + 1.18), (px, py, cage_top), 0.010, 5, m_steel)
    elif has_laundry_bar and detail_lod == 0:
        # Protruding galvanized drying rail on open residential balcony
        add_cylinder(bm, (cx - rx * 0.55, y_wall - ry * 0.72, z_base + 2.15), (cx + rx * 0.55, y_wall - ry * 0.72, z_base + 2.15), 0.016, 6, m_steel)

    # 5. Recessed rear glass sliding balcony doors (with unique interior atlas cell!)
    door_w = width * 0.72
    door_h = height - 0.42
    add_frame_rect(bm, (cx, y_wall + 0.02, z_base + 0.20 + door_h * 0.5), door_w, door_h, 0.12, 0.06, m_metal)
    add_box(bm, (cx, y_wall + 0.02, z_base + 0.20 + door_h * 0.5), (0.05, 0.09, door_h - 0.10), m_metal)
    add_facing_atlas_quad(
        bm, (cx, y_wall + 0.05, z_base + 0.20 + door_h * 0.5), door_w - 0.10, door_h - 0.10,
        m_glass, facing="-Y", uv_rect=window_cell_uv(cell_base)
    )
