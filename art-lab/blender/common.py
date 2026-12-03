"""
Shared Blender 5.2.3 LTS setup, camera parity, calibration props, and GLB export helpers
for HAINAN ONLINE Art Direction Lab.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
ART_LAB_ROOT = REPO_ROOT / "art-lab"
CAMERAS_DIR = ART_LAB_ROOT / "cameras"


def three_to_blender(vec3):
    """Convert Three.js (X=East, Y=Up, Z=South) to Blender (X=East, Y=North, Z=Up)."""
    x, y, z = vec3
    return Vector((float(x), float(-z), float(y)))


def parse_cli_args(default_variant="v1"):
    """Parse CLI arguments passed after `--` to `blender -b -P script.py -- ...`."""
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", default=default_variant)
    parser.add_argument("--cam", default="all")
    parser.add_argument("--light", default="noon")
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--out-dir", default="")
    return parser.parse_args(argv)


def clear_scene():
    """Reset the current Blender scene cleanly."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render_engine(width=1600, height=900, samples=128):
    """Configure Blender 5.2.3 LTS Cycles + Metal GPU + AgX color management."""
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoiser"):
        scene.cycles.denoiser = "OPENIMAGEDENOISE"

    # Enable Metal GPU compute device
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    metal_devices = []
    for dev in prefs.devices:
        if dev.type == "METAL":
            dev.use = True
            metal_devices.append(dev.name)
        else:
            dev.use = False

    if not metal_devices:
        raise RuntimeError("No Cycles METAL GPU device found! Refusing CPU fallback.")

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    print(f"[common.py] Cycles METAL active: {metal_devices} | {width}x{height} @ {samples} samples | AgX/None")
    return scene


def load_camera_config(exp: str) -> dict:
    cfg_path = CAMERAS_DIR / f"{exp}.json"
    if not cfg_path.exists():
        raise FileNotFoundError(f"Camera config not found: {cfg_path}")
    return json.loads(cfg_path.read_text(encoding="utf-8"))


def create_camera_from_spec(name: str, spec: dict, collection=None) -> bpy.types.Object:
    """Create a Blender camera matching Three.js PerspectiveCamera(fov_y_deg, 1600/900)."""
    cam_data = bpy.data.cameras.new(name=f"Cam_{name}")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    fov_y_deg = float(spec.get("fov_y_deg", 45.0))
    cam_data.lens = (cam_data.sensor_height * 0.5) / math.tan(math.radians(fov_y_deg * 0.5))
    cam_data.clip_start = float(spec.get("near", 0.1))
    cam_data.clip_end = float(spec.get("far", 3000.0))

    cam_obj = bpy.data.objects.new(name=f"Cam_{name}", object_data=cam_data)
    pos_bl = three_to_blender(spec["position"])
    target_bl = three_to_blender(spec["target"])
    cam_obj.location = pos_bl
    direction = target_bl - pos_bl
    cam_obj.rotation_mode = "QUATERNION"
    cam_obj.rotation_quaternion = direction.to_track_quat("-Z", "Y")

    target_col = collection or bpy.context.scene.collection
    target_col.objects.link(cam_obj)
    return cam_obj


def setup_cameras(exp: str) -> dict:
    cfg = load_camera_config(exp)
    cams = {}
    for cam_id, spec in cfg.get("cameras", {}).items():
        cams[cam_id] = create_camera_from_spec(cam_id, spec)
    return cams


def make_principled_material(name: str, linear_rgb, roughness: float, metallic: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (linear_rgb[0], linear_rgb[1], linear_rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    return mat


def create_uv_sphere(name: str, center_three, radius: float, mat, segments=64, rings=48):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments,
        ring_count=rings,
        radius=radius,
        location=three_to_blender(center_three),
    )
    obj = bpy.context.active_object
    obj.name = name
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.materials.append(mat)
    return obj


def create_calibration_spheres(radius=0.35, spacing=1.05, center_y=None):
    """Create the 4 standard calibration spheres matching calibration.ts."""
    cy = radius if center_y is None else center_y
    specs = [
        ("Sphere_Gray18", (0.18, 0.18, 0.18), 0.85, 0.0, -1.5 * spacing),
        ("Sphere_White85", (0.85, 0.85, 0.85), 0.85, 0.0, -0.5 * spacing),
        ("Sphere_Black04", (0.04, 0.04, 0.04), 0.85, 0.0, 0.5 * spacing),
        ("Sphere_Chrome", (0.95, 0.95, 0.95), 0.02, 1.0, 1.5 * spacing),
    ]
    objs = []
    for name, rgb, rough, metal, x in specs:
        mat = make_principled_material(f"Mat_{name}", rgb, rough, metal)
        objs.append(create_uv_sphere(name, (x, cy, 0.0), radius, mat))
    return objs


def create_box(name: str, center_three, size_three, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=three_to_blender(center_three))
    obj = bpy.context.active_object
    obj.name = name
    # size_three = (sx, sy, sz) -> Blender scale = (sx, sz, sy)
    obj.scale = (size_three[0], size_three[2], size_three[1])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj


def create_cylinder(name: str, center_three, radius_top: float, radius_bot: float, height: float, mat, vertices=20):
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices,
        radius1=radius_bot,
        radius2=radius_top,
        depth=height,
        location=three_to_blender(center_three),
    )
    obj = bpy.context.active_object
    obj.name = name
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.materials.append(mat)
    return obj


def create_human_proxy(origin_three=(2.5, 0.0, 0.0)):
    """1.75m exact height human figure proxy matching calibration.ts."""
    ox, oy, oz = origin_three
    body_mat = make_principled_material("Mat_HumanBody", (0.32, 0.34, 0.38), 0.75, 0.0)
    head_mat = make_principled_material("Mat_HumanHead", (0.55, 0.48, 0.42), 0.65, 0.0)

    objs = []
    for i, sx in enumerate([-0.1, 0.1]):
        objs.append(create_cylinder(f"Human_Leg_{i}", (ox + sx, oy + 0.43, oz), 0.068, 0.055, 0.86, body_mat))
    objs.append(create_box("Human_Torso", (ox, oy + 1.15, oz), (0.4, 0.58, 0.22), body_mat))
    for i, sx in enumerate([-0.26, 0.26]):
        objs.append(create_cylinder(f"Human_Arm_{i}", (ox + sx, oy + 1.11, oz), 0.048, 0.04, 0.58, body_mat, vertices=16))
    objs.append(create_cylinder("Human_Neck", (ox, oy + 1.475, oz), 0.05, 0.055, 0.07, head_mat, vertices=16))
    objs.append(create_uv_sphere("Human_Head", (ox, oy + 1.63, oz), 0.12, head_mat, segments=24, rings=18))
    return objs


def export_glb(filepath: str, optimize: bool = True) -> dict:
    """Export scene/selection to GLB and optionally run gltf-transform meshopt optimization."""
    out_path = Path(filepath).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
    )
    info = {"filepath": str(out_path), "raw_bytes": out_path.stat().st_size, "optimized": False}

    if optimize:
        gltf_cli = shutil.which("gltf-transform")
        if gltf_cli:
            tmp_opt = out_path.with_suffix(".opt.glb")
            subprocess.run(
                [gltf_cli, "optimize", str(out_path), str(tmp_opt), "--compress", "meshopt", "--texture-compress", "false"],
                check=True,
            )
            tmp_opt.replace(out_path)
            info["opt_bytes"] = out_path.stat().st_size
            info["optimized"] = True
        else:
            print("[common.py] WARN: `gltf-transform` CLI not installed; exported raw GLB without meshopt compression.")
    return info
