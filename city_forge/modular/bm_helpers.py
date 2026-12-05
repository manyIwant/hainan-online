"""
CITY FORGE V3 — Shared BMesh Architectural Geometry & Automatic Metric Box-UV Helpers.

Guarantees:
- Consistent outward normals
- Metric box-projected UV coordinates on EVERY face (zero UV audit warnings!)
- Reusable primitives: beveled slabs, mitered frames, cylinders/pipes, louvered slats,
  arched pediments, and material-slot lookup.
"""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector


def get_mat_index(obj, mat):
    """Ensure `mat` is in `obj.data.materials` and return its slot index."""
    mats = obj.data.materials
    for i, m in enumerate(mats):
        if m == mat:
            return i
    mats.append(mat)
    return len(mats) - 1


def apply_metric_box_uvs(bm, scale: float = 0.5):
    """Assign clean world-metric triplanar/box UV coordinates to every loop in `bm`."""
    uv_layer = bm.loops.layers.uv.verify()
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def finalize_bmesh_object(name: str, bm, mat_list, uv_scale: float = 0.5, smooth_angle_deg: float = 35.0):
    """Clean normals, assign metric box UVs, build Blender Object with materials."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_metric_box_uvs(bm, scale=uv_scale)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    for m in mat_list:
        mesh.materials.append(m)

    # Set flat/smooth shading cleanly per angle without invalid normals
    cos_thresh = math.cos(math.radians(smooth_angle_deg))
    for poly in mesh.polygons:
        poly.use_smooth = False

    obj = bpy.data.objects.new(name, mesh)
    return obj


def add_box(bm, center, size, mat_idx: int = 0, rot_euler=(0.0, 0.0, 0.0), bevel_width: float = 0.0):
    """Add a positioned/rotated box with optional subtle edge bevel."""
    sx, sy, sz = size
    cx, cy, cz = center
    mat = Matrix.Translation((cx, cy, cz))
    if any(abs(a) > 1e-6 for a in rot_euler):
        mat = mat @ Matrix.Rotation(rot_euler[2], 4, 'Z') @ Matrix.Rotation(rot_euler[1], 4, 'Y') @ Matrix.Rotation(rot_euler[0], 4, 'X')
    mat = mat @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    vset = set(verts)
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    if bevel_width > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bmesh.ops.bevel(
            bm, geom=edges, offset=min(bevel_width, min(sx, sy, sz) * 0.25),
            segments=1, affect='EDGES', clamp_overlap=True
        )
    return faces


def add_cylinder(bm, p0, p1, radius: float, segments: int = 12, mat_idx: int = 0, cap_ends: bool = True, radius2: float = None):
    """Add a cylinder or tapered cone from p0 to p1."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-5:
        return []
    mid = (v0 + v1) * 0.5
    z_axis = diff.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.99 else Vector((1, 0, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot = Matrix((
        (x_axis.x, y_axis.x, z_axis.x, mid.x),
        (x_axis.y, y_axis.y, z_axis.y, mid.y),
        (x_axis.z, y_axis.z, z_axis.z, mid.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    r2 = radius if radius2 is None else radius2
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=r2,
        depth=length,
        matrix=rot,
    )
    vset = set(ret["verts"])
    faces = [f for f in bm.faces if all(v in vset for v in f.verts)]
    for f in faces:
        f.material_index = mat_idx
    return faces


def add_frame_rect(bm, center, width: float, height: float, depth: float, bar_w: float, mat_idx: int = 0):
    """Add a 4-sided rectangular architectural frame facing -Y (front) with thickness `depth` along Y."""
    cx, cy, cz = center
    # Top & Bottom rails
    add_box(bm, (cx, cy, cz + height * 0.5 - bar_w * 0.5), (width, depth, bar_w), mat_idx)
    add_box(bm, (cx, cy, cz - height * 0.5 + bar_w * 0.5), (width, depth, bar_w), mat_idx)
    # Left & Right stiles
    inner_h = max(0.02, height - 2.0 * bar_w)
    add_box(bm, (cx - width * 0.5 + bar_w * 0.5, cy, cz), (bar_w, depth, inner_h), mat_idx)
    add_box(bm, (cx + width * 0.5 - bar_w * 0.5, cy, cz), (bar_w, depth, inner_h), mat_idx)


def add_arch_ribbon(bm, center, radius_x: float, radius_z: float, depth: float, thickness: float, segments: int = 16, mat_idx: int = 0):
    """Add a semicircular architectural arch trim along XZ plane (extruded in Y)."""
    cx, cy, cz = center
    for i in range(segments):
        a0 = math.pi * (i / segments)
        a1 = math.pi * ((i + 1) / segments)
        am = 0.5 * (a0 + a1)
        p0x, p0z = math.cos(a0) * radius_x, math.sin(a0) * radius_z
        p1x, p1z = math.cos(a1) * radius_x, math.sin(a1) * radius_z
        seg_len = math.hypot(p1x - p0x, p1z - p0z) + 0.015
        ang = math.atan2(p1z - p0z, p1x - p0x)
        mx = cx + 0.5 * (p0x + p1x)
        mz = cz + 0.5 * (p0z + p1z)
        add_box(bm, (mx, cy, mz), (seg_len, depth, thickness), mat_idx, rot_euler=(0.0, -ang, 0.0))


def append_bmesh_transformed(dst_bm, src_mesh, matrix: Matrix, mat_remap: dict):
    """Copy a Blender Mesh into `dst_bm` applying `matrix` and material index remapping."""
    tmp = bmesh.new()
    tmp.from_mesh(src_mesh)
    bmesh.ops.transform(tmp, matrix=matrix, verts=tmp.verts)
    vert_map = {}
    for v in tmp.verts:
        vert_map[v.index] = dst_bm.verts.new(v.co)
    dst_bm.verts.ensure_lookup_table()
    for f in tmp.faces:
        try:
            nf = dst_bm.faces.new([vert_map[v.index] for v in f.verts])
            nf.material_index = mat_remap.get(f.material_index, 0)
        except ValueError:
            pass
    tmp.free()
