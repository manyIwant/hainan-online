"""
Experiment C2 (F2 · Gerstner Geometric Waves + Refraction + Mirror Reflection + Seabed Caustics):
4 directional Gerstner waves physically displacing the high-res nearshore water tile,
crisp Cycles refractive/reflective water surface, projected underwater seabed caustics,
and Gerstner wave-crest whitecaps + shoreline surf foam.
Usage:
  blender -b -P art-lab/blender/exp_C2.py -- --cam eye --light noon --samples 64
"""
import math
import sys
from pathlib import Path

import bpy

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import exp_C_common as c_common  # noqa: E402


def eval_gerstner_4(wx: float, wz: float, amp_mask: float, t: float = 3.2):
    """Exact match to the 4 Gerstner waves in art-lab/realtime/src/experiments/C/C2/index.ts."""
    waves = [
        (0.98, 0.18, 0.11, 16.5, 0.85),
        (0.91, -0.41, 0.085, 10.6, 0.92),
        (0.84, 0.54, 0.068, 6.2, 1.00),
        (0.72, -0.69, 0.052, 3.8, 1.08),
    ]
    dx, dy, dz = 0.0, 0.0, 0.0
    for d0, d1, steep, wlen, spd in waves:
        l = math.hypot(d0, d1)
        nx, nz = d0 / l, d1 / l
        k = (2.0 * math.pi) / wlen
        c = math.sqrt(9.81 / k) * spd
        f = k * (nx * wx + nz * wz - c * t)
        a = (steep / k) * amp_mask
        dx += nx * (a * math.cos(f))
        dy += a * math.sin(f)
        dz += nz * (a * math.cos(f))
    return dx, dy, dz


def create_c2_gerstner_water(light_name: str, light_info: dict):
    xs = c_common.build_adaptive_axis([
        (-4500.0, 750.0),
        (-1600.0, 260.0),
        (-550.0, 38.0),
        (-140.0, 6.0),
        (-130.0, 1.15),
        (-40.0, 0.9),
        (16.0, 0.85),
    ])
    zs = c_common.build_adaptive_axis([
        (-4500.0, 750.0),
        (-1600.0, 260.0),
        (-360.0, 22.0),
        (-180.0, 1.85),
        (180.0, 1.85),
        (360.0, 22.0),
        (1600.0, 260.0),
        (4500.0, 750.0),
    ])

    nx, nz = len(xs), len(zs)
    top_count = nx * nz
    verts = []
    sdfs = []
    depths = []
    rock_proxs = []
    crests = []
    is_top = []

    for wz in zs:
        for wx in xs:
            sc = c_common.coast_sdf(wx, wz)
            sh = c_common.headland_sdf(wx, wz)
            d = c_common.water_depth_from_sdf(sc)
            hero_w = c_common.smoothstep(-138.0, -112.0, wx) * (1.0 - c_common.smoothstep(155.0, 185.0, abs(wz)))
            shore_damp = c_common.smoothstep(0.6, 8.5, sc)
            amp = hero_w * shore_damp
            gx, gy, gz = eval_gerstner_4(wx, wz, amp, t=3.2)
            # Three.js (wx+gx, gy, wz+gz) -> Blender (wx+gx, -(wz+gz), gy)
            verts.append((wx + gx, -(wz + gz), gy))
            sdfs.append(sc)
            depths.append(d)
            rock_proxs.append(1.0 - c_common.smoothstep(-1.0, 14.0, sh))
            crests.append(max(0.0, min(1.0, gy * 2.4)))
            is_top.append(1.0)

    # Bottom volume closure at z = -30.0 for physical transmission/refraction depth
    for wz in zs:
        for wx in xs:
            verts.append((wx, -wz, -30.0))
            sdfs.append(10.0)
            depths.append(30.0)
            rock_proxs.append(0.0)
            crests.append(0.0)
            is_top.append(0.0)

    faces = []
    # Top faces (+Z outward normal)
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            a = iz * nx + ix
            b = a + 1
            c = a + nx
            d = c + 1
            faces.append((a, c, d, b))
    # Bottom faces (-Z outward normal)
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            a = top_count + iz * nx + ix
            b = a + 1
            c = a + nx
            d = c + 1
            faces.append((a, b, d, c))

    for ix in range(nx - 1):
        t0, t1 = ix, ix + 1
        faces.append((t0, t1, top_count + t1, top_count + t0))
        t0 = (nz - 1) * nx + ix
        t1 = t0 + 1
        faces.append((t0, top_count + t0, top_count + t1, t1))
    for iz in range(nz - 1):
        t0 = iz * nx
        t1 = (iz + 1) * nx
        faces.append((t0, top_count + t0, top_count + t1, t1))
        t0 = iz * nx + (nx - 1)
        t1 = (iz + 1) * nx + (nx - 1)
        faces.append((t0, t1, top_count + t1, top_count + t0))

    mesh = bpy.data.meshes.new("C2_GerstnerWaterMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    for name, vals in [
        ("coast_sdf", sdfs),
        ("water_depth", depths),
        ("rock_prox", rock_proxs),
        ("wave_crest", crests),
        ("is_top", is_top),
    ]:
        attr = mesh.attributes.new(name=name, type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", vals)

    obj = bpy.data.objects.new("C2_GerstnerWater", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(build_c2_water_material(light_name))
    return obj


def build_c2_water_material(light_name: str):
    is_dusk = light_name.lower() in ("dusk", "golden", "sunset")
    mat = bpy.data.materials.new("Mat_C2_GerstnerRefractionWater")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    cam_data = nt.nodes.new("ShaderNodeCameraData")

    # Pure analytic Volume Absorption (crystal clear emerald-sapphire refraction showcasing caustics!)
    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.inputs["Color"].default_value = (0.15, 0.78, 0.90, 1.0)
    vol_abs.inputs["Density"].default_value = 0.38
    nt.links.new(vol_abs.outputs["Volume"], out.inputs["Volume"])

    # Glossy mirror-reflective + crisp refractive water surface (roughness 0.015 showcases headland/palm reflection!)
    water_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    water_bsdf.inputs["Base Color"].default_value = (0.98, 1.0, 1.0, 1.0)
    water_bsdf.inputs["Roughness"].default_value = 0.018 if is_dusk else 0.014
    water_bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in water_bsdf.inputs:
        water_bsdf.inputs["Transmission Weight"].default_value = 1.0
    elif "Transmission" in water_bsdf.inputs:
        water_bsdf.inputs["Transmission"].default_value = 1.0

    # Fine capillary micro-ripples layered on top of real 4-wave Gerstner geometry!
    cap_noise = nt.nodes.new("ShaderNodeTexNoise")
    cap_noise.inputs["Scale"].default_value = 2.4
    cap_noise.inputs["Detail"].default_value = 5.0
    cap_noise.inputs["Roughness"].default_value = 0.52
    nt.links.new(geom.outputs["Position"], cap_noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.09
    bump.inputs["Distance"].default_value = 0.08
    nt.links.new(cap_noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], water_bsdf.inputs["Normal"])

    # Foam: shoreline surf + rock collar + Gerstner wave-crest whitecaps!
    attr_sdf = nt.nodes.new("ShaderNodeAttribute")
    attr_sdf.attribute_name = "coast_sdf"
    attr_rock = nt.nodes.new("ShaderNodeAttribute")
    attr_rock.attribute_name = "rock_prox"
    attr_crest = nt.nodes.new("ShaderNodeAttribute")
    attr_crest.attribute_name = "wave_crest"
    attr_top = nt.nodes.new("ShaderNodeAttribute")
    attr_top.attribute_name = "is_top"

    f_noise = nt.nodes.new("ShaderNodeTexNoise")
    f_noise.inputs["Scale"].default_value = 0.52
    f_noise.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], f_noise.inputs["Vector"])

    n_sub = nt.nodes.new("ShaderNodeMath")
    n_sub.operation = "SUBTRACT"
    n_sub.inputs[1].default_value = 0.5
    nt.links.new(f_noise.outputs["Fac"], n_sub.inputs[0])

    n_mul = nt.nodes.new("ShaderNodeMath")
    n_mul.operation = "MULTIPLY"
    n_mul.inputs[1].default_value = 1.5
    nt.links.new(n_sub.outputs["Value"], n_mul.inputs[0])

    sdf_p = nt.nodes.new("ShaderNodeMath")
    sdf_p.operation = "ADD"
    nt.links.new(attr_sdf.outputs["Fac"], sdf_p.inputs[0])
    nt.links.new(n_mul.outputs["Value"], sdf_p.inputs[1])

    shore_f = nt.nodes.new("ShaderNodeMapRange")
    shore_f.interpolation_type = "SMOOTHSTEP"
    shore_f.inputs["From Min"].default_value = 0.0
    shore_f.inputs["From Max"].default_value = 1.4
    shore_f.inputs["To Min"].default_value = 0.94
    shore_f.inputs["To Max"].default_value = 0.0
    nt.links.new(sdf_p.outputs["Value"], shore_f.inputs["Value"])

    # Gerstner wave-crest whitecaps
    crest_add = nt.nodes.new("ShaderNodeMath")
    crest_add.operation = "ADD"
    nt.links.new(attr_crest.outputs["Fac"], crest_add.inputs[0])
    mul_cn = nt.nodes.new("ShaderNodeMath")
    mul_cn.operation = "MULTIPLY"
    mul_cn.inputs[1].default_value = 0.35
    nt.links.new(f_noise.outputs["Fac"], mul_cn.inputs[0])
    nt.links.new(mul_cn.outputs["Value"], crest_add.inputs[1])

    crest_f = nt.nodes.new("ShaderNodeMapRange")
    crest_f.interpolation_type = "SMOOTHSTEP"
    crest_f.inputs["From Min"].default_value = 0.72
    crest_f.inputs["From Max"].default_value = 1.08
    crest_f.inputs["To Min"].default_value = 0.0
    crest_f.inputs["To Max"].default_value = 0.72
    nt.links.new(crest_add.outputs["Value"], crest_f.inputs["Value"])

    rock_b = nt.nodes.new("ShaderNodeMapRange")
    rock_b.interpolation_type = "SMOOTHSTEP"
    rock_b.inputs["From Min"].default_value = 0.0
    rock_b.inputs["From Max"].default_value = 3.8
    rock_b.inputs["To Min"].default_value = 1.0
    rock_b.inputs["To Max"].default_value = 0.0
    nt.links.new(sdf_p.outputs["Value"], rock_b.inputs["Value"])
    mul_r = nt.nodes.new("ShaderNodeMath")
    mul_r.operation = "MULTIPLY"
    nt.links.new(attr_rock.outputs["Fac"], mul_r.inputs[0])
    nt.links.new(rock_b.outputs["Result"], mul_r.inputs[1])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MAXIMUM"
    nt.links.new(shore_f.outputs["Result"], m1.inputs[0])
    nt.links.new(crest_f.outputs["Result"], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MAXIMUM"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(mul_r.outputs["Value"], m2.inputs[1])

    mask_pos = nt.nodes.new("ShaderNodeMapRange")
    mask_pos.interpolation_type = "SMOOTHSTEP"
    mask_pos.inputs["From Min"].default_value = -0.25
    mask_pos.inputs["From Max"].default_value = 0.15
    nt.links.new(attr_sdf.outputs["Fac"], mask_pos.inputs["Value"])

    mf1 = nt.nodes.new("ShaderNodeMath")
    mf1.operation = "MULTIPLY"
    nt.links.new(m2.outputs["Value"], mf1.inputs[0])
    nt.links.new(mask_pos.outputs["Result"], mf1.inputs[1])
    mf2 = nt.nodes.new("ShaderNodeMath")
    mf2.operation = "MULTIPLY"
    nt.links.new(mf1.outputs["Value"], mf2.inputs[0])
    nt.links.new(attr_top.outputs["Fac"], mf2.inputs[1])

    foam_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    foam_bsdf.inputs["Base Color"].default_value = (0.95, 0.97, 0.99, 1.0)
    foam_bsdf.inputs["Roughness"].default_value = 0.52

    mix_foam = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mf2.outputs["Value"], mix_foam.inputs["Fac"])
    nt.links.new(water_bsdf.outputs["BSDF"], mix_foam.inputs[1])
    nt.links.new(foam_bsdf.outputs["BSDF"], mix_foam.inputs[2])

    # Seamless atmospheric horizon mist (zero hard sea-sky line, zero seabed peek!)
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

    mix_h = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(horiz_fade.outputs["Result"], mix_h.inputs["Fac"])
    nt.links.new(mix_foam.outputs["Shader"], mix_h.inputs[1])
    nt.links.new(mist_emit.outputs["Emission"], mix_h.inputs[2])
    nt.links.new(mix_h.outputs["Shader"], out.inputs["Surface"])
    return mat


def main():
    c_common.render_experiment_c_variant("C2", create_c2_gerstner_water, caustics_strength=0.90, stylized=False)


if __name__ == "__main__":
    main()
