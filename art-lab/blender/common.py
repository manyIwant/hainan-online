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
    parser.add_argument("--out-file", default="")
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


REALTIME_ROOT = ART_LAB_ROOT / "realtime"
GLTF_TRANSFORM_BIN = REALTIME_ROOT / "node_modules" / ".bin" / "gltf-transform"


def _gltf_transform_cmd() -> list:
    """Resolve the art-lab-local @gltf-transform/cli (installed in art-lab/realtime devDependencies)."""
    if GLTF_TRANSFORM_BIN.exists():
        return [str(GLTF_TRANSFORM_BIN)]
    npx = shutil.which("npx")
    if npx:
        return [npx, "--prefix", str(REALTIME_ROOT), "gltf-transform"]
    raise RuntimeError(
        f"gltf-transform CLI not found at {GLTF_TRANSFORM_BIN} and npx unavailable; "
        "run `npm install` in art-lab/realtime."
    )


def glb_extensions_used(glb_path) -> list:
    """Parse the GLB JSON chunk and return asset-level extensionsUsed."""
    import struct

    data = Path(glb_path).read_bytes()
    magic, _version, _length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError(f"{glb_path} is not a binary glTF")
    chunk_len, chunk_type = struct.unpack_from("<I4s", data, 12)
    if chunk_type != b"JSON":
        raise ValueError(f"{glb_path}: first chunk is not JSON")
    doc = json.loads(data[20 : 20 + chunk_len].decode("utf-8"))
    return sorted(doc.get("extensionsUsed", []))


def export_glb(filepath: str, optimize: bool = True, keep_raw: bool = False, extra_args=None) -> dict:
    """Export scene to GLB, then run gltf-transform `optimize --compress meshopt --texture-compress false`.

    The Blender exporter writes `<name>.raw.glb`; gltf-transform writes the final `<name>.glb`
    (EXT_meshopt_compression + KHR_mesh_quantization). Raises if meshopt was requested but the
    output does not declare EXT_meshopt_compression.
    """
    out_path = Path(filepath).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path = out_path.with_name(out_path.stem + ".raw.glb")
    bpy.ops.export_scene.gltf(
        filepath=str(raw_path),
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
    )
    info = {
        "filepath": str(out_path),
        "raw_bytes": raw_path.stat().st_size,
        "raw_extensions": glb_extensions_used(raw_path),
        "optimized": False,
    }

    if not optimize:
        raw_path.replace(out_path)
        info["final_bytes"] = info["raw_bytes"]
        return info

    cmd = _gltf_transform_cmd() + [
        "optimize",
        str(raw_path),
        str(out_path),
        "--compress",
        "meshopt",
        "--texture-compress",
        "false",
    ] + list(extra_args or [])
    print("[common.py] gltf-transform:", " ".join(cmd))
    env = dict(os.environ)
    # Blender's bundled env may lack Homebrew node on PATH.
    env["PATH"] = env.get("PATH", "") + ":/opt/homebrew/bin:/usr/local/bin"
    proc = subprocess.run(cmd, check=False, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"gltf-transform failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    exts = glb_extensions_used(out_path)
    if "EXT_meshopt_compression" not in exts:
        raise RuntimeError(f"meshopt requested but output extensionsUsed={exts}")
    info.update(
        {
            "optimized": True,
            "command": cmd,
            "final_bytes": out_path.stat().st_size,
            "final_extensions": exts,
            "ratio": round(out_path.stat().st_size / max(1, info["raw_bytes"]), 4),
        }
    )
    if not keep_raw:
        raw_path.unlink(missing_ok=True)
    else:
        info["raw_filepath"] = str(raw_path)
    return info


def load_lighting_standard() -> dict:
    """Load the shared Sanya standard lighting specification from art-lab/cameras/lighting_standard.json."""
    cfg_path = CAMERAS_DIR / "lighting_standard.json"
    if not cfg_path.exists():
        raise FileNotFoundError(f"Lighting standard config not found: {cfg_path}")
    return json.loads(cfg_path.read_text(encoding="utf-8"))


def sun_dir_from_angles_blender(elevation_deg: float, azimuth_deg: float) -> Vector:
    """Convert solar elevation & azimuth (clockwise from North) to Blender world unit vector (East=+X, North=+Y, Up=+Z).

    Matches Three.js sunDirectionFromAngles(elev, az) via three_to_blender(x, y, z) = (x, -z, y):
      Three.js: (cos(e)*sin(az), sin(e), -cos(e)*cos(az))
      Blender:  (cos(e)*sin(az), cos(e)*cos(az), sin(e))
    """
    elev = math.radians(float(elevation_deg))
    az = math.radians(float(azimuth_deg))
    cos_e = math.cos(elev)
    return Vector((cos_e * math.sin(az), cos_e * math.cos(az), math.sin(elev))).normalized()


def setup_standard_light(cond: str) -> dict:
    """Apply one of the 4 Sanya standard lighting conditions (noon, dusk, overcast, post_rain) in Blender 5.2.3 LTS.

    Reads art-lab/cameras/lighting_standard.json, sets up ShaderNodeTexSky (MULTIPLE_SCATTERING in Blender 5.2.3)
    or CIE Overcast world shader, plus a physical Sun lamp (0.53 deg angular diameter) when has_direct_sun is True.
    """
    cfg = load_lighting_standard()
    conditions = cfg.get("conditions", {})
    key = cond[:-4] if cond.endswith("_std") else cond
    if key not in conditions:
        raise KeyError(f"Unknown standard lighting condition '{cond}'. Available: {list(conditions.keys())}")

    cond_cfg = conditions[key]
    bl_cfg = cond_cfg["blender"]

    # Remove any prior StandardSun objects to allow clean re-application
    for obj in list(bpy.data.objects):
        if obj.name.startswith("StandardSun"):
            bpy.data.objects.remove(obj, do_unlink=True)

    world = bpy.data.worlds.new(f"StandardWorld_{key}")
    bpy.context.scene.world = world
    if hasattr(world, "use_nodes") and not world.use_nodes:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = float(bl_cfg.get("sky_strength", 0.14))

    sky_type = str(bl_cfg.get("sky_type", "MULTIPLE_SCATTERING"))
    sun_dir_bl = sun_dir_from_angles_blender(cond_cfg["sun_elevation_deg"], cond_cfg["sun_azimuth_deg"])

    if sky_type == "CIE_OVERCAST":
        # CIE Standard Overcast Sky: L(alpha) = Lz * (1 + 2 * sin(alpha)) / 3
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        neg = nt.nodes.new("ShaderNodeVectorMath")
        neg.operation = "SCALE"
        neg.inputs["Scale"].default_value = -1.0
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Incoming"], neg.inputs[0])
        nt.links.new(neg.outputs["Vector"], sep.inputs["Vector"])

        clamp_up = nt.nodes.new("ShaderNodeClamp")
        nt.links.new(sep.outputs["Z"], clamp_up.inputs["Value"])

        mul_2 = nt.nodes.new("ShaderNodeMath")
        mul_2.operation = "MULTIPLY"
        mul_2.inputs[1].default_value = 2.0
        nt.links.new(clamp_up.outputs["Result"], mul_2.inputs[0])

        add_1 = nt.nodes.new("ShaderNodeMath")
        add_1.operation = "ADD"
        add_1.inputs[1].default_value = 1.0
        nt.links.new(mul_2.outputs["Value"], add_1.inputs[0])

        div_3 = nt.nodes.new("ShaderNodeMath")
        div_3.operation = "DIVIDE"
        div_3.inputs[1].default_value = 3.0
        nt.links.new(add_1.outputs["Value"], div_3.inputs[0])

        zenith_rgb = tuple(bl_cfg.get("cie_zenith_linear", (0.78, 0.82, 0.86)))
        ground_rgb = tuple(bl_cfg.get("cie_ground_linear", (0.15, 0.16, 0.17)))

        # Scale zenith color by CIE factor
        scale_sky = nt.nodes.new("ShaderNodeVectorMath")
        scale_sky.operation = "SCALE"
        scale_sky.inputs[0].default_value = zenith_rgb
        nt.links.new(div_3.outputs["Value"], scale_sky.inputs["Scale"])

        # Lower hemisphere transition: clamp(-z * 4.0, 0, 1)
        mul_dn = nt.nodes.new("ShaderNodeMath")
        mul_dn.operation = "MULTIPLY"
        mul_dn.inputs[1].default_value = -4.0
        nt.links.new(sep.outputs["Z"], mul_dn.inputs[0])

        clamp_dn = nt.nodes.new("ShaderNodeClamp")
        nt.links.new(mul_dn.outputs["Value"], clamp_dn.inputs["Value"])

        mix_all = nt.nodes.new("ShaderNodeMix")
        mix_all.data_type = "RGBA"
        nt.links.new(clamp_dn.outputs["Result"], mix_all.inputs[0])
        nt.links.new(scale_sky.outputs["Vector"], mix_all.inputs[6])
        mix_all.inputs[7].default_value = (*ground_rgb, 1.0)

        nt.links.new(mix_all.outputs[2], bg.inputs["Color"])
    else:
        sky = nt.nodes.new("ShaderNodeTexSky")
        valid_sky_types = {it.identifier for it in sky.bl_rna.properties["sky_type"].enum_items}
        if sky_type not in valid_sky_types:
            fallback = "MULTIPLE_SCATTERING" if "MULTIPLE_SCATTERING" in valid_sky_types else next(iter(valid_sky_types))
            print(f"[common.py] sky_type '{sky_type}' not in {sorted(valid_sky_types)}, falling back to '{fallback}'")
            sky_type = fallback
        sky.sky_type = sky_type
        if hasattr(sky, "sun_disc"):
            sky.sun_disc = bool(bl_cfg.get("sun_disc", False))
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(float(cond_cfg["sun_elevation_deg"]))
        if hasattr(sky, "sun_rotation"):
            # Verified empirically in Blender 5.2.3: sun_rotation=0 -> +Y (North), 90 -> +X (East), 180 -> -Y (South), 270 -> -X (West)
            sky.sun_rotation = math.radians(float(cond_cfg["sun_azimuth_deg"]))
        if hasattr(sky, "sun_size"):
            sky.sun_size = math.radians(float(cond_cfg.get("sun_angular_diameter_deg", 0.53)))
        if hasattr(sky, "altitude"):
            sky.altitude = float(bl_cfg.get("altitude_m", 10.0))
        if hasattr(sky, "air_density"):
            sky.air_density = float(bl_cfg.get("air_density", 1.0))
        aerosol_val = float(bl_cfg.get("aerosol_density", 1.0))
        if hasattr(sky, "aerosol_density"):
            sky.aerosol_density = aerosol_val
        elif hasattr(sky, "dust_density"):
            sky.dust_density = aerosol_val
        if hasattr(sky, "ozone_density"):
            sky.ozone_density = float(bl_cfg.get("ozone_density", 1.0))
        if hasattr(sky, "ground_albedo"):
            sky.ground_albedo = float(bl_cfg.get("ground_albedo", 0.25))

        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_obj = None
    sun_energy = float(bl_cfg.get("sun_energy", 0.0))
    if cond_cfg.get("has_direct_sun", True) and sun_energy > 0.0:
        sun_data = bpy.data.lights.new(name=f"StandardSun_{key}", type="SUN")
        sun_data.color = tuple(cond_cfg["sun_color_linear"])
        sun_data.energy = sun_energy
        sun_data.angle = math.radians(float(cond_cfg.get("sun_angular_diameter_deg", 0.53)))

        sun_obj = bpy.data.objects.new(name=f"StandardSun_{key}", object_data=sun_data)
        emit_dir = -sun_dir_bl
        sun_obj.location = sun_dir_bl * 30.0
        sun_obj.rotation_mode = "QUATERNION"
        sun_obj.rotation_quaternion = emit_dir.to_track_quat("-Z", "Y")
        bpy.context.scene.collection.objects.link(sun_obj)

    print(
        f"[common.py] Standard light '{key}' active: elev={cond_cfg['sun_elevation_deg']}deg "
        f"az={cond_cfg['sun_azimuth_deg']}deg sun_dir_bl=({sun_dir_bl.x:.4f},{sun_dir_bl.y:.4f},{sun_dir_bl.z:.4f}) "
        f"sky_type={sky_type} sky_strength={bg.inputs['Strength'].default_value} sun_energy={sun_energy}"
    )
    return {
        "condition": key,
        "world": world,
        "sun": sun_obj,
        "sun_dir_blender": sun_dir_bl,
        "config": cond_cfg,
    }
