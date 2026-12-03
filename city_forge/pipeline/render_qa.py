#!/usr/bin/env python3
"""
CITY FORGE — Automated Blender Cycles Visual QA Renderer.

Renders high-clarity, denoised Cycles plates using our real CC0 Poly Haven tropical HDRIs
so EVERY hero asset & urban perspective is visually inspected (never trusting exit code 0 alone!).

Run via:
  /home/antigravity/tools/blender --background --python city_forge/pipeline/render_qa.py
"""
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import bpy
from mathutils import Vector
from city_forge.config import BLEND_DIR, RENDERS_DIR, TEX_DIR


def configure_cycles(res_x=1024, res_y=576, samples=18):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0


def setup_tropical_world(hdri_name="tropical_sunny", sun_elev_deg=42.0, sun_az_deg=140.0, sun_energy=4.5, sun_rgb=(1.0, 0.96, 0.88)):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("SanyaQAWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.9 if hdri_name == "tropical_sunny" else 0.75
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    hdri_path = TEX_DIR / "hdri" / f"{hdri_name}.hdr"
    if hdri_path.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri_path), check_existing=True)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.35, 0.62, 0.92, 1.0)

    sun_data = bpy.data.lights.new("TropicalSun", type="SUN")
    sun_data.energy = sun_energy
    sun_data.color = sun_rgb
    sun_data.angle = math.radians(1.2)
    sun_obj = bpy.data.objects.new("TropicalSun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (
        math.radians(90.0 - sun_elev_deg),
        0.0,
        math.radians(sun_az_deg),
    )
    return sun_obj


def set_camera(pos, target, lens=35.0, clip_end=10000.0):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = lens
    cam_data.clip_start = 0.2
    cam_data.clip_end = clip_end
    cam_obj = bpy.data.objects.new("QACam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(pos)
    direction = Vector(target) - Vector(pos)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    return cam_obj


def add_studio_ground(z=0.0, size=140.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(18, 0, z))
    g = bpy.context.active_object
    mat = bpy.data.materials.new("QA_SandStudio")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.70, 0.58, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    g.data.materials.append(mat)


def render_flora_qa():
    print("[QA Render 1/5] 3D Tropical Flora Studio Plate (v2 Lush 3D Fronds & Leaf-Sprigs)...")
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "sanya_flora_library.blend"))
    for cname in ("Flora_LOD1", "Flora_LOD2"):
        if cname in bpy.data.collections:
            bpy.data.collections[cname].hide_render = True
    add_studio_ground(0.0, 160.0)
    configure_cycles(1024, 576, samples=18)
    setup_tropical_world("tropical_sunny", sun_elev_deg=38, sun_az_deg=135, sun_energy=4.2)
    set_camera((18.5, -39.0, 8.8), (18.5, 0.0, 5.2), lens=28.0)
    bpy.context.scene.render.filepath = str(RENDERS_DIR / "qa_01_flora_showcase.png")
    bpy.ops.render.render(write_still=True)


def render_street_kit_qa():
    print("[QA Render 2/5] Modular Sanya Street Kit Studio Plate...")
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "sanya_street_kit.blend"))
    add_studio_ground(0.0, 160.0)
    configure_cycles(1024, 576, samples=18)
    setup_tropical_world("tropical_sunny", sun_elev_deg=35, sun_az_deg=145, sun_energy=4.0)
    set_camera((19.0, -35.0, 6.8), (19.0, 0.0, 3.0), lens=26.0)
    bpy.context.scene.render.filepath = str(RENDERS_DIR / "qa_02_street_kit.png")
    bpy.ops.render.render(write_still=True)


def render_landmarks_qa():
    print("[QA Render 3/5] Phoenix Island Golden Sunset Hero Plate...")
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "sanya_showcase_master.blend"))
    configure_cycles(1024, 576, samples=16)
    setup_tropical_world("phoenix_sunset", sun_elev_deg=14, sun_az_deg=255, sun_energy=5.5, sun_rgb=(1.0, 0.68, 0.42))
    set_camera((-95.0, 340.0, 48.0), (-720.0, -210.0, 46.0), lens=34.0)
    bpy.context.scene.render.filepath = str(RENDERS_DIR / "qa_03_phoenix_island_sunset.png")
    bpy.ops.render.render(write_still=True)

    print("[QA Render 4/5] Jiefang Road Qilou & Old Town Close-Up Plate...")
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / "sanya_showcase_master.blend"))
    configure_cycles(1024, 576, samples=16)
    setup_tropical_world("tropical_sunny", sun_elev_deg=44, sun_az_deg=125, sun_energy=4.8)
    set_camera((402.0, -70.0, 8.2), (442.0, -42.0, 8.5), lens=32.0)
    bpy.context.scene.render.filepath = str(RENDERS_DIR / "qa_04_jiefang_qilou_closeup.png")
    bpy.ops.render.render(write_still=True)

    print("[QA Render 5/5] Aerial City Overview (Phoenix Island + Sanya Bay + Jiefang Rd + Luhuitou Mountain)...")
    set_camera((-240.0, 920.0, 340.0), (-150.0, -140.0, 18.0), lens=28.0)
    bpy.context.scene.render.filepath = str(RENDERS_DIR / "qa_05_city_aerial_overview.png")
    bpy.ops.render.render(write_still=True)


def main():
    render_flora_qa()
    render_street_kit_qa()
    render_landmarks_qa()
    print("\n[DONE] All 5 Cycles QA renders saved under renders/")


if __name__ == "__main__":
    main()
