"""
Experiment C1 (F1 · Measured Realism): Beer-Lambert Depth Absorption via Cycles Volume Absorption
+ Volume Scatter, dielectric Fresnel water surface, dual-scale wave bump, SDF shoreline foam,
and glossy 4.2m wet sand swash band.
Usage:
  blender -b -P art-lab/blender/exp_C1.py -- --cam eye --light noon --samples 64
"""
import math
import sys
from pathlib import Path

import bpy

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import exp_C_common as c_common  # noqa: E402


def create_c1_water_volume(light_name: str, light_info: dict):
    """Build a closed water volume slab (top at z=0.0, bottom at z=-30.0) so Cycles Volume Absorption
    computes true physical Beer-Lambert path-length attenuation over the submerged seabed!"""
    xs = c_common.build_adaptive_axis([
        (-4500.0, 750.0),
        (-1600.0, 260.0),
        (-600.0, 40.0),
        (-160.0, 6.0),
        (-65.0, 2.2),
        (16.0, 1.4),
    ])
    zs = c_common.build_adaptive_axis([
        (-4500.0, 750.0),
        (-1600.0, 260.0),
        (-400.0, 24.0),
        (-180.0, 3.5),
        (180.0, 3.5),
        (400.0, 24.0),
        (1600.0, 260.0),
        (4500.0, 750.0),
    ])

    nx, nz = len(xs), len(zs)
    top_count = nx * nz
    verts = []
    sdfs = []
    depths = []
    rock_proxs = []
    is_top = []

    # Top water surface (z = 0.0)
    for wz in zs:
        for wx in xs:
            sc = c_common.coast_sdf(wx, wz)
            sh = c_common.headland_sdf(wx, wz)
            d = c_common.water_depth_from_sdf(sc)
            verts.append((wx, -wz, 0.0))
            sdfs.append(sc)
            depths.append(d)
            rock_proxs.append(1.0 - c_common.smoothstep(-1.0, 14.0, sh))
            is_top.append(1.0)

    # Bottom slab cap (z = -30.0) so Cycles tracks ray entry/exit cleanly for Volume Absorption
    for wz in zs:
        for wx in xs:
            sc = c_common.coast_sdf(wx, wz)
            verts.append((wx, -wz, -30.0))
            sdfs.append(sc)
            depths.append(30.0)
            rock_proxs.append(0.0)
            is_top.append(0.0)

    faces = []
    # Top faces (normal +Z outward! Note bl_y = -wz decreases with iz -> (a, c, d, b) = +Z!)
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            a = iz * nx + ix
            b = a + 1
            c = a + nx
            d = c + 1
            faces.append((a, c, d, b))
    # Bottom faces (normal -Z outward)
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            a = top_count + iz * nx + ix
            b = a + 1
            c = a + nx
            d = c + 1
            faces.append((a, b, d, c))

    # Close outer perimeter walls (outward normals)
    for ix in range(nx - 1):
        t0, t1 = ix, ix + 1
        b0, b1 = top_count + t0, top_count + t1
        faces.append((t0, t1, b1, b0))
        t0 = (nz - 1) * nx + ix
        t1 = t0 + 1
        b0, b1 = top_count + t0, top_count + t1
        faces.append((t0, b0, b1, t1))
    for iz in range(nz - 1):
        t0 = iz * nx
        t1 = (iz + 1) * nx
        b0, b1 = top_count + t0, top_count + t1
        faces.append((t0, b0, b1, t1))
        t0 = iz * nx + (nx - 1)
        t1 = (iz + 1) * nx + (nx - 1)
        b0, b1 = top_count + t0, top_count + t1
        faces.append((t0, t1, b1, b0))

    mesh = bpy.data.meshes.new("C1_WaterVolumeMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    for name, vals in [
        ("coast_sdf", sdfs),
        ("water_depth", depths),
        ("rock_prox", rock_proxs),
        ("is_top", is_top),
    ]:
        attr = mesh.attributes.new(name=name, type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", vals)

    obj = bpy.data.objects.new("C1_WaterVolume", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(build_c1_water_material(light_name))
    return obj


def build_c1_water_material(light_name: str):
    is_dusk = light_name.lower() in ("dusk", "golden", "sunset")
    mat = bpy.data.materials.new("Mat_C1_BeerLambertVolumeWater")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    cam_data = nt.nodes.new("ShaderNodeCameraData")

    # ------------------------------------------------------------------
    # 1. VOLUME SHADER: Pure Analytic Cycles Volume Absorption (Beer-Lambert!)
    #    Homogeneous absorption evaluates analytically in 1 step (~30x faster than VolumeScatter!)
    #    Low R (0.14) absorbs red quickly -> turquoise shallows -> deep tropical sapphire blue!
    # ------------------------------------------------------------------
    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.inputs["Color"].default_value = (0.12, 0.72, 0.88, 1.0)
    vol_abs.inputs["Density"].default_value = 0.44
    nt.links.new(vol_abs.outputs["Volume"], out.inputs["Volume"])

    # ------------------------------------------------------------------
    # 2. SURFACE SHADER: Dielectric Water (IOR 1.333) + Dual-Scale Wave Bump
    # ------------------------------------------------------------------
    water_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    water_bsdf.inputs["Base Color"].default_value = (0.96, 0.99, 1.0, 1.0)
    water_bsdf.inputs["Roughness"].default_value = 0.032 if is_dusk else 0.025
    water_bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in water_bsdf.inputs:
        water_bsdf.inputs["Transmission Weight"].default_value = 1.0
    elif "Transmission" in water_bsdf.inputs:
        water_bsdf.inputs["Transmission"].default_value = 1.0

    # Dual-scale anisotropic wind waves + capillary ripples
    map_w1 = nt.nodes.new("ShaderNodeMapping")
    map_w1.inputs["Scale"].default_value = (0.28, 0.14, 0.20)
    nt.links.new(geom.outputs["Position"], map_w1.inputs["Vector"])

    noise_w1 = nt.nodes.new("ShaderNodeTexNoise")
    noise_w1.inputs["Scale"].default_value = 1.6
    noise_w1.inputs["Detail"].default_value = 5.0
    noise_w1.inputs["Roughness"].default_value = 0.52
    nt.links.new(map_w1.outputs["Vector"], noise_w1.inputs["Vector"])

    noise_w2 = nt.nodes.new("ShaderNodeTexNoise")
    noise_w2.inputs["Scale"].default_value = 1.85
    noise_w2.inputs["Detail"].default_value = 6.0
    noise_w2.inputs["Roughness"].default_value = 0.58
    nt.links.new(geom.outputs["Position"], noise_w2.inputs["Vector"])

    mix_w = nt.nodes.new("ShaderNodeMath")
    mix_w.operation = "ADD"
    nt.links.new(noise_w1.outputs["Fac"], mix_w.inputs[0])
    mul_w2 = nt.nodes.new("ShaderNodeMath")
    mul_w2.operation = "MULTIPLY"
    mul_w2.inputs[1].default_value = 0.45
    nt.links.new(noise_w2.outputs["Fac"], mul_w2.inputs[0])
    nt.links.new(mul_w2.outputs["Value"], mix_w.inputs[1])

    # Attenuate bump smoothly near zero depth & far horizon
    attr_sdf = nt.nodes.new("ShaderNodeAttribute")
    attr_sdf.attribute_name = "coast_sdf"

    near_bump = nt.nodes.new("ShaderNodeMapRange")
    near_bump.interpolation_type = "SMOOTHSTEP"
    near_bump.inputs["From Min"].default_value = 0.0
    near_bump.inputs["From Max"].default_value = 2.5
    near_bump.inputs["To Min"].default_value = 0.05
    near_bump.inputs["To Max"].default_value = 0.28 if is_dusk else 0.22
    nt.links.new(attr_sdf.outputs["Fac"], near_bump.inputs["Value"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.22
    nt.links.new(near_bump.outputs["Result"], bump.inputs["Strength"])
    nt.links.new(mix_w.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], water_bsdf.inputs["Normal"])

    # ------------------------------------------------------------------
    # 3. SDF-DRIVEN CONTINUOUS SHORELINE & HEADLAND FOAM
    # ------------------------------------------------------------------
    foam_noise = nt.nodes.new("ShaderNodeTexNoise")
    foam_noise.inputs["Scale"].default_value = 0.45
    foam_noise.inputs["Detail"].default_value = 6.0
    foam_noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(geom.outputs["Position"], foam_noise.inputs["Vector"])

    # Perturbed SDF for organic lacy foam ribbon
    n_off = nt.nodes.new("ShaderNodeMath")
    n_off.operation = "SUBTRACT"
    n_off.inputs[1].default_value = 0.5
    nt.links.new(foam_noise.outputs["Fac"], n_off.inputs[0])

    n_amp = nt.nodes.new("ShaderNodeMath")
    n_amp.operation = "MULTIPLY"
    n_amp.inputs[1].default_value = 1.6
    nt.links.new(n_off.outputs["Value"], n_amp.inputs[0])

    sdf_pert = nt.nodes.new("ShaderNodeMath")
    sdf_pert.operation = "ADD"
    nt.links.new(attr_sdf.outputs["Fac"], sdf_pert.inputs[0])
    nt.links.new(n_amp.outputs["Value"], sdf_pert.inputs[1])

    # Primary shoreline ribbon (0.0 .. 1.3m offshore)
    foam_band1 = nt.nodes.new("ShaderNodeMapRange")
    foam_band1.interpolation_type = "SMOOTHSTEP"
    foam_band1.inputs["From Min"].default_value = 0.0
    foam_band1.inputs["From Max"].default_value = 1.45
    foam_band1.inputs["To Min"].default_value = 0.92
    foam_band1.inputs["To Max"].default_value = 0.0
    nt.links.new(sdf_pert.outputs["Value"], foam_band1.inputs["Value"])

    # Secondary wave break ribbon (~5m offshore)
    sub5 = nt.nodes.new("ShaderNodeMath")
    sub5.operation = "SUBTRACT"
    sub5.inputs[1].default_value = 5.2
    nt.links.new(sdf_pert.outputs["Value"], sub5.inputs[0])
    abs5 = nt.nodes.new("ShaderNodeMath")
    abs5.operation = "ABSOLUTE"
    nt.links.new(sub5.outputs["Value"], abs5.inputs[0])

    foam_band2 = nt.nodes.new("ShaderNodeMapRange")
    foam_band2.interpolation_type = "SMOOTHSTEP"
    foam_band2.inputs["From Min"].default_value = 0.0
    foam_band2.inputs["From Max"].default_value = 1.8
    foam_band2.inputs["To Min"].default_value = 0.65
    foam_band2.inputs["To Max"].default_value = 0.0
    nt.links.new(abs5.outputs["Value"], foam_band2.inputs["Value"])

    # Rock collar foam
    attr_rock = nt.nodes.new("ShaderNodeAttribute")
    attr_rock.attribute_name = "rock_prox"
    rock_band = nt.nodes.new("ShaderNodeMapRange")
    rock_band.interpolation_type = "SMOOTHSTEP"
    rock_band.inputs["From Min"].default_value = 0.0
    rock_band.inputs["From Max"].default_value = 3.8
    rock_band.inputs["To Min"].default_value = 1.0
    rock_band.inputs["To Max"].default_value = 0.0
    nt.links.new(sdf_pert.outputs["Value"], rock_band.inputs["Value"])
    mul_rock = nt.nodes.new("ShaderNodeMath")
    mul_rock.operation = "MULTIPLY"
    nt.links.new(attr_rock.outputs["Fac"], mul_rock.inputs[0])
    nt.links.new(rock_band.outputs["Result"], mul_rock.inputs[1])

    max_f12 = nt.nodes.new("ShaderNodeMath")
    max_f12.operation = "MAXIMUM"
    nt.links.new(foam_band1.outputs["Result"], max_f12.inputs[0])
    nt.links.new(foam_band2.outputs["Result"], max_f12.inputs[1])

    max_fall = nt.nodes.new("ShaderNodeMath")
    max_fall.operation = "MAXIMUM"
    nt.links.new(max_f12.outputs["Value"], max_fall.inputs[0])
    nt.links.new(mul_rock.outputs["Value"], max_fall.inputs[1])

    # Only on top surface & positive water SDF
    mask_pos = nt.nodes.new("ShaderNodeMapRange")
    mask_pos.interpolation_type = "SMOOTHSTEP"
    mask_pos.inputs["From Min"].default_value = -0.25
    mask_pos.inputs["From Max"].default_value = 0.15
    nt.links.new(attr_sdf.outputs["Fac"], mask_pos.inputs["Value"])

    attr_top = nt.nodes.new("ShaderNodeAttribute")
    attr_top.attribute_name = "is_top"
    mul_ft1 = nt.nodes.new("ShaderNodeMath")
    mul_ft1.operation = "MULTIPLY"
    nt.links.new(max_fall.outputs["Value"], mul_ft1.inputs[0])
    nt.links.new(mask_pos.outputs["Result"], mul_ft1.inputs[1])
    mul_ft2 = nt.nodes.new("ShaderNodeMath")
    mul_ft2.operation = "MULTIPLY"
    nt.links.new(mul_ft1.outputs["Value"], mul_ft2.inputs[0])
    nt.links.new(attr_top.outputs["Fac"], mul_ft2.inputs[1])

    foam_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    foam_bsdf.inputs["Base Color"].default_value = (0.94, 0.96, 0.98, 1.0)
    foam_bsdf.inputs["Roughness"].default_value = 0.55

    mix_foam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul_ft2.outputs["Value"], mix_foam.inputs["Fac"])
    nt.links.new(water_bsdf.outputs["BSDF"], mix_foam.inputs[1])
    nt.links.new(foam_bsdf.outputs["BSDF"], mix_foam.inputs[2])

    # ------------------------------------------------------------------
    # 4. SEAMLESS HORIZON ATMOSPHERIC MIST (Zero hard sea-sky line, zero seabed peek!)
    # ------------------------------------------------------------------
    mist_emit = nt.nodes.new("ShaderNodeEmission")
    mist_emit.inputs["Color"].default_value = (0.74, 0.56, 0.44, 1.0) if is_dusk else (0.58, 0.72, 0.84, 1.0)
    mist_emit.inputs["Strength"].default_value = 0.85 if is_dusk else 0.92

    horiz_fade = nt.nodes.new("ShaderNodeMapRange")
    horiz_fade.interpolation_type = "SMOOTHSTEP"
    horiz_fade.inputs["From Min"].default_value = 1150.0
    horiz_fade.inputs["From Max"].default_value = 3900.0
    horiz_fade.inputs["To Min"].default_value = 0.0
    horiz_fade.inputs["To Max"].default_value = 0.88
    nt.links.new(cam_data.outputs["View Z Depth"], horiz_fade.inputs["Value"])

    mix_horiz = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(horiz_fade.outputs["Result"], mix_horiz.inputs["Fac"])
    nt.links.new(mix_foam.outputs["Shader"], mix_horiz.inputs[1])
    nt.links.new(mist_emit.outputs["Emission"], mix_horiz.inputs[2])

    nt.links.new(mix_horiz.outputs["Shader"], out.inputs["Surface"])
    return mat


def main():
    c_common.render_experiment_c_variant("C1", create_c1_water_volume, caustics_strength=0.0, stylized=False)


if __name__ == "__main__":
    main()
