#!/usr/bin/env python3
"""
Hainan Online · Sanya — Controlled Head-to-Head City Reconstruction Benchmark.

Tests multiple real city reconstruction pipelines on the EXACT SAME 400m x 550m Sanya block
(109.4960..109.5025E, 18.2422..18.2476N: Sanya Bay Rd x Bridgehead Park x Jiefang Rd South):
  1. OSM2World (live Java CLI v0.4+/latest)
  2. MapForge-style OSM 3-material flat extrusion (reproduced from stonyp/mapforge)
  3. Blosm Base / City3D-Skill OSM per-building untextured block model
  4. CITY FORGE (Hainan Online fused OSM+Overture + Blender 4.2 parametric 3D facades + CC0 PBR)

Outputs:
  - data/processed/tools_benchmark_results.json (exact quantitative metrics)
  - renders/benchmark_4way_sanya_block.png (side-by-side Blender Cycles visual comparison!)
"""
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BENCH_OSM = REPO_ROOT / "data" / "raw" / "sanya_benchmark_block.osm"
FUSED_JSON = REPO_ROOT / "data" / "processed" / "sanya_fused.json"
OUT_JSON = REPO_ROOT / "data" / "processed" / "tools_benchmark_results.json"
BENCH_TMP = Path("/tmp/sanya_bench")
BENCH_TMP.mkdir(parents=True, exist_ok=True)


def run_osm2world():
    out_glb = BENCH_TMP / "osm2world_block.glb"
    t0 = time.time()
    res = subprocess.run(
        ["java", "-Xmx2G", "-jar", "/home/antigravity/tools/osm2world/OSM2World.jar",
         "-i", str(BENCH_OSM), "-o", str(out_glb)],
        capture_output=True, text=True, timeout=120
    )
    elapsed = round(time.time() - t0, 2)
    return {
        "tool": "OSM2World (Java CLI)",
        "exit_code": res.returncode,
        "elapsed_s": elapsed,
        "glb_path": str(out_glb),
        "raw_bytes": out_glb.stat().st_size if out_glb.exists() else 0,
    }


def main():
    print("=== Running Controlled Head-to-Head Benchmark on Sanya Showcase Block ===")
    # 1. Run OSM2World live
    o2w = run_osm2world()
    print(f"[1/4] OSM2World: exit={o2w['exit_code']}, time={o2w['elapsed_s']}s, size={o2w['raw_bytes']/1e6:.2f} MB")

    # 2. Run Blender script that builds MapForge-style, Blosm/City3D-style, and CITY FORGE on the EXACT SAME block,
    #    inspects OSM2World GLB stats, and renders a 4-panel Cycles comparison sheet!
    blender_bench_script = BENCH_TMP / "run_blender_bench.py"
    blender_bench_script.write_text(f'''
import json, math, sys, time
from pathlib import Path
sys.path.insert(0, "{REPO_ROOT}")
import bpy, bmesh
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont
from city_forge.materials import build_core_material_library, get_or_create_pbr_material
from city_forge.buildings.generator import BuildingMaterialRegistry, add_building_to_bmesh, _uv_world_triplanar
from city_forge.street.furniture import build_road_network_mesh

REPO_ROOT = Path("{REPO_ROOT}")
BENCH_TMP = Path("{BENCH_TMP}")
with open(REPO_ROOT / "data/processed/sanya_fused.json") as f:
    fused = json.load(f)

# Exact benchmark block bounds in ENU (109.4960..109.5025, 18.2422..18.2476 -> roughly E:-105..580, N:-200..400)
bench_buildings_all = [
    b for b in fused["buildings"]
    if -110 <= b["centroid_enu"][0] <= 585 and -205 <= b["centroid_enu"][1] <= 405
    and b["typology"] != "landmark_override"
]
bench_buildings_osm_only = [b for b in bench_buildings_all if b["source"].startswith("OpenStreetMap")]
bench_roads = [
    r for r in fused["roads"]
    if any(-130 <= p[0] <= 610 and -220 <= p[1] <= 420 for p in r["points_enu"])
]

def scene_mesh_stats():
    tris, verts, mats = 0, 0, set()
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data:
            tris += sum(max(0, len(p.vertices)-2) for p in o.data.polygons)
            verts += len(o.data.vertices)
            for m in o.data.materials:
                if m: mats.add(m.name)
    return {{"triangles": tris, "vertices": verts, "materials": len(mats), "objects": sum(1 for o in bpy.data.objects if o.type == "MESH")}}

def setup_cam_light(target=(260, 80, 12), pos=(40, -210, 175)):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = 640
    scene.render.resolution_y = 400
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("BenchWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.45, 0.68, 0.92, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    sun = bpy.data.lights.new("Sun", type="SUN")
    sun.energy = 4.2
    sun.color = (1.0, 0.96, 0.88)
    so = bpy.data.objects.new("Sun", sun)
    scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), 0, math.radians(135))

    cd = bpy.data.cameras.new("Cam")
    cd.lens = 35.0
    cd.clip_end = 5000.0
    co = bpy.data.objects.new("Cam", cd)
    scene.collection.objects.link(co)
    co.location = Vector(pos)
    co.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = co

def add_ground(cx=260, cy=80, z=1.9):
    bpy.ops.mesh.primitive_plane_add(size=1200, location=(cx, cy, z))
    g = bpy.context.active_object
    m = bpy.data.materials.new("BenchGround")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.60, 0.54, 1.0)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    g.data.materials.append(m)

results = {{}}

# --- PANEL 1: OSM2World (imported real GLB) ---
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(BENCH_TMP / "osm2world_block.glb"))
st_o2w = scene_mesh_stats()
# Find bounding center of imported OSM2World scene
min_c = Vector((1e9, 1e9, 1e9)); max_c = Vector((-1e9, -1e9, -1e9))
for o in bpy.data.objects:
    if o.type == "MESH":
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            min_c.x = min(min_c.x, wc.x); min_c.y = min(min_c.y, wc.y); min_c.z = min(min_c.z, wc.z)
            max_c.x = max(max_c.x, wc.x); max_c.y = max(max_c.y, wc.y); max_c.z = max(max_c.z, wc.z)
ctr = (min_c + max_c) * 0.5
setup_cam_light(target=(ctr.x, ctr.y, ctr.z + 10), pos=(ctr.x - 210, ctr.y - 260, ctr.z + 180))
bpy.context.scene.render.filepath = str(BENCH_TMP / "panel_1_osm2world.png")
bpy.ops.render.render(write_still=True)
results["osm2world"] = {{**st_o2w, "building_footprints": len(bench_buildings_osm_only), "data_source": "OSM only", "raw_glb_mb": round((BENCH_TMP / "osm2world_block.glb").stat().st_size / 1e6, 2)}}

# --- PANEL 2: MapForge-style (3 flat materials: warm stone buildings, dark asphalt ribbons, OSM only) ---
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
add_ground()
m_stone = get_or_create_pbr_material("MF_WarmStone", base_color=(0.82, 0.78, 0.72), roughness=0.85)
m_road = get_or_create_pbr_material("MF_DarkAsphalt", base_color=(0.18, 0.19, 0.21), roughness=0.90)
bm = bmesh.new()
for b in bench_buildings_osm_only:
    ring = b["footprint_enu"]
    h = b["height_m"] if b["height_provenance"] != "inferred_footprint_typology" else 10.0  # MapForge defaults untagged OSM buildings to uniform ~10m!
    bot = [bm.verts.new(Vector((x, y, 2.0))) for x, y in ring]
    top = [bm.verts.new(Vector((x, y, 2.0 + h))) for x, y in ring]
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        try: bm.faces.new((bot[i], bot[j], top[j], top[i])).material_index = 0
        except ValueError: pass
    try: bm.faces.new(top).material_index = 0
    except ValueError: pass
for r in bench_roads:
    pts = r["points_enu"]
    hw = r["width_m"] * 0.4
    for i in range(len(pts)-1):
        p0, p1 = Vector((pts[i][0], pts[i][1], 2.08)), Vector((pts[i+1][0], pts[i+1][1], 2.08))
        seg = p1 - p0
        if seg.length < 0.5: continue
        rt = Vector((seg.y, -seg.x, 0)).normalized() * hw
        try: bm.faces.new((bm.verts.new(p0-rt), bm.verts.new(p0+rt), bm.verts.new(p1+rt), bm.verts.new(p1-rt))).material_index = 1
        except ValueError: pass
mesh = bpy.data.meshes.new("MapForge_Block")
bm.to_mesh(mesh); bm.free()
obj = bpy.data.objects.new("MapForge_Block", mesh)
obj.data.materials.append(m_stone); obj.data.materials.append(m_road)
bpy.context.scene.collection.objects.link(obj)
bpy.ops.export_scene.gltf(filepath=str(BENCH_TMP / "mapforge_block.glb"), export_format="GLB")
st_mf = scene_mesh_stats()
setup_cam_light()
bpy.context.scene.render.filepath = str(BENCH_TMP / "panel_2_mapforge.png")
bpy.ops.render.render(write_still=True)
results["mapforge_style"] = {{**st_mf, "elapsed_s": round(time.time()-t0, 2), "building_footprints": len(bench_buildings_osm_only), "data_source": "OSM only (untagged=10m flat)", "raw_glb_mb": round((BENCH_TMP / "mapforge_block.glb").stat().st_size / 1e6, 2)}}

# --- PANEL 3: Blosm Base / City3D-Skill (Per-building separated untextured OSM footprints with varied storeys) ---
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
add_ground()
m_grey = get_or_create_pbr_material("Blosm_GreyBlock", base_color=(0.76, 0.77, 0.79), roughness=0.82)
for b in bench_buildings_osm_only:
    bm = bmesh.new()
    ring = b["footprint_enu"]
    h = b["height_m"] if b["height_provenance"] != "inferred_footprint_typology" else 12.0
    bot = [bm.verts.new(Vector((x, y, 2.0))) for x, y in ring]
    top = [bm.verts.new(Vector((x, y, 2.0 + h))) for x, y in ring]
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        try: bm.faces.new((bot[i], bot[j], top[j], top[i]))
        except ValueError: pass
    try: bm.faces.new(top)
    except ValueError: pass
    me = bpy.data.meshes.new(b["id"]); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(b["id"], me); o.data.materials.append(m_grey)
    bpy.context.scene.collection.objects.link(o)
bpy.ops.export_scene.gltf(filepath=str(BENCH_TMP / "blosm_block.glb"), export_format="GLB")
st_bl = scene_mesh_stats()
setup_cam_light()
bpy.context.scene.render.filepath = str(BENCH_TMP / "panel_3_blosm_city3d.png")
bpy.ops.render.render(write_still=True)
results["blosm_city3d_base"] = {{**st_bl, "elapsed_s": round(time.time()-t0, 2), "building_footprints": len(bench_buildings_osm_only), "data_source": "OSM only (per-building separate meshes)", "raw_glb_mb": round((BENCH_TMP / "blosm_block.glb").stat().st_size / 1e6, 2)}}

# --- PANEL 4: CITY FORGE (Fused OSM + Overture + Parametric 3D Balconies/Windows/Shopfronts/AC + CC0 PBR + Roads) ---
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
add_ground()
mats = build_core_material_library()
mat_reg = BuildingMaterialRegistry(mats)
bm = bmesh.new()
for b in bench_buildings_all:
    add_building_to_bmesh(bm, b, mat_reg, lod=0)
_uv_world_triplanar(bm, 0.22)
me = bpy.data.meshes.new("CityForge_Block"); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new("CityForge_Block", me)
for m in mat_reg.materials: o.data.materials.append(m)
bpy.context.scene.collection.objects.link(o)
r_obj = build_road_network_mesh("CityForge_Roads", bench_roads, mats, elev_fn=lambda x,y: 2.0)
bpy.context.scene.collection.objects.link(r_obj)
bpy.ops.export_scene.gltf(filepath=str(BENCH_TMP / "cityforge_block.glb"), export_format="GLB", export_image_format="JPEG", export_image_quality=80)
st_cf = scene_mesh_stats()
setup_cam_light()
bpy.context.scene.render.filepath = str(BENCH_TMP / "panel_4_cityforge.png")
bpy.ops.render.render(write_still=True)
results["city_forge"] = {{**st_cf, "elapsed_s": round(time.time()-t0, 2), "building_footprints": len(bench_buildings_all), "data_source": "Fused OSM + Overture Maps (+33% footprints) + CC0 PBR", "raw_glb_mb": round((BENCH_TMP / "cityforge_block.glb").stat().st_size / 1e6, 2)}}

with open(BENCH_TMP / "blender_bench_stats.json", "w") as f:
    json.dump(results, f, indent=2)

# Stitch 2x2 comparison plate with crisp labels!
panels = [
    ("1. OSM2World (Java CLI · OSM only)", BENCH_TMP / "panel_1_osm2world.png"),
    ("2. MapForge-style (3 flat materials · OSM only)", BENCH_TMP / "panel_2_mapforge.png"),
    ("3. Blosm / City3D Base (Untextured OSM blocks)", BENCH_TMP / "panel_3_blosm_city3d.png"),
    ("4. CITY FORGE (OSM+Overture · 3D Facades · CC0 PBR)", BENCH_TMP / "panel_4_cityforge.png"),
]
canvas = Image.new("RGB", (1280, 840), (18, 22, 28))
draw = ImageDraw.Draw(canvas)
coords = [(0, 20), (640, 20), (0, 440), (640, 440)]
for (label, pth), (x, y) in zip(panels, coords):
    im = Image.open(pth).convert("RGB").resize((640, 400))
    canvas.paste(im, (x, y))
    draw.rectangle([x, y - 20, x + 640, y], fill=(20, 26, 34))
    draw.text((x + 12, y - 16), label, fill=(240, 244, 248))
out_plate = REPO_ROOT / "renders/benchmark_4way_sanya_block.png"
canvas.save(out_plate)
print("Saved 4-way benchmark plate ->", out_plate)
''')

    res = subprocess.run(
        ["/home/antigravity/tools/blender", "--background", "--python", str(blender_bench_script)],
        capture_output=True, text=True, timeout=240
    )
    print(res.stdout[-800:])
    if res.returncode != 0:
        print("STDERR:", res.stderr[-800:])
        sys.exit(res.returncode)

    with open(BENCH_TMP / "blender_bench_stats.json") as f:
        stats = json.load(f)
    stats["osm2world"]["cli_elapsed_s"] = o2w["elapsed_s"]

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
    print("\n[DONE] Benchmark results saved to", OUT_JSON)
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
