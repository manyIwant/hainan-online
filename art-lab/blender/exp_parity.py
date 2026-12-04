"""
Round 0 Cross-Engine Parity Scene (Blender Cycles + Metal + AgX).
20m x 20m neutral ground + 4 calibration spheres + 1.75m human proxy + physical sun/sky.
Usage:
  blender -b -P art-lab/blender/exp_parity.py -- --variant v1 --cam all --light noon
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import common  # noqa: E402

LIGHT_PRESETS = {
    "noon": {
        "sun_dir_three": (-0.45, 0.78, 0.43),
        "sun_color": (1.0, 0.96, 0.89),
        "sun_energy": 3.4,
        "sun_angle_deg": 0.53,
        "sky_top": (0.12, 0.34, 0.78),
        "sky_horizon": (0.58, 0.74, 0.88),
        "sky_ground": (0.20, 0.19, 0.17),
        "sky_strength": 0.65,
    },
    "golden": {
        "sun_dir_three": (-0.82, 0.24, 0.52),
        "sun_color": (1.0, 0.68, 0.38),
        "sun_energy": 3.6,
        "sun_angle_deg": 0.8,
        "sky_top": (0.10, 0.20, 0.48),
        "sky_horizon": (0.85, 0.52, 0.30),
        "sky_ground": (0.14, 0.11, 0.09),
        "sky_strength": 0.50,
    },
    "overcast": {
        "sun_dir_three": (-0.30, 0.88, 0.36),
        "sun_color": (0.94, 0.96, 1.0),
        "sun_energy": 1.2,
        "sun_angle_deg": 8.0,
        "sky_top": (0.36, 0.42, 0.49),
        "sky_horizon": (0.54, 0.58, 0.62),
        "sky_ground": (0.18, 0.18, 0.18),
        "sky_strength": 0.85,
    },
}


def setup_parity_world(preset: dict):
    world = bpy.data.worlds.new("ParityWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = preset["sky_strength"]

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")

    # Generated/World normal Z in World shader: TexCoord.Generated? Use Normal or Position!
    # In Blender World shaders, Texture Coordinate -> Generated Z goes 0..1; Position/Normal:
    # Actually Geometry -> Incoming or TexCoord -> Normal gives direction vector, wait:
    # TexCoord -> Object/Generated? Wait: in World shader, TexCoord -> Generated has Z=0.5 at horizon? No!
    # In Blender World shader, Geometry -> Position (or Normal = -ray_dir) or TexCoord -> Window/Generated:
    # Best exact direction in Blender World: ShaderNodeNewGeometry -> Incoming (points toward camera) -> VectorMath(-1) = ray_dir!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    neg = nt.nodes.new("ShaderNodeVectorMath")
    neg.operation = "SCALE"
    neg.inputs["Scale"].default_value = -1.0

    nt.links.new(geom.outputs["Incoming"], neg.inputs[0])
    nt.links.new(neg.outputs["Vector"], sep.inputs["Vector"])

    # Upper sky: max(z, 0) ^ 0.55
    clamp_up = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(sep.outputs["Z"], clamp_up.inputs["Value"])

    pow_up = nt.nodes.new("ShaderNodeMath")
    pow_up.operation = "POWER"
    pow_up.inputs[1].default_value = 0.55
    nt.links.new(clamp_up.outputs["Result"], pow_up.inputs[0])

    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.inputs[6].default_value = (*preset["sky_horizon"], 1.0)
    mix_sky.inputs[7].default_value = (*preset["sky_top"], 1.0)
    nt.links.new(pow_up.outputs["Value"], mix_sky.inputs[0])

    # Ground hemisphere: clamp(-z * 4.0, 0, 1)
    mul_dn = nt.nodes.new("ShaderNodeMath")
    mul_dn.operation = "MULTIPLY"
    mul_dn.inputs[1].default_value = -4.0
    nt.links.new(sep.outputs["Z"], mul_dn.inputs[0])

    clamp_dn = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(mul_dn.outputs["Value"], clamp_dn.inputs["Value"])

    mix_all = nt.nodes.new("ShaderNodeMix")
    mix_all.data_type = "RGBA"
    nt.links.new(clamp_dn.outputs["Result"], mix_all.inputs[0])
    nt.links.new(mix_sky.outputs[2], mix_all.inputs[6])
    mix_all.inputs[7].default_value = (*preset["sky_ground"], 1.0)

    nt.links.new(mix_all.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_parity_sun(preset: dict):
    sun_data = bpy.data.lights.new(name="ParitySun", type="SUN")
    sun_data.color = preset["sun_color"]
    sun_data.energy = preset["sun_energy"]
    sun_data.angle = math.radians(preset["sun_angle_deg"])

    sun_obj = bpy.data.objects.new(name="ParitySun", object_data=sun_data)
    # Sun light emits along its local -Z axis -> point local -Z from sun toward origin
    sun_dir_bl = common.three_to_blender(preset["sun_dir_three"]).normalized()
    emit_dir = -sun_dir_bl
    sun_obj.location = sun_dir_bl * 20.0
    sun_obj.rotation_mode = "QUATERNION"
    sun_obj.rotation_quaternion = emit_dir.to_track_quat("-Z", "Y")
    bpy.context.scene.collection.objects.link(sun_obj)
    return sun_obj


STANDARD_LIGHTS = {"noon_std", "dusk_std", "overcast_std", "post_rain_std"}


def build_parity_scene(light_name: str):
    if light_name in STANDARD_LIGHTS:
        common.setup_standard_light(light_name)
    else:
        preset = LIGHT_PRESETS.get(light_name, LIGHT_PRESETS["noon"])
        setup_parity_world(preset)
        setup_parity_sun(preset)

    # 20m x 20m neutral ground plane at y = 0
    ground_mat = common.make_principled_material("Mat_NeutralGround", (0.36, 0.36, 0.36), roughness=0.90, metallic=0.0)
    bpy.ops.mesh.primitive_plane_add(size=20.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "NeutralGround_20x20"
    ground.data.materials.append(ground_mat)

    # 4 calibration spheres + 1.75m human proxy
    common.create_calibration_spheres(radius=0.35, spacing=1.05, center_y=0.35)
    common.create_human_proxy(origin_three=(2.6, 0.0, 0.0))


def main():
    args = common.parse_cli_args(default_variant="v1")
    common.clear_scene()
    scene = common.setup_render_engine(width=1600, height=900, samples=args.samples)
    build_parity_scene(args.light)
    cams = common.setup_cameras("parity")

    out_dir = Path(args.out_dir) if args.out_dir else (common.ART_LAB_ROOT / "out" / "round0" / "parity")
    out_dir.mkdir(parents=True, exist_ok=True)

    target_cams = list(cams.keys()) if args.cam == "all" else [args.cam]
    for cam_id in target_cams:
        if cam_id not in cams:
            raise KeyError(f"Unknown camera '{cam_id}' in parity.json")
        scene.camera = cams[cam_id]
        if args.out_file and len(target_cams) == 1:
            out_path = Path(args.out_file)
            out_path.parent.mkdir(parents=True, exist_ok=True)
        elif args.light in STANDARD_LIGHTS:
            out_path = out_dir / (f"blender_{args.light}.png" if cam_id == "eye" else f"blender_{cam_id}_{args.light}.png")
        else:
            out_path = out_dir / f"blender_{cam_id}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"[exp_parity.py] Rendered {out_path}")


if __name__ == "__main__":
    main()
